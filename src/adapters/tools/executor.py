import asyncio
from typing import Any

from domain.tool import ToolResult

from .registry import ToolRegistry


class LocalToolExecutor:
    def __init__(self, registry: ToolRegistry, *, timeout_seconds: float | None = None) -> None:
        self._registry = registry
        self._timeout_seconds = timeout_seconds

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
        try:
            if self._timeout_seconds is None:
                return await tool.run(tool_input)
            return await asyncio.wait_for(
                tool.run(tool_input),
                timeout=self._timeout_seconds,
            )
        except TimeoutError:
            return ToolResult(
                ok=False,
                data={
                    "category": "runtime_error",
                    "code": "tool_timeout",
                    "details": {"tool_name": tool_name},
                    "retryable": True,
                },
                error=f"Tool `{tool_name}` timed out.",
            )
