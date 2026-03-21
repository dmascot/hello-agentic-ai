# Implementation Plan

Build a single product throughout: `Math Tutor Agent`.

The product stays the same across all phases. What changes is the capability set. That keeps it teachable, keeps the architecture stable, and avoids the "toy project per level" problem.

## Goal

The agent accepts a math question, decides how to solve it, uses deterministic tools where possible, optionally uses an LLM for planning or explanation, and later supports memory, retrieval, and MCP-based tool access.

## Phase 0: Foundations

Objective:
Set the non-negotiable engineering baseline before feature work begins.

Scope:
- create the initial folder structure for `domain`, `application`, `application/ports`, `adapters`, and `infra`
- define naming conventions and stable interface boundaries
- add typed configuration loading
- add logging bootstrap and telemetry stubs
- add test harness and CI baseline

Deliverables:
- canonical project structure
- typed settings object for runtime and provider config
- baseline structured logger setup
- test runner configured and passing
- CI checks for tests and linting

Explicit choices:
- use Python `3.13`
- use `uv` for dependency management and task execution
- use `pytest` for tests
- use `pydantic-settings` for typed configuration loading
- use `structlog` for structured logs
- use `ruff` for linting and formatting checks
- use `mypy` once port interfaces stabilize

Delivery checklist:
- create the initial repository structure and package layout
- add typed settings and configuration loading
- configure structured logging and telemetry stubs
- set up `pytest`, `ruff`, and CI
- document local development commands in `README.md`

Definition of done:
- project installs and tests run through one documented command
- CI runs linting and tests successfully
- settings, logging, and test infrastructure are in place
- the repository structure matches the agreed architecture

## Architecture

Keep this fixed from Phase 1 onward:

- `domain`
- pure models and rules: `Question`, `Goal`, `Plan`, `PlanStep`, `ToolCall`, `Observation`, `Answer`, `MemoryItem`, `Document`

- `application`
- orchestration and policies: `AgentRuntime`, retry policy, memory policy, retrieval policy, explanation service

- `application/ports`
- interfaces only: `Planner`, `Reflector`, `ToolExecutor`, `LLMClient`, `MemoryStore`, `Retriever`, `MCPClient`, `Telemetry`

- `adapters`
- concrete implementations: calculator tools, vector tools, local/OpenAI/Ollama clients, JSON/SQLite memory stores, local retriever, MCP adapter

- `infra`
- CLI, API, dependency wiring, config, logging setup, metrics setup

Standard agent patterns used in this project:

- rule-based workflow for the early phases
- structured ReAct for LLM-driven orchestration
- retrieval-augmented generation for grounded explanations
- short-term and long-term memory through explicit state and storage ports

## Repo Structure

The repository should start with a stable structure in Phase 0 and grow by adding implementations, not by reorganizing core layers every phase.

Recommended initial layout:

```text
.
|-- implementation-plan.md
|-- pyproject.toml
|-- README.md
|-- .env.example
|-- src/
|   |-- domain/
|   |   |-- question.py
|   |   |-- goal.py
|   |   |-- plan.py
|   |   |-- observation.py
|   |   |-- answer.py
|   |   |-- tool.py
|   |   |-- error.py
|   |   `-- __init__.py
|   |-- application/
|   |   |-- runtime.py
|   |   |-- policies/
|   |   |   |-- retry.py
|   |   |   `-- __init__.py
|   |   |-- services/
|   |   |   `-- __init__.py
|   |   |-- ports/
|   |   |   |-- planner.py
|   |   |   |-- reflector.py
|   |   |   |-- tool_executor.py
|   |   |   |-- telemetry.py
|   |   |   `-- __init__.py
|   |   `-- __init__.py
|   |-- adapters/
|   |   |-- planners/
|   |   |   |-- arithmetic.py
|   |   |   `-- __init__.py
|   |   |-- reflectors/
|   |   |   |-- arithmetic_result.py
|   |   |   `-- __init__.py
|   |   |-- tools/
|   |   |   |-- arithmetic.py
|   |   |   |-- registry.py
|   |   |   `-- __init__.py
|   |   |-- telemetry/
|   |   |   |-- structlog_adapter.py
|   |   |   `-- __init__.py
|   |   `-- __init__.py
|   |-- infra/
|   |   |-- cli.py
|   |   |-- main.py
|   |   |-- settings.py
|   |   `-- __init__.py
|   `-- __init__.py
|-- tests/
|   |-- unit/
|   |   |-- domain/
|   |   |   |-- test_question.py
|   |   |   |-- test_goal.py
|   |   |   |-- test_plan.py
|   |   |   |-- test_observation.py
|   |   |   |-- test_answer.py
|   |   |   |-- test_tool.py
|   |   |   `-- test_error.py
|   |   |-- application/
|   |   |   |-- test_runtime.py
|   |   |   `-- policies/
|   |   |       `-- test_retry.py
|   |   |-- adapters/
|   |   |   |-- tools/
|   |   |   |   `-- test_arithmetic.py
|   |   |   |-- planners/
|   |   |   |   `-- test_arithmetic.py
|   |   |   |-- reflectors/
|   |   |   |   `-- test_arithmetic_result.py
|   |   |   `-- telemetry/
|   |   |       `-- test_structlog_adapter.py
|   |   `-- infra/
|   |       |-- test_cli.py
|   |       |-- test_logging.py
|   |       `-- test_settings.py
|   |-- integration/
|   |   `-- test_runtime_arithmetic.py
|   `-- __init__.py
`-- .github/
    `-- workflows/
        `-- ci.yml
