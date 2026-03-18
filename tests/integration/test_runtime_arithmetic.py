import asyncio
import math

from adapters.planners.math import MathPlanner
from adapters.reflectors.math_result import MathResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.registry import ToolRegistry
from adapters.tools.trig import TrigTool
from adapters.tools.vector import VectorTool
from application.runtime import AgentRuntime
from domain.goal import Goal


def build_runtime() -> AgentRuntime:
    return AgentRuntime(
        planner=MathPlanner(),
        reflector=MathResultReflector(),
        tools=LocalToolExecutor(ToolRegistry([ArithmeticTool(), TrigTool(), VectorTool()])),
    )


def test_runtime_solves_arithmetic_end_to_end() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="2 + 2 * 3",
        )
    )

    assert result.final_message == "8"
    assert result.reflection["status"] == "success"
    assert result.observations[0].data["value"] == 8


def test_runtime_solves_trig_end_to_end() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="sin(90 degrees)",
        )
    )

    assert result.reflection["status"] == "success"
    assert math.isclose(float(result.reflection["value"]), 1.0, rel_tol=0.0, abs_tol=1e-12)


def test_runtime_solves_vector_end_to_end() -> None:
    runtime = AgentRuntime(
        planner=MathPlanner(),
        reflector=MathResultReflector(),
        tools=LocalToolExecutor(ToolRegistry([ArithmeticTool(), TrigTool(), VectorTool()])),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the result",
            ),
            user_message="vector add [1, 2] [3, 4]",
        )
    )

    assert result.final_message == "[4, 6]"
    assert result.reflection["status"] == "success"
    assert result.observations[0].data["value"] == [4.0, 6.0]


def test_runtime_returns_validation_error_for_bad_vector_shape() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the result",
            ),
            user_message="vector add [1, 2] [3, 4, 5]",
        )
    )

    assert result.reflection["status"] == "error"
    assert result.reflection["category"] == "validation_error"
    assert result.final_message == "Vector dimensions must match."


def test_runtime_returns_stable_error_for_unsupported_request() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the result",
            ),
            user_message="tell me a joke",
        )
    )

    assert result.reflection["status"] == "error"
    assert result.reflection["code"] == "unsupported_request"
    assert "Unsupported request." in result.final_message
