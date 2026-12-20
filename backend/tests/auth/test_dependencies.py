from datetime import timedelta

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.modules.auth.dependencies import get_current_user, require_role
from app.modules.auth.models import UserRole
from app.db.session import get_db
from app.core.security import create_access_token, create_refresh_token


@pytest.fixture
def mini_client(db_session):
    mini = FastAPI()

    @mini.get("/whoami")
    def whoami(user=Depends(get_current_user)):
        return {"id": user.id}

    @mini.get("/admin-only")
    def admin_only(user=Depends(require_role(UserRole.ADMIN))):
        return {"ok": True}

    @mini.get("/managers")
    def managers(user=Depends(require_role(UserRole.SHOP_MANAGER, UserRole.ADMIN))):
        return {"ok": True}

    mini.dependency_overrides[get_db] = lambda: db_session
    return TestClient(mini)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def token_for(user, **kwargs):
    return create_access_token(user.id, user.role.value, **kwargs)


# ---------- get_current_user ----------

def test_current_user_requires_authorization_header(mini_client):
    assert mini_client.get("/whoami").status_code == 401


def test_current_user_rejects_wrong_scheme(mini_client, create_user):
    user = create_user()
    response = mini_client.get("/whoami", headers={"Authorization": f"Token {token_for(user)}"})
    assert response.status_code == 401


def test_current_user_rejects_garbage_token(mini_client):
    assert mini_client.get("/whoami", headers=bearer("garbage")).status_code == 401


def test_current_user_rejects_expired_token(mini_client, create_user):
    user = create_user()
    token = token_for(user, expires_delta=timedelta(seconds=-1))
    assert mini_client.get("/whoami", headers=bearer(token)).status_code == 401


def test_current_user_rejects_refresh_token(mini_client, create_user):
    user = create_user()
    token, _ = create_refresh_token(user.id)
    assert mini_client.get("/whoami", headers=bearer(token)).status_code == 401


def test_current_user_accepts_valid_token(mini_client, create_user):
    user = create_user()
    response = mini_client.get("/whoami", headers=bearer(token_for(user)))
    assert response.status_code == 200
    assert response.json() == {"id": user.id}


def test_current_user_rejects_token_of_nonexistent_user(mini_client):
    token = create_access_token(user_id=9999, role="CUSTOMER")
    assert mini_client.get("/whoami", headers=bearer(token)).status_code == 401


def test_current_user_rejects_inactive_user(mini_client, create_user):
    user = create_user(is_active=False)
    assert mini_client.get("/whoami", headers=bearer(token_for(user))).status_code == 401


# ---------- require_role ----------

def test_customer_cannot_access_admin_route(mini_client, create_user):
    user = create_user(role=UserRole.CUSTOMER)
    assert mini_client.get("/admin-only", headers=bearer(token_for(user))).status_code == 403


def test_admin_can_access_admin_route(mini_client, create_user):
    user = create_user(role=UserRole.ADMIN)
    assert mini_client.get("/admin-only", headers=bearer(token_for(user))).status_code == 200


def test_route_can_allow_multiple_roles(mini_client, create_user):
    manager = create_user(phone="09121111111", role=UserRole.SHOP_MANAGER)
    admin = create_user(phone="09122222222", role=UserRole.ADMIN)
    customer = create_user(phone="09123333333", role=UserRole.CUSTOMER)

    assert mini_client.get("/managers", headers=bearer(token_for(manager))).status_code == 200
    assert mini_client.get("/managers", headers=bearer(token_for(admin))).status_code == 200
    assert mini_client.get("/managers", headers=bearer(token_for(customer))).status_code == 403


def test_role_is_taken_from_database_not_from_token(mini_client, create_user):
    customer = create_user(role=UserRole.CUSTOMER)
    forged = create_access_token(customer.id, "ADMIN")
    assert mini_client.get("/admin-only", headers=bearer(forged)).status_code == 403