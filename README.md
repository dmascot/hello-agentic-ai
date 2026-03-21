# Math Tutor Agent

Math Tutor Agent is a phase-based educational and production-minded agent build.

## Phase 0

Phase 0 establishes the engineering baseline:

- clean architecture package layout
- typed settings
- structured logging bootstrap
- testing and CI scaffolding

## Local Development

```bash
uv sync --group dev
uv run pytest
uv run ruff check .
```

## CLI Usage

Single turn:

```bash
uv run python -m infra.main "2 + 2"
```

Equation solving examples:

```bash
uv run python -m infra.main "solve x + 2 = 5"
uv run python -m infra.main "a + b = 2 and a - b = 3"
```

Single turn with explanation:

```bash
uv run python -m infra.main --explain "sin(pi/2) + 2"
```

Interactive session mode:

```bash
uv run python -m infra.main --session
```

Interactive session mode with explanation:

```bash
uv run python -m infra.main --session --explain
```

You can also seed the first turn:

```bash
uv run python -m infra.main --session "sin(pi/2)"
```

In session mode, short-term memory stays alive for follow-ups such as:

- `now do it in degrees`
- `show me the norm too`
- `scale it by 2`

Exit the session with `quit`, `exit`, or `Ctrl-D`.

Long-term memory is separate from `--session`:

- `--session` keeps live in-process context for one conversation
- long-term memory persists selected preferences and solved examples across runs

## LLM Configuration

Example Ollama setup:

```bash
export MATH_TUTOR_LLM_PROVIDER=ollama
export MATH_TUTOR_LLM_MODEL=qwen3
export MATH_TUTOR_LLM_BASE_URL=http://127.0.0.1:11434/api/chat
export MATH_TUTOR_LLM_TIMEOUT_SECONDS=120
export MATH_TUTOR_LLM_DEBUG=true
```

Optional prompt selection:

```bash
export MATH_TUTOR_LLM_PROMPT_NAME=v3
export MATH_TUTOR_LLM_EXPLAIN_PROMPT_NAME=default
```

## Long-Term Memory Configuration

Enable SQLite-backed memory:

```bash
export MATH_TUTOR_MEMORY_BACKEND=sqlite
export MATH_TUTOR_MEMORY_DATABASE_PATH=.state/math_tutor_memory.sqlite3
export MATH_TUTOR_MEMORY_NAMESPACE=default
export MATH_TUTOR_MEMORY_RETRIEVAL_LIMIT=3
```

This persists selected preferences and solved examples across runs. It complements `--session`; it does not replace it.

## Retrieval Configuration

Enable local retrieval for grounded explanations:

```bash
export MATH_TUTOR_RETRIEVAL_BACKEND=local
export MATH_TUTOR_RETRIEVAL_CORPUS_PATH=docs/retrieval
export MATH_TUTOR_RETRIEVAL_TOP_K=3
```

When retrieval is enabled and `--explain` is used, the explainer can cite retrieved documents and the CLI prints:

```text
Sources: doc_id
```

## MCP Configuration

Enable the current static MCP backend:

```bash
export MATH_TUTOR_MCP_BACKEND=static
```

This adds discovered MCP capabilities into the same runtime tool registry and LLM planner allowlist used for local tools.

Current Phase 11 note:

- the first backend is intentionally small
- it exposes `mcp.math.square`
- deterministic parsing does not yet route plain natural-language requests directly to MCP capabilities

## API Usage

Phase 12 adds a FastAPI app at:

- `src/infra/api.py`

Example local run:

```bash
uv run uvicorn infra.api:app --reload
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Solve request:

```bash
curl -X POST http://127.0.0.1:8000/solve \
  -H 'content-type: application/json' \
  -d '{"user_message":"2 + 2","explain":false}'
```

Debug solve request with internal execution details:

```bash
curl -X POST 'http://127.0.0.1:8000/solve?debug=true' \
  -H 'content-type: application/json' \
  -d '{"user_message":"2 + 2","explain":false}'
```

Metrics:

```bash
curl http://127.0.0.1:8000/metrics
```

Relevant settings:

```bash
export MATH_TUTOR_TELEMETRY_BACKEND=default
export MATH_TUTOR_API_HOST=127.0.0.1
export MATH_TUTOR_API_PORT=8000
```
