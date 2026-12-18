class_name VfxPlus
extends RefCounted
## Element magic effects never carry a night light: they spawn on every tap and swing, and a
## PointLight2D entering the tree stalls the web build for about 0.6 s each time.
## Element magic effects: pixelfx sheets played as downloaded, shrunk to Kiana's scale with
## smooth filtering so their soft glow survives, plus an optional additive copy on top that
## makes fire, lightning, ice and water brighter. The Lead Designer approved this look for
## element magic (ART.md "Element magic effects"); everything else keeps VFX's nearest filter.


## One-shot or looping effect at a world position. Returns the node (or null).
static func spawn(effect: StringName, pos: Vector2, scale := 0.5, glow := 0.0, rotation := 0.0, parent: Node = null) -> AnimatedSprite2D:
	# In crowded fights shed cosmetic overlays before dropping any gameplay nodes.
	var tree := VFX.get_tree()
	if tree.get_node_count_in_group(&"mayhem_effect") >= 144 and tree.has_group(&"element_arena"):
		return null
	var node := VFX.spawn(effect, pos, rotation, parent, false) as AnimatedSprite2D
	if node:
		if node.is_inside_tree() and node.get_tree().has_group(&"element_arena"):
			node.add_to_group(&"mayhem_effect")
			node.speed_scale = maxf(node.speed_scale, 2.4)
		_style(node, scale, glow)
	return node


## Effect that follows `target` (status effects on a foe).
static func attach(effect: StringName, target: Node2D, offset := Vector2.ZERO, scale := 0.5, glow := 0.0) -> AnimatedSprite2D:
	var node := VFX.attach(effect, target, offset, false) as AnimatedSprite2D
	if node:
		_style(node, scale, glow)
		node.z_index = 2
	return node


static func _style(node: AnimatedSprite2D, scale: float, glow: float) -> void:
	node.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	node.scale = Vector2(scale, scale) * signf(node.scale.x) if node.scale.x != 0.0 else Vector2(scale, scale)
	if glow <= 0.0:
		return
	var add := AnimatedSprite2D.new()
	add.sprite_frames = node.sprite_frames
	add.centered = node.centered
	add.offset = node.offset
	add.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	add.modulate = Color(1, 1, 1, glow)
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	add.material = mat
	node.add_child(add)
	# Only the source advances. A second playback clock drifts on speed changes or seeks.
	add.animation = node.animation
	add.frame = node.frame
	node.frame_changed.connect(func(): if is_instance_valid(add): add.frame = node.frame)
