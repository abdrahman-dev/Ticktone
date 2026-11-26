# Godot Integration

> **Status: offline asset generation is implemented.** A Godot plugin, GDScript runtime API, GDExtension, or native runtime bridge does not exist yet. See [the Godot integration README](../../integrations/godot/README.md).

## Why Godot Is the Primary Target

Godot is Ticktone's primary future integration target because Ticktone is intended for use in game projects. Games need lightweight, low-latency, deterministic sound behavior that can be triggered from gameplay logic without heavyweight dependencies.

## Runtime Independence Requirement

A shipped Godot game must not require:

- A Python installation
- A separately running Python server
- A cloud service
- An external TTS engine

Python is the development and reference implementation language only. Any future Godot integration must be self-contained or ship a native runtime component.

## Desired GDScript Runtime Experience (Not Implemented)

The future GDScript surface should be simple and predictable. An illustrative, non-functional example of the intended style:

```gdscript
# Illustrative only — not available yet.
var ticktone := Ticktone.new()
ticktone.set_volume(0.4)
ticktone.set_speed(1.2)
ticktone.play_text("hello, world")
ticktone.interrupt()
```

Design goals for the API:

- Text-to-sound generation from a single call
- Playback control (play, stop, interrupt)
- Volume and speed configuration
- Interruptible playback
- Asynchronous generation
- Streaming text chunks
- Audio caching
- Predictable error responses

## Possible Future Approaches

No final approach has been selected. Each option requires technical validation.

### GDScript Integration

A pure GDScript adapter could offer the simplest developer experience and easiest distribution. It may be sufficient if synthesis can be implemented or invoked efficiently from GDScript.

### GDExtension

A GDExtension could provide native performance and tighter engine integration while keeping the Godot-facing API in GDScript. This would need validation against Ticktone's latency and portability goals.

### Standalone Native Runtime

A standalone native runtime could be shared by Godot, other game engines, and non-Godot tools through a documented interface. This offers the strongest reuse story but requires the most engineering effort.

## Integration Boundary

Godot-specific code belongs under `integrations/godot/`, never in the core. The core must remain usable independently, and adapter logic must translate Godot requests into stable public contracts.

## Current Status

- Implemented: offline WAV generation through `integrations/godot/generate_audio.py`.
- Available now: generated WAV assets used by Godot's standard `AudioStreamPlayer`.
- Planned: GDScript-friendly API, playback control, async generation, streaming, caching.
- Not implemented: plugin, native extension, runtime binary, live Python generation inside Godot.
