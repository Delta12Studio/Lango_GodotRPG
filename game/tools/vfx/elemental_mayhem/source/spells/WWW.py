"""WWW - Tidal Wave. Tier 3: a towering breaker with a hollow curl that runs over the ground, throws its lip forward and breaks into white water.
From the original: the hand-drawn profile of the breaker (half its size: one painted pixel = one game pixel), the streaks that climb the face and run over the lip, the thick white foam at foot and crest, the pools it leaves.
The wave is a real surface: the profile is swept along a bowed crest line and looked at from the game's camera, the nearest point wins. So east shows the open curl, north the smooth back, and toward the viewer the same curl in a three-quarter view: there the crest line itself turns - nothing is mirrored."""
from dirs import *
from sim import noise as lumpy

ID, NAME, TIER = 'WWW', 'Tidal Wave', 3
N = 12                                                                # frames in one loop
PH = {'start': (6, 50, False), 'grow': (6, 50, False), 'travel': (N, 50, True), 'crash': (14, 50, False), 'puddles': (16, 100, True), 'puddles_end': (10, 80, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'advancing_ground_front', 'origin': 'wave_front_ground'}}
VIEW = {'forward': ((300, 300), lambda n: (round(150 - DIRS[n][0] * 102), round(168 - DIRS[n][1] * (108 if DIRS[n][1] < 0 else 92))))}      # preview: room for the water that runs out
SPEED = 10.                                                           # px per frame the game moves it (200 px/s)
HALF = (21., 41.); WIDE = 1.12                                                     # half width when it leaves her, and when full
AQ = [hx(c) for c in ('#0f2360', '#153f8e', '#1b62b8', '#2389d4', '#3fb4e6', '#82dcf2', '#c9f5fb', '#ffffff')]
FOAM = [hx(c) for c in ('#4b9ad6', '#8ccbec', '#cbeffa', '#ffffff')]
RIM = hx('#0b1846')

# the breaker: four hand-drawn key shapes (x ahead, y up). I = inner face: foot, up the hollow, under the lip, tip. O = back: tail, up the back, over the crest, tip
KEY = [
    (((50, 0), (38, 3), (28, 9), (20, 17), (14, 25), (9, 32), (6, 38), (4, 42), (3, 44), (2, 46)), ((-90, 0), (-70, 4), (-52, 11), (-38, 20), (-26, 29), (-16, 37), (-9, 42), (-4, 45), (0, 46), (2, 46))),
    (((62, 0), (40, 3), (24, 12), (13, 28), (8, 48), (8, 66), (12, 82), (20, 92), (30, 97), (38, 96)), ((-120, 0), (-88, 8), (-62, 25), (-42, 50), (-26, 76), (-10, 95), (8, 105), (24, 107), (34, 103), (40, 96))),
    (((74, 0), (42, 4), (18, 16), (3, 38), (-1, 64), (7, 90), (25, 107), (48, 109), (66, 97), (75, 78)), ((-132, 0), (-98, 8), (-66, 28), (-40, 62), (-18, 101), (10, 129), (44, 138), (74, 127), (88, 104), (81, 76))),
    (((84, 0), (48, 3), (22, 13), (5, 32), (0, 58), (8, 84), (30, 101), (58, 98), (78, 78), (86, 48)), ((-132, 0), (-100, 8), (-68, 30), (-42, 64), (-16, 102), (16, 126), (54, 130), (88, 112), (103, 78), (94, 44))),
]
NP, NC = 230, 61
TT_ = np.linspace(0, 1, NP, dtype=np.float32)


def curve(pts, n):
    P = np.array([pts[0], *pts, pts[-1]], float); t = np.linspace(0, 1, 24, endpoint=False)[:, None]; o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]): o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.concatenate(o + [P[-1:]]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = np.linspace(0, l[-1], n); return np.stack([np.interp(s, l, q[:, 0]), np.interp(s, l, q[:, 1])], 1)


@lru_cache(None)
def table():
    """all shapes between the keys: [inner / outer][curl step][point] -> x, z (px, full size, foot of the front at x = 0)"""
    o = np.zeros((2, NC, NP, 2), np.float32)
    for j in range(NC):
        c = j / (NC - 1) * 3; i = min(2, int(c)); u = c - i
        for s in (0, 1): o[s, j] = curve([(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(KEY[i][s], KEY[i + 1][s])], NP) * .5
        o[:, j, :, 0] -= o[0, j, 0, 0]
    return o


def flow(k, t, w, long, turns, seed, braid=.8):
    """streaks that run with the water. k = lanes across, t = px along the flow. They move turns * long px per loop"""
    b = wavp(seed + 5, k * .35, t / long * .5 - w * turns, 32, turns) if turns % 2 else wavp(seed + 5, k * .35, t / long * .5 - w * turns / 2, 32, turns // 2)
    return np.clip(.40 * wavp(seed, k + braid * .5 * b, t / long - w * turns, 64, turns) + .24 * wavp(seed + 1, k * 2.1 + braid * b, t / long * 2 - w * turns * 2, 64, turns * 2), -1, 1)


class View:
    """the game's camera for one direction: world (U ahead, V to the right hand side, Z up), all in true px -> screen x, y and nearness. With F (a wave whose look has a `bend`) the crest line turns: its near end shows the tube from the side, the rest throws its lip at the viewer"""
    def __init__(s, d, u0=0., F=None):
        s.d = d; n = math.hypot(d.dx, d.dy / K); s.c = np.float32([d.dx / n, d.dy / K / n]); s.x0, s.y0 = d.P(u0); s.bend = None
        if F is None or 'bend' not in F['look']: return
        L = F['look']; q = np.linspace(-1.4, 1.4, 281); a = np.radians(np.convolve(np.pad(np.interp(q, *L['bend']), 20, 'edge'), np.ones(41) / 41, 'valid')); p = np.cumsum(np.stack([-np.sin(a), np.cos(a)]), 1) * (q[1] - q[0]) * F['hw']; s.bend = (q * F['hw'] * (1 if d.ay >= 0 else -1), np.cos(a), np.sin(a), p[0] - p[0, 140] + L['off'][0] * F['size'], p[1] - p[1, 140] + L['off'][1] * F['size'] / K); s.mir = -1 if d.dx < -.1 else 1
        if d.ay < 0: s.bend = tuple(b[::-1] for b in s.bend)
    def way(s, V):
        """which way the wave faces at the place V -> (x, y) in the world"""
        if s.bend is None: return s.c
        return np.interp(V, s.bend[0], s.bend[1]) * s.mir, np.interp(V, s.bend[0], s.bend[2])
    def __call__(s, U, V, Z):
        if s.bend is None: X = U * s.c[0] - V * s.c[1]; Y = U * s.c[1] + V * s.c[0]
        else: cx, cy = s.way(V); X = np.interp(V, s.bend[0], s.bend[3]) * s.mir + U * cx; Y = np.interp(V, s.bend[0], s.bend[4]) + U * cy
        return s.x0 + X, s.y0 + K * Y - Z, Y + K * Z


# how the one wave is posed for each view. bow = how far the (near, far) end hangs back, near / far = how much lower these ends are, tall = height, curl in the middle and how much less at the ends, foot = thickness of the foam at the foot, fan = how the back
# slope spreads toward its tail, tail = its length, ridge = foam on the crest, lace = white streaks on the back, ends = foam along a cut end, shut = how far the back closes at the (near, far) end, film = length of the water left behind
LOOK = {'E': dict(bow=(.24, .30), near=.06, far=.50, tall=1.0, curl=1.95, less=.10, foot=.82, fan=.08, tail=.66, ridge=0., lace=0., ends=1, shut=(0., .5), film=27., near_her=True),
        'NE': dict(bow=(.06, .42), near=.04, far=.55, tall=.97, curl=1.90, less=.05, foot=.80, fan=.16, tail=.9, ridge=1.2, lace=.10, ends=1, shut=(.1, .7), film=50.),
        'N': dict(bow=(.34, .34), near=.60, far=.60, tall=.92, curl=1.80, less=.5, foot=1.0, fan=.24, tail=.8, ridge=2.0, lace=.16, ends=0, shut=(.4, .4), film=46.),
        'SE': dict(bow=(0., 0.), near=0., far=0., tall=1.10, curl=1.9, less=0., foot=1., fan=0., tail=.50, ridge=2.1, lace=.10, ends=1, shut=(0., .7), film=40.),
        'S': dict(bow=(0., 0.), near=0., far=0., tall=1.20, curl=1.9, less=0., foot=1.06, fan=0., tail=.40, ridge=2.3, lace=.10, ends=1, shut=(0., .8), film=30.)}
# Toward the viewer it is the same breaker as in E in a three-quarter view. All places run along the crest from -1 (far end, the low shoulder) to 1 (near end, the open tube)
# bend = which way the wave faces there (degrees, 0 = east, 90 = at the viewer), off = where its middle stands, fore = how far the middle runs ahead; high = height, curl = how far the lip is thrown, hang = how far its edge falls (px): at the tube it is open, further on it closes the dark hollow, so it never is a mouth; heap = foam where it lands
PEEL = {'S': dict(bend=((-1, -.5, 0, .45, .8, 1), (116, 100, 84, 60, 32, 20)), off=(16, -4), wide=.62, deep=.72, fore=12, at=(-1, -.8, -.45, 0, .42, 1), high=(.03, .27, .55, .90, 1., .93), curl=(1.5, 1.9, 2.1, 2.15, 2.0, 1.9), hang=(4, 14, 24, 26, 15, 0), heap=(-.25, .5)),
        'SE': dict(bend=((-1, -.5, 0, .45, .8, 1), (74, 62, 48, 32, 18, 12)), off=(10, -8), wide=.66, deep=.76, fore=6, at=(-1, -.8, -.45, 0, .42, 1), high=(.06, .34, .62, .92, 1., .94), curl=(1.6, 2.0, 2.15, 2.15, 2.0, 1.92), hang=(4, 14, 24, 24, 12, 0), heap=(-.3, .5))}
for a_ in PEEL: LOOK[a_].update({'peel': PEEL[a_], 'bend': PEEL[a_]['bend'], 'off': PEEL[a_]['off']})
for a_, b_ in (('W', 'E'), ('NW', 'NE'), ('SW', 'SE')): LOOK[a_] = LOOK[b_]


def peeled(L, sn, w, size, curl, wob):
    """-> curl and height along the crest, and how far the edge of the lip falls (px)"""
    P = L['peel']; n = len(sn); kn = np.hanning(n // 6 * 2 + 3)[1:-1]; ease = lambda q: np.convolve(np.pad(np.interp(sn, P['at'], P[q]), n // 6, 'edge'), kn / kn.sum(), 'valid')[:n]; c = ease('curl'); c = c * curl if curl <= 1 else lerp(c, 3, curl - 1); x = ease('hang')
    x = x * (1 + .16 * np.sin(sn * 7.1 + 2 * math.pi * w) + .12 * np.sin(sn * 13.3 - 2 * math.pi * w + 1)) + 1.5 * wavp(9, sn * 9, w, 32, 1).ravel() * (x > 2)
    return np.clip(c + wob * .08 * wavp(4, sn * 2.6, w, 32, 1).ravel(), 0, 3), ease('high'), np.maximum(x, 0) * lerp(1., size, .35 + .65 * smooth(size, .5, .8)) * clamp((curl - .30) / .3)


def form(d, w, hw, size, curl=1.0, tail=1.0, wob=1.0, sink=1.0):
    """the standing shape: size and curl of the profile at every place s = -1..1 of the crest line -> dict. curl: 0 a swell .. 1 the full breaker .. above 1 it closes"""
    L = LOOK[d.name]; hw = hw * L['peel']['wide'] if 'peel' in L else hw; n = max(9, int(hw * 2 / (.62 if 'peel' not in L else .5))); s = np.linspace(-1, 1, n, dtype=np.float32); near = s * (1 if d.ay >= 0 else -1) > 0; e = np.where(near, L['near'], L['far']); a = np.abs(s); top = L['curl'] if curl <= 1 else lerp(L['curl'], 3, curl - 1)
    k = size * L['tall'] * (1 - e * smooth(a, .50, 1.08) - .07 * a * a * ('peel' not in L) + wob * (.04 + .07 * (1 - size)) * wavp(3, s * 2.2 + 5, w, 32, 1).ravel()); c = np.clip(top * min(1, curl) - L['less'] * smooth(a, .25, .95) * min(1, curl) + wob * .14 * wavp(4, s * 2.6, w, 32, 1).ravel(), 0, 3); bow = np.where(near, *L['bow']); off = -bow * hw * s * s if 'peel' not in L else L['peel']['fore'] * size * (1 - smooth(np.abs(s * (1 if d.ay >= 0 else -1) + .05), .1, .95))
    hang = None; deep = L['peel']['deep'] if 'peel' in L else 1
    if 'peel' in L: c, up, hang = peeled(L, s * (1 if d.ay >= 0 else -1), w, size, curl, wob); k = k * up * (1 - .24 * (1 - float(smooth(curl, .45, 1.)))) * (1 - .10 * float(smooth(size, .45, .62) * (1 - smooth(size, .86, 1.))) * (d.name == 'S'))      # young: lower, so the crest stays clear of her boots
    shut = np.where(near, *L['shut']) * a ** 4; return dict(hang=hang, young=0. if hang is None else float(1 - smooth(curl, .45, 1.0)), sn=s * (1 if d.ay >= 0 else -1), s=s, k=k, ku=(k + .45 * (size * L['tall'] - k)) * deep, shut=shut, c=c, off=off, hw=hw, tail=tail, size=size, w=w, look=L, sink=sink)


def lines(F):
    """-> U, Z of the inner and the outer line at every s: arrays (2, ns, NP)"""
    T = table(); q = F['c'] / 3 * (NC - 1); i = np.minimum(NC - 2, q.astype(int)); u = (q - i)[:, None, None]; P = T[:, i] * (1 - u) + T[:, i + 1] * u; U = P[..., 0] * F['ku'][:, None]; Z = P[..., 1] * F['k'][:, None]
    m = -44 * F['ku'][:, None]; g = F['tail'] * F['look']['tail'] * (.84 + .08 * wavp(6, F['s'] * 2.4, F['w'], 32, 1).ravel() + .03 * wavp(7, F['s'] * 7, F['w'], 32, 1).ravel() - F['shut'])[:, None]; U = np.where(U < m, m + (U - m) * g, U)
    if F['hang'] is not None: g = np.clip((TT_ - .84) / .16, 0, 1)[None] ** 1.3; h = np.minimum(F['hang'][:, None], np.maximum(0, Z[1, :, -1:] - 1.5)) * g; Z = Z - h[None]; U = U + .10 * h[None]; U = np.stack([U[0] - 2.2 * np.clip((TT_ - .80) / .10, 0, 1)[None] * np.clip(F['hang'][:, None] / 4, 0, 1), U[1]])      # the falling lip has a front and a back
    return U + F['off'][:, None], Z * F['sink']


def fanned(F): return F['look']['fan'] * np.clip(1 - TT_ / .55, 0, 1) ** 1.4 * np.clip(TT_ / .15, 0, 1) ** .7


def surface(d, F, u0=0.):
    """the visible water: mask and maps (kind 0 inner, 1 outer, 2 cut end; t along the profile; v px along the crest; q 0..1 inside the cut; nx ny nz; near)"""
    vw = View(d, u0, F); U, Z = lines(F); s = F['s']; ns = len(s); fan = fanned(F); V = (s * F['hw'])[:, None] * (1 + fan[None]); V = (np.broadcast_to((s * F['hw'])[:, None], V.shape), V); A = []
    for j in (0, 1):
        du, dz = np.gradient(U[j], axis=1), np.gradient(Z[j], axis=1); su, sz, sv = np.gradient(U[j], axis=0), np.gradient(Z[j], axis=0), np.gradient(V[j], axis=0)
        nu, nv, nz = -dz * sv, dz * su - du * sz, du * sv; sg = -1 if j == 0 else 1; l = np.sqrt(nu * nu + nv * nv + nz * nz) + 1e-6; A.append([U[j], V[j], Z[j], np.full(U[j].shape, j), np.broadcast_to(TT_, U[j].shape), np.zeros(U[j].shape), sg * nu / l, sg * nv / l, sg * nz / l])
    m = max(5, int(26 * F['size']) + 2); q = np.linspace(0, 1, m, dtype=np.float32)[:, None]
    for e in (0, -1): X = U[0, e] * (1 - q) + U[1, e] * q; Y = Z[0, e] * (1 - q) + Z[1, e] * q; o = np.ones_like(X); A.append([X, V[0][e] * (1 - q) + V[1][e] * q, Y, o * 2, o * TT_, o * q, o * 0, o * (1 if e else -1), o * 0])
    U_, V_, Z_, kd, t, q_, nu, nv, nz = (np.concatenate([np.asarray(a[i], np.float32).ravel() for a in A]) for i in range(9)); x, y, near = vw(U_, V_, Z_); ix, iy = np.rint(x).astype(int), np.rint(y).astype(int); ok = np.flatnonzero((ix >= 0) & (ix < W) & (iy >= 0) & (iy < H) & (Z_ > -1)); ok = ok[np.argsort(near[ok], kind='stable')]
    B = np.full(H * W, -1, np.int64); B[iy[ok] * W + ix[ok]] = ok; B = B.reshape(H, W); on = B >= 0; full = cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    for sh, ax in ((1, 1), (-1, 1), (1, 0), (-1, 0)): h = full & (B < 0); B[h] = np.roll(B, sh, ax)[h]
    if F['hang'] is not None:                                         # the long tongues are stretched: close the pin holes in them, or an enemy behind them would shine through
        for _ in range(2):
            k = (B >= 0) & (kd[np.maximum(B, 0)] == 1); hole = cv2.morphologyEx(k.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool) & ~k & (B >= 0)
            for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)): h = hole & np.roll(k, sh, ax); B[h] = np.roll(B, sh, ax)[h]; hole &= ~h
    on = B >= 0; g = lambda a: np.where(on, a[np.maximum(B, 0)], 0).astype(np.float32); c = vw.way(V_)
    return dict(on=on, kind=np.where(on, kd[np.maximum(B, 0)], -1).astype(np.int8), t=g(t), v=g(V_), q=g(q_), nx=g(nu * c[0] - nv * c[1]), ny=g(nu * c[1] + nv * c[0]), nz=g(nz), near=np.where(on, near[np.maximum(B, 0)], -1e4), z=g(Z_), view=vw)


LIGHT = (-.60, .10, .79)                                              # upper left, in the world: east, toward the viewer, up


def tones(S, F):
    """how bright the water is, 0..1"""
    w = F['w']; k = F['size']; L = S['nx'] * LIGHT[0] + S['ny'] * LIGHT[1] + S['nz'] * LIGHT[2]; t, v, q = S['t'], S['v'], S['q']; ln = 4.6
    Lo, Li = 138 * k, 108 * k
    a = flow(v / ln + 9, t * Lo, w, 30, 3, 21); outer = np.interp(t, (0, .10, .24, .45, .66, .80, 1), (.36, .26, .27, .36, .48, .60, .72)) + .20 * a + .20 * (L - .35)
    b = flow(v / ln + 40, t * Li, w, 26, 4, 31); lee = np.abs(v) / F['hw']; inner = .12 * smooth(lee, .45, 1.0) * smooth(t, .15, .6) + np.interp(t, (0, .10, .28, .48, .72, 1), (.34, .20, .12, .20, .38, .54)) + .19 * b + .12 * (L - .1)
    if 'peel' in F['look']:                                           # the water lines sweep over the crest in long curves, not straight down; right under the lip lies a dark band
        inner = inner + .30 * F['young'] + .10 * (1 - smooth(k, .5, .95)); sg = 1 if F['ay'] >= 0 else -1; a = flow((v + sg * 30 * k * smooth(t, .45, 1.) ** 1.3) / (ln * 1.3) + 9, t * Lo, w, 34, 3, 21); outer = np.minimum(.86, np.interp(t, (0, .10, .24, .45, .66, .80, 1), (.36, .26, .27, .36, .48, .58, .64)) + .22 * a + .22 * (L - .35))
    c = flow(q ** .85 * max(3, 8 * k), t * 120 * k, w, 30, 4, 41, 1.0); cut = np.interp(t, (0, .25, .55, .78, 1), (.32, .36, .46, .58, .70)) + .12 * (q - .5) + .24 * c; cut = np.where(q < .10, .12, cut); cut = np.where((q >= .10) & (q < .24), np.maximum(cut, .58 + .14 * t), cut)
    fo = np.interp(t + F['look']['lace'], (0, .60, .78, .92, 1), (-.5, -.2, .16, .44, .66)) + .75 * a; outer = np.where(fo > .62, np.maximum(outer, .80 + (.3 if 'peel' not in F['look'] else .1) * (fo - .62)), outer)
    T = np.select([S['kind'] == 0, S['kind'] == 1], [inner, outer], cut); return np.clip(T, .02, .999)


# ------------------------------------------------------------------------------------------------ painters
def isl(m, n): c, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4); bad = np.flatnonzero(st[:, 4] < n); return m & ~np.isin(lab, bad[bad > 0])


def shift(a, dx, dy): b = np.zeros_like(a); h, w = a.shape; b[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]; return b


def edge(m, dx, dy): return m & ~shift(m, -dx, -dy)


def flat(lay, m, T, cols, soft=.6, isle=7, keep=None):
    """tone map 0..1 on mask m -> clean flat clusters of the ramp. keep = only these pixels are painted (the rest is hidden)"""
    if not m.any(): return
    ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); a, b, c, d = max(0, ys[0] - 3), min(H, ys[-1] + 4), max(0, xs[0] - 3), min(W, xs[-1] + 4); M = m[a:b, c:d]; t = np.where(M, T[a:b, c:d], 0).astype(np.float32); w = M.astype(np.float32); n = len(cols)
    if soft: t = cv2.GaussianBlur(t, (0, 0), soft) / (cv2.GaussianBlur(w, (0, 0), soft) + 1e-4)
    q = np.where(M, np.clip(t * n, 0, n - 1).astype(np.uint8) + 1, 0).astype(np.uint8); s = cv2.medianBlur(q, 3); q = np.where(M & (s > 0), s, q)
    for l in range(2, n + 1): u = q >= l; q[u & ~isl(u, isle)] = l - 1
    for l in range(n - 1, 0, -1): u = (q <= l) & M; q[u & ~isl(u, isle)] = l + 1
    v = np.ones_like(M) if keep is None else keep[a:b, c:d]
    for i, col in enumerate(cols): lay.put((q == i + 1) & v, col, c, a)


