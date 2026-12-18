extends FuryBoss
## Harpy Queen (fury-survivors boss): the loudest voice in the flock.
##   Swoop           red lane on the floor (0.55 s), then a dive along it. Roll aside.
##   Feather storm   wings up (white 0.7 s), 4 spiralling rings of 10 feathers.
##                   Every feather can be blocked; walk the gaps.
##   Call the flock  summons up to 3 harpies.
##   Rage (50 %)     shorter cooldowns, faster; double swoop (second lane right after).

const FEATHER := preload("res://assets/characters/enemies/fury/bolts/feather_frames.tres")
const HARPY := "res://scenes/enemies/fury/harpy.tscn"


func _init() -> void:
	attacks = [
		{name = "swoop", cooldown = 4.0, min_range = 40.0},
		{name = "storm", cooldown = 7.5},
		{name = "flock", cooldown = 12.0},
	]


func _attack(n: String, gen: int) -> void:
	match n:
		"swoop":
			for i in (2 if phase == 2 else 1):
				if not await dash(0.55 if i == 0 else 0.4, 300.0, 0.45, 3, gen):
					return
				await _wait(0.35)
				if not _alive(gen):
					return
		"storm":
			if not await tell(false, 0.7, &"bat_screech", gen):
				return
			var off := randf() * TAU
			for v in 4:
				bolt_ring(FEATHER, 10, off + v * 0.22, 95.0, 2)
				await _wait(0.3)
				if not _alive(gen):
					return
		"flock":
			if not await tell(false, 0.5, &"bat_screech", gen):
				return
			end_windup()
			summon(HARPY, 3, 70.0, 3)
			await _wait(0.6)
