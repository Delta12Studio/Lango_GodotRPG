extends StaticBody2D
## Grounded at the front of the furniture, like Willowbrook's outdoor props.
var label := ""
var description := ""
signal rest_requested

func interact(_by: Node) -> void:
	if not rest_requested.get_connections().is_empty():
		rest_requested.emit()
	elif description != "":
		GameState.say(description)
