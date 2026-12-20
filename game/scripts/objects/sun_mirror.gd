class_name SunMirror
extends PushBlock
## Bronze sun mirror on a stone foot (Sunscar Temple light puzzles).
##
## Turns a SunBeam by 90 degrees. `slash` = "/" (east -> north, south -> west),
## otherwise "\" (east -> south, north -> west). A sword hit turns it a quarter
## (it flips between the two) when `rotatable`. Kiana can push it a tile at a time
## when `pushable`, and the Sunhook drags it one tile toward her when `hookable`.
## It is solid (layer pushable), so it also stops arrows and Kiana.

signal turned(slash: bool)

@export var slash: bool = true:
	set(v):
		slash = v
		_apply()
@export var rotatable: bool = true
@export var pushable: bool = true
@export var hookable: bool = true

const TEX := "res://assets/props/temple/sun_mirror.png"

var _cool := 0.0
@onready var spr: Sprite2D = get_node_or_null(^"Sprite")


func _ready() -> void:
	super()
	if not pushable:
		remove_from_group(&"pushable")
	var hit := get_node_or_null(^"Hit") as Area2D
	if hit:
		hit.collision_layer = 0
		hit.collision_mask = 8
		hit.area_entered.connect(_on_hit)
	_apply()


func _physics_process(delta: float) -> void:
	_cool = maxf(_cool - delta, 0.0)


func reflect(dir: Vector2) -> Vector2:
	var d := dir.normalized()
	return Vector2(-d.y, -d.x) if slash else Vector2(d.y, d.x)


func _on_hit(a: Area2D) -> void:
	if a.is_in_group(&"mayhem_bonus_wave"):
		return
	if not rotatable or _cool > 0.0 or not (a is Hitbox) or a.is_in_group(&"arrow"):
		return
	turn()


func turn() -> void:
	_cool = 0.3
	slash = not slash
	Audio.sfx(&"mirror_turn")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"hit-spark", global_position + Vector2(0, -14), 0.0)
	if spr:
		var tw := create_tween()
		spr.scale = Vector2(0.6, 1.0)
		tw.tween_property(spr, "scale", Vector2.ONE, 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	turned.emit(slash)


func hook_hit(hook: Node) -> int:
	if not hookable:
		return SunHook.CLANK
	var dir: Vector2 = -hook.direction
	if not push(dir):
		return SunHook.CLANK
	Audio.sfx(&"push_block")
	return SunHook.DRAG


func _apply() -> void:
	if spr:
		spr.flip_h = not slash
