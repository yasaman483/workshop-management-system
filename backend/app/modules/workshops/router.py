from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import settings
from app.db.session import get_db
from app.modules.auth.dependencies import require_role
from app.modules.auth.models import User, UserRole
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import service, suggestions
from .models import City, Specialty, Workshop, WorkshopImage, WorkshopSpecialty, WorkshopWorkingDay
from .photos import clean_photo
from .schemas import CityOut, ImageInfo, SpecialtyOut, WorkshopCreate, WorkshopHolidayOut, \
      WorkshopOut, WorkshopPatch, WeeklyScheduleOut, WeeklyScheduleUpdate, \
      TimeSlotGenerationRequest, TimeSlotGenerationResult, WorkshopHolidayCreate, \
      WorkingDayOut, PublicSlotAvailability, ManagerAppointmentOut, AppointmentState, \
      Origin, SuggestedSlot, WorkshopSuggestion, WorkshopSuggestionResponse
from .storage import discard_photo, file_response, save_photo

router = APIRouter(prefix='/workshops', tags=['workshops'])
DB = Annotated[Session, Depends(get_db)]
Manager = Annotated[User, Depends(require_role(UserRole.SHOP_MANAGER))]


def owned(workshop_id: int, manager: Manager, db: DB) -> Workshop:
    shop = db.scalar(
        select(Workshop)
        .where(Workshop.id == workshop_id, Workshop.manager_id == manager.id)
        .with_for_update()
    )
    if shop is None:
        raise HTTPException(404, 'Workshop not found')
    return shop


Owned = Annotated[Workshop, Depends(owned)]


def _assign_specialties(db: DB, shop: Workshop, ids: list[int]) -> None:
    service.check_specialties(db, ids)
    target_ids = list(dict.fromkeys(ids))
    target_set = set(target_ids)
    kept = [link for link in shop.specialty_links if link.specialty_id in target_set]
    existing_ids = {link.specialty_id for link in kept}
    shop.specialty_links = kept + [
        WorkshopSpecialty(specialty_id=sid) for sid in target_ids if sid not in existing_ids
    ]


def _workshop_query():
    return select(Workshop).options(
        joinedload(Workshop.manager),
        selectinload(Workshop.images),
        selectinload(Workshop.specialty_links),
    )


def _coordinates(payload: WorkshopCreate, city_name: str) -> tuple:
    if payload.latitude is not None and payload.longitude is not None:
        return payload.latitude, payload.longitude
    return service.resolve_coordinates(city_name, payload.address)


@router.post('', response_model=WorkshopOut, status_code=201)
def create_workshop(payload: WorkshopCreate, manager: Manager, db: DB):
    """Register a new workshop owned by the authenticated shop manager."""
    city = service.city_name(db, payload.city_id)
    latitude, longitude = _coordinates(payload, city)
    shop = Workshop(
        manager_id=manager.id,
        latitude=latitude,
        longitude=longitude,
        **payload.model_dump(exclude={'latitude', 'longitude', 'specialty_ids'}),
    )
    if payload.specialty_ids:
        _assign_specialties(db, shop, payload.specialty_ids)
    db.add(shop)
    from app.modules.notifications.events import notify_admins
    db.flush()
    notify_admins(db, "ثبت تعمیرگاه", f"{shop.name} ({shop.id})")
    db.commit()
    return shop


@router.get('/cities', response_model=list[CityOut])
def list_cities(db: DB):
    """Return all available cities ordered by ID."""
    return db.scalars(select(City).order_by(City.id)).all()


@router.get('/specialties', response_model=list[SpecialtyOut])
def list_specialties(db: DB):
    """Return all active workshop specialties ordered by ID."""
    return db.scalars(
        select(Specialty).where(Specialty.is_active.is_(True)).order_by(Specialty.id)
    ).all()


@router.get('/mine', response_model=list[WorkshopOut])
def list_my_workshops(manager: Manager, db: DB):
    """Return all workshops managed by the authenticated shop manager."""
    stmt = _workshop_query().where(Workshop.manager_id == manager.id).order_by(Workshop.id)
    return db.scalars(stmt).all()


