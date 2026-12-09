from app.modules.bookings.models import Appointment, AppointmentStatus


def test_appointment_uses_existing_database_table():
    assert Appointment.__tablename__ == "appointment"


def test_appointment_has_all_sql_columns():
    expected_columns = {
        "id", "customer_id", "vehicle_id", "shop_id", "slot_id",
        "status", "customer_note", "shop_note", "status_changed_at",
        "cancelled_at", "cancelled_by", "cancel_reason",
        "reminder_sent_at", "created_at", "updated_at",
    }

    assert expected_columns == set(Appointment.__table__.columns.keys())


def test_appointment_status_values_match_database_enum():
    assert {status.value for status in AppointmentStatus} == {
        "BOOKED", "ATTENDED", "CANCELLED", "NO_SHOW"
    }


def test_appointment_has_composite_vehicle_ownership_constraint():
    constraints = {
        constraint.name: constraint
        for constraint in Appointment.__table__.constraints
    }

    constraint = constraints["fk_appt_vehicle_owner"]

    assert [column.name for column in constraint.columns] == [
        "vehicle_id", "customer_id"
    ]
    assert [element.target_fullname for element in constraint.elements] == [
        "vehicle.id", "vehicle.owner_id"
    ]


def test_appointment_has_composite_slot_workshop_constraint():
    constraints = {
        constraint.name: constraint
        for constraint in Appointment.__table__.constraints
    }

    constraint = constraints["fk_appt_slot_shop"]

    assert [column.name for column in constraint.columns] == [
        "slot_id", "shop_id"
    ]
    assert [element.target_fullname for element in constraint.elements] == [
        "time_slot.id", "time_slot.shop_id"
    ]


def test_appointment_has_one_active_booking_per_vehicle_index():
    indexes = {
        index.name: index
        for index in Appointment.__table__.indexes
    }

    index = indexes["uq_appt_one_active_per_vehicle"]

    assert index.unique is True
    assert [column.name for column in index.columns] == ["vehicle_id"]

def test_appointment_history_indexes_order_created_at_descending():
    indexes = {
        index.name: index
        for index in Appointment.__table__.indexes
    }

    for index_name in ("idx_appt_customer", "idx_appt_vehicle"):
        index = indexes[index_name]
        assert str(index.expressions[1]).endswith("DESC")


def test_appointment_status_has_database_server_default():
    column = Appointment.__table__.columns["status"]

    assert column.server_default is not None
    assert str(column.server_default.arg).strip("'") == "BOOKED"
