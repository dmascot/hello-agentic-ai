# Phase 5 LLM as Structured Planner

This document explains what exists in the repository after Phase 5 and why it was introduced.

Phase 5 introduces LLM-based planning without handing execution control to free-form model output. The runtime still executes deterministic tools only. The LLM is allowed to propose a structured plan, and that plan is validated before the runtime trusts it.

## What Phase 5 Includes

Phase 5 introduces:

- an `LLMClient` port
- an `LLMRouter` port
- provider adapters for OpenAI, Anthropic, and Ollama
- an `LLMPlanner` that expects strict JSON
- structured `thought`, `tool`, and `finish` planning steps
- deterministic fallback to `MathPlanner` when LLM output is malformed or unsafe
- configuration-driven planner selection
- planner debug output for raw responses and validated plans
- semantic plan sanitization after JSON validation

Phase 5 still does not implement:

- LLM-based explanation text
- hidden or free-form chain-of-thought execution
- retrieval-aware planning
- memory-aware planning

## Repository Changes

Relevant files introduced in this phase:

- `src/application/ports/llm.py`
- `src/application/ports/llm_router.py`
- `src/adapters/llm/openai.py`
- `src/adapters/llm/anthropic.py`
- `src/adapters/llm/ollama.py`
- `src/adapters/llm/router.py`
- `src/adapters/planners/llm.py`
- `src/adapters/planners/prompts/default.txt`
- `src/infra/planner_factory.py`

Relevant files updated in this phase:

- `src/domain/plan.py`
- `src/application/runtime.py`
- `src/infra/settings.py`
- `src/infra/main.py`
- `src/adapters/tools/trig_support.py`
- `src/adapters/llm/_http.py`

Relevant tests:

- `tests/unit/adapters/llm/test_router.py`
- `tests/unit/adapters/llm/test_http.py`
- `tests/unit/adapters/planners/test_llm.py`
- `tests/unit/application/test_runtime.py`
- `tests/unit/infra/test_planner_factory.py`
- `tests/unit/domain/test_plan.py`

## Planner Selection

Planner choice is now configuration-driven.

`build_planner(settings)` in `src/infra/planner_factory.py` decides which planner to construct:

- `llm_provider = none` -> `MathPlanner`
- `llm_provider = openai` -> `LLMPlanner` backed by `OpenAIClient` if an API key is present
- `llm_provider = anthropic` -> `LLMPlanner` backed by `AnthropicClient` if an API key is present
- `llm_provider = ollama` -> `LLMPlanner` backed by `OllamaClient`

If the selected provider cannot be configured safely, the factory falls back to `MathPlanner`.

Why this matters:

- planner choice is outside the planner implementation itself
- provider routing is not hardcoded in the runtime
- deterministic planning remains the safe default

## Structured Plan Schema

Phase 5 extends `PlanStep.kind` to support:

- `thought`
- `tool`
- `finish`

`thought` is not executable. It is just structured planning metadata.

The runtime records thought steps as observations and then continues to the next step.

Why this matters:

- the system can preserve the ReAct-style shape of planning
- only explicit tool calls remain executable
- the runtime never trusts arbitrary prose as an action

## LLM Planner

`LLMPlanner` expects a strict JSON object with a top-level `steps` array.

Each step must validate against a Pydantic schema before it is converted into domain plan steps.

Validation rules include:

- only `thought`, `tool`, and `finish` kinds are accepted
- `tool` steps must include `tool_name` and `tool_input`
- `finish` steps must include `final_message`
- tool names must be in the allowlist
- total step count must not exceed `max_steps`
- the plan must contain at least one tool step

After JSON validation, Phase 5 also applies semantic sanitizer rules:

- the LLM plan must contain exactly one executable tool step
- the selected tool must be compatible with deterministic routing
- `math.expression` is allowed as a safe alternate to standalone `math.trig`
- tool input must match the selected tool schema
- symbolic trig inputs such as `pi/2` and `2pi` can be normalized into the executable `math.trig` schema
- vector payloads are checked against the list-based `vectors` contract

