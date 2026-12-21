# Elemental Mayhem builder

Draws the directional spell set for The Legend of Kiana from code: 38 spells in 4 modes (forward, area, sword, bow) and 14 reactions. It only draws the pictures and their timing data. It contains no Godot code.

## Set up (once)

You need Python 3.12 or newer, on Windows, Linux or macOS. Open a terminal in this folder:

```
python -m pip install -r requirements.txt
```

## Draw

| Command | What it does |
|---|---|
| `python build.py` | shows the help and the list of spells |
| `python build.py FFF` | draws one spell in all four modes |
| `python build.py FFF sword` | draws one spell in one mode |
| `python build.py combustion` | draws one reaction |
| `python build.py all` | draws everything (takes hours) |
| `python build.py check` | checks everything that has been drawn |

A spell's name is its combination of elements: F fire, I ice, L lightning, E earth, W water.

New folders appear next to `build.py`:

- `spells/` and `reactions/`: the game files (transparent PNG frames and `metadata.json`)
- `previews/`: GIFs in all 8 directions, and `gallery.html`
- `contact_sheets/`: one overview picture per animation
- `manifest.json`, `animation_events.json`, `coverage_report.csv`: lists of what has been drawn

Drawing the same spell again overwrites its files.

## Speed

Three pictures are drawn at a time, at the lowest priority. For more, set `JOBS` first; in PowerShell: `$env:JOBS = 6`. The computer never draws more than 6 at once; that limit is `MAX` in `source/lib/slot.py`.

## Change a spell

- `source/spells/`: one script per spell. `FFF.py` holds forward and area, `FFF_sword.py` the sword, `FFF_bow.py` the bow. Many scripts share code with others, so a change in one can alter several spells.
- `source/lib/`: the shared drawing code (flames, water, ice, rock, lightning, colours, directions).
- `source/GUIDE_DIRECTIONAL.md`, `GUIDE_AREA.md`, `GUIDE_WEAPONS.md`: the drawing rules.
- `integration_notes.md`: how the game should play the files.

## Add a new effect

1. Copy the script in `source/spells/` that is closest to what you want: `wet_loop.py` or `burn_loop.py` for something on a character, `FFF.py` for a cast, `FFF_sword.py` for a blade, `III_bow.py` for an arrow, `L.py` for a bolt. A lower-case file name is an effect of its own, drawn into `reactions/<name>`.
2. Follow the `GUIDE_*.md` rules and look at it with `look.py` while drawing (in `source/`, usage in `source/look.py`), then run `python build.py <name>` and check the contact sheet and GIF next to Kiana.
3. From the repository root, `python scripts/pack_builder.py reactions/<name>` puts it into the game. `DirectionalPart` plays it.

## Animate a character or an enemy

`source/animate.py` makes new animations out of the sprites a character already has in the game. In `source/`:

```
python -X utf8 animate.py wolf_howl            draws it
python -X utf8 animate.py wolf_howl install    also copies the frames into the game
```

Results go to `characters/`, `contact_sheets/` and `previews/`. The two scripts in `source/characters/` are worked examples: a wolf howl (parts turned at the joints) and a victory salute for Kiana (an arm from another action and a hand-drawn blade). `source/lib/puppet.py` explains the parts. It cannot invent a figure that has no sprite.

## In this repository

This is the Lead Designer's builder (delivered 2026-12-21). Changed since the delivery: `source/lib/slot.py` also runs on Linux and macOS, `tools/build_gallery.py` prints one line instead of one per undrawn animation, and this file. Added: `source/animate.py`, `source/lib/puppet.py` and `source/characters/`. Everything it draws is ignored by git.

`source/kiana/` and `source/enemies/` hold sprites from the game. The previews show them, and some scripts use her outline to keep effects off her. They are never drawn into the spell files.

The gallery's comparison with the old side-view GIFs is empty here, because those GIFs are not part of the builder.
