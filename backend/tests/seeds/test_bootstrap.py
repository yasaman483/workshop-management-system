import pytest
from sqlalchemy.exc import OperationalError

from app import bootstrap


@pytest.mark.parametrize("flag, env, expected", [
    (None, None, False),             # default: off
    ("false", None, False),
    ("true", None, True),            # APP_ENV defaults to development
    ("TRUE", "development", True),
    ("1", "staging", True),
    ("true", "production", False),   # production always wins
    ("true", " Production ", False),
])
def test_seeding_policy(monkeypatch, flag, env, expected):
    for name, value in (("SEED_INITIAL_DATA", flag), ("APP_ENV", env)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    assert bootstrap.seeding_allowed()[0] is expected


def test_wait_for_database_retries_then_succeeds(monkeypatch):
    calls = {"n": 0}

    class Engine:
        def connect(self):
            calls["n"] += 1
            if calls["n"] < 3:
                raise OperationalError("SELECT 1", {}, Exception("down"))
            return self

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def execute(self, *a):
            return None

    monkeypatch.setattr(bootstrap.time, "sleep", lambda s: None)
    bootstrap.wait_for_database(Engine(), timeout=30)
    assert calls["n"] == 3


def test_wait_for_database_times_out(monkeypatch):
    class Engine:
        def connect(self):
            raise OperationalError("SELECT 1", {}, Exception("down"))

    monkeypatch.setattr(bootstrap.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="not reachable"):
        bootstrap.wait_for_database(Engine(), timeout=0)


def test_database_is_empty_detection(pg_session):
    from app.seeds.initial_data import seed

    assert bootstrap.database_is_empty(pg_session) is True
    seed(pg_session, password="Seed-Pass-1234")
    assert bootstrap.database_is_empty(pg_session) is False
