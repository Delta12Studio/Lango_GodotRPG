class_name CrackedRock
extends StaticBody2D
## Cracked boulder / wall that only a bomb can break (group "bombable").
## Swords clang off it. Once broken it stays gone via `flag`.

signal broken

@export var flag: StringName = &""
@export_multiline var hint: String = "A cracked boulder. It looks like it could be blown apart."
@export_multiline var broken_message: String = ""


func _ready() -> void:
	collision_layer = 1 | 32       # solid; sword slashes clang off it
	add_to_group(&"bombable")
	if flag == &"":
		flag = StringName("rock_" + str(get_path()).md5_text().left(8))
	if GameState.get_flag(flag):
		queue_free()


func interact(_by: Node) -> void:
	GameState.say(hint)


func bomb_blast(_by: Node) -> void:
	if GameState.get_flag(flag):
		return
	GameState.set_flag(flag)
	Audio.sfx(&"rock_break")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"dirt-explosion", global_position, 0.0)
		vfx.spawn(&"poof", global_position + Vector2(0, -10), 0.0)
	broken.emit()
	if broken_message != "":
		var hud := get_tree().get_first_node_in_group(&"hud")
		if hud and hud.has_method(&"toast"):
			hud.toast(broken_message)
	queue_free()
