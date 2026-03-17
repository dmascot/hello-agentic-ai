import asyncio

from adapters.reflectors.arithmetic_result import ArithmeticResultReflector
from domain.goal import Goal
from domain.observation import Observation


def test_reflector_returns_success_for_numeric_tool_output() -> None:
    reflector = ArithmeticResultReflector()

    reflection = asyncio.run(
        reflector.reflect(
            Goal(description="solve arithmetic", success_criteria="return the result"),
            [Observation(event="tool_result", data={"ok": True, "value": 8})],
        )
    )

    assert reflection == {
        "status": "success",
        "value": 8,
        "final_message": "8",
    }


def test_reflector_returns_tool_error_message() -> None:
    reflector = ArithmeticResultReflector()

    reflection = asyncio.run(
        reflector.reflect(
            Goal(description="solve arithmetic", success_criteria="return the result"),
            [
                Observation(
                    event="tool_result",
                    data={
                        "ok": False,
                        "category": "validation_error",
                        "code": "bad_input",
                        "error": "Expression contains unsupported characters.",
                    },
                )
            ],
        )
    )

    assert reflection["status"] == "error"
    assert reflection["category"] == "validation_error"
    assert reflection["final_message"] == "Expression contains unsupported characters."
