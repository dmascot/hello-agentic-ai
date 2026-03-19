from dataclasses import FrozenInstanceError

import pytest

from domain.plan import Plan, PlanStep, ToolCall


def test_tool_call_is_frozen() -> None:
    tool_call = ToolCall(tool_name="math.arithmetic", tool_input={"expression": "2 + 2"})

    with pytest.raises(FrozenInstanceError):
        tool_call.tool_name = "other"  # type: ignore


def test_plan_step_is_frozen() -> None:
    plan_step = PlanStep(kind="finish", final_message="done")

    with pytest.raises(FrozenInstanceError):
        plan_step.final_message = "updated"  # type: ignore


def test_plan_is_frozen() -> None:
    plan = Plan(steps=[])

    with pytest.raises(FrozenInstanceError):
        plan.steps = []  # type: ignore


def test_plan_step_supports_tool_and_finish_shapes() -> None:
    tool_step = PlanStep(
        kind="tool",
        rationale="calculate",
        tool_call=ToolCall(tool_name="math.arithmetic", tool_input={"expression": "2 + 2"}),
    )
    finish_step = PlanStep(kind="finish", rationale="done", final_message="4")

    assert tool_step.tool_call is not None
    assert tool_step.final_message is None
    assert finish_step.tool_call is None
    assert finish_step.final_message == "4"


def test_plan_step_supports_thought_shape() -> None:
    thought_step = PlanStep(kind="thought", rationale="Consider arithmetic first.")

    assert thought_step.kind == "thought"
    assert thought_step.tool_call is None
    assert thought_step.final_message is None
