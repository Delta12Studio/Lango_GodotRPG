extends Node2D
## A moving front (forward), expanding ring (area), or a delayed blast (impact).
## Keep one hit ledger across the whole front so close targets don't take every ring.
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const FX := preload("res://scripts/vfx/mayhem_fx.gd")
var key: String
var source: Node2D
var direction: Vector2
var mode: String
var reach: float
var power: int
var stage := 0
var steps := 1
var delay := 0.0
var ledger := {}
var cues := []
## Foes already slammed into a wall by this cast (the tide pushes on every step).
var slammed := {}


static func start(combo: String, player: Node2D, at: Vector2, dir: Vector2, shape: String, radius: float, damage: int, pulses: Array = []) -> Node2D:
	var wave := new()
	wave.source = player
	wave.key = combo
	wave.direction = dir
	wave.mode = shape
	wave.reach = radius
	wave.power = damage
	wave.steps = [1, 2, 4][combo.length() - 1]
	if shape == "front":
		wave.steps = 6
	elif shape == "blast" and combo in ["FWW", "EWW"]:
		wave.steps = 3
	elif shape == "blast":
		wave.steps = 2 if combo in ["FEW", "FFE", "FEE", "EEE", "IEE", "IIE"] else 1
	if shape == "area":
		# Match visible rings without multiplying damage for decorative pulses.
		wave.delay = 0.21
		if pulses.size() >= wave.steps:
			wave.cues = pulses
			wave.delay = float(pulses[0]) / 1000
		if combo == "LLL" and dir != Vector2.ZERO:
			wave.delay = 0.85
		elif combo == "ILL" and dir != Vector2.ZERO:
			wave.delay = 0.70
	elif shape == "front":
		wave.delay = 0.29
	elif combo in ["FFE", "FWW", "EWW"]:
		wave.delay = {"FFE":0.60, "FWW":0.38, "EWW":0.48}[combo]
	player.get_parent().add_child(wave)
	wave.global_position = at
	wave.add_to_group(&"mayhem_effect")
	return wave


func _physics_process(delta: float) -> void:
	if not is_instance_valid(source) or source.state == source.State.DEAD or not ElementMagic.world_active(get_tree()):
		queue_free()
		return
	delay -= delta
	if delay > 0.0:
		return
	var overshoot := delay
	stage += 1
	delay = 0.09 if mode == "front" or key == "EEE" else 0.15
	if key.contains("LL") or key in ["WWW", "FWW", "EWW"]:
		delay = 0.13 if mode == "front" else 0.19
	if stage < cues.size():
		delay = (cues[stage] - cues[stage - 1]) / 1000.0
	elif mode == "area" and direction != Vector2.ZERO and key == "LLL":
		delay = 0.4
	delay += overshoot
	var fraction := float(stage) / steps
	var at := global_position
	var radius := reach * fraction
	if mode == "front":
		at += direction * (stage - 0.5) * reach / steps
		if not FIELD.clear_path(self, global_position, at):
			queue_free()
			return
		radius = 21.0 + 20.0 * fraction
	elif _repeats():
		radius = reach
	ElementCaster.zone(self, at, radius)
	FIELD.react(self, at, radius, key)
	ElementCaster.posts(source, key, at, radius, ledger)
	if key == "EWW" and stage == 1:
		FIELD.place(source, at, "mud", radius * 0.6)
	if stage == 1:
		FX.impact(get_parent(), key, at, direction)
	for e in ElementCaster.foes(get_tree()):
		var offset := e.global_position - at
		if mode == "front":
			if absf(offset.dot(direction)) > 21 or absf(offset.cross(direction)) > radius:
				continue
		elif offset.length() > radius + 8.0:
			continue
		if not FIELD.clear_path(self, at, e.global_position):
			continue
		var id := e.get_instance_id()
		var first := not ledger.has(id)
		if not first and not _repeats() and not (key == "WWW" and mode == "front"):
			continue
		if first and mode == "area" and key in ["L","LL","FFL","IIL"] and direction == Vector2.ZERO:
			preload("res://scripts/vfx/directional_arc.gd").link(get_parent(), key, source.facing, at, e.global_position, true, ledger.size()+1, false, true)
		ledger[id] = true
		var push := direction if mode == "front" else offset.normalized()
		if key == "WWW" and mode == "area" and stage < steps:
			_push(e, -push, 215)
			ElementStatus.of(e).soak(4.0)
			continue
		if first or mode != "front":
			var amount := power
			if _repeats() and key != "WWW":
				amount = floori(power * fraction) - floori(power * float(stage - 1) / steps)
			ElementHit.new(key).strike(e, maxi(amount, 1), source)
		if key == "EWW" and stage < steps:
			_push(e, -offset.normalized(), 145)
		elif key.contains("W") or key.contains("E"):
			_push(e, push, 400 if key == "WWW" else 135 + 45 * key.length())
		if key in ["EW", "EEW", "EWW", "IEW"]:
			ElementStatus.of(e).bogged = 2.0
		if key == "ILL" and first:
			ElementStatus.of(e).chill(2)
	_ground(at, radius)
	if stage >= steps:
		queue_free()


func _repeats() -> bool:
	return mode != "front" and key in ["LLL", "ILL", "FLL", "FWW", "EWW", "FEW", "WWW"]


func _push(e: Enemy, dir: Vector2, strength: float) -> void:
	if ElementStatus.is_boss(e):
		return
	if key == "WWW" and not slammed.has(e.get_instance_id()) and not FIELD.clear_path(e, e.global_position, e.global_position + dir * 22.0):
		slammed[e.get_instance_id()] = true
		ElementHit.new("W").strike(e, 2, source)
	e.knock_back(dir, strength)


func _ground(at: Vector2, radius: float) -> void:
	if key.length() < 2:
		return
	var terrain: String = {"FFF":"fire","FFE":"lava","FEE":"lava","FLL":"fire","FFL":"fire",
		"WWW":"water","WW":"water","EW":"mud","EEW":"mud","EWW":"mud","IEW":"ice",
		"III":"ice","IIW":"ice","IWW":"ice","IEE":"ice","FWW":"steam","FFW":"steam","FEW":"steam"}.get(key,"")
	if terrain == "":
		return
	if mode == "front" and stage % 2 == 0:
		FIELD.place(source, at, terrain, radius * 0.88)
	elif mode != "front" and stage == steps:
		var count := 4 if radius > 40.0 else 1
		for i in count:
			var point := at + Vector2.RIGHT.rotated(i * TAU / count) * (radius * 0.58 if count > 1 else 0.0)
			if FIELD.clear_path(self, at, point):
				FIELD.place(source, point, terrain, minf(radius * 0.48, 34.0))
