# Phase 6 Multi-Step Tool Composition

This document explains what exists in the repository after Phase 6 and why it was introduced.

Phase 6 adds validated chained tool execution for requests that cannot be solved by one deterministic tool call alone.

## What Phase 6 Includes

Phase 6 introduces:

- runtime support for multi-step tool execution
- structured intermediate-value references
- bounded multi-step LLM plan validation
- deterministic chained vector workflows

Phase 6 still does not implement:

- arbitrary code-like references between steps
- unbounded tool loops
- hidden execution state outside observations and explicit runtime state

## Intermediate References

Later tool steps can reference earlier tool-step results using:

- `{"$ref":"step0.value"}`

Rules:

- references point only to prior tool steps in the same attempt
- only the prior step `value` is addressable
- invalid or forward references fail safely

## Runtime Behavior

`AgentRuntime` now:

- resolves intermediate references before tool execution
- records both the planned tool input and the resolved tool input
- stops a chain when a tool step fails
- surfaces invalid references as structured planner errors

Why this matters:

- chained execution is explicit and observable
- later steps cannot execute against undefined values
- the runtime still remains bounded and deterministic

## Deterministic Planner Support

`MathPlanner` now supports deterministic chained vector composition for:

- `normalize vector [7, 9, 19] then scale it by 2`

That plan is represented as:

1. normalize the vector
2. scalar-multiply the normalized result using `{"$ref":"step0.value"}`
3. finish

## LLM Planner Support

`LLMPlanner` no longer assumes that all valid plans have exactly one tool step.

Phase 6 behavior:

- multiple tool steps are allowed when they are schema-valid and bounded
- vector and trig alias normalization still happens before validation
- intermediate references are validated before execution
- if deterministic fallback supplies a canonical multi-step plan, the LLM route must remain tool-compatible with it

## Vector Example

Supported chained example:

```json
{
  "steps": [
    {
      "kind": "tool",
      "rationale": "Normalize the vector.",
      "tool_name": "math.vector",
      "tool_input": {
        "operation": "normalize",
        "vectors": [[7, 9, 19]]
      }
    },
    {
      "kind": "tool",
      "rationale": "Scale the normalized vector.",
      "tool_name": "math.vector",
      "tool_input": {
        "operation": "scalar_mul",
        "vectors": [{"$ref": "step0.value"}],
        "scalar": 2
      }
    },
    {
      "kind": "finish",
      "rationale": "Return the computed result.",
      "final_message": "done"
    }
  ]
}
```

## Tests

Phase 6 adds coverage for:

- deterministic multi-step vector planning
- runtime reference resolution
- runtime rejection of invalid references
- bounded multi-step LLM plans
- end-to-end chained vector execution

## Known Limitations

Current Phase 6 boundaries:

- mixed scalar/vector broadcast semantics are not defined
- requests such as "add `sin(pi/2)` to this vector" are not yet a supported composition contract
- LLM multi-step plans still depend on good decomposition quality
- cross-domain workflows are more limited than same-domain chained workflows

Prompt improvements may help plan quality, but they do not replace missing composition semantics.

## Summary

After Phase 6, the repository supports validated multi-step tool composition with explicit intermediate references, while keeping execution bounded, observable, and allowlist-driven.
