import os

# Captured before the SQLite fallback below so the PostgreSQL fixtures can tell
# "the caller configured a database" apart from "nothing was configured".
_PRECONFIGURED_DATABASE_URL = os.environ.get("DATABASE_URL")

os.environ.setdefault("DATABASE_URL", "sqlite://")

import itertools
from pathlib import Path
from typing import Callable, Iterator, Optional

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager

# Project root: workshop-management-system/
ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


def _default_database_url() -> str:
    """Build a host-side URL for the Docker-published Postgres port."""
    user = os.getenv("POSTGRES_USER", "workshop_user")
    password = os.getenv("POSTGRES_PASSWORD", "change_this_password")
    db = os.getenv("POSTGRES_DB", "workshop_db")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5433")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db}"


def _postgres_url() -> str:
    """Postgres instance the branch's real-database tests run against."""
    return _PRECONFIGURED_DATABASE_URL or _default_database_url()


# ---------------------------------------------------------------------------
# Real PostgreSQL — fixtures for tests/db (workshop schema)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def engine() -> Engine:
    eng = create_engine(_postgres_url(), pool_pre_ping=True)
    # Fail fast if the database is unreachable.
    with eng.connect() as conn:
        conn.execute(text("SELECT 1"))
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine: Engine) -> Session:
    """Run each test inside a transaction and roll it back afterward."""
    connection = engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(bind=connection, autoflush=False, autocommit=False)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@contextmanager
def _without_postgres_only_checks(metadata):
    """SQLite cannot create CHECKs that use INTERVAL; hide them while creating tables."""
    from sqlalchemy import CheckConstraint

    removed = []
    for table in metadata.tables.values():
        for constraint in list(table.constraints):
            if (
                isinstance(constraint, CheckConstraint)
                and "INTERVAL" in str(constraint.sqltext).upper()
            ):
                table.constraints.remove(constraint)
                removed.append((table, constraint))
    try:
        yield
    finally:
        for table, constraint in removed:
            table.constraints.add(constraint)


@pytest.fixture
def valid_user_data():
    return {
        "first_name": "علی",
        "last_name": "رضایی",
        "phone": "09121234567",
        "password": "Passw0rd1",
    }


@pytest.fixture
def db_session():
    from app.db.base import Base
    import app.modules.auth.models  # noqa: F401
    import app.modules.vehicles.models  # noqa: F401
    import app.modules.workshops.models  # noqa: F401

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with _without_postgres_only_checks(Base.metadata):
        Base.metadata.create_all(engine)

    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


# ---------------------------------------------------------------------------
# Asserting that the database *rejects* something
# ---------------------------------------------------------------------------

def sqlstate_of(exc: DBAPIError) -> Optional[str]:
    """Extract the PostgreSQL SQLSTATE from a wrapped DBAPI exception."""
    orig = getattr(exc, "orig", None)
    for attr in ("sqlstate", "pgcode"):
        state = getattr(orig, attr, None)
        if state:
            return str(state)
    return None


@contextmanager
def expect_db_error(
    db: Session,
    sqlstate: Optional[str] = None,
    contains: Optional[str] = None,
) -> Iterator[None]:
    """Assert that the statements inside the block are rejected by PostgreSQL.

    Uses a SAVEPOINT so the surrounding test transaction survives the error and
    the session stays usable afterwards.

    Args:
        sqlstate: expected SQLSTATE, e.g. '23514' (check violation),
            '23505' (unique violation), '23503' (foreign key violation),
            '23P01' (exclusion violation) or 'CR020' (custom raise).
        contains: substring expected in the error message.
    """
    savepoint = db.begin_nested()
    try:
        yield
    except DBAPIError as exc:
        savepoint.rollback()
        state = sqlstate_of(exc)
        if sqlstate is not None:
            assert state == sqlstate, (
                f"expected SQLSTATE {sqlstate!r}, got {state!r}: {exc.orig}"
            )
        if contains is not None:
            assert contains in str(exc.orig), (
                f"expected {contains!r} in error message, got: {exc.orig}"
            )
    else:
        savepoint.rollback()
        pytest.fail(
            f"expected the database to reject this operation "
            f"(sqlstate={sqlstate!r}), but it succeeded"
        )


