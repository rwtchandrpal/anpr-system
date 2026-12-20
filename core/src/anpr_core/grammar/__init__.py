"""Indian plate grammar: normalise and validate plate text (architecture §4.3)."""

from anpr_core.grammar.formats import FormatResult, is_valid, state_codes, validate
from anpr_core.grammar.normalize import normalize

__all__ = ["FormatResult", "is_valid", "normalize", "state_codes", "validate"]
