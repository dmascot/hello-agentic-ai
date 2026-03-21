import asyncio

from adapters.planners.math import MathPlanner
from domain.agent_state import AgentState
from domain.goal import Goal
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EQUATION_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
    VECTOR_TOOL_NAME,
)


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


def test_math_planner_defaults_numeric_trig_requests_to_degrees() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "sin(90)",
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


def test_math_planner_treats_pi_trig_requests_as_radians() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "sin(pi/2)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == TRIG_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "function": "sin",
        "value": 1.5707963267948966,
        "mode": "radians",
    }


def test_math_planner_routes_extended_trig_requests() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "sec(pi/3)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == TRIG_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "function": "sec",
        "value": 1.0471975511965976,
        "mode": "radians",
    }


def test_math_planner_accepts_implicit_pi_multiplication() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "cos(2pi)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == TRIG_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "function": "cos",
        "value": 6.283185307179586,
        "mode": "radians",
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
        "vectors": [[1.0, 2.0], [3.0, 4.0]],
    }


def test_math_planner_routes_equation_requests() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "solve x + 2 = 5",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EQUATION_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {"query": "solve x + 2 = 5"}


def test_math_planner_routes_vector_normalize_requests() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "normalize vector [7, 9, 19]",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == VECTOR_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "normalize",
        "vectors": [[7.0, 9.0, 19.0]],
    }


def test_math_planner_treats_norm_as_magnitude_alias() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "vector norm [3, 4]",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == VECTOR_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "magnitude",
        "vectors": [[3.0, 4.0]],
    }


def test_math_planner_builds_multi_step_vector_composition() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "normalize vector [7, 9, 19] then scale it by 2",
            [],
        )
    )

    assert [step.kind for step in plan.steps] == ["tool", "tool", "finish"]
    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "normalize",
        "vectors": [[7.0, 9.0, 19.0]],
    }
    assert plan.steps[1].tool_call is not None
    assert plan.steps[1].tool_call.tool_input == {
        "operation": "scalar_mul",
        "vectors": [{"$ref": "step0.value"}],
        "scalar": 2.0,
    }


def test_math_planner_routes_composed_math_expressions_to_arithmetic_tool() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "sin(90 degrees) + cos(90 degrees)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EXPRESSION_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "expression": "sin(90 degrees) + cos(90 degrees)",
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


def test_math_planner_uses_session_preference_for_numeric_trig_follow_up() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "sin(90)",
            [],
            AgentState(preferences={"angle_mode": "radians"}),
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == TRIG_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "function": "sin",
        "value": 90.0,
        "mode": "radians",
    }


def test_math_planner_reuses_previous_trig_request_with_new_mode() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "now do it in degrees",
            [],
            AgentState(recent_questions=["sin(pi/2)"]),
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == TRIG_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "function": "sin",
        "value": 90.0,
        "mode": "degrees",
    }


def test_math_planner_uses_previous_vector_result_for_follow_up_norm() -> None:
    planner = MathPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve math", success_criteria="return the result"),
            "show me the norm too",
            [],
            AgentState(last_value=[7.0, 9.0]),
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == VECTOR_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "magnitude",
        "vectors": [[7.0, 9.0]],
    }
