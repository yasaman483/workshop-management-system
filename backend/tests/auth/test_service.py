from datetime import timedelta

import pytest

from app.modules.auth import service
from app.modules.auth.exceptions import (
    AccountDisabledError,
    AccountLockedError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    PhoneAlreadyExistsError,
    RefreshTokenReuseError,
)
from app.modules.auth.models import RefreshToken, User, UserRole
from app.modules.auth.schemas import UserRegister
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)

PASSWORD = "Passw0rd1"


def jti_of(token):
    return decode_token(token, expected_type="refresh")["jti"]


# ---------- register ----------

def test_register_saves_user(db_session, valid_user_data):
    user = service.register_user(db_session, UserRegister(**valid_user_data))
    assert user.id is not None
    assert user.phone == "09121234567"
    assert user.role == UserRole.CUSTOMER
    assert user.is_active is True


def test_register_stores_password_hash(db_session, valid_user_data):
    user = service.register_user(db_session, UserRegister(**valid_user_data))
    assert user.password_hash != valid_user_data["password"]
    assert verify_password(valid_user_data["password"], user.password_hash)


def test_register_saves_shop_manager_role(db_session, valid_user_data):
    data = UserRegister(**valid_user_data, role="SHOP_MANAGER")
    assert service.register_user(db_session, data).role == UserRole.SHOP_MANAGER


def test_register_rejects_duplicate_phone(db_session, valid_user_data):
    service.register_user(db_session, UserRegister(**valid_user_data))
    with pytest.raises(PhoneAlreadyExistsError):
        service.register_user(db_session, UserRegister(**valid_user_data))
    assert db_session.query(User).count() == 1


# ---------- login ----------

def test_login_returns_valid_token_pair(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)

    access = decode_token(pair.access_token, expected_type="access")
    assert int(access["sub"]) == user.id
    assert access["role"] == "CUSTOMER"
    refresh = decode_token(pair.refresh_token, expected_type="refresh")
    assert int(refresh["sub"]) == user.id


def test_login_stores_refresh_jti_in_database(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)

    row = db_session.query(RefreshToken).filter_by(jti=jti_of(pair.refresh_token)).one()
    assert row.user_id == user.id
    assert row.revoked_at is None
    assert row.expires_at > service.utcnow()


def test_login_rejects_wrong_password(db_session, create_user):
    user = create_user()
    with pytest.raises(InvalidCredentialsError):
        service.login(db_session, user.phone, "WrongPass1")


def test_login_rejects_unknown_phone(db_session):
    with pytest.raises(InvalidCredentialsError):
        service.login(db_session, "09120000000", PASSWORD)


def test_wrong_password_and_unknown_phone_give_same_message(db_session, create_user):
    user = create_user()
    with pytest.raises(InvalidCredentialsError) as wrong_pw:
        service.login(db_session, user.phone, "WrongPass1")
    with pytest.raises(InvalidCredentialsError) as unknown:
        service.login(db_session, "09120000000", PASSWORD)
    assert str(wrong_pw.value) == str(unknown.value)


def test_login_rejects_inactive_user(db_session, create_user):
    user = create_user(is_active=False)
    with pytest.raises(AccountDisabledError):
        service.login(db_session, user.phone, PASSWORD)


def test_inactive_user_with_wrong_password_gets_generic_error(db_session, create_user):
    user = create_user(is_active=False)
    with pytest.raises(InvalidCredentialsError):
        service.login(db_session, user.phone, "WrongPass1")


# ---------- Locked after failed attempts ----------

def fail_login(db_session, phone, times):
    for _ in range(times):
        with pytest.raises(InvalidCredentialsError):
            service.login(db_session, phone, "WrongPass1")


def test_account_locks_after_max_failed_attempts(db_session, create_user):
    user = create_user()
    fail_login(db_session, user.phone, settings.MAX_FAILED_LOGINS)
    with pytest.raises(AccountLockedError):
        service.login(db_session, user.phone, PASSWORD)  


def test_account_not_locked_below_limit(db_session, create_user):
    user = create_user()
    fail_login(db_session, user.phone, settings.MAX_FAILED_LOGINS - 1)
    assert service.login(db_session, user.phone, PASSWORD).access_token


def test_successful_login_resets_failed_counter(db_session, create_user):
    user = create_user()
    fail_login(db_session, user.phone, settings.MAX_FAILED_LOGINS - 1)
    service.login(db_session, user.phone, PASSWORD)
    fail_login(db_session, user.phone, settings.MAX_FAILED_LOGINS - 1)
    assert service.login(db_session, user.phone, PASSWORD).access_token


def test_lock_expires_after_lockout_period(db_session, create_user, monkeypatch):
    user = create_user()
    fail_login(db_session, user.phone, settings.MAX_FAILED_LOGINS)

    later = service.utcnow() + timedelta(minutes=settings.LOCKOUT_MINUTES, seconds=1)
    monkeypatch.setattr(service, "utcnow", lambda: later)

    assert service.login(db_session, user.phone, PASSWORD).access_token


# ---------- refresh and rotation ----------

def test_refresh_returns_new_token_pair(db_session, create_user):
    user = create_user()
    old = service.login(db_session, user.phone, PASSWORD)
    new = service.refresh(db_session, old.refresh_token)

    assert jti_of(new.refresh_token) != jti_of(old.refresh_token)
    access = decode_token(new.access_token, expected_type="access")
    assert int(access["sub"]) == user.id


