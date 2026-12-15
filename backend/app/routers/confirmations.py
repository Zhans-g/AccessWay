from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Path,
    Response,
    status,
)

from app.core.dependencies import CurrentUser
from app.schemas.confirmation import (
    ConfirmationResponse,
    ConfirmationSummaryResponse,
)
from app.services.confirmation_service import (
    ConfirmationNotFoundError,
    DuplicateConfirmationError,
    InvalidObstacleStatusError,
    ObstacleNotFoundError,
    SelfConfirmationError,
    create_confirmation,
    delete_confirmation,
    get_confirmation_summary,
)

router = APIRouter(
    prefix="/api/v1/obstacles",
    tags=["Confirmations"],
)


@router.post(
    "/{obstacle_id}/confirmations",
    response_model=ConfirmationResponse,
    status_code=status.HTTP_201_CREATED,
)
def confirm_obstacle(
    obstacle_id: Annotated[int, Path(gt=0)],
    current_user: CurrentUser,
):
    try:
        return create_confirmation(
            obstacle_id=obstacle_id,
            user_id=current_user["id"],
        )

    except ObstacleNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "OBSTACLE_NOT_FOUND",
                "message": str(error),
            },
        ) from error

    except SelfConfirmationError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "SELF_CONFIRMATION_FORBIDDEN",
                "message": str(error),
            },
        ) from error

    except DuplicateConfirmationError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DUPLICATE_CONFIRMATION",
                "message": str(error),
            },
        ) from error

    except InvalidObstacleStatusError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INVALID_OBSTACLE_STATUS",
                "message": str(error),
            },
        ) from error


@router.get(
    "/{obstacle_id}/confirmations",
    response_model=ConfirmationSummaryResponse,
)
def confirmation_summary(
    obstacle_id: Annotated[int, Path(gt=0)],
):
    try:
        return get_confirmation_summary(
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


@router.delete(
    "/{obstacle_id}/confirmations/me",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def remove_my_confirmation(
    obstacle_id: Annotated[int, Path(gt=0)],
    current_user: CurrentUser,
):
    try:
        delete_confirmation(
            obstacle_id=obstacle_id,
            user_id=current_user["id"],
        )

    except ObstacleNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "OBSTACLE_NOT_FOUND",
                "message": str(error),
            },
        ) from error

    except ConfirmationNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "CONFIRMATION_NOT_FOUND",
                "message": str(error),
            },
        ) from error

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
