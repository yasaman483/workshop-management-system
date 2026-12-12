import pytest

from alembic import command
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError



BASE_TABLES = {
    "user_account",
    "vehicle_brand",
    "vehicle_model",
    "vehicle",
    "alembic_version",
}


def test_upgrade_adds_only_refresh_token_table(db_url, alembic_config, table_names):
    command.upgrade(alembic_config, "0001_refresh_token")

    assert table_names(db_url) == BASE_TABLES | {"refresh_token"}


def test_refresh_token_has_expected_columns(db_url, alembic_config):
    command.upgrade(alembic_config, "0001_refresh_token")

    engine = create_engine(db_url)
    try:
        columns = {
            c["name"]
            for c in inspect(engine).get_columns("refresh_token")
        }
    finally:
        engine.dispose()

    assert columns == {
        "id", "jti", "user_id", "expires_at", "revoked_at", "created_at"
    }


def test_timestamps_are_timezone_aware(db_url, alembic_config):
    command.upgrade(alembic_config, "0001_refresh_token")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT data_type
                FROM information_schema.columns
                WHERE table_name = 'refresh_token'
                  AND column_name IN (
                      'expires_at', 'revoked_at', 'created_at'
                  )
            """)).all()
    finally:
        engine.dispose()

    assert len(rows) == 3
    assert {row[0] for row in rows} == {"timestamp with time zone"}


def test_user_id_is_indexed(db_url, alembic_config):
    command.upgrade(alembic_config, "0001_refresh_token")

    engine = create_engine(db_url)
    try:
        indexes = inspect(engine).get_indexes("refresh_token")
    finally:
        engine.dispose()

    assert any(index["column_names"] == ["user_id"] for index in indexes)


def test_jti_must_be_unique(db_url, alembic_config):
    command.upgrade(alembic_config, "0001_refresh_token")

    engine = create_engine(db_url)
    insert = text("""
        INSERT INTO refresh_token (jti, user_id, expires_at)
        VALUES (:jti, :uid, now())
    """)

    try:
        with engine.begin() as conn:
            user_id = conn.execute(
                text("INSERT INTO user_account DEFAULT VALUES RETURNING id")
            ).scalar_one()
            conn.execute(insert, {"jti": "a" * 32, "uid": user_id})

        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(insert, {"jti": "a" * 32, "uid": user_id})
    finally:
        engine.dispose()


def test_deleting_user_deletes_their_refresh_tokens(db_url, alembic_config):
    command.upgrade(alembic_config, "0001_refresh_token")

    engine = create_engine(db_url)
    try:
        with engine.begin() as conn:
            user_id = conn.execute(
                text("INSERT INTO user_account DEFAULT VALUES RETURNING id")
            ).scalar_one()

            conn.execute(
                text("""
                    INSERT INTO refresh_token (jti, user_id, expires_at)
                    VALUES (:jti, :uid, now())
                """),
                {"jti": "b" * 32, "uid": user_id},
            )

            conn.execute(
                text("DELETE FROM user_account WHERE id = :uid"),
                {"uid": user_id},
            )

            remaining = conn.execute(
                text("SELECT count(*) FROM refresh_token")
            ).scalar_one()
    finally:
        engine.dispose()

    assert remaining == 0


def test_downgrade_removes_only_refresh_token(db_url, alembic_config, table_names):
    command.upgrade(alembic_config, "0001_refresh_token")
    command.downgrade(alembic_config, "base")

    assert table_names(db_url) == BASE_TABLES


def test_upgrade_downgrade_upgrade_works(db_url, alembic_config, table_names):
    command.upgrade(alembic_config, "0001_refresh_token")
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "0001_refresh_token")

    assert "refresh_token" in table_names(db_url)
