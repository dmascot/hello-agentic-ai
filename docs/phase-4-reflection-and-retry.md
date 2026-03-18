# Phase 4 Reflection and Retry

This document explains what exists in the repository after Phase 4 and why it was introduced.

Phase 4 keeps the deterministic math capabilities from earlier phases, but adds bounded retry behavior to the runtime. The key change is that failures now produce machine-usable retry signals, and the runtime can re-plan and re-run when the retry policy allows it.

## What Phase 4 Includes

Phase 4 introduces:

- a real retry policy object
- attempt-aware runtime execution
- retry reasons emitted by reflection
- planner re-entry with observation history after retryable failures
- tests for successful retry and terminal retry exhaustion

Phase 4 still does not implement:

- LLM-based planning
- background recovery
- unbounded retries
- remote or asynchronous queue-based retry workflows

## Repository Changes

Relevant files updated in this phase:

- `src/application/policies/retry.py`
- `src/application/runtime.py`
- `src/adapters/reflectors/math_result.py`
- `src/adapters/planners/math.py`
- `src/infra/main.py`

Relevant tests:

- `tests/unit/application/policies/test_retry.py`
- `tests/unit/application/test_runtime.py`
- `tests/unit/adapters/reflectors/test_math_result.py`
- `tests/integration/test_runtime_arithmetic.py`

## Retry Policy

`RetryPolicy` now owns bounded retry rules.

Current fields:

- `max_retries`
- `retryable_reasons`

Current retryable reasons:

- `invalid_result`
- `missing_observation`
- `unexpected_observation`
- `planner_invalid_plan`

Why this matters:

- retry decisions are no longer ad hoc runtime conditionals
- the retry budget is explicit
- policy can evolve later without rewriting the runtime loop

## Runtime Changes

`AgentRuntime` now executes in attempts instead of a single linear pass.

For each attempt it:

- records `attempt_started`
- asks the planner for a plan using the full observation history
- executes tool steps
- records tool or planner observations with the current attempt number
- asks the reflector for the result of the current attempt
- retries only if:
  - the reflection marks the failure as retryable
  - the retry policy still has budget

If a retry is triggered, the runtime appends a `retry_requested` observation and calls the planner again.

This preserves the core runtime shape while making retries observable and bounded.

## Reflection Output

`MathResultReflector` now returns more than just success or failure text.

Failure reflections include:

- `category`
- `code`
- `reason`
- `retryable`
- `final_message`

Examples of stable reasons:

- `tool_failed`
- `invalid_result`
- `planner_invalid_plan`
- `missing_observation`
- `unexpected_observation`

Why this matters:

- the runtime can decide whether retry is allowed without hardcoding tool-specific logic
- tests can assert on stable machine-usable failure semantics
- future planners can inspect retry history and react differently

## Planner Interaction

`MathPlanner` still remains deterministic, but it now sees retry history through the observation list.

Current behavior:

- when the last observation is `retry_requested`, the planner changes its rationale string to indicate a retry path
- the runtime calls the planner again for each retry attempt

Why this counts as re-planning:

- the planner is re-entered on each retry
- the planner receives structured history showing that a retry occurred
- later phases can make stronger use of that history without changing the runtime contract again

## Observation Model

Phase 4 makes attempt flow explicit in observations.

New observation events used by the runtime:

- `attempt_started`
- `retry_requested`
- `planner_error`
- `tool_result`

Tool-result observations now include:

- `attempt`
- `tool_name`
- `tool_input`
- `ok`
- `value`
- `error`
- `category`
- `code`
- `details`
- `retryable`

Why this matters:

- retry behavior is visible after the run
- attempt-level debugging becomes straightforward
- future telemetry can map closely to the same execution model

## Planner-Invalid-Plan Handling

Before Phase 4, an invalid planner step such as a `tool` step without a `tool_call` raised an exception directly.

Now the runtime records:

- a `planner_error` observation

and the reflector turns that into a structured failure:

- `code = planner_invalid_plan`
- `reason = planner_invalid_plan`
- `retryable = True`

This means invalid plans can be handled as controlled runtime failures instead of uncaught exceptions.

## Settings and Wiring

`src/infra/main.py` now wires `RetryPolicy(max_retries=settings.max_retries)` into the runtime.

That means `Settings.max_retries` is no longer just configuration scaffolding. It actively controls runtime retry behavior.

## Testing

Phase 4 adds tests for:

- retry-policy behavior
- runtime successful retry
- runtime retry exhaustion
- planner-invalid-plan handling
- reflection reason and retryability fields

This keeps retry behavior explicit and regression-safe.

## Summary

After Phase 4, the repository has:

- bounded retries
- stable retry reasons
- attempt-aware observations
- planner re-entry on retry
- structured handling for retryable and non-retryable failures

Phase 3 made deterministic math expressions richer. Phase 4 makes the runtime more resilient without introducing any LLM dependency or hiding retry behavior behind uncontrolled loops.
