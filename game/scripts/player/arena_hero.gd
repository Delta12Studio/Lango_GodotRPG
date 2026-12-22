extends RefCounted
## Arena-only presentation. Every sheet is an independent action. Heading rows
## start at east and advance clockwise. Physics stays in 480 × 270 world units.
const ROOT := "res://assets/rebirth/hero/"
const CELL := 128
const EXTRA := {"charge_walk": 10, "death": 12, "respawn": 18, "shield_hit": 24, "parry": 24, "shield_lower": 24, "stop": 24}
const BODY_RATES := {"idle": 6, "walk": 24, "run": 35, "sprint": 38, "dash": 48,
	"start": 42, "turn": 42, "stop": 28}
const ARMED_RATES := {"idle": 6, "walk": 24, "run": 35, "dash": 48, "charge": 15,
	"charge_walk": 19, "strike1": 32, "strike2": 32, "strike3": 32, "release": 25, "summon": 30}
const LOOPS := ["idle", "walk", "run", "sprint", "charge_walk"]
const READY := [1, 1, 2, 2, 2, 1]


static func install(sprite: AnimatedSprite2D, timing: SpriteFrames, directions: Array, short: Array) -> void:
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	var actions := {}
	for name in timing.get_animation_names():
		if name.ends_with("_south") or name.ends_with("_S"):
			actions[name.trim_suffix("_south").trim_suffix("_S")] = name
	var rates := EXTRA.duplicate()
	rates.merge(BODY_RATES, true)
	for element in ["fire", "ice", "lightning", "earth", "water"]:
		for pose in ARMED_RATES:
			rates["arsenal_" + element + "_" + pose] = ARMED_RATES[pose]
	rates["arsenal_lightning_strike4"] = 36
	for action in rates:
		actions[action] = ""
	for action: String in actions:
		var file := ROOT + action + ".png"
		if action == "imbue_bow" or not ResourceLoader.exists(file):
			continue
		var page := load(file) as Texture2D
		var count := page.get_width() / CELL
		var base: StringName = actions[action]
		for row in 8:
			var heading: String = short[row] if action.begins_with("magic_") else directions[row]
			var clip := StringName(action + "_" + heading)
			var original := clip if timing.has_animation(clip) else base
			frames.add_animation(clip)
			var pose: String = action.split("_", true, 2)[2] if action.begins_with("arsenal_") else action
			frames.set_animation_loop(clip, pose in LOOPS if rates.has(action) else timing.get_animation_loop(original))
			frames.set_animation_speed(clip, rates[action] if rates.has(action) else timing.get_animation_speed(original))
			for col in count:
				var tex := AtlasTexture.new()
				tex.atlas = page
				tex.region = Rect2(col * CELL, row * CELL, CELL, CELL)
				tex.filter_clip = true
				tex.set_meta(&"gear", action)
				tex.set_meta(&"row", row)
				tex.set_meta(&"column", col)
				if action == "charge_walk":
					tex.set_meta(&"stance", preload("res://scripts/player/weapon_poses.gd").source_clip(
						StringName("magic_spin_" + short[row]), 0))
				var duration := 1.0
				if not rates.has(action) and timing.get_frame_count(original) == count:
					duration = timing.get_frame_duration(original, col)
				frames.add_frame(clip, tex, duration)
	for row in 8:
		var bow := StringName("magic_bow_" + short[row])
		if frames.has_animation(bow):
			var clip := StringName("imbue_bow_" + directions[row])
			frames.add_animation(clip)
			frames.set_animation_speed(clip, 16)
			frames.set_animation_loop(clip, false)
			for i in READY:
				frames.add_frame(clip, frames.get_frame_texture(bow, i))
	sprite.sprite_frames = frames
	sprite.scale = Vector2.ONE * 0.5
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	preload("res://scripts/player/arena_gear.gd").mount(sprite)
