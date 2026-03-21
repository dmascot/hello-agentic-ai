from adapters.mcp.static import StaticMCPClient
from application.ports.mcp_client import MCPClient
from infra.settings import Settings


def build_mcp_client(settings: Settings) -> MCPClient | None:
    if settings.mcp_backend == "none":
        return None
    if settings.mcp_backend == "static":
        return StaticMCPClient()
    return None
