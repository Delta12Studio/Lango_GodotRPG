# Kiana animation polish

## Playtest

In Willowbrook, walk and run through a turn, then stop. Kiana should have empty
hands. Hold attack through recovery, keep the heading and move forward, sideways
and backward. The charge should stay aimed, with the boots stepping in time
with travel. Stop against a wall. Release for a spin or dodge to interrupt.

In the Training Ground equip the bow. Queue three Fire elements and imbue.
The flame should appear at the bow during the pose, disappear while the
infusion is stored, then follow the next draw and shot. Try an adjacent target
and a wall. Repeat with no infusion. Ordinary arrows now use eight-way facing.
The shot still releases at 0.20 seconds and recovers at 0.36 seconds.

Open **Arena Tools → Spell Laboratory → Animation Inspector** to compare idle
and a selected pose. F6 toggles playback and F7 steps forward. Green marks
the feet, cyan the grip and gold the tip. Use **Inspect live actions** to see
movement and state during combat. The preview copies the player library and
never advances the player's combat clock.

## What changed

- Charge used to pause the first spin frame even during travel. Eight cached
  walk clips combine the held torso with existing boots. Every four pixels
  of actual displacement advances a step. Backpedalling reverses the cycle.
  Walk and run keep their stride phase through turns.
- The old bow infusion could replay its charge indefinitely in empty space.
  The aura now follows the visible pose. A six-frame sequence reuses nock
  and draw without showing a release. The projectile art settles onto the
  collision line over 48 pixels. The collider retains its original start.
- Kiana's private library masks baked blades in non-sword frames. Recheck
  the masks in `kiana_equipment.gd` if a source changes, especially the
  48-pixel diagonal idle frames and 68-pixel cast poses.
- `weapon_poses.gd` picks existing right-hand exposures and
  `sword_steel.gd` uses the matching grip and tip. Hit polygons and spell
  sheets keep their eight directional tracks. The source PNGs are unchanged.
- `held_flame.gd` fits infused swings to those poses. Each frame takes the art
  on the blade (layers `cast` and `cast_back`) from the heading whose pose is
  on screen. The held charge wears the first spin frames, which share its pose.
  The swing arc, sparks, timing and hits stay with the heading Kiana faces.

## Limits and verification

The three southerly headings share frontal sword poses. The three northerly
headings share rear poses. From the front the blade points toward the viewer
and is short. Side views can hide the wrist. The anchor checks verify screen
position, not the anatomy under overlapping pixels. If separate silhouettes
are needed, request four diagonal, right-handed Kiana v2 sets, 68 × 68,
feet at (34, 56), including a planted hold, eight steps, slash sequences
of 14, 14 and 18 exposures and a 22-exposure spin. Preserve the existing
windup and contact times. Recheck the grip and tip on every frame.

The sandbox runner includes `animation_consistency` for poses, boot changes,
backsteps, heading, blade anchors, bow sources and interruptions. Run it
alongside `guardian_sword`, `spin_run`, `spell_lab` and `spell_matrix`.
The matrix covers 38 recipes in eight directions for each weapon. These
are automated checks. The visual comparison uses a representative fire imbue.

## Local results

Godot 4.8 passed all 24 sandbox suites across split runs. The new suite
reported 628 checks. Its initial success message put the count after PASS,
so the runner rejected the line. Moving the count to its own line made the
rerun report correctly. Art lint, design rules, import and startup passed.
The checks ran individually on Windows because Bash was unavailable.

Independent QA passed 52 native checks using keyboard and simulated pad
inputs. Debug and release Web exports passed hardware and software tests.
The hardware fight was Footwork at 174.5 FPS. The software fight was The Pack
at 50.5 FPS with three frames over 33 ms. The two trials differ in workload.

Native stress runs at 480 × 270 and 960 × 540 used five targets followed by
two waves of twenty. The 95th percentile stayed below 11 ms. The first
twenty-target wave peaked near 40 ms on both runs. CPU memory returned to
75 MiB and texture memory plateaued at 79–80 MiB across repeated waves.
