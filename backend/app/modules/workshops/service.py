"""Workshop support services: city lookup and address geocoding (OpenStreetMap).

When a workshop is saved without explicit coordinates, the address is resolved
via Nominatim so latitude/longitude stored in `workshop` always match the
address and clients (Leaflet + OpenStreetMap) can show the point on the map.
A manager can skip geocoding entirely by sending latitude/longitude picked
directly from the map.
"""
import json
import os
import time as time_module
from decimal import Decimal, InvalidOperation
from urllib import request as url_request
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import City, Specialty

ENDPOINT = 'https://nominatim.openstreetmap.org/search'
MIN_INTERVAL_SECONDS = 1.0
_last_call_monotonic = 0.0
_cache: dict[tuple[str, str], tuple[Decimal, Decimal]] = {}


def check_specialties(db: Session, specialty_ids: list[int]) -> None:
    if not specialty_ids:
        return
    unique = set(specialty_ids)
    found = set(
        db.scalars(
            select(Specialty.id).where(Specialty.id.in_(unique), Specialty.is_active.is_(True))
        )
    )
    missing = unique - found
    if missing:
        raise HTTPException(400, f'Unknown specialty ids: {sorted(missing)}')


def city_name(db: Session, city_id: int) -> str:
    city = db.get(City, city_id)
    if city is None:
        raise HTTPException(400, f'Unknown city_id: {city_id}')
    return city.name


def _http_get_json(url: str, timeout: float):
    headers = {
        'User-Agent': os.environ.get('NOMINATIM_USER_AGENT', 'WorkshopManagement/1.0'),
        'Accept-Language': os.environ.get('NOMINATIM_LANGUAGE', 'fa,en'),
    }
    with url_request.urlopen(url_request.Request(url, headers=headers), timeout=timeout) as response:
        return json.loads(response.read().decode('utf-8'))


class _Session:
    """Thin wrapper over urlopen, swappable in unit tests."""

    def fetch(self, url: str, timeout: float):
        return _http_get_json(url, timeout)


_session = _Session()


def resolve_coordinates(city: str, address: str) -> tuple[Decimal, Decimal]:
    key = (city.strip(), address.strip())
    if key in _cache:
        return _cache[key]

    global _last_call_monotonic
    elapsed = time_module.monotonic() - _last_call_monotonic
    if elapsed < MIN_INTERVAL_SECONDS:
        time_module.sleep(MIN_INTERVAL_SECONDS - elapsed)

    query = f'{address}, {city}, ایران'
    url = f'{ENDPOINT}?{urlencode({"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "ir"})}'
    try:
        results = _session.fetch(url, timeout=float(os.environ.get('NOMINATIM_TIMEOUT', '10')))
        if not isinstance(results, list):
            raise ValueError('unexpected geocoder payload')
    except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError, OSError):
        raise HTTPException(503, 'Geocoding service is temporarily unavailable') from None
    finally:
        _last_call_monotonic = time_module.monotonic()

    if not results:
        raise HTTPException(422, 'Address could not be located on the map; set coordinates manually')
    try:
        first = results[0]
        latitude = round(Decimal(str(first['lat'])), 6)
        longitude = round(Decimal(str(first['lon'])), 6)
    except (KeyError, TypeError, ValueError, InvalidOperation):
        raise HTTPException(503, 'Geocoding service is temporarily unavailable') from None
    _cache[key] = (latitude, longitude)
    return latitude, longitude
