from sqlalchemy import CheckConstraint, Identity, Text, UniqueConstraint

from app.modules.vehicles.models import Vehicle, VehicleBrand, VehicleModel


def test_vehicle_has_unique_id_owner_constraint():
    constraints = Vehicle.__table__.constraints

    assert any(
        isinstance(item, UniqueConstraint)
        and item.name == "uq_vehicle_id_owner"
        and set(item.columns.keys()) == {"id", "owner_id"}
        for item in constraints
    )


def test_vehicle_has_plate_check_constraints():
    constraints = {
        item.name: str(item.sqltext)
        for item in Vehicle.__table__.constraints
        if isinstance(item, CheckConstraint)
    }

    assert "ck_plate_left" in constraints
    assert "ck_plate_serial" in constraints
    assert "ck_plate_region" in constraints
    assert "ck_plate_letter" in constraints


def test_vehicle_plate_number_uses_text_type():
    assert isinstance(Vehicle.__table__.c.plate_number.type, Text)


def test_vehicle_has_active_owner_index():
    indexes = {item.name: item for item in Vehicle.__table__.indexes}

    assert "idx_vehicle_owner" in indexes
    index = indexes["idx_vehicle_owner"]
    assert [column.name for column in index.columns] == ["owner_id"]
    assert "deleted_at IS NULL" in str(
        index.dialect_options["postgresql"]["where"]
    )


def test_vehicle_model_unique_constraint_matches_database_schema():
    constraints = VehicleModel.__table__.constraints

    assert any(
        isinstance(item, UniqueConstraint)
        and item.name == "uq_model_brand_name"
        and set(item.columns.keys()) == {"brand_id", "name"}
        for item in constraints
    )


def test_vehicle_primary_keys_use_always_identity():
    for model in (VehicleBrand, VehicleModel, Vehicle):
        identity = model.__table__.c.id.identity

        assert isinstance(identity, Identity)
        assert identity.always is True
