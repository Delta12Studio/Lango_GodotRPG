class_name SunReceiver
extends StaticBody2D
## Sun crystal on a pedestal (Sunscar Temple). Keep a SunBeam on it for
## `charge_time` and it wakes up: the orb blazes, `open()` is called on every node
## in `targets` (shutters, hidden chests, sand drains) and `flag` keeps it awake.

signal activated

@export var targets: Array[NodePath] = []
@export var flag: StringName = &""
@export var charge_time: float = 0.5
@export_multiline var message: String = ""

var awake := false
var _charge := 0.0
var _lit_frame := -10
var _t := 0.0
@onready var orb: Sprite2D = get_node_or_null(^"Glow")


func _ready() -> void:
	collision_layer = 1
	add_to_group(&"sun_receiver")
	if flag == &"":
		flag = StringName("sun_" + str(get_path()).md5_text().left(8))
	if GameState.get_flag(flag):
		_wake(true)
	elif orb:
		orb.modulate.a = 0.0


func light_hit(_beam: Node) -> void:
	_lit_frame = Engine.get_physics_frames()


func is_lit() -> bool:
	return Engine.get_physics_frames() - _lit_frame <= 1


func _physics_process(delta: float) -> void:
	_t += delta
	if awake:
		if orb:
			orb.modulate.a = 0.75 + 0.25 * sin(_t * 4.0)
		return
	if is_lit():
		_charge += delta
		if orb:
			orb.modulate.a = clampf(_charge / charge_time, 0.0, 1.0) * 0.8
		if _charge >= charge_time:
			_wake(false)
	else:
		_charge = maxf(_charge - delta * 2.0, 0.0)
		if orb:
			orb.modulate.a = _charge / charge_time * 0.8


func _wake(silent: bool) -> void:
	awake = true
	GameState.set_flag(flag)
	if orb:
		orb.modulate.a = 1.0
	for t in targets:
		var n := get_node_or_null(t)
		if n and n.has_method(&"open"):
			n.open(silent)
	if silent:
		return
	Audio.sfx(&"sun_hum")
	Audio.jingle(&"secret")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position + Vector2(0, -26), 0.0)
	if message != "":
		GameState.say(message)
	activated.emit()
