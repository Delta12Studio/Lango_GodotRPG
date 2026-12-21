"""Writes the game files of one spell:   python -X utf8 export.py FFF [forward,area,...|all] [E,N,...|all] [phase,...]
JOBS=3 (default) drawing processes at the lowest priority. Output: ../spells/T3_FFF/forward/NE/start/<layer>/frame_000.png + metadata.json

A spell module (spells/<ID>.py) offers
  ID, NAME, TIER
  ANIMS  = {'forward': {'dirs': (...), 'phases': {phase: (frames, ms or [ms, ...], loop) or (..., 'any')}, 'kind': ..., 'origin': 'caster_feet', 'folder': optional}}      'any' = this part is the same for every direction
  draw(anim, d, phase, f) -> Stage          f may be = frames in a loop: that picture has to equal frame 0 (the seam test)
  meta(anim, d, phase)    -> {'events': [(frame, type[, {extra}])], 'ground_footprint': ..., 'collision': ..., 'next': ..., ...}
  timeline(anim, d)       -> how the parts play together (see scene.py)"""
import sys, os, json, importlib, shutil, ctypes
R = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(R, 'lib'), os.path.join(R, 'spells')]
OUT = os.path.dirname(R)
import numpy as np
from PIL import Image
from multiprocessing import Pool
from dirs import *
from slot import Slot, calm

MODES = {'forward': 'forward', 'area': 'area', 'sword': 'sword', 'bow': 'bow'}


def spec(M, anim, phase): p = M.ANIMS[anim]['phases'][phase]; n, ms, loop = p[:3]; ms = list(ms) if isinstance(ms, (list, tuple)) else [ms] * n; assert len(ms) == n, (M.ID, anim, phase); return n, ms, bool(loop), len(p) > 3


def folder(M, anim, dn, phase):
    a = M.ANIMS[anim]; base = a.get('folder') or f'spells/T{M.TIER}_{M.ID}/{anim}'; return f'{base}/{dn}/{phase}' if dn != 'any' or a.get('keep_any', len(a['dirs']) > 1) else f'{base}/{phase}'


def one(job):
    key, anim, dn, phase, f = job
    with Slot(): M = importlib.import_module(key); st = M.draw(anim, Dir(dn if dn != 'any' else 'E'), phase, f); return st.done(), st.anchors


def edges(L): return [n for n, a in L.items() if a[[0, -1], :, 3].any() or a[:, [0, -1], 3].any()]