@router.get('', response_model=list[WorkshopOut])
def list_workshops(
    db: DB,
    q: str | None = Query(None, min_length=1, max_length=150),
    city_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    specialty_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    sort_by: Literal['id', 'name', 'city_id', 'city', 'specialty'] = Query('id'),
    sort_order: Literal['asc', 'desc'] = Query('asc'),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """List active workshops with optional name search, multi-city/specialty filters, sorting, and pagination."""
    stmt = _workshop_query().where(Workshop.is_active.is_(True))
    if q is not None:
        pattern = f'%{q.strip()}%'
        stmt = stmt.where(Workshop.name.ilike(pattern) |
            Workshop.city.has(City.name.ilike(pattern)) |
            Workshop.id.in_(select(WorkshopSpecialty.shop_id).join(Specialty)
                .where(Specialty.name.ilike(pattern), Specialty.is_active.is_(True))))
    if city_id:
        stmt = stmt.where(Workshop.city_id.in_(city_id))
    if specialty_id:
        stmt = stmt.where(
            Workshop.id.in_(
                select(WorkshopSpecialty.shop_id).where(
                    WorkshopSpecialty.specialty_id.in_(specialty_id)
                )
            )
        )
    city = select(City.name).where(City.id == Workshop.city_id).scalar_subquery()
    specialty = select(func.min(Specialty.name)).select_from(WorkshopSpecialty).join(Specialty).where(
        WorkshopSpecialty.shop_id == Workshop.id, Specialty.is_active.is_(True)).scalar_subquery()
    sort_col = {'id': Workshop.id, 'name': Workshop.name, 'city_id': Workshop.city_id,
                'city': city, 'specialty': specialty}[sort_by]
    order_expr = sort_col.desc() if sort_order == 'desc' else sort_col.asc()
    return db.scalars(stmt.order_by(order_expr, Workshop.id.asc()).offset(offset).limit(limit)).all()


@router.get('/suggestions', response_model=WorkshopSuggestionResponse)
def suggest_workshops(
    db: DB,
    latitude: float | None = Query(None, ge=-90, le=90, allow_inf_nan=False),
    longitude: float | None = Query(None, ge=-180, le=180, allow_inf_nan=False),
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    start_after: time | None = Query(None),
    start_before: time | None = Query(None),
    city_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    specialty_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    max_distance_km: float | None = Query(None, gt=0, le=20100, allow_inf_nan=False),
    max_slots: int = Query(5, ge=1, le=50),
    limit: int = Query(10, ge=1, le=50),
):
    """Suggest active workshops that can take a booking, nearest first (read-only).

    Send both latitude and longitude to rank by straight-line distance; without
    them workshops are ranked by earliest bookable slot and distance_km is null.
    The window defaults to today (Tehran) through the next 6 days and may span
    at most 31 days. Only open, not-yet-started slots inside working hours with
    remaining capacity are returned.
    """
    if (latitude is None) != (longitude is None):
        raise HTTPException(422, 'Send both latitude and longitude, or neither')
    if max_distance_km is not None and latitude is None:
        raise HTTPException(422, 'max_distance_km requires latitude and longitude')
    today = datetime.now(ZoneInfo('Asia/Tehran')).date()
    start = from_date or today
    end = to_date or start + timedelta(days=6)
    if end < start:
        raise HTTPException(422, 'to_date must be on or after from_date')
    if (end - start).days > 30:
        raise HTTPException(422, 'The requested date range cannot exceed 31 days')
    if start_after and start_before and start_before < start_after:
        raise HTTPException(422, 'start_before must be at or after start_after')

    origin = (latitude, longitude) if latitude is not None else None
    found = suggestions.suggest_workshops(
        db,
        origin=origin,
        from_date=start,
        to_date=end,
        city_ids=city_id,
        specialty_ids=specialty_id,
        max_distance_km=max_distance_km,
        start_after=start_after,
        start_before=start_before,
        limit=limit,
    )
    return WorkshopSuggestionResponse(
        origin=Origin(latitude=latitude, longitude=longitude) if origin else None,
        from_date=start,
        to_date=end,
        sorted_by='distance' if origin else 'earliest_availability',
        results=[
            WorkshopSuggestion(
                workshop=WorkshopOut.model_validate(item.workshop),
                distance_km=None if item.distance_km is None else round(item.distance_km, 2),
                available_slot_count=len(item.slots),
                available_slots=[
                    SuggestedSlot(
                        slot_id=slot.slot_id,
                        slot_date=slot.slot_date,
                        start_time=slot.start_time,
                        end_time=slot.end_time,
                        remaining_capacity=slot.remaining_capacity,
                    )
                    for slot in item.slots[:max_slots]
                ],
            )
            for item in found
        ],
    )


@router.get('/{workshop_id}', response_model=WorkshopOut)
def read_workshop(workshop_id: int, db: DB):
    """Return public details for a single workshop by ID."""
    shop = db.scalar(_workshop_query().where(Workshop.id == workshop_id))
    if shop is None:
        raise HTTPException(404, 'Workshop not found')
    return shop


@router.patch('/{workshop_id}', response_model=WorkshopOut)
def edit_workshop(payload: WorkshopPatch, shop: Owned, db: DB):
    """Partially update an owned workshop's details, specialties, or map location."""
    updates = payload.model_dump(exclude_unset=True)
    validated_city = service.city_name(db, updates['city_id']) if 'city_id' in updates else None
    location_changed = 'address' in updates or 'city_id' in updates
    if location_changed and 'latitude' not in updates:
        city = validated_city if validated_city is not None else service.city_name(db, shop.city_id)
        updates['latitude'], updates['longitude'] = service.resolve_coordinates(
            city, updates.get('address', shop.address)
        )
    if 'specialty_ids' in updates:
        _assign_specialties(db, shop, updates.pop('specialty_ids'))
    for field, value in updates.items():
        setattr(shop, field, value)
    db.commit()
    return shop


@router.post('/{workshop_id}/images', response_model=ImageInfo, status_code=201)
def upload_photo(shop: Owned, db: DB, file: UploadFile = File(...)):
    """Upload, sanitize, and attach a new photo to an owned workshop."""
    count = db.scalar(select(func.count(WorkshopImage.id)).where(WorkshopImage.shop_id == shop.id))
    if count >= settings.MAX_WORKSHOP_IMAGES:
        raise HTTPException(409, f'At most {settings.MAX_WORKSHOP_IMAGES} photos per workshop')
    max_sort = db.scalar(
        select(func.max(WorkshopImage.sort_order)).where(WorkshopImage.shop_id == shop.id)
    )
    has_cover = (
        db.scalar(
            select(WorkshopImage.id)
            .where(WorkshopImage.shop_id == shop.id, WorkshopImage.is_cover.is_(True))
            .limit(1)
        )
        is not None
    )
    file_path = save_photo(shop.id, clean_photo(file))
    photo = WorkshopImage(
        shop_id=shop.id,
        file_path=file_path,
        is_cover=not has_cover,
        sort_order=0 if max_sort is None else max_sort + 1,
    )
    db.add(photo)
    try:
        db.commit()
    except Exception:
        db.rollback()
        discard_photo(file_path)
        raise
    db.expire(shop, ['images'])
    return photo


@router.get('/{workshop_id}/images/{image_id}/content', responses={200: {'content': {'image/jpeg': {}}}}, response_class=Response)
def read_photo(workshop_id: int, image_id: int, db: DB):
    """Stream the JPEG binary content of a workshop photo."""
    path = db.scalar(
        select(WorkshopImage.file_path).where(
            WorkshopImage.shop_id == workshop_id, WorkshopImage.id == image_id
        )
    )
    if path is None:
        raise HTTPException(404, 'Image not found')
    return file_response(path)


@router.put('/{workshop_id}/images/{image_id}/cover', response_model=WorkshopOut)
def set_cover(image_id: int, shop: Owned, db: DB):
    """Set the specified photo as the cover image of an owned workshop."""
    target = db.scalar(select(WorkshopImage).where(WorkshopImage.shop_id == shop.id, WorkshopImage.id == image_id))
    if target is None:
        raise HTTPException(404, 'Image not found')
    for photo in shop.images:
        if photo.is_cover and photo.id != image_id:
            photo.is_cover = False
    db.flush()
    target.is_cover = True
    db.commit()
    return shop


@router.delete('/{workshop_id}/images/{image_id}', status_code=204, response_class=Response)
def delete_photo(image_id: int, shop: Owned, db: DB):
    """Delete a workshop photo and promote the next photo to cover if needed."""
    photo = db.scalar(select(WorkshopImage).where(WorkshopImage.shop_id == shop.id, WorkshopImage.id == image_id))
    if photo is None:
        raise HTTPException(404, 'Image not found')
    was_cover, path = photo.is_cover, photo.file_path
    db.delete(photo)
    db.flush()
    if was_cover:
        first = db.scalar(
            select(WorkshopImage)
            .where(WorkshopImage.shop_id == shop.id)
            .order_by(WorkshopImage.sort_order, WorkshopImage.id)
            .limit(1)
        )
        if first is not None:
            first.is_cover = True
    db.commit()
    discard_photo(path)
    db.expire(shop, ['images'])
    return Response(status_code=204)


@router.get('/{workshop_id}/schedule', response_model=WeeklyScheduleOut)
def read_schedule(shop: Owned, db: DB):
    """Return the recurring weekly schedule to the workshop's manager."""
    statement = (
        select(WorkshopWorkingDay)
        .where(WorkshopWorkingDay.shop_id == shop.id)
        .options(selectinload(WorkshopWorkingDay.slot_templates))
        .order_by(WorkshopWorkingDay.weekday)
    )
    days = db.scalars(statement).all()
    return {'days': days}

@router.put('/{workshop_id}/schedule', response_model=WeeklyScheduleOut)
def update_schedule(
    payload: WeeklyScheduleUpdate,
    shop: Owned,
    db: DB,
):
    """Replace the workshop's recurring weekly schedule."""
    days = service.replace_weekly_schedule(
        db=db,
        shop_id=shop.id,
        payload=payload,
    )
    return {'days': days}

@router.post('/{workshop_id}/slots/generate', response_model=TimeSlotGenerationResult)
def generate_slots(
    payload: TimeSlotGenerationRequest,
    shop: Owned,
    db: DB,
):
    """Generate calendar slots for the workshop within the requested date range."""
    created_count = service.generate_time_slots(
        db=db,
        shop_id=shop.id,
        payload=payload,
    )
    return TimeSlotGenerationResult(
        from_date=payload.from_date,
        to_date=payload.to_date,
        created_count=created_count,
    )


@router.post(
    '/{workshop_id}/holidays',
    response_model=WorkshopHolidayOut,
    status_code=201,
)
def create_holiday(
    payload: WorkshopHolidayCreate,
    shop: Owned,
    db: DB,
):
    """Create a holiday for the workshop."""
    return service.create_holiday(
        db=db,
        shop_id=shop.id,
        payload=payload,
    )


@router.get(
    '/{workshop_id}/holidays',
    response_model=list[WorkshopHolidayOut],
)
def read_holidays(shop: Owned, db: DB):
    """List the workshop's holidays for its manager."""
    return service.list_holidays(db=db, shop_id=shop.id)


@router.delete(
    '/{workshop_id}/holidays/{holiday_id}',
    status_code=204,
    response_class=Response,
)
def remove_holiday(
    holiday_id: int,
    shop: Owned,
    db: DB,
):
    """Delete a holiday and reopen its generated calendar slots."""
    service.delete_holiday(
        db=db,
        shop_id=shop.id,
        holiday_id=holiday_id,
    )
    return Response(status_code=204)

@router.get(
    '/{workshop_id}/availability',
    response_model=list[PublicSlotAvailability],
)
def read_public_availability(
    workshop_id: int,
    db: DB,
    from_date: date = Query(...),
    to_date: date = Query(...),
):
    """Return public open and full slots for a workshop within a date range."""
    if to_date < from_date:
        raise HTTPException(422, 'to_date must be on or after from_date')

    if (to_date - from_date).days > 30:
        raise HTTPException(422, 'The requested date range cannot exceed 31 days')

    return service.list_public_slot_availability(
        db=db,
        shop_id=workshop_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.get(
    '/{workshop_id}/appointments',
    response_model=list[ManagerAppointmentOut],
)
def read_workshop_appointments(
    shop: Owned,
    db: DB,
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    status: AppointmentState | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    """List the appointments booked at an owned workshop (manager only)."""
    if from_date and to_date and to_date < from_date:
        raise HTTPException(422, 'to_date must be on or after from_date')
    return service.list_workshop_appointments(
        db=db,
        shop_id=shop.id,
        from_date=from_date,
        to_date=to_date,
        status=status,
        offset=offset,
        limit=limit,
    )
