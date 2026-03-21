from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MATH_TUTOR_",
        extra="ignore",
        env_ignore_empty=True,
    )

    env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    service_name: str = Field(default="math-tutor-agent")
    max_steps: int = Field(default=8, ge=1)
    max_retries: int = Field(default=1, ge=0)
    session_memory_size: int = Field(default=4, ge=1)
    memory_backend: str = Field(default="none")
    memory_database_path: str = Field(default=".state/math_tutor_memory.sqlite3")
    memory_namespace: str = Field(default="default", min_length=1)
    memory_retrieval_limit: int = Field(default=3, ge=1)
    retrieval_backend: str = Field(default="none")
    retrieval_corpus_path: str = Field(default="docs/retrieval")
    retrieval_top_k: int = Field(default=3, ge=1)
    mcp_backend: str = Field(default="none")
    telemetry_backend: str = Field(default="default")
    tool_timeout_seconds: float = Field(default=5.0, gt=0.0)
    llm_provider: str = Field(default="none")
    llm_model: str = Field(default="gpt-5-mini")
    llm_base_url: str = Field(default="")
    llm_api_key: str | None = Field(default=None)
    llm_timeout_seconds: float = Field(default=15.0, gt=0.0)
    llm_prompt_name: str = Field(default="default", min_length=1)
    llm_explain_prompt_name: str = Field(default="default", min_length=1)
    llm_debug: bool = Field(default=False)
    api_host: str = Field(default="127.0.0.1")
    api_port: int = Field(default=8000, ge=1, le=65535)
