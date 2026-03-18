import ast
import operator
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from domain.tool import ToolContract, ToolResult
from domain.tool_names import EXPRESSION_TOOL_NAME

from .trig_support import evaluate_trig, parse_trig_value, split_trig_body

MAX_EXPRESSION_LENGTH = 300
ALLOWED_EXPRESSION_PATTERN = re.compile(r"^[a-zA-Z\d\s+\-*/().]+$")
TRIG_CALL_PATTERN = re.compile(
    r"(?P<function>sin|cos|tan|sec|csc|cot)\s*\(\s*(?P<body>[^()]*)\s*\)",
    re.IGNORECASE,
)
INCOMPLETE_TRIG_CALL_PATTERN = re.compile(r"\b(sin|cos|tan|sec|csc|cot)\s*\(", re.IGNORECASE)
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


class ExpressionToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    expression: str = Field(min_length=1, max_length=MAX_EXPRESSION_LENGTH)


class ExpressionToolOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    expression: str
    normalized_expression: str
    value: int | float
    value_kind: str = "scalar"


class ExpressionTool:
    name = EXPRESSION_TOOL_NAME
    description = "Safely evaluate deterministic math expressions with embedded trig calls."
    contract = ToolContract(
        required=("expression",),
        properties={"expression": "str"},
    )

    async def run(self, args: dict[str, Any]) -> ToolResult:
        try:
            payload = ExpressionToolInput.model_validate(args)
        except ValidationError as exc:
            return self._validation_error("Invalid expression tool input.", errors=exc.errors())

        expression = payload.expression.strip()
        if not expression:
            return self._validation_error("Expression must not be empty after trimming whitespace.")
        if not ALLOWED_EXPRESSION_PATTERN.fullmatch(expression):
            return self._validation_error(
                "Expression contains unsupported characters.",
                expression=expression,
            )

        try:
            normalized_expression = self._normalize_trig_calls(expression)
            value = self._evaluate(normalized_expression)
        except ValueError as exc:
            return self._validation_error(str(exc), expression=expression)
        except ZeroDivisionError:
            return self._validation_error("Division by zero is not allowed.", expression=expression)

        output = ExpressionToolOutput(
            expression=expression,
            normalized_expression=normalized_expression,
            value=value,
        )
        return ToolResult(ok=True, data=output.model_dump())

    def _normalize_trig_calls(self, expression: str) -> str:
        normalized_expression = TRIG_CALL_PATTERN.sub(self._replace_trig_call, expression)
        if INCOMPLETE_TRIG_CALL_PATTERN.search(normalized_expression):
            raise ValueError(
                "Trig calls inside composed expressions must specify `degrees` or `radians`."
            )
        return normalized_expression

    def _replace_trig_call(self, match: re.Match[str]) -> str:
        value_expression, mode = split_trig_body(match.group("body"))
        value, resolved_mode = parse_trig_value(value_expression, mode)
        value = evaluate_trig(
            function=match.group("function").lower(),  # type: ignore[arg-type]
            value=value,
            mode=resolved_mode,
        )
        return repr(value)

    def _evaluate(self, expression: str) -> int | float:
        try:
            parsed = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ValueError("Expression is not valid deterministic math syntax.") from exc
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
