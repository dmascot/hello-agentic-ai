from domain.goal import Goal
from domain.observation import Observation


class ArithmeticResultReflector:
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
                "final_message": latest.data.get("error", "I could not solve that expression."),
            }

        value = latest.data.get("value")
        if not isinstance(value, int | float) or isinstance(value, bool):
            return {
                "status": "error",
                "category": "internal_error",
                "code": "invalid_tool_result",
                "final_message": "The arithmetic tool returned an invalid result.",
            }

        return {
            "status": "success",
            "value": value,
            "final_message": self._format_value(value),
        }

    def _format_value(self, value: int | float) -> str:
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return format(value, "g")
