"""Regression cases for rules used by more than one backend endpoint."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.modules.auth.models import RefreshToken, UserRole
from app.modules.auth.service import revoke_refresh_tokens
from app.modules.bookings.models import AppointmentStatus
from app.modules.bookings.timing import TEHRAN
from app.modules.notifications.models import Notification, NotificationType
from app.modules.workshops.models import City
from tests.workshops.support import World


def _headers(user):
    return {"Authorization": "Bearer " + create_access_token(user.id, user.role.value)}


def test_listing_and_suggestions_share_city_specialty_and_activity_filters(client, db_session):
    world = World(db_session)
    city = City(province_id=world.city.province_id, name="ری")
    db_session.add(city)
    db_session.commit()
    match = world.workshop()
    elsewhere = world.workshop(city=city)
    inactive = world.workshop(active=False)
    other_specialty = world.workshop()
    day = datetime.now(TEHRAN).date() + timedelta(days=2)
    for shop in (match, elsewhere, inactive, other_specialty):
        world.slot(shop, day)
    specialty = world.specialty(match)
    world.specialty(elsewhere)
    world.specialty(inactive)
    world.specialty(other_specialty, "برق خودرو")
    params = {"city_id": world.city.id, "specialty_id": specialty.id}
    listing = client.get("/workshops", params=params)
    suggestions = client.get("/workshops/suggestions", params=params)
    assert listing.status_code == suggestions.status_code == 200
    assert [shop["id"] for shop in listing.json()] == [match.id]
    assert [r["workshop"]["id"] for r in suggestions.json()["results"]] == [match.id]


def test_revoking_tokens_does_not_commit_caller_changes(db_session):
    world = World(db_session)
    owner = world.customer
    other = world.user()
    for user in (owner, other):
        db_session.add(
            RefreshToken(
                user_id=user.id,
                jti=str(user.id),
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            )
        )
    db_session.commit()
    owner.is_active = False
    revoke_refresh_tokens(db_session, owner.id)
    rows = db_session.scalars(select(RefreshToken).order_by(RefreshToken.id)).all()
    assert rows[0].revoked_at is not None
    assert rows[1].revoked_at is None
    db_session.rollback()
    assert owner.is_active
    assert rows[0].revoked_at is None


@pytest.mark.parametrize("outcome", ["ATTENDED", "NO_SHOW"])
def test_visit_update_notifies_both_parties_only_once(client, db_session, outcome):
    world = World(db_session)
    shop = world.workshop()
    day = datetime.now(TEHRAN).date() - timedelta(days=2)
    visit = world.appointment(world.slot(shop, day))
    url = f"/workshops/{shop.id}/appointments/{visit.id}"
    headers = _headers(shop.manager)
    assert client.patch(url, headers=headers, json={"status": outcome}).status_code == 200
    assert client.patch(url, headers=headers, json={"status": outcome}).status_code == 409
    rows = db_session.scalars(
        select(Notification).where(
            Notification.appointment_id == visit.id,
            Notification.type == NotificationType.APPOINTMENT_STATUS_CHANGED,
        )
    ).all()
    assert len(rows) == 2
    assert {row.user_id for row in rows} == {shop.manager_id, world.customer.id}


@pytest.mark.parametrize("decision,visible", [("UPHELD", False), ("DISMISSED", True)])
def test_report_decision_keeps_review_lists_and_rating_consistent(
    client, db_session, decision, visible
):
    world = World(db_session)
    shop = world.workshop()
    manager = _headers(shop.manager)
    admin = _headers(world.user(UserRole.ADMIN))
    day = datetime.now(TEHRAN).date() - timedelta(days=2)
    visit = world.appointment(world.slot(shop, day), AppointmentStatus.ATTENDED)
    review = client.post(
        "/reviews", headers=_headers(world.customer), json={"appointment_id": visit.id, "rating": 4}
    ).json()
    report = client.post(
        f"/reviews/{review['id']}/reports", headers=manager, json={"reason": "بررسی"}
    ).json()
    path = f"/admin/review-reports/{report['id']}"
    assert client.patch(path, headers=manager, json={"status": decision}).status_code == 403
    assert client.patch(path, headers=admin, json={"status": decision}).status_code == 200
    assert client.patch(path, headers=admin, json={"status": decision}).status_code == 409
    base = f"/workshops/{shop.id}"
    public = client.get(base + "/reviews").json()
    received = client.get("/reviews/received", headers=manager).json()
    rating = client.get(base + "/rating").json()
    assert len(public) == len(received) == rating["review_count"] == int(visible)
    assert rating["average_rating"] == (4 if visible else 0)
