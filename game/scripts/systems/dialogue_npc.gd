class_name DialogueNPC
extends StaticBody2D
## Attach to an NPC (StaticBody2D with a collision shape and a sprite). When Kiana interacts,
## it starts the branching dialogue data/dialogue/<dialogue_id>.json.
## Optional: `face_player` flips a child "Sprite" toward Kiana while talking.

@export var dialogue_id: String = ""
## Shown instead when dialogue_id is empty (a one-liner NPC).
@export_multiline var line: String = ""
@export var speaker_name: String = ""
@export var face_player: bool = true


func interact(by: Node) -> void:
	if DialogueManager.is_active() or DialogueManager.just_ended():
		return
	if face_player and by is Node2D:
		var spr := get_node_or_null(^"Sprite") as Node2D
		if spr and "flip_h" in spr:
			spr.flip_h = (by as Node2D).global_position.x < global_position.x
	if dialogue_id != "":
		DialogueManager.start(dialogue_id, self)
	elif line != "":
		DialogueManager.say([line], speaker_name)
