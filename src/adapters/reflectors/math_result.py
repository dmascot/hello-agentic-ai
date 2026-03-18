from domain.goal import Goal
from domain.observation import Observation


class MathResultReflector:
    async def reflect(self, goal: Goal, observations: list[Observation]) -> dict:
        del goal

        if not observations:
            return {
                "status": "error",
                "category": "internal_error",
                "code": "missing_observation",
                "final_message": "I could not produce a result.",
            }

        latest = observations[-1]
        if latest.event != "tool_result":
            return {
                "status": "error",
                "category": "internal_error",
                "code": "unexpected_observation",
                "final_message": "I could not interpret the tool output.",
            }

        if not latest.data.get("ok"):
            return {
                "status": "error",
                "category": latest.data.get("category", "validation_error"),
                "code": latest.data.get("code", "tool_error"),
                "final_message": latest.data.get("error", "I could not solve that request."),
            }

        value = latest.data.get("value")
        if self._is_scalar(value):
            return {
                "status": "success",
                "value": value,
                "final_message": self._format_scalar(value),
            }

        if self._is_vector(value):
            return {
                "status": "success",
                "value": value,
                "final_message": self._format_vector(value),
            }

        return {
            "status": "error",
            "category": "internal_error",
            "code": "invalid_tool_result",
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
