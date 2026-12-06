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
    from app.modules.workshops.models import City

    def _create(name="تهران"):
        city = City(name=name)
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