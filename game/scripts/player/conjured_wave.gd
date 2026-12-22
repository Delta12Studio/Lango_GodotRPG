extends Node2D
## A single contact ledger for a charged weapon's overlapping fronts. Thunderstep
## samples actual travel (including wall slides), then strikes its recorded path.
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const PART := preload("res://scripts/vfx/directional_part.gd")
const FX := preload("res://scripts/vfx/mayhem_fx.gd")
const STEPS := {"F":5, "I":6, "E":4, "L":6, "W":4}
const DELAY := {"F":0.0,"I":0.29,"E":0.0,"L":0.20,"W":0.0}
const INTERVAL := {"F":0.082,"I":0.103,"E":0.055,"L":0.045,"W":0.08}
var hero: CharacterBody2D
var key: String
var power: int
var aim: Vector2
var origin: Vector2
var elapsed := 0.0
var step := 0
var seen := {}
var path: Array[Vector2] = []


static func launch(owner_node: CharacterBody2D, at: Vector2, dir: Vector2, element: String, damage: int, skip := 0) -> void:
	var pulse := new()
	pulse.hero = owner_node
	pulse.key = element
	pulse.origin = at
	pulse.aim = dir
	pulse.power = damage
	pulse.seen[skip] = true
	owner_node.get_parent().add_child(pulse)
	pulse.global_position = at
	pulse.add_to_group(&"mayhem_effect")
	if element == "I":
		FX.release(owner_node, "III", dir)


func _physics_process(delta: float) -> void:
	if not is_instance_valid(hero) or hero.state == hero.State.DEAD:
		queue_free()
		return
	elapsed += delta
	if key == "L" and path.size() < 6 and elapsed >= path.size() * 0.034:
		path.append(hero.global_position)
	if elapsed < DELAY[key] + step * INTERVAL[key]:
		return
	var f: float = float(step + 1) / STEPS[key]
	var at := origin
	var radius := 20.0
	match key:
		"F":
			at += aim * (10.0 + step * 23.0)
			_piece("F", "sword", "finisher", at)
		"I":
			at += aim * (14.0 + step * 26.0)
			radius = 18.0
		"E":
			radius = f * 78
			if step == 0:
				_piece("E", "area", "burst", at)
				VFX.shake(2.2, 0.18)
		"L":
			at = path[mini(step, path.size() - 1)]
			if step % 2 == 0:
				_piece("L", "sword", "finisher", at)
		"W":
			at += aim * step * 18
			radius += f * 15
			if step == 0:
				_piece("W", "area", "splash", at)
	if not FIELD.clear_path(hero, origin, at):
		queue_free()
		return
	ElementCaster.zone(hero, at, radius)
	ElementCaster.posts(hero, key, at, radius, seen)
	FIELD.react(hero, at, radius, key)
	var hit := ElementHit.new(key, true)
	hit.heavy = true
	if key == "W":
		hit.knockback = 260
	for foe in ElementCaster.foes(get_tree()):
		var id := foe.get_instance_id()
		if seen.has(id) or foe.global_position.distance_to(at) > radius + 5.0:
			continue
		if not FIELD.clear_path(hero, at, foe.global_position):
			continue
		seen[id] = true
		hit.strike(foe, power, hero)
	step += 1
	if step >= STEPS[key]:
		queue_free()


func _piece(combo: String, mode: String, part: String, at: Vector2) -> void:
	if not FIELD.clear_path(hero, origin, at):
		return
	var piece = PART.play(get_parent(), at, combo, mode, PART.resolve(combo, mode, aim, part))
	if piece:
		piece.clip_from(origin)
