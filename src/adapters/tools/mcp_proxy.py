from typing import Any

from application.ports.mcp_client import MCPClient
from domain.mcp import MCPToolCapability
from domain.tool import ToolContract, ToolResult


class MCPToolProxy:
    def __init__(self, *, client: MCPClient, capability: MCPToolCapability) -> None:
        self._client = client
        self._capability = capability

    @property
    def name(self) -> str:
        return self._capability.name

    @property
    def description(self) -> str:
        return self._capability.description

    @property
    def contract(self) -> ToolContract:
        return self._capability.contract

    async def run(self, args: dict[str, Any]) -> ToolResult:
        return await self._client.call_tool(self._capability.name, args)
