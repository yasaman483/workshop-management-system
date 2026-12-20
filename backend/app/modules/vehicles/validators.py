import re


IRANIAN_PLATE_LETTERS = {
    "الف", "ب", "پ", "ت", "ث", "ج", "چ", "د",
    "ز", "س", "ش", "ص", "ط", "ع", "ف", "ق",
    "ک", "گ", "ل", "م", "ن", "و", "ه", "ی",
}


def validate_iranian_plate(
    plate_left: str,
    plate_letter: str,
    plate_serial: str,
    plate_region: str,
) -> None:
    if not re.fullmatch(r"[0-9]{2}", plate_left):
        raise ValueError("Plate left must contain exactly two English digits")

    if plate_letter not in IRANIAN_PLATE_LETTERS:
        raise ValueError("Invalid Iranian plate letter")

    if not re.fullmatch(r"[0-9]{3}", plate_serial):
        raise ValueError("Plate serial must contain exactly three English digits")

    if not re.fullmatch(r"[0-9]{2}", plate_region):
        raise ValueError("Plate region must contain exactly two English digits")
