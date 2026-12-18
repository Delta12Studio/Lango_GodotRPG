extends FuryBoss
## Kitsune Empress (fury-survivors boss): queen of the foxes.
##   Foxfire fan   raises her hand (white 0.6 s), throws 3 foxfires in a fan; in rage, two volleys.
##                 Block them, or parry one straight back at her.
##   Vanish        fades out and steps out of the air 60 px behind Kiana, then a claw
##                 sweep (red 0.5 s): turn and roll.
##   Call the vixens  summons up to 2 Fox Girls.
##   Rage (40 %)   shorter cooldowns; adds Foxfire ring (12 bolts, white 0.8 s).

const FOXFIRE := preload("res://assets/characters/enemies/fury/bolts/foxfire_frames.tres")
const FOX := "res://scenes/enemies/fury/fox_girl.tscn"


func _init() -> void:
	attacks = [
		{name = "fan", cooldown = 3.4, min_range = 50.0},
		{name = "vanish", cooldown = 7.0},
		{name = "summon", cooldown = 13.0},
		{name = "ring", cooldown = 8.0, rage_only = true},
	]


func _attack(n: String, gen: int) -> void:
	match n:
		"fan":
			for v in (2 if phase == 2 else 1):
				if not await tell(false, 0.6 if v == 0 else 0.4, &"fury_foxfire", gen):
					return
				bolt_fan(FOXFIRE, 3, 0.6, 95.0, 2)
				await _wait(0.3)
				if not _alive(gen):
					return
		"vanish":
			if not await blink(0.6, 60.0, true, gen):
				return
			if not await tell(true, 0.5, &"fury_claw", gen):
				return
			var d := to_player()
			_play(&"attack", true)
			strike(true, 3, 200.0)
			move_vel = d.normalized() * 160.0
			await _wait(0.25)
			if _alive(gen):
				strike(false)
		"summon":
			if not await tell(false, 0.5, &"", gen):
				return
			end_windup()
			summon(FOX, 2, 60.0, 2)
			await _wait(0.6)
		"ring":
			if not await tell(false, 0.8, &"fury_foxfire", gen):
				return
			bolt_ring(FOXFIRE, 12, randf() * TAU, 80.0, 2)
			await _wait(0.5)
