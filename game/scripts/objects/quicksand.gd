class_name Quicksand
extends Area2D
## Quicksand pit (Sunscar Desert). While Kiana stands in it she wades at a crawl and
## slowly sinks; stay too long and the sand swallows her: 1 heart, and she is put
## back where she stepped in. A dash (Space / B) is fast enough to get out.
## Enemies that wander in are slowed too.
##
## Collision: layer trigger (7), mask player (2) + enemy (3). Shapes are children.

@export var slow: float = 0.42          ## speed multiplier while inside
@export var sink_time: float = 2.4      ## seconds until swallowed
@export var damage: int = 2             ## half hearts
## false: deep temple sand, a dash won't carry Kiana across (only the Sunhook will).
@export var dash_safe: bool = true

static var _inside: Dictionary = {}     ## body instance id -> number of pits overlapping
var _sink: float = 0.0
var _safe: Vector2
var _hist: Array[Vector2] = []
var _player: Node2D
var _bubble_t: float = 0.0


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2 | 4
	monitorable = false
	body_entered.connect(_on_enter)
	body_exited.connect(_on_exit)


func _on_enter(b: Node2D) -> void:
	var id := b.get_instance_id()
	_inside[id] = int(_inside.get(id, 0)) + 1
	if _inside[id] == 1:
		_set_slow(b, true)
	if b.is_in_group(&"player"):
		_player = b


func _on_exit(b: Node2D) -> void:
	var id := b.get_instance_id()
	_inside[id] = maxi(int(_inside.get(id, 1)) - 1, 0)
	if _inside[id] == 0:
		_inside.erase(id)
		_set_slow(b, false)
	if b == _player:
		_player = null
		_sink = 0.0
		_tint(b, 0.0)


func _set_slow(b: Node2D, on: bool) -> void:
	for prop in [&"speed", &"walk_speed", &"run_speed", &"charge_speed"]:
		if prop in b:
			var key := StringName("_qs_" + prop)
			if on:
				if not b.has_meta(key):
					b.set_meta(key, b.get(prop))
				b.set(prop, float(b.get_meta(key)) * slow)
			elif b.has_meta(key):
				b.set(prop, b.get_meta(key))
				b.remove_meta(key)


func _physics_process(delta: float) -> void:
	if _player == null or not is_instance_valid(_player):
		_player = null
		# remember the last firm ground Kiana stood on
		var p := get_tree().get_first_node_in_group(&"player") as Node2D
		if p and not _inside.has(p.get_instance_id()):
			# a position from a few frames back, so it is clear of the pit's edge
			_hist.append(p.global_position)
			if _hist.size() > 12:
				_hist.pop_front()
			_safe = _hist[0]
		return
	# A dash carries Kiana through the sand without sinking further.
	var st = _player.get("state")
	if st != null and st == Kiana.State.DASH and dash_safe:
		return
	if st != null and (st == Kiana.State.LOCKED or st == Kiana.State.DEAD):
		return
	if _player.get(&"pulled"):
		return   # reeled across by the Sunhook
	_sink += delta
	_tint(_player, _sink / sink_time)
	_bubble_t -= delta
	if _bubble_t <= 0.0:
		_bubble_t = 0.35
		Audio.sfx(&"sand_sink")
		var vfx := get_node_or_null(^"/root/VFX")
		if vfx:
			vfx.spawn(&"dirt-explosion", _player.global_position + Vector2(randf_range(-6, 6), 0), 0.0)
	if _sink >= sink_time:
		_swallow()


func _tint(b: Node2D, t: float) -> void:
	var s := b.get_node_or_null(^"Sprite") as CanvasItem
	if s:
		var k := clampf(t, 0.0, 1.0)
		s.self_modulate = Color(1.0 - 0.35 * k, 1.0 - 0.45 * k, 1.0 - 0.6 * k)


func _swallow() -> void:
	var p := _player
	_sink = 0.0
	_tint(p, 0.0)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", p.global_position + Vector2(0, -6), 0.0)
	GameState.damage(damage)
	if GameState.health <= 0:
		return
	p.global_position = _safe
	var hb := p.get_node_or_null(^"Hurtbox")
	if hb and hb.has_method(&"set_invulnerable"):
		hb.set_invulnerable(1.0)
	var tip := &"quicksand_tip" if dash_safe else &"deep_sand_tip"
	if not GameState.get_flag(tip):
		GameState.set_flag(tip)
		GameState.say("The quicksand pulled you under! Dash (Space or B) to get through a pit before it swallows you." if dash_safe
			else "This deep sand swallows anything that steps in. There must be another way across.")


## Drain the pit (Sunscar Temple's sand sluices): everything in it is let go and the
## area goes away. The tiles are swapped by whoever calls this (SandDrain).
func drain() -> void:
	for b in get_overlapping_bodies():
		_on_exit(b)
	_player = null
	queue_free()
