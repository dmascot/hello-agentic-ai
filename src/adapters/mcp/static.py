from typing import Any

from application.ports.mcp_client import MCPClient
from domain.mcp import MCPToolCapability
from domain.tool import ToolContract, ToolResult


class StaticMCPClient(MCPClient):
    def __init__(self) -> None:
        self._capabilities = [
            MCPToolCapability(
                name="mcp.math.square",
                description="Square a numeric value through an MCP-backed tool.",
                contract=ToolContract(required=("value",), properties={"value": "float"}),
            )
        ]

    async def list_capabilities(self) -> list[MCPToolCapability]:
        return list(self._capabilities)

    async def call_tool(self, name: str, args: dict[str, Any]) -> ToolResult:
        if name != "mcp.math.square":
            return ToolResult(
                ok=False,
                data={"category": "validation_error", "code": "unknown_mcp_tool"},
                error=f"Unknown MCP tool: {name}",
            )
        value = args.get("value")
        if not isinstance(value, int | float) or isinstance(value, bool):
            return ToolResult(
                ok=False,
                data={"category": "validation_error", "code": "bad_input"},
                error="MCP square tool requires a numeric `value`.",
            )
        return ToolResult(ok=True, data={"value": float(value) * float(value)})
