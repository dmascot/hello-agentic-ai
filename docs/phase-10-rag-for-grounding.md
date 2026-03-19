# Phase 10 RAG for Grounding

This document explains what exists in the repository after Phase 10 and what remains intentionally limited.

Phase 10 adds a retrieval boundary for grounding explanations in external documents.

## What Phase 10 Includes

Phase 10 introduces:

- a `Retriever` port
- a `Document` model
- a local document retriever
- retrieval-fed explanation prompts
- citation output in explanation mode when retrieved documents are used

Phase 10 does not yet introduce:

- semantic embeddings
- `ChromaDB`
- ingestion pipelines beyond a local document directory
- retrieval-aware planning steps in the runtime loop

## Core Design

Retrieval is currently attached to explanation mode.

The flow is:

1. solve the request deterministically
2. retrieve bounded relevant documents for the user message
3. pass those documents into the explainer prompt
4. return explanation text plus citations

This keeps grounding explicit while preserving the tool-first solve path.

## Retriever Port

The retrieval port lives at:

- [`src/application/ports/retriever.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/application/ports/retriever.py)

The document model lives at:

- [`src/domain/document.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/domain/document.py)

## Local Retriever

The first concrete retriever is:

- [`src/adapters/retrieval/local.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/retrieval/local.py)

Current behavior:

- scans local `.md` and `.txt` files
- uses lightweight lexical term overlap
- returns a bounded top-k set of documents
- exposes document ID, title, content, and source path

This is intentionally simple. Semantic retrieval remains a later upgrade.

## Explanation Behavior

`LLMExplainer` now accepts an optional retriever and includes retrieved documents in the explainer prompt.

The explainer response shape is now:

```json
{"explanation":"...","citations":["doc_id"]}
```

When retrieved documents are used:

- the LLM can cite document IDs
- the CLI prints a `Sources:` line after the explanation
- debug output can show retrieved document metadata

## Configuration

Retrieval is controlled by:

- `MATH_TUTOR_RETRIEVAL_BACKEND`
- `MATH_TUTOR_RETRIEVAL_CORPUS_PATH`
- `MATH_TUTOR_RETRIEVAL_TOP_K`

Example:

```bash
export MATH_TUTOR_RETRIEVAL_BACKEND=local
export MATH_TUTOR_RETRIEVAL_CORPUS_PATH=docs/retrieval
export MATH_TUTOR_RETRIEVAL_TOP_K=3
```

## Known Limitations

Current Phase 10 boundaries:

- retrieval is lexical rather than semantic
- grounding is currently used by the explainer path, not yet by a dedicated planner retrieve step
- citations depend on model compliance with the explanation schema
- document ingestion is still just local file scanning

## Tests

Phase 10 adds coverage for:

- local retriever relevance
- explainer citation handling
- retriever factory wiring
- retrieval settings

## Summary

After Phase 10, the repository can ground explanations in local documents through an explicit retrieval boundary, while keeping retrieval bounded and replaceable for later semantic upgrades.
