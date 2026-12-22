extends HBoxContainer
## Compare copies of the live library while the world stays paused. Never seek
## Kiana's own sprite, mutate shared clip timing or simulate input in this view.
var actions: Array[String] = []
var action := 0
var direction := 2
var cycle := false
var playing := true
var pose: AnimatedSprite2D
var idle: AnimatedSprite2D
var _lab: Node
var _clock := 0.0
var _title: Label
var _detail: Label
var _play: Button
var _heading: Button
var _action_button: Button
var _marks: Control
var _clips := {}


func prepare(menu: Control, lab: Node) -> void:
	var hero := get_tree().get_first_node_in_group(&"player") as Kiana
	if not hero:
		return
	_lab = lab
	for c in get_children():
		remove_child(c)
		c.queue_free()
	_clips.clear()
	actions.clear()
	for name in hero.sprite.sprite_frames.get_animation_names():
		# Long suffixes must win over the "_east" in "_north_east".
		var key := String(name)
		var heading := -1
		for i in [1, 3, 5, 7, 0, 2, 4, 6]:
			for suffix in ["_" + String(Kiana.DIRS[i]), "_" + Kiana.MAGIC_DIRS[i]]:
				if key.ends_with(suffix):
					key = key.trim_suffix(suffix)
					heading = i
					break
			if heading >= 0:
				break
		if hero.sprite.sprite_frames.get_frame_count(name) == 0:
			continue
		if not _clips.has(key):
			_clips[key] = {}
			actions.append(key)
		_clips[key][heading] = name
	_clips["charge_hold"] = _clips["magic_spin"]
	actions.insert(0, "charge_hold")
	if _clips.has("charge_walk"):
		actions.erase("charge_walk")
		actions.insert(1, "charge_walk")
	action = clampi(action, 0, actions.size() - 1)
	var controls := VBoxContainer.new()
	controls.custom_minimum_size.x = 174
	controls.add_theme_constant_override("separation", 2)
	add_child(controls)
	_action_button = _picker(menu, controls, func(_b: Button, change: int):
		action = wrapi(action + change, 0, actions.size())
		if change:
			_select())
	_heading = _picker(menu, controls, func(_b: Button, change: int):
		if change:
			direction = wrapi(direction + change, 0, 8)
			_select())
	_picker(menu, controls, func(b: Button, change: int):
		if change:
			cycle = not cycle
		b.text = "< Cycle directions >" if cycle else "< Loop clip >")
	menu._lab_pick(controls, lab, "speed", ["Speed 25%", "Speed 50%", "Speed 75%", "Speed 100%"])
	var row := HBoxContainer.new()
	controls.add_child(row)
	menu._menu_button(row, "Prev", _step.bind(-1))
	_play = menu._menu_button(row, "Pause" if playing else "Play", _toggle)
	menu._menu_button(row, "Next", _step.bind(1))
	menu._link_row(row)
	menu._menu_button(controls, "Inspect live actions", func():
		lab.inspect_live = true
		menu.close())
	menu._menu_button(controls, "Back to lab", func():
		lab.inspect_live = false
		menu._show_page("lab"))

	var col := VBoxContainer.new()
	add_child(col)
	_title = UIStyle.label("", UIStyle.TEAL)
	_title.clip_text = true
	col.add_child(_title)
	var preview := Control.new()
	preview.custom_minimum_size = Vector2(238, 120)
	col.add_child(preview)
	idle = _copy(preview, hero, 55)
	pose = _copy(preview, hero, 174)
	_marks = Control.new()
	preview.add_child(_marks)
	_marks.draw.connect(_anchors)
	var legend := HBoxContainer.new()
	legend.add_theme_constant_override("separation", 9)
	col.add_child(legend)
	_detail = UIStyle.label("", UIStyle.MUTED)
	legend.add_child(_detail)
	legend.add_child(UIStyle.label("Feet", Color.GREEN))
	legend.add_child(UIStyle.label("Grip", Color.CYAN))
	legend.add_child(UIStyle.label("Tip", Color.GOLD))
	_select()


func _copy(preview: Control, hero: Kiana, x: int) -> AnimatedSprite2D:
	var copy := AnimatedSprite2D.new()
	copy.sprite_frames = hero.sprite.sprite_frames
	copy.position = Vector2(x, 56)
	copy.scale = hero.sprite.scale * 2
	copy.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	preview.add_child(copy)
	if GameMode.is_arena():
		preload("res://scripts/player/arena_gear.gd").mount(copy)
	return copy


func _anchors() -> void:
	for spr in [idle, pose]:
		var ground: Vector2 = spr.position + Vector2(0, 44)
		_marks.draw_line(ground - Vector2(46, 0), ground + Vector2(46, 0), UIStyle.MUTED)
		_marks.draw_circle(ground, 2, Color.GREEN)
	var blade := Kiana.STEEL.blade(pose)
	if blade != Vector4.ZERO:
		_marks.draw_circle(Vector2(174, 100) + Vector2(blade.x, blade.y) * 2, 2, Color.CYAN)
		_marks.draw_circle(Vector2(174, 100) + Vector2(blade.z, blade.w) * 2, 2, Color.GOLD)


func _picker(menu: Control, column: Control, change: Callable) -> Button:
	var b: Button = menu._menu_button(column, "", func(): pass)
	change.call(b, 0)
	b.pressed.connect(change.bind(b, 1))
	b.gui_input.connect(func(ev: InputEvent):
		var shift := int(ev.is_action_pressed(&"ui_right")) - int(ev.is_action_pressed(&"ui_left"))
		if shift:
			change.call(b, shift)
			b.accept_event())
	return b


func _clip(key: String) -> StringName:
	for off in [0, 1, -1, 2, -2, 3, -3, 4]:
		var i := wrapi(direction + off, 0, 8)
		if _clips[key].has(i):
			return _clips[key][i]
	return _clips[key][-1]


func _select() -> void:
	_clock = 0.0
	_action_button.text = "< %s >" % actions[action].capitalize()
	_heading.text = "< %s >" % _lab.DIRECTIONS[direction]
	idle.animation = _clip("idle")
	pose.animation = _clip(actions[action])
	pose.frame = 0
	_refresh()


func _refresh() -> void:
	_title.text = "Idle  /  %s" % pose.animation
	_detail.text = "Frame %d / %d" % [pose.frame + 1, _count()]
	_marks.queue_redraw()


func _count() -> int:
	if actions[action] == "charge_hold":
		return 1
	return pose.sprite_frames.get_frame_count(pose.animation)


func _toggle() -> void:
	playing = not playing
	_play.text = "Pause" if playing else "Play"


func _step(by: int) -> void:
	if playing:
		_toggle()
	_clock = 0.0
	pose.frame = wrapi(pose.frame + by, 0, _count())
	_refresh()


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree() or not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_F6: _toggle()
		KEY_F7: _step(1)
		_: return
	get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if not is_visible_in_tree() or not playing or not is_instance_valid(pose):
		return
	var library := pose.sprite_frames
	var rate := library.get_animation_speed(pose.animation)
	if rate <= 0.0:
		return
	_clock += delta / maxf(Engine.time_scale, 0.01) * _lab.SPEEDS[_lab.speed]
	var duration := 0.6 if _count() == 1 else library.get_frame_duration(pose.animation, pose.frame) / rate
	while _clock >= duration:
		_clock -= duration
		if cycle and pose.frame == _count() - 1:
			direction = (direction + 1) % 8
			_select()
			return
		pose.frame = (pose.frame + 1) % _count()
		_refresh()
		if _count() > 1:
			duration = library.get_frame_duration(pose.animation, pose.frame) / rate
