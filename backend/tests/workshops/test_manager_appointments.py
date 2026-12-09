"""Workshop managers can list the appointments booked at their own workshops.

The `appointment` table is created with plain SQL here because the ORM model
for it lives in the bookings module (reservation branch). `IF NOT EXISTS` keeps
this file working after that branch is merged.
"""
from datetime import date, time

import pytest
from sqlalchemy import text

import app.modules.vehicles.models  # noqa: F401  (registers vehicle tables)
from app.main import app
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import UserRole
from app.modules.vehicles.models import Vehicle, VehicleBrand, VehicleModel, VehicleType
from app.modules.workshops.models import City, Province, TimeSlot, Workshop

CREATE_APPOINTMENT_TABLE = """
CREATE TABLE IF NOT EXISTS appointment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    vehicle_id INTEGER NOT NULL,
    shop_id INTEGER NOT NULL,
    slot_id INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'BOOKED',
    customer_note TEXT,
    shop_note TEXT,
    status_changed_at TIMESTAMP,
    cancelled_at TIMESTAMP,
    cancelled_by INTEGER,
    cancel_reason TEXT,
    reminder_sent_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""


@pytest.fixture
def world(db_session, create_user):
    """Two managers with one workshop each, a customer, a vehicle and slots."""
    province = Province(name='تهران')
    db_session.add(province)
    db_session.flush()
    city = City(name='تهران', province_id=province.id)
    brand = VehicleBrand(name='سایپا')
    db_session.add_all([city, brand])
    db_session.flush()
    model = VehicleModel(brand_id=brand.id, name='پراید', vehicle_type=VehicleType.CAR)
    db_session.add(model)

    manager = create_user(phone='09121111111', role=UserRole.SHOP_MANAGER)
    other_manager = create_user(phone='09122222222', role=UserRole.SHOP_MANAGER)
    customer = create_user(
        phone='09123333333', first_name='سارا', last_name='احمدی', role=UserRole.CUSTOMER
    )

    def shop(owner, name):
        workshop = Workshop(
            manager_id=owner.id, name=name, phone='02112345678', city_id=city.id,
            address='خیابان آزادی', latitude=35.7, longitude=51.4,
        )
        db_session.add(workshop)
        db_session.flush()
        return workshop

    mine, theirs = shop(manager, 'تعمیرگاه من'), shop(other_manager, 'تعمیرگاه دیگر')
    vehicle = Vehicle(
        owner_id=customer.id, model_id=model.id,
        plate_left='12', plate_letter='ب', plate_serial='345', plate_region='67',
    )
    db_session.add(vehicle)

    def slot(workshop, day, start):
        row = TimeSlot(
            shop_id=workshop.id, slot_date=day, start_time=time(start),
            end_time=time(start + 4), capacity=2,
        )
        db_session.add(row)
        db_session.flush()
        return row

    slots = {
        'early': slot(mine, date(2026, 12, 20), 8),
        'late': slot(mine, date(2026, 12, 25), 12),
        'theirs': slot(theirs, date(2026, 12, 20), 8),
    }
    db_session.commit()
    db_session.execute(text(CREATE_APPOINTMENT_TABLE))

    def book(workshop, slot_row, status='BOOKED', note=None):
        db_session.execute(
            text(
                'INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id, status, customer_note) '
                'VALUES (:c, :v, :s, :t, :status, :note)'
            ),
            {'c': customer.id, 'v': vehicle.id, 's': workshop.id, 't': slot_row.id,
             'status': status, 'note': note},
        )
        db_session.commit()

    return dict(
        manager=manager, other_manager=other_manager, customer=customer,
        mine=mine, theirs=theirs, slots=slots, book=book,
    )


def as_user(user):
    app.dependency_overrides[get_current_user] = lambda: user


def test_manager_sees_booked_appointments_with_customer_and_vehicle(client, world):
    world['book'](world['mine'], world['slots']['late'])
    world['book'](world['mine'], world['slots']['early'], note='صدای ترمز')
    as_user(world['manager'])

    response = client.get(f"/workshops/{world['mine'].id}/appointments")

    assert response.status_code == 200, response.text
    body = response.json()
    assert [item['slot_date'] for item in body] == ['2026-12-20', '2026-12-25']  # soonest first
    first = body[0]
    assert first['status'] == 'BOOKED'
    assert first['start_time'] == '08:00:00' and first['end_time'] == '12:00:00'
    assert first['customer'] == {'first_name': 'سارا', 'last_name': 'احمدی', 'phone': '09123333333'}
    assert first['vehicle'] == {'brand': 'سایپا', 'model': 'پراید', 'plate_number': '12ب345-67'}
    assert first['customer_note'] == 'صدای ترمز'
    assert first['cancelled_at'] is None


def test_only_own_workshop_appointments_are_listed(client, world):
    world['book'](world['mine'], world['slots']['early'])
    world['book'](world['theirs'], world['slots']['theirs'])
    as_user(world['manager'])

    assert len(client.get(f"/workshops/{world['mine'].id}/appointments").json()) == 1
    # another manager's workshop looks like it does not exist
    assert client.get(f"/workshops/{world['theirs'].id}/appointments").status_code == 404
    assert client.get('/workshops/99999/appointments').status_code == 404


def test_customers_admins_and_anonymous_cannot_use_the_endpoint(client, world, create_user):
    path = f"/workshops/{world['mine'].id}/appointments"
    assert client.get(path).status_code == 401
    admin = create_user(phone='09124444444', role=UserRole.ADMIN)
    for user in (world['customer'], admin):
        as_user(user)
        assert client.get(path).status_code == 403


def test_filters_by_status_and_date_range(client, world):
    world['book'](world['mine'], world['slots']['early'], status='BOOKED')
    world['book'](world['mine'], world['slots']['late'], status='NO_SHOW')
    as_user(world['manager'])
    path = f"/workshops/{world['mine'].id}/appointments"

    assert [a['status'] for a in client.get(path, params={'status': 'NO_SHOW'}).json()] == ['NO_SHOW']
    assert len(client.get(path, params={'from_date': '2026-12-22'}).json()) == 1
    assert len(client.get(path, params={'to_date': '2026-12-22'}).json()) == 1
    assert client.get(path, params={'from_date': '2026-12-30', 'to_date': '2026-12-01'}).status_code == 422
    assert client.get(path, params={'status': 'WRONG'}).status_code == 422


def test_pagination(client, world):
    world['book'](world['mine'], world['slots']['early'], status='CANCELLED')
    world['book'](world['mine'], world['slots']['early'], status='BOOKED')
    world['book'](world['mine'], world['slots']['late'], status='BOOKED')
    as_user(world['manager'])
    path = f"/workshops/{world['mine'].id}/appointments"

    assert len(client.get(path, params={'limit': 2}).json()) == 2
    assert len(client.get(path, params={'limit': 2, 'offset': 2}).json()) == 1
    assert client.get(path, params={'limit': 0}).status_code == 422
