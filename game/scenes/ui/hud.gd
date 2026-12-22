extends Control
## HUD: hearts (top-left), Glimmers and small keys (under the hearts), item slot (top-right),
## and a small "Saved" toast. Everything comes from GameState / SaveManager signals.
## Health is in half hearts (STUDIO.md), so hp_per_heart = 2. 4 would draw quarter hearts.

const HEART_FULL := preload("res://assets/ui/heart_full.png")
const HEART_HALF := preload("res://assets/ui/heart_half.png")
const HEART_EMPTY := preload("res://assets/ui/heart_empty.png")
const HEART_Q1 := preload("res://assets/ui/heart_q1.png")
const HEART_Q3 := preload("res://assets/ui/heart_q3.png")
const GLIMMER := preload("res://assets/ui/glimmer.png")
const KEY := preload("res://assets/ui/key.png")
const BIG_KEY := preload("res://assets/ui/boss_key.png")
## Big Key item -> the flag that retires it (its dungeon's boss beaten).
const BIG_KEYS := {&"sunscar_big_key": &"sunscar_boss_defeated"}

const HEARTS_PER_ROW := 10
const BADGES := preload("res://scenes/ui/arena_badges.gd")
const MARGIN := Vector2(4, 4)
const SLOT_SIZE := Vector2(34, 30)

@export var hp_per_heart: int = 2
## Input action name shown on the item slot (as its first key).
@export var item_action: StringName = &"use_item"

var _hearts_box: GridContainer
var _glimmer_label: Label
var _key_row: HBoxContainer
var _key_label: Label
var _big_key_icon: TextureRect
var _stats: PanelContainer
var _spell_chip: PanelContainer
var _item_hint_chip: PanelContainer
var _toast_box: PanelContainer
var _slot: Panel
var _item_icon: TextureRect
var _item_count: Label
var _item_hint: Label
var _shown_glimmers: float = 0.0
var _target_glimmers: int = 0
var _hp: int = 6
var _max_hp: int = 6
var _toast: Label
var _toast_tween: Tween
var _shield_icon: TextureRect
var _mana_bar: Control
var _spell_label: Label
var _infusion_chip: Control
var _element := -1
var _infusion_fill := 0
var _wheel: Control
var _selected := -1
var _mana_shown := -1
var _magic_key := ""
## Training ground element queue and cooldowns (replaces the mana bar and spell chip there).
var _element_hud: Control
## True once the player last pressed a gamepad button or moved a stick, false after a key
## or mouse press; the HUD's button hints follow the device in use.
var _using_pad := false
const PAD_BUTTON_NAMES := {
	JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y",
	JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB",
	JOY_BUTTON_BACK: "Back", JOY_BUTTON_START: "Start",
	JOY_BUTTON_LEFT_STICK: "L3", JOY_BUTTON_RIGHT_STICK: "R3",
}
const SPELL_NAMES := ["Healing Bloom", "Fire Breath", "Ice Spikes", "Divine Shield"]
const SPELL_COLORS := [Color("#80f5ac"), Color("#ff9a68"), Color("#87e6ff"), Color("#ffda70")]
const INFUSION := preload("res://scripts/items/weapon_infusion.gd")
const ELEMENT_NAMES := ["Verdant", "Fire", "Ice", "Radiance"]
const METER_WIDTH := 62
const SHIELD_ICON := "res://assets/ui/icons/shield.png"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS   # track modal screens even while paused
	add_to_group(&"hud")
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build()
	GameState.health_changed.connect(set_health)
	GameState.glimmers_changed.connect(_on_glimmers_changed)
	GameState.keys_changed.connect(_on_keys_changed)
	GameState.items_changed.connect(_refresh_keys)
	GameState.flag_changed.connect(func(_f, _v): _refresh_keys())
	GameState.item_equipped.connect(func(_i): _refresh_item())
	GameState.items_changed.connect(_refresh_item)
	SaveManager.saved.connect(func(_slot): toast("Saved"))
	SaveManager.save_failed.connect(func(_slot, _reason): toast("Could not save. Try again from Pause."))
	_using_pad = not Input.get_connected_joypads().is_empty()
	_refresh_all()
	_hp = GameState.health
	set_health(GameState.health, GameState.max_health)


