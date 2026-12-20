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


def normalize_with_confidences(
    text: str, char_confidences: list[float]
) -> tuple[str, list[float] | None]:
    """``normalize`` that also keeps the per-character confidences aligned.

    Returns None for the confidences if they do not match the raw text one-to-one.
    """
    if len(char_confidences) != len(text):
        return normalize(text), None
    kept = [
        (ch, c)
        for ch, c in zip(text.upper(), char_confidences, strict=True)
        if ch.isascii() and ch.isalnum()
    ]
    plate = "".join(ch for ch, _ in kept)
    confs = [c for _, c in kept]
    if plate.startswith(_IND_PREFIX) and len(plate) > len(_IND_PREFIX):
        plate, confs = plate[len(_IND_PREFIX) :], confs[len(_IND_PREFIX) :]
    return plate, confs
