# How to build a directional spell

## Fixed rules from the client (2026-12-20). They override the brief.
1. **Every spell comes out of Kiana's hand, never her mouth.** Start everything that leaves her at `d.hand`. Nothing near her face.
2. **She always casts with ONE hand**, never two, in every direction and in the area cast.
3. **She always really faces the direction of the cast**, also NE, SE, SW and NW. `d.body` gives the right pose (built by `lib/poses.py`).
4. **The viewer must see the spell leave her hand**: at the release a visible stream, bolt or burst runs from `d.hand` to the place where it happens (see `jet()` and `palms()` in `spells/FFF.py`). Nothing starts under or beside her feet.

Check all four by eye in all 8 directions before handing anything over.


The client approved 114 animations (side view only). Now every spell gets eight directions, split into parts the game can control. Same look, same drama, redrawn for the real game size. The client's bar: **9/10, clean and seamless, real pixel art, "WOOW"**. The client's brief: `../../BRIEF_DIRECTIONAL.md` (sections 3, 4, 7, 8, 9, 10, 12, 14-16, 19 matter to you). Your spell's approved original: `../../gifs/T3_XXX_*.gif` (960x540 = 480x270 doubled) and its code `../../engine/spells/XXX.py`.

## The reference: study it first
`spells/FFF.py` (Inferno, finished) with `lib/dirs.py` and `lib/fire8.py`. Look at `../contact_sheets/T3_FFF_forward.png` with Read: one row per direction, time from left to right. Yours must look equally rich, equally clear in every direction and belong to the same game.

## Space
- Canvas 448 x 448, Kiana's feet at `(FX, FY)` = (224, 262). 1 painted px = 1 screen px of the game (480x270). Kiana is 44 px tall. Nothing is scaled later: no double pixels, no smoothing.
- `d = Dir('NE')`; `d.P(u, v, z)` = screen point of a place u px along the cast, v px sideways, z px high. `d.inv(x, y)`, `d.field()` = u, v of every pixel (for ground art). `d.dx, d.dy` = screen direction, `d.away` (north side), `d.near` (south side), `d.hand` (where the spell leaves her one casting hand), `d.body` (her pose folder, same name as the direction), `d.ang`, `d.spin(a)` = rotation matrix of a thing rolling along d.
- The ground is squashed to K = .62: circles on the ground are ovals. Height is always straight up. So: ice and waves stand upright, smoke, embers and mist rise, drops and stones fall down the screen, shadows lie flat under things. **Never rotate or mirror a finished picture.** Light comes from the upper left in all 8 directions.
- North: the spell goes away from the viewer, it is drawn behind Kiana, near parts overlap far parts. South: it comes toward the viewer, in front of her, and must not hide her face. East / west: side view. Each of the five views (N, NE, E, SE, S) needs its own composition; look at each one with your own eyes.
- Draw far things first: collect `(ground y, function)` and call `depth(items)`.

## Layers
`st = Stage()`; `st.ground`, `st.shadow`, `st.light`(only through `st.pool(x, y, r, colour, strength)`), `st.residue`, `st.back`, `st.front`, `st.cast`, `st.cast_back`, `st.projectile`, `st.trail`, `st.impact`, `st.debris`, `st.dissipate`, `st.flash`. Each is a transparent RGBA layer with the old Canvas calls (`put, poly, line, disc, px, bands`), so `sim.draw / cloud / stone / solid / crystal3 / zap / wet` work on it. `lay.alpha = .4` makes the next strokes see-through (ground stains, mist only; solid art stays at 1). `st.at(y)` = back or front by ground line. `st.shade(x, y, rx, ry)` = shadow of a solid thing. Glow on the ground = `st.pool` (additive layer). Never bake a glow halo into other layers, never paint a full-screen flash (a short `flash` layer is optional and only for the biggest hit).
- Brief, section 7: things that the game must control separately are separate layers or separate parts: boulder / its shadow / its trail / its impact; cloud / single bolts; ice wall / frost on the ground; wave / puddles.
- **No magic circle under Kiana and none at the target** (the game draws its own sigils). A small gathering of energy at her hand (layer cast / cast_back) is right.

