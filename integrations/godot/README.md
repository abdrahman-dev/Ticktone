# Godot Offline Integration

Ticktone generates WAV assets offline with Python. Godot then imports those WAVs as ordinary audio assets and plays them with `AudioStreamPlayer`.

The shipped Godot project does **not** need Python, a Python server, a GDExtension, or any native runtime bridge. There is no Godot plugin in this MVP.

## Requirements

- Python 3.12 or newer
- Ticktone installed from the repository root
- Godot 4.x for the demo project

Install Ticktone in development:

```bash
python -m pip install -e .
```

## Generate a WAV

Run the tool from the repository root:

```bash
python integrations/godot/generate_audio.py --text "Hello World" --theme retro_horror --speed 1.0 --output demo_assets/hello.wav
```

Parent directories are created automatically. A different deterministic seed produces a repeatable result:

```bash
python integrations/godot/generate_audio.py --text "Take Me Home" --theme cozy --seed 7 --output demo_assets/take_me_home.wav
```

Full help:

```bash
python integrations/godot/generate_audio.py --help
```

## Options

| Option | Required | Default | Description |
| --- | --- | --- | --- |
| `--text` | yes | — | Text to convert into an audio sequence. |
| `--output` | yes | — | Destination `.wav` path. Parent directories are created. |
| `--theme` | yes | — | One of `natural`, `retro_horror`, `cozy`, `scifi`. |
| `--speed` | no | `1.0` | Generation speed from `0.5` to `2.0`. |
| `--seed` | no | `0` | Non-negative deterministic noise seed. |

Identity notes:

- `natural` uses `Natural()` with its default `generic` preset.
- `retro_horror` uses `RetroHorror()` with its default `moderate` intensity.
- `cozy` uses `Cozy()`.
- `scifi` uses `SciFi()`.

## Use the WAV in Godot

1. Copy the generated `.wav` into your Godot project, for example `res://assets/hello_world.wav`.
2. Open the project in Godot 4.x. Godot will import the WAV and create its `.import` metadata.
3. Add an `AudioStreamPlayer` node.
4. Assign the imported WAV as the player's `Stream`, or set it from a script.

Minimal GDScript example:

```gdscript
extends Node

@onready var player: AudioStreamPlayer = $Player

func _ready() -> void:
	player.stream = preload("res://assets/hello_world.wav")
	player.play()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept"):
		player.play()
```

## Included Demo

```text
integrations/godot/demo/
├── project.godot
├── main.tscn
├── main.gd
└── assets/
    └── hello_world.wav
```

Open `integrations/godot/demo/project.godot` with Godot 4.x. The scene plays the generated WAV on start and replays it when `ui_accept` is pressed.

## Limitations

- Generation is offline only. The CLI is a development tool, not an in-game API.
- No runtime synthesis, plugin, GDExtension, streaming, caching, or playback control is implemented.
- The demo was checked with Godot 4.7 headless import/playback; it still only demonstrates the offline asset workflow.
- Generated files are static WAV assets. Regenerate them when text or settings change.
