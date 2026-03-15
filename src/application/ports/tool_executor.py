from typing import Any, Protocol

from domain.tool import ToolResult


# Driven port: implemented by tool orchestration adapters and called by the runtime.
class ToolExecutor(Protocol):
    async def run(self, tool_name: str, tool_input: dict[str, Any]) -> ToolResult: ...
