# Visual Rebirth II · The Conjured Arsenal

The Mage starts each Arena run unarmed. Hold **Space** or **RT**, tap one element, tap **H** or **LT**, then release the queue. The weapon stays until you replace or dismiss it. Casting spells leaves it equipped. An empty queue plus Imbue dismisses it. A multi-element queue is for spells only.

| Weapon | Key | Pad | Damage per tap | Reach | Charge | Release |
|---|---|---|---|---|---|---|
| Inferno Greatsword | L | B | 3 / 3 / 5 | 48–52 | 0.55 s | Eruption, 7 damage along a line |
| Glacial Spear | O | RB | 2 / 2 / 3 | 54–62 | 0.45 s | Glacial Impalement, 5 damage and chill |
| Storm Daggers | I | Y | 1 / 1 / 2 / 2 | 34–38 | 0.32 s | Thunderstep, 5 damage along the dash path |
| Titan Hammer | K | A | 3 / 3 / 4 | 46–48 | 0.62 s | Seismic Rupture, 6 damage within 78 units |
| Tidal Bow | J | X | 2 / 2 / 3 | 230 | 0.46 s | Tidal Surge, 5 on impact and 3 to other targets in the wave |

These are base values before status, armor, reaction and difficulty modifiers. Range is in world units. Hold attack through the opening swing, then release when the top-right charge bar fills. The charge times above start after the first attack. Strike with **J** or **Z** on keyboard and **A** on a pad. **K** or **B** dodges. Holding **B** continues into a sprint. Use **Shift** to run on keyboard.

## What to try

1. Press **M** or **Back** and select Enemies. Spawn a group of five. To isolate one interaction, freeze enemy AI and use the Character tab to prime current targets.
2. Press **Space + J** and release to soak a target. Queue **O** and release to freeze it. Conjure the hammer with **Space + K + H**, release Space and strike. Look for Shatter.
3. Switch immediately after landing a melee hit. A perfect switch grants one extra point on the next attack within 1.25 seconds. The lockout is 1.5 seconds. The plus on the weapon card indicates the bonus.
4. While wielding the bow, queue Lightning, tap **U** or **LB** twice, then release. Haste should activate and the bow should stay equipped. One tap casts around the Mage. Use **N** or **R3** to clear the queue.
5. Compare charge strafing with the greatsword and the bow in all eight directions. Try a dodge during charge and a switch after contact. Note any input that feels delayed and the direction you were facing.

See the [38 recipes and elemental reactions](arena-elements.md). The bow does not consume arrows. It restores health only on eligible living targets. The five weapons require no mana or durability.

## Inspecting

The Magic tab opens Combat Lab. Pick a single element for weapon actions. Twin finisher needs Lightning. The spell modes support all 38 recipes. F6 pauses, F7 steps and F8 reopens the lab. Combat metrics include the last and peak damage, attack duration, switch delay, status damage, healing, prevention and control. Strike count includes misses.

In the Animation Inspector, use Layer for onion skin, idle reference, body only, weapon only or hidden trails. The guide marks feet, weapon hand sockets and the central contact frame. Live damage areas use Combat Lab. Original animation clips remain available as references.

## Implementation and review

The gameplay definitions are in `scripts/player/conjured_arsenal.gd` under `game/`. The builder sources are `characters/rebirth.py`, `arsenal.py` and `beasts.py` in `game/tools/vfx/elemental_mayhem/source/`. Regenerate the weapon sheets and weapon_grips.json together. Each shape has 32 projected angles and four material frames. Summoning effects are drawn at the pose sockets.

This local pass covers the five single-element weapons. It uses existing custom directional spell and reaction artwork with upgraded sigils, weapon effects and combat timing. The slime, wolf, boar and target dummies received a detail pass. The remaining enemies use existing art. Some north-facing grips hide behind the ponytail, and the opening run and sprint silhouettes are similar. The inspector compares against idle, with socket guides rather than a complete skeleton. Physical controller, phone, audio mix and prolonged play still need hands-on review.
