
import pytest

from pydantic import ValidationError

from app.schemas.obstacle import ObstacleCreate

from app.services.obstacle_rules import (
    determine_severity,
)


@pytest.mark.parametrize(
    "obstacle_type, expected",
    [
        ("stairs", "red"),
        ("high_curb", "red"),
        ("blocked_path", "red"),
        ("missing_ramp", "red"),
        ("broken_sidewalk", "yellow"),
        ("steep_slope", "yellow"),
        ("narrow_path", "yellow"),
        ("curb", "yellow"),
        ("construction", "yellow"),
        ("other", "yellow"),
        ("ramp", "green"),
        ("accessible_crossing", "green"),
    ],
)
def test_severity_classification(
    obstacle_type,
    expected,
):

    assert determine_severity(
        obstacle_type
    ) == expected


def test_valid_obstacle():

    obstacle = ObstacleCreate(
        type="stairs",
        latitude=43.259,
        longitude=76.932,
    )

    assert obstacle.type == "stairs"


def test_invalid_obstacle_type():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="invalid",
            latitude=43.259,
            longitude=76.932,
        )


def test_invalid_latitude():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="stairs",
            latitude=150,
            longitude=76.932,
        )


def test_invalid_longitude():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="stairs",
            latitude=43.259,
            longitude=200,
        )


def test_client_cannot_set_status():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="stairs",
            latitude=43.259,
            longitude=76.932,
            status="verified",
        )


def test_client_cannot_set_severity():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="stairs",
            latitude=43.259,
            longitude=76.932,
            severity="green",
        )


def test_client_cannot_set_author():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="stairs",
            latitude=43.259,
            longitude=76.932,
            created_by=1,
        )


def test_description_length():

    with pytest.raises(ValidationError):

        ObstacleCreate(
            type="stairs",
            latitude=43.259,
            longitude=76.932,
            description="a" * 1001,
        )
