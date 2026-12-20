import pytest

from app.testing.database_config import resolve_test_database_url


def test_defaults_to_sqlite_when_test_database_is_not_configured():
    env = {}

    result = resolve_test_database_url(env)

    assert result == "sqlite://"


def test_uses_explicit_test_database_url():
    env = {
        "DATABASE_URL": "postgresql+psycopg://user:password@localhost:5433/workshop",
        "TEST_DATABASE_URL": "postgresql+psycopg://user:password@localhost:5433/workshop_test",
    }

    result = resolve_test_database_url(env)

    assert result == env["TEST_DATABASE_URL"]


def test_rejects_test_database_when_it_matches_main_database():
    database_url = "postgresql+psycopg://user:password@localhost:5433/workshop"

    env = {
        "DATABASE_URL": database_url,
        "TEST_DATABASE_URL": database_url,
    }

    with pytest.raises(ValueError):
        resolve_test_database_url(env)


def test_rejects_same_database_even_when_credentials_differ():
    env = {
        "DATABASE_URL": "postgresql+psycopg://main_user:main_pass@localhost:5433/workshop",
        "TEST_DATABASE_URL": "postgresql+psycopg://test_user:test_pass@localhost:5433/workshop",
    }

    with pytest.raises(ValueError):
        resolve_test_database_url(env)


def test_rejects_equivalent_sqlite_memory_database_urls():
    env = {
        "DATABASE_URL": "sqlite://",
        "TEST_DATABASE_URL": "sqlite:///:memory:",
    }

    with pytest.raises(ValueError):
        resolve_test_database_url(env)


def test_rejects_same_postgres_database_with_implicit_default_port():
    env = {
        "DATABASE_URL": "postgresql://user:password@localhost/workshop",
        "TEST_DATABASE_URL": "postgresql://test_user:test_pass@localhost:5432/workshop",
    }

    with pytest.raises(ValueError):
        resolve_test_database_url(env)
