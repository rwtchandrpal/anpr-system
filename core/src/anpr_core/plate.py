"""Plate text helpers. Grammar validation and correction (PRD R-4, R-5) go here."""

import re

_NON_ALNUM = re.compile(r"[^A-Z0-9]")


def normalize(text: str) -> str:
    """Uppercase, drop a leading 'IND' and remove everything except letters and digits."""
    cleaned = _NON_ALNUM.sub("", text.upper())
    if cleaned.startswith("IND") and len(cleaned) > 3:
        cleaned = cleaned[3:]
    return cleaned
