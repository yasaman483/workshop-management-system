"""R2 against the real PostgreSQL schema populated by the seed."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.seeds.initial_data import seed

TEHRAN_CENTRE = {"latitude": 35.7000, "longitude": 51.4000}


@pytest.fixture
def client(pg_session):
    from app.db.session import get_db
    from app.main import app

    seed(pg_session, password="Seed-Pass-1234")
    app.dependency_overrides[get_db] = lambda: (yield pg_session)
    try:
        with TestClient(app, base_url="https://testserver") as c:
            yield c
    finally:
        app.dependency_overrides.clear()


def suggestions(client, **params):
    response = client.get("/workshops/suggestions", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def window(db):
    return db.execute(text(
        "SELECT (now() AT TIME ZONE 'Asia/Tehran')::date + 1, (now() AT TIME ZONE 'Asia/Tehran')::date + 30"
    )).one()


def test_nearest_first_and_inactive_workshop_excluded(client, pg_session):
    start, end = window(pg_session)
    body = suggestions(client, **TEHRAN_CENTRE, from_date=str(start), to_date=str(end), limit=50)
    distances = [r["distance_km"] for r in body["results"]]
    assert distances == sorted(distances)
    names = [r["workshop"]["name"] for r in body["results"]]
    assert "تعمیرگاه یافت‌آباد" not in names            # inactive
    assert names[0] in {"تعمیرگاه مرکزی پیروزی", "گاراژ صادقیه", "اتوسرویس خاوران",
                        "صافکاری و نقاشی البرز"}          # a Tehran workshop is nearest
    assert len(names) == 18                              # every active workshop has open slots


def test_remaining_capacity_matches_the_database_view(client, pg_session):
    start, end = window(pg_session)
    body = suggestions(client, **TEHRAN_CENTRE, from_date=str(start), to_date=str(end),
                       limit=50, max_slots=50)
    checked = 0
    for item in body["results"]:
        for slot in item["available_slots"]:
            remaining = pg_session.execute(
                text("SELECT remaining_capacity, status::text FROM v_slot_availability WHERE slot_id = :i"),
                {"i": slot["slot_id"]},
            ).one()
            assert remaining == (slot["remaining_capacity"], "OPEN")
            assert slot["remaining_capacity"] > 0
            checked += 1
    assert checked > 100


def test_full_holiday_and_past_slots_are_never_suggested(client, pg_session):
    start, end = window(pg_session)
    body = suggestions(client, **TEHRAN_CENTRE, from_date=str(start), to_date=str(end),
                       limit=50, max_slots=50)
    offered = {s["slot_id"] for r in body["results"] for s in r["available_slots"]}
    bad = pg_session.execute(text("""
        SELECT s.id FROM time_slot s
         WHERE s.id = ANY(:ids) AND (
               s.status <> 'OPEN'
            OR s.slot_date + s.start_time <= now() AT TIME ZONE 'Asia/Tehran'
            OR EXISTS (SELECT 1 FROM workshop_holiday h
                        WHERE h.shop_id = s.shop_id AND h.holiday_date = s.slot_date)
            OR (SELECT count(*) FROM appointment a
                 WHERE a.slot_id = s.id AND a.status = 'BOOKED') >= s.capacity)
    """), {"ids": list(offered)}).all()
    assert offered and bad == []
    # the two deliberately full slots really are full and therefore absent
    full = pg_session.execute(text("""
        SELECT s.id FROM time_slot s JOIN appointment a ON a.slot_id = s.id AND a.status = 'BOOKED'
         GROUP BY s.id, s.capacity HAVING count(*) >= s.capacity""")).scalars().all()
    assert len(full) >= 2 and not (set(full) & offered)


def test_suggesting_does_not_write(client, pg_session):
    counts = "SELECT (SELECT count(*) FROM appointment), (SELECT count(*) FROM time_slot), " \
             "(SELECT sum(capacity) FROM time_slot), (SELECT count(*) FROM audit_log)"
    before = pg_session.execute(text(counts)).one()
    suggestions(client, **TEHRAN_CENTRE)
    suggestions(client)
    pg_session.rollback()
    assert pg_session.execute(text(counts)).one() == before


def test_other_city_is_nearest_when_origin_is_there(client):
    isfahan = {"latitude": 32.6546, "longitude": 51.6680}
    body = suggestions(client, **isfahan, limit=3)
    assert body["results"][0]["distance_km"] < 10
