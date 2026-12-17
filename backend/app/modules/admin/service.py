from app.modules.notifications.events import system_message
from sqlalchemy import update, func, select
from sqlalchemy.orm import Session

from app.modules.admin.exceptions import (
    CannotDeactivateSelfError,
    UserNotFoundError,
    WorkshopNotFoundError,
    SpecialtyInUseError,
    SpecialtyNameTakenError,
    SpecialtyNotFoundError,
    BrandInUseError,
    BrandNameTakenError,
    BrandNotFoundError,
    ModelInUseError,
    ModelNameTakenError,
    ModelNotFoundError, 
    CannotDeactivateFixedAdminError)
from app.modules.auth.models import RefreshToken, User
from app.modules.auth.service import utcnow

from app.modules.workshops.models import Workshop, Specialty, WorkshopSpecialty

from sqlalchemy.exc import IntegrityError

from app.modules.vehicles.models import (Vehicle, VehicleBrand, VehicleModel, VehicleType)

from app.modules.auth.fixed_admin import get_fixed_admin_phone


def _get_user_or_raise(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFoundError()
    return user


def deactivate_user(db: Session, *, actor: User, user_id: int) -> User:
    user = _get_user_or_raise(db, user_id)
    if user.id == actor.id:
        raise CannotDeactivateSelfError()

    if user.id == actor.id:
        raise CannotDeactivateSelfError()
    if user.phone == get_fixed_admin_phone():
        raise CannotDeactivateFixedAdminError()
    
    user.is_active = False
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    db.commit()
    db.refresh(user)
    return user


def activate_user(db: Session, *, user_id: int) -> User:
    user = _get_user_or_raise(db, user_id)
    user.is_active = True
    db.commit()
    db.refresh(user)
    return user


def _get_workshop_or_raise(db: Session, workshop_id: int) -> Workshop:
    shop = db.get(Workshop, workshop_id)
    if shop is None:
        raise WorkshopNotFoundError()
    return shop


def deactivate_workshop(db: Session, *, workshop_id: int, reason: str) -> Workshop:
    shop = _get_workshop_or_raise(db, workshop_id)
    if shop.is_active:
        shop.is_active = False
        shop.deactivated_at = utcnow()
        shop.deactivation_reason = reason
        system_message(db, shop.manager_id, "غیرفعال شدن تعمیرگاه", f"{shop.name} — {reason}")
        db.commit()
        db.refresh(shop)
    return shop


def activate_workshop(db: Session, *, workshop_id: int) -> Workshop:
    shop = _get_workshop_or_raise(db, workshop_id)
    if not shop.is_active:
        shop.is_active = True
        shop.deactivated_at = None
        shop.deactivation_reason = None
        system_message(db, shop.manager_id, "فعال شدن تعمیرگاه", shop.name)
        db.commit()
        db.refresh(shop)
    return shop


def _get_specialty_or_raise(db: Session, specialty_id: int) -> Specialty:
    specialty = db.get(Specialty, specialty_id)
    if specialty is None:
        raise SpecialtyNotFoundError()
    return specialty


def _name_is_taken(db: Session, name: str, *, exclude_id: int | None = None) -> bool:
    stmt = select(Specialty.id).where(Specialty.name == name)
    if exclude_id is not None:
        stmt = stmt.where(Specialty.id != exclude_id)
    return db.scalar(stmt) is not None


def list_specialties(db: Session, *, is_active: bool | None = None) -> list[Specialty]:
    stmt = select(Specialty).order_by(Specialty.id)
    if is_active is not None:
        stmt = stmt.where(Specialty.is_active == is_active)
    return list(db.scalars(stmt).all())


def create_specialty(db: Session, *, name: str) -> Specialty:
    if _name_is_taken(db, name):
        raise SpecialtyNameTakenError()

    specialty = Specialty(name=name, is_active=True)
    db.add(specialty)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise SpecialtyNameTakenError() from None
    db.refresh(specialty)
    return specialty


def update_specialty(
    db: Session,
    *,
    specialty_id: int,
    name: str | None = None,
    is_active: bool | None = None,
) -> Specialty:
    specialty = _get_specialty_or_raise(db, specialty_id)

    if name is not None and name != specialty.name:
        if _name_is_taken(db, name, exclude_id=specialty.id):
            raise SpecialtyNameTakenError()
        specialty.name = name
    if is_active is not None:
        specialty.is_active = is_active

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise SpecialtyNameTakenError() from None
    db.refresh(specialty)
    return specialty


def delete_specialty(db: Session, *, specialty_id: int) -> None:
    specialty = _get_specialty_or_raise(db, specialty_id)

    used_by = db.scalar(
        select(func.count())
        .select_from(WorkshopSpecialty)
        .where(WorkshopSpecialty.specialty_id == specialty.id)
    )
    if used_by:
        raise SpecialtyInUseError()

    db.delete(specialty)
    db.commit()

def _get_brand_or_raise(db: Session, brand_id: int) -> VehicleBrand:
    brand = db.get(VehicleBrand, brand_id)
    if brand is None:
        raise BrandNotFoundError()
    return brand


def create_brand(db: Session, *, name: str) -> VehicleBrand:
    if db.scalar(select(VehicleBrand.id).where(VehicleBrand.name == name)) is not None:
        raise BrandNameTakenError()

    brand = VehicleBrand(name=name)
    db.add(brand)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BrandNameTakenError() from None
    db.refresh(brand)
    return brand


def delete_brand(db: Session, *, brand_id: int) -> None:
    brand = _get_brand_or_raise(db, brand_id)

    model_count = db.scalar(
        select(func.count())
        .select_from(VehicleModel)
        .where(VehicleModel.brand_id == brand.id)
    )
    if model_count:
        raise BrandInUseError()

    db.delete(brand)
    db.commit()


def create_vehicle_model(
    db: Session, *, brand_id: int, name: str, vehicle_type: VehicleType
) -> VehicleModel:
    brand = _get_brand_or_raise(db, brand_id)

    duplicate = db.scalar(
        select(VehicleModel.id).where(
            VehicleModel.brand_id == brand.id, VehicleModel.name == name
        )
    )
    if duplicate is not None:
        raise ModelNameTakenError()

    model = VehicleModel(brand_id=brand.id, name=name, vehicle_type=vehicle_type)
    db.add(model)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ModelNameTakenError() from None
    db.refresh(model)
    return model


def delete_vehicle_model(db: Session, *, model_id: int) -> None:
    model = db.get(VehicleModel, model_id)
    if model is None:
        raise ModelNotFoundError()

    # Count soft-deleted vehicles too.
    vehicle_count = db.scalar(
        select(func.count()).select_from(Vehicle).where(Vehicle.model_id == model.id)
    )
    if vehicle_count:
        raise ModelInUseError()

    db.delete(model)
    db.commit()