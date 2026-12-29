"""Cross-module journeys on a migrated PostgreSQL instance."""

import re
from datetime import datetime, timedelta, timezone
from io import BytesIO
from itertools import count
from zoneinfo import ZoneInfo

import pytest
from PIL import Image

from app.core.config import settings
from app.modules.notifications import smsir
from app.modules.workshops import operations

plates = count(301)


def vehicle(api, customer):
    brands = api.get("/vehicle-brands", headers=customer).json()
    models = api.get(f"/vehicle-brands/{brands[0]['id']}/models", headers=customer).json()
    data = dict(
        model_id=models[0]["id"],
        plate_left="12",
        plate_serial=str(next(plates)),
        plate_letter="ب",
        plate_region="11",
    )
    response = api.post("/vehicles", json=data, headers=customer)
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture
def schedule(api, account):
    return create_schedule(api, account("SHOP_MANAGER"))


def create_schedule(api, manager):
    city = api.get("/workshops/cities").json()[0]["id"]
    specialty = api.get("/workshops/specialties").json()[0]["id"]
    created = api.post(
        "/workshops",
        headers=manager,
        json={
            "city_id": city,
            "name": "تعمیرگاه آزمایشی",
            "phone": "02112345678",
            "address": "خیابان بهار",
            "latitude": 35.7,
            "longitude": 51.4,
            "specialty_ids": [specialty],
        },
    )
    assert created.status_code == 201, created.text
    shop = created.json()["id"]
    base = f"/workshops/{shop}"
    day = datetime.now(ZoneInfo("Asia/Tehran")).date() + timedelta(days=4)
    hours = {
        "weekday": (day.weekday() + 2) % 7,
        "open_time": "08:00",
        "close_time": "14:00",
        "slots": [
            {"start_time": "08:00", "end_time": "12:00", "capacity": 1},
            {"start_time": "12:00", "end_time": "14:00", "capacity": 1},
        ],
    }
    response = api.put(base + "/schedule", headers=manager, json={"days": [hours]})
    assert response.status_code == 200, response.text
    dates = {"from_date": str(day), "to_date": str(day)}
    generated = api.post(base + "/slots/generate", json=dates, headers=manager)
    assert generated.json()["created_count"] == 2, generated.text
    slots = api.get(base + "/availability", params=dates).json()
    assert [s["availability"] for s in slots] == ["OPEN", "OPEN"]
    return manager, shop, dates, [s["slot_id"] for s in slots]


def book(api, customer, car, slot, expected=201):
    response = api.post(
        "/appointments", headers=customer, json={"vehicle_id": car, "slot_id": slot}
    )
    assert response.status_code == expected, response.text
    return response.json()


def test_capacity_reschedule_cancel_and_rebook(api, account, schedule):
    manager, shop, dates, (first, second) = schedule
    customer, other = account(), account()
    car, other_car = vehicle(api, customer), vehicle(api, other)
    base = f"/workshops/{shop}"

    def availability():
        return [s["availability"] for s in api.get(base + "/availability", params=dates).json()]

    booking = book(api, customer, car, first)
    url = f"/appointments/{booking['id']}"
    assert availability() == ["FULL", "OPEN"]
    assert book(api, other, other_car, first, 409)["detail"] == "Slot is full"
    book(api, customer, car, second, 409)
    assert api.get(url, headers=other).status_code == 404
    changed = api.post(url + "/reschedule", headers=customer, json={"new_slot_id": second})
    assert changed.json()["slot_id"] == second
    assert availability() == ["OPEN", "FULL"]
    assert api.post(url + "/cancel", headers=customer, json={}).json()["status"] == "CANCELLED"
    assert availability() == ["OPEN", "OPEN"]
    for actor in (manager, customer):
        items = api.get("/notifications", headers=actor).json()["items"]
        assert {n["type"] for n in items if n["appointment_id"] == booking["id"]} == {
            "APPOINTMENT_BOOKED",
            "APPOINTMENT_RESCHEDULED",
            "APPOINTMENT_CANCELLED",
        }
    customer_items = api.get("/notifications", headers=customer).json()["items"]
    notice = next(n for n in customer_items if n["appointment_id"] == booking["id"])
    path = f"/notifications/{notice['id']}/read"
    assert api.patch(path, headers=other).status_code == 404
    assert api.patch(path, headers=customer).json()["is_read"] is True
    assert book(api, other, other_car, second)["status"] == "BOOKED"


