from application.ports.planner import Planner
from application.ports.reflector import Reflector
from application.ports.runtime import AgentResult
from application.ports.tool_executor import ToolExecutor
from domain.goal import Goal


class AgentRuntime:
    """Phase 0 placeholder runtime; execution logic lands in Phase 1."""

    def __init__(self, *, planner: Planner, reflector: Reflector, tools: ToolExecutor) -> None:
        self._planner = planner
        self._reflector = reflector
        self._tools = tools

    async def run(self, *, goal: Goal, user_message: str) -> AgentResult:
        raise NotImplementedError("AgentRuntime.run is introduced in Phase 1.")
