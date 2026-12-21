# Integration notes for the Godot programmer

Everything here is art and data. Nothing in the game project was changed.

## The five rules
1. **Draw at scale 1.** One pixel in a file is one pixel of the 480 x 270 screen. The old collection was shrunk by the game (0.52 to 0.76); this set must not be scaled, or its outlines break. Texture filter: nearest. Place sprites on whole pixels.
2. **Never rotate or flip a part.** Pick the folder of the direction (`N NE E SE S SW W NW`). All eight are drawn, with the light always from the upper left. `mirrored_from` is `null` everywhere. Parts in a folder `any/` (or without a direction) are the same for all directions: a bolt from the sky, an explosion, a crater.
3. **Place by the origin.** Each part has its own small canvas. `metadata.json` names its `origin` (for example `caster_feet`, `impact_center`, `projectile_ground`); put that anchor on the matching place in the world: `sprite.position = world_point - anchors[origin]` with `centered = false`. All layers of a part share canvas and timing.
4. **Draw in this order**: ground, shadow, light (additive), residue, then everything marked `behind_character`, then characters, then `above_character`. Layers marked `y_sorted` belong to things that stand somewhere in the world (a boulder, a bolt, a crater rim): sort them with characters by the y of their origin.
5. **Blend**: `light` and `flash` are additive (`CanvasItemMaterial.BLEND_MODE_ADD`), everything else is normal, straight alpha. The `flash` layer is optional.

## Phases
- `loop.enabled` = play again and again until the game ends it. The exporter tested every loop: the frame after the last one equals frame 0 pixel for pixel.
- `next_phase` = what normally follows. You can leave a loop at any frame; the ending starts from the loop's frame 0, so leaving at a loop boundary is the smoothest (a loop lasts about half a second). `interrupt` is the quick way out (the caster is hit).
- A projectile stays in place in its loop. The game moves it and starts the impact wherever it touches something. No part contains a fixed flight distance.
- Moving fronts give `front_px_per_frame`: where the front is in each frame. If a wall stands in the way, stop the part at that frame and go on with the next phase.
- `events` say what can be seen (release, first_contact, impact, damage_pulse). They are not game balance.

## Places and shapes
- Coordinates: origin top left, x right, y down. `anchors` stay still, `anchors_per_frame` move (one entry per frame, `null` = not there).
- The ground is seen at an angle: a circle on the ground is an oval, 0.62 as high as it is wide. `ground_footprint` is the real area on the ground, without the height of the picture. `collision` is a suggestion.
- Reach along the cast is the same number of screen pixels in every direction, as in the game's own code.
- **Every spell leaves Kiana's hand, never her mouth, and she casts with one hand.** The `emission` anchor in each metadata.json is that hand, per direction.
- **She must face the cast in all 8 directions.** The game has only four clips per animation, and its `north` and `south` clips really show northwest and southeast. The previews use eight poses made from her own sprites: NW = `north` clip, NE = that clip turned over, SE = `south` clip, SW = that clip turned over, E and W = side clips, straight N and S = the straight rotation stills with one raised hand. The game needs the same eight poses (or new ones), otherwise the spells will not line up with her hand.
- The game's own `cast_area` clip raises both hands. The previews use a one-handed version.
- The game's north attack clip shows a second, loose sword in frames 2 and 3. The previews use a cleaned version.
- All preview poses lie in `source/kiana/<animation>/<direction>/` (68 x 68 px, feet at 34, 56). They can be used as a start for the game's own poses.

## Magic circles
None are baked in. The game's own sigils stay the only ones.

## How the parts play together
`manifest.json` > `animations` > `example_timeline` holds one worked example per direction: which part starts when, where, and how fast it moves. The gallery plays exactly that.


## Arcs: a bolt to any enemy without turning a picture
Arc spells come with short bolt pieces (24 px) in 16 headings and two shapes: the parts `bolt_00a`, `bolt_00b` ... `bolt_15b` in the folder `any/`. Heading 0 points right, 4 down, 8 left, 12 up. Lay them one behind the other from the hand to the enemy, and from enemy to enemy for each jump. Never rotate or stretch them. Start all pieces of one bolt at the same time.

