class_name Sign
extends StaticBody2D
## Readable sign / NPC stub: interact shows `text` via GameState.say (the dialogue UI listens).

@export_multiline var text: String = "..."

func interact(_by: Node) -> void:
	GameState.say(text)
