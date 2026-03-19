from adapters.explainers.llm import LLMExplainer
from infra.llm_factory import build_llm_router
from infra.settings import Settings


def build_explainer(settings: Settings) -> LLMExplainer | None:
    router = build_llm_router(settings)
    if router is None:
        return None
    return LLMExplainer(
        router=router,
        prompt_name=settings.llm_explain_prompt_name,
        debug=settings.llm_debug,
    )
