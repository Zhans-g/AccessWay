from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    role: Literal["user", "moderator"]
    created_at: datetime
