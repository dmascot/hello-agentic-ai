from application.ports.planner import Planner
from application.ports.reflector import Reflector
from application.ports.runtime import AgentResult
from application.ports.tool_executor import ToolExecutor
from domain.goal import Goal
from domain.observation import Observation


class AgentRuntime:
    def __init__(self, *, planner: Planner, reflector: Reflector, tools: ToolExecutor) -> None:
        self._planner = planner
        self._reflector = reflector
        self._tools = tools

    async def run(self, *, goal: Goal, user_message: str) -> AgentResult:
        observations: list[Observation] = []
        plan = await self._planner.create_plan(goal, user_message, observations)

        for step in plan.steps:
            if step.kind == "tool":
                if step.tool_call is None:
                    raise ValueError("Tool steps must include a tool call.")

                result = await self._tools.run(
                    step.tool_call.tool_name,
                    step.tool_call.tool_input,
                )
                observations.append(
                    Observation(
                        event="tool_result",
                        data={
                            "tool_name": step.tool_call.tool_name,
                            "tool_input": step.tool_call.tool_input,
                            "ok": result.ok,
                            "value": result.data.get("value"),
                            "error": result.error,
                            "category": result.data.get("category"),
                            "code": result.data.get("code"),
                            "details": result.data.get("details", {}),
                        },
                    )
                )
                continue

            if step.kind == "finish":
                if not observations and step.final_message is not None:
                    return AgentResult(
                        final_message=step.final_message,
                        observations=observations,
                        reflection={
                            "status": "error",
                            "category": "validation_error",
                            "code": step.rationale or "unsupported_request",
                            "final_message": step.final_message,
                        },
                    )
                reflection = await self._reflector.reflect(goal, observations)
                final_message = step.final_message or str(reflection["final_message"])
                return AgentResult(
                    final_message=final_message,
                    observations=observations,
                    reflection=reflection,
                )

        reflection = await self._reflector.reflect(goal, observations)
        return AgentResult(
            final_message=str(reflection["final_message"]),
            observations=observations,
            reflection=reflection,
        )
