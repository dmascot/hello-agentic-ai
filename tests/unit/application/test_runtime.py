import asyncio

from adapters.llm.router import StaticLLMRouter
from adapters.planners.llm import LLMPlanner
from adapters.planners.math import MathPlanner
from adapters.reflectors.math_result import MathResultReflector
from application.policies.retry import RetryPolicy
from application.runtime import AgentRuntime
from domain.agent_state import AgentState, ToolSnapshot
from domain.goal import Goal
from domain.tool import ToolResult
from domain.tool_names import ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, TRIG_TOOL_NAME


class PlannerStub:
    async def create_plan(
        self, goal, user_message, history, state=None
    ):  # pragma: no cover - construction only
        del state
        raise NotImplementedError


class ReflectorStub:
    async def reflect(self, goal, observations, state=None):  # pragma: no cover - construction only
        del state
        raise NotImplementedError


class ToolExecutorStub:
    async def run(self, tool_name, tool_input):  # pragma: no cover - construction only
        raise NotImplementedError


class TelemetryFake:
    def __init__(self) -> None:
        self.run_id: str | None = None
        self.events: list[tuple[str, dict[str, object]]] = []

    def bind_run(self, *, run_id: str) -> None:
        self.run_id = run_id

    def event(self, name: str, **fields: object) -> None:
        self.events.append((name, fields))


def test_runtime_can_be_constructed_with_port_compatible_dependencies() -> None:
    runtime = AgentRuntime(
        planner=PlannerStub(),
        reflector=ReflectorStub(),
        tools=ToolExecutorStub(),
    )

    assert isinstance(runtime, AgentRuntime)


class PlannerFake:
    async def create_plan(self, goal, user_message, history, state=None):
        del goal
        del user_message
        del history
        del state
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
    async def reflect(self, goal, observations, state=None):
        del goal
        del state
        return {
            "status": "success",
            "final_message": str(observations[-1].data["value"]),
        }


class ToolExecutorFake:
    async def run(self, tool_name, tool_input):
        del tool_name
        del tool_input
        return ToolResult(ok=True, data={"value": 4})


class LLMClientStub:
    def __init__(self, response: str) -> None:
        self._response = response

    async def complete_json(self, *, system_prompt: str, user_prompt: str) -> str:
        del system_prompt
        del user_prompt
        return self._response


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


def test_runtime_emits_basic_telemetry_events() -> None:
    telemetry = TelemetryFake()
    runtime = AgentRuntime(
        planner=PlannerFake(),
        reflector=ReflectorFake(),
        tools=ToolExecutorFake(),
        telemetry=telemetry,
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
    assert telemetry.run_id is not None
    event_names = [name for name, _fields in telemetry.events]
    assert "run_started" in event_names
    assert "tool_result" in event_names
    assert "run_finished" in event_names


def test_runtime_executes_llm_plan_with_normalized_symbolic_trig_input() -> None:
    class ExpectNormalizedTrigToolExecutor:
        async def run(self, tool_name, tool_input):
            assert tool_name == TRIG_TOOL_NAME
            assert tool_input == {
                "function": "cos",
                "value": 6.283185307179586,
                "mode": "radians",
            }
            return ToolResult(ok=True, data={"value": 1.0, "value_kind": "scalar"})

    runtime = AgentRuntime(
        planner=LLMPlanner(
            router=StaticLLMRouter(
                default_client=LLMClientStub(
                    """
                    {
                      "steps": [
                        {
                          "kind": "tool",
                          "tool_name": "math.trig",
                          "tool_input": {"function": "cos", "value": "2pi", "mode": "radians"}
                        }
                      ]
                    }
                    """
                )
            ),
            fallback_planner=MathPlanner(),
            allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, TRIG_TOOL_NAME),
            max_steps=4,
        ),
        reflector=MathResultReflector(),
        tools=ExpectNormalizedTrigToolExecutor(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve trig", success_criteria="return the result"),
            user_message="cos(2pi)",
        )
    )

    assert result.final_message == "1"


def test_runtime_resolves_intermediate_references_across_tool_steps() -> None:
    class MultiStepPlanner:
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            del state
            from domain.plan import Plan, PlanStep, ToolCall

            return Plan(
                steps=[
                    PlanStep(
                        kind="tool",
                        tool_call=ToolCall(
                            tool_name="math.vector",
                            tool_input={"operation": "normalize", "vectors": [[3, 4]]},
                        ),
                    ),
                    PlanStep(
                        kind="tool",
                        tool_call=ToolCall(
                            tool_name="math.vector",
                            tool_input={
                                "operation": "scalar_mul",
                                "vectors": [{"$ref": "step0.value"}],
                                "scalar": 2,
                            },
                        ),
                    ),
                    PlanStep(kind="finish"),
                ]
            )

    class MultiStepToolExecutor:
        async def run(self, tool_name, tool_input):
            assert tool_name == "math.vector"
            if tool_input["operation"] == "normalize":
                return ToolResult(ok=True, data={"value": [0.6, 0.8], "value_kind": "vector"})
            assert tool_input == {
                "operation": "scalar_mul",
                "vectors": [[0.6, 0.8]],
                "scalar": 2,
            }
            return ToolResult(ok=True, data={"value": [1.2, 1.6], "value_kind": "vector"})

    runtime = AgentRuntime(
        planner=MultiStepPlanner(),
        reflector=MathResultReflector(),
        tools=MultiStepToolExecutor(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve vector", success_criteria="return the result"),
            user_message="normalize then scale",
        )
    )

    assert result.final_message == "[1.2, 1.6]"


