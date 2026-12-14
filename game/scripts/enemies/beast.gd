class_name Beast
extends Enemy
## Base for four-legged desert enemies drawn in several directions (boar, wolf).
## Animations are named "<action>_<dir>" (idle has 8 directions, run/attack 3-4);
## a missing one falls back to the nearest cardinal, then to idle.

const DIR8 := ["east", "south_east", "south", "south_west", "west", "north_west", "north", "north_east"]

var facing: Vector2 = Vector2.DOWN


func _ready() -> void:
	auto_flip = false
	super()
	_play(&"idle")


func face(dir: Vector2) -> void:
	if dir.length() > 0.01:
		facing = dir.normalized()


func _dir8() -> String:
	return DIR8[wrapi(roundi(facing.angle() / (PI / 4.0)), 0, 8)]


func _dir4() -> String:
	if absf(facing.x) >= absf(facing.y):
		return "east" if facing.x > 0.0 else "west"
	return "south" if facing.y > 0.0 else "north"


func _play(action: StringName, restart := false) -> void:
	var frames := sprite.sprite_frames
	var anim := StringName("%s_%s" % [action, _dir8()])
	if not frames.has_animation(anim):
		anim = StringName("%s_%s" % [action, _dir4()])
	if not frames.has_animation(anim) and action == &"attack":
		anim = StringName("run_" + _dir4())
	if not frames.has_animation(anim):
		anim = StringName("idle_" + _dir8())
	if restart or sprite.animation != anim:
		sprite.play(anim)
		if restart:
			sprite.frame = 0


func to_player() -> Vector2:
	var p := player()
	return p.global_position - global_position if p else Vector2.INF


## Cast a short ray along `dir` against the world layer.
func blocked_ahead(dir: Vector2, dist: float = 14.0) -> bool:
	var q := PhysicsRayQueryParameters2D.create(global_position + Vector2(0, -4), global_position + Vector2(0, -4) + dir.normalized() * dist, 1 | 32)
	q.exclude = [get_rid()]
	return not get_world_2d().direct_space_state.intersect_ray(q).is_empty()
