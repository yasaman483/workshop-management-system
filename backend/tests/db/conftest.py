"""Isolate DB test data from existing rows without modifying shared fixtures."""
from secrets import randbelow
from uuid import uuid4

import pytest
from sqlalchemy import text


@pytest.fixture
def unique_name():
    # Keep repeated names identical within a test to exercise UNIQUE constraints.
    suffix = uuid4().hex[:12]
    return lambda name: f"{name}-{suffix}"


@pytest.fixture
def make_province(make_province, unique_name):
    def create(name="تهران"):
        return make_province(unique_name(name))

    return create


@pytest.fixture
def make_specialty(make_specialty, unique_name):
    def create(name, is_active=True):
        return make_specialty(unique_name(name), is_active=is_active)

    return create


@pytest.fixture
def phone_seq(db):
    def available_numbers():
        start = randbelow(10_000_000)
        for offset in range(10_000_000):
            number = (start + offset) % 10_000_000
            if db.scalar(
                text("SELECT 1 FROM user_account WHERE phone = :phone"),
                {"phone": f"0912{number:07d}"},
            ) is None:
                yield number

    return available_numbers()


@pytest.fixture
def seed_workshop(shop):
    return shop