def test_visit_history_reviews_access_and_moderation(api, account, schedule, monkeypatch):
    manager, shop, _, (first, _) = schedule
    customer, stranger, admin = account(), account("SHOP_MANAGER"), account("ADMIN")
    car = vehicle(api, customer)
    base = f"/workshops/{shop}"
    appointment = book(api, customer, car, first)["id"]
    visit = base + f"/appointments/{appointment}"
    decision = {"status": "ATTENDED", "note": "بررسی انجام شد"}
    assert api.patch(visit, headers=stranger, json=decision).status_code == 404
    assert api.patch(visit, headers=manager, json=decision).status_code == 409
    # Advance only the decision clock. Booking deadlines and DB triggers stay real.
    with monkeypatch.context() as change:
        change.setattr(
            operations, "visit_clock", lambda: datetime.now(timezone.utc) + timedelta(days=5)
        )
        assert api.patch(visit, headers=manager, json=decision).status_code == 200
    history = api.get(f"/vehicles/{car}/appointment-history", headers=customer).json()
    assert history[0]["status"] == "ATTENDED" and history[0]["shop_note"] == decision["note"]
    for actor, rating, comment in [(manager, 5, "وقت‌شناس"), (customer, 4, "خوب")]:
        result = api.post(
            "/reviews",
            headers=actor,
            json={"appointment_id": appointment, "rating": rating, "comment": comment},
        )
        assert result.status_code == 201, result.text
    public = api.get(base + "/reviews").json()
    assert len(public) == 1 and public[0]["rating"] == 4 and "reviewer_id" not in public[0]
    assert api.get(base + "/rating").json()["average_rating"] == 4
    # A different shop can read the prior rating only while its own booking is active.
    next_manager, _, _, next_slots = create_schedule(api, account("SHOP_MANAGER"))
    next_id = book(api, customer, car, next_slots[0])["id"]
    private = f"/appointments/{next_id}/customer-reviews"
    assert api.get(private, headers=stranger).status_code == 404
    assert api.get(private, headers=customer).status_code == 403
    assert api.get(private, headers=manager).status_code == 404
    customer_reviews = api.get(private, headers=next_manager).json()
    assert customer_reviews["average_rating"] == 5
    assert customer_reviews["reviews"][0]["comment"] == "وقت‌شناس"
    assert api.post(f"/appointments/{next_id}/cancel", headers=customer, json={}).is_success
    assert api.get(private, headers=next_manager).status_code == 404
    report = api.post(
        f"/reviews/{public[0]['id']}/reports", headers=manager, json={"reason": "بررسی"}
    )
    assert report.status_code == 201, report.text
    path = f"/admin/review-reports/{report.json()['id']}"
    assert api.patch(path, headers=manager, json={"status": "UPHELD"}).status_code == 403
    assert api.patch(path, headers=admin, json={"status": "UPHELD"}).status_code == 200
    assert api.get(base + "/reviews").json() == []
    assert api.get(base + "/rating").json()["review_count"] == 0


def test_photo_block_and_deactivation_affect_discovery(api, account, schedule):
    manager, shop, dates, (first, second) = schedule
    base = f"/workshops/{shop}"
    image = BytesIO()
    Image.new("RGB", (20, 20), "blue").save(image, "PNG")
    upload = api.post(
        base + "/images", headers=manager, files={"file": ("a.png", image.getvalue(), "image/png")}
    )
    assert upload.status_code == 201, upload.text
    photo = api.get(upload.json()["url"])
    assert photo.status_code == 200 and photo.headers["content-type"] == "image/jpeg"

    def suggested_slots():
        rows = api.get("/workshops/suggestions", params={**dates, "limit": 50}).json()["results"]
        return {
            s["slot_id"] for r in rows if r["workshop"]["id"] == shop for s in r["available_slots"]
        }

    assert suggested_slots() == {first, second}
    assert api.patch(
        base + f"/slots/{first}", headers=manager, json={"status": "BLOCKED"}
    ).is_success
    assert suggested_slots() == {second}
    admin = account("ADMIN")
    assert api.post(
        "/admin" + base + "/deactivate", headers=admin, json={"reason": "توقف موقت"}
    ).is_success
    assert not suggested_slots()
    assert api.get(base + "/availability", params=dates).json() == []
    assert api.post("/admin" + base + "/activate", headers=admin).is_success
    assert suggested_slots() == {second}


