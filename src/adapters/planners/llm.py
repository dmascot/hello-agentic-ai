import json
import re
from pathlib import Path
from string import Template
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from adapters.tools.trig_support import parse_trig_value
from application.ports.llm_router import LLMRouter
from application.ports.planner import Planner
from domain.agent_state import AgentState
from domain.goal import Goal
from domain.observation import Observation
from domain.plan import Plan, PlanStep, ToolCall
from domain.tool import ToolContract
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EQUATION_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
    VECTOR_TOOL_NAME,
)

TRIG_FUNCTIONS = {"sin", "cos", "tan", "sec", "csc", "cot"}


class LLMPlanStepModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["thought", "tool", "finish"]
    rationale: str = ""
    tool_name: str | None = None
    tool_input: dict[str, Any] | None = None
    final_message: str | None = None

    @model_validator(mode="after")
    def validate_shape(self) -> "LLMPlanStepModel":
        if self.kind == "tool" and (self.tool_name is None or self.tool_input is None):
            raise ValueError("Tool steps require tool_name and tool_input.")
        if self.kind == "finish" and self.final_message is None:
            raise ValueError("Finish steps require final_message.")
        return self


class LLMPlanModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    steps: list[LLMPlanStepModel] = Field(min_length=1)


class LLMPlanner:
    def __init__(
        self,
        *,
        router: LLMRouter,
        fallback_planner: Planner,
        allowlisted_tools: tuple[str, ...],
        tool_contracts: dict[str, ToolContract] | None = None,
        max_steps: int,
        prompt_name: str = "default",
        prompt_dir: Path | None = None,
        debug: bool = False,
    ) -> None:
        self._router = router
        self._fallback_planner = fallback_planner
        self._allowlisted_tools = set(allowlisted_tools)
        self._tool_contracts = dict(tool_contracts or {})
        self._max_steps = max_steps
        self._prompt_name = prompt_name
        self._prompt_dir = prompt_dir or Path(__file__).with_name("prompts")
        self._debug = debug
        self._last_metadata: dict[str, object] = {"planner": "llm", "fallback": False}

    async def create_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
        state: AgentState | None = None,
    ) -> Plan:
        client = self._router.client_for(task="planning")
        raw_response = ""
        fallback_plan = await self._safe_fallback_plan(goal, user_message, history, state)
        try:
            raw_response = await client.complete_json(
                system_prompt=self._system_prompt(),
                user_prompt=self._user_prompt(
                    goal=goal,
                    user_message=user_message,
                    history=history,
                    state=state,
                ),
            )
            llm_plan = LLMPlanModel.model_validate_json(raw_response)
            domain_plan = self._sanitize_plan(
                plan=self._to_domain_plan(llm_plan),
                fallback_plan=fallback_plan,
                user_message=user_message,
            )
            self._last_metadata = {
                "planner": "llm",
                "fallback": False,
            }
            if self._debug:
                self._last_metadata["raw_response"] = raw_response
                self._last_metadata["validated_plan"] = [
                    {
                        "kind": step.kind,
                        "rationale": step.rationale,
                        "tool_name": (
                            step.tool_call.tool_name if step.tool_call is not None else None
                        ),
                        "tool_input": (
                            step.tool_call.tool_input if step.tool_call is not None else None
                        ),
                        "final_message": step.final_message,
                    }
                    for step in domain_plan.steps
                ]
            return domain_plan
        except (RuntimeError, ValidationError, ValueError, KeyError, json.JSONDecodeError) as exc:
            self._last_metadata = {
                "planner": "llm",
                "fallback": True,
                "fallback_reason": exc.__class__.__name__,
                "fallback_error": str(exc),
            }
            if self._debug:
                self._last_metadata["raw_response"] = raw_response
            return fallback_plan

    def planning_metadata(self) -> dict[str, object]:
        return dict(self._last_metadata)

    async def _safe_fallback_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
        state: AgentState | None,
    ) -> Plan:
        try:
            if state is None:
                return await self._fallback_planner.create_plan(goal, user_message, history)
            return await self._fallback_planner.create_plan(
                goal,
                user_message,
                history,
                state,
            )
        except ValueError as exc:
            return Plan(
                steps=[
                    PlanStep(
                        kind="finish",
                        rationale="fallback_planner_error",
                        final_message=str(exc),
                    )
                ]
            )

    def _system_prompt(self) -> str:
        tools = ", ".join(sorted(self._allowlisted_tools))
        template = self._load_prompt_template()
        return template.safe_substitute(
            tools=tools,
            max_steps=self._max_steps,
        )

    def _load_prompt_template(self) -> Template:
        prompt_path = self._prompt_dir / f"{self._prompt_name}.txt"
        try:
            prompt_text = prompt_path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise RuntimeError(f"LLM planner prompt `{self._prompt_name}` was not found.") from exc
        return Template(prompt_text)

    def _user_prompt(
        self,
        *,
        goal: Goal,
        user_message: str,
        history: list[Observation],
        state: AgentState | None,
    ) -> str:
        recent_history = history[-4:]
        history_lines = [
            {
                "event": observation.event,
                "data": observation.data,
            }
            for observation in recent_history
        ]
        return json.dumps(
            {
                "goal": {
                    "description": goal.description,
                    "success_criteria": goal.success_criteria,
                },
                "user_message": user_message,
                "history": history_lines,
                "state": self._state_summary(state),
            }
        )

    def _state_summary(self, state: AgentState | None) -> dict[str, Any] | None:
        if state is None:
            return None
        recent_tool_results = [
            {
                "tool_name": snapshot.tool_name,
                "tool_input": snapshot.tool_input,
                "value": snapshot.value,
            }
            for snapshot in state.recent_tool_results[-2:]
        ]
        memory_hits = [
            {
                "kind": record.kind,
                "key": record.key,
                "value": record.value,
                "summary": record.summary,
                "metadata": record.metadata,
            }
            for record in state.memory_hits[:3]
        ]
        return {
            "recent_questions": state.recent_questions[-3:],
            "last_answer": state.last_answer,
            "last_tool_name": state.last_tool_name,
            "last_tool_input": state.last_tool_input,
            "last_value": state.last_value,
            "preferences": state.preferences,
            "recent_tool_results": recent_tool_results,
            "memory_hits": memory_hits,
        }

    def _to_domain_plan(self, llm_plan: LLMPlanModel) -> Plan:
        if len(llm_plan.steps) > self._max_steps:
            raise ValueError("LLM plan exceeds max_steps.")

        domain_steps: list[PlanStep] = []
        saw_tool = False
        for step in llm_plan.steps:
            if step.kind == "thought":
                domain_steps.append(PlanStep(kind="thought", rationale=step.rationale))
                continue

            if step.kind == "tool":
                if step.tool_name not in self._allowlisted_tools:
                    raise ValueError("LLM plan selected a disallowed tool.")
                saw_tool = True
                domain_steps.append(
                    PlanStep(
                        kind="tool",
                        rationale=step.rationale,
                        tool_call=ToolCall(
                            tool_name=str(step.tool_name),
                            tool_input=dict(step.tool_input or {}),
                        ),
                    )
                )
                continue

            domain_steps.append(
                PlanStep(
                    kind="finish",
                    rationale=step.rationale,
                    final_message=step.final_message,
                )
            )

        if not saw_tool:
            raise ValueError("LLM plan must include at least one tool step.")
        return Plan(steps=domain_steps)

    def _sanitize_plan(self, *, plan: Plan, fallback_plan: Plan, user_message: str) -> Plan:
        llm_tool_steps = [step for step in plan.steps if step.kind == "tool"]
        fallback_tool_steps = [step for step in fallback_plan.steps if step.kind == "tool"]

        if not llm_tool_steps:
            raise ValueError("LLM plan must include at least one tool step.")

        normalized_steps = []
        normalized_llm_tool_calls: list[ToolCall] = []
        for step in plan.steps:
            if step.kind != "tool":
                normalized_steps.append(step)
                continue
            if step.tool_call is None:
                raise ValueError("Tool step is missing a tool call.")
            normalized_tool_call = self._normalize_tool_call(step.tool_call)
            if not self._tool_input_is_compatible(
                tool_name=normalized_tool_call.tool_name,
                tool_input=normalized_tool_call.tool_input,
                available_refs=len(normalized_llm_tool_calls),
            ):
                raise ValueError(
                    "LLM selected a tool input shape that does not match the tool schema."
                )
            if not self._tool_request_is_semantically_compatible(
                user_message=user_message,
                tool_call=normalized_tool_call,
            ):
                raise ValueError(
                    "LLM selected a tool that does not match the requested operation."
                )
            normalized_llm_tool_calls.append(normalized_tool_call)
            normalized_steps.append(
                PlanStep(
                    kind=step.kind,
                    rationale=step.rationale,
                    tool_call=normalized_tool_call,
                    final_message=step.final_message,
                )
            )

        if fallback_tool_steps and len(fallback_tool_steps) != len(normalized_llm_tool_calls):
            raise ValueError("LLM plan does not match deterministic step composition.")
        for index, llm_tool_call in enumerate(normalized_llm_tool_calls):
            if index >= len(fallback_tool_steps):
                break
            fallback_tool_call = fallback_tool_steps[index].tool_call
            if fallback_tool_call is None:
                raise ValueError("Fallback tool step is missing a tool call.")
            if not self._tool_route_is_compatible(
                llm_tool_name=llm_tool_call.tool_name,
                fallback_tool_name=fallback_tool_call.tool_name,
            ):
                raise ValueError("LLM selected a tool that does not match deterministic routing.")
        return Plan(steps=normalized_steps)

    def _tool_route_is_compatible(self, *, llm_tool_name: str, fallback_tool_name: str) -> bool:
        if llm_tool_name == fallback_tool_name:
            return True
        return (
            fallback_tool_name == TRIG_TOOL_NAME
            and llm_tool_name == EXPRESSION_TOOL_NAME
        )

    def _normalize_tool_call(self, tool_call: ToolCall) -> ToolCall:
        if tool_call.tool_name in {ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME}:
            return self._normalize_expression_like_tool_call(tool_call)
        if tool_call.tool_name != TRIG_TOOL_NAME:
            if tool_call.tool_name != VECTOR_TOOL_NAME:
                return tool_call
            return self._normalize_vector_tool_call(tool_call)

        tool_input = dict(tool_call.tool_input)
        value = tool_input.get("value")
        mode = tool_input.get("mode")
        if isinstance(value, str) and isinstance(mode, str):
            resolved_value, resolved_mode = parse_trig_value(value, mode)
            tool_input["value"] = resolved_value
            tool_input["mode"] = resolved_mode
        return ToolCall(tool_name=tool_call.tool_name, tool_input=tool_input)

    def _normalize_expression_like_tool_call(self, tool_call: ToolCall) -> ToolCall:
        tool_input = dict(tool_call.tool_input)
        expression = tool_input.get("expression")
        if isinstance(expression, str):
            tool_input["expression"] = expression.replace("^", "**")
        return ToolCall(tool_name=tool_call.tool_name, tool_input=tool_input)

    def _normalize_vector_tool_call(self, tool_call: ToolCall) -> ToolCall:
        tool_input = dict(tool_call.tool_input)
        operation = tool_input.get("operation")
        if isinstance(operation, str):
            tool_input["operation"] = {
                "norm": "magnitude",
                "normalize": "normalize",
                "multiply_scalar": "scalar_mul",
                "scale": "scalar_mul",
            }.get(operation, operation)
        if "vector" in tool_input and "vectors" not in tool_input:
            vector = tool_input.pop("vector")
            tool_input["vectors"] = [vector]
        return ToolCall(tool_name=tool_call.tool_name, tool_input=tool_input)

    def _tool_input_is_compatible(
        self,
        *,
        tool_name: str,
        tool_input: dict[str, Any],
        available_refs: int,
    ) -> bool:
        if tool_name in {ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME}:
            return set(tool_input) == {"expression"} and isinstance(
                tool_input.get("expression"), str
            )
        if tool_name == EQUATION_TOOL_NAME:
            return set(tool_input) == {"query"} and isinstance(tool_input.get("query"), str)
        if tool_name == TRIG_TOOL_NAME:
            return (
                set(tool_input) == {"function", "value", "mode"}
                and tool_input.get("function") in TRIG_FUNCTIONS
                and isinstance(tool_input.get("value"), int | float)
                and tool_input.get("mode") in {"degrees", "radians"}
            )
        if tool_name == VECTOR_TOOL_NAME:
            allowed_keys = {"operation", "vectors", "scalar"}
            return set(tool_input).issubset(allowed_keys) and isinstance(
                tool_input.get("operation"), str
            ) and self._vector_input_is_compatible(
                tool_input,
                available_refs=available_refs,
            )
        contract = self._tool_contracts.get(tool_name)
        if contract is None:
            return False
        return self._tool_input_matches_contract(
            tool_input,
            contract=contract,
            available_refs=available_refs,
        )

    def _vector_input_is_compatible(
        self,
        tool_input: dict[str, Any],
        *,
        available_refs: int,
    ) -> bool:
        vectors = tool_input.get("vectors")
        if not isinstance(vectors, list):
            return False
        if not all(
            self._is_numeric_vector(vector) or self._is_valid_reference(vector, available_refs)
            for vector in vectors
        ):
            return False
        scalar = tool_input.get("scalar")
        return scalar is None or isinstance(scalar, int | float) or self._is_valid_reference(
            scalar,
            available_refs,
        )

    def _is_numeric_vector(self, value: object) -> bool:
        return isinstance(value, list) and all(
            isinstance(item, int | float) and not isinstance(item, bool) for item in value
        )

    def _is_valid_reference(self, value: object, available_refs: int) -> bool:
        if not isinstance(value, dict) or set(value) != {"$ref"}:
            return False
        reference = value["$ref"]
        if not isinstance(reference, str):
            return False
        match = re.fullmatch(r"step(?P<index>\d+)\.value", reference)
        if match is None:
            return False
        return int(match.group("index")) < available_refs

    def _tool_request_is_semantically_compatible(
        self,
        *,
        user_message: str,
        tool_call: ToolCall,
    ) -> bool:
        normalized_message = user_message.lower()
        if tool_call.tool_name == "mcp.math.square":
            if any(
                phrase in normalized_message
                for phrase in ("square root", "sqrt", "cube root", "cuberoot", "root of")
            ):
                return False
        if tool_call.tool_name == VECTOR_TOOL_NAME:
            operation = tool_call.tool_input.get("operation")
            if operation == "normalize" and "magnitude" in normalized_message:
                return False
            if (
                operation == "normalize"
                and re.search(r"\bnorm\b", normalized_message) is not None
                and "normalize" not in normalized_message
            ):
                return False
            if operation == "magnitude" and "normalize" in normalized_message:
                return False
        return True

    def _tool_input_matches_contract(
        self,
        tool_input: dict[str, Any],
        *,
        contract: ToolContract,
        available_refs: int,
    ) -> bool:
        if not contract.allow_extra and set(tool_input) - set(contract.properties):
            return False
        if any(key not in tool_input for key in contract.required):
            return False
        return all(
            self._field_value_matches_type(
                tool_input[key],
                expected_type=expected_type,
                available_refs=available_refs,
            )
            for key, expected_type in contract.properties.items()
            if key in tool_input
        )

    def _field_value_matches_type(
        self,
        value: object,
        *,
        expected_type: str,
        available_refs: int,
    ) -> bool:
        if self._is_valid_reference(value, available_refs):
            return True
        if expected_type == "str":
            return isinstance(value, str)
        if expected_type == "int":
            return isinstance(value, int) and not isinstance(value, bool)
        if expected_type == "float":
            return isinstance(value, int | float) and not isinstance(value, bool)
        if expected_type == "bool":
            return isinstance(value, bool)
        if expected_type == "list":
            return isinstance(value, list)
        return False
