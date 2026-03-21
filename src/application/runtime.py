import re
import time
import uuid

from application.policies.retry import RetryPolicy
from application.ports.memory_store import MemoryStore
from application.ports.planner import Planner
from application.ports.reflector import Reflector
from application.ports.runtime import AgentResult
from application.ports.telemetry import Telemetry
from application.ports.tool_executor import ToolExecutor
from domain.agent_state import AgentState, ToolSnapshot
from domain.goal import Goal
from domain.observation import Observation


class AgentRuntime:
    def __init__(
        self,
        *,
        planner: Planner,
        reflector: Reflector,
        tools: ToolExecutor,
        retry_policy: RetryPolicy | None = None,
        state_capacity: int = 4,
        memory_store: MemoryStore | None = None,
        memory_retrieval_limit: int = 3,
        telemetry: Telemetry | None = None,
    ) -> None:
        self._planner = planner
        self._reflector = reflector
        self._tools = tools
        self._retry_policy = retry_policy or RetryPolicy()
        self._state_capacity = state_capacity
        self._memory_store = memory_store
        self._memory_retrieval_limit = memory_retrieval_limit
        self._telemetry = telemetry

    async def run(
        self,
        *,
        goal: Goal,
        user_message: str,
        state: AgentState | None = None,
        memory_namespace: str | None = None,
    ) -> AgentResult:
        run_id = str(uuid.uuid4())
        started_at = time.perf_counter()
        if self._telemetry is not None:
            self._telemetry.bind_run(run_id=run_id)
            self._telemetry.event(
                "run_started",
                status="started",
                attempt=1,
            )
        observations: list[Observation] = []
        attempt = 1
        working_state = self._append_question(state or AgentState(), user_message)
        if self._memory_store is not None and memory_namespace is not None:
            working_state = await self._hydrate_state_from_memory(
                working_state,
                user_message=user_message,
                memory_namespace=memory_namespace,
            )
            if self._telemetry is not None and working_state.memory_hits:
                self._telemetry.event(
                    "memory_loaded",
                    status="success",
                    memory_hit_count=len(working_state.memory_hits),
                )

        while True:
            observations.append(Observation(event="attempt_started", data={"attempt": attempt}))
            attempt_observations: list[Observation] = []
            tool_results_in_attempt: list[Observation] = []
            plan = await self._planner.create_plan(
                goal,
                user_message,
                observations,
                working_state,
            )
            planning_metadata = getattr(self._planner, "planning_metadata", None)
            if callable(planning_metadata):
                metadata = dict(planning_metadata())
                metadata["attempt"] = attempt
                planner_observation = Observation(event="planner_decision", data=metadata)
                observations.append(planner_observation)
                attempt_observations.append(planner_observation)
                if self._telemetry is not None:
                    self._telemetry.event(
                        "planner_decision",
                        attempt=attempt,
                        status="fallback" if metadata.get("fallback") else "success",
                        planner=str(metadata.get("planner", "unknown")),
                        fallback=bool(metadata.get("fallback", False)),
                    )
            finish_message: str | None = None

            for step in plan.steps:
                if step.kind == "thought":
                    thought_observation = Observation(
                        event="thought",
                        data={"attempt": attempt, "rationale": step.rationale},
                    )
                    observations.append(thought_observation)
                    attempt_observations.append(thought_observation)
                    continue

                if step.kind == "tool":
                    if step.tool_call is None:
                        planner_observation = Observation(
                            event="planner_error",
                            data={
                                "attempt": attempt,
                                "category": "planner_error",
                                "code": "planner_invalid_plan",
                                "error": "Tool steps must include a tool call.",
                            },
                        )
                        observations.append(planner_observation)
                        attempt_observations.append(planner_observation)
                        break
                    try:
                        resolved_tool_input = self._resolve_tool_input(
                            step.tool_call.tool_input,
                            tool_results_in_attempt,
                        )
                    except ValueError as exc:
                        planner_observation = Observation(
                            event="planner_error",
                            data={
                                "attempt": attempt,
                                "category": "planner_error",
                                "code": "invalid_intermediate_reference",
                                "error": str(exc),
                            },
                        )
                        observations.append(planner_observation)
                        attempt_observations.append(planner_observation)
                        break

                    tool_started_at = time.perf_counter()
                    result = await self._tools.run(
                        step.tool_call.tool_name,
                        resolved_tool_input,
                    )
                    tool_latency_ms = round((time.perf_counter() - tool_started_at) * 1000, 3)
                    tool_observation = Observation(
                        event="tool_result",
                        data={
                            "attempt": attempt,
                            "tool_name": step.tool_call.tool_name,
                            "tool_input": resolved_tool_input,
                            "planned_tool_input": step.tool_call.tool_input,
                            "ok": result.ok,
                            "value": result.data.get("value"),
                            "error": result.error,
                            "category": result.data.get("category"),
                            "code": result.data.get("code"),
                            "details": result.data.get("details", {}),
                            "retryable": result.data.get("retryable", False),
                        },
                    )
                    observations.append(tool_observation)
                    attempt_observations.append(tool_observation)
                    tool_results_in_attempt.append(tool_observation)
                    if self._telemetry is not None:
                        self._telemetry.event(
                            "tool_result",
                            attempt=attempt,
                            tool=step.tool_call.tool_name,
                            status="success" if result.ok else "error",
                            latency_ms=tool_latency_ms,
                        )
                    if result.ok:
                        working_state = self._record_tool_result(
                            working_state,
                            tool_name=step.tool_call.tool_name,
                            tool_input=resolved_tool_input,
                            value=result.data.get("value"),
                        )
                    if not result.ok:
                        break
                    continue

                if step.kind == "finish":
                    finish_message = step.final_message
                    break

            has_executable_observation = any(
                observation.event in {"tool_result", "planner_error"}
                for observation in attempt_observations
            )
            if not has_executable_observation and finish_message is not None:
                reflection = {
                    "status": "error",
                    "category": "validation_error",
                    "code": step.rationale or "unsupported_request",
                    "reason": "unsupported_request",
                    "retryable": False,
                    "final_message": finish_message,
                }
                return AgentResult(
                    final_message=finish_message,
                    observations=observations,
                    reflection=reflection,
                    state=self._finalize_state(working_state, finish_message),
                )

            reflection = await self._reflector.reflect(
                goal,
                attempt_observations or observations,
                working_state,
            )
            final_message = str(reflection["final_message"])
            if reflection.get("status") == "success":
                final_state = self._finalize_state(working_state, final_message)
                await self._persist_memory(
                    final_state,
                    user_message=user_message,
                    final_message=final_message,
                    memory_namespace=memory_namespace,
                )
                self._emit_run_finished(
                    attempt=attempt,
                    status="success",
                    started_at=started_at,
                )
                return AgentResult(
                    final_message=final_message,
                    observations=observations,
                    reflection=reflection,
                    state=final_state,
                )

            if not self._retry_policy.allows_retry(
                reason=reflection.get("reason"),
                attempt=attempt,
            ):
                self._emit_run_finished(
                    attempt=attempt,
                    status="error",
                    started_at=started_at,
                )
                return AgentResult(
                    final_message=final_message,
                    observations=observations,
                    reflection=reflection,
                    state=self._finalize_state(working_state, final_message),
                )

            observations.append(
                Observation(
                    event="retry_requested",
                    data={
                        "attempt": attempt,
                        "reason": reflection.get("reason"),
                        "code": reflection.get("code"),
                    },
                )
            )
            if self._telemetry is not None:
                self._telemetry.event(
                    "retry_requested",
                    attempt=attempt,
                    status="retry",
                    reason=reflection.get("reason"),
                )
            attempt += 1

    def _emit_run_finished(self, *, attempt: int, status: str, started_at: float) -> None:
        if self._telemetry is None:
            return
        self._telemetry.event(
            "run_finished",
            attempt=attempt,
            status=status,
            latency_ms=round((time.perf_counter() - started_at) * 1000, 3),
        )

    def _resolve_tool_input(
        self,
        tool_input: dict,
        tool_results_in_attempt: list[Observation],
    ) -> dict:
        resolved = self._resolve_value(tool_input, tool_results_in_attempt)
        if not isinstance(resolved, dict):
            raise ValueError("Resolved tool input must remain an object.")
        return resolved

    def _resolve_value(self, value: object, tool_results_in_attempt: list[Observation]) -> object:
        if isinstance(value, dict):
            if set(value) == {"$ref"} and isinstance(value["$ref"], str):
                return self._resolve_reference(value["$ref"], tool_results_in_attempt)
            return {
                key: self._resolve_value(item, tool_results_in_attempt)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [self._resolve_value(item, tool_results_in_attempt) for item in value]
        return value

    def _resolve_reference(
        self,
        reference: str,
        tool_results_in_attempt: list[Observation],
    ) -> object:
        match = re.fullmatch(r"step(?P<index>\d+)\.value", reference)
        if match is None:
            raise ValueError("Intermediate reference must look like `step0.value`.")
        index = int(match.group("index"))
        if index >= len(tool_results_in_attempt):
            raise ValueError(f"Intermediate reference `{reference}` is not available yet.")
        return tool_results_in_attempt[index].data.get("value")

    def _append_question(self, state: AgentState, user_message: str) -> AgentState:
        return AgentState(
            recent_questions=(state.recent_questions + [user_message])[-self._state_capacity :],
            recent_tool_results=list(state.recent_tool_results),
            memory_hits=list(state.memory_hits),
            last_answer=state.last_answer,
            last_tool_name=state.last_tool_name,
            last_tool_input=state.last_tool_input,
            last_value=state.last_value,
            preferences=dict(state.preferences),
        )

    def _record_tool_result(
        self,
        state: AgentState,
        *,
        tool_name: str,
        tool_input: dict,
        value: object,
    ) -> AgentState:
        preferences = dict(state.preferences)
        if tool_name == "math.trig" and tool_input.get("mode") in {"degrees", "radians"}:
            preferences["angle_mode"] = str(tool_input["mode"])
        snapshots = list(state.recent_tool_results)
        snapshots.append(
            ToolSnapshot(
                tool_name=tool_name,
                tool_input=tool_input,
                value=value,
            )
        )
        return AgentState(
            recent_questions=list(state.recent_questions),
            recent_tool_results=snapshots[-self._state_capacity :],
            memory_hits=list(state.memory_hits),
            last_answer=state.last_answer,
            last_tool_name=tool_name,
            last_tool_input=tool_input,
            last_value=value,
            preferences=preferences,
        )

    def _finalize_state(self, state: AgentState, final_message: str) -> AgentState:
        return AgentState(
            recent_questions=list(state.recent_questions),
            recent_tool_results=list(state.recent_tool_results),
            memory_hits=list(state.memory_hits),
            last_answer=final_message,
            last_tool_name=state.last_tool_name,
            last_tool_input=state.last_tool_input,
            last_value=state.last_value,
            preferences=dict(state.preferences),
        )

    async def _hydrate_state_from_memory(
        self,
        state: AgentState,
        *,
        user_message: str,
        memory_namespace: str,
    ) -> AgentState:
        preferences = await self._memory_store.load_preferences(namespace=memory_namespace)
        memory_hits = await self._memory_store.search_records(
            namespace=memory_namespace,
            query=user_message,
            limit=self._memory_retrieval_limit,
        )
        merged_preferences = dict(preferences)
        merged_preferences.update(state.preferences)
        return AgentState(
            recent_questions=list(state.recent_questions),
            recent_tool_results=list(state.recent_tool_results),
            memory_hits=memory_hits,
            last_answer=state.last_answer,
            last_tool_name=state.last_tool_name,
            last_tool_input=state.last_tool_input,
            last_value=state.last_value,
            preferences=merged_preferences,
        )

    async def _persist_memory(
        self,
        state: AgentState,
        *,
        user_message: str,
        final_message: str,
        memory_namespace: str | None,
    ) -> None:
        if self._memory_store is None or memory_namespace is None:
            return
        for key, value in state.preferences.items():
            await self._memory_store.save_preference(
                namespace=memory_namespace,
                key=key,
                value=value,
            )
        if state.last_tool_name is None or state.last_tool_input is None:
            return
        await self._memory_store.save_example(
            namespace=memory_namespace,
            question=user_message,
            final_answer=final_message,
            tool_name=state.last_tool_name,
            tool_input=state.last_tool_input,
            value=state.last_value,
        )
