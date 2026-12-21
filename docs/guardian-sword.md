# Guardian Sword · local playtest

This work starts from d80ae4e on guardian-sword, including the merge of PR #41.
Open game/project.godot in Godot 4.8 and start a new sandbox game.

## Follow-up · contact consistency

Local polish on top of 2bc569c. The previous swipe advanced collision from the
render animation. At 30 FPS a tap could skip its third mask, and at 60 FPS the
last mask could disappear before the enemy polled it. EffectHitbox now advances
melee masks in simulated time after hurtboxes poll the preceding physics step.
Hit-stop and slow motion still apply. The effective reach of a side of the arc
that previously missed can increase, even though its outer artwork is unchanged.

A sweep of two hurtbox heights, 16 angles, 37 radii, eight headings and four
moves produced identical coverage at 30, 60 and 120 FPS. For the six-pixel
chest probe the sampled straight-ahead tap reached 38 px, compared with 26 px
at 60 FPS before the fix. The backhand matched it. The finisher reached 42 px.
Low targets still intersect a different part of the arc depending on direction.
Spins retain the original perspective ellipse. Forward melee excludes targets
behind Kiana and the inner polygon widens by one to two pixels to fill the
short-range gaps on either side of the grip.

Kiana drops sprint at attack start. Imbued combo redirects now respect movement
unless the aim stick or lab is specifying a direction. The current strike stays
locked. Enemy melee sparks rotate around their bright cores at the near side
of the hurtbox. The practice scarecrow inherits a low slime hurtbox, so a hit
can appear low on its body. The earlier capture data below describes the
original Guardian Sword pass. No sprites, damage values or save fields changed.

## Play

Aim with movement and tap the usual attack button. The swing locks its heading.
Change direction before the next buffered strike to redirect the backhand or
finisher. Hold attack for the charge, watch for the bright tip and listen for
the ready sound. Release for a spin or dodge to cancel. A full-health finisher
still launches its existing wave. Lose a little health to isolate the steel arc.

For inspection, pause in Willowbrook, select To Arena, then pause and open
Arena Tools → Spell Laboratory outside a trial. The second row selects a mode.
Choose Steel slash 1, Steel slash 2, Steel finisher, Steel combo or Steel spin.
The Imbued equivalents use the recipe in the first row. Steel clears the current
practice infusion and ignores the recipe. Spin previews start at release.
Use normal controls to inspect the charge. Choose Once or 8 directions for
steel. The recipe cycles apply to imbued attacks.

Enable Damage areas to see the measured grip in cyan, blade tip in gold,
and the live collision polygons in amber. Hitboxes also shows hurtboxes.
The frame counter shows simulation ticks, LIVE during contact and the
first registered hit tick. F6 pauses, F7 steps and F8 returns to the lab.
Practice settings stay in the Training Ground.

## Implementation and boundaries

- game/scripts/player/kiana.gd shares the eight authored body clips per attack,
  holds the initial spin pose during charge, locks aim per swing and discards
  interrupted blades. The standard opening strike and finisher advance to
  the extended pose at contact. Magic clips retain their authored playback.
  The input sector retains the previous heading for about 2.6 extra degrees
  at an analog boundary. Movement, shield and bow controls remain available.
- scripts/sword_anchors.py extracts grip and tip tracks from the original
  T3_FFF_sword metadata. Run `python scripts/sword_anchors.py PATH_TO_OUTER_ZIP`
  from the repository root to regenerate game/scripts/player/sword_anchors.gd.
  The existing character sprites already contain the sword. Some diagonal
  poses share body pixels. The heading determines the contact arc.
- game/scripts/vfx/sword_steel.gd and game/assets/vfx/shaders/sword_steel.gdshader
  shade the existing swipe with progressively stronger silver highlights and
  split the spin into rear and front halves. Existing hit sounds, hit-stop,
  sparks and heavy shake stay on the original contact path. The finisher adds
  dust. No new character art, sound assets, scenes or project settings.
