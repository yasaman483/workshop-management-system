import os
import uuid
from pathlib import Path

import pytest

pytest.importorskip("psycopg")

from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url


BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture
def db_url(monkeypatch):
    """Create an isolated PostgreSQL database with the minimal migration test schema."""
    server_url = os.getenv("MIGRATION_TEST_DATABASE_URL")

    if not server_url:
        pytest.skip("MIGRATION_TEST_DATABASE_URL is not configured")

    name = f"migration_test_{uuid.uuid4().hex[:8]}"
    server = create_engine(server_url, isolation_level="AUTOCOMMIT")

    try:
        with server.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{name}"'))

        url = make_url(server_url).set(
            database=name
        ).render_as_string(hide_password=False)

        engine = create_engine(url)

        try:
            with engine.begin() as conn:
                conn.execute(text("""
                    CREATE TABLE user_account (
                        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
                    )
                """))

                conn.execute(text("""
                    CREATE TYPE vehicle_type AS ENUM (
                        'CAR', 'SUV', 'PICKUP', 'VAN', 'MOTORCYCLE', 'TRUCK'
                    )
                """))

                conn.execute(text("""
                    CREATE TABLE vehicle_brand (
                        id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                        name VARCHAR(60) NOT NULL UNIQUE
                    )
                """))

                conn.execute(text("""
                    CREATE TABLE vehicle_model (
                        id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                        brand_id INT NOT NULL REFERENCES vehicle_brand(id),
                        name VARCHAR(80) NOT NULL,
                        vehicle_type vehicle_type NOT NULL,
                        CONSTRAINT uq_model_brand_name UNIQUE (brand_id, name)
                    )
                """))

                conn.execute(text("""
                    CREATE TABLE vehicle (
                        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                        owner_id BIGINT NOT NULL REFERENCES user_account(id),
                        model_id INT NOT NULL REFERENCES vehicle_model(id)
                    )
                """))
        finally:
            engine.dispose()

        monkeypatch.setenv("DATABASE_URL", url)
        yield url

    finally:
        try:
            with server.connect() as conn:
                conn.execute(
                    text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
                )
        finally:
            server.dispose()


@pytest.fixture
def alembic_config():
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option(
        "script_location",
        str(BACKEND_DIR / "alembic"),
    )
    return config


@pytest.fixture
def table_names():
    def get_table_names(url):
        engine = create_engine(url)
        try:
            return set(inspect(engine).get_table_names())
        finally:
            engine.dispose()

    return get_table_names
