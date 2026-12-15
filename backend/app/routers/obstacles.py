from fastapi import (
    APIRouter,
    HTTPException,
    Path,
    Query,
    status,
)

from app.core.dependencies import CurrentUser
from app.schemas.obstacle import (
    NearbyObstacleResponse,
    ObstacleCreate,
    ObstacleResponse,
)
from app.services.obstacle_service import (
    DuplicateObstacleError,
    create_obstacle,
    get_all_obstacles,
    get_nearby_obstacles,
    get_obstacle_by_id,
)

router = APIRouter(
    prefix="/api/v1/obstacles",
    tags=["Obstacles"],
)


@router.get(
    "",
    response_model=list[ObstacleResponse],
)
def list_obstacles():
    return get_all_obstacles()


@router.get(
    "/nearby",
    response_model=list[NearbyObstacleResponse],
)
def nearby_obstacles(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius: float = Query(500, gt=0, le=5000),
):
    return get_nearby_obstacles(
        latitude=latitude,
        longitude=longitude,
        radius=radius,
    )


@router.get(
    "/{obstacle_id}",
    response_model=ObstacleResponse,
)
def obstacle_details(
    obstacle_id: int = Path(..., gt=0),
):
    obstacle = get_obstacle_by_id(obstacle_id)

    if obstacle is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "OBSTACLE_NOT_FOUND",
                "message": "Obstacle not found.",
            },
        )

    return obstacle


@router.post(
    "",
    response_model=ObstacleResponse,
    status_code=status.HTTP_201_CREATED,
)
def report_obstacle(
    request: ObstacleCreate,
    current_user: CurrentUser,
):
    try:
        return create_obstacle(
            obstacle=request,
            created_by=current_user["id"],
        )

    except DuplicateObstacleError as error:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "DUPLICATE_OBSTACLE",
                "message": str(error),
                "existing_obstacle_id": error.obstacle_id,
            },
        ) from error
