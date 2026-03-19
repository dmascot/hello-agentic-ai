from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class MemoryRecord:
    kind: Literal["preference", "example"]
    namespace: str
    key: str
    value: str
    summary: str
    metadata: dict[str, Any] = field(default_factory=dict)
