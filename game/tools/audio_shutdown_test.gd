extends SceneTree
## Run with --verbose. Require a clean shutdown log as well as AUDIO TEST PASS.
## With a real device this exercises two music streams and the victory sounds.
## With Dummy it exercises the same effect players used by screenshot tests.

func _initialize() -> void:
	AudioServer.set_bus_mute(0, true)
	_run.call_deferred()


func _run() -> void:
	var audio := root.get_node("Audio")
	audio.music(&"village", 0.05)
	for i in 12:
		await process_frame
	audio.music(&"forest", 0.8)
	for i in 10:
		await process_frame
	var ok := true
	if AudioServer.get_driver_name() != "Dummy":
		ok = audio._music[0].playing and audio._music[1].playing
	audio.sfx(&"victory")
	audio.sfx(&"boss_defeat")
	var active := 0
	for player in audio._voices:
		if player.playing:
			active += 1
	ok = ok and active >= 2
	print("AUDIO TEST PASS" if ok else "AUDIO TEST FAIL")
	quit(0 if ok else 1)
