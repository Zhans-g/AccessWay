from datetime import UTC, datetime, timedelta

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.config import settings

password_hash = PasswordHash.recommended()


class TokenValidationError(Exception):
    pass


def hash_password(password: str) -> str:

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:

    try:
        return password_hash.verify(
            plain_password,
            hashed_password,
        )

    except (ValueError, UnknownHashError):
        return False


def create_access_token(user_id: int) -> str:

    now = datetime.now(UTC)

    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expires_at,
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    return token


def decode_access_token(token: str) -> int:

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={
                "require": [
                    "sub",
                    "iat",
                    "exp",
                    "type",
                ]
            },
        )

        if payload.get("type") != "access":
            raise TokenValidationError("Invalid token type.")

        subject = payload["sub"]

        if not isinstance(subject, str):
            raise TokenValidationError("Invalid token subject.")

        user_id = int(subject)

        if user_id <= 0:
            raise TokenValidationError("Invalid user ID.")

        return user_id

    except (InvalidTokenError, ValueError, TypeError) as exc:
        raise TokenValidationError("Invalid or expired access token.") from exc
