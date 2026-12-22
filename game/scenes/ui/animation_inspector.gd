class_name AnimationInspector
extends HBoxContainer
## Arena tool: any animation of Kiana or an enemy, in one or all eight directions, on its own
## clock while the game is paused. It reads the same SpriteFrames the fight uses and never
## touches the live characters. Fully authored directions show their name, borrowed ones a "~".

const DIR_NAMES := ["East", "South-east", "South", "South-west", "West", "North-west", "North", "North-east"]
const ALL := 8                  ## `aim` value for the eight-direction view
const SPEEDS := [0.1, 0.25, 0.5, 1.0, 0.75]
const STAGE := Vector2(214, 196)
const STEEL := preload("res://scripts/vfx/sword_steel.gd")
const HOLD := 0.35              ## seconds on the last frame before a clip or transition repeats

var subject := 0                ## 0 = Kiana, then CombatTrials.PRACTICE
var action := 0
var next_action := -1           ## the clip a transition goes to, -1 = none
var aim := 0
var speed := 3
var zoom := 2
var playing := true
var guide := true
var layer := 0
const LAYERS := ["All", "Onion", "Reference", "Body", "Weapon", "No trail"]
var frame := 0                  ## frame of the clip on show
var second := false             ## showing the clip after the transition
var actions: PackedStringArray = []
var rows: Array[OptionRow] = []
var _clips := {}                ## action -> {direction index: animation name}
var _frames: SpriteFrames
var _offset := Vector2(0, -22)  ## the sprite's place above the feet
var _t := 0.0
var _stage: Control
var _box: VBoxContainer
var _info: Label
var _probe := AnimatedSprite2D.new()   ## never drawn: sword_steel.gd reads its clip and frame


func setup() -> void:
	add_theme_constant_override("separation", 8)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 0)
	_box.custom_minimum_size.x = 204
	add_child(_box)
	var right := VBoxContainer.new()
	add_child(right)
	_stage = Control.new()
	_stage.custom_minimum_size = STAGE
	_stage.clip_contents = true
	_stage.draw.connect(_draw_stage)
	right.add_child(_stage)
	_info = UIStyle.label("", UIStyle.MUTED)
	_info.custom_minimum_size.x = STAGE.x
	_info.clip_text = true
	right.add_child(_info)
	add_child(_probe)
	_probe.hide()
	set_process(false)


func open() -> void:
	if rows.is_empty():
		_build()
	_load_subject()
	set_process(true)
	rows[0].grab_focus()


func close() -> void:
	set_process(false)


func _build() -> void:
	_add(OptionRow.option("Who", func(): return "Mage" if subject == 0 else CombatTrials.PRACTICE[subject - 1][0].trim_suffix(" (boss)"),
			func(by):
				subject = wrapi(subject + by, 0, CombatTrials.PRACTICE.size() + 1)
				_load_subject()))
	_add(OptionRow.option("Clip", func(): return actions[action] if not actions.is_empty() else "-",
			func(by): _pick(wrapi(action + by, 0, actions.size()))))
	_add(OptionRow.option("Then", func(): return actions[next_action] if next_action >= 0 else "Repeat",
			func(by):
				next_action = wrapi(next_action + 1 + by, 0, actions.size() + 1) - 1
				restart()))
	_add(OptionRow.option("Facing", func(): return "All eight" if aim == ALL else DIR_NAMES[aim],
			func(by): aim = wrapi(aim + by, 0, ALL + 1)))
	_add(OptionRow.option("Frame", func(): return "%d of %d" % [frame + 1, _count()], func(by): step(by)))
	_add(OptionRow.toggle("Playing", func(): return playing, func(v): playing = v))
	_add(OptionRow.option("Speed", func(): return "%d%%" % roundi(SPEEDS[speed] * 100.0),
			func(by): speed = wrapi(speed + by, 0, SPEEDS.size())))
	_add(OptionRow.option("Zoom", func(): return "%dx" % zoom, func(by): zoom = wrapi(zoom + by - 1, 0, 4) + 1))
	_add(OptionRow.toggle("Weapon and feet guide", func(): return guide, func(v): guide = v))
	_add(OptionRow.option("Layer", func(): return LAYERS[layer], func(by):
		layer = wrapi(layer+by,0,LAYERS.size())
		_stage.queue_redraw()))
	# Up on the first row wraps to the last, and back.
	for i in rows.size():
		rows[i].focus_neighbor_top = rows[wrapi(i - 1, 0, rows.size())].get_path()
		rows[i].focus_neighbor_bottom = rows[wrapi(i + 1, 0, rows.size())].get_path()


