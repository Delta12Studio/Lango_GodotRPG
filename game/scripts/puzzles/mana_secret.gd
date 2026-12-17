extends Node2D
## A secret that raises maximum mana (GameState.MANA_SECRETS). Awarded when the
## watched chest is looted, or when something calls open() on it.

@export var secret_id: StringName = &""
@export var watch: NodePath


func _ready() -> void:
	var w := get_node_or_null(watch)
	if w and w.has_signal(&"looted"):
		w.looted.connect(func(): open(), CONNECT_ONE_SHOT)


func open(silent := false) -> void:
	if silent:
		return
	GameState.award_mana_secret(secret_id)
