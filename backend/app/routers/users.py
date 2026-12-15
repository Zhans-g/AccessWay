from fastapi import APIRouter

from app.core.dependencies import CurrentUser
from app.schemas.user import UserResponse

router = APIRouter(
    prefix="/api/v1/users",
    tags=["Users"],
)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"description": "Authentication required"}},
)
def get_my_profile(
    current_user: CurrentUser,
):

    return current_user
