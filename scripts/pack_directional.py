"""Compile the Elemental Mayhem directional delivery. Python 3.11+, Pillow.

python scripts/pack_directional.py DELIVERY.zip --report <external directory>/inventory.json
Add --keys F FFF III LLL EEE WWW FFE ILL for the pilot. Only the supplied
archive is read. No archive paths become filesystem paths or executable code.
"""
import argparse
import collections
import concurrent.futures
import csv
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import time
from zipfile import ZipFile

from PIL import Image

ROOT = 'Elemental_Mayhem_Directional/'
LIMIT = 2048
DEFAULT = Path(__file__).resolve().parents[1] / 'game/assets/vfx/mayhem/directional'


def check(ok, *message):
    if not ok:
        raise ValueError(message)


def contents(z):
    names = set()
    for entry in z.infolist():
        n = entry.filename
        check(not PurePosixPath(n).is_absolute() and '..' not in n.split('/')
              and ':' not in n and '\\' not in n and n not in names, n)
        check(entry.file_size < 128 * 1024**2, n)
        names.add(n)
    return names


def inner(z, name):
    return ZipFile(io.BytesIO(z.read(ROOT + name + '.zip')))


def verify_fire(z):
    with inner(z, 'T1_F') as extra, inner(z, 'T1_F_forward') as canonical:
        base = ROOT + 'spells/'
        check({base + n for n in contents(extra)} == contents(canonical), 'Fire inventory')
        sha = hashlib.sha256()
        for n in sorted(extra.namelist()):
            buf = extra.read(n)
            check(buf == canonical.read(base + n), 'conflicting Fire file', n)
            sha.update(buf)
        return {'duplicate_files': len(extra.namelist()), 'identical_sha256': sha.hexdigest()}


def arrange(images, target, label):
    # Height-ordered shelves with one transparent texel on all sides.
    order = sorted(images.values(), key=lambda item: (-item[0].height, -item[0].width))
    pages = []
    x = y = row = 0
    for tile, rect in order:
        w, h = tile.width + 2, tile.height + 2
        check(max(w, h) <= LIMIT, label)
        if x + w > LIMIT:
            x, y, row = 0, y + row, 0
        if not pages or y + h > LIMIT:
            pages.append([])
            x = y = row = 0
        rect.extend([label + '_' + str(len(pages) - 1), x + 1, y + 1, w - 2, h - 2])
        pages[-1].append((tile, x + 1, y + 1))
        x += w
        row = max(row, h)
    stats = []
    for i, layout in enumerate(pages):
        width = max(x + t.width + 1 for t, x, y in layout)
        height = max(y + t.height + 1 for t, x, y in layout)
        sheet = Image.new('RGBA', (width, height))
        for tile, x, y in layout:
            sheet.paste(tile, (x, y))
        filename = target / f'{label}_{i}.png'
        sheet.save(filename, compress_level=3)
        stats.append([filename.name, width, height, filename.stat().st_size])
    return stats


def pack(args):
    source, name, target, planned, event_index = args
    if name == 'reactions':
        base = 'reactions/'
        label = name
    else:
        tier, key, mode = name.split('_')
        base = f'spells/{tier}_{key}/{mode}/'
        label = key + '_' + mode
    images, catalog, raw_cache = {}, {}, {}
    scanned, skipped, links = 0, 0, []
    digest = hashlib.sha256()
    with ZipFile(source) as outer, inner(outer, name) as z:
        remaining = contents(z)
        for part, spec in sorted(planned.items()):
            prefix = ROOT + part + '/'
            path = prefix + 'metadata.json'
            remaining.remove(path)
            raw = z.read(path)
            digest.update(raw)
            m = json.loads(raw)
            if name != 'reactions':
                check(m['spell_id'] == key and m['mode'] == mode, part, 'identity')
            catalog[part.removeprefix(base)] = m
            canvas = m['canvas']
            size = (canvas['width'], canvas['height'])
            count = m['frame_count']
            times = m['frame_durations_ms']
            check(0 < min(size) and max(size) <= LIMIT and count == spec['frames']
                  and len(times) == count and min(times) > 0
                  and sum(times) == spec['ms'] == m['total_ms'], part, 'timing')
            check(m['origin'] in (m['anchors'] | m.get('anchors_per_frame', {})) and m['pixel_scale'] == 1, part, 'registration')
            for track in m.get('anchors_per_frame', {}).values():
                check(len(track) == count, part, 'anchor track')
            loop = m['loop']
            check(loop['enabled'] == spec['loop'] and m['next_phase'] == spec['next_phase'],
                  part, 'phase data')
            if loop['enabled']:
                check(0 <= loop['start_frame'] <= loop['end_frame_inclusive'] < count, part, 'loop')
            events = []
            for e in m['events']:
                check(0 <= e['frame'] < count and sum(times[:e['frame']]) == e['time_ms'], part, e)
                events.append((e['frame'], e['time_ms'], e['type']))
            check(events == event_index.get(part, []), part, 'events')
            check([layer['id'] for layer in m['layers']] == spec['layers'], part, 'layer order')
            for layer in m['layers']:
                frames = layer['frames'] = []
                for i in range(count):
                    path = prefix + layer['files'] % i
                    remaining.remove(path)
                    png = z.read(path)
                    digest.update(png)
                    scanned += 1
                    file_id = hashlib.sha256(png).digest()
                    if file_id not in raw_cache:
                        with Image.open(io.BytesIO(png)) as im:
                            check(im.size == size and im.mode == 'RGBA', path, im.size, im.mode)
                            box = im.getbbox()
                            result = None
                            if box:
                                tile = im.crop(box)
                                ident = (tile.size, hashlib.sha256(tile.tobytes()).digest())
                                rect = images.setdefault(ident, (tile, []))[1]
                                result = (rect, box[:2])
                            raw_cache[file_id] = (result, size)
                    result, actual = raw_cache[file_id]
                    check(actual == size, path)
                    frame = []
                    frames.append(frame)
                    if result:
                        links.append((frame, *result))
                    else:
                        skipped += 1
        check(not remaining, name, sorted(remaining)[:3])
    pages = arrange(images, target, label)
    for frame, rect, offset in links:
        frame.extend(rect)
        frame.extend(offset)
    f = target / (label + '.json')
    f.write_bytes(json.dumps(catalog, separators=(',', ':'), sort_keys=True).encode())
    return label, dict(files_sha256=digest.hexdigest(), parts=len(catalog), png=scanned,
                       transparent=skipped, unique=len(images), pages=pages, catalog=f.stat().st_size)


