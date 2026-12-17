import re

import pytest

from app.core.security import create_access_token
from app.modules.auth.models import UserRole


def _admin_routes():
    from app.main import app

    routes = []
    for path, operations in app.openapi()["paths"].items():
        if path.startswith("/admin"):
            for method in operations:
                if method.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                    routes.append((method.upper(), path))
    return sorted(routes)


def _concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "1", path)


# ---------- GET /admin/me ----------

def test_me_without_token_returns_401(client):
    response = client.get("/admin/me")
    assert response.status_code == 401


def test_me_with_invalid_token_returns_401(client):
    response = client.get("/admin/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_me_as_customer_returns_403(client, customer_user, auth_header):
    response = client.get("/admin/me", headers=auth_header(customer_user))
    assert response.status_code == 403


def test_me_as_shop_manager_returns_403(client, manager_user, auth_header):
    response = client.get("/admin/me", headers=auth_header(manager_user))
    assert response.status_code == 403


def test_me_as_inactive_admin_returns_401(client, create_user, auth_header):
    inactive_admin = create_user(
        phone="09120000009", role=UserRole.ADMIN, is_active=False
    )
    response = client.get("/admin/me", headers=auth_header(inactive_admin))
    assert response.status_code == 401


def test_role_is_checked_against_database_not_token(client, customer_user):
    forged = create_access_token(customer_user.id, "ADMIN")
    response = client.get("/admin/me", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 403


def test_me_as_admin_returns_profile(client, admin_user, auth_header):
    response = client.get("/admin/me", headers=auth_header(admin_user))

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == admin_user.id
    assert data["phone"] == admin_user.phone
    assert data["first_name"] == admin_user.first_name
    assert data["last_name"] == admin_user.last_name
    assert data["role"] == "ADMIN"


def test_me_response_has_no_sensitive_fields(client, admin_user, auth_header):
    data = client.get("/admin/me", headers=auth_header(admin_user)).json()
    assert "password_hash" not in data
    assert "password" not in data

def test_admin_routes_are_discovered():
    assert ("GET", "/admin/me") in _admin_routes()

# ---------- all endpoints of /admin ----------

@pytest.mark.parametrize("method,path", _admin_routes())
def test_every_admin_route_rejects_anonymous(client, method, path):
    response = client.request(method, _concrete(path), json={})
    assert response.status_code == 401


@pytest.mark.parametrize("method,path", _admin_routes())
def test_every_admin_route_rejects_customer(
    client, customer_user, auth_header, method, path
):
    response = client.request(
        method, _concrete(path), headers=auth_header(customer_user), json={}
    )
    assert response.status_code == 403


@pytest.mark.parametrize("method,path", _admin_routes())
def test_every_admin_route_rejects_shop_manager(
    client, manager_user, auth_header, method, path
):
    response = client.request(
        method, _concrete(path), headers=auth_header(manager_user), json={}
    )
    assert response.status_code == 403