func _add(r: OptionRow) -> void:
	_box.add_child(r)
	rows.append(r)


# ------------------------------------------------------------------ clips

func _load_subject() -> void:
	_stage.material = Enemy.arena_material() if subject != 0 and GameMode.is_arena() else null
	var keep := actions[action] if action < actions.size() else "idle"
	_frames = null
	if subject == 0:
		var hero := get_tree().get_first_node_in_group(&"player") as Kiana
		if hero:
			_frames = hero.sprite.sprite_frames
			_offset = Vector2(0, -22)
	else:
		var foe: Node = load(CombatTrials.PRACTICE[subject - 1][1]).instantiate()
		var art := foe.get_node(^"Sprite") as AnimatedSprite2D
		if GameMode.is_arena():
			preload("res://scripts/enemies/arena_beasts.gd").install(art)
		_frames = art.sprite_frames
		if _frames and _frames.has_meta(&"arena_beast"):
			_stage.material = null
		_offset = art.position + art.offset
		foe.free()
	_clips = sort_clips(_frames)
	actions = PackedStringArray(_clips.keys())
	actions.sort()
	next_action = -1
	_pick(maxi(0, actions.find(keep)))


## Groups animation names by action: "walk_south_east", "magic_slash_1_NE" and plain "hop".
static func sort_clips(frames: SpriteFrames) -> Dictionary:
	var out := {}
	if frames == null:
		return out
	for clip in frames.get_animation_names():
		var text := String(clip)
		var direction := -1
		var what := text
		if text.begins_with("magic_"):
			direction = Kiana.MAGIC_DIRS.find(text.get_slice("_", text.get_slice_count("_") - 1))
			what = text.trim_prefix("magic_").rsplit("_", true, 1)[0]
		else:
			for i in Kiana.DIRS.size():
				var tail := "_" + String(Kiana.DIRS[i])
				# "_east" also ends "_south_east": the longest match wins.
				if text.ends_with(tail) and (direction < 0 or tail.length() > String(Kiana.DIRS[direction]).length() + 1):
					direction = i
					what = text.trim_suffix(tail)
		if text.begins_with("magic_"):
			what = "sword " + what if what.begins_with("slash") or what == "spin" else what + " (new)"
		if not out.has(what):
			out[what] = {}
		out[what][direction] = clip
	return out


## The clip for a direction, or the nearest one there is (as Kiana._pick does).
func clip_for(what: String, direction: int) -> StringName:
	var clips: Dictionary = _clips.get(what, {})
	for off in [0, 1, -1, 2, -2, 3, -3, 4]:
		var i := wrapi(direction + off, 0, 8)
		if clips.has(i):
			return clips[i]
	return clips.get(-1, &"")


func is_authored(what: String, direction: int) -> bool:
	return _clips.get(what, {}).has(direction)


func _pick(index: int) -> void:
	action = index
	restart()


func current() -> String:
	if actions.is_empty():
		return ""
	return actions[next_action if second else action]


func _count() -> int:
	var clip := clip_for(current(), aim % ALL)
	return _frames.get_frame_count(clip) if _frames and clip != &"" else 1


func restart() -> void:
	frame = 0
	second = false
	_t = 0.0
	_refresh()


## One frame on or back. Walks across a transition, and pauses.
func step(by: int) -> void:
	playing = false
	_t = 0.0
	frame += by
	if frame >= _count():
		second = next_action >= 0 and not second
		frame = 0
	elif frame < 0:
		second = next_action >= 0 and not second
		frame = _count() - 1
	_refresh()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		close()
		return
	if not playing or _frames == null or actions.is_empty():
		return
	# The menu runs while the game is paused, maybe in slow motion: use its own clock.
	_t += delta / maxf(Engine.time_scale, 0.001) * SPEEDS[speed]
	var length := _length()
	var last := frame >= _count() - 1
	var pause := HOLD if last and (second or next_action < 0) and not _loops() else 0.0
	if _t < length + pause:
		return
	_t = minf(_t - length - pause, length)   # keeps the rest, so the clip runs at its real speed
	if not last:
		frame += 1
	else:
		frame = 0
		second = next_action >= 0 and not second
	_refresh()


func _loops() -> bool:
	var clip := clip_for(current(), aim % ALL)
	return clip != &"" and next_action < 0 and _frames.get_animation_loop(clip)


func _length() -> float:
	var clip := clip_for(current(), aim % ALL)
	if clip == &"":
		return 0.1
	return _frames.get_frame_duration(clip, frame) / maxf(_frames.get_animation_speed(clip), 0.01)


