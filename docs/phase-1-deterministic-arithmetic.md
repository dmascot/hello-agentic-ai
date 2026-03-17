# Phase 1 Deterministic Arithmetic Agent

This document explains what exists in the repository after Phase 1 and why it was introduced.

Phase 1 turns the Phase 0 skeleton into a working arithmetic agent. The architecture stays the same. What changes is that the first real execution path now exists end to end.

## What Phase 1 Includes

Phase 1 introduces:

- a deterministic arithmetic planner
- a safe arithmetic tool
- a tool registry for dispatch
- a runtime that executes `plan -> act -> observe -> reflect -> finish`
- an arithmetic result reflector
- a CLI entrypoint that runs the agent and prints the final result
- unit and integration tests for the arithmetic path

Phase 1 still does not implement:

- LLM-based planning or explanation
- retrieval or memory
- MCP-based tool access
- HTTP or API delivery
- multi-step adaptive planning beyond the fixed arithmetic flow

## Repository Additions

Phase 1 fills in the modules that were placeholders in Phase 0.

Relevant files:

- `src/adapters/tools/arithmetic.py`
- `src/adapters/tools/executor.py`
- `src/adapters/tools/registry.py`
- `src/adapters/planners/arithmetic.py`
- `src/adapters/reflectors/arithmetic_result.py`
- `src/application/runtime.py`
- `src/infra/main.py`

Relevant tests:

- `tests/unit/adapters/tools/test_arithmetic.py`
- `tests/unit/adapters/tools/test_executor.py`
- `tests/unit/adapters/tools/test_registry.py`
- `tests/unit/adapters/planners/test_arithmetic.py`
- `tests/unit/adapters/reflectors/test_arithmetic_result.py`
- `tests/unit/application/test_runtime.py`
- `tests/integration/test_runtime_arithmetic.py`

## Execution Flow

The Phase 1 execution path is now real:

- CLI reads the user message
- `AgentRuntime` asks `ArithmeticPlanner` for a plan
- the planner emits one `tool` step for `math.arithmetic` and one `finish` step
- `LocalToolExecutor` asks `ToolRegistry` for the whitelisted tool and dispatches the call
- the runtime stores the tool output as a `tool_result` observation
- `ArithmeticResultReflector` validates the observation and produces the final message
- the CLI prints the final message

This keeps the system aligned with the canonical flow from the implementation plan:

- `question -> planner -> tool actions -> observations -> reflector -> answer`

## Arithmetic Tool

The first concrete tool is `math.arithmetic`.

What it does:

- accepts one input field: `expression`
- validates the payload with `pydantic`
- trims surrounding whitespace
- rejects unsupported characters
- parses the expression with Python `ast` in `eval` mode
- evaluates only a restricted set of nodes and operators

Supported operators:

- `+`
- `-`
- `*`
- `/`
- `**`
- unary `+`
- unary `-`
- parentheses

Rejected behavior:

- names such as `x`
- imports
- function calls
- attribute access
- boolean values
- arbitrary Python syntax

Why this matters:

- correctness is deterministic
- the tool is safe by construction instead of relying on `eval`
- failure cases become structured validation errors instead of crashes

## Planner

`ArithmeticPlanner` is intentionally simple.

What it does:

- takes the raw user message
- packages it into a `ToolCall` for `math.arithmetic`
- returns a `Plan` with:
  - one `tool` step
  - one `finish` step

Why it is intentionally limited:

- Phase 1 is about establishing the runtime loop, not advanced planning
- a deterministic planner makes runtime behavior easy to test and reason about
- later phases can replace or extend the planner without changing the surrounding orchestration

## Runtime

`AgentRuntime` now performs the first real application orchestration.

What it does:

- requests a plan from the planner
- executes tool steps through the `ToolExecutor` port
- records `Observation` objects for tool results
- passes observations to the reflector
- returns an `AgentResult` with:
  - `final_message`
  - `observations`
  - `reflection`

Why this is important:

- the orchestration logic now lives in the application layer instead of the CLI
- adapters remain behind ports
- the same runtime can later be reused by other entrypoints such as an API

## Reflector

`ArithmeticResultReflector` is responsible for validating tool output and deciding what should be returned to the user.

Success path:

- confirms the latest observation is a `tool_result`
- confirms the tool succeeded
- confirms the returned value is numeric
- formats the numeric result into the final user-facing message

Failure path:

- returns a structured error reflection when the tool failed
- returns internal error reflections if observations are missing or malformed

Why this layer exists separately:

- the runtime should coordinate, not interpret every tool-specific result itself
- it keeps domain-specific completion rules outside the CLI and outside the raw tool

## Tool Registry

`ToolRegistry` is responsible only for registration and lookup.

What it does:

- stores tools by `name`
- returns a tool for a known name
- acts as the whitelist of allowed tools

Why it matters now:

- it makes the allowed tool set explicit
- it separates registration from execution behavior
- later phases can keep the same registry while changing execution strategies

## Tool Executor

`LocalToolExecutor` is the first concrete implementation of the `ToolExecutor` port.

What it does:

- receives a tool name and input from the runtime
- resolves the tool through `ToolRegistry`
- runs the tool if it is registered
- returns a structured error if the requested tool is unknown

Why it matters now:

- the runtime depends on a generic execution port, not on direct tool instances
- the execution responsibility is now separate from registration
- the naming matches the actual behavior more accurately

## CLI

`src/infra/main.py` is now a real executable entrypoint instead of a placeholder.

What it does:

- loads settings
- configures logging
- parses CLI arguments
- wires planner, reflector, runtime, and tool registry
- runs the runtime with `asyncio.run`
- prints the final result

Current behavior example:

```bash
uv run python -m infra.main "2 + 2 * 3"
```

Expected output:

```text
8
```

## Error Handling

Phase 1 introduces structured failure handling for invalid arithmetic input.

Examples of invalid input:

- unsupported characters
- invalid syntax
- division by zero
- unknown tool names

Current error style:

- tools return `ToolResult(ok=False, ...)`
- error metadata includes a category and code
- the reflector turns that into a final user-facing message

This keeps the runtime stable even when the input is invalid.

## Testing

Phase 1 expands the test suite beyond scaffolding.

Coverage now includes:

- arithmetic tool success
- arithmetic tool validation failures
- registry dispatch behavior
- deterministic planner output
- reflector success and failure handling
- runtime orchestration
- end-to-end arithmetic execution

Why the tests are organized this way:

- `tests/unit/` mirrors `src/`
- each source module has a matching unit test module
- integration tests verify the real execution path across layers

## What Phase 1 Does Not Try To Solve

Phase 1 is intentionally narrow.

It does not try to:

- understand natural language beyond passing the input expression through
- explain the reasoning in prose
- handle symbolic algebra
- support variables, functions, or advanced math syntax
- choose among multiple tools dynamically

That limitation is intentional because the goal of this phase is to prove the architecture with one safe, deterministic capability.

## Summary

After Phase 1, the repository has:

- a working runtime loop
- one real tool
- one real planner
- one real reflector
- a usable CLI
- tests that cover the deterministic arithmetic path

Phase 0 established the boundaries. Phase 1 proves those boundaries can support a real agent behavior without changing the architecture.
