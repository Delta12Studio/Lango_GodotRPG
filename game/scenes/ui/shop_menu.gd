extends Control
## Shop screen. Opens when a dialogue runs {"open_shop": "<id>"} (DialogueManager.shop_requested).
## Stock comes from data/shops.json:
##   id -> { name, keeper, greeting, stock: [{item, price?, requires?, once?}] }
## Prices default to the item's `price` in data/items.json; stackables come in `shop_count`s.
## Items of kind "refill" (Recovery Hearts) heal on the spot instead of going to the bag.
## The game is paused and Kiana locked while the shop is open.

const SHOPS_PATH := "res://data/shops.json"
const GLIMMER := preload("res://assets/ui/glimmer.png")
const CURSOR := preload("res://assets/ui/cursor.png")
const GOLD := Color(1, 0.84, 0.36)
const TEAL := Color(0.3, 0.94, 0.82)
const RED := Color(1, 0.45, 0.4)

signal opened(shop_id: String)
signal closed(shop_id: String)
signal bought(item_id: StringName)

var shop_db: Dictionary = {}
var _shop_id: String = ""
var _shop: Dictionary = {}
var _was_paused := false
var _opened_at := 0

var _title: Label
var _wallet: Label
var _list: VBoxContainer
var _desc: Label
var _status: Label
var _leave: Button


func _ready() -> void:
	add_to_group(&"shop_menu")
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	if FileAccess.file_exists(SHOPS_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(SHOPS_PATH))
		if parsed is Dictionary:
			shop_db = parsed
	_build()
	visible = false
	DialogueManager.shop_requested.connect(open)
	GameState.glimmers_changed.connect(func(_g): _update_wallet())


func is_open() -> bool:
	return visible


func open(shop_id: String) -> void:
	if visible:
		return
	if not shop_db.has(shop_id):
		push_error("Shop: unknown shop '%s'" % shop_id)
		return
	_shop_id = shop_id
	_shop = shop_db[shop_id]
	# DialogueManager.end() (which runs right before) restores the pause state and
	# unlocks Kiana a moment later; pause again and keep her locked while shopping.
	_was_paused = false
	get_tree().paused = true
	_lock_player(true)
	visible = true
	_opened_at = Time.get_ticks_msec()
	_title.text = String(_shop.get("name", "Shop"))
	_status.text = String(_shop.get("greeting", ""))
	_status.add_theme_color_override("font_color", TEAL)
	_update_wallet()
	_fill()
	opened.emit(shop_id)


func close() -> void:
	if not visible:
		return
	visible = false
	get_tree().paused = _was_paused
	GameState.guard_menu_input()
	var id := _shop_id
	closed.emit(id)
	var keeper := String(_shop.get("keeper", ""))
	if keeper != "":
		_toast("%s: Come again!" % keeper)
	# Keep Kiana still a moment so the button that closed the shop doesn't swing the sword.
	await get_tree().create_timer(0.15).timeout
	if not visible and not DialogueManager.is_active():
		_lock_player(false)


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed(&"ui_cancel") or (InputMap.has_action(&"pause") and event.is_action_pressed(&"pause")) \
			or (InputMap.has_action(&"dash") and event.is_action_pressed(&"dash")):
		get_viewport().set_input_as_handled()
		close()
		return
	for action: StringName in [&"interact", &"attack"]:
		if InputMap.has_action(action) and event.is_action_pressed(action):
			get_viewport().set_input_as_handled()
			if Time.get_ticks_msec() - _opened_at < 150:
				return
			var f := get_viewport().gui_get_focus_owner()
			if f is Button and is_ancestor_of(f):
				f.pressed.emit()
			return


# ------------------------------------------------------------------ stock / buying
## The entries Kiana can see right now (requires met, one-offs not bought yet).
func visible_stock() -> Array:
	var out := []
	for e: Dictionary in _shop.get("stock", []):
		if not DialogueManager.check_condition(String(e.get("requires", ""))):
			continue
		if e.get("once", false) and GameState.has_item(StringName(e["item"])):
			continue
		out.append(e)
	return out


func price_of(entry: Dictionary) -> int:
	return int(entry.get("price", GameState.get_item(StringName(entry["item"])).get("price", 0)))


## Tries to buy one stock entry. Returns "" on success, else the reason shown to the player.
func buy(entry: Dictionary) -> String:
	var id := StringName(entry["item"])
	var data := GameState.get_item(id)
	var price := price_of(entry)
	var kind := String(data.get("kind", ""))
	if kind == "refill":
		if GameState.health >= GameState.max_health:
			return "Your hearts are already full."
	elif data.get("stackable", false):
		if GameState.item_count(id) >= int(data.get("max_count", 99)):
			return "You can't carry any more %s." % String(data.get("name", id))
	elif GameState.has_item(id):
		return "You already have that."
	if not GameState.spend_glimmers(price):
		return "Not enough Glimmers."
	if kind == "refill":
		GameState.heal(int(data.get("heal", 2)))
	else:
		GameState.give_item(id, int(data.get("shop_count", 1)))
	bought.emit(id)
	return ""


