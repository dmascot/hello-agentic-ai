import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from domain.tool import ToolContract, ToolResult
from domain.tool_names import VECTOR_TOOL_NAME


class VectorToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    operation: Literal["add", "dot", "norm", "scalar_mul"]
    vector_a: list[float] = Field(min_length=1)
    vector_b: list[float] | None = None
    scalar: float | None = None

    @model_validator(mode="after")
    def validate_shape(self) -> "VectorToolInput":
        if self.operation in {"add", "dot"}:
            if self.vector_b is None:
                raise ValueError("Vector operations add and dot require two vectors.")
            if len(self.vector_a) != len(self.vector_b):
                raise ValueError("Vector dimensions must match.")
            if self.scalar is not None:
                raise ValueError("Scalar is not allowed for add or dot.")

        if self.operation == "norm":
            if self.vector_b is not None or self.scalar is not None:
                raise ValueError("Vector norm requires exactly one vector.")

        if self.operation == "scalar_mul":
            if self.scalar is None:
                raise ValueError("Scalar multiplication requires a scalar.")
            if self.vector_b is not None:
                raise ValueError("Scalar multiplication accepts only one vector.")

        return self


class VectorToolOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    operation: Literal["add", "dot", "norm", "scalar_mul"]
    value: list[float] | float
    value_kind: Literal["vector", "scalar"]


class VectorTool:
    name = VECTOR_TOOL_NAME
    description = "Perform vector addition, dot product, norm, and scalar multiplication."
    contract = ToolContract(
        required=("operation", "vector_a"),
        properties={
            "operation": "str",
            "vector_a": "list",
            "vector_b": "list",
            "scalar": "float",
        },
        allow_extra=False,
    )

    async def run(self, args: dict[str, Any]) -> ToolResult:
        try:
            payload = VectorToolInput.model_validate(args)
        except ValidationError as exc:
            first_error = exc.errors()[0]
            message = str(first_error["msg"]).removeprefix("Value error, ")
            return self._validation_error(message, errors=exc.errors())

        if payload.operation == "add":
            assert payload.vector_b is not None
            value: list[float] | float = [
                left + right for left, right in zip(payload.vector_a, payload.vector_b, strict=True)
            ]
            kind: Literal["vector", "scalar"] = "vector"
        elif payload.operation == "dot":
            assert payload.vector_b is not None
            value = sum(
                left * right
                for left, right in zip(payload.vector_a, payload.vector_b, strict=True)
            )
            kind = "scalar"
        elif payload.operation == "norm":
            value = math.sqrt(sum(component * component for component in payload.vector_a))
            kind = "scalar"
        else:
            assert payload.scalar is not None
            value = [payload.scalar * component for component in payload.vector_a]
            kind = "vector"

        output = VectorToolOutput(
            operation=payload.operation,
            value=value,
            value_kind=kind,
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
