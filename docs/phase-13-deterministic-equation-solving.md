# Phase 13 Deterministic Equation Solving

This document explains what exists in the repository after Phase 13 and what remains intentionally limited.

Phase 13 adds a separate deterministic algebra capability for simple equations and small linear systems.

## What Phase 13 Includes

Phase 13 introduces:

- a `math.equation` tool
- bounded linear-expression parsing
- deterministic solving for one-variable equations
- deterministic solving for two equations in two variables
- reflector formatting for variable bindings
- planner routing for equation-style requests

Phase 13 does not yet introduce:

- nonlinear equation solving
- symbolic simplification beyond bounded linear forms
- inequalities
- systems larger than two equations in two variables
- free-form symbolic CAS behavior

## Core Design

Equation solving is kept separate from:

- `math.arithmetic`
- `math.expression`

That means:

- arithmetic still evaluates scalar expressions
- expression still handles composed deterministic math such as trig plus arithmetic
- equation solving lives behind its own tool boundary with its own validation rules

This avoids blurring “evaluate” with “solve”.

## Equation Tool

The tool lives at:

- [`src/adapters/tools/equation.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/tools/equation.py)

Current tool input shape:

```json
{"query":"solve x + 2 = 5"}
```

Current output shape:

```json
{
  "equations": ["x + 2 = 5"],
  "value": {"x": 3.0},
  "value_kind": "bindings"
}
```

Supported forms include:

- `solve x + 2 = 5`
- `solve 2x - 3 = 7`
- `a + b = 2 and a - b = 3`

## Supported Algebra

The current parser supports bounded linear expressions with:

- variables
- integers and floats
- `+`
- `-`
- `*`
- `/` by scalar constants
- parentheses
- implicit multiplication such as `2x`

It rejects:

- variable times variable
- powers for equation solving
- nonlinear forms
- systems without a unique solution

## Planner Routing

`MathPlanner` now routes equation-style input to:

- `math.equation`

This happens before arithmetic routing, so requests containing `=` and variables do not get mistaken for arithmetic evaluation.

`LLMPlanner` also now recognizes `math.equation` as an allowlisted deterministic tool and validates its input shape as:

```json
{"query":"original request"}
```

## Reflector Behavior

`MathResultReflector` now formats variable bindings as readable assignments, for example:

```text
a = 2.5, b = -0.5
```

The structured `value` remains a mapping in the reflection payload.

## Known Limitations

Current Phase 13 boundaries:

- only one-variable equations and 2x2 linear systems are supported
- inconsistent and non-unique systems fail with stable validation errors
- phrasing without explicit equations is still not enough by itself, for example `find a and b` without equations
- equation solving is deterministic but intentionally narrow, not a symbolic math engine

## Tests

Phase 13 adds coverage for:

- one-variable equation solving
- implicit multiplication such as `2x`
- two-equation/two-variable solving
- inconsistent equations
- non-unique systems
- planner routing to `math.equation`
- reflector formatting of bindings
- end-to-end runtime solving for a linear system

## Summary

After Phase 13, the repository can deterministically solve simple equations and small linear systems through a dedicated algebra tool while keeping solving behavior bounded, predictable, and separate from expression evaluation.
