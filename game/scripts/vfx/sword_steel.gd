extends RefCounted
## Physical finish only. The real slash sheet still drives the damage polygons.
const STEEL := preload("res://assets/vfx/shaders/sword_steel.gdshader")
const TRACKS := preload("res://scripts/player/sword_anchors.gd").TRACKS


static func blade(sprite: AnimatedSprite2D) -> Vector4:
	if sprite.animation.begins_with("charge_walk_"):
		var texture := sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
		return TRACKS[texture.get_meta(&"stance")][0]
	if not TRACKS.has(sprite.animation):
		return Vector4.ZERO
	var source := preload("res://scripts/player/weapon_poses.gd").source_clip(sprite.animation, sprite.frame)
	var track: Array = TRACKS[source]
	return track[sprite.frame] if sprite.frame < track.size() else Vector4.ZERO


static func _surface(depth: float, strength: float) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = STEEL
	mat.set_shader_parameter(&"depth", depth)
	mat.set_shader_parameter(&"strength", strength)
	return mat


static func dress(fx: EffectHitbox, stage: int, spin: bool) -> void:
	if fx.infusion or not fx.sprite:
		return
	if spin and fx.visual_sprite:
		var front := fx.visual_sprite
		front.z_index = 1
		front.material = _surface(1.0, 0.85)
		var rear := AnimatedSprite2D.new()
		rear.sprite_frames = front.sprite_frames
		rear.offset = front.offset
		rear.z_index = -1
		rear.material = _surface(-1.0, 0.65)
		fx.add_child(rear)
		front.frame_changed.connect(func(): rear.frame = front.frame)
	else:
		fx.sprite.material = _surface(0.0, [0.48, 0.72, 1.0][stage - 1])