def main():
    start = time.monotonic()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--report', required=True, type=Path)
    p.add_argument('--out', default=DEFAULT, type=Path)
    p.add_argument('--keys', nargs='+')
    p.add_argument('--jobs', default=min(10, os.cpu_count() or 2), type=int)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with ZipFile(a.source) as z, inner(z, '00_docs_and_tools') as docs:
        inventory = sorted(contents(z))
        contents(docs)
        fire = verify_fire(z)
        manifest = json.loads(docs.read(ROOT + 'manifest.json'))
        events = json.loads(docs.read(ROOT + 'animation_events.json'))['events']
        coverage = list(csv.DictReader(io.StringIO(docs.read(ROOT + 'coverage_report.csv').decode())))
        check(len(coverage) == 950 and all(c['status'] == 'done' for c in coverage), 'coverage')
        directions = set('N NE E SE S SW W NW'.split())
        refs, expected, reactions = set(), set(), set()
        for animation in manifest['animations']:
            mode, key = animation['mode'], animation['spell_id']
            if mode == 'reaction':
                reactions.add(key)
            else:
                check(set(animation['directions']) == directions, key, mode)
                for angle in (directions if mode != 'area' else {'any'}):
                    expected.add((key, mode, angle))
            for phase in animation['phases'].values():
                refs.update(phase['parts'].values())
            for timeline in animation['example_timeline'].values():
                for clip in timeline['clips']:
                    check(clip['part'] in manifest['parts'], 'timeline', clip)
        check(refs == manifest['parts'].keys(), 'unresolved part paths')
        check(expected == {(c['spell_id'], c['mode'], c['direction']) for c in coverage}, 'csv keys')
        check(len(reactions) == 14, 'reactions')
        notes = json.loads(docs.read(ROOT + 'tools/validation_report.json'))['notes']
        note_types = collections.Counter(n.split(': ')[1].split()[0] for n in notes)
        groups = collections.defaultdict(dict)
        for part, spec in manifest['parts'].items():
            if part.startswith('reactions/'):
                name = 'reactions'
            else:
                check(re.fullmatch(r'spells/T[123]_[FILEW]{1,3}/(area|sword|forward|bow)/.+', part), part)
                name = '_'.join(part.split('/')[1:3])
            groups[name][part] = spec
        if a.keys:
            check(all(re.fullmatch('[FILEW]{1,3}', k) and f'T{len(k)}_{k}_forward' in groups
                      for k in a.keys), 'unknown keys')
        check(len(groups) == 153 and len(manifest['parts']) == 7448, 'inventory')
        expected_files = set(groups) | {'00_docs_and_tools', 'T1_F', 'source'}
        for category, count in [('contact_sheets', 8), ('previews', 70)]:
            expected_files.update(f'{category}_part{i}of{count}' for i in range(1, count+1))
        check(set(inventory) == {ROOT + n + '.zip' for n in expected_files}, 'nested archives')
        index = collections.defaultdict(list)
        for e in events:
            check(e['part'] in manifest['parts'], e)
            index[e['part']].append((e['frame'], e['time_ms'], e['type']))
        tasks = []
        for name, parts in sorted(groups.items()):
            check(ROOT + name + '.zip' in inventory, name)
            if name == 'reactions' or not a.keys or name.split('_')[1] in a.keys:
                tasks.append((a.source, name, a.out, parts, {k: index[k] for k in parts}))
    results = {}
    with concurrent.futures.ProcessPoolExecutor(a.jobs) as executor:
        for label, stats in executor.map(pack, tasks):
            results[label] = stats
            print(label, stats['png'], len(stats['pages']), flush=True)
    total = {k: sum(s[k] for s in results.values()) for k in ('parts', 'png', 'transparent', 'unique', 'catalog')}
    total['atlas_bytes'] = sum(t[3] for s in results.values() for t in s['pages'])
    if not a.keys:
        check(total['png'] == 446285, total)
    print(total)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(dict(seconds=time.monotonic()-start, archives=inventory,
                             fire=fire, reactions=sorted(reactions), validation_notes=note_types,
                             counts=total, results=results), indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
