"""API fixtures use the real app and database. No ORM overrides or forged JWTs."""

import os
import re
from itertools import count

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import engine
from app.main import app
from app.modules.notifications import smsir

ADMIN = "09129999999"
PASSWORD = "TestOnly!2031"
numbers = count(100001)


@pytest.fixture
def api(monkeypatch, tmp_path):
    name = os.getenv("WORKSHOP_CHECK_DATABASE", "")
    if not name:
        pytest.skip("Run python scripts/check_backend.py --suite integration")
    assert re.fullmatch(r"workshop_check_[0-9a-f]{32}", name)
    assert engine.url.database == name and engine.dialect.name == "postgresql"
    assert not app.dependency_overrides
    monkeypatch.setattr(settings, "ADMIN_PHONE", ADMIN)
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", PASSWORD)
    monkeypatch.setattr(settings, "MEDIA_ROOT", str(tmp_path))
    monkeypatch.setattr(settings, "SMS_ENABLED", False)

    def unexpected_sms(*args, **kwargs):
        pytest.fail("No real SMS allowed in integration tests")

    monkeypatch.setattr(smsir, "send_sms", unexpected_sms)
    with TestClient(app, base_url="https://testserver") as client:
        yield client


@pytest.fixture
def account(api):
    def create(role="CUSTOMER"):
        phone = ADMIN if role == "ADMIN" else f"0912{next(numbers):07d}"
        credentials = {"phone": phone, "password": PASSWORD}
        if role != "ADMIN":
            response = api.post(
                "/auth/register",
                json=dict(credentials, first_name="علی", last_name="محمدی", role=role),
            )
            assert response.status_code == 201, response.text
        login = api.post("/auth/login", json=credentials)
        assert login.status_code == 200
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        api.cookies.clear()  # Each actor uses only its own access token.
        profile = api.get("/auth/me", headers=headers).json()
        assert profile["role"] == role and profile["phone"] == phone
        return headers

    return create
