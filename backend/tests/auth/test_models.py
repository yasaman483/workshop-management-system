from datetime import datetime, timedelta

import pytest

from app.db.types import UTCDateTime
from app.modules.auth.models import RefreshToken, User, UserRole


# ---------- Coordination with the team schema ----------

def test_user_model_matches_team_table():
    table = User.__table__
    assert table.name == "user_account"
    assert {c.name for c in table.columns} == {
        "id", "first_name", "last_name", "phone", "password_hash", "role",
        "is_active", "failed_login_count", "locked_until", "last_login_at", "version",
    }


def test_role_enum_labels_match_database_enum():
    assert User.__table__.c.role.type.enums == ["CUSTOMER", "SHOP_MANAGER", "ADMIN"]


def test_role_values_match_database_labels():
    assert {role.value for role in UserRole} == {"CUSTOMER", "SHOP_MANAGER", "ADMIN"}


def test_refresh_token_table_references_user_account():
    table = RefreshToken.__table__
    assert table.name == "refresh_token"
    foreign_key = next(iter(table.c.user_id.foreign_keys))
    assert foreign_key.target_fullname == "user_account.id"


# ---------- datetime type ----------

def test_utc_datetime_rejects_naive_values():
    with pytest.raises(ValueError):
        UTCDateTime().process_bind_param(datetime(2026, 1, 1), None)


def test_utc_datetime_returns_timezone_aware_utc():
    result = UTCDateTime().process_result_value(datetime(2026, 1, 1, 12, 0), None)
    assert result.tzinfo is not None
    assert result.utcoffset() == timedelta(0)