from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "AccessWay API"
    app_version: str = "0.1.0"
    app_env: str = "development"

    db_host: str = "localhost"
    db_port: int = 5050
    db_name: str = "accessway"
    db_user: str = "accessway_app"
    db_password: SecretStr

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()