def test_recovery_revokes_old_session_and_preserves_vehicle(api, account, monkeypatch):
    customer = account()
    car = vehicle(api, customer)
    profile = api.get("/auth/me", headers=customer).json()
    messages = []
    monkeypatch.setattr(smsir, "send_sms", lambda phone, text: messages.append((phone, text)))
    monkeypatch.setattr(settings, "SMS_ENABLED", True)
    data = {"phone": profile["phone"]}
    assert api.post("/auth/recovery/request", json=data).status_code == 202
    assert len(messages) == 1 and messages[0][0] == profile["phone"]
    code = re.search(r"[0-9]{6}", messages[0][1]).group()
    result = api.post("/auth/recovery/verify", json=dict(data, code=code)).json()
    assert result["must_change_password"] and "access_token" not in result
    payload = dict(data, reset_token=result["reset_token"], new_password="Replacement2028")
    completed = api.post("/auth/recovery/complete", json=payload)
    assert completed.status_code == 200
    assert api.post("/auth/recovery/complete", json=payload).status_code == 400
    assert api.get("/auth/me", headers=customer).status_code == 401
    fresh = {"Authorization": "Bearer " + completed.json()["access_token"]}
    assert api.get("/vehicles", headers=fresh).json()[0]["id"] == car
    assert api.post("/auth/logout").status_code == 204
    assert api.post("/auth/refresh").status_code == 401


def test_holiday_removal_restores_booking_and_manual_block_is_respected(api, account, schedule):
    manager, shop, dates, _ = schedule
    day = (datetime.fromisoformat(dates["from_date"]).date() + timedelta(days=7)).isoformat()
    window = {"from_date": day, "to_date": day}
    base = f"/workshops/{shop}"
    holiday = api.post(base + "/holidays", headers=manager, json={"holiday_date": day})
    assert holiday.status_code == 201, holiday.text
    assert (
        api.post(base + "/slots/generate", headers=manager, json=window).json()["created_count"]
        == 2
    )
    assert api.get(base + "/availability", params=window).json() == []
    slots = api.get(base + "/slots", headers=manager, params={"slot_date": day}).json()
    assert len(slots) == 2 and all(s["status"] == "BLOCKED" for s in slots)
    first, second = [s["id"] for s in slots]
    customer = account()
    car = vehicle(api, customer)
    book(api, customer, car, first, 409)
    assert (
        api.patch(base + f"/slots/{first}", headers=manager, json={"status": "OPEN"}).status_code
        == 409
    )
    assert (
        api.delete(base + f"/holidays/{holiday.json()['id']}", headers=manager).status_code == 204
    )
    assert api.patch(
        base + f"/slots/{second}", headers=manager, json={"status": "BLOCKED"}
    ).is_success
    assert [s["slot_id"] for s in api.get(base + "/availability", params=window).json()] == [first]
    book(api, customer, car, second, 409)
    assert book(api, customer, car, first)["status"] == "BOOKED"


def test_manager_cancellation_releases_capacity_and_prevents_reviews(api, account, schedule):
    manager, shop, dates, (first, _) = schedule
    customer = account()
    car = vehicle(api, customer)
    item = book(api, customer, car, first)
    path = f"/workshops/{shop}/appointments/{item['id']}"
    cancelled = api.patch(path, headers=manager, json={"status": "CANCELLED", "note": "توقف پذیرش"})
    assert cancelled.status_code == 200, cancelled.text
    assert api.get(f"/appointments/{item['id']}", headers=customer).json()["status"] == "CANCELLED"
    for actor in (manager, customer):
        assert (
            api.post(
                "/reviews", headers=actor, json={"appointment_id": item["id"], "rating": 5}
            ).status_code
            == 409
        )
    assert (
        api.get(f"/workshops/{shop}/availability", params=dates).json()[0]["availability"] == "OPEN"
    )
    assert book(api, customer, car, first)["id"] != item["id"]


