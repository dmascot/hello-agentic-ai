import ast
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from domain.tool import ToolContract, ToolResult
from domain.tool_names import EQUATION_TOOL_NAME


@dataclass(frozen=True)
class LinearForm:
    coefficients: dict[str, float] = field(default_factory=dict)
    constant: float = 0.0

    def add(self, other: "LinearForm") -> "LinearForm":
        coefficients = dict(self.coefficients)
        for name, value in other.coefficients.items():
            coefficients[name] = coefficients.get(name, 0.0) + value
            if abs(coefficients[name]) < 1e-12:
                coefficients.pop(name)
        return LinearForm(coefficients=coefficients, constant=self.constant + other.constant)

    def scale(self, scalar: float) -> "LinearForm":
        return LinearForm(
            coefficients={name: value * scalar for name, value in self.coefficients.items()},
            constant=self.constant * scalar,
        )

    @property
    def is_scalar(self) -> bool:
        return not self.coefficients


class EquationToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=400)


class EquationToolOutput(BaseModel):
    equations: list[str]
    value: dict[str, float]
    value_kind: str = "bindings"


class EquationTool:
    name = EQUATION_TOOL_NAME
    description = "Solve bounded linear equations and small linear systems deterministically."
    contract = ToolContract(
        required=("query",),
        properties={"query": "str"},
    )

    async def run(self, args: dict[str, Any]) -> ToolResult:
        try:
            payload = EquationToolInput.model_validate(args)
        except ValidationError as exc:
            return self._validation_error("Invalid equation tool input.", errors=exc.errors())

        try:
            equations = self._extract_equations(payload.query)
            solution = self._solve_equations(equations)
        except ValueError as exc:
            return self._validation_error(str(exc), query=payload.query)

        output = EquationToolOutput(equations=equations, value=solution)
        return ToolResult(ok=True, data=output.model_dump())

    def _extract_equations(self, query: str) -> list[str]:
        normalized = query.strip().rstrip("?.")
        normalized = re.sub(r"^(?:please\s+)?solve\s+", "", normalized, flags=re.IGNORECASE)
        normalized = re.sub(r"^(?:what\s+is|what\s+are)\s+", "", normalized, flags=re.IGNORECASE)
        if "=" not in normalized:
            raise ValueError("Equation requests must include `=`.")

        raw_parts = re.split(r"\s+(?:and|then)\s+|[;\n]", normalized)
        equations = []
        for part in raw_parts:
            candidate = part.strip(" ,")
            if "=" not in candidate:
                continue
            candidate = re.sub(r"\s+(?:find|solve)\b.*$", "", candidate, flags=re.IGNORECASE)
            candidate = candidate.strip(" ,")
            if candidate:
                equations.append(candidate)
        if not equations and "=" in normalized:
            equations = [normalized]
        if len(equations) > 2:
            raise ValueError("Only up to two equations are supported right now.")
        return equations

    def _solve_equations(self, equations: list[str]) -> dict[str, float]:
        normalized_forms = [self._to_standard_form(equation) for equation in equations]
        variables = sorted(
            {
                name
                for form in normalized_forms
                for name in form.coefficients
            }
        )
        if not variables:
            raise ValueError("No variables were found in the equation request.")
        if len(normalized_forms) == 1 and len(variables) == 1:
            return self._solve_single_variable(normalized_forms[0], variables[0])
        if len(normalized_forms) == 2 and len(variables) == 2:
            return self._solve_two_by_two(normalized_forms, variables)
        raise ValueError(
            "Only one-variable equations and two-equation/two-variable linear systems "
            "are supported."
        )

    def _to_standard_form(self, equation: str) -> LinearForm:
        if equation.count("=") != 1:
            raise ValueError("Each supported equation must contain exactly one `=`.")
        left, right = [part.strip() for part in equation.split("=", maxsplit=1)]
        if not left or not right:
            raise ValueError("Equations must have both a left-hand side and right-hand side.")
        left_form = self._parse_linear_expression(left)
        right_form = self._parse_linear_expression(right)
        return left_form.add(right_form.scale(-1.0))

    def _parse_linear_expression(self, expression: str) -> LinearForm:
        normalized = expression.replace("^", "**")
        normalized = re.sub(r"(?<=\d)(?=[A-Za-z(])", "*", normalized)
        normalized = re.sub(r"(?<=[A-Za-z)])(?=\d)", "*", normalized)
        normalized = re.sub(r"(?<=[)])(?=[A-Za-z(])", "*", normalized)
        try:
            parsed = ast.parse(normalized, mode="eval")
        except SyntaxError as exc:
            raise ValueError("Equation contains unsupported syntax.") from exc
        return self._evaluate_node(parsed.body)

    def _evaluate_node(self, node: ast.AST) -> LinearForm:
        if isinstance(node, ast.BinOp):
            left = self._evaluate_node(node.left)
            right = self._evaluate_node(node.right)
            if isinstance(node.op, ast.Add):
                return left.add(right)
            if isinstance(node.op, ast.Sub):
                return left.add(right.scale(-1.0))
            if isinstance(node.op, ast.Mult):
                if left.is_scalar:
                    return right.scale(left.constant)
                if right.is_scalar:
                    return left.scale(right.constant)
                raise ValueError("Only linear multiplication by constants is supported.")
            if isinstance(node.op, ast.Div):
                if not right.is_scalar:
                    raise ValueError("Division by a variable expression is not supported.")
                if abs(right.constant) < 1e-12:
                    raise ValueError("Division by zero is not allowed.")
                return left.scale(1.0 / right.constant)
            raise ValueError("Equation uses an unsupported operator.")

        if isinstance(node, ast.UnaryOp):
            value = self._evaluate_node(node.operand)
            if isinstance(node.op, ast.UAdd):
                return value
            if isinstance(node.op, ast.USub):
                return value.scale(-1.0)
            raise ValueError("Equation uses an unsupported unary operator.")

        if isinstance(node, ast.Name):
            return LinearForm(coefficients={node.id: 1.0})

        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            if isinstance(node.value, bool):
                raise ValueError("Boolean literals are not supported.")
            return LinearForm(constant=float(node.value))

        raise ValueError("Equation contains unsupported syntax.")

    def _solve_single_variable(self, form: LinearForm, variable: str) -> dict[str, float]:
        coefficient = form.coefficients.get(variable, 0.0)
        if abs(coefficient) < 1e-12:
            if abs(form.constant) < 1e-12:
                raise ValueError("Equation has infinitely many solutions.")
            raise ValueError("Equation is inconsistent and has no solution.")
        return {variable: -form.constant / coefficient}

    def _solve_two_by_two(
        self,
        forms: list[LinearForm],
        variables: list[str],
    ) -> dict[str, float]:
        x_name, y_name = variables
        first, second = forms
        a1 = first.coefficients.get(x_name, 0.0)
        b1 = first.coefficients.get(y_name, 0.0)
        c1 = -first.constant
        a2 = second.coefficients.get(x_name, 0.0)
        b2 = second.coefficients.get(y_name, 0.0)
        c2 = -second.constant
        determinant = a1 * b2 - a2 * b1
        if abs(determinant) < 1e-12:
            raise ValueError("System does not have a unique solution.")
        x_value = (c1 * b2 - c2 * b1) / determinant
        y_value = (a1 * c2 - a2 * c1) / determinant
        return {x_name: x_value, y_name: y_value}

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
