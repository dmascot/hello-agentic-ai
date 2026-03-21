import ast
import math
import re

from adapters.tools.trig_support import parse_trig_value, split_trig_body
from domain.agent_state import AgentState
from domain.goal import Goal
from domain.observation import Observation
from domain.plan import Plan, PlanStep, ToolCall
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EQUATION_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
    VECTOR_TOOL_NAME,
)

ARITHMETIC_PATTERN = re.compile(r"^[\d\s+\-*/().]+$")
EQUATION_PATTERN = re.compile(r"=.*[A-Za-z]|[A-Za-z].*=")
COMPOSED_MATH_PATTERN = re.compile(r"\b(sin|cos|tan|sec|csc|cot)\s*\(", re.IGNORECASE)
TRIG_CALL_PATTERNS = (
    re.compile(
        r"^(?P<function>sin|cos|tan|sec|csc|cot)\s*\(\s*(?P<body>[^()]+?)\s*\)$",
        re.IGNORECASE,
    ),
    re.compile(r"^(?P<function>sin|cos|tan|sec|csc|cot)\s+(?P<body>.+)$", re.IGNORECASE),
)
VECTOR_OPERATION_PATTERN = re.compile(
    r"^vector\s+(?P<operation>add|dot|norm|normalize|magnitude|scalar_mul|scale)\b(?P<body>.*)$",
    re.IGNORECASE,
)
NORMALIZE_VECTOR_PATTERN = re.compile(
    r"^(?P<operation>normalize|magnitude|norm)\s+vector\b(?P<body>.*)$",
    re.IGNORECASE,
)
NORMALIZE_THEN_SCALE_PATTERN = re.compile(
    r"^(?P<operation>normalize)\s+vector\s+(?P<vector>\[[^\]]+\])\s+"
    r"(?:then|than)\s+(?:scale|scalar\s+multiply|scalar_mul)\s+(?:it\s+)?by\s+"
    r"(?P<scalar>[-+]?\d+(?:\.\d+)?)$",
    re.IGNORECASE,
)
FOLLOW_UP_MODE_PATTERN = re.compile(
    r"^(?:now\s+)?do\s+it\s+in\s+(?P<mode>degrees|radians)$",
    re.IGNORECASE,
)
FOLLOW_UP_VECTOR_MAGNITUDE_PATTERN = re.compile(
    r"^(?:show\s+me\s+)?(?:the\s+)?(?:norm|magnitude)(?:\s+too)?$",
    re.IGNORECASE,
)
FOLLOW_UP_VECTOR_NORMALIZE_PATTERN = re.compile(
    r"^(?:normalize)\s+(?:it|that|the\s+result|the\s+vector)$",
    re.IGNORECASE,
)
FOLLOW_UP_VECTOR_SCALE_PATTERN = re.compile(
    r"^(?:scale|scalar\s+multiply|scalar_mul)\s+(?:it|that|the\s+result|the\s+vector)\s+by\s+"
    r"(?P<scalar>[-+]?\d+(?:\.\d+)?)$",
    re.IGNORECASE,
)