func _refresh() -> void:
	for r in rows:
		r.refresh()
	_stage.queue_redraw()
	var clip := clip_for(current(), aim % ALL)
	_info.text = "%s   %d ms" % [clip, roundi(_length() * 1000.0)] if _frames else ""


# ------------------------------------------------------------------ stage

func _draw_stage() -> void:
	_stage.draw_rect(Rect2(Vector2.ZERO, _stage.size), UIStyle.INK)
	if _frames == null or actions.is_empty():
		return
	if aim == ALL:
		for i in 8:
			var cell := Vector2(27 + 53 * (i % 4), 84 + 96 * (i / 4))
			_draw_clip(i, cell, 1)
			var mark: String = Kiana.MAGIC_DIRS[i] + ("" if is_authored(current(), i) else "~")
			UIStyle.draw_text(_stage, cell + Vector2(-6, 12), mark, UIStyle.CREAM if mark.length() < 3 and not mark.ends_with("~") else UIStyle.MUTED)
	else:
		_draw_clip(aim, Vector2(STAGE.x / 2.0, STAGE.y * 0.5 + 24.0 * zoom).floor(), zoom)
		if not is_authored(current(), aim):
			UIStyle.draw_text(_stage, Vector2(5, 13), "No art for this direction: nearest shown", UIStyle.GOLD)


func _draw_clip(direction: int, feet: Vector2, scale_by: int) -> void:
	var clip := clip_for(current(), direction)
	if clip == &"":
		return
	var i := mini(frame, _frames.get_frame_count(clip) - 1)
	var art := _frames.get_frame_texture(clip, i)
	if art == null:
		return
	_stage.draw_set_transform(feet, 0.0, Vector2.ONE * scale_by)
	var size := art.get_size() * (0.5 if subject == 0 or _frames.has_meta(&"arena_beast") else 1.0)
	const GEAR := preload("res://scripts/player/arena_gear.gd")
	var pos := Rect2((_offset - size/2.0).floor(),size)
	if layer == 1 and i > 0:
		_stage.draw_texture_rect(_frames.get_frame_texture(clip,i-1),pos,false,Color(0.5,1,1,0.36))
	if layer == 2 and subject == 0:
		var base := clip_for("idle",direction)
		if base != &"":
			_stage.draw_texture_rect(_frames.get_frame_texture(base,0),pos,false,Color(1,0.72,0.5,0.6))
	if subject == 0 and layer != 3 and GEAR.behind(art):
		GEAR.paint(_stage, art, weapon(clip, i),i,layer != 5)
	if layer != 4 or subject != 0:
		_stage.draw_texture_rect(art,pos,false)
	if subject == 0 and layer != 3 and not GEAR.behind(art):
		GEAR.paint(_stage, art, weapon(clip, i),i,layer != 5)
	if guide:
		_stage.draw_line(Vector2(-10, 0), Vector2(10, 0), Color(UIStyle.TEAL, 0.7))
		_stage.draw_line(Vector2(0, -3), Vector2(0, 3), Color(UIStyle.TEAL, 0.7))
		var track: String = art.get_meta(&"gear","")
		if track.begins_with("arsenal_"):
			var row: int = art.get_meta(&"row")
			var column: int = art.get_meta(&"column")
			for key in [track,track+"_off"]:
				if GEAR.sockets.has(key):
					var at := GEAR.grip(key,row,column)
					_stage.draw_circle(at,1.5,Color.CYAN if key==track else Color.GOLD)
			if column == 5 and ("strike" in track or "release" in track):
				_stage.draw_arc(Vector2.ZERO,6,0,TAU,16,Color.RED,1)
		var edge := weapon(clip, i)
		if edge != Vector4.ZERO:
			_stage.draw_line(Vector2(edge.x, edge.y), Vector2(edge.z, edge.w), Color.WHITE)
			_stage.draw_circle(Vector2(edge.x, edge.y), 1.5, Color.CYAN)
			_stage.draw_circle(Vector2(edge.z, edge.w), 1.5, UIStyle.GOLD)
	_stage.draw_set_transform(Vector2.ZERO)


## Grip and tip of the blade on this frame (zero when the clip has no weapon track).
func weapon(clip: StringName, at: int) -> Vector4:
	if subject != 0 or _frames == null or not _frames.has_animation(clip):
		return Vector4.ZERO
	_probe.sprite_frames = _frames
	_probe.animation = clip
	_probe.frame = at
	return STEEL.blade(_probe)
