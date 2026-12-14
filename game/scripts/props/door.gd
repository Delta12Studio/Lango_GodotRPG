class_name Door
extends StaticBody2D
## Door in a wall gap. kind = LOCKED needs a small key (walk into it or press
## interact); kind = SHUTTER is opened by a switch / script via open().
## Once opened it stays open via `flag` (auto-named if empty).

enum Kind { LOCKED, SHUTTER }

@export var kind: Kind = Kind.LOCKED
@export var flag: StringName = &""

var is_open := false
@onready var sprite: CanvasItem = get_node_or_null(^"Sprite")
@onready var shape: CollisionShape2D = $Shape
@onready var bump: Area2D = get_node_or_null(^"Bump")


func _ready() -> void:
	collision_layer = 1
	if flag == &"":
		flag = StringName("door_" + str(get_path()).md5_text().left(8))
	if GameState.get_flag(flag):
		open(true)
	if bump:
		bump.body_entered.connect(func(b): if b.is_in_group(&"player"): interact(b))


func interact(_by: Node) -> void:
	if is_open or kind != Kind.LOCKED:
		return
	if GameState.use_key():
		open()
	else:
		GameState.say("It's locked. A small key would open it.")


func open(silent := false) -> void:
	if is_open:
		return
	is_open = true
	GameState.set_flag(flag)
	shape.set_deferred(&"disabled", true)
	if silent:
		if sprite:
			sprite.visible = false
		return
	Audio.sfx(&"door_open")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position, 0.0)
	if sprite:
		var tw := create_tween()
		tw.tween_property(sprite, "modulate:a", 0.0, 0.35)
		tw.parallel().tween_property(sprite, "position:y", sprite.position.y - 10.0, 0.35)
		tw.tween_callback(func(): sprite.visible = false)


func close() -> void:
	if not is_open or kind == Kind.LOCKED:
		return
	is_open = false
	GameState.set_flag(flag, false)
	Audio.sfx(&"door_slam")
	shape.set_deferred(&"disabled", false)
	if sprite:
		sprite.visible = true
		sprite.position.y = 0 if not (sprite is Node2D) else sprite.position.y
		sprite.modulate.a = 1.0
