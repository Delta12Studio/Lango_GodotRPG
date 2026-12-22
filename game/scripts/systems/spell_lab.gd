extends Node2D
## Practice-only inspector. The tree runs a real physics tick on Step, so collision,
## status timers and the sprite sequence stay in sync. No settings go into a save.
const ARSENAL_MODES := ["Forward", "Area", "Self", "Conjure", "Strike 1", "Strike 2", "Strike 3", "Twin finisher", "Charged release"]
const MODES := ["Forward", "Area", "Imbued slash 1", "Bow",
	"Steel slash 1", "Steel slash 2", "Steel finisher", "Steel combo", "Steel spin",
	"Imbued slash 2", "Imbued finisher", "Imbued combo", "Imbued spin"]
const STEEL_FIRST := 4
const STEEL_LAST := 8
const FULL_COMBOS := [7, 11]
const SPINS := [8, 12]
const STAGE := {2: 1, 4: 1, 5: 2, 6: 3, 7: 1, 9: 2, 10: 3, 11: 1}
var _chaining := false
var _contact := -1
var _watch: EffectHitbox
const DIRECTIONS := ["East", "South-east", "South", "South-west", "West", "North-west", "North", "North-east"]
const LOOKS: Array[StringName] = [&"hide_sigils", &"hide_spell_light"]
const LOOPS := ["Once", "8 directions", "38 combos", "All 304"]
const SPEEDS := [0.25, 0.5, 0.75, 1.0]
var keys := ElementSpells.all_keys()
var spell := 0
var aim := 0
var mode := 0
var cycle := 0
var speed := 3
var zones := false
var frames := true
var active := false
var frozen := false
var _step := false
var _remaining := 0
var _wait := 0.0
var _age := 0
var _zones: Array[Dictionary] = []
var _hud: CanvasLayer
var _readout: Label
var _pause: Button
var _menu: Control
var _old_boxes: bool
var _old_speed := 1.0
var _old_shake := 1.0
var _old_looks := {}   ## sigils and lighting switches as they were
var _serial := 0
var _weapon := -1
var _weapon_aim := 0
var _last := ""
var inspect_live := false
var _telemetry: Label


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_physics_priority = 900
	z_index = 3999
	z_as_relative = false
	_hud = CanvasLayer.new()
	if GameMode.is_arena():
		_hud.scale = ArenaMode.ART_SCALE
	_hud.layer = 48
	add_child(_hud)
	_hud.visible = false
	_telemetry = UIStyle.label("", UIStyle.CREAM)
	_telemetry.position = Vector2(9, 196)
	_telemetry.add_theme_color_override("font_outline_color", Color.BLACK)
	_telemetry.add_theme_constant_override("outline_size", 4)
	_telemetry.add_theme_constant_override("line_spacing", 0)
	_hud.add_child(_telemetry)
	var bar := PanelContainer.new()
	bar.theme = preload("res://scenes/ui/theme/kiana_theme.tres")
	bar.position = Vector2(6, 244)
	bar.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 2))
	_hud.add_child(bar)
	var row := HBoxContainer.new()
	bar.add_child(row)
	_readout = UIStyle.label("", UIStyle.TEAL)
	_readout.custom_minimum_size.x = 211
	_readout.clip_text = true
	row.add_child(_readout)
	_pause = _button(row, "F6 Pause", toggle)
	_button(row, "F7 Step", step)
	_button(row, "F8 Lab", reopen)
	_button(row, "End", finish)


