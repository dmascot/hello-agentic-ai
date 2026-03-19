from application.ports.llm import LLMClient


class StaticLLMRouter:
    def __init__(self, *, default_client: LLMClient) -> None:
        self._default_client = default_client

    def client_for(self, *, task: str) -> LLMClient:
        del task
        return self._default_client
