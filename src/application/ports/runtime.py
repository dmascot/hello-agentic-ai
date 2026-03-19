from dataclasses import dataclass, field
from typing import Any, Protocol

from domain.agent_state import AgentState
from domain.goal import Goal
from domain.observation import Observation


@dataclass(frozen=True)
class AgentResult:
    final_message: str
    observations: list[Observation]
    reflection: dict[str, Any]
    state: AgentState = field(default_factory=AgentState)


# Driving port: exposed by the application for CLI, API, or notebook entrypoints.
class Runtime(Protocol):
    async def run(
        self,
        *,
        goal: Goal,
        user_message: str,
        state: AgentState | None = None,
        memory_namespace: str | None = None,
    ) -> AgentResult: ...
