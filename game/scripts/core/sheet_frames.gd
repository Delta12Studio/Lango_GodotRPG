class_name SheetFrames
extends RefCounted
## Turns an Aseprite-style JSON + PNG sheet (pixelfx layout:
## res://assets/vfx/pixelfx/<name>/sheet.json) into SpriteFrames, cached.
## The VFX autoload may use its own loader; props use this one for pickups/chests.

static var _cache: Dictionary = {}


static func get_frames(effect: StringName, root := "res://assets/vfx/pixelfx/") -> SpriteFrames:
	if _cache.has(effect):
		return _cache[effect]
	var base := root + String(effect) + "/"
	var f := FileAccess.open(base + "sheet.json", FileAccess.READ)
	if f == null:
		return null
	var data: Dictionary = JSON.parse_string(f.get_as_text())
	var tex: Texture2D = load(base + "sheet.png")
	var meta: Dictionary = data.get("meta", {}).get("pixelfx", {})
	var sf := SpriteFrames.new()
	sf.set_animation_speed(&"default", float(meta.get("fps", 30)))
	sf.set_animation_loop(&"default", bool(meta.get("loop", false)))
	var frames = data["frames"]
	if frames is Dictionary:
		frames = frames.values()
	for fr in frames:
		var r: Dictionary = fr["frame"]
		var at := AtlasTexture.new()
		at.atlas = tex
		at.region = Rect2(r["x"], r["y"], r["w"], r["h"])
		sf.add_frame(&"default", at)
	_cache[effect] = sf
	return sf


## Pivot (feet / impact point) in frame pixels, from meta.pixelfx.pivot.
static func pivot(effect: StringName, root := "res://assets/vfx/pixelfx/") -> Vector2:
	var f := FileAccess.open(root + String(effect) + "/sheet.json", FileAccess.READ)
	if f == null:
		return Vector2.ZERO
	var meta: Dictionary = JSON.parse_string(f.get_as_text()).get("meta", {}).get("pixelfx", {})
	var p: Array = meta.get("pivot", [0, 0])
	var size: Array = meta.get("frameSize", [0, 0])
	# offset that puts the pivot on the node origin for a centered sprite
	return Vector2(size[0] * 0.5 - p[0], size[1] * 0.5 - p[1])
