from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.main import app
from app.services.moderation_service import (
    InvalidStatusTransitionError,
    ObstacleNotFoundError,
)

BASE_URL = "/api/v1/moderation"
SERVICE_PATH = "app.routers.moderation"

NOW = datetime.now(UTC)

TEST_MODERATOR = {
    "id": 100,
    "email": "moderator@example.com",
    "name": "Test Moderator",
    "role": "moderator",
    "created_at": NOW,
}

TEST_USER = {
    **TEST_MODERATOR,
    "id": 101,
    "role": "user",
}

TEST_OBSTACLE = {
    "id": 10,
    "type": "broken_sidewalk",
    "severity": "yellow",
    "latitude": 43.2561,
    "longitude": 76.9301,
    "description": "Test obstacle",
    "photo_url": None,
    "status": "pending",
    "created_by": 102,
    "created_at": NOW,
    "updated_at": NOW,
    "verified_at": None,
}

TEST_HISTORY = {
    "id": 1,
    "obstacle_id": 10,
    "moderator_id": 100,
    "old_status": "pending",
    "new_status": "verified",
    "reason": "Inspection completed.",
    "created_at": NOW,
}

TEST_STATISTICS = {
    "total": 5,
    "pending": 2,
    "verified": 3,
    "rejected": 0,
    "resolved": 0,
}

VALID_REQUEST = {
    "status": "verified",
    "reason": "Inspection completed.",
}

PROTECTED_ENDPOINTS = [
    ("GET", "/obstacles"),
    ("PATCH", "/obstacles/10/status"),
    ("GET", "/obstacles/10/history"),
    ("GET", "/statistics"),
]


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def moderator_client(client):
    app.dependency_overrides[get_current_user] = lambda: TEST_MODERATOR

    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def regular_user_client(client):
    app.dependency_overrides[get_current_user] = lambda: TEST_USER

    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.parametrize(
    "method,path",
    PROTECTED_ENDPOINTS,
)
def test_guest_cannot_access_moderation(client, method, path):
    kwargs = {}

    if method == "PATCH":
        kwargs["json"] = VALID_REQUEST

    response = client.request(
        method,
        BASE_URL + path,
        **kwargs,
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method,path",
    PROTECTED_ENDPOINTS,
)
def test_regular_user_cannot_access_moderation(regular_user_client, method, path):
    kwargs = {}

    if method == "PATCH":
        kwargs["json"] = VALID_REQUEST

    response = regular_user_client.request(
        method,
        BASE_URL + path,
        **kwargs,
    )

    assert response.status_code == 403


def test_moderation_queue(moderator_client):
    result = {
        **TEST_OBSTACLE,
        "confirmation_count": 2,
    }

    with patch(
        f"{SERVICE_PATH}.get_moderation_obstacles",
        return_value=[result],
    ) as service:
        response = moderator_client.get(f"{BASE_URL}/obstacles")

    assert response.status_code == 200
    assert response.json()[0]["id"] == 10
    assert response.json()[0]["confirmation_count"] == 2

    service.assert_called_once_with(
        obstacle_status="pending",
        limit=50,
        offset=0,
    )


def test_moderation_queue_filters(moderator_client):
    with patch(
        f"{SERVICE_PATH}.get_moderation_obstacles",
        return_value=[],
    ) as service:
        response = moderator_client.get(
            f"{BASE_URL}/obstacles",
            params={
                "status": "verified",
                "limit": 20,
                "offset": 10,
            },
        )

    assert response.status_code == 200
    assert response.json() == []

    service.assert_called_once_with(
        obstacle_status="verified",
        limit=20,
        offset=10,
    )


