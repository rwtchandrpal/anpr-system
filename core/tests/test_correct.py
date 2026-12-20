import pytest

from anpr_core.grammar import (
    correct,
    corrected_confidence,
    normalize_with_confidences,
)
from anpr_core.grammar.correct import CORRECTION_PENALTY, TO_DIGIT, TO_LETTER


def test_valid_plate_is_unchanged():
    result = correct("MH12AB1234")
    assert (result.plate, result.corrections, result.format_valid) == ("MH12AB1234", [], True)
    assert not result.changed


@pytest.mark.parametrize(("seen", "digit"), sorted(TO_DIGIT.items()))
def test_each_letter_lookalike_in_number_slot(seen: str, digit: str):
    plate = f"MH12AB12{digit}4"
    misread = f"MH12AB12{seen}4"
    result = correct(misread)
    assert result.plate == plate
    assert result.corrections == [f"pos9:{seen}->{digit}"]
    assert result.format_valid and result.plate_format == "standard"


@pytest.mark.parametrize(("seen", "letter"), sorted(TO_LETTER.items()))
def test_each_digit_lookalike_in_series_slot(seen: str, letter: str):
    plate = f"KA01M{letter}2022"
    misread = f"KA01M{seen}2022"
    result = correct(misread)
    assert result.plate == plate
    assert result.corrections == [f"pos6:{seen}->{letter}"]


def test_state_code_is_corrected():
    result = correct("0D02AB1234")  # 0 read for O in "OD" (Odisha)
    assert result.plate == "OD02AB1234"
    assert result.corrections == ["pos1:0->O"]


def test_rto_digit_is_corrected():
    assert correct("MHI2AB1234").plate == "MH12AB1234"


def test_bh_plate_is_corrected():
    result = correct("22BHI234AA")
    assert (result.plate, result.plate_format) == ("22BH1234AA", "bh")
    assert result.corrections == ["pos5:I->1"]


def test_bh_series_cannot_become_i_or_o():
    # A 0 in the series slot would have to become O, which BH plates never use.
    assert not correct("22BH12340A").format_valid


def test_two_corrections_allowed():
    result = correct("MH12AB1Z3S")
    assert result.plate == "MH12AB1235"
    assert len(result.corrections) == 2


class TestDoesNotOverCorrect:
    def test_more_than_two_corrections(self):
        result = correct("MHI2AB1Z3S")
        assert not result.format_valid and not result.changed
        assert result.plate == "MHI2AB1Z3S"

    def test_ambiguous_readings_are_left_alone(self):
        # Fits two different plates with one change each: don't guess.
        result = correct("GJ011Z34")
        assert result.ambiguous
        assert not result.format_valid and not result.changed

    def test_character_without_lookalike(self):
        assert not correct("MH12AB12X4").format_valid

    def test_unknown_state_code(self):
        assert not correct("XX12AB1Z34").format_valid

    def test_wrong_length(self):
        assert not correct("MH12AB123456").format_valid
        assert not correct("").format_valid

    def test_input_is_never_modified_when_invalid(self):
        assert correct("NOTAPLATE").plate == "NOTAPLATE"


def test_reading_that_already_fits_a_format_is_not_corrected():
    # MH 12 ABI 234 fits the (loose) standard format, so it is left as read. Only an exact
    # registry match can turn it into Allow, so this cannot cause a wrong Allow.
    result = correct("MH12ABI234", [0.9] * 10)
    assert result.plate == "MH12ABI234" and not result.changed and result.format_valid


def test_confidence_penalty():
    fix = correct("MH12AB1Z3S")
    assert corrected_confidence(0.95, fix) == pytest.approx(0.95 - 2 * CORRECTION_PENALTY)
    assert corrected_confidence(0.95, correct("MH12AB1234")) == 0.95
    assert corrected_confidence(0.05, fix) == 0.0


def test_normalize_keeps_confidences_aligned():
    plate, confs = normalize_with_confidences(
        "IND MH-12", [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    )
    assert plate == "MH12"
    assert confs == [0.5, 0.6, 0.8, 0.9]


def test_normalize_with_mismatched_confidences():
    plate, confs = normalize_with_confidences("MH12", [0.9])
    assert plate == "MH12" and confs is None
