import asyncio

from application.runtime import AgentRuntime
from domain.goal import Goal
from domain.tool import ToolResult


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


class PlannerFake:
    async def create_plan(self, goal, user_message, history):
        del goal
        del user_message
        del history
        from domain.plan import Plan, PlanStep, ToolCall

        return Plan(
            steps=[
                PlanStep(
                    kind="tool",
                    tool_call=ToolCall(
                        tool_name="math.arithmetic",
                        tool_input={"expression": "2 + 2"},
                    ),
                ),
                PlanStep(kind="finish"),
            ]
        )


class ReflectorFake:
    async def reflect(self, goal, observations):
        del goal
        return {
            "status": "success",
            "final_message": str(observations[-1].data["value"]),
        }


class ToolExecutorFake:
    async def run(self, tool_name, tool_input):
        del tool_name
        del tool_input
        return ToolResult(ok=True, data={"value": 4})


def test_runtime_executes_plan_and_returns_reflection_message() -> None:
    runtime = AgentRuntime(
        planner=PlannerFake(),
        reflector=ReflectorFake(),
        tools=ToolExecutorFake(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve arithmetic",
                success_criteria="return the numeric result",
            ),
            user_message="2 + 2",
        )
    )

    assert result.final_message == "4"
    assert result.reflection["status"] == "success"
    assert result.observations[0].data["tool_name"] == "math.arithmetic"


def test_runtime_requires_tool_steps_to_include_tool_call() -> None:
    class InvalidPlanner:
        async def create_plan(self, goal, user_message, history):
            del goal
            del user_message
            del history
            from domain.plan import Plan, PlanStep

            return Plan(steps=[PlanStep(kind="tool")])

    runtime = AgentRuntime(
        planner=InvalidPlanner(),
        reflector=ReflectorFake(),
        tools=ToolExecutorFake(),
    )

    try:
        asyncio.run(
            runtime.run(
                goal=Goal(description="solve arithmetic", success_criteria="return the result"),
                user_message="2 + 2",
            )
        )
    except ValueError as exc:
        assert str(exc) == "Tool steps must include a tool call."
    else:  # pragma: no cover - defensive assertion
        raise AssertionError("Expected ValueError for invalid tool step.")
