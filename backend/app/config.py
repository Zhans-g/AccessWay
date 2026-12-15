from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Application
    app_name: str = "AccessWay API"
    app_version: str = "0.1.0"
    app_env: str = "development"

    # Database
    db_host: str = "localhost"
    db_port: int = 5050
    db_name: str = "accessway"
    db_user: str = "accessway_app"
    db_password: SecretStr

    # Authentication
    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"

    access_token_expire_minutes: int = Field(
        default=1440,
        gt=0,
        le=1440,
    )

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:

        secret = value.get_secret_value()

        if (
            len(secret.encode("utf-8")) < 32
            or secret == "replace_with_random_secret_key"
        ):
            raise ValueError("JWT secret key must be securely generated.")

        return value

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