func _on_buy(entry: Dictionary, button: Button) -> void:
	var err := buy(entry)
	var data := GameState.get_item(StringName(entry["item"]))
	if err == "":
		_status.text = "Thank you! (%s)" % _label_for(entry, data)
		_status.add_theme_color_override("font_color", TEAL)
		var vfx := get_node_or_null(^"/root/VFX")
		var p := get_tree().get_first_node_in_group(&"player") as Node2D
		if vfx and p:
			vfx.spawn(&"collect-burst", p.global_position + Vector2(0, -14), 0.0)
	else:
		_status.text = err
		_status.add_theme_color_override("font_color", RED)
	var idx := button.get_index()
	_fill()
	# Keep the cursor on the same row after the list is rebuilt.
	var rows := _list.get_children()
	if not rows.is_empty():
		var row: Node = rows[mini(idx, rows.size() - 1)]
		var b := row.get_child(0) as Button
		if b:
			b.grab_focus.call_deferred()


# ------------------------------------------------------------------ UI
func _build() -> void:
	var dim := Panel.new()
	dim.theme_type_variation = &"DimPanel"
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(280, 0)
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	panel.add_child(box)

	var head := HBoxContainer.new()
	box.add_child(head)
	_title = Label.new()
	_title.add_theme_font_size_override("font_size", 32)
	_title.add_theme_color_override("font_color", GOLD)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	var gi := TextureRect.new()
	gi.texture = GLIMMER
	gi.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	head.add_child(gi)
	_wallet = Label.new()
	head.add_child(_wallet)

	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 0)
	box.add_child(_list)

	_desc = Label.new()
	_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_desc.custom_minimum_size = Vector2(264, 30)
	_desc.add_theme_color_override("font_color", Color(0.85, 0.85, 0.95))
	box.add_child(_desc)
	_status = Label.new()
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(264, 0)
	box.add_child(_status)

	_leave = Button.new()
	_leave.text = "Leave"
	_leave.icon = CURSOR
	_leave.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_leave.pressed.connect(close)
	_leave.mouse_entered.connect(_leave.grab_focus)
	_leave.focus_entered.connect(func(): _desc.text = ""; _update_cursors())
	box.add_child(_leave)


func _label_for(entry: Dictionary, data: Dictionary) -> String:
	var name := String(data.get("name", entry["item"]))
	if data.get("stackable", false) and int(data.get("shop_count", 1)) > 1:
		name += " x%d" % int(data["shop_count"])
	return name


func _fill() -> void:
	for c in _list.get_children():
		_list.remove_child(c)
		c.queue_free()
	for entry: Dictionary in visible_stock():
		var data := GameState.get_item(StringName(entry["item"]))
		var row := HBoxContainer.new()
		_list.add_child(row)
		var b := Button.new()
		b.text = _label_for(entry, data)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.icon = CURSOR
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(_on_buy.bind(entry, b))
		b.mouse_entered.connect(b.grab_focus)
		b.focus_entered.connect(_on_focus.bind(entry, data))
		row.add_child(b)
		var icon_path := String(data.get("icon", ""))
		var ic := TextureRect.new()
		ic.custom_minimum_size = Vector2(18, 18)
		ic.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
		if icon_path != "" and ResourceLoader.exists(icon_path):
			ic.texture = load(icon_path)
		row.add_child(ic)
		var price := Label.new()
		price.text = "%d" % price_of(entry)
		price.custom_minimum_size = Vector2(28, 0)
		price.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		price.add_theme_color_override("font_color", GOLD)
		row.add_child(price)
		var g := TextureRect.new()
		g.texture = GLIMMER
		g.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
		row.add_child(g)
	var first := _list.get_child(0).get_child(0) as Button if _list.get_child_count() > 0 else _leave
	first.grab_focus.call_deferred()
	_update_cursors.call_deferred()


func _on_focus(entry: Dictionary, data: Dictionary) -> void:
	var extra := ""
	if data.get("stackable", false):
		extra = "  (You have %d/%d)" % [GameState.item_count(StringName(entry["item"])), int(data.get("max_count", 99))]
	_desc.text = String(data.get("description", "")) + extra
	_update_cursors()


func _update_cursors() -> void:
	var f := get_viewport().gui_get_focus_owner()
	# Same trick as the dialogue choices: the cursor only on the focused row, the others
	# indented by the cursor's width so the text doesn't jump.
	for b: Button in find_children("*", "Button", true, false):
		b.icon = CURSOR if b == f else null
		b.add_theme_constant_override("icon_max_width", 7)
		b.add_theme_constant_override("h_separation", 4 if b == f else 11)


func _update_wallet() -> void:
	if _wallet:
		_wallet.text = "%d/%d" % [GameState.glimmers, GameState.max_glimmers]


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast(text)


func _lock_player(locked: bool) -> void:
	var p := get_tree().get_first_node_in_group(&"player")
	if p and p.has_method(&"lock"):
		p.lock(locked)
