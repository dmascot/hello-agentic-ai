# Phase 9 Long-Term Memory

This document explains what exists in the repository after Phase 9 and how it relates to Phase 8 short-term memory.

Phase 9 adds persisted memory across runs through a storage port and a local SQLite adapter.

## What Phase 9 Includes

Phase 9 introduces:

- a `MemoryStore` port
- a typed `MemoryRecord`
- a local SQLite memory adapter
- runtime hydration of preferences and relevant prior examples
- runtime persistence of preferences and successful solved examples

Phase 9 does not introduce:

- semantic retrieval
- cross-user isolation policies beyond a simple namespace string
- hidden automatic memory usage outside runtime/state flow

## Core Design

Long-term memory does not replace short-term memory.

The intended split is:

- short-term memory:
  - in-process
  - fast conversational continuity
  - exposed through `--session`

- long-term memory:
  - persisted across runs
  - loaded into session state at the start of a run
  - used to seed preferences and relevant prior examples

So `--session` is still useful. It keeps a live conversation coherent, while long-term memory helps future runs start with useful context.

## MemoryStore

The storage port lives at:

- [`src/application/ports/memory_store.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/application/ports/memory_store.py)

The persisted record model lives at:

- [`src/domain/memory.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/domain/memory.py)

Current stored artifacts:

- preferences such as `angle_mode`
- successful solved examples

## SQLite Adapter

The first concrete adapter is:

- [`src/adapters/memory/sqlite.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/memory/sqlite.py)

It stores:

- preferences in a dedicated table
- solved examples in a dedicated table

Retrieval is lexical and lightweight for now:

- normalize query text
- match against prior question and answer text
- return only a bounded number of recent relevant examples

That keeps Phase 9 simple and explicit. Semantic retrieval belongs in the RAG phase.

Because storage sits behind `MemoryStore`, this design can evolve to a different database later, for example:

- `SQLite` for development
- `PostgreSQL` for production

without changing application-layer memory flow.

## Runtime Behavior

`AgentRuntime` now supports optional long-term memory:

1. load preferences for the current namespace
2. retrieve relevant example memory hits for the current user message
3. merge those into `AgentState`
4. run normal planning and execution
5. persist updated preferences and successful solved examples

This means planners still consume explicit state. Memory does not bypass runtime or planner boundaries.

## Configuration

Long-term memory is controlled by:

- `MATH_TUTOR_MEMORY_BACKEND`
- `MATH_TUTOR_MEMORY_DATABASE_PATH`
- `MATH_TUTOR_MEMORY_NAMESPACE`
- `MATH_TUTOR_MEMORY_RETRIEVAL_LIMIT`

Example:

```bash
export MATH_TUTOR_MEMORY_BACKEND=sqlite
export MATH_TUTOR_MEMORY_DATABASE_PATH=.state/math_tutor_memory.sqlite3
export MATH_TUTOR_MEMORY_NAMESPACE=default
export MATH_TUTOR_MEMORY_RETRIEVAL_LIMIT=3
```

## Planner Behavior

`MathPlanner` benefits mainly through loaded preferences, for example remembered trig mode.

`LLMPlanner` receives a bounded state summary that now includes:

- preferences
- recent tool results
- memory hits

That gives the planner grounded prior context without dumping all history.

## Tests

Phase 9 adds coverage for:

- SQLite preference/example persistence
- memory store factory wiring
- runtime persistence and cross-run retrieval behavior

## Known Limitations

Current Phase 9 boundaries:

- retrieval is lexical, not semantic
- memory namespaces are simple strings, not yet tied to auth or tenancy
- only selected artifacts are persisted
- `--session` is still needed for the best live follow-up experience inside one process

## Summary

After Phase 9, the repository can persist useful memory across runs while keeping memory explicit, bounded, and swappable behind a storage port.
