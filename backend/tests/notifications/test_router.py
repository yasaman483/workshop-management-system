import pytest

from app.main import app  # Registers application models before fixtures run.
from app.core.security import create_access_token
from app.modules.auth.models import UserRole
from app.modules.notifications.models import Notification, NotificationType


@pytest.fixture
def notification_world(db_session, create_user):
    owner = create_user(phone="09121110001")
    other = create_user(phone="09121110002")

    def add(user, title):
        notification = Notification(
            user_id=user.id,
            type=NotificationType.APPOINTMENT_BOOKED,
            title=title,
            body="نوبت شما تأیید شد.",
        )
        db_session.add(notification)
        db_session.commit()
        db_session.refresh(notification)
        return notification

    first = add(owner, "اعلان اول")
    second = add(owner, "اعلان دوم")
    foreign = add(other, "اعلان کاربر دیگر")

    token = create_access_token(owner.id, owner.role.value)

    return {
        "headers": {"Authorization": f"Bearer {token}"},
        "first": first,
        "second": second,
        "foreign": foreign,
    }


def test_list_is_private_and_paginated(client, notification_world):
    world = notification_world

    response = client.get(
        "/notifications",
        params={"limit": 1},
        headers=world["headers"],
    )
    assert response.status_code == 200
    data = response.json()
    assert [item["id"] for item in data["items"]] == [world["second"].id]
    assert data["next_before_id"] == world["second"].id

    response = client.get(
        "/notifications",
        params={"limit": 1, "before_id": data["next_before_id"]},
        headers=world["headers"],
    )
    assert response.status_code == 200
    data = response.json()
    assert [item["id"] for item in data["items"]] == [world["first"].id]
    assert data["next_before_id"] is None


def test_read_updates_count_and_preserves_first_read_time(
    client, notification_world
):
    world = notification_world
    headers = world["headers"]

    response = client.get("/notifications/unread-count", headers=headers)
    assert response.json() == {"unread_count": 2}

    path = f"/notifications/{world['first'].id}/read"
    response = client.patch(path, headers=headers)
    assert response.status_code == 200
    assert response.json()["is_read"] is True
    first_read_at = response.json()["read_at"]
    assert first_read_at is not None

    response = client.patch(path, headers=headers)
    assert response.status_code == 200
    assert response.json()["read_at"] == first_read_at

    response = client.get("/notifications/unread-count", headers=headers)
    assert response.json() == {"unread_count": 1}


def test_cannot_read_another_users_notification(
    client, db_session, notification_world
):
    world = notification_world
    response = client.patch(
        f"/notifications/{world['foreign'].id}/read",
        headers=world["headers"],
    )
    assert response.status_code == 404

    db_session.refresh(world["foreign"])
    assert world["foreign"].is_read is False
    assert world["foreign"].read_at is None


def test_missing_notification_returns_404(client, notification_world):
    response = client.patch(
        "/notifications/999999/read",
        headers=notification_world["headers"],
    )
    assert response.status_code == 404


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/notifications"),
        ("GET", "/notifications/unread-count"),
        ("PATCH", "/notifications/1/read"),
    ],
)
def test_authentication_is_required(client, method, path):
    assert client.request(method, path).status_code == 401


@pytest.mark.parametrize("role", [UserRole.SHOP_MANAGER, UserRole.ADMIN])
def test_other_roles_have_private_inboxes(client, create_user, role):
    user = create_user(phone="09121110003", role=role)
    token = create_access_token(user.id, role.value)
    headers = {"Authorization": f"Bearer {token}"}

    for method, path in [
        ("GET", "/notifications"),
        ("GET", "/notifications/unread-count"),
        ("PATCH", "/notifications/1/read"),
    ]:
        assert client.request(method, path, headers=headers).status_code == (404 if method == "PATCH" else 200)


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"before_id": 0},
    ],
)
def test_invalid_pagination_returns_422(client, notification_world, params):
    response = client.get(
        "/notifications",
        params=params,
        headers=notification_world["headers"],
    )
    assert response.status_code == 422


def test_user_without_notifications_gets_empty_results(client, create_user):
    user = create_user(phone="09121110004")
    token = create_access_token(user.id, user.role.value)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/notifications", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"items": [], "next_before_id": None}

    response = client.get("/notifications/unread-count", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"unread_count": 0}