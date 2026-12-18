class_name ElementCaster
extends RefCounted
## Casts an element combo as a forward spell or around Kiana. Forward spells take one of
## four shapes (ElementSpells.Kind): a thrown rock, an instant arc that jumps between foes,
## ice shards, or a spray cone held in front of her. Area spells hit every foe in a ring.
const E := ElementSpells.E
const Kind := ElementSpells.Kind
const ROCK_SPEED := 210.0
const ROCK_RANGE := 160.0
const SHARD_SPEED := 260.0
const SHARD_RANGE := 150.0
const ARC_RANGE := 96.0
const ARC_CONE := 0.42      ## dot product: about 65 degrees either side
const JUMP_RANGE := 64.0
const SPRAY_LENGTH := [56.0, 66.0, 78.0]
const SPRAY_CONE := 0.8     ## dot product: about 37 degrees either side
const SPRAY_TICK := 0.2


static func foes(tree: SceneTree) -> Array[Enemy]:
	var out: Array[Enemy] = []
	for e in tree.get_nodes_in_group(&"enemies"):
		if e is Enemy and e.active and e.hp > 0 and not e.is_queued_for_deletion() and e.hurtbox.monitoring:
			out.append(e)
	return out


static func cast_forward(key: String, player: Node2D, dir: Vector2) -> Node:
	match ElementSpells.kind(key):
		Kind.ROCK: return _rock(key, player, dir)
		Kind.ARC: return _arc(key, player, dir)
		Kind.SHARDS: return _shards(key, player, dir)
		_: return _spray(key, player, dir)


# ------------------------------------------------------------------ rock
static func _rock(key: String, player: Node2D, dir: Vector2) -> Node:
	var p := Projectile.new()
	p.key = key
	p.damage = ElementSpells.forward_damage(key)
	p.source = player
	p.direction = dir
	p.speed = ROCK_SPEED
	p.max_distance = ROCK_RANGE
	p.rock = true
	player.get_parent().add_child(p)
	p.global_position = player.global_position + Vector2(0, -10) + dir * 8.0
	Audio.sfx(&"sword_swing_heavy", 0.8)
	return p


# ------------------------------------------------------------------ shards
static func _shards(key: String, player: Node2D, dir: Vector2) -> Node:
	var n: int = [1, 3, 5][ElementSpells.counts(key)[E.ICE] - 1]
	var first: Node = null
	for i in n:
		var p := Projectile.new()
		p.key = key
		p.damage = ElementSpells.forward_damage(key)
		p.source = player
		p.direction = dir.rotated((i - (n - 1) * 0.5) * 0.26)
		p.speed = SHARD_SPEED
		p.max_distance = SHARD_RANGE
		player.get_parent().add_child(p)
		p.global_position = player.global_position + Vector2(0, -10) + dir * 8.0
		if first == null:
			first = p
	Audio.sfx(&"sword_wave", 1.45)
	return first


