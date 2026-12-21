class_name ElementCaster
extends RefCounted
## Elemental casts. Tier three can replace a base shape with a wave or targeted blast.
const ARC := preload("res://scripts/vfx/directional_arc.gd")
const PART := preload("res://scripts/vfx/directional_part.gd")
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const WAVE := preload("res://scripts/player/mayhem_wave.gd")
const FX := preload("res://scripts/vfx/mayhem_fx.gd")
const E := ElementSpells.E
const Kind := ElementSpells.Kind
const ROCK_SPEED := 210.0
const ROCK_RANGE := 160.0
const SHARD_SPEED := 260.0
const SHARD_RANGE := 150.0
const ARC_RANGE := 96.0
const ARC_CONE := 0.42      ## dot product: about 65 degrees either side
const JUMP_RANGE := 64.0
const SPRAY_LENGTH := [56.0, 86.0, 138.0]
const SPRAY_CONE := 0.8     ## dot product: about 37 degrees either side
const SPRAY_TICK := 0.2


static func foes(tree: SceneTree) -> Array[Enemy]:
	var out: Array[Enemy] = []
	for e in tree.get_nodes_in_group(&"enemies"):
		if e is Enemy and e.active and e.hp > 0 and not e.is_queued_for_deletion() and e.hurtbox.monitoring:
			out.append(e)
	return out


## Straw posts are nonblocking targets. Only report each once per moving cast.
static func posts(player: Node2D, key: String, at: Vector2, radius: float, seen: Dictionary, aim := Vector2.ZERO, cone := 0.0) -> void:
	for post in player.get_tree().get_nodes_in_group(&"spell_post"):
		var offset: Vector2 = post.global_position - at
		if seen.has(post.get_instance_id()) or offset.length() > radius + 8.0:
			continue
		if aim != Vector2.ZERO and offset.normalized().dot(aim) < cone:
			continue
		if FIELD.clear_path(player, at, post.global_position):
			seen[post.get_instance_id()] = true
			post.spell_contact(player.global_position, key)


static func cast_forward(key: String, player: Node2D, dir: Vector2, clip: Node2D = null) -> Node:
	if not ElementMagic.world_active(player.get_tree()):
		return null
	var at := player.global_position
	if key in ["III", "WWW", "IWW", "IEW"]:
		return WAVE.start(key, player, at, dir, "front", 158, ElementSpells.forward_damage(key))
	if key in ["FFE", "FWW", "EWW"]:
		var distance := 96.0
		for e in foes(player.get_tree()):
			var offset := e.global_position - at
			if offset.dot(dir) > 0 and absf(offset.cross(dir)) < 30:
				distance = minf(distance, offset.dot(dir))
		while distance > 0 and not FIELD.clear_path(player, at, at + dir * distance):
			distance -= 4
		var landing := at + dir * maxf(0, distance)
		if clip:
			clip.land(landing, 330)
		return WAVE.start(key, player, landing, dir, "blast", 60, ElementSpells.forward_damage(key))
	match ElementSpells.kind(key):
		Kind.ROCK: return _rock(key, player, dir, clip)
		Kind.ARC: return _arc(key, player, dir, clip)
		Kind.SHARDS: return _shards(key, player, dir, clip)
		_: return _spray(key, player, dir)


# ------------------------------------------------------------------ rock
static func zone(source: Node, at: Vector2, radius: float, dir := Vector2.ZERO, cone := -1.0) -> void:
	var arena := source.get_tree().get_first_node_in_group(&"element_arena")
	if arena and arena.has_method(&"record_zone"):
		arena.record_zone(at, radius, dir, cone)


static func _rock(key: String, player: Node2D, dir: Vector2, clip: Node2D) -> Node:
	var p := Projectile.new()
	p.key = key
	p.damage = ElementSpells.forward_damage(key)
	p.source = player
	p.direction = dir
	p.speed = ROCK_SPEED
	p.max_distance = ROCK_RANGE
	p.rock = key != "IIE"
	var launch := player.global_position
	if key == "EEE":
		# The drop and the rolling body share a ground point. Leave room for
		# the boulder, keeping the original far edge and close-range hit.
		var distance := 38.0
		while distance > 0 and not FIELD.clear_path(player, launch, launch + dir * distance):
			distance = maxf(distance - 4.0, 0.0)
		launch += dir * distance
		p.max_distance -= distance
	if clip:
		p.clip = clip
		clip.projectile = p
		if key == "EEE":
			clip.land(launch, 0)
	player.get_parent().add_child(p)
	p.global_position = launch + Vector2(0, -10)
	Audio.sfx(&"sword_swing_heavy", 0.8)
	return p