def mend(st, name, n=40):
    """small holes in a layer would let an enemy behind it shine through: they get the colour that is seen there anyway"""
    if name not in st.L or 'back' not in st.L: return
    f, b = st.L[name].a, st.L['back'].a; on = f[..., 3] > 0; h = ~on & (b[..., 3] > 0); c, lab, sz, _ = cv2.connectedComponentsWithStats((~on).astype(np.uint8), connectivity=4); k = h & (sz[lab, 4] < n); f[k] = b[k]; k = ~on & ~h & (sz[lab, 4] < 12); k &= ~st.L['impact'].on() if 'impact' in st.L else True; f[k] = (*RIM, 255)


def outline(lay, on, col=RIM, where=None):
    m = cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on & ~lay.on(); lay.put(m if where is None else m & where, col)


class Suds:
    """thick foam: round lumps in the world (U, V, Z, radius) that melt into billows, hidden by the water in front of them"""
    def __init__(s, view): s.v = view; s.near = np.full((H, W), -1e4, np.float32); s.nx = np.zeros((H, W), np.float32); s.ny = s.nx.copy(); s.n = 0
    def add(s, U, V, Z, r, lift=0.):
        if r < 1.2: return
        x, y, near = s.v(U, V, Z); y -= lift; x0, x1, y0, y1 = max(0, int(x - r)), min(W, int(x + r) + 2), max(0, int(y - r)), min(H, int(y + r) + 2)
        if x0 >= x1 or y0 >= y1: return
        dx = (_gx[y0:y1, x0:x1] - x) / r; dy = (_gy[y0:y1, x0:x1] - y) / r; q = dx * dx + dy * dy; h = np.where(q <= 1, near + 1.18 * r * np.sqrt(np.clip(1 - q, 0, 1)), -1e4); k = h > s.near[y0:y1, x0:x1]; s.near[y0:y1, x0:x1][k] = h[k]; s.nx[y0:y1, x0:x1][k] = dx[k]; s.ny[y0:y1, x0:x1][k] = dy[k]; s.n += 1
    def scr(s, x, y, r, near=0.): Z = 0.; s.v, v = (lambda U, V, Z: (x, y, near)), s.v; s.add(0, 0, 0, r); s.v = v
    def mask(s, S=None, bias=1.5, isle=22): m = s.near > -9e3; m = m if S is None else m & (s.near + bias > S['near']); m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), isle); return ~isl(~m, 16)
    def draw(s, lay, on, cols=FOAM, soft=.6, isle=6, melt=0., up=0.):
        if not on.any(): return
        l = -(.52 * s.nx + .68 * s.ny); l = l if not melt else .35 * l + .9 * cv2.GaussianBlur(np.where(on, l, 0).astype(np.float32), (0, 0), melt); m = blur(np.where(on, 1., 0.).astype(np.float32), 3.2); big = np.clip(-(cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=3) * .5 + cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=3)) * -1.1, -1, 1); T = (.64 + .40 * l + .26 * big) if not melt else .67 + .62 * l + .30 * big; T += up; T[edge(on, 0, 1)] -= .22; T[edge(on, -1, -1)] += .2; flat(lay, on, np.clip(T, .02, .999), cols, soft, isle)


def drop(lay, x, y, r, vx=0., vy=0.):
    """one drop of water: round head in front, tail pulled out by its speed, hard glint"""
    v = math.hypot(vx, vy)
    if r < .9:
        if v > 2.5: lay.line([(x - vx / v * 2, y - vy / v * 2), (x, y)], AQ[4], 1)
        lay.px(x, y, AQ[6]); return
    ux, uy = (vx / v, vy / v) if v > .5 else (0, 1); l = min(r * 2.4, .4 * v); x0, y0 = x - ux * l, y - uy * l
    if r < 1.6: lay.line([(x0, y0), (x, y)], AQ[3], 1); lay.px(x, y, AQ[3], 2); lay.px(x, y, AQ[6]); return
    lay.poly([(x - ux * (l + r), y - uy * (l + r)), (x - uy * r * .8, y + ux * r * .8), (x + uy * r * .8, y - ux * r * .8)], AQ[2]); lay.disc(x, y, r, r, AQ[2]); lay.disc(x - .3 * r, y - .3 * r, r * .62, r * .62, AQ[4]); lay.px(x - r * .5, y - r * .6, AQ[7])


# ------------------------------------------------------------------------------------------------ the running wave
def at(F, j, t, s):
    """a place on the surface: line j (0 inner, 1 outer), t along it, s across -> U, V, Z"""
    U, Z = F['L']; i = int(round((clamp(s, -1, 1) * .5 + .5) * (U.shape[1] - 1))); k = int(round(clamp(t) * (NP - 1))); return float(U[j, i, k]), s * F['hw'], float(Z[j, i, k])


