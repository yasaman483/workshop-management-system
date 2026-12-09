from decimal import Decimal
from io import BytesIO

import pytest
from PIL import Image

from app.core.config import settings
from app.main import app
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import UserRole
from app.modules.workshops import service
from app.modules.workshops.models import City, Province, Specialty, Workshop

DATA = dict(
    name='نمونه',
    phone='۰۲۱۱۲۳۴۵۶۷۸',
    city_id=1,
    address='خیابان آزادی، پلاک ۱۲',
    latitude=35.72,
    longitude=51.4,
)


def png_bytes() -> bytes:
    source = BytesIO()
    Image.new('RGB', (3, 2)).save(source, 'PNG')
    return source.getvalue()


@pytest.fixture
def reference_rows(db_session):
    province = Province(name='تهران')
    db_session.add(province)
    db_session.flush()
    db_session.add(City(name='تهران', province_id=province.id))
    db_session.add_all([Specialty(name='برق خودرو'), Specialty(name='موتور')])
    db_session.commit()


def test_only_shop_manager_can_create_and_edit_workshop(client, create_user, reference_rows):
    manager = create_user(phone='09121111111', role=UserRole.SHOP_MANAGER)
    other_manager = create_user(phone='09122222222', role=UserRole.SHOP_MANAGER)
    customer = create_user(phone='09123333333', role=UserRole.CUSTOMER)
    admin = create_user(phone='09124444444', role=UserRole.ADMIN)

    assert client.post('/workshops', json=DATA).status_code == 401
    for non_manager in (customer, admin):
        app.dependency_overrides[get_current_user] = lambda u=non_manager: u
        assert client.post('/workshops', json=DATA).status_code == 403

    app.dependency_overrides[get_current_user] = lambda: manager
    created = client.post(
        '/workshops',
        json=DATA | {'description': 'توضیح', 'specialty_ids': [1, 2, 1], 'change_deadline_hours': 6},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body['phone'] == '02112345678'
    assert set(body['owner']) == {'first_name', 'last_name'}
    assert body['specialty_ids'] == [1, 2]
    assert body['latitude'] == 35.72 and body['longitude'] == 51.4
    assert body['is_active'] is True

    path = f"/workshops/{body['id']}"
    assert client.post('/workshops', json=DATA | {'specialty_ids': [1, 99]}).status_code == 400
    assert client.post('/workshops', json=DATA | {'city_id': 99}).status_code == 400

    # Other manager gets 404 on write operations
    app.dependency_overrides[get_current_user] = lambda: other_manager
    assert client.patch(path, json={'name': 'تغییر غریبه'}).status_code == 404


def test_profile_edit_and_gallery_lifecycle(client, create_user, reference_rows):
    manager = create_user(role=UserRole.SHOP_MANAGER)
    other = create_user(phone='09121111111', role=UserRole.SHOP_MANAGER)
    app.dependency_overrides[get_current_user] = lambda: manager

    path = f"/workshops/{client.post('/workshops', json=DATA).json()['id']}"

    moved = client.patch(
        path, json={'address': 'نشانی جدید', 'latitude': 36, 'longitude': 50, 'description': None}
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()['name'] == DATA['name']
    assert moved.json()['description'] is None
    assert moved.json()['latitude'] == 36

    labeled = client.patch(path, json={'specialty_ids': [2]})
    assert labeled.status_code == 200 and labeled.json()['specialty_ids'] == [2]

    gallery = path + '/images'
    assert client.post(gallery, files={'file': ('bad.jpg', b'not an image')}).status_code == 415
    upload = {'file': ('photo.png', png_bytes(), 'image/png')}
    first = client.post(gallery, files=upload)
    assert first.status_code == 201, first.text
    assert first.json()['is_cover'] is True and first.json()['sort_order'] == 0
    second = client.post(gallery, files=upload)
    assert second.json()['is_cover'] is False and second.json()['sort_order'] == 1
    first_url, second_url = first.json()['url'], second.json()['url']
    first_item = f"{path}/images/{first.json()['id']}"
    second_item = f"{path}/images/{second.json()['id']}"

    app.dependency_overrides[get_current_user] = lambda: other
    assert client.post(gallery, files=upload).status_code == 404
    assert client.delete(second_item).status_code == 404
    assert client.put(path + f"/images/{second.json()['id']}/cover").status_code == 404
    del app.dependency_overrides[get_current_user]

    detail = client.get(path).json()
    assert detail['address'] == 'نشانی جدید' and detail['latitude'] == 36
    assert [img['id'] for img in detail['images']] == [first.json()['id'], second.json()['id']]
    assert client.get('/workshops').json() == [detail]
    assert client.get('/workshops/99999').status_code == 404

    content = client.get(second_url)
    assert content.headers['content-type'] == 'image/jpeg'
    assert content.headers['x-content-type-options'] == 'nosniff'
    assert Image.open(BytesIO(content.content)).format == 'JPEG'
    assert client.get(f"/workshops/99999/images/{second.json()['id']}/content").status_code == 404

    app.dependency_overrides[get_current_user] = lambda: manager
    assert client.put(path + f"/images/{second.json()['id']}/cover").status_code == 200
    assert client.put(path + '/images/99999/cover').status_code == 404
    flags = {i['id']: i['is_cover'] for i in client.get(path).json()['images']}
    assert flags[second.json()['id']] is True and flags[first.json()['id']] is False

    assert client.delete(second_item).status_code == 204
    assert client.delete(second_item).status_code == 404
    assert client.get(second_url).status_code == 404
    flags = {i['id']: i['is_cover'] for i in client.get(path).json()['images']}
    assert flags[first.json()['id']] is True
    assert client.delete(first_item).status_code == 204
    assert client.get(path).json()['images'] == []


def test_upload_limit_and_sort_order_after_delete(client, create_user, reference_rows, monkeypatch):
    monkeypatch.setattr(settings, 'MAX_WORKSHOP_IMAGES', 3)
    manager = create_user(role=UserRole.SHOP_MANAGER)
    app.dependency_overrides[get_current_user] = lambda: manager
    shop_id = client.post('/workshops', json=DATA).json()['id']
    upload = {'file': ('photo.png', png_bytes(), 'image/png')}

    imgs = [client.post(f'/workshops/{shop_id}/images', files=upload) for _ in range(3)]
    assert all(r.status_code == 201 for r in imgs)
    assert client.post(f'/workshops/{shop_id}/images', files=upload).status_code == 409

    # Deleting first image and uploading again yields sort_order > previous max
    assert client.delete(f"/workshops/{shop_id}/images/{imgs[0].json()['id']}").status_code == 204
    replacement = client.post(f'/workshops/{shop_id}/images', files=upload)
    assert replacement.status_code == 201
    assert replacement.json()['sort_order'] > imgs[-1].json()['sort_order']


def test_leaflet_precision_and_patch_validation(client, create_user, db_session, reference_rows):
    fars = Province(name='فارس')
    db_session.add(fars)
    db_session.flush()
    db_session.add(City(name='شیراز', province_id=fars.id))
    db_session.add(Specialty(name='غیرفعال', is_active=False))
    db_session.commit()

    manager = create_user(role=UserRole.SHOP_MANAGER)
    app.dependency_overrides[get_current_user] = lambda: manager

    created = client.post(
        '/workshops',
        json={
            'name': 'تعمیرگاه دقت بالا',
            'phone': '02188776655',
            'city_id': 1,
            'address': 'خیابان ولیعصر',
            'latitude': 35.69973857729304,
            'longitude': 51.33809700012207,
            'specialty_ids': [1],
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body['latitude'] == 35.699739
    assert body['longitude'] == 51.338097

    shop_id = body['id']
    assert client.patch(f'/workshops/{shop_id}', json={'specialty_ids': [3]}).status_code == 400
    res = client.patch(f'/workshops/{shop_id}', json={'specialty_ids': [1, 2]})
    assert res.status_code == 200 and res.json()['specialty_ids'] == [1, 2]

    # Invalid city_id must fail even when coordinates are explicitly sent
    bad_city = client.patch(
        f'/workshops/{shop_id}',
        json={'city_id': 999, 'latitude': 35.7, 'longitude': 51.4},
    )
    assert bad_city.status_code == 400


def test_geocode_on_create_and_patch_without_coordinates(client, create_user, reference_rows, monkeypatch):
    calls = []

    def fake_resolve(city, address):
        calls.append((city, address))
        return Decimal('35.700100'), Decimal('51.337700')

    monkeypatch.setattr(service, 'resolve_coordinates', fake_resolve)
    manager = create_user(role=UserRole.SHOP_MANAGER)
    app.dependency_overrides[get_current_user] = lambda: manager

    created = client.post(
        '/workshops',
        json={'name': 'تعمیرگاه خودکار', 'phone': '02144556677', 'city_id': 1, 'address': 'میدان آزادی'},
    )
    assert created.status_code == 201, created.text
    assert created.json()['latitude'] == 35.7001
    assert len(calls) == 1

    shop_id = created.json()['id']
    assert client.patch(f'/workshops/{shop_id}', json={'name': 'نام جدید'}).status_code == 200
    assert len(calls) == 1

    assert client.patch(f'/workshops/{shop_id}', json={'address': 'خیابان انقلاب'}).status_code == 200
    assert len(calls) == 2


def test_manager_mine_endpoint_auth_and_isolation(client, create_user, db_session, reference_rows):
    manager1 = create_user(phone='09121111111', role=UserRole.SHOP_MANAGER)
    manager2 = create_user(phone='09122222222', role=UserRole.SHOP_MANAGER)
    customer = create_user(phone='09123333333', role=UserRole.CUSTOMER)

    assert client.get('/workshops/mine').status_code == 401
    app.dependency_overrides[get_current_user] = lambda: customer
    assert client.get('/workshops/mine').status_code == 403

    app.dependency_overrides[get_current_user] = lambda: manager1
    assert client.get('/workshops/mine').json() == []
    s1 = client.post('/workshops', json=DATA | {'name': 'تعمیرگاه اول'}).json()

    app.dependency_overrides[get_current_user] = lambda: manager2
    assert client.get('/workshops/mine').json() == []
    s2 = client.post('/workshops', json=DATA | {'name': 'تعمیرگاه دوم'}).json()

    assert [w['id'] for w in client.get('/workshops/mine').json()] == [s2['id']]
    app.dependency_overrides[get_current_user] = lambda: manager1
    assert [w['id'] for w in client.get('/workshops/mine').json()] == [s1['id']]

    # Deactivated workshop still appears in /mine but not in public /workshops
    db_session.query(Workshop).filter(Workshop.id == s1['id']).update({'is_active': False})
    db_session.commit()
    assert [w['id'] for w in client.get('/workshops/mine').json()] == [s1['id']]
    del app.dependency_overrides[get_current_user]
    assert [w['id'] for w in client.get('/workshops').json()] == [s2['id']]


def test_public_reference_endpoints_and_multi_filters(client, create_user, db_session, reference_rows):
    isfahan = Province(name='اصفهان')
    fars = Province(name='فارس')
    db_session.add_all([isfahan, fars])
    db_session.flush()
    db_session.add_all([
        City(name='اصفهان', province_id=isfahan.id),
        City(name='شیراز', province_id=fars.id),
    ])
    db_session.add_all([Specialty(name='جلوبندی'), Specialty(name='غیرفعال', is_active=False)])
    db_session.commit()

    manager = create_user(role=UserRole.SHOP_MANAGER)
    app.dependency_overrides[get_current_user] = lambda: manager
    w1 = client.post('/workshops', json=DATA | {'name': 'تهران برق', 'city_id': 1, 'specialty_ids': [1]}).json()
    w2 = client.post('/workshops', json=DATA | {'name': 'اصفهان موتور', 'city_id': 2, 'specialty_ids': [2]}).json()
    w3 = client.post('/workshops', json=DATA | {'name': 'شیراز جلوبندی', 'city_id': 3, 'specialty_ids': [3]}).json()
    del app.dependency_overrides[get_current_user]

    assert [c['name'] for c in client.get('/workshops/cities').json()] == ['تهران', 'اصفهان', 'شیراز']
    assert [s['name'] for s in client.get('/workshops/specialties').json()] == ['برق خودرو', 'موتور', 'جلوبندی']

    assert [w['id'] for w in client.get('/workshops', params=[('city_id', 1), ('city_id', 3)]).json()] == [w1['id'], w3['id']]
    assert [w['id'] for w in client.get('/workshops', params=[('specialty_id', 2), ('specialty_id', 3)]).json()] == [w2['id'], w3['id']]
    assert [w['id'] for w in client.get('/workshops', params={'q': 'موتور'}).json()] == [w2['id']]

    combo = client.get(
        '/workshops',
        params=[
            ('city_id', 1),
            ('city_id', 2),
            ('specialty_id', 1),
            ('specialty_id', 2),
            ('sort_by', 'city_id'),
            ('sort_order', 'desc'),
        ],
    ).json()
    assert [w['id'] for w in combo] == [w2['id'], w1['id']]

    paged = client.get('/workshops', params={'offset': 1, 'limit': 1}).json()
    assert [w['id'] for w in paged] == [w2['id']]