## Parts (phases)
`ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': {name: (frames, ms, loop)}, 'kind': ..., 'origin': 'caster_feet'}}`. Add a 4th value `'any'` to a phase that is the same in every direction (a bolt from the sky, an explosion): it is drawn once. `'dirs': ('any',)` = the whole animation is direction-free. Frames are 50 ms unless there is a reason.
- A part that happens away from Kiana (projectile, bolt, impact, crater) is drawn with ITS OWN ground point at (FX, FY); return `'origin': 'impact_center'` (or `'projectile_ground'`) from `meta` and mark that anchor; return `'depth': {layer: 'y_sorted'}` for its upright layers so the game sorts it with characters.
- **No fixed flight distance**: a projectile stays in place in its loop, the game moves it. Launch, loop, impact are separate parts. If the impact differs by direction (debris flies on in the direction of travel) draw it for 8 directions, else 'any'.
- Loops are seamless by construction: `draw(..., f = N)` must equal frame 0 pixel for pixel; `export.py` tests it and prints LOOP HAS A SEAM. Tools: `wavp(seed, u, v, pu, pv)` (noise that repeats after pu, pv lumps; let it run a whole number of periods per loop), `cyc(T, N, n, life, seed, rel, stop)` (things born again and again; `rel` for the start phase, `stop` for the end phase, so start -> loop -> end fit together), sines with whole turns. Fluid / Liquid simulations do not loop: use them for one-shot parts only (they run on the 448x448 canvas; build once in an `@lru_cache`).
- The last frame of a part must lead into the first frame of the next one without a jump. An ending fades by shrinking, tearing, melting, not by going see-through (ground stains may fade).
- Instant spells: anticipation, release, impact, dissipation. Channeled: start, loop, end, interrupt. Multi-hit: every hit separately playable.

## Lessons from the approved test batch (2026-12-20). Every one of these was sent back once: avoid them from the start
The client approved look, directions and file format of F, FFF, III, LLL, EEE, WWW, FFE, ILL, FFF sword, III bow, LLL area, crystal_shatter. These are now the bar.
1. **Streams**: no flashlight beam, no water tap. A stream twists, has uneven width, frays into tongues and drops, and is thrown in an arc. It starts at the hand. Use `d.hand_at(i)` for picture i of her throw (0 raised, 1 on its way, 2 and later stretched out = `d.hand`), so the gathering glow sits exactly on the hand in every picture.
2. **No faces.** A dark hollow with a light rim, symmetric flames or two dark holes side by side look like a grinning mouth or a pumpkin, above all in S, SE and SW. Keep shapes asymmetric, look at every frame at 1x.
3. **Nothing hits Kiana.** No strike, flame, crack, crystal or puddle under or beside her feet: the first thing on the ground starts 18 to 24 px in front of her (strikes at least 50 px), wakes and wet ground stay 10 px off her boots. Her head and chest are visible in every frame, apart from at most two frames when something big falls between her and the viewer.
4. **South is the hard view.** Put S next to E at 2x: it must clearly be the same thing with the same height, weight and detail, seen from the front. Not a hump, not a curtain of parallel streaks.
5. **No stiff arrangement**: no 2 x 2 squares, no even rows, no equal sizes. Three sizes, staggered, off the axis.
6. **Clouds and smoke** are big soft billows in several sizes with light tops, flat undersides and a shadow on the ground. Small equal dark lumps look like stones. They grow out of something and tear into wisps.
7. Light inside a cloud or crystal stays inside its outline. Ground light has steps and a ragged edge, never a flat disc.
8. No pinholes (single see-through pixels) inside solid areas. No lone smoke lump ahead of the fire.
9. At most 3 bright flashes per second (hits at least 400 ms apart, or weaker ones between them).
10. In loops write `(f % N)`, or float rounding opens the seam by a pixel or two.
11. **Metadata**: `next` is the name of ONE part that exists, or None. If a second part starts at the same time add `'start_together_with_next': ['name']`. Extra fields in events must not be called `part`, `spell_id`, `mode`, `direction` or `phase` (use `starts_part`).

