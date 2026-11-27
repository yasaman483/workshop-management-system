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
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib import request as url_request
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from fastapi import HTTPException
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload


from .models import City, Specialty, WorkshopSlotTemplate, WorkshopWorkingDay,\
    SlotStatus, TimeSlot, WorkshopHoliday
from .schemas import WeeklyScheduleUpdate, TimeSlotGenerationRequest, WorkshopHolidayCreate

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

def replace_weekly_schedule(
    db: Session,
    shop_id: int,
    payload: WeeklyScheduleUpdate,
) -> list[WorkshopWorkingDay]:
    """Replace a workshop's weekly working hours and recurring slot templates."""
    try:
        existing_slots = db.scalars(
            select(WorkshopSlotTemplate).where(
                WorkshopSlotTemplate.shop_id == shop_id
            )
        ).all()

        for slot in existing_slots:
            db.delete(slot)
        db.flush()

        existing_days = db.scalars(
            select(WorkshopWorkingDay).where(
                WorkshopWorkingDay.shop_id == shop_id
            )
        ).all()

        for day in existing_days:
            db.delete(day)
        db.flush()

        for day_data in payload.days:
            working_day = WorkshopWorkingDay(
                shop_id=shop_id,
                weekday=day_data.weekday,
                open_time=day_data.open_time,
                close_time=day_data.close_time,
            )
            db.add(working_day)
            db.flush()

            for slot_data in day_data.slots:
                db.add(
                    WorkshopSlotTemplate(
                        shop_id=shop_id,
                        weekday=day_data.weekday,
                        start_time=slot_data.start_time,
                        end_time=slot_data.end_time,
                        capacity=slot_data.capacity,
                    )
                )

        db.commit()
    except Exception:
        db.rollback()
        raise

    statement = (
        select(WorkshopWorkingDay)
        .where(WorkshopWorkingDay.shop_id == shop_id)
        .options(selectinload(WorkshopWorkingDay.slot_templates))
        .order_by(WorkshopWorkingDay.weekday)
    )
    return db.scalars(statement).all()

def generate_time_slots(
    db: Session,
    shop_id: int,
    payload: TimeSlotGenerationRequest,
) -> int:
    """Generate dated appointment slots from the workshop's active weekly templates."""
    try:
        result = db.execute(
            text(
                'SELECT fn_generate_time_slots('
                ':shop_id, :from_date, :to_date)'
            ),
            {
                'shop_id': shop_id,
                'from_date': payload.from_date,
                'to_date': payload.to_date,
            },
        )
        created_count = result.scalar_one()
        db.commit()
        return created_count
    except Exception:
        db.rollback()
        raise

def create_holiday(
    db: Session,
    shop_id: int,
    payload: WorkshopHolidayCreate,
) -> WorkshopHoliday:
    """Create a holiday before calendar slots are generated for its date."""
    existing_slot = db.scalar(
        select(TimeSlot.id)
        .where(
            TimeSlot.shop_id == shop_id,
            TimeSlot.slot_date == payload.holiday_date,
        )
        .limit(1)
    )
    if existing_slot is not None:
        raise HTTPException(
            409,
            'Cannot add a holiday after calendar slots were generated for this date',
        )

    holiday = WorkshopHoliday(
        shop_id=shop_id,
        holiday_date=payload.holiday_date,
        reason=payload.reason,
    )
    db.add(holiday)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'A holiday already exists for this date') from None

    db.refresh(holiday)
    return holiday


def list_holidays(db: Session, shop_id: int) -> list[WorkshopHoliday]:
    """Return a workshop's holidays ordered by date."""
    statement = (
        select(WorkshopHoliday)
        .where(WorkshopHoliday.shop_id == shop_id)
        .order_by(WorkshopHoliday.holiday_date)
    )
    return db.scalars(statement).all()


def delete_holiday(db: Session, shop_id: int, holiday_id: int) -> None:
    """Remove a holiday and reopen slots blocked because of that holiday."""
    holiday = db.scalar(
        select(WorkshopHoliday)
        .where(
            WorkshopHoliday.id == holiday_id,
            WorkshopHoliday.shop_id == shop_id,
        )
        .with_for_update()
    )
    if holiday is None:
        raise HTTPException(404, 'Holiday not found')

    try:
        db.execute(
            update(TimeSlot)
            .where(
                TimeSlot.shop_id == shop_id,
                TimeSlot.slot_date == holiday.holiday_date,
                TimeSlot.status == SlotStatus.BLOCKED,
                TimeSlot.blocked_reason == 'HOLIDAY',
            )
            .values(status=SlotStatus.OPEN, blocked_reason=None)
        )
        db.delete(holiday)
        db.commit()
    except Exception:
        db.rollback()
        raise

def list_public_slot_availability(
    db: Session,
    shop_id: int,
    from_date: date,
    to_date: date,
) -> list[dict]:
    """Return public slot availability without exposing booking counts."""
    statement = text(
        """
        SELECT
            availability.slot_id,
            availability.slot_date,
            availability.start_time,
            availability.end_time,
            CASE
                WHEN availability.remaining_capacity > 0 THEN 'OPEN'
                ELSE 'FULL'
            END AS availability
        FROM v_slot_availability AS availability
        JOIN workshop AS shop
            ON shop.id = availability.shop_id
        WHERE availability.shop_id = :shop_id
          AND shop.is_active IS TRUE
          AND availability.slot_date BETWEEN :from_date AND :to_date
          AND availability.status = 'OPEN'
        ORDER BY availability.slot_date, availability.start_time
        """
    )

    rows = db.execute(
        statement,
        {
            'shop_id': shop_id,
            'from_date': from_date,
            'to_date': to_date,
        },
    ).mappings().all()

    return [dict(row) for row in rows]