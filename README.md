# Ticktone

**Universal Text-to-Sound Engine** · version `0.1.0`

Ticktone converts text into deterministic, mechanically inspired sound sequences. Characters select sound profiles; timing and procedural synthesis turn those events into a quiet typing-like texture.

Ticktone is **not** text-to-speech. It does not speak words, reproduce a human voice, use machine learning, call cloud services, or depend on pre-recorded sound libraries. There is no playback, GUI, or in-game runtime API in this release.

## Installation

From a local checkout:

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest
```

Python 3.12+ is required. Runtime dependencies are NumPy and SciPy only. Audio hardware is not required for generation, tests, or WAV export.

## Quick start

```python
from ticktone import Ticktone

engine = Ticktone()
audio = engine.generate("Hello World")
engine.export(audio, "hello.wav")
```

`generate()` returns an `AudioBuffer` with `samples`, `sample_rate`, `duration_seconds`, `peak`, and `to_metadata()`. It never plays sound.

## Modes and themes

Natural mode is the default. Set a device preset with `Natural`:

```python
from ticktone import Natural, Ticktone

engine = Ticktone(
    mode=Natural(
        device="mechanical_keyboard",
        impact=0.8,
        variation=0.4,
    )
)
audio = engine.generate("Hello World", speed=0.85)
```

Available Natural devices: `generic`, `mechanical_keyboard`, `membrane_keyboard`, `typewriter`, `terminal`, and `custom`. `generic` preserves the original default sound. Controls are `pitch`, `impact`, `depth`, `brightness`, `resonance`, `decay`, `noise`, `variation`, `spacing`, and `randomness`, each from `0.0` to `1.0` with `0.5` neutral.

Themes are selected with `theme=`:

```python
from ticktone import Cozy, RetroHorror, SciFi, Ticktone

cozy = Ticktone(theme=Cozy())
scifi = Ticktone(theme=SciFi())
horror = Ticktone(theme=RetroHorror(intensity="intense"))

cozy_audio = cozy.generate("Hello World")
scifi_audio = scifi.generate("Hello World")
horror_audio = horror.generate("Hello World")
```

`RetroHorror` accepts `subtle`, `moderate`, and `intense`. Built-in themes do not change character mapping; they change profiles, timing, effects, and renderer selection.

## Configuration

```python
from ticktone import AudioConfig, Ticktone, TimingConfig

engine = Ticktone(
    timing=TimingConfig(word_gap=0.20, punctuation_gap=0.32),
    audio=AudioConfig(sample_rate=48_000, amplitude=0.35, peak_limit=0.90, seed=7),
)
audio = engine.generate("Tick, tack.", speed=1.25)
```

`generate(speed=...)` accepts `0.5` to `2.0`. It scales gaps and boundary silence without changing pitch or individual event envelopes. `AudioConfig.seed` controls deterministic noise; it does not affect mapping decisions.

## Mapping and event context

Mapping is deterministic and case-insensitive. The built-in categories are sharp, soft, vowel, muted, space, punctuation, digit, and unknown. `DEFAULT_MAPPING` describes those rules as data.

```python
from ticktone import CharacterMapper

for event in CharacterMapper().map("Hi! Hi"):
    print(event.index, event.character, event.profile)
```

`SoundEvent` also carries `word_index`, `position`, and `repeat_count`. Built-in renderers currently ignore this metadata. Custom mapping is available through `CharacterGroup`, `MappingProfile`, `CharacterMapper`, `DEFAULT_MAPPING`, and `DEFAULT_PROFILES` without changing synthesis parameters. See `tests/unit/test_mapping_context.py` and `tests/unit/test_mapper.py` for compact examples.

## Godot offline CLI

Ticktone generates WAV assets offline with Python; Godot imports them as ordinary audio assets. A shipped Godot project does not need Python, a server, a plugin, or a native runtime bridge.

The CLI lives in the source checkout and source distribution, not as an installed console script:

```bash
python integrations/godot/generate_audio.py \
  --text "Hello World" \
  --theme retro_horror \
  --speed 1.0 \
  --output game_assets/hello.wav
```

Themes: `natural`, `retro_horror`, `cozy`, `scifi`. Parent directories are created automatically. The included `integrations/godot/demo/` project plays a generated WAV on start and replays it on `ui_accept`; it was checked with Godot 4.7 headless import/playback.

See [integrations/godot/README.md](integrations/godot/README.md) for options and GDScript usage.

## Current limitations

- No playback, async generation, interruption, streaming, or caching.
- No HTTP/WebSocket, Python SDK beyond the library API, node/agent adapter, or Godot plugin.
- Godot support is offline asset generation only; there is no runtime synthesis inside Godot.
- No phonetics, word semantics, syllable analysis, language packs, or Unicode expansion beyond the current fallback rules.
- Event context metadata is exposed but not yet used by renderers.
- WAV export is 16-bit mono only.

## Architecture

Core behavior lives in `src/ticktone/` and is independent of Godot, Node.js, web frameworks, and UI libraries. Integration-specific code stays under `integrations/`. See [docs/architecture/OVERVIEW.md](docs/architecture/OVERVIEW.md) and [docs/development/ROADMAP.md](docs/development/ROADMAP.md).

No machine learning, neural TTS, cloud APIs, or unnecessary frameworks are included.

## License

Ticktone is licensed under the [Apache License 2.0](LICENSE).