def ridge(F, B):
    """where along the profile the crest stands highest in the picture"""
    U, Z = F['L']; v = B.v
    return Z[1].argmax(1) if getattr(v, 'bend', None) is None else (Z[1] - K * U[1] * v.way(F['s'] * F['hw'])[1][:, None]).argmax(1)


def crestfoam(B, F, T, rel=None, stop=None, n=7):
    """bands of foam: born on the crest, carried over it, thrown off the lip. And the white ridge itself"""
    k = F['size']; kr = .4 + .6 * k + .34 * F['young']; top = ridge(F, B); w = T / N; m = max(6, int(F['hw'] / 2.6)); p_ = lambda s: top[int(round((clamp(s, -1, 1) * .5 + .5) * (len(top) - 1)))] / (NP - 1)
    for i in range(m): s = -1 + 2 * (i + .5) / m; g = .5 + .5 * math.sin(i * 2.7 + 2 * math.pi * w * 2) * math.sin(i * 1.1 + 2 * math.pi * w); U, V, Z = at(F, 1, p_(s) + .015 * math.sin(i * 1.9), s); B.add(U, V, Z - .6 * k, (F['look']['ridge'] + (4.6 - .8 * F['look']['ridge']) * g) * kr * (1 - .3 * s * s))
    if F['hang'] is not None: n = 3
    for i, age, life, r in cyc(T, N, n, 8, 8, rel, stop):
        bend, far_ = r.uniform(-.07, .07), r.uniform(.8, 1.2); u = age / life; c = -.86 + 1.72 * ((i * 3) % n + .5) / n + r.uniform(-.06, .06); wd = r.uniform(.22, .36); sz = r.uniform(4.0, 5.4) * kr * math.sin(math.pi * min(1, .10 + .84 * u)) ** .6; q = r.uniform(-1, 1, (9, 3))
        for j in range(9):
            h = (j - 4) / 4; s = c + wd * (h + .18 * q[j, 2])
            if abs(s) > 1: continue
            t0 = p_(s); t = t0 - .05 + (1.09 - t0) * (u + bend * h * h + (.085 if F['hang'] is None else .035) * q[j, 0]); U, V, Z = at(F, 1, min(1, t), s); over = max(0, t - 1) * 190 * k * (F['hang'] is None); B.add(U + over * .2, V, Z - over - sz * .25, sz * (1 - .5 * h * h) * (1 + .42 * q[j, 1]))


def tailfoam(B, F, T):
    """a broken line of froth where the back slope meets the ground"""
    k = F['size']; n = int(F['hw'] * .5); w = T / N; R = np.random.default_rng(31)
    for i in range(n):
        s = -.94 + 1.88 * (i + .5 + R.uniform(-.4, .4)) / n; r = R.uniform(1.2, 3.4); g = R.uniform(0, 6.28); U, V, Z = at(F, 1, .015, s); B.add(U + R.uniform(-1, 3), V * (1 + .0 * s), .6, r * k * (1 + .25 * math.sin(g + 2 * math.pi * w)))


def drift(B, F, T, rel=None, stop=None, n=12):
    """white water torn off the crest: it stands up over the ridge and falls back"""
    k = F['size']; top = ridge(F, B)
    for i, age, life, r in cyc(T, N, n, (5, 8), 19, rel, stop):
        u = age / life; s = -.9 + 1.8 * ((i * 5) % n + r.uniform(0, 1)) / n; j = top[int(round((s * .5 + .5) * (len(top) - 1)))] / (NP - 1); U, V, Z = at(F, 1, j + r.uniform(0, .10), s); h = r.uniform(5, 12) * k; sz = r.uniform(2.6, 4.2) * k * math.sin(math.pi * min(1, .25 + .75 * u)) ** .7
        for q in range(3): e = q / 2; B.add(U - (2 + 5 * u) * e * k, V + r.uniform(-1, 1), Z + h * 4 * u * (1 - u) * (.4 + .6 * e), sz * (1 - .28 * q))


def lipfoam(B, F, T):
    """the white edge of the lip, with drips that let go of it"""
    k = F['size']; n = max(5, int(F['hw'] / 2.0)); w = T / N; sg = 1 if F['ay'] >= 0 else -1
    for i in range(n):
        s = -1 + 2 * (i + .5) / n; U, V, Z = at(F, 1, 1, s); g = .5 + .5 * math.sin(i * 2.4 + 2 * math.pi * w * 2 + 1.3 * math.sin(i)); thin = 1 - .35 * clamp((s * sg - .6) / .4)
        if F['hang'] is not None: continue
        B.add(U + 1.0 * k, V, Z + (1.5 - 3.5 * g) * k, (2.2 + 2.3 * g) * (.4 + .6 * k) * thin)
    if F['hang'] is None: return
    n = max(9, int(F['hw'] / 1.9))                                    # toward the viewer: one heavy roll of foam hangs over the edge of the lip, in clumps of unequal size, and lets go of torn drips
    for i in range(n):
        s = -1 + 2 * (i + .5) / n; sn = s * sg; b = 2 * math.pi * w; c = .5 + .30 * math.sin(i * .83 + b) + .20 * math.sin(i * 1.9 - b + 1); end = (1 - .55 * smooth(sn, .5, 1.)) * (1 - .25 * smooth(-sn, .6, 1.)); g = .5 + .5 * math.sin(i * 2.4 - b * 2); U, V, Z = at(F, 1, 1, s); q = k * end * F['look'].get('lip', 1.)
        for up, r in ((0., 3.0 + 1.6 * g), (3.4, 3.2 + 2.4 * c), (7.2, 5.4 * c - .6)): B.add(U + 1.4 * k, V + .8 * math.sin(i * 3.1 + up), Z + (up * (.55 + .45 * c) + 1. - 2.0 * g * (up == 0)) * q, r * (.35 + .65 * k) * end)


def broken(F, s, w):
    """the foam at the foot seen from the front: clumps of unequal size, the biggest where the lip comes down, thin or torn open between them"""
    P = F['look']['peel']['heap']; sn = s * (1 if F['ay'] >= 0 else -1); g = .30
    for i, (at_, wd, up) in enumerate(((-.98, .12, .80), (-.62, .13, .50), (P[0], P[1] * .42, .95), (.16, .07, .30), (.42, .12, .62), (.80, .08, .35), (1.02, .08, .30))): g += up * (1 + .18 * math.sin(2 * math.pi * w + i * 2.2)) * math.exp(-((sn - at_ - .02 * math.sin(2 * math.pi * w + i * 1.7)) / wd) ** 2)
    return min(1.35, g + .35 * F['young'])


def footfoam(B, F, T, ends=True):
    """white water that tumbles over itself along the foot"""
    sg = 1 if F['ay'] >= 0 else -1; k = (.18 + .82 * F['size'] + .26 * F['young']) * F['look']['foot']; w = T / N; R = np.random.default_rng(12)
    for row, (n, r0, r1, back_, tum) in enumerate(((int(F['hw'] * .40), 4.2, 6.4, 2.5, 2.6), (int(F['hw'] * .62), 2.4, 4.2, -2.2, 3.4))):      # big billows behind, small ones tumbling in front
        for i in range(n):
            s = -1.06 + 2.12 * (i + .5 + R.uniform(-.35, .35)) / n; r = R.uniform(r0, r1) * k * (1 - .38 * abs(s) ** 3); g = R.uniform(0, 1); U, V, Z = at(F, 0, 0, s); V = s * F['hw']; U -= max(0, s * s - 1) * F['look']['bow'][0] * F['hw']
            if 'peel' in F['look']: r *= broken(F, s, w)
            a = 2 * math.pi * (g - w * (1 + row)); b = 2 * math.pi * (g * 3.7 - w); B.add(U - back_ * k + tum * k * math.cos(a), V + 1.2 * math.sin(b), max(0, r * .42 + tum * .8 * k * math.sin(a)), r * (1 + .16 * math.sin(a)))
    if ends and F['look']['ends']:
        for e in (-1, 1):                                             # along the ground of the two ends, in lumps, thinner toward the tail
            a, b = at(F, 0, 0, e)[0], at(F, 1, .06, e)[0]; m = max(4, int((a - b) / 4.6))
            for i in range(m): u = (i + .5) / m; g = .5 + .5 * math.sin(i * 2.3 - 2 * math.pi * w * 2) * math.cos(i * .9 + 2 * math.pi * w); z = ((i * 11) % 7) / 6; thin = 1 if 'peel' not in F['look'] else .62 + 1.0 * max(0, math.sin(i * 1.37 + .6 + .5 * math.sin(2 * math.pi * w))) ** 2 * (e * sg > 0); B.add(lerp(a, b, u), e * F['hw'], .4, thin * (1.1 + (1.2 + 2.6 * g) * (1 - u) ** .7 + 1.6 * z * (1 - u)) * k)


def spray(lay, F, vw, T, rel=None, stop=None, n=22):
    k = F['size']
    for i, age, life, r in cyc(T, N, n, (8, 12), 77, rel, stop):
        s = r.uniform(-.95, .95); U, V, Z = at(F, 1, r.uniform(.70, .98), s); vu, vv, vz = r.uniform(-1.6, 2.4), r.uniform(-1.2, 1.2), r.uniform(2.0, 4.6) * (.6 + .4 * k); z = Z + 3 + vz * age - .42 * age * age
        if z < 1: continue
        p = vw(U + vu * age, V + vv * age, z); q = vw(U + vu * (age - 1), V + vv * (age - 1), z - vz + .42 * (2 * age - 1)); drop(lay, p[0], p[1], r.choice((.6, .6, 1.2, 1.2, 2.0)) * (1 if age < life * .8 else .7), p[0] - q[0], p[1] - q[1])


def castshadow(st, F, vw):
    U, Z = F['L']; V = np.broadcast_to((F['s'] * F['hw'])[None, :, None], U.shape); x, y, _ = vw(U, V, 0 * Z); m = np.zeros((H, W), np.uint8); x = np.rint(x + .30 * Z).astype(int).ravel(); y = np.rint(y + .12 * Z + 1).astype(int).ravel(); ok = (x >= 0) & (x < W) & (y >= 0) & (y < H); m[y[ok], x[ok]] = 1
    m = cv2.medianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), 5).astype(bool); m = m if vw.bend is None else cv2.GaussianBlur(m.astype(np.float32), (0, 0), 6) > .5; st.shadow.a[m] = (14, 9, 26, int(.36 * 255))


