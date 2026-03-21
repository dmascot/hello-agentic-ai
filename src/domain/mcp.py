from dataclasses import dataclass

from domain.tool import ToolContract


@dataclass(frozen=True)
class MCPToolCapability:
    name: str
    description: str
    contract: ToolContract
