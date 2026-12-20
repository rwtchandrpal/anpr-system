import pytest

from anpr_core.grammar import is_valid, normalize, state_codes, validate


@pytest.mark.parametrize(
    "plate",
    [
        "MH12AB1234",
        "DL3CAB1234",  # Delhi: RTO digit + category letter + series
        "KA01MJ2022",
        "TN9A1",  # short number, one-letter series
        "GJ011234",  # no series letters
        "UA07A1234",  # legacy state code
        "TG09AB0001",
    ],
)
def test_valid_standard(plate: str):
    result = validate(plate)
    assert result.format_valid
    assert result.plate_format == "standard"


def test_standard_parts():
    assert validate("MH12AB1234").parts == {
        "state": "MH",
        "rto": "12",
        "series": "AB",
        "number": "1234",
    }


@pytest.mark.parametrize("plate", ["22BH1234AA", "21BH0001C"])
def test_valid_bh(plate: str):
    result = validate(plate)
    assert result.format_valid
    assert result.plate_format == "bh"


def test_bh_parts():
    assert validate("22BH1234AA").parts == {"year": "22", "number": "1234", "series": "AA"}


@pytest.mark.parametrize(
    "plate",
    [
        "",
        "IND",
        "XX12AB1234",  # unknown state code
        "MH12AB12345",  # number too long
        "MH123AB1234",  # RTO too long
        "MH12ABCD1234",  # series too long
        "MH12AB",  # no number
        "MHAB1234",  # no RTO
        "MH12O1234X",  # trailing letter
        "22BH1234IO",  # BH series may not use I or O
        "22BH123AA",  # BH number must be 4 digits
        "M H12AB1234",  # not normalised
    ],
)
def test_invalid(plate: str):
    result = validate(plate)
    assert not result.format_valid
    assert result.plate_format == "unknown"
    assert result.parts == {}


@pytest.mark.parametrize(
    ("raw", "valid"),
    [
        ("IND MH 12 AB 1234", True),
        ("MH 12\nAB 1234", True),  # two rows joined
        ("22 BH 1234 AA", True),
        ("MH 12 AB 12O4", False),  # O in a digit slot is not corrected in v1
    ],
)
def test_normalize_then_validate(raw: str, valid: bool):
    assert is_valid(normalize(raw)) is valid


def test_state_codes_loaded_from_data_file():
    codes = state_codes()
    assert codes["MH"] == "Maharashtra"
    assert "OR" in codes  # legacy codes are kept
    assert len(codes) >= 36
