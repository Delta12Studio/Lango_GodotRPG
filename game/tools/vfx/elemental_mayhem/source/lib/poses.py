"""KIANA IN EIGHT TRUE DIRECTIONS (previews only, never part of a spell file).      python -X utf8 lib/poses.py     builds source/kiana/<animation>/<N NE E SE S SW W NW>/

Client's rule: she always faces the direction of the cast. The game has only four clips per animation, and what they really show is: 'north' = three-quarter back, turned to the NORTHWEST; 'east' = east; 'south' = three-quarter front,
turned to the SOUTHEAST; 'west' = west (its casting thrust: northwest). So: NW = north clip, NE = the same turned over, SE = south clip, SW = the same turned over. True north and south get the straight back / front head of the rotation stills,
and for casting their own pose. SHE ALWAYS CASTS WITH ONE HAND, never two (client's rule): second hands in her clips are taken out, and the area cast is put together from one-handed poses. Everything is made of her own pixels. feet = sprite pixel (34, 56)"""
import os, glob, sys
import numpy as np
from PIL import Image
KI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kiana'); DARK = (2, 2, 16, 255)
load = lambda a, d: [np.array(Image.open(p).convert('RGBA')) for p in sorted(glob.glob(f'{KI}/{a}/{d}/*.png'))]
def still(d): a = np.zeros((68, 68, 4), np.uint8); a[10:58, 10:58] = np.array(Image.open(f'{KI}/rotations/{d}.png').convert('RGBA')); return a
def flip(a): return np.roll(a[:, ::-1], 1, 1)                          # turned over, feet stay on pixel 34


def rim(a):
    """dark outline where an edit left a bare edge"""
    b = a.copy(); on = a[..., 3] > 0; light = on & (a[..., :3].max(-1) > 60); near = np.zeros_like(on); near[1:] |= light[:-1]; near[:-1] |= light[1:]; near[:, 1:] |= light[:, :-1]; near[:, :-1] |= light[:, 1:]; b[near & ~on] = DARK; return b


def paste(a, b): m = b[..., 3] > 0; a[m] = b[m]; return a


def front_cast(up=0):
    """south: straight front, ONE palm pushed toward the viewer, the other arm hangs down"""
    a = still('south-west'); a[33:, 41:] = 0; palm = np.zeros_like(a); src = load('cast_hold', 'south')[0]; palm[26 - up:37 - up, 41:48] = src[26:37, 44:51]; return paste(rim(a), palm)


def one_hand(a, cut):
    """northwest thrust: without the fingers that stick out above her head and without the second hand behind her back"""
    a = a.copy(); a[:14, :34] = 0
    if cut: a[25:37, cut:] = 0
    return rim(a)


# ------------------------------------------------------------------------------------------------ straight heads on the fighting clips (true north and south)
def hair(a): r, g, b = (a[..., i].astype(int) for i in range(3)); return (a[..., 3] > 0) & (r > 170) & (g > 85) & (g < 235) & (b < 150) & (r - b > 75) & (r - g > 14) & ~((r > 220) & (g < 60))


def where(a, ref, box):
    """how far the head of frame a is moved against the standing frame"""
    y0, y1, x0, x1 = box; h = ref[y0:y1, x0:x1].astype(int); best = None
    for dy in range(-6, 14):
        for dx in range(-12, 13):
            if y0 + dy < 0 or x0 + dx < 0 or x1 + dx > 68: continue
            q = a[y0 + dy:y1 + dy, x0 + dx:x1 + dx].astype(int); s = np.abs(q - h).sum() + 2 * (abs(dx) + abs(dy))
            if best is None or s < best[0]: best = (s, dy, dx)
    return best[1:]


