class_name Sandbox
extends RefCounted
## Combat sandbox mode (Lead Designer, 2026-12-18): a cut-down game for focused combat work.
##
## Switch: the project setting `kiana/sandbox_mode` in game/project.godot (on for now).
## The environment variable KIANA_SANDBOX=0 or 1 overrides it for one process (the test
## runner turns it off for the full-game suites and on for the sandbox suite).
##
## While it is on:
##   * New Game starts in Willowbrook with everything unlocked (start_run below).
##   * Willowbrook's roads and house doors are closed; the only other place is the training
##     ground, whose exit leads back to town (prepare_area below). No scene file changes:
##     the other areas stay in the project, untouched, for when the world comes back.
##   * The pause menu has a Travel button between town and arena, which also refills.
##   * Saves go to their own folder (SAVE_DIR), so the real slots are never touched.
## With it off, nothing here runs and the game plays as before.

const SETTING := "kiana/sandbox_mode"
const TOWN := "res://scenes/levels/village.tscn"
const ARENA := "res://scenes/levels/training_ground.tscn"
const TOWN_SPAWN := &"sandbox"
const TOWN_SPAWN_POS := Vector2(330, 430)
const SAVE_DIR := "user://saves_sandbox"
## Marks a run started in sandbox mode (kept in the sandbox save like any flag).
const FLAG := &"sandbox_run"
## Every heart in the game: 3 to start, Bram's, the two boss containers, 8 pieces = 2.
const MAX_HEALTH := 16
const WALLET := 250   ## the Big Wallet (Mira's reward)
## Weapons, tools and upgrades from data/items.json. Quest items and keys are left out:
## they would skip story steps, and nothing in the town or arena uses them.
const LOADOUT: Array[StringName] = [&"bow", &"sword", &"shield", &"hook", &"bomb", &"arrows",
		&"fire_rod", &"lantern", &"potion", &"big_quiver", &"big_wallet"]
const AMMO: Array[StringName] = [&"arrows", &"bomb", &"potion"]
const BARRIER_TEXT := "The road is closed while Willowbrook is a training camp. Open the pause menu and pick To Arena to reach the training ground."

static var _enabled: Variant = null


static func enabled() -> bool:
	if _enabled == null:
		var env := OS.get_environment("KIANA_SANDBOX").to_lower()
		if env in ["0", "false", "off"]:
			_enabled = false
		elif env in ["1", "true", "on"]:
			_enabled = true
		else:
			_enabled = bool(ProjectSettings.get_setting(SETTING, false))
	return _enabled


## Tests only: switch for the rest of the process.
static func set_enabled(on: bool) -> void:
	_enabled = on


## The other place Travel goes to from `area_path`, or "" where Travel is not offered.
static func travel_target(area_path: String) -> String:
	if not enabled():
		return ""
	match area_path:
		TOWN: return ARENA
		ARENA: return TOWN
	return ""


static func travel_label(area_path: String) -> String:
	return "To Arena" if travel_target(area_path) == ARENA else "To Town"


## New Game in sandbox mode: Willowbrook, every weapon, item and upgrade, full everything.
## Element magic needs no unlock: all five elements work in the training ground.
static func start_run() -> void:
	var gs := GameState
	gs.spawn_area = TOWN
	gs.spawn_point = TOWN_SPAWN
	gs.set_flag(FLAG)
	gs.max_glimmers = WALLET
	for id in LOADOUT:
		gs.give_item(id)
	# Secrets that raise maximum mana (marked found, so the mana bar is full size).
	for id in gs.MANA_SECRETS:
		gs.set_flag(StringName("secret_" + String(id)))
	# Every Piece of Heart counts as found, so trials do not add hearts on top of MAX_HEALTH.
	for e in gs.secret_db.get("heart_pieces", []):
		gs.set_flag(StringName("heart_piece_" + String(e.get("id", ""))))
	gs.heart_pieces = gs.secret_db.get("heart_pieces", []).size()
	gs.max_health = MAX_HEALTH
	gs.add_glimmers(WALLET)
	refill()


