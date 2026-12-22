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
static var offsets: Dictionary
var body: AnimatedSprite2D


static func mount(sprite: AnimatedSprite2D) -> void:
	if sockets.is_empty():
		offsets = JSON.parse_string(FileAccess.get_file_as_string("res://assets/rebirth/weapon_grips.json"))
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


func _process(delta: float) -> void:
	_clock += delta
	if body.animation.begins_with("arsenal_") and int(_clock * 12) != int((_clock - delta) * 12):
		queue_redraw()


var _clock := 0.0


func _sync() -> void:
	if body.animation != &"" and body.sprite_frames.has_animation(body.animation):
		var tex := body.sprite_frames.get_frame_texture(body.animation, body.frame)
		show_behind_parent = behind(tex)
	queue_redraw()


static func behind(tex: Texture2D) -> bool:
	if tex and String(tex.get_meta(&"gear", "")).begins_with("arsenal_"):
		return tex.get_meta(&"row", 0) in [5, 6, 7]
	return tex != null and tex.get_meta(&"row", 0) in [5, 6, 7] and tex.get_meta(&"gear", "") in [
		"shield", "shield_walk", "shield_hit", "parry", "shield_lower", "bow", "magic_bow", "imbue_bow"]


func _draw() -> void:
	if body.sprite_frames.has_animation(body.animation):
		paint(self, body.sprite_frames.get_frame_texture(body.animation, body.frame), STEEL.blade(body), int(_clock * 12))


static func paint(canvas: CanvasItem, tex: Texture2D, edge: Vector4, tick := -1, trails := true) -> void:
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
	if action.begins_with("arsenal_"):
		_conjured(canvas, action, row, frame, hand, aim, frame if tick < 0 else tick, trails)
	elif action.contains("bow"):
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


const PAGES := {
	"fire": preload("res://assets/rebirth/conjured_fire.png"),
	"ice": preload("res://assets/rebirth/conjured_ice.png"),
	"lightning": preload("res://assets/rebirth/conjured_lightning.png"),
	"earth": preload("res://assets/rebirth/conjured_earth.png"),
	"water": preload("res://assets/rebirth/conjured_water.png"),
}
const GLOW := {"fire":Color("ff7321"), "ice":Color("73eeff"), "lightning":Color("bf86ff"),
	"earth":Color("ffc859"), "water":Color("45cfff")}
const LENGTHS := {"fire":35, "ice":44, "lightning":19, "earth":28, "water":3}
const SWEEP := [-1.0,-1.2,-1.35,-1.12,-0.6,0.0,0.65,1.12,1.38,1.23,0.85,0.42]


static func grip(action: String, row: int, frame: int) -> Vector2:
	var xy: Array = sockets[action][row][frame]
	return (Vector2(xy[0], xy[1]) - Vector2(64, 108)) / 2


static func _conjured(c: CanvasItem, action: String, row: int, frame: int, hand: Vector2,
		aim: Vector2, tick: int, trails: bool) -> void:
	var kind := action.get_slice("_", 1)
	var pose := action.get_slice("_", 2)
	var off := grip(action + "_off", row, frame) if sockets.has(action + "_off") else hand
	var color: Color = GLOW[kind]
	var striking := pose.begins_with("strike") or pose == "release"
	var ready := pose == "charge" or pose == "summon"
	var sign_x := -1.0 if row in [2,3,4,5] else 1.0
	var tint := Color.WHITE
	if pose == "summon":
		tint.a = minf(1.0, (frame + 1) / 5.0)
		if trails:
			_materialize(c,kind,hand,off,aim,sign_x,frame)
	if kind == "water":
		# The string is in the plane of the bow, whose limbs stay upright even facing south.
		var a := (aim * Vector2(1,0.55)).angle()
		var index := wrapi(roundi(a * 16 / PI), 0, 32)
		var axis := Vector2.from_angle(index * PI / 16)
		var cross := Vector2(-axis.y, axis.x)
		var anchor := hand - axis * 3.5 * Vector2(1, 1 - absf(axis.y)*0.19)
		var nock := off if ready or (striking and frame < 5) else hand - axis * 4
		c.draw_polyline(PackedVector2Array([anchor - cross*19.5,nock,anchor + cross*19.5]),Color("b2ffff",tint.a),0.5)
		if pose == "charge" or (striking and frame < 5):
			var tip := hand + axis*10
			c.draw_line(nock,tip,Color("1555aa"),2)
			c.draw_line(nock,tip,Color("acffff"),1)
			c.draw_colored_polygon(PackedVector2Array([tip+axis*4,tip+cross*2,tip-cross*2]),Color("eaffff"))
		_facet(c,kind,hand,a,tick,tint)
	else:
		var twin := kind == "lightning"
		for side in (2 if twin else 1):
			var at := hand if side == 0 else off
			var active := striking and (not twin or (pose != "strike1" or side == 0) and (pose != "strike2" or side == 1))
			var direction := sign_x * (-1 if side or (pose == "strike2" and not twin) else 1)
			var angle := Vector2(sign_x, -0.75 if ready else 0.45).angle()
			if twin:
				angle = aim.angle() + (-0.65 if side else 0.65)
			elif kind == "ice":
				angle = Vector2(sign_x, -1.55).angle()
			if active:
				var thrust := kind == "ice" and pose != "strike3"
				var slam := kind in ["fire","earth"] and pose in ["strike3","release"]
				angle = aim.angle() + direction * SWEEP[mini(frame,11)]
				if thrust:
					angle = aim.angle()
				if slam:
					angle = lerp_angle(-PI/2 + direction*0.72,aim.angle(),smoothstep(2,5,frame))
				if trails and frame in [4,5,6,7,8]:
					var radius: float = LENGTHS[kind]
					if thrust or slam:
						var tip := at + Vector2.from_angle(angle)*radius
						for j in [-1,1]:
							c.draw_line(at + aim.orthogonal()*4*j,tip,Color(color,0.75),1.5)
					else:
						for band in 3:
							var r := radius - band * 3
							for j in 8:
								var start := angle - direction * j*0.13
								var end := start - direction*0.14
								var shade := color.lerp(Color.WHITE,0.5 if band == 0 else 0.0)
								c.draw_line(at+Vector2.from_angle(start)*r,at+Vector2.from_angle(end)*r,
									Color(shade,(8-j)*0.10),3.5-band)
			_facet(c,kind,at,angle,tick,tint)
	if trails and (ready or striking):
		for j in 7:
			var t := (tick*3+j*5)%17
			var p := hand + Vector2.from_angle(j*2.4) * t
			c.draw_rect(Rect2(p.snapped(Vector2.ONE*0.5),Vector2.ONE*(1.5 if t<9 else 1)),Color(color,1.0-t/18.0))


