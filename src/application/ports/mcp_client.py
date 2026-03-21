from typing import Any, Protocol

from domain.mcp import MCPToolCapability
from domain.tool import ToolResult


class MCPClient(Protocol):
    async def list_capabilities(self) -> list[MCPToolCapability]: ...

    async def call_tool(self, name: str, args: dict[str, Any]) -> ToolResult: ...
