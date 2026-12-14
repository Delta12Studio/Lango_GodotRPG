class_name SecretMarker
extends Node2D
## Counts a secret as found (data/secrets.json "secrets") when its puzzle is solved:
## put it in a switch's / eye's `targets` (it gets open()), or point `watch` at a node
## whose `broken` / `hit` / `pressed` signal means "found" (a cracked rock, an eye...).
## Plays the secret chime and shows "You found a secret!" the first time.

@export var secret_id: StringName = &""
@export var watch: NodePath
@export var message: String = "You found a secret!"


func _ready() -> void:
	var w := get_node_or_null(watch)
	if w:
		for s in [&"broken", &"hit", &"pressed"]:
			if w.has_signal(s):
				w.connect(s, func(_a = null): open(), CONNECT_ONE_SHOT)
				break


func open(silent := false) -> void:
	if silent or GameState.is_secret_found(secret_id):
		GameState.find_secret(secret_id)   # an old save that solved it before secrets existed
		return
	GameState.find_secret(secret_id)
	SecretMarker.announce(self, message)


## The "found a secret" cue, shared with SecretEntrance.
static func announce(from: Node, text: String) -> void:
	Audio.sfx(&"secret")
	var hud := from.get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast") and text != "":
		hud.toast(text)