## Lessons from batch 1 (16 small forward spells). Each was sent back once
1. No creatures: a jet head, a wing tip or a lump must never read as a dolphin, fish, shark, clam, hand or dung. Fronts are torn and open (separate fingers, foam, flying drops), never one smooth closed bulb with a nose; no lone dark spot near the front (it becomes an eye).
2. No light cone: the hottest part at the palm is small (6-10 px) and breaks at once into separate tongues or strands with gaps. Never one smooth filled wedge from hand to target.
3. Smoke is soft rolling puffs in 2-3 warm charcoal / brown-grey tones, lit top-left, see-through edge, at most a third of the fire's area; never flat dark blobs, never navy.
4. Puddles are shallow: light, partly see-through, ground showing through, soft dark wet edge, 2-3 glints kept off one line; never a dark disc with a rim (reads as a hole). Puddles lie flat (wider than high) in every direction.
5. Wet earth is glossy: big cream highlights at the upper left, the stone visible inside the mud, splashes as tall thin jets with a drop leaving each tip.
6. Facing N, the spell may overlap only the very top of her hair at the hand (as in the approved FFF); nothing lies on her head, back or body, also not something that freezes or stays.
7. Compare with the approved original GIF side by side at 1x before you finish: same story, same richness.
8. The bolt from the hand: `side=away(hand, target)` everywhere you call `clips_for` or `walk` for it (also where you compute its end); jumps keep side 0.

## Arcs (L LL FL IL FFL IIL, chain reactions)
The game decides at the moment of the cast which enemy is hit, up to 96 / 130 / 168 px away, and lets the arc jump on to other enemies (L 1 more, LL 3 more). So a bolt must reach any point without being turned or stretched. `lib/arc.py` does this: short pieces of 24 px in 16 headings, two shapes each, laid one behind the other with `clips_for(A, B, at=ms)`. You draw the pieces (parts `PARTS`, direction 'any'), the cast at her hand (8 directions), the hit burst and what stays at the enemy ('any'), and a miss end for when nobody is there. Read the top of the file. Show it in `timeline` with a first target along the cast and jumps to one or more others at different angles. Pieces must fit together at every joint in every frame: check it enlarged. Invisible joints: put each tone of the bolt on its own layer (trail = outer rim, projectile = body, front = light tone, impact = core), because the game draws layer by layer across all pieces; and put the one hard kink in the middle of a piece, shape a on side 1 of the line, shape b on side -1 (side 1 = to the right of somebody who travels along the bolt). The bolt that leaves her hand always gets `side=away(hand, target)` in `clips_for` and `walk`, so it never crosses her body; spurs of the first piece stay on that side too.

## Throws (rocks, lances)
In the game the projectile starts at her feet line (ground point = her feet, flying 10 px up) after 50 / 110 / 260 ms (tier 1 / 2 / 3). Make a part `launch` per direction: the thing forms ON her one hand, leaves it in her throw and comes down to its flight path 24 to 40 px ahead; then the game takes over with the loop `fly`. Write in the metadata of `launch`: `handover_px` (how far ahead of her feet) and `handover_ms`. Rocks that fly or bounce show their true rotation (`d.spin`), the shadow is its own layer, the trail its own layer, `impact` is a separate part, then `rubble` / `residue` where it fits.

