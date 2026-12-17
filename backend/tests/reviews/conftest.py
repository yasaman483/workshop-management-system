import pytest
from sqlalchemy import CheckConstraint, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def db_session():
    from app.db.base import Base
    import app.modules.auth.models
    import app.modules.vehicles.models
    import app.modules.workshops.models
    import app.modules.bookings.models
    import app.modules.reviews.models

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
        for table, constraint in removed:
            table.constraints.add(constraint)
        try:
            Base.metadata.drop_all(engine)
        finally:
            engine.dispose()

from datetime import date, time, timedelta
from itertools import count

import pytest

from app.modules.vehicles.models import VehicleBrand, VehicleModel, Vehicle
from app.modules.workshops.models import Province, City, Workshop, TimeSlot, SlotStatus
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.auth.models import UserRole

_brand_counter = count(1)
_workshop_counter = count(1)


@pytest.fixture
def create_brand(db_session):
    def _create(name=None):
        number = next(_brand_counter)
        brand = VehicleBrand(name=name or f"برند آزمایشی {number}")
        db_session.add(brand)
        db_session.commit()
        db_session.refresh(brand)
        return brand
    return _create


@pytest.fixture
def create_vehicle_model(db_session, create_brand):
    def _create(brand=None, name="پژو ۲۰۶", vehicle_type="CAR"):
        brand = brand or create_brand()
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
    def _create(
        owner=None,
        model=None,
        plate_left="12",
        plate_letter="الف",
        plate_serial="345",
        plate_region="67",
        deleted_at=None,
    ):
        owner = owner or create_user()
        model = model or create_vehicle_model()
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
    def _create():
        number = next(_workshop_counter)
        manager = create_user(phone=f"0912{next(_workshop_counter):07d}", role=UserRole.SHOP_MANAGER)
        province = Province(name=f"History Test Province {number}")
        db_session.add(province)
        db_session.flush()
        city = City(province_id=province.id, name=f"History Test City {number}")
        db_session.add(city)
        db_session.flush()

        workshop = Workshop(
            manager_id=manager.id,
            name=f"History Test Workshop {number}",
            phone=f"0211234{number:04d}",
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
def create_history_slot(db_session):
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
    def _create(
        vehicle,
        workshop,
        slot,
        status=AppointmentStatus.ATTENDED,
        shop_note="History test note",
    ):
        appointment = Appointment(
            customer_id=vehicle.owner_id,
            vehicle_id=vehicle.id,
            shop_id=workshop.id,
            slot_id=slot.id,
            status=status,
            shop_note=shop_note,
        )
        db_session.add(appointment)
        db_session.commit()
        db_session.refresh(appointment)
        return appointment
    return _create



@pytest.fixture
def postgres_engine():
    """Create an isolated PostgreSQL database for Reviews integration tests."""
    import os
    import uuid

    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url

    server_url = os.getenv("MIGRATION_TEST_DATABASE_URL")
    if not server_url:
        pytest.skip("MIGRATION_TEST_DATABASE_URL is not configured")

    name = f"reviews_test_{uuid.uuid4().hex[:8]}"
    server = create_engine(server_url, isolation_level="AUTOCOMMIT")
    engine = None

    try:
        with server.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{name}"'))

        test_url = make_url(server_url).set(database=name)
        engine = create_engine(test_url)

        statements = [
            """
            CREATE TYPE appointment_status AS ENUM (
                'BOOKED', 'ATTENDED', 'CANCELLED', 'NO_SHOW'
            )
            """,
            "CREATE TYPE review_target AS ENUM ('SHOP', 'CUSTOMER')",
            """
            CREATE TYPE report_status AS ENUM (
                'PENDING', 'UPHELD', 'DISMISSED'
            )
            """,
            """
            CREATE TABLE user_account (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
            )
            """,
            """
            CREATE TABLE workshop (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                manager_id BIGINT NOT NULL REFERENCES user_account(id)
            )
            """,
            """
            CREATE TABLE appointment (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                customer_id BIGINT NOT NULL REFERENCES user_account(id),
                shop_id BIGINT NOT NULL REFERENCES workshop(id),
                status appointment_status NOT NULL DEFAULT 'BOOKED'
            )
            """,
            """
            CREATE FUNCTION fn_set_updated_at()
            RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                NEW.updated_at := now();
                RETURN NEW;
            END;
            $$
            """,
            """
            CREATE TABLE review (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                appointment_id BIGINT NOT NULL REFERENCES appointment(id),
                reviewer_id BIGINT NOT NULL REFERENCES user_account(id),
                target_type review_target NOT NULL,
                rating SMALLINT NOT NULL,
                comment TEXT,
                is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                CONSTRAINT uq_review_once
                    UNIQUE (appointment_id, reviewer_id, target_type),
                CONSTRAINT ck_review_rating CHECK (rating BETWEEN 1 AND 5)
            )
            """,
            """
            CREATE INDEX idx_review_appointment
            ON review (appointment_id, target_type) WHERE NOT is_hidden
            """,
            """
            CREATE FUNCTION fn_guard_review()
            RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE
                a appointment%%ROWTYPE;
                v_manager BIGINT;
            BEGIN
                SELECT * INTO a FROM appointment WHERE id = NEW.appointment_id;

                IF a.status <> 'ATTENDED' THEN
                    RAISE EXCEPTION
                        'reviews are allowed only for attended appointments'
                        USING ERRCODE = 'CR010';
                END IF;

                IF NEW.target_type = 'SHOP' THEN
                    IF NEW.reviewer_id <> a.customer_id THEN
                        RAISE EXCEPTION
                            'only the customer of the appointment can review the shop'
                            USING ERRCODE = 'CR010';
                    END IF;
                ELSE
                    SELECT manager_id INTO v_manager
                    FROM workshop WHERE id = a.shop_id;

                    IF NEW.reviewer_id <> v_manager THEN
                        RAISE EXCEPTION
                            'only the manager of the shop can review the customer'
                            USING ERRCODE = 'CR010';
                    END IF;
                END IF;

                RETURN NEW;
            END;
            $$
            """,
            """
            CREATE TRIGGER trg_review_guard
            BEFORE INSERT OR UPDATE OF appointment_id, reviewer_id, target_type
            ON review FOR EACH ROW EXECUTE FUNCTION fn_guard_review()
            """,
            """
            CREATE TABLE review_report (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                review_id BIGINT NOT NULL REFERENCES review(id) ON DELETE CASCADE,
                reporter_id BIGINT NOT NULL REFERENCES user_account(id),
                reason TEXT NOT NULL,
                status report_status NOT NULL DEFAULT 'PENDING',
                resolved_by BIGINT REFERENCES user_account(id),
                resolved_at TIMESTAMPTZ,
                resolution_note TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                CONSTRAINT uq_report_once UNIQUE (review_id, reporter_id),
                CONSTRAINT ck_report_resolution CHECK (
                    (status = 'PENDING' AND resolved_at IS NULL AND resolved_by IS NULL)
                    OR
                    (status <> 'PENDING' AND resolved_at IS NOT NULL AND resolved_by IS NOT NULL)
                )
            )
            """,
            """
            CREATE INDEX idx_report_pending
            ON review_report (created_at) WHERE status = 'PENDING'
            """,
            """
            CREATE FUNCTION fn_hide_review_on_upheld()
            RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF NEW.status = 'UPHELD'
                   AND OLD.status IS DISTINCT FROM 'UPHELD' THEN
                    UPDATE review SET is_hidden = TRUE WHERE id = NEW.review_id;
                END IF;
                RETURN NEW;
            END;
            $$
            """,
            """
            CREATE TRIGGER trg_report_hide_review
            AFTER UPDATE OF status ON review_report
            FOR EACH ROW EXECUTE FUNCTION fn_hide_review_on_upheld()
            """,
            """
            CREATE TRIGGER trg_review_updated_at
            BEFORE UPDATE ON review
            FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at()
            """,
            """
            CREATE VIEW v_shop_rating AS
            SELECT a.shop_id,
                   round(avg(r.rating), 2) AS avg_rating,
                   count(*) AS rating_count
            FROM review r
            JOIN appointment a ON a.id = r.appointment_id
            WHERE r.target_type = 'SHOP' AND NOT r.is_hidden
            GROUP BY a.shop_id
            """,
        ]

        with engine.begin() as conn:
            for statement in statements:
                conn.exec_driver_sql(statement)

        yield engine

    finally:
        if engine is not None:
            engine.dispose()

        with server.connect() as conn:
            conn.execute(
                text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
            )
        server.dispose()
