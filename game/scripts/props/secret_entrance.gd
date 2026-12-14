class_name SecretEntrance
extends Warp
## A hidden way into a secret cave: stairs under a bush, a cave mouth behind a cracked rock.
## It stays hidden (no sprite, no warp) until its `cover` is cut (a Bush: its Hurtbox is hit)
## or blown up (a CrackedRock: `broken`). Then it shows, chimes and counts `secret_id` as found.
## Once found, the cover is gone for good when the area loads again (the bush won't regrow on it).

@export var secret_id: StringName = &""
@export var cover: NodePath
@export var texture: Texture2D
@export var sprite_offset := Vector2.ZERO
@export var sprite_z := -5
@export var reveal_message: String = "You found a secret passage!"

var _sprite: Sprite2D
var revealed := false


func _ready() -> void:
	super._ready()
	add_to_group(&"secret_entrance")
	_sprite = Sprite2D.new()
	_sprite.texture = texture
	_sprite.offset = sprite_offset
	_sprite.z_index = sprite_z
	add_child(_sprite)
	var c := get_node_or_null(cover)
	if GameState.is_secret_found(secret_id) or c == null:
		if c:
			c.queue_free()
		revealed = true
		return
	_sprite.visible = false
	set_deferred(&"monitoring", false)
	if c.has_signal(&"broken"):
		c.broken.connect(reveal, CONNECT_ONE_SHOT)
	else:
		var hb := c.get_node_or_null(^"Hurtbox")
		if hb and hb.has_signal(&"hurt"):
			hb.hurt.connect(func(_h): reveal(), CONNECT_ONE_SHOT)
		else:
			c.tree_exiting.connect(func(): if is_inside_tree() and not is_queued_for_deletion(): reveal(), CONNECT_ONE_SHOT)


func reveal() -> void:
	if revealed:
		return
	revealed = true
	_sprite.visible = true
	_sprite.modulate.a = 0.0
	create_tween().tween_property(_sprite, "modulate:a", 1.0, 0.35)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position, 0.0)
	GameState.find_secret(secret_id)
	SecretMarker.announce(self, reveal_message)
	# open a moment later, so the swing that cut the bush doesn't drop Kiana straight in
	get_tree().create_timer(0.4).timeout.connect(func(): if is_instance_valid(self): monitoring = true)
