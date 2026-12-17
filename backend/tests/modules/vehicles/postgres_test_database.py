import re
import uuid

from sqlalchemy.engine import make_url


def generate_temporary_database_name() -> str:
    return f"vehicle_test_{uuid.uuid4().hex[:12]}"


def build_temporary_database_url(
    server_url: str,
    database_name: str,
) -> str:
    if not re.fullmatch(r"[a-z0-9_]+", database_name):
        raise ValueError("Unsafe PostgreSQL database name.")

    url = make_url(server_url)

    if url.get_backend_name() != "postgresql":
        raise ValueError("A PostgreSQL server URL is required.")

    return url.set(database=database_name).render_as_string(
        hide_password=False
    )