# ------------------------------------------------------------------ arc
static func _arc(key: String, player: Node2D, dir: Vector2) -> Node:
	var hit := ElementHit.new(key)
	var damage := ElementSpells.forward_damage(key)
	var storm := ElementSpells.counts(key)[E.LIGHTNING] >= 3
	var from: Vector2 = player.global_position + Vector2(0, -12)
	var target: Enemy
	var best := ARC_RANGE
	for e in foes(player.get_tree()):
		var to: Vector2 = e.global_position - player.global_position
		var d := to.length()
		if d < best and (d < 12.0 or to.normalized().dot(dir) >= ARC_CONE):
			target = e
			best = d
	Audio.sfx(&"explosion_small", 1.6)
	if target == null:
		draw_arc(from, from + dir * 64.0, player.get_parent())
		return null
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
			if d < nd:
				next = e
				nd = d
		if next == null:
			break
		chain.append(next)
	var prev := from
	for e in chain:
		var spot := e.global_position + Vector2(0, -10)
		if storm:
			VfxPlus.spawn(&"lightning-strike", e.global_position, 0.5, 0.6, 0.0, player.get_parent())
		else:
			draw_arc(prev, spot, player.get_parent())
		VfxPlus.spawn(&"zap-hit", spot, 0.35, 0.5, (spot - prev).angle(), player.get_parent())
		hit.strike(e, damage, player)
		prev = spot
	if storm:
		VFX.shake(3.0, 0.25)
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
static func cast_area(key: String, player: Node2D) -> void:
	var size := key.length()
	var radius: float = ElementSpells.AREA_RADIUS[size - 1]
	var damage := ElementSpells.area_damage(key)
	var hit := ElementHit.new(key)
	var c := ElementSpells.counts(key)
	var at: Vector2 = player.global_position
	var parent := player.get_parent()
	var big := radius / 40.0
	var per_foe: StringName = &""
	if c[E.EARTH] > 0:
		VfxPlus.spawn(&"quake", at, 0.45 * big, 0.0, 0.0, parent)
		if c[E.EARTH] >= 3:
			per_foe = &"earth-spike"
		VFX.shake(2.5 + c[E.EARTH], 0.25)
	elif ElementSpells.is_steam(key):
		per_foe = &"geyser"
	elif ElementSpells.is_frost(key) or c[E.ICE] > 0:
		VfxPlus.spawn(&"frost-nova", at, 0.45 * big, 0.4, 0.0, parent)
	elif c[E.LIGHTNING] > 0:
		VfxPlus.spawn(&"thunderclap", at, 0.45 * big, 0.6, 0.0, parent)
		if c[E.LIGHTNING] >= 3:
			per_foe = &"lightning-strike"
	elif c[E.FIRE] > 0:
		VfxPlus.spawn(&"fire-ring", at, 0.45 * big, 0.45, 0.0, parent)
	else:
		VfxPlus.spawn(&"wave-crash", at, 0.45 * big, 0.3, 0.0, parent)
	if c[E.FIRE] > 0 and c[E.EARTH] > 0:
		VfxPlus.spawn(&"fire-ring", at, 0.45 * big, 0.45, 0.0, parent)
	Audio.sfx(&"explosion_small", 0.9 if size < 3 else 0.7)
	for e in foes(player.get_tree()):
		if e.global_position.distance_to(at) > radius + 8.0:
			continue
		if per_foe == &"earth-spike":
			VfxPlus.spawn(per_foe, e.global_position, 0.45, 0.0, 0.0, parent)
		elif per_foe == &"geyser":
			VfxPlus.spawn(per_foe, e.global_position, 0.5, 0.35, 0.0, parent)
		elif per_foe == &"lightning-strike":
			VfxPlus.spawn(per_foe, e.global_position, 0.5, 0.6, 0.0, parent)
		hit.strike(e, damage, player)
		if c[E.WATER] > 0 or c[E.EARTH] > 0:
			e.knock_back(e.global_position - at, 200.0 + 40.0 * size)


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

	func _ready() -> void:
		_hit = ElementHit.new(key)
		z_index = 3
		if rock:
			var s := Sprite2D.new()
			s.texture = load("res://assets/vfx/pixelfx/boulder/sheet.png")
			s.region_enabled = true
			s.region_rect = ROCK_REGION
			s.scale = Vector2.ONE * (0.6 + 0.15 * ElementSpells.counts(key)[E.EARTH])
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
		var step := direction * speed * delta
		_travel += step.length()
		var space := get_world_2d().direct_space_state
		var ray := PhysicsRayQueryParameters2D.create(global_position, global_position + step, 1)
		if not space.intersect_ray(ray).is_empty():
			_impact(null)
			return
		global_position += step
		if rock and _sprite:
			_spin += delta * 10.0
			_sprite.rotation = _spin
		for e in ElementCaster.foes(get_tree()):
			if e.global_position.distance_to(global_position + Vector2(0, 10)) < 14.0:
				_impact(e)
				return
		if _travel >= max_distance:
			_impact(null)

	func _impact(foe: Enemy) -> void:
		set_physics_process(false)
		var c := ElementSpells.counts(key)
		if rock:
			VfxPlus.spawn(&"dirt-explosion", global_position + Vector2(0, 8), 0.4, 0.0, 0.0, get_parent())
			Audio.sfx(&"explosion_small", 1.1)
			VFX.shake(1.0 + c[E.EARTH], 0.15)
			if c[E.FIRE] > 0 or ElementSpells.is_steam(key):
				var radius := 24.0 + 8.0 * (key.length() - 2)
				if ElementSpells.is_steam(key):
					VfxPlus.spawn(&"geyser", global_position + Vector2(0, 10), 0.4, 0.35, 0.0, get_parent())
				else:
					VfxPlus.spawn(&"fire-ring", global_position + Vector2(0, 10), radius / 100.0, 0.45, 0.0, get_parent())
				for other in ElementCaster.foes(get_tree()):
					if other != foe and other.global_position.distance_to(global_position) <= radius:
						ElementHit.new(key).strike(other, 2, source)
		elif foe:
			Audio.sfx(&"hit", 1.4)
		if foe:
			if c[E.ICE] > 0 and foe.frozen and rock:
				_hit.strike(foe, damage + 6, source)   # an ice rock shatters a frozen foe
			else:
				_hit.strike(foe, damage, source)
		queue_free()