- game/scripts/core/effect_hitbox.gd keeps the traced outer reach and bridges
  the gap near the hand with a small polygon, making point-blank hits more
  forgiving. Physical masks now follow the intended 4/4/5/10 active ticks
  for both sword types. The earlier 30 Hz masks lasted into recovery.
  Floor rays block damage through solid walls and push blocks. A solid
  destructible can still be hit directly. The painted trail can overlap a
  wall even when the hit is blocked. Damage, knockback, recovery, combo
  windows and full-health wave eligibility remain unchanged.
- game/scripts/vfx/weapon_aura.gd retains the overlay during an already
  infused contact if the timer expires. Expiry during windup restores steel.
- game/scripts/systems/spell_lab.gd extends the existing arena-only inspector.
  game/tools/guardian_sword_test.gd, game/tools/spell_lab_test.gd and
  game/tools/qa/run_suites.py cover gameplay and inspection. New Godot
  scripts and the shader include their .uid sidecars. DECISIONS.md,
  PRODUCTION.md, docs/history/handoffs.md and studio/USAGE.md record the pass.

## Evidence and limits

The sandbox covers Willowbrook and Training Ground. The 988-case matrix includes
all 38 imbued finishers in all eight headings. Dedicated checks cover the
standard combo, spin, close and multiple targets, divided lanes, waves, props,
redirection, dodge, damage interruption and infusion expiry. Additional arena
probes cut a bush from each direction and finished a combo after a slime died.
The full gallery sequences pair standard and Inferno input across all eight
headings. Individual before/after strikes use the same requested aim, including
a cardinal fallback for the original diagonal attempts. The original delivery,
previous spell art and unmodified gameplay captures are retained locally.

The Art Lead reviewed pose anchors and rendered contacts. Independent QA
used keyboard and simulated pad events, traveled during startup and charge,
checked the inspector and reloaded a sandbox save. Physical pad, touch,
audio listening, every manual animation frame and non-sandbox content
remain unverified. No PixelLab credits were used.

### Test results

All 23 registered sandbox suites passed across the complete Windows run and
targeted reruns. The village suite caught a ray ending in the hay cart next to
the straw post. Aligning the ray to the floor collision center, three pixels
above the sprite origin, restored that hit while keeping the wall checks green.
The spin screenshot test requires a renderer. An exploratory headless attempt
timed out and both rendered passes succeeded. Art lint and design rules passed.

Local release and debug Web exports each contain a 167,558,888-byte PCK.
Independent Edge runs had no reported game console problems. Accelerated
exploration averaged 174.2 FPS in both builds and debug combat averaged
174.5. Software rendering reached 50.8 FPS in release and 50.0 in debug
exploration, exactly at the minimum in debug. Software combat averaged
53.8 FPS. Three frames exceeded 33 ms and the slowest took 51.4 ms.

### Native frame intervals

Windows, Godot 4.8 compatibility renderer, RTX 5080, fixed 60 Hz simulation.
Each sample covers 720 rendered frames with mixed moving practice enemies.
These are elapsed frame intervals while the native suite was also running.
They include interruptions, cold resources and scheduling effects.

| Window | Foes | Median ms | p95 ms | Worst ms | Frames above 16.67 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 480 × 270 | 5 | 5.75 | 6.15 | 29.98 | 1 |
| 480 × 270 | 20 | 5.74 | 6.20 | 47.80 | 2 |
| 480 × 270 | 20 repeat | 5.75 | 5.96 | 9.85 | 0 |
| 960 × 540 | 5 | 5.75 | 6.50 | 37.56 | 3 |
| 960 × 540 | 20 | 5.75 | 5.93 | 10.44 | 0 |
| 960 × 540 | 20 repeat | 5.74 | 6.01 | 12.10 | 0 |

Peak engine static memory reached 76 MiB. After both stress cycles it returned
to 74 MiB with 72–74 MiB of textures. The separate simultaneous magic stress
test with 20 foes measured 5.95 ms median and 36.31 ms p95.

**Next priority** — Compare cold and warm runs after preloading the common
steel and impact effects at arena entry. This would add some loading work
up front and could reduce the occasional first-fight hitch.
