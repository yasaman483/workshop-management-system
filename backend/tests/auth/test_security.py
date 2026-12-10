from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    TokenError,
    TokenExpiredError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


# ---------- password hash ----------

def test_hash_password_does_not_return_plain_text():
    assert hash_password("Passw0rd1") != "Passw0rd1"


def test_hash_password_uses_bcrypt_format():
    assert hash_password("Passw0rd1").startswith("$2")


def test_hash_password_is_salted():
    assert hash_password("Passw0rd1") != hash_password("Passw0rd1")


def test_verify_password_accepts_correct_password():
    hashed = hash_password("Passw0rd1")
    assert verify_password("Passw0rd1", hashed) is True


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("Passw0rd1")
    assert verify_password("WrongPass1", hashed) is False


def test_verify_password_rejects_empty_password():
    hashed = hash_password("Passw0rd1")
    assert verify_password("", hashed) is False


def test_verify_password_returns_false_for_malformed_hash():
    assert verify_password("Passw0rd1", "not-a-bcrypt-hash") is False


# ---------- access token ----------

def test_access_token_contains_user_id_role_and_type():
    token = create_access_token(user_id=7, role="CUSTOMER")
    payload = decode_token(token, expected_type="access")
    assert int(payload["sub"]) == 7
    assert payload["role"] == "CUSTOMER"
    assert payload["type"] == "access"


def test_access_token_lifetime_matches_settings():
    payload = decode_token(create_access_token(1, "CUSTOMER"), expected_type="access")
    assert payload["exp"] - payload["iat"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


# ---------- refresh token ----------

def test_refresh_token_returns_token_and_jti():
    token, jti = create_refresh_token(user_id=7)
    payload = decode_token(token, expected_type="refresh")
    assert payload["jti"] == jti
    assert int(payload["sub"]) == 7
    assert payload["type"] == "refresh"


def test_refresh_token_does_not_contain_role():
    token, _ = create_refresh_token(user_id=7)
    assert "role" not in decode_token(token, expected_type="refresh")


def test_refresh_token_lifetime_matches_settings():
    token, _ = create_refresh_token(user_id=1)
    payload = decode_token(token, expected_type="refresh")
    assert payload["exp"] - payload["iat"] == settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600


def test_each_refresh_token_has_unique_jti():
    _, jti1 = create_refresh_token(user_id=1)
    _, jti2 = create_refresh_token(user_id=1)
    assert jti1 != jti2


# --------- reject expired tokens ----------

def test_decode_rejects_expired_token():
    token = create_access_token(1, "CUSTOMER", expires_delta=timedelta(seconds=-1))
    with pytest.raises(TokenExpiredError):
        decode_token(token, expected_type="access")


def test_expired_error_is_a_token_error():
    assert issubclass(TokenExpiredError, TokenError)


def test_decode_rejects_token_signed_with_wrong_key():
    payload = {
        "sub": "1", "role": "ADMIN", "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    forged = jwt.encode(payload, "another-secret-key-of-enough-length-xx", algorithm="HS256")
    with pytest.raises(TokenError):
        decode_token(forged, expected_type="access")


def test_decode_rejects_tampered_token():
    token = create_access_token(1, "CUSTOMER")
    tampered = token[:-5] + ("AAAAA" if not token.endswith("AAAAA") else "BBBBB")
    with pytest.raises(TokenError):
        decode_token(tampered, expected_type="access")


def test_decode_rejects_unsigned_token():
    payload = {
        "sub": "1", "role": "ADMIN", "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    unsigned = jwt.encode(payload, None, algorithm="none")
    with pytest.raises(TokenError):
        decode_token(unsigned, expected_type="access")


@pytest.mark.parametrize("garbage", ["", "abc", "a.b.c", "not.a.token"])
def test_decode_rejects_garbage(garbage):
    with pytest.raises(TokenError):
        decode_token(garbage, expected_type="access")


def test_access_token_cannot_be_used_as_refresh_token():
    token = create_access_token(1, "CUSTOMER")
    with pytest.raises(TokenError):
        decode_token(token, expected_type="refresh")


def test_refresh_token_cannot_be_used_as_access_token():
    token, _ = create_refresh_token(1)
    with pytest.raises(TokenError):
        decode_token(token, expected_type="access")