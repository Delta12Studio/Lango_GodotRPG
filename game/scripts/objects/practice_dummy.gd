extends Enemy
## Reuse the practice post art and the standard enemy hurtbox and status handling.
const POST := preload("res://assets/props/village/scarecrow.png")


func _ready() -> void:
	contact_damage = 0
	knockback_resist = 1.0
	var frames := SpriteFrames.new()
	frames.add_animation(&"idle")
	frames.add_frame(&"idle", POST)
	sprite.sprite_frames = frames
	sprite.position.y = -floorf(POST.get_height() * 0.5)
	super()


func _physics_process(delta: float) -> void:
	_tick_elements(delta)
	position = home
	velocity = Vector2.ZERO
	contact.active = false
