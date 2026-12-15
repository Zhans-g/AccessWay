import secrets

from psycopg.errors import UniqueViolation

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.schemas.auth import RegisterRequest
from app.services.user_service import (
    create_user,
    get_user_by_email,
)

DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


class EmailAlreadyExistsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def register_user(data: RegisterRequest):

    existing_user = get_user_by_email(data.email)

    if existing_user is not None:
        raise EmailAlreadyExistsError("Email is already registered.")

    hashed_password = hash_password(data.password)

    try:
        user = create_user(
            email=data.email,
            name=data.name,
            hashed_password=hashed_password,
        )

    except UniqueViolation as exc:
        raise EmailAlreadyExistsError("Email is already registered.") from exc

    return user


def authenticate_user(
    email: str,
    password: str,
):

    user = get_user_by_email(email)

    stored_hash = user["password_hash"] if user is not None else None

    password_is_valid = verify_password(
        password,
        stored_hash or DUMMY_PASSWORD_HASH,
    )

    if user is None or not stored_hash or not password_is_valid:
        raise InvalidCredentialsError("Invalid email or password.")

    token = create_access_token(user_id=user["id"])

    return {
        "access_token": token,
        "token_type": "bearer",
    }