```gdscript
const END := [Vector2i(24,0), Vector2i(22,9), Vector2i(17,17), Vector2i(9,22), Vector2i(0,24), Vector2i(-9,22), Vector2i(-17,17), Vector2i(-22,9), Vector2i(-24,0), Vector2i(-22,-9), Vector2i(-17,-17), Vector2i(-9,-22), Vector2i(0,-24), Vector2i(9,-22), Vector2i(17,-17), Vector2i(22,-9)]
const SWING := [5, -6, 2, -5, 6, -3]                     # px beside the straight line, joint by joint
const BEND := [0, 0, 1, 4, 9, 99, 99, 99, 99]            # what a corner between the last two pieces costs

# -> [[part_name, position], ...]; place each piece with its anchor "bolt_start" on the position
# feet: Kiana's feet. side: 0 = by chance (all jumps). The first bolt, the one that leaves her hand,
# must use side = bolt_side(): it then bends away from her and, facing down, goes round her feet
static func bolt_pieces(from: Vector2i, to: Vector2i, feet: Vector2i, side: int = 0) -> Array:
	var out: Array = []
	var used: Dictionary = {}                              # heading * 2 + shape -> true
	var p: Vector2i = from
	var target: Vector2 = Vector2(to)
	if Vector2(to - from).length() < 12.0:
		return out
	var path: Array = [Vector2(from), Vector2(to)]
	var corner: Variant = _around(from - feet, to - feet) if side != 0 else null
	if corner != null:
		path = [Vector2(from), Vector2(feet) + corner, Vector2(to)]
	var legs: Array = []
	var total: float = 0.0
	for m in path.size() - 1:
		legs.append(path[m].distance_to(path[m + 1]))
		total += legs[m]
	var n: int = maxi(1, roundi(total / 23.0))
	var s: float = float(side) if side != 0 else (1.0 if posmod(from.x + from.y + to.x + to.y, 2) == 1 else -1.0)
	for i in maxi(0, n - 2):
		var t: float = total * float(i + 1) / n
		var leg: int = 1 if legs.size() > 1 and t >= legs[0] else 0
		t -= legs[0] * leg
		var u: Vector2 = (path[leg + 1] - path[leg]) / legs[leg]
		var o: float = 0.0 if corner != null and i == 1 else s * float(SWING[i % 6])
		var goal: Vector2 = path[leg] + u * t + Vector2(-u.y, u.x) * o
		var best: int = 0
		var cost: float = INF
		for h in 16:
			var c: float = _miss(p, h, goal) + _again(used, h, i)
			if c < cost:
				cost = c
				best = h
		p = _put(out, used, best, p)
	var k: int = out.size()
	var last: Array = []
	var low: float = INF
	for h in 16:
		var c: float = _miss(p, h, target) + _again(used, h, k)
		if c < low:
			low = c
			last = [h]
	for h in 16:
		var q: Vector2i = p + END[h]
		for g in 16:
			var c: float = _miss(q, g, target) + float(BEND[mini(posmod(h - g, 16), posmod(g - h, 16))]) + _again(used, h, k) + _again(used, g, k + 1)
			if c < low:
				low = c
				last = [h, g]
	for h in last:
		p = _put(out, used, h, p)
	if side < 0:                                           # shape a bends to side 1, shape b to side -1
		for piece in out:
			piece[0] = piece[0].left(-1) + ("b" if piece[0].ends_with("a") else "a")
	return out

# a, b: hand and target, both measured from her feet. Facing down, her hand is in front of her body:
# when the enemy stands below her on the other side, the bolt goes round this corner beside her feet
static func _around(a: Vector2i, b: Vector2i) -> Variant:
	if absi(a.x) > 13 or b.y <= 6 or a.y >= 6:
		return null
	var x: float = a.x + float(b.x - a.x) * (6.0 - a.y) / float(b.y - a.y)
	var k: int = 1 if a.x > 0 else -1
	return Vector2(a.x + 10 * k, 18) if x * k < absi(a.x) - 1 else null

# hand, to: positions in the world; feet: her feet
static func bolt_side(hand: Vector2, to: Vector2, feet: Vector2) -> int:
	var d: Vector2 = to - hand
	return 1 if Vector2(-d.y, d.x).dot(hand - (feet + Vector2(0, -22))) > 0.0 else -1

static func _miss(p: Vector2i, h: int, goal: Vector2) -> float:
	var e: Vector2i = p + END[h]
	return Vector2(e).distance_to(goal)

static func _again(used: Dictionary, h: int, i: int) -> float:
	return 4.0 if used.has(h * 2 + i % 2) else 0.0

static func _put(out: Array, used: Dictionary, h: int, p: Vector2i) -> Vector2i:
	used[h * 2 + out.size() % 2] = true
	out.append(["bolt_%02d%s" % [h, "ab"[out.size() % 2]], p])
	return p + END[h]
```
This code was written to match `source/lib/arc.py` and has not been run in Godot. Draw a bolt layer by layer across all its pieces, the cast at her hand and the hit bursts (in layer order: all `trail`, then all `projectile`, then `cast`, `front`, `impact`, whichever a spell has), not piece by piece: that makes the joints invisible. The last piece ends at most 20 px from the enemy; the hit burst covers that gap.


