from collections.abc import Mapping

from sqlalchemy.engine import make_url


def _same_database(first_url: str, second_url: str) -> bool:
    first = make_url(first_url)
    second = make_url(second_url)

    if first.get_backend_name() != second.get_backend_name():
        return False

    if first.get_backend_name() == "sqlite":
        first_database = first.database or ":memory:"
        second_database = second.database or ":memory:"
        return first_database == second_database

    default_port = (
        5432 if first.get_backend_name() == "postgresql" else None
    )

    first_port = first.port if first.port is not None else default_port
    second_port = second.port if second.port is not None else default_port

    return (
        first.host == second.host
        and first_port == second_port
        and first.database == second.database
    )


def resolve_test_database_url(env: Mapping[str, str]) -> str:
    test_url = env.get("TEST_DATABASE_URL")

    if not test_url:
        return "sqlite://"

    main_url = env.get("DATABASE_URL")

    if main_url and _same_database(main_url, test_url):
        raise ValueError(
            "TEST_DATABASE_URL must point to a database separate "
            "from DATABASE_URL."
        )

    return test_url
