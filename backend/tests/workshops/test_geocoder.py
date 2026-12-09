from decimal import Decimal
from urllib.error import URLError

import pytest
from fastapi import HTTPException

from app.modules.workshops import service
from app.modules.workshops.models import City, Province, Specialty


@pytest.fixture
def no_wait(monkeypatch):
    monkeypatch.setattr(service.time_module, 'sleep', lambda seconds: None)


@pytest.fixture
def clear_cache():
    service._cache.clear()
    yield
    service._cache.clear()


class FakeSession:
    def __init__(self, results=None, error=None):
        self.results, self.error, self.calls = results, error, []

    def fetch(self, url, timeout):
        self.calls.append(url)
        if self.error is not None:
            raise self.error
        return self.results


def run(fake, monkeypatch):
    monkeypatch.setattr(service, '_session', fake)
    return service.resolve_coordinates('تهران', 'میدان آزادی')


def test_success_returns_rounded_coordinates(no_wait, clear_cache, monkeypatch):
    fake = FakeSession(results=[{'lat': '35.6999995', 'lon': '51.3377123', 'display_name': 'x'}])
    latitude, longitude = run(fake, monkeypatch)
    assert latitude == Decimal('35.700000') and longitude == Decimal('51.337712')
    assert len(fake.calls) == 1
    assert 'nominatim.openstreetmap.org' in fake.calls[0]
    assert 'countrycodes=ir' in fake.calls[0]


def test_cache_avoids_second_call_and_strips_whitespace(no_wait, clear_cache, monkeypatch):
    fake = FakeSession(results=[{'lat': '35.7', 'lon': '51.4'}])
    monkeypatch.setattr(service, '_session', fake)
    service.resolve_coordinates('تهران', 'میدان آزادی')
    service.resolve_coordinates('  تهران ', ' میدان آزادی  ')
    assert len(fake.calls) == 1


def test_empty_result_is_unprocessable(no_wait, clear_cache, monkeypatch):
    with pytest.raises(HTTPException) as error:
        run(FakeSession(results=[]), monkeypatch)
    assert error.value.status_code == 422


def test_network_error_is_service_unavailable(no_wait, clear_cache, monkeypatch):
    with pytest.raises(HTTPException) as error:
        run(FakeSession(error=URLError('offline')), monkeypatch)
    assert error.value.status_code == 503


@pytest.mark.parametrize(
    'bad_payload',
    [
        {'oops': 1},
        [{'display_name': 'missing coords'}],
        [{'lat': 'not-a-number', 'lon': '51.4'}],
    ],
)
def test_invalid_payload_is_service_unavailable(no_wait, clear_cache, monkeypatch, bad_payload):
    with pytest.raises(HTTPException) as error:
        run(FakeSession(results=bad_payload), monkeypatch)
    assert error.value.status_code == 503


def test_city_name_and_check_specialties(db_session):
    p = Province(name='تهران')
    db_session.add(p)
    db_session.flush()
    c = City(name='تهران', province_id=p.id)
    s_active = Specialty(name='برق خودرو', is_active=True)
    s_inactive = Specialty(name='تخصص غیرفعال', is_active=False)
    db_session.add_all([c, s_active, s_inactive])
    db_session.commit()

    assert service.city_name(db_session, c.id) == 'تهران'
    with pytest.raises(HTTPException) as exc:
        service.city_name(db_session, 999)
    assert exc.value.status_code == 400

    service.check_specialties(db_session, [])
    service.check_specialties(db_session, [s_active.id])
    with pytest.raises(HTTPException) as exc2:
        service.check_specialties(db_session, [s_active.id, s_inactive.id])
    assert exc2.value.status_code == 400