# ------------------------------------------------------------------ shards
static func _shards(key: String, player: Node2D, dir: Vector2, clip: Node2D) -> Node:
	var n: int = [1, 3, 5][ElementSpells.counts(key)[E.ICE] - 1]
	var first: Node = null
	for i in n:
		var p := Projectile.new()
		p.key = key
		p.damage = ElementSpells.forward_damage(key)
		p.source = player
		p.base_direction = dir
		p.side = (["_left", "", "_right"][i] if n == 3 else "")
		p.direction = dir.rotated((i - (n - 1) * 0.5) * 0.26)
		if clip and i == (n >> 1):
			p.clip = clip
			clip.projectile = p
		p.speed = SHARD_SPEED
		p.max_distance = SHARD_RANGE
		player.get_parent().add_child(p)
		p.global_position = player.global_position + Vector2(0, -10)
		if first == null:
			first = p
	Audio.sfx(&"sword_wave", 1.45)
	return first


# ------------------------------------------------------------------ arc
static func _arc(key: String, player: Node2D, dir: Vector2, clip: Node2D) -> Node:
	var hit := ElementHit.new(key)
	var damage := ElementSpells.forward_damage(key)
	var from: Vector2 = player.global_position
	var target: Enemy
	var best: float = ARC_RANGE * [1.0, 1.35, 1.75][key.length() - 1]
	var end := player.global_position + dir * best
	posts(player, key, player.global_position, best, {}, dir, ARC_CONE)
	for e in foes(player.get_tree()):
		var to: Vector2 = e.global_position - player.global_position
		var d := to.length()
		if d < best and FIELD.clear_path(player, player.global_position, e.global_position) and (d < 12.0 or to.normalized().dot(dir) >= ARC_CONE):
			target = e
			best = d
	Audio.sfx(&"explosion_small", 1.6)
	if target == null:
		while not FIELD.clear_path(player, player.global_position, end) and end.distance_to(player.global_position) > 8:
			end -= dir * 8
		for f in player.get_tree().get_nodes_in_group(&"mayhem_field"):
			var nearest := Geometry2D.get_closest_point_to_segment(f.global_position, player.global_position, end)
			if nearest.distance_to(f.global_position) <= f.radius:
				FIELD.react(player, nearest, 1, key)
		if not (key.length() == 3 and key.contains("LL")):
			ARC.link(player.get_parent(), key, dir, from, end, true, 1, true)
		FIELD.react(player, end, 18, key)
		if key.length() == 3:
			if clip and key.contains("LL"):
				# A missed storm needs room for its vertical column inside the arena.
				end = player.global_position.move_toward(end, 68.0)
				clip.land(end, 302)
			WAVE.start(key, player, end, dir, "area", 58, damage)
		return null
	zone(player, target.global_position, 10)
	var chain: Array[Enemy] = [target]
	var jumps := ElementSpells.chains(key)
	while chain.size() <= jumps:
		var last: Enemy = chain[-1]
		var next: Enemy
		var nd := JUMP_RANGE
		for e in foes(player.get_tree()):
			if e in chain:
				continue
			var d := e.global_position.distance_to(last.global_position)
			if d < nd and FIELD.clear_path(player, last.global_position, e.global_position):
				next = e
				nd = d
		if next == null:
			break
		chain.append(next)
	if key.contains("LL") and key.length() == 3:
		if clip:
			clip.land(target.global_position, 302)
		return WAVE.start(key, player, target.global_position, dir, "area", 90, damage)
	var prev := from
	for e in chain:
		var spot := e.global_position + Vector2(0, -10)
		ARC.link(player.get_parent(), key, dir, prev, e.global_position, e == target, chain.find(e) + 1)
		FIELD.react(player, e.global_position, 14, key)
		FX.impact(player.get_parent(), key, spot, dir, e == target)
		hit.strike(e, damage, player)
		if key in ["FFL", "IIL"]:
			WAVE.start(key[0].repeat(2), player, e.global_position, dir, "blast", 34, 3)
		prev = e.global_position
	return null


