from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from domain.tool import ToolContract, ToolResult
from domain.tool_names import TRIG_TOOL_NAME

from .trig_support import TrigFunction, evaluate_trig


class TrigToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    function: TrigFunction
    value: float
    mode: Literal["degrees", "radians"]


class TrigToolOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    function: TrigFunction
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

        try:
            value = evaluate_trig(
                function=payload.function,
                value=payload.value,
                mode=payload.mode,
            )
        except ValueError as exc:
            return self._validation_error(str(exc), function=payload.function, value=payload.value)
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
