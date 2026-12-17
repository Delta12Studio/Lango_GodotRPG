extends StaticBody2D
## Guardian training statue. Fires a blunt dart along `direction` every `interval`
## seconds (offset by `phase`) while Kiana is in its room. Built by the old guardians
## to drill apprentices in raising the shield; the darts knock back, the later lanes sting.

const TEX := "res://assets/props/forest/dart_statue_%s.png"

@export_enum("south", "north", "east", "west") var facing: String = "south"
@export var interval := 1.6
@export var phase := 0.0
@export var damage := 0
@export var speed := 120.0

var _t := 0.0
var _spr := Sprite2D.new()


func _ready() -> void:
	collision_layer = 1
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(20, 12)
	cs.shape = box
	cs.position = Vector2(0, -6)
	add_child(cs)
	var path := TEX % facing
	if ResourceLoader.exists(path):
		_spr.texture = load(path)
	_spr.offset = Vector2(0, -22)
	add_child(_spr)
	_t = interval - phase


func dir() -> Vector2:
	return {"south": Vector2.DOWN, "north": Vector2.UP, "east": Vector2.RIGHT, "west": Vector2.LEFT}[facing]


func _physics_process(delta: float) -> void:
	var hero := get_tree().get_first_node_in_group(&"player") as Node2D
	if hero == null or GameArea.room_of(hero.global_position) != GameArea.room_of(global_position):
		_t = interval - phase
		return
	_t -= delta
	if _t <= 0.0:
		_t += interval
		fire()


func fire() -> void:
	var d := Dart.new()
	d.velocity = dir() * speed
	d.damage = damage
	d.ignore = get_rid()
	d.position = position + Vector2(0, -10) + dir() * 14.0
	get_parent().add_child(d)
	Audio.sfx(&"arrow_shoot", 1.4, -6.0)
	_spr.position = -dir() * 1.0
	create_tween().tween_property(_spr, "position", Vector2.ZERO, 0.15)
