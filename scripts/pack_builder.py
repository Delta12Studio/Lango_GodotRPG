"""Put effects drawn by the Elemental Mayhem builder into the game. Python 3.11+, Pillow.

python scripts/pack_builder.py reactions/leaf_burst        a new effect: catalog leaf_burst
python scripts/pack_builder.py spells/T3_FFF/sword --replace    one mode of a spell: catalog FFF_sword

The names are folders the builder wrote (game/tools/vfx/elemental_mayhem). Each becomes one
JSON catalog and its atlas pages, in the format of scripts/pack_directional.py, which
DirectionalPart plays: DirectionalPart.play(parent, at, "leaf_burst", "", "loop").
An existing catalog is only overwritten with --replace, and then all its parts must be drawn.
The 14 delivered reactions share the catalog "reactions"; a redrawn one gets a catalog of its own.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from PIL import Image

from pack_directional import DEFAULT, arrange, check

BUILDER = Path(__file__).resolve().parents[1] / 'game/tools/vfx/elemental_mayhem'


def label_of(name):
    spell = re.fullmatch(r'spells/T[123]_([FILEW]{1,3})/(forward|area|sword|bow)', name)
    if spell:
        return '_'.join(spell.groups())
    effect = re.fullmatch(r'reactions/([a-z0-9_]+)', name)
    check(effect and effect[1] != 'reactions', name, 'use spells/T<tier>_<KEY>/<mode> or reactions/<name>')
    return effect[1]


def read_part(folder, images, links):
    m = json.loads((folder / 'metadata.json').read_text(encoding='utf8'))
    size = (m['canvas']['width'], m['canvas']['height'])
    count = m['frame_count']
    check(len(m['frame_durations_ms']) == count, folder, 'timing')
    check(m['origin'] in m['anchors'] | m['anchors_per_frame'], folder, 'origin is not an anchor')
    check(not m['loop']['enabled'] or m.get('seam_test') == 'pass', folder, 'the loop has a seam')
    for layer in m['layers']:
        layer['frames'] = []
        for i in range(count):
            with Image.open(folder / (layer['files'] % i)) as im:
                check(im.size == size and im.mode == 'RGBA', folder, layer['id'], i, im.size, im.mode)
                box = im.getbbox()
                frame = []
                layer['frames'].append(frame)
                if box:
                    tile = im.crop(box)
                    ident = (tile.size, hashlib.sha256(tile.tobytes()).digest())
                    links.append((frame, images.setdefault(ident, (tile, []))[1], box[:2]))
    return m


def pack(name, out, replace):
    label = label_of(name)
    base = BUILDER / name
    folders = sorted(p.parent for p in base.rglob('metadata.json'))
    check(folders, base, 'nothing drawn yet: run build.py first')
    target = out / (label + '.json')
    images, links = {}, []
    catalog = {p.relative_to(base).as_posix(): read_part(p, images, links) for p in folders}
    if target.exists():
        check(replace, target.name, 'exists: pass --replace to overwrite it')
        missing = json.loads(target.read_text(encoding='utf8')).keys() - catalog.keys()
        check(not missing, name, 'not drawn yet, the game needs them:', sorted(missing)[:5])
    old = {p for p in out.glob(label + '_*.png') if re.fullmatch(r'\d+', p.stem.removeprefix(label + '_'))}
    pages = arrange(images, out, label)
    for frame, rect, offset in links:
        frame.extend([*rect, *offset])
    target.write_bytes(json.dumps(catalog, separators=(',', ':'), sort_keys=True).encode())
    for stale in old - {out / p[0] for p in pages}:
        stale.unlink()
        stale.with_name(stale.name + '.import').unlink(missing_ok=True)
    print(f'{label}: {len(catalog)} parts, {len(images)} tiles, {len(pages)} page(s) in {out}')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('names', nargs='+')
    p.add_argument('--replace', action='store_true')
    p.add_argument('--out', default=DEFAULT, type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for name in a.names:
        try:
            pack(name.strip('/'), a.out, a.replace)
        except ValueError as e:
            raise SystemExit('Not packed: ' + ' '.join(map(str, e.args[0] if isinstance(e.args[0], tuple) else e.args)))


if __name__ == '__main__':
    main()