## A chain-lightning bolt stretched from `a` to `b`.
static func draw_arc(a: Vector2, b: Vector2, parent: Node) -> void:
	var bolt := VfxPlus.spawn(&"chain-lightning", a, 1.0, 0.6, (b - a).angle(), parent)
	if bolt == null:
		return
	# the sheet's bolt runs about 190 px from its pivot
	var length := maxf(a.distance_to(b), 16.0)
	bolt.scale = Vector2(length / 190.0, 0.5)
	bolt.speed_scale = 1.6


# ------------------------------------------------------------------ spray
static func _spray(key: String, player: Node2D, dir: Vector2) -> Node:
	var s := Spray.new()
	s.key = key
	s.source = player
	s.direction = dir
	player.add_child(s)
	return s


# ------------------------------------------------------------------ area
static func cast_area(key: String, player: Node2D, pulses: Array = []) -> void:
	if ElementMagic.world_active(player.get_tree()):
		WAVE.start(key, player, player.global_position, Vector2.ZERO, "area",
				ElementSpells.AREA_RADIUS[key.length() - 1], ElementSpells.area_damage(key), pulses)


# ================================================================== nodes

## A thrown rock or an ice shard.
class Projectile extends Node2D:
	const ROCK_REGION := Rect2(35, 67, 25, 20)   # the boulder sheet's first frame: the rock alone
	var key: String
	var damage := 1
	var source: Node2D
	var direction := Vector2.RIGHT
	var speed := 200.0
	var max_distance := 150.0
	var rock := false
	var _travel := 0.0
	var _hit: ElementHit
	var _sprite: Node2D
	var _spin := 0.0
	var _seen := {}
	var _bounce := false
	var _fall := 0.54
	var side := ""
	var base_direction := Vector2.ZERO
	var painting: Node2D
	var rolling_phase := ""
	var _travel_delay := 0.0
	var _handover := 0.0
	var fragment := false
	var clip: Node2D

	func _ready() -> void:
		add_to_group(&"mayhem_effect")
		_hit = ElementHit.new(key)
		_hit.secondary = fragment
		if not fragment and key != "EEE":
			# The launch artwork already covers the first stretch of flight.
			_handover = 49.4 if key == "II" else 39.9
			var release: float = {"I":0.20, "E":0.24}.get(key, 0.45 if key.length() == 3 else 0.30)
			_travel_delay = maxf(0, release - _handover / speed)
		z_index = 3
		if not fragment:
			return
		_fragment_sprite()

	func _paint(feet: Vector2, phase: String, moving := false) -> void:
		var aim := direction if base_direction == Vector2.ZERO else base_direction
		var path := PART.resolve(key, "forward", aim, phase)
		if path.is_empty():
			return
		var part = PART.play(self if moving else get_parent(), feet, key, "forward", path)
		if moving:
			painting = part
		elif part:
			part.clip_from(feet)

	func _fly(feet: Vector2) -> void:
		var roll := key in ["EE", "EEE", "IEE", "EEW"]
		if is_instance_valid(painting):
			return
		var phase := "roll" if roll else "fly"
		if rolling_phase == "":
			_paint(feet, phase + "_start" + side, true)
			rolling_phase = phase
		if not is_instance_valid(painting):
			_paint(feet, phase + side, true)

	func _fragment_sprite() -> void:
		if rock:
			var s := Sprite2D.new()
			s.texture = load("res://assets/vfx/pixelfx/boulder/sheet.png")
			s.region_enabled = true
			s.region_rect = ROCK_REGION
			s.scale = Vector2.ONE * [0.75, 1.18, 2.15][key.length() - 1]
			s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
			_sprite = s
			add_child(s)
			var tint := ElementSpells.counts(key)
			if tint[E.FIRE] > 0:
				VfxPlus.attach(&"burning", self, Vector2(0, 8), 0.45, 0.45)
			elif tint[E.ICE] > 0:
				s.modulate = Color(0.75, 1.1, 1.4)
			elif tint[E.WATER] > 0:
				s.modulate = Color(0.75, 0.68, 0.6)
		else:
			_sprite = VfxPlus.attach(&"ice-lance", self, Vector2.ZERO, 0.45, 0.4)
			if _sprite:
				_sprite.rotation = direction.angle()
				_sprite.z_index = 0

	func _physics_process(delta: float) -> void:
		if not is_instance_valid(source) or source.state == source.State.DEAD or not ElementMagic.world_active(get_tree()):
			queue_free()
			return
		_travel_delay -= delta
		if _travel_delay > 0:
			return
		var feet := global_position + Vector2.DOWN * 10
		if key == "EEE" and _fall > 0:
			_fall -= delta
			if _fall <= 0:
				WAVE.start(key, source, feet, direction, "blast", 42, 4)
			return
		if not fragment and _travel + delta * speed >= _handover:
			_fly(feet)
		var step := direction * speed * delta
		_travel += step.length()
		var ray := PhysicsRayQueryParameters2D.create(feet, feet + step, 1 | 32)
		var wall := get_world_2d().direct_space_state.intersect_ray(ray)
		if not wall.is_empty():
			if key == "EEE" and not _bounce:
				direction = direction.bounce(wall.normal)
				_bounce = true
				if is_instance_valid(painting):
					painting.queue_free()
					painting = null
				_travel *= 0.4
				FX.impact(get_parent(), key, feet, direction)
				return
			_impact(feet)
			return
		global_position += step
		feet += step
		ElementCaster.zone(self, feet, 26.0 if key.length() == 3 else 14.0)
		if not fragment:
			ElementCaster.posts(source, key, feet, 6, _seen)
		if not fragment and get_tree().has_group(&"mayhem_field"):
			FIELD.react(self, feet, 3.0, key)
		if rock and _sprite:
			_spin += delta * 10.0
			_sprite.rotation = _spin
		var rolling := key in ["EE", "EEE", "EEW", "IEE"]
		for e in ElementCaster.foes(get_tree()):
			if fragment and _seen.has(e.get_instance_id()):
				continue
			if feet.distance_to(e.global_position) > (26.0 if key.length() == 3 else 14.0) or not FIELD.clear_path(self, feet, e.global_position):
				continue
			if not _seen.has(e.get_instance_id()):
				_seen[e.get_instance_id()] = true
				_hit.strike(e, damage, source)
				if key.contains("W"):
					ElementStatus.of(e).bogged = 2.0
				if key == "IEE":
					ElementStatus.of(e).chill(2)
				if not rolling:
					_impact(feet)
					return
				_paint(feet, "hit")
				FX.impact(get_parent(), key, feet, direction)
			if key == "EEW" and not ElementStatus.is_boss(e):
				e.knock_back(direction, 320)
		if rolling and int(_travel / 27) > int((_travel - step.length()) / 27):
			if key == "EEW" or key == "IEE":
				FIELD.place(source, feet, "mud" if key == "EEW" else "ice", 19)
			else:
				VfxPlus.spawn(&"dirt-explosion", feet, 0.25, 0, 0, get_parent())
		if _travel >= max_distance:
			_impact(feet)

	func _impact(at: Vector2) -> void:
		if not fragment:
			_paint(at, "impact_b" if side != "" else "impact")
		if is_instance_valid(clip):
			clip.strike(at)
		FX.impact(get_parent(), key, at, direction, not fragment)
		FIELD.react(self, at, 16, key)
		if fragment:
			queue_free()
			return
		if key in ["FE","IE","EW","EEE","IIE","FEE","IEE","EEW","FEW"]:
			WAVE.start(key, source, at, direction, "blast", 54 if key.length() == 3 else 28, 4 if key.length() == 3 else 2)
		if key in ["IIE","FEE","EEE"]:
			for i in 8:
				var p := Projectile.new()
				p.fragment = true
				p._seen = _seen.duplicate()
				p.key = {"IIE":"I","FEE":"FE","EEE":"E"}[key]
				p.direction = Vector2.RIGHT.rotated(TAU * i / 8)
				p.source = source
				p.rock = key != "IIE"
				p.damage = 2
				p.max_distance = 66
				if key == "FEE" and i % 2 == 0:
					var pool := at + p.direction * 32
					if FIELD.clear_path(self, at, pool):
						FIELD.place(source, pool, "lava", 16)
				get_parent().add_child(p)
				p.global_position = global_position
		queue_free()