## A cone held in front of Kiana for a moment: fire, water, steam or frost.
class Spray extends Node2D:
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
	var _fx: Array[Node2D] = []
	var _puff := 0.0

	func _ready() -> void:
		var size := key.length()
		time = ElementSpells.SPRAY_TIME[size - 1]
		length = ElementCaster.SPRAY_LENGTH[size - 1]
		_left = time
		_per_tick = float(ElementSpells.forward_damage(key)) / roundf(time / ElementCaster.SPRAY_TICK)
		_hit = ElementHit.new(key)
		position = Vector2(0, -10)
		rotation = direction.angle()
		var c := ElementSpells.counts(key)
		var k := length / 56.0
		if ElementSpells.is_steam(key):
			_add(&"fire-breath", 0.32 * k, 0.2)
		elif ElementSpells.is_frost(key):
			_add(&"frost-breath", 0.55 * k, 0.4)
		elif c[E.FIRE] > 0:
			_add(&"fire-breath", 0.6 * k, 0.45)
		else:
			_add(&"water-jet", 0.55 * k, 0.35)
		Audio.sfx(&"explosion_small" if c[E.FIRE] > 0 else &"sword_wave", 0.7)

	func _add(effect: StringName, s: float, glow: float) -> void:
		var node := VfxPlus.attach(effect, self, Vector2.ZERO, s, glow)
		if node:
			node.z_index = 3 if direction.y >= -0.1 else -1
			if direction.x < -0.01:
				node.scale.y = -node.scale.y
			_fx.append(node)

	func _physics_process(delta: float) -> void:
		_left -= delta
		if ElementSpells.is_steam(key):
			_puff -= delta
			if _puff <= 0.0:
				_puff = 0.09
				var d := randf_range(12.0, length)
				var spot := global_position + Vector2.RIGHT.rotated(rotation) * d + Vector2(0, randf_range(-5.0, 5.0))
				VfxPlus.spawn(&"poof", spot, 0.45, 0.0, 0.0, get_parent().get_parent())
		_tick -= delta
		if _tick <= 0.0:
			_tick = ElementCaster.SPRAY_TICK
			var origin := global_position
			var fwd := Vector2.RIGHT.rotated(rotation)
			for e in ElementCaster.foes(get_tree()):
				var to := e.global_position + Vector2(0, -8) - origin
				if to.length() > length + 6.0 or (to.length() > 10.0 and to.normalized().dot(fwd) < ElementCaster.SPRAY_CONE):
					continue
				var owed: float = _owed.get(e, 0.0) + _per_tick
				var deal := floori(owed + 0.0001)
				_owed[e] = owed - deal
				if deal > 0:
					_hit.strike(e, deal, source)
				elif ElementSpells.counts(key)[E.WATER] > 0:
					ElementStatus.of(e).soak(6.0)
				if ElementSpells.counts(key)[E.WATER] > 0 and is_instance_valid(e):
					e.knock_back(fwd, 140.0)
		if _left <= 0.0:
			queue_free()
