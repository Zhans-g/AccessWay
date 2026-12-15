from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.config import settings
from app.core.security import (
    TokenValidationError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hashing():

    password = "TestPassword123!"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2id$")


def test_correct_password():

    password = "TestPassword123!"

    hashed = hash_password(password)

    assert verify_password(password, hashed)


def test_incorrect_password():

    hashed = hash_password("TestPassword123!")

    assert not verify_password(
        "WrongPassword123!",
        hashed,
    )


def test_password_random_salt():

    password = "TestPassword123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash

    assert verify_password(password, first_hash)
    assert verify_password(password, second_hash)


def test_create_and_decode_token():

    token = create_access_token(user_id=1)

    assert decode_access_token(token) == 1


def test_invalid_token():

    with pytest.raises(TokenValidationError):
        decode_access_token("invalid-token")


def test_expired_token():

    now = datetime.now(UTC)

    payload = {
        "sub": "1",
        "iat": now - timedelta(hours=2),
        "exp": now - timedelta(hours=1),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(TokenValidationError):
        decode_access_token(token)


def test_wrong_signature():

    now = datetime.now(UTC)

    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(hours=1),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        "incorrect-test-secret-key-123456789",
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(TokenValidationError):
        decode_access_token(token)


def test_invalid_token_type():

    now = datetime.now(UTC)

    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(hours=1),
        "type": "refresh",
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(TokenValidationError):
        decode_access_token(token)


def test_invalid_user_id():

    token = create_access_token(user_id=-1)

    with pytest.raises(TokenValidationError):
        decode_access_token(token)
