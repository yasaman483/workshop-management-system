import pytest
from sqlalchemy import select

from app.modules.auth.exceptions import AccountDisabledError
from app.modules.auth.models import RefreshToken, UserRole
from app.modules.auth.service import login


def _post(client, admin, auth_header, user_id, action):
    return client.post(f"/admin/users/{user_id}/{action}", headers=auth_header(admin))


def _live_refresh_tokens(db_session, user_id):
    return db_session.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None)
        )
    ).all()


# ---------- deactivate ----------

@pytest.mark.parametrize(
    "role", [UserRole.CUSTOMER, UserRole.SHOP_MANAGER, UserRole.ADMIN]
)
def test_deactivate_user_of_any_role(
    client, db_session, create_user, admin_user, auth_header, role
):
    target = create_user(phone="09127770001", role=role)

    response = _post(client, admin_user, auth_header, target.id, "deactivate")

    assert response.status_code == 200
    assert response.json()["id"] == target.id
    assert response.json()["is_active"] is False
    db_session.refresh(target)
    assert target.is_active is False


def test_deactivate_response_has_detail_shape(
    client, create_user, admin_user, auth_header
):
    target = create_user(phone="09127770001")
    data = _post(client, admin_user, auth_header, target.id, "deactivate").json()

    assert {"id", "phone", "role", "is_active", "last_login_at", "locked_until"} <= set(data)
    assert "password_hash" not in data


def test_admin_cannot_deactivate_self(client, db_session, admin_user, auth_header):
    response = _post(client, admin_user, auth_header, admin_user.id, "deactivate")

    assert response.status_code == 409
    db_session.refresh(admin_user)
    assert admin_user.is_active is True


def test_deactivate_missing_user_returns_404(client, admin_user, auth_header):
    assert _post(client, admin_user, auth_header, 99999, "deactivate").status_code == 404


def test_deactivate_is_idempotent(client, create_user, admin_user, auth_header):
    target = create_user(phone="09127770001")

    first = _post(client, admin_user, auth_header, target.id, "deactivate")
    second = _post(client, admin_user, auth_header, target.id, "deactivate")

    assert first.status_code == second.status_code == 200
    assert second.json()["is_active"] is False


def test_deactivated_user_cannot_log_in(
    client, db_session, create_user, admin_user, auth_header
):
    target = create_user(phone="09127770001", password="Passw0rd1")
    _post(client, admin_user, auth_header, target.id, "deactivate")

    with pytest.raises(AccountDisabledError):
        login(db_session, "09127770001", "Passw0rd1")


def test_deactivation_revokes_only_that_users_refresh_tokens(
    client, db_session, create_user, admin_user, auth_header
):
    target = create_user(phone="09127770001")
    bystander = create_user(phone="09127770002")
    login(db_session, "09127770001", "Passw0rd1")
    login(db_session, "09127770001", "Passw0rd1")  # two sessions
    login(db_session, "09127770002", "Passw0rd1")
    assert len(_live_refresh_tokens(db_session, target.id)) == 2

    _post(client, admin_user, auth_header, target.id, "deactivate")

    assert _live_refresh_tokens(db_session, target.id) == []
    assert len(_live_refresh_tokens(db_session, bystander.id)) == 1


def test_access_token_of_deactivated_admin_stops_working(
    client, create_user, admin_user, auth_header
):
    other_admin = create_user(phone="09127770003", role=UserRole.ADMIN)
    headers = auth_header(other_admin)
    assert client.get("/admin/me", headers=headers).status_code == 200

    _post(client, admin_user, auth_header, other_admin.id, "deactivate")

    assert client.get("/admin/me", headers=headers).status_code == 401


# ---------- activate ----------

def test_activate_user(client, db_session, create_user, admin_user, auth_header):
    target = create_user(phone="09127770001", is_active=False)

    response = _post(client, admin_user, auth_header, target.id, "activate")

    assert response.status_code == 200
    assert response.json()["is_active"] is True
    db_session.refresh(target)
    assert target.is_active is True


def test_reactivated_user_can_log_in_again(
    client, db_session, create_user, admin_user, auth_header
):
    target = create_user(phone="09127770001", password="Passw0rd1")
    _post(client, admin_user, auth_header, target.id, "deactivate")
    _post(client, admin_user, auth_header, target.id, "activate")

    tokens = login(db_session, "09127770001", "Passw0rd1")
    assert tokens.access_token


def test_activate_is_idempotent(client, create_user, admin_user, auth_header):
    target = create_user(phone="09127770001")

    response = _post(client, admin_user, auth_header, target.id, "activate")

    assert response.status_code == 200
    assert response.json()["is_active"] is True


def test_activate_missing_user_returns_404(client, admin_user, auth_header):
    assert _post(client, admin_user, auth_header, 99999, "activate").status_code == 404


@pytest.mark.parametrize("action", ["activate", "deactivate"])
def test_non_integer_user_id_returns_422(client, admin_user, auth_header, action):
    assert _post(client, admin_user, auth_header, "abc", action).status_code == 422

def test_fixed_admin_cannot_be_deactivated_by_another_admin(
    client, db_session, create_user, admin_user, auth_header, monkeypatch
):
    from app.core.config import settings

    fixed = create_user(phone="09127770009", role=UserRole.ADMIN)
    monkeypatch.setattr(settings, "ADMIN_PHONE", "09127770009")

    response = _post(client, admin_user, auth_header, fixed.id, "deactivate")

    assert response.status_code == 409
    db_session.refresh(fixed)
    assert fixed.is_active is True


def test_fixed_admin_phone_in_persian_digits_is_still_protected(
    client, create_user, admin_user, auth_header, monkeypatch
):
    from app.core.config import settings

    fixed = create_user(phone="09127770009", role=UserRole.ADMIN)
    monkeypatch.setattr(settings, "ADMIN_PHONE", "۰۹۱۲۷۷۷۰۰۰۹")

    response = _post(client, admin_user, auth_header, fixed.id, "deactivate")

    assert response.status_code == 409


def test_other_admins_can_still_be_deactivated_when_a_fixed_admin_is_configured(
    client, create_user, admin_user, auth_header, monkeypatch
):
    from app.core.config import settings

    other_admin = create_user(phone="09127770003", role=UserRole.ADMIN)
    monkeypatch.setattr(settings, "ADMIN_PHONE", "09127770009")

    response = _post(client, admin_user, auth_header, other_admin.id, "deactivate")

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_fixed_admin_is_unaffected_by_activate(
    client, create_user, admin_user, auth_header, monkeypatch
):
    from app.core.config import settings

    fixed = create_user(phone="09127770009", role=UserRole.ADMIN)
    monkeypatch.setattr(settings, "ADMIN_PHONE", "09127770009")

    assert _post(client, admin_user, auth_header, fixed.id, "activate").status_code == 200