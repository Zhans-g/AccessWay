from datetime import datetime

from pydantic import BaseModel, Field


class ConfirmationResponse(BaseModel):
    id: int
    obstacle_id: int
    user_id: int
    created_at: datetime


class ConfirmationSummaryResponse(BaseModel):
    obstacle_id: int
    confirmation_count: int = Field(ge=0)
