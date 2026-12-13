extends SceneTree
## Dev tool: plays the Mossroot Shrine boss fight with a simple bot and saves screenshots.
##   xvfb-run godot --path game --script res://tools/boss_test.gd -- <out_dir> [god] [hitboxes]
## The bot walks into the sanctum, then keeps walking at the boss and swinging.
## "god" keeps Kiana's health topped up so the whole fight can be checked; without it
## the run also checks that losing restarts the fight. Logs "BOSS ..." lines.

var out_dir := "/tmp/boss"
var god := false
var _f := 0
var _shot := 0
var _phase := "boot"
var _boss: Node2D
var _seen_states := {}
var _done_at := -1


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	god = args.has("god")
	if args.has("hitboxes"):
		HitboxDebug.enabled = true
	DirAccess.make_dir_recursive_absolute(out_dir)
	change_scene_to_file("res://scenes/core/main.tscn")


func _shoot(tag: String) -> void:
	var img := root.get_texture().get_image()
	img.save_png("%s/%02d_%s.png" % [out_dir, _shot, tag])
	_shot += 1


func _physics_process(_d: float) -> bool:
	_f += 1
	var main := get_first_node_in_group(&"main")
	var p := get_first_node_in_group(&"player") as Node2D
	for a in [&"move_up", &"move_down", &"move_left", &"move_right", &"attack"]:
		Input.action_release(a)
	if god:
		root.get_node("GameState").health = root.get_node("GameState").max_health
	match _phase:
		"boot":
			if _f == 30:
				main.change_area("res://scenes/levels/dungeon.tscn", &"start", false)
			if _f == 80:
				p.global_position = Vector2(712, 262)
				_phase = "walk_in"
		"walk_in":
			Input.action_press(&"move_up")
			if _f == 100:
				_shoot("enter")
			var arena: Node = main.area.get_node_or_null("BossArena")
			if arena and arena.boss:
				_boss = arena.boss
				_phase = "intro"
				_f = 0
		"intro":
			if _f in [20, 60, 110]:
				_shoot("intro")
			if _boss.state != 0:   # awake
				_phase = "fight"
				_f = 0
		"fight":
			if root.get_node("GameState").health <= 0:
				print("BOSS kiana fell at t=", _f, " boss hp=", _boss.hp)
				_shoot("kiana_down")
				_phase = "dead"
				_f = 0
				return false
			if not is_instance_valid(_boss):
				_phase = "after"
				_f = 0
				_shoot("boss_gone")
				return false
			var st: String = _boss.S.keys()[_boss.state]
			if not _seen_states.has(st):
				_seen_states[st] = true
				print("BOSS state ", st, " hp=", _boss.hp, " phase=", _boss.phase, " t=", _f)
				_shoot("state_" + st.to_lower())
			if _f % 60 == 0:
				print("BOSS hp=", _boss.hp, "/", _boss.max_hp, " state=", st, " dist=", int(_boss.global_position.distance_to(p.global_position)), " kiana=", p.global_position, " kiana_hp=",
						root.get_node("GameState").health)
			if _f % 45 == 0 and st in ["SMASH", "CHARGE_WINDUP", "LEAP_AIR", "STUNNED", "ROAR"]:
				_shoot("mid_" + st.to_lower())
			if p and is_instance_valid(p):
				var to_b := _boss.global_position - p.global_position
				# every other 4 s keep away, so he also uses his ranged attacks
				if (_f / 240) % 2 == 1 and st != "STUNNED":
					var c := Vector2(720, 136)
					var away := (c - _boss.global_position)
					away = away.normalized() if away.length() > 4.0 else Vector2.LEFT
					var goal := c + away * 120.0 + away.orthogonal() * 40.0
					to_b = goal - p.global_position
					if to_b.length() < 40.0:
						to_b = Vector2.ZERO
				if to_b.length() > 34.0:
					if to_b.x > 6: Input.action_press(&"move_right")
					if to_b.x < -6: Input.action_press(&"move_left")
					if to_b.y > 6: Input.action_press(&"move_down")
					if to_b.y < -6: Input.action_press(&"move_up")
				if to_b.length() < 50.0 and _f % 14 < 2:
					Input.action_press(&"attack")
			if _f > 60 * 150:
				print("BOSS TIMEOUT hp=", _boss.hp)
				_shoot("timeout")
				return true
		"dead":
			if _f % 40 == 20:   # close the "gets back up" message box
				var ev := InputEventAction.new()
				ev.action = &"interact"
				ev.pressed = true
				Input.parse_input_event(ev)
			if _f == 600:
				var arena: Node = main.area.get_node("BossArena")
				var gate = main.area.get_node("Entities/BossGate")
				print("BOSS after reload: started=", arena._started, " boss=", arena.boss, " gate_open=", gate.is_open,
						" flag=", root.get_node("GameState").get_flag(&"shrine_boss_defeated"), " kiana=", p.global_position if p else null)
				_shoot("reloaded")
				return true
		"after":
			if _f in [60, 150]:
				_shoot("victory")
				var gs = root.get_node("GameState")
				var gate = main.area.get_node("Entities/BossGate")
				var hc = main.area.get_node_or_null("Entities/HeartContainer")
				print("BOSS victory flag=", gs.get_flag(&"shrine_boss_defeated"), " gate_open=", gate.is_open,
						" glimmers=", gs.glimmers, " heart_visible=", hc.visible if hc else "taken")
			if _f == 160:
				return true
	return false
