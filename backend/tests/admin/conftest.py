from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.core.security import create_access_token
from app.modules.auth.models import UserRole


@pytest.fixture
def admin_user(create_user):
    return create_user(phone="09120000001", role=UserRole.ADMIN)


@pytest.fixture
def manager_user(create_user):
    return create_user(phone="09120000002", role=UserRole.SHOP_MANAGER)


@pytest.fixture
def customer_user(create_user):
    return create_user(phone="09120000003", role=UserRole.CUSTOMER)


@pytest.fixture
def auth_header():
    def _header(user):
        role = getattr(user.role, "value", user.role)
        token = create_access_token(user.id, role)
        return {"Authorization": f"Bearer {token}"}

    return _header


@pytest.fixture
def create_city(db_session):
    from uuid import uuid4

    from app.modules.workshops.models import City, Province

    def _create(name="تهران"):
        province = Province(name=f"province-{uuid4().hex[:8]}")
        db_session.add(province)
        db_session.flush()
        city = City(name=name, province_id=province.id)
        db_session.add(city)
        db_session.commit()
        db_session.refresh(city)
        return city

    return _create


@pytest.fixture
def create_workshop(db_session, create_user, create_city):
    from app.modules.workshops.models import Workshop

    counter = 0

    def _create(manager=None, city=None, name=None, is_active=True):
        nonlocal counter
        counter += 1
        if manager is None:
            manager = create_user(
                phone=f"0913{counter:07d}", role=UserRole.SHOP_MANAGER
            )
        if city is None:
            city = create_city(name=f"شهر {counter}")

        shop = Workshop(
            manager_id=manager.id,
            name=name or f"تعمیرگاه {counter}",
            phone="02112345678",
            city_id=city.id,
            address="تهران، خیابان آزمایش",
            latitude=Decimal("35.700000"),
            longitude=Decimal("51.400000"),
            is_active=is_active,
            deactivated_at=None if is_active else datetime.now(timezone.utc),
            deactivation_reason=None if is_active else "دلیل قبلی",
        )
        db_session.add(shop)
        db_session.commit()
        db_session.refresh(shop)
        return shop

    return _create

@pytest.fixture
def create_specialty(db_session):
    from app.modules.workshops.models import Specialty

    counter = 0

    def _create(name=None, is_active=True):
        nonlocal counter
        counter += 1
        specialty = Specialty(
            name=name or f"تخصص آزمایشی {counter}", is_active=is_active
        )
        db_session.add(specialty)
        db_session.commit()
        db_session.refresh(specialty)
        return specialty

    return _create


@pytest.fixture
def link_specialty(db_session):
    from app.modules.workshops.models import WorkshopSpecialty

    def _link(workshop, specialty):
        link = WorkshopSpecialty(shop_id=workshop.id, specialty_id=specialty.id)
        db_session.add(link)
        db_session.commit()
        return link

    return _link

@pytest.fixture
def create_brand(db_session):
    from app.modules.vehicles.models import VehicleBrand

    counter = 0

    def _create(name=None):
        nonlocal counter
        counter += 1
        brand = VehicleBrand(name=name or f"برند آزمایشی {counter}")
        db_session.add(brand)
        db_session.commit()
        db_session.refresh(brand)
        return brand

    return _create


@pytest.fixture
def create_vehicle_model(db_session, create_brand):
    from app.modules.vehicles.models import VehicleModel, VehicleType

    counter = 0

    def _create(brand=None, name=None, vehicle_type=VehicleType.CAR):
        nonlocal counter
        counter += 1
        if brand is None:
            brand = create_brand()
        model = VehicleModel(
            brand_id=brand.id,
            name=name or f"مدل آزمایشی {counter}",
            vehicle_type=vehicle_type,
        )
        db_session.add(model)
        db_session.commit()
        db_session.refresh(model)
        return model

    return _create


@pytest.fixture
def create_vehicle(db_session, create_user, create_vehicle_model):
    from app.modules.vehicles.models import Vehicle

    counter = 0

    def _create(model=None, owner=None, deleted_at=None):
        nonlocal counter
        counter += 1
        if owner is None:
            owner = create_user(phone=f"0914{counter:07d}")
        if model is None:
            model = create_vehicle_model()
        vehicle = Vehicle(
            owner_id=owner.id,
            model_id=model.id,
            plate_left="12",
            plate_letter="الف",
            plate_serial=f"{counter:03d}",
            plate_region="67",
            deleted_at=deleted_at,
        )
        db_session.add(vehicle)
        db_session.commit()
        db_session.refresh(vehicle)
        return vehicle

    return _create