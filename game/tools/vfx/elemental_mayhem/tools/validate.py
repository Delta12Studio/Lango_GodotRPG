"""Checks the whole delivery. Needs only Python, numpy and Pillow:
python -X utf8 tools/validate.py            -> prints a report, writes tools/validation_report.json, exit code 1 if something is wrong

ERROR   = must be fixed: missing or wrong files, wrong sizes, holes in the numbering, black backgrounds, clipped pictures, loops with a jump, missing directions
NOTE    = worth a look by eye"""
import sys, os, json, re
import numpy as np
from PIL import Image
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIRS = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')
KEYS = ('schema_version', 'spell_id', 'name', 'tier', 'mode', 'direction', 'phase', 'canvas', 'frame_count', 'frame_durations_ms', 'loop', 'origin', 'anchors', 'layers', 'events', 'ground_footprint', 'collision', 'mirrored_from', 'next_phase')
ERR, NOTE, stats = [], [], {'parts': 0, 'png': 0, 'bytes': 0}


def err(p, *t): ERR.append(f'{p}: ' + ' '.join(map(str, t)))
def note(p, *t): NOTE.append(f'{p}: ' + ' '.join(map(str, t)))


def stack(F, layers, f):
    """the layers of one frame on mid grey, the way the game draws them"""
    B = None
    for l in layers:
        a = F[l['id']][f].astype(np.float32); k = a[..., 3:] / 255
        if B is None: B = np.full(a.shape[:2] + (3,), 110, np.float32)
        B = np.minimum(255, B + a[..., :3] * k) if l['blend'] == 'additive' else B * (1 - k) + a[..., :3] * k
    return B


def part(path):
    rel = os.path.relpath(path, OUT).replace('\\', '/'); stats['parts'] += 1
    try: m = json.load(open(os.path.join(path, 'metadata.json'), encoding='utf8'))
    except Exception as e: err(rel, 'metadata.json cannot be read:', e); return None
    lack = [k for k in KEYS if k not in m]
    if lack: err(rel, 'metadata without', lack); return m
    n, w, h = m['frame_count'], m['canvas']['width'], m['canvas']['height']
    if len(m['frame_durations_ms']) != n: err(rel, 'frame_durations_ms has', len(m['frame_durations_ms']), 'entries for', n, 'frames')
    if m['origin'] not in m['anchors'] and m['origin'] not in m.get('anchors_per_frame', {}): err(rel, 'origin', m['origin'], 'is not an anchor')
    for k, v in m.get('anchors_per_frame', {}).items():
        if len(v) != n: err(rel, 'anchor', k, 'has', len(v), 'places for', n, 'frames')
    for e in m['events']:
        if not 0 <= e['frame'] < n: err(rel, 'event', e['type'], 'at frame', e['frame'], 'of', n)
    if m['next_phase'] and not os.path.isdir(os.path.join(os.path.dirname(path), m['next_phase'])) and not os.path.isdir(os.path.join(os.path.dirname(path), '..', 'any', m['next_phase'])) and not any(os.path.isdir(os.path.join(os.path.dirname(path), '..', d, m['next_phase'])) for d in DIRS): err(rel, 'next_phase', m['next_phase'], 'does not exist')
    ids = [l['id'] for l in m['layers']]; have = sorted(d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)))
    if sorted(ids) != have: err(rel, 'layers in metadata', sorted(ids), 'but folders', have)
    F = {}; edge = False
    for l in m['layers']:
        d = os.path.join(path, l['id']); files = sorted(os.listdir(d)) if os.path.isdir(d) else []
        if files != [f'frame_{i:03d}.png' for i in range(n)]: err(rel, l['id'], 'has files', files[:2], '...', len(files), 'for', n, 'frames'); continue
        A = []
        for q in files:
            p = os.path.join(d, q); im = Image.open(p); stats['png'] += 1; stats['bytes'] += os.path.getsize(p)
            if im.mode != 'RGBA': err(rel, l['id'], q, 'is', im.mode, 'not RGBA')
            if im.size != (w, h): err(rel, l['id'], q, 'is', im.size, 'not', (w, h)); break
            A.append(np.asarray(im.convert('RGBA')))
        if len(A) != n: continue
        A = F[l['id']] = np.array(A); al = A[..., 3]
        if not al.any(): err(rel, l['id'], 'is empty')
        if (al > 0).all((1, 2)).any(): err(rel, l['id'], 'has a frame without any transparency')
        dark = ((al > 200) & (A[..., :3].max(-1) < 6)).mean((1, 2)).max()
        if dark > .25: err(rel, l['id'], f'has {dark:.0%} opaque black: a background?')
        if l['blend'] == 'normal' and ((al > 0) & (al < 24)).mean() > .02: note(rel, l['id'], 'has many almost invisible pixels')
        if (al[:, 0] > 0).any() or (al[:, -1] > 0).any() or (al[:, :, 0] > 0).any() or (al[:, :, -1] > 0).any(): edge = True
    if edge: (note if m.get('may_leave_canvas') else err)(rel, 'is cut at the edge of its canvas')
    if len(F) == len(ids) and n > 2:
        G = np.array([stack(F, m['layers'], f) for f in range(n)]); D = np.abs(np.diff(G, axis=0)).mean((1, 2, 3))
        if m['loop']['enabled']:
            j = np.abs(G[-1] - G[0]).mean(); t = max(D.max(), .02)
            if j > 1.6 * t: err(rel, f'loop jumps: last to first frame {j:.2f}, biggest step inside {t:.2f}')
            else:                                                        # one frame that does not belong: its two steps are both far above the usual step
                S = np.append(D, j); u = max(np.median(S), .02); k = int(S.argmax())
                if S[k] > 1.5 * u and S[k] > .6: (err if S[k] > 3 * u else note)(rel, f'step from frame {k} to {(k + 1) % n} is {S[k]:.2f}, the usual step {u:.2f}: look at the loop')
            if m.get('seam_test') != 'pass': err(rel, 'seam test of the exporter:', m.get('seam_test'))
        if (D[1:] == 0).any() and not m['loop']['enabled'] and np.median(D) > 0: note(rel, 'stands still for', int((D == 0).sum()), 'steps')
    m['_frames'] = F; return m


