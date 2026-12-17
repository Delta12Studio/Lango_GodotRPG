extends Sign
## Practice arrows are available anywhere the shrine asks for a shot.
## The western inscription also resets the stone if it gets wedged.

@export var block_room := false
var _start: Vector2


func _ready() -> void:
	if not block_room:
		return
	_start = $"../PushBlock".position
	var plate: FloorSwitch = $"../BlockSwitch"
	var eye: EyeTarget = $"../KeyEye"
	eye.visible = plate.is_pressed or eye.triggered
	eye.collision_layer = 1 if eye.visible else 0
	plate.pressed.connect(func():
		eye.visible = true
		eye.collision_layer = 1
		VFX.spawn(&"poof", eye.global_position + Vector2.UP * 8))


func interact(by: Node) -> void:
	var note := text
	if block_room and not $"../BlockSwitch".is_pressed:
		var block: PushBlock = $"../PushBlock"
		if not block.position.is_equal_approx(_start) and not block._moving:
			block.position = _start
			note = "The stone returns to its starting place. " + note
	if GameState.has_item(&"bow") and GameState.item_count(&"arrows") == 0:
		GameState.give_item(&"arrows", 3)
		note = "You take three spare arrows. " + note
	GameState.say(note)
