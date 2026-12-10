import pytest
from sqlalchemy import func, select

from app.core.security import verify_password
from app.modules.auth.models import User, UserRole
from app.modules.auth.service import login


@pytest.fixture
def new_admin_data():
    return {
        "first_name": "سارا",
        "last_name": "احمدی",
        "phone": "09123334444",
        "password": "Passw0rd1",
    }


def _admin_count(db_session) -> int:
    return db_session.scalar(
        select(func.count()).select_from(User).where(User.role == UserRole.ADMIN)
    )


def test_admin_can_create_another_admin(
    client, db_session, admin_user, auth_header, new_admin_data
):
    response = client.post(
        "/admin/admins", json=new_admin_data, headers=auth_header(admin_user)
    )

    assert response.status_code == 201
    data = response.json()
    assert data["phone"] == "09123334444"
    assert data["role"] == "ADMIN"
    assert data["is_active"] is True
    assert "password_hash" not in data
    assert "password" not in data

    created = db_session.scalar(select(User).where(User.phone == "09123334444"))
    assert created is not None
    assert created.role == UserRole.ADMIN


def test_created_admin_password_is_hashed(
    client, db_session, admin_user, auth_header, new_admin_data
):
    client.post("/admin/admins", json=new_admin_data, headers=auth_header(admin_user))

    created = db_session.scalar(select(User).where(User.phone == "09123334444"))
    assert created.password_hash != "Passw0rd1"
    assert verify_password("Passw0rd1", created.password_hash)


def test_created_admin_can_log_in(
    client, db_session, admin_user, auth_header, new_admin_data
):
    client.post("/admin/admins", json=new_admin_data, headers=auth_header(admin_user))

    tokens = login(db_session, "09123334444", "Passw0rd1")
    assert tokens.access_token


def test_persian_digits_in_phone_are_normalized(
    client, db_session, admin_user, auth_header, new_admin_data
):
    new_admin_data["phone"] = "۰۹۱۲۳۳۳۴۴۴۴"
    response = client.post(
        "/admin/admins", json=new_admin_data, headers=auth_header(admin_user)
    )

    assert response.status_code == 201
    assert response.json()["phone"] == "09123334444"


def test_duplicate_phone_returns_409(
    client, create_user, admin_user, auth_header, new_admin_data
):
    create_user(phone="09123334444", role=UserRole.CUSTOMER)

    response = client.post(
        "/admin/admins", json=new_admin_data, headers=auth_header(admin_user)
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    "field,value",
    [
        ("phone", "12345"),
        ("phone", "08123334444"),
        ("password", "short1"),
        ("password", "onlyletters"),
        ("password", "12345678"),
        ("first_name", "   "),
        ("last_name", ""),
    ],
)
def test_invalid_input_returns_422(
    client, db_session, admin_user, auth_header, new_admin_data, field, value
):
    new_admin_data[field] = value
    before = _admin_count(db_session)

    response = client.post(
        "/admin/admins", json=new_admin_data, headers=auth_header(admin_user)
    )

    assert response.status_code == 422
    assert _admin_count(db_session) == before


def test_missing_field_returns_422(client, admin_user, auth_header, new_admin_data):
    del new_admin_data["password"]
    response = client.post(
        "/admin/admins", json=new_admin_data, headers=auth_header(admin_user)
    )
    assert response.status_code == 422


def test_customer_cannot_create_admin_and_nothing_is_created(
    client, db_session, customer_user, auth_header, new_admin_data
):
    before = _admin_count(db_session)

    response = client.post(
        "/admin/admins", json=new_admin_data, headers=auth_header(customer_user)
    )

    assert response.status_code == 403
    assert _admin_count(db_session) == before