"""Run backend checks on a disposable local PostgreSQL database. Invoke from backend/."""

import argparse
import os
import secrets
import subprocess
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT.parent / "database/init/01-schema.sql"


@contextmanager
def temporary_database(server):
    """Only the auto-generated database can be initialized or removed."""
    name = "workshop_check_" + uuid.uuid4().hex
    admin = create_engine(server, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            conn.exec_driver_sql(f'CREATE DATABASE "{name}"')
            try:
                yield server.set(database=name)
            finally:
                conn.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
    finally:
        admin.dispose()


def run_suite(server, suite, output):
    with temporary_database(server) as url:
        engine = create_engine(url)
        try:
            with engine.begin() as conn:
                conn.exec_driver_sql(
                    SCHEMA.read_text(encoding="utf-8"), execution_options={"no_parameters": True}
                )
        finally:
            engine.dispose()
        server_url = server.render_as_string(hide_password=False)
        env = dict(
            os.environ,
            DATABASE_URL=url.render_as_string(hide_password=False),
            MIGRATION_TEST_DATABASE_URL=server_url,
            POSTGRES_TEST_SERVER_URL=server_url,
            ADMIN_PHONE="",
            ADMIN_PASSWORD="",
            SMS_ENABLED="false",
            SMSIR_API_KEY="",
            SMSIR_LINE_NUMBER="",
            SECRET_KEY=secrets.token_hex(32),
            WORKSHOP_CHECK_DATABASE=url.database,
        )
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=True
        )
        if suite == "browser":
            frontend = ROOT.parent / "frontend"
            subprocess.run(
                [sys.executable, "tests/run_browser.py", str(output)],
                cwd=frontend, env=env, check=True,
            )
            return
        args = (
            ["tests/integration"]
            if suite == "integration"
            else ["tests", "--ignore=tests/integration"]
        )
        report = output / f"{suite}.xml"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "-ra",
                f"--junitxml={report}",
                *args,
            ],
            cwd=ROOT,
            env=env,
        )
        if result.returncode:
            raise SystemExit(result.returncode)
        cases = ElementTree.parse(report).findall(".//testcase")
        if not cases or any(case.find("skipped") is not None for case in cases):
            raise SystemExit(f"{suite}: missing or skipped tests. See {report}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["integration", "regression", "browser", "all"], default="all")
    parser.add_argument("--output", type=Path, default=ROOT / ".pytest_cache/reports")
    args = parser.parse_args()
    raw = os.getenv("POSTGRES_TEST_SERVER_URL")
    if not raw:
        parser.error("Set POSTGRES_TEST_SERVER_URL for a disposable local PostgreSQL server.")
    server = make_url(raw)
    if (
        server.drivername != "postgresql+psycopg"
        or server.database != "postgres"
        or server.host not in ("localhost", "127.0.0.1", "::1")
        or server.query
    ):
        parser.error(
            "Use postgresql+psycopg://user:password@127.0.0.1:port/postgres without options"
        )
    if not SCHEMA.is_file():
        parser.error(f"Required project file missing: {SCHEMA}")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for suite in ["integration", "regression"] if args.suite == "all" else [args.suite]:
        run_suite(server, suite, output)


if __name__ == "__main__":
    main()