func _input(event: InputEvent) -> void:
	var pad := _using_pad
	if event is InputEventJoypadButton and event.pressed:
		pad = true
	elif event is InputEventJoypadMotion and absf(event.axis_value) > 0.5:
		pad = true
	elif (event is InputEventKey and event.pressed) or (event is InputEventMouseButton and event.pressed):
		pad = false
	if pad != _using_pad:
		_using_pad = pad
		_refresh_hints()


func _refresh_hints() -> void:
	_magic_key = _action_hint(&"magic")
	_item_hint.text = _action_hint(item_action)


func _process(delta: float) -> void:
	# Dialogue, maps and menus own the screen while the world is paused.
	visible = not get_tree().paused
	if not visible:
		return
	_refresh_magic()
	# Count the money up/down like a till.
	if int(_shown_glimmers) != _target_glimmers:
		var step := maxf(30.0 * delta, absf(_target_glimmers - _shown_glimmers) * 6.0 * delta)
		_shown_glimmers = move_toward(_shown_glimmers, _target_glimmers, step)
		_glimmer_label.text = str(int(round(_shown_glimmers)))


func _physics_process(_delta: float) -> void:
	# Polled (not _unhandled_input) so the touch button's Input.action_press works too.
	if get_tree().paused:
		return
	if not GameMode.is_arena() and InputMap.has_action(&"item_cycle") and GameState.action_just_pressed(&"item_cycle") and not ElementMagic.holding:
		GameState.cycle_item(1)
		_pop(_slot)
	if _shield_icon and _shield_icon.visible:
		var p := get_tree().get_first_node_in_group(&"player")
		var up: bool = p != null and p.has_method(&"is_shielding") and p.is_shielding()
		_shield_icon.modulate = Color(1.5, 1.5, 1.1) if up else Color(1, 1, 1, 0.85)


## current / max are in health points; hp_per_heart of them make one heart.
func set_health(current: int, maximum: int) -> void:
	var grew := maximum > _max_hp
	var hurt := current < _hp
	_hp = clampi(current, 0, maximum)
	_max_hp = maximum
	var heart_count := ceili(float(maximum) / hp_per_heart)
	while _hearts_box.get_child_count() < heart_count:
		var t := TextureRect.new()
		t.texture = HEART_EMPTY
		if GameMode.is_arena():
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.custom_minimum_size = Vector2(11, 10)
		t.pivot_offset = Vector2(5.5, 5)
		_hearts_box.add_child(t)
	while _hearts_box.get_child_count() > heart_count:
		var last := _hearts_box.get_child(_hearts_box.get_child_count() - 1)
		_hearts_box.remove_child(last)
		last.queue_free()
	for i in heart_count:
		var fill := clampi(_hp - i * hp_per_heart, 0, hp_per_heart)
		var heart: TextureRect = _hearts_box.get_child(i)
		heart.texture = _heart_texture(fill)
	if hurt:
		_shake(_hearts_box)
	if grew and heart_count > 0:
		_pop(_hearts_box.get_child(heart_count - 1))
	_pulse_low_health()


func _heart_texture(fill: int) -> Texture2D:
	if GameMode.is_arena():
		return BADGES.heart(roundi(4.0 * fill / hp_per_heart))
	if fill <= 0:
		return HEART_EMPTY
	if fill >= hp_per_heart:
		return HEART_FULL
	var ratio := float(fill) / hp_per_heart
	if ratio <= 0.25:
		return HEART_Q1
	if ratio < 0.75:
		return HEART_HALF
	return HEART_Q3


