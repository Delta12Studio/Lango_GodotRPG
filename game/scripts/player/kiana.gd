class_name Kiana
extends CharacterBody2D
## Kiana, the player. Top-down 8-way movement, sword (tap) / spin slash (hold),
## dash with i-frames, block pushing, interaction and knockback.
##
## Animation contract (see STUDIO.md): $Sprite.sprite_frames has animations named
## "<action>_<direction>", e.g. "walk_east", "attack_north", with direction one of
## south, south_east, east, north_east, north, north_west, west, south_west.
## Missing ones fall back to the nearest direction, then to "idle_<dir>".

signal attacked(kind: StringName)

enum State { MOVE, ATTACK, CHARGE_SPIN, DASH, HURT, DEAD, LOCKED, PUSH }

const DIRS := [&"east", &"south_east", &"south", &"south_west", &"west", &"north_west", &"north", &"north_east"]

@export var speed: float = 92.0
@export var dash_speed: float = 270.0
@export var dash_time: float = 0.17
@export var dash_cooldown: float = 0.35
@export var attack_time: float = 0.26
@export var spin_charge_time: float = 0.55
@export var hurt_time: float = 0.22
@export var invuln_after_hit: float = 1.0

var state: State = State.MOVE
var facing: Vector2 = Vector2.DOWN        ## last 8-way movement direction (normalized)
var facing4: Vector2 = Vector2.DOWN       ## cardinal facing for attacks
var _t: float = 0.0
var _dash_cd: float = 0.0
var _charge: float = 0.0
var _push_t: float = 0.0
var _knock: Vector2 = Vector2.ZERO
var _ghost_t: float = 0.0
var _anim_time: float = 0.0

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var sword: Hitbox = $Sword
@onready var sword_shape: CollisionShape2D = $Sword/Shape
@onready var hurtbox: Hurtbox = $Hurtbox
@onready var interact_probe: Area2D = $InteractProbe


func _ready() -> void:
	add_to_group(&"player")
	sword.active = false
	hurtbox.hurt.connect(_on_hurt)
	GameState.player_died.connect(_on_died)
	_play(&"idle")


func lock(locked: bool) -> void:
	## Cutscenes, room transitions and dialogue lock the player.
	if state == State.DEAD:
		return
	state = State.LOCKED if locked else State.MOVE
	velocity = Vector2.ZERO
	if not locked:
		_play(&"idle")


func _physics_process(delta: float) -> void:
	_dash_cd = maxf(_dash_cd - delta, 0.0)
	_anim_time += delta
	match state:
		State.MOVE: _state_move(delta)
		State.ATTACK: _state_attack(delta)
		State.CHARGE_SPIN: _state_charge(delta)
		State.DASH: _state_dash(delta)
		State.HURT: _state_hurt(delta)
		State.PUSH: _state_push(delta)
		_: velocity = Vector2.ZERO
	# i-frame flicker
	sprite.visible = not (hurtbox.is_invulnerable() and state != State.DASH and fmod(_anim_time, 0.1) < 0.05)


func _input_dir() -> Vector2:
	return Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")


func _state_move(delta: float) -> void:
	var dir := _input_dir()
	if dir.length() > 0.1:
		facing = _snap8(dir)
		if absf(dir.x) > absf(dir.y) + 0.05:
			facing4 = Vector2(signf(dir.x), 0)
		elif absf(dir.y) > 0.0:
			facing4 = Vector2(0, signf(dir.y))
		velocity = dir.normalized() * speed * minf(dir.length() * 1.2, 1.0)
		_play(&"walk")
	else:
		velocity = Vector2.ZERO
		_play(&"idle")
	move_and_slide()
	_try_push(dir, delta)
	interact_probe.position = facing4 * 14.0 + Vector2(0, -8)

	if Input.is_action_just_pressed(&"attack"):
		_start_attack()
	elif Input.is_action_just_pressed(&"dash") and _dash_cd <= 0.0:
		_start_dash(dir)
	elif Input.is_action_just_pressed(&"interact"):
		_interact()


