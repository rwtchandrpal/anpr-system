"""Grammar v2: position-aware look-alike correction (PRD R-5, architecture §4.3).

The plate is matched against the Indian formats slot by slot. A letter read in a digit slot
(or a digit in a letter slot) is swapped for its look-alike, e.g. ``O`` -> ``0`` in the number.
Every change is reported (``corrections``); nothing is corrected silently.

Safety rules (a wrong Allow is the worst error):

- At most ``MAX_CORRECTIONS`` changes per plate.
- If two equally good readings give different plates, nothing is corrected (ambiguous).
- Each correction lowers the read's confidence by ``CORRECTION_PENALTY``, so a heavily
  corrected read is more likely to fall below the threshold and become a Check.
"""

from dataclasses import dataclass, field

from anpr_core.grammar.formats import state_codes, validate
from anpr_core.types import PlateFormat

MAX_CORRECTIONS = 2
CORRECTION_PENALTY = 0.05

# Letter seen where a digit must be.
TO_DIGIT = {
    "O": "0",
    "D": "0",
    "Q": "0",
    "I": "1",
    "L": "1",
    "Z": "2",
    "S": "5",
    "G": "6",
    "B": "8",
}
# Digit seen where a letter must be.
TO_LETTER = {"0": "O", "1": "I", "2": "Z", "5": "S", "6": "G", "8": "B"}
_BH_SERIES_FORBIDDEN = {"I", "O"}

DIGIT, LETTER = "d", "l"


@dataclass(frozen=True)
class Correction:
    """Result of trying to fit a normalised plate to a known format."""

    plate: str
    """The plate after corrections (same as the input if nothing changed)."""
    corrections: list[str] = field(default_factory=list)
    """Changes made, e.g. ``["pos7:O->0"]`` (1-based position in the normalised plate)."""
    plate_format: PlateFormat = "unknown"
    format_valid: bool = False
    ambiguous: bool = False

    @property
    def changed(self) -> bool:
        return bool(self.corrections)


def _layouts(n: int) -> list[tuple[str, str]]:
    """Slot layouts of length ``n``: (pattern of d/l, format name)."""
    layouts = []
    if n in (9, 10):  # BH: YY BH NNNN X(X)
        layouts.append((DIGIT * 2 + LETTER * 2 + DIGIT * 4 + LETTER * (n - 8), "bh"))
    for rto in (2, 1):
        for number in (4, 3, 2, 1):
            series = n - 2 - rto - number
            if 0 <= series <= 3:
                layouts.append(
                    (LETTER * 2 + DIGIT * rto + LETTER * series + DIGIT * number, "standard")
                )
    return layouts


def _fit(plate: str, pattern: str) -> tuple[str, list[int]] | None:
    """Swap look-alikes so each character matches its slot type. None if impossible."""
    out, changed = [], []
    for i, (ch, slot) in enumerate(zip(plate, pattern, strict=True)):
        if slot == DIGIT and not ch.isdigit():
            if ch not in TO_DIGIT:
                return None
            ch = TO_DIGIT[ch]
            changed.append(i)
        elif slot == LETTER and not ch.isalpha():
            if ch not in TO_LETTER:
                return None
            ch = TO_LETTER[ch]
            changed.append(i)
        out.append(ch)
    return "".join(out), changed


def _valid_for(candidate: str, plate_format: str) -> bool:
    if plate_format == "bh":
        return candidate[2:4] == "BH" and not (set(candidate[8:]) & _BH_SERIES_FORBIDDEN)
    return candidate[:2] in state_codes()


def correct(plate: str, char_confidences: list[float] | None = None) -> Correction:
    """Fit a normalised plate to the Indian formats, correcting look-alikes by position.

    ``char_confidences`` (one per character of ``plate``) breaks ties: changing a character
    the OCR was unsure about is preferred over changing a confident one.
    """
    direct = validate(plate)
    if direct.format_valid:
        return Correction(plate, [], direct.plate_format, True)

    confs = char_confidences if char_confidences and len(char_confidences) == len(plate) else None
    candidates: list[tuple[tuple[int, float], str, list[int], str]] = []
    for pattern, plate_format in _layouts(len(plate)):
        fitted = _fit(plate, pattern)
        if fitted is None:
            continue
        candidate, changed = fitted
        if not changed or len(changed) > MAX_CORRECTIONS:
            continue
        if not _valid_for(candidate, plate_format) or not validate(candidate).format_valid:
            continue
        doubt = sum(confs[i] for i in changed) if confs else 0.0
        candidates.append(((len(changed), doubt), candidate, changed, plate_format))

    if not candidates:
        return Correction(plate)
    candidates.sort(key=lambda c: c[0])
    best_cost, best, changed, plate_format = candidates[0]
    rivals = {c[1] for c in candidates if c[0][0] == best_cost[0]}
    if len(rivals) > 1:
        return Correction(plate, ambiguous=True)
    edits = [f"pos{i + 1}:{plate[i]}->{best[i]}" for i in changed]
    return Correction(best, edits, validate(best).plate_format, True)


def corrected_confidence(confidence: float, correction: Correction) -> float:
    """Lower the read confidence for each correction made (never below 0)."""
    return max(0.0, confidence - CORRECTION_PENALTY * len(correction.corrections))
