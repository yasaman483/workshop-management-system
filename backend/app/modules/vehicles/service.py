from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.modules.bookings.models import Appointment
from app.modules.workshops.models import TimeSlot, Workshop
from app.modules.vehicles.models import (
    Vehicle,
    VehicleBrand,
    VehicleModel,
)
from app.modules.vehicles.schemas import VehicleCreate, VehicleUpdate
from app.modules.vehicles.validators import validate_iranian_plate


class VehicleNotFoundError(Exception):
    pass


class VehicleModelNotFoundError(Exception):
    pass


class VehicleBrandNotFoundError(Exception):
    pass


class DuplicateVehiclePlateError(Exception):
    pass


def _vehicle_query():
    return select(Vehicle).options(
        joinedload(Vehicle.model).joinedload(VehicleModel.brand)
    )


def _get_owned_vehicle(
    db: Session,
    vehicle_id: int,
    owner_id: int,
) -> Vehicle:
    vehicle = db.scalar(
        _vehicle_query().where(
            Vehicle.id == vehicle_id,
            Vehicle.owner_id == owner_id,
            Vehicle.deleted_at.is_(None),
        )
    )

    if vehicle is None:
        raise VehicleNotFoundError()

    return vehicle


def _ensure_model_exists(db: Session, model_id: int) -> None:
    if db.get(VehicleModel, model_id) is None:
        raise VehicleModelNotFoundError()


def _plate_number(
    plate_left: str,
    plate_letter: str,
    plate_serial: str,
    plate_region: str,
) -> str:
    return f"{plate_left}{plate_letter}{plate_serial}-{plate_region}"


def _raise_if_duplicate_plate(
    db: Session,
    plate_number: str,
    exclude_vehicle_id: int | None = None,
) -> None:
    statement = select(Vehicle.id).where(
        Vehicle.plate_number == plate_number,
        Vehicle.deleted_at.is_(None),
    )

    if exclude_vehicle_id is not None:
        statement = statement.where(Vehicle.id != exclude_vehicle_id)

    duplicate_id = db.scalar(statement.limit(1))

    if duplicate_id is not None:
        raise DuplicateVehiclePlateError()


def _commit_vehicle(
    db: Session,
    vehicle: Vehicle,
    expected_plate_number: str,
    exclude_vehicle_id: int | None = None,
) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        _raise_if_duplicate_plate(
            db,
            expected_plate_number,
            exclude_vehicle_id,
        )
        raise

    db.refresh(vehicle)


def list_vehicles(db: Session, owner_id: int) -> list[Vehicle]:
    statement = (
        _vehicle_query()
        .where(
            Vehicle.owner_id == owner_id,
            Vehicle.deleted_at.is_(None),
        )
        .order_by(Vehicle.id)
    )

    return list(db.scalars(statement).unique().all())


def create_vehicle(
    db: Session,
    owner_id: int,
    data: VehicleCreate,
) -> Vehicle:
    _ensure_model_exists(db, data.model_id)

    plate_number = _plate_number(
        data.plate_left,
        data.plate_letter,
        data.plate_serial,
        data.plate_region,
    )

    _raise_if_duplicate_plate(db, plate_number)

    vehicle = Vehicle(
        owner_id=owner_id,
        model_id=data.model_id,
        plate_left=data.plate_left,
        plate_letter=data.plate_letter,
        plate_serial=data.plate_serial,
        plate_region=data.plate_region,
    )

    db.add(vehicle)
    _commit_vehicle(db, vehicle, plate_number)

    return db.scalar(
        _vehicle_query().where(Vehicle.id == vehicle.id)
    )


def get_vehicle(
    db: Session,
    vehicle_id: int,
    owner_id: int,
) -> Vehicle:
    return _get_owned_vehicle(db, vehicle_id, owner_id)


def update_vehicle(
    db: Session,
    vehicle_id: int,
    owner_id: int,
    data: VehicleUpdate,
) -> Vehicle:
    vehicle = _get_owned_vehicle(db, vehicle_id, owner_id)

    changes = data.model_dump(exclude_unset=True)

    if "model_id" in changes and changes["model_id"] is not None:
        _ensure_model_exists(db, changes["model_id"])
        vehicle.model_id = changes["model_id"]

    plate_fields = (
        "plate_left",
        "plate_letter",
        "plate_serial",
        "plate_region",
    )

    for field in plate_fields:
        if field in changes and changes[field] is not None:
            setattr(vehicle, field, changes[field])

    validate_iranian_plate(
        vehicle.plate_left,
        vehicle.plate_letter,
        vehicle.plate_serial,
        vehicle.plate_region,
    )

    expected_plate_number = _plate_number(
        vehicle.plate_left,
        vehicle.plate_letter,
        vehicle.plate_serial,
        vehicle.plate_region,
    )

    _raise_if_duplicate_plate(
        db,
        expected_plate_number,
        exclude_vehicle_id=vehicle.id,
    )
    _commit_vehicle(
        db,
        vehicle,
        expected_plate_number,
        exclude_vehicle_id=vehicle.id,
    )

    return db.scalar(
        _vehicle_query().where(Vehicle.id == vehicle.id)
    )


def delete_vehicle(
    db: Session,
    vehicle_id: int,
    owner_id: int,
) -> None:
    vehicle = _get_owned_vehicle(db, vehicle_id, owner_id)
    vehicle.deleted_at = datetime.now(timezone.utc)
    db.commit()


def list_vehicle_brands(db: Session) -> list[VehicleBrand]:
    statement = select(VehicleBrand).order_by(VehicleBrand.name)
    return list(db.scalars(statement).all())


def list_vehicle_models(
    db: Session,
    brand_id: int,
) -> list[VehicleModel]:
    if db.get(VehicleBrand, brand_id) is None:
        raise VehicleBrandNotFoundError()

    statement = (
        select(VehicleModel)
        .where(VehicleModel.brand_id == brand_id)
        .order_by(VehicleModel.name)
    )

    return list(db.scalars(statement).all())

def get_vehicle_appointment_history(
    db: Session,
    vehicle_id: int,
    owner_id: int,
) -> list[dict]:
    _get_owned_vehicle(db, vehicle_id, owner_id)

    statement = (
        select(
            Appointment.vehicle_id.label("vehicle_id"),
            Appointment.id.label("appointment_id"),
            Appointment.status.label("status"),
            Workshop.id.label("shop_id"),
            Workshop.name.label("shop_name"),
            TimeSlot.slot_date.label("slot_date"),
            TimeSlot.start_time.label("start_time"),
            TimeSlot.end_time.label("end_time"),
            Appointment.shop_note.label("shop_note"),
        )
        .join(TimeSlot, TimeSlot.id == Appointment.slot_id)
        .join(Workshop, Workshop.id == Appointment.shop_id)
        .where(Appointment.vehicle_id == vehicle_id)
        .order_by(
            TimeSlot.slot_date.desc(),
            TimeSlot.start_time.desc(),
            Appointment.id.desc(),
        )
    )

    return [
        dict(row)
        for row in db.execute(statement).mappings().all()
    ]
