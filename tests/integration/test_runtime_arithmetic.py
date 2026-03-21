import asyncio
import math

from adapters.planners.math import MathPlanner
from adapters.reflectors.math_result import MathResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.equation import EquationTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.expression import ExpressionTool
from adapters.tools.registry import ToolRegistry
from adapters.tools.trig import TrigTool
from adapters.tools.vector import VectorTool
from application.runtime import AgentRuntime
from domain.goal import Goal


def build_runtime() -> AgentRuntime:
    return AgentRuntime(
        planner=MathPlanner(),
        reflector=MathResultReflector(),
        tools=LocalToolExecutor(
            ToolRegistry(
                [
                    ArithmeticTool(),
                    EquationTool(),
                    ExpressionTool(),
                    TrigTool(),
                    VectorTool(),
                ]
            )
        ),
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
    assert result.observations[2].data["value"] == 8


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


def test_runtime_solves_equation_end_to_end() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="a + b = 2 and a - b = 3",
        )
    )

    assert result.reflection["status"] == "success"
    assert result.reflection["value"] == {"a": 2.5, "b": -0.5}
    assert result.final_message == "a = 2.5, b = -0.5"


def test_runtime_defaults_numeric_trig_input_to_degrees() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="sin(90)",
        )
    )

    assert result.reflection["status"] == "success"
    assert result.final_message == "1"


def test_runtime_treats_pi_trig_input_as_radians() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="sin(pi/6)",
        )
    )

    assert result.reflection["status"] == "success"
    assert result.final_message == "0.5"


def test_runtime_supports_extended_trig_functions() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="sec(60) + csc(pi/2) - cot(45)",
        )
    )

    assert result.reflection["status"] == "success"
    assert result.final_message == "2"


def test_runtime_returns_validation_error_for_undefined_trig_value() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the result",
            ),
            user_message="cot(0)",
        )
    )

    assert result.reflection["status"] == "error"
    assert result.reflection["category"] == "validation_error"
    assert result.final_message == "cot is undefined for this input."


def test_runtime_solves_composed_deterministic_expression_end_to_end() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the numeric result",
            ),
            user_message="sin(90 degrees) + cos(90 degrees)",
        )
    )

    assert result.reflection["status"] == "success"
    assert result.final_message == "1"


def test_runtime_solves_vector_end_to_end() -> None:
    runtime = build_runtime()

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
    assert result.observations[2].data["value"] == [4.0, 6.0]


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


def test_runtime_executes_multi_step_vector_composition_end_to_end() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the result",
            ),
            user_message="normalize vector [7, 9, 19] then scale it by 2",
        )
    )

    assert result.reflection["status"] == "success"
    assert result.final_message == "[0.631811, 0.812329, 1.71492]"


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


def test_runtime_rejects_invalid_composed_trig_expression() -> None:
    runtime = build_runtime()

    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="solve math",
                success_criteria="return the result",
            ),
            user_message="sin() + 1",
        )
    )

    assert result.reflection["status"] == "error"
    assert result.reflection["category"] == "validation_error"
    assert result.final_message == "Trig value must not be empty."