Why this matters:

- malformed JSON cannot execute unchecked
- disallowed tools are rejected before runtime execution
- plan shape is bounded and machine-validated

## Deterministic Fallback

If the LLM planner path fails for any of these reasons:

- malformed JSON
- schema validation failure
- disallowed tool selection
- provider/runtime error
- semantic plan mismatch

then `LLMPlanner` falls back to the existing deterministic `MathPlanner`.

If deterministic fallback parsing itself raises, `LLMPlanner` now degrades to a safe finish-only plan instead of crashing.

That means the system degrades safely instead of failing open.

This is the core Phase 5 safety property.

## Provider Adapters

Three provider adapters now exist behind the same `LLMClient` interface:

- `OpenAIClient`
- `AnthropicClient`
- `OllamaClient`

All of them implement:

- `complete_json(system_prompt=..., user_prompt=...) -> str`

The adapters are intentionally thin:

- they translate prompts into provider-specific HTTP payloads
- they return raw JSON text content back to `LLMPlanner`
- they do not decide plan validity themselves

Why this matters:

- provider-specific HTTP details stay out of the planner
- provider choice can change without changing planner logic
- the planner owns validation and fallback, not the provider adapters

The shared HTTP layer now also wraps provider timeouts as runtime errors so the planner can fall back safely instead of crashing.

## Runtime Interaction

The runtime did not become LLM-specific.

It still executes `Plan` objects the same way as before.

The only runtime extension needed for Phase 5 was support for `thought` steps:

- runtime records a `thought` observation
- no tool is executed for that step
- execution continues to the next plan step

This keeps the runtime generic and preserves the clean architecture boundary.

One additional runtime hardening was added during this phase:

- when execution actually happens, the runtime prefers the reflector's final message over placeholder planner finish text such as `done`

## Settings

Phase 5 adds LLM-related settings:

- `llm_provider`
- `llm_model`
- `llm_base_url`
- `llm_api_key`
- `llm_timeout_seconds`
- `llm_debug`
- `llm_prompt_name`

The defaults are safe:

- `llm_provider = none`

So the application stays deterministic unless the operator explicitly opts into an LLM-backed planner.

When `llm_debug = true`, the CLI prints:

- planner status
- the raw LLM response
- the validated plan when the LLM path succeeds
- the fallback error when the LLM path is rejected

Phase 5 now stores the planner system prompt as a text template file.

Current behavior:

- prompts live under `src/adapters/planners/prompts/`
- `llm_prompt_name` selects `<name>.txt`
- the default prompt is `default.txt`
- dynamic values such as allowlisted tools and `max_steps` are interpolated at runtime

This keeps prompt versioning simple and makes it possible to test prompt variants by file name without changing code.

This is intentionally only a prompt source choice. The planner and explainer should remain compatible with future prompt sources, such as a database-backed prompt store, without changing their core responsibilities.

## Testing

Phase 5 adds tests for:

- router behavior
- HTTP timeout wrapping
- valid structured LLM plans
- malformed JSON fallback
- disallowed-tool fallback
- multi-tool plan rejection
- schema-valid but semantically invalid plan fallback
- symbolic trig normalization for `math.trig`
- safe alternate routing through `math.expression`
- runtime execution of normalized LLM trig plans
- planner-factory provider selection
- thought-step support in the domain plan model

These tests focus on safety and planner behavior rather than live provider integration.

Live provider checks are still better treated as optional smoke tests than as default unit tests.

## Summary

After Phase 5, the repository has:

- a provider-agnostic LLM planning interface
- structured JSON plan validation
- semantic plan sanitization and tool-input normalization
- non-executable `thought` steps
- configuration-driven planner selection
- deterministic fallback when LLM planning fails
- optional planner debug visibility at the CLI

Phase 4 made runtime retries explicit and bounded. Phase 5 introduces LLM planning without giving up deterministic execution safety.
