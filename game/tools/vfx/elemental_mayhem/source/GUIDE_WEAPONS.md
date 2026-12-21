# Batches 4 and 5: sword (37) and bow (37)

Read `GUIDE_DIRECTIONAL.md` first (rules, lessons, tools, report format). This file only adds what is new for weapon infusions.

**Models (client-approved, the bar):**
- Sword: `spells/FFF_sword.py`, kind `weapon_infusion`, preview `previews/T3_FFF_sword_8directions.gif`.
- Bow: `spells/III_bow.py`, kind `bow_attack`, preview `previews/T3_III_bow_8directions.gif`.

Study their parts, phases, timeline, metadata and how the swing or the arrow is split from the infusion and the hit.

**Files:** one new file per spell and weapon, named like the models: `spells/{KEY}_sword.py` and `spells/{KEY}_bow.py`. Do not touch the spell's own `{KEY}.py`. Importing its palettes or helpers is fine.

**Originals to match:** the side-view imbue GIFs, `../gifs/T{tier}_{KEY}_imbue.gif`. Compare at 1x: same story, palette and tier feel. Also compare with the accepted forward version (`previews/T*_{KEY}_forward_8directions.gif`), so all modes look like the same spell.

**Game numbers** (see `GUIDE_DIRECTIONAL.md` and the read-only game code):
- Sword reach 34 px; chest 14 px above the body's middle.
- Swings take .35 / .38 / .60 s; spin .63 s.
- Arrows fly 260 px/s up to 230 px and start at chest height, about 24 px above the feet.
- Read `scripts/player/` for how infusions, swings, spins and arrows are triggered and timed.

**Rules:**
- The same rules as forward: true facing in all 8 directions, and nothing covering her face or body.
- The infusion lives on the blade or the arrow, never as a blob on her.
- Swing trails follow the real arc of the swing in each direction. Back parts of the arc go behind her, front parts in front, and no trail crosses her face.
- Tier 3 must clearly beat tier 2, and tier 2 must beat tier 1.
- Tier 1 is smaller in SIZE, never in visibility: at 1x the infusion, slash or arrow trail must read clearly in every direction. A flying arrow carries an opaque trail of at least 18 px. A slash is a solid arc as long as FFF_sword's.

**Finish:**
- Run a final export.
- Make the `sheet` and the `compass` GIF, and look at them enlarged at the swing or release and at the hit.
- Report in under 250 words per spell.
- Bows facing S/SE/SW: the bow is held in front of her body, so the release and the arrow's trail would paint over her legs and boots. Clip every release, trail, spray and light pixel 6 px round her whole outline, feet included; the trail starts to show only once the head is past her boot line. Check S, SE and SW enlarged before you report.
