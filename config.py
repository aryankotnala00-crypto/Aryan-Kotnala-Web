from functools import lru_cache
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    mongo_uri: SecretStr
    mongo_db: str = "chatapp"
    frontend_origin: str
    allowed_hosts: list[str] = ["localhost", "127.0.0.1"]
    anthropic_api_key: SecretStr
    model_free: str = "claude-haiku-5-5"
    model_pro: str = "claude-sonnet-5-5"
    cost_free: int = 1
    cost_pro: int = 4
    daily_quota: int = 80
    stripe_secret_key: SecretStr
    stripe_webhook_secret: SecretStr
    stripe_price_id: str
    session_ttl_hours: int = 24 * 7

    @property
    def is_prod(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
