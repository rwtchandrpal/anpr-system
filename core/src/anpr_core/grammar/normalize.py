"""Turn raw OCR text into a plain plate string (PRD R-4)."""

import re

_NON_ALNUM = re.compile(r"[^A-Z0-9]")
_IND_PREFIX = "IND"


def normalize(text: str) -> str:
    """Uppercase, keep only A-Z and 0-9, and drop a leading ``IND``.

    Two-row plates must be passed top row first; the rows are simply joined
    (``"MH12\\nAB1234"`` becomes ``"MH12AB1234"``). No characters are corrected here.
    """
    cleaned = _NON_ALNUM.sub("", text.upper())
    if cleaned.startswith(_IND_PREFIX) and len(cleaned) > len(_IND_PREFIX):
        cleaned = cleaned[len(_IND_PREFIX) :]
    return cleaned
