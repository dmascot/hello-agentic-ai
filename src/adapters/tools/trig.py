import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from domain.tool import ToolContract, ToolResult
from domain.tool_names import TRIG_TOOL_NAME


class TrigToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    function: Literal["sin", "cos", "tan"]
    value: float
    mode: Literal["degrees", "radians"]


class TrigToolOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    function: Literal["sin", "cos", "tan"]
    input_value: float
    mode: Literal["degrees", "radians"]
    value: float
    value_kind: Literal["scalar"] = "scalar"


class TrigTool:
    name = TRIG_TOOL_NAME
    description = "Evaluate a trigonometric function with an explicit angle mode."
    contract = ToolContract(
        required=("function", "value", "mode"),
        properties={"function": "str", "value": "float", "mode": "str"},
    )

    async def run(self, args: dict[str, Any]) -> ToolResult:
        try:
            payload = TrigToolInput.model_validate(args)
        except ValidationError as exc:
            return self._validation_error("Invalid trig tool input.", errors=exc.errors())

        angle = payload.value
        if payload.mode == "degrees":
            angle = math.radians(angle)

        operations = {
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
        }
        value = operations[payload.function](angle)
        output = TrigToolOutput(
            function=payload.function,
            input_value=payload.value,
            mode=payload.mode,
            value=value,
        )
        return ToolResult(ok=True, data=output.model_dump())

    def _validation_error(self, message: str, **details: object) -> ToolResult:
        return ToolResult(
            ok=False,
            data={
                "category": "validation_error",
                "code": "bad_input",
                "details": details,
            },
            error=message,
        )
