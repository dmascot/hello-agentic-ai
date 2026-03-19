from typing import Protocol

from application.ports.llm import LLMClient


class LLMRouter(Protocol):
    def client_for(self, *, task: str) -> LLMClient: ...
