from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.main import app

OBSTACLE_PAYLOAD = {
    "type": "broken_sidewalk",
    "latitude": 43.25421,
    "longitude": 76.93142,
    "description": "Authorization test",
}

TEST_USER = {
    "id": 100,
    "email": "rbac@example.com",
    "name": "RBAC Test User",
    "role": "user",
    "created_at": datetime.now(UTC),
}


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


def test_guest_cannot_create_obstacle(client):
    with patch("app.routers.obstacles.create_obstacle") as mock_create:
        response = client.post(
            "/api/v1/obstacles",
            json=OBSTACLE_PAYLOAD,
        )

        assert response.status_code == 401
        mock_create.assert_not_called()


def test_invalid_token_cannot_create_obstacle(client):
    with patch("app.routers.obstacles.create_obstacle") as mock_create:
        response = client.post(
            "/api/v1/obstacles",
            json=OBSTACLE_PAYLOAD,
            headers={"Authorization": "Bearer invalid-token"},
        )

        assert response.status_code == 401
        mock_create.assert_not_called()


def test_guest_can_view_obstacles(client):
    with patch(
        "app.routers.obstacles.get_all_obstacles",
        return_value=[],
    ):
        response = client.get("/api/v1/obstacles")

    assert response.status_code == 200
    assert response.json() == []


def test_authenticated_user_can_create_obstacle(
    authenticated_client,
):
    now = datetime.now(UTC)

    obstacle = {
        "id": 999,
        **OBSTACLE_PAYLOAD,
        "severity": "yellow",
        "status": "pending",
        "created_by": TEST_USER["id"],
        "photo_url": None,
        "created_at": now,
        "updated_at": now,
        "verified_at": None,
    }

    with patch(
        "app.routers.obstacles.create_obstacle",
        return_value=obstacle,
    ) as mock_create:
        response = authenticated_client.post(
            "/api/v1/obstacles",
            json=OBSTACLE_PAYLOAD,
        )

        assert response.status_code == 201
        assert response.json()["created_by"] == 100

        assert mock_create.call_args.kwargs["created_by"] == TEST_USER["id"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("created_by", 1),
        ("status", "verified"),
        ("severity", "green"),
        ("id", 1),
    ],
)
def test_user_cannot_assign_protected_fields(
    authenticated_client,
    field,
    value,
):
    payload = {
        **OBSTACLE_PAYLOAD,
        field: value,
    }

    with patch("app.routers.obstacles.create_obstacle") as mock_create:
        response = authenticated_client.post(
            "/api/v1/obstacles",
            json=payload,
        )

        assert response.status_code == 422
        mock_create.assert_not_called()
