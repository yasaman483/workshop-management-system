import pytest

from app.modules.vehicles.validators import validate_iranian_plate


@pytest.mark.parametrize(
    "plate",
    [
        ("12", "الف", "345", "67"),
        ("01", "ب", "001", "02"),
        ("99", "ی", "999", "99"),
        ("00", "پ", "000", "00"),
    ],
)
def test_valid_iranian_plates(plate):
    assert validate_iranian_plate(*plate) is None


@pytest.mark.parametrize(
    "plate",
    [
        ("1", "الف", "345", "67"),
        ("123", "الف", "345", "67"),
        ("AB", "الف", "345", "67"),
        ("۱۲", "الف", "345", "67"),
        ("12", "A", "345", "67"),
        ("12", "ء", "345", "67"),
        ("12", "ا", "345", "67"),
        ("12", "الفب", "345", "67"),
        ("12", "الف", "12", "67"),
        ("12", "الف", "1234", "67"),
        ("12", "الف", "۱۲۳", "67"),
        ("12", "الف", "345", "6"),
        ("12", "الف", "345", "678"),
        ("12", "الف", "345", "۶۷"),
    ],
)
def test_invalid_iranian_plates(plate):
    with pytest.raises(ValueError):
        validate_iranian_plate(*plate)