func _start_attack() -> void:
	state = State.ATTACK
	_t = attack_time
	_charge = 0.0
	velocity = facing4 * 40.0
	_place_sword(facing4, false)
	sword.damage = 2
	sword.active = true
	_play(&"attack", true)
	_fx(&"sword-slash", global_position + Vector2(0, -12) + facing4 * 6.0, facing4.angle())
	attacked.emit(&"slash")


func _state_attack(delta: float) -> void:
	_t -= delta
	velocity = velocity.move_toward(Vector2.ZERO, 400.0 * delta)
	move_and_slide()
	if _t < attack_time * 0.45:
		sword.active = false
	if _t <= 0.0:
		if Input.is_action_pressed(&"attack"):
			state = State.CHARGE_SPIN   # keep holding to charge a spin slash
			_charge = 0.0
		else:
			state = State.MOVE


func _state_charge(delta: float) -> void:
	_charge += delta
	var dir := _input_dir()
	velocity = dir.normalized() * speed * 0.45 if dir.length() > 0.1 else Vector2.ZERO
	move_and_slide()
	_play(&"walk" if velocity != Vector2.ZERO else &"idle")
	# charged glint
	sprite.modulate = Color(1.6, 1.6, 1.9) if _charge >= spin_charge_time and fmod(_anim_time, 0.16) < 0.08 else Color.WHITE
	if not Input.is_action_pressed(&"attack"):
		sprite.modulate = Color.WHITE
		if _charge >= spin_charge_time:
			_start_spin()
		else:
			state = State.MOVE


func _start_spin() -> void:
	state = State.ATTACK
	_t = attack_time * 1.4
	velocity = Vector2.ZERO
	_place_sword(Vector2.ZERO, true)
	sword.damage = 4
	sword.active = true
	_play(&"attack", true)
	_fx(&"spin-slash", global_position + Vector2(0, -8), 0.0)
	attacked.emit(&"spin")


func _place_sword(dir: Vector2, spin: bool) -> void:
	var shape := sword_shape.shape as RectangleShape2D
	if spin:
		shape.size = Vector2(56, 44)
		sword.position = Vector2(0, -10)
	elif dir.x != 0.0:
		shape.size = Vector2(26, 26)
		sword.position = Vector2(dir.x * 18.0, -12)
	else:
		shape.size = Vector2(30, 22)
		sword.position = Vector2(0, -12 + dir.y * 18.0)
	sword.knockback = 170.0


func _start_dash(dir: Vector2) -> void:
	state = State.DASH
	_t = dash_time
	_dash_cd = dash_cooldown + dash_time
	var d := dir.normalized() if dir.length() > 0.1 else facing
	facing = _snap8(d)
	velocity = d * dash_speed
	hurtbox.set_invulnerable(dash_time + 0.05)
	_ghost_t = 0.0
	_play(&"dash", true)
	_fx(&"dust", global_position, 0.0)
	attacked.emit(&"dash")


func _state_dash(delta: float) -> void:
	_t -= delta
	_ghost_t -= delta
	if _ghost_t <= 0.0:
		_ghost_t = 0.035
		_spawn_ghost()
	move_and_slide()
	if _t <= 0.0:
		velocity = Vector2.ZERO
		state = State.MOVE


func _spawn_ghost() -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"afterimage"):
		vfx.afterimage(sprite)
		return
	var g := Sprite2D.new()
	g.texture = sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
	g.global_position = sprite.global_position
	g.offset = sprite.offset
	g.flip_h = sprite.flip_h
	g.modulate = Color(0.55, 0.85, 1.0, 0.55)
	g.z_index = -1
	get_parent().add_child(g)
	var tw := g.create_tween()
	tw.tween_property(g, "modulate:a", 0.0, 0.22)
	tw.tween_callback(g.queue_free)


