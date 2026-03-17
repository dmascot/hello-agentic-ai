from typing import Any

from domain.tool import ToolResult

from .registry import ToolRegistry


class LocalToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    async def run(self, tool_name: str, tool_input: dict[str, Any]) -> ToolResult:
        tool = self._registry.get(tool_name)
        if tool is None:
            return ToolResult(
                ok=False,
                data={
                    "category": "validation_error",
                    "code": "unknown_tool",
                    "details": {"tool_name": tool_name},
                },
                error=f"Unknown tool: {tool_name}",
            )
        return await tool.run(tool_input)
