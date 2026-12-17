class_name Villager
extends DialogueNPC
## A villager you can talk to. Builds its sprite from the PixelLab layout in
## assets/characters/npcs/<character>/:
##   rotations/<dir>.png               (48x48, feet at the bottom, dirs south/east/north/west)
##   animations/idle/south/frame_NNN.png (optional idle loop, same 48x48 canvas)
## Faces Kiana while talking, then turns back to `facing`.

const DIRS := ["south", "east", "north", "west"]

@export var character: String = ""
@export_enum("south", "east", "north", "west") var facing: String = "south"
## Shown above the head when a dialogue condition holds, e.g. "!quest_active:x and !quest_done:x".
@export var marker_if: String = ""

## Daily routine: where the villager stands after dusk. Leave at (0, 0) to stay put.
@export var night_position := Vector2.ZERO
@export_enum("south", "east", "north", "west") var night_facing: String = "south"
## Indoors at night (hidden outside, talk to them at home instead).
@export var night_away := false

var _day_position := Vector2.ZERO
var _sprite: AnimatedSprite2D
var _marker: Label
var _talking := false


func _ready() -> void:
	_sprite = get_node_or_null(^"Sprite") as AnimatedSprite2D
	if _sprite == null:
		_sprite = AnimatedSprite2D.new()
		_sprite.name = "Sprite"
		add_child(_sprite)
	_sprite.sprite_frames = _build_frames()
	_sprite.offset = Vector2(0, -24)
	_face(facing)
	_marker = Label.new()
	_marker.text = "!"
	_marker.add_theme_font_override("font", preload("res://assets/fonts/Jersey15.ttf"))
	_marker.add_theme_font_size_override("font_size", 16)
	_marker.add_theme_color_override("font_color", Color(1, 0.84, 0.36))
	_marker.add_theme_color_override("font_outline_color", Color(0.1, 0.07, 0.15))
	_marker.add_theme_constant_override("outline_size", 4)
	_marker.position = Vector2(-3, -66)
	add_child(_marker)
	_update_marker()
	_day_position = position
	_apply_routine(GameState.is_night())
	GameState.night_changed.connect(_apply_routine)
	DialogueManager.dialogue_ended.connect(_on_dialogue_ended)
	GameState.quest_updated.connect(func(_a, _b, _c): _update_marker())
	GameState.flag_changed.connect(func(_a, _b): _update_marker())
	GameState.items_changed.connect(_update_marker)


func _build_frames() -> SpriteFrames:
	var base := "res://assets/characters/npcs/%s/" % character
	var sf := SpriteFrames.new()
	sf.remove_animation(&"default")
	for d: String in DIRS:
		var anim := StringName("idle_" + d)
		sf.add_animation(anim)
		sf.set_animation_speed(anim, 5.0)
		sf.set_animation_loop(anim, true)
		var i := 0
		while ResourceLoader.exists(base + "animations/idle/%s/frame_%03d.png" % [d, i]):
			sf.add_frame(anim, load(base + "animations/idle/%s/frame_%03d.png" % [d, i]))
			i += 1
		if i == 0 and ResourceLoader.exists(base + "rotations/%s.png" % d):
			sf.add_frame(anim, load(base + "rotations/%s.png" % d))
	return sf


func _face(dir: String) -> void:
	var anim := StringName("idle_" + dir)
	if _sprite.sprite_frames.has_animation(anim) and _sprite.sprite_frames.get_frame_count(anim) > 0:
		_sprite.play(anim)


func _face_toward(v: Vector2) -> void:
	if absf(v.x) > absf(v.y):
		_face("east" if v.x > 0 else "west")
	else:
		_face("south" if v.y > 0 else "north")


func interact(by: Node) -> void:
	if DialogueManager.is_active() or DialogueManager.just_ended():
		return
	if by is Node2D:
		_face_toward((by as Node2D).global_position - global_position)
	_talking = true
	_marker.visible = false
	if dialogue_id != "":
		DialogueManager.start(dialogue_id, self)
	elif line != "":
		DialogueManager.say([line], speaker_name)


func _on_dialogue_ended(_id: String) -> void:
	if not _talking:
		return
	_talking = false
	await get_tree().create_timer(0.6).timeout
	if is_inside_tree() and not _talking:
		_face(facing)
		_update_marker()


func _update_marker() -> void:
	if _marker:
		_marker.visible = marker_if != "" and DialogueManager.check_condition(marker_if)



## Day and night spots. Changes happen off screen in practice: dusk and dawn
## roll over while Kiana is elsewhere, or on the next visit.
func _apply_routine(night: bool) -> void:
	if _talking:
		return
	var away := night and night_away
	visible = not away
	process_mode = Node.PROCESS_MODE_DISABLED if away else Node.PROCESS_MODE_INHERIT
	for c in get_children():
		if c is CollisionShape2D or c is CollisionPolygon2D:
			c.set_deferred(&"disabled", away)
	if night and night_position != Vector2.ZERO:
		position = night_position
		_face(night_facing)
	elif not night:
		position = _day_position
		_face(facing)