```

How the repo grows in later phases:

- add new tools under `src/adapters/tools/`
- add new planner strategies under `src/adapters/planners/`
- add new reflector strategies under `src/adapters/reflectors/`
- add new ports only when a true architectural boundary appears
- add provider adapters under focused folders such as `src/adapters/llm/`, `src/adapters/memory/`, `src/adapters/retrieval/`, and `src/adapters/mcp/`
- add application services when logic does not belong in the runtime or adapters

## Test Organization

Tests should mirror the source tree instead of accumulating in broad top-level files.

Conventions:

- keep unit tests under `tests/unit/` and integration tests under `tests/integration/`
- mirror `src/` inside `tests/unit/`, for example `src/domain/answer.py` maps to `tests/unit/domain/test_answer.py`
- prefer one test module per production module
- when multiple assertions target the same source file, keep them together in that file instead of splitting by behavior into separate top-level test files
- avoid catch-all files such as `test_domain_models.py` once the codebase has multiple modules in a package
- name test files after the implementation they cover, not after a phase or a generic category
- when a new source module is added, add or extend the matching test module in the mirrored test directory

## Canonical Data Flow

The system should keep one stable execution path across all phases:

- `question -> planner -> tool/retrieval actions -> observations -> reflector -> answer`
- memory and retrieval enrich planning, but do not bypass the runtime
- infra wires dependencies, but does not contain decision logic

## Out of Scope

These are intentionally excluded from the early and middle phases:

- full symbolic CAS replacement
- unrestricted code execution
- autonomous web browsing
- distributed multi-agent coordination
- multi-tenant authorization and isolation
- model fine-tuning pipelines
- notebook kernel execution
- free-form chain-of-thought persistence

## Teaching Principles

- computation is deterministic whenever possible
- LLM is introduced as a planner/explainer, not as the math engine
- well-known patterns are introduced explicitly: tool use, ReAct, memory, RAG, MCP
- implementation names are role- and strategy-based, not phase-based or adjective-based
- every new phase adds one concept only
- each phase leaves behind production-usable code, not throwaway demos
- observability and validation are present early, not bolted on at the end
- free-form chain-of-thought is avoided in favor of structured reasoning artifacts that are safe to validate

## Phase 1: Deterministic Arithmetic Agent

Objective:
Build the minimal real agent loop.

Scope:
- one tool: `math.arithmetic`
- one planner: deterministic
- one reflector: validate tool success and numeric output
- one runtime: `plan -> act -> observe -> reflect -> finish`
- one CLI entrypoint

Domain:
- `Question`
- `Goal`
- `Plan`, `PlanStep`, `ToolCall`
- `Observation`
- `ToolContract`, `ToolResult`
- `Answer`

Ports:
- `Planner`
- `Reflector`
- `ToolExecutor`

Adapters:
- `ArithmeticTool`
- `ArithmeticPlanner`
- `ArithmeticResultReflector`
- `ToolRegistry`

Key behaviors:
- parse expression from input
- validate expression length and allowed characters
- evaluate safely
- return structured result

Production concerns introduced here:
- strict tool schemas
- deterministic behavior
- clear error model
- baseline tests

Deliverables:
- CLI can answer `2 + 2 * 3`
- unit tests for tool and runtime
- structured result object instead of plain string

Explicit choices:
- use `pydantic` models for tool input and output schemas at adapter boundaries
- keep domain models as `dataclasses` unless validation at construction is required
- implement arithmetic evaluation with a safe AST-based evaluator, not `eval`
- support `+`, `-`, `*`, `/`, `**`, unary minus, and parentheses
- reject names, attribute access, function calls, and arbitrary literals beyond numeric constants
- start with CLI only; no HTTP API in this phase

Acceptance criteria:
- valid arithmetic expressions produce deterministic numeric output
- invalid expressions return `validation_error` without crashing the runtime
- runtime observations are recorded for each execution
- tests cover tool behavior and runtime orchestration

Delivery checklist:
- implement arithmetic domain and tool schemas
- build `ArithmeticTool`, `ArithmeticPlanner`, and `ArithmeticResultReflector`
- wire the runtime and CLI for a single arithmetic flow
- add unit and integration tests for the arithmetic path
- verify structured error handling and observation recording

Definition of done:
- arithmetic questions run end-to-end through the CLI
- invalid input fails safely with structured errors
- tests cover tool execution, planner behavior, reflector behavior, and runtime flow
- logs show at least one run-level and one tool-level event

## Phase 2: Multi-Tool Math Routing

Objective:
Show that an agent can choose between specialized tools.

Scope:
- add `math.trig`
- add `math.vector`
- deterministic planner routes by intent and schema
- reflector validates tool-specific output

Tools:
- `math.arithmetic`
- `math.trig`
- `math.vector`

Key behaviors:
- detect operation category from input
- map question into correct tool input
- reject ambiguous or unsupported requests cleanly

Production concerns:
- typed tool inputs
- domain-specific validation
- no LLM dependence yet

Deliverables:
- solve arithmetic, trig, and vector tasks
- dimension checks for vectors
- degree/radian mode for trig
- planner tests for routing logic

Explicit choices:
- add `TrigTool` with explicit `mode: degrees | radians`
- add `VectorTool` with `add`, `dot`, `norm`, and `scalar_mul`
- use `pydantic` schema models for vector shape validation
- keep planner deterministic via rule-based intent routing, not regex-only heuristics scattered in CLI
- keep vector inputs as plain Python lists of floats for simplicity

Acceptance criteria:
- planner routes supported questions to the correct tool
- vector operations reject shape mismatches cleanly
- trig mode is explicit and validated
- unsupported questions fail with stable error output

Delivery checklist:
- implement `TrigTool` and `VectorTool`
- extend the planner to route arithmetic, trig, and vector requests
- extend the reflector to validate tool-specific outputs
- add tests for routing, trig validation, and vector dimension errors
- update CLI examples and docs for supported operations

Definition of done:
- supported trig and vector questions run end-to-end
- tool routing is covered by tests and is not embedded in CLI wiring
- invalid vector shapes and ambiguous requests fail predictably
- the phase adds no LLM dependency

## Phase 3: Composed Deterministic Math Expressions

Objective:
Support safe multi-part deterministic expressions such as trig inside arithmetic.

Scope:
- extend deterministic math solving beyond one tool call per user request
- support expressions such as `sin(90 degrees) + cos(90 degrees)`
- keep explicit mode handling for trig inside composed expressions
- preserve safe parsing and deterministic execution

Key behaviors:
- parse mixed arithmetic and trig expressions safely
- evaluate composed deterministic expressions without `eval`
- reject unsupported functions or malformed composed expressions cleanly
- keep execution deterministic and testable

Production concerns:
- safe parsing for nested deterministic math expressions
- explicit angle-mode handling inside larger expressions
- bounded supported syntax rather than general symbolic math

Deliverables:
- deterministic support for arithmetic expressions containing trig calls
- tests for mixed expressions and failure cases
- clear user-facing errors for malformed composed expressions

Explicit choices:
- keep this phase deterministic and local; no LLM planning involved
- prefer extending deterministic math parsing rather than introducing multi-step planner decomposition yet
- support only allowlisted functions such as `sin`, `cos`, and `tan`
- require trig mode to remain explicit inside composed expressions, for example `sin(90 degrees)`
- continue using safe parsing rather than Python `eval`

Acceptance criteria:
- supported mixed expressions such as `sin(90 degrees) + cos(90 degrees)` run end-to-end
- composed expressions fail predictably when trig mode is missing or syntax is malformed
- deterministic correctness is covered by tests
- the phase introduces no LLM or remote dependency

Delivery checklist:
- extend deterministic math parsing to recognize embedded trig calls
- validate explicit degree/radian mode inside composed expressions
- add unit tests for mixed arithmetic and trig expressions
- add integration tests for successful and failing composed-expression flows
- document supported composed expression syntax

Definition of done:
- supported composed deterministic expressions run end-to-end through the CLI
- malformed composed expressions return stable validation-style errors
- tests cover both mixed-expression success and predictable failure behavior
- the runtime architecture remains deterministic and local

## Phase 4: Reflection and Retry

Objective:
Introduce self-correction without introducing LLM complexity yet.

Scope:
- runtime supports retry policy
- reflector returns machine-usable failure reasons
- planner can re-plan based on observations

Key behaviors:
- failed tool execution can trigger retry
- invalid result shape can trigger retry
- bounded attempts only

Production concerns:
- retry budget
- retry reason tracking
- attempt-level observations

Deliverables:
- `max_retries`
- failure reason enum or stable reason strings
- runtime tests for retry behavior

Explicit choices:
- introduce a retry policy object instead of ad hoc retry parameters
- use stable failure reasons such as `tool_failed`, `invalid_result`, `planner_invalid_plan`
- retry only when the failure category is explicitly marked retryable
- keep retries local to a single runtime invocation; no queueing or background recovery

Acceptance criteria:
- retry attempts are bounded and observable
- reflection failures can trigger a re-plan
- tool failures do not produce infinite loops
- logs include attempt-level metadata

Delivery checklist:
- add retry policy and attempt metadata to runtime
- update planner and reflector interaction to support re-planning
- record retry reasons in observations and logs
- add integration tests for successful retry and terminal failure
- document retry configuration in settings and CLI

Definition of done:
- retries are bounded by policy and visible in logs and observations
- retryable and non-retryable failures behave differently by design
- integration tests prove both recovery and exhaustion paths
- no infinite or silent retry loops are possible

## Phase 5: LLM as Structured Planner

Objective:
Introduce LLM safely.

Scope:
- add `LLMClient` port
- implement `LLMPlanner`
- planner requests strict JSON plan
- introduce structured ReAct loop: `thought -> action -> observation -> finish`
- validate plan before execution
- deterministic fallback planner always available
- add semantic sanitization after JSON validation
- expose planner debug output for development

Ports:
- `LLMClient`
- optional `LLMRouter` if you want multi-provider early

Key behaviors:
- LLM produces plan, not final answer
- LLM reasons in a ReAct-style loop, but outputs structured actions instead of free-form text
- runtime still executes deterministic tools
- fallback when JSON invalid, tool unknown, or schema broken
- semantically incoherent but schema-valid plans also fall back
- safe symbolic trig inputs from the LLM can be normalized into deterministic tool schemas

Production concerns:
- schema validation
- tool allowlist
- prompt versioning
- fallback metrics
- bounded steps so ReAct loops cannot run indefinitely
- no parsing of hidden or private chain-of-thought; only parse explicit action fields

Deliverables:
- local and remote LLM can be swapped via adapter
- plan validation layer
- fallback on malformed output
- logging around planner decisions
- documented ReAct action schema
- planner debug visibility for raw responses and validated plans
- prompt templates loaded by name from text files

Explicit choices:
- define `LLMClient` as the only provider-facing port
- ship adapters for `OpenAI`, `Anthropic`, and `Ollama` first
- add `LLMRouter` in this phase so model selection is policy-based from the start
- validate planner output with `pydantic` models before converting to domain steps
- keep ReAct structured with explicit `thought`, `tool`, `retrieve`, and `finish` step shapes
- use a deterministic fallback planner whenever schema validation or provider execution fails
- use prompt files as the initial source of truth, but keep prompt loading swappable so prompts can later come from another source such as a database-backed prompt store without changing planner or explainer responsibilities

Acceptance criteria:
- malformed LLM plans fall back safely to deterministic planning
- only allowlisted actions are executable
- structured ReAct steps are validated before execution
- provider choice can be changed without planner code changes
- semantically invalid but schema-valid plans are rejected before execution

Delivery checklist:
- define `LLMClient` and `LLMRouter` ports
- implement provider adapters for `OpenAI`, `Anthropic`, and `Ollama`
- add structured ReAct plan schemas and validation
- implement fallback from LLM planning to rule-based planning
- add tests for malformed plans, disallowed tools, and provider swapping

Definition of done:
- at least one hosted model and one local model work behind the same interface
- invalid LLM output cannot execute unchecked actions
- planner fallback behavior is tested and observable
- provider routing is configuration-driven rather than hardcoded
- planner prompt can be swapped by configured prompt name without code changes

## Phase 6: Multi-Step Tool Composition

Objective:
Support validated chained tool workflows when one user request cannot be solved by a single deterministic tool call.

Scope:
- introduce a safe model for multi-step tool plans
- support intermediate result passing between steps
- start with deterministic-first composition for math and vector workflows
- keep LLM-generated multi-step plans bounded and schema-validated
- preserve observability for every step and intermediate value

Key behaviors:
- a request may require more than one tool step to complete correctly
- later steps can reference prior validated observations or intermediate results
- multi-step plans remain bounded, typed, and allowlisted
- invalid intermediate references fail safely rather than executing unchecked logic

Production concerns:
- step-to-step state representation
- safe intermediate-value substitution
- bounded plan length
- deterministic replay and observability
- no hidden execution state outside observations or explicit runtime state

Deliverables:
- explicit runtime support for multi-step tool composition
- validated intermediate result passing design
- tests for chained deterministic math/vector workflows
- tests for malformed multi-step plans and bad intermediate references
- documented composition contract

Explicit choices:
- keep intermediate state structured and machine-validated
- prefer deterministic composition tools or runtime-supported chaining over free-form model reasoning
- do not allow arbitrary code-like expressions for intermediate references
- preserve the single runtime loop rather than introducing a separate orchestration engine

Acceptance criteria:
- requests like `normalize vector [7, 9, 19] then scale it by 2` can complete through validated multi-step execution
- malformed multi-step plans fail safely
- intermediate results are observable in logs and observations
- tool chaining does not bypass existing allowlists or validation boundaries

Delivery checklist:
- define structured intermediate-value references
- update runtime to execute validated multi-step tool plans
- add deterministic and LLM-path tests for chained workflows
- document supported composition patterns and limits

Known limitations for this phase:
- mixed scalar/vector broadcast semantics are intentionally out of scope
- cross-domain chained workflows remain narrower than same-domain deterministic chaining
- prompt improvements can improve decomposition quality, but they do not replace missing composition semantics

Definition of done:
- multi-step tool workflows are supported through explicit validated state passing
- chained execution is observable and bounded
- invalid multi-step plans cannot execute unchecked actions

## Phase 7: LLM as Explainer

Objective:
Use the LLM where it adds real value without risking correctness.

Scope:
- math tools compute final answer
- LLM explains the solution in natural language
- explanation can be optional or requested mode
- LLM can also summarize the completed ReAct trace into a clean explanation for the user

Key behaviors:
- answer correctness remains tool-driven
- explanation uses tool outputs as context
- explanation failure does not corrupt the answer

Production concerns:
- explanation separated from solving
- explanation timeout and fallback
- cheap model for explanation if desired

Deliverables:
- `--explain` mode
- explanation adapter/service
- tests ensuring answer is still deterministic

Explicit choices:
- compute the answer first, then pass structured tool outputs to the explainer
- use a separate explanation prompt and allow a cheaper model than the planner if needed
- keep explanation generation behind the same `LLMClient` / `LLMRouter` abstraction
- do not store raw chain-of-thought; store only user-facing explanation text and structured steps

Acceptance criteria:
- explanation generation cannot alter the computed answer
- explanation failures degrade gracefully
- explanation mode can be toggled independently of solve mode
- tests verify tool-first correctness remains intact

Delivery checklist:
- add explanation service and prompt templates
- wire `--explain` mode through CLI and API models
- ensure explanations consume structured solve outputs rather than raw question text alone
- add tests for explanation success, failure, and no-explain mode
- capture explanation metrics and logs separately from planning metrics

Definition of done:
- explanation mode produces user-facing text without changing the computed answer
- explanation failures return the answer with a degraded explanation path
- explanation prompts and outputs are isolated from core computation logic
- tests prove solve correctness is unchanged when explanation mode is enabled

## Structured ReAct Design

This project uses a production-safe variant of ReAct rather than free-form ReAct transcripts.

Why:
- classic ReAct is a well-known and useful agent pattern
- raw text ReAct is fragile to parse and difficult to constrain safely
- structured ReAct preserves the pattern while keeping validation and tooling practical

Runtime loop:
- `thought`: internal reasoning summary in a bounded field
- `action`: explicit tool selection with typed input
- `observation`: tool result stored in observations/state
- repeat until `finish`

Design rules:
- the runtime only trusts structured fields, never arbitrary prose
- thoughts are optional and short; actions are mandatory for execution
- every action must map to an allowlisted tool or retrieval step
- every loop iteration is logged and bounded by max step count
- the reflector can terminate or request another iteration

Initial schema shape:
- `kind`: `thought | tool | finish`
- `rationale`: short reasoning summary
- `tool_call`: present only for `tool`
- `final_message`: present only for `finish`

This should be introduced in Phase 5 and then reused in later phases for memory-aware and retrieval-aware planning.

## Naming Convention

Implementation names should remain valid as the system evolves.

Use:
- role + domain behavior, for example `ArithmeticPlanner`, `StructuredReActPlanner`, `CriteriaReflector`
- stable capability names, for example `ArithmeticTool`, `VectorTool`, `SqliteMemoryStore`

Avoid:
- vague adjectives such as `Simple`, `Basic`, `Advanced`
- phase or iteration names inside class names
- temporary names that become misleading after the next phase

## Config Strategy

Configuration should be explicit, typed, and environment-driven.

Core configuration areas:
- runtime: max steps, max retries, timeout budget
- tools: max expression length, max vector dimension, allowed operations
- llm: provider, model, base URL, API key source, timeout
- memory: backend, namespace, retention policy
- retrieval: top-k, chunk size, source allowlist
- telemetry: log level, metrics enabled, trace export toggle

Design rules:
- load config into a typed settings object at startup
- pass config through constructors, not global state
- keep defaults safe and conservative

Recommended implementation choice:
- use `pydantic-settings` with one top-level `Settings` object and nested settings for runtime, llm, memory, retrieval, and telemetry

## Error Taxonomy

The system should use stable error categories across tools, planners, memory, and retrieval.

Core error categories:
- `validation_error`
- `tool_error`
- `planner_error`
- `reflection_error`
- `retrieval_error`
- `memory_error`
- `provider_error`
- `timeout_error`

Design rules:
- errors should be machine-readable and stable over time
- logs and API responses should use the same top-level error categories
- phase-specific behavior may add detail, but should not invent new top-level categories casually

Recommended implementation choice:
- define a structured error payload with `category`, `code`, `message`, and optional `details`

## API Shape

Even before the HTTP API is built, the request and response shape should be fixed conceptually.

Request:
- question
- mode
- explain flag
- session ID
- provider policy or model policy

Response:
- final answer
- optional explanation
- executed steps
- citations
- memory hits
- metrics summary
- stable error object on failure

This API shape should guide both CLI output and later FastAPI design.

Recommended implementation choice:
- use `pydantic` request and response models for both API and CLI serialization boundaries

## Evaluation Plan

The project should maintain a small golden dataset from the beginning and expand it with each phase.

Golden categories:
- arithmetic
- trig in degrees and radians
- vector operations and dimension mismatch
- derivative computation and explanation
- follow-up questions using session memory
- grounded explanations using retrieved notes

Evaluation goals:
- correctness first
- citation quality for retrieval-enabled phases
- stable regression checks for planner fallback and retries
- bounded latency for local deterministic paths

Recommended implementation choice:
- keep a versioned golden dataset in the repository and run it in CI for deterministic phases and nightly for provider-dependent phases

## Phase 8: Short-Term Memory

Objective:
Support follow-up questions within a session.

Scope:
- add `AgentState`
- store recent question, tool outputs, last answer, preferences
- planner uses state for follow-ups

Examples:
- "now do it in degrees"
- "show me the norm too" for vector magnitude
- "differentiate that result"

Production concerns:
- typed session state
- no hidden globals
- explicit state flow through runtime

Deliverables:
- state object in runtime
- planner consumes session state
- session tests for follow-up behavior

Explicit choices:
- implement session state as a typed `AgentState` object passed explicitly through runtime and planner
- store recent question, normalized tool outputs, last answer, and user preferences in session state
- keep short-term memory in-process for CLI and API requests; no persistence in this phase
- cap memory size so state does not grow unbounded across follow-up turns

Acceptance criteria:
- follow-up questions can reuse prior session context
- state remains explicit and bounded to the session
- memory-aware planning does not bypass validation or reflection

Delivery checklist:
- introduce `AgentState` and pass it explicitly through runtime and planner
- store recent tool outputs, answer summaries, and user preferences in session state
- add follow-up flows for trig mode changes and vector follow-up questions
- add tests for state propagation and bounded memory growth
- expose session-aware behavior clearly in CLI/API examples

Definition of done:
- follow-up questions can reuse prior session context within a single run or session
- session state is typed, explicit, and bounded
- planner and reflector both consume state without introducing hidden globals
- tests verify session context changes behavior in expected ways

## Phase 9: Long-Term Memory

Objective:
Persist useful information across sessions.

Scope:
- add `MemoryStore` port
- start with local `SQLite` or `JSONL`
- persist solved problem summaries, user preferences, recent topics

Key behaviors:
- remember user preference like radians vs degrees
- remember prior solved examples
- retrieve only relevant memory, not all history

Production concerns:
- namespace per user/session later
- write/read policies
- storage abstraction

Deliverables:
- `MemoryStore` interface
- local adapter
- retrieval policy from memory store
- tests for persistence and lookup

Explicit choices:
- start long-term memory with `SQLite`, not `JSONL`, so queryability and migration are realistic
- keep the storage boundary behind `MemoryStore` so `SQLite` can be used in development and another backend such as `PostgreSQL` can be introduced later without application-layer refactors
- define a typed `MemoryRecord` schema for persisted entries
- persist solved problem summaries, user preferences, and reusable examples
- keep memory retrieval lexical or metadata-based first; semantic search belongs in the RAG phase

Acceptance criteria:
- useful session artifacts persist across runs
- irrelevant memory is not returned indiscriminately
- memory backend can be swapped behind the port
- tests cover write and retrieval behavior

Delivery checklist:
- define `MemoryStore` and `MemoryRecord`
- implement `SQLite` memory adapter and migration bootstrap
- persist reusable summaries, preferences, and examples after successful runs
- add lookup policy for retrieving relevant memory into planning
- add tests for persistence, lookup, and backend substitution

Definition of done:
- useful memory survives process restarts
- memory retrieval is selective rather than dumping full history
- storage implementation can change without application-layer refactors
- tests cover insert, query, and retrieval filtering behavior

## Phase 10: RAG for Grounding

Objective:
Ground explanations and advanced math help in documents.

Scope:
- add `Retriever` port
- ingest formula sheets, class notes, worked examples
- planner can insert retrieve steps before explain steps

Use cases:
- explain derivative rules from stored notes
- cite formula sheet for vector identities
- answer based on provided study material

Production concerns:
- source attribution
- chunking strategy
- top-k retrieval limits
- guard against irrelevant context

Deliverables:
- `Document` model
- `Retriever` interface
- local retriever adapter
- plan step for retrieval or retrieval service in planner
- cited explanations

Explicit choices:
- use embeddings plus `ChromaDB` as the default local vector store
- keep `Retriever` as the application port so `ChromaDB` stays replaceable
- start with local markdown and notes ingestion before adding remote sources
- use chunking with metadata for source file, section title, and document ID
- require citations in explanation mode whenever retrieval is used

Acceptance criteria:
- retrieved context is attached explicitly to the answer flow
- explanations can cite retrieved sources
- retrieval remains bounded by top-k and source policy
- grounded and ungrounded answers are distinguishable

Delivery checklist:
- define `Document` and `Retriever` contracts
- implement ingestion for local notes and formula documents
- implement embedding generation and `ChromaDB` retrieval adapter
- attach citations and retrieval metadata to answers and explanations
- add evaluation cases for grounded and ungrounded responses

Definition of done:
- retrieval can supply relevant context from ingested documents
- answers and explanations clearly indicate when retrieved context was used
- citations are present and testable for grounded flows
- vector store remains replaceable behind the retrieval port

## Phase 11: MCP Integration

Objective:
Allow the agent to use external tools or expose its own capabilities.

Scope:
- add `MCPClient` port
- optionally wrap some tools as MCP tools
- optionally consume external MCP math/document tools

Use cases:
- connect to remote symbolic engine
- use external notebook or CAS via MCP
- expose calculator/vector functions to another host

Production concerns:
- authentication
- tool capability discovery
- network timeout and error handling

Deliverables:
- MCP adapter
- tool capability mapping
- example remote tool integration

Explicit choices:
- use MCP through a dedicated `MCPClient` port rather than calling protocol details from planners
- treat MCP tools exactly like local tools once discovered: schema validated, allowlisted, logged
- start by consuming MCP tools before exposing this agent's own capabilities over MCP
- keep networked MCP integrations optional and feature-flagged

Acceptance criteria:
- remote MCP tools can be discovered and invoked through the same runtime model
- MCP failures are isolated and machine-readable
- local and MCP-backed capabilities share the same execution policy

Delivery checklist:
- define `MCPClient` and capability mapping models
- implement one remote MCP integration behind the same tool execution path
- add allowlisting, timeout, and error handling for MCP-backed tools
- add tests for capability discovery and remote tool execution failure modes
- document how MCP-backed tools differ operationally from local tools

Definition of done:
- at least one external MCP capability can be called through the runtime
- MCP-backed actions are validated, logged, and bounded like local actions
- MCP failures do not break local execution paths
- capability discovery and invocation behavior are covered by tests

## Phase 12: Production Hardening

Objective:
Make the system operational, not just functional.

Scope:
- FastAPI service
- JSON structured logs
- metrics
- model and tool timeouts
- config system
- test/eval harness
- multi-provider LLM routing

Observability:
- logs include `run_id`, `attempt`, `step`, `tool`, `model`, `latency_ms`, `status`
- metrics include:
- `agent_runs_total`
- `agent_run_latency_ms`
- `tool_calls_total`
- `tool_call_latency_ms`
- `llm_calls_total`
- `llm_latency_ms`
- `planner_fallback_total`
- `memory_hits_total`
- `retrieval_hits_total`

Deliverables:
- API endpoint
- logging adapter
- telemetry port and implementation
- benchmark/eval suite
- configuration via env/file

Explicit choices:
- use `FastAPI` for the service layer
- use `structlog` JSON output for logs
- use `prometheus-client` for metrics exposure
- use `OpenTelemetry` for traces once API and provider calls are stable
- keep all provider keys and endpoints in typed settings, never hardcoded
- add containerization only after API and eval flows are stable

Acceptance criteria:
- service exposes stable request and response contracts
- logs and metrics are emitted for all major runtime events
- provider failures, tool failures, and retrieval failures are observable
- evaluation suite guards against regressions in correctness and fallback behavior

Delivery checklist:
- add FastAPI service endpoints and typed request/response models
- implement metrics exposure and structured logging for all major paths
- add tracing around provider, retrieval, and tool execution boundaries
- build benchmark and regression evaluation commands
- containerize only after service and evaluation flows are stable

Definition of done:
- the service runs locally and exposes stable API contracts
- logs, metrics, and traces are emitted for runtime, planner, tool, memory, and retrieval events
- evaluation and benchmark commands run as part of the engineering workflow
- operational behavior is documented well enough for another engineer to run and debug the system

## Phase 13: Deterministic Equation Solving

Objective:
Support solving simple equations and small linear systems without handing correctness to the LLM.

Scope:
- add an equation-solving capability for deterministic algebra
- support single-variable equations first
- support small linear systems such as two equations in two variables
- format solutions as variable bindings rather than scalar-only outputs

Examples:
- `solve x + 2 = 5`
- `solve 2x - 3 = 7`
- `a + b = 2 and a - b = 3`
- `find a and b`

Production concerns:
- parsing ambiguity
- deterministic validation of supported equation forms
- clear failure messages for unsupported or underdetermined systems
- stable output shape for variable assignments

Deliverables:
- `EquationTool` or equivalent deterministic algebra tool
- planner routing for equation-style requests
- reflector formatting for solved variable assignments
- tests for one-variable and two-variable linear systems

Explicit choices:
- keep equation solving separate from `math.expression`
- treat equation solving as a distinct deterministic capability with its own schema
- start with bounded linear forms rather than a full symbolic CAS
- return structured bindings such as `{ "a": 2.5, "b": -0.5 }`

Acceptance criteria:
- supported equation forms are solved deterministically
- unsupported equation forms fail predictably
- planner routes equation requests without confusing them with arithmetic evaluation
- tests cover valid systems, inconsistent systems, and ambiguous inputs

Delivery checklist:
- define the equation tool contract
- implement bounded equation parsing and solving
- add planner support for equation-style requests
- add reflector formatting for variable bindings
- document supported equation classes and limitations

Definition of done:
- simple deterministic equation solving works for supported inputs
- the capability is isolated behind its own tool boundary
- tests prove correctness for supported systems and predictable failure for unsupported ones

## Cross-Cutting Design Decisions

These should be decided early and then kept stable.

1. Tool contracts
- every tool has strict input/output schema
- tools return structured `ToolResult`, never free-form strings only
- implement schemas with `pydantic` at adapter boundaries and map them into domain models inside the application layer

2. Planner safety
- LLM planner can only choose allowlisted tools
- all plans are validated before execution

3. Determinism boundary
- tools compute
- LLM plans and explains
- LLM does not replace deterministic math engines

4. ReAct policy
- use structured ReAct, not free-form ReAct text
- only action fields are executable
- thoughts are treated as metadata for observability, not as trusted instructions

5. Memory policy
- short-term memory lives in runtime state
- long-term memory lives behind `MemoryStore`
- planner decides when to use memory, not runtime
- use `SQLite` first for long-term memory and introduce semantic retrieval only in the RAG phase

6. Retrieval policy
- retrieval is optional and explicit
- retrieved docs are treated as context, not truth by default
- explanations should cite retrieved sources
- use `ChromaDB` as the default local vector store behind the `Retriever` port

7. Provider flexibility
- every LLM provider sits behind `LLMClient`
- optional `LLMRouter` chooses model by task type or policy
- support OpenAI, Anthropic, Ollama, vLLM, LM Studio later without planner changes
- make provider routing config-driven so local and hosted models can coexist from the first LLM phase

## Recommended Order of Implementation

This order keeps the project coherent and teachable.

1. Phase 1
2. Phase 2
3. Phase 3
4. Phase 4
5. Phase 5
6. Phase 6
7. Phase 7
8. Phase 8
9. Phase 9
10. Phase 10
11. Phase 11
12. Phase 12
13. Phase 13

Do not introduce memory before the runtime loop is stable.
Do not introduce RAG before the LLM planner is safe.
Do not introduce MCP before local tools and ports are solid.

## Testing Strategy

Each phase should add tests, not just code.

- unit tests for each tool
- planner tests
- runtime integration tests
- fallback tests for LLM planner
- session memory tests
- persistence tests
- retrieval relevance tests
- end-to-end golden questions

Golden examples should include:
- arithmetic
- trig in degrees/radians
- vector dimension mismatch
- derivative explanation
- follow-up question using memory
- grounded answer using retrieved notes

## First Milestone

The first serious milestone should be:
- deterministic arithmetic, trig, and vector tools
- composed deterministic expressions with explicit trig mode
- retry-aware runtime
- clean architecture boundaries
- structured logs
- no LLM yet

That gives you a real base before complexity starts.

## Appendix: Standard Patterns Used

This project deliberately uses well-known agent patterns so the build is both teachable and production-relevant.

### ReAct

What it is:
- `reason -> act -> observe -> repeat`

How it is used here:
- introduced in structured form in Phase 5
- the LLM can produce short reasoning summaries and explicit tool actions
- the runtime only executes validated action fields

Why it is used:
- it is one of the standard agent orchestration patterns
- it teaches iterative tool use clearly
- it works well with reflection, retries, memory, and retrieval

Why not use free-form ReAct text:
- hard to validate safely
- fragile to parse
- not ideal for production execution

### RAG

What it is:
- retrieval-augmented generation
- retrieve relevant documents first, then generate or explain using them

How it is used here:
- introduced in Phase 10
- the agent retrieves formula sheets, notes, or worked examples before explanation

Why it is used:
- grounds responses in external material
- supports citations
- improves trustworthiness for explanation-heavy tasks

### Short-Term Memory

What it is:
- in-session state that lasts for one conversation or run

How it is used here:
- introduced in Phase 8
- stores recent questions, tool outputs, last answer, and preferences

Why it is used:
- supports follow-up questions
- makes multi-turn reasoning practical
- keeps context explicit inside the runtime

### Long-Term Memory

What it is:
- persistent storage of useful information across sessions

How it is used here:
- introduced in Phase 9
- stores user preferences, solved examples, and prior useful artifacts

Why it is used:
- enables personalization
- avoids repeating work
- supports continuity across sessions

### MCP

What it is:
- Model Context Protocol
- a standard way for models/agents to discover and use tools or context providers

How it is used here:
- introduced in Phase 11
- the agent can consume external MCP tools or expose its own capabilities through MCP

Why it is used:
- standard integration surface
- reduces custom one-off tool wiring
- makes the system interoperable with other agent ecosystems

### Fallback Planning

What it is:
- a deterministic or safer backup path when the primary planner fails

How it is used here:
- introduced alongside the LLM planner in Phase 5
- invalid or unsafe LLM plans fall back to deterministic planning

Why it is used:
- improves reliability
- keeps the system usable during LLM failures
- teaches that production agents should degrade gracefully rather than fail open
