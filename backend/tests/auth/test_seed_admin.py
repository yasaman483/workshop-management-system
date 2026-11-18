import pytest
from pydantic import ValidationError

from app.core.security import verify_password
from app.modules.auth import seed_admin
from app.modules.auth.models import User, UserRole

PHONE = "09121234567"
PASSWORD = "Passw0rd1"


# ---------- run(): main logic----------

def test_run_creates_admin(db_session):
    status = seed_admin.run(db_session, phone=PHONE, password=PASSWORD)

    assert status == seed_admin.CREATED
    admin = db_session.query(User).one()
    assert admin.role == UserRole.ADMIN
    assert admin.phone == PHONE
    assert verify_password(PASSWORD, admin.password_hash)


def test_run_converts_persian_digits_in_phone(db_session):
    seed_admin.run(db_session, phone="۰۹۱۲۱۲۳۴۵۶۷", password=PASSWORD)
    assert db_session.query(User).one().phone == PHONE


def test_run_twice_does_not_duplicate_or_change_password(db_session):
    seed_admin.run(db_session, phone=PHONE, password=PASSWORD)
    status = seed_admin.run(db_session, phone=PHONE, password="Another1Pass")

    assert status == seed_admin.ALREADY_EXISTS
    assert db_session.query(User).count() == 1
    assert verify_password(PASSWORD, db_session.query(User).one().password_hash)


def test_run_refuses_to_change_non_admin_account(db_session, create_user):
    create_user(phone=PHONE)
    with pytest.raises(seed_admin.SeedError):
        seed_admin.run(db_session, phone=PHONE, password=PASSWORD)
    assert db_session.query(User).one().role == UserRole.CUSTOMER


def test_run_rejects_invalid_phone(db_session):
    with pytest.raises(ValidationError):
        seed_admin.run(db_session, phone="123", password=PASSWORD)
    assert db_session.query(User).count() == 0


def test_run_rejects_weak_password(db_session):
    with pytest.raises(ValidationError):
        seed_admin.run(db_session, phone=PHONE, password="weak")
    assert db_session.query(User).count() == 0


# ---------- main(): command line ----------

def test_main_creates_admin_with_password_from_environment(db_session, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    code = seed_admin.main(["--phone", PHONE], session_factory=lambda: db_session)

    assert code == 0
    assert db_session.query(User).one().role == UserRole.ADMIN


def test_main_fails_on_weak_password_without_echoing_it(db_session, monkeypatch, capsys):
    monkeypatch.setenv("ADMIN_PASSWORD", "weakpw")
    code = seed_admin.main(["--phone", PHONE], session_factory=lambda: db_session)

    output = capsys.readouterr()
    assert code == 1
    assert "weakpw" not in output.out + output.err
    assert db_session.query(User).count() == 0


def test_main_rejects_mismatched_password_confirmation(db_session, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    answers = iter([PASSWORD, "Different1"])
    monkeypatch.setattr(seed_admin.getpass, "getpass", lambda prompt="": next(answers))

    code = seed_admin.main(["--phone", PHONE], session_factory=lambda: db_session)

    assert code == 1
    assert db_session.query(User).count() == 0