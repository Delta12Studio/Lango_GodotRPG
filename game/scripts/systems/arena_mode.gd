class_name ArenaMode
extends RefCounted
## Arena-only play (GameMode "arena"): everything that differs from the original game.
##
##   * The game starts in the training ground with every weapon, item and upgrade.
##   * Main.change_area always lands here, whatever asks for another place.
##   * The exit is gone, the gate stays shut, the board opens the Arena menu.
##   * Falling or restarting reloads the arena and brings the last encounter back.
##   * Saves live in SAVE_DIR.
## No scene file changes and nothing here runs in the other modes.

const AREA := "res://scenes/levels/training_ground.tscn"
const SPAWN := &"start"
const SAVE_DIR := "user://saves_arena"
const SLOT := 0
const FLAG := &"arena_run"
## UI scenes Main plugs in. Dialogue, shop and world map stay on disk.
const UI_SCENES := ["res://scenes/ui/hud.tscn", "res://scenes/ui/touch_controls.tscn",
		"res://scenes/ui/pause_menu.tscn"]
const FADE := 0.1          ## seconds, each way (the full game uses 0.3)
const DEATH_PAUSE := 0.7   ## long enough to read the fall, short enough to try again

## Developer tools that survive a restart (CombatTrials.TOOLS), and the encounter to bring
## back: {"trial": index} or {"foes": [[practice index, spot, dummy], ...]}.
static var tools := {}
static var encounter := {}
static var started := false


## Called once by Main before the first area loads.
static func begin_session() -> void:
	if started:
		return
	started = true
	var loaded: bool = SaveManager.load_game_quietly(SLOT)
	var hearts: int = GameState.max_health
	if not loaded:
		SaveManager.new_game(SLOT)
		if SaveManager.is_slot_protected(SLOT):
			SaveManager.current_slot = -1   # a newer build's save: play without saving over it
	unlock_all()
	if loaded:   # the Arena menu's "Maximum hearts"
		GameState.max_health = hearts
		GameState.health = hearts


## New Game in arena mode (SaveManager.new_game).
static func unlock_all() -> void:
	GameState.set_flag(FLAG)
	GameState.set_flag(&"arena_gate_open", false)
	GameState.spawn_area = AREA
	GameState.spawn_point = SPAWN
	Sandbox.unlock_all()


## Called by Main on the arena before it enters the tree.
static func prepare_area(area: Node) -> void:
	for warp in Sandbox._warps(area):
		warp.get_parent().remove_child(warp)
		warp.free()
	var trials := area.get_node_or_null(^"Trials") as CombatTrials
	if trials:
		trials.gate = NodePath()   # nothing opens it, so it stays shut


## Opens the pause menu on one page ("arena", "controls", ...), from the board or a button.
static func open_menu(tree: SceneTree, page: String, tab := -1) -> void:
	var menu := tree.get_first_node_in_group(&"pause_menu")
	if menu == null:
		return
	menu.open()
	if menu.is_open():
		if tab >= 0:
			menu.arena_menu.tab = tab
		menu._show_page(page)
