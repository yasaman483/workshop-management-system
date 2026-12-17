import re
from datetime import date, timedelta

from app.core.config import settings
from app.core.security import create_access_token
from app.modules.auth.models import UserRole
from app.modules.notifications import smsir
from tests.workshops.support import World


def headers(user):
    return {"Authorization": "Bearer " + create_access_token(user.id, user.role.value)}


def test_profile_and_recovery(client, create_user, monkeypatch):
    user = create_user()
    old = headers(user)
    assert client.patch("/auth/me", headers=old, json={"phone": "09120000000"}).status_code == 403
    result = client.patch("/auth/me", headers=old, json={
        "first_name": "رضا", "last_name": "کریمی", "phone": "۰۹۱۲۰۰۰۰۰۰۰",
        "current_password": "Passw0rd1", "new_password": "NewPass123"})
    assert result.json()["phone"] == "09120000000"
    assert client.get("/auth/me", headers=old).status_code == 401
    messages = []
    monkeypatch.setattr(smsir, "send_sms", lambda phone, text: messages.append(text))
    monkeypatch.setattr(settings, "SMS_ENABLED", True)
    data = {"phone": "09120000000"}
    for _ in range(2):
        assert client.post("/auth/recovery/request", json=data).status_code == 202
    assert len(messages) == 1
    code = re.search(r"\d{6}", messages[0]).group()
    verify = "/auth/recovery/verify"
    wrong = f"{(int(code)+1)%1000000:06d}"
    assert client.post(verify, json=dict(data, code=wrong)).status_code == 400
    result = client.post(verify, json=dict(data, code=code)).json()
    assert result["must_change_password"] and "access_token" not in result
    assert client.post(verify, json=dict(data, code=code)).status_code == 400
    body = dict(data, reset_token=result["reset_token"], new_password="FinalPass123")
    token = client.post("/auth/recovery/complete", json=body).json()["access_token"]
    assert client.post("/auth/recovery/complete", json=body).status_code == 400
    assert client.get("/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 200
    assert client.post("/auth/login", json=dict(data, password="FinalPass123")).status_code == 200


def test_management_and_reviews(client, db_session):
    world = World(db_session)
    shop = world.workshop()
    admin = headers(world.user(UserRole.ADMIN))
    manager = headers(shop.manager)
    customer = headers(world.customer)
    other = world.user()
    base = f"/workshops/{shop.id}"
    slot = world.slot(shop, date.today()-timedelta(days=2))
    item = world.appointment(slot)
    path = base + f"/appointments/{item.id}"
    data = {"status":"ATTENDED", "note":"انجام شد"}
    assert client.patch(path, headers=customer, json=data).status_code == 403
    assert client.patch(path, headers=manager, json=data).json()["shop_note"] == "انجام شد"
    body = {"appointment_id":item.id, "rating":4}
    assert client.post("/reviews", headers=headers(other), json=body).status_code == 403
    assert client.post("/reviews", headers=manager, json=body).status_code == 201
    assert client.get("/reviews/received", headers=customer).json()[0]["target_type"] == "CUSTOMER"
    review = client.post("/reviews", headers=customer, json=body).json()
    assert client.post("/reviews", headers=customer, json=body).status_code == 409
    rating = base+"/rating"
    assert client.get(rating, headers=customer).json()["average_rating"] == 4
    report = client.post(f"/reviews/{review['id']}/reports", headers=manager, json={"reason":"بررسی"}).json()
    assert client.get("/notifications/unread-count", headers=admin).json()["unread_count"] == 1
    assert client.get("/admin/review-reports", headers=admin).json()[0]["report"]["id"] == report["id"]
    resolve = f"/admin/review-reports/{report['id']}"
    assert client.patch(resolve, headers=admin, json={"status":"UPHELD"}).is_success
    assert client.get(rating, headers=customer).json()["review_count"] == 0


def test_closing_slot_and_block(client, db_session):
    world = World(db_session)
    shop = world.workshop(open_all_days=False)
    base = f"/workshops/{shop.id}"
    manager = headers(shop.manager)
    day = {"weekday":1, "open_time":"08:00", "close_time":"14:00", "slots":[
        {"start_time":"08:00","end_time":"12:00","capacity":2},
        {"start_time":"12:00","end_time":"14:00","capacity":1}]}
    result = client.put(base+"/schedule", headers=manager, json={"days":[day]})
    assert len(result.json()["days"][0]["slots"]) == 2
    day["close_time"] = "15:00"
    assert client.put(base+"/schedule", headers=manager, json={"days":[day]}).status_code == 422
    slot = world.slot(shop, date.today()+timedelta(days=3))
    path = base + f"/slots/{slot.id}"
    for state in ("BLOCKED","OPEN"):
        assert client.patch(path, headers=manager, json={"status":state}).json()["status"] == state


def test_closing_remainder_is_visible_but_not_automatically_bookable(client, db_session):
    world = World(db_session)
    shop = world.workshop(open_all_days=False)
    day = {"weekday":1, "open_time":"08:00", "close_time":"14:00", "slots":[
        {"start_time":"08:00","end_time":"12:00","capacity":2}]}
    result = client.put(f"/workshops/{shop.id}/schedule", headers=headers(shop.manager), json={"days":[day]})
    saved = result.json()["days"][0]
    assert len(saved["slots"]) == 1
    assert saved["closing_remainder"] == {"start_time":"12:00:00", "end_time":"14:00:00"}


def test_recovery_attempt_limit(client, create_user, monkeypatch):
    user = create_user()
    messages = []
    monkeypatch.setattr(smsir, "send_sms", lambda phone, text: messages.append(text))
    monkeypatch.setattr(settings, "SMS_ENABLED", True)
    client.post("/auth/recovery/request", json={"phone":user.phone})
    code = re.search(r"\d{6}", messages[0]).group()
    wrong = f"{(int(code)+1)%1000000:06d}"
    for attempt in [wrong]*5 + [code]:
        assert client.post("/auth/recovery/verify", json={"phone":user.phone,"code":attempt}).status_code == 400


def test_swagger_groups(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path, operations in paths.items():
        for op in operations.values():
            assert op.get("tags") and "default" not in op["tags"]
            if path.startswith("/workshops/") and path.endswith(
                ("/slots", "/slots/{slot_id}", "/appointments/{appointment_id}", "/working-hours")
            ):
                assert op["tags"] == ["workshops"]
    assert set(paths["/auth/me"]) == {"get", "patch"}
    assert all(op["tags"] == ["auth"] for op in paths["/auth/me"].values())
