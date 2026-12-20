import pytest

from anpr_core.types import TextRead
from anpr_core.vote import vote


def r(text: str, conf: float = 0.9, confs: list[float] | None = None) -> TextRead:
    return TextRead(text, conf, confs if confs is not None else [conf] * len(text))


def test_agreeing_reads_keep_confidence():
    result = vote([r("MH12AB1234"), r("MH12AB1234"), r("MH12AB1234")])
    assert result.text == "MH12AB1234"
    assert result.confidence == pytest.approx(0.9)
    assert (result.reads_used, result.reads_total) == (3, 3)


def test_majority_fixes_one_bad_character():
    result = vote([r("MH12AB1234"), r("MH12A81234"), r("MH12AB1234")])
    assert result.text == "MH12AB1234"
    # B won with 2 of 3 votes: confidence at that position is 1.8 / 3
    assert result.char_confidences[5] == pytest.approx(0.6)
    assert result.confidence == pytest.approx(0.6)


def test_confidence_beats_count_per_character():
    reads = [
        r("MH12AB1234", confs=[0.9] * 5 + [0.95] + [0.9] * 4),
        r("MH12A81234", confs=[0.9] * 5 + [0.3] + [0.9] * 4),
        r("MH12A81234", confs=[0.9] * 5 + [0.3] + [0.9] * 4),
    ]
    assert vote(reads).text == "MH12AB1234"  # 0.95 > 0.3 + 0.3


def test_mixed_lengths_majority_length_wins():
    reads = [r("MH12AB1234"), r("MH12AB123"), r("MH12AB1234"), r("H12AB1234")]
    result = vote(reads)
    assert result.text == "MH12AB1234"
    assert (result.reads_used, result.reads_total) == (2, 4)


def test_length_tie_broken_by_total_confidence():
    result = vote([r("MH12AB123", 0.5), r("MH12AB1234", 0.95)])
    assert result.text == "MH12AB1234"


def test_reads_are_normalised_before_voting():
    result = vote([r("IND MH-12-AB-1234"), r("mh12ab1234")])
    assert result.text == "MH12AB1234" and result.reads_used == 2


def test_missing_char_confidences_use_read_confidence():
    result = vote([TextRead("KA01MJ2022", 0.7, []), TextRead("KA01MJ2022", 0.7, [])])
    assert result.confidence == pytest.approx(0.7)


def test_empty_reads():
    assert vote([]) is None
    assert vote([r(""), r("--")]) is None
    assert vote([r(""), r("MH12AB1234")]).reads_total == 1


def test_single_read_is_unchanged():
    result = vote([r("22BH1234AA", 0.8)])
    assert (result.text, result.confidence, result.reads_used) == ("22BH1234AA", 0.8, 1)
