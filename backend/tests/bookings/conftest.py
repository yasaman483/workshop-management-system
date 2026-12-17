from datetime import date, time, timedelta
from pathlib import Path

import pytest
from sqlalchemy import CheckConstraint, create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def db_session(request):
    import os
    import uuid
    from sqlalchemy import text
    from sqlalchemy.engine import make_url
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
        removed = []
        for table in Base.metadata.tables.values():
            for constraint in list(table.constraints):
                if (
                    isinstance(constraint, CheckConstraint)
                    and "INTERVAL" in str(constraint.sqltext).upper()
                ):
                    table.constraints.remove(constraint)
                    removed.append((table, constraint))
        try:
            Base.metadata.create_all(engine)
            TestingSession = sessionmaker(
                bind=engine, autoflush=False, expire_on_commit=False
            )
            session = TestingSession()
            try:
                yield session
            finally:
                session.close()
        finally:
            for table, constraint in removed:
                table.constraints.add(constraint)
            try:
                Base.metadata.drop_all(engine)
            finally:
                engine.dispose()
        return

    server = make_url(server_url)
    if server.get_backend_name() != "postgresql":
        raise ValueError("POSTGRES_TEST_SERVER_URL must use PostgreSQL.")

    database_name = f"booking_test_{uuid.uuid4().hex[:12]}"
    server_engine = create_engine(
        server_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True
    )
    test_engine = None
    session = None
    database_created = False

    try:
        with server_engine.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{database_name}"'))
        database_created = True

        test_url = server.set(database=database_name).render_as_string(
            hide_password=False
        )
        from app.testing.database_config import resolve_test_database_url
        test_url = resolve_test_database_url({
            "DATABASE_URL": os.getenv("DATABASE_URL", ""),
            "TEST_DATABASE_URL": test_url,
        })

        test_engine = create_engine(test_url, pool_pre_ping=True)

        schema_path = (
            Path(__file__).resolve().parents[3]
            / "database"
            / "init"
            / "01-schema.sql"
        )

        with test_engine.begin() as connection:
            # Preserve literal % operators and PL/pgSQL messages in the SQL file.
            # Psycopg must receive the script without a parameter mapping.
            connection.exec_driver_sql(
                schema_path.read_text(encoding="utf-8"),
                execution_options={"no_parameters": True},
            )

            from tests.feature_schema import apply_features
            if "postgres_http" not in request.fixturenames:
                apply_features(connection)

        TestingSession = sessionmaker(
            bind=test_engine, autoflush=False, expire_on_commit=False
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
                                text(f'DROP DATABASE "{database_name}" WITH (FORCE)')
                            )
                finally:
                    server_engine.dispose()


@pytest.fixture
def create_vehicle_model(db_session):
    from app.modules.vehicles.models import VehicleBrand, VehicleModel

    def _create():
        brand = VehicleBrand(name="???? ???????")
        db_session.add(brand)
        db_session.flush()

        model = VehicleModel(
            brand_id=brand.id,
            name="??? ???????",
            vehicle_type="CAR",
        )
        db_session.add(model)
        db_session.commit()
        db_session.refresh(model)
        return model

    return _create


@pytest.fixture
def create_vehicle(db_session, create_user, create_vehicle_model):
    from app.modules.vehicles.models import Vehicle

    def _create(owner=None, deleted_at=None):
        if owner is None:
            owner = create_user()

        vehicle = Vehicle(
            owner_id=owner.id,
            model_id=create_vehicle_model().id,
            plate_left="12",
            plate_letter="???",
            plate_serial="345",
            plate_region="67",
            deleted_at=deleted_at,
        )
        db_session.add(vehicle)
        db_session.commit()
        db_session.refresh(vehicle)
        return vehicle

    return _create


