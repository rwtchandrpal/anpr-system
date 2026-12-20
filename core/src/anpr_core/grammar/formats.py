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
