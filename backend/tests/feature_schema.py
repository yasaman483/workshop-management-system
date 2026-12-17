"""Apply backend schema additions to isolated databases initialized from 01-schema.sql."""
from runpy import run_path
from pathlib import Path
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext


def apply_features(connection):
    path = Path(__file__).parents[1] / "alembic/versions/0008_workshop_only.py"
    with Operations.context(MigrationContext.configure(connection)):
        run_path(str(path.with_name("0001_create_refresh_token.py")))["upgrade"]()
        run_path(str(path))["upgrade"]()
