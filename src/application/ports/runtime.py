from dataclasses import dataclass
from typing import Any, Protocol

from domain.goal import Goal
from domain.observation import Observation


@dataclass(frozen=True)
class AgentResult:
    final_message: str
    observations: list[Observation]
    reflection: dict[str, Any]


# Driving port: exposed by the application for CLI, API, or notebook entrypoints.
class Runtime(Protocol):
    async def run(self, *, goal: Goal, user_message: str) -> AgentResult: ...
