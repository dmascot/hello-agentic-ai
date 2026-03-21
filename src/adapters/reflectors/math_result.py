from domain.agent_state import AgentState
from domain.goal import Goal
from domain.observation import Observation


class MathResultReflector:
    async def reflect(
        self,
        goal: Goal,
        observations: list[Observation],
        state: AgentState | None = None,
    ) -> dict:
        del goal
        del state

        if not observations:
            return {
                "status": "error",
                "category": "internal_error",
                "code": "missing_observation",
                "reason": "missing_observation",
                "retryable": True,
                "final_message": "I could not produce a result.",
            }

        latest = observations[-1]
        if latest.event == "planner_error":
            return {
                "status": "error",
                "category": latest.data.get("category", "planner_error"),
                "code": latest.data.get("code", "planner_invalid_plan"),
                "reason": "planner_invalid_plan",
                "retryable": True,
                "final_message": latest.data.get("error", "The planner produced an invalid plan."),
            }

        if latest.event != "tool_result":
            return {
                "status": "error",
                "category": "internal_error",
                "code": "unexpected_observation",
                "reason": "unexpected_observation",
                "retryable": True,
                "final_message": "I could not interpret the tool output.",
            }

        if not latest.data.get("ok"):
            return {
                "status": "error",
                "category": latest.data.get("category", "validation_error"),
                "code": latest.data.get("code", "tool_error"),
                "reason": "tool_failed" if not latest.data.get("retryable") else "invalid_result",
                "retryable": bool(latest.data.get("retryable", False)),
                "final_message": latest.data.get("error", "I could not solve that request."),
            }

        value = latest.data.get("value")
        if self._is_scalar(value):
            return {
                "status": "success",
                "value": value,
                "retryable": False,
                "final_message": self._format_scalar(value),
            }

        if self._is_vector(value):
            return {
                "status": "success",
                "value": value,
                "retryable": False,
                "final_message": self._format_vector(value),
            }

        if self._is_bindings(value):
            return {
                "status": "success",
                "value": value,
                "retryable": False,
                "final_message": self._format_bindings(value),
            }

        return {
            "status": "error",
            "category": "internal_error",
            "code": "invalid_tool_result",
            "reason": "invalid_result",
            "retryable": True,
            "final_message": "The math tool returned an invalid result.",
        }

    def _is_scalar(self, value: object) -> bool:
        return isinstance(value, int | float) and not isinstance(value, bool)

    def _is_vector(self, value: object) -> bool:
        return isinstance(value, list) and all(
            isinstance(item, int | float) and not isinstance(item, bool) for item in value
        )

    def _format_scalar(self, value: int | float) -> str:
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return format(value, "g")

    def _format_vector(self, value: list[float]) -> str:
        formatted_items = [self._format_scalar(item) for item in value]
        return "[" + ", ".join(formatted_items) + "]"

    def _is_bindings(self, value: object) -> bool:
        return isinstance(value, dict) and all(
            isinstance(key, str)
            and isinstance(item, int | float)
            and not isinstance(item, bool)
            for key, item in value.items()
        )

    def _format_bindings(self, value: dict[str, float]) -> str:
        parts = [
            f"{name} = {self._format_scalar(binding)}"
            for name, binding in sorted(value.items())
        ]
        return ", ".join(parts)