def straight(a, clip, arm=False):
    """puts the straight head of the rotation still on a frame of the north or south clip"""
    from scipy import ndimage as nd
    ref = load('idle', clip)[0]; box = (11, 27, 24, 44) if clip == 'south' else (11, 27, 24, 42); dy, dx = where(a, ref, box); new = still('south-west' if clip == 'south' else 'north-east'); H = np.zeros_like(new); n0 = 27 if clip == 'south' else 25
    H[:n0] = new[:n0]; H[:, :24] = 0; H[:, 45:] = 0
    if clip == 'north': t = nd.binary_dilation(hair(new) | (new[..., :3].min(-1) > 150)) & (new[..., 3] > 0); t[:, :30] = False; t[:, 39:] = False; t[:n0] = False; t[35:] = False; H[t] = new[t]
    m = hair(a); m[min(67, 36 + dy):] = False; hb = np.zeros_like(m); hb[max(0, 11 + dy):27 + dy, max(0, 25 + dx):44 + dx] = True; lab, k = nd.label(nd.binary_dilation(m, iterations=1) & (a[..., 3] > 0)); keep = {i for i in np.unique(lab[hb & m]) if i}; m = np.isin(lab, list(keep)) & (m | nd.binary_dilation(m)); skin = hb & (a[..., 3] > 0); skin[25 + dy:] = False; cut = (m & ((a[..., :3].max(-1) < 60) | hair(a))) | skin
    b = a.copy(); body = (a[..., 3] > 0) & ~cut & (a[..., :3].max(-1) > 40); body[:25 + dy] = False; ix = nd.distance_transform_edt(~body, return_distances=False, return_indices=True); solid = nd.binary_closing(body, iterations=3); b[cut] = 0; f = cut & solid; f[:25 + dy] = False; b[f] = a[ix[0][f], ix[1][f]]
    if clip == 'south' and not arm: b[:27 + dy, :25 + dx] = 0              # the old side ponytail; kept only where her sword arm is up there
    lab, k = nd.label(b[..., 3] > 0, np.ones((3, 3)))                   # crumbs of the old hair
    for i in range(1, k + 1):
        q = lab == i
        if q.sum() < 9 or (b[..., :3].max(-1)[q] > 90).mean() < .25: b[q] = 0
    return paste(rim(b), np.roll(np.roll(H, dy, 0), dx, 1))


def bow(a, hand, ang, pull=1.0, shaft=True):
    """her bow, drawn pixel by pixel for a diagonal aim: the same wood, string and arrow as in her own bow frames"""
    a = a.copy(); c, s = np.cos(ang), np.sin(ang); x, y = hand; back = -7 * pull - 2.5

    def dot(u, v, col, r=0):
        X, Y = int(round(x + c * u - s * v)), int(round(y + s * u + c * v))
        for j in range(-r, r + 1):
            for i in range(-r, r + 1):
                if abs(i) + abs(j) <= r and 0 <= X + i < 68 and 0 <= Y + j < 68: a[Y + j, X + i] = col
    V = np.linspace(-11, 11, 60); arc = lambda v: 3.2 - 7.2 * abs(v / 11) ** 1.7 + 2.2 * max(0, abs(v / 11) - .82) / .18
    for v in V: dot(arc(v), v, DARK, 1)
    for v in V: dot(arc(v), v, (226, 138, 52, 255) if abs(v) < 7.5 else (158, 84, 34, 255))
    for v in np.linspace(0, 11, 24): dot(back + (arc(11) - back) * v / 11, v, (70, 60, 70, 255)); dot(back + (arc(11) - back) * v / 11, -v, (70, 60, 70, 255))
    if shaft:
        for u in np.linspace(back, 14, 50): dot(u, 0, (28, 22, 40, 255))
        for u in (12, 13, 14): dot(u, 0, (240, 232, 200, 255))
    return a


