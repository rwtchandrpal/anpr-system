import pytest

from anpr_core.grammar import normalize


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("mh 12-ab.1234", "MH12AB1234"),
        ("IND MH12AB1234", "MH12AB1234"),
        ("ind\nKA 01\nMJ 2022", "KA01MJ2022"),
        ("MH 12\nAB 1234", "MH12AB1234"),  # two-row plate, top row first
        ("22 BH 1234 AA", "22BH1234AA"),
        ("", ""),
        ("IND", "IND"),  # nothing after the prefix: keep it so it fails validation
        ("MH12O1234", "MH12O1234"),  # look-alikes are not corrected here
    ],
)
def test_normalize(raw: str, expected: str):
    assert normalize(raw) == expected
