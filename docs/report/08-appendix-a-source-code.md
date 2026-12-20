<div align="center">

# APPENDIX A: SOURCE CODE

</div>

This appendix reproduces three key modules of the system, unchanged from the repository. They were chosen because together they carry the safety and accuracy logic described in Chapter 4: the plate format grammar, the multi-frame voting, and the Allow/Check decision. The full source code is available in the project repository (Section 4.4.5).

## A.1 Indian Plate Format Grammar (`core/src/anpr_core/grammar/formats.py`)

This module validates a normalised plate string against the BH series format first (because BH plates begin with digits) and then against the standard state/RTO format. The state code is checked against a data file of current and legacy state and union-territory codes, so the table can be updated without code changes.

```python
"""Indian plate formats: standard state/RTO plates and the BH series (PRD R-4).

Grammar v1 only validates. It never changes characters; look-alike correction comes in
grammar v2 (ACC-09) and will report every change it makes (PRD R-5).
"""

import csv
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources

from anpr_core.types import PlateFormat

# BH series: YY BH NNNN XX (letters exclude I and O).
_BH = re.compile(r"^(?P<year>\d{2})BH(?P<number>\d{4})(?P<series>[A-HJ-NP-Z]{1,2})$")
# Standard: SS RR XXX NNNN. RTO 1-2 digits, series 0-3 letters, number 1-4 digits.
_STANDARD = re.compile(
    r"^(?P<state>[A-Z]{2})(?P<rto>\d{1,2})(?P<series>[A-Z]{0,3})(?P<number>\d{1,4})$"
)


@dataclass(frozen=True)
class FormatResult:
    """Result of checking one normalised plate string against the known formats."""

    plate_format: PlateFormat
    format_valid: bool
    parts: dict[str, str]
    """Named parts of a valid plate (state, rto, series, number or year, number, series)."""


@cache
def state_codes() -> dict[str, str]:
    """State and union-territory codes (current and legacy) mapped to their names."""
    path = resources.files("anpr_core.grammar") / "data" / "state_codes.csv"
    with path.open(encoding="utf-8", newline="") as f:
        return {row["code"]: row["name"] for row in csv.DictReader(f)}


def validate(plate: str) -> FormatResult:
    """Check a normalised plate (see ``normalize``) against BH, then standard format."""
    if m := _BH.match(plate):
        return FormatResult("bh", True, m.groupdict())
    m = _STANDARD.match(plate)
    if m and m["state"] in state_codes():
        return FormatResult("standard", True, m.groupdict())
    return FormatResult("unknown", False, {})


def is_valid(plate: str) -> bool:
    """True if the normalised plate is a valid standard or BH plate."""
    return validate(plate).format_valid
```

## A.2 Character-Position Voting (`core/src/anpr_core/vote.py`)

For video, the worker reads several crops of the same vehicle. This module combines their reads into one: the most common length wins, each position takes the character with the highest summed confidence, and any disagreement lowers the voted confidence so that doubtful plates fall below the threshold and go to Check.

```python
"""Character-position voting across several reads of one vehicle (PRD R-8, architecture §5.2).

Reads are normalised first. The most common length wins (ties: higher summed confidence);
reads of other lengths are outvoted. At each position the character with the highest summed
confidence wins. A character's voted confidence is its summed confidence divided by the
number of reads that took part, so any disagreement lowers it: three reads that agree at 0.9
give 0.9, two of three agreeing give at most 0.6. The plate confidence is the weakest
character, as for a single read.
"""

from collections import defaultdict
from dataclasses import dataclass

from anpr_core.grammar import normalize_with_confidences
from anpr_core.types import TextRead


@dataclass(frozen=True)
class Vote:
    text: str
    confidence: float
    char_confidences: list[float]
    reads_used: int
    """Reads of the winning length (the ones that voted)."""
    reads_total: int
    """Non-empty reads given."""


def _normalised(read: TextRead) -> tuple[str, list[float]]:
    text, confs = normalize_with_confidences(read.text, read.char_confidences)
    if confs is None:  # no per-character confidences: use the read's confidence everywhere
        confs = [float(read.confidence)] * len(text)
    return text, [float(c) for c in confs]


def vote(reads: list[TextRead]) -> Vote | None:
    """Combine reads of the same plate. Returns None if every read is empty."""
    items = [_normalised(r) for r in reads]
    items = [(t, c) for t, c in items if t]
    if not items:
        return None

    by_length: dict[int, list[tuple[str, list[float]]]] = defaultdict(list)
    for text, confs in items:
        by_length[len(text)].append((text, confs))
    length = max(by_length, key=lambda n: (len(by_length[n]), sum(sum(c) for _, c in by_length[n])))
    group = by_length[length]

    chars, confidences = [], []
    for i in range(length):
        scores: dict[str, float] = defaultdict(float)
        for text, confs in group:
            scores[text[i]] += confs[i]
        # Highest summed confidence; ties go to the alphabetically first for repeatability.
        char = min(scores, key=lambda c: (-scores[c], c))
        chars.append(char)
        confidences.append(min(1.0, scores[char] / len(group)))

    return Vote(
        text="".join(chars),
        confidence=min(confidences),
        char_confidences=confidences,
        reads_used=len(group),
        reads_total=len(items),
    )
```

