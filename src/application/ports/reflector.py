from typing import Protocol

from domain.goal import Goal
from domain.observation import Observation


# Driven port: implemented by reflector adapters and called by the runtime.
class Reflector(Protocol):
    async def reflect(self, goal: Goal, observations: list[Observation]) -> dict: ...
