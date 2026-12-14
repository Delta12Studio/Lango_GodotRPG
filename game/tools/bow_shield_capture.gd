extends SceneTree
## Captures Kiana guarding with the shield and drawing the bow in all four directions,
## as one contact sheet (x4), to check the item art in game:
##   xvfb-run godot --path game --script res://tools/bow_shield_capture.gd -- /tmp/bow_shield

var out_dir := "/tmp/bow_shield"
var gs: Node

const DIRS := [Vector2.DOWN, Vector2.RIGHT, Vector2.UP, Vector2.LEFT]
const CELL := Vector2i(64, 64)
const ZOOM := 4


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gs = root.get_node("GameState")
	gs.reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _grab(p: Node2D) -> Image:
	await process_frame
	var img := root.get_texture().get_image()
	var at := Vector2i(p.get_global_transform_with_canvas().origin) - Vector2i(CELL.x / 2, CELL.y - 12)
	var vp := root.get_visible_rect().size
	var scale := img.get_width() / vp.x
	var r := Rect2i(Vector2i(Vector2(at) * scale), Vector2i(Vector2(CELL) * scale))
	var cut := img.get_region(r)
	cut.resize(CELL.x * ZOOM, CELL.y * ZOOM, Image.INTERPOLATE_NEAREST)
	return cut


func _run() -> void:
	await _frames(40)
	var p: Node2D = get_first_node_in_group(&"player")
	for item in [&"shield", &"bow"]:
		gs.give_item(item)
	gs.give_item(&"arrows", 20)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(60)
	var sheet := Image.create(CELL.x * ZOOM * 4, CELL.y * ZOOM * 2, false, Image.FORMAT_RGBA8)
	for i in DIRS.size():
		var d: Vector2 = DIRS[i]
		p.facing4 = d
		p.facing = d
		await _frames(3)
		Input.action_press(&"shield")
		await _frames(30)
		sheet.blit_rect(await _grab(p), Rect2i(Vector2i.ZERO, CELL * ZOOM), Vector2i(i * CELL.x * ZOOM, 0))
		Input.action_release(&"shield")
		await _frames(10)
		gs.equip_item(&"bow")
		Input.action_press(&"use_item")
		await _frames(2)
		Input.action_release(&"use_item")
		await _frames(16)
		sheet.blit_rect(await _grab(p), Rect2i(Vector2i.ZERO, CELL * ZOOM), Vector2i(i * CELL.x * ZOOM, CELL.y * ZOOM))
		await _frames(30)
	sheet.save_png(out_dir + "/bow_shield.png")
	print("saved ", out_dir, "/bow_shield.png")
	quit()
