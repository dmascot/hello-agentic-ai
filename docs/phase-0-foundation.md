# Phase 0 Foundation

This document explains what exists in the repository after Phase 0 and why it was introduced.

Phase 0 does not implement math-solving behavior yet. It establishes the engineering baseline that later phases will build on without changing the core project structure.

## What Phase 0 Includes

Phase 0 introduces:

- the repository layout
- the clean architecture layer boundaries
- typed configuration loading
- structured logging bootstrap
- application port definitions
- placeholder adapter modules for the first capability
- testing and CI scaffolding

Phase 0 does not yet implement:

- arithmetic solving
- planner logic
- reflector logic
- runtime execution flow
- memory, retrieval, LLM, or MCP integrations

## Repository Layout

Current top-level structure:

```text
.
|-- .env.example
|-- .github/workflows/ci.yml
|-- README.md
|-- docs/phase-0-foundation.md
|-- implementation-plan.md
|-- pyproject.toml
|-- src/
|-- tests/
`-- uv.lock
```

Why this layout:

- `src/` keeps the runtime code isolated from tests and project metadata
- `tests/` is separated into unit and integration scopes from the start
- `.github/workflows/ci.yml` makes quality checks part of the baseline, not an afterthought
- `docs/` is where implementation-facing documentation can live without bloating `README.md`
- `implementation-plan.md` remains the long-lived roadmap, while this document describes current reality only

## Code Layout

The codebase currently uses four main layers under `src/`.

### `src/domain`

This layer contains domain data models only:

- `question.py`
- `goal.py`
- `plan.py`
- `observation.py`
- `answer.py`
- `tool.py`
- `error.py`

Why these live in `domain`:

- they describe the language of the system
- they do not depend on infrastructure, provider code, or CLI code
- most of them are immutable dataclasses, which makes them safe to pass across layers

Important design choice:

- `ToolContract` and `ToolResult` stay in `domain` because they describe core data exchanged by the system
- the `Tool` interface itself does not live here, because an interface is an architectural port, not a domain concept

### `src/application`

This layer contains orchestration-facing code:

- `runtime.py`
- `policies/retry.py`
- `ports/`
- `services/`

What exists right now:

- `AgentRuntime` exists as a placeholder in `runtime.py`
- `RetryPolicy` exists as an application policy object
- port interfaces define the boundaries that adapters must satisfy

Why this layer exists now, even with placeholders:

- Phase 0 is where the boundaries are fixed
- later implementation work should fill in behavior, not rearrange packages
- keeping ports here prevents domain objects from absorbing application concerns

### `src/adapters`

This layer contains infrastructure-facing implementations or placeholders:

- `planners/arithmetic.py`
- `reflectors/arithmetic_result.py`
- `tools/arithmetic.py`
- `tools/registry.py`
- `telemetry/structlog_adapter.py`

What is real in Phase 0:

- `StructlogTelemetry` is a working adapter

What is intentionally a placeholder:

- arithmetic tool
- arithmetic planner
- arithmetic result reflector
- tool registry

Why placeholders were still created:

- the expected package and naming structure is established early
- Phase 1 can implement behavior in-place instead of renaming files later
- the architecture is visible before feature logic arrives

### `src/infra`

This layer contains entrypoints and wiring:

- `settings.py`
- `logging.py`
- `cli.py`
- `main.py`

What exists right now:

- typed settings via `pydantic-settings`
- logging bootstrap via `structlog`
- a minimal CLI parser
- a minimal `main()` entrypoint proving wiring works

Why this lives in `infra`:

- configuration loading is an entrypoint concern
- logging bootstrap is environment wiring
- CLI is a delivery mechanism, not core application logic

## Ports and Boundaries

Phase 0 intentionally defines the important ports early.

Current ports:

- `Planner`
- `Reflector`
- `Tool`
- `ToolExecutor`
- `Telemetry`
- `Runtime`

Why they exist already:

- they define how the application talks to implementations
- they make later adapters replaceable
- they keep dependency direction clear

Driving vs driven ports:

- `Runtime` is a driving port because outside clients call into it
- `Planner`, `Reflector`, `Tool`, `ToolExecutor`, and `Telemetry` are driven ports because the application depends on implementations of them

This distinction matters because:

- it clarifies which side controls the flow
- it reduces confusion when later adding HTTP APIs, notebooks, local models, or MCP-backed tools

## Configuration

Current configuration lives in `src/infra/settings.py`.

What it currently provides:

- environment name
- log level
- max steps
- max retries
- tool timeout seconds

Why configuration was added in Phase 0:

- runtime limits should not be hardcoded deep in the codebase later
- provider configuration will eventually depend on the same typed settings system
- it is easier to keep constructor-based wiring clean if configuration is typed from the start

Why `pydantic-settings` was chosen:

- explicit validation
- environment-variable integration
- clear defaults
- a small dependency footprint for this use case

## Logging and Telemetry

Phase 0 includes the first working operational adapter: `StructlogTelemetry`.

Files involved:

- `src/infra/logging.py`
- `src/adapters/telemetry/structlog_adapter.py`

What is implemented:

- logging configuration through `structlog`
- run binding support in telemetry
- event emission support in telemetry

Why this was done before feature logic:

- observability should be part of the architecture baseline
- runtime, planning, and provider work will need stable log hooks
- adding telemetry later tends to produce scattered logging patterns

What is not implemented yet:

- metrics
- tracing
- structured runtime events beyond the basic adapter surface

## Runtime

`src/application/runtime.py` exists but deliberately raises `NotImplementedError` from `run()`.

Why the runtime is still present:

- the core orchestration object should already exist in the architecture
- later phases should implement behavior in the runtime rather than inventing a new entrypoint shape

Why the logic is not implemented yet:

- Phase 0 is not feature delivery
- plan/act/observe/reflect belongs to Phase 1
- stubbing the runtime makes the boundary visible without pretending behavior exists

## CLI and Entry Point

Current files:

- `src/infra/cli.py`
- `src/infra/main.py`

What they do now:

- parse a single positional user message
- load settings
- configure logging
- print a simple readiness message

Why they are intentionally minimal:

- Phase 0 only proves the delivery path exists
- no runtime execution should be hidden behind scaffolding that is not yet implemented
- small entrypoints are easier to evolve cleanly

## Testing Baseline

Phase 0 includes baseline tests for contracts and boundaries rather than feature behavior.

Current test coverage areas:

- settings defaults
- settings validation and environment overrides
- logging bootstrap
- telemetry adapter behavior
- CLI parsing
- runtime construction
- domain model immutability
- domain default-factory behavior
- plan step shape expectations
- main import smoke test

Why these tests matter in Phase 0:

- they protect the most stable contracts in the system
- they verify the codebase foundation is not only present but usable
- they avoid spending Phase 1 debugging project wiring instead of building math behavior

What is intentionally not tested yet:

- arithmetic evaluation
- planner behavior
- reflector behavior
- runtime execution flow

Those do not exist yet in implemented form, so Phase 0 avoids fake tests around placeholders.

## Quality Tooling

The project is configured to use:

- `uv` for dependency management
- `pytest` for tests
- `ruff` for linting
- `mypy` configuration is present for later static checking

Why these were chosen:

- they are lightweight and fast
- they fit a Python-first workflow well
- they support a clean CI baseline without requiring extra infrastructure

## CI Baseline

The repository includes `.github/workflows/ci.yml`.

What CI does now:

- install dependencies with `uv`
- run `ruff`
- run `pytest`

Why this is enough for Phase 0:

- it enforces baseline code health
- it keeps the project honest before runtime complexity appears
- it matches the actual local development commands

## Summary of Phase 0 Decisions

The main decisions made in Phase 0 are:

- keep domain data separate from application interfaces
- define ports early and mark them conceptually as driving or driven
- keep configuration typed and loaded at the edge
- establish logging and telemetry before feature work
- create stable package names now so later phases implement behavior in place
- test contracts and boundaries first, not placeholder business logic

Phase 0 is complete when the project installs, tests pass, lint passes, and the architecture is stable enough that Phase 1 can focus only on implementing arithmetic behavior.