def build():
    T = {}; get = lambda a, d: load(a, d); sN, sS = still('north-east'), still('south-west'); fn, ff = get('cast_forward', 'north'), get('cast_forward', 'west'); N, S = get('cast_hold', 'north'), [front_cast(0), front_cast(1)]; hw = [one_hand(x, 40) for x in get('cast_hold', 'west')]
    T['cast_hold'] = {'N': N, 'NE': [flip(x) for x in hw], 'E': get('cast_hold', 'east'), 'SE': get('cast_hold', 'south'), 'S': S, 'SW': [flip(x) for x in get('cast_hold', 'south')], 'W': [flip(x) for x in get('cast_hold', 'east')], 'NW': hw}
    nw = [get('cast_charge', 'north')[0], one_hand(ff[2], 42), one_hand(ff[2], 42), one_hand(ff[3], 40)]
    T['cast_forward'] = {'N': [sN, fn[2], fn[3], fn[3]], 'NE': [flip(x) for x in nw], 'E': get('cast_forward', 'east'), 'SE': get('cast_forward', 'south'), 'S': [sS, front_cast(5), S[1], S[0]], 'SW': [flip(x) for x in get('cast_forward', 'south')], 'W': [flip(x) for x in get('cast_forward', 'east')], 'NW': nw}
    T['cast_charge'] = {'N': [fn[3], N[0], N[1], N[0]], 'NE': [flip(x) for x in get('cast_charge', 'north')], 'E': get('cast_charge', 'east'), 'SE': get('cast_charge', 'south'), 'S': [front_cast(5), front_cast(6)] * 2, 'SW': [flip(x) for x in get('cast_charge', 'south')], 'W': get('cast_charge', 'west'), 'NW': get('cast_charge', 'north')}
    T['idle'] = {'N': [sN], 'NE': [flip(x) for x in get('idle', 'north')], 'E': get('idle', 'east'), 'SE': get('idle', 'south'), 'S': [sS], 'SW': [flip(x) for x in get('idle', 'south')], 'W': get('idle', 'west'), 'NW': get('idle', 'north')}
    for a in ('attack', 'imbue_sword', 'bow', 'spin', 'cast_raise'):
        n, e, s, w = (get(a, d) for d in ('north', 'east', 'south', 'west'))
        if a == 'attack':                                                # the game's north clip has a second, floating blade beside her head in frames 2 and 3
            for q in (n[2], n[3]): q[:24, :25] = 0; q[:] = rim(q)
        own = a == 'spin'; T[a] = {'N': n if own else [straight(x, 'north') for x in n], 'NE': [flip(x) for x in n], 'E': e, 'SE': s, 'S': s if own else [straight(x, 'south', a == 'attack' and i < 2) for i, x in enumerate(s)], 'SW': [flip(x) for x in s], 'W': w, 'NW': n}
    for d in T['cast_hold']:                                            # area cast with one hand: up, hold, thrust down, rest
        r, c, f, h, i = (T[k][d] for k in ('cast_raise', 'cast_charge', 'cast_forward', 'cast_hold', 'idle')); T.setdefault('cast_area', {})[d] = [i[0], f[1], c[0], c[1], f[2], h[0], h[1], i[0]] if d in 'NS' else [r[0], r[1], r[2], c[1], f[2], h[0], h[1], i[0]]
    nw, se = hw[0], get('cast_hold', 'south')[0]; pull = (0, .2, .5, .8, 1, 1); f = lambda b, h, an: [bow(b, h, an, q, i > 1) for i, q in enumerate(pull)]
    T['bow'].update(NW=f(nw, (13, 25), -2.356), SE=f(se, (45, 32), .785)); T['bow'].update(NE=[flip(x) for x in T['bow']['NW']], SW=[flip(x) for x in T['bow']['SE']]); return T


def save(T):
    for a, D in T.items():
        for d, F in D.items():
            p = f'{KI}/{a}/{d}'; os.makedirs(p, exist_ok=True); [os.remove(q) for q in glob.glob(p + '/frame_*.png')]
            for i, x in enumerate(F): Image.fromarray(x).save(f'{p}/frame_{i:03d}.png')


if __name__ == '__main__':
    T = build(); T = {a: D for a, D in T.items() if not sys.argv[1:] or a in sys.argv[1:]}; save(T); print({a: {d: len(F) for d, F in D.items()} for a, D in T.items()})