## Functions your file must have (see FFF.py)
`ID, NAME, TIER, ANIMS`, `draw(anim, d, phase, f) -> Stage`, `meta(anim, d, phase) -> dict` (events as (frame, type), types such as release, first_contact, impact, damage_pulse, full_reach; `ground_footprint`, `collision` (suggested shape), `next`, `origin`, `depth`, and measured facts such as `front_px_per_frame` for a moving front), `timeline(anim, d)` (how the parts play together in the previews; format in `scene.py`), anchors with `st.mark(name, x, y)` (caster_feet, emission, projectile_center, ground_contact, impact_center, max_reach ... per frame if they move). Only true, measured numbers. Optional `VIEW` for the preview cell (see `scene.py: view`).

## Game numbers (from the game's own code)
spray reach 56 / 86 / 138 px for tier 1 / 2 / 3, spray time .60 / .72 / 1.20 s; area radius 40 / 66 / 104 px; rock 210 px/s up to 160 px; EEE falls for .39 s first, then rolls; shard 260 px/s up to 150 px; moving fronts 158 px in 6 steps (about 290 px/s, WWW about 200 px/s); LLL / FFE / ILL strike a target area (storm radius 90 px); FFE lands .60 s after the cast; arrow 260 px/s up to 230 px, starts at chest height (14 px above the middle of the body, about 24 px above the feet); sword reach 34 px, chest 14 px above the body's middle, swings take .35 / .38 / .60 s, spin .63 s.

## The look
- Strict pixel art: flat colours from the spell's own ramps (3-8 tones), clean clusters, dark rim on solid things (navy family, dark red on fire), light from the upper left. No lone pixels, no confetti, no noise texture, no soft airbrush, no plain round balls, no evenly spaced copies, no starbursts.
- Big and dramatic, but the player must still see Kiana and the enemies. The picture may reach a little beyond the damage area, not far.
- Motion: things are born, travel and die. No pops, no jitter. Same seed, moving phase.
- Keep what made the original good (silhouette, colours, story beats). Compare side by side.
- Do not use black as a background trick: what is empty is transparent.

## Tools (run them from `source/`)
- `python -W ignore -X utf8 look.py KEY forward E,N,S,NE,SE sustain 0,4,8 out.png 1 sand 5` = quick picture without exporting (scale 2 or 3 to check pixels; backgrounds sand, grass, dark, bright). Look at the PNG with Read. Your scratch pictures go into the scratch folder named in your task, with your key in the file name.
- `python -W ignore -X utf8 export.py KEY forward` writes the game files + metadata and runs the seam test. Keep its `!!` lines at zero (except "touches the canvas edge" for clouds that are meant to leave the screen; tell me).
- `python -W ignore -X utf8 scene.py KEY forward sheet|compass|gif sand` builds the previews from the exported files.
- `slot.py` lets at most 3 pictures be drawn at once on this computer, for all helpers together, at idle priority. Do not go round it, do not start your own heavy processes, use one `export.py` at a time. While drawing, test few frames and directions; export everything only when it is good. Foreground commands stop after 10 minutes: export direction by direction or in the background if needed.

## Rules
- Write only your own files in `source/spells/` (one per spell; a second file such as `FFF_sword.py` if your task says so), the outputs those scripts create, and scratch pictures. `lib/`, `export.py`, `scene.py`, `look.py`, `FFF.py` and other people's spells are read-only for you: report a bug instead of changing them. Never touch `../../engine`, `../../gifs`, `../../finished`, `../../game`.
- No downloads, no installs, no internet, no paid tools, no git. The game copy named in your task is read-only reference.
- Work in rounds: draw, look at it enlarged in all 8 directions and over time, write down what is weak, fix it. At least three rounds. Score yourself honestly (silhouette, material, motion, direction, cleanliness, fits the game); anything under 9 gets another round.
- Finish with: final export (all directions and parts), `sheet` and `compass` (or `gif` for an area), both looked at. Then report in under 250 words: files, parts with frames / ms / loop, your scores, what is still weak, anything the programmer must know.
