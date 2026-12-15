from typing import Annotated

from fastapi import (
    Depends,
    HTTPException,
    status,
)
from fastapi.security import OAuth2PasswordBearer

from app.core.security import (
    TokenValidationError,
    decode_access_token,
)
from app.services.user_service import (
    get_user_by_id,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: Annotated[
        str,
        Depends(oauth2_scheme),
    ],
):

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        user_id = decode_access_token(token)

    except TokenValidationError:
        raise credentials_exception

    user = get_user_by_id(user_id)

    if user is None:
        raise credentials_exception

    return user


def require_moderator(
    current_user: Annotated[
        dict,
        Depends(get_current_user),
    ],
):

    if current_user["role"] != "moderator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Moderator access required.",
        )

    return current_user


CurrentUser = Annotated[
    dict,
    Depends(get_current_user),
]


ModeratorUser = Annotated[
    dict,
    Depends(require_moderator),
]
