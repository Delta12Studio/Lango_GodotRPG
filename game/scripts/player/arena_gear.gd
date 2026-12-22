extends Node2D
## Draw in world space with half-unit pixels. No weapon node owns a hitbox.
const STEEL := preload("res://scripts/vfx/sword_steel.gd")
const INK := Color("180f27")
const GOLD := Color("ffcd59")
const BRASS := Color("aa5427")
const SILVER := Color("d7f6ff")
const BLUE := Color("4385ac")
const TIPS := [Vector2(31,-29), Vector2(21,-14), Vector2(-1,-13), Vector2(-21,-14),
		Vector2(-32,-29), Vector2(-31,-41), Vector2(-1,-51), Vector2(31,-41)]
static var sockets: Dictionary
var body: AnimatedSprite2D


static func mount(sprite: AnimatedSprite2D) -> void:
	if sockets.is_empty():
		sockets = JSON.parse_string(FileAccess.get_file_as_string("res://assets/rebirth/hero/sockets.json"))
	var gear := new()
	gear.body = sprite
	gear.name = "Equipment"
	sprite.add_child(gear)
	gear.position.y = 44
	gear.scale = Vector2.ONE * 2
	sprite.animation_changed.connect(gear._sync)
	sprite.frame_changed.connect(gear._sync)
	gear._sync()


func _sync() -> void:
	if body.animation != &"" and body.sprite_frames.has_animation(body.animation):
		var tex := body.sprite_frames.get_frame_texture(body.animation, body.frame)
		show_behind_parent = behind(tex)
	queue_redraw()


static func behind(tex: Texture2D) -> bool:
	return tex != null and tex.get_meta(&"row", 0) in [5, 6, 7] and tex.get_meta(&"gear", "") in [
		"shield", "shield_walk", "shield_hit", "parry", "shield_lower", "bow", "magic_bow", "imbue_bow"]


func _draw() -> void:
	if body.sprite_frames.has_animation(body.animation):
		paint(self, body.sprite_frames.get_frame_texture(body.animation, body.frame), STEEL.blade(body))


static func paint(canvas: CanvasItem, tex: Texture2D, edge: Vector4) -> void:
	if not tex:
		return
	var action: String = tex.get_meta(&"gear", "")
	if not sockets.has(action):
		return
	var row: int = tex.get_meta(&"row")
	var frame: int = tex.get_meta(&"column")
	var xy: Array = sockets[action][row][frame]
	var hand := (Vector2(xy[0], xy[1]) - Vector2(64, 108)) / 2
	var aim := Vector2.RIGHT.rotated(row * PI / 4)
	if action.contains("bow"):
		_bow(canvas, hand, aim, TIPS[row], roundi(frame * 0.6) if action == "bow" else frame)
	elif action.begins_with("shield") or action == "parry":
		_shield(canvas, hand, aim, action == "parry")
	else:
		var tip := Vector2(edge.z, edge.w)
		if edge == Vector4.ZERO:
			tip = hand + Vector2(12 if hand.x > 0 else -12, -16)
		_sword(canvas, hand, tip)


static func _sword(c: CanvasItem, hand: Vector2, tip: Vector2) -> void:
	var axis := hand.direction_to(tip)
	var across := axis.orthogonal()
	var guard := hand + axis * minf(2.5, hand.distance_to(tip) * 0.3)
	var taper := tip.lerp(guard, 0.22)
	var outline := PackedVector2Array([guard - across * 1.8, taper - across * 1.4, tip + axis,
			taper + across * 1.4, guard + across * 1.8])
	c.draw_colored_polygon(outline, INK)
	c.draw_colored_polygon(PackedVector2Array([guard - across * 1.1, taper - across, tip, guard]), SILVER)
	c.draw_colored_polygon(PackedVector2Array([guard, tip, taper + across, guard + across * 1.1]), BLUE)
	c.draw_line(hand - axis * 2, guard, INK, 2)
	c.draw_line(guard - across * 3.5, guard + across * 3.5, INK, 2)
	c.draw_line(guard - across * 3, guard + across * 3, GOLD, 1)
	c.draw_circle(guard, 1, Color("f56330"))
	c.draw_circle(hand - axis * 2, 0.8, GOLD)


static func _bow(c: CanvasItem, hand: Vector2, aim: Vector2, tip: Vector2, frame: int) -> void:
	var arc := PackedVector2Array()
	var across := aim.orthogonal()
	var bow := hand + aim * 1.5
	for i in range(-6, 7):
		var t := i / 6.0
		arc.append(bow + across * (t * 13) - aim * (t * t * 7))
	var nock: Vector2 = hand - aim * [6.0, 10.0, 15.0, 6.0][frame]
	c.draw_polyline(PackedVector2Array([arc[0], nock, arc[-1]]), SILVER, 0.5)
	c.draw_polyline(arc, INK, 2.5)
	c.draw_polyline(arc, BRASS, 1.5)
	for i in [0, 5, 7, 12]:
		c.draw_circle(arc[i], 1, GOLD)
	if frame in [1, 2]:
		c.draw_line(nock, tip, INK, 1.5)
		c.draw_line(nock, tip, GOLD, 0.5)
		c.draw_colored_polygon(PackedVector2Array([tip, tip - aim * 4 + across * 1.6, tip - aim * 4 - across * 1.6]), SILVER)


static func _shield(c: CanvasItem, center: Vector2, aim: Vector2, flash: bool) -> void:
	var width := 8.0 - 4.0 * absf(aim.x)
	var points := PackedVector2Array()
	for p in [Vector2(0,-10), Vector2(width,-7), Vector2(width,2), Vector2(width*0.7,6),
			Vector2(0,11), Vector2(-width*0.7,6), Vector2(-width,2), Vector2(-width,-7)]:
		points.append(center + p)
	c.draw_colored_polygon(points, Color("39406a"))
	points.append(points[0])
	c.draw_polyline(points, INK, 2.5)
	c.draw_polyline(points, SILVER if flash else GOLD, 1.5)
	for i in 8:
		var ray := Vector2.RIGHT.rotated(i * PI / 4) * Vector2(width * 0.65, 6)
		c.draw_line(center, center + ray, GOLD, 1)
	c.draw_circle(center, 3, BRASS)
	c.draw_circle(center, 2, SILVER if flash else GOLD)
