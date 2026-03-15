import pytest
from pydantic import ValidationError

from infra.settings import Settings


def test_settings_defaults() -> None:
    settings = Settings()

    assert settings.env == "development"
    assert settings.max_steps == 8
    assert settings.max_retries == 1


def test_settings_reads_environment_overrides(monkeypatch) -> None:
    monkeypatch.setenv("MATH_TUTOR_ENV", "test")
    monkeypatch.setenv("MATH_TUTOR_MAX_STEPS", "12")
    monkeypatch.setenv("MATH_TUTOR_TOOL_TIMEOUT_SECONDS", "2.5")

    settings = Settings()

    assert settings.env == "test"
    assert settings.max_steps == 12
    assert settings.tool_timeout_seconds == 2.5


def test_settings_rejects_invalid_values(monkeypatch) -> None:
    monkeypatch.setenv("MATH_TUTOR_MAX_STEPS", "0")

    with pytest.raises(ValidationError):
        Settings()
