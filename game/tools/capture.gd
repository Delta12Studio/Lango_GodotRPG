extends SceneTree
## Dev tool: runs the game, plays a scripted input sequence and saves screenshots.
##   xvfb-run godot --path game --script res://tools/capture.gd -- <out_dir> [steps]
## steps: comma list of "<frames>:<action>[+action]" e.g. "60:,30:move_right,1:attack,shot"

var out_dir := "/tmp/shots"
var steps: PackedStringArray
var _i := 0
var _wait := 0
var _held: Array = []
var _shot := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	steps = (args[1] if args.size() > 1 else "90:,shot").split(",")
	DirAccess.make_dir_recursive_absolute(out_dir)
	change_scene_to_file("res://scenes/core/main.tscn")


func _physics_process(_d: float) -> bool:
	if _wait > 0:
		_wait -= 1
		return false
	for a in _held:
		Input.action_release(a)
	_held.clear()
	if _i >= steps.size():
		return true
	var s := steps[_i]
	_i += 1
	if s == "shot":
		var img := root.get_texture().get_image()
		img.save_png("%s/shot_%02d.png" % [out_dir, _shot])
		_shot += 1
		return false
	if s.begins_with("tp:"):
		var xy := s.substr(3).split(";")
		var p := get_first_node_in_group(&"player")
		p.global_position = Vector2(float(xy[0]), float(xy[1]))
		return false
	var parts := s.split(":")
	_wait = int(parts[0])
	if parts.size() > 1 and parts[1] != "":
		for a in parts[1].split("+"):
			Input.action_press(a)
			_held.append(a)
	return false
