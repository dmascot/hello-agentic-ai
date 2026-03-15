from typing import Protocol

from domain.goal import Goal
from domain.observation import Observation
from domain.plan import Plan


# Driven port: implemented by planning adapters and called by the runtime.
class Planner(Protocol):
    async def create_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
    ) -> Plan: ...
