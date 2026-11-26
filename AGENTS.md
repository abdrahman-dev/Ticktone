# AGENTS.md

Mandatory development rules for Ticktone.

## Project Identity

Ticktone is a lightweight, universal, procedural text-to-sound engine. It converts text into subtle, mechanically inspired audio sequences influenced by characters and their phonetic characteristics.

Ticktone is **not** a traditional Text-to-Speech engine. It does not speak words, reproduce a human voice, use AI models or neural networks, call cloud TTS services, or rely on pre-recorded sound libraries as its primary sound-generation mechanism. The intended result is a quiet electronic typing mechanism rather than spoken language.

Python is the initial development language and reference implementation. It is not a permanent runtime requirement for every integration.

## Architectural Boundaries

- The core engine must remain framework-independent. It must not depend on Godot, Node.js, HTTP frameworks, UI libraries, or any specific application framework.
- Integration-specific code must stay outside the core.
- Public interfaces must be documented.
- Use stable contracts between components.
- Prefer JSON-compatible contracts for cross-language communication.
- Do not introduce unnecessary abstractions.
- Keep three layers clearly separated: Core Engine, Integration Layer, and Adapters/SDKs.
- Adapters translate external application requests into the core engine's public interfaces; adapter-specific logic never leaks into the core.

## Integration-First Design

- Every public feature should be designed with external integration in mind.
- Godot is the primary integration target.
- Python must not become a mandatory runtime dependency for shipped games. A shipped Godot game must not require a Python installation or a separately running Python server for basic Ticktone functionality.
- AI Agent compatibility is an architectural requirement, not an afterthought.
- Do not couple core functionality to a specific application.
- Design public contracts so future native implementations and runtime adapters can replace the reference implementation without redesigning the project.
- Evaluate future Godot delivery options (GDScript, GDExtension, standalone native runtime) without selecting or implementing a final native technology before technical validation.

## Code Quality

- Python type hints are mandatory.
- Use focused modules and small functions.
- Handle invalid inputs explicitly.
- Avoid global mutable state.
- Document public APIs.
- Maintain predictable behavior.
- Prefer procedural generation and minimal dependencies.
- Keep public APIs stable and versioned where appropriate.

## Performance

- Prioritize low latency.
- Avoid unnecessary allocations.
- Support asynchronous operations where appropriate.
- Design for future streaming and interruption.
- Keep the runtime lightweight.

## Testing

- Separate unit and integration tests.
- Test core logic independently of audio hardware.
- Do not require physical audio devices for automated tests.
- Never claim tests passed unless they were actually executed.

## Agent Workflow

- Inspect existing files before modifications.
- Preserve existing user work.
- Work only within the requested scope.
- Do not implement future phases prematurely.
- Do not build GUIs or unrelated services.
- Do not generate audio or launch playback unless explicitly requested.
- Do not create or build native binaries unless explicitly requested.
