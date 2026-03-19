from adapters.planners.llm import LLMPlanner
from adapters.planners.math import MathPlanner
from infra.planner_factory import build_planner
from infra.settings import Settings


def test_build_planner_returns_math_planner_when_llm_disabled(monkeypatch) -> None:
    monkeypatch.delenv("MATH_TUTOR_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_MODEL", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_API_KEY", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_PROMPT_NAME", raising=False)
    monkeypatch.delenv("MATH_TUTOR_LLM_DEBUG", raising=False)

    planner = build_planner(Settings())

    assert isinstance(planner, MathPlanner)


def test_build_planner_returns_fallback_when_provider_requires_missing_key() -> None:
    settings = Settings(llm_provider="openai")

    planner = build_planner(settings)

    assert isinstance(planner, MathPlanner)


def test_build_planner_returns_llm_planner_for_ollama() -> None:
    settings = Settings(llm_provider="ollama", llm_model="llama3.2")

    planner = build_planner(settings)

    assert isinstance(planner, LLMPlanner)
    assert planner._prompt_name == "default"