def write(M, anim, dn, phase, res, seam):
    n, ms, loop, _ = spec(M, anim, phase); a = M.ANIMS[anim]; path = os.path.join(OUT, *folder(M, anim, dn, phase).split('/')); names = sorted({k for L, _ in res for k in L}, key=lambda k: LAYERS[k][2]); notes = []
    if os.path.isdir(path): shutil.rmtree(path)                       # only this one phase folder, which this script wrote before
    cut = sorted({e for L, _ in res for e in edges(L)})
    if cut: notes.append(f'touches the canvas edge: {cut}')
    u = np.zeros((H, W), bool)
    for L, _ in res:
        for k in L.values(): u |= k[..., 3] > 0
    if not u.any(): u[FY, FX] = True
    ys, xs = np.where(u); x0, x1, y0, y1 = max(0, xs.min() - 1), min(W, xs.max() + 2), max(0, ys.min() - 1), min(H, ys.max() + 2)
    for k in names:
        os.makedirs(os.path.join(path, k))
        for f, (L, _) in enumerate(res): Image.fromarray(L[k][y0:y1, x0:x1] if k in L else np.zeros((y1 - y0, x1 - x0, 4), np.uint8), 'RGBA').save(os.path.join(path, k, f'frame_{f:03d}.png'), optimize=True)
    A = {}; moving = {}; every = sorted({k for _, q in res for k in q})
    for k in every:
        v = [([round(q[k][0] - x0, 1), round(q[k][1] - y0, 1)] if k in q else None) for _, q in res]
        if all(i == v[0] for i in v): A[k] = v[0]
        else: moving[k] = v
    d = Dir(dn if dn != 'any' else 'E'); m = dict(M.meta(anim, d, phase)); ev = [dict({'frame': e[0], 'time_ms': sum(ms[:e[0]]), 'type': e[1]}, **(e[2] if len(e) > 2 else {})) for e in m.pop('events', [])]; own = m.pop('depth', {}); origin = m.pop('origin', a.get('origin', 'caster_feet'))
    J = {'schema_version': 1, 'spell_id': M.ID, 'name': M.NAME, 'tier': M.TIER, 'mode': a.get('mode', MODES.get(anim, anim)), 'animation': anim, 'category': a.get('kind'), 'direction': dn if dn != 'any' else None, 'direction_vector': [round(v, 4) for v in DIRS[dn]] if dn != 'any' else None, 'direction_independent': dn == 'any', 'phase': phase,
         'canvas': {'width': int(x1 - x0), 'height': int(y1 - y0)}, 'pixel_scale': 1, 'frame_count': n, 'frame_durations_ms': ms, 'total_ms': sum(ms), 'loop': {'enabled': loop, 'start_frame': 0, 'end_frame_inclusive': n - 1} if loop else {'enabled': False}, 'origin': origin, 'anchors': A, 'anchors_per_frame': moving,
         'layers': [{'id': k, 'blend': LAYERS[k][0], 'depth': own.get(k, LAYERS[k][1]), 'order': LAYERS[k][2], 'files': f'{k}/frame_%03d.png'} for k in names], 'events': ev, 'contact_frames': [e['frame'] for e in ev if 'contact' in e['type']], 'impact_frames': [e['frame'] for e in ev if 'impact' in e['type']], 'damage_frames': [e['frame'] for e in ev if 'damage' in e['type']],
         'ground_footprint': m.pop('ground_footprint', None), 'collision': m.pop('collision', None), 'mirrored_from': None, 'next_phase': m.pop('next', None)}; J.update(m)
    if loop: J['seam_test'] = 'pass' if seam else 'FAIL'; notes += [] if seam else ['LOOP HAS A SEAM']
    json.dump(J, open(os.path.join(path, 'metadata.json'), 'w', encoding='utf8'), indent=1); return folder(M, anim, dn, phase), (int(x1 - x0), int(y1 - y0)), names, notes


def main():
    a = sys.argv[1:]; M = importlib.import_module(a[0]); anims = list(M.ANIMS) if len(a) < 2 or a[1] == 'all' else a[1].split(','); want = None if len(a) < 3 or a[2] == 'all' else a[2].split(','); phs = None if len(a) < 4 else a[3].split(','); parts = []
    for an in anims:
        for ph in M.ANIMS[an]['phases']:
            if phs and ph not in phs: continue
            for dn in (('any',) if spec(M, an, ph)[3] or M.ANIMS[an]['dirs'] == ('any',) else M.ANIMS[an]['dirs']):
                if not want or dn in want: parts.append((an, dn, ph))
    jobs = [(a[0], an, dn, ph, f) for an, dn, ph in parts for f in range(spec(M, an, ph)[0] + spec(M, an, ph)[2])]; print(len(parts), 'parts,', len(jobs), 'pictures', flush=True); got = {}; todo = list(parts); cnt = 0
    with Pool(int(os.environ.get('JOBS', 3)), calm) as pool:
        for j, r in zip(jobs, pool.imap(one, jobs, 4)):
            got.setdefault(j[1:4], []).append(r); n, _, loop, _ = spec(M, j[1], j[3])
            if len(got[j[1:4]]) == n + loop:
                res = got.pop(j[1:4]); seam = True
                if loop: x = res.pop(); y = res[0]; seam = set(x[0]) == set(y[0]) and all((x[0][k] == y[0][k]).all() for k in x[0])
                p, size, names, notes = write(M, j[1], j[2], j[3], res, seam); cnt += n * len(names); print(p, size, ' '.join(names), '  !! ' + '; '.join(notes) if notes else '', flush=True)
    print('done,', cnt, 'PNG')


if __name__ == '__main__': main()
