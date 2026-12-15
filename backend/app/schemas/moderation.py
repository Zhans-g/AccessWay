from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.obstacle import ObstacleResponse, ObstacleStatus

ModerationTargetStatus = Literal[
    "verified",
    "rejected",
    "resolved",
]


class ModerationStatusUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    status: ModerationTargetStatus

    reason: str = Field(
        min_length=1,
        max_length=1000,
    )


class ModerationHistoryResponse(BaseModel):
    id: int
    obstacle_id: int
    moderator_id: int
    old_status: ObstacleStatus
    new_status: ObstacleStatus
    reason: str
    created_at: datetime


class ModerationObstacleResponse(ObstacleResponse):
    confirmation_count: int = Field(ge=0)


class ModerationResultResponse(BaseModel):
    obstacle: ObstacleResponse
    history: ModerationHistoryResponse


class ModerationStatisticsResponse(BaseModel):
    total: int = Field(ge=0)
    pending: int = Field(ge=0)
    verified: int = Field(ge=0)
    rejected: int = Field(ge=0)
    resolved: int = Field(ge=0)
