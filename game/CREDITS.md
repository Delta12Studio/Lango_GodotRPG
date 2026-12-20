# Credits

- Character, enemy, tile and prop art: generated with PixelLab (pixellab.ai) for this project
  (including Kiana's shield/bow animations and the item art in `assets/items/`, the cracked rock and stone eye,
  the Willowbrook villagers in `assets/characters/npcs/`, the village buildings and props in `assets/props/village/`
  and the Sunscar Desert tiles and props in `assets/props/desert/`).
- Visual effects: **pixelfx** by Patch, https://pixelfx.io / https://github.com/patch-gg/pixelfx —
  MIT License, Copyright (c) 2026 Patch, Copyright (c) 2026 Hugo Duprez. Includes work adapted
  from Hugo Duprez's Sprite Fusion pixel art VFX and from Hollow Crown (rehan-remade), both MIT.
  Full license and notices: `assets/vfx/pixelfx/LICENSE`, `assets/vfx/pixelfx/NOTICE.md`.
  `spin-slash-kiana` (the charged spin attack) is pixelfx spin-slash remapped onto Kiana's hit ring
  and recoloured by `tools/make_spin_from_pixelfx.py`; MIT notice applies. The element magic effects in
  `assets/vfx/pixelfx/element/` are rendered with the pixelfx library from our own effect code
  (`tools/vfx/kiana/`, built on pixelfx's core and effect libraries); MIT notice applies.
  Sheets used (unmodified, from https://pixelfx.io/effects/): arrow, blunt-hit, brazier, campfire, candle,
  chest-open, coin-spin, collect-burst, crit-hit, dirt-explosion, divine-shield, double-slash, exclamation,
  fireball, heart-lost, heart-pickup, hit-flash, hit-spark, key-glint, leaf-storm, level-up, lightning-strike,
  magic-missile, mana-burst, parry, poison-cloud, poof, quest-complete, ripples, shield-block, small-explosion,
  smoke-bomb, spell-charge, spin-slash, splash, stunned, sword-slash, thorns, torch, vine-whip,
  and for element magic: boulder, burning, chain-lightning, earth-spike, electrified, fire-ring,
  frost-breath, frost-nova, frozen, geyser, ice-lance, ice-shatter, ice-spikes, magic-circle-cast,
  meteor, quake, thunderclap, water-jet, wave-crash, zap-hit.
- Arena ground pools (`assets/vfx/mayhem/ground.png`): generated with PixelLab for this project. The
  water tile comes from `assets/tiles/pixellab/water_grass.png`.
- Element icons (`assets/ui/elements/`): generated with PixelLab for this project.
- Weather and particle textures (`assets/vfx/particles/`), Kiana sword effects (`assets/vfx/kiana/`,
  `tools/make_kiana_vfx.py`), flash shader: made for this project.
- UI fonts: **Kiana Clean 12** (body) and **Kiana Round 16** (titles), made for this project
  with PixelLab `create_font`; `tools/make_ui_fonts.py` adds the < > ~ and » glyphs.
- UI art (hearts, Glimmer, keys, item icons, touch buttons): drawn for this project
  by `tools/make_ui_art.py`. Minimal panels and button states: `tools/make_minimal_ui_art.py`,
  after the PixelLab UI kit "kiana_ui_minimal_kit". World map illustration (`assets/ui/map/`):
  PixelLab `create_image_pixen`.
- Music and sound effects: composed and synthesised for this project in code
  (`tools/make_music.py`, `tools/make_sfx.py`, `tools/audio_synth.py`); no samples or third-party
  recordings. Released as **CC0 1.0** (public domain dedication),
  https://creativecommons.org/publicdomain/zero/1.0/
  Tracks (`assets/audio/music/`): title, forest (Whisperwood), shrine (Mossroot Shrine), village,
  desert (Dunegate Pass), boss (Gorrak the Goblin Chief). 69 sound effects in `assets/audio/sfx/`.
- Monster designs: the 8 enemies and 4 bosses in `assets/characters/enemies/fury/`,
  `scenes/enemies/fury/` and `scripts/enemies/fury/` are remakes of the enemies and bosses of
  **fury-survivors** (https://github.com/FouLu22/fury-survivors), MIT License,
  Copyright (c) 2026 Leinstay. Only their looks and attacks were used as a design reference:
  no image, sound or code was copied. The sprites were made new in PixelLab in this game's style,
  the attack patterns were rewritten for this game's combat, and the Succubus is renamed Dusk Imp.
  Full licence text: `assets/characters/enemies/fury/LICENSE-fury-survivors.txt`.
- Engine: Godot Engine (MIT), https://godotengine.org/license
