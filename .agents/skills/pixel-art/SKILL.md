---
name: pixel-art
description: "Plan PixelLab generation, reuse or review of Strive visual assets against Kiana v2."
---

Goal: every new or changed visual matches Kiana v2 and the existing tiles, and costs no more
PixelLab units than it needs. Effects are not made here: use the vfx skill. The rule, measured reference and review table are in game/ART.md.

- Reuse before generating: check game/STUDIO.md's PixelLab inventory, the local art, the PixelLab
  library and pending jobs. A review-only task spends nothing.
- Use Kiana v2 (2747829d-ba3f-42ad-8429-956ad6e83f3a) or an approved in-game sprite or tile as the
  style reference. Try one sample at native size before a full set, and keep candidates outside
  game/ until they pass review.
- Save each job ID before polling, and reconcile uncertain jobs before retrying, so nothing is paid
  for twice. Stay within the task's allowance; ask before going over it.
- Run `python3 game/tools/qa/art_lint.py <files>` (alpha, palette, size), then compare side by side
  with Kiana in a 480x270 in-game capture: grounding, occlusion, outlines, animation loops.
- Report the verdict (ready, revise or unverified), file paths, PixelLab IDs and units used.
