"""Writes manifest.json, animation_events.json and coverage_report.csv from what is really exported.
python -X utf8 tools/build_manifest.py"""
import sys, os, json, csv
T = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(T); sys.path.insert(0, T)
from build_gallery import collect
from dirs import DIRS, GODOT, LAYERS
MODES = ('forward', 'area', 'sword', 'bow')


def spells():
    """id -> (name, tier) of all 38 combinations"""
    return {k: (v, len(k)) for k, v in json.load(open(os.path.join(T, 'spell_list.json'), encoding='utf8')).items()}


def main():
    anims, parts, missing = collect(); S = spells(); R = []; used = {}
    for a in anims:
        ph = {}
        for dn in a['dirs']:
            for name, p in a['phases'][dn].items(): ph.setdefault(name, {})[dn if f'/{dn}/' in p else 'any'] = p; used.setdefault(p, set()).add((a['id'], a['anim']))
        tl = {dn: {'length_ms': a['tl'][dn]['len'], 'clips': [{k: v for k, v in {'part': c['p'], 'at_ms': c['at'], 'until_ms': c['until'], 'offset_from_caster_feet': [c['x'], c['y']], 'velocity_px_s': [c['vx'], c['vy']] if c['vx'] or c['vy'] else None, 'start_height_px': c['z'] or None, 'fall_px_s': c['fall'] or None, 'skip_ms': c['skip'] or None}.items() if v is not None} for c in a['tl'][dn]['clips']]} for dn in a['dirs']}
        R.append({'spell_id': a['id'], 'name': a['name'], 'tier': a['tier'], 'mode': a['anim'], 'category': a['kind'], 'directions': a['dirs'] if not a['any'] else ['any'], 'phases': {n: {'loop': parts[next(iter(d.values()))]['loop']['enabled'], 'ms': parts[next(iter(d.values()))]['total_ms'], 'parts': d} for n, d in ph.items()}, 'example_timeline': tl})
    M = {'schema_version': 1, 'collection': 'Elemental Mayhem, directional set', 'stage': 'phase 4, final delivery (all 5 batches done)', 'game': {'native_resolution': [480, 270], 'texture_filter': 'nearest', 'pixel_scale': 1, 'ground_foreshortening': .62},
         'coordinates': 'origin top left, x right, y down, pixels of the part\'s own canvas', 'directions': {k: {'screen_vector': [round(v, 4) for v in DIRS[k]], 'godot': list(GODOT[k])} for k in DIRS}, 'layers': {k: {'blend': v[0], 'depth': v[1], 'order': v[2]} for k, v in LAYERS.items()},
         'animations': R, 'parts': {p: {'metadata': p + '/metadata.json', 'frames': m['frame_count'], 'ms': m['total_ms'], 'loop': m['loop']['enabled'], 'layers': [l['id'] for l in m['layers']], 'next_phase': m['next_phase']} for p, m in sorted(parts.items())}, 'not_exported': [list(q) for q in missing]}
    json.dump(M, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf8'), indent=1)
    json.dump({'schema_version': 1, 'note': 'what can be seen in the picture, not game damage', 'events': [{'part': p, 'spell_id': m['spell_id'], 'mode': m['mode'], 'direction': m['direction'], 'phase': m['phase'], **e} for p, m in sorted(parts.items()) for e in m['events']]}, open(os.path.join(OUT, 'animation_events.json'), 'w', encoding='utf8'), indent=1)
    have = {(a['id'], a['anim']): a for a in anims}; rows = []
    for k, (name, tier) in S.items():
        for mode in MODES:
            for dn in DIRS if mode != 'area' else ('any',):
                a = have.get((k, mode)); r = [k, name, tier, mode, dn]
                if a: P = a['phases'][dn if dn in a['phases'] else 'E']; r += ['done', len(P), sum(parts[p]['frame_count'] for p in P.values()), sum(parts[p]['frame_count'] * len(parts[p]['layers']) for p in P.values()), ' '.join(n for n, p in P.items() if f'/{dn}/' not in p), '']
                else: r += ['not started', 0, 0, 0, '', '']
                rows.append(r)
    with open(os.path.join(OUT, 'coverage_report.csv'), 'w', newline='', encoding='utf8') as f: w = csv.writer(f); w.writerow(['spell_id', 'name', 'tier', 'mode', 'direction', 'status', 'phases', 'frames', 'png_files', 'parts_shared_by_all_directions', 'mirrored_from']); w.writerows(rows)
    print(len(R), 'animations,', len(parts), 'parts; coverage:', sum(r[5] == 'done' for r in rows), 'of', len(rows), 'cases')


if __name__ == '__main__': main()
