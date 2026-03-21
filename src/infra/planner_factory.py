from adapters.planners.llm import LLMPlanner
from adapters.planners.math import MathPlanner
from application.ports.planner import Planner
from domain.tool import ToolContract
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EQUATION_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
    VECTOR_TOOL_NAME,
)
from infra.llm_factory import build_llm_router
from infra.settings import Settings


def build_planner(
    settings: Settings,
    extra_tool_names: tuple[str, ...] = (),
    extra_tool_contracts: dict[str, ToolContract] | None = None,
) -> Planner:
    fallback_planner = MathPlanner()
    allowlisted_tools = (
        ARITHMETIC_TOOL_NAME,
        EQUATION_TOOL_NAME,
        EXPRESSION_TOOL_NAME,
        TRIG_TOOL_NAME,
        VECTOR_TOOL_NAME,
        *extra_tool_names,
    )
    router = build_llm_router(settings)
    if router is None:
        return fallback_planner

    return LLMPlanner(
        router=router,
        fallback_planner=fallback_planner,
        allowlisted_tools=allowlisted_tools,
        tool_contracts=extra_tool_contracts,
        max_steps=settings.max_steps,
        prompt_name=settings.llm_prompt_name,
        debug=settings.llm_debug,
    )
