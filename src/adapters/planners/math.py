import ast
import re

from domain.goal import Goal
from domain.observation import Observation
from domain.plan import Plan, PlanStep, ToolCall
from domain.tool_names import ARITHMETIC_TOOL_NAME, TRIG_TOOL_NAME, VECTOR_TOOL_NAME

ARITHMETIC_PATTERN = re.compile(r"^[\d\s+\-*/().]+$")
TRIG_PATTERNS = (
    re.compile(
        r"^(?P<function>sin|cos|tan)\s*\(\s*(?P<value>[-+]?\d+(?:\.\d+)?)\s+"
        r"(?P<mode>degrees|radians)\s*\)$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?P<function>sin|cos|tan)\s+(?P<value>[-+]?\d+(?:\.\d+)?)\s+"
        r"(?P<mode>degrees|radians)$",
        re.IGNORECASE,
    ),
)
VECTOR_OPERATION_PATTERN = re.compile(
    r"^vector\s+(?P<operation>add|dot|norm|scalar_mul|scale)\b(?P<body>.*)$",
    re.IGNORECASE,
)


class MathPlanner:
    async def create_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
    ) -> Plan:
        del goal
        del history

        message = user_message.strip()
        if not message:
            return self._unsupported_plan("Request must not be empty.")

        trig_tool_call = self._build_trig_call(message)
        if trig_tool_call is not None:
            return self._tool_plan(
                trig_tool_call,
                "Route the request to the trigonometric tool with explicit mode.",
            )

        vector_plan = self._build_vector_plan(message)
        if vector_plan is not None:
            return vector_plan

        if ARITHMETIC_PATTERN.fullmatch(message):
            return self._tool_plan(
                ToolCall(tool_name=ARITHMETIC_TOOL_NAME, tool_input={"expression": message}),
                "Evaluate the arithmetic expression with the deterministic arithmetic tool.",
            )

        return self._unsupported_plan(
            "Unsupported request. Use arithmetic expressions, trig like `sin(90 degrees)`, "
            "or vector commands like `vector add [1, 2] [3, 4]`."
        )

    def _build_trig_call(self, message: str) -> ToolCall | None:
        for pattern in TRIG_PATTERNS:
            match = pattern.fullmatch(message)
            if match is None:
                continue
            return ToolCall(
                tool_name=TRIG_TOOL_NAME,
                tool_input={
                    "function": match.group("function").lower(),
                    "value": float(match.group("value")),
                    "mode": match.group("mode").lower(),
                },
            )

        lowered = message.lower()
        if lowered.startswith(("sin", "cos", "tan")):
            return ToolCall(
                tool_name="finish.unsupported",
                tool_input={
                    "message": "Trig requests must specify `degrees` or `radians`, "
                    "for example `sin(90 degrees)`.",
                },
            )
        return None

    def _build_vector_plan(self, message: str) -> Plan | None:
        match = VECTOR_OPERATION_PATTERN.fullmatch(message)
        if match is None:
            return None

        operation = match.group("operation").lower()
        body = match.group("body").strip()
        normalized_operation = "scalar_mul" if operation == "scale" else operation

        try:
            tool_input = self._parse_vector_input(normalized_operation, body)
        except ValueError as exc:
            return self._unsupported_plan(str(exc))

        return self._tool_plan(
            ToolCall(tool_name=VECTOR_TOOL_NAME, tool_input=tool_input),
            "Route the request to the vector tool after deterministic schema parsing.",
        )

    def _parse_vector_input(self, operation: str, body: str) -> dict:
        vectors = [
            self._parse_vector(raw_vector)
            for raw_vector in re.findall(r"\[[^\]]+\]", body)
        ]

        if operation in {"add", "dot"}:
            if len(vectors) != 2:
                raise ValueError(
                    f"Vector {operation} requires exactly two vectors, "
                    "for example `vector add [1, 2] [3, 4]`."
                )
            return {
                "operation": operation,
                "vector_a": vectors[0],
                "vector_b": vectors[1],
            }

        if operation == "norm":
            if len(vectors) != 1:
                raise ValueError(
                    "Vector norm requires exactly one vector, for example `vector norm [3, 4]`."
                )
            return {
                "operation": operation,
                "vector_a": vectors[0],
            }

        scalar_match = re.search(r"[-+]?\d+(?:\.\d+)?", body)
        if scalar_match is None or len(vectors) != 1:
            raise ValueError(
                "Vector scalar multiplication requires a scalar and one vector, "
                "for example `vector scalar_mul 2 [1, 2]`."
            )
        return {
            "operation": operation,
            "scalar": float(scalar_match.group(0)),
            "vector_a": vectors[0],
        }

    def _parse_vector(self, value: str) -> list[float]:
        try:
            parsed = ast.literal_eval(value)
        except (SyntaxError, ValueError) as exc:
            raise ValueError(f"Invalid vector literal: {value}") from exc

        if not isinstance(parsed, list) or not parsed:
            raise ValueError("Vector values must be non-empty lists.")
        if not all(isinstance(item, int | float) and not isinstance(item, bool) for item in parsed):
            raise ValueError("Vector values must contain numbers only.")
        return [float(item) for item in parsed]

    def _tool_plan(self, tool_call: ToolCall, rationale: str) -> Plan:
        if tool_call.tool_name == "finish.unsupported":
            return self._unsupported_plan(str(tool_call.tool_input["message"]))
        return Plan(
            steps=[
                PlanStep(kind="tool", rationale=rationale, tool_call=tool_call),
                PlanStep(kind="finish", rationale="Return the validated result to the user."),
            ]
        )

    def _unsupported_plan(self, message: str) -> Plan:
        return Plan(
            steps=[
                PlanStep(
                    kind="finish",
                    rationale="unsupported_request",
                    final_message=message,
                )
            ]
        )
