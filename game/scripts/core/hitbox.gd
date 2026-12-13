class_name Hitbox
extends Area2D
## Deals damage to any Hurtbox it overlaps (collision layers decide who can hit whom).
## Player attacks: layer "player_attack" (4), enemy bodies/attacks: layer "enemy_attack" (5).

@export var damage: int = 1          ## in half hearts
@export var knockback: float = 160.0
@export var active: bool = true:
	set(v):
		active = v
		monitorable = v

func _ready() -> void:
	monitoring = false
	monitorable = active
