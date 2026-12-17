from datetime import date, timedelta
from app.modules.auth.models import UserRole
from tests.test_backend_features import headers, test_profile_and_recovery as exercise_recovery


def test_recovery_with_booking_database(client, create_user, monkeypatch):
    exercise_recovery(client, create_user, monkeypatch)


def test_workshop_reviews(client, db_session, booking_context, create_user):
    ctx = booking_context
    manager = headers(ctx["manager"])
    customer = headers(ctx["customer"])
    admin = create_user(phone="09128888222", role=UserRole.ADMIN)
    shop = ctx["workshop"]
    base = f"/workshops/{shop.id}"
    result = client.post("/appointments", headers=customer,
                         json={"vehicle_id":ctx["vehicle"].id, "slot_id":ctx["slot"].id})
    assert result.status_code == 201
    appointment_id = result.json()["id"]
    ctx["slot"].slot_date = date.today()-timedelta(days=1)
    db_session.commit()
    assert client.patch(base+f"/appointments/{appointment_id}", headers=manager,
        json={"status":"ATTENDED"}).is_success
    data = {"appointment_id":appointment_id, "rating":5}
    assert client.post("/reviews", headers=manager, json=data).status_code == 201
    review = client.post("/reviews", headers=customer, json=dict(data, target_type="SHOP"))
    assert review.status_code == 201
    result = client.post(f"/reviews/{review.json()['id']}/reports", headers=manager, json={"reason":"بررسی"})
    assert result.is_success
    path = f"/admin/review-reports/{result.json()['id']}"
    assert client.patch(path, headers=headers(admin), json={"status":"UPHELD"}).is_success
    assert client.get(base+"/rating", headers=customer).json()["review_count"] == 0
