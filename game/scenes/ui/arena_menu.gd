class_name ArenaMenu
extends VBoxContainer
## Every arena development tool in one place, on five tabs. One page of the pause menu
## (arena mode). It only calls the tools: CombatTrials (foes, trials, toggles), ElementMagic,
## the Spell Laboratory, the Animation Inspector and the debug overlays.
##
## LB / RB (Page Up / Page Down) change tabs, up / down picks a row, left / right changes it.

const TABS := ["Character", "Enemies", "Magic", "Animation", "Diagnostics"]
const GROUPS := [1, 5, 10, 20]
const PERCENT := ["25%", "50%", "100%", "200%", "400%"]
const SCALE := [0.25, 0.5, 1.0, 2.0, 4.0]
const SPEEDS := ["100%", "75%", "50%", "25%", "10%"]
const SPEED_VALUES := [1.0, 0.75, 0.5, 0.25, 0.1]
const WEAPONS: Array[StringName] = [&"bow", &"bomb", &"hook"]   ## what the item button can use in a fight

var menu: Control            ## the pause menu that holds this page
var tab := 0
var foe := 0
var group := 0
var trial := 0
var infusion := 0
var rows: Array[OptionRow] = []
var _tabs: Array[Button] = []
var _box: VBoxContainer
var _note: Label


func setup(pause_menu: Control) -> void:
	menu = pause_menu
	add_theme_constant_override("separation", 4)
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation", 2)
	add_child(bar)
	for i in TABS.size():
		var b := Button.new()
		b.text = TABS[i]
		b.focus_mode = Control.FOCUS_NONE   # LB / RB or a click: up / down stay on the rows
		b.pressed.connect(show_tab.bind(i))
		bar.add_child(b)
		_tabs.append(b)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 0)
	_box.custom_minimum_size = Vector2(330, 176)   # the same height on every tab
	add_child(_box)
	_note = UIStyle.label("", UIStyle.TEAL)   # beside the page title, so it costs no height
	_note.set_anchors_preset(Control.PRESET_FULL_RECT)
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	get_parent().get_child(0).add_child(_note)


## Fills the current tab again and focuses its first row.
func open() -> void:
	show_tab(tab)


func show_tab(index: int) -> void:
	tab = wrapi(index, 0, TABS.size())
	for i in _tabs.size():
		_tabs[i].modulate = Color.WHITE if i == tab else Color(1, 1, 1, 0.55)
		_tabs[i].theme_type_variation = &"" if i == tab else &"DisabledButton"
		_tabs[i].add_theme_color_override("font_color", UIStyle.GOLD if i == tab else UIStyle.CREAM)
	for child in _box.get_children():
		_box.remove_child(child)   # now, so focus lands on the new rows
		child.queue_free()
	rows.clear()
	_note.text = ""
	if _arena() == null or _magic() == null:
		return
	[_character, _enemies, _spells, _animation, _diagnostics][tab].call()
	# Up on the first row wraps to the last, and back.
	for i in rows.size():
		rows[i].focus_neighbor_top = rows[wrapi(i - 1, 0, rows.size())].get_path()
		rows[i].focus_neighbor_bottom = rows[wrapi(i + 1, 0, rows.size())].get_path()
	rows[0].grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	var by := 0
	if event is InputEventJoypadButton and event.pressed:
		by = int(event.button_index == JOY_BUTTON_RIGHT_SHOULDER) - int(event.button_index == JOY_BUTTON_LEFT_SHOULDER)
	elif event is InputEventKey and event.pressed and not event.echo:
		by = int(event.keycode == KEY_PAGEDOWN) - int(event.keycode == KEY_PAGEUP)
	if by != 0:
		get_viewport().set_input_as_handled()
		Audio.sfx(&"ui_move")
		show_tab(tab + by)


func row(text: String) -> OptionRow:
	for r in rows:
		if r.text == text:
			return r
	return null


# ------------------------------------------------------------------ tabs

