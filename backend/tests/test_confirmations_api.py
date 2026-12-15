from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.main import app
from app.services.confirmation_service import (
    ConfirmationNotFoundError,
    DuplicateConfirmationError,
    InvalidObstacleStatusError,
    ObstacleNotFoundError,
    SelfConfirmationError,
)

BASE_URL = "/api/v1/obstacles"
SERVICE_PATH = "app.routers.confirmations"

TEST_USER = {
    "id": 100,
    "email": "confirmation@example.com",
    "name": "Confirmation Test User",
    "role": "user",
    "created_at": datetime.now(UTC),
}

TEST_OBSTACLE_ID = 10


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def authenticated_client(client):
    app.dependency_overrides[get_current_user] = lambda: TEST_USER

    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


# --------------------------------------------------
# GET: Confirmation summary
# --------------------------------------------------


def test_guest_can_view_confirmation_summary(client):
    summary = {
        "obstacle_id": TEST_OBSTACLE_ID,
        "confirmation_count": 3,
    }

    with patch(
        f"{SERVICE_PATH}.get_confirmation_summary",
        return_value=summary,
    ) as mock_summary:
        response = client.get(f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations")

        assert response.status_code == 200
        assert response.json() == summary

        mock_summary.assert_called_once_with(
            obstacle_id=TEST_OBSTACLE_ID,
        )


def test_confirmation_summary_obstacle_not_found(client):
    with patch(
        f"{SERVICE_PATH}.get_confirmation_summary",
        side_effect=ObstacleNotFoundError("Obstacle not found."),
    ):
        response = client.get(f"{BASE_URL}/999999/confirmations")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "OBSTACLE_NOT_FOUND"


# --------------------------------------------------
# POST: Create confirmation
# --------------------------------------------------


def test_guest_cannot_confirm_obstacle(client):
    with patch(f"{SERVICE_PATH}.create_confirmation") as mock_create:
        response = client.post(f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations")

        assert response.status_code == 401
        mock_create.assert_not_called()


def test_invalid_token_cannot_confirm_obstacle(client):
    with patch(f"{SERVICE_PATH}.create_confirmation") as mock_create:
        response = client.post(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations",
            headers={
                "Authorization": "Bearer invalid-token",
            },
        )

        assert response.status_code == 401
        mock_create.assert_not_called()


def test_authenticated_user_can_confirm_obstacle(
    authenticated_client,
):
    confirmation = {
        "id": 1,
        "obstacle_id": TEST_OBSTACLE_ID,
        "user_id": TEST_USER["id"],
        "created_at": datetime.now(UTC),
    }

    with patch(
        f"{SERVICE_PATH}.create_confirmation",
        return_value=confirmation,
    ) as mock_create:
        response = authenticated_client.post(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations"
        )

        assert response.status_code == 201

        body = response.json()

        assert body["id"] == 1
        assert body["obstacle_id"] == TEST_OBSTACLE_ID
        assert body["user_id"] == TEST_USER["id"]
        assert "created_at" in body

        mock_create.assert_called_once_with(
            obstacle_id=TEST_OBSTACLE_ID,
            user_id=TEST_USER["id"],
        )


@pytest.mark.parametrize(
    "service_error,expected_status,expected_code",
    [
        (
            DuplicateConfirmationError("You have already confirmed this obstacle."),
            409,
            "DUPLICATE_CONFIRMATION",
        ),
        (
            SelfConfirmationError("You cannot confirm your own obstacle."),
            403,
            "SELF_CONFIRMATION_FORBIDDEN",
        ),
        (
            InvalidObstacleStatusError("This obstacle cannot be confirmed."),
            409,
            "INVALID_OBSTACLE_STATUS",
        ),
        (
            ObstacleNotFoundError("Obstacle not found."),
            404,
            "OBSTACLE_NOT_FOUND",
        ),
    ],
)
def test_create_confirmation_business_errors(
    authenticated_client,
    service_error,
    expected_status,
    expected_code,
):
    with patch(
        f"{SERVICE_PATH}.create_confirmation",
        side_effect=service_error,
    ):
        response = authenticated_client.post(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations"
        )

    assert response.status_code == expected_status
    assert response.json()["detail"]["code"] == expected_code
    assert response.json()["detail"]["message"] == str(service_error)


def test_confirmation_uses_authenticated_user_id(
    authenticated_client,
):
    confirmation = {
        "id": 1,
        "obstacle_id": TEST_OBSTACLE_ID,
        "user_id": TEST_USER["id"],
        "created_at": datetime.now(UTC),
    }

    with patch(
        f"{SERVICE_PATH}.create_confirmation",
        return_value=confirmation,
    ) as mock_create:
        response = authenticated_client.post(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations",
            json={"user_id": 999},
        )

        assert response.status_code == 201
        assert response.json()["user_id"] == TEST_USER["id"]

        mock_create.assert_called_once_with(
            obstacle_id=TEST_OBSTACLE_ID,
            user_id=TEST_USER["id"],
        )


# --------------------------------------------------
# DELETE: Remove confirmation
# --------------------------------------------------


def test_guest_cannot_delete_confirmation(client):
    with patch(f"{SERVICE_PATH}.delete_confirmation") as mock_delete:
        response = client.delete(f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations/me")

        assert response.status_code == 401
        mock_delete.assert_not_called()


def test_invalid_token_cannot_delete_confirmation(client):
    with patch(f"{SERVICE_PATH}.delete_confirmation") as mock_delete:
        response = client.delete(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations/me",
            headers={
                "Authorization": "Bearer invalid-token",
            },
        )

        assert response.status_code == 401
        mock_delete.assert_not_called()


def test_authenticated_user_can_delete_confirmation(
    authenticated_client,
):
    with patch(
        f"{SERVICE_PATH}.delete_confirmation",
        return_value=None,
    ) as mock_delete:
        response = authenticated_client.delete(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations/me"
        )

        assert response.status_code == 204
        assert response.content == b""

        mock_delete.assert_called_once_with(
            obstacle_id=TEST_OBSTACLE_ID,
            user_id=TEST_USER["id"],
        )


@pytest.mark.parametrize(
    "service_error,expected_code",
    [
        (
            ConfirmationNotFoundError("Confirmation not found."),
            "CONFIRMATION_NOT_FOUND",
        ),
        (
            ObstacleNotFoundError("Obstacle not found."),
            "OBSTACLE_NOT_FOUND",
        ),
    ],
)
def test_delete_confirmation_not_found(
    authenticated_client,
    service_error,
    expected_code,
):
    with patch(
        f"{SERVICE_PATH}.delete_confirmation",
        side_effect=service_error,
    ):
        response = authenticated_client.delete(
            f"{BASE_URL}/{TEST_OBSTACLE_ID}/confirmations/me"
        )

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == expected_code


# --------------------------------------------------
# Path parameter validation
# --------------------------------------------------


@pytest.mark.parametrize(
    "method,path_suffix,service_function",
    [
        (
            "GET",
            "confirmations",
            "get_confirmation_summary",
        ),
        (
            "POST",
            "confirmations",
            "create_confirmation",
        ),
        (
            "DELETE",
            "confirmations/me",
            "delete_confirmation",
        ),
    ],
)
@pytest.mark.parametrize(
    "invalid_id",
    [0, -1, "invalid"],
)
def test_invalid_obstacle_id(
    authenticated_client,
    method,
    path_suffix,
    service_function,
    invalid_id,
):
    with patch(f"{SERVICE_PATH}.{service_function}") as mock_service:
        response = authenticated_client.request(
            method,
            f"{BASE_URL}/{invalid_id}/{path_suffix}",
        )

        assert response.status_code == 422
        mock_service.assert_not_called()
