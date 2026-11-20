import os
import uuid
from pathlib import Path

import pytest

pytest.importorskip("psycopg")

from alembic import command  
from alembic.config import Config 
from sqlalchemy import create_engine, inspect, text  
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

SERVER_URL = os.getenv("MIGRATION_TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not SERVER_URL,
    reason="MIGRATION_TEST_DATABASE_URL is not set (a real PostgreSQL is needed)",
)

BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture
def db_url(monkeypatch):
    """a temporary database with a dummy user_account table; It will be deleted after the test."""
    name = f"migration_test_{uuid.uuid4().hex[:8]}"
    server = create_engine(SERVER_URL, isolation_level="AUTOCOMMIT")
    with server.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{name}"'))

    url = make_url(SERVER_URL).set(database=name).render_as_string(hide_password=False)
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text("CREATE TABLE user_account (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY)")
        )
    engine.dispose()

    monkeypatch.setenv("DATABASE_URL", url) 
    yield url

    with server.connect() as conn:
        conn.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    server.dispose()


def alembic_config() -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return config


def table_names(url) -> set[str]:
    engine = create_engine(url)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_upgrade_adds_only_refresh_token_table(db_url):
    command.upgrade(alembic_config(), "head")
    assert table_names(db_url) == {"user_account", "refresh_token", "alembic_version"}


def test_refresh_token_has_expected_columns(db_url):
    command.upgrade(alembic_config(), "head")
    engine = create_engine(db_url)
    columns = {c["name"] for c in inspect(engine).get_columns("refresh_token")}
    engine.dispose()
    assert columns == {"id", "jti", "user_id", "expires_at", "revoked_at", "created_at"}


def test_timestamps_are_timezone_aware(db_url):
    command.upgrade(alembic_config(), "head")
    engine = create_engine(db_url)
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT data_type FROM information_schema.columns "
                "WHERE table_name = 'refresh_token' "
                "AND column_name IN ('expires_at', 'revoked_at', 'created_at')"
            )
        ).all()
    engine.dispose()
    assert len(rows) == 3
    assert {row[0] for row in rows} == {"timestamp with time zone"}


def test_user_id_is_indexed(db_url):
    command.upgrade(alembic_config(), "head")
    engine = create_engine(db_url)
    indexes = inspect(engine).get_indexes("refresh_token")
    engine.dispose()
    assert any(index["column_names"] == ["user_id"] for index in indexes)


def test_jti_must_be_unique(db_url):
    command.upgrade(alembic_config(), "head")
    engine = create_engine(db_url)
    insert = text("INSERT INTO refresh_token (jti, user_id, expires_at) VALUES (:jti, :uid, now())")
    with engine.begin() as conn:
        user_id = conn.execute(text("INSERT INTO user_account DEFAULT VALUES RETURNING id")).scalar_one()
        conn.execute(insert, {"jti": "a" * 32, "uid": user_id})
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(insert, {"jti": "a" * 32, "uid": user_id})
    engine.dispose()


def test_deleting_user_deletes_their_refresh_tokens(db_url):
    command.upgrade(alembic_config(), "head")
    engine = create_engine(db_url)
    with engine.begin() as conn:
        user_id = conn.execute(text("INSERT INTO user_account DEFAULT VALUES RETURNING id")).scalar_one()
        conn.execute(
            text("INSERT INTO refresh_token (jti, user_id, expires_at) VALUES (:jti, :uid, now())"),
            {"jti": "b" * 32, "uid": user_id},
        )
        conn.execute(text("DELETE FROM user_account WHERE id = :uid"), {"uid": user_id})
        remaining = conn.execute(text("SELECT count(*) FROM refresh_token")).scalar_one()
    engine.dispose()
    assert remaining == 0


def test_downgrade_removes_only_refresh_token(db_url):
    config = alembic_config()
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    assert table_names(db_url) == {"user_account", "alembic_version"}


def test_upgrade_downgrade_upgrade_works(db_url):
    config = alembic_config()
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    assert "refresh_token" in table_names(db_url)