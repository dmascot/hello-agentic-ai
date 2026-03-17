from domain.goal import Goal
from domain.observation import Observation
from domain.plan import Plan, PlanStep, ToolCall


class ArithmeticPlanner:
    async def create_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
    ) -> Plan:
        del goal
        del history
        return Plan(
            steps=[
                PlanStep(
                    kind="tool",
                    rationale="Evaluate the arithmetic expression with the deterministic tool.",
                    tool_call=ToolCall(
                        tool_name="math.arithmetic",
                        tool_input={"expression": user_message},
                    ),
                ),
                PlanStep(
                    kind="finish",
                    rationale="Return the validated arithmetic result to the user.",
                ),
            ]
        )
