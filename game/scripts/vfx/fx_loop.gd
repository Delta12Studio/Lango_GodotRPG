class_name FxLoop
extends Node2D
## Place a looping effect in a level: torches, braziers, campfires, candles, heart/key glints, ripples...
## Instance scenes/vfx/fx_loop.tscn and set `effect`. Fire effects get a night light automatically.

@export var effect: StringName = &"torch"
## Adds the effect's PointLight2D (only effects with a light colour in VFX.TUNING have one).
@export var with_light := true
## Start on a random frame so a row of torches doesn't flicker in sync.
@export var random_start := true
## Extra embers above fire (campfire, brazier).
@export var embers := false

var sprite: Node2D


func _ready() -> void:
	sprite = VFX.make(effect)
	if sprite == null:
		return
	if not with_light:
		for c in sprite.get_children():
			if c is PointLight2D:
				c.queue_free()
	add_child(sprite)
	if random_start and sprite is AnimatedSprite2D:
		var a := sprite as AnimatedSprite2D
		a.frame = randi() % maxi(1, a.sprite_frames.get_frame_count(a.animation))
	if embers:
		var e := VFX.make(&"embers")
		e.position = Vector2(0, -12)
		add_child(e)


## Light or put out (torch puzzles).
func set_lit(lit: bool) -> void:
	visible = lit
	for c in get_children():
		if c is CPUParticles2D:
			c.emitting = lit
