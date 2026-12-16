"""Geographic helpers for workshop suggestions (R2.1).

Distances are straight-line (great-circle) kilometres computed with the
Haversine formula. The Earth radius matches the SQL function ``haversine_km``
in database/init/01-schema.sql, so Python and SQL agree.
"""
import math
from decimal import Decimal

EARTH_RADIUS_KM = 6371.0088


def is_valid_coordinate(latitude, longitude) -> bool:
    """True when both values are finite numbers inside the valid lat/lng ranges."""
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError):
        return False
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        return False
    return (
        math.isfinite(lat)
        and math.isfinite(lon)
        and -90.0 <= lat <= 90.0
        and -180.0 <= lon <= 180.0
    )


def haversine_km(
    lat1: float | Decimal,
    lon1: float | Decimal,
    lat2: float | Decimal,
    lon2: float | Decimal,
) -> float:
    """Great-circle distance in kilometres between two valid coordinates."""
    if not (is_valid_coordinate(lat1, lon1) and is_valid_coordinate(lat2, lon2)):
        raise ValueError("Invalid coordinates")
    phi1, phi2 = math.radians(float(lat1)), math.radians(float(lat2))
    d_phi = phi2 - phi1
    d_lambda = math.radians(float(lon2) - float(lon1))
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))
