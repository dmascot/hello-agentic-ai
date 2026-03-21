import asyncio

from adapters.mcp.static import StaticMCPClient


def test_static_mcp_client_lists_capabilities() -> None:
    client = StaticMCPClient()

    capabilities = asyncio.run(client.list_capabilities())

    assert [capability.name for capability in capabilities] == ["mcp.math.square"]


def test_static_mcp_client_executes_square_tool() -> None:
    client = StaticMCPClient()

    result = asyncio.run(client.call_tool("mcp.math.square", {"value": 7}))

    assert result.ok is True
    assert result.data["value"] == 49.0