class MathPlanner:
    def planning_metadata(self) -> dict[str, object]:
        return {"planner": "deterministic", "fallback": False}

    async def create_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
        state: AgentState | None = None,
    ) -> Plan:
        del goal

        message = user_message.strip()
        if not message:
            return self._unsupported_plan("Request must not be empty.")

        retry_rationale = self._retry_rationale(history)
        follow_up_plan = self._build_follow_up_plan(message, state)
        if follow_up_plan is not None:
            return follow_up_plan

        composed_vector_plan = self._build_composed_vector_plan(message)
        if composed_vector_plan is not None:
            return composed_vector_plan

        trig_tool_call = self._build_standalone_trig_call(message, state)
        if trig_tool_call is not None:
            return self._tool_plan(
                trig_tool_call,
                retry_rationale
                or "Route the request to the trigonometric tool with inferred or explicit mode.",
            )

        vector_plan = self._build_vector_plan(message)
        if vector_plan is not None:
            return vector_plan

        equation_plan = self._build_equation_plan(message)
        if equation_plan is not None:
            return equation_plan

        if COMPOSED_MATH_PATTERN.search(message):
            return self._tool_plan(
                ToolCall(tool_name=EXPRESSION_TOOL_NAME, tool_input={"expression": message}),
                retry_rationale
                or "Evaluate the composed deterministic expression with the dedicated "
                "expression tool.",
            )

        lowered = message.lower()
        if lowered.startswith(("sin", "cos", "tan", "sec", "csc", "cot")):
            return self._unsupported_plan(
                "Trig requests must use a valid value, for example `sin(90)`, "
                "`sec(pi/3)`, or `cot(45 degrees)`."
            )

        if ARITHMETIC_PATTERN.fullmatch(message):
            return self._tool_plan(
                ToolCall(tool_name=ARITHMETIC_TOOL_NAME, tool_input={"expression": message}),
                retry_rationale
                or "Evaluate the arithmetic expression with the deterministic arithmetic tool.",
            )

        return self._unsupported_plan(
            "Unsupported request. Use arithmetic expressions, trig like `sin(90 degrees)`, "
            "or vector commands like `vector add [1, 2] [3, 4]`."
        )

    def _build_standalone_trig_call(
        self,
        message: str,
        state: AgentState | None = None,
    ) -> ToolCall | None:
        for pattern in TRIG_CALL_PATTERNS:
            match = pattern.fullmatch(message)
            if match is None:
                continue
            body = match.group("body")
            if any(symbol in body for symbol in ("+", "-", "*", "/")) and "pi" not in body.lower():
                continue
            value_expression, mode = split_trig_body(match.group("body"))
            if mode is None and "pi" not in value_expression.lower() and state is not None:
                preferred_mode = state.preferences.get("angle_mode")
                if preferred_mode in {"degrees", "radians"}:
                    mode = preferred_mode
            value, resolved_mode = parse_trig_value(value_expression, mode)
            return ToolCall(
                tool_name=TRIG_TOOL_NAME,
                tool_input={
                    "function": match.group("function").lower(),
                    "value": value,
                    "mode": resolved_mode,
                },
            )
        return None

    def _build_equation_plan(self, message: str) -> Plan | None:
        if "=" not in message or not EQUATION_PATTERN.search(message):
            return None
        return self._tool_plan(
            ToolCall(tool_name=EQUATION_TOOL_NAME, tool_input={"query": message}),
            "Route the request to the deterministic equation solver.",
        )

    def _build_follow_up_plan(self, message: str, state: AgentState | None) -> Plan | None:
        if state is None:
            return None

        mode_match = FOLLOW_UP_MODE_PATTERN.fullmatch(message)
        if mode_match is not None:
            trig_follow_up = self._build_trig_mode_follow_up(
                requested_mode=mode_match.group("mode").lower(),
                state=state,
            )
            if trig_follow_up is not None:
                return self._tool_plan(
                    trig_follow_up,
                    "Reuse the prior trigonometric request from session state "
                    "with the requested mode.",
                )

        if self._is_vector_value(state.last_value):
            if FOLLOW_UP_VECTOR_MAGNITUDE_PATTERN.fullmatch(message):
                return self._tool_plan(
                    ToolCall(
                        tool_name=VECTOR_TOOL_NAME,
                        tool_input={"operation": "magnitude", "vectors": [state.last_value]},
                    ),
                    "Use the previous vector result from session state to compute its magnitude.",
                )
            if FOLLOW_UP_VECTOR_NORMALIZE_PATTERN.fullmatch(message):
                return self._tool_plan(
                    ToolCall(
                        tool_name=VECTOR_TOOL_NAME,
                        tool_input={"operation": "normalize", "vectors": [state.last_value]},
                    ),
                    "Use the previous vector result from session state to normalize it.",
                )
            scale_match = FOLLOW_UP_VECTOR_SCALE_PATTERN.fullmatch(message)
            if scale_match is not None:
                return self._tool_plan(
                    ToolCall(
                        tool_name=VECTOR_TOOL_NAME,
                        tool_input={
                            "operation": "scalar_mul",
                            "vectors": [state.last_value],
                            "scalar": float(scale_match.group("scalar")),
                        },
                    ),
                    "Use the previous vector result from session state and scale it.",
                )

        return None

    def _build_trig_mode_follow_up(
        self,
        *,
        requested_mode: str,
        state: AgentState,
    ) -> ToolCall | None:
        if not state.recent_questions:
            return None
        prior_message = state.recent_questions[-1]
        for pattern in TRIG_CALL_PATTERNS:
            match = pattern.fullmatch(prior_message)
            if match is None:
                continue
            value_expression, explicit_mode = split_trig_body(match.group("body"))
            value, resolved_mode = parse_trig_value(value_expression, explicit_mode)
            if resolved_mode == requested_mode:
                converted_value = value
            elif resolved_mode == "radians" and requested_mode == "degrees":
                converted_value = math.degrees(value)
            else:
                converted_value = math.radians(value)
            return ToolCall(
                tool_name=TRIG_TOOL_NAME,
                tool_input={
                    "function": match.group("function").lower(),
                    "value": converted_value,
                    "mode": requested_mode,
                },
            )
        return None

    def _build_vector_plan(self, message: str) -> Plan | None:
        match = VECTOR_OPERATION_PATTERN.fullmatch(message)
        if match is None:
            match = NORMALIZE_VECTOR_PATTERN.fullmatch(message)
        if match is None:
            return None

        operation = match.group("operation").lower()
        body = match.group("body").strip()
        normalized_operation = {
            "scale": "scalar_mul",
            "norm": "magnitude",
        }.get(operation, operation)

        try:
            tool_input = self._parse_vector_input(normalized_operation, body)
        except ValueError as exc:
            return self._unsupported_plan(str(exc))

        return self._tool_plan(
            ToolCall(tool_name=VECTOR_TOOL_NAME, tool_input=tool_input),
            "Route the request to the vector tool after deterministic schema parsing.",
        )

    def _build_composed_vector_plan(self, message: str) -> Plan | None:
        match = NORMALIZE_THEN_SCALE_PATTERN.fullmatch(message)
        if match is None:
            return None

        vector = self._parse_vector(match.group("vector"))
        scalar = float(match.group("scalar"))
        return Plan(
            steps=[
                PlanStep(
                    kind="tool",
                    rationale="Normalize the input vector deterministically.",
                    tool_call=ToolCall(
                        tool_name=VECTOR_TOOL_NAME,
                        tool_input={
                            "operation": "normalize",
                            "vectors": [vector],
                        },
                    ),
                ),
                PlanStep(
                    kind="tool",
                    rationale="Scale the normalized vector by the requested scalar.",
                    tool_call=ToolCall(
                        tool_name=VECTOR_TOOL_NAME,
                        tool_input={
                            "operation": "scalar_mul",
                            "vectors": [{"$ref": "step0.value"}],
                            "scalar": scalar,
                        },
                    ),
                ),
                PlanStep(kind="finish", rationale="Return the validated result to the user."),
            ]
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
                "vectors": vectors,
            }

        if operation in {"normalize", "magnitude"}:
            if len(vectors) != 1:
                raise ValueError(
                    f"Vector {operation} requires exactly one vector, "
                    f"for example `vector {operation} [3, 4]`."
                )
            return {
                "operation": operation,
                "vectors": vectors,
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
            "vectors": vectors,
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

    def _retry_rationale(self, history: list[Observation]) -> str:
        if history and history[-1].event == "retry_requested":
            reason = str(history[-1].data.get("reason", "retryable_failure"))
            return f"Retry the deterministic math plan after {reason}."
        return ""

    def _is_vector_value(self, value: object) -> bool:
        return isinstance(value, list) and all(
            isinstance(item, int | float) and not isinstance(item, bool) for item in value
        )

    def _tool_plan(self, tool_call: ToolCall, rationale: str) -> Plan:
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
