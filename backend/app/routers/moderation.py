from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.core.dependencies import ModeratorUser
from app.schemas.moderation import (
    ModerationHistoryResponse,
    ModerationObstacleResponse,
    ModerationResultResponse,
    ModerationStatisticsResponse,
    ModerationStatusUpdate,
)
from app.schemas.obstacle import ObstacleStatus
from app.services.moderation_service import (
    InvalidStatusTransitionError,
    ObstacleNotFoundError,
    get_moderation_history,
    get_moderation_obstacles,
    get_moderation_statistics,
    moderate_obstacle,
)

router = APIRouter(
    prefix="/api/v1/moderation",
    tags=["Moderation"],
)


@router.get(
    "/obstacles",
    response_model=list[ModerationObstacleResponse],
)
def moderation_queue(
    moderator: ModeratorUser,
    obstacle_status: Annotated[
        ObstacleStatus,
        Query(alias="status"),
    ] = "pending",
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 50,
    offset: Annotated[
        int,
        Query(ge=0),
    ] = 0,
):
    return get_moderation_obstacles(
        obstacle_status=obstacle_status,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/obstacles/{obstacle_id}/status",
    response_model=ModerationResultResponse,
)
def update_obstacle_status(
    obstacle_id: Annotated[int, Path(gt=0)],
    request: ModerationStatusUpdate,
    moderator: ModeratorUser,
):
    try:
        return moderate_obstacle(
            obstacle_id=obstacle_id,
            moderator_id=moderator["id"],
            request=request,
        )

    except ObstacleNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "OBSTACLE_NOT_FOUND",
                "message": str(error),
            },
        ) from error

    except InvalidStatusTransitionError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INVALID_STATUS_TRANSITION",
                "message": str(error),
            },
        ) from error


@router.get(
    "/obstacles/{obstacle_id}/history",
    response_model=list[ModerationHistoryResponse],
)
def moderation_history(
    obstacle_id: Annotated[int, Path(gt=0)],
    moderator: ModeratorUser,
):
    try:
        return get_moderation_history(
            obstacle_id=obstacle_id,
        )

    except ObstacleNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "OBSTACLE_NOT_FOUND",
                "message": str(error),
            },
        ) from error


@router.get(
    "/statistics",
    response_model=ModerationStatisticsResponse,
)
def moderation_statistics(
    moderator: ModeratorUser,
):
    return get_moderation_statistics()
