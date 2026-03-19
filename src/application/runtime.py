import re

from application.policies.retry import RetryPolicy
from application.ports.planner import Planner
from application.ports.reflector import Reflector
from application.ports.runtime import AgentResult
from application.ports.tool_executor import ToolExecutor
from domain.goal import Goal
from domain.observation import Observation


class AgentRuntime:
    def __init__(
        self,
        *,
        planner: Planner,
        reflector: Reflector,
        tools: ToolExecutor,
        retry_policy: RetryPolicy | None = None,
    ) -> None:
        self._planner = planner
        self._reflector = reflector
        self._tools = tools
        self._retry_policy = retry_policy or RetryPolicy()

    async def run(self, *, goal: Goal, user_message: str) -> AgentResult:
        observations: list[Observation] = []
        attempt = 1

        while True:
            observations.append(Observation(event="attempt_started", data={"attempt": attempt}))
            attempt_observations: list[Observation] = []
            tool_results_in_attempt: list[Observation] = []
            plan = await self._planner.create_plan(goal, user_message, observations)
            planning_metadata = getattr(self._planner, "planning_metadata", None)
            if callable(planning_metadata):
                metadata = dict(planning_metadata())
                metadata["attempt"] = attempt
                planner_observation = Observation(event="planner_decision", data=metadata)
                observations.append(planner_observation)
                attempt_observations.append(planner_observation)
            finish_message: str | None = None

            for step in plan.steps:
                if step.kind == "thought":
                    thought_observation = Observation(
                        event="thought",
                        data={"attempt": attempt, "rationale": step.rationale},
                    )
                    observations.append(thought_observation)
                    attempt_observations.append(thought_observation)
                    continue

                if step.kind == "tool":
                    if step.tool_call is None:
                        planner_observation = Observation(
                            event="planner_error",
                            data={
                                "attempt": attempt,
                                "category": "planner_error",
                                "code": "planner_invalid_plan",
                                "error": "Tool steps must include a tool call.",
                            },
                        )
                        observations.append(planner_observation)
                        attempt_observations.append(planner_observation)
                        break
                    try:
                        resolved_tool_input = self._resolve_tool_input(
                            step.tool_call.tool_input,
                            tool_results_in_attempt,
                        )
                    except ValueError as exc:
                        planner_observation = Observation(
                            event="planner_error",
                            data={
                                "attempt": attempt,
                                "category": "planner_error",
                                "code": "invalid_intermediate_reference",
                                "error": str(exc),
                            },
                        )
                        observations.append(planner_observation)
                        attempt_observations.append(planner_observation)
                        break

                    result = await self._tools.run(
                        step.tool_call.tool_name,
                        resolved_tool_input,
                    )
                    tool_observation = Observation(
                        event="tool_result",
                        data={
                            "attempt": attempt,
                            "tool_name": step.tool_call.tool_name,
                            "tool_input": resolved_tool_input,
                            "planned_tool_input": step.tool_call.tool_input,
                            "ok": result.ok,
                            "value": result.data.get("value"),
                            "error": result.error,
                            "category": result.data.get("category"),
                            "code": result.data.get("code"),
                            "details": result.data.get("details", {}),
                            "retryable": result.data.get("retryable", False),
                        },
                    )
                    observations.append(tool_observation)
                    attempt_observations.append(tool_observation)
                    tool_results_in_attempt.append(tool_observation)
                    if not result.ok:
                        break
                    continue

                if step.kind == "finish":
                    finish_message = step.final_message
                    break

            has_executable_observation = any(
                observation.event in {"tool_result", "planner_error"}
                for observation in attempt_observations
            )
            if not has_executable_observation and finish_message is not None:
                reflection = {
                    "status": "error",
                    "category": "validation_error",
                    "code": step.rationale or "unsupported_request",
                    "reason": "unsupported_request",
                    "retryable": False,
                    "final_message": finish_message,
                }
                return AgentResult(
                    final_message=finish_message,
                    observations=observations,
                    reflection=reflection,
                )

            reflection = await self._reflector.reflect(goal, attempt_observations or observations)
            final_message = str(reflection["final_message"])
            if reflection.get("status") == "success":
                return AgentResult(
                    final_message=final_message,
                    observations=observations,
                    reflection=reflection,
                )

            if not self._retry_policy.allows_retry(
                reason=reflection.get("reason"),
                attempt=attempt,
            ):
                return AgentResult(
                    final_message=final_message,
                    observations=observations,
                    reflection=reflection,
                )

            observations.append(
                Observation(
                    event="retry_requested",
                    data={
                        "attempt": attempt,
                        "reason": reflection.get("reason"),
                        "code": reflection.get("code"),
                    },
                )
            )
            attempt += 1

    def _resolve_tool_input(
        self,
        tool_input: dict,
        tool_results_in_attempt: list[Observation],
    ) -> dict:
        resolved = self._resolve_value(tool_input, tool_results_in_attempt)
        if not isinstance(resolved, dict):
            raise ValueError("Resolved tool input must remain an object.")
        return resolved

    def _resolve_value(self, value: object, tool_results_in_attempt: list[Observation]) -> object:
        if isinstance(value, dict):
            if set(value) == {"$ref"} and isinstance(value["$ref"], str):
                return self._resolve_reference(value["$ref"], tool_results_in_attempt)
            return {
                key: self._resolve_value(item, tool_results_in_attempt)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [self._resolve_value(item, tool_results_in_attempt) for item in value]
        return value

    def _resolve_reference(
        self,
        reference: str,
        tool_results_in_attempt: list[Observation],
    ) -> object:
        match = re.fullmatch(r"step(?P<index>\d+)\.value", reference)
        if match is None:
            raise ValueError("Intermediate reference must look like `step0.value`.")
        index = int(match.group("index"))
        if index >= len(tool_results_in_attempt):
            raise ValueError(f"Intermediate reference `{reference}` is not available yet.")
        return tool_results_in_attempt[index].data.get("value")
