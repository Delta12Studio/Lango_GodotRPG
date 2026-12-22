extends Enemy
## Reuse the practice post art and the standard enemy hurtbox and status handling.
const POST := preload("res://assets/props/village/scarecrow.png")


func _ready() -> void:
	contact_damage = 0
	knockback_resist = 1.0
	var frames := SpriteFrames.new()
	frames.add_animation(&"idle")
	var texture: Texture2D = load("res://assets/rebirth/arena_post.png") if GameMode.is_arena() else POST
	frames.add_frame(&"idle", texture)
	sprite.sprite_frames = frames
	sprite.position.y = -floorf(texture.get_height() * 0.5)
	super()
	if GameMode.is_arena():
		sprite.scale = Vector2.ONE * 0.5
		sprite.position.y = -floorf(texture.get_height() * 0.25) + 2.5
		sprite.material = null


func _physics_process(delta: float) -> void:
	_tick_elements(delta)
	position = home
	velocity = Vector2.ZERO
	contact.active = false
