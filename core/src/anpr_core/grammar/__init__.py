"""Indian plate grammar: normalise and validate plate text (architecture §4.3)."""

from anpr_core.grammar.correct import Correction, correct, corrected_confidence
from anpr_core.grammar.formats import FormatResult, is_valid, state_codes, validate
from anpr_core.grammar.normalize import normalize, normalize_with_confidences

__all__ = [
    "Correction",
    "FormatResult",
    "correct",
    "corrected_confidence",
    "is_valid",
    "normalize",
    "normalize_with_confidences",
    "state_codes",
    "validate",
]