## A.3 Allow/Check Decision Service (`backend/src/gate_api/services/decision.py`)

This is the only place in the system where Allow or Check is decided. Allow is returned only for an exact, confident, format-valid match with an active, unexpired registered vehicle. `safe_decide` wraps the rule so that any error results in Check `SYSTEM_ERROR` (fail to Check).

```python
"""The Allow/Check rule (architecture §6). This is the only place it lives.

Allow only on an exact, confident, format-valid match with an active registered vehicle.
Everything else is Check. Any error gives Check ``SYSTEM_ERROR`` (fail to Check, D6).
"""

import logging
from dataclasses import dataclass
from datetime import date
from typing import Literal, Protocol

log = logging.getLogger(__name__)

DecisionValue = Literal["allow", "check"]
EntryType = Literal["registered", "visitor", "unknown"]

UNREADABLE = "UNREADABLE"
INVALID_FORMAT = "INVALID_FORMAT"
LOW_CONFIDENCE = "LOW_CONFIDENCE"
NOT_REGISTERED = "NOT_REGISTERED"
BLOCKED = "BLOCKED"
INACTIVE = "INACTIVE"
EXPIRED = "EXPIRED"
REGISTERED = "REGISTERED"
SYSTEM_ERROR = "SYSTEM_ERROR"


class ReadFacts(Protocol):
    """What the rule needs from a plate read (``anpr_core.types.PlateRead`` fits)."""

    @property
    def format_valid(self) -> bool: ...
    @property
    def confidence(self) -> float: ...


class VehicleFacts(Protocol):
    @property
    def id(self) -> int: ...
    @property
    def status(self) -> str: ...
    @property
    def valid_until(self) -> date | None: ...


class Registry(Protocol):
    def get_exact(self, plate: str) -> VehicleFacts | None:
        """The registered vehicle whose normalised plate equals ``plate`` exactly, or None."""
        ...


@dataclass(frozen=True)
class Decision:
    decision: DecisionValue
    reason: str
    entry_type: EntryType
    vehicle_id: int | None = None

    @property
    def outcome(self) -> str:
        """Initial entry outcome: Allow needs nothing more; Check waits for the guard."""
        return "auto_allowed" if self.decision == "allow" else "pending"


def _check(reason: str, entry_type: EntryType = "unknown", vehicle_id: int | None = None):
    return Decision("check", reason, entry_type, vehicle_id)


def decide(
    read: ReadFacts | None,
    plate: str | None,
    registry: Registry,
    confidence_threshold: float,
    today: date,
    *,
    guard_corrected: bool = False,
) -> Decision:
    """Apply the rule. ``plate`` is the normalised plate to look up.

    A guard-corrected plate skips the format and confidence checks (a person typed it),
    but still needs an exact match with an active vehicle to become Allow.
    """
    if not plate or (read is None and not guard_corrected):
        return _check(UNREADABLE)
    if not guard_corrected:
        assert read is not None
        if read.format_valid is not True:
            return _check(INVALID_FORMAT)
        # Written so that a NaN or missing confidence also fails.
        if not (read.confidence >= confidence_threshold):
            return _check(LOW_CONFIDENCE)

    vehicle = registry.get_exact(plate)
    if vehicle is None:
        return _check(NOT_REGISTERED, "visitor")
    if vehicle.status == "blocked":
        return _check(BLOCKED, "registered", vehicle.id)
    if vehicle.status != "active":
        return _check(INACTIVE, "registered", vehicle.id)
    if vehicle.valid_until is not None and vehicle.valid_until < today:
        return _check(EXPIRED, "registered", vehicle.id)
    return Decision("allow", REGISTERED, "registered", vehicle.id)


def safe_decide(
    read: ReadFacts | None,
    plate: str | None,
    registry: Registry,
    confidence_threshold: float,
    today: date,
    *,
    guard_corrected: bool = False,
) -> Decision:
    """``decide`` that never raises: any error becomes Check ``SYSTEM_ERROR``."""
    try:
        return decide(
            read, plate, registry, confidence_threshold, today, guard_corrected=guard_corrected
        )
    except Exception:
        log.exception("Decision failed; falling back to Check")
        return system_error()


def system_error() -> Decision:
    return _check(SYSTEM_ERROR)
```
