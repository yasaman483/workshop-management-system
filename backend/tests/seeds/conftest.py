import os
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

SCHEMA = Path(__file__).resolve().parents[3] / "database" / "init" / "01-schema.sql"


@pytest.fixture
def pg_session():
    """Session bound to a throw-away PostgreSQL database holding the real schema."""
    server_url = os.getenv("POSTGRES_TEST_SERVER_URL")
    if not server_url:
        pytest.skip("PostgreSQL test server is not configured")
    server = make_url(server_url)
    name = f"seed_test_{uuid.uuid4().hex[:12]}"
    admin = create_engine(server_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{name}"'))
    engine = create_engine(server.set(database=name).render_as_string(hide_password=False))
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql(
                SCHEMA.read_text(encoding="utf-8"),
                execution_options={"no_parameters": True},
            )
            from tests.feature_schema import apply_features
            apply_features(conn)
        session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
        try:
            yield session
        finally:
            session.close()
    finally:
        engine.dispose()
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        admin.dispose()
