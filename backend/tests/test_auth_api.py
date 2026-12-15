from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.core import dependencies
from app.core.security import create_access_token, verify_password
from app.main import app
from app.services import auth_service

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
PROFILE_URL = "/api/v1/users/me"

VALID_USER = {
    "email": "testuser@example.com",
    "name": "AccessWay Test User",
    "password": "TestPassword123!",
}


@pytest.fixture
def mock_users(monkeypatch):
    users = {}

    def fake_get_user_by_email(email):
        return users.get(email.strip().lower())

    def fake_get_user_by_id(user_id):
        for user in users.values():
            if user["id"] == user_id:
                return user.copy()

        return None

    def fake_create_user(email, name, hashed_password):
        normalized_email = email.strip().lower()

        user = {
            "id": len(users) + 1,
            "email": normalized_email,
            "name": name,
            "password_hash": hashed_password,
            "role": "user",
            "created_at": datetime.now(UTC),
        }

        users[normalized_email] = user

        return user.copy()

    monkeypatch.setattr(
        auth_service,
        "get_user_by_email",
        fake_get_user_by_email,
    )

    monkeypatch.setattr(
        auth_service,
        "create_user",
        fake_create_user,
    )

    monkeypatch.setattr(
        dependencies,
        "get_user_by_id",
        fake_get_user_by_id,
    )

    return users


@pytest.fixture
def client(mock_users):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def registered_user(client):
    response = client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 201

    return response.json()


@pytest.fixture
def access_token(client, registered_user):
    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"],
            "password": VALID_USER["password"],
        },
    )

    assert response.status_code == 200

    return response.json()["access_token"]


# Registration tests


def test_successful_registration(client):
    response = client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 1
    assert data["email"] == VALID_USER["email"]
    assert data["name"] == VALID_USER["name"]
    assert data["role"] == "user"
    assert "created_at" in data


def test_duplicate_email(client, registered_user):
    response = client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == ("Email is already registered.")


def test_duplicate_email_case_insensitive(
    client,
    registered_user,
):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "email": VALID_USER["email"].upper(),
        },
    )

    assert response.status_code == 409


def test_invalid_email(client):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "email": "invalid-email",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "password",
    [
        "short",
        "a" * 14,
        "a" * 129,
    ],
)
def test_invalid_password(client, password):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "password": password,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "name",
    [
        "",
        "A",
        "   ",
        "A" * 101,
    ],
)
def test_invalid_name(client, name):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "name": name,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "role",
    [
        "admin",
        "moderator",
        "user",
    ],
)
def test_client_cannot_assign_role(client, role):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "role": role,
        },
    )

    assert response.status_code == 422


def test_client_cannot_assign_id(client):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "id": 999,
        },
    )

    assert response.status_code == 422


def test_registration_normalization(client):
    response = client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "email": "TESTUSER@EXAMPLE.COM",
            "name": "  AccessWay Test User  ",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "testuser@example.com"
    assert data["name"] == "AccessWay Test User"


def test_password_is_hashed(
    client,
    mock_users,
    registered_user,
):
    user = mock_users[VALID_USER["email"]]

    stored_hash = user["password_hash"]

    assert stored_hash != VALID_USER["password"]
    assert stored_hash.startswith("$argon2id$")

    assert verify_password(
        VALID_USER["password"],
        stored_hash,
    )


def test_registration_does_not_expose_password(
    client,
    registered_user,
):
    assert "password" not in registered_user
    assert "password_hash" not in registered_user


# Login tests


def test_successful_login(client, registered_user):
    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"],
            "password": VALID_USER["password"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert "password" not in data
    assert "password_hash" not in data


def test_incorrect_password(client, registered_user):
    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"],
            "password": "IncorrectPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == ("Invalid email or password.")

    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_nonexistent_user_login(client):
    response = client.post(
        LOGIN_URL,
        data={
            "username": "unknown@example.com",
            "password": VALID_USER["password"],
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == ("Invalid email or password.")


def test_login_case_insensitive_email(
    client,
    registered_user,
):
    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"].upper(),
            "password": VALID_USER["password"],
        },
    )

    assert response.status_code == 200


def test_login_missing_password(client):
    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"],
        },
    )

    assert response.status_code == 422


def test_login_excessive_password_length(
    client,
    registered_user,
):
    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"],
            "password": "a" * 129,
        },
    )

    assert response.status_code == 401


def test_login_user_without_password(
    client,
    mock_users,
    registered_user,
):
    mock_users[VALID_USER["email"]]["password_hash"] = None

    response = client.post(
        LOGIN_URL,
        data={
            "username": VALID_USER["email"],
            "password": VALID_USER["password"],
        },
    )

    assert response.status_code == 401


# User profile tests


def test_profile_with_valid_token(
    client,
    access_token,
    registered_user,
):
    response = client.get(
        PROFILE_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == registered_user["id"]
    assert data["email"] == VALID_USER["email"]
    assert data["name"] == VALID_USER["name"]
    assert data["role"] == "user"


def test_profile_without_token(client):
    response = client.get(PROFILE_URL)

    assert response.status_code == 401


def test_profile_with_invalid_token(client):
    response = client.get(
        PROFILE_URL,
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401


def test_profile_with_nonexistent_user_token(client):
    token = create_access_token(user_id=99999)

    response = client.get(
        PROFILE_URL,
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_profile_with_deleted_user(
    client,
    mock_users,
    access_token,
):
    mock_users.clear()

    response = client.get(
        PROFILE_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 401


def test_profile_does_not_expose_password(
    client,
    access_token,
):
    response = client.get(
        PROFILE_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "password" not in data
    assert "password_hash" not in data