func _on_hurt(hb: Hitbox) -> void:
	if state == State.DEAD or state == State.LOCKED:
		return
	GameState.damage(hb.damage)
	if state == State.DEAD:
		return
	hurtbox.set_invulnerable(invuln_after_hit)
	var from := hb.global_position
	_knock = (global_position - from).normalized() * hb.knockback * 1.3
	if _knock == Vector2.ZERO:
		_knock = -facing * hb.knockback
	state = State.HURT
	_t = hurt_time
	sword.active = false
	sprite.modulate = Color.WHITE
	_play(&"hurt", true)
	_fx(&"hit-spark", global_position + Vector2(0, -14), (from - global_position).angle())
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"flash"):
		vfx.flash(sprite)
	var cam := get_viewport().get_camera_2d()
	if cam and cam.has_method(&"shake"):
		cam.shake(3.0, 0.2)


func _state_hurt(delta: float) -> void:
	_t -= delta
	velocity = _knock
	_knock = _knock.move_toward(Vector2.ZERO, 900.0 * delta)
	move_and_slide()
	if _t <= 0.0:
		state = State.MOVE


func _on_died() -> void:
	state = State.DEAD
	velocity = Vector2.ZERO
	sword.active = false
	_play(&"hurt", true)
	var tw := create_tween()
	tw.tween_property(sprite, "rotation", PI * 0.5, 0.4)
	tw.parallel().tween_property(sprite, "modulate", Color(1, 0.5, 0.5, 0.0), 0.8)


func _try_push(dir: Vector2, delta: float) -> void:
	## Pushing: keep walking straight into a pushable for a moment.
	var col := get_last_slide_collision()
	if col == null or dir.length() < 0.5:
		_push_t = 0.0
		return
	var other := col.get_collider()
	if other and other.has_method(&"push"):
		var card := Vector2(signf(dir.x), 0) if absf(dir.x) > absf(dir.y) else Vector2(0, signf(dir.y))
		if card.dot(-col.get_normal()) > 0.7:
			_push_t += delta
			_play(&"push")
			if _push_t > 0.3:
				_push_t = 0.0
				if other.push(card):
					# walk along with the block so we never overlap it mid-slide
					state = State.PUSH
					_t = other.push_time
					velocity = card * (other.step / other.push_time) * 0.92
			return
	_push_t = 0.0


func _state_push(delta: float) -> void:
	_t -= delta
	_play(&"push")
	move_and_slide()
	if _t <= 0.0:
		velocity = Vector2.ZERO
		state = State.MOVE


func _interact() -> void:
	var found: Array[Node] = []
	found.append_array(interact_probe.get_overlapping_bodies())
	found.append_array(interact_probe.get_overlapping_areas())
	for n in found:
		var target: Node = n
		while target and not target.has_method(&"interact"):
			target = target.get_parent() if target.get_parent() is Node2D else null
		if target:
			target.interact(self)
			return


# --- animation ----------------------------------------------------------------

func _snap8(v: Vector2) -> Vector2:
	var a := snappedf(v.angle(), PI / 4.0)
	return Vector2.from_angle(a)


func _dir_name(v: Vector2) -> StringName:
	var i := wrapi(roundi(v.angle() / (PI / 4.0)), 0, 8)
	return DIRS[i]


func _play(action: StringName, restart := false) -> void:
	var dir_idx := wrapi(roundi(facing.angle() / (PI / 4.0)), 0, 8)
	var frames := sprite.sprite_frames
	var name := _pick(frames, action, dir_idx)
	if name == &"":
		name = _pick(frames, &"idle", dir_idx)
	if name == &"":
		return
	if sprite.animation != name or restart:
		sprite.play(name)
	# Procedural bob until real walk cycles exist.
	var has_walk := frames.has_animation(StringName("walk_" + DIRS[dir_idx])) or frames.has_animation(&"walk_south")
	if action == &"walk" and not has_walk:
		sprite.position.y = -22 - absf(sin(_anim_time * 14.0)) * 1.5
	else:
		sprite.position.y = -22


func _pick(frames: SpriteFrames, action: StringName, dir_idx: int) -> StringName:
	# exact, then neighbours outward (so a 4-direction walk still works in 8 directions)
	for off in [0, 1, -1, 2, -2, 3, -3, 4]:
		var n := StringName(String(action) + "_" + String(DIRS[wrapi(dir_idx + off, 0, 8)]))
		if frames.has_animation(n):
			return n
	return &""


func _fx(effect: StringName, pos: Vector2, rot: float) -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(effect, pos, rot)