@pytest.fixture
def create_workshop(db_session, create_user):
    from app.modules.auth.models import UserRole
    from app.modules.workshops.models import City, Province, Workshop

    def _create(manager=None, is_active=True, change_deadline_hours=12):
        if manager is None:
            manager = create_user(
                phone="09120000001",
                role=UserRole.SHOP_MANAGER,
            )

        province = db_session.query(Province).first()
        if province is None:
            province = Province(name="Test Province")
            db_session.add(province)
            db_session.flush()

        city = (
            db_session.query(City)
            .filter_by(name="?????", province_id=province.id)
            .first()
        )
        if city is None:
            city = City(name="?????", province_id=province.id)
            db_session.add(city)
            db_session.flush()

        workshop = Workshop(
            manager_id=manager.id,
            name="???????? ???????",
            phone="02112345678",
            city_id=city.id,
            address="?????",
            latitude=35.7,
            longitude=51.4,
            is_active=is_active,
            change_deadline_hours=change_deadline_hours,
        )
        db_session.add(workshop)
        db_session.commit()
        db_session.refresh(workshop)
        return workshop

    return _create


@pytest.fixture
def create_slot(db_session, create_workshop):
    from app.modules.workshops.models import SlotStatus, TimeSlot

    def _create(
        workshop=None,
        slot_date=None,
        start_time=time(8, 0),
        end_time=time(12, 0),
        capacity=2,
        status=SlotStatus.OPEN,
        blocked_reason=None,
    ):
        if workshop is None:
            workshop = create_workshop()

        slot = TimeSlot(
            shop_id=workshop.id,
            template_id=None,
            slot_date=slot_date or date.today() + timedelta(days=3),
            start_time=start_time,
            end_time=end_time,
            capacity=capacity,
            status=status,
            blocked_reason=blocked_reason,
        )
        db_session.add(slot)
        db_session.commit()
        db_session.refresh(slot)
        return slot

    return _create


@pytest.fixture
def booking_context(db_session, create_user):
    from app.modules.auth.models import UserRole
    from app.modules.vehicles.models import (
        Vehicle,
        VehicleBrand,
        VehicleModel,
        VehicleType,
    )
    from app.modules.workshops.models import (
        City,
        Province,
        Workshop,
        TimeSlot,
        SlotStatus,
    )

    customer = create_user(phone="09121111111")
    manager = create_user(
        phone="09122222222",
        role=UserRole.SHOP_MANAGER,
    )

    brand = VehicleBrand(name="Booking Test Brand")
    db_session.add(brand)
    db_session.flush()

    model = VehicleModel(
        brand_id=brand.id,
        name="Booking Test Model",
        vehicle_type=VehicleType.CAR,
    )
    db_session.add(model)
    db_session.flush()

    vehicle = Vehicle(
        owner_id=customer.id,
        model_id=model.id,
        plate_left="12",
        plate_letter="الف",
        plate_serial="345",
        plate_region="67",
    )
    db_session.add(vehicle)

    province = Province(name="Booking Test Province")
    db_session.add(province)
    db_session.flush()

    city = City(name="Tehran", province_id=province.id)
    db_session.add(city)
    db_session.flush()

    workshop = Workshop(
        manager_id=manager.id,
        name="Booking Test Workshop",
        phone="02112345678",
        city_id=city.id,
        address="Tehran",
        latitude=35.7,
        longitude=51.4,
        is_active=True,
        change_deadline_hours=12,
    )
    db_session.add(workshop)
    db_session.flush()

    slot = TimeSlot(
        shop_id=workshop.id,
        template_id=None,
        slot_date=date.today() + timedelta(days=3),
        start_time=time(8, 0),
        end_time=time(12, 0),
        capacity=2,
        status=SlotStatus.OPEN,
    )
    db_session.add(slot)
    db_session.commit()

    db_session.refresh(vehicle)
    db_session.refresh(workshop)
    db_session.refresh(slot)

    def make_vehicle(serial):
        new_vehicle = Vehicle(
            owner_id=customer.id,
            model_id=model.id,
            plate_left="12",
            plate_letter="الف",
            plate_serial=serial,
            plate_region="67",
        )
        db_session.add(new_vehicle)
        db_session.commit()
        db_session.refresh(new_vehicle)
        return new_vehicle

    def make_slot(
        *,
        slot_date=None,
        capacity=2,
        status=SlotStatus.OPEN,
        workshop_id=None,
    ):
        new_slot = TimeSlot(
            shop_id=workshop_id or workshop.id,
            template_id=None,
            slot_date=slot_date or date.today() + timedelta(days=4),
            start_time=time(8, 0),
            end_time=time(12, 0),
            capacity=capacity,
            status=status,
        )
        db_session.add(new_slot)
        db_session.commit()
        db_session.refresh(new_slot)
        return new_slot

    return {
        "customer": customer,
        "manager": manager,
        "vehicle": vehicle,
        "workshop": workshop,
        "slot": slot,
        "make_vehicle": make_vehicle,
        "make_slot": make_slot,
    }


