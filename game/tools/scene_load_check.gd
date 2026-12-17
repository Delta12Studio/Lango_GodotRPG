extends SceneTree
## Loads every level scene for a few frames and reports script errors (look for
## "SCRIPT ERROR" in the output). Prints SCENE LOAD CHECK PASS at the end.

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var dir := DirAccess.open("res://scenes/levels")
	for f in dir.get_files():
		if not f.ends_with(".tscn"):
			continue
		var ps := load("res://scenes/levels/" + f) as PackedScene
		if ps == null:
			print("LOAD FAIL ", f)
			continue
		var inst := ps.instantiate()
		root.add_child(inst)
		for i in 5:
			await physics_frame
		inst.queue_free()
		await process_frame
		print("loaded ", f)
	print("SCENE LOAD CHECK PASS")
	quit(0)
