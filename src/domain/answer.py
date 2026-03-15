from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Answer:
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)

