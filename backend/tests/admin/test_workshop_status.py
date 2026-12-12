import pytest


def _deactivate(client, admin, auth_header, workshop_id, reason="تخلف از قوانین"):
    return client.post(
        f"/admin/workshops/{workshop_id}/deactivate",
        json={"reason": reason},
        headers=auth_header(admin),
    )


def _activate(client, admin, auth_header, workshop_id):
    return client.post(
        f"/admin/workshops/{workshop_id}/activate", headers=auth_header(admin)
    )


# ---------- deactivate ----------

def test_deactivate_workshop(client, db_session, create_workshop, admin_user, auth_header):
    shop = create_workshop()

    response = _deactivate(client, admin_user, auth_header, shop.id)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == shop.id
    assert data["is_active"] is False
    assert data["deactivation_reason"] == "تخلف از قوانین"
    assert data["deactivated_at"] is not None

    db_session.refresh(shop)
    assert shop.is_active is False
    assert shop.deactivated_at is not None
    assert shop.deactivation_reason == "تخلف از قوانین"


def test_deactivate_response_shape(client, create_workshop, admin_user, auth_header):
    shop = create_workshop()
    data = _deactivate(client, admin_user, auth_header, shop.id).json()

    assert {
        "id", "manager_id", "name", "phone", "city_id",
        "is_active", "deactivated_at", "deactivation_reason",
    } <= set(data)


def test_reason_is_stripped(client, db_session, create_workshop, admin_user, auth_header):
    shop = create_workshop()
    _deactivate(client, admin_user, auth_header, shop.id, reason="   تخلف   ")

    db_session.refresh(shop)
    assert shop.deactivation_reason == "تخلف"


@pytest.mark.parametrize(
    "payload",
    [{}, {"reason": ""}, {"reason": "   "}, {"reason": None}, {"reason": "x" * 501}],
)
def test_invalid_reason_returns_422(
    client, db_session, create_workshop, admin_user, auth_header, payload
):
    shop = create_workshop()

    response = client.post(
        f"/admin/workshops/{shop.id}/deactivate",
        json=payload,
        headers=auth_header(admin_user),
    )

    assert response.status_code == 422
    db_session.refresh(shop)
    assert shop.is_active is True


def test_deactivate_missing_workshop_returns_404(client, admin_user, auth_header):
    assert _deactivate(client, admin_user, auth_header, 99999).status_code == 404


def test_deactivate_is_idempotent_and_keeps_first_reason(
    client, create_workshop, admin_user, auth_header
):
    shop = create_workshop()

    first = _deactivate(client, admin_user, auth_header, shop.id, reason="دلیل اول")
    second = _deactivate(client, admin_user, auth_header, shop.id, reason="دلیل دوم")

    assert first.status_code == second.status_code == 200
    assert second.json()["deactivation_reason"] == "دلیل اول"
    assert second.json()["deactivated_at"] == first.json()["deactivated_at"]


def test_deactivation_does_not_affect_other_workshops_or_manager(
    client, db_session, create_workshop, admin_user, auth_header
):
    target = create_workshop()
    bystander = create_workshop()

    _deactivate(client, admin_user, auth_header, target.id)

    db_session.refresh(bystander)
    db_session.refresh(target.manager)
    assert bystander.is_active is True
    assert target.manager.is_active is True


# ---------- activate ----------

def test_activate_workshop_clears_deactivation_fields(
    client, db_session, create_workshop, admin_user, auth_header
):
    shop = create_workshop(is_active=False)

    response = _activate(client, admin_user, auth_header, shop.id)

    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is True
    assert data["deactivated_at"] is None
    assert data["deactivation_reason"] is None

    db_session.refresh(shop)
    assert shop.is_active is True
    assert shop.deactivated_at is None
    assert shop.deactivation_reason is None


def test_activate_is_idempotent(client, create_workshop, admin_user, auth_header):
    shop = create_workshop()

    response = _activate(client, admin_user, auth_header, shop.id)

    assert response.status_code == 200
    assert response.json()["is_active"] is True


def test_activate_missing_workshop_returns_404(client, admin_user, auth_header):
    assert _activate(client, admin_user, auth_header, 99999).status_code == 404


def test_deactivate_activate_deactivate_uses_new_reason(
    client, create_workshop, admin_user, auth_header
):
    shop = create_workshop()
    _deactivate(client, admin_user, auth_header, shop.id, reason="دلیل اول")
    _activate(client, admin_user, auth_header, shop.id)

    data = _deactivate(
        client, admin_user, auth_header, shop.id, reason="دلیل جدید"
    ).json()

    assert data["is_active"] is False
    assert data["deactivation_reason"] == "دلیل جدید"


@pytest.mark.parametrize("action", ["activate", "deactivate"])
def test_non_integer_workshop_id_returns_422(client, admin_user, auth_header, action):
    response = client.post(
        f"/admin/workshops/abc/{action}",
        json={"reason": "x"},
        headers=auth_header(admin_user),
    )
    assert response.status_code == 422