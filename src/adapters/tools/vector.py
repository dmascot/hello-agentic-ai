import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from domain.tool import ToolContract, ToolResult
from domain.tool_names import VECTOR_TOOL_NAME


class VectorToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    operation: Literal["add", "dot", "normalize", "magnitude", "scalar_mul"]
    vectors: list[list[float]] = Field(min_length=1)
    scalar: float | None = None

    @model_validator(mode="after")
    def validate_shape(self) -> "VectorToolInput":
        if self.operation == "add":
            if len(self.vectors) < 2:
                raise ValueError("Vector addition requires at least two vectors.")
            if self.scalar is not None:
                raise ValueError("Scalar is not allowed for vector addition.")
            self._ensure_matching_dimensions()

        if self.operation == "dot":
            if len(self.vectors) != 2:
                raise ValueError("Vector dot product requires exactly two vectors.")
            if self.scalar is not None:
                raise ValueError("Scalar is not allowed for vector dot product.")
            self._ensure_matching_dimensions()

        if self.operation in {"normalize", "magnitude"}:
            if len(self.vectors) != 1 or self.scalar is not None:
                if self.operation == "normalize":
                    raise ValueError("Vector normalization requires exactly one vector.")
                raise ValueError("Vector magnitude requires exactly one vector.")

        if self.operation == "scalar_mul":
            if self.scalar is None:
                raise ValueError("Scalar multiplication requires a scalar.")
            if len(self.vectors) != 1:
                raise ValueError("Scalar multiplication accepts only one vector.")

        return self

    def _ensure_matching_dimensions(self) -> None:
        expected_length = len(self.vectors[0])
        if any(len(vector) != expected_length for vector in self.vectors[1:]):
            raise ValueError("Vector dimensions must match.")


class VectorToolOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    operation: Literal["add", "dot", "normalize", "magnitude", "scalar_mul"]
    value: list[float] | float
    value_kind: Literal["vector", "scalar"]


class VectorTool:
    name = VECTOR_TOOL_NAME
    description = (
        "Perform vector addition, dot product, normalization, magnitude, and scalar multiplication."
    )
    contract = ToolContract(
        required=("operation", "vectors"),
        properties={
            "operation": "str",
            "vectors": "list",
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
            value: list[float] | float = [
                sum(components)
                for components in zip(*payload.vectors, strict=True)
            ]
            kind: Literal["vector", "scalar"] = "vector"
        elif payload.operation == "dot":
            left_vector, right_vector = payload.vectors
            value = sum(
                left * right
                for left, right in zip(left_vector, right_vector, strict=True)
            )
            kind = "scalar"
        elif payload.operation == "magnitude":
            value = math.sqrt(sum(component * component for component in payload.vectors[0]))
            kind = "scalar"
        elif payload.operation == "normalize":
            magnitude = math.sqrt(sum(component * component for component in payload.vectors[0]))
            if math.isclose(magnitude, 0.0, rel_tol=0.0, abs_tol=1e-12):
                return self._validation_error("Cannot normalize the zero vector.")
            value = [component / magnitude for component in payload.vectors[0]]
            kind = "vector"
        else:
            assert payload.scalar is not None
            value = [payload.scalar * component for component in payload.vectors[0]]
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
