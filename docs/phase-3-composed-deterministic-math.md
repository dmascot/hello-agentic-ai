# Phase 3 Composed Deterministic Math Expressions

This document explains what exists in the repository after Phase 3 and why it was introduced.

Phase 3 extends the deterministic math path so the agent can solve composed expressions that embed trigonometric calls inside arithmetic, while staying local, safe, and fully deterministic.

## What Phase 3 Includes

Phase 3 introduces:

- a dedicated composed-expression tool
- support for arithmetic expressions containing embedded trig calls
- inferred degree/radian handling for common trig input forms
- shared deterministic trig evaluation reused by standalone and composed trig paths
- tests for mixed-expression success and failure cases

Phase 3 still does not implement:

- planner decomposition into multiple tool steps
- symbolic algebra
- retry and re-planning
- any LLM dependency

## Repository Changes

Relevant files updated in this phase:

- `src/adapters/tools/expression.py`
- `src/adapters/tools/trig_support.py`
- `src/adapters/tools/arithmetic.py`
- `src/adapters/tools/trig.py`
- `src/adapters/planners/math.py`
- `tests/unit/adapters/tools/test_arithmetic.py`
- `tests/unit/adapters/tools/test_expression.py`
- `tests/unit/adapters/planners/test_math.py`
- `tests/integration/test_runtime_arithmetic.py`

## Execution Model

The runtime shape is unchanged:

- planner creates a plan
- executor runs a tool
- runtime records an observation
- reflector formats the result

What changed is that the system now has a dedicated `math.expression` capability for expressions such as:

- `sin(90 degrees) + cos(90 degrees)`
- `2 * sin(30 degrees)`
- `1 + tan(45 degrees)`

This means Phase 3 adds richer deterministic expression handling without changing the runtime architecture.

## Planner Behavior

`MathPlanner` still routes simple standalone trig requests such as `sin(90 degrees)` to `math.trig`.

For composed expressions containing trig call syntax inside a larger arithmetic expression, the planner now routes the request to `math.expression`.

Examples:

- `sin(90 degrees)` -> `math.trig`
- `sin(90)` -> `math.trig` with degrees inferred
- `sin(pi/2)` -> `math.trig` with radians inferred
- `sin(90 degrees) + cos(90 degrees)` -> `math.expression`
- `2 * sin(30 degrees)` -> `math.expression`

Why this split exists:

- standalone trig remains a dedicated tool path
- composed expressions stay in one deterministic evaluation path instead of forcing multi-step orchestration
- the planner remains a router, not a math interpreter

## Expression Tool

`ExpressionTool` owns composed deterministic math evaluation.

It performs two stages before AST evaluation:

1. validate the raw expression
2. normalize embedded trig calls into numeric literals

The normalization step:

- finds allowlisted trig calls such as `sin(...)`, `cos(...)`, `tan(...)`, `sec(...)`,
  `csc(...)`, and `cot(...)`
- accepts either explicit mode or inferred mode
- computes those trig calls deterministically
- substitutes the result back into the expression

After normalization, the tool evaluates the resulting arithmetic expression with the existing safe AST-based evaluator.

Example:

- input: `sin(90 degrees) + cos(90 degrees)`
- normalized internally to something like: `1.0 + 6.123233995736766e-17`
- evaluated safely through the arithmetic AST path
- reflected to the final user-facing result: `1`

## Shared Trig Evaluation

Phase 3 also removes the earlier duplication between standalone trig and composed-expression trig handling.

The shared helper in `src/adapters/tools/trig_support.py` now provides deterministic trig evaluation for:

- `TrigTool`
- `ExpressionTool`

Why this matters:

- standalone and composed trig follow one implementation path
- trig logic is not duplicated across multiple tools
- tools still do not call each other directly

## Validation Rules

Phase 3 keeps the syntax intentionally bounded.

Supported:

- arithmetic operators already supported in Phase 1
- embedded trig calls with explicit mode
- numeric literals
- parentheses

Rejected:

- trig calls without `degrees` or `radians`
- unsupported functions
- arbitrary Python syntax
- symbolic variables

Mode inference rules:

- plain numeric trig input defaults to `degrees`
- trig input containing `pi` defaults to `radians`
- explicit `degrees` or `radians` still overrides the inferred mode

Examples:

- `sin(90)` -> degrees inferred
- `sin(pi/2)` -> radians inferred
- `sin(pi/6) + 1` -> radians inferred inside the composed expression
- `sec(60)` -> degrees inferred
- `csc(pi/2)` -> radians inferred
- `cot(45 degrees)` -> explicit degrees

Example failure:

- `sin() + 1`
- `cot(0)`

These fail with stable validation-style errors because the trig body is malformed or the
reciprocal trig function is undefined for the input.

## Why This Design

This phase deliberately does not introduce multi-step planning for composed expressions.

Why:

- the request is still deterministic and local
- one-tool evaluation is simpler to reason about than decomposing into multiple tool calls
- it preserves a clear boundary: planner routes, tool computes, reflector formats
- it avoids tool-to-tool calls while still reusing shared trig logic

This gives richer math support now without prematurely moving into retry or agent-style decomposition complexity.

## Testing

Phase 3 adds coverage for:

- composed deterministic expression success
- missing trig mode inside composed expressions
- planner routing for composed expressions
- integration coverage for end-to-end mixed-expression execution

## Summary

After Phase 3, the repository supports richer deterministic math expressions such as trig inside arithmetic while keeping the system:

- local
- safe
- deterministic
- testable

Phase 2 proved routing across specialized tools. Phase 3 proves that deterministic expression handling can grow in capability without changing the overall runtime architecture.