# ------------------------------------------------------------------ build
func _build() -> void:
	# Stats card, top-left: hearts, mana, Glimmers and keys on one flat panel.
	_stats = PanelContainer.new()
	_stats.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 4))
	if GameMode.is_arena():
		BADGES.trim(_stats)
	_stats.position = MARGIN
	_stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_stats)
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 3)
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stats.add_child(left)

	_hearts_box = GridContainer.new()
	_hearts_box.columns = HEARTS_PER_ROW
	_hearts_box.add_theme_constant_override("h_separation", 2)
	_hearts_box.add_theme_constant_override("v_separation", 1)
	left.add_child(_hearts_box)

	_mana_bar = Control.new()
	_mana_bar.custom_minimum_size = Vector2(62, 4)
	_mana_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mana_bar.draw.connect(_draw_mana)
	left.add_child(_mana_bar)

	var money := HBoxContainer.new()
	money.add_theme_constant_override("separation", 3)
	left.add_child(money)
	money.add_child(_icon(GLIMMER))
	_glimmer_label = _label("0")
	money.add_child(_glimmer_label)

	_key_row = HBoxContainer.new()
	_key_row.add_theme_constant_override("separation", 2)
	_key_row.add_child(_icon(KEY))
	_key_label = _label("0")
	_key_row.add_child(_key_label)
	# a dungeon's Big Key shows next to the small keys until its boss is beaten
	_big_key_icon = _icon(BIG_KEY)
	_key_row.add_child(_big_key_icon)
	money.add_child(_spacer(4))
	money.add_child(_key_row)

	# Equipped spell: a small chip under the card.
	_spell_chip = PanelContainer.new()
	_spell_chip.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 1))
	_spell_chip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_spell_chip)
	_spell_label = _label("")
	_magic_key = _action_hint(&"magic")
	_spell_chip.add_child(_spell_label)
	money.visible = not GameMode.is_arena()   # no shops, no locked doors
	_stats.resized.connect(func(): _spell_chip.position = MARGIN + Vector2(0, _stats.size.y + 2))

	# The active weapon element persists when the equipped spell changes.
	_infusion_chip = Control.new()
	_infusion_chip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_infusion_chip.hide()
	add_child(_infusion_chip)
	_infusion_chip.size = Vector2(METER_WIDTH + 8, 20)
	_infusion_chip.draw.connect(_draw_infusion)

	_element_hud = preload("res://scenes/ui/element_hud.gd").new()
	_element_hud.visible = false
	add_child(_element_hud)
	_stats.resized.connect(func(): _element_hud.position = MARGIN + Vector2(_stats.size.x + 3, 0))

	_wheel = Control.new()
	_wheel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_wheel.visible = false
	add_child(_wheel)
	_wheel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_wheel.draw.connect(_draw_wheel)

	# Item slot, top-right: a 30 px frame with the item, its count and the key to use it.
	_slot = Panel.new()
	_slot.add_theme_stylebox_override(&"panel", UIStyle.panel_box(0, 0))
	if GameMode.is_arena():
		BADGES.trim(_slot)
	_slot.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_slot.position = Vector2(-MARGIN.x - SLOT_SIZE.x, MARGIN.y)
	_slot.size = SLOT_SIZE
	_slot.pivot_offset = SLOT_SIZE / 2
	add_child(_slot)
	_item_icon = TextureRect.new()
	_item_icon.position = Vector2(3, 3)
	_item_icon.size = Vector2(16, 16)
	_item_icon.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	if GameMode.is_arena():
		_item_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		_item_icon.stretch_mode = TextureRect.STRETCH_SCALE
	_slot.add_child(_item_icon)
	_item_count = _label("")
	_item_count.position = Vector2(0, SLOT_SIZE.y - 15)
	_item_count.size = Vector2(SLOT_SIZE.x - 3, 12)
	_item_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_slot.add_child(_item_count)
	_item_hint_chip = PanelContainer.new()
	_item_hint_chip.theme_type_variation = &"RaisedPanel"
	_item_hint_chip.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_item_hint_chip.position = Vector2(-MARGIN.x - SLOT_SIZE.x - 13, MARGIN.y)
	_item_hint_chip.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	add_child(_item_hint_chip)
	_item_hint = _label(_action_hint(item_action))
	_item_hint.add_theme_color_override("font_color", UIStyle.GOLD)
	_item_hint_chip.add_child(_item_hint)
	for c in [_slot, _item_icon, _item_count, _item_hint, _item_hint_chip]:
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Shield badge under the key hint once Kiana owns the shield.
	_shield_icon = TextureRect.new()
	_shield_icon.texture = load(SHIELD_ICON) if ResourceLoader.exists(SHIELD_ICON) else null
	_shield_icon.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_shield_icon.position = Vector2(-MARGIN.x - SLOT_SIZE.x - 18, MARGIN.y + 16)
	_shield_icon.size = Vector2(16, 16)
	_shield_icon.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	if GameMode.is_arena():
		_shield_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		_shield_icon.stretch_mode = TextureRect.STRETCH_SCALE
		_shield_icon.texture = BADGES.item(&"shield")
	_shield_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_shield_icon)

	# Toast: a small panel bottom-right.
	_toast_box = PanelContainer.new()
	_toast_box.add_theme_stylebox_override(&"panel", UIStyle.panel_box(5, 1))
	_toast_box.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_toast_box.grow_horizontal = Control.GROW_DIRECTION_BEGIN   # long toasts grow left, not off screen
	_toast_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_toast_box.position = Vector2(-MARGIN.x, -MARGIN.y)
	_toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_box.modulate.a = 0.0
	add_child(_toast_box)
	_toast = _label("")
	_toast.add_theme_color_override("font_color", UIStyle.TEAL)
	_toast_box.add_child(_toast)