static func _facet(c: CanvasItem, kind: String, at: Vector2, angle: float, tick: int, tint: Color) -> void:
	var index := wrapi(roundi(angle * 16/PI),0,32)
	var cell := Vector2(index % 8,index / 8 + (tick % 4)*4)
	var tex: Texture2D = PAGES[kind]
	var size := tex.get_size() / Vector2(8,16)
	var packed: Array = offsets[kind][index + (tick % 4)*32]
	var origin := at + Vector2(packed[0],packed[1]) * 0.5
	c.draw_texture_rect_region(tex, Rect2(origin,size*0.5), Rect2(cell*size,size),tint)



## Eight beats in hand space. Effect phase follows the summon pose, including when stepped.
static func _materialize(c: CanvasItem, kind: String, hand: Vector2, off: Vector2,
		aim: Vector2, side: float, frame: int) -> void:
	var p := frame/7.0
	var power := sin(PI*p)
	var axis := Vector2(side,-0.75).normalized()
	var color: Color = GLOW[kind]
	var light := color.lerp(Color.WHITE,0.65)
	c.draw_circle(hand,4+power*7,Color(color,0.18*power))
	match kind:
		"fire":
			for j in 2:
				var tail := off
				for i in 12:
					var f := i/11.0
					var at := off.lerp(hand+axis*p*35,f) + axis.orthogonal()*sin(f*TAU*1.6+p*TAU+j*PI)*power*6
					c.draw_line(tail,at,Color(color,power*0.8),3.0-f)
					c.draw_line(tail,at,Color(light,power),0.75)
					tail = at
		"ice":
			axis = Vector2(side,-1.55).normalized()
			for i in 7:
				var at := hand+axis*(i+1)*5.5
				var h := maxf(0,1.0-absf(i/7.0-p)*3.2)
				if h < 0.05:
					continue
				var tip := at + (axis * 7 + axis.orthogonal()*(8 if i%2 else -8))*h
				c.draw_colored_polygon(PackedVector2Array([at-axis*2,at+axis*2,tip]),light)
				c.draw_line(at,tip,color,0.75)
		"lightning":
			var prev := hand
			for i in range(1,10):
				var pt := hand.lerp(off,i/9.0)
				if i < 9:
					pt += Vector2.from_angle(13.7*frame+4.1*i)*power*5
				c.draw_line(prev,pt,Color(color,power),3)
				c.draw_line(prev,pt,Color(light,power),1)
				prev = pt
		"earth":
			for i in 9:
				var at := hand+axis*24+Vector2.from_angle(i*2.4+p)*(1-p)*24
				var r := Vector2.ONE*(1.0+power*3.0)
				c.draw_rect(Rect2((at-r/2).round(),r),Color("573137",power))
				c.draw_line(at-r/2,at+Vector2(r.x,-r.y)/2,Color(light,power),1)
		"water":
			for j in [-1,1]:
				var prev := hand
				for i in 9:
					var f := p*i/8.0
					var at: Vector2 = hand + aim.orthogonal()*j*f*21 + aim*sin(f*PI*2)*4
					c.draw_line(prev,at,Color(color,power),3)
					c.draw_line(prev,at,Color(light,power),1)
					prev = at
				c.draw_circle(prev,2.0,Color(light,power))
