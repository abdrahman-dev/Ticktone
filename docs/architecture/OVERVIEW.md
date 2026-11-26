# Architecture Overview

Ticktone is organized into three deliberately separated layers. The Core Engine described below is implemented through Phase 2; the integration layers remain planned.

## Core Engine

The Core Engine owns all engine behavior:

- Text processing
- Character and phonetic mapping
- Sound profile selection
- Sound mode selection, including Natural Mode
- Reusable sound theme selection
- Sound event generation with character and word context metadata
- Timing and sequencing, including per-generation pacing
- Procedural audio synthesis with separate Natural device and RetroHorror renderers
- Audio configuration

The core must remain independent of Godot, Node.js, HTTP frameworks, UI libraries, and any specific application framework. It should be usable as a reference implementation in Python and reproducible by future native implementations.

Implemented internal areas:

- `src/ticktone/core/` — engine orchestration, timing, and event sequencing
- `src/ticktone/audio/` — audio config, buffer, renderer dispatch, and WAV export
- `src/ticktone/mapping/` — character-to-profile mapping
- `src/ticktone/profiles/` — sound profile definitions
- `src/ticktone/modes/` — Natural Mode presets and sound controls
- `src/ticktone/themes/` — reusable theme contract and Retro Horror configuration

Still planned:

- `src/ticktone/runtime/` — playback/runtime abstractions
- `src/ticktone/interfaces/` — public contract definitions
- `src/ticktone/sdk/` — Python-facing SDK surface

## Integration Layer

The Integration Layer exposes stable, documented interfaces. It translates between public contracts and core behavior without leaking core internals. Planned interfaces include:

- Python SDK
- Godot integration
- HTTP API
- WebSocket interface
- CLI and JSON-based interfaces
- Future native runtime

No integration is implemented as of Phase 2.

## Adapters and SDKs

Adapters translate external application requests into the core engine's public interfaces. Adapter-specific logic stays outside the core.

Planned adapter locations:

- `integrations/godot/` — Godot-facing adapter
- `integrations/nodejs/` — Node.js-facing adapter
- `integrations/examples/` — integration examples
- `adapters/cli/` — command-line adapter
- `adapters/http/` — HTTP adapter

## Separation of Responsibilities

- Core code never imports adapter or framework code.
- Adapters never reimplement engine behavior.
- Public contracts are documented and versioned independently of internals.
- JSON-compatible data shapes are preferred for cross-language boundaries.
- Invalid input is handled explicitly at boundary points.

## Cross-Language Architecture

Python is the initial reference implementation, not a permanent runtime dependency for every consumer. The architecture is designed around stable, language-neutral contracts:

1. External clients send a documented request (preferably JSON-compatible).
2. An adapter validates and translates the request.
3. The Integration Layer maps it to the core public contract.
4. The Core Engine produces a documented result (events, audio buffer, or export metadata).
5. The adapter converts the result into the client's expected form.

This allows future native implementations to satisfy the same contracts without requiring Python at runtime.

## Future Native Runtime Strategy

Godot is the primary target, and a shipped game must not require Python or a separate Python server for basic Ticktone functionality. Candidate approaches to evaluate later:

- **GDScript integration** — simplest developer experience, but may be limited for low-level audio work.
- **GDExtension** — native integration inside Godot with better performance potential.
- **Standalone native runtime** — reusable by Godot and other engines through a documented interface.

No final native technology has been selected. A technical validation phase is required before committing to one.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph External["External Consumers (planned)"]
        Godot["Godot"]
        PythonApp["Python apps"]
        Node["Node.js apps"]
        Agents["AI agents"]
    end

    subgraph Adapters["Adapters & SDKs (planned)"]
        GodotAdapter["Godot adapter"]
        PythonSDK["Python SDK"]
        NodeSDK["Node.js SDK"]
        CLI["CLI + JSON"]
        HTTP["HTTP / WebSocket"]
    end

    subgraph Integration["Integration Layer (planned)"]
        Contracts["Stable public contracts"]
        DTOs["JSON-compatible data shapes"]
    end

    subgraph Core["Core Engine (implemented)"]
        Text["Text processing"]
        Map["Mapping"]
        Profiles["Profiles"]
        Modes["Sound modes"]
        Themes["Sound themes"]
        Timing["Timing"]
        Synth["Procedural synthesis"]
        Audio["Audio configuration"]
    end

    Godot --> GodotAdapter
    PythonApp --> PythonSDK
    Node --> NodeSDK
    Agents --> CLI
    Agents --> HTTP

    GodotAdapter --> Contracts
    PythonSDK --> Contracts
    NodeSDK --> Contracts
    CLI --> DTOs
    HTTP --> DTOs

    Contracts --> Text
    DTOs --> Text
    Text --> Map
    Map --> Profiles
    Modes --> Profiles
    Themes --> Profiles
    Themes --> Timing
    Profiles --> Timing
    Timing --> Synth
    Synth --> Audio
```
