"""Rebuild Kiana's magic-only poses from Claude's source.zip inside the delivery.
Usage: python scripts/import_mayhem_poses.py path/to/delivery.zip (Pillow).
Keeps supplied pixels and registration intact. Reuses identical Kiana v2 frames.
"""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import json

from PIL import Image

GAME = Path(__file__).resolve().parents[1] / "game"
KIANA = GAME / "assets/characters/kiana"
ROOT = KIANA / "directional"
PREFIX = "Elemental_Mayhem_Directional/"
DIRECTIONS = "E SE S SW W NW N NE".split()
RATES = {"cast_charge": 8, "cast_forward": 20, "cast_hold": 6, "cast_area": 18,
         "imbue_sword": 16, "cast_raise": 16}
# Body keyframes from source/spells/FFF_sword.py SPRITE. Slash two is backhand.
HITS = {"slash_1": [0,0,1,1,1,2,2,2,3,3,4,4,5,5],
        "slash_2": [5,4,3,2,2,1,1,1,1,0,0,0,5,5],
        "slash_3": [0,0,1,1,1,1,2,2,2,2,3,3,3,4,4,4,5,5],
        "spin": [0,0,0,1,1,1,1,1,2,2,2,2,3,3,4,4,5,5,6,6,7,7]}


def build(source, sword):
    known = {}
    refs, clips = {}, []
    for path in sorted((KIANA / "animations").glob("*/*/*.png")):
        im = Image.open(path).convert("RGBA")
        if im.size == (68, 68):
            known.setdefault(im.tobytes(), path)

    def texture(action, direction, i):
        tail = f"{action}/{direction}/frame_{i:03}.png"
        raw = source.read(PREFIX + "source/kiana/" + tail)
        img = Image.open(BytesIO(raw)).convert("RGBA")
        if img.size != (68, 68) or not img.getcolors(129) or any(img.getchannel("A").histogram()[1:255]):
            raise ValueError(f"Check Kiana registration, palette or alpha in {tail}")
        pixels = img.tobytes()
        if pixels not in known:
            path = ROOT / tail
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            known[pixels] = path
        return refs.setdefault(known[pixels], len(refs) + 1)

    for direction in DIRECTIONS:
        for name in [*RATES, *HITS, "bow"]:
            action = name
            fps = 1000
            if name in HITS:
                action = "spin" if name == "spin" else "attack"
                meta = PREFIX + f"spells/T3_FFF/sword/{direction}/{name}/metadata.json"
                durations = json.loads(sword.read(meta))["frame_durations_ms"]
                seq = zip(HITS[name], durations, strict=True)
            elif name == "bow":
                # Hold frame 5 until BOW_RELEASE, then show the unstrung pose.
                seq = zip([0, 1, 5, 1], [60, 60, 80, 160])
            else:
                fps = RATES[name]
                count = sum(p.startswith(PREFIX + f"source/kiana/{action}/{direction}/") and p.endswith(".png")
                            for p in source.namelist())
                if not count:
                    raise ValueError(f"No {action}/{direction} frames")
                seq = ((i, 1) for i in range(count))
            frames = []
            for i, duration in seq:
                rid = texture(action, direction, i)
                frames.append(f'{{"duration": {duration}.0, "texture": ExtResource("{rid}")}}')
            loop = int(name in {"cast_hold", "cast_charge"})
            clips.append('{"frames": [\n' + ',\n'.join(frames) +
                         f'\n], "loop": {loop}, "name": &"magic_{name}_{direction}", "speed": {fps}.0}}')
    header = ['[gd_resource type="SpriteFrames" format=3]', '']
    for path, rid in refs.items():
        res = path.relative_to(GAME).as_posix()
        header.append(f'[ext_resource type="Texture2D" path="res://{res}" id="{rid}"]')
    text = '\n'.join(header) + '\n\n[resource]\nanimations = [\n' + ',\n'.join(clips) + '\n]\n'
    (ROOT / 'magic_poses.tres').write_text(text, encoding='utf-8', newline='\n')
    print(f"{len(clips)} clips, {len(refs)} textures, {sum(ROOT in p.parents for p in refs)} supplied")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with ZipFile(args.archive) as z, ZipFile(BytesIO(z.read(PREFIX + 'source.zip'))) as art, \
            ZipFile(BytesIO(z.read(PREFIX + 'T3_FFF_sword.zip'))) as fx:
        build(art, fx)