def test_emergency_holiday_cancels_bookings_and_sends_once(api, account, schedule, monkeypatch):
    from app.modules.notifications import sms_worker

    manager, shop, dates, slots = schedule
    base = f"/workshops/{shop}"
    customers = [account(), account()]
    bookings = [
        book(api, customer, vehicle(api, customer), slot)["id"]
        for customer, slot in zip(customers, slots, strict=True)
    ]
    phones = [api.get("/auth/me", headers=c).json()["phone"] for c in customers]
    sent = []

    def fake_send(phone, message):
        sent.append((phone, message))
        return str(len(sent))

    monkeypatch.setattr(sms_worker, "send_sms", fake_send)
    monkeypatch.setattr(settings, "SMS_ENABLED", True)
    data = {"holiday_date": dates["from_date"], "reason": "خرابی تجهیزات"}
    assert api.post(base + "/holidays", headers=account("SHOP_MANAGER"), json=data).status_code == 404
    holiday = api.post(base + "/holidays", headers=manager, json=data)
    assert holiday.status_code == 201, holiday.text
    assert api.post(base + "/holidays", headers=manager, json=data).status_code == 409
    assert api.get(base + "/availability", params=dates).json() == []
    sms_worker.process_sms_queue()
    sms_worker.process_sms_queue()
    assert len(sent) == 2
    for customer, phone, bid in zip(customers, phones, bookings, strict=True):
        notices = api.get("/notifications", headers=customer).json()["items"]
        bodies = [n["body"] for n in notices if n["appointment_id"] == bid
                  and n["type"] == "APPOINTMENT_CANCELLED"]
        assert len(bodies) == 1 and "تعطیلی تعمیرگاه" in bodies[0]
        assert (phone, bodies[0]) in sent
    assert api.delete(base + f"/holidays/{holiday.json()['id']}", headers=manager).status_code == 204
    for customer, bid in zip(customers, bookings, strict=True):
        assert api.get(f"/appointments/{bid}", headers=customer).json()["status"] == "CANCELLED"


def test_emergency_holiday_empty_slots_preserves_manual_block(api, schedule):
    manager, shop, dates, (first, second) = schedule
    base = f"/workshops/{shop}"
    assert api.patch(
        base + f"/slots/{second}", headers=manager, json={"status": "BLOCKED"}
    ).is_success
    result = api.post(base + "/holidays", headers=manager, json={"holiday_date": dates["from_date"]})
    assert result.status_code == 201, result.text
    assert api.get(base + "/availability", params=dates).json() == []
    assert api.delete(base + f"/holidays/{result.json()['id']}", headers=manager).status_code == 204
    assert [s["slot_id"] for s in api.get(base + "/availability", params=dates).json()] == [first]


def test_holiday_preserves_other_dates_and_prior_cancellations(api, account, schedule):
    manager, shop, dates, (first, second) = schedule
    customer = account()
    base = f"/workshops/{shop}"
    car = vehicle(api, customer)
    cancelled = book(api, customer, car, first)["id"]
    assert api.post(f"/appointments/{cancelled}/cancel", headers=customer, json={}).is_success
    affected = book(api, customer, car, second)["id"]
    later = (datetime.fromisoformat(dates["from_date"]).date() + timedelta(days=7)).isoformat()
    window = {"from_date": later, "to_date": later}
    assert api.post(base + "/slots/generate", json=window, headers=manager).is_success
    slot = api.get(base + "/availability", params=window).json()[0]["slot_id"]
    unaffected = book(api, customer, vehicle(api, customer), slot)["id"]
    assert api.post(
        base + "/holidays", headers=manager, json={"holiday_date": dates["from_date"]}
    ).status_code == 201
    assert api.get(f"/appointments/{unaffected}", headers=customer).json()["status"] == "BOOKED"
    notices = api.get("/notifications", headers=customer).json()["items"]
    assert sorted(n["appointment_id"] for n in notices if n["type"] == "APPOINTMENT_CANCELLED") == [
        cancelled, affected
    ]


def test_holiday_failure_rolls_back_cancellation_and_queue(api, account, schedule, monkeypatch):
    from sqlalchemy import select

    from app.db.session import SessionLocal
    from app.modules.notifications.models import Notification, SMSLog
    from app.modules.workshops import service

    manager, shop, dates, (first, _) = schedule
    customer = account()
    bid = book(api, customer, vehicle(api, customer), first)["id"]
    base = f"/workshops/{shop}"
    original = service.stage_manager_cancellation

    def fail_after_staging(db, *args):
        original(db, *args)
        db.flush()
        raise RuntimeError("simulated failure")

    monkeypatch.setattr(settings, "SMS_ENABLED", True)
    monkeypatch.setattr(service, "stage_manager_cancellation", fail_after_staging)
    with pytest.raises(RuntimeError, match="simulated failure"):
        api.post(base + "/holidays", headers=manager, json={"holiday_date": dates["from_date"]})
    assert api.get(base + "/holidays", headers=manager).json() == []
    assert api.get(f"/appointments/{bid}", headers=customer).json()["status"] == "BOOKED"
    assert len(api.get(base + "/availability", params=dates).json()) == 2
    with SessionLocal() as db:
        assert db.scalar(
            select(SMSLog.id).join(Notification).where(Notification.appointment_id == bid)
        ) is None
