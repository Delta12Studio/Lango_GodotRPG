extends SceneTree
## Frame cost and clean-up of the arena with 1, 5, 10 and 20 enemies, while Kiana casts.
## Headless or on a software renderer the numbers are CPU time only: "logic" is a frame with
## drawing off, "whole" a frame with drawing on. The test fails when 20 enemies no longer fit the
## logic budget, when the cost grows faster than the crowd, or when a fight leaves something behind.
##   KIANA_MODE=arena xvfb-run godot --path game --script res://tools/arena_perf_test.gd --fixed-fps 60
## Prints "ARENA PERF TEST PASS" / "ARENA PERF TEST FAIL: ...".

const COUNTS := [1, 5, 10, 20]
const BUDGET_MS := 8.0          ## average logic time of a frame with 20 enemies and spells (60 FPS = 16.7)
const FRAMES := 240
## Fire + rock, fire + lightning, ice + water, triple fire, triple rock: large, layered, ground
## and moving effects.
const SPELLS := [[0, 3], [0, 2], [1, 1, 4], [0, 0, 0], [3, 3, 3]]

var _fails: Array[String] = []
var main: Node


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


## Average and 95th percentile of the real time between frames, in ms.
func _measure(frames: int) -> Array:
	var times: Array[float] = []
	var magic: Node = main.player.elements
	var last := Time.get_ticks_usec()
	for i in frames:
		if i % 40 == 0:
			magic.reset_cooldowns()
			magic.queue.assign(SPELLS[(i / 40) % SPELLS.size()])
			magic.release((i / 40) % 2)
		await process_frame
		var now := Time.get_ticks_usec()
		times.append((now - last) / 1000.0)
		last = now
	var total := 0.0
	for t in times:
		total += t
	times.sort()
	return [total / frames, times[int(frames * 0.95)]]


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	for i in 240:
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
		await physics_frame
	var arena: Node = get_first_node_in_group(&"combat_trials")
	arena.infinite_player = true
	arena.infinite_enemy = true   # the crowd stays the same size for the whole measurement
	await _round(arena, 5, 60)     # first use loads the effect sheets
	var base := _counts()
	var logic := {}
	for count in COUNTS:
		RenderingServer.render_loop_enabled = false
		logic[count] = await _round(arena, count, FRAMES)
		RenderingServer.render_loop_enabled = true
		var whole := await _round(arena, count, FRAMES)
		print("  %2d enemies: logic %.2f ms (95%% under %.2f), whole %.2f ms (95%% under %.2f)" % [
				count, logic[count][0], logic[count][1], whole[0], whole[1]])
	_check(logic[20][0] < BUDGET_MS, "20 enemies and spells: %.2f ms of logic, budget %.1f" % [logic[20][0], BUDGET_MS])
	_check(logic[20][0] < maxf(logic[5][0], 0.5) * 8.0, "the cost does not explode with the crowd")
	# Five more crowds: nothing is left behind and memory stays flat.
	var before := _counts()
	for i in 5:
		await _round(arena, 20, 30)
	var after := _counts()
	print("  nodes %d, %d, %d   objects %d, %d, %d   memory %.1f, %.1f, %.1f MB" % [
			base[0], before[0], after[0], base[1], before[1], after[1], base[2], before[2], after[2]])
	_check(absi(after[0] - before[0]) <= 5, "nodes return to normal (%+d)" % (after[0] - before[0]))
	_check(after[1] - before[1] < 300, "objects return to normal (%+d)" % (after[1] - before[1]))
	_check(after[2] - before[2] < 4.0, "memory stays flat (%+.1f MB)" % (after[2] - before[2]))
	_check(get_nodes_in_group(&"vfx_effect").is_empty() and get_nodes_in_group(&"enemy_projectile").is_empty(), "no effect or projectile left")
	if _fails.is_empty():
		print("ARENA PERF TEST PASS")
	else:
		print("ARENA PERF TEST FAIL: " + "; ".join(_fails))
	quit(0 if _fails.is_empty() else 1)


func _counts() -> Array:
	return [int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), int(Performance.get_monitor(Performance.OBJECT_COUNT)),
			Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0]


func _round(arena: Node, count: int, frames: int) -> Array:
	arena.spawn_group(0, count, true)
	if get_nodes_in_group(&"enemies").size() != count:
		_check(false, "spawned %d of %d" % [get_nodes_in_group(&"enemies").size(), count])
	var result := await _measure(frames)
	arena.clear_practice()
	for i in 200:   # let the last spells burn out
		await process_frame
		if i > 20 and get_nodes_in_group(&"vfx_effect").is_empty():
			break
	return result