## Per spell (all finished spells)
**Fire (T1_F, forward).** `start` 5 x 50 ms, `sustain` 9 x 50 ms loop, `end` 7 frames (380 ms), `interrupt` 4 x 50 ms. Keep Kiana in `cast_hold` about 170 ms into `end`.

**Inferno (T3_FFF, forward).** `start` 12, `sustain` 12 loop, `end` 13, `interrupt` 7, `residue` 12 loop, `residue_end` 11, all 50 ms. The fire leaves the hand at 200 ms.

**Inferno sword (T3_FFF, sword).** `infuse`, `aura` (loop), `slash_1`, `slash_2`, `slash_3`, `finisher`, `spin_charge` (loop), `spin`, `expire`.
- `slash_2` swings back: play the attack animation backwards for it (frame order is in its metadata). The game plays it forward now.
- Hide `aura` during slashes and spin: those parts carry the fire on the blade themselves.
- Place `finisher` at the feet of the enemy that was hit, y-sorted, 200 ms into `slash_3`. The 50 px distance is only used in the preview.

**Glacier (T3_III, forward).** The ice front moves by `front_px_per_frame` (in the metadata of `advance`): one row every 2 frames (90 ms).
- The frost shoots from her hand (anchor `emission`) to the ground in front of her (anchor `strike`); the ice spreads from there and starts about 20 px in front of her feet. The game's first damage row (0 to 26 px) therefore has little or no ice in it.

**Glacier bow (T3_III, bow).** Play `arrow_start` together with `release` for the first 300 ms, then loop `arrow`. It glides from the drawn bow to the game's own flight line (about 8 px apart on diagonals).
- The game shoots at 200 ms (frame 3 of the bow animation); east and west show the full draw only in frame 5.
- `impact`: layer `back` goes behind the enemy, layer `front` in front of it.
- The game's four side shards have no art of their own yet.

**Tidal Wave (T3_WWW, forward).** `start`, `grow`, `travel` (loop), `crash`, `puddles` (loop), `puddles_end`.
- Spawn `grow` at 300 ms at `next_part_at_px` from the metadata of `start` (N 72, NE and NW 76, others 60 px from her feet); it moves at 200 px/s. The preview travels 600 ms and crashes at 800 ms.
- The water from her hand reaches the ground at the frame in `gush_strikes` (metadata of `start`): frame 3 facing S, SE and SW, frame 2 elsewhere.
- `puddles` stay where `crash` happened. Draw enemies between `back` and the front layers; the wave's trail is y-sorted.

**Crystal shatter (reaction).** `crack` 240 ms, `shatter` 690 ms, `frost` loop, `frost_end`. Same picture for every direction: it happens around the enemy.

