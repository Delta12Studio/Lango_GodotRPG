class_name SealLock
extends Node2D
## A seal with several locks (Sunscar Temple door). Each switch that calls open()
## lights one sun gem; when `needed` are lit it calls open() on every target and
## sets `flag`. Draws its gems itself (one small glowing disc per lock).

@export var needed: int = 2
@export var targets: Array[NodePath] = []
@export var flag: StringName = &""
@export var open_message: String = ""
@export var gem_spacing: float = 14.0

var lit: int = 0


func _ready() -> void:
	if flag != &"" and GameState.get_flag(flag):
		lit = needed
		_fire(true)
	queue_redraw()


func open(_silent := false) -> void:
	if lit >= needed:
		return
	lit += 1
	queue_redraw()
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position + _gem_pos(lit - 1), 0.0)
	if lit >= needed:
		if flag != &"":
			GameState.set_flag(flag)
		_fire(false)


func close() -> void:
	pass


func _fire(silent: bool) -> void:
	for p in targets:
		var t := get_node_or_null(p)
		if t and t.has_method(&"open"):
			t.open(silent)
	if not silent and open_message != "":
		GameState.say(open_message)


func _gem_pos(i: int) -> Vector2:
	return Vector2((i - (needed - 1) * 0.5) * gem_spacing, 0)


func _draw() -> void:
	for i in needed:
		var on := i < lit
		var c := _gem_pos(i)
		draw_circle(c, 4.0, Color(0.15, 0.1, 0.12))
		draw_circle(c, 3.0, Color(1.0, 0.8, 0.25) if on else Color(0.45, 0.32, 0.25))
		if on:
			draw_circle(c + Vector2(-1, -1), 1.0, Color(1, 1, 0.85))
