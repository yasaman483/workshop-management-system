import pytest

from app.modules.auth.models import UserRole

ITEM_FIELDS = {"id", "first_name", "last_name", "phone", "role", "is_active"}


@pytest.fixture
def sample_users(create_user):
    return {
        "nima": create_user(
            phone="09125550001", first_name="نیما", last_name="کاظمی"
        ),
        "sara": create_user(
            phone="09125550002", first_name="سارا", last_name="احمدی"
        ),
        "manager": create_user(
            phone="09125550003",
            first_name="مریم",
            last_name="کریمی",
            role=UserRole.SHOP_MANAGER,
        ),
        "inactive": create_user(
            phone="09125550004",
            first_name="رضا",
            last_name="موسوی",
            is_active=False,
        ),
    }


def _get(client, admin_user, auth_header, **params):
    return client.get("/admin/users", params=params, headers=auth_header(admin_user))


def _phones(response):
    return sorted(item["phone"] for item in response.json()["items"])


# ---------- GET /admin/users ----------

def test_list_has_pagination_envelope(client, admin_user, auth_header, sample_users):
    response = _get(client, admin_user, auth_header)

    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"items", "total", "page", "page_size"}
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total"] == 5  # 4 sample users + the admin making the request


def test_list_items_expose_only_safe_fields(
    client, admin_user, auth_header, sample_users
):
    items = _get(client, admin_user, auth_header).json()["items"]

    assert items
    for item in items:
        assert set(item) == ITEM_FIELDS


def test_list_is_ordered_by_id(client, admin_user, auth_header, sample_users):
    ids = [i["id"] for i in _get(client, admin_user, auth_header).json()["items"]]
    assert ids == sorted(ids)


def test_pagination_splits_results(client, admin_user, auth_header, sample_users):
    seen = []
    for page, expected_len in [(1, 2), (2, 2), (3, 1)]:
        data = _get(
            client, admin_user, auth_header, page=page, page_size=2
        ).json()
        assert len(data["items"]) == expected_len
        assert data["total"] == 5
        assert data["page"] == page
        assert data["page_size"] == 2
        seen += [i["id"] for i in data["items"]]

    assert len(seen) == len(set(seen)) == 5
    assert seen == sorted(seen)


def test_page_beyond_last_is_empty_but_keeps_total(
    client, admin_user, auth_header, sample_users
):
    data = _get(client, admin_user, auth_header, page=10, page_size=2).json()
    assert data["items"] == []
    assert data["total"] == 5


@pytest.mark.parametrize(
    "role,expected",
    [
        ("SHOP_MANAGER", ["09125550003"]),
        ("ADMIN", ["09120000001"]),
        ("CUSTOMER", ["09125550001", "09125550002", "09125550004"]),
    ],
)
def test_filter_by_role(
    client, admin_user, auth_header, sample_users, role, expected
):
    response = _get(client, admin_user, auth_header, role=role)
    assert _phones(response) == expected
    assert response.json()["total"] == len(expected)


def test_filter_inactive_users(client, admin_user, auth_header, sample_users):
    response = _get(client, admin_user, auth_header, is_active="false")
    assert _phones(response) == ["09125550004"]


def test_filter_active_users(client, admin_user, auth_header, sample_users):
    response = _get(client, admin_user, auth_header, is_active="true")
    assert response.json()["total"] == 4
    assert "09125550004" not in _phones(response)


def test_filters_can_be_combined(client, admin_user, auth_header, sample_users):
    response = _get(
        client, admin_user, auth_header, role="CUSTOMER", is_active="true"
    )
    assert _phones(response) == ["09125550001", "09125550002"]


@pytest.mark.parametrize(
    "term,expected",
    [
        ("سارا", ["09125550002"]),        # first name
        ("کریمی", ["09125550003"]),       # last name
        ("09125550004", ["09125550004"]),  # full phone
        ("5550001", ["09125550001"]),     # part of phone
    ],
)
def test_search(client, admin_user, auth_header, sample_users, term, expected):
    response = _get(client, admin_user, auth_header, search=term)
    assert _phones(response) == expected


def test_search_with_no_match_returns_empty(
    client, admin_user, auth_header, sample_users
):
    data = _get(client, admin_user, auth_header, search="ناموجود").json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.parametrize("term", ["%", "_"])
def test_search_wildcards_are_treated_literally(
    client, admin_user, auth_header, sample_users, term
):
    assert _get(client, admin_user, auth_header, search=term).json()["total"] == 0


def test_blank_search_is_ignored(client, admin_user, auth_header, sample_users):
    assert _get(client, admin_user, auth_header, search="   ").json()["total"] == 5


def test_search_and_filter_work_together(
    client, admin_user, auth_header, sample_users
):
    response = _get(
        client, admin_user, auth_header, search="0912555", role="SHOP_MANAGER"
    )
    assert _phones(response) == ["09125550003"]


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page_size": 0},
        {"page_size": 101},
        {"role": "BOGUS"},
        {"is_active": "maybe"},
    ],
)
def test_invalid_query_params_return_422(client, admin_user, auth_header, params):
    assert _get(client, admin_user, auth_header, **params).status_code == 422


# ---------- GET /admin/users/{user_id} ----------

def test_get_user_detail(client, admin_user, auth_header, sample_users):
    target = sample_users["manager"]

    response = client.get(f"/admin/users/{target.id}", headers=auth_header(admin_user))

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == target.id
    assert data["phone"] == "09125550003"
    assert data["role"] == "SHOP_MANAGER"
    assert data["is_active"] is True
    assert "last_login_at" in data
    assert "locked_until" in data


def test_get_user_detail_has_no_sensitive_fields(
    client, admin_user, auth_header, sample_users
):
    target = sample_users["nima"]
    data = client.get(
        f"/admin/users/{target.id}", headers=auth_header(admin_user)
    ).json()

    assert "password_hash" not in data
    assert "password" not in data
    assert "failed_login_count" not in data


def test_get_missing_user_returns_404(client, admin_user, auth_header):
    response = client.get("/admin/users/99999", headers=auth_header(admin_user))
    assert response.status_code == 404


def test_get_user_with_non_integer_id_returns_422(client, admin_user, auth_header):
    response = client.get("/admin/users/abc", headers=auth_header(admin_user))
    assert response.status_code == 422