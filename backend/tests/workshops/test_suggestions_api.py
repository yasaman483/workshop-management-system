"""HTTP tests for GET /workshops/suggestions."""
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select

from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.workshops.models import SlotStatus, TimeSlot

from .support import World

URL = "/workshops/suggestions"
TODAY = datetime.now(ZoneInfo("Asia/Tehran")).date()
D1 = TODAY + timedelta(days=1)
D2 = TODAY + timedelta(days=2)
NEAR = {"latitude": 35.70, "longitude": 51.40}


@pytest.fixture
def world(db_session):
    return World(db_session)


def get(client, **params):
    return client.get(URL, params=params)


def test_endpoint_is_not_shadowed_by_workshop_id_route(client, world):
    assert get(client).status_code == 200


def test_response_contract_and_distance_order(client, world):
    far = world.workshop("32.6546", "51.6680", name="دور")
    near = world.workshop("35.7100", "51.4100", name="نزدیک")
    world.specialty(near)
    world.slot(far, D1, capacity=2)
    world.appointment(world.slot(near, D1, capacity=3))
    world.slot(near, D2, capacity=2)

    body = get(client, **NEAR).json()
    assert body["sorted_by"] == "distance"
    assert body["origin"] == NEAR
    assert [r["workshop"]["name"] for r in body["results"]] == ["نزدیک", "دور"]
    first = body["results"][0]
    assert 0 < first["distance_km"] < 3
    assert first["workshop"]["id"] == near.id
    assert first["workshop"]["latitude"] == pytest.approx(35.71)
    assert first["workshop"]["specialty_ids"]
    assert first["available_slot_count"] == 2
    assert [s["remaining_capacity"] for s in first["available_slots"]] == [2, 2]
    assert set(first["available_slots"][0]) == {
        "slot_id", "slot_date", "start_time", "end_time", "remaining_capacity"}
    assert body["results"][1]["distance_km"] == pytest.approx(340, abs=10)


def test_without_coordinates_distance_is_null_and_sorted_by_availability(client, world):
    late = world.workshop("35.7100", "51.4100")
    early = world.workshop("32.6546", "51.6680")
    world.slot(late, D2)
    world.slot(early, D1)
    body = get(client).json()
    assert body["origin"] is None and body["sorted_by"] == "earliest_availability"
    assert [r["workshop"]["id"] for r in body["results"]] == [early.id, late.id]
    assert all(r["distance_km"] is None for r in body["results"])


@pytest.mark.parametrize("params", [
    {"latitude": 35.7},
    {"longitude": 51.4},
    {"latitude": 91, "longitude": 51.4},
    {"latitude": -90.0001, "longitude": 0},
    {"latitude": 0, "longitude": 180.0001},
    {"latitude": "abc", "longitude": 1},
    {"latitude": "nan", "longitude": 1},
    {"latitude": 1, "longitude": "inf"},
    {"max_distance_km": 10},
    {"max_distance_km": 0, "latitude": 1, "longitude": 1},
    {"limit": 0}, {"limit": 51}, {"max_slots": 0}, {"max_slots": 51},
    {"from_date": "2026-13-01"},
    {"from_date": "2026-12-20", "to_date": "2026-12-19"},
    {"from_date": "2026-12-01", "to_date": "2027-01-15"},
    {"start_after": "12:00", "start_before": "08:00"},
    {"city_id": 0}, {"specialty_id": -1},
])
def test_invalid_input_returns_422(client, world, params):
    assert get(client, **params).status_code == 422


@pytest.mark.parametrize("lat, lon", [(90, 180), (-90, -180), (0, 0)])
def test_boundary_coordinates_are_accepted(client, world, lat, lon):
    shop = world.workshop()
    world.slot(shop, D1)
    response = get(client, latitude=lat, longitude=lon)
    assert response.status_code == 200
    assert response.json()["results"][0]["distance_km"] > 0


def test_window_boundary_31_days_ok_and_from_date_in_past_is_harmless(client, world):
    shop = world.workshop()
    world.slot(shop, D1)
    assert get(client, from_date=TODAY, to_date=TODAY + timedelta(days=30)).status_code == 200
    assert get(client, from_date=TODAY, to_date=TODAY + timedelta(days=31)).status_code == 422
    past = get(client, from_date=TODAY - timedelta(days=5), to_date=TODAY + timedelta(days=1))
    assert past.status_code == 200 and len(past.json()["results"]) == 1


def test_default_window_is_seven_days(client, world):
    shop = world.workshop()
    world.slot(shop, TODAY + timedelta(days=6))
    world.slot(shop, TODAY + timedelta(days=7))
    body = get(client).json()
    assert body["to_date"] == (TODAY + timedelta(days=6)).isoformat()
    assert body["results"][0]["available_slot_count"] == 1


def test_excluded_cases_never_appear(client, world):
    ok = world.workshop()
    world.slot(ok, D1)
    world.slot(world.workshop(active=False), D1)
    world.appointment(world.slot(world.workshop(), D1, capacity=1))
    world.slot(world.workshop(), D1, status=SlotStatus.BLOCKED)
    holiday = world.workshop()
    world.slot(holiday, D1)
    world.holiday(holiday, D1)
    world.slot(world.workshop(), TODAY - timedelta(days=1))
    assert [r["workshop"]["id"] for r in get(client, **NEAR).json()["results"]] == [ok.id]


def test_slot_becomes_available_again_after_cancellation(client, world, db_session):
    shop = world.workshop()
    appt = world.appointment(world.slot(shop, D1, capacity=1))
    assert get(client).json()["results"] == []
    appt.status = AppointmentStatus.CANCELLED
    appt.cancelled_at = datetime.now(ZoneInfo("UTC"))
    db_session.commit()
    assert get(client).json()["results"][0]["available_slots"][0]["remaining_capacity"] == 1


def test_max_slots_and_limit_truncate_results_but_not_the_count(client, world):
    shops = [world.workshop(f"35.7{i}00", "51.4000") for i in range(3)]
    for shop in shops:
        for day in range(1, 5):
            world.slot(shop, TODAY + timedelta(days=day))
    body = get(client, **NEAR, max_slots=2, limit=2).json()
    assert len(body["results"]) == 2
    assert all(len(r["available_slots"]) == 2 and r["available_slot_count"] == 4
               for r in body["results"])


def test_time_of_day_and_max_distance_filters(client, world):
    near = world.workshop("35.7100", "51.4100")
    far = world.workshop("32.6546", "51.6680")
    world.slot(near, D1, time(8))
    world.slot(far, D1, time(12))
    assert len(get(client, **NEAR, max_distance_km=50).json()["results"]) == 1
    only_far = get(client, start_after="12:00").json()["results"]
    assert [r["workshop"]["id"] for r in only_far] == [far.id]


def test_request_does_not_create_or_change_anything(client, world, db_session):
    shop = world.workshop()
    slot = world.slot(shop, D1, capacity=2)
    world.appointment(slot)

    def snapshot():
        db_session.expire_all()
        return (
            db_session.scalar(select(func.count(Appointment.id))),
            db_session.scalar(select(func.count(TimeSlot.id))),
            db_session.scalar(select(TimeSlot.capacity).where(TimeSlot.id == slot.id)),
        )

    before = snapshot()
    for _ in range(3):
        assert get(client, **NEAR).status_code == 200
    assert snapshot() == before


def test_post_is_not_allowed(client, world):
    assert client.post(URL, json={}).status_code == 405