func _character() -> void:
	var arena := _arena()
	_do("Restore health and resources", func():
		Sandbox.refill()
		_say("Everything is full"))
	_add(OptionRow.toggle("Invincible", func(): return arena.infinite_player, func(v): arena.infinite_player = v))
	_add(OptionRow.toggle("Infinite ammunition", func(): return arena.infinite_ammo, func(v):
		arena.infinite_ammo = v
		if v:
			Sandbox.refill_ammo()))
	_add(OptionRow.choice("Item button weapon", WEAPONS.map(func(id): return GameState.get_item(id).name), WEAPONS,
			func(): return GameState.equipped_item, GameState.equip_item))
	_add(OptionRow.choice("Damage dealt", PERCENT, SCALE, func(): return arena.damage_dealt, func(v): arena.damage_dealt = v))
	_add(OptionRow.choice("Damage taken", PERCENT, SCALE, func(): return arena.damage_taken, func(v): arena.damage_taken = v))
	var hearts := range(3, Sandbox.MAX_HEALTH / 2 + 1)
	_add(OptionRow.choice("Maximum hearts", hearts, hearts, func(): return GameState.max_health / 2, func(v):
		GameState.max_health = v * 2
		GameState.heal(GameState.max_health)))
	_add(OptionRow.toggle("Leaf Shield", func(): return GameState.has_item(&"shield"), _own.bind(&"shield")))
	_add(OptionRow.toggle("Big Quiver", func(): return GameState.has_item(&"big_quiver"), _own.bind(&"big_quiver")))


func _enemies() -> void:
	var arena := _arena()
	_add(OptionRow.option("Enemy", func(): return CombatTrials.PRACTICE[foe][0],
			func(by): foe = wrapi(foe + by, 0, CombatTrials.PRACTICE.size())))
	_add(OptionRow.option("How many", func(): return str(GROUPS[group]), func(by): group = wrapi(group + by, 0, GROUPS.size())))
	_do("Spawn this enemy", _spawn.bind(false, false))
	_do("Spawn a mixed group", _spawn.bind(true, false))
	_do("Spawn practice dummies", _spawn.bind(false, true))
	_add(OptionRow.option("Encounter", func(): return CombatTrials.TRIALS[trial].name,
			func(by): trial = wrapi(trial + by, 0, CombatTrials.TRIALS.size())))
	_do("Start this encounter", func():
		arena.stop_trial()
		arena.start_trial(trial)
		menu.close())
	_do("Restart encounter", menu.restart_encounter)
	_do("Remove all enemies", func():
		remove_enemies()
		_say("Arena cleared"))
	_add(OptionRow.toggle("Freeze enemy AI", func(): return Enemy.ai_frozen, func(v): Enemy.freeze_ai(get_tree(), v)))
	_add(OptionRow.toggle("Infinite enemy health", func(): return arena.infinite_enemy, func(v): arena.infinite_enemy = v))


func _spells() -> void:
	_do("Spell Laboratory", func():
		_arena().stop_trial()   # the lab needs the floor
		menu._show_page("lab"))
	_do("All 38 combos: pick one to cast", func(): menu._show_page("combos"))
	var keys: Array = [""] + Array(ElementSpells.all_keys())
	infusion = maxi(0, keys.find(_magic().imbue_key))
	_add(OptionRow.option("Weapon infusion", func(): return "None" if infusion == 0 else ElementSpells.spell_name(keys[infusion]),
			func(by):
				infusion = wrapi(infusion + by, 0, keys.size())
				_infuse(keys[infusion])))
	_add(OptionRow.toggle("No cooldowns", func(): return ElementMagic.no_cooldowns, func(v):
		ElementMagic.no_cooldowns = v
		if v:
			_magic().reset_cooldowns()))
	_do("Reset all cooldowns", func():
		_magic().reset_cooldowns()
		_say("Every combo is ready"))
	_do("Clear the spell queue", func():
		_magic().cancel()
		_say("Spell queue cleared"))
	_add(_visual("Magic sigils", &"hide_sigils"))
	_add(_visual("Spell lighting", &"hide_spell_light"))


