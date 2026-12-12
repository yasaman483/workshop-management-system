import pytest
from sqlalchemy import func, select

from app.modules.workshops.models import Specialty, WorkshopSpecialty


def _count(db_session, model=Specialty):
    return db_session.scalar(select(func.count()).select_from(model))


def _list(client, admin, auth_header, **params):
    return client.get("/admin/specialties", params=params, headers=auth_header(admin))


def _create(client, admin, auth_header, payload):
    return client.post("/admin/specialties", json=payload, headers=auth_header(admin))


def _patch(client, admin, auth_header, specialty_id, payload):
    return client.patch(
        f"/admin/specialties/{specialty_id}",
        json=payload,
        headers=auth_header(admin),
    )


def _delete(client, admin, auth_header, specialty_id):
    return client.delete(
        f"/admin/specialties/{specialty_id}", headers=auth_header(admin)
    )


# ---------- list ----------

def test_list_is_empty_when_no_specialties(client, admin_user, auth_header):
    response = _list(client, admin_user, auth_header)
    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_active_and_inactive_ordered_by_id(
    client, create_specialty, admin_user, auth_header
):
    first = create_specialty(name="برق خودرو")
    second = create_specialty(name="مکانیک", is_active=False)
    third = create_specialty(name="تعویض روغن")

    data = _list(client, admin_user, auth_header).json()

    assert [item["id"] for item in data] == [first.id, second.id, third.id]
    assert set(data[0]) == {"id", "name", "is_active"}
    assert [item["is_active"] for item in data] == [True, False, True]


def test_list_filter_by_is_active(client, create_specialty, admin_user, auth_header):
    create_specialty(name="فعال")
    create_specialty(name="غیرفعال", is_active=False)

    active = _list(client, admin_user, auth_header, is_active="true").json()
    inactive = _list(client, admin_user, auth_header, is_active="false").json()

    assert [i["name"] for i in active] == ["فعال"]
    assert [i["name"] for i in inactive] == ["غیرفعال"]


def test_list_rejects_invalid_filter(client, admin_user, auth_header):
    assert _list(client, admin_user, auth_header, is_active="maybe").status_code == 422


# ---------- create ----------

def test_create_specialty(client, db_session, admin_user, auth_header):
    response = _create(client, admin_user, auth_header, {"name": "برق خودرو"})

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "برق خودرو"
    assert data["is_active"] is True
    created = db_session.get(Specialty, data["id"])
    assert created is not None
    assert created.name == "برق خودرو"
    assert created.is_active is True


def test_create_strips_name(client, db_session, admin_user, auth_header):
    data = _create(client, admin_user, auth_header, {"name": "   برق خودرو  "}).json()
    assert data["name"] == "برق خودرو"


def test_create_accepts_name_of_max_length(client, admin_user, auth_header):
    assert _create(client, admin_user, auth_header, {"name": "ا" * 80}).status_code == 201


def test_create_duplicate_name_returns_409(
    client, db_session, create_specialty, admin_user, auth_header
):
    create_specialty(name="برق خودرو")

    response = _create(client, admin_user, auth_header, {"name": "برق خودرو"})

    assert response.status_code == 409
    assert _count(db_session) == 1


def test_create_name_of_inactive_specialty_returns_409(
    client, create_specialty, admin_user, auth_header
):
    create_specialty(name="برق خودرو", is_active=False)
    response = _create(client, admin_user, auth_header, {"name": "برق خودرو"})
    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload", [{}, {"name": ""}, {"name": "   "}, {"name": None}, {"name": "ا" * 81}]
)
def test_create_invalid_name_returns_422(
    client, db_session, admin_user, auth_header, payload
):
    response = _create(client, admin_user, auth_header, payload)

    assert response.status_code == 422
    assert _count(db_session) == 0


# ---------- update ----------

def test_rename_specialty(client, db_session, create_specialty, admin_user, auth_header):
    specialty = create_specialty(name="قدیمی")

    response = _patch(client, admin_user, auth_header, specialty.id, {"name": "جدید"})

    assert response.status_code == 200
    assert response.json()["name"] == "جدید"
    db_session.refresh(specialty)
    assert specialty.name == "جدید"


