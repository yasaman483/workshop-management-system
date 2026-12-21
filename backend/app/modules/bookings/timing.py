"""Wall-clock rules for Tehran workshop slots. Callers supply the current instant."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..workshops.models import TimeSlot

TEHRAN = ZoneInfo("Asia/Tehran")


def slot_start(slot: TimeSlot) -> datetime:
    return datetime.combine(slot.slot_date, slot.start_time, tzinfo=TEHRAN)


def change_deadline_passed(slot: TimeSlot, hours: int, now: datetime) -> bool:
    """A request exactly at the configured deadline is still allowed."""
    return slot_start(slot) - now < timedelta(hours=hours)
