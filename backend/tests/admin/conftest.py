import pytest

from app.core.security import create_access_token
from app.modules.auth.models import UserRole


@pytest.fixture
def admin_user(create_user):
    return create_user(phone="09120000001", role=UserRole.ADMIN)


@pytest.fixture
def manager_user(create_user):
    return create_user(phone="09120000002", role=UserRole.SHOP_MANAGER)


@pytest.fixture
def customer_user(create_user):
    return create_user(phone="09120000003", role=UserRole.CUSTOMER)


@pytest.fixture
def auth_header():
    def _header(user):
        role = getattr(user.role, "value", user.role)
        token = create_access_token(user.id, role)
        return {"Authorization": f"Bearer {token}"}

    return _header