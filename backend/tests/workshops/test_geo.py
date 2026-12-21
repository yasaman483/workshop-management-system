from decimal import Decimal

import pytest

from app.modules.workshops.geo import haversine_km, is_valid_coordinate

TEHRAN = (35.6892, 51.3890)
ISFAHAN = (32.6546, 51.6680)
MASHHAD = (36.2605, 59.6168)


def test_distance_to_self_is_zero():
    assert haversine_km(*TEHRAN, *TEHRAN) == 0


def test_known_city_distances():
    # Straight-line distances: Tehran-Isfahan ~340 km, Tehran-Mashhad ~740 km.
    assert haversine_km(*TEHRAN, *ISFAHAN) == pytest.approx(340, abs=10)
    assert haversine_km(*TEHRAN, *MASHHAD) == pytest.approx(740, abs=15)


def test_distance_is_symmetric():
    assert haversine_km(*TEHRAN, *ISFAHAN) == pytest.approx(haversine_km(*ISFAHAN, *TEHRAN))


def test_one_degree_of_latitude_and_antipodes():
    assert haversine_km(0, 0, 1, 0) == pytest.approx(111.195, abs=0.01)
    assert haversine_km(0, 0, 0, 180) == pytest.approx(20015.1, abs=0.5)


def test_decimal_inputs_match_floats():
    assert haversine_km(Decimal("35.689200"), Decimal("51.389000"), 32.6546, 51.668) == pytest.approx(
        haversine_km(*TEHRAN, *ISFAHAN)
    )


@pytest.mark.parametrize(
    "lat, lon",
    [(91, 0), (-91, 0), (0, 181), (0, -181), (float("nan"), 0), (0, float("inf")), (None, 1), ("x", 1), (True, 1)],
)
def test_invalid_coordinates_are_rejected(lat, lon):
    assert is_valid_coordinate(lat, lon) is False
    with pytest.raises(ValueError):
        haversine_km(lat, lon, 0, 0)


@pytest.mark.parametrize("lat, lon", [(0, 0), (90, 180), (-90, -180), ("35.7", "51.4"), (Decimal("35.7"), Decimal("51.4"))])
def test_valid_coordinates_are_accepted(lat, lon):
    assert is_valid_coordinate(lat, lon) is True
