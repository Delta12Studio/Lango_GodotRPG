@tool
extends VillageProp
## The old well in Willowbrook: interact, pick "Climb down" and Kiana goes down the rope
## into the Bottom of the Old Well (a secret cave, data/secrets.json "old_well").

@export var dialogue_id: String = "old_well"
@export_file("*.tscn") var target_area: String = "res://scenes/levels/well_bottom.tscn"
@export var target_spawn: StringName = &"start"


func _ready() -> void:
	super._ready()
	if not Engine.is_editor_hint():
		DialogueManager.dialogue_event.connect(_on_event)


func interact(_by: Node) -> void:
	DialogueManager.start(dialogue_id, self)


func _on_event(event_name: String, args: Dictionary) -> void:
	if event_name != "climb_well" or args.get("speaker") != self:
		return
	await DialogueManager.dialogue_ended
	if GameState.find_secret(&"old_well"):
		SecretMarker.announce(self, "A secret way down the old well!")
	var main := get_tree().get_first_node_in_group(&"main")
	if main:
		Audio.sfx(&"stairs")
		main.call_deferred(&"change_area", target_area, target_spawn)