## A cone held in front of Kiana for a moment: fire, water, steam or frost.
class Spray extends Node2D:
	var clip: Node2D
	var key: String
	var source: Node2D
	var direction := Vector2.RIGHT
	var time := 0.8
	var length := 56.0
	var _left := 0.0
	var _tick := 0.0
	var _owed := {}       # Enemy -> fractional damage not dealt yet
	var _per_tick := 1.0
	var _hit: ElementHit
	var _windup := 0.0
	var _pulse := 0
	var _posts := {}

	func _ready() -> void:
		add_to_group(&"mayhem_effect")
		var size := key.length()
		_windup = [0.06, 0.15, 0.33][size - 1]
		time = [0.60, 0.72, 1.20][size - 1]
		length = ElementCaster.SPRAY_LENGTH[size - 1]
		_left = time
		_per_tick = float(ElementSpells.forward_damage(key)) / ceilf(time / ElementCaster.SPRAY_TICK - 0.0001)
		_hit = ElementHit.new(key)
		position = Vector2(0, -10)
		rotation = direction.angle()

	func _physics_process(delta: float) -> void:
		_windup -= delta
		if _windup > 0.0:
			return
		_left -= delta
		if not ElementMagic.world_active(get_tree()):
			queue_free()
			return
		if key == "FFF":
			scale = Vector2.ONE * minf(1, 0.42 + (time - _left) * 1.4)
		_tick -= delta
		if _tick <= 0.0 and _pulse < ceili(time / ElementCaster.SPRAY_TICK - 0.0001):
			_tick += ElementCaster.SPRAY_TICK
			var origin := global_position
			var fwd := Vector2.RIGHT.rotated(rotation)
			_pulse += 1
			var reach := length * scale.x
			var feet := source.global_position
			while reach > 0 and not FIELD.clear_path(self, feet, feet + fwd * reach):
				reach -= 5.0
			var spot := feet + fwd * maxf(0, reach)
			ElementCaster.zone(self, feet, reach, fwd, ElementCaster.SPRAY_CONE - 0.08 * (key.length() - 1))
			ElementCaster.posts(source, key, feet, reach, _posts, fwd, ElementCaster.SPRAY_CONE - 0.08 * (key.length() - 1))
			FIELD.react(self, feet.lerp(spot, 0.5), reach * 0.48, key)
			if _pulse % 2 == 1 and key.length() > 1:
				if key in ["FFF", "FFW", "IIW", "WW"]:
					FIELD.place(source, spot, {"FFF":"fire","FFW":"steam","IIW":"ice","WW":"water"}[key], 26)
				if key in ["FFW","IIW"]:
					WAVE.start(key, source, spot, fwd, "blast", 40, 2)
			for e in ElementCaster.foes(get_tree()):
				if not FIELD.clear_path(self, feet, e.global_position):
					continue
				var to := e.global_position + Vector2(0, -8) - origin
				if to.length() > reach + 6.0 or (to.length() > 10.0 and to.normalized().dot(fwd) < ElementCaster.SPRAY_CONE - 0.08 * (key.length() - 1)):
					continue
				var owed: float = _owed.get(e, 0.0) + _per_tick
				# Water's single point lands before the push carries a foe out of reach.
				var deal := ceili(owed - 0.0001) if key in ["W", "WW"] else floori(owed + 0.0001)
				_owed[e] = owed - deal
				if deal > 0:
					_hit.strike(e, deal, source)
					FX.impact(source.get_parent(), key, e.global_position, fwd, _pulse == 1)
				elif ElementSpells.counts(key)[E.WATER] > 0:
					ElementStatus.of(e).soak(6.0)
				if ElementSpells.counts(key)[E.WATER] > 0 and is_instance_valid(e):
					e.knock_back(fwd, 245.0 if key == "WW" else 140.0)
		if _left <= 0.0:
			# Let the last wisps fade at the end of a completed channel.
			if is_instance_valid(clip):
				clip.follows = false
			queue_free()
