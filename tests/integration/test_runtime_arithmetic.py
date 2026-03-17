import asyncio

from adapters.planners.arithmetic import ArithmeticPlanner
from adapters.reflectors.arithmetic_result import ArithmeticResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.registry import ToolRegistry
from application.runtime import AgentRuntime
from domain.goal import Goal


def test_runtime_solves_arithmetic_end_to_end() -> None:
    runtime = AgentRuntime(
        planner=ArithmeticPlanner(),
        reflector=ArithmeticResultReflector(),
        tools=LocalToolExecutor(ToolRegistry([ArithmeticTool()])),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve arithmetic",
                success_criteria="return the numeric result",
            ),
            user_message="2 + 2 * 3",
        )
    )

    assert result.final_message == "8"
    assert result.reflection["status"] == "success"
    assert result.observations[0].data["value"] == 8


def test_runtime_returns_validation_error_for_bad_expression() -> None:
    runtime = AgentRuntime(
        planner=ArithmeticPlanner(),
        reflector=ArithmeticResultReflector(),
        tools=LocalToolExecutor(ToolRegistry([ArithmeticTool()])),
    )

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve arithmetic",
                success_criteria="return the numeric result",
            ),
            user_message="import os",
        )
    )

    assert result.reflection["status"] == "error"
    assert result.reflection["category"] == "validation_error"
    assert result.final_message == "Expression contains unsupported characters."
