import ast
import operator
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from domain.tool import ToolContract, ToolResult
from domain.tool_names import ARITHMETIC_TOOL_NAME

MAX_EXPRESSION_LENGTH = 200
ALLOWED_EXPRESSION_PATTERN = re.compile(r"^[\d\s+\-*/().]+$")
SUPPORTED_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
SUPPORTED_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


class ArithmeticToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expression: str = Field(min_length=1, max_length=MAX_EXPRESSION_LENGTH)


class ArithmeticToolOutput(BaseModel):
    expression: str
    value: int | float


class ArithmeticTool:
    name = ARITHMETIC_TOOL_NAME
    description = "Safely evaluate a basic arithmetic expression."
    contract = ToolContract(
        required=("expression",),
        properties={"expression": "str"},
    )

    async def run(self, args: dict[str, Any]) -> ToolResult:
        try:
            payload = ArithmeticToolInput.model_validate(args)
        except ValidationError as exc:
            return self._validation_error("Invalid arithmetic tool input.", errors=exc.errors())

        expression = payload.expression.strip()
        if not expression:
            return self._validation_error("Expression must not be empty after trimming whitespace.")
        if not ALLOWED_EXPRESSION_PATTERN.fullmatch(expression):
            return self._validation_error(
                "Expression contains unsupported characters.",
                expression=expression,
            )

        try:
            value = self._evaluate(expression)
        except ValueError as exc:
            return self._validation_error(str(exc), expression=expression)
        except ZeroDivisionError:
            return self._validation_error("Division by zero is not allowed.", expression=expression)

        output = ArithmeticToolOutput(expression=expression, value=value)
        return ToolResult(ok=True, data=output.model_dump())

    def _evaluate(self, expression: str) -> int | float:
        try:
            parsed = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ValueError("Expression is not valid arithmetic syntax.") from exc
        return self._evaluate_node(parsed.body)

    def _evaluate_node(self, node: ast.AST) -> int | float:
        if isinstance(node, ast.BinOp):
            operation = SUPPORTED_BINARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise ValueError("Expression uses an unsupported operator.")
            return operation(self._evaluate_node(node.left), self._evaluate_node(node.right))

        if isinstance(node, ast.UnaryOp):
            operation = SUPPORTED_UNARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise ValueError("Expression uses an unsupported unary operator.")
            return operation(self._evaluate_node(node.operand))

        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            if isinstance(node.value, bool):
                raise ValueError("Boolean literals are not supported.")
            return node.value

        raise ValueError("Expression contains unsupported syntax.")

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
