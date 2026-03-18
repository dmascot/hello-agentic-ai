import asyncio

from adapters.reflectors.math_result import MathResultReflector
from application.policies.retry import RetryPolicy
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
    assert result.observations[1].data["tool_name"] == "math.arithmetic"
    assert result.observations[0].event == "attempt_started"
    assert result.observations[1].event == "tool_result"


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
        reflector=MathResultReflector(),
        tools=ToolExecutorFake(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="2 + 2",
        )
    )

    assert result.reflection["code"] == "planner_invalid_plan"
    assert result.reflection["reason"] == "planner_invalid_plan"


def test_runtime_retries_when_reflection_marks_failure_retryable() -> None:
    class RetryPlanner:
        calls = 0

        async def create_plan(self, goal, user_message, history):
            del goal
            del user_message
            self.calls += 1
            from domain.plan import Plan, PlanStep, ToolCall

            assert history
            return Plan(
                steps=[
                    PlanStep(
                        kind="tool",
                        tool_call=ToolCall(
                            tool_name="math.expression",
                            tool_input={"expression": "retry me"},
                        ),
                    ),
                    PlanStep(kind="finish"),
                ]
            )

    class RetryToolExecutor:
        def __init__(self) -> None:
            self.calls = 0

        async def run(self, tool_name, tool_input):
            del tool_name
            del tool_input
            self.calls += 1
            if self.calls == 1:
                return ToolResult(
                    ok=False,
                    data={"code": "temporary_invalid_result", "retryable": True},
                    error="Temporary invalid result.",
                )
            return ToolResult(ok=True, data={"value": 4})

    runtime = AgentRuntime(
        planner=RetryPlanner(),
        reflector=MathResultReflector(),
        tools=RetryToolExecutor(),
        retry_policy=RetryPolicy(max_retries=1),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="2 + 2",
        )
    )

    assert result.final_message == "4"
    assert result.reflection["status"] == "success"
    assert [ob.event for ob in result.observations].count("retry_requested") == 1


def test_runtime_stops_when_retry_budget_is_exhausted() -> None:
    class RetryPlanner:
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
                            tool_name="math.expression",
                            tool_input={"expression": "still bad"},
                        ),
                    ),
                    PlanStep(kind="finish"),
                ]
            )

    class AlwaysRetryableFailureToolExecutor:
        async def run(self, tool_name, tool_input):
            del tool_name
            del tool_input
            return ToolResult(
                ok=False,
                data={"code": "temporary_invalid_result", "retryable": True},
                error="Temporary invalid result.",
            )

    runtime = AgentRuntime(
        planner=RetryPlanner(),
        reflector=MathResultReflector(),
        tools=AlwaysRetryableFailureToolExecutor(),
        retry_policy=RetryPolicy(max_retries=1),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="2 + 2",
        )
    )

    assert result.reflection["status"] == "error"
    assert result.reflection["reason"] == "invalid_result"
    assert [ob.event for ob in result.observations].count("tool_result") == 2
