extends FuryBoss
## Dryad Queen (fury-survivors final boss): the forest itself, in a very bad mood.
##   Root slams     staff up, then red circles bloom under Kiana's feet 3 times
##                  (4 in rage); each lands 0.9 s after it appears. Keep moving.
##   Thorn ring     staff glows (white 0.7 s), 3 rings of 12 thorns. Block or walk the gaps.
##   Stride         red lane, then she strides through it with her staff (1.5 hearts).
##   Call the grove summons 2 Cat Girls (rage: a Lamia).

const THORN := preload("res://assets/characters/enemies/fury/bolts/thorn_frames.tres")
const CAT := "res://scenes/enemies/fury/cat_girl.tscn"
const LAMIA := "res://scenes/enemies/fury/lamia.tscn"


func _init() -> void:
	attacks = [
		{name = "slams", cooldown = 6.0},
		{name = "thorns", cooldown = 7.0},
		{name = "stride", cooldown = 5.0, min_range = 40.0},
		{name = "grove", cooldown = 12.0},
	]


func _attack(n: String, gen: int) -> void:
	match n:
		"slams":
			if not await tell(false, 0.4, &"", gen):
				return
			end_windup()
			await slams(4 if phase == 2 else 3, 22.0, 0.9, 0.55, 3, gen)
		"thorns":
			if not await tell(false, 0.7, &"", gen):
				return
			var off := randf() * TAU
			for v in 3:
				bolt_ring(THORN, 12, off + v * 0.26, 85.0, 2)
				await _wait(0.6)
				if not _alive(gen):
					return
		"stride":
			await dash(0.8, 230.0, 0.5, 3, gen)
		"grove":
			if not await tell(false, 0.5, &"", gen):
				return
			end_windup()
			if phase == 2:
				summon(LAMIA, 1, 70.0, 3)
			else:
				summon(CAT, 2, 70.0, 2)
			await _wait(0.6)
