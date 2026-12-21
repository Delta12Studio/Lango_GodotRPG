# Batch 3: area spells (37) and reactions (13)

Read `GUIDE_DIRECTIONAL.md` first (rules, lessons from batch 1, tools, report format). This file only adds what is new for area spells and reactions.

## Area spells

**Model:** `spells/LLL.py`, `'area'`. The client approved it; it is the bar. Look at how it splits parts, its `VIEW['area']` (fixed centre, 404x330), its `timeline('area', d)` and its `cast` part per direction.

**What the game does:** read the area branch in the game copy (`scripts/player/element_caster.gd`, `scripts/items/element_spells.gd`, `mayhem_wave.gd`). In short:
- The area is centred on Kiana.
- Radius is 40 / 66 / 104 px for tier 1 / 2 / 3. The art may reach a little beyond it, but not far.
- Damage is round, while the floor is drawn at 0.62. Paint the true oval footprint and put its size in the metadata.
- LLL, FFE and ILL hit a target area (storm radius 90 px); check the code for the others.

**Directions:**
- Kiana's `cast_area` pose and everything at her hand are drawn per direction, always with ONE hand.
- The effect around her is drawn once (`'any'`) wherever it does not depend on her facing. Light still comes from the upper left.
- If a part does depend on facing (a first burst leaving the hand, a wave starting at the hand), draw it per direction.
- The 8 compass previews must still show all 8 directions.

**Kiana must stay visible:**
- Nothing may cover her body. Keep a clear zone of at least 14 px around her feet on the ground and 6 px around her silhouette. Nothing lies on her head, back or body.
- Parts in front of her (south of her feet) go in front layers, parts behind her go in back layers; neither may overlap her silhouette.
- The ring starts at her hand or at the edge of the clear zone and spreads outward. Nothing starts under her feet.
- Facing N, an overlap of the very top of her hair by the hand area is accepted, as in forward.

**Look:**
- Compare each spell side by side with its approved original, `../gifs/T{tier}_{KEY}_area.gif`, at 1x: same story, same palette, same tier feel.
- Also compare with the forward version that was just accepted (`previews/T*_{KEY}_forward_8directions.gif`), so the two modes look like the same spell.
- Tier 3 must clearly beat tier 2, and tier 2 must beat tier 1.
- Big full-screen flashes go in the `flash` layer, so the game can turn them off. At most 3 flashes a second.
- The client's favourite is the IWW area in the original collection: cinematic, readable, layered. That is the bar for tier 3.

**Finish:**
- Run a final export.
- Make the `sheet` and the `compass` GIF: `python -X utf8 scene.py KEY area compass`, then `scene.py KEY area sheet`. Look at both enlarged, at the cast frames and at the peak.
- Report in under 250 words, as `GUIDE_DIRECTIONAL.md` says.

## Reactions (13; `crystal_shatter` is done and is the model)

- **Identifiers:** conductive_chain, rapid_freeze, thermal_shock, steam_explosion, molten_ground, mud_formation, electric_shatter, combustion, charged_water, freeze_loop, burn_loop, shock_loop, wet_loop.
- **Placement:** each plays on an enemy, not on Kiana. They are small: do not swamp an ordinary enemy (about 16-24 px wide). The four `*_loop` statuses must stay subtle and loop seamlessly.
- **Metadata:** give enemy-relative attachment points (feet, centre, head) in the metadata, as `crystal_shatter` does.
- **Look:** use the same palettes and materials as the spells they come from (steam from FW, mud from EW, and so on).
- **Directions:** one version (`'any'`) unless the reaction has a direction. `conductive_chain` jumps between enemies, so use the arc kit.
