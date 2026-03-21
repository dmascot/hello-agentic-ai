import pytest
from pydantic import ValidationError

from infra.settings import Settings


def test_settings_defaults(monkeypatch) -> None:
    monkeypatch.delenv("MATH_TUTOR_ENV", raising=False)
    monkeypatch.delenv("MATH_TUTOR_SERVICE_NAME", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MAX_STEPS", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MAX_RETRIES", raising=False)
    monkeypatch.delenv("MATH_TUTOR_SESSION_MEMORY_SIZE", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MEMORY_BACKEND", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MEMORY_DATABASE_PATH", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MEMORY_NAMESPACE", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MEMORY_RETRIEVAL_LIMIT", raising=False)
    monkeypatch.delenv("MATH_TUTOR_RETRIEVAL_BACKEND", raising=False)
    monkeypatch.delenv("MATH_TUTOR_RETRIEVAL_CORPUS_PATH", raising=False)
    monkeypatch.delenv("MATH_TUTOR_RETRIEVAL_TOP_K", raising=False)
    monkeypatch.delenv("MATH_TUTOR_MCP_BACKEND", raising=False)
    monkeypatch.delenv("MATH_TUTOR_TELEMETRY_BACKEND", raising=False)
    monkeypatch.delenv("MATH_TUTOR_TOOL_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_MODEL", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_API_KEY", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_PROMPT_NAME", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_EXPLAIN_PROMPT_NAME", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_DEBUG", raising=False)
    monkeypatch.delenv("MATH_TUTOR_API_HOST", raising=False)
    monkeypatch.delenv("MATH_TUTOR_API_PORT", raising=False)

    settings = Settings()

    assert settings.env == "development"
    assert settings.service_name == "math-tutor-agent"
    assert settings.max_steps == 8
    assert settings.max_retries == 1
    assert settings.session_memory_size == 4
    assert settings.memory_backend == "none"
    assert settings.memory_database_path == ".state/math_tutor_memory.sqlite3"
    assert settings.memory_namespace == "default"
    assert settings.memory_retrieval_limit == 3
    assert settings.retrieval_backend == "none"
    assert settings.retrieval_corpus_path == "docs/retrieval"
    assert settings.retrieval_top_k == 3
    assert settings.mcp_backend == "none"
    assert settings.telemetry_backend == "default"
    assert settings.llm_provider == "none"
    assert settings.llm_model == "gpt-5-mini"
    assert settings.llm_prompt_name == "default"
    assert settings.llm_explain_prompt_name == "default"
    assert settings.llm_debug is False
    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8000


def test_settings_reads_environment_overrides(monkeypatch) -> None:
    monkeypatch.setenv("MATH_TUTOR_ENV", "test")
    monkeypatch.setenv("MATH_TUTOR_SERVICE_NAME", "custom-agent")
    monkeypatch.setenv("MATH_TUTOR_MAX_STEPS", "12")
    monkeypatch.setenv("MATH_TUTOR_SESSION_MEMORY_SIZE", "6")
    monkeypatch.setenv("MATH_TUTOR_MEMORY_BACKEND", "sqlite")
    monkeypatch.setenv("MATH_TUTOR_MEMORY_DATABASE_PATH", "/tmp/math-memory.sqlite3")
    monkeypatch.setenv("MATH_TUTOR_MEMORY_NAMESPACE", "alice")
    monkeypatch.setenv("MATH_TUTOR_MEMORY_RETRIEVAL_LIMIT", "5")
    monkeypatch.setenv("MATH_TUTOR_RETRIEVAL_BACKEND", "local")
    monkeypatch.setenv("MATH_TUTOR_RETRIEVAL_CORPUS_PATH", "/tmp/retrieval")
    monkeypatch.setenv("MATH_TUTOR_RETRIEVAL_TOP_K", "4")
    monkeypatch.setenv("MATH_TUTOR_MCP_BACKEND", "static")
    monkeypatch.setenv("MATH_TUTOR_TELEMETRY_BACKEND", "none")
    monkeypatch.setenv("MATH_TUTOR_TOOL_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("MATH_TUTOR_LLM_PROVIDER", "ollama")
    monkeypatch.setenv("MATH_TUTOR_LLM_MODEL", "llama3.2")
    monkeypatch.setenv("MATH_TUTOR_LLM_PROMPT_NAME", "strict_local")
    monkeypatch.setenv("MATH_TUTOR_LLM_EXPLAIN_PROMPT_NAME", "teacher")
    monkeypatch.setenv("MATH_TUTOR_LLM_DEBUG", "true")
    monkeypatch.setenv("MATH_TUTOR_API_HOST", "0.0.0.0")
    monkeypatch.setenv("MATH_TUTOR_API_PORT", "9000")

    settings = Settings()

    assert settings.env == "test"
    assert settings.service_name == "custom-agent"
    assert settings.max_steps == 12
    assert settings.session_memory_size == 6
    assert settings.memory_backend == "sqlite"
    assert settings.memory_database_path == "/tmp/math-memory.sqlite3"
    assert settings.memory_namespace == "alice"
    assert settings.memory_retrieval_limit == 5
    assert settings.retrieval_backend == "local"
    assert settings.retrieval_corpus_path == "/tmp/retrieval"
    assert settings.retrieval_top_k == 4
    assert settings.mcp_backend == "static"
    assert settings.telemetry_backend == "none"
    assert settings.tool_timeout_seconds == 2.5
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "llama3.2"
    assert settings.llm_prompt_name == "strict_local"
    assert settings.llm_explain_prompt_name == "teacher"
    assert settings.llm_debug is True
    assert settings.api_host == "0.0.0.0"
    assert settings.api_port == 9000


def test_settings_rejects_invalid_values(monkeypatch) -> None:
    monkeypatch.setenv("MATH_TUTOR_MAX_STEPS", "0")

    with pytest.raises(ValidationError):
        Settings()


def test_settings_ignores_empty_environment_values(monkeypatch) -> None:
    monkeypatch.setenv("MATH_TUTOR_RETRIEVAL_TOP_K", "")

    settings = Settings()

    assert settings.retrieval_top_k == 3
