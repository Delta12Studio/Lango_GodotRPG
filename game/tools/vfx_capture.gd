extends SceneTree
## Dev tool: screenshots of the VFX gallery under different weather / time / effects.
##   xvfb-run godot --path game --resolution 480x270 --script res://tools/vfx_capture.gd -- <out_dir>

var out_dir := "/tmp/vfx_shots"
var gallery: Node
var frame := 0
var shot := 0
# [frame, weather mode, hour, effects to spawn at center]
const PLAN := [
	[20, 0, 12.0, ["sword-slash"]], [26, -1, -1, []],
	[60, 0, 12.0, ["hit-spark", "sparks"]], [64, -1, -1, []],
	[100, 0, 12.0, ["small-explosion"]], [125, -1, -1, []],
	[160, 0, 12.0, ["poof", "dust"]], [170, -1, -1, []],
	[200, 0, 12.0, ["crit-hit"]], [206, -1, -1, []],
	[240, 1, 12.0, []], [360, -1, -1, []],
	[380, 2, 21.0, []], [500, -1, -1, []],
	[520, 3, 10.0, []], [800, -1, -1, []],
	[820, 6, 14.0, []], [940, -1, -1, []],
	[960, 8, 23.0, ["campfire"]], [1200, -1, -1, []],
	[1220, 7, 12.0, ["spell-charge"]], [1360, -1, -1, []],
	[1380, 5, 8.0, []], [1600, -1, -1, []],
]

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gallery = load("res://scenes/vfx/vfx_gallery.tscn").instantiate()
	root.add_child(gallery)
	current_scene = gallery


func _process(_d: float) -> bool:
	frame += 1
	for p in PLAN:
		if p[0] != frame:
			continue
		if p[1] == -1:
			root.get_texture().get_image().save_png("%s/shot_%02d.png" % [out_dir, shot])
			shot += 1
		else:
			gallery.get_node("Weather").set_mode(p[1])
			gallery.get_node("DayNight").time_of_day = p[2]
			for e in p[3]:
				root.get_node("VFX").spawn(StringName(e), Vector2(240, 150))
	return frame > 1620
