
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


VALID_POINTS = {
    "start_latitude": 43.2570,
    "start_longitude": 76.9300,
    "end_latitude": 43.2600,
    "end_longitude": 76.9350,
}


BLOCKED_POINTS = {
    "start_latitude": 43.2567,
    "start_longitude": 76.9286,
    "end_latitude": 43.2600,
    "end_longitude": 76.9350,
}


def test_graph_info():

    response = client.get(
        "/api/v1/routes/graph/info"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["nodes"] > 0
    assert data["edges"] > 0
    assert data["graph_type"] == "MultiDiGraph"


def test_shortest_route_api():

    response = client.post(
        "/api/v1/routes/calculate",
        json={
            **VALID_POINTS,
            "route_type": "shortest",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["algorithm"] == "dijkstra"
    assert data["route_type"] == "shortest"
    assert data["distance_meters"] > 0
    assert len(data["coordinates"]) > 0


def test_accessible_route_api():

    response = client.post(
        "/api/v1/routes/calculate",
        json={
            **VALID_POINTS,
            "route_type": "accessible",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["route_type"] == "accessible"

    assert data["distance_meters"] > 0

    assert data["route_cost"] >= (
        data["distance_meters"]
    )

    assert data[
        "accessibility_guaranteed"
    ] is False


def test_no_accessible_route_api():

    response = client.post(
        "/api/v1/routes/calculate",
        json={
            **BLOCKED_POINTS,
            "route_type": "accessible",
        },
    )

    assert response.status_code == 404

    assert response.json()["detail"]["code"] == (
        "NO_ACCESSIBLE_ROUTE"
    )


def test_compare_routes_api():

    response = client.post(
        "/api/v1/routes/compare",
        json=VALID_POINTS,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["shortest"] is not None
    assert data["accessible"] is not None

    assert data[
        "distance_difference_meters"
    ] >= 0


def test_compare_with_blocked_route():

    response = client.post(
        "/api/v1/routes/compare",
        json=BLOCKED_POINTS,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["shortest"] is not None
    assert data["accessible"] is None

    assert data["accessible_error"]["code"] == (
        "NO_ACCESSIBLE_ROUTE"
    )


def test_invalid_latitude():

    response = client.post(
        "/api/v1/routes/calculate",
        json={
            **VALID_POINTS,
            "start_latitude": 150,
            "route_type": "accessible",
        },
    )

    assert response.status_code == 422


def test_invalid_route_type():

    response = client.post(
        "/api/v1/routes/calculate",
        json={
            **VALID_POINTS,
            "route_type": "invalid",
        },
    )

    assert response.status_code == 422
