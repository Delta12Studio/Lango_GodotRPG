class_name Bush
extends StaticBody2D
## Cuttable bush: one sword hit removes it (may drop a heart). Grows back on area reload.

@export var drop_chance: float = 0.15
@export var glimmer_chance: float = 0.3


func _ready() -> void:
	collision_layer = 1
	var hb := get_node_or_null(^"Hurtbox") as Hurtbox
	if hb:
		hb.hurt.connect(func(_h): _cut())


var _is_cut := false


func _cut() -> void:
	if _is_cut:
		return
	_is_cut = true
	Audio.sfx(&"bush_cut")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"grass-cut", global_position + Vector2(0, -6), 0.0)
	var roll := randf()
	if roll < drop_chance:
		var h: Node2D = load("res://scenes/props/heart_pickup.tscn").instantiate()
		h.position = position
		get_parent().call_deferred(&"add_child", h)
	elif roll < drop_chance + 0.2:
		_drop_ammo()
	elif roll < drop_chance + 0.2 + glimmer_chance:
		GlimmerPickup.drop(get_parent(), position, 1)
	queue_free()


## Once Kiana owns the bow / bombs, bushes sometimes hide ammo for them.
func _drop_ammo() -> void:
	var options: Array = []
	if GameState.has_item(&"bow"):
		options.append([&"arrows", 5])
	if GameState.has_item(&"bomb"):
		options.append([&"bomb", 2])
	if options.is_empty():
		return
	var pick: Array = options.pick_random()
	var p := ItemPickup.new()
	p.item_id = pick[0]
	p.count = pick[1]
	p.lifetime = 12.0
	p.position = position
	get_parent().call_deferred(&"add_child", p)
