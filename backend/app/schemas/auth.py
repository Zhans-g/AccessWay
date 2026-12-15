from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=255)

    name: str = Field(
        min_length=2,
        max_length=100,
    )

    password: str = Field(
        min_length=15,
        max_length=128,
        repr=False,
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:

        return value.strip().lower()

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class TokenResponse(BaseModel):
    access_token: str

    token_type: Literal["bearer"] = "bearer"