@pytest.fixture
def expect_error(db: Session) -> Callable[..., object]:
    """Fixture form of :func:`expect_db_error`.

    Usage::

        with expect_error(sqlstate="23514"):
            ...
    """

    def _expect(sqlstate: Optional[str] = None, contains: Optional[str] = None):
        return expect_db_error(db, sqlstate=sqlstate, contains=contains)

    return _expect


# ---------------------------------------------------------------------------
# Factory fixtures — build the minimum graph a workshop needs
# ---------------------------------------------------------------------------

@pytest.fixture
def phone_seq() -> Iterator[int]:
    """Guarantee unique phone numbers inside a single test."""
    return itertools.count(1)


@pytest.fixture
def make_province(db: Session) -> Callable[[str], int]:
    def _make(name: str = "تهران") -> int:
        return db.execute(
            text("INSERT INTO province (name) VALUES (:name) RETURNING id"),
            {"name": name},
        ).scalar_one()

    return _make


@pytest.fixture
def make_city(db: Session) -> Callable[..., int]:
    def _make(province_id: int, name: str = "تهران") -> int:
        return db.execute(
            text(
                "INSERT INTO city (province_id, name) VALUES (:province_id, :name) "
                "RETURNING id"
            ),
            {"province_id": province_id, "name": name},
        ).scalar_one()

    return _make


@pytest.fixture
def make_user(db: Session, phone_seq: Iterator[int]) -> Callable[..., int]:
    def _make(
        role: str = "SHOP_MANAGER",
        first_name: str = "Ali",
        last_name: str = "Manager",
        phone: Optional[str] = None,
        is_active: bool = True,
    ) -> int:
        phone = phone or f"0912{next(phone_seq):07d}"
        return db.execute(
            text(
                """
                INSERT INTO user_account
                    (first_name, last_name, phone, password_hash, role, is_active)
                VALUES (:first_name, :last_name, :phone, 'hash', :role, :is_active)
                RETURNING id
                """
            ),
            {
                "first_name": first_name,
                "last_name": last_name,
                "phone": phone,
                "role": role,
                "is_active": is_active,
            },
        ).scalar_one()

    return _make


@pytest.fixture
def make_workshop(db: Session) -> Callable[..., int]:
    def _make(
        manager_id: int,
        city_id: int,
        name: str = "تعمیرگاه تست",
        phone: str = "02112345678",
        address: str = "خیابان تست",
        latitude: float = 35.689200,
        longitude: float = 51.389000,
        description: Optional[str] = None,
        change_deadline_hours: int = 12,
        is_active: bool = True,
        deactivated_at: Optional[str] = None,
    ) -> int:
        return db.execute(
            text(
                """
                INSERT INTO workshop (
                    manager_id, name, phone, city_id, address,
                    latitude, longitude, description,
                    change_deadline_hours, is_active, deactivated_at
                )
                VALUES (
                    :manager_id, :name, :phone, :city_id, :address,
                    :latitude, :longitude, :description,
                    :change_deadline_hours, :is_active, :deactivated_at
                )
                RETURNING id
                """
            ),
            {
                "manager_id": manager_id,
                "name": name,
                "phone": phone,
                "city_id": city_id,
                "address": address,
                "latitude": latitude,
                "longitude": longitude,
                "description": description,
                "change_deadline_hours": change_deadline_hours,
                "is_active": is_active,
                "deactivated_at": deactivated_at,
            },
        ).scalar_one()

    return _make


@pytest.fixture
def make_specialty(db: Session) -> Callable[..., int]:
    def _make(name: str, is_active: bool = True) -> int:
        return db.execute(
            text(
                "INSERT INTO specialty (name, is_active) VALUES (:name, :is_active) "
                "RETURNING id"
            ),
            {"name": name, "is_active": is_active},
        ).scalar_one()

    return _make