## Full hearts, mana, arrows, bombs and potions.
static func refill() -> void:
	var gs := GameState
	for id in AMMO:
		if gs.has_item(id):
			gs.item_counts[String(id)] = gs.max_count(id)
	gs.items_changed.emit()
	gs.restore_mana()
	gs.heal(gs.max_health)


## Called by Main on each area it loads, before the area enters the tree.
static func prepare_area(area: Node, area_path: String) -> void:
	if not enabled():
		return
	if area_path == ARENA:
		for warp in _warps(area):
			if warp.target_area != TOWN:
				warp.target_area = TOWN
				warp.target_spawn = TOWN_SPAWN
	elif area_path == TOWN:
		_close_town(area)


static func _close_town(area: Node) -> void:
	var spawns := area.get_node_or_null(^"Spawns")
	if spawns and not spawns.has_node(NodePath(String(TOWN_SPAWN))):
		var marker := Marker2D.new()
		marker.name = String(TOWN_SPAWN)
		marker.position = TOWN_SPAWN_POS
		spawns.add_child(marker)
	var entities := area.get_node_or_null(^"Entities")
	for warp in _warps(area):
		if warp.target_area == ARENA:
			continue
		warp.monitoring = false
		warp.process_mode = Node.PROCESS_MODE_DISABLED
		if entities:
			_barrier(entities, warp.position)
	# House doors stay shut: the interiors are other scenes.
	if entities:
		for prop in entities.get_children():
			if prop is VillageProp and not (prop as VillageProp).interior.is_empty():
				var house := prop as VillageProp
				house.interior = ""
				house.text = (house.text + ". " if house.text != "" else "") + "The door is shut for now."


## A closed road: a column of crates, barrels and hay from the village set across the road,
## a wall behind it and a sign in front. `at` is the old warp's position on the town's edge.
static func _barrier(entities: Node, at: Vector2) -> void:
	var west := at.x < float(GameState.ROOM_SIZE.x)
	var side := 1.0 if west else -1.0
	# East: Hilda stands at the road's end (x 916), so the barrier goes right behind her.
	var x := at.x + side * (42.0 if west else 24.0)
	var wall := StaticBody2D.new()
	wall.name = "SandboxWall" + ("West" if west else "East")
	wall.position = Vector2(x - side * 4.0, at.y)
	var shape := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(28, 96)
	shape.shape = box
	wall.add_child(shape)
	entities.add_child(wall)
	for spec in [["crates", Vector2(x, at.y - 20)], ["barrel", Vector2(x + side * 2.0, at.y - 2)],
			["hay_bale", Vector2(x, at.y + 16)], ["barrel", Vector2(x - side * 3.0, at.y + 30)]]:
		var prop: VillageProp = load("res://scenes/props/village_prop.tscn").instantiate()
		prop.name = "SandboxBarrier"
		prop.texture = load("res://assets/props/village/%s.png" % spec[0])
		prop.position = spec[1]
		prop.footprint = Vector2.ZERO   # the wall above blocks
		prop.text = BARRIER_TEXT
		entities.add_child(prop, true)
	# The road's own direction sign stands here: it now says the road is closed.
	var spot := Vector2(x + side * 30.0, at.y - 28)
	for n in entities.get_children():
		if n is Sign and (n as Sign).position.distance_to(spot) < 24.0:
			(n as Sign).text = BARRIER_TEXT
			return
	var sign: Sign = load("res://scenes/props/sign.tscn").instantiate()
	sign.name = "SandboxSign"
	sign.position = spot
	sign.text = BARRIER_TEXT
	entities.add_child(sign, true)


static func _warps(area: Node) -> Array[Warp]:
	var out: Array[Warp] = []
	var stack: Array[Node] = [area]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is Warp:
			out.append(n)
		stack.append_array(n.get_children())
	return out
