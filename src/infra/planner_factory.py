from adapters.llm.anthropic import AnthropicClient
from adapters.llm.ollama import OllamaClient
from adapters.llm.openai import OpenAIClient
from adapters.llm.router import StaticLLMRouter
from adapters.planners.llm import LLMPlanner
from adapters.planners.math import MathPlanner
from application.ports.planner import Planner
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
    VECTOR_TOOL_NAME,
)
from infra.settings import Settings


def build_planner(settings: Settings) -> Planner:
    fallback_planner = MathPlanner()
    allowlisted_tools = (
        ARITHMETIC_TOOL_NAME,
        EXPRESSION_TOOL_NAME,
        TRIG_TOOL_NAME,
        VECTOR_TOOL_NAME,
    )
    if settings.llm_provider == "none":
        return fallback_planner

    if settings.llm_provider == "openai":
        if settings.llm_api_key is None:
            return fallback_planner
        client = OpenAIClient(
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url or "https://api.openai.com/v1/chat/completions",
            timeout_seconds=settings.llm_timeout_seconds,
        )
    elif settings.llm_provider == "anthropic":
        if settings.llm_api_key is None:
            return fallback_planner
        client = AnthropicClient(
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url or "https://api.anthropic.com/v1/messages",
            timeout_seconds=settings.llm_timeout_seconds,
        )
    elif settings.llm_provider == "ollama":
        client = OllamaClient(
            model=settings.llm_model,
            base_url=settings.llm_base_url or "http://127.0.0.1:11434/api/chat",
            timeout_seconds=settings.llm_timeout_seconds,
        )
    else:
        return fallback_planner

    return LLMPlanner(
        router=StaticLLMRouter(default_client=client),
        fallback_planner=fallback_planner,
        allowlisted_tools=allowlisted_tools,
        max_steps=settings.max_steps,
        prompt_name=settings.llm_prompt_name,
        debug=settings.llm_debug,
    )
