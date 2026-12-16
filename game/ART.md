# Strive | Art direction for The Legend of Kiana

The Art Lead owns PixelLab and reviews all incoming visuals, including hand edits
and assets supplied by other teams. The Lead Designer decides changes in style.

## Reference lineup

| Kiana v2 | Hilda | Tobi |
| --- | --- | --- |
| ![Kiana](assets/characters/kiana/rotations/south.png) | ![Hilda](assets/characters/npcs/hilda/rotations/south.png) | ![Tobi](assets/characters/npcs/tobi/rotations/south.png) |
| Style and adult scale | Adult NPC | Smaller character |

Use PixelLab **Kiana v2** (`2747829d-ba3f-42ad-8429-956ad6e83f3a`).
The older entry named Kiana is retired. Match the low top-down view, selective
dark outlines, compact shadow shapes and small, crisp highlights. Give each
character a distinct silhouette and palette. Reserve Kiana's costume for her.

## Before generating

1. Check the [asset inventory](STUDIO.md), local files, PixelLab library and
   pending jobs. Reuse an approved asset when it fits. Record job IDs to avoid
   duplicate submissions.
2. Choose a matching in-game example. For humanoids use Kiana v2 as
   `style_character_id` where supported. For other tools use category references
   and compare the result in a scene with Kiana.
3. Check cost against the assigned budget. Review one representative pose,
   tile patch or effect before commissioning a full set. Keep candidates outside
   the game until reviewed. Preserve approved originals.

## Review before integration

| Asset | What to check |
| --- | --- |
| Humanoids | Compare at native size with the lineup. Adult figures are about 44 px tall on 48×48 transparent canvases. Grounded feet reach row 47. Pad shorter characters like Tobi. Check the south portrait in dialogue. |
| Enemies and animation | Compare against Kiana in the encounter. Inspect every requested direction and play each loop. Check consistent scale, foot contact, purposeful movement, readable anticipation, clipping and loop seams. |
| Props and terrain | Compare with local scenery such as the Willowbrook cottage. Align to the 16 px grid, inspect repeated tiles for seams and walk Kiana behind tall props to check overlap. |
| UI and effects | Compare with the HUD and nearby effects at 480×270. Verify text and silhouettes stay legible on light and dark terrain, including during motion. |

Use nearest filtering and integer display scaling. Inspect the asset in Godot
at gameplay scale alongside Kiana. A magnified preview can help diagnose pixels.
If the in-game check is unavailable, mark it **unverified**.

## Handoff

Record the asset path, source or PixelLab ID, comparison screenshot, checks and
verdict on the production task. **Ready** means it passed the relevant checks.
**Revise** includes a specific correction. **Unverified** identifies missing
evidence. The director integrates ready assets and QA checks the playable scene.
