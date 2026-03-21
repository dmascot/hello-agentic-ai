# Phase 11 MCP Integration

This document explains what exists in the repository after Phase 11 and what remains intentionally limited.

Phase 11 adds a clean boundary for consuming external MCP-backed tools through the same runtime model as local tools.

## What Phase 11 Includes

Phase 11 introduces:

- an `MCPClient` port
- an `MCPToolCapability` domain model
- an MCP-backed tool proxy that looks like a normal runtime tool
- an MCP factory for backend selection
- allowlisting of discovered MCP tool names in the planner

Phase 11 does not yet introduce:

- networked MCP transport
- exposing this agent's own capabilities over MCP
- deterministic planner routing for specific MCP capabilities
- dynamic remote schema negotiation beyond the current capability model

## Core Design

The runtime still works the same way:

1. build the tool registry
2. optionally discover MCP capabilities
3. wrap those capabilities as normal tools
4. let the planner choose among local and MCP-backed tools
5. execute through the same tool executor path

This keeps MCP behind a dedicated port while preserving the same validation and observation flow used for local tools.

## MCP Port

The MCP port lives at:

- [`src/application/ports/mcp_client.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/application/ports/mcp_client.py)

The domain capability model lives at:

- [`src/domain/mcp.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/domain/mcp.py)

## Current Backend

The first backend is a static in-process adapter:

- [`src/adapters/mcp/static.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/mcp/static.py)

It exposes one capability:

- `mcp.math.square`

Its current contract is:

```json
{"value": 7}
```

and it returns:

```json
{"value": 49.0}
```

This is deliberately small. The point of Phase 11 is the boundary and wiring, not broad MCP functionality yet.

## MCP Tool Proxy

Discovered MCP capabilities are wrapped by:

- [`src/adapters/tools/mcp_proxy.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/adapters/tools/mcp_proxy.py)

The proxy exposes:

- `name`
- `description`
- `contract`
- `run(args)`

so the runtime can treat MCP-backed tools the same way it treats local tools.

## Runtime Wiring

The MCP backend is selected in:

- [`src/infra/mcp_factory.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/infra/mcp_factory.py)

and wired into the CLI in:

- [`src/infra/main.py`](/Users/dvadgama/workspace/repos/dmascot/github/hello-agentic-ai/src/infra/main.py)

Current behavior:

- if `MATH_TUTOR_MCP_BACKEND=none`, no MCP tools are added
- if `MATH_TUTOR_MCP_BACKEND=static`, the static capability list is loaded
- discovered MCP tool names are appended to the LLM planner allowlist

## Configuration

MCP is controlled by:

- `MATH_TUTOR_MCP_BACKEND`

Example:

```bash
export MATH_TUTOR_MCP_BACKEND=static
```

## Known Limitations

Current Phase 11 boundaries:

- the only backend is a static adapter used to prove the architecture
- deterministic planner logic does not yet route natural-language requests specifically to MCP tools
- MCP capabilities are most useful today through LLM planning or direct tool-level tests
- transport, auth, and remote failure handling remain later work

## Tests

Phase 11 adds coverage for:

- MCP capability discovery
- MCP tool invocation
- MCP factory wiring
- planner allowlisting of extra MCP tool names
- CLI wiring with MCP disabled in existing tests

## Summary

After Phase 11, the repository can consume external MCP-style capabilities through a dedicated port and execute them through the same runtime model as local tools, while keeping the first backend intentionally small and replaceable.
