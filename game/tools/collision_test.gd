extends SceneTree
## Run with godot --headless --path game --script res://tools/collision_test.gd
## Expect COLLISION TEST PASS and no Godot errors during the monitoring pause.

var hits := 0


class OverlapLog extends Logger:
	var errors := 0

	func _log_error(function, _file, _line, _code, _reason, _notify, _type, _traces):
		if function == "get_overlapping_areas":
			errors += 1


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var log_sink := OverlapLog.new()
	OS.add_logger(log_sink)
	var target := Hurtbox.new()
	var attack := Hitbox.new()
	for area in [target, attack]:
		var shape := CollisionShape2D.new()
		shape.shape = CircleShape2D.new()
		area.add_child(shape)
		root.add_child(area)
	target.hurt.connect(func(_hit): hits += 1)
	await _frames(5)
	var ok := hits == 1

	# Skarrak stays underground longer than the 0.35 s contact cooldown.
	target.set_deferred(&"monitoring", false)
	await _frames(32)
	ok = ok and hits == 1
	target.set_deferred(&"monitoring", true)
	await _frames(5)
	OS.remove_logger(log_sink)
	ok = ok and hits == 2 and log_sink.errors == 0
	print("COLLISION TEST PASS" if ok else "COLLISION TEST FAIL")
	quit(0 if ok else 1)


func _frames(count: int) -> void:
	for i in count:
		await physics_frame
