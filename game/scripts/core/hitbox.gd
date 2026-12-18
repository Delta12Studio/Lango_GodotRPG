class_name Hitbox
extends Area2D
## Deals damage to any Hurtbox it overlaps (collision layers decide who can hit whom).
## Player attacks: layer "player_attack" (4), enemy bodies/attacks: layer "enemy_attack" (5).
## With `hit_once`, each Hurtbox is hit at most once during this hitbox's life
## (one swing = one hit per enemy).

@export var damage: int = 1          ## in half hearts (player sword: tap 2, spin 4)
@export var knockback: float = 160.0
@export var hit_once: bool = false
## Red telegraph: the Leaf Shield cannot stop this, only a dodge can.
@export var unblockable: bool = false
@export var active: bool = true:
	set(v):
		active = v
		monitorable = v

## Who attacked (for knockback direction). Defaults to this node.
var source: Node2D
var infusion: RefCounted
var _hit: Dictionary = {}

signal landed(hurtbox: Area2D)


func _ready() -> void:
	monitoring = false
	monitorable = active
	add_to_group(&"debug_hitbox")


func can_hit(hurtbox: Area2D) -> bool:
	return active and not (hit_once and _hit.has(hurtbox.get_instance_id()))


func register_hit(hurtbox: Area2D) -> void:
	_hit[hurtbox.get_instance_id()] = true
	landed.emit(hurtbox)


## Direction the target is pushed.
func knock_dir(target: Vector2) -> Vector2:
	var from := source.global_position if is_instance_valid(source) else global_position
	var d := target - from
	return d.normalized() if d.length() > 0.01 else Vector2.DOWN
