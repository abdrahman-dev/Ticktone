# AI Agent Compatibility (Planned)

> **Status: planned.** No CLI, HTTP endpoint, WebSocket endpoint, or agent protocol is implemented yet.

AI Agent compatibility is an architectural requirement for Ticktone. Agents should be able to discover and use Ticktone through documented, predictable interfaces without depending on Python internals.

## Design Principles

- Prefer machine-readable, JSON-compatible inputs and outputs.
- Define explicit operations with stable names and documented parameters.
- Return predictable error responses with consistent structure.
- Keep configuration machine-readable.
- Separate agent-facing contracts from core engine internals.
- Keep adapters optional so the core remains framework-independent.

## JSON Contracts (Planned)

Future interfaces should use JSON-compatible data shapes. An illustrative, non-functional request shape:

```json
{
  "operation": "generate",
  "text": "hello",
  "options": {
    "volume": 0.4,
    "speed": 1.0
  }
}
```

This example documents intent only. No operation is implemented in the foundation phase.

## CLI Access (Planned)

A future CLI adapter should accept structured input and emit structured output suitable for scripting and agents. It should support explicit operations, help text, and machine-readable errors.

## HTTP and WebSocket (Planned)

HTTP and WebSocket interfaces are future options, not current features. When implemented, they should expose documented endpoints, versioned contracts, and predictable error responses. HTTP may suit request/response generation; WebSocket may suit streaming or interruption scenarios.

## Potential MCP Compatibility

Model Context Protocol (MCP) or similar agent protocols may be useful future adapters. They are intentionally not added now. The current requirement is only that public contracts are documented and machine-readable enough for such adapters to be added later without redesigning the core.

## Current Status

- Planned: JSON contracts, CLI, HTTP/WebSocket, potential MCP adapter.
- Not implemented: any agent-facing interface.
