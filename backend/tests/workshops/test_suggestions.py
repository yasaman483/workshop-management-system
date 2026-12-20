"""Service-level tests for workshop suggestions (fixed clock)."""
from datetime import timedelta, time

import pytest

from app.modules.bookings.models import AppointmentStatus
from app.modules.workshops.models import SlotStatus
from app.modules.workshops.suggestions import suggest_workshops

from .support import NOW, TODAY, World

D1 = TODAY + timedelta(days=1)
D2 = TODAY + timedelta(days=2)
ORIGIN = (35.7000, 51.4000)


@pytest.fixture
def world(db_session):
    return World(db_session)


def run(db, **kw):
    kw.setdefault("origin", ORIGIN)
    kw.setdefault("from_date", TODAY)
    kw.setdefault("to_date", TODAY + timedelta(days=7))
    kw.setdefault("now", NOW)
    return suggest_workshops(db, **kw)


def names(found):
    return [s.workshop.id for s in found]


def test_nearer_workshop_ranks_first_under_equal_conditions(world, db_session):
    far = world.workshop("32.6546", "51.6680")
    mid = world.workshop("35.8000", "51.5000")
    near = world.workshop("35.7100", "51.4100")
    for shop in (far, mid, near):
        world.slot(shop, D1)
    found = run(db_session)
    assert names(found) == [near.id, mid.id, far.id]
    assert [round(s.distance_km) for s in found] == [1, 14, 340]


def test_equal_distance_falls_back_to_earliest_slot_then_id(world, db_session):
    a, b, c = (world.workshop("35.7100", "51.4100") for _ in range(3))
    world.slot(a, D2)
    world.slot(b, D1)
    world.slot(c, D1)
    assert names(run(db_session)) == [b.id, c.id, a.id]


def test_without_origin_sorted_by_earliest_availability(world, db_session):
    late = world.workshop("35.7100", "51.4100")
    early = world.workshop("32.6546", "51.6680")
    world.slot(late, D2)
    world.slot(early, D1)
    found = run(db_session, origin=None)
    assert names(found) == [early.id, late.id]
    assert all(s.distance_km is None for s in found)


def test_invalid_origin_is_rejected(world, db_session):
    for bad in [(91, 0), (0, 181), (float("nan"), 1)]:
        with pytest.raises(ValueError):
            run(db_session, origin=bad)


def test_ineligible_workshops_are_excluded(world, db_session):
    ok = world.workshop()
    inactive = world.workshop(active=False)
    no_slots = world.workshop()
    full = world.workshop()
    blocked = world.workshop()
    holiday = world.workshop()
    past_only = world.workshop()
    world.slot(ok, D1)
    world.slot(inactive, D1)
    world.appointment(world.slot(full, D1, capacity=1))
    world.slot(blocked, D1, status=SlotStatus.BLOCKED)
    world.slot(holiday, D1)
    world.holiday(holiday, D1)
    world.slot(past_only, TODAY - timedelta(days=1))
    assert names(run(db_session)) == [ok.id]
    assert no_slots.id not in names(run(db_session))


def test_remaining_capacity_reflects_appointment_statuses(world, db_session):
    shop = world.workshop()
    slot = world.slot(shop, D1, capacity=3)
    world.appointment(slot, AppointmentStatus.BOOKED)
    world.appointment(slot, AppointmentStatus.CANCELLED)
    world.appointment(slot, AppointmentStatus.NO_SHOW)
    (item,) = run(db_session)
    assert [s.remaining_capacity for s in item.slots] == [2]


def test_only_open_slots_of_an_otherwise_eligible_shop_are_listed(world, db_session):
    shop = world.workshop()
    world.appointment(world.slot(shop, D1, time(8), capacity=1))   # full
    free = world.slot(shop, D1, time(12), capacity=1)
    (item,) = run(db_session)
    assert [s.slot_id for s in item.slots] == [free.id]


def test_filters_max_distance_city_specialty_time_and_limit(world, db_session):
    near = world.workshop("35.7100", "51.4100")
    far = world.workshop("32.6546", "51.6680")
    world.specialty(near, "برق خودرو")
    world.specialty(far, "تعمیر گیربکس")
    world.slot(near, D1, time(8))
    world.slot(far, D1, time(12))
    assert names(run(db_session, max_distance_km=50)) == [near.id]
    assert names(run(db_session, max_distance_km=0.5)) == []
    assert names(run(db_session, max_distance_km=400)) == [near.id, far.id]
    from app.modules.workshops.models import Specialty
    gearbox = db_session.query(Specialty).filter_by(name="تعمیر گیربکس").one().id
    assert names(run(db_session, specialty_ids=[gearbox])) == [far.id]
    assert names(run(db_session, city_ids=[world.city.id + 99])) == []
    assert names(run(db_session, start_after=time(12))) == [far.id]
    assert names(run(db_session, limit=1)) == [near.id]


def test_suggestion_is_read_only(world, db_session):
    shop = world.workshop()
    slot = world.slot(shop, D1, capacity=2)
    world.appointment(slot)
    from sqlalchemy import func, select
    from app.modules.bookings.models import Appointment
    from app.modules.workshops.models import TimeSlot

    def state():
        db_session.expire_all()
        return (
            db_session.scalar(select(func.count(Appointment.id))),
            db_session.scalar(select(func.count(TimeSlot.id))),
            db_session.scalar(select(TimeSlot.capacity).where(TimeSlot.id == slot.id)),
        )

    before = state()
    run(db_session)
    run(db_session)
    assert state() == before
