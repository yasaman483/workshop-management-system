import pytest

from app.modules.auth.models import RefreshToken, UserRole

REGISTER = "/auth/register"
LOGIN = "/auth/login"
REFRESH = "/auth/refresh"
LOGOUT = "/auth/logout"
ME = "/auth/me"

PASSWORD = "Passw0rd1"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def login(client, phone="09121234567", password=PASSWORD):
    return client.post(LOGIN, json={"phone": phone, "password": password})


# ---------- POST /auth/register ----------

def test_register_returns_201_and_user_data(client, valid_user_data):
    response = client.post(REGISTER, json=valid_user_data)
    assert response.status_code == 201
    body = response.json()
    assert body["phone"] == "09121234567"
    assert body["role"] == "CUSTOMER"
    assert body["is_active"] is True


def test_register_response_never_contains_password(client, valid_user_data):
    body = client.post(REGISTER, json=valid_user_data).json()
    assert "password" not in body
    assert "password_hash" not in body


def test_register_shop_manager(client, valid_user_data):
    response = client.post(REGISTER, json={**valid_user_data, "role": "SHOP_MANAGER"})
    assert response.status_code == 201
    assert response.json()["role"] == "SHOP_MANAGER"


def test_register_rejects_invalid_phone(client, valid_user_data):
    response = client.post(REGISTER, json={**valid_user_data, "phone": "123"})
    assert response.status_code == 422


def test_register_rejects_weak_password(client, valid_user_data):
    response = client.post(REGISTER, json={**valid_user_data, "password": "123"})
    assert response.status_code == 422


def test_register_rejects_missing_fields(client):
    assert client.post(REGISTER, json={"phone": "09121234567"}).status_code == 422


def test_register_returns_409_for_duplicate_phone(client, valid_user_data):
    client.post(REGISTER, json=valid_user_data)
    assert client.post(REGISTER, json=valid_user_data).status_code == 409


def test_cannot_register_as_admin(client, valid_user_data):
    response = client.post(REGISTER, json={**valid_user_data, "role": "ADMIN"})
    assert response.status_code == 422


# ---------- POST /auth/login ----------

def test_login_returns_access_token_in_body(client, create_user):
    create_user()
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_does_not_expose_refresh_token_in_body(client, create_user):
    create_user()
    assert "refresh_token" not in login(client).json()


def test_login_sets_secure_refresh_cookie(client, create_user):
    create_user()
    response = login(client)
    assert "refresh_token" in response.cookies

    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "secure" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=/auth" in set_cookie


def test_login_with_wrong_password_returns_401(client, create_user):
    create_user()
    assert login(client, password="WrongPass1").status_code == 401


def test_login_error_does_not_reveal_which_field_was_wrong(client, create_user):
    create_user()
    wrong_pw = login(client, password="WrongPass1")
    unknown = login(client, phone="09120000000")
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json()


def test_login_sets_no_cookie_on_failure(client, create_user):
    create_user()
    response = login(client, password="WrongPass1")
    assert "refresh_token" not in response.cookies


def test_login_inactive_user_returns_403(client, create_user):
    create_user(is_active=False)
    assert login(client).status_code == 403


def test_login_locked_account_returns_429(client, create_user):
    from app.core.config import settings

    create_user()
    for _ in range(settings.MAX_FAILED_LOGINS):
        login(client, password="WrongPass1")
    assert login(client).status_code == 429


def test_login_missing_password_returns_422(client):
    assert client.post(LOGIN, json={"phone": "09121234567"}).status_code == 422


# ---------- GET /auth/me ----------

def test_me_without_token_returns_401(client):
    assert client.get(ME).status_code == 401


def test_me_with_invalid_token_returns_401(client):
    assert client.get(ME, headers=bearer("garbage")).status_code == 401


def test_me_returns_current_user_without_password(client, create_user):
    user = create_user()
    token = login(client).json()["access_token"]

    response = client.get(ME, headers=bearer(token))
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user.id
    assert body["phone"] == user.phone
    assert "password" not in body
    assert "password_hash" not in body


# ---------- POST /auth/refresh ----------

def test_refresh_without_cookie_returns_401(client):
    assert client.post(REFRESH).status_code == 401


def test_refresh_with_garbage_cookie_returns_401(client):
    response = client.post(REFRESH, headers={"Cookie": "refresh_token=garbage"})
    assert response.status_code == 401


def test_refresh_returns_new_access_token_and_rotates_cookie(client, create_user):
    create_user()
    login(client)
    old_cookie = client.cookies.get("refresh_token")

    response = client.post(REFRESH)

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert client.cookies.get("refresh_token") != old_cookie


def test_new_access_token_from_refresh_works(client, create_user):
    create_user()
    login(client)
    token = client.post(REFRESH).json()["access_token"]
    assert client.get(ME, headers=bearer(token)).status_code == 200


# ---------- POST /auth/logout ----------

def test_logout_returns_204_and_clears_cookie(client, create_user):
    create_user()
    login(client)
    response = client.post(LOGOUT)

    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()


def test_logout_revokes_token_in_database(client, create_user, db_session):
    create_user()
    login(client)
    client.post(LOGOUT)

    rows = db_session.query(RefreshToken).all()
    assert len(rows) == 1
    assert rows[0].revoked_at is not None


def test_refresh_fails_after_logout(client, create_user):
    create_user()
    login(client)
    client.post(LOGOUT)
    assert client.post(REFRESH).status_code == 401


def test_logout_without_cookie_still_returns_204(client):
    assert client.post(LOGOUT).status_code == 204


# ---------- full senario ----------

def test_full_auth_flow(client, valid_user_data):
    assert client.post(REGISTER, json=valid_user_data).status_code == 201

    access = login(client, valid_user_data["phone"], valid_user_data["password"]).json()["access_token"]
    assert client.get(ME, headers=bearer(access)).status_code == 200

    new_access = client.post(REFRESH).json()["access_token"]
    assert client.get(ME, headers=bearer(new_access)).status_code == 200

    assert client.post(LOGOUT).status_code == 204
    assert client.post(REFRESH).status_code == 401