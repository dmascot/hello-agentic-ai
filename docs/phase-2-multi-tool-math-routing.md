# Phase 2 Multi-Tool Math Routing

This document explains what exists in the repository after Phase 2 and why it was introduced.

Phase 2 keeps the deterministic architecture from Phase 1, but expands the agent from one tool to a small routed toolset. The system can now choose among arithmetic, trigonometric, and vector operations without introducing any LLM dependency.

## What Phase 2 Includes

Phase 2 introduces:

- a multi-tool deterministic planner
- a trigonometric tool with explicit angle mode
- a vector tool with operation-specific validation
- a reflector that handles both scalar and vector outputs
- stable unsupported-request handling
- tests for routing, trig validation, vector shape validation, and end-to-end execution

Phase 2 still does not implement:

- retry and re-planning
- LLM-based planning
- retrieval or memory
- MCP-based tool access
- HTTP or API delivery

## Repository Additions

Relevant files introduced in this phase:

- `src/adapters/tools/trig.py`
- `src/adapters/tools/vector.py`
- `src/adapters/planners/math.py`
- `src/adapters/reflectors/math_result.py`

Relevant files updated in this phase:

- `src/infra/main.py`
- `src/application/runtime.py`
- `src/adapters/tools/registry.py`
- `src/adapters/tools/executor.py`
- `src/domain/tool.py`

Relevant tests:

- `tests/unit/adapters/tools/test_trig.py`
- `tests/unit/adapters/tools/test_vector.py`
- `tests/unit/adapters/planners/test_math.py`
- `tests/unit/adapters/reflectors/test_math_result.py`
- `tests/integration/test_runtime_arithmetic.py`

## Execution Flow

The runtime flow is still:

- planner creates a plan
- executor runs tools
- runtime records observations
- reflector validates the latest observation
- runtime returns the final message

What changed in Phase 2 is the planner and tool set:

- arithmetic requests route to `math.arithmetic`
- trig requests route to `math.trig`
- vector requests route to `math.vector`
- unsupported requests return a stable validation-style response without invoking a tool

## Planner

`MathPlanner` is the deterministic router for Phase 2.

What it does:

- recognizes arithmetic expressions using a restricted character pattern
- recognizes trig requests such as `sin(90 degrees)` or `cos 1.57 radians`
- recognizes vector commands such as:
  - `vector add [1, 2] [3, 4]`
  - `vector dot [1, 2] [3, 4]`
  - `vector norm [3, 4]`
  - `vector scalar_mul 2 [1, 2]`
- parses vector literals with `ast.literal_eval`
- returns a single `tool` step plus a `finish` step for supported requests
- returns a single `finish` step with a stable error message for unsupported or malformed requests

Why this matters:

- routing logic now lives in the planner instead of being embedded in the CLI
- intent detection is deterministic and testable
- invalid requests fail before they reach the wrong tool

## Trig Tool

`TrigTool` handles:

- `sin`
- `cos`
- `tan`

Input requirements:

- `function`
- `value`
- `mode`

Mode must be explicit:

- `degrees`
- `radians`

Why the explicit mode matters:

- trig input is otherwise ambiguous
- the planner can enforce a stable format
- the tool can validate the request independently of the planner

Successful output includes:

- the function
- the original input value
- the mode
- the computed `value`
- `value_kind = "scalar"`

## Vector Tool

`VectorTool` handles four operations:

- `add`
- `dot`
- `normalize`
- `magnitude`
- `scalar_mul`

User-facing aliases:

- `norm` routes to `normalize`

Input shape:

- `operation`
- `vectors`
- optional `scalar`

Examples:

- `{"operation": "add", "vectors": [[1, 2], [3, 4]]}`
- `{"operation": "add", "vectors": [[1, 2], [3, 4], [5, 6]]}`
- `{"operation": "dot", "vectors": [[1, 2], [3, 4]]}`
- `{"operation": "normalize", "vectors": [[3, 4]]}`
- `{"operation": "magnitude", "vectors": [[3, 4]]}`
- `{"operation": "scalar_mul", "vectors": [[1, 2]], "scalar": 2}`

Validation rules include:

- vectors must be non-empty
- vector items must be numeric
- `add` requires at least two vectors
- `dot` requires exactly two vectors
- vector dimensions must match for `add` and `dot`
- `normalize` requires exactly one vector and rejects the zero vector
- `magnitude` requires exactly one vector
- `scalar_mul` requires one vector and one scalar

Successful output includes:

- the operation
- the computed `value`
- `value_kind`, which is either `scalar` or `vector`

Why this matters:

- the tool owns domain-specific validation for vector shapes
- the contract can scale beyond exactly two input vectors
- shape mismatch errors are returned as structured validation failures
- the runtime does not need vector-specific branching

## Reflector

`MathResultReflector` replaces the arithmetic-only reflector from Phase 1.

What it validates:

- the latest observation exists
- the latest observation is a tool result
- failed tools become structured errors
- successful tool outputs contain either:
  - a scalar numeric value
  - a vector list of numeric values

Formatting behavior:

- scalar results are formatted like `8` or `0.5`
- vector results are formatted like `[4, 6]`

Why this matters:

- the runtime stays generic
- output formatting remains centralized
- new tool families can still plug into the same reflection boundary as long as they return a valid result shape

## Runtime Change

The runtime has one important new behavior in Phase 2:

- if the planner returns a `finish` step immediately with a final message and no observations exist yet, the runtime returns a stable validation-style error result directly

Why this was added:

- unsupported requests are planner failures, not tool failures
- the system still needs a predictable end-user response
- this preserves the runtime contract without inventing a fake tool execution

## CLI

`src/infra/main.py` now wires three tools:

- `ArithmeticTool`
- `TrigTool`
- `VectorTool`

It also wires:

- `MathPlanner`
- `MathResultReflector`
- `LocalToolExecutor`
- `ToolRegistry`

That means the same CLI entrypoint now supports multiple deterministic math capabilities through one runtime path.

## Supported Examples

Arithmetic:

```bash
uv run python -m infra.main "2 + 2 * 3"
```

Trig:

```bash
uv run python -m infra.main "sin(90 degrees)"
```

Vector:

```bash
uv run python -m infra.main "vector add [1, 2] [3, 4]"
```

## Error Handling

Phase 2 adds stable failure handling for routing and vector validation.

Examples:

- unsupported request format
- trig request without explicit mode
- vector shape mismatch
- malformed vector command

Current style:

- planner rejects unsupported requests deterministically
- tools return `ToolResult(ok=False, ...)` for validation failures
- reflector turns tool failures into final user-facing messages
- runtime returns a stable error result even when the planner finishes early without a tool call

## Testing

Phase 2 expands coverage in four directions:

- planner routing across arithmetic, trig, vector, and unsupported requests
- trig validation
- vector validation and dimension errors
- end-to-end runtime execution for multiple tool families

Why this test shape matters:

- routing is part of the core behavior now
- validation logic is split across planner and tools
- integration tests prove the CLI/runtime path still behaves coherently after adding multiple tools

## Summary

After Phase 2, the repository has:

- one deterministic planner that can route among multiple tools
- a trig tool with explicit mode handling
- a vector tool with shape-aware validation
- a reflector that can handle scalar and vector outputs
- stable unsupported-request behavior
- tests that cover both routing and tool-specific validation

Phase 1 proved a single deterministic tool path. Phase 2 proves that the same architecture can support multiple specialized tools without changing the overall runtime shape or adding an LLM.