def test_runtime_rejects_invalid_intermediate_reference() -> None:
    class BadReferencePlanner:
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            del state
            from domain.plan import Plan, PlanStep, ToolCall

            return Plan(
                steps=[
                    PlanStep(
                        kind="tool",
                        tool_call=ToolCall(
                            tool_name="math.vector",
                            tool_input={
                                "operation": "scalar_mul",
                                "vectors": [{"$ref": "step1.value"}],
                                "scalar": 2,
                            },
                        ),
                    ),
                    PlanStep(kind="finish"),
                ]
            )

    runtime = AgentRuntime(
        planner=BadReferencePlanner(),
        reflector=MathResultReflector(),
        tools=ToolExecutorFake(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve vector", success_criteria="return the result"),
            user_message="bad reference",
        )
    )

    assert result.reflection["code"] == "invalid_intermediate_reference"


def test_runtime_prefers_reflection_message_over_finish_placeholder_on_success() -> None:
    class PlannerWithPlaceholderFinish:
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            del state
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
                    PlanStep(kind="finish", final_message="done"),
                ]
            )

    runtime = AgentRuntime(
        planner=PlannerWithPlaceholderFinish(),
        reflector=ReflectorFake(),
        tools=ToolExecutorFake(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="2 + 2",
        )
    )

    assert result.final_message == "4"


def test_runtime_prefers_reflection_error_over_finish_placeholder_on_failure() -> None:
    class PlannerWithPlaceholderFinish:
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            del state
            from domain.plan import Plan, PlanStep, ToolCall

            return Plan(
                steps=[
                    PlanStep(
                        kind="tool",
                        tool_call=ToolCall(
                            tool_name="math.trig",
                            tool_input={"expression": "cos(2) + sin(pi/2)"},
                        ),
                    ),
                    PlanStep(kind="finish", final_message="done"),
                ]
            )

    class ErrorReflector:
        async def reflect(self, goal, observations, state=None):
            del goal
            del observations
            del state
            return {
                "status": "error",
                "final_message": "Invalid trig tool input.",
                "reason": "tool_failed",
                "retryable": False,
            }

    class FailingToolExecutor:
        async def run(self, tool_name, tool_input):
            del tool_name
            del tool_input
            return ToolResult(
                ok=False,
                data={"category": "validation_error", "code": "bad_input"},
                error="Invalid trig tool input.",
            )

    runtime = AgentRuntime(
        planner=PlannerWithPlaceholderFinish(),
        reflector=ErrorReflector(),
        tools=FailingToolExecutor(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="cos(2) + sin(pi/2)",
        )
    )

    assert result.final_message == "Invalid trig tool input."


def test_runtime_requires_tool_steps_to_include_tool_call() -> None:
    class InvalidPlanner:
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            del state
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

        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del state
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
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            del state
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


def test_runtime_returns_updated_bounded_agent_state() -> None:
    runtime = AgentRuntime(
        planner=PlannerFake(),
        reflector=ReflectorFake(),
        tools=ToolExecutorFake(),
        state_capacity=2,
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="2 + 2",
            state=AgentState(
                recent_questions=["1 + 1", "1 + 2"],
                recent_tool_results=[
                    ToolSnapshot(
                        tool_name="math.arithmetic",
                        tool_input={"expression": "1 + 1"},
                        value=2,
                    ),
                    ToolSnapshot(
                        tool_name="math.arithmetic",
                        tool_input={"expression": "1 + 2"},
                        value=3,
                    ),
                ],
            ),
        )
    )

    assert result.state.recent_questions == ["1 + 2", "2 + 2"]
    assert len(result.state.recent_tool_results) == 2
    assert result.state.last_answer == "4"
    assert result.state.last_tool_name == "math.arithmetic"


def test_runtime_passes_state_to_planner_and_reflector() -> None:
    seen_state = {}

    class StateAwarePlanner:
        async def create_plan(self, goal, user_message, history, state=None):
            del goal
            del user_message
            del history
            seen_state["planner"] = state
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

    class StateAwareReflector:
        async def reflect(self, goal, observations, state=None):
            del goal
            del observations
            seen_state["reflector"] = state
            return {"status": "success", "final_message": "4"}

    initial_state = AgentState(preferences={"angle_mode": "radians"})
    runtime = AgentRuntime(
        planner=StateAwarePlanner(),
        reflector=StateAwareReflector(),
        tools=ToolExecutorFake(),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(description="solve arithmetic", success_criteria="return the result"),
            user_message="2 + 2",
            state=initial_state,
        )
    )

    assert seen_state["planner"] is not None
    assert seen_state["planner"].preferences["angle_mode"] == "radians"
    assert seen_state["reflector"] is not None
    assert result.state.last_answer == "4"


def test_runtime_loads_and_persists_long_term_memory_across_runs(tmp_path) -> None:
    from adapters.memory.sqlite import SQLiteMemoryStore

    class TrigToolExecutor:
        async def run(self, tool_name, tool_input):
            assert tool_name == TRIG_TOOL_NAME
            return ToolResult(ok=True, data={"value": tool_input["value"]})

    store = SQLiteMemoryStore(database_path=str(tmp_path / "memory.sqlite3"))
    runtime = AgentRuntime(
        planner=MathPlanner(),
        reflector=MathResultReflector(),
        tools=TrigToolExecutor(),
        memory_store=store,
        memory_retrieval_limit=3,
    )

    first = asyncio.run(
        runtime.run(
            goal=Goal(description="solve trig", success_criteria="return the result"),
            user_message="sin(90 radians)",
            memory_namespace="alice",
        )
    )
    second = asyncio.run(
        runtime.run(
            goal=Goal(description="solve trig", success_criteria="return the result"),
            user_message="sin(90)",
            memory_namespace="alice",
        )
    )

    assert first.final_message == "90"
    assert second.state.preferences["angle_mode"] == "radians"
    assert second.state.memory_hits