func _button(row: HBoxContainer, text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(action)
	row.add_child(b)
	return b


func _exit_tree() -> void:
	finish()


func prepare(menu: Control) -> void:
	if not active:
		_old_boxes = HitboxDebug.enabled
		_old_speed = VFX._normal_speed
		_old_shake = get_parent().shake_scale
		for tag in LOOKS:
			_old_looks[tag] = get_tree().root.get_meta(tag, false)
		active = true
	_menu = menu
	if not menu.opened.is_connected(_menu_open):
		menu.opened.connect(_menu_open)
	if not menu.closed.is_connected(_menu_close):
		menu.closed.connect(_menu_close)


func _menu_open() -> void:
	if not active:
		return
	_hud.visible = false
	_remaining = 0
	_weapon = -1
	_chaining = false
	_step = false
	if frozen:
		_menu._was_paused = false
		frozen = false
		_pause.text = "F6 Pause"


func _menu_close() -> void:
	if active:
		_hud.visible = true
		_set_speed(SPEEDS[speed])


func _set_speed(value: float) -> void:
	VFX._normal_speed = value
	if not VFX._hitstop_active:
		Engine.time_scale = VFX._speed()


func finish() -> void:
	if not active:
		return
	clear()
	active = false
	_hud.visible = false
	HitboxDebug.enabled = _old_boxes
	get_parent().shake_scale = _old_shake
	_set_speed(_old_speed)
	for tag in LOOKS:
		if _old_looks[tag]:
			get_tree().root.set_meta(tag, true)
		else:
			get_tree().root.remove_meta(tag)
	if is_instance_valid(_menu):
		_menu.opened.disconnect(_menu_open)
		_menu.closed.disconnect(_menu_close)


func clear() -> void:
	inspect_live = false
	_telemetry.text = ""
	_remaining = 0
	_weapon = -1
	_chaining = false
	_zones.clear()
	_last = ""
	_step = false
	if frozen:
		_freeze(false)
	queue_redraw()


func reopen() -> void:
	if _menu.can_open():
		_menu.open()
		_menu._show_page("inspect" if inspect_live else "lab")


func _input(event: InputEvent) -> void:
	if not active or not _hud.visible or not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_F6: toggle()
		KEY_F7: step()
		KEY_F8: reopen()
		KEY_R when frozen and GameMode.is_arena():
			get_tree().get_first_node_in_group(&"main").restart_arena()
		_: return
	get_viewport().set_input_as_handled()


func _freeze(value: bool) -> void:
	frozen = value
	_pause.text = "F6 Play" if value else "F6 Pause"
	get_tree().paused = value


func toggle() -> void:
	_step = false
	_freeze(not frozen)


func step() -> void:
	# Lab runs last, after Kiana and the damage nodes.
	_set_speed(1.0)
	_step = true
	_freeze(false)


func run() -> void:
	if get_parent().is_running():
		return
	inspect_live = false
	_remaining = [1, 8, keys.size(), keys.size() * 8][cycle]
	if GameMode.is_arena():
		if mode >= 3:
			_remaining = 8 if cycle in [1,3] else 1
	elif _steel():
		_remaining = 8 if cycle in [1, 3] else 1
	_serial = 0
	_wait = 0
	_menu.close()


func _physics_process(delta: float) -> void:
	if not active or not _hud.visible or get_tree().paused:
		return
	var hero := get_tree().get_first_node_in_group(&"player") as Kiana
	if hero == null or hero.state == hero.State.DEAD:
		finish()
		return
	_age += 1
	_wait -= delta
	if GameMode.is_arena():
		_arsenal_step(hero)
	if _chaining:
		if hero.state != hero.State.ATTACK or hero._spinning or hero.combo >= 3:
			_chaining = false
		elif hero.recovery_frame() >= hero._move.chain:
			_face(hero, _weapon_aim)
			_swing(hero, hero.combo + 1)
	if _weapon >= 0 and hero.state == hero.State.MOVE:
		_face(hero, _weapon_aim)
		if _weapon != 3:
			_chaining = _weapon in FULL_COMBOS
			_swing(hero, STAGE.get(_weapon, 0))
		else:
			hero._start_bow()
			if not hero.attacked.is_connected(_refund):
				hero.attacked.connect(_refund, CONNECT_ONE_SHOT)
		_weapon = -1
	elif not GameMode.is_arena() and _remaining > 0 and _wait <= 0.0 and hero.state == hero.State.MOVE:
		_preview(hero)
	if not _zones.is_empty():
		for i in range(_zones.size() - 1, -1, -1):
			_zones[i].life -= delta
			if _zones[i].life <= 0:
				_zones.remove_at(i)
		queue_redraw()
	var clips := get_tree().get_nodes_in_group(&"spell_layers")
	var frame_text := ""
	if frames:
		frame_text = "   t%d" % _age
		if not clips.is_empty():
			var clip: Node = clips.back()
			frame_text = "   %d/%d" % [clip.frame + 1, clip.data.frames]
	_readout.text = (_last if _last != "" else "Lab") + frame_text
	if inspect_live:
		_readout.text = "Live  %d%%" % roundi(SPEEDS[speed] * 100.0)
	if GameMode.is_arena():
		var a := hero.arsenal
		if frames and a.phase in ["attack","special","charge","summon","dismiss"]:
			var timing: String = a.phase.capitalize()
			if a.phase in ["attack","special"]:
				var contact := 0.23 if a.phase == "special" and a.weapon == "L" else a.CONTACT
				var hit := roundi(contact*a.duration*60)
				var tick_now := roundi(a.progress*a.duration*60)
				timing = "Windup" if tick_now < hit else ("Contact" if tick_now == hit else "Recover")
			_readout.text = "%s %s  %s  f%d" % [a.weapon, "Special" if a.phase == "special" else str(a.stage+1), timing, hero.sprite.frame+1]
		if inspect_live or zones:
			queue_redraw()
	elif inspect_live or mode == 2 or mode >= STEEL_FIRST:
		if hero.state == hero.State.ATTACK:
			if is_instance_valid(hero._blade) and hero._blade != _watch:
				_watch = hero._blade
				_watch.landed.connect(_on_contact, CONNECT_ONE_SHOT)
			var live := is_instance_valid(hero._blade) and hero._blade.active
			var tick := roundi(hero._t / hero.F)
			var phase := "Spin" if hero._spinning else "Slash %d" % hero.combo
			var status := "LIVE" if live else ("Windup" if not hero._swung else "Recover")
			if frames:
				_readout.text = "%s  t%d  %s" % [phase, tick, status]
				if _contact >= 0:
					_readout.text += "  Hit %d" % _contact
		queue_redraw()
	_telemetry.visible = inspect_live
	if inspect_live:
		var spr := hero.sprite
		var moving := _heading(hero.velocity) if hero.velocity.length_squared() > 0.1 else "still"
		var gear := "Free"
		match hero.state:
			hero.State.ATTACK, hero.State.CHARGE_SPIN: gear = "Sword"
			hero.State.BOW: gear = "Bow"
			hero.State.SHIELD: gear = "Shield"
			hero.State.HOOK: gear = "Hook"
		if spr.animation.begins_with("imbue_"):
			gear = "Bow" if spr.animation.contains("bow") else "Sword"
		var key := hero.elements.imbue_key
		_telemetry.text = "%s  %d/%d   Face %s   Move %s\n%s   Infusion %s" % [
			spr.animation, spr.frame + 1, spr.sprite_frames.get_frame_count(spr.animation),
			_heading(hero.facing), moving, gear, key if key != "" else "none"]
		queue_redraw()
	if GameMode.is_arena() and inspect_live:
		_telemetry.text = "%s  %d   %s  %s  %d%%" % [hero.sprite.animation,hero.sprite.frame+1,
			hero.arsenal.weapon,hero.arsenal.phase,roundi(hero.arsenal.progress*100)]
	if _step:
		_step = false
		_freeze(true)
		_set_speed(SPEEDS[speed])


func _heading(dir: Vector2) -> String:
	return Kiana.MAGIC_DIRS[wrapi(roundi(dir.angle() / (PI / 4.0)), 0, 8)]


func _on_contact(_box: Area2D) -> void:
	var hero := get_tree().get_first_node_in_group(&"player") as Kiana
	if hero and active:
		_contact = roundi(hero._t / hero.F)


func _steel() -> bool:
	return mode >= STEEL_FIRST and mode <= STEEL_LAST


func _swing(hero: Kiana, stage: int) -> void:
	_contact = -1
	hero.elements.set_meta(&"lab_aim", hero.facing)
	if mode in SPINS:
		hero._start_spin()
	else:
		hero._grace = 1.0
		hero.combo = stage - 1
		hero._start_attack()
	hero.elements.remove_meta(&"lab_aim")


func _refund(kind: StringName) -> void:
	if kind == &"arrow":
		GameState.give_item(&"arrows", 1)


func _face(hero: Kiana, direction: int) -> void:
	hero.facing = Vector2.RIGHT.rotated(direction * PI / 4.0).snapped(Vector2.ONE * 0.000001).normalized()
	hero.facing4 = Vector2(signf(hero.facing.x), 0) if absf(hero.facing.x) > 0.8 else Vector2(0, signf(hero.facing.y))


func _preview(hero: Kiana) -> void:
	var m := hero.elements
	var key: String = keys[spell]
	if not _steel() and m.cooldown_left(key) > 0.0:
		_last = "%s ready in %.1f" % [key, m.cooldown_left(key)]
		return
	if mode == 3 and (not GameState.has_item(&"bow") or GameState.item_count(&"arrows") == 0):
		_last = "Bow + arrows needed"
		_remaining = 0
		return
	m.stop_spray()
	m.cancel()
	_face(hero, aim)
	if _steel():
		m.imbue_left = 0.0
		m.imbue_key = ""
		key = ""
	else:
		m.queue.assign(ElementSpells.elements_of(key))
		m.queue_changed.emit()
		m.set_meta(&"lab_aim", hero.facing)
		m.set_meta(&"lab_bow", mode == 3)
		var fired := m.release(mini(mode, 2))
		m.remove_meta(&"lab_aim")
		m.remove_meta(&"lab_bow")
		if not fired:
			return
	_age = 0
	_last = "%s %s %s" % [key, MODES[mode], ["E", "SE", "S", "SW", "W", "NW", "N", "NE"][aim]]
	_serial += 1
	_remaining -= 1
	if mode >= 2:
		_weapon = mode
		_weapon_aim = aim
	_wait = 2.0
	if _remaining > 0:
		if cycle in [1, 3]:
			aim = (aim + 1) % 8
		if not _steel() and (cycle == 2 or (cycle == 3 and _serial % 8 == 0)):
			spell = (spell + 1) % keys.size()


func record_zone(at: Vector2, radius: float, dir: Vector2, cone: float) -> void:
	if not active or not zones:
		return
	_zones.append({"at": to_local(at), "radius": radius, "dir": dir, "cone": cone, "life": 0.12})
	queue_redraw()


func _draw() -> void:
	if not active or not (zones or inspect_live):
		return
	var hero := get_tree().get_first_node_in_group(&"player") as Kiana
	if hero and inspect_live:
		draw_circle(to_local(hero.global_position), 2, Color.GREEN)
	if hero and not GameMode.is_arena() and hero.state in [hero.State.ATTACK, hero.State.CHARGE_SPIN]:
		var edge := hero.STEEL.blade(hero.sprite)
		if edge != Vector4.ZERO:
			var grip := to_local(hero.global_position + Vector2(edge.x, edge.y))
			var tip := to_local(hero.global_position + Vector2(edge.z, edge.w))
			draw_line(grip, tip, Color.WHITE)
			draw_circle(grip, 2, Color.CYAN)
			draw_circle(tip, 2, Color.GOLD)
		var blade := hero._blade
		if zones and is_instance_valid(blade) and blade.active:
			for poly: CollisionPolygon2D in blade.active_polygons():
				var points := (global_transform.affine_inverse() * poly.global_transform) * poly.polygon
				draw_colored_polygon(points, Color(1, 0.66, 0.1, 0.45))
	for zone in _zones:
		var dir: Vector2 = zone.dir
		var half := PI if dir == Vector2.ZERO else acos(clampf(zone.cone, -1.0, 1.0))
		var low := dir.angle() - half
		var high := dir.angle() + half
		var at: Vector2 = zone.at
		var color := Color(1.0, 0.73, 0.18, 0.85)
		draw_arc(at, zone.radius, low, high, 48, color)
		if half < PI:
			for a in [low, high]:
				draw_line(at, at + Vector2.from_angle(a) * zone.radius, color)


func _arsenal_step(hero: Kiana) -> void:
	if _remaining <= 0 or _wait > 0 or hero.state != hero.State.MOVE or hero.arsenal.phase != "idle":
		return
	var key: String = keys[spell]
	var m := hero.elements
	if mode >= 3 and (key.length() != 1 or (mode == 7 and key != "L")):
		_last = "Pick Lightning" if mode == 7 else "Pick one element"
		_remaining = 0
		return
	_face(hero,aim)
	if mode >= 4 and hero.arsenal.weapon != key:
		hero.arsenal.conjure(key)
		_wait = 0.25
		return
	m.stop_spray()
	m.cancel()
	m.set_meta(&"lab_aim",hero.facing)
	if mode >= 4:
		hero.arsenal.attack(mode == 8, 0 if mode == 8 else mode-4)
	else:
		if mode != 3 and m.cooldown_left(key)>0:
			m.remove_meta(&"lab_aim")
			_last = "%s ready in %.1f" % [key,m.cooldown_left(key)]
			return
		m.queue.assign(ElementSpells.elements_of(key))
		m.queue_changed.emit()
		m.release([0,1,3,2][mode])
	m.remove_meta(&"lab_aim")
	_age = 0
	_last = "%s %s %s" % [key,ARSENAL_MODES[mode],DIRECTIONS[aim]]
	_serial += 1
	_remaining -= 1
	_wait = 2.0
	if _remaining > 0:
		if cycle in [1,3]:
			aim = (aim+1)%8
		if mode < 3 and (cycle == 2 or (cycle == 3 and _serial%8 == 0)):
			spell = (spell+1)%keys.size()
