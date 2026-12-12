import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.testing.database_config import resolve_test_database_url
from tests.modules.vehicles.postgres_test_database import (
    build_temporary_database_url,
    generate_temporary_database_name,
)


@pytest.fixture
def db_session():
    from app.db.base import Base
    import app.modules.auth.models
    import app.modules.vehicles.models
    import app.modules.workshops.models
    import app.modules.bookings.models

    server_url = os.getenv("POSTGRES_TEST_SERVER_URL")

    if not server_url:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        removed_constraints = []
        from sqlalchemy import CheckConstraint

        for table in Base.metadata.tables.values():
            for constraint in list(table.constraints):
                if (
                    isinstance(constraint, CheckConstraint)
                    and "INTERVAL" in str(constraint.sqltext).upper()
                ):
                    table.constraints.remove(constraint)
                    removed_constraints.append((table, constraint))

        try:
            import app.modules.workshops.models  # noqa: F401
            from sqlalchemy import CheckConstraint

            # SQLite cannot create CHECKs that use INTERVAL (time_slot); hide them.
            removed = []
            for table in Base.metadata.tables.values():
                for c in list(table.constraints):
                    if isinstance(c, CheckConstraint) and "INTERVAL" in str(c.sqltext).upper():
                        table.constraints.remove(c)
                        removed.append((table, c))
            try:
                Base.metadata.create_all(engine)
            finally:
                for table, c in removed:
                    table.constraints.add(c)

            TestingSession = sessionmaker(
                bind=engine,
                autoflush=False,
                expire_on_commit=False,
            )

            session = TestingSession()
            try:
                yield session
            finally:
                session.close()
        finally:
            try:
                Base.metadata.drop_all(engine)
            finally:
                for table, constraint in removed_constraints:
                    table.constraints.add(constraint)
                engine.dispose()

        return

    database_name = generate_temporary_database_name()
    server_engine = create_engine(
        server_url,
        isolation_level="AUTOCOMMIT",
        pool_pre_ping=True,
    )

    database_created = False
    test_engine = None
    session = None

    try:
        with server_engine.connect() as connection:
            connection.execute(
                text(f'CREATE DATABASE "{database_name}"')
            )

        database_created = True

        test_url = build_temporary_database_url(
            server_url,
            database_name,
        )

        test_url = resolve_test_database_url(
            {
                "DATABASE_URL": os.getenv("DATABASE_URL", ""),
                "TEST_DATABASE_URL": test_url,
            }
        )

        test_engine = create_engine(
            test_url,
            pool_pre_ping=True,
        )

        Base.metadata.create_all(test_engine)

        TestingSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            expire_on_commit=False,
        )

        session = TestingSession()
        yield session

    finally:
        try:
            if session is not None:
                session.close()
        finally:
            try:
                if test_engine is not None:
                    test_engine.dispose()
            finally:
                try:
                    if database_created:
                        with server_engine.connect() as connection:
                            connection.execute(
                                text(
                                    f'DROP DATABASE "{database_name}" WITH (FORCE)'
                                )
                            )
                finally:
                    server_engine.dispose()


@pytest.fixture
def create_brand(db_session):
    from app.modules.vehicles.models import VehicleBrand

    counter = 0

    def _create(name=None):
        nonlocal counter
        counter += 1
        brand = VehicleBrand(
            name=name if name is not None else f"برند آزمایشی {counter}"
        )
        db_session.add(brand)
        db_session.commit()
        db_session.refresh(brand)
        return brand

    return _create


@pytest.fixture
def create_vehicle_model(db_session, create_brand):
    from app.modules.vehicles.models import VehicleModel

    def _create(brand=None, name="پژو ۲۰۶", vehicle_type="CAR"):
        if brand is None:
            brand = create_brand()

        model = VehicleModel(
            brand_id=brand.id,
            name=name,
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

    def _create(
        owner=None,
        model=None,
        plate_left="12",
        plate_letter="الف",
        plate_serial="345",
        plate_region="67",
        deleted_at=None,
    ):
        if owner is None:
            owner = create_user()

        if model is None:
            model = create_vehicle_model()

        vehicle = Vehicle(
            owner_id=owner.id,
            model_id=model.id,
            plate_left=plate_left,
            plate_letter=plate_letter,
            plate_serial=plate_serial,
            plate_region=plate_region,
            deleted_at=deleted_at,
        )
        db_session.add(vehicle)
        db_session.commit()
        db_session.refresh(vehicle)
        return vehicle

    return _create


@pytest.fixture
def create_history_workshop(db_session, create_user):
    from app.modules.auth.models import UserRole
    from app.modules.workshops.models import City, Province, Workshop

    def _create():
        manager = create_user(
            phone=f"0912{str(id(db_session))[-3:]}0001",
            role=UserRole.SHOP_MANAGER,
        )
        province = db_session.query(Province).first()
        if province is None:
            province = Province(name="History Test Province")
            db_session.add(province)
            db_session.flush()

        city = (
            db_session.query(City)
            .filter_by(name="History Test City", province_id=province.id)
            .first()
        )
        if city is None:
            city = City(name="History Test City", province_id=province.id)
            db_session.add(city)
            db_session.flush()

        workshop = Workshop(
            manager_id=manager.id,
            name="History Test Workshop",
            phone="02112345678",
            city_id=city.id,
            address="Tehran",
            latitude=35.7,
            longitude=51.4,
            is_active=True,
            change_deadline_hours=12,
        )
        db_session.add(workshop)
        db_session.commit()
        db_session.refresh(workshop)
        return workshop

    return _create


@pytest.fixture
def create_history_slot(db_session, create_history_workshop):
    from datetime import date, time, timedelta
    from app.modules.workshops.models import SlotStatus, TimeSlot

    def _create(workshop, days_ahead=3):
        slot = TimeSlot(
            shop_id=workshop.id,
            template_id=None,
            slot_date=date.today() + timedelta(days=days_ahead),
            start_time=time(8, 0),
            end_time=time(12, 0),
            capacity=5,
            status=SlotStatus.OPEN,
        )
        db_session.add(slot)
        db_session.commit()
        db_session.refresh(slot)
        return slot

    return _create


@pytest.fixture
def create_history_appointment(db_session):
    from datetime import datetime, timezone
    from app.modules.bookings.models import Appointment, AppointmentStatus

    def _create(vehicle, workshop, slot, status=AppointmentStatus.ATTENDED,
                shop_note="History test note"):
        appointment = Appointment(
            customer_id=vehicle.owner_id,
            vehicle_id=vehicle.id,
            shop_id=workshop.id,
            slot_id=slot.id,
            status=status,
            shop_note=shop_note,
            cancelled_at=(
                datetime.now(timezone.utc)
                if status == AppointmentStatus.CANCELLED
                else None
            ),
        )
        db_session.add(appointment)
        db_session.commit()
        db_session.refresh(appointment)
        return appointment

    return _create
