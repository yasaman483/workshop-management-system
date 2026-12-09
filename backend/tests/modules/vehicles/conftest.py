import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.testing.database_config import resolve_test_database_url
from postgres_test_database import (
    build_temporary_database_url,
    generate_temporary_database_name,
)


@pytest.fixture
def db_session():
    from app.db.base import Base
    import app.modules.auth.models
    import app.modules.vehicles.models

    server_url = os.getenv("POSTGRES_TEST_SERVER_URL")

    if not server_url:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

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
