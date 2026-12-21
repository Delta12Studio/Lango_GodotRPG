"""Plays the exported parts together, the way the game will: reads only the PNG and metadata.json files, so the preview proves the delivery.
python -X utf8 scene.py FFF forward gif|sheet|compass [bg]       -> ../previews/..., ../contact_sheets/...

timeline(anim, d) of a spell module: {'hero': [(ms, kiana_animation) or (ms, kiana_animation, [sprite frames], [ms of each])] or None, 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': (x, y), 'at': ms, 'until': ms}] (preview only), 'len': ms, 'moments': [ms, ...] for the contact sheet, 'clips': [{'part': phase, 'at': ms, 'until': ms (loops), 'pos': (x, y) from Kiana's feet, 'vel': px per second along the cast, 'z': height above the ground in px and 'fall': px per second downward (both move only the upright layers; ground, shadow, light stay down), 'skip': ms into the part, 'any': True for a direction-independent part, 'anim': other animation}]}"""
import sys, os, json, glob, importlib
R = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [R, os.path.join(R, 'lib'), os.path.join(R, 'spells')]
import numpy as np
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from dirs import DIRS, LAYERS, Dir
from export import folder, spec, OUT
BG = {'sand': (203, 166, 102), 'grass': (96, 134, 78), 'dark': (30, 28, 44), 'bright': (232, 226, 210)}
RATE = {'idle': 6, 'cast_charge': 8, 'cast_forward': 20, 'cast_hold': 6, 'cast_area': 18, 'attack': 20, 'bow': 16, 'spin': 20, 'imbue_sword': 16, 'imbue_bow': 16, 'cast_raise': 16}; ONCE = {'cast_forward', 'cast_area', 'attack', 'bow', 'spin', 'imbue_sword', 'cast_raise'}


@lru_cache(4096)
def png(p): return np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)


@lru_cache(1024)
def meta(p): return json.load(open(os.path.join(OUT, p, 'metadata.json'), encoding='utf8'))


@lru_cache(None)
def hero(anim, body): return [np.asarray(Image.open(p).convert('RGBA')).astype(np.float32) for p in sorted(glob.glob(os.path.join(R, 'kiana', anim, body, '*.png')))]


def blit(B, a, x, y, add=False):
    h, w = a.shape[:2]; X0, Y0, X1, Y1 = max(0, x), max(0, y), min(B.shape[1], x + w), min(B.shape[0], y + h)
    if X1 <= X0 or Y1 <= Y0: return
    a = a[Y0 - y:Y1 - y, X0 - x:X1 - x]; k = a[..., 3:] / 255; b = B[Y0:Y1, X0:X1]; b[:] = np.minimum(255, b + a[..., :3] * k) if add else b * (1 - k) + a[..., :3] * k


def frame_at(ms, t, loop):
    s = sum(ms)
    if loop: t = t % s
    elif t >= s: return None
    for i, m in enumerate(ms):
        if t < m: return i
        t -= m
    return len(ms) - 1


