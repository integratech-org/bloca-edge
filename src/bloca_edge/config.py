from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        env_ignore_empty=True,
    )

    cloud_ws_url: str
    machine_token: str

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_client_id: str
    mqtt_clean_session: bool = False
    mqtt_keepalive: int = 60

    db_path: Path = Path("data/bloca.db")

    status_stale_after_s: float = 15.0
    heartbeat_interval_s: float = 5.0


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
