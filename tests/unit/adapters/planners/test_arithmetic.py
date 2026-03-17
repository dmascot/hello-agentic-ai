import asyncio

from adapters.planners.arithmetic import ArithmeticPlanner
from domain.goal import Goal


def test_arithmetic_planner_creates_tool_then_finish_plan() -> None:
    planner = ArithmeticPlanner()

    plan = asyncio.run(
        planner.create_plan(
            Goal(
                description="solve arithmetic",
                success_criteria="return the numeric result",
            ),
            "2 + 2",
            [],
        )
    )

    assert [step.kind for step in plan.steps] == ["tool", "finish"]
    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == "math.arithmetic"
    assert plan.steps[0].tool_call.tool_input == {"expression": "2 + 2"}