def wave(st, d, T, hw, size, curl, u0=0., tail=1.0, behind=False, rel=None, stop=None, sink=1.0, foam=1.0, wake_=None):
    """the whole breaker. back = the hollow, front = back slope, lip, cut end and all foam: the game may draw swallowed enemies between the two"""
    F = form(d, (T / N) % 1.0, hw * WIDE, size, curl, tail, sink=sink); F['ay'] = d.ay; F['L'] = lines(F); S = surface(d, F, u0); vw = S['view']; castshadow(st, F, vw); w_ = S['on']
    B = Suds(vw); crestfoam(B, F, T, rel, stop); lipfoam(B, F, T); footfoam(B, F, T); tailfoam(B, F, T); drift(B, F, T, rel, stop); fm = B.mask(S); on = w_ | fm; far = w_ & (S['kind'] == 0); T_ = tones(S, F)
    if wake_: wake(st, d, F, T, u0, on, *wake_)
    flat(st.back, w_, T_, AQ, keep=far & ~fm); lay = st.back if behind else st.front; flat(lay, w_, T_, AQ, keep=~far); hi = isl(edge(w_, -1, -1) & ~fm, 4); lay.put(hi & ~far & (S['z'] > 5), AQ[6]); B.draw(lay, fm, up=.12 if F['hang'] is not None else 0.)
    rim = cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on
    tl = cv2.dilate((w_ & (S['kind'] > 0) & (S['t'] < .14) & (S['z'] < 8)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    if wake_ and 'trail' in st.L: rim &= ~(st.trail.on() & tl)
    lay.put(rim, RIM); mend(st, 'front') if not d.away else None; spray(st.debris, F, vw, T, rel, stop); st.debris.cut(on); return F, S, on


# ------------------------------------------------------------------------------------------------ water on the ground
def stain(st, m, a=.30, col='#1b1633'): lay = st.ground; lay.alpha = a; k = m & ~lay.on(); lay.put(k, hx(col)); lay.alpha = 1.0


def film(lay, m, tone, foam=None, body=None):
    """thin water on the ground: flat tones, light far rim, dark near rim; foam = mask of white patches"""
    if not m.any(): return
    flat(lay, m, np.clip(tone, .02, .7), AQ[:7], .5, 9); lay.put(isl(edge(m, 0, 1), 3), AQ[1]); e = edge(m, 0, -1); e = e if body is None else e & ~shift(body, 0, 1) & ~shift(body, 0, 2); lay.put(isl(e, 3), AQ[5])
    if foam is not None: q = isl(foam & m & ~edge(m, 0, 1), 8); lay.put(shift(q, 0, 1) & m & ~q, AQ[2]); lay.put(q, FOAM[2]); lay.put(q & (shift(q, 0, 1) | shift(q, 1, 0)) & (shift(q, 0, -1) | shift(q, -1, 0)), FOAM[3])


def wake(st, d, F, T, u0, body, born=-999., short=0.):
    """what the running wave leaves behind it. The pattern lies still on the ground: in the picture it runs back by SPEED px per frame. born = where the wave started (px from its front): nothing behind that"""
    long = F['look']['film']; u, v = d.field(); u = u - u0; U, Z = F['L']; sc = 1 / math.hypot(d.dx, d.dy / K); hw = F['hw']; sv, ut = F['s'] * hw, U[1].min(1) * sc
    if 'bend' in F['look']: q = View(d, 0, F)(U[1].min(1), sv, 0 * sv); ut, sv = d.inv(q[0], q[1]); o = np.argsort(sv); sv, ut = sv[o], ut[o]; mid, hw = (sv[0] + sv[-1]) / 2, (sv[-1] - sv[0]) / 2; v = v - mid; sv = sv - mid
    tail = np.interp(np.clip(v, -hw, hw), sv, ut); b = tail - u; x = u + SPEED * T; side = np.abs(v) / hw / (1 + .9 * F['look']['fan']); n1 = wavp(51, x / 24, v / 13, 5, 64); n2 = wavp(52, x / 12, v / 7, 10, 64); ok = (b > -12 + 18 * smooth(side, .80, 1.0)) & (u > born); g = np.clip(b / long + short, -.2, 2)
    far = smooth(u - born, 0, 9); q = side * (1 + .35 * np.clip(g, 0, 1)); m = cv2.medianBlur((ok & (1.12 - .80 * g - .80 * q ** 8 + .13 * n1 + .05 * n2 > .34) & (far > .2)).astype(np.uint8), 5).astype(bool); wet = m
    rag = .34 * wavp(56, v / 5.5, x / 40, 64, 3) if F['look'].get('near_her') else 0      # E, W: short, it runs out in torn tongues
    m = ok & ((1.00 - 1.15 * g - .70 * q ** 8 + .22 * n1 + .13 * n2 + rag) * far > .42) & (b < 999. if not F['look'].get('near_her') else b < long); m = isl(cv2.medianBlur(m.astype(np.uint8), 5).astype(bool), 24) & ~body; wet &= cv2.dilate((m | body).astype(np.uint8), np.ones((7, 5), np.uint8)).astype(bool) if F['look'].get('near_her') else True; stain(st, isl(wet, 40) & ~body); n3 = wavp(54, x / 10, v / 7, 12, 64) + .35 * wavp(55, x / 5, v / 4, 24, 64)
    film(st.trail, m, .52 - .06 * np.clip(g, 0, 1) + .07 * n1 + .06 * wavp(53, x / 20, v / 5, 6, 64), np.abs(n3) < .30 - .24 * np.clip(g, 0, 1), body)


START = {3: (15, .26, .20, .45), 4: (18, .38, .45, .46), 5: (21, .50, .65, .48)}                      # frame: half width, size, curl, length of the tail
STRIKE = {'N': (62, 64, 67, 70, 72), 'NE': (68, 70, 72, 74, 76), 'E': (42, 46, 50, 55, 60), 'SE': (44, 47, 51, 55, 60), 'S': (38, 42, 47, 53, 60)}      # px from her: where the gush strikes (frame 2) and where the front stands (frames 3-5); last: where the running wave takes over
for a_, b_ in (('W', 'E'), ('NW', 'NE'), ('SW', 'SE')): STRIKE[a_] = STRIKE[b_]
GROW = ((25, .60, .75, .45), (29, .70, .83, .52), (33, .79, .90, .62), (36.5, .87, .95, .74), (39.5, .94, 1., .88), (41, .98, 1., .98))
REL = -10


def crest(d, on, k):
    if not d.near: return FX, FY - 69 * k
    y = int(np.flatnonzero(on.any(1))[0]) + 3; return float(np.flatnonzero(on[y]).mean()), y


def forward(d, phase, f):
    st = Stage()
    if phase == 'start': begin(st, d, f); return st
    st.mark('wave_front_ground', FX, FY)
    if phase == 'grow': hw, k, c, tl_ = GROW[f]; on = wave(st, d, f - 6, hw, k, c, rel=REL, tail=tl_, wake_=(-(28 + 10 * f),))[2]; st.mark('crest', *crest(d, on, k))
    if phase == 'crash': st.mark('impact_center', FX, FY); st.mark('max_reach', *d.P(76 / math.hypot(d.dx, d.dy / K))); crash(st, d, f); return st
    if phase == 'puddles': pool(st, d, f / PH['puddles'][0], FULL); return st
    if phase == 'puddles_end': k = (f + 1) / PH['puddles_end'][0]; pool(st, d, (f + 1) * .8 / 16, FULL * (1 - k * 1.1), foam=max(0, 1 - 1.6 * k), wet=clamp((1 - k) * 2.2)); return st
    if phase == 'travel': on = wave(st, d, f, HALF[1], 1.0, 1.0, wake_=(-999.,))[2]; st.mark('crest', *crest(d, on, 1.))
    return st


WATERY = [AQ[1], AQ[2], AQ[3], AQ[4], AQ[5], AQ[6]]


def begin(st, d, f):
    """frames 0-1: water runs together in her raised hand, the ground stays dry. Frame 2: she thrusts the hand forward and a gush of water leaves it and strikes the ground in front of her. Frames 3-5: the wave rises out of the place it strikes, the last of the gush flies into its back"""
    st.mark('caster_feet', FX, FY); hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(4); out = math.atan2(hy_ - FY + 24, hx_ - FX)
    for i in range(12):                                               # drops fly in from all sides
        a, r0, o = out + R.uniform(-1.5, 1.1), R.uniform(16, 30), R.uniform(-1.6, 1.0); t = (f - o) / 2.6; r = (0, 4.0)[min(f, 1)]
        if 0 <= t < 1 and f < 2: q = r0 * (1 - t) ** 1.2 + r * .8; e = a + .9 * t - .4; e0 = e - .25; q0 = q + 5; x, y = hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .85; x0, y0 = hx_ + math.cos(e0) * q0, hy_ + math.sin(e0) * q0 * .85; drop(lay, x, y, (1.1, 1.5, .6)[i % 3], x - x0, y - y0)
    B = Suds(None)
    if f < 2:
        u = STRIKE[d.name][0]
        if f:
            B.scr(hx_, hy_, 4.4)
            for j in range(2):                                        # two strands that wind into the ball
                for q in range(12): e = f * 1.7 + j * math.pi - q * .20; B.scr(hx_ + math.cos(e) * (4.2 + q * .42), hy_ + math.sin(e) * (4.2 + q * .42) * .72, 2.3 - q * .11)
        m = B.mask(isle=8); B.draw(lay, m, WATERY); outline(lay, m); st.mark('wave_front_ground', *d.P(u)); return
    u = STRIKE[d.name][f - 2]; st.mark('wave_front_ground', *d.P(u)); x1, y1 = d.P(u)
    if f > 2: hw, k, c, tl_ = START[f]; F, S, on = wave(st, d, f - 12, hw, k, c, u0=u, rel=REL, tail=tl_, behind=d.away); U, V, Z = at(F, 1, (0, .55, .50, .44)[f - 2], 0); x1, y1, _ = View(d, u)(U, V, Z)
    elif not d.near: U, V = d.field(); film(st.residue, ((U - u) / 11) ** 2 + (V / 14) ** 2 + .25 * wavp(71, U / 7, V / 7) < 1, np.full((H, W), .45, np.float32))
    if d.near: thrown(st, d, f, lay, hx_, hy_, *d.P(u), on if f > 2 else None); return
    # the gush: three strands that wind round each other, thin at her palm, thick where it strikes
    rise = {'N': 17, 'NE': 13, 'E': 7, 'SE': 3, 'S': 1}[{'NW': 'NE', 'W': 'E', 'SW': 'SE'}.get(d.name, d.name)]; a0 = (0, 0, 0, .42)[f - 2]; wide = (3.1, 3.5, 2.9, 2.5)[f - 2] * (1 if d.near else .86); l = math.hypot(x1 - hx_, y1 - hy_) + rise; C = Suds(None)
    path = lambda q: (lerp(hx_, x1, q), lerp(hy_, y1, q) - rise * 4 * q * (1 - q))
    for q in np.linspace(a0, 1, 80) if f < 5 or not d.away else ():
        x, y = path(q); x2, y2 = path(q + .02); v = math.hypot(x2 - x, y2 - y) + 1e-6; nx_, ny_ = -(y2 - y) / v, (x2 - x) / v; g = (q - a0) / (1 - a0); w_ = wide * (.50 + .62 * q) * (1 + .20 * math.sin(q * l * .42 - f * 2.6)) * (1 if f < 5 else min(1, .2 + 1.8 * g)); w_ = max(w_, 1.9) if f < 5 else w_; sw = .8 + 2.2 * q
        for h in range(3): e = q * l * .15 - f * 2.1 + h * 2.094; B.scr(x + nx_ * math.sin(e) * sw, y + ny_ * math.sin(e) * sw, w_ * (.90 + .12 * math.cos(e)), 2.6 * math.cos(e))
        e = math.sin(q * l * .30 + f * 1.9)                           # froth rides on its edges in patches
        if e > .45 and q > .12: sd = 1 if math.sin(q * l * .15 + f) > 0 else -1; C.scr(x + nx_ * sd * (w_ + sw * .5), y + ny_ * sd * (w_ + sw * .5), 1.2 + 1.3 * (e - .45), 1)
    for i in range(9 if f < 5 else 5):                                # drops peel off it
        q = a0 + (1 - a0) * (i + R.uniform(.2, .9)) / 9; x, y = path(q); x2, y2 = path(q + .05); v = math.hypot(x2 - x, y2 - y) + 1e-6; sd = (-1, 1)[i % 2] * R.uniform(5.5, 9.5); drop(st.debris, x - (y2 - y) / v * sd, y + (x2 - x) / v * sd, (1.2, .6, 1.8)[i % 3], (x2 - x) / v * 5, (y2 - y) / v * 5)
    if f < 5:                                                         # it bursts out of the palm: torn tongues of spray to the sides
        x2, y2 = path(.12); e0 = math.atan2(y2 - hy_, x2 - hx_)
        for i, (e, k) in enumerate(((1.15, 1.), (-1.15, .9), (1.9, .62), (-2.0, .7), (2.8, .45))):
            for q in range(5): k2 = k * (1, .85, .6)[f - 2]; C.scr(hx_ + math.cos(e0 + e) * (1.5 + 1.75 * q * k2), hy_ + math.sin(e0 + e) * (1.5 + 1.75 * q * k2) * .9, (2.3 - .33 * q) * (1, .9, .8)[f - 2], 1)
    o, up = (9.5, 7.5, 6., 4.5)[f - 2], (9, 7, 5, 3)[f - 2]           # and strikes in a crown of spray
    for i in range(9 if f < 5 else 0):
        e = 2 * math.pi * i / 9 + f * .4; hi = up * (.55 + .45 * math.sin(i * 2.6 + f)) * (1 if math.sin(e) < .3 else .5)
        for q in range(5): C.scr(x1 + math.cos(e) * o * (.75 + .09 * q), y1 + math.sin(e) * o * .5 - hi * q / 4, 2.9 - .36 * q, 5 * math.sin(e))
    for i in range(16):
        a, v, b = R.uniform(-2.9, -.25), R.uniform(3, 7.5), R.uniform(1.6, 3.4); t = f + .5 - b
        if t > 0 and t < 2.6: x, y = x1 + math.cos(a) * v * t, y1 - 4 + math.sin(a) * v * t + .9 * t * t; drop(st.debris, x, y, (.6, 1.2, 1.9)[i % 3], math.cos(a) * v, math.sin(a) * v + 1.8 * t)
    m, w = B.mask(isle=8), C.mask(isle=8); w &= ~(m & (B.near > C.near + 4)); lay.cut(m | w); B.draw(lay, m & ~w, WATERY); C.draw(lay, w); outline(lay, m | w); st.debris.cut(m | w)


BLUE = [AQ[1], AQ[2], AQ[3], AQ[3], AQ[4], AQ[5]]
THROW = {2: (0., .70), 3: (.14, 1.0), 4: (.52, 1.04), 5: (.84, 1.06)}        # frame: where on its way the thrown water begins and ends


def thrown(st, d, f, lay, hx_, hy_, x1, y1, body):
    """S, SE, SW: a handful of water flung out of her hand in an arc. Thin at the hand, it twists, widens and tears into tongues and drops; from frame 4 on it has left the hand. body = the wave that rises in front of it.
    In S it flies straight at the viewer (fan): strongly foreshortened, a burst that opens wide on all sides while it comes closer, its thick tongues and biggest drops low in the picture, held to the hand only by a thin neck"""
    fan = d.name == 'S' and f < 4
    a0, b0 = THROW[f]; sx = {'SE': 1, 'S': 1, 'SW': -1}[d.name]; cx, cy = {'S': (hx_ + 19, hy_ - 4) , 'SE': (hx_ + 30, hy_ - 14), 'SW': (hx_ - 30, hy_ - 14)}[d.name]; R = np.random.default_rng(41); B, C = Suds(None), Suds(None); shine = []
    def path(q): m = 1 - q; return m * m * hx_ + 2 * m * q * cx + q * q * x1, m * m * hy_ + 2 * m * q * cy + q * q * y1
    def side(q): x, y = path(q); x2, y2 = path(q + .02); v = math.hypot(x2 - x, y2 - y) + 1e-6; return x, y, (x2 - x) / v, (y2 - y) / v
    def lane(j, q):
        tw = q * 7.6 - f * 1.5 + j * 1.05; return tw, math.sin(tw) * (1.0 + 1.9 * q) * (1 - .75 * q) + (-1.06, -.80, -.12, .06, .26, 1.04)[j] * (15.5 if f < 4 else 12.5) * q ** 1.12 + 1.9 * q * math.sin(q * 11 + j * 1.9 - f * 1.3)
    for j in range(0 if fan else 6):                                  # the strands wind round each other and run apart the further they are
        end = b0 - (.14, .03, .17, .0, .09, .21)[j] * (1 if f < 4 else .5); beg = a0 + (.10, .03, .0, .07, .02, .13)[j] * (f > 3); n = 44; hd = (2.5, 3.0, 2.2, 3.1, 2.6, 2.0)[j]
        if end <= beg: continue
        for i in range(n + 1):
            u = i / n; q = lerp(beg, end, u); x, y, tx, ty = side(q); tw, off = lane(j, q); r = (1.0 + 1.45 * q * (1.5, .9, 1.25, 1.6, .8, 1.3)[j]) * (1 - .22 * math.sin(math.pi * clamp((u - .45) / .4))) * (min(1, .25 + 2.0 * u) if a0 else 1) * (1 + .16 * math.sin(u * 10 + j * 2 - f * 2)); r = lerp(r, hd * (.5 + .5 * q), smooth(u, .74, .95)) * (1 if u < .96 else .8); X, Y = x - ty * off, y + tx * off
            r *= 1 + .62 * smooth(q, .42, .85) * math.sin(q * 30 + j * 2.4 - f * 1.7)      # further out it pinches off into drops
            if r < 1.3 and q > .45: continue
            B.scr(X, Y, max(1.21, r), 2.2 * math.cos(tw))
            if math.cos(tw) > .1 and j % 2 and (i + 5 * j) % 22 < 13: shine.append((X - .5 * r, Y - .4 * r))
        x, y, tx, ty = side(end); _, off = lane(j, end); X, Y = x - ty * off, y + tx * off; k = (j - 2.5) / 2.5      # a torn tip of foam and a drop in front of every tongue
        if f < 5:
            if j in (1, 3, 4): C.scr(X + tx * 1.6, Y + ty * 1.6, 2.0, 4); C.scr(X + tx * 3.2 - ty * k, Y + ty * 3.2 + tx * k, 1.4, 4)
            l = 6.5 + 2.5 * ((j * 3) % 4); drop(st.debris, X + tx * l - ty * k * 4, Y + ty * l + tx * k * 4, (1.2, 2.0, .6, 1.9, 1.2, 1.2)[j], tx * 6 - ty * k * 2, ty * 6 + tx * k * 2)
    for i in range(0 if fan else 16):                                 # drops that the throw flings outward: each flies on its own way
        q0, sd, v0, b = R.uniform(.25, .95), R.uniform(-1, 1), R.uniform(.8, 1.25), R.uniform(1.4, 3.2); t = f + .4 - b
        if not 0 < t < 2.6: continue
        x, y, tx, ty = side(q0 * min(1, .55 + .2 * t)); w_ = (3 + 11 * q0) * sd * (1 + .25 * t); vx, vy = tx * 6 * v0 - ty * sd * 3, ty * 6 * v0 + tx * sd * 3; drop(st.debris, x - ty * w_ + vx * t * .55, y + tx * w_ + vy * t * .55 + .5 * t * t, (.6, 1.2, 1.9, 1.2)[i % 4], vx, vy + t)
    if fan:
        bx, by, size = {2: (hx_ - 5, hy_ + 32, 21.), 3: (x1 + 2, y1 - 3, 35.)}[f]; r_ = np.random.default_rng(58); u0 = {2: 0., 3: .34}[f]
        for i in range(46):                                           # the neck
            u = i / 45; q = lerp(u0, 1, u); x, y = lerp(hx_, bx, q) + 6 * math.sin(math.pi * q), lerp(hy_, by, q); r = (1.3 + 4.4 * q ** 1.7) * (min(1, .12 + 1.5 * u) if u0 else 1)
            for e in (0, math.pi): tw = q * 9 - f * 1.5 + e; B.scr(x + math.sin(tw) * (.7 + 2.2 * q) * min(1, .1 + 1.4 * u if u0 else 1), y, max(1.21, r * .8), 2 * math.cos(tw) - 4)
        for i in range(90):                                           # the middle of the burst: a lumpy sheet
            a, q = r_.uniform(0, 6.28), r_.uniform(0, 1) ** .6 * .46; B.scr(bx + math.cos(a) * q * size, by + math.sin(a) * q * size * .72, size * (.10 + .10 * r_.uniform(0, 1)), 3 * math.sin(a) + 2 * r_.uniform(-1, 1))
        J = 17
        for j in range(J):                                            # tongues on all sides, curved, of very different length
            a = 2 * math.pi * (j + r_.uniform(-.28, .28)) / J + .2; low = .5 + .5 * math.sin(a); long = size * (.62 + .22 * low + (.46, .06, .28)[j % 3] * r_.uniform(.6, 1.1)); w_ = (.12 + .085 * low) * size * r_.uniform(.8, 1.2); long *= 1 - .20 * low * (f == 3); bend = r_.uniform(-.40, .40)
            pos = lambda u: (bx + math.cos(a + bend * u) * long * u, by + math.sin(a + bend * u) * long * u * .74 + 2.5 * u * u)
            for i in range(34):
                u = lerp(.25, 1, i / 33); x, y = pos(u); r = w_ * (1 - u) ** .75 * (1 + .20 * math.sin(u * 12 + j)) + .5; tear = .52 + .10 * (j * 5 % 4) / 3
                if f == 3 and tear < u: r = w_ * .62 * math.sin(math.pi * clamp((u - tear - .09) / (.91 - tear))) ** .8 if u > tear + .09 else 0      # they have torn off: long drops fly on
                if r < 1 and f == 3: continue
                B.scr(x, y, max(1.21, r), 5 * math.sin(a))
                if j % 3 == 0 and .35 < u < .8: shine.append((x - .4 * r, y - .4 * r))
            if j % 3 == 1 and f == 2: x, y = pos(.80); C.scr(x, y, max(1.3, w_ * .50), 7); x, y = pos(.93); C.scr(x, y, max(1.25, w_ * .34), 7)
            r = (1.0 + 2.9 * low ** 1.5 * r_.uniform(.45, 1.15)) * (.62 + .38 * (f == 3)); q = 1.16 + .16 * r_.uniform(0, 1)
            for i in range(3): x, y = pos(q - .055 * i); B.scr(x, y, max(1.21, r * (1, .8, .5)[i]), 6)
            for i in range(2): x, y = pos(1.05 + .45 * r_.uniform(0, 1)); drop(st.debris, x + r_.uniform(-3, 3), y + r_.uniform(-3, 3), (.6, 1.2, 1.7)[(i + j) % 3], math.cos(a) * 6, math.sin(a) * 6)
    if f in (2, 3):                                                   # it bursts out between her fingers
        _, _, tx, ty = side(.02); e0 = math.atan2(ty, tx)
        for e, k in ((1.0, 1.), (-1.1, .8), (2.0, .55)):
            for i in range(4): k2 = k * (1, .6)[f - 2]; C.scr(hx_ + math.cos(e0 + e) * (1.2 + 1.8 * i * k2), hy_ + math.sin(e0 + e) * (1.2 + 1.8 * i * k2) * .9, (1.9 - .28 * i) * (1, .85)[f - 2], 2)
        if fan and f == 3:
            for i, (dx_, dy_) in enumerate(((1, 8), (3, 13), (1, 18), (4, 23))): drop(st.debris, hx_ + dx_, hy_ + dy_, (1.2, .6, 1.7, 1.2)[i], 0, 7)
        if f == 3:                                                    # only a thread still hangs on the hand
            for i in range(12): x, y, _, _ = side(a0 * i / 11); B.scr(x, y, 1.21 + .4 * (i / 11), 0)
    if f == 4 and d.name == 'S':                                      # what was torn off flies on to the sides and at the viewer
        r_ = np.random.default_rng(59)
        for j in range(13): a = 2 * math.pi * j / 13 + r_.uniform(-.2, .2); low = .5 + .5 * math.sin(a); k = r_.uniform(39, 50); x, y = x1 + 2 + math.cos(a) * k, y1 - 3 + math.sin(a) * k * .74 + 4; drop(st.debris, x, y, (.8 + 2.2 * low) * r_.uniform(.5, 1), math.cos(a) * 8, math.sin(a) * 5 + 4)
    if f == 4:                                                        # the last drops let go of the hand
        for i in range(5): x, y, tx, ty = side(.08 + .085 * i); drop(st.debris, x + (-1, 1, 0, -1, 1)[i] * 1.5, y, (.6, 1.2, .6, 1.2, 1.9)[i], tx * 5, ty * 5)
    if f > 2:                                                         # where it strikes: tongues of spray behind the wave, all of different height
        top = np.flatnonzero(body[:, int(x1) - 2:int(x1) + 3].any(1))[0]
        for i, (e, h) in enumerate(((-2.65, 10), (-2.1, 15), (-1.35, 8), (-.80, 16), (-.35, 11))):
            h = h * (.0, .9, 1.0, .6)[f - 2] * (1 + .15 * math.sin(i * 3 + f))
            for q in range(8): g = q / 7; (C if g > .66 else B).scr(x1 + math.cos(e) * (7 + h * .9 * g), top + 5 + math.sin(e) * h * 1.2 * g + 3 * g * g * (f - 2), 2.6 - 1.4 * g, 3)
    else: x, y = d.P(STRIKE[d.name][0] * .9); st.shade(x, y, 9, 5.5)
    m, w = B.mask(isle=6), C.mask(isle=4); w &= ~(m & (B.near > C.near + 3)); m = (B.near > -9e3) & isl(B.near > -9e3, 6) if f < 5 else m; al = m | w; whole = isl(cv2.morphologyEx(al.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool), 4); whole |= ~isl(~whole, 14); lay.put(whole & ~al, AQ[2]); B.draw(lay, m & ~w, BLUE, .5, 5); C.draw(lay, w)
    al = whole; e = edge(al, sx, 0) & m & (wavp(73, _gx / 5 + f, _gy / 5 - f * .7) > .0) & ~w; lay.put(isl(e, 2), FOAM[3]); hi = np.zeros((H, W), bool)
    for x, y in shine: hi[int(round(y)), int(round(x))] = True
    lay.put(isl(hi & m & ~w & ~edge(m, -1, 0) & ~edge(m, 1, 0), 3), AQ[6]); outline(lay, al)
    if body is not None: own = cv2.dilate(body.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool); b = own if fan else np.maximum.accumulate(own, 0) | (_gy > y1 - 9); lay.cut(b); lay.cut(lay.on() & ~isl(lay.on(), 14)); st.debris.cut(own if d.name == 'S' else b)      # it falls in behind the wave
    st.debris.cut(lay.on())


# ------------------------------------------------------------------------------------------------ it breaks
CRASH = ((8, 1.45, 1.0), (15, 1.9, .98), (21, 2.0, .86), (26, 2.0, .68), (30, 2.0, .48), (33, 2.0, .30), (35, 2.0, .16))      # front px, curl (above 1 it closes), height
RUNOUT = (4, 14, 27, 40, 51, 60, 66, 71, 74, 76, 77, 78, 78, 78)                                                               # how far the water has run (world px)


@lru_cache(None)
def burst():
    """the white water, thrown once: (born, s along the crest, U, V drift, speeds, radius, life, kind) kind 0 = billow, 1 = jet"""
    r = np.random.default_rng(17); L = []
    for i in range(96):
        b = float(r.choice((.4, .8, 1.2, 1.2, 2, 2, 3, 3, 4))); s = r.uniform(-1, 1); e = 1 - .45 * s * s; L.append((b + r.uniform(0, .8), s, r.uniform(0, 20) - 2 * b, r.uniform(-1.4, 1.4) + 1.8 * s, r.uniform(.4, 4.6) * e, r.uniform(2.6, 8.2) * e, r.uniform(5.4, 9.6) * (.7 + .3 * e), r.uniform(6, 9), 0))
    for i in range(6):                                                # plumes: six crowns of three torn jets
        s = -.86 + 1.72 * (i + r.uniform(.2, .8)) / 6; e = (1 - .40 * s * s) * (.80, 1, .70)[i % 3]; b = .8 + r.uniform(0, 1.4); U0 = r.uniform(0, 12); vu = r.uniform(.6, 5.0)
        for k in (-1, 0, 1): L.append((b + .5 * abs(k), s + .03 * k, U0, r.uniform(-.6, .6) + 3.2 * s + 2.7 * k, vu + r.uniform(-1.2, 1.2), 15.4 * e * (1 - abs(k) * r.uniform(.18, .40)), (6.4 - 1.5 * abs(k)) * (.6 + .4 * e), r.uniform(7, 8.5), 1))
    for i in range(30): u = r.uniform(0, 1); L.append((1.6 + 2.4 * u + r.uniform(0, .8), (-1, 1)[i % 2] * r.uniform(.72, 1.06), 10 - 44 * u, r.uniform(0, 1.6) * (-1, 1)[i % 2], r.uniform(1, 4), r.uniform(1.5, 6) * (1 - .5 * u), r.uniform(3.2, 7.0) * (1 - .45 * u), r.uniform(4, 6.5) * (1 - .3 * u), 0))      # the cut ends fall apart
    return L


def whitewater(B, C, d, f, hw):
    """B = foam, C = the blue water under it"""
    bow = np.mean(LOOK[d.name]['bow']); L = LOOK[d.name]; v0 = B.v
    if 'bend' in L:                                                   # the open end with its tail falls apart where it stands
        r = np.random.default_rng(37); G = dict(look=L, hw=hw * L['peel']['wide'], size=1.); sg = 1 if d.ay >= 0 else -1
        for i in range(44):
            u = r.uniform(0, 1) ** 1.3; b, vz, life, rad, vv = 1.2 + 1.9 * u + r.uniform(0, .6), r.uniform(1.5, 5.5) * (1 - .4 * u), r.uniform(5, 8) * (1 - .25 * u), r.uniform(4.4, 8.4) * (1 - .40 * u), r.uniform(.2, 1.4); a = f + .6 - b
            if not 0 <= a < life: continue
            B.v = C.v = View(d, np.interp(b, range(7), [q[0] for q in CRASH]), G); z = 2 + vz * a - .72 * a * a; q = a / life; R_ = rad * math.sin(math.pi * min(1, .24 + .76 * q)) ** .6; U, V = 10 - 62 * u, sg * G['hw'] * (.98 - .25 * r.uniform(0, 1)) + sg * vv * a; B.add(U, V, max(0, z) + R_ * .3, R_); C.add(U - 1.2, V, max(0, z - R_ * .25), R_ * 1.12 if q < .7 else 0)
        B.v = C.v = v0
    for i_, (b, s, U0, vv, vu, vz, rad, life, kind) in enumerate(burst()):
        a = f + .6 - b
        if not 0 <= a < life: continue
        u = a / life; U0 = U0 + np.interp(b, range(7), [q[0] for q in CRASH]) - bow * hw * s * s; g = 1.45
        for q in range(22 if kind else 1):                            # a plume is a stream: every lump left a little later than the one above it, so it bends over as it falls
            aq = a * (1 - q * .043); z = 2 + vz * aq - .5 * g * aq * aq; x = U0 + vu * (1 - .90 ** aq) / .105; y = s * hw + vv * (1 - .9 ** aq) / .105; r = rad * math.sin(math.pi * min(1, .24 + .76 * u)) ** .6 * ((.26 + .74 * (q / 21) ** .8 + .10 * math.sin(q * 1.1 + i_ * 2)) if kind else 1)
            if z < 0:
                if kind and q < 10: continue                          # what has fallen is gone
                z = 0; r *= .85
            if kind and (r < 1.5 or (a > 2.6 and 2 + i_ % 2 < q < 5 + i_ % 2)): continue      # the tip tears off
            B.add(x, y, z + r * .3, r); C.add(x - 1.2, y + .6, max(0, z - r * .25), r * 1.12 if u < .7 else 0)
    k = (0, 0, 2.4, 4.2, 5.4, 6.0, 6.0, 5.6, 5.0, 4.2, 3.4, 2.6, 0, 0)[f]        # the bore: the white front that runs out over the ground
    if k:
        r = np.random.default_rng(29)
        for i in range(46): s = -1 + 2 * (i + r.uniform(0, 1)) / 46; g = r.uniform(0, 6.28); q = k * r.uniform(.5, 1.15) * (1 - .55 * s * s); B.add((RUNOUT[f] - 6 - (20 + f) * r.uniform(0, 1) ** 1.6) * (1 - .26 * s * s) - bow * hw * s * s * .6 + 2 * math.cos(g - f), s * hw * (.80 + .012 * f), q * (.30 + .3 * math.sin(g - f)), q)


def splashes(st, d, f, hw):
    r = np.random.default_rng(23); vw = View(d)
    for i in range(70):
        b = r.uniform(.8, 3.0); s = r.uniform(-1, 1); U0 = r.uniform(4, 26); z0 = r.uniform(2, 34) * (1 - .4 * s * s); vu, vv, vz = r.uniform(-1.5, 6), r.uniform(-2, 2) + 2.5 * s, r.uniform(4, 11) * (1 - .35 * s * s); sz = r.choice((.6, 1.2, 1.2, 1.8, 2.4)); g = .8; a = f + .6 - b; z = z0 + vz * a - g * a * a
        if a < 0 or z < 0 or b + (vz + math.sqrt(vz * vz + 4 * g * z0)) / 2 / g > PH['crash'][0] - .4: continue
        p = vw(U0 + vu * a, s * hw + vv * a, z); q = vw(U0 + vu * (a - 1), s * hw + vv * (a - 1), z - vz + g * (2 * a - 1)); drop(st.debris, p[0], p[1], sz, p[0] - q[0], p[1] - q[1])


def crash(st, d, f):
    hw = HALF[1] * WIDE; w = (f - PH['crash'][0]) * .5 / PH['puddles'][0]; S = None; on = np.zeros((H, W), bool)
    if f < len(CRASH):
        u0, c, sink = CRASH[f]; F = form(d, f / N, hw, 1.0, c, sink=sink); F['ay'] = d.ay; F['L'] = lines(F); S = surface(d, F, u0); on = S['on'] & (S['z'] + (0, 0, .8, 1.5, 1.8, 2, 2)[f] * wavp(95, _gx / 9, _gy / 7) > (-2, -2, 0, 2, 3, 3.5, 4)[f]); on = isl(cv2.medianBlur(on.astype(np.uint8), 3).astype(bool), 40); S['near'][~on] = -1e4; castshadow(st, F, S['view'])
    B, C = Suds(View(d)), Suds(View(d)); whitewater(B, C, d, f, hw)
    if S is not None:
        B.v = S['view']; T_ = tones(S, F)
        if f < 3: footfoam(B, F, f, ends=f < 2)
        if f < 5: crestfoam(B, F, f, stop=3); drift(B, F, f, stop=3)
        if f < 2: lipfoam(B, F, f)
    bm, cm = B.mask(S, 7, 30 if f < 5 else 80), C.mask(S, 5, 30 if f < 5 else 80)
    if S is not None and 'bend' in LOOK[d.name] and f > 2:            # the turned wave sinks into the foam: nothing of it sticks out under it or at the open end
        fo = bm | cm; on &= ~(np.maximum.accumulate(fo, 0) & ~np.maximum.accumulate(fo[::-1], 0)[::-1]); r = {3: 30, 4: 13, 5: 6, 6: 3}[f]; on &= cv2.dilate(fo.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool); on = isl(on | fo, 60) & on
    body = on | bm | cm
    pool(st, d, w, 1 - (1 - FULL) * clamp((f - 5) / 8), front=RUNOUT[f], foam=1.0, surge=clamp(1 - (f - 6) / 7), body=body)
    if S is not None:
        wake(st, d, F, u0 / SPEED, u0, body, short=f * .16); far = on & (S['kind'] == 0); flat(st.back, on, T_, AQ, keep=far & ~bm & ~cm); flat(st.front, on, T_, AQ, keep=~far & ~bm & ~cm); hi = isl(edge(on, -1, -1) & ~bm & ~cm & (S['z'] > 5), 4); st.front.put(hi & ~far, AQ[6])
    lay = st.impact; C.draw(lay, cm, AQ[2:6], 1.0, 12); B.draw(lay, bm, FOAM, .9, 14, 1.7); rim = cv2.dilate(body.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~body
    if S is not None: low = cv2.dilate((on & (S['z'] < 9) & (S['t'] < .6) & (S['kind'] > 0)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); rim &= ~(low & (st.residue.on() | st.trail.on()))
    lay.put(rim, RIM); mend(st, 'front') if not d.away else None; splashes(st, d, f, hw); st.debris.cut(body)


# ------------------------------------------------------------------------------------------------ what stays: pools and foam
FULL = .84                                                            # how full the pools are when they lie still


@lru_cache(8)
def basin(name):
    d = Dir(name); u, v = d.field(); U = u * math.hypot(d.dx, d.dy / K); return U, v, (1.08 - ((U + 14) / 92) ** 2 - (np.abs(v) / (50 - .10 * np.clip(U, 0, 90))) ** 2.4 + .30 * wavp(81, U / 25 + 3, v / 17, 32, 32) + .12 * wavp(82, U / 10, v / 8, 32, 32)).astype(np.float32)


def pool(st, d, w, level, front=999., foam=1.0, surge=0.0, body=None, wet=1.0):
    """pools on the ground. level 1 full .. 0 dry. front = how far the water has come (world px), surge = white edge of the running water"""
    U, V, P_ = basin(d.name); c, s = math.cos(2 * math.pi * w), math.sin(2 * math.pi * w); edge_ = smooth(front + 4 * wavp(83, V / 9, .5) - U, 0, 6); b = body if body is not None else np.zeros((H, W), bool)
    if wet > .03: stain(st, isl(cv2.medianBlur(((P_ + .20 > .30) & (U < front + 6)).astype(np.uint8), 5).astype(bool), 40), .30 * wet)
    n1 = wavp(84, U / 19, V / 8) * c + wavp(85, U / 19, V / 8) * s; m = (P_ + .03 * n1 - 9 * (1 - edge_) > .42 + 1.15 * (1 - level)); m = isl(cv2.medianBlur(m.astype(np.uint8), 5).astype(bool), 26); m &= ~b
    if not m.any(): return
    U2, V2 = U + 2.4 * c, V + 1.6 * s; n3 = wavp(86, U2 / 11, V2 / 7.5) + .35 * wavp(87, U2 / 5, V2 / 4); lace = (np.abs(n3) < .26 * foam) & (wavp(88, U2 / 26, V2 / 18) > .15 - .9 * surge); n2 = wavp(89, U / 13, V / 5) * c + wavp(90, U / 13, V / 5) * s
    if surge > 0: dist = cv2.distanceTransform((m | b).astype(np.uint8), cv2.DIST_L2, 3); lace |= (dist < 1.5 + 4.5 * surge + 1.2 * wavp(91, U / 6, V / 6)) & (U > -20)
    film(st.residue, m, .44 + .06 * n1 + .075 * n2, lace, b)


def draw(anim, d, phase, f): return area(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return areameta(d, phase)
    sc = 1 / math.hypot(d.dx, d.dy / K); ev = {'start': [(0, 'anticipation'), (2, 'release'), (3 if d.near else 2, 'gush_strikes'), (3, 'wave_rises')], 'grow': [(0, 'damage_pulse')], 'travel': [(0, 'damage_pulse'), (6, 'damage_pulse')], 'crash': [(1, 'lip_strikes'), (2, 'impact'), (7, 'splashes_fall')], 'puddles': [], 'puddles_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'grow', 'grow': 'travel', 'travel': 'crash', 'crash': 'puddles', 'puddles': 'puddles_end', 'puddles_end': None}[phase], 'depth': {k: 'y_sorted' for k in ('back', 'trail', 'front', 'impact', 'debris')} if phase != 'start' else {}}
    if phase == 'start': m.update(origin='caster_feet', gush_strikes_ground_at_px=STRIKE[d.name][0], wave_front_px_per_frame=[0, 0, 0, *STRIKE[d.name][1:4]], next_part_at_px=STRIKE[d.name][4], ground_footprint={'shape': 'band', 'half_width_px': 21, 'front_px': STRIKE[d.name][3]})
    if phase in ('grow', 'travel'): m.update(speed_px_per_second=200, speed_px_per_frame=SPEED, swallow='an enemy inside the wave is drawn between the layers back and front', ground_footprint={'shape': 'band_bowed_forward', 'half_width_px': [g[0] for g in GROW] if phase == 'grow' else 41, 'depth_px': round(60 * sc), 'front_at': 'wave_front_ground'}, collision={'shape': 'rectangle', 'along_px': [round(-60 * sc), 4], 'half_width_px': [g[0] for g in GROW] if phase == 'grow' else 41})
    if phase == 'crash': m.update(origin='impact_center', ground_footprint={'shape': 'band', 'along_px': [round(-60 * sc), round(76 * sc)], 'half_width_px': 46}, front_px_per_frame=[round(q[0] * sc) for q in CRASH])
    if phase.startswith('puddles'): m.update(ground_footprint={'shape': 'ellipse', 'center_along_px': round(-14 * sc), 'along_px': round(86 * sc), 'half_width_px': 44})
    return m


def timeline(anim, d):
    if anim == 'area': return areatimeline(d)
    g = STRIKE[d.name][4]; q = lambda p: (d.dx * p, d.dy * p)
    return {'len': 4000, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')], 'moments': [75, 125, 175, 275, 425, 675, 875, 1075, 1250], 'clips': [{'part': 'start', 'at': 0}, {'part': 'grow', 'at': 300, 'pos': q(g), 'vel': 200}, {'part': 'travel', 'at': 600, 'until': 800, 'pos': q(g + 60), 'vel': 200}, {'part': 'crash', 'at': 800, 'pos': q(g + 100)}, {'part': 'puddles', 'at': 1500, 'until': 3100, 'pos': q(g + 100)}, {'part': 'puddles_end', 'at': 3100, 'pos': q(g + 100)}]}


# ================================================================================================ AREA: a whirlpool turns round her island, rises into a ring wall and breaks outward
# The game (mayhem_wave.gd): four rings at 0.21, 0.40, 0.59 and 0.78 s, radius 26, 52, 78, 104. The first three pull foes in and soak them, the last one hits and throws them out.
RA, RIN = 104, 22                                                     # radius of the spell; the dry island she stands on (true px: 22 x 14 on screen)
HOLD = [50, 50, 50, 72]                                               # cast_area: her arm comes down on frame 4, 222 ms in
AP = {'start': (14, HOLD + [50] * 10, False), 'burst': (16, 50, False, 'any'), 'pools': (16, 100, True, 'any'), 'pools_end': (10, 80, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AP, 'kind': 'whirlpool_ring', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))
OUT = (0, 0, 0, 0, 30, 37, 45, 53, 60, 67, 74, 81, 88, 94)            # start: how far the water has spread (true px)
SWEEP = (0, 0, 0, 0, .06, .24, .46, .68, .88, 1.05, 1.25, 1.4, 1.4, 1.4)      # start: how far round her it has run from where it struck (1 = closed)
HIT = {'N': -1.5708, 'NE': -.86, 'E': 0., 'SE': .80, 'S': 1.10, 'SW': 2.34, 'W': 3.1416, 'NW': -2.28}      # where the gush strikes (angle on the ground, 0 = east, + = toward the viewer): always on the side of her hand
HITR = 32
LT = (-.60, .10, .79)                                                 # the light (east, toward the viewer, up), as for the breaker


@lru_cache(None)
def polar():
    u = (_gx - FX).astype(np.float32); v = ((_gy - FY) / K).astype(np.float32); return np.hypot(u, v), np.arctan2(v, u)


def round_(A, P): return (A / 6.28319 % 1) * P                       # an angle as a coordinate that repeats after P lumps: noise that closes round the circle


def ground_pt(a, r, z=0.): return FX + math.cos(a) * r, FY + math.sin(a) * r * K - z


def keep_out(x, y): return abs(x - FX) < 20 and FY - 58 < y < FY + 9      # her silhouette and 6 px round it: nothing is drawn there


def vortex(st, T, out, come=None, drain=0.0, spin=.42):
    """the whirlpool on the ground, T frames into its turning; out = its outer edge (true px); come = 0..1 per pixel: where the water has already run; drain 0..1: it is drawn up into the wall"""
    R, A = polar(); n1 = wavp(301, round_(A, 24), R / 14 - .30 * T, 24, 32); n2 = wavp(302, round_(A, 48), R / 6, 48, 32); lay = st.ground
    rim_ = out + 2.2 * n1 + 1.0 * n2; m = (R > RIN + .5 + .8 * n2) & (R < rim_)
    if come is not None: m &= come > 0
    m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 30)
    if not m.any(): return m
    s_ = A + 3.3 * np.log(np.maximum(R, 8) / 40) - spin * T; c3 = np.cos(3 * s_ + .6 * n1); arms = np.sign(c3) * np.abs(c3) ** .6; x = np.clip((R - RIN) / max(out - RIN, 1), 0, 1)
    tone = .10 + .42 * x ** .8 + .25 * arms + .04 * n2 + .10 * np.cos(A - .79) * (1 - x) - .22 * drain
    flat(lay, m, np.clip(tone, .02, .98), AQ[1:7], .7, 8)
    cf = np.cos(3 * s_ + .6 * n1 + 1.15); foam = m & (cf > .84 - .08 * n2 - .10 * x) & (x > .10) & (x < .90) & (n2 > -.8 + drain * 2)
    lay.put(foam, FOAM[1]); lay.put(foam & (cf > .95), FOAM[3]); lay.put(foam & ~shift(foam, 0, 1) & ~(cf > .95), FOAM[2])
    band = m & (R > rim_ - 8.5 - 2.4 * n1 - 3 * drain); flat(lay, band, np.clip(.50 + .22 * n2 - .20 * np.sin(A) + .1 * drain, .02, .98), FOAM, .5, 6); lay.put(band & ~shift(band, 0, -2) & ~edge(m, 0, 1), FOAM[3])
    lip = m & (R < RIN + 3.2 + .9 * n2); lay.put(lip, FOAM[2]); lay.put(lip & (np.sin(A) < -.2), FOAM[3])
    lay.put(isl(edge(m, 0, 1) & (R > out * .6), 3), RIM); lay.put(isl(edge(m, 0, -1) & (R > out * .6), 3), FOAM[2])
    return m


def sprays(st, T, out, n=10, rel=None, stop=None, k=1.0):
    """drops flung off the rim of the whirlpool, along its turning"""
    for i, age, life, r in cyc(T, 12, n, (5, 8), 311, rel, stop):
        a = r.uniform(0, 6.283) + .042 * age * 6; R0 = out * r.uniform(.82, 1.0); z = 2 + r.uniform(3, 5) * age - .8 * age * age
        if z < 0: continue
        x, y = ground_pt(a, R0, z); vx, vy = -math.sin(a) * 5, math.cos(a) * 3 * K - (r.uniform(3, 5) - 1.6 * age)
        if not keep_out(x, y): drop(st.at(y + z), x, y, (.8, 1.3, 1.9)[i % 3] * k, vx, vy)


def handwater(st, d, f):
    """frames 0-3: water runs together in her raised hand; frame 4: she thrusts it down and a gush leaves the palm and strikes the ground beside her, at the edge of her island; 5-6: its tail leaves the hand"""
    hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(4); a = HIT[d.name]; x1, y1 = ground_pt(a, HITR); st.mark('release_point', x1, y1)
    if f < 4:
        st.pool(hx_, hy_, 10 + 4 * f, (40, 150, 255), .10 + .06 * f, .9)
        for i in range(12):
            e0, r0, o = R.uniform(0, 6.283), R.uniform(15, 28), R.uniform(-1.6, 2.0); t = (f - o) / 2.6
            if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 3; e = e0 + .9 * t; e1 = e - .25; drop(lay, hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .85, (1.1, 1.5, .6)[i % 3], math.cos(e) * q - math.cos(e1) * (q + 5), (math.sin(e) * q - math.sin(e1) * (q + 5)) * .85)
        if f:
            B = Suds(None); B.scr(hx_, hy_, 2.2 + .8 * f)
            for j in range(2):
                for q in range(10): e = f * 1.7 + j * math.pi - q * .22; B.scr(hx_ + math.cos(e) * (3.6 + q * .40), hy_ + math.sin(e) * (3.6 + q * .40) * .72, 2.0 - q * .12)
            m = B.mask(isle=6); B.draw(lay, m, WATERY); outline(lay, m)
        return
    if f > 6: return
    g = f - 4; a0 = (0., .40, .78)[g]; side = 1 if x1 >= FX else -1; rise = 4 if d.near else 9 if not d.away else 12; bow = 7 if d.near else 3
    path = lambda q: (lerp(hx_, x1, q) + side * bow * 4 * q * (1 - q), lerp(hy_, y1, q) - rise * 4 * q * (1 - q))
    B, C = Suds(None), Suds(None); l = math.hypot(x1 - hx_, y1 - hy_) + rise
    for q in np.linspace(a0, 1, 50):
        x, y = path(q); w_ = (1.5 + 2.2 * q) * (1 + .18 * math.sin(q * l * .5 - f * 2.4))
        for h in range(2): e = q * l * .18 - f * 2 + h * 3.14; B.scr(x + math.sin(e) * .9, y + math.cos(e) * .5, w_ * (.92 + .1 * math.cos(e)), 2 * math.cos(e))
    for i in range(9 if g < 2 else 5):                                # the strike: a crown of spray
        e = 2 * math.pi * i / 9 + f * .4; hi = (8, 6, 3)[g] * (.55 + .45 * math.sin(i * 2.6 + f))
        for q in range(4): C.scr(x1 + math.cos(e) * (6 + 3 * g) * (.75 + .1 * q), y1 + math.sin(e) * (6 + 3 * g) * .5 - hi * q / 3, 2.6 - .4 * q, 5 * math.sin(e))
    m, w = B.mask(isle=6), C.mask(isle=6); w &= ~(m & (B.near > C.near + 4)); m &= ~w; lay.cut(m | w); B.draw(lay, m, WATERY); C.draw(lay, w); outline(lay, m | w)
    if g == 0: st.pool(x1, y1, 26, (40, 150, 255), .30)


def areastart(st, d, f):
    """her hand, the gush, then the water runs round her island both ways from where it struck and spreads out, turning"""
    handwater(st, d, f)
    if f < 4: return
    R, A = polar(); a0 = HIT[d.name]; dist = np.abs((A - a0 + math.pi) % 6.28319 - math.pi) / math.pi; n = wavp(305, round_(A, 16), R / 10, 16, 32)
    come = SWEEP[f] + .05 * n - dist - .003 * np.maximum(0, R - 26) * (SWEEP[f] < 1.2)
    if f < 7: come = np.minimum(come, (f - 3) * 14 + 6 * n - np.hypot(_gx - ground_pt(a0, HITR)[0], (_gy - ground_pt(a0, HITR)[1]) / K) + 30)      # at first a pool round the place it struck
    vortex(st, f - 14, OUT[f], come); sprays(st, f - 14, OUT[f], rel=-10)
    st.pool(FX, FY, OUT[f] + 10, (30, 120, 255), .10)


# ------------------------------------------------------------------------------------------------ the eruption: a ring of breaking surf
WALL = ((98, .08, 0, 0), (100, .42, 4, 0), (102, .76, 9, 0), (104, .95, 15, 0), (106, 1., 21, .05), (108, .92, 27, .15), (110, .76, 33, .3), (112, .55, 38, .46), (114, .35, 42, .62), (116, .17, 45, .78), (118, .06, 47, .92))      # ring radius (true px), how high, how far the tops have been thrown outward, how torn
CRESTS = ((-1.60, 112, .64, 0), (-2.52, 86, .50, -1), (-.70, 98, .54, 1), (2.90, 70, .48, 1), (.22, 64, .48, -1), (1.98, 44, .42, 0), (1.02, 38, .38, 1))      # the surges: angle (- = behind her), height (true px), half width (rad), frames early/late; tallest at the back, low in front
NA, NB, LIP = 360, 15, .64
SKEW, OVER = .32, .13                                                 # the crests run with the turning water (toward + angle): the peak sits forward, the leading face is steep and its top hangs over                                            # columns round the ring, bands up each column; above LIP of its height the water is white foam
FLOW = wavp(324, (np.arange(4096) / 4096 * 110)[None], .5, 110, 32).ravel()      # flow lines (noise round the ring)
FLOW2 = wavp(325, (np.arange(4096) / 4096 * 47)[None], .5, 47, 32).ravel()


def env(f, dt=0):
    g = clamp(f - dt, 0, len(WALL) - 1); i = int(g); j = min(i + 1, len(WALL) - 1); return lerp(WALL[i][1], WALL[j][1], g - i)


def surfline(a, f):
    """height of the surf at angle a: separate crests of clearly different heights, with low saddles of churning foam between them; and the crest it belongs to"""
    h, c = (10 + 3.5 * math.sin(5 * a + 1.3) + 2.5 * math.sin(9 * a)) * env(f), None
    for cr in CRESTS:
        ac, H_, w, dt = cr; x = ((a - ac + math.pi) % 6.28319 - math.pi) / w; t = (x - SKEW) / (1 - SKEW) if x > SKEW else (SKEW - x) / (1 + SKEW)
        if -1 < x < 1 and t < 1:
            q = H_ * env(f, dt) * (1 - t * t) ** 1.3
            if q > h: h, c = q, cr
    return h, c


def surfflow(a, q, f):
    """-1..1: streaks of the water rushing up, along lines that slant up into the crest"""
    i = int((a / 6.28319 % 1) * 4096); j = int(((a + .9 * q) / 6.28319 % 1) * 4096); return float(np.clip(.75 * FLOW[i] + .35 * FLOW2[j] * math.sin(q * 7 - f * 1.3 + 3 * a), -1, 1))


def wall(st, f):
    if f >= len(WALL): return []
    Rb, _, lean, tear = WALL[f]; I = {n: np.full((H, W), -1, np.int16) for n in ('back', 'front')}; tops = []
    A = 2 * math.pi * (np.arange(NA) + .5) / NA; jag = wavp(321, (np.arange(NA) / NA * 30)[None], .5 + .45 * f, 30, 32).ravel()
    for i in sorted(range(NA), key=lambda i: math.sin(A[i])):
        am = A[i]; a0, a1 = am - math.pi / NA - .003, am + math.pi / NA + .003; h, c = surfline(am, f); h *= 1 + .08 * jag[i]; bx, by = ground_pt(am, Rb); fr = by >= FY
        if fr and abs(bx - FX) < 36: h = min(h, by - FY - 9)
        if h < 2: continue
        big = min(1., h / 90); L = lean * (.30 + .70 * big); da = ((c[0] - am + math.pi) % 6.28319 - math.pi) if c else 0.
        nx, ny = (math.cos(am), math.sin(am)) if fr else (-math.cos(am), -math.sin(am)); lit = LT[0] * nx + LT[1] * ny
        top = 1 - tear * (.7 + .3 * jag[i]); lip = LIP - .07 * jag[i] - .16 * (1 - big)
        ov = OVER * big * env(f) if c else 0.; P = lambda a, q: (FX + math.cos(a + ov * q ** 3) * (Rb + L * q * q), FY + math.sin(a + ov * q ** 3) * (Rb + L * q * q) * K - h * q)
        for j in range(NB):
            q0, q1 = j / NB, (j + 1) / NB
            if q1 > top + .02: break
            q = (q0 + q1) / 2; s = surfflow(am + da * q * .9, q, f)                  # the lines bend up toward the crest
            if q > lip + .07 * s: idx = 8 if q - lip < .07 else 8 + int(np.clip((q - lip) / (1 - lip) * 2.6 + .7 * s + 1.2, 1, 3))      # the top third: foam, a thin shaded line at its foot
            elif q < .27: idx = 20 + int(np.clip(4.6 + 1.6 * lit + 1.2 * s, 3, 6))                              # the base: light, see-through
            else: idx = int(np.clip((.30 + .26 * lit + .20 * (q - .27) / .4 + .10 * s + (.05 if fr else -.08)) * 6 + (2 if s > .55 else -1 if s < -.6 else 0), 0, 5)) + 1      # streaks: light and dark lines
            o = .7 / h; cv2.fillConvexPoly(I['front' if fr else 'back'], np.int32([P(a0, q0), P(a1, q0), P(a1, q1 + o), P(a0, q1 + o)]), int(idx))
        qt = min(1., top + .02); tops.append((am + ov * qt ** 3, h * qt, Rb + L * qt * qt, fr, c))
    cols = AQ + FOAM
    for name, img in I.items():
        lay = getattr(st, name); lay.alpha = .5
        for c in range(20, 28): lay.put(img == c, AQ[c - 20])
        lay.alpha = 1.
        for c in range(12): lay.put(img == c, cols[c])
        outline(lay, (img >= 0) & (img < 20))
    return tops


def crown(st, f, tops):
    """the crest line is white water: billows all along the top; each crest curls outward and over, breaks into foam and throws spray"""
    if not tops or f > 10: return
    B = {True: Suds(None), False: Suds(None)}; br = (2.4, 3.4, 4.4, 5.0, 5.2, 4.8, 4.2, 3.6, 2.8, 2.0, 1.4)[f]
    for i, (am, h, r, fr, c) in enumerate(tops[::3]):
        x, y = FX + math.cos(am) * r, FY + math.sin(am) * r * K - h; e = math.sin(i * 1.9) * .5 + math.sin(i * .7 + f) * .5
        if not keep_out(x, y): B[fr].scr(x + math.cos(am) * 1.5, y - 1 - 1.2 * e, br * (.65 + .35 * e) * (.5 + .5 * min(1, h / 40)), 0)
    for k, (ac, H_, w, dt) in enumerate(CRESTS):
        g = clamp((f - dt - 1.5) / 5.5)                                    # how far the lip has thrown over
        if g <= 0 or env(f, dt) < .2: continue
        for s in (-.30, 0., .30):
            a = ac + (SKEW + s) * w; t = max(tops, key=lambda q: q[1] if abs((q[0] - a + math.pi) % 6.283 - math.pi) < .05 else -1); am, h, r, fr, _ = t
            if h < 22: continue
            for q in range(10):
                e = q / 9; da = (.04 + .18 * g) * e * (H_ / 112); out = (4 + 16 * g) * e; z = h + (6 - 4 * g) * e - (5 + 34 * g) * e ** 2.5
                if g > .7 and e > 1.65 - g: continue                      # the lip tears into loose lumps
                x, y = FX + math.cos(am + da) * (r + out), FY + math.sin(am + da) * (r + out) * K - z
                if not keep_out(x, y): B[fr].scr(x, y, (6.0 - 3.4 * e) * (1 - .30 * g) * (.6 + .4 * H_ / 112), 0)
    for j in range(16 if 2 <= f <= 7 else 0):                           # thin jets thrown out of the crests
        ac, H_, w, dt = CRESTS[j % len(CRESTS)]; a = ac + w * .55 * math.sin(j * 2.3 + .4); t = min(tops, key=lambda q: abs((q[0] - a + math.pi) % 6.283 - math.pi)); am, h, r, fr, _ = t
        g = f - 2; L = (10, 20, 28, 30, 24, 14)[g] * (.45 + .55 * math.sin(j * 1.7) ** 2) * min(1, h / 60)
        if h < 30: continue
        for q in range(7):
            e = q / 6; x, y = FX + math.cos(am) * (r + L * e * 1.1), FY + math.sin(am) * (r + L * e * 1.1) * K - h - L * e * .8 + 6 * e * e * max(0, g - 2)
            if not keep_out(x, y): B[fr].scr(x, y, (3.0 - 2.1 * e) * (1 - .10 * g), 0)
    for fr, S in B.items(): lay = st.front if fr else st.back; m = S.mask(isle=4); lay.cut(m); S.draw(lay, m, FOAM); outline(lay, m)


def falling(st, f):
    """drops and lumps thrown off the crests, flying outward and down"""
    r = np.random.default_rng(7)
    for i in range(90):
        ac, H_, w, dt = CRESTS[i % len(CRESTS)]; a = ac + r.uniform(-.7, .7) * w; b = int(r.integers(3, 8)); age = f - b; v = r.uniform(3, 7); vz = r.uniform(0, 4); sz = (1.0, 1.6, 2.2, .8)[i % 4]
        if age < 0 or age > 6: continue
        Rb, _, lean, _ = WALL[min(b, len(WALL) - 1)]; h0 = surfline(a, b)[0] * r.uniform(.75, 1.0); bx, by = ground_pt(a, Rb)
        if h0 < 20 or (by > FY and abs(bx - FX) < 36): continue
        rr = Rb + lean + v * age; z = h0 + vz * age - 2.6 * age * age
        if z <= 0: continue
        x, y = FX + math.cos(a) * rr, FY + math.sin(a) * rr * K - z
        if not keep_out(x, y): drop(st.at(y + z), x, y, sz, math.cos(a) * v * .6, 5.2 * age - vz)


def surge(st, f):
    """where the surf comes down a ring of white water runs out over the ground, then rings of ripples"""
    R, A = polar(); lay = st.ground; n = wavp(331, round_(A, 30), R / 8, 30, 32)
    if 5 <= f <= 13:
        Rb, _, lean, _ = WALL[min(f, len(WALL) - 1)]; c = Rb + lean + 4 * (f - 5) * (f >= 11); w_ = (4, 7, 9, 10, 9, 8, 6, 4, 2)[f - 5]
        m = (np.abs(R - c - 2 * n) < w_) & (n > -1.1 + .12 * (f - 5)); flat(lay, m, np.clip(.5 + .2 * n, 0, .98), FOAM, .5, 5); lay.put(isl(edge(m, 0, 1), 3), FOAM[0])
    for k_, r0 in ((0, 34), (1, 58), (2, 82)):                        # ripples run out from her island
        g = f - 7 - 2 * k_
        if 0 <= g < 7: rr = r0 + 8 * g; m = (np.abs(R - rr - 1.2 * n) < .9) & (n > -.4 + .2 * g); lay.put(m & ~st.ground.on(), FOAM[2 if g < 3 else 1])


# ------------------------------------------------------------------------------------------------ what is left: four shallow pools where the game puts water
POOLS = ((0., 62., ((0, 0, 29, 19, .22), (13, -9, 13, 9, 0.))),                              # east: long, with a lobe behind
         (1.5708, 58., ((0, 0, 23, 16, -.35), (-15, 5, 12, 9, .3), (15, 3, 9, 7, 0.))),        # in front: three lobes
         (3.1416, 62., ((0, 0, 26, 21, -.15), (-9, 11, 13, 8, .4))),                        # west: rounder, a tongue toward the viewer
         (-1.5708, 64., ((0, 0, 21, 15, .5), (13, -2, 10, 8, 0.))))                          # behind her: the smallest
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
GLINT = (((-2.40, .55, 5), (.40, .45, 2), (-1.05, .75, 2)), ((-2.70, .50, 4), (.60, .55, 2)), ((-2.20, .60, 5), (.25, .40, 2), (-.90, .70, 2)), ((-2.50, .50, 4), (.50, .50, 2)))


@lru_cache(None)
def poolmap():
    """D = how far inside a pool (px; < 0 outside), which pool, and the distance to its centre"""
    R, A = polar(); u, v = (_gx - FX).astype(np.float32), ((_gy - FY) / K).astype(np.float32); D = np.full((H, W), -99., np.float32); ID = np.zeros((H, W), np.int8); PR = np.zeros((H, W), np.float32)
    for k, (a, r, parts) in enumerate(POOLS):
        cx, cy = math.cos(a) * r, math.sin(a) * r; best = np.full((H, W), -99., np.float32)
        for du, dv, rx, ry, rot in parts:
            x, y = u - cx - du, v - cy - dv; c, s = math.cos(rot), math.sin(rot); lu, lv = x * c + y * s, -x * s + y * c; best = np.maximum(best, (1 - np.hypot(lu / rx, lv / ry)) * ry)
        best = best + 2.4 * wavp(361 + k, u / 10, v / 8, 32, 32) + .5 * wavp(371 + k, u / 5, v / 4, 32, 32); w = best > D; D[w], ID[w], PR[w] = best[w], k, np.hypot(u - cx, v - cy)[w]
    D = np.where(R < RIN + 8, -99, D)
    return D, ID, PR


def pools(st, w, level, dry=0.0, wet=1.0):
    """shallow water on wet sand: a soft dark wet edge, clear pale water the ground shows through, a slow shimmer, two or three glints"""
    D, ID, PR = poolmap(); lay = st.residue; fade = clamp(1 - dry * 1.3)
    wt = isl(cv2.medianBlur((D > -3.5).astype(np.uint8), 5).astype(bool), 30)
    if wet * (1 - dry) > .03: stain(st, wt, .16 * wet * (1 - dry)); stain(st, wt & ~cv2.erode(wt.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), .12 * wet * (1 - dry))
    m = isl(cv2.medianBlur(cv2.medianBlur((D > 1.0 + 15 * (1 - level) + 6 * dry).astype(np.uint8), 7), 5).astype(bool), 14)
    if not m.any(): return
    rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=2).astype(bool)
    lay.alpha = .38 + .10 * fade; lay.put(m, AQ[4])                                                            # clear water: pale blue, the sand shows through
    core = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8), iterations=2).astype(bool); lay.alpha = .26 * fade; lay.put(isl(core, 12), AQ[3])
    sh = np.sin(PR / 2.4 - 2 * math.pi * w + 1.6 * wavp(381, _gx / 7, _gy / 5)) + .5 * wavp(382, _gx / 5, _gy / 3.5)
    lay.alpha = .30 * fade; lay.put(isl(m & ~rim & (sh > .95), 3), AQ[6])
    lay.alpha = .45; lay.put(rim & ~edge(m, 0, -1), AQ[2]); lay.alpha = .55; lay.put(isl(edge(m, 0, 1), 3), AQ[1])
    lay.alpha = .80 * fade; lay.put(isl(edge(m, 0, -1) & (np.cos(np.arctan2(_gy - FY, _gx - FX) * 2 + .7) > -.6), 3), AQ[6]); lay.alpha = 1.0
    for k, (a, r, parts) in enumerate(POOLS):
        cx, cy = FX + math.cos(a) * r, FY + math.sin(a) * r * K; Rp = parts[0][2]
        for i, (aa, q, L) in enumerate(GLINT[k]):                         # glints far apart, never level with each other
            L = L * (.75 + .25 * math.sin(2 * math.pi * w + i * 2.2 + k)) * fade; gx, gy = cx + math.cos(aa) * Rp * q, cy + math.sin(aa) * Rp * q * K
            if L >= 1 and m[int(gy), int(gx)]: lay.line([(gx - L / 2, gy), (gx + L / 2, gy)], hx('#ffffff') if i == 0 else AQ[7], 1)


def area(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + RA, FY)
    if phase == 'start': areastart(st, d, f); return st
    if phase == 'pools': pools(st, f / AP['pools'][0], 1.0); return st
    if phase == 'pools_end': k = (f + 1) / AP['pools_end'][0]; pools(st, (f + 1) * .8 / 16, 1 - k * 1.05, dry=k ** 1.4); return st
    # burst: the whirlpool turns faster, is drawn up into a wall at its rim, the wall shoots up, its crest throws jets, it falls outward and runs out as a ring of white water; the pools are left
    st.mark('impact_center', FX, FY)
    if f < 3: vortex(st, f, 100 - 3 * f, drain=(0, .35, .7)[f], spin=.42 + .2 * f)
    elif f < 11: R, A = polar(); m = (R > RIN + 1) & (R < WALL[f][0] - 4 + 3 * wavp(351, round_(A, 20), .5, 20, 32)) & (np.cos(3 * (A + 3.3 * np.log(np.maximum(R, 8) / 40) - .42 * 14)) + .5 * wavp(352, round_(A, 24), R / 9, 24, 32) > -.2); stain(st, isl(cv2.medianBlur(m.astype(np.uint8), 5).astype(bool), 40), .16 * (1 - (f - 3) / 9))
    if f >= 9: pools(st, 0, clamp((f - 8) / 7) ** .8, wet=clamp((f - 8) / 5))
    surge(st, f); tops = wall(st, f); crown(st, f, tops); falling(st, f)
    if f < 3: sprays(st, f, 100, n=16, k=1.2)
    if f < 8: st.pool(FX, FY - 20, 140, (40, 150, 255), (.12, .34, .28, .22, .16, .11, .07, .04)[f])
    return st


def areameta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': RA, 'radius_y_px': round(RA * K)}
    ev = {'start': [(0, 'anticipation'), (4, 'release'), (4, 'first_contact'), (4, 'pull_pulse'), (8, 'pull_pulse'), (12, 'pull_pulse')], 'burst': [(1, 'impact'), (1, 'damage_pulse'), (4, 'wall_peak'), (6, 'wall_falls')], 'pools': [], 'pools_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'pools', 'pools': 'pools_end', 'pools_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': RIN}
    if phase == 'start': m.update(kiana_animation='cast_area', note='frame 4 is the frame in which her arm comes down; the water runs round her and reaches 30, 60, 88 px on frames 4, 8, 12 (the game rings: 26, 52, 78 px at 210, 400, 590 ms)', release_point_offset=[round(a - b) for a, b in zip(ground_pt(HIT[d.name], HITR), (FX, FY))])
    if phase == 'burst': m.update(note='frame 1 = the last game ring (780 ms): the wall rises at 100-110 px and falls outward to 130 px', wall_height_px={'back': 116, 'sides': 90, 'front': 64})
    if phase.startswith('pools'): m.update(pools=[{'offset_from_feet': [round(math.cos(a) * r), round(math.sin(a) * r * K)], 'radius_x_px': max(abs(p[0]) + p[2] for p in ps), 'radius_y_px': round(max(abs(p[1]) + p[3] for p in ps) * K)} for a, r, ps in POOLS], note='shallow see-through water: the ground shows through')
    return m


def areatimeline(d):
    t0 = sum(AP['start'][1]); t1 = t0 + AP['burst'][0] * 50; t2 = t1 + 1600
    return {'len': t2 + 900, 'moments': [100, 222, 322, 472, 622, t0 + 100, t0 + 200, t0 + 350, t0 + 550, t1 + 300], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1100, 'idle')],
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'pools', 'at': t1, 'until': t2}, {'part': 'pools_end', 'at': t2}]}