@pytest.fixture
def make_working_day(db: Session) -> Callable[..., None]:
    def _make(
        shop_id: int,
        weekday: int,
        open_time: str = "08:00",
        close_time: str = "18:00",
    ) -> None:
        db.execute(
            text(
                """
                INSERT INTO workshop_working_day (shop_id, weekday, open_time, close_time)
                VALUES (:shop_id, :weekday, :open_time, :close_time)
                """
            ),
            {
                "shop_id": shop_id,
                "weekday": weekday,
                "open_time": open_time,
                "close_time": close_time,
            },
        )

    return _make


@pytest.fixture
def make_template(db: Session) -> Callable[..., int]:
    def _make(
        shop_id: int,
        weekday: int,
        start_time: str,
        end_time: str,
        capacity: int = 2,
        is_active: bool = True,
    ) -> int:
        return db.execute(
            text(
                """
                INSERT INTO workshop_slot_template
                    (shop_id, weekday, start_time, end_time, capacity, is_active)
                VALUES (:shop_id, :weekday, :start_time, :end_time, :capacity, :is_active)
                RETURNING id
                """
            ),
            {
                "shop_id": shop_id,
                "weekday": weekday,
                "start_time": start_time,
                "end_time": end_time,
                "capacity": capacity,
                "is_active": is_active,
            },
        ).scalar_one()

    return _make


@pytest.fixture
def make_holiday(db: Session) -> Callable[..., int]:
    def _make(shop_id: int, holiday_date: str, reason: Optional[str] = None) -> int:
        return db.execute(
            text(
                """
                INSERT INTO workshop_holiday (shop_id, holiday_date, reason)
                VALUES (:shop_id, :holiday_date, :reason)
                RETURNING id
                """
            ),
            {"shop_id": shop_id, "holiday_date": holiday_date, "reason": reason},
        ).scalar_one()

    return _make


@pytest.fixture
def shop(db: Session, make_province, make_city, make_user, make_workshop) -> int:
    """A ready-to-use workshop with its province, city and manager."""
    province_id = make_province()
    city_id = make_city(province_id)
    manager_id = make_user(role="SHOP_MANAGER")
    return make_workshop(manager_id=manager_id, city_id=city_id)


@pytest.fixture
def seed_workshop(db: Session) -> int:
    """Insert minimal province/city/manager/workshop rows and return shop_id."""
    province_id = db.execute(
        text("INSERT INTO province (name) VALUES ('تهران') RETURNING id")
    ).scalar_one()

    city_id = db.execute(
        text(
            "INSERT INTO city (province_id, name) VALUES (:province_id, 'تهران') "
            "RETURNING id"
        ),
        {"province_id": province_id},
    ).scalar_one()

    manager_id = db.execute(
        text(
            """
            INSERT INTO user_account (first_name, last_name, phone, password_hash, role)
            VALUES ('Ali', 'Manager', '09121234567', 'hash', 'SHOP_MANAGER')
            RETURNING id
            """
        )
    ).scalar_one()

    shop_id = db.execute(
        text(
            """
            INSERT INTO workshop (
                manager_id, name, phone, city_id, address, latitude, longitude
            )
            VALUES (
                :manager_id, 'تعمیرگاه تست', '02112345678', :city_id,
                'خیابان تست', 35.689200, 51.389000
            )
            RETURNING id
            """
        ),
        {"manager_id": manager_id, "city_id": city_id},
    ).scalar_one()

    db.flush()
    return shop_id


@pytest.fixture
def create_user(db_session):
    from app.modules.auth.models import User, UserRole
    from app.core.security import hash_password

    def _create(
        phone="09121234567",
        password="Passw0rd1",
        role=UserRole.CUSTOMER,
        is_active=True,
        first_name="علی",
        last_name="رضایی",
    ):
        user = User(
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _create


@pytest.fixture
def client(db_session):
    from app.main import app
    from app.db.session import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()
