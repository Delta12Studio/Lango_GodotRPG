class_name FuryFoe
extends Beast
## Base for the monster folk adapted from fury-survivors (MIT, see CREDITS.md):
## harpy, slime girl, cat girl, ghost girl, fox girl, dusk imp, bunny girl, lamia
## and the four fury bosses.
##
## Art: PixelLab characters in four directions with the actions idle, move,
## windup, attack, hit and death ("<action>_<dir>"). The wind-up pose is held
## while `windup()` pulses white (block or parry) or red (dodge only); hits play
## the hit flinch; death plays the death animation on a corpse that fades out.

@export var move_speed: float = 50.0
@export var notice_radius: float = 170.0

var _t: float = 0.0
var _dying := false


func _ready() -> void:
	super()
	_play(&"idle")


## Plays "<action>_<dir4>", falling back to idle in the same direction.
func _play(action: StringName, restart := false) -> void:
	var frames := sprite.sprite_frames
	if frames == null:
		return
	var anim := StringName("%s_%s" % [action, _dir4()])
	if not frames.has_animation(anim):
		anim = StringName("idle_" + _dir4())
	if not frames.has_animation(anim):
		return
	if restart or sprite.animation != anim:
		sprite.play(anim)
		if restart:
			sprite.frame = 0


## Faces `dir`, holds the wind-up pose and starts the white or red pulse.
func begin_windup(dir: Vector2, red: bool, time: float, sound: StringName = &"") -> void:
	face(dir)
	_play(&"windup", true)
	windup(red, time, sound)


## Steers towards `target_vel` without snapping.
func steer(target_vel: Vector2, accel: float, delta: float) -> void:
	velocity = velocity.move_toward(target_vel, accel * delta)
	if blocked_ahead(velocity, 10.0):
		velocity = velocity.slide(velocity.normalized().orthogonal()) * 0.5


## Runs, faces and animates "move" (or idle when standing).
func walk_towards(dir: Vector2, speed: float, delta: float, accel := 500.0) -> void:
	steer(dir.normalized() * speed if dir.length() > 0.01 else Vector2.ZERO, accel, delta)
	if velocity.length() > 4.0:
		face(velocity)
		_play(&"move")
	else:
		_play(&"idle")


func _on_hurt(hb: Hitbox) -> void:
	super(hb)
	if hp > 0 and _stun >= 0.15 and staggered <= 0.0:
		_play(&"hit", true)


func reset_enemy() -> void:
	super()
	_t = 0.0
	_play(&"idle", true)


func _fx(effect: StringName, pos: Vector2, rot: float) -> void:
	if _dying and effect == death_effect:
		return   # the corpse plays the death animation instead
	super(effect, pos, rot)


## Leaves a corpse that plays "death_<dir>" and fades, then the usual drops.
func _die() -> void:
	_dying = true
	var anim := StringName("death_" + _dir4())
	if sprite.sprite_frames and sprite.sprite_frames.has_animation(anim) and get_parent():
		var corpse := AnimatedSprite2D.new()
		if GameMode.is_arena():
			corpse.material = arena_material()
		corpse.sprite_frames = sprite.sprite_frames
		corpse.position = position + sprite.position
		corpse.flip_h = sprite.flip_h
		corpse.z_index = z_index
		get_parent().add_child(corpse)
		corpse.play(anim)
		corpse.animation_finished.connect(func():
			var tw := corpse.create_tween()
			tw.tween_interval(0.35)
			tw.tween_property(corpse, "modulate:a", 0.0, 0.3)
			tw.tween_callback(corpse.queue_free))
	else:
		_dying = false
	super()
