from adapters.explainers.llm import LLMExplainer
from infra.llm_factory import build_llm_router
from infra.retriever_factory import build_retriever
from infra.settings import Settings


def build_explainer(settings: Settings) -> LLMExplainer | None:
    router = build_llm_router(settings)
    if router is None:
        return None
    return LLMExplainer(
        router=router,
        retriever=build_retriever(settings),
        retrieval_top_k=settings.retrieval_top_k,
        prompt_name=settings.llm_explain_prompt_name,
        debug=settings.llm_debug,
    )
