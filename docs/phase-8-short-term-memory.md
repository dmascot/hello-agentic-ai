# Phase 8 Short-Term Memory

This document explains what exists in the repository after Phase 8 and where the session-memory boundary currently sits.

Phase 8 adds explicit in-process session state for follow-up questions.

## What Phase 8 Includes

Phase 8 introduces:

- a typed `AgentState`
- explicit state flow through runtime, planner, reflector, and result
- bounded in-session memory
- deterministic follow-up handling for selected trig and vector flows

Phase 8 does not introduce:

- persistence across process restarts
- hidden globals or singleton session state
- broad natural-language memory interpretation for every request

## AgentState

Short-term memory lives in:

- [`src/domain/agent_state.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/domain/agent_state.py)

The state stores:

- recent questions
- recent successful tool results
- last answer
- last tool name and input
- last value
- user preferences, such as preferred trig mode

The state is bounded by a configured capacity and stays in-process only for this phase.

## Runtime Behavior

`AgentRuntime.run(...)` now accepts optional session state and returns updated state in `AgentResult`.

That means callers can do:

1. solve a question
2. keep the returned `result.state`
3. pass that state into a follow-up call

This keeps session memory explicit and testable instead of hiding it in runtime internals.

## CLI Session Mode

Phase 8 now exposes short-term memory through the CLI as well.

Use:

```bash
uv run python -m infra.main --session
```

or:

```bash
uv run python -m infra.main --session --explain
```

You can also seed the first turn directly:

```bash
uv run python -m infra.main --session "sin(pi/2)"
```

Then continue with follow-ups at the `math> ` prompt, for example:

- `now do it in degrees`
- `show me the norm too`
- `scale it by 2`

Exit with:

- `quit`
- `exit`
- or `Ctrl-D`

## Planner Behavior

`MathPlanner` now consumes `AgentState` for a few concrete follow-up patterns.

Supported examples:

- trig mode follow-up:
  - previous: `sin(pi/2)`
  - follow-up: `now do it in degrees`

- vector follow-up:
  - previous result is a vector
  - follow-up: `show me the norm too` for magnitude
  - follow-up: `normalize it`
  - follow-up: `scale it by 2`

The planner also uses remembered angle-mode preference for numeric standalone trig input when no explicit mode is given.

## LLM Planner Behavior

`LLMPlanner` now receives a compact state summary in its planning prompt input:

- recent questions
- last answer
- last tool name and input
- last value
- preferences
- recent tool results

This does not make planning unbounded. The state summary is trimmed and bounded before being sent.

## Configuration

Bounded short-term memory is controlled by:

- `MATH_TUTOR_SESSION_MEMORY_SIZE`

This sets how many recent questions and successful tool snapshots are retained in `AgentState`.

## Tests

Phase 8 adds coverage for:

- state propagation through runtime
- bounded state growth
- trig follow-up mode changes
- vector follow-up planning from previous results

## Known Limitations

Current Phase 8 boundaries:

- CLI usage is still single-shot by default unless `--session` is enabled
- follow-up handling is pattern-based, not a general conversational memory engine
- only selected follow-up behaviors are implemented deterministically
- long-term persistence belongs to the next phase

## Summary

After Phase 8, the repository supports explicit, bounded short-term memory within a session, allowing follow-up planning without introducing hidden global state or long-term persistence yet.