func _refresh_magic() -> void:
	var elements := ElementMagic.world_active(get_tree())
	_element_hud.visible = elements
	_mana_bar.visible = not elements
	_spell_chip.visible = not elements
	if elements:
		_infusion_chip.visible = false
		_wheel.visible = false
		_selected = -1
		return
	var mana := floori(GameState.mana)
	var width := GameState.mana_capacity() + 2.0
	if _mana_shown != mana or _mana_bar.custom_minimum_size.x != width:
		_mana_bar.custom_minimum_size.x = width
		_mana_shown = mana
		_mana_bar.queue_redraw()
	var spell := GameState.equipped_spell
	var hint := "M" if SaveManager.touch_controls_wanted() else _magic_key
	_spell_label.text = "%s  %s" % [hint, SPELL_NAMES[spell]]
	_spell_label.modulate = SPELL_COLORS[spell] if mana >= 10 else UIStyle.MUTED
	var player := get_tree().get_first_node_in_group(&"player")
	var magic: Variant = player.get(&"magic") if player else null
	_infusion_chip.visible = magic != null and magic.infusion >= 0 and magic.infusion_left > 0.0
	if _infusion_chip.visible:
		_infusion_chip.position = _spell_chip.position + Vector2(0, _spell_chip.size.y + 2)
		var fill := ceili(METER_WIDTH * clampf(magic.infusion_left / magic.INFUSION_DURATION, 0.0, 1.0))
		if _element != magic.infusion or _infusion_fill != fill:
			_element = magic.infusion
			_infusion_fill = fill
			_infusion_chip.queue_redraw()
	var selection: int = magic.selection if magic and magic.wheel_open and not get_tree().paused else -1
	if selection != _selected:
		_selected = selection
		_wheel.visible = selection >= 0
		_wheel.queue_redraw()


