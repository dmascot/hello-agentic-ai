from adapters.explainers.llm import LLMExplainer
from infra.explainer_factory import build_explainer
from infra.settings import Settings


def test_build_explainer_returns_none_when_llm_disabled() -> None:
    explainer = build_explainer(Settings())

    assert explainer is None


def test_build_explainer_returns_llm_explainer_for_ollama() -> None:
    explainer = build_explainer(Settings(llm_provider="ollama", llm_model="llama3.2"))

    assert isinstance(explainer, LLMExplainer)
