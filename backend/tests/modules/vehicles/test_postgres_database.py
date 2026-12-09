
import re

import pytest

from tests.modules.vehicles.postgres_test_database import (
    build_temporary_database_url,
    generate_temporary_database_name,
)


def test_temporary_database_name_has_expected_prefix():
    name = generate_temporary_database_name()

    assert name.startswith("vehicle_test_")


def test_temporary_database_names_are_unique():
    first = generate_temporary_database_name()
    second = generate_temporary_database_name()

    assert first != second


def test_temporary_database_name_is_safe_for_postgresql_identifier():
    name = generate_temporary_database_name()

    assert re.fullmatch(r"[a-z0-9_]+", name)


def test_temporary_url_preserves_server_connection_details():
    server_url = (
        "postgresql+psycopg://test_user:test_password"
        "@localhost:5433/workshop"
    )

    result = build_temporary_database_url(
        server_url,
        "vehicle_test_12345678",
    )

    assert result == (
        "postgresql+psycopg://test_user:test_password"
        "@localhost:5433/vehicle_test_12345678"
    )


def test_temporary_url_rejects_unsafe_database_name():
    server_url = "postgresql+psycopg://user:password@localhost:5433/workshop"

    with pytest.raises(ValueError):
        build_temporary_database_url(
            server_url,
            'vehicle_test"; DROP DATABASE workshop;--',
        )


def test_temporary_url_rejects_non_postgresql_server_url():
    server_url = "sqlite:///workshop.db"

    with pytest.raises(ValueError, match="PostgreSQL"):
        build_temporary_database_url(
            server_url,
            "vehicle_test_12345678",
        )