def picture(M, anim, dn, TL, t, size, feet, bg='grass', show_hero=True, grid=True, only=None):
    d = Dir(dn); w, h = size; B = np.zeros((h, w, 3), np.float32) + np.float32(BG[bg]); fx, fy = feet
    if grid: yy, xx = np.mgrid[:h, :w]; B[((xx - fx) // 16 + (yy - fy) // 16) % 2 == 0] *= .965
    Q = []
    for c in TL['clips']:
        a = c.get('anim', anim); any_ = c.get('any') or (a in M.ANIMS and M.ANIMS[a]['dirs'] == ('any',)) or spec(M, a, c['part'])[3]; p = folder(M, a, 'any' if any_ else dn, c['part']); m = meta(p); t0 = t - c['at']; z = c.get('z', 0) - c.get('fall', 0) * t0 / 1000
        if t0 < 0 or (c.get('until') and t >= c['until']): continue
        i = frame_at(m['frame_durations_ms'], t0 + c.get('skip', 0), m['loop']['enabled'])
        if i is None: continue
        v = c.get('vel', 0) * t0 / 1000; px, py = c.get('pos', (0, 0)); px += d.dx * v; py += d.dy * v; o = m['anchors'].get(m['origin']) or m['anchors_per_frame'][m['origin']][i]; x, y = round(fx + px - o[0]), round(fy + py - o[1])
        for l in m['layers']:
            if only and l['id'] not in only: continue
            before = l['order'] < 6 if l['depth'] != 'y_sorted' else (py < 0); g = l['order'] <= 3; Q.append((0 if g else 1 if before else 3, (l['order'] if l['depth'] != 'y_sorted' or g else 5 + py / 1e3), len(Q), os.path.join(OUT, p, l['id'], f'frame_{i:03d}.png'), x, y if g else y - round(max(0, z)), l['blend'] == 'additive'))
    if show_hero and TL.get('hero', 1) is not None:
        an, at, own = 'idle', 0, None
        for h_ in TL.get('hero', [(0, 'cast_hold')]):
            if t >= h_[0]: at, an, own = h_[0], h_[1], h_[2:]
        S = hero(an, d.body); Q.append((2, 0, 0, S[hero_frame(an, t - at, len(S), own)], fx - 34, fy - 56, False))
    if show_hero:
        for e in TL.get('sprites', []):
            if t < e.get('at', 0) or t >= e.get('until', 1e9): continue
            a = png(os.path.join(R, e['png'])); ys, xs = np.where(a[..., 3] > 0); px, py = e.get('pos', (0, 0)); Q.append((2, py / 1e3, 0, a, round(fx + px - (xs.min() + xs.max()) / 2), round(fy + py - ys.max()), False))
    for _, _, _, a, x, y, add in sorted(Q, key=lambda q: q[:3]): blit(B, png(a) if isinstance(a, str) else a, x, y, add)
    return B.round().astype(np.uint8)


def hero_frame(an, ms, n, own=None):
    if own:                                                            # (at, animation, [sprite frames], [ms of each]): a swing with the game's own timing
        fr, du = own; k = len(fr) - 1
        for i, m in enumerate(du):
            if ms < m: k = i; break
            ms -= m
        return min(n - 1, fr[k])
    k = int(ms / 1000 * RATE.get(an, 10)); return min(k, n - 1) if an in ONCE else k % n


FONT = ImageFont.load_default()
def gif(frames, path, ms):
    """one palette for the whole film, no dithering: pixels stay exactly as drawn"""
    os.makedirs(os.path.dirname(path), exist_ok=True); big = Image.fromarray(np.concatenate([f[::2, ::2] for f in frames[::3]], 0)).quantize(255, method=Image.MEDIANCUT, dither=0); q = [Image.fromarray(f).quantize(palette=big, dither=0) for f in frames]; q[0].save(path, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False, disposal=1); return path


def view(M, anim, dn):
    """size of one preview cell and Kiana's feet in it. A module may set VIEW = {anim: ((w, h), function(direction name) -> (x, y))}"""
    v = getattr(M, 'VIEW', {}).get(anim)
    if v: return v[0], v[1](dn)
    dx, dy = DIRS[dn]; return (300, 300), (round(150 - dx * 90), round(168 - dy * (99 if dy < 0 else 90)))


def sheet(M, anim, bg='sand', cols=9, dirs=tuple(DIRS)):
    """contact sheet: one row per direction, moments of the whole spell from left to right"""
    (cw, ch), _ = view(M, anim, dirs[0]); S = Image.new('RGB', (cw * cols, ch * len(dirs))); g = ImageDraw.Draw(S)
    for r, dn in enumerate(dirs):
        T = M.timeline(anim, Dir(dn)); ts = T.get('moments') or [int(T['len'] * (i + .5) / cols / 50) * 50 for i in range(cols)]
        for c, t in enumerate(ts[:cols]): S.paste(Image.fromarray(picture(M, anim, dn, T, t, (cw - 2, ch - 2), view(M, anim, dn)[1], bg)), (c * cw, r * ch)); g.text((c * cw + 5, r * ch + 4), f'{dn}  {t} ms', fill='white', font=FONT)
    return S


def compass(M, anim, bg='grass', step=50, dirs=tuple(DIRS), title=True):
    """all eight directions at once, each at its place on the compass"""
    pos = {'NW': (0, 0), 'N': (1, 0), 'NE': (2, 0), 'W': (0, 1), 'E': (2, 1), 'SW': (0, 2), 'S': (1, 2), 'SE': (2, 2)}; (cw, ch), _ = view(M, anim, 'E'); out = []; T = {dn: M.timeline(anim, Dir(dn)) for dn in dirs}; n = max(q['len'] for q in T.values()) // step
    for i in range(n):
        S = np.zeros((ch * 3, cw * 3, 3), np.uint8) + np.uint8([24, 22, 34])
        for dn in dirs: c, r = pos[dn]; f = view(M, anim, dn)[1]; S[r * ch:r * ch + ch - 2, c * cw:c * cw + cw - 2] = picture(M, anim, dn, T[dn], i * step, (cw - 2, ch - 2), f, bg)
        im = Image.fromarray(S); g = ImageDraw.Draw(im)
        for dn in dirs: c, r = pos[dn]; g.text((c * cw + 6, r * ch + 4), dn, fill='white', font=FONT)
        if title: g.text((cw + 92, ch + 140), f'{M.NAME}  (tier {M.TIER})', fill='white', font=FONT)
        out.append(np.asarray(im))
    return out


if __name__ == '__main__':
    from slot import calm; calm()
    key, anim, what = sys.argv[1:4]; bg = sys.argv[4] if len(sys.argv) > 4 else 'grass'; M = importlib.import_module(key); name = f'T{M.TIER}_{M.ID}_{anim}' if M.TIER else M.ID
    if what == 'compass': print(gif(compass(M, anim, bg), os.path.join(OUT, 'previews', name + '_8directions.gif'), 50))
    if what == 'sheet': p = os.path.join(OUT, 'contact_sheets', name + '.png'); sheet(M, anim, sys.argv[4] if len(sys.argv) > 4 else 'sand', dirs=tuple(DIRS) if M.ANIMS[anim]['dirs'] != ('any',) else ('E',)).save(p); print(p)
    if what == 'gif':
        for dn in (DIRS if M.ANIMS[anim]['dirs'] != ('any',) else ('E',)):
            TL = M.timeline(anim, Dir(dn)); dx, dy = DIRS[dn]; f = (round(240 - dx * 110), round(150 - dy * 85)) if anim != 'area' else (240, 150); print(gif([picture(M, anim, dn, TL, t, (480, 270), f, bg) for t in range(0, TL['len'], 50)], os.path.join(OUT, 'previews', M.ID, f'{name}_{dn}.gif'), 50))