def coverage(base):
    """every directional animation must have all eight directions with the same parts, and no direction may be a flipped or turned copy"""
    for r, ds, _ in os.walk(base):
        have = [d for d in ds if d in DIRS]
        if not have: continue
        rel = os.path.relpath(r, OUT).replace('\\', '/'); ds[:] = []
        if len(have) < 8: err(rel, 'has only', have)
        sets = {d: tuple(sorted(os.listdir(os.path.join(r, d)))) for d in have}
        if len(set(sets.values())) > 1: err(rel, 'directions with different parts:', {d: len(v) for d, v in sets.items()})
        for a, b in (('E', 'W'), ('NE', 'NW'), ('SE', 'SW'), ('N', 'S')):
            if a not in sets or b not in sets: continue
            for ph in sets[a]:
                try: J = [json.load(open(os.path.join(r, d, ph, 'metadata.json'), encoding='utf8')) for d in (a, b)]; l = next(i['id'] for i in J[0]['layers'] if i['id'] not in ('light', 'shadow')); f = J[0]['frame_count'] // 2; A, B = (Image.open(os.path.join(r, d, ph, l, f'frame_{f:03d}.png')) for d in (a, b))
                except (StopIteration, OSError, ValueError): continue
                for how, X in (('a mirrored', A.transpose(Image.FLIP_LEFT_RIGHT)), ('an upside-down', A.transpose(Image.FLIP_TOP_BOTTOM)), ('the same', A)):
                    if X.size == B.size and X.getbbox() and (np.asarray(X) == np.asarray(B)).all(): err(rel, f'{b}/{ph} is {how} picture of {a}/{ph} and not declared')


def main():
    for f in ('README.md', 'manifest.json', 'animation_events.json', 'integration_notes.md', 'coverage_report.csv'):
        if not os.path.exists(os.path.join(OUT, f)): err(f, 'is missing')
    for d in ('spells', 'reactions', 'shared', 'previews', 'contact_sheets', 'source', 'tools'):
        if not os.path.isdir(os.path.join(OUT, d)): err(d, 'folder is missing')
    found = {}
    for base in ('spells', 'reactions', 'shared'):
        for r, ds, fs in os.walk(os.path.join(OUT, base)):
            if 'metadata.json' in fs: m = part(r); ds[:] = []; found[os.path.relpath(r, OUT).replace('\\', '/')] = m and {k: v for k, v in m.items() if k != '_frames'}
            elif any(f.endswith('.png') for f in fs): err(os.path.relpath(r, OUT), 'pictures without metadata')
            for d in ds:
                if base == 'spells' and r.endswith('spells') and not re.fullmatch(r'T([123])_([FILEW]{1,3})', d): err(d, 'is not a valid spell folder name')
        coverage(os.path.join(OUT, base))
    try:
        M = json.load(open(os.path.join(OUT, 'manifest.json'), encoding='utf8')); P = set(M['parts'])
        for p in sorted(P - set(found)): err('manifest.json', 'names a part that does not exist:', p)
        for p in sorted(set(found) - P): err('manifest.json', 'does not name', p)
        for a in M['animations']:
            for dn, t in a['example_timeline'].items():
                for c in t['clips']:
                    if c['part'] not in found: err('manifest.json', a['spell_id'], a['mode'], dn, 'plays a missing part', c['part'])
        for e in json.load(open(os.path.join(OUT, 'animation_events.json'), encoding='utf8'))['events']:
            if e['part'] not in found: err('animation_events.json', 'names a missing part', e['part'])
    except Exception as e: err('manifest.json', 'cannot be checked:', e)
    stats['mb'] = round(stats.pop('bytes') / 1e6, 1); json.dump({'stats': stats, 'errors': ERR, 'notes': NOTE}, open(os.path.join(OUT, 'tools', 'validation_report.json'), 'w', encoding='utf8'), indent=1)
    print(stats); print(len(ERR), 'errors'); [print('  ERROR', e) for e in ERR[:60]]; print(len(NOTE), 'notes'); [print('  NOTE ', e) for e in NOTE[:40]]; sys.exit(1 if ERR else 0)


if __name__ == '__main__': main()
