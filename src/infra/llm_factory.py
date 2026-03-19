from adapters.llm.anthropic import AnthropicClient
from adapters.llm.ollama import OllamaClient
from adapters.llm.openai import OpenAIClient
from adapters.llm.router import StaticLLMRouter
from application.ports.llm_router import LLMRouter
from infra.settings import Settings


def build_llm_router(settings: Settings) -> LLMRouter | None:
    if settings.llm_provider == "none":
        return None

    if settings.llm_provider == "openai":
        if settings.llm_api_key is None:
            return None
        client = OpenAIClient(
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url or "https://api.openai.com/v1/chat/completions",
            timeout_seconds=settings.llm_timeout_seconds,
        )
    elif settings.llm_provider == "anthropic":
        if settings.llm_api_key is None:
            return None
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
        return None

    return StaticLLMRouter(default_client=client)
