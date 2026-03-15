from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Observation:
    event: str
    data: dict[str, Any]