func _animation() -> void:
	var arena := _arena()
	_do("Animation Inspector", func(): menu._show_page("inspector"))
	_do("Live attacks, step by step (Spell Laboratory)", func():
		arena.stop_trial()
		menu._show_page("lab"))
	_add(OptionRow.choice("Game speed", SPEEDS, SPEED_VALUES, func(): return arena.game_speed, func(v): arena.game_speed = v))


func _diagnostics() -> void:
	var arena := _arena()
	_add(OptionRow.toggle("FPS and frame timing", func(): return arena.show_frames, func(v): arena.show_frames = v))
	_add(OptionRow.toggle("Enemy and effect count", func(): return arena.show_counts, func(v): arena.show_counts = v))
	_add(OptionRow.toggle("Damage numbers", func(): return DamageNumbers.enabled, func(v):
		DamageNumbers.enabled = v
		SaveManager.set_setting("arena_damage_numbers", v)))
	_add(OptionRow.toggle("Damage per second", func(): return arena.show_dps, func(v): arena.show_dps = v))
	_add(OptionRow.toggle("Hitboxes and hurtboxes", func(): return HitboxDebug.enabled, func(v): HitboxDebug.enabled = v))
	_add(OptionRow.toggle("Collision", func(): return CollisionDebug.enabled, func(v): CollisionDebug.enabled = v))
	_add(OptionRow.choice("Camera shake", ["Off", "50%", "100%", "150%"], [0.0, 0.5, 1.0, 1.5],
			func(): return arena.shake_scale, func(v): arena.shake_scale = v))


# ------------------------------------------------------------------ actions

func remove_enemies() -> void:
	var arena := _arena()
	arena.stop_trial()
	arena.clear_practice()
	get_tree().call_group(&"pickup", &"queue_free")
	ArenaMode.encounter = {}


func _spawn(mixed: bool, dummy: bool) -> void:
	var arena := _arena()
	var count: int = GROUPS[group]
	arena.stop_trial()
	if not mixed and not dummy and CombatTrials.PRACTICE[foe][0].ends_with("(boss)"):
		if get_tree().get_nodes_in_group(&"practice_enemy").any(func(e): return e.has_signal(&"defeated")):
			arena.remove_foes()   # bosses come one at a time
		arena.spawn_practice(foe)
	elif not arena.has_room():
		_say("No room: remove enemies first")
		return
	elif count == 1 and not mixed and not dummy:
		arena.spawn_practice(foe)
	elif arena.spawn_group(0 if dummy else foe, count, mixed, dummy) == 0:
		_say("No room: remove enemies first")
		return
	menu.close()


func _infuse(key: String) -> void:
	var magic := _magic()
	magic.imbue_key = key
	magic.imbue_left = ElementSpells.IMBUE_TIME[key.length() - 1] if key != "" else 0.0


func _own(on: bool, id: StringName) -> void:
	if on:
		GameState.give_item(id)
	else:
		GameState.owned_items.erase(id)
		for ammo in Sandbox.AMMO:
			GameState.item_counts[String(ammo)] = mini(GameState.item_count(ammo), GameState.max_count(ammo))
		GameState.items_changed.emit()


func _visual(text: String, tag: StringName) -> OptionRow:
	return OptionRow.toggle(text, func(): return not get_tree().root.get_meta(tag, false),
			func(v): get_tree().root.set_meta(tag, not v))


func _add(r: OptionRow) -> void:
	_box.add_child(r)
	rows.append(r)


func _do(text: String, run: Callable) -> void:
	_add(OptionRow.action(text, run))


func _say(text: String) -> void:
	_note.text = text


func _arena() -> CombatTrials:
	return get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials


func _magic() -> ElementMagic:
	var hero := get_tree().get_first_node_in_group(&"player")
	return hero.elements if hero else null
