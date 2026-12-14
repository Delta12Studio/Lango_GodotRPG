class_name HeatZone
extends Area2D
## Scorching sun (Sunscar Desert). While Kiana is inside the zone and out of the
## shade, a heat gauge fills; when it is full she loses half a heart and it drops
## back a bit. Shade (any Area2D in group "shade": palm crowns, rock overhangs, the
## oasis) cools her down. The gauge is drawn by this node on the UI layer.
##
## Collision: layer trigger (7), mask player (2). Shapes are children.

@export var fill_time: float = 7.0      ## seconds in full sun to fill the gauge
@export var cool_time: float = 2.0      ## seconds in shade to empty it
@export var damage: int = 1             ## half hearts per full gauge

var heat: float = 0.0
var _player: Node2D
var _gauge: HeatGauge


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2
	monitorable = false
	add_to_group(&"heat_zone")
	body_entered.connect(func(b): if b.is_in_group(&"player"): _player = b)
	body_exited.connect(func(b): if b == _player: _player = null)
	_gauge = HeatGauge.new()
	_gauge.zone = self
	var layer := CanvasLayer.new()
	layer.layer = 9
	layer.add_child(_gauge)
	add_child(layer)


func in_shade(p: Node2D) -> bool:
	for a in get_tree().get_nodes_in_group(&"shade"):
		if a is Area2D and (a as Area2D).overlaps_body(p):
			return true
	return false


func _physics_process(delta: float) -> void:
	if _player == null or not is_instance_valid(_player):
		heat = maxf(heat - delta / cool_time, 0.0)
		return
	var st = _player.get("state")
	if st != null and (st == Kiana.State.LOCKED or st == Kiana.State.DEAD):
		return
	if in_shade(_player):
		heat = maxf(heat - delta / cool_time, 0.0)
	else:
		heat += delta / fill_time
		if heat >= 1.0:
			heat = 0.55
			GameState.damage(damage)
			Audio.sfx(&"kiana_hurt", 0.9)
			var vfx := get_node_or_null(^"/root/VFX")
			if vfx:
				vfx.spawn(&"heart-lost", _player.global_position + Vector2(0, -24), 0.0)
			if not GameState.get_flag(&"heat_tip"):
				GameState.set_flag(&"heat_tip")
				GameState.say("The sun is scorching! Rest in the shade of palms and rocks to cool down.")


## Small sun gauge under the hearts; only visible while there is heat.
class HeatGauge extends Control:
	var zone: HeatZone
	var _shown := 0.0

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		position = Vector2(8, 36)
		size = Vector2(64, 10)

	func _process(delta: float) -> void:
		var want := 1.0 if zone and zone.heat > 0.01 else 0.0
		_shown = move_toward(_shown, want, delta * 4.0)
		queue_redraw()

	func _draw() -> void:
		if _shown <= 0.0 or zone == null:
			return
		var a := _shown
		# sun icon
		var c := Vector2(4, 4)
		draw_circle(c, 3.0, Color(1.0, 0.82, 0.25, a))
		for i in 8:
			var d := Vector2.from_angle(i * PI / 4.0)
			draw_line(c + d * 4.0, c + d * 5.5, Color(1.0, 0.7, 0.2, a), 1.0)
		# bar
		var r := Rect2(12, 2, 48, 5)
		draw_rect(r.grow(1), Color(0.08, 0.06, 0.12, 0.85 * a))
		var h := clampf(zone.heat, 0.0, 1.0)
		var col := Color(1.0, 0.85, 0.3).lerp(Color(1.0, 0.3, 0.15), h)
		if h > 0.8 and fmod(Time.get_ticks_msec() / 1000.0, 0.3) < 0.15:
			col = Color(1, 1, 1)
		draw_rect(Rect2(r.position, Vector2(r.size.x * h, r.size.y)), Color(col, a))
