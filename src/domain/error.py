from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ErrorDetail:
    category: str
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)

