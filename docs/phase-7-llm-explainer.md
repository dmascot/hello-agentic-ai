# Phase 7 LLM as Explainer

This document explains what exists in the repository after Phase 7 and what remains intentionally constrained.

Phase 7 adds an optional explanation path that runs after the answer is already computed.

## What Phase 7 Includes

Phase 7 introduces:

- a separate `LLMExplainer`
- a dedicated explanation prompt template
- `--explain` CLI mode
- graceful fallback when explanation generation fails

Phase 7 does not change:

- tool-first solving
- deterministic correctness
- retry and planner behavior for the solve path

## Core Design

The system still solves first and explains second.

The execution flow is:

1. runtime computes the answer through planner, tools, and reflector
2. the final answer is fixed
3. if `--explain` is enabled and an LLM is configured, the explainer receives structured solve outputs
4. the explainer returns user-facing explanation text or degrades safely

This keeps explanation as an add-on capability instead of letting it influence the result.

## Explainer Input

`LLMExplainer` sends structured context to the model:

- `user_message`
- `final_answer`
- `reflection`
- `tool_results`

That means the explainer is grounded in what the system actually computed instead of re-solving from raw question text alone.

## Prompt and Output

The explanation prompt is loaded from:

- [`src/adapters/explainers/prompts/default.txt`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/explainers/prompts/default.txt)

The explainer expects strict JSON:

```json
{"explanation":"..."}
```

That keeps the same structured-output discipline used in the planner path.

## CLI Behavior

Explanation is optional.

Examples:

```bash
uv run python -m infra.main "2 + 2"
uv run python -m infra.main --explain "2 + 2"
```

When explanation mode is enabled:

- the computed answer is still printed first
- explanation text is printed after the answer
- explainer metadata is written to `stderr` when LLM mode is enabled

With `MATH_TUTOR_LLM_DEBUG=true`, debug output can include:

- raw explanation response
- explainer fallback metadata

## Failure Behavior

Explanation failures must not corrupt the answer.

If the explainer times out, returns invalid JSON, or produces an empty explanation:

- the answer is still returned
- explanation becomes `None`
- the CLI shows explainer fallback metadata on `stderr`

## Tests

Phase 7 adds coverage for:

- explanation success
- invalid explanation JSON fallback
- explainer factory wiring
- CLI explain flag parsing
- main-path explanation output behavior

## Known Limitations

Current Phase 7 boundaries:

- explanation uses the same configured LLM provider/model path as planning
- there is not yet a separate explain-model routing policy
- explanation text is not persisted as memory yet
- explanation quality still depends on prompt and model quality, even though correctness does not

## Summary

After Phase 7, the repository can keep solving deterministic while optionally using an LLM to explain the already-computed result in a separate, failure-safe path.
