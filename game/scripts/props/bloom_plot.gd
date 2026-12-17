extends VillageProp
## A small, persistent bloom secret. The spell's landing point must reach the plot.
@export var secret_id: StringName
const EMPTY_POT := preload("res://assets/props/village/clay_pot.png")


func _ready() -> void:
	super()
	if GameState.is_secret_found(secret_id):
		return
	add_to_group(&"living_bloom")
	var plant := $Sprite as Sprite2D
	if secret_id == &"home_bloom":
		plant.texture = EMPTY_POT
		plant.offset.y = -EMPTY_POT.get_height() / 2.0
	else:
		plant.modulate = Color(0.9, 0.65, 0.43)
		plant.scale = Vector2(0.9, 0.6)


func interact(_by: Node) -> void:
	if GameState.is_secret_found(secret_id):
		GameState.say("Fresh green leaves. A little magic goes a long way.")
	elif secret_id == &"home_bloom":
		GameState.say("A tiny shoot in the dry soil. Could a healing spell coax it into bloom?")
	else:
		GameState.say("The roots are still alive. Perhaps the seedling can be healed.")


func bloom_at(spot: Vector2) -> void:
	if global_position.distance_to(spot) > 24 or not GameState.find_secret(secret_id):
		return
	remove_from_group(&"living_bloom")
	var plant := $Sprite as Sprite2D
	plant.texture = texture
	plant.offset.y = -texture.get_height() / 2.0
	plant.modulate = Color.WHITE
	plant.scale = Vector2.ONE
	VFX.spawn(&"collect-burst", global_position + Vector2.UP * 10)
	var before := GameState.glimmers
	GameState.add_glimmers(10)
	var label := "A flower for home" if secret_id == &"home_bloom" else "Bram's last seedling"
	SecretMarker.announce(self, "%s!  +%d Glimmers" % [label, GameState.glimmers - before])