@pytest.fixture
def postgres_booking_context(db_session):
    """Seed committed data that satisfies the production SQL constraints."""
    engine = db_session.get_bind()
    with engine.begin() as connection:
        user_ids = []
        for phone, role in [
            ("09121111111", "CUSTOMER"),
            ("09122222222", "SHOP_MANAGER"),
        ]:
            user_ids.append(connection.execute(text("""
                INSERT INTO user_account
                    (first_name, last_name, phone, password_hash, role)
                VALUES ('Booking', 'Test', :phone, 'unused', :role)
                RETURNING id
            """), {"phone": phone, "role": role}).scalar_one())
        customer_id, manager_id = user_ids
        province_id = connection.execute(text("""
            INSERT INTO province (name) VALUES ('Test province') RETURNING id
        """)).scalar_one()
        city_id = connection.execute(text("""
            INSERT INTO city (province_id, name)
            VALUES (:province_id, 'Test city') RETURNING id
        """), {"province_id": province_id}).scalar_one()
        shop_id = connection.execute(text("""
            INSERT INTO workshop
                (manager_id, name, phone, city_id, address, latitude, longitude)
            VALUES
                (:manager_id, 'Test workshop', '02112345678', :city_id,
                 'Test address', 35.7, 51.4)
            RETURNING id
        """), {"manager_id": manager_id, "city_id": city_id}).scalar_one()
        brand_id = connection.execute(text("""
            INSERT INTO vehicle_brand (name) VALUES ('Test brand') RETURNING id
        """)).scalar_one()
        model_id = connection.execute(text("""
            INSERT INTO vehicle_model (brand_id, name, vehicle_type)
            VALUES (:brand_id, 'Test model', 'CAR') RETURNING id
        """), {"brand_id": brand_id}).scalar_one()
        vehicle_ids = [
            connection.execute(text("""
                INSERT INTO vehicle
                    (owner_id, model_id, plate_left, plate_letter,
                     plate_serial, plate_region)
                VALUES (:owner_id, :model_id, '12', 'ب', :serial, '67')
                RETURNING id
            """), {
                "owner_id": customer_id, "model_id": model_id, "serial": serial,
            }).scalar_one()
            for serial in ("345", "346")
        ]
        slot_ids = [
            connection.execute(text("""
                INSERT INTO time_slot
                    (shop_id, slot_date, start_time, end_time, capacity)
                VALUES (:shop_id,
                        (now() AT TIME ZONE 'Asia/Tehran')::date + :days,
                        '08:00', '12:00', 1)
                RETURNING id
            """), {"shop_id": shop_id, "days": days}).scalar_one()
            for days in (3, 4)
        ]
    return {
        "engine": engine,
        "customer_id": customer_id,
        "shop_id": shop_id,
        "vehicle_ids": vehicle_ids,
        "slot_ids": slot_ids,
    }