def test_rename_to_own_current_name_is_allowed(
    client, create_specialty, admin_user, auth_header
):
    specialty = create_specialty(name="برق خودرو")
    response = _patch(
        client, admin_user, auth_header, specialty.id, {"name": "برق خودرو"}
    )
    assert response.status_code == 200


def test_rename_to_another_specialtys_name_returns_409(
    client, db_session, create_specialty, admin_user, auth_header
):
    create_specialty(name="برق خودرو")
    other = create_specialty(name="مکانیک")

    response = _patch(client, admin_user, auth_header, other.id, {"name": "برق خودرو"})

    assert response.status_code == 409
    db_session.refresh(other)
    assert other.name == "مکانیک"


def test_deactivate_specialty_keeps_workshop_links(
    client,
    db_session,
    create_specialty,
    create_workshop,
    link_specialty,
    admin_user,
    auth_header,
):
    specialty = create_specialty()
    link_specialty(create_workshop(), specialty)

    response = _patch(
        client, admin_user, auth_header, specialty.id, {"is_active": False}
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    db_session.refresh(specialty)
    assert specialty.is_active is False
    assert _count(db_session, WorkshopSpecialty) == 1


def test_reactivate_specialty(client, db_session, create_specialty, admin_user, auth_header):
    specialty = create_specialty(is_active=False)

    response = _patch(client, admin_user, auth_header, specialty.id, {"is_active": True})

    assert response.status_code == 200
    db_session.refresh(specialty)
    assert specialty.is_active is True


def test_update_name_and_status_together(
    client, db_session, create_specialty, admin_user, auth_header
):
    specialty = create_specialty(name="قدیمی")

    data = _patch(
        client,
        admin_user,
        auth_header,
        specialty.id,
        {"name": "جدید", "is_active": False},
    ).json()

    assert data["name"] == "جدید"
    assert data["is_active"] is False


def test_update_with_same_values_is_idempotent(
    client, create_specialty, admin_user, auth_header
):
    specialty = create_specialty(name="برق خودرو")
    payload = {"name": "برق خودرو", "is_active": True}

    first = _patch(client, admin_user, auth_header, specialty.id, payload)
    second = _patch(client, admin_user, auth_header, specialty.id, payload)

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()


@pytest.mark.parametrize(
    "payload", [{}, {"name": None}, {"is_active": None}, {"name": ""}, {"name": "   "}]
)
def test_update_invalid_payload_returns_422(
    client, create_specialty, admin_user, auth_header, payload
):
    specialty = create_specialty(name="برق خودرو")
    response = _patch(client, admin_user, auth_header, specialty.id, payload)
    assert response.status_code == 422


def test_update_missing_specialty_returns_404(client, admin_user, auth_header):
    assert _patch(client, admin_user, auth_header, 99999, {"name": "x"}).status_code == 404


# ---------- delete ----------

def test_delete_unused_specialty(client, db_session, create_specialty, admin_user, auth_header):
    specialty_id = create_specialty().id

    response = _delete(client, admin_user, auth_header, specialty_id)

    assert response.status_code == 204
    assert db_session.get(Specialty, specialty_id) is None


def test_delete_twice_returns_404_the_second_time(
    client, create_specialty, admin_user, auth_header
):
    specialty_id = create_specialty().id

    _delete(client, admin_user, auth_header, specialty_id)
    second = _delete(client, admin_user, auth_header, specialty_id)

    assert second.status_code == 404


@pytest.mark.parametrize("is_active", [True, False])
def test_delete_specialty_used_by_a_workshop_returns_409(
    client,
    db_session,
    create_specialty,
    create_workshop,
    link_specialty,
    admin_user,
    auth_header,
    is_active,
):
    specialty = create_specialty(is_active=is_active)
    link_specialty(create_workshop(), specialty)

    response = _delete(client, admin_user, auth_header, specialty.id)

    assert response.status_code == 409
    assert _count(db_session) == 1
    assert _count(db_session, WorkshopSpecialty) == 1


def test_delete_missing_specialty_returns_404(client, admin_user, auth_header):
    assert _delete(client, admin_user, auth_header, 99999).status_code == 404


def test_non_integer_specialty_id_returns_422(client, admin_user, auth_header):
    assert _patch(client, admin_user, auth_header, "abc", {"name": "x"}).status_code == 422
    assert _delete(client, admin_user, auth_header, "abc").status_code == 422