**Boulder (T3_EEE, forward): the example of a projectile and an impact that the game controls separately.** `cast`, `drop` (390 ms), `land`, `roll_start`, `roll` (loop), `impact`, `rubble` and `crater` (stills), `rubble_end`, `crater_end`.
- Start `drop` on the event `release` of `cast` (150 ms). The boulder must land 58 px in front of her: the rope from her hand is drawn for that distance.
- Start `land` and `roll_start` together when `drop` ends.
- `roll` is a loop without a fixed distance. The preview rolls 157 px; the game decides where it stops (now: 160 px from Kiana) and plays `impact` there.
- Move the trail, front and ground layers of `roll` only when the frame changes, otherwise they slide.

**Lava Rock (T3_FFE, forward).** `cast`, `warn_start`, `warn` (loop), `meteor` (loop), `impact`, `crater` (loop), `crater_end`.
- Start `warn_start` on the event `release` of `cast` (150 ms). `meteor` starts 190 px above the target, 260 ms before the impact, and falls at 730 px/s. Its shadow is in `warn`.

Facing south, the falling boulder and the meteor pass in front of Kiana for about a tenth of a second, because they come down between her and the viewer.

**Storm (T3_LLL, forward).** Start `cloud` on frame 4 of `cast`, when the bolt from her hand bursts. Never rotate or tilt a strike. Facing S, SE and SW, drop the bolts beside Kiana, not in front of her (all strike and cloud positions are in the metadata of `cast`, field `walk`; the light inside the cloud only fits at those places).

**Storm (T3_LLL, area).** `cast`, `start` and `burst` share the clock of her area animation: the bolt from her hand hits the ring on frame 4 (222 ms). Play `cast` again together with `burst`. `strikes` and `burst` run on top of `loop`: start `strikes` together with `loop` and `burst` 2800 ms later (field `loop_sync`). `start` exists per direction, because the clouds grow out of the bolt from her hand. Strikes are at least 400 ms apart (at most 3 flashes per second).

**Ice Storm (T3_ILL, forward).** Start all `strike` parts 122 ms after `call`, so that they hit when her hand thrusts. Ice layer `back` goes behind the enemy, `front` in front of it.

### Batch 1: the 16 small forward spells (tier 1 and 2)
All times below are from the example timeline facing E (`manifest.json`, `example_timeline`); every direction has its own.

**Sprays: Water (T1_W), Wide Flames (T2_FF), Steam (T2_FW), Strong Jet (T2_WW), Frost Spray (T2_IW).** `start`, `sustain` (loop for as long as the game sprays), `end`, `interrupt`. Tier 2 also has `residue` (loop) and `residue_end`, which stay where the spray hit.
- Play `interrupt` instead of `end` when the cast is broken off.
- The reach is the game's own: 56 px for Water, 86 px for tier 2. Start `residue` when `end` finishes, at the far end of the spray (example: FF at 1350 ms).
- Water has no `residue`: its puddle is the last frames of `end`.

**Rocks: Earth (T1_E), Ice (T1_I), Big Rock (T2_EE), Fire Rock (T2_FE), Ice Rock (T2_IE), Mud Rock (T2_EW).** `launch` forms the rock on her one hand; then `fly_start` where it exists, then `fly` (loop, without a fixed distance), `impact` where the game ends the flight, then what stays (`rubble`, `frost`, `residue` or `puddle`, loop) and its `_end`.
- Start the flight on the event `handover` of `launch` where it has one (I 200 ms, FE and IE 300 ms); else when `launch` ends. The rock moves at the game's speed (210 px/s for rocks, 260 px/s for Ice).
- Big Rock rolls: `roll_start`, `roll` (loop), and `hit` each time it rolls through an enemy (it rolls on); `impact` where it stops. Move its trail and ground layers only when the frame changes.
- Mud Rock: the in-flight collision radius is 18 px; its `puddle` lies flat and its three stones sink in `puddle_end`.

