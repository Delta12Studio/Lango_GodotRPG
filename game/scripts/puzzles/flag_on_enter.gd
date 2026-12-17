extends Area2D
## Sets `flag` the first time Kiana walks in (e.g. unbolting a grate from the inside).
@export var flag: StringName = &""
@export var size := Vector2(24, 16)
@export var message := ""
## Also counts this secret (data/secrets.json) as found.
@export var secret_id: StringName = &""


func _ready() -> void:
	collision_layer = 0
	collision_mask = 2
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = size
	cs.shape = box
	add_child(cs)
	body_entered.connect(func(b: Node):
		if b.is_in_group(&"player") and not GameState.get_flag(flag):
			GameState.set_flag(flag)
			if secret_id != &"" and GameState.find_secret(secret_id):
				SecretMarker.announce(self, message if message != "" else "You found a secret!")
			elif message != "":
				GameState.say(message))
