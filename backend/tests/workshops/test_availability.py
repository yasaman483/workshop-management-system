from datetime import datetime, timedelta, time

import pytest

from app.modules.bookings.models import AppointmentStatus
from app.modules.workshops.availability import find_bookable_slots, iran_weekday
from app.modules.workshops.models import SlotStatus

from .support import NOW, TODAY, World

D1 = TODAY + timedelta(days=1)
D2 = TODAY + timedelta(days=2)


@pytest.fixture
def world(db_session):
    return World(db_session)


def find(db, **kw):
    kw.setdefault("from_date", TODAY)
    kw.setdefault("to_date", TODAY + timedelta(days=7))
    kw.setdefault("now", NOW)
    return find_bookable_slots(db, **kw)


def test_iran_weekday_convention():
    assert iran_weekday(TODAY) == 2  # Monday
    assert iran_weekday(TODAY - timedelta(days=2)) == 0  # Saturday
    assert iran_weekday(TODAY + timedelta(days=4)) == 6  # Friday


def test_remaining_capacity_counts_only_booked(world, db_session):
    shop = world.workshop()
    slot = world.slot(shop, D1, capacity=4)
    world.appointment(slot, AppointmentStatus.BOOKED)
    world.appointment(slot, AppointmentStatus.BOOKED)
    world.appointment(slot, AppointmentStatus.CANCELLED)
    world.appointment(slot, AppointmentStatus.ATTENDED)
    world.appointment(slot, AppointmentStatus.NO_SHOW)

    (item,) = find(db_session)[shop.id]
    assert (item.capacity, item.booked_count, item.remaining_capacity) == (4, 2, 2)


def test_full_slot_is_not_bookable_but_freed_slot_is(world, db_session):
    shop = world.workshop()
    slot = world.slot(shop, D1, capacity=1)
    appt = world.appointment(slot)
    assert find(db_session) == {}

    appt.status = AppointmentStatus.CANCELLED
    appt.cancelled_at = datetime.now(NOW.tzinfo)
    db_session.commit()
    assert find(db_session)[shop.id][0].remaining_capacity == 1


def test_blocked_slot_is_excluded(world, db_session):
    shop = world.workshop()
    world.slot(shop, D1, status=SlotStatus.BLOCKED)
    ok = world.slot(shop, D2)
    assert [s.slot_id for s in find(db_session)[shop.id]] == [ok.id]


def test_holiday_date_is_excluded_even_if_slot_is_open(world, db_session):
    shop = world.workshop()
    world.slot(shop, D1)
    world.holiday(shop, D1)
    ok = world.slot(shop, D2)
    assert [s.slot_id for s in find(db_session)[shop.id]] == [ok.id]


def test_slot_outside_working_hours_or_closed_day_is_excluded(world, db_session):
    shop = world.workshop(open_time=time(8), close_time=time(12))
    inside = world.slot(shop, D1, start=time(8))
    world.slot(shop, D2, start=time(12))  # 12-16 is after closing
    closed = world.workshop(open_all_days=False)
    world.slot(closed, D1)  # no working day defined at all
    found = find(db_session)
    assert [s.slot_id for s in found[shop.id]] == [inside.id]
    assert closed.id not in found


def test_inactive_workshop_is_excluded(world, db_session):
    shop = world.workshop(active=False)
    world.slot(shop, D1)
    assert find(db_session) == {}


def test_past_and_started_slots_are_excluded(world, db_session):
    shop = world.workshop()
    world.slot(shop, TODAY - timedelta(days=1))
    world.slot(shop, TODAY, start=time(8))      # started two hours ago
    world.slot(shop, TODAY, start=time(10))     # starts exactly now -> rejected like booking
    later = world.slot(shop, TODAY, start=time(12))
    assert [s.slot_id for s in find(db_session)[shop.id]] == [later.id]
    just_before = NOW - timedelta(microseconds=1)
    assert len(find(db_session, now=just_before)[shop.id]) == 2


def test_date_window_and_time_of_day_filters(world, db_session):
    shop = world.workshop()
    s_morning = world.slot(shop, D1, start=time(8))
    s_noon = world.slot(shop, D1, start=time(12))
    world.slot(shop, TODAY + timedelta(days=10))
    ids = lambda **kw: [s.slot_id for s in find(db_session, **kw)[shop.id]]  # noqa: E731
    assert ids() == [s_morning.id, s_noon.id]
    assert ids(start_after=time(12)) == [s_noon.id]
    assert ids(start_before=time(8)) == [s_morning.id]
    assert find(db_session, from_date=D2, to_date=D2) == {}


def test_shop_filter(world, db_session):
    a, b = world.workshop(), world.workshop()
    world.slot(a, D1)
    world.slot(b, D1)
    assert set(find(db_session, shop_ids=[a.id])) == {a.id}
    assert find(db_session, shop_ids=[]) == {}
    assert set(find(db_session)) == {a.id, b.id}


def test_results_are_ordered_by_date_then_time(world, db_session):
    shop = world.workshop()
    late = world.slot(shop, D2, start=time(8))
    noon = world.slot(shop, D1, start=time(12))
    early = world.slot(shop, D1, start=time(8))
    assert [s.slot_id for s in find(db_session)[shop.id]] == [early.id, noon.id, late.id]
