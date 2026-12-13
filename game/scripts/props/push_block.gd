class_name PushBlock
extends CharacterBody2D
## A heavy block Kiana pushes one tile (16 px) at a time.
## Set `pushes_left` to limit pushes (-1 = unlimited, 1 = classic one-shot block).

signal moved(block: PushBlock)

@export var step: float = 16.0
@export var pushes_left: int = -1
@export var push_time: float = 0.22
var _moving := false


func _ready() -> void:
	collision_layer = 32
	collision_mask = 1 | 4 | 32
	add_to_group(&"pushable")


func push(dir: Vector2) -> bool:
	if _moving or pushes_left == 0:
		return false
	var motion := dir * step
	if test_move(global_transform, motion):
		return false
	_moving = true
	if pushes_left > 0:
		pushes_left -= 1
	var tw := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	tw.tween_property(self, "position", position + motion, push_time)
	tw.tween_callback(_done)
	return true


func _done() -> void:
	_moving = false
	moved.emit(self)