def test_refresh_revokes_old_token_and_stores_new_one(db_session, create_user):
    user = create_user()
    old = service.login(db_session, user.phone, PASSWORD)
    new = service.refresh(db_session, old.refresh_token)

    old_row = db_session.query(RefreshToken).filter_by(jti=jti_of(old.refresh_token)).one()
    new_row = db_session.query(RefreshToken).filter_by(jti=jti_of(new.refresh_token)).one()
    assert old_row.revoked_at is not None
    assert new_row.revoked_at is None


def test_refresh_uses_current_role_from_database(db_session, create_user):
    user = create_user()
    old = service.login(db_session, user.phone, PASSWORD)
    user.role = UserRole.SHOP_MANAGER
    db_session.commit()

    new = service.refresh(db_session, old.refresh_token)
    assert decode_token(new.access_token, expected_type="access")["role"] == "SHOP_MANAGER"


def test_reusing_rotated_refresh_token_is_rejected(db_session, create_user):
    user = create_user()
    old = service.login(db_session, user.phone, PASSWORD)
    service.refresh(db_session, old.refresh_token)
    with pytest.raises(RefreshTokenReuseError):
        service.refresh(db_session, old.refresh_token)


def test_token_reuse_revokes_all_sessions_of_user(db_session, create_user):
    user = create_user()
    old = service.login(db_session, user.phone, PASSWORD)
    new = service.refresh(db_session, old.refresh_token)

    with pytest.raises(RefreshTokenReuseError):
        service.refresh(db_session, old.refresh_token)  # reuse

    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(db_session, new.refresh_token) 


def test_refresh_rejects_garbage_token(db_session):
    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(db_session, "garbage")


def test_refresh_rejects_access_token(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)
    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(db_session, pair.access_token)


def test_refresh_rejects_expired_token(db_session, create_user):
    user = create_user()
    token, _ = create_refresh_token(user.id, expires_delta=timedelta(seconds=-1))
    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(db_session, token)


def test_refresh_rejects_valid_signature_but_unknown_jti(db_session, create_user):
    user = create_user()
    token, _ = create_refresh_token(user.id)  # Not saved in the database
    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(db_session, token)


def test_refresh_rejects_inactive_user(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)
    user.is_active = False
    db_session.commit()
    with pytest.raises(AccountDisabledError):
        service.refresh(db_session, pair.refresh_token)


# ---------- logout ----------

def test_logout_revokes_refresh_token(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)
    service.logout(db_session, pair.refresh_token)

    row = db_session.query(RefreshToken).filter_by(jti=jti_of(pair.refresh_token)).one()
    assert row.revoked_at is not None


def test_refresh_fails_after_logout(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)
    service.logout(db_session, pair.refresh_token)
    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(db_session, pair.refresh_token)


def test_logout_with_garbage_token_does_not_raise(db_session):
    service.logout(db_session, "garbage")


def test_logout_twice_does_not_raise(db_session, create_user):
    user = create_user()
    pair = service.login(db_session, user.phone, PASSWORD)
    service.logout(db_session, pair.refresh_token)
    service.logout(db_session, pair.refresh_token)


def test_logout_only_affects_that_session(db_session, create_user):
    user = create_user()
    first = service.login(db_session, user.phone, PASSWORD)
    second = service.login(db_session, user.phone, PASSWORD)

    service.logout(db_session, first.refresh_token)

    assert service.refresh(db_session, second.refresh_token).access_token


# ---------- datetime and last login ----------

def test_utcnow_is_timezone_aware():
    assert service.utcnow().tzinfo is not None


def test_login_sets_last_login_time(db_session, create_user):
    user = create_user()
    assert user.last_login_at is None
    service.login(db_session, user.phone, PASSWORD)
    assert abs((service.utcnow() - user.last_login_at).total_seconds()) < 5


def test_failed_login_does_not_set_last_login_time(db_session, create_user):
    user = create_user()
    with pytest.raises(InvalidCredentialsError):
        service.login(db_session, user.phone, "WrongPass1")
    assert user.last_login_at is None

# ---------- create admin seed ----------

def test_create_admin_saves_user_with_admin_role(db_session, valid_user_data):
    admin = service.create_admin(db_session, UserRegister(**valid_user_data))
    assert admin.role == UserRole.ADMIN
    assert admin.is_active is True


def test_create_admin_ignores_role_given_in_data(db_session, valid_user_data):
    data = UserRegister(**valid_user_data, role="SHOP_MANAGER")
    assert service.create_admin(db_session, data).role == UserRole.ADMIN


def test_create_admin_stores_hashed_password(db_session, valid_user_data):
    admin = service.create_admin(db_session, UserRegister(**valid_user_data))
    assert admin.password_hash != valid_user_data["password"]
    assert verify_password(valid_user_data["password"], admin.password_hash)


def test_admin_can_log_in(db_session, valid_user_data):
    service.create_admin(db_session, UserRegister(**valid_user_data))
    pair = service.login(db_session, valid_user_data["phone"], valid_user_data["password"])
    assert decode_token(pair.access_token, expected_type="access")["role"] == "ADMIN"


def test_create_admin_rejects_duplicate_phone(db_session, valid_user_data):
    service.create_admin(db_session, UserRegister(**valid_user_data))
    with pytest.raises(PhoneAlreadyExistsError):
        service.create_admin(db_session, UserRegister(**valid_user_data))
    assert db_session.query(User).count() == 1


def test_create_admin_does_not_promote_existing_customer(db_session, create_user):
    customer = create_user(phone="09121234567")
    data = UserRegister(first_name="علی", last_name="رضایی", phone="09121234567", password="Passw0rd1")
    with pytest.raises(PhoneAlreadyExistsError):
        service.create_admin(db_session, data)
    assert customer.role == UserRole.CUSTOMER