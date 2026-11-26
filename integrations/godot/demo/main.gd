extends Node

@onready var player: AudioStreamPlayer = $Player

func _ready() -> void:
	player.stream = preload("res://assets/hello_world.wav")
	player.play()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept"):
		player.play()
