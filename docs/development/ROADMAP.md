# Development Roadmap

This roadmap defines the intended development sequence. No artificial deadlines are assigned.

## Phase 0 — Foundation

**Complete.**

- Project setup and package configuration
- Architecture definition and module boundaries
- Documentation and development rules
- Tooling: pytest, Ruff, Hatchling, editable installs
- Validation of Python version, imports, checks, and tests

No sound engine functionality is included in this phase.

## Phase 1 — Core MVP

**Complete.**

- Character mapping
- Sound profile definitions
- Timing engine
- Procedural synthesis
- WAV export

Core logic must be testable without audio hardware.

## Phase 2 — Sound Themes

**Complete.**

- Natural Mode with five device presets and normalized sound controls
- Reusable sound theme contract
- Retro Horror theme with `subtle`, `moderate`, and `intense` levels
- Theme-driven profiles, synthesis effects, timing, and rhythm
- Per-generation speed control that scales spacing without altering pitch or event timbre
- Default sound output remains unchanged when no theme is selected

## Phase 3 — Runtime

**Next phase.**

- Real-time playback
- Asynchronous operations
- Interruptible playback
- Audio caching
- Streaming-oriented runtime design

Playback remains optional for automated tests.

## Phase 4 — Python SDK and CLI

- Stable public Python API
- Command-line interface
- JSON input and output
- Documented error responses

## Phase 5 — Godot Integration

- GDScript developer experience
- Playback control, volume, speed, interruption, async generation, streaming chunks, and caching surface
- Self-contained runtime strategy
- Technical validation of GDScript, GDExtension, and standalone native runtime options

No final native technology is selected before validation.

## Phase 6 — External Integrations

- Node.js integration
- HTTP API
- WebSocket interface
- AI Agent adapters
- Additional engine adapters

## Phase 7 — Native Runtime

- Evaluate whether a native runtime is justified
- Implement a native runtime if validation supports it
- Ensure native implementations honor the same public contracts as the Python reference implementation
- Preserve the requirement that shipped Godot games do not need Python
