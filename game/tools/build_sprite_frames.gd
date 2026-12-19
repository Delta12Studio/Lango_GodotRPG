extends SceneTree
## Builds SpriteFrames .tres files from PixelLab-style folders.
##
##   godot --headless --path game --import
##   godot --headless --path game --script res://tools/build_sprite_frames.gd
##
## For every folder res://assets/characters/<name>/ (and enemies/<name>/) it reads
##   rotations/<direction>.png                       -> "idle_<dir>" (1 frame, only if no idle anim)
##   animations/<action>/<direction>/frame_NNN.png   -> "<action>_<dir>"
##   frame_NNN.png directly in the folder            -> "idle" (one-direction objects)
## and writes <folder>/<name>_frames.tres. Directions use underscores
## (south_east). Speeds and looping come from ACTIONS below.

const ROOTS := ["res://assets/characters", "res://assets/characters/enemies", "res://assets/characters/enemies/fury"]
const ACTIONS := {
	"idle": [6.0, true], "walk": [10.0, true], "run": [12.0, true],
	"attack": [20.0, false], "dash": [14.0, false], "hurt": [8.0, false],
	"push": [8.0, true], "death": [10.0, false], "hop": [10.0, true],
	"fly": [12.0, true], "cast": [12.0, false],
	"charge": [6.0, true], "spin": [20.0, false],
	"shield": [16.0, false], "shield_walk": [7.0, true], "bow": [16.0, false],
	"hook": [18.0, false],
	# element casting (tools/make_cast_frames.py); kiana.gd times each pose from these
	"cast_raise": [16.0, false], "cast_charge": [8.0, true], "cast_queue": [20.0, false],
	"cast_forward": [20.0, false], "cast_hold": [6.0, true], "cast_area": [18.0, false],
	"imbue_sword": [16.0, false], "imbue_bow": [16.0, false], "self_shock": [24.0, false],
	"item_get": [10.0, false], "sting": [12.0, false], "flipped": [10.0, true],
	# fury-survivors remakes (assets/characters/enemies/fury)
	"move": [10.0, true], "windup": [12.0, false], "hit": [16.0, false],
}


func _init() -> void:
	for root in ROOTS:
		var d := DirAccess.open(root)
		if d == null:
			continue
		for sub in d.get_directories():
			if sub in ["enemies", "fury", "bolts"]:
				continue
			_build(root + "/" + sub, sub)
	quit()


func _frames_in(path: String) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var d := DirAccess.open(path)
	if d == null:
		return out
	var files := Array(d.get_files()).filter(func(f): return f.ends_with(".png") and f.begins_with("frame"))
	files.sort()
	for f in files:
		out.append(load(path + "/" + f))
	return out


func _build(folder: String, name: String) -> void:
	var sf := SpriteFrames.new()
	sf.remove_animation(&"default")
	var anim_dir := DirAccess.open(folder + "/animations")
	if anim_dir:
		for action in anim_dir.get_directories():
			var cfg: Array = ACTIONS.get(action, [10.0, true])
			var adir := DirAccess.open(folder + "/animations/" + action)
			for dir in adir.get_directories():
				var frames := _frames_in(folder + "/animations/" + action + "/" + dir)
				if frames.is_empty():
					continue
				var an := StringName(action + "_" + dir.replace("-", "_"))
				sf.add_animation(an)
				sf.set_animation_speed(an, cfg[0])
				sf.set_animation_loop(an, cfg[1])
				for t in frames:
					sf.add_frame(an, t)
	var rot := DirAccess.open(folder + "/rotations")
	if rot:
		for f in rot.get_files():
			if not f.ends_with(".png"):
				continue
			var an := StringName("idle_" + f.get_basename().replace("-", "_"))
			if sf.has_animation(an):
				continue
			sf.add_animation(an)
			sf.set_animation_speed(an, 1.0)
			sf.add_frame(an, load(folder + "/rotations/" + f))
	var flat := _frames_in(folder)
	if not flat.is_empty() and not sf.has_animation(&"idle"):
		sf.add_animation(&"idle")
		sf.set_animation_speed(&"idle", 10.0)
		for t in flat:
			sf.add_frame(&"idle", t)
	if sf.get_animation_names().is_empty():
		return
	var out := folder + "/" + name + "_frames.tres"
	var err := ResourceSaver.save(sf, out)
	print("%s: %s (%d animations)" % [out, error_string(err), sf.get_animation_names().size()])
