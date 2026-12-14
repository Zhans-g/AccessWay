
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


ObstacleType = Literal[
    "stairs",
    "high_curb",
    "blocked_path",
    "missing_ramp",
    "broken_sidewalk",
    "steep_slope",
    "narrow_path",
    "curb",
    "construction",
    "ramp",
    "accessible_crossing",
    "other",
]


ObstacleSeverity = Literal[
    "red",
    "yellow",
    "green",
]


ObstacleStatus = Literal[
    "pending",
    "verified",
    "rejected",
    "resolved",
]


class ObstacleCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    type: ObstacleType

    latitude: float = Field(
        ..., ge=-90, le=90
    )

    longitude: float = Field(
        ..., ge=-180, le=180
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )


class ObstacleResponse(BaseModel):

    id: int

    type: ObstacleType

    severity: ObstacleSeverity

    latitude: float
    longitude: float

    description: str | None = None
    photo_url: str | None = None

    status: ObstacleStatus

    created_by: int | None = None

    created_at: datetime

    updated_at: datetime | None = None

    verified_at: datetime | None = None


class NearbyObstacleResponse(ObstacleResponse):

    distance_meters: float
