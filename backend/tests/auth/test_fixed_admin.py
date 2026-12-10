import logging
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.core.security import verify_password
from app.modules.auth import fixed_admin
from app.modules.auth.exceptions import PhoneAlreadyExistsError
from app.modules.auth.models import User, UserRole
from app.modules.auth.service import login

PHONE = "09121234567"
PASSWORD = "Passw0rd1"


def _cfg(**overrides):
    values = {
        "ADMIN_PHONE": PHONE,
        "ADMIN_PASSWORD": PASSWORD,
        "ADMIN_FIRST_NAME": "مدیر",
        "ADMIN_LAST_NAME": "سامانه",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _run(db_session, **overrides):
    values = {
        "phone": PHONE,
        "password": PASSWORD,
        "first_name": "مدیر",
        "last_name": "سامانه",
    }
    values.update(overrides)
    return fixed_admin.run(db_session, **values)


# ---------- run(): main logic ----------

def test_run_creates_admin(db_session):
    status = _run(db_session)

    assert status == fixed_admin.CREATED
    admin = db_session.query(User).one()
    assert admin.role == UserRole.ADMIN
    assert admin.phone == PHONE
    assert verify_password(PASSWORD, admin.password_hash)


def test_run_converts_persian_digits_in_phone(db_session):
    _run(db_session, phone="۰۹۱۲۱۲۳۴۵۶۷")
    assert db_session.query(User).one().phone == PHONE


def test_run_twice_does_not_duplicate_or_change_password(db_session):
    _run(db_session)
    status = _run(db_session, password="Another1Pass")

    assert status == fixed_admin.ALREADY_EXISTS
    assert db_session.query(User).count() == 1
    assert verify_password(PASSWORD, db_session.query(User).one().password_hash)


def test_run_refuses_to_change_non_admin_account(db_session, create_user):
    create_user(phone=PHONE)

    with pytest.raises(fixed_admin.FixedAdminError):
        _run(db_session)

    assert db_session.query(User).one().role == UserRole.CUSTOMER


def test_run_rejects_invalid_phone(db_session):
    with pytest.raises(ValidationError):
        _run(db_session, phone="123")
    assert db_session.query(User).count() == 0


def test_run_rejects_weak_password(db_session):
    with pytest.raises(ValidationError):
        _run(db_session, password="weak")
    assert db_session.query(User).count() == 0


def test_run_treats_a_concurrent_creation_as_already_existing(db_session, monkeypatch):
    def lost_the_race(db, data):
        raise PhoneAlreadyExistsError()

    monkeypatch.setattr(fixed_admin.service, "create_admin", lost_the_race)

    assert _run(db_session) == fixed_admin.ALREADY_EXISTS


# ---------- get_fixed_admin_phone() ----------

@pytest.mark.parametrize("value", [None, ""])
def test_fixed_admin_phone_is_none_when_not_configured(value):
    assert fixed_admin.get_fixed_admin_phone(_cfg(ADMIN_PHONE=value)) is None


def test_fixed_admin_phone_is_normalized():
    cfg = _cfg(ADMIN_PHONE="۰۹۱۲۱۲۳۴۵۶۷")
    assert fixed_admin.get_fixed_admin_phone(cfg) == PHONE


# ---------- ensure_fixed_admin(): used at startup ----------

@pytest.mark.parametrize(
    "overrides",
    [
        {"ADMIN_PHONE": None, "ADMIN_PASSWORD": None},
        {"ADMIN_PHONE": "", "ADMIN_PASSWORD": ""},
    ],
)
def test_ensure_does_nothing_and_never_touches_the_database_when_not_configured(
    overrides,
):
    def must_not_be_called():
        pytest.fail("the database must not be touched when no admin is configured")

    result = fixed_admin.ensure_fixed_admin(must_not_be_called, _cfg(**overrides))

    assert result is None


def test_ensure_creates_admin_from_settings(db_session):
    cfg = _cfg(ADMIN_FIRST_NAME="سارا", ADMIN_LAST_NAME="احمدی")

    status = fixed_admin.ensure_fixed_admin(lambda: db_session, cfg)

    assert status == fixed_admin.CREATED
    admin = db_session.query(User).one()
    assert admin.role == UserRole.ADMIN
    assert (admin.first_name, admin.last_name) == ("سارا", "احمدی")


def test_ensure_creates_an_admin_who_can_log_in(db_session):
    fixed_admin.ensure_fixed_admin(lambda: db_session, _cfg())

    tokens = login(db_session, PHONE, PASSWORD)
    assert tokens.access_token


def test_ensure_is_idempotent_and_keeps_existing_password(db_session):
    fixed_admin.ensure_fixed_admin(lambda: db_session, _cfg())

    status = fixed_admin.ensure_fixed_admin(
        lambda: db_session, _cfg(ADMIN_PASSWORD="Another1Pass")
    )

    assert status == fixed_admin.ALREADY_EXISTS
    assert db_session.query(User).count() == 1
    assert verify_password(PASSWORD, db_session.query(User).one().password_hash)


@pytest.mark.parametrize(
    "overrides",
    [
        {"ADMIN_PASSWORD": None},
        {"ADMIN_PASSWORD": ""},
        {"ADMIN_PHONE": None},
        {"ADMIN_PHONE": ""},
    ],
)
def test_ensure_requires_phone_and_password_together(db_session, overrides):
    with pytest.raises(fixed_admin.FixedAdminError):
        fixed_admin.ensure_fixed_admin(lambda: db_session, _cfg(**overrides))

    assert db_session.query(User).count() == 0


def test_ensure_rejects_invalid_phone(db_session):
    with pytest.raises(fixed_admin.FixedAdminError) as exc_info:
        fixed_admin.ensure_fixed_admin(lambda: db_session, _cfg(ADMIN_PHONE="123"))

    assert "ADMIN_PHONE" in str(exc_info.value)
    assert db_session.query(User).count() == 0


def test_ensure_rejects_weak_password_without_echoing_it(db_session):
    with pytest.raises(fixed_admin.FixedAdminError) as exc_info:
        fixed_admin.ensure_fixed_admin(
            lambda: db_session, _cfg(ADMIN_PASSWORD="weakpw")
        )

    message = str(exc_info.value)
    assert "ADMIN_PASSWORD" in message
    assert "weakpw" not in message
    assert db_session.query(User).count() == 0


def test_ensure_refuses_when_phone_belongs_to_a_non_admin(db_session, create_user):
    create_user(phone=PHONE)

    with pytest.raises(fixed_admin.FixedAdminError):
        fixed_admin.ensure_fixed_admin(lambda: db_session, _cfg())

    assert db_session.query(User).one().role == UserRole.CUSTOMER


def test_ensure_logs_and_continues_when_the_database_is_unavailable(caplog):
    def database_down():
        raise OperationalError("SELECT 1", {}, Exception("database is down"))

    with caplog.at_level(logging.ERROR):
        result = fixed_admin.ensure_fixed_admin(database_down, _cfg())

    assert result is None
    assert "fixed admin" in caplog.text.lower()