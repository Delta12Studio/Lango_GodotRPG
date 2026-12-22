class_name ArenaDiagnostics
extends CanvasLayer
## Arena tool: a small readout on the right edge. Frame timing and live counts, each with
## its own switch on CombatTrials (show_frames, show_counts). Costs nothing while both are off.

const REFRESH_USEC := 250_000
const WINDOW := 120   ## frames the average and the worst frame look back over

var _panel: PanelContainer
var _label: Label
var _frames := PackedFloat32Array()
var _next := 0
var _last_usec := 0
var _shown_usec := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS   # to step aside for the menu
	layer = 11   # above the HUD, below the lab bar and the fade
	_panel = PanelContainer.new()
	_panel.theme = preload("res://scenes/ui/theme/kiana_theme.tres")
	_panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 1))
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_panel.position = Vector2(-4, 38)   # under the item slot
	if GameMode.is_arena():
		scale = ArenaMode.ART_SCALE
		_panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
		_panel.position = Vector2(ArenaMode.DISPLAY_SIZE.x / scale.x - 4, 38)
	add_child(_panel)
	_label = UIStyle.label("", UIStyle.TEAL)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_panel.add_child(_label)
	_panel.hide()


func _process(_delta: float) -> void:
	var arena := get_parent() as CombatTrials
	var menu := get_tree().get_first_node_in_group(&"pause_menu")
	_panel.visible = (arena.show_frames or arena.show_counts) and not (menu and menu.is_open())
	if not _panel.visible:
		_last_usec = 0
		return
	# Real time between frames: slow motion and hitstop change _delta, not this.
	var now := Time.get_ticks_usec()
	if _last_usec > 0:
		if _frames.size() < WINDOW:
			_frames.append((now - _last_usec) / 1000.0)
		else:
			_frames[_next] = (now - _last_usec) / 1000.0
		_next = (_next + 1) % WINDOW
	_last_usec = now
	if now - _shown_usec < REFRESH_USEC:
		return
	_shown_usec = now
	var lines := PackedStringArray()
	if arena.show_frames:
		lines.append("%d FPS" % Engine.get_frames_per_second())
		var memory := OS.get_static_memory_usage()
		if memory > 0:
			lines.append("Heap %.1f MiB" % (memory / 1048576.0))
		lines.append("%.1f ms, worst %.1f" % [average_ms(), worst_ms()])
		lines.append("Logic %.1f ms" % ((Performance.get_monitor(Performance.TIME_PROCESS)
				+ Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0))
	if arena.show_counts:
		lines.append("Enemies %d" % enemy_count(get_tree()))
		lines.append("Effects %d" % effect_count(get_tree()))
	_label.text = "\n".join(lines)
	_panel.reset_size()


func average_ms() -> float:
	var sum := 0.0
	for ms in _frames:
		sum += ms
	return sum / maxi(1, _frames.size())


func worst_ms() -> float:
	var worst := 0.0
	for ms in _frames:
		worst = maxf(worst, ms)
	return worst


static func enemy_count(tree: SceneTree) -> int:
	return tree.get_nodes_in_group(&"enemies").filter(
			func(e): return not e.is_queued_for_deletion() and e.hp > 0).size()


## Spell layers, magic effects, sheets and particles from VFX, and sword or wave hit effects.
static func effect_count(tree: SceneTree) -> int:
	var seen := {}
	for group in [&"vfx_effect", &"mayhem_effect", &"spell_layers"]:
		for node in tree.get_nodes_in_group(group):
			seen[node] = true
	for node in tree.get_nodes_in_group(&"debug_hitbox"):
		if node is EffectHitbox:
			seen[node] = true
	return seen.size()
