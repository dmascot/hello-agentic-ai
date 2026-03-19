from adapters.planners.llm import LLMPlanner
from adapters.planners.math import MathPlanner
from application.ports.planner import Planner
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
    VECTOR_TOOL_NAME,
)
from infra.llm_factory import build_llm_router
from infra.settings import Settings


def build_planner(settings: Settings) -> Planner:
    fallback_planner = MathPlanner()
    allowlisted_tools = (
        ARITHMETIC_TOOL_NAME,
        EXPRESSION_TOOL_NAME,
        TRIG_TOOL_NAME,
        VECTOR_TOOL_NAME,
    )
    router = build_llm_router(settings)
    if router is None:
        return fallback_planner

    return LLMPlanner(
        router=router,
        fallback_planner=fallback_planner,
        allowlisted_tools=allowlisted_tools,
        max_steps=settings.max_steps,
        prompt_name=settings.llm_prompt_name,
        debug=settings.llm_debug,
    )
