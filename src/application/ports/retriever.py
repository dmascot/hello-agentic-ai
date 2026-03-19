from typing import Protocol

from domain.document import Document


class Retriever(Protocol):
    async def retrieve(self, *, query: str, top_k: int) -> list[Document]: ...
