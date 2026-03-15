from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MATH_TUTOR_", extra="ignore")

    env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    max_steps: int = Field(default=8, ge=1)
    max_retries: int = Field(default=1, ge=0)
    tool_timeout_seconds: float = Field(default=5.0, gt=0.0)

