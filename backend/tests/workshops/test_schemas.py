from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.modules.workshops.schemas import WorkshopCreate, WorkshopPatch, normalize_phone

BASE = dict(
    name='تعمیرگاه نمونه',
    phone='۰۲۱۱۲۳۴۵۶۷۸',
    city_id=1,
    address='خیابان آزادی، پلاک ۱۲',
    latitude=35.72,
    longitude=51.4,
)


@pytest.mark.parametrize(
    ('raw', 'expected'),
    [
        ('۰۲۱۱۲۳۴۵۶۷۸', '02112345678'),
        ('٠٩١٢٣٤٥٦٧٨٩', '09123456789'),
        ('+989123456789', '09123456789'),
        ('  +982188776655  ', '02188776655'),
    ],
)
def test_normalize_phone(raw, expected):
    obj = WorkshopCreate(**(BASE | {'phone': raw}))
    assert obj.phone == expected
    assert isinstance(normalize_phone(123), int)


@pytest.mark.parametrize(
    'bad',
    [
        {'latitude': 91},
        {'latitude': -90.000001},
        {'longitude': -181},
        {'longitude': 180.000001},
        {'latitude': float('nan')},
        {'longitude': float('inf')},
        {'latitude': 35.7, 'longitude': None},
        {'latitude': None, 'longitude': 51.4},
        {'address': '   '},
        {'name': ''},
        {'phone': '123'},
        {'phone': '19123456789'},
        {'manager_id': 2},
        {'city_id': 0},
        {'change_deadline_hours': -1},
        {'change_deadline_hours': 40000},
        {'specialty_ids': [0]},
        {'specialty_ids': list(range(1, 52))},
    ],
)
def test_invalid_create(bad):
    with pytest.raises(ValidationError):
        WorkshopCreate(**(BASE | bad))


def test_create_accepts_omitted_coordinates_and_rounds_leaflet_precision():
    geocoded = WorkshopCreate(
        name='نمونه',
        phone='02112345678',
        city_id=1,
        address='تهران، آزادی',
    )
    assert geocoded.latitude is None and geocoded.longitude is None

    leaflet = WorkshopCreate(
        **(BASE | {'latitude': 35.69973857729304, 'longitude': 51.33809700012207})
    )
    assert leaflet.latitude == Decimal('35.699739')
    assert leaflet.longitude == Decimal('51.338097')


@pytest.mark.parametrize(
    'bad',
    [
        {},
        {'city_id': None},
        {'latitude': 12},
        {'longitude': 50},
        {'name': None},
        {'phone': None},
        {'address': None},
        {'specialty_ids': None},
        {'change_deadline_hours': None},
        {'unknown_field': 1},
    ],
)
def test_invalid_patch(bad):
    with pytest.raises(ValidationError):
        WorkshopPatch(**bad)


def test_patch_allows_null_description_and_paired_coordinates():
    patch = WorkshopPatch(description=None, latitude=36.1234567, longitude=50.7654321)
    assert patch.description is None
    assert patch.latitude == Decimal('36.123457')
    assert patch.longitude == Decimal('50.765432')
