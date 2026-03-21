# Phase 12 Production Hardening

This document explains what exists in the repository after Phase 12 and what remains intentionally limited.

Phase 12 adds an operational slice around the existing runtime: API serving, runtime telemetry, Prometheus metrics, and bounded tool execution.

## What Phase 12 Includes

Phase 12 introduces:

- a FastAPI application
- `/health`, `/solve`, and `/metrics` endpoints
- runtime telemetry events
- structured log telemetry through `structlog`
- Prometheus counters and histograms
- tool timeout enforcement in the local executor
- shared runtime wiring for CLI and API entrypoints

Phase 12 does not yet introduce:

- OpenTelemetry traces
- a benchmark or evaluation harness
- containerization
- a long-running API server command in the CLI
- richer provider-routing policy beyond the existing LLM router

## Core Design

The core runtime stays the same.

Phase 12 wraps that runtime with:

1. shared dependency wiring
2. telemetry sinks
3. a typed HTTP surface
4. operational metrics

This keeps API behavior and CLI behavior aligned instead of creating a separate execution path.

## Shared Runtime Wiring

CLI and API now share:

- [`src/infra/runtime_factory.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/infra/runtime_factory.py)

That factory builds:

- the tool registry
- MCP-backed tool proxies when enabled
- the planner
- the explainer
- the memory store
- telemetry
- the runtime itself

## API Surface

The FastAPI app lives at:

- [`src/infra/api.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/infra/api.py)

Current endpoints:

- `GET /health`
- `POST /solve`
- `GET /metrics`

`POST /solve` accepts:

```json
{"user_message":"2 + 2","explain":false}
```

and returns:

- `final_message`
- optional `explanation`
- optional `citations`

By default, `/solve` is client-facing and returns only the main answer payload.

If `debug=true` is provided as a query parameter, the response also includes:

- `reflection`
- `observations`
- serialized `state`

## Telemetry

The telemetry port is now used by the runtime rather than existing only as a stub.

Current adapters:

- [`src/adapters/telemetry/structlog_adapter.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/telemetry/structlog_adapter.py)
- [`src/adapters/telemetry/prometheus_adapter.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/telemetry/prometheus_adapter.py)
- [`src/adapters/telemetry/composite.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/telemetry/composite.py)

The current telemetry factory lives at:

- [`src/infra/telemetry_factory.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/infra/telemetry_factory.py)

The runtime now emits events for:

- run start
- planner decision
- tool result
- retry requested
- run finish
- memory load

## Metrics

Current Prometheus metrics include:

- `agent_runs_total`
- `agent_run_latency_ms`
- `tool_calls_total`
- `tool_call_latency_ms`
- `planner_fallback_total`
- `memory_hits_total`

These are intentionally a first operational slice rather than the full list in the long-range plan.

## Tool Timeouts

The local executor now supports bounded tool execution through:

- [`src/adapters/tools/executor.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/tools/executor.py)

Current behavior:

- tool calls are wrapped in `asyncio.wait_for`
- timeout returns a structured runtime error
- timeout remains observable through the normal tool-result path

## Configuration

New Phase 12 settings include:

- `MATH_TUTOR_SERVICE_NAME`
- `MATH_TUTOR_TELEMETRY_BACKEND`
- `MATH_TUTOR_API_HOST`
- `MATH_TUTOR_API_PORT`

Examples:

```bash
export MATH_TUTOR_TELEMETRY_BACKEND=default
export MATH_TUTOR_API_HOST=127.0.0.1
export MATH_TUTOR_API_PORT=8000
```

## Known Limitations

Current Phase 12 boundaries:

- the API app exists, but this repo does not yet provide a dedicated production server command
- Prometheus metrics are process-local
- tracing is not implemented yet
- evaluation and benchmark automation remain later work
- telemetry currently focuses on runtime/tool paths and is not yet comprehensive across every provider call

## Tests

Phase 12 adds coverage for:

- FastAPI health, solve, and metrics endpoints
- tool timeout handling
- runtime telemetry emission
- telemetry-aware settings
- CLI wiring through the shared runtime factory

## Summary

After Phase 12, the repository has a real operational surface: a typed API, structured runtime telemetry, Prometheus metrics, and bounded tool execution, while still leaving tracing and evaluation as later production steps.
