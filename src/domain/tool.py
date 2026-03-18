from dataclasses import dataclass
from typing import Any, Literal

FieldType = Literal["str", "int", "float", "bool", "list"]


@dataclass(frozen=True)
class ToolContract:
    required: tuple[str, ...]
    properties: dict[str, FieldType]
    allow_extra: bool = False


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    data: dict[str, Any]
    error: str | None = None
