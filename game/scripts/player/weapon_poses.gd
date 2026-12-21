extends RefCounted
## Assemble once per library. Source art and the shared SpriteFrames stay intact.
## All bodies use a 68 px canvas with the ground at row 56.
const LEGS := ["east", "south", "south", "south", "west", "north", "north", "north"]
const SEAM := [43, 43, 43, 43, 43, 46, 46, 46]
const BOW_READY := [1, 1, 2, 2, 2, 1]


const TRACKS := preload("res://scripts/player/sword_anchors.gd").TRACKS
static var _steps := {}


## The original frontal and rear slash sheets swap hands at contact.
## Pick the authored counterpart on the right-hand side for each exposure.
## Keep the move's heading, timing, swing effect and hit polygons independent.
static func source_clip(clip: StringName, frame: int) -> StringName:
	var parts := String(clip).rsplit("_", true, 1)
	var heading := parts[1]
	if heading == "E" or heading == "W":
		return clip
	var south := heading.begins_with("S")
	var base := StringName(parts[0] + ("_S" if south else "_N"))
	var alternate := StringName(parts[0] + ("_SW" if south else "_NE"))
	if parts[0] == "magic_spin":
		# Stay on one rotation through the turn, including the rear view.
		return alternate if south else base
	var edge: Vector4 = TRACKS[base][frame]
	return base if (edge.x < 0) == south else alternate


static func install(frames: SpriteFrames, originals: SpriteFrames, directions: Array, short_names: Array) -> void:
	for clip in TRACKS:
		for frame in frames.get_frame_count(clip):
			var source := source_clip(clip, frame)
			if source != clip:
				frames.set_frame(clip, frame, originals.get_frame_texture(source, frame), frames.get_frame_duration(clip, frame))
	for i in directions.size():
		var bow := StringName("magic_bow_" + short_names[i])
		var ready := StringName("imbue_bow_" + directions[i])
		if frames.has_animation(ready):
			frames.remove_animation(ready)
		frames.add_animation(ready)
		frames.set_animation_loop(ready, false)
		frames.set_animation_speed(ready, 16.0)
		for index in BOW_READY:
			frames.add_frame(ready, frames.get_frame_texture(bow, index))

		var spin := StringName("magic_spin_" + short_names[i])
		var walk := StringName("walk_" + LEGS[i])
		var stride := StringName("charge_walk_" + directions[i])
		frames.add_animation(stride)
		frames.set_animation_speed(stride, 10.0)
		if _steps.has(stride):
			for texture in _steps[stride]:
				frames.add_frame(stride, texture)
			continue
		_steps[stride] = []
		var torso := frames.get_frame_texture(spin, 0).get_image()
		var seam: int = SEAM[i]
		var lower := Rect2i(0, seam, 68, 68 - seam)
		for step in frames.get_frame_count(walk):
			var image := torso.duplicate() as Image
			var legs := frames.get_frame_texture(walk, step).get_image()
			if legs.get_format() != image.get_format():
				legs.convert(image.get_format())
			# The walk cloak flares left beyond the held cloak. Only take boots.
			var region := lower
			if LEGS[i] == "south":
				region = Rect2i(23, seam, 21, 68 - seam)
				image.fill_rect(lower, Color.TRANSPARENT)
			image.blit_rect(legs, region, region.position)
			var texture := ImageTexture.create_from_image(image)
			texture.set_meta(&"stance", source_clip(spin, 0))
			_steps[stride].append(texture)
			frames.add_frame(stride, texture)
