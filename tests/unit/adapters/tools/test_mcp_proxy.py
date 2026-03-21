import asyncio

from adapters.mcp.static import StaticMCPClient
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.mcp_proxy import MCPToolProxy
from adapters.tools.registry import ToolRegistry


def test_mcp_proxy_runs_through_local_tool_execution_path() -> None:
    client = StaticMCPClient()
    capability = asyncio.run(client.list_capabilities())[0]
    proxy = MCPToolProxy(client=client, capability=capability)
    executor = LocalToolExecutor(ToolRegistry([proxy]))

    result = asyncio.run(executor.run("mcp.math.square", {"value": 5}))

    assert result.ok is True
    assert result.data["value"] == 25.0