**Ice Shards (T2_II).** 3 shards, as in the game: one straight on and two at ±0.26 rad (the game's own fan). The side shards have their own parts (`fly_start_left` and `fly_left`, `fly_start_right` and `fly_right`), drawn for their own heading; never rotate a picture. The example timeline places them in 25 ms steps only because the manifest can describe velocity along the cast direction only: in the game, move each one with its projectile. `impact_b` is a second shape of the same hit: when several shards hit at once, use `impact` and `impact_b` in turn.

**Arcs: Lightning (T1_L), Chain Lightning (T2_LL), Burning Arc (T2_FL), Freezing Arc (T2_IL).** `cast` on her hand, the 32 bolt pieces in `any/bolt_XXy/` (see "Arcs" above), `miss` where no enemy is in reach, then per enemy hit `hit_N` and what stays (`shock_N`, `burn_N` or `frost`, loop) and its `_end`.
- Lay out the pieces with `bolt_pieces(...)`; the bolt from her hand with `side = bolt_side(hand, to, feet)`, jumps with side 0. It never crosses Kiana.
- `hit_1` plays when the bolt from her hand arrives (L 150 ms, FL 150 ms, IL 160 ms, LL 200 ms); each jump about 100 to 150 ms later.
- Chain Lightning: `cast`, `cast_hold` (loop while the bolts jump), `cast_end`; its last enemy gets `hit_final` and `shock_final`.

### Batch 2: the 14 big forward spells (tier 3)
Same part names and rules as batch 1. What is new:

**Arcs: Blazing Arc (T3_FFL), Frost Arc (T3_IIL).** As in batch 1, plus `lead_XXy` pieces. Use the `lead_` piece for the first piece of the bolt that leaves her hand (it starts as a 2 to 4 px thread, so it never covers her), and the normal `bolt_XXy` pieces for the rest and for all jumps.

**Fire Storm (T3_FLL).** The storm is placed at least 68 px ahead of her, at the game's target point. Strikes stay at least 20 px clear of her.

**Sprays: Hot Steam (T3_FFW), Deep Frost (T3_IIW).** `sustain` loops for as long as the game sprays (FFW: 1.20 s in the example).

**Scalding Steam (T3_FWW), at the game's target point.**
- FWW: `boil_start` at 250 ms, `erupt` at 380 ms; the bursts land at 380, 580 and 780 ms. The collision circle is 60 px.

**Burrow: Swamp Rock (T3_EWW).** The ball dives into the ground at 250 ms, at 46 px ahead of her (62 px facing NE or NW, 72 px facing N). Speed underground = (distance - dive distance) / 0.18 s. Skip the burrow when the target is under 15 px past the dive point.

**Boulders: Magma Boulder (T3_FEE), Glacial Boulder (T3_IEE), Frozen Rock (T3_IIE), Mud Boulder (T3_EEW), Steam Explosion (T3_FEW).**
- The rock forms at least its own radius + 6 px away from her, so it never covers her.
- Hand over to the flight at 450 ms, 39.9 px from her feet.
- Collision radius 26 px; the blast radius on impact is 54 px.
- Mud Boulder rolls like Big Rock: play `hit` for every enemy it rolls through.
- Frozen Rock: the icicles' rest positions are in the metadata (`icicles_rest_px`).
- Steam Explosion: the 54 px blast starts on impact frame 1.

**Ground fronts: Frost Flood (T3_IWW), Slush Rock (T3_IEW).** The front advances at the game's speed up to 158 px.

### Area spells (batch 3, finished: 37 area spells and 13 reactions)
The picture discharges at 222 ms after the cast, when her arm comes down, but the game's `mayhem_wave` hits after 0.06 s. Either delay the game's hit to about 0.22 s, or use each part's `damage_pulse` events in the metadata. Ring sizes match the game's rings: 40, 66 and 104 px by tier, 90 px for the storms.

Timing notes from the area spells (use these times, or the `damage_pulse` events):
- Fire Rock area (T2_FE): stages at 0.37 s and 0.62 s.
- Magma Boulder area (T3_FEE): 0.32, 0.37, 0.47 and 0.57 s.
- Hot Steam area (T3_FWW): geysers at 320, 400, 590 and 780 ms. Its rolling steam wall passes 52, 78 and 104 px at 360, 510 and 660 ms.
- Scalding Steam area (T3_FFW): the first ring is at 40 px.
- Steam Explosion area (T3_FEW): the basalt columns rise at the game's hits at 360, 510 and 660 ms; they topple from 1250 ms and sink from 1840 ms.
- Frost Arc area (T3_IIL): play `erupt_1` for enemies left of her and `erupt_2` for enemies right of her.

Reactions (`reactions/`, 13 effects): each part is direction-independent. Its metadata gives `attach_to` and `attachment_points_px` (where to place it on the enemy), plus `impact_frames` and `damage_frames` for the hit.


### Swords (batch 4, all 37 keys plus the Inferno model)
Every sword has the same parts as the Inferno sword: `infuse`, `aura` (loop), `slash_1`, `slash_2`, `slash_3`, `finisher`, `spin_charge` (loop), `spin`, `expire`. Some tier-2 and tier-3 swords also have `burst`.
- **Facing N, NE and NW** the finisher and burst are drawn beside her, on her sword-hand side, so they never sit on her head. The anchor (`impact_center`) stays on the foe; the picture's shift is in the part's metadata as `visual_offset_px` and in the slash events. Place the part on the foe's anchor as usual: the offset is already in the art, so do not move it again.
- Every effect stays at least 10 px from her outline facing N/NE/NW and 6 px in the other directions (the swing crescent itself is allowed to pass in front of her).
- One-letter keys (F, I, W, E, L) play no sword burst in `mayhem_weapon.gd`; their heavy bite is in the art only.
- The ice-earth swords' frost may lie on the ground under her; it is drawn on the ground layer, beneath her.
- Ice Storm sword (T3_ILL) chains like the game's ILL weapon and has no burst radius or field; see its metadata note.

### Bows (batch 5, all 37 keys plus the Glacier model)
Every bow has `charge` (loop), `release`, `arrow_start`, `arrow` (loop), `impact`, `impact_wall`, `residue` (loop) and `residue_end`. Play them the same way as the Glacier bow above.
- **Facing S, SE and SW** the release burst sits at the first point clear of her body, and the release, arrow_start and arrow are cut 6 px round her outline (bow and boots included). The arrow can be hidden for the first 1-2 arrow_start frames there, while it is still inside her outline.
- `impact_wall` leans back the way the arrow came, so each direction differs.
- Many impacts and residues are drawn once (`any` folder) and shared by all directions; the metadata says so with `direction_independent`.
- Chain Lightning bow (T2_LL): the jump targets are in `chain_targets_px`.
- Tidal Wave bow (T3_WWW): impact and residue are drawn per direction (the wave faces the way the arrow flew).
- Ice Storm bow (T3_ILL): the bolt falls from the `bolt_top` anchor, 86 px above the hit.

## Known limitations
- **Area timing.** The area pictures discharge at about 222 ms, but the game's `mayhem_wave` hits at 0.06 s. Start the damage at about 0.22 s, or use the `damage_pulse` events in the metadata.
- **Bows facing S/SE/SW.** The arrow is hidden for its first 1-2 `arrow_start` frames while it is still inside her outline, and the ground light shows a small cut-out arc round her feet. This keeps every effect pixel 6 px clear of her.
- **Ice and ice-earth swords.** Their frost and rime spread on the ground under her feet. It is drawn on the ground layers, beneath her, never over her body.
- **FWW bow wall** keeps the old water-wall look (no lean); it still differs in every direction.
- **Inferno-Earth sword (T3_FFE)**: one SE/SW `aura` debris frame holds a single 2x2 ember that is the same in both directions.
- **North attack clip.** The game's north attack clip shows a second, loose sword in frames 2 and 3; the previews use a cleaned copy. Fix the clip in the game, not in these files.
- **Previews.** GIF previews are for looking only; their colours are reduced to 256. The game files are the PNG sequences.
