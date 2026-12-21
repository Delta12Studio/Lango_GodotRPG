"""Builds the data file of previews/gallery.html from the exported parts and the timelines of the spell modules.
python -X utf8 tools/build_gallery.py          (run it again after every export)"""
import sys, os, json, glob, importlib, shutil
T = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(T); R = os.path.join(OUT, 'source'); sys.path[:0] = [R, os.path.join(R, 'lib'), os.path.join(R, 'spells')]
import scene
from dirs import DIRS, Dir
from export import folder, spec
ORIG = os.path.join(os.path.dirname(OUT), 'gifs'); OLD = {'forward': 'forward', 'area': 'area', 'sword': 'imbue', 'bow': 'imbue'}; MODES = ['forward', 'area', 'sword', 'bow', 'reaction']


def modules():
    for p in sorted(glob.glob(os.path.join(R, 'spells', '*.py'))):
        n = os.path.basename(p)[:-3]
        if n.startswith('_'): continue
        try: M = importlib.import_module(n)
        except Exception as e: print('cannot load', n, type(e).__name__, e); continue
        if hasattr(M, 'ANIMS') and hasattr(M, 'timeline'): yield n, M


def clips(M, anim, dn):
    """the timeline with every part as a folder and every place in px from Kiana's feet"""
    d = Dir(dn); TL = M.timeline(anim, d); out = []
    for c in TL['clips']:
        a = c.get('anim', anim); any_ = c.get('any') or M.ANIMS[a]['dirs'] == ('any',) or spec(M, a, c['part'])[3]; v = c.get('vel', 0); x, y = c.get('pos', (0, 0))
        out.append({'p': folder(M, a, 'any' if any_ else dn, c['part']), 'n': c['part'], 'at': c['at'], 'until': c.get('until'), 'x': round(x, 1), 'y': round(y, 1), 'vx': round(d.dx * v, 2), 'vy': round(d.dy * v, 2), 'z': c.get('z', 0), 'fall': c.get('fall', 0), 'skip': c.get('skip', 0)})
    h = TL.get('hero', [(0, 'cast_hold')]); return {'len': TL['len'], 'clips': out, 'hero': None if h is None else [list(q) for q in h], 'sprites': TL.get('sprites', [])}


def collect():
    """-> animations, parts, what is not exported yet"""
    parts, anims, missing = {}, [], []
    for n, M in modules():
        for an in M.ANIMS:
            ds = list(DIRS) if M.ANIMS[an]['dirs'] != ('any',) else ['E']; miss = []
            A = {'id': M.ID, 'name': M.NAME, 'tier': M.TIER, 'anim': an, 'dirs': ds, 'any': len(ds) == 1, 'tl': {}, 'view': {}, 'kind': M.ANIMS[an].get('kind'), 'phases': {}}
            for dn in ds:
                A['tl'][dn] = clips(M, an, dn); cell, feet = scene.view(M, an, dn); A['view'][dn] = [list(cell), [int(v) for v in feet]]; A['phases'][dn] = {ph: folder(M, an, 'any' if spec(M, an, ph)[3] or len(ds) == 1 else dn, ph) for ph in M.ANIMS[an]['phases']}
                for p in list(A['phases'][dn].values()) + [c['p'] for c in A['tl'][dn]['clips']]:
                    if p in parts: continue
                    f = os.path.join(OUT, p, 'metadata.json')
                    if not os.path.exists(f): miss.append(p); continue
                    parts[p] = json.load(open(f, encoding='utf8'))
            if miss: missing.append((M.ID, an, sorted(set(miss)))); continue
            anims.append(A)
    anims.sort(key=lambda a: (a['tier'] or 9, a['id'], MODES.index(a['anim']) if a['anim'] in MODES else 9)); return anims, parts, missing


def main():
    from PIL import Image
    os.makedirs(os.path.join(OUT, 'previews', 'original'), exist_ok=True); anims, parts, missing = collect()
    print(len(missing), 'animations are not drawn yet and left out') if missing else None
    for a in anims:
        o = f"T{a['tier']}_{a['id']}_{OLD.get(a['anim'], a['anim'])}.gif"
        if os.path.exists(os.path.join(ORIG, o)): shutil.copy2(os.path.join(ORIG, o), os.path.join(OUT, 'previews', 'original', o)); a['original'] = o
    used = {c['p'] for a in anims for t in a['tl'].values() for c in t['clips']} | {p for a in anims for t in a['phases'].values() for p in t.values()}; small = {}
    for p in sorted(used):
        m = parts[p]; small[p] = {k: m.get(k) for k in ('phase', 'canvas', 'frame_durations_ms', 'origin', 'anchors', 'anchors_per_frame', 'events', 'ground_footprint', 'collision')}; small[p]['loop'] = m['loop']['enabled']; small[p]['layers'] = [[l['id'], l['order'], l['blend'] == 'additive', l['depth']] for l in m['layers']]
    K = os.path.join(R, 'kiana'); hero = {a: {b: len(glob.glob(os.path.join(K, a, b, '*.png'))) for b in DIRS} for a in os.listdir(K) if a != 'rotations'}; sp = {}
    for q in {s['png'] for a in anims for t in a['tl'].values() for s in t['sprites']}: b = Image.open(os.path.join(R, q)).convert('RGBA').getchannel('A').getbbox(); sp[q] = [(b[0] + b[2] - 1) / 2, b[3] - 1]
    D = {'parts': small, 'anims': anims, 'hero': hero, 'rate': scene.RATE, 'once': sorted(scene.ONCE), 'body': {d: Dir(d).body for d in DIRS}, 'vec': DIRS, 'sprites': sp}
    open(os.path.join(OUT, 'previews', 'gallery_data.js'), 'w', encoding='utf8').write('window.EM = ' + json.dumps(D, separators=(',', ':')) + ';\n'); print(len(anims), 'animations,', len(small), 'parts')


if __name__ == '__main__': main()