func _draw_infusion() -> void:
	var color: Color = INFUSION.COLORS[_element]
	UIStyle.draw_frame(_infusion_chip, Rect2(Vector2.ZERO, _infusion_chip.size),
			Color(UIStyle.FILL, UIStyle.PANEL_ALPHA), UIStyle.LINE)
	UIStyle.draw_text(_infusion_chip, Vector2(4, 12), ELEMENT_NAMES[_element], color)
	_infusion_chip.draw_rect(Rect2(4, 15, METER_WIDTH, 2), UIStyle.LINE)
	_infusion_chip.draw_rect(Rect2(4, 15, _infusion_fill, 2), color)


func _draw_mana() -> void:
	_mana_bar.draw_rect(Rect2(0, 0, _mana_bar.custom_minimum_size.x, 4), UIStyle.INK)
	for i in int(GameState.mana_capacity() / 10):
		var x := 1 + i * 10
		_mana_bar.draw_rect(Rect2(x, 1, 9, 2), UIStyle.RAISE)
		var fill := floori(clampf((_mana_shown - i * 10) * 0.9, 0, 9))
		if fill > 0:
			_mana_bar.draw_rect(Rect2(x, 1, fill, 2), UIStyle.TEAL)


func _draw_wheel() -> void:
	var center := (_wheel.size / 2).floor()
	var font := UIStyle.BODY_FONT
	_wheel.draw_rect(Rect2(Vector2.ZERO, _wheel.size), Color(UIStyle.INK, 0.45))
	var mid := Rect2(center - Vector2(46, 16), Vector2(92, 32))
	UIStyle.draw_frame(_wheel, mid, Color(UIStyle.FILL, UIStyle.PANEL_ALPHA), UIStyle.LINE)
	_wheel.draw_string(font, center + Vector2(-46, -3), "10 mana", HORIZONTAL_ALIGNMENT_CENTER, 92, 12, UIStyle.TEAL)
	_wheel.draw_string(font, center + Vector2(-46, 11), "Release to equip", HORIZONTAL_ALIGNMENT_CENTER, 92, 12, UIStyle.MUTED)
	for i in 4:
		var dir: Vector2 = [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT][i]
		var point := center + dir * (100 if dir.x else 38)
		var box := Rect2(point - Vector2(46, 9), Vector2(92, 18))
		var color: Color = SPELL_COLORS[i]
		var chosen := i == _selected
		UIStyle.draw_frame(_wheel, box, UIStyle.LINE if chosen else Color(UIStyle.FILL, UIStyle.PANEL_ALPHA),
				UIStyle.GOLD if chosen else UIStyle.LINE)
		_wheel.draw_string(font, point + Vector2(-46, 4), SPELL_NAMES[i], HORIZONTAL_ALIGNMENT_CENTER, 92, 12,
				UIStyle.CREAM if chosen else color)


## Short message bottom-right that fades away ("Saved", "Got 5 bombs" ...).
func toast(text: String) -> void:
	if _toast_tween and _toast_tween.is_valid():
		_toast_tween.kill()
	_toast.text = text
	_toast_box.reset_size()
	_toast_tween = create_tween().set_pause_mode(Tween.TWEEN_PAUSE_STOP)
	_toast_tween.tween_property(_toast_box, "modulate:a", 1.0, 0.15)
	_toast_tween.tween_interval(1.2)
	_toast_tween.tween_property(_toast_box, "modulate:a", 0.0, 0.4)


func _icon(tex: Texture2D) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex
	t.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


func _label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _spacer(w: int) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(w, 0)
	return c


## The button to show for an action on the device in use (keyboard key or pad button).
func _action_hint(action: StringName) -> String:
	if _using_pad:
		var pad_name := _action_pad_name(action)
		if pad_name != "":
			return pad_name
	return _action_key_name(action)


