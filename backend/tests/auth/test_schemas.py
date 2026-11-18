from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.modules.auth.models import UserRole
from app.modules.auth.schemas import UserLogin, UserRegister, UserResponse


def make(valid_user_data, **overrides):
    return UserRegister(**{**valid_user_data, **overrides})


# ---------- Register: right state ----------

def test_register_accepts_valid_data(valid_user_data):
    user = make(valid_user_data)
    assert user.first_name == "علی"
    assert user.phone == "09121234567"


def test_register_role_defaults_to_customer(valid_user_data):
    assert make(valid_user_data).role == UserRole.CUSTOMER


def test_register_accepts_shop_manager_role(valid_user_data):
    assert make(valid_user_data, role="SHOP_MANAGER").role == UserRole.SHOP_MANAGER


# ---------- phone number ----------

@pytest.mark.parametrize("phone", ["09121234567", "09351234567", "09901234567"])
def test_register_accepts_valid_phones(valid_user_data, phone):
    assert make(valid_user_data, phone=phone).phone == phone


@pytest.mark.parametrize(
    "phone",
    [
        "",
        "0912",                # short
        "091212345678",        # long
        "9121234567",          # does not start with zero
        "08121234567",         # wrong prefix
        "0912123456a",         # letters
        "0912 123 4567",       # space
        "+989121234567",       # international format
    ],
)
def test_register_rejects_invalid_phones(valid_user_data, phone):
    with pytest.raises(ValidationError):
        make(valid_user_data, phone=phone)


def test_register_converts_persian_digits_in_phone(valid_user_data):
    user = make(valid_user_data, phone="۰۹۱۲۱۲۳۴۵۶۷")
    assert user.phone == "09121234567"


# ---------- name ----------

@pytest.mark.parametrize("field", ["first_name", "last_name"])
@pytest.mark.parametrize("value", ["", "   ", "ا" * 61])
def test_register_rejects_invalid_names(valid_user_data, field, value):
    with pytest.raises(ValidationError):
        make(valid_user_data, **{field: value})


def test_register_strips_whitespace_from_names(valid_user_data):
    user = make(valid_user_data, first_name="  علی ", last_name=" رضایی  ")
    assert user.first_name == "علی"
    assert user.last_name == "رضایی"


# ---------- password  ----------

@pytest.mark.parametrize(
    "password",
    [
        "Ab1",            # short
        "abcdefgh",       # without number
        "12345678",       #  without letter 
        "",               # empty
        "a1" * 33,        # more than 66 char
    ],
)
def test_register_rejects_weak_passwords(valid_user_data, password):
    with pytest.raises(ValidationError):
        make(valid_user_data, password=password)


def test_register_accepts_minimum_valid_password(valid_user_data):
    assert make(valid_user_data, password="abcdefg1").password == "abcdefg1"


def test_register_rejects_password_longer_than_72_bytes(valid_user_data):
    with pytest.raises(ValidationError):
        make(valid_user_data, password="رمز1" * 15)


# ---------- role ----------

def test_register_rejects_admin_role(valid_user_data):
    with pytest.raises(ValidationError):
        make(valid_user_data, role="ADMIN")


def test_register_rejects_unknown_role(valid_user_data):
    with pytest.raises(ValidationError):
        make(valid_user_data, role="hacker")


# ----------  Required fields ----------

@pytest.mark.parametrize("field", ["first_name", "last_name", "phone", "password"])
def test_register_requires_all_fields(valid_user_data, field):
    del valid_user_data[field]
    with pytest.raises(ValidationError):
        UserRegister(**valid_user_data)


# ---------- login ----------

def test_login_accepts_credentials():
    data = UserLogin(phone="09121234567", password="whatever")
    assert data.phone == "09121234567"


def test_login_converts_persian_digits_in_phone():
    assert UserLogin(phone="۰۹۱۲۱۲۳۴۵۶۷", password="x").phone == "09121234567"


def test_login_does_not_validate_phone_format():
    assert UserLogin(phone="123", password="x").phone == "123"


@pytest.mark.parametrize("field", ["phone", "password"])
def test_login_rejects_empty_fields(field):
    data = {"phone": "09121234567", "password": "x", field: ""}
    with pytest.raises(ValidationError):
        UserLogin(**data)


# ---------- response ----------

def test_user_response_has_no_password_fields():
    fields = set(UserResponse.model_fields)
    assert "password" not in fields
    assert "password_hash" not in fields


def test_user_response_can_be_built_from_orm_like_object():
    obj = SimpleNamespace(
        id=1, first_name="علی", last_name="رضایی",
        phone="09121234567", role=UserRole.CUSTOMER, is_active=True,
        password_hash="secret",
    )
    response = UserResponse.model_validate(obj)
    assert response.id == 1
    assert "password_hash" not in response.model_dump()