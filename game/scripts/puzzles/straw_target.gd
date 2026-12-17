class_name StrawTarget
extends StaticBody2D
## Straw archery target for the guardian practice yard. An arrow knocks it down
## (`down` = true) until reset() stands it back up. With `swing` > 0 it sways
## left and right on its rope rig, `swing` px either way every `period` seconds.

signal hit_by_arrow

const TEX := "res://assets/props/village/straw_target.png"

@export var swing := 0.0
@export var period := 2.0
@export var phase := 0.0
@export var active := true

var down := false
var _home := Vector2.ZERO
var _t := 0.0
var _spr := Sprite2D.new()


func _ready() -> void:
	collision_layer = 1
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(18, 12)
	cs.shape = box
	cs.position = Vector2(0, -6)
	add_child(cs)
	_spr.texture = load(TEX)
	_spr.offset = Vector2(0, -14)
	add_child(_spr)
	_home = position
	_t = phase


func _physics_process(delta: float) -> void:
	if swing <= 0.0 or down or not active:
		return
	_t += delta
	position.x = _home.x + sin(_t * TAU / period) * swing


func arrow_hit(_arrow: Node) -> void:
	if down or not active:
		return
	down = true
	Audio.sfx(&"hit", 1.3)
	_spr.rotation = 0.0
	var tw := create_tween()
	tw.tween_property(_spr, "rotation", -1.3, 0.18)
	tw.parallel().tween_property(_spr, "modulate", Color(0.7, 0.7, 0.7), 0.18)
	hit_by_arrow.emit()


func reset() -> void:
	down = false
	position = _home
	_t = phase
	_spr.rotation = 0.0
	_spr.modulate = Color.WHITE
