import asyncio

from adapters.reflectors.math_result import MathResultReflector
from domain.goal import Goal
from domain.observation import Observation


def test_math_result_reflector_formats_scalar_results() -> None:
    reflector = MathResultReflector()

    reflection = asyncio.run(
        reflector.reflect(
            Goal(description="solve math", success_criteria="return the result"),
            [Observation(event="tool_result", data={"ok": True, "value": 8})],
        )
    )

    assert reflection == {
        "status": "success",
        "value": 8,
        "retryable": False,
        "final_message": "8",
    }


def test_math_result_reflector_formats_vector_results() -> None:
    reflector = MathResultReflector()

    reflection = asyncio.run(
        reflector.reflect(
            Goal(description="solve math", success_criteria="return the result"),
            [Observation(event="tool_result", data={"ok": True, "value": [4.0, 6.0]})],
        )
    )

    assert reflection == {
        "status": "success",
        "value": [4.0, 6.0],
        "retryable": False,
        "final_message": "[4, 6]",
    }


def test_math_result_reflector_formats_binding_results() -> None:
    reflector = MathResultReflector()

    reflection = asyncio.run(
        reflector.reflect(
            Goal(description="solve math", success_criteria="return the result"),
            [Observation(event="tool_result", data={"ok": True, "value": {"a": 2.5, "b": -0.5}})],
        )
    )

    assert reflection == {
        "status": "success",
        "value": {"a": 2.5, "b": -0.5},
        "retryable": False,
        "final_message": "a = 2.5, b = -0.5",
    }


def test_math_result_reflector_returns_tool_errors() -> None:
    reflector = MathResultReflector()

    reflection = asyncio.run(
        reflector.reflect(
            Goal(description="solve math", success_criteria="return the result"),
            [
                Observation(
                    event="tool_result",
                    data={
                        "ok": False,
                        "category": "validation_error",
                        "code": "bad_input",
                        "error": "Vector dimensions must match.",
                    },
                )
            ],
        )
    )

    assert reflection["status"] == "error"
    assert reflection["final_message"] == "Vector dimensions must match."
    assert reflection["reason"] == "tool_failed"
