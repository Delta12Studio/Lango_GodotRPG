class_name ItemGet
extends Node2D
## The "item get" moment: Kiana turns to the camera and holds a treasure up over her
## head with both hands while a jingle plays and a text box names it. She lowers it
## once the box is closed. Used by chests, Pieces of Heart, Heart Containers, small
## keys, the Big Key and dungeon items; small pickups (Glimmers, arrows, hearts) skip it.
##
##   var ig := ItemGet.play(self, icon_texture, "You got the Sunhook! ...")
##   await ig.finished
##
## The game is paused for the whole moment (enemies freeze), so everything that has to
## move here runs with PROCESS_MODE_ALWAYS. `popup` (optional) replaces the text box:
## a Callable that opens a node (e.g. the Piece of Heart card); the moment ends when
## that node leaves the tree.

signal finished

## Pixels above Kiana's feet where her raised hands meet (item_get pose, last frame).
const HANDS_Y := -52.0
const HANDS_X := -3.0
const BIG_KEY_ICON := "res://assets/ui/item_get/big_key.png"
const TURN_TIME := 0.12
const RAISE_TIME := 0.42
const LOWER_TIME := 0.18

var icon: Texture2D
var text := ""
var jingle: StringName = &"item_fanfare"
var popup: Callable
var icon_scale := 1.0
## Optional: where the item came from (a chest). Kiana takes a small step away from it so
## the chest doesn't sit behind the item she holds up.
var step_from = null
const STEP_BACK := 14.0

var _player: Node2D
var _item: Sprite2D
var _glow: Sprite2D
var _was_paused := false

static var _active: ItemGet = null


## Starts the moment. `from` is any node in the game tree.
static func play(from: Node, item_icon: Texture2D, item_text: String, options := {}) -> ItemGet:
	var ig := ItemGet.new()
	ig.icon = item_icon
	ig.text = item_text
	ig.jingle = options.get("jingle", &"item_fanfare")
	ig.icon_scale = options.get("scale", 1.0)
	if options.has("step_from"):
		ig.step_from = options["step_from"]
	if options.has("popup"):
		ig.popup = options["popup"]
	var player := from.get_tree().get_first_node_in_group(&"player") as Node2D
	var host: Node = player.get_parent() if player else from.get_tree().current_scene
	if host == null:
		host = from.get_tree().root
	host.add_child(ig)
	return ig


## True while an item-get moment is running (tests, other systems).
static func is_active() -> bool:
	return is_instance_valid(_active)


## The icon an item id shows when held up: its data/items.json icon, with a few overrides.
static func icon_for(item_id: StringName) -> Texture2D:
	var data := GameState.get_item(item_id)
	if data.get("kind", "") == "key" and ResourceLoader.exists(BIG_KEY_ICON):
		return load(BIG_KEY_ICON)   # the HUD's Big Key, drawn twice as big
	var path: String = data.get("icon", "")
	if path != "" and ResourceLoader.exists(path):
		return load(path)
	return null


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	z_index = 60
	_active = self
	add_to_group(&"item_get")   # tools/*_test.gd look for this group
	_player = get_tree().get_first_node_in_group(&"player") as Node2D
	_run()


func _run() -> void:
	_was_paused = get_tree().paused
	get_tree().paused = true
	if _player and _player.has_method(&"item_get_pose"):
		_player.item_get_pose(&"turn")
		_step_back()
		await _wait(TURN_TIME)
		_player.item_get_pose(&"raise")
		await _wait(RAISE_TIME)
	_show_item()
	if jingle != &"":
		Audio.jingle(jingle)
	await _wait(0.35)
	if popup.is_valid():
		var node: Node = popup.call()
		if node and node.is_inside_tree():
			await node.tree_exited
	elif text != "":
		DialogueManager.say([text])
		await DialogueManager.dialogue_ended
		# GameState.say() lines queued during the box show next; wait for them too.
		while DialogueManager.is_active():
			await DialogueManager.dialogue_ended
	await _lower()


func _step_back() -> void:
	if step_from == null or not _player is CharacterBody2D:
		return
	var body := _player as CharacterBody2D
	var away: Vector2 = body.global_position - (step_from as Vector2)
	if away.length() < 1.0:
		return
	var move := away.normalized() * STEP_BACK
	if body.test_move(body.global_transform, move):
		return

	create_tween().tween_property(body, "global_position", body.global_position + move, TURN_TIME)


func _show_item() -> void:
	var at := Vector2(HANDS_X, HANDS_Y)
	if _player:
		global_position = _player.global_position
	# soft glow behind the item
	_glow = Sprite2D.new()
	_glow.texture = _glow_texture()
	var ih := float(icon.get_height()) * icon_scale if icon else 12.0
	_glow.position = at + Vector2(0, -6.0 - ih * 0.5)
	_glow.modulate = Color(1.0, 0.95, 0.7, 0.0)
	add_child(_glow)
	_item = Sprite2D.new()
	_item.texture = icon
	_item.scale = Vector2.ONE * icon_scale
	_item.position = at + Vector2(0, -2)
	if icon:
		_item.offset = Vector2(0, -icon.get_height() * 0.5)
	add_child(_item)
	_item.modulate.a = 0.0
	var tw := create_tween().set_parallel()
	tw.tween_property(_item, "modulate:a", 1.0, 0.12)
	tw.tween_property(_item, "position:y", at.y - 6.0, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_glow, "modulate:a", 1.0, 0.25)
	var pulse := _glow.create_tween().set_loops()
	pulse.tween_property(_glow, "scale", Vector2(1.15, 1.15), 0.5).set_trans(Tween.TRANS_SINE)
	pulse.tween_property(_glow, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_SINE)
	var bob := _item.create_tween().set_loops()
	bob.tween_interval(0.3)
	bob.tween_property(_item, "position:y", at.y - 7.0, 0.6).set_trans(Tween.TRANS_SINE)
	bob.tween_property(_item, "position:y", at.y - 5.0, 0.6).set_trans(Tween.TRANS_SINE)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		var fx: Node = vfx.spawn(&"collect-burst", global_position + at + Vector2(0, -8), 0.0, get_parent())
		if fx:
			fx.process_mode = Node.PROCESS_MODE_ALWAYS


func _lower() -> void:
	if _item:
		var tw := create_tween().set_parallel()
		tw.tween_property(_item, "modulate:a", 0.0, LOWER_TIME)
		tw.tween_property(_glow, "modulate:a", 0.0, LOWER_TIME)
	if _player and _player.has_method(&"item_get_pose"):
		_player.item_get_pose(&"lower")
	await _wait(LOWER_TIME)
	_active = null
	get_tree().paused = _was_paused
	if _player and _player.has_method(&"item_get_pose"):
		_player.item_get_pose(&"done")
	finished.emit()
	queue_free()


func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout


static var _glow_tex: Texture2D


func _glow_texture() -> Texture2D:
	if _glow_tex:
		return _glow_tex
	var s := 40
	var img := Image.create(s, s, false, Image.FORMAT_RGBA8)
	for y in s:
		for x in s:
			var d := Vector2(x + 0.5 - s * 0.5, y + 0.5 - s * 0.5).length() / (s * 0.5)
			var a := clampf(1.0 - d, 0.0, 1.0)
			# a hard-edged, stepped falloff so it reads as pixel art
			a = floorf(a * 4.0) / 4.0
			img.set_pixel(x, y, Color(1, 1, 1, minf(a * 1.3, 0.9)))
	_glow_tex = ImageTexture.create_from_image(img)
	return _glow_tex
