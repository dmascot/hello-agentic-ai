from application.runtime import AgentRuntime


class PlannerStub:
    async def create_plan(
        self, goal, user_message, history
    ):  # pragma: no cover - construction only
        raise NotImplementedError


class ReflectorStub:
    async def reflect(self, goal, observations):  # pragma: no cover - construction only
        raise NotImplementedError


class ToolExecutorStub:
    async def run(self, tool_name, tool_input):  # pragma: no cover - construction only
        raise NotImplementedError


def test_runtime_can_be_constructed_with_port_compatible_dependencies() -> None:
    runtime = AgentRuntime(
        planner=PlannerStub(),
        reflector=ReflectorStub(),
        tools=ToolExecutorStub(),
    )

    assert isinstance(runtime, AgentRuntime)