@pytest.mark.parametrize(
    "params",
    [
        {"status": "unknown"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_invalid_queue_parameters(moderator_client, params):
    response = moderator_client.get(
        f"{BASE_URL}/obstacles",
        params=params,
    )

    assert response.status_code == 422


def test_approve_obstacle(moderator_client):
    result = {
        "obstacle": {
            **TEST_OBSTACLE,
            "status": "verified",
            "verified_at": NOW,
        },
        "history": TEST_HISTORY,
    }

    with patch(
        f"{SERVICE_PATH}.moderate_obstacle",
        return_value=result,
    ) as service:
        response = moderator_client.patch(
            f"{BASE_URL}/obstacles/10/status",
            json=VALID_REQUEST,
        )

    assert response.status_code == 200

    data = response.json()

    assert data["obstacle"]["status"] == "verified"
    assert data["history"]["moderator_id"] == 100

    arguments = service.call_args.kwargs

    assert arguments["obstacle_id"] == 10
    assert arguments["moderator_id"] == 100
    assert arguments["request"].status == "verified"


@pytest.mark.parametrize(
    "error,expected_status,expected_code",
    [
        (
            ObstacleNotFoundError("Obstacle not found."),
            404,
            "OBSTACLE_NOT_FOUND",
        ),
        (
            InvalidStatusTransitionError("Invalid transition."),
            409,
            "INVALID_STATUS_TRANSITION",
        ),
    ],
)
def test_moderation_business_errors(
    moderator_client,
    error,
    expected_status,
    expected_code,
):
    with patch(
        f"{SERVICE_PATH}.moderate_obstacle",
        side_effect=error,
    ):
        response = moderator_client.patch(
            f"{BASE_URL}/obstacles/10/status",
            json=VALID_REQUEST,
        )

    assert response.status_code == expected_status
    assert response.json()["detail"]["code"] == (expected_code)


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "pending", "reason": "Test"},
        {"status": "unknown", "reason": "Test"},
        {"status": "verified", "reason": ""},
        {"status": "verified", "reason": "   "},
        {"status": "verified", "reason": "a" * 1001},
        {"status": "verified"},
        {
            **VALID_REQUEST,
            "moderator_id": 999,
        },
        {
            **VALID_REQUEST,
            "old_status": "pending",
        },
        {
            **VALID_REQUEST,
            "created_at": NOW.isoformat(),
        },
    ],
)
def test_invalid_moderation_payload(moderator_client, payload):
    with patch(f"{SERVICE_PATH}.moderate_obstacle") as service:
        response = moderator_client.patch(
            f"{BASE_URL}/obstacles/10/status",
            json=payload,
        )

    assert response.status_code == 422
    service.assert_not_called()


def test_moderation_history(moderator_client):
    with patch(
        f"{SERVICE_PATH}.get_moderation_history",
        return_value=[TEST_HISTORY],
    ):
        response = moderator_client.get(f"{BASE_URL}/obstacles/10/history")

    assert response.status_code == 200
    assert response.json()[0]["moderator_id"] == 100
    assert response.json()[0]["new_status"] == "verified"


def test_empty_moderation_history(moderator_client):
    with patch(
        f"{SERVICE_PATH}.get_moderation_history",
        return_value=[],
    ):
        response = moderator_client.get(f"{BASE_URL}/obstacles/10/history")

    assert response.status_code == 200
    assert response.json() == []


def test_history_obstacle_not_found(moderator_client):
    with patch(
        f"{SERVICE_PATH}.get_moderation_history",
        side_effect=ObstacleNotFoundError("Obstacle not found."),
    ):
        response = moderator_client.get(f"{BASE_URL}/obstacles/999999/history")

    assert response.status_code == 404


def test_moderation_statistics(moderator_client):
    with patch(
        f"{SERVICE_PATH}.get_moderation_statistics",
        return_value=TEST_STATISTICS,
    ):
        response = moderator_client.get(f"{BASE_URL}/statistics")

    assert response.status_code == 200
    assert response.json() == TEST_STATISTICS


@pytest.mark.parametrize(
    "obstacle_id",
    [0, -1, "invalid"],
)
@pytest.mark.parametrize(
    "method,suffix",
    [
        ("PATCH", "status"),
        ("GET", "history"),
    ],
)
def test_invalid_obstacle_id(
    moderator_client,
    obstacle_id,
    method,
    suffix,
):
    kwargs = {}

    if method == "PATCH":
        kwargs["json"] = VALID_REQUEST

    response = moderator_client.request(
        method,
        f"{BASE_URL}/obstacles/{obstacle_id}/{suffix}",
        **kwargs,
    )

    assert response.status_code == 422
