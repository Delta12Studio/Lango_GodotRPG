extends FuryBoss
## Banshee Reaper (fury-survivors' overtime Death), remade as an optional fight.
## In fury-survivors her touch kills; here her scythe is simply the hardest-hitting
## attack in the game, and every swing is red.
##   Reap          draws the scythe back (red 0.7 s), then a wide arc in front (2 hearts).
##   Borrowed time a red mark appears behind Kiana; 1 s later the Reaper is there and
##                 reaps (red 0.45 s). Roll the moment she reappears.
##   Mourners      at half health, once, then every 15 s: 3 Ghost Girls.

const GHOST := "res://scenes/enemies/fury/ghost_girl.tscn"

var _scythe: Hitbox


func _init() -> void:
	attacks = [
		{name = "reap", cooldown = 2.8, max_range = 70.0},
		{name = "borrowed", cooldown = 7.0},
		{name = "mourners", cooldown = 15.0, rage_only = true},
	]


func _ready() -> void:
	super()
	keep_range = 40.0
	_scythe = Hitbox.new()
	_scythe.collision_layer = 16
	_scythe.collision_mask = 0
	_scythe.damage = 4
	_scythe.knockback = 240.0
	_scythe.hit_once = true
	_scythe.unblockable = true
	_scythe.source = self
	_scythe.active = false
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = Vector2(70, 34)
	cs.shape = r
	_scythe.add_child(cs)
	add_child(_scythe)


func _interrupted() -> void:
	super()
	if _scythe:
		_scythe.active = false


func _reap(gen: int, time: float) -> void:
	if not await tell(true, time, &"sword_charge", gen):
		return
	var d := to_player()
	face(d)
	_scythe.position = facing * 28.0 + Vector2(0, -10)
	_scythe.rotation = facing.angle() + PI / 2.0
	_scythe._hit.clear()
	_scythe.active = true
	_play(&"attack", true)
	Audio.sfx(&"sword_swing_heavy")
	VFX.spawn_dir(&"spin-slash", global_position + facing * 20.0 + Vector2(0, -10), facing)
	await _wait(0.2)
	if not _alive(gen):
		return
	_scythe.active = false
	await _wait(0.5)


func _attack(n: String, gen: int) -> void:
	match n:
		"reap":
			await _reap(gen, 0.7)
		"borrowed":
			var p := player()
			if p == null:
				return
			var back := -(p.get(&"facing4") as Vector2) if p.get(&"facing4") != null else Vector2.UP
			telegraph.top_level = true
			telegraph.show_circle(p.global_position + back * 40.0, 16.0, 1.0)
			if not await blink(1.0, 40.0, true, gen):
				return
			telegraph.clear()
			await _reap(gen, 0.45)
		"mourners":
			if not await tell(false, 0.6, &"fury_wail", gen):
				return
			end_windup()
			summon(GHOST, 3, 60.0, 3)
			await _wait(0.5)