func _action_pad_name(action: StringName) -> String:
	if not InputMap.has_action(action):
		return ""
	for ev in InputMap.action_get_events(action):
		if ev is InputEventJoypadButton and PAD_BUTTON_NAMES.has(ev.button_index):
			return PAD_BUTTON_NAMES[ev.button_index]
	for ev in InputMap.action_get_events(action):
		if ev is InputEventJoypadMotion:
			if ev.axis == JOY_AXIS_TRIGGER_RIGHT:
				return "RT"
			if ev.axis == JOY_AXIS_TRIGGER_LEFT:
				return "LT"
	return ""


func _action_key_name(action: StringName) -> String:
	if not InputMap.has_action(action):
		return ""
	for ev in InputMap.action_get_events(action):
		if ev is InputEventKey:
			var code: int = ev.physical_keycode if ev.physical_keycode != 0 else ev.keycode
			return OS.get_keycode_string(code)
	return ""


# ------------------------------------------------------------------ refresh
func _refresh_all() -> void:
	_target_glimmers = GameState.glimmers
	_shown_glimmers = GameState.glimmers
	_glimmer_label.text = str(GameState.glimmers)
	_refresh_hints()
	_refresh_keys()
	_refresh_item()


func _on_glimmers_changed(amount: int) -> void:
	_target_glimmers = amount


func _on_keys_changed(_keys: int) -> void:
	_refresh_keys()
	_pop(_key_row)


func _refresh_keys() -> void:
	var big := false
	for item in BIG_KEYS:
		if GameState.has_item(item) and not GameState.get_flag(BIG_KEYS[item]):
			big = true
	if _big_key_icon:
		_big_key_icon.visible = big
	_key_label.visible = GameState.keys > 0
	_key_row.get_child(0).visible = GameState.keys > 0
	_key_row.visible = GameState.keys > 0 or big
	_key_label.text = str(GameState.keys)


func _refresh_item() -> void:
	if GameMode.is_arena():
		_slot.hide()
		_item_hint_chip.hide()
		_shield_icon.hide()
		return
	var id := GameState.equipped_item
	var data := GameState.get_item(id)
	var icon_path: String = data.get("icon", "")
	if GameMode.is_arena() and BADGES.ICONS.has(id):
		_item_icon.texture = BADGES.item(id)
	else:
		_item_icon.texture = load(icon_path) if icon_path != "" and ResourceLoader.exists(icon_path) else null
	var count_id: String = data.get("ammo", id if data.get("stackable", false) else "")
	_item_count.text = str(GameState.item_count(StringName(count_id))) if count_id != "" else ""
	_slot.modulate.a = 1.0 if id != &"" else 0.6
	if _shield_icon:
		_shield_icon.visible = GameState.has_item(&"shield")


## The item slot rectangle on screen (touch controls tap it to cycle items).
func item_slot_rect() -> Rect2:
	return _slot.get_global_rect()


# ------------------------------------------------------------------ juice
func _shake(node: Control) -> void:
	var base := node.position
	var tw := create_tween()
	for i in 4:
		tw.tween_property(node, "position", base + Vector2(randf_range(-2, 2), randf_range(-1, 1)), 0.03)
	tw.tween_property(node, "position", base, 0.03)


func _pop(node: Control) -> void:
	node.pivot_offset = node.size / 2
	var tw := create_tween()
	tw.tween_property(node, "scale", Vector2(1.3, 1.3), 0.08)
	tw.tween_property(node, "scale", Vector2.ONE, 0.12)


var _low_tween: Tween
func _pulse_low_health() -> void:
	var low := _hp > 0 and _hp <= hp_per_heart
	if low and _low_tween == null:
		_low_tween = create_tween().set_loops()
		_low_tween.tween_property(_hearts_box, "modulate", Color(1.6, 1.2, 1.2), 0.35)
		_low_tween.tween_property(_hearts_box, "modulate", Color.WHITE, 0.35)
	elif not low and _low_tween != null:
		_low_tween.kill()
		_low_tween = null
		_hearts_box.modulate = Color.WHITE
