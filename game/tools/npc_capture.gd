extends SceneTree
## Screenshots of the Willowbrook villagers lined up next to Kiana, plus a dialogue
## portrait, to compare their proportions with hers:
##   xvfb-run godot --path game --script res://tools/npc_capture.gd -- /tmp/npcs
## Saves lineup.png (villagers in a row, Kiana first) and portrait_<npc>.png.

const NPCS := ["Pip", "Mira", "Elder", "Bram", "Tobi", "Hilda"]

var out_dir := "/tmp/npcs"
var _f := 0
var main: Node


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	root.get_node("GameState").reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")


func _shot(tag: String) -> void:
	var img := root.get_texture().get_image()
	img.save_png("%s/%s.png" % [out_dir, tag])


func _ent(n: String) -> Node2D:
	return main.area.get_node_or_null("Entities/" + n)


func _physics_process(_d: float) -> bool:
	_f += 1
	main = get_first_node_in_group(&"main")
	var p := get_first_node_in_group(&"player") as Node2D
	var dm := root.get_node("DialogueManager")
	if _f == 30:
		main.change_area("res://scenes/levels/village.tscn", &"from_forest", false)
	if _f == 120:
		p.global_position = Vector2(530, 440)
	if _f == 170:
		# a clear strip of the square: Kiana, then the villagers, 34 px apart
		var x := p.global_position.x + 34.0
		for n in NPCS:
			var v := _ent(n)
			if v:
				v.global_position = Vector2(x, p.global_position.y)
				v._face("south")
				x += 34.0
		p.facing = Vector2.DOWN
		p._play(&"idle", true)
	if _f == 200:
		_shot("lineup")
	var i := (_f - 230) / 90
	if _f >= 230 and i < NPCS.size():
		var v := _ent(NPCS[i])
		var k := (_f - 230) % 90
		if v and k == 0:
			v.interact(p)
		if k == 60:
			_shot("portrait_" + String(NPCS[i]).to_lower())
		if k == 80:
			while dm.is_active():
				dm.end()
	if _f > 230 + 90 * NPCS.size() + 20:
		print("NPC CAPTURE DONE")
		quit()
	return false
