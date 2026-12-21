import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool, text

from app.db.base import Base
import app.modules.auth.models  # noqa: F401  (ثبت مدل‌ها روی Base)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata

MANAGED_TABLES = {"refresh_token"}


def include_object(obj, name, type_, reflected, compare_to):
    if type_ == "table":
        return name in MANAGED_TABLES
    return True


def get_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(get_url(), poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )
        with context.begin_transaction():
            # A previously deployed revision was folded into the current head.
            # Normalize only an upgrade to this head, in the same transaction
            # as the migration. Reading history/current must never change data.
            migration = context.get_context()
            if (migration.get_current_heads() == ("0007_workshop_features",)
                    and context.get_revision_argument() == "0008_workshop_only"):
                connection.execute(text(
                    "UPDATE alembic_version SET version_num = :parent "
                    "WHERE version_num = :retired"
                ), {"parent": "0006_guard_capacity_reduction",
                    "retired": "0007_workshop_features"})
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()