import math
import re
from typing import Literal

ANGLE_BINARY_OPERATORS = {
    "Add": lambda left, right: left + right,
    "Sub": lambda left, right: left - right,
    "Mult": lambda left, right: left * right,
    "Div": lambda left, right: left / right,
    "Pow": lambda left, right: left**right,
}
ANGLE_UNARY_OPERATORS = {
    "UAdd": lambda value: value,
    "USub": lambda value: -value,
}
TrigFunction = Literal["sin", "cos", "tan", "sec", "csc", "cot"]
Mode = Literal["degrees", "radians"]


def evaluate_trig(
    function: TrigFunction,
    value: float,
    mode: Mode,
) -> float:
    angle = math.radians(value) if mode == "degrees" else value
    if function == "sin":
        return math.sin(angle)
    if function == "cos":
        return math.cos(angle)
    if function == "tan":
        return math.tan(angle)
    if function == "sec":
        cosine = math.cos(angle)
        if math.isclose(cosine, 0.0, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError("sec is undefined for this input.")
        return 1 / cosine
    if function == "csc":
        sine = math.sin(angle)
        if math.isclose(sine, 0.0, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError("csc is undefined for this input.")
        return 1 / sine

    tangent = math.tan(angle)
    if math.isclose(tangent, 0.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("cot is undefined for this input.")
    return 1 / tangent


def parse_trig_value(value_expression: str, mode: str | None) -> tuple[float, Mode]:
    normalized_expression = value_expression.strip().lower()
    if not normalized_expression:
        raise ValueError("Trig value must not be empty.")
    normalized_expression = _normalize_implicit_pi_multiplication(normalized_expression)

    value = _evaluate_angle_expression(normalized_expression)
    if mode is None:
        inferred_mode: Mode = "radians" if "pi" in normalized_expression else "degrees"
    else:
        if mode not in {"degrees", "radians"}:
            raise ValueError("Trig mode must be `degrees` or `radians`.")
        inferred_mode = mode
    return value, inferred_mode


def split_trig_body(body: str) -> tuple[str, str | None]:
    normalized_body = body.strip()
    if not normalized_body:
        raise ValueError("Trig value must not be empty.")

    lowered = normalized_body.lower()
    for suffix in (" degrees", " radians"):
        if lowered.endswith(suffix):
            return normalized_body[: -len(suffix)].strip(), suffix.strip()
    return normalized_body, None


def _normalize_implicit_pi_multiplication(expression: str) -> str:
    # Accept common shorthand like `2pi` by normalizing it to `2*pi`.
    return re.sub(r"(?<=\d)\s*pi\b", "*pi", expression)


def _evaluate_angle_expression(expression: str) -> float:
    import ast

    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Trig value is not valid syntax.") from exc
    return _evaluate_angle_node(parsed.body)


def _evaluate_angle_node(node: object) -> float:
    import ast

    if isinstance(node, ast.BinOp):
        operation = ANGLE_BINARY_OPERATORS.get(type(node.op).__name__)
        if operation is None:
            raise ValueError("Trig value uses an unsupported operator.")
        return operation(_evaluate_angle_node(node.left), _evaluate_angle_node(node.right))

    if isinstance(node, ast.UnaryOp):
        operation = ANGLE_UNARY_OPERATORS.get(type(node.op).__name__)
        if operation is None:
            raise ValueError("Trig value uses an unsupported unary operator.")
        return operation(_evaluate_angle_node(node.operand))

    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        if isinstance(node.value, bool):
            raise ValueError("Boolean literals are not supported in trig values.")
        return float(node.value)

    if isinstance(node, ast.Name) and node.id == "pi":
        return math.pi

    raise ValueError("Trig value contains unsupported syntax.")
