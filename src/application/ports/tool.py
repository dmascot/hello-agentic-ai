from typing import Any, Protocol

from domain.tool import ToolContract, ToolResult


# Driven port: implemented by adapter-level tools and invoked by the application.
class Tool(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    @property
    def contract(self) -> ToolContract: ...

    async def run(self, args: dict[str, Any]) -> ToolResult: ...
