from anpr_core.plate import normalize


def test_normalize_strips_spaces_and_punctuation():
    assert normalize("mh 12-ab.1234") == "MH12AB1234"


def test_normalize_drops_ind_prefix():
    assert normalize("IND MH12AB1234") == "MH12AB1234"
