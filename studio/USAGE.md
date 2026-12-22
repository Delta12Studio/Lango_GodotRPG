# Resource log

Record one row per pass. Track PixelLab generation units separately from Codex.
Use measured usage only. Unknown costs stay unknown. Keep pending jobs against
the pass allowance until their status is known.

| Pass | Specialists used | PixelLab allowance | Units used | Codex usage | Evidence |
| --- | --- | --- | --- | --- | --- |
| Visual Rebirth II · The Conjured Arsenal | Art, Engineering, World, World Logic, QA | 0 | 0 | Unmeasured | [Playtest guide](../docs/conjured-arsenal.md) |
| Arena First · Visual Rebirth | Art, Engineering, World, World Logic, QA | 0 | 0 | Unmeasured | [Version C](../docs/visual-rebirth.md) |
| Kiana animation polish | Art, Engineering, World, World Logic, QA | 0 | 0 | Unmeasured | [Pose review](../docs/animation-polish.md) |
| Guardian Sword contact polish | Art, World Logic, QA | 0 | 0 | Unmeasured | [Frame rate and contact checks](../docs/guardian-sword.md) |
| Guardian Sword | Engineering, Art, World Logic, World, QA | 0 | 0 | Unmeasured | [Sword playback and tests](../docs/guardian-sword.md) |
| Directional VFX | Engineering, Art, World Logic, World, QA | 0 | 0 | Unmeasured | [Integration and QA](../docs/directional-vfx.md) |
| Magic Polish & Identity | Art, Engineering, World Logic, World, QA | 0 | 0 | Unmeasured | [988 cases, native and Web checks](../docs/magic-polish.md) |
| Elemental Mayhem worldwide | Art, Engineering, World Logic, QA | 0 | 0 | Unmeasured | 305 supplied layers packed into 114 atlases, eight-direction checks, native and web runs |
| Willowbrook 1 | Art, World, QA | Unrecorded | 30 | Unmeasured | Object IDs on the production board |
| Studio 2.0 setup | Director only | 0 | 0 | Unmeasured | Skill and installation checks |
| Spellblade starter spells | Art, Engineering, UI, QA | 0 | 0 | Unmeasured | Local PixelFX sheets, magic_test.gd and native-size captures |
| Spell VFX revision | Art, Engineering, QA | 0 | 0 | Unmeasured | Three free PixelFX downloads and verified Divine Shield, rendered magic tests |
| Spell movement and impact | Art | 0 | 0 | Unmeasured | Reused PixelFX sheets, eight-direction captures and shield contact test |
| World Logic setup | World Logic | 0 | 0 | Unmeasured | Read-only overworld placement review |
| Native roster documentation | Director only | 0 | 0 | Unmeasured | Checked the five native definitions against the charter and handbook |
| Living World first pass | Art, Engineering, World, World Logic, QA | 0 | 0 | Unmeasured | Existing art, rendered route and shrine tests, isolated save checks |
| Combat and arena fixes | Art, Engineering, World, QA | 0 | 0 | Unmeasured | Existing sprites, native-size captures and 20 isolated Godot tests |
| Guardian Arsenal infusions | Art, QA | 0 | 0 | Unmeasured | Reused weapon and effect sheets, reviewed native-size HUD and combat captures |
| Elemental Mayhem ground pools | Art, Engineering, QA | 10 | 7 | Unmeasured | Two 1-unit tilesets used (lava and scorch 8b226980, ice and mud a6984a72), five rejected 1-unit samples, native-size captures |

For a new art pass record the allowance before submission. Estimate it from
the requested deliverables and current tool quotes. Start with one representative
sample and reserve the rest for approved variants. Review-only tasks use zero.
Revisit scope before exceeding the allowance. Treat a user spending cap as binding.

Compare similar completed tasks by actual usage, rework and test outcomes.
Record model and elapsed time when available. Parallel work can reduce elapsed
time while increasing usage. Leave percentage savings unset until measured.
