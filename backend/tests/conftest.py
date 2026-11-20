import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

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


DATABASE_URL = os.getenv("DATABASE_URL") or _default_database_url()


@pytest.fixture(scope="session")
def engine() -> Engine:
    eng = create_engine(DATABASE_URL, pool_pre_ping=True)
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