"""Container start-up: wait for the database, migrate, seed (once), then exit.

Run before the web server:

    python -m app.bootstrap && uvicorn app.main:app ...

Steps (all under one PostgreSQL advisory lock, so concurrent or repeated
starts of several backend containers are serialised and safe):

1. wait until the database accepts connections (BOOTSTRAP_DB_TIMEOUT seconds);
2. ``alembic upgrade head``;
3. populate initial data ONLY IF all of these hold:
   * SEED_INITIAL_DATA is true (default: false when unset),
   * APP_ENV is not "production",
   * the database is still empty: no workshop exists and the seeded
     administrator account is absent.
   An existing database is never touched, so restarting with a persisted
   volume cannot duplicate, overwrite or resurrect data.

Migration failure aborts (non-zero exit, the container restarts); a seed
failure is logged loudly but does not stop the application.
"""
import logging
import os
import sys
import time
from pathlib import Path

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.exc import OperationalError

log = logging.getLogger("bootstrap")
# Own handler: alembic's fileConfig() resets the root logger to WARNING.
_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [bootstrap] %(message)s"))
log.addHandler(_handler)
log.setLevel(logging.INFO)
log.propagate = False

LOCK_KEY = 7_340_021_001  # arbitrary application-wide advisory lock id
BACKEND_DIR = Path(__file__).resolve().parents[1]
TRUE = {"1", "true", "yes", "on"}


def env_flag(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    return default if value is None else value.strip().lower() in TRUE


def seeding_allowed() -> tuple[bool, str]:
    if not env_flag("SEED_INITIAL_DATA", False):
        return False, "SEED_INITIAL_DATA is not enabled"
    if os.environ.get("APP_ENV", "development").strip().lower() == "production":
        return False, "APP_ENV=production"
    return True, ""


def wait_for_database(engine, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while True:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError as exc:
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Database not reachable after {timeout:.0f}s") from exc
            log.info("Waiting for the database...")
            time.sleep(2)


def run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")


def database_is_empty(db) -> bool:
    from app.modules.auth.models import User
    from app.modules.workshops.models import Workshop
    from app.seeds import data

    if db.scalar(select(func.count()).select_from(Workshop)):
        return False
    return not db.scalar(
        select(User.id).where(User.phone == data.ADMINS[0][3]).limit(1)
    )


def populate_initial_data() -> None:
    from app.db.session import SessionLocal
    from app.seeds.initial_data import seed

    allowed, why = seeding_allowed()
    if not allowed:
        log.info("Initial data skipped: %s", why)
        return
    with SessionLocal() as db:
        if not database_is_empty(db):
            log.info("Initial data skipped: database already contains data")
            return
        try:
            stats = seed(db)
        except Exception:
            log.exception("Initial data seeding FAILED; the application will start without it")
            return
    log.info("Initial data created: %s", dict(stats))


def main() -> int:
    url = os.environ.get("DATABASE_URL")
    if not url:
        log.error("DATABASE_URL is not set")
        return 1
    engine = create_engine(url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    try:
        wait_for_database(engine, float(os.environ.get("BOOTSTRAP_DB_TIMEOUT", "90")))
        with engine.connect() as lock_conn:
            lock_conn.execute(text("SELECT pg_advisory_lock(:k)"), {"k": LOCK_KEY})
            try:
                run_migrations()
                populate_initial_data()
            finally:
                lock_conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": LOCK_KEY})
    except Exception:
        log.exception("Bootstrap failed")
        return 1
    finally:
        engine.dispose()
    log.info("Bootstrap complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
