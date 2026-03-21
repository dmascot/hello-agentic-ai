from adapters.mcp.static import StaticMCPClient
from infra.mcp_factory import build_mcp_client
from infra.settings import Settings


def test_build_mcp_client_returns_none_when_disabled() -> None:
    client = build_mcp_client(Settings())

    assert client is None


def test_build_mcp_client_returns_static_client_when_enabled() -> None:
    client = build_mcp_client(Settings(mcp_backend="static"))

    assert isinstance(client, StaticMCPClient)
