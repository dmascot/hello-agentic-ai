import asyncio

from adapters.planners.math import MathPlanner
from domain.goal import Goal
from domain.tool_names import ARITHMETIC_TOOL_NAME, TRIG_TOOL_NAME, VECTOR_TOOL_NAME


def test_math_planner_routes_arithmetic_requests() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "2 + 2",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == ARITHMETIC_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {"expression": "2 + 2"}


def test_math_planner_routes_trig_requests() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "sin(90 degrees)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == TRIG_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "function": "sin",
        "value": 90.0,
        "mode": "degrees",
    }


def test_math_planner_routes_vector_requests() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "vector dot [1, 2] [3, 4]",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == VECTOR_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "dot",
        "vector_a": [1.0, 2.0],
        "vector_b": [3.0, 4.0],
    }


def test_math_planner_rejects_unsupported_requests_predictably() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "tell me a joke",
            [],
        )
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].kind == "finish"
    assert plan.steps[0].final_message is not None
    assert "Unsupported request." in plan.steps[0].final_message
