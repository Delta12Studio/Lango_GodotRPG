class_name Sign
extends StaticBody2D
## Readable sign / NPC stub: interact shows `text` via GameState.say (the dialogue UI listens).

@export_multiline var text: String = "..."

func interact(_by: Node) -> void:
	if GameMode.is_arena():
		ArenaMode.open_menu(get_tree(), "controls")   # no dialogue box there
		return
	GameState.say(text)
