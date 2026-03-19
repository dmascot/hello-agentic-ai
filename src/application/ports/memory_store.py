from typing import Protocol

from domain.memory import MemoryRecord


class MemoryStore(Protocol):
    async def load_preferences(self, *, namespace: str) -> dict[str, str]: ...

    async def search_records(
        self,
        *,
        namespace: str,
        query: str,
        limit: int,
    ) -> list[MemoryRecord]: ...

    async def save_preference(
        self,
        *,
        namespace: str,
        key: str,
        value: str,
    ) -> None: ...

    async def save_example(
        self,
        *,
        namespace: str,
        question: str,
        final_answer: str,
        tool_name: str,
        tool_input: dict,
        value: object,
    ) -> None: ...
