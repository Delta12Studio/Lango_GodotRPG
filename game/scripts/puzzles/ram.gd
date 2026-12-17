extends "res://scripts/enemies/boar.gd"
## Bram's runaway ram. Charges like a boar when Kiana lines up with it, but only
## shoves. A charge stopped by her shield (or a wall) leaves it dazed, and a dazed
## ram can be pushed one step at a time. Push it inside `pen` and it stays home.

@export var pen := Rect2()                 ## area coordinates of the pen floor
@export var flag: StringName = &""         ## set once this ram is penned
@export var rest_spot := Vector2.ZERO      ## where it wanders off to once home, clear of the gate

var step := 16.0
var push_time := 0.25
var penned := false


func _ready() -> void:
	super()
	remove_from_group(&"enemies")
	collision_layer = 4 | 32      # solid to Kiana, so she can lean on it and shove it
	contact.damage = 0
	hurtbox.monitoring = false
	daze_time = 3.2
	charge_speed = 150.0
	if flag != &"" and GameState.get_flag(flag):
		_settle(Vector2(GameState.get_flag(_k("x"), pen.get_center().x), GameState.get_flag(_k("y"), pen.get_center().y)))


func reset_enemy() -> void:
	if penned:
		position = home
		velocity = Vector2.ZERO
		return
	super()


func _ai(delta: float) -> void:
	if penned or _drill_running():
		velocity = Vector2.ZERO
		sprite.speed_scale = 0.5
		_play(&"idle")
		return
	super(delta)


## Kiana walks into a dazed ram: it stumbles one step that way.
func push(dir: Vector2) -> bool:
	if penned or state != S.DAZED:
		return false
	if blocked_ahead(dir, step + 6.0):
		return false
	_t = maxf(_t, 1.2)            # stays dazed while she keeps pushing
	var tw := create_tween()
	tw.tween_property(self, "position", position + dir * step, push_time)
	tw.tween_callback(_check_pen)
	return true


func _check_pen() -> void:
	if pen.has_point(global_position):
		var spot := rest_spot if rest_spot != Vector2.ZERO else global_position
		_settle(global_position)
		home = spot
		create_tween().tween_property(self, "position", spot, 0.6)
		GameState.set_flag(flag)
		GameState.set_flag(_k("x"), spot.x)
		GameState.set_flag(_k("y"), spot.y)
		Audio.sfx(&"quest_update")
		SecretMarker.announce(self, "Back in the pen!")


func _settle(at: Vector2) -> void:
	penned = true
	position = at
	home = at
	state = S.REST
	sprite.rotation = 0.0
	contact.active = false


func _k(axis: String) -> StringName:
	return StringName(String(flag) + "_" + axis)


## Bram keeps the rams off the road while someone is shooting in the practice yard.
func _drill_running() -> bool:
	for d in get_tree().get_nodes_in_group(&"archery_drill"):
		if d.running >= 0:
			return true
	return false
