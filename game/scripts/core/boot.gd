extends Node
## First scene. Arena mode goes straight into the game, the other modes to the title screen.

const TITLE := "res://scenes/ui/title_screen.tscn"
const GAME := "res://scenes/core/main.tscn"


func _ready() -> void:
	print("Strive mode: ", GameMode.current())
	get_tree().change_scene_to_file.call_deferred(GAME if GameMode.is_arena() else TITLE)
