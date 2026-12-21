"""W - Water. Tier 1 spray, 56 px. A lash of water whipped out of her hand: it twists, thins and swells, flies in a high arc and bursts in a lively crown of leaping spouts with a ring of foam round its foot.
From the original: the curved lash, the crown with one tall spout and shorter ones round it, the white ring of foam, the small glossy puddle that dries up. The crown always stands upright and looks the same size from every side; the lash is drawn eight times."""
from dirs import *
from WWW import Suds, drop, flat, outline, isl, edge, shift, film, stain, AQ, FOAM, RIM

ID, NAME, TIER = 'W', 'Water', 1
N = 8                                                                 # one loop = .40 s; four frames of the start + one loop = the game's .60 s of spray
PH = {'start': (6, 50, False), 'sustain': (N, 50, True), 'end': (10, [50] * 5 + [60] * 5, False), 'interrupt': (6, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH, GO = 56., 2                                                    # px; the water leaves her hand at frame 2 of the start, when the arm is stretched out
LAND = {'N': 90, 'NE': 80, 'NW': 80, 'E': 47, 'W': 47, 'SE': 45, 'SW': 45, 'S': 46}      # px in front of her where it comes down; farther when it runs up the screen, else her raised hand would hide it
ARC = {'N': 17, 'NE': 17, 'NW': 17, 'E': 15, 'W': 15, 'SE': 15, 'SW': 15, 'S': 9}        # how high it is thrown above the straight line, px
BOW = {'N': -17, 'NE': 0, 'NW': 0, 'E': 0, 'W': 0, 'SE': 9, 'SW': -9, 'S': 17}             # how far the throw swings out to the side of her hand, px: straight up or down the screen it would be a tap
TOP = {'S': 25., 'SE': 27., 'SW': 27.}                                 # height of the crown, px: toward the viewer lower, it must not reach her boots
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


# ================================================================================================ TOOLS (also used by WW and IW)
def zsplat(x, y, z, *at):
    """a surface given as dense sample points: the highest z wins. -> mask, one map per attribute (pinholes closed)"""
    x, y, z, *at = np.broadcast_arrays(x, y, z, *at); ix, iy = np.rint(x).astype(np.int64).ravel(), np.rint(y).astype(np.int64).ravel(); ok = np.flatnonzero((ix >= 0) & (ix < W) & (iy >= 0) & (iy < H) & np.isfinite(z.ravel())); ok = ok[np.argsort(z.ravel()[ok], kind='stable')]
    B = np.full(H * W, -1, np.int64); B[iy[ok] * W + ix[ok]] = ok; B = B.reshape(H, W); full = cv2.morphologyEx((B >= 0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    for sh, ax in ((1, 1), (-1, 1), (1, 0), (-1, 0)): h = full & (B < 0); B[h] = np.roll(B, sh, ax)[h]
    on = B >= 0; return (on, *[np.where(on, a.ravel()[np.maximum(B, 0)], 0).astype(np.float32) for a in at])


def rope(x, y, w, ph, k=2, bulge=.26, close=1.5):
    """a twisted cord of water along the screen path x, y. w = half width at every point, ph = how far it is turned there (radians), k = strands.
    -> mask, s (0..1 along it), c (-1..1 across), h (1 = on the back of a strand, -1 = in the groove), up (-1..1: towards the light)"""
    L = float(np.hypot(np.diff(x), np.diff(y)).sum()) + 1; n = int(L * 1.7) + 4; q = np.linspace(0, 1, n); p = np.linspace(0, 1, len(x)); x, y, w, ph = (np.interp(q, p, a) for a in (x, y, w, ph)); dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; nx, ny = -dy / l, dx / l
    m = max(9, int(np.max(w) * 3.6)); c = np.linspace(-1, 1, m)[None]; th = np.arcsin(c); h = np.cos(k * (th + ph[:, None]) ); o = c * w[:, None] * (1 + bulge * h * np.abs(c)); up = -(nx * .55 + ny * .83)[:, None] * c
    return zsplat(x[:, None] + nx[:, None] * o, y[:, None] + ny[:, None] * o, np.sqrt(1 - c * c) * w[:, None] + .001 * np.arange(n)[:, None], q[:, None], c, h, up)


def skyline(on): return on & ~shift(on, 0, 1)


# ================================================================================================ THE LASH
def way(d, s):
    """the path of the thrown water on the screen: s = 0 palm .. 1 where it comes down"""
    x0, y0 = d.hand; x1, y1 = d.P(LAND[d.name], 0, 2); s = np.asarray(s, float); a = ARC[d.name]; return lerp(x0, x1, s ** .92) + BOW[d.name] * 4 * s * (1 - s) ** 1.2, lerp(y0, y1, s ** 1.06) - 4 * a * s * (1 - s)


def lash(T, d, s0, s1):
    """-> maps of the cord between s0 and s1. It swings like a whip, and swellings run along it: thin neck, thick belly, torn head"""
    if s1 - s0 < .05: return None
    w_ = T / N; s = np.linspace(s0, s1, 90); x, y = way(d, s); gx, gy = np.gradient(x), np.gradient(y); l = np.hypot(gx, gy) + 1e-6; L = np.hypot(*np.subtract(way(d, 1.0), way(d, 0.)))
    o = (1.0 + 3.4 * s ** 1.2 * (1 if not d.away else .55 * (1 - s ** 3))) * np.sin(2 * math.pi * (s * 1.35 - w_)) * np.minimum(1, s * 5); x, y = x - gy / l * o, y + gx / l * o
    surge = .5 + .5 * np.sin(2 * math.pi * (s * 2.0 - w_ * 2) + .6); w = (1.7 + 3.3 * s ** .8) * (.62 + .62 * surge); a = np.clip((s - s0) / .16, 0, 1) if s0 > 0 else 1; b = np.clip((s1 - s) / .10, 0, 1) ** .6 if s1 < 1 else 1; w = np.maximum(.8, w * a * (b if np.ndim(b) else 1)); w = w * (1 - .35 * s ** 4) if d.away else w
    return rope(x, y, w, 2 * math.pi * (s * 1.9 - w_ * 1.0), 2, .30)


STRAY = ((-19, 5, 5, .42), (17, -5, 3, .46), (-10, -13, 8, .38), (21, 6, 5, .44))      # side strands: where they come down (sideways, along the cast, px from the middle), how much higher than the lash they fly, where they let go of it


def strays(T, d, rel, stop):
    """heavy drops that peel off the lash and fly on their own arcs, one behind the other, so the throw opens like a hand -> [(x, y of the arc, age, number)]"""
    out = []; L = LAND[d.name]
    for i, age, life, r in cyc(T, N, 4, 6.4, 13, rel, stop):
        v, du, hi, a0 = STRAY[i]; k = (age + (stop is not None) * .7 * max(0, T)) / life
        if k > .9: continue
        h = a0 + (1 - a0) * (k + .12) / .95; s = np.linspace(max(a0, h - .40 * (1 - .4 * k)), min(1, h), 30)
        if s[-1] - s[0] < .05: continue
        x0, y0 = d.hand; v = v * (1 if d.dx >= 0 else -1); x1, y1 = d.P(L + du, v, 2); hi = hi * (.5 if d.name == 'S' else 1); x, y = lerp(x0, x1, s ** .95) + BOW[d.name] * 4 * s * (1 - s) ** 1.2, lerp(y0, y1, s) - 4 * (ARC[d.name] + hi) * s * (1 - s); out.append((x, y, k, i))
    return out


def paintlash(lay, M, T):
    on, s, c, h, up = M; w_ = T / N; t = .50 + .15 * h + .40 * up + .10 * wavp(11, c * 1.6, s * 5 - w_ * 4, 32, 4); t = np.where((h > .45) & (up > -.1), np.maximum(t, .80 + .16 * h), t); t = np.where(h < -.72, np.minimum(t, .26), t)
    flat(lay, on, np.clip(t, .03, .999), AQ, .45, 4)


def put_over(lay, M, T):
    """a cord in front of what is already there: its dark rim cuts it out"""
    on = M[0]; m = cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on; lay.put(m, RIM); paintlash(lay, M, T)


# ================================================================================================ THE CROWN
SPOUT = ((-1.75, .84, .40), (.55, .46, .34), (-2.75, .66, .36), (-.75, .80, .38), (1.9, .40, .32), (-.10, .62, .36), (2.75, .52, .34), (-1.25, .58, .30))      # angle round the ring (-pi/2 = far side), height, half width


def spouts(T, rel, stop):
    return [(i, age / life, *SPOUT[i]) for i, age, life, r in cyc(T, N, len(SPOUT), 7.2, 3, rel, stop)]


def curl(i, k): return (1 if i % 2 else -1) * (.10 + .62 * k)          # every spout bends to one side while it falls back


def crown(d, T, rel, stop, R, top, sink=1.0, tear=False):
    """a ring wall of water with spouts: each one shoots up, leans out, tears off and falls back. -> maps"""
    w_ = T / N; a = np.linspace(-math.pi, math.pi, 420)[:, None]; hh = (.17 + .05 * np.sin(5 * a + 1 + 2 * math.pi * w_)) * min(1, sink * 1.25); lean = np.full_like(a, .5); cu = np.zeros_like(a)
    for i, k, a0, h, wd in spouts(T, rel, stop):
        e = math.sin(math.pi * min(1, (k + .06) ** .62)) ** .8; da = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi); p = np.clip(1 - (da / (wd * (.92 + .20 * k))) ** 1.7, 0, 1) ** .85; u = h * e * p * (clamp((sink - .30) / .35) if tear else 1); lean = np.where(u > hh, .30 + .9 * k, lean); cu = np.where(u > hh, curl(i, k), cu); hh = np.maximum(hh, u + .08 * p)
    hh = np.minimum(hh, .22 * min(1, sink * 1.25)) if tear and sink < .5 else hh
    q = np.linspace(0, 1, 70)[None]; z = top * sink * hh * q; gone = tear & (hh < .23 * min(1, sink * 1.25)) & (np.sin(3 * a + 1.7) + .7 * np.sin(7 * a + .4) < 4.4 * (1 - sink) - 1.75)      # while it sinks, the low wall between the spouts tears open
    r = R * (1 + .10 * np.sin(3 * a + 2 * math.pi * w_)) + z * lean * .62 * q ** .7; x0, y0 = d.P(LAND[d.name]); X = x0 + np.cos(a) * r + cu * z * z / 30; Y = y0 + np.sin(a) * r * K - z; return zsplat(X, Y, np.where(gone, np.nan, np.sin(a) * r + .02 * z), a, z, q, hh * top * sink, np.sin(a))


def beads(d, T, rel, stop, R, top, sink):
    """every spout ends in a round head of water that tears itself off and falls"""
    out = []; x0, y0 = d.P(LAND[d.name])
    for i, k, a0, h, wd in spouts(T, rel, stop):
        if not .44 < k < .95 or h < .45: continue
        e = math.sin(math.pi * min(1, (k + .06) ** .62)) ** .8; q = k - .44; z = top * sink * h * e + 2 + 34 * q * (1 - 1.35 * q); r = R + z * (.30 + .9 * k) * .62 + 9 * q; out.append((x0 + math.cos(a0) * r + curl(i, k) * min(z, 30) ** 2 / 30, y0 + math.sin(a0) * r * K - z, (1.5 + 1.0 * h) * (1 - .6 * q), math.cos(a0) * 2, -3.6 + 13 * q, math.sin(a0) > 0))
    return out


def heads(d, T, rel, stop, R, top, sink):
    """the foam that every spout carries on its tip: -> (far ones, near ones)"""
    F, B = Suds(None), Suds(None); x0, y0 = d.P(LAND[d.name])
    for i, k, a0, h, wd in spouts(T, rel, stop):
        e = math.sin(math.pi * min(1, (k + .06) ** .62)) ** .8; z = top * sink * max(.17, h * e); r = R + z * (.30 + .9 * k) * .62; x, y = x0 + math.cos(a0) * r + curl(i, k) * z * z / 30, y0 + math.sin(a0) * r * K - z; c = (1.5 + 1.5 * h) * (.35 + .65 * e) * min(1, sink * 1.3); G = F if math.sin(a0) > 0 else B
        for ax, ay, q in ((0, 0, 1.), (-1.0, .75, .70), (.95, .95, .62), (.35, -.75, .55), (-1.5, 1.9, .45), (1.4, 2.2, .40)): G.scr(x + ax * c, y + ay * c, c * q, 3)
    return B, F


def paintcrown(lay, M, T, keep):
    on, a, z, q, hh, near = M; w_ = T / N; s = wavp(21, a * 32 / (2 * math.pi) * .6 + 9, z / 11 - w_ * 3, 32, 3); out = near > 0; gx = cv2.Sobel(blur(np.where(on, hh, 0).astype(np.float32), 1.0), cv2.CV_32F, 1, 0, ksize=3)
    t = np.where(out, .56, .30) + .13 * s + .30 * q * np.where(out, .7, 1.0) + .020 * np.clip(gx, -14, 14) * np.where(out, 1, .6); t = np.where((s > .95) & (z > 3), np.maximum(t, .80), t); flat(lay, on, np.clip(t, .03, .999), AQ, .5, 5, keep=keep)


def ringfoam(d, T, R, k, spread=1.0):
    """the foam that boils round the foot of the crown and rolls outward"""
    F, B = Suds(None), Suds(None); x0, y0 = d.P(LAND[d.name]); w_ = T / N; R_ = np.random.default_rng(6)
    for i in range(34):
        a = 2 * math.pi * (i + R_.uniform(-.3, .3)) / 34; g = R_.uniform(0, 1); u = (g + w_) % 1.0; big = .55 + .45 * math.sin(i * 1.9 + 1) * math.sin(i * .7); r = R * spread * (1.0 + .34 * u) * (1 + .13 * math.sin(3 * a + 1.3) + .10 * math.sin(5 * a + .4))
        if k < 1 and (big < 2.6 * (1 - k) or math.sin(a * 4 + 1.1) + .6 * math.sin(a * 7 + .3) < 3.4 * (1 - k) - 1.5): continue      # dying foam tears open into loose bits
        sz = (1.5 + 2.6 * big) * math.sin(math.pi * min(1, .18 + .82 * u)) ** .7 * k
        (F if math.sin(a) > -.15 else B).scr(x0 + math.cos(a) * r, y0 + math.sin(a) * r * K - sz * .4 - 1.4 * math.sin(math.pi * u), sz, math.sin(a) * r)
    return F, B


def pond(st, d, T, k, dry=0.0):
    """shallow water on wet sand: a soft dark wet edge, then clear pale water the ground shows through, a slow shimmer, two or three glints"""
    if k <= .05: return
    x, y = d.P(LAND[d.name]); r = np.hypot(_gx - x, (_gy - y) / K); X, Y = _gx - x + 64, _gy - y + 64; n = .8 * wavp(36, X / 12, Y / 8) + .45 * wavp(37, X / 6, Y / 4); e = 21 * k - r + 4.0 * n; wet = isl(cv2.medianBlur((e > -4).astype(np.uint8), 5).astype(bool), 20)
    if dry < 1: stain(st, wet, .16 * (1 - dry)); stain(st, wet & ~cv2.erode(wet.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), .12 * (1 - dry))      # damp sand, a little darker where it soaks in at the rim
    m = isl(cv2.medianBlur((e + 9 * dry * wavp(35, X / 8, Y / 4.5) > 1.5 + 25 * dry).astype(np.uint8), 5).astype(bool), 14)
    if not m.any(): return
    lay = st.residue; fade = clamp(1 - dry * 1.3); w_ = T / N; rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=2).astype(bool)
    lay.alpha = .38 + .10 * fade; lay.put(m, AQ[4])                                                            # the clear water: pale blue, the sand shows through
    core = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8), iterations=2).astype(bool); lay.alpha = .28 * fade; lay.put(isl(core, 12), AQ[3])      # a little deeper and bluer in the middle
    sh = np.sin(r / 2.3 - 2 * math.pi * w_ + 1.6 * wavp(38, X / 7, Y / 5)) + .5 * wavp(39, X / 5, Y / 3.5)       # the shimmer: soft light bands that run out from the middle
    lay.alpha = .30 * fade; lay.put(isl(m & ~rim & (sh > .95), 3), AQ[6])
    lay.alpha = .45; lay.put(rim & ~edge(m, 0, -1), AQ[2]); lay.alpha = .55; lay.put(isl(edge(m, 0, 1), 3), AQ[1])           # the wet edge, darkest on the near side
    lay.alpha = .80 * fade; lay.put(isl(edge(m, 0, -1) & (_gy < y - 1) & (np.cos(np.arctan2(_gy - y, _gx - x) * 2 + .7) > -.2), 3), AQ[6]); lay.alpha = 1.0      # the far lip catches the sky
    a = np.arctan2((_gy - y) / K, _gx - x); R = np.sqrt(np.clip(m.sum() / math.pi / K, 1, None))
    for i, (aa, q, L) in enumerate(((-2.45, .50, 5), (.35, .42, 2), (-1.15, .78, 2))):            # glints, far apart and never level with each other: one long streak on the sunlit side, two small sparks
        L = L * (.75 + .25 * math.sin(2 * math.pi * w_ + i * 2.2)) * fade; gx, gy = x + math.cos(aa) * R * q, y + math.sin(aa) * R * q * K
        if L >= 1 and m[int(gy), int(gx)]: lay.line([(gx - L / 2, gy), (gx + L / 2, gy)], hx('#ffffff') if i == 0 else AQ[7], 1)


def ripple(st, d, R, k):
    """the last ring that runs out over the puddle: a thin light line, broken in a few arcs"""
    x, y = d.P(LAND[d.name]); r = np.hypot(_gx - x, (_gy - y) / K); a = np.arctan2((_gy - y) / K, _gx - x); m = (np.abs(r - R - 1.2 * np.sin(a * 4)) < .5 + .9 * k) & (np.sin(a * 3 + 1) * .6 + np.sin(a * 5 + 2) * .4 > .25 - .7 * k); st.residue.put(isl(m & st.residue.on(), 5), AQ[6])


def spray(st, d, T, rel, stop, R, hurry=0.):
    """drops: some thrown off the lash, some off the tips of the spouts; they fall and are gone when they touch the ground"""
    x0, y0 = d.P(LAND[d.name])
    for i, age, life, r in cyc(T, N, 5, (7, 9), 51, rel, stop):
        age = age + hurry; a = r.uniform(-math.pi, math.pi); vz = r.uniform(3.0, 5.2); v = r.uniform(1.2, 3.0); g = 1.1; z = 5 + vz * age - .5 * g * age * age
        if z < 0: continue
        rr = R * .9 + v * age; drop(st.debris, x0 + math.cos(a) * rr, y0 + math.sin(a) * rr * K - z, (1.2, 1.7, 2.2)[i % 3], math.cos(a) * v, math.sin(a) * v * K - vz + g * age)


# ================================================================================================ THE PARTS
def gather(st, d, f):
    """frames 0-1: drops are drawn into her raised hand and wind into a ball"""
    lay = st.cast_back if d.name == 'N' else st.cast; x, y = d.hand_at(f); R = np.random.default_rng(4); out = math.atan2(y - FY + 24, x - FX)
    for i in range(9):
        a, r0, o = out + R.uniform(-1.5, 1.2), R.uniform(13, 24), R.uniform(-1.4, .8); t = (f - o) / 2.4
        if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 4; e = a + .9 * t; e0 = e - .25; q0 = q + 4; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85; drop(lay, X, Y, (1.1, 1.5, .6)[i % 3], X - x - math.cos(e0) * q0, Y - y - math.sin(e0) * q0 * .85)
    B = Suds(None); k = (.62, 1.0)[f]; B.scr(x, y, 4.0 * k)
    for j in range(2):
        for q in range(9): e = f * 1.7 + j * math.pi - q * .24; B.scr(x + math.cos(e) * (3.4 + q * .42) * k, y + math.sin(e) * (3.4 + q * .42) * .74 * k, (2.1 - q * .10) * k + .3)
    m = B.mask(isle=6); B.draw(lay, m, [AQ[1], AQ[2], AQ[3], AQ[4], AQ[5], AQ[6]]); outline(lay, m)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand_at(f) if phase == 'start' else d.hand); st.mark('impact_center', *d.P(LAND[d.name])); st.mark('max_reach', *d.P(REACH))
    if phase == 'start' and f < GO: gather(st, d, f); return st
    T, rel, stop = (f - 6, -2, None) if phase == 'start' else (f, None, None if phase == 'sustain' else 0); R, top = 12.5, TOP.get(d.name, 30.)
    s0, s1 = {'start': (0, (0, 0, .52, .92, 1, 1)[f] if phase == 'start' else 1), 'sustain': (0, 1), 'end': ((.30, .66, .92, 1, 1, 1, 1, 1, 1, 1)[f % 10], 1), 'interrupt': ((.40, .80, 1, 1, 1, 1)[f % 6], 1)}[phase]
    up = {'start': (0, 0, 0, 0, .6, .9)[f] if phase == 'start' else 1, 'sustain': 1, 'end': (1, 1, .92, .70, .38, .10, 0, 0, 0, 0)[f % 10], 'interrupt': (.84, .42, .10, 0, 0, 0)[f % 6]}[phase]
    wet = {'start': (0, 0, 0, 0, .6, .88)[f] if phase == 'start' else 1}.get(phase, 1); dry = {'end': (0, 0, 0, 0, .06, .16, .30, .48, .70, 1.2)[f % 10], 'interrupt': (0, .06, .20, .42, .70, 1.2)[f % 6]}.get(phase, 0); x0, y0 = d.P(LAND[d.name]); w_ = T / N
    pond(st, d, T, wet, dry); lay = st.back if d.away else st.front
    def throw():
        for X, Y, k, n in strays(T, d, None if rel is None else -3, {'end': -2, 'interrupt': -9}.get(phase)):
            for q, r in ((-1, 2.7), (-9, 1.9), (-17, 1.2)): drop(lay, X[q], Y[q], r * (1 - .35 * k) * (1.15 if n % 2 else .9), (X[q] - X[q - 4]) * 1.6, (Y[q] - Y[q - 4]) * 1.6)
        M = lash(T, d, s0, s1)
        if M is not None: put_over(lay, M, T)
    far, near = np.zeros((H, W), bool), np.zeros((H, W), bool)
    foam = {'end': (1, .96, .82, .60, .42, .28, .16, .08, 0, 0)[f % 10], 'interrupt': (1, .9, .7, .4, 0, 0)[f % 6]}.get(phase, min(1, .3 + .8 * up)); F = None
    if foam > .1 and up + foam > .5 * (phase == 'start'): F, B = ringfoam(d, T, R, foam, 1 + .55 * (1 - up) * (phase != 'start'))
    if F is not None and up <= .2: ripple(st, d, R * (1.1 + .9 * (1 - foam)), foam)
    if up > .2:
        C = crown(d, T, rel, stop, R * (.8 + .2 * up) if phase == 'start' else R * (1 + .35 * (1 - up)), top, up, phase in ('end', 'interrupt')); far = C[0] & (C[5] <= 0); near = C[0] & (C[5] > 0)
        bf = B.mask(isle=8); paintcrown(st.back if d.away else st.front, C, T, far); B.draw(lay, bf & ~near & ~far)
        outline(lay, far | bf); hb, hf = heads(d, T, rel, stop, R, top, up if not (phase in ('end', 'interrupt') and up < .5) else 0); hm = hb.mask(isle=3); lay.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm, RIM); hb.draw(lay, hm, up=.1)
    M = lash(T, d, s0, s1)
    if not d.away: throw()
    if up > .2:
        for x, y, r, vx, vy, fr in (beads(d, T, rel, stop, R, top, up) if not (phase in ('end', 'interrupt') and up < .5) else ()):
            if not fr: drop(lay, x, y, r, vx, vy)
        lay.cut(near); paintcrown(lay, C, T, near); fm = F.mask(isle=8); lay.cut(fm); F.draw(lay, fm, up=.08); allw = near | fm; m = cv2.dilate(allw.astype(np.uint8), CROSS).astype(bool) & ~allw; lay.cut(m); lay.put(m, RIM); hm = hf.mask(isle=3); lay.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm, RIM); hf.draw(lay, hm, up=.1)
    if d.away: throw()
    if up > .2:
        for x, y, r, vx, vy, fr in (beads(d, T, rel, stop, R, top, up) if not (phase in ('end', 'interrupt') and up < .5) else ()):
            if fr: drop(lay, x, y, r, vx, vy)
    spray(st, d, T, rel, stop, R, {'end': .5, 'interrupt': 1.6}.get(phase, 0) * f); st.shade(x0, y0 + 1, 17 * max(.3, up), 9 * max(.3, up)) if up > .1 else None
    x, y = d.P(LAND[d.name] - 4); st.pool(x, y, 34 * (.5 + .5 * up), (40, 130, 235), .22 * up)
    return st


def draw(anim, d, phase, f): return wa_draw(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return wa_meta(d, phase)
    ev = {'start': [(2, 'release'), (4, 'first_contact'), (5, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (4, 'damage_pulse')], 'end': [(0, 'emission_stops'), (9, 'ground_clear')], 'interrupt': [(0, 'emission_stops'), (5, 'ground_clear')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': 20, 'angle_degrees': 40}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': None, 'interrupt': None}[phase]}


VIEW = {'forward': ((180, 170), lambda dn: (round(90 - DIRS[dn][0] * 30), round(98 - DIRS[dn][1] * (26 if DIRS[dn][1] > 0 else 34))))}


def timeline(anim, d):
    if anim == 'area': return wa_timeline(d)
    return {'len': 1400, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (720, 'idle')], 'moments': [60, 110, 160, 210, 260, 400, 600, 750, 900], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 300, 'until': 700}, {'part': 'end', 'at': 700}]}


# ================================================================================================ AREA (tier 1, radius 40): the ground round her leaps up as a ring wall of water spikes while her hand rises,
# the wall falls outward in foam when she thrusts, and leaves a ring of shallow water that drains into damp sand. No steam: plain water.
# Her pose, her hand and her silhouette come from FW's area kit (fwa_*); it is imported when first needed, because FW imports W.
wa_R = 40                                                             # the game's radius for tier 1: one ring, 60 ms after the cast
wa_AT = 50                                                            # the parts ground and splash start 50 ms after the cast
wa_MS = [50] * 14 + [80] * 6                                          # ground: 0-3 the water under the rising wall, 4-7 the wall falls and the water spreads, 8-13 it drains, then the damp ring dries
wa_NS = 11                                                            # splash: 0-2 the wall leaps up and races out, 3 it stands, 4-6 it falls outward in foam, 7-10 the last drops land
wa_PH = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'ground': (len(wa_MS), wa_MS, False, 'any'), 'splash': (wa_NS, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': wa_PH, 'kind': 'water_ring', 'body': 'cast_hold'}
VIEW['area'] = ((170, 150), lambda dn: (85, 84))
wa_GLOW = (40, 130, 235)


def wa_kit():
    import FW; return FW


def wa_ring(e): return 17 + 25 * eout(clamp((e + .4) / 3.6), 2)     # how far out the wall stands (ground px), e = 50 ms steps from the start of splash
def wa_rise(e): return clamp((e + .5) / 2.6) ** .8 * (1 - clamp((e - 3.3) / 2.6) ** 1.1)      # how much of its height it has: up with her hand, down after the thrust
def wa_oval(a, r, z=0.): return FX + math.cos(a) * r, FY + math.sin(a) * r * K - z


@lru_cache(None)
def wa_spikes():
    """the spikes of the wall: (angle, height share, half width in radians, how late it rises in frames, lean). Tall ones at the back and the sides, never two alike"""
    r = np.random.default_rng(17); hs = (1.0, .50, .80, .36, .94, .62, .44, .86, .70, .32, 1.06); out = []
    for i in range(22): out.append(((i + r.uniform(-.35, .35)) / 22 * 2 * math.pi - math.pi, hs[i % 11] * r.uniform(.85, 1.1), r.uniform(.07, .12), r.uniform(-.35, .55), r.uniform(.30, .65)))
    return out


def wa_wall(e, top=24.):
    """the ring wall at time e -> (on, angle, z, q, height there, near) as W's crown gives them, and the tips [(x, y, height, near, number)]"""
    A = np.linspace(-math.pi, math.pi, 1100)[:, None]; R = wa_ring(e); g = 1 - .45 * np.clip(np.sin(A), 0, 1); fall = clamp((e - 3.3) / 2.6)
    Z = top * .24 * wa_rise(e) * (1 + .25 * np.sin(5 * A + e)); Zb = Z.copy(); lean = np.full_like(A, .40); cu = np.zeros_like(A); tips = []
    for i, (a0, h, wd, o, ln) in enumerate(wa_spikes()):
        k = wa_rise(e - o); da = np.abs((A - a0 + math.pi) % (2 * math.pi) - math.pi); p = np.clip(1 - da / (wd * (1 + 1.1 * fall)), 0, 1) ** (1.35 - .6 * fall); u = top * h * k * p
        lean = np.where(u > Z, ln + .35 * fall, lean); cu = np.where(u > Z, (1 if i % 2 else -1) * (.08 + .25 * fall), cu); Z = np.maximum(Z, u); gi = 1 - .45 * max(0, math.sin(a0))
        if top * h * k * gi > 3: tips.append((a0, top * h * k * gi, ln + .35 * fall, (1 if i % 2 else -1) * (.08 + .25 * fall), i))
    Z = Z * g; q = np.linspace(0, 1, 44)[None]; z = Z * q
    gone = (fall > 0) & (Z <= Zb * g + .01) & (np.sin(3 * A + 1.7) + .7 * np.sin(7 * A + .4) < 4.4 * fall - 1.4)      # while it falls, the low wall between the spikes tears open
    r = R + z * lean * q ** .7 * (1 + .5 * fall); X = FX + np.cos(A) * r + cu * z * z / 30; Y = FY + np.sin(A) * r * K - z
    M = zsplat(X, Y, np.where(gone | (Z < .6), np.nan, np.sin(A) * r + .02 * z), A, z, q, Z, np.sin(A))
    T = []
    for a0, zt, ln, c, i in tips:
        r = R + zt * ln * (1 + .5 * fall); T.append((FX + math.cos(a0) * r + c * zt * zt / 30, FY + math.sin(a0) * r * K - zt, zt, math.sin(a0), i))
    return M, T


def wa_foam(e):
    """foam: on the tip of every spike while it stands, and round the foot of the wall, where it rolls outward when the wall comes down -> (far, near)"""
    Fb, Fn = Suds(None), Suds(None); R = wa_ring(e); rise = wa_rise(e); fall = clamp((e - 3.3) / 2.6); rg = np.random.default_rng(6)
    for i in range(30):
        a = 2 * math.pi * (i + rg.uniform(-.3, .3)) / 30 - math.pi; big = .55 + .45 * math.sin(i * 1.9 + 1) * math.sin(i * .7); r = R + 1.5 + 5.5 * fall + 1.2 * math.sin(3 * a + 1.3)
        k = min(1, (e + .6) / 1.6) * (1 - clamp((e - 6.0) / 3.4)) ** .7
        if k <= 0 or (e > 5.3 and math.sin(a * 4 + 1.1) + .6 * math.sin(a * 7 + .3) < 3.0 * (e - 5.3) / 3.4 - 1.45): continue      # the foam tears open into loose bits while it dies
        sz = (1.4 + 1.8 * big) * (.7 + .6 * fall) * k * (1 - .25 * max(0, math.sin(a)))
        (Fn if math.sin(a) > 0 else Fb).scr(FX + math.cos(a) * r, FY + math.sin(a) * r * K - sz * .5, sz, math.sin(a) * r)
    return Fb, Fn


def wa_beads(e):
    """the heads of the tallest spikes tear off and fly out; drops are thrown off the falling wall -> [(x, y, r, vx, vy, ground y)]"""
    out = []; rg = np.random.default_rng(31)
    for i, (a0, h, wd, o, ln) in enumerate(wa_spikes()):
        if h < .6: continue
        t = e - o - 2.7
        if t < 0: continue
        gi = 1 - .45 * max(0, math.sin(a0)); z0 = 24 * h * gi; v = 3.2 + 2 * rg.uniform(); vz = 2.5 + 1.5 * rg.uniform(); z = z0 + vz * t - 1.25 * t * t
        if z < 0: continue
        r = wa_ring(e) + z0 * ln + v * t; x, y = wa_oval(a0, r, z); out.append((x, y, (1.6 if h > .9 else 1.3) * (1 - .1 * t), math.cos(a0) * v * .6, (math.sin(a0) * v * K - (vz - 2.5 * t)) * .6, wa_oval(a0, r)[1]))
    for j in range(16):                                               # and small drops off the falling wall
        a = (j + .5 * math.sin(j * 2.3)) / 16 * 2 * math.pi - math.pi; t = e - 4.0 - .4 * (j % 3)
        if t < 0: continue
        v = 4 + 1.5 * (j % 3); vz = 3 + (j % 4); z = 3 + vz * t - 1.3 * t * t
        if z < 0: continue
        r = wa_ring(e) + 6 + v * t; x, y = wa_oval(a, r, z); out.append((x, y, (1.0, 1.4, .8)[j % 3], math.cos(a) * v * .6, (math.sin(a) * v * K - (vz - 2.6 * t)) * .6, wa_oval(a, r)[1]))
    return out


def wa_splash(d, f):
    F = wa_kit(); st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + wa_R, FY); t0 = wa_AT + 50 * f; t1 = t0 + 50; e = float(f)
    M6, M7 = F.fwa_keep(d.name, t0, t1, 6), F.fwa_keep(d.name, t0, t1, 7)
    if wa_rise(e) > .04:
        M, tips = wa_wall(e); on, near = M[0], M[5]; fall = clamp((e - 3.3) / 2.6); far = on & (near <= 0); nr = on & (near > 0); Fb, Fn = wa_foam(e)
        for lay, wall, Fo, side in ((st.back, far, Fb, -1), (st.front, nr, Fn, 1)):
            fm = Fo.mask(isle=8); paintcrown(lay, M, e, wall & ~fm); Fo.draw(lay, fm, up=.08); allw = wall | fm; outline(lay, allw)
            hd = Suds(None)
            for x, y, zt, sn, i in tips:
                if (sn > 0) == (side > 0): c = min(2.6, .7 + zt * .10) * (1 + .5 * fall) * (1 - clamp((e - 5.2) / 1.2)); [hd.scr(x + ax * c, y + ay * c, c * qq, sn) for ax, ay, qq in ((0, 0, 1.), (-.9, .7, .7), (.9, .8, .62))]
            hm = hd.mask(isle=3); lay.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm & ~allw, RIM); hd.draw(lay, hm, up=.1)
    else: Fb, Fn = wa_foam(e); [(lambda lay, Fo: (lambda fm: (Fo.draw(lay, fm, up=.08), outline(lay, fm)))(Fo.mask(isle=8)))(l_, F_) for l_, F_ in ((st.back, Fb), (st.front, Fn))]
    for x, y, r, vx, vy, gy in wa_beads(e):
        if 3 < x < W - 4 and 3 < y < H - 4: drop(st.at(gy), x, y, r, vx, vy)
    for l in (st.back, st.front): l.cut(M6)
    k = .30 * wa_rise(e) + .10 * clamp(1 - abs(e - 4.5) / 2)
    for j in range(12): st.pool(*wa_oval(j / 12 * 2 * math.pi + .3, wa_ring(e)), 11, wa_GLOW, k)
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 15) / 8, 0, 1) * np.clip((F.fwa_room(d.name, t0, t1) - 4) / 6, 0, 1))[..., None]
    return st


def wa_ground(st, tt):
    """the water the wall stands in, the shallow ring of water it leaves when it falls, and the damp sand that dries"""
    X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); aa = np.arctan2(Y, X); u = (aa / (2 * math.pi) + .5) * 40
    if tt >= .8:                                                       # damp sand under the path of the wall
        dry = clamp((tt - 9) / 14); rd = wa_ring(min(tt, 6)) + 3 + 3 * clamp((tt - 3) / 3); n = .9 * wavp(86, u, rr / 9, 40, 32) + .5 * wavp(87, u * 2, rr / 5, 80, 32); e_ = np.minimum(rr - 19, rd - rr) + 3.0 * n
        m = isl(cv2.medianBlur((e_ > 1 + 16 * dry ** .8).astype(np.uint8), 5).astype(bool), 20) & (rr > 18)      # it dries by shrinking, never by going faint (no near-invisible pixels)
        stain(st, m, max(.11, .17 * (1 - .75 * dry))); stain(st, m & ~cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), .10) if dry < .5 else None
    if tt >= 12: return
    R = wa_ring(tt); ro = R + 2 + 5 * clamp((tt - 3.5) / 3); wd = float(np.interp(tt, (0, 2, 4, 6, 9, 12), (3.5, 5.5, 12, 15, 9, 0))); ri = max(19.5, ro - wd)
    n = wavp(41, u, tt * .35, 40, 32); n2 = wavp(43, u * 1.5, rr / 4, 60, 32); m = (rr < ro + 1.5 * n) & (rr > ri - 1.5 * n2)
    if tt > 6: m &= n2 + .6 * n > -1.2 + .30 * (tt - 6)              # it drains: dry gaps open in it
    m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 10)
    if not m.any(): return
    if tt < 4.5:                                                       # the churning foot of the wall: solid water
        T = .40 + .18 * n2 + .14 * np.clip((ro - rr) / 3, -1, 1); flat(st.ground, m, np.clip(T, .02, .98), AQ[1:6], .6, 5); st.ground.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & (rr > R - 1), RIM)
        return
    lay = st.residue; fade = 1 - clamp((tt - 7) / 5); rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=2).astype(bool)      # shallow clear water: the sand shows through
    lay.alpha = .40 + .12 * fade; lay.put(m, AQ[4]); core = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool); lay.alpha = .26 * fade; lay.put(isl(core & (n2 > 0), 8), AQ[3])
    sh = np.sin(rr / 2.2 - tt * 1.3 + 1.4 * n2); lay.alpha = .35 * fade; lay.put(isl(m & ~rim & (sh > .93), 3), AQ[6])
    lay.alpha = .50; lay.put(rim & (rr < ro - 2), AQ[2]); lay.alpha = .85 * fade; lay.put(isl(rim & (rr >= ro - 2) & (wavp(47, u * 3, tt * .5, 120, 32) > -.5 + .9 * clamp((tt - 5) / 4)), 2), FOAM[2]); lay.alpha = 1.0      # the inner wet edge; foam on the outer lip


def wa_cast(d, f, sc=1.0):
    """her hand during cast_area; sc > 1 = a bigger ball and a wider fan (the stronger water spells)"""
    F = wa_kit(); st = Stage(); st.mark('caster_feet', FX, FY); x, y = F.fwa_hand(d, f); st.mark('emission', x, y); lay = st.cast_back if d.name == 'N' else st.cast; t0, t1 = F.fwa_CT[f], F.fwa_CT[f + 1]
    M6 = F.fwa_keep(d.name, t0, t1, 6)
    if f <= 3:                                                         # drops are pulled up into her palm and wind into a ball that spins while the wall rises with her hand
        rg = np.random.default_rng(4); tx, ty = F.fwa_hand(d, 3); out = math.atan2(ty - FY + 24, tx - FX)
        for i in range(9):
            a, r0, o = out + rg.uniform(-1.5, 1.2), rg.uniform(13, 24), rg.uniform(-1.4, 1.2); t = (f - o) / 2.4
            if not 0 <= t < 1: continue
            q = r0 * (1 - t) ** 1.2 + 4; e = a + .9 * t; e0 = e - .25; q0 = q + 4; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85
            if M6[int(round(Y)), int(round(X))] and math.hypot(X - x, Y - y) > 8: continue
            drop(lay, X, Y, (1.1, 1.5, .6)[i % 3], X - x - math.cos(e0) * q0, Y - y - math.sin(e0) * q0 * .85)
        B = Suds(None); k = (.62, .85, 1.0, 1.05)[f] * sc; B.scr(x, y, 3.6 * k)
        for j in range(2):
            for q in range(9): e = f * 1.7 + j * math.pi - q * .24; B.scr(x + math.cos(e) * (3.2 + q * .40) * k, y + math.sin(e) * (3.2 + q * .40) * .74 * k, (2.0 - q * .10) * k + .3)
        m = B.mask(isle=6); B.draw(lay, m, [AQ[1], AQ[2], AQ[3], AQ[4], AQ[5], AQ[6]]); outline(lay, m); st.pool(x, y, 8 + f, wa_GLOW, .10 + .04 * f, 1)
    else:                                                              # 4: the thrust: the ball bursts off her palm, a fan of drops flies the way she faces; 5-6 they fall
        k = f - 4; b0 = math.atan2(d.dy * K, d.dx) if abs(d.dx) + abs(d.dy) > 0 else 0.; t = k + .7; nf = 7 if sc <= 1 else 11
        for j in range(nf):
            b = b0 + (j - (nf - 1) / 2) * .34 * 7 / nf * (1 + .25 * (sc - 1)); v = (3.6, 4.6, 5.4)[j % 3] * sc; vz = 2.4 + .6 * (j % 2); z = vz * t - .9 * t * t
            X, Y = x + math.cos(b) * v * t, y + math.sin(b) * v * t - z
            if not (3 < X < W - 4 and 3 < Y < H - 4) or y - Y + 40 < 0: continue
            drop(lay, X, Y, (1.6, 1.3, 1.1)[j % 3] * (1 - .12 * k) * min(1.25, sc), math.cos(b) * v * .7, (math.sin(b) * v - (vz - 1.8 * t)) * .7)
        if k == 0:
            B = Suds(None)
            for j in range(5): e = b0 + (j - 2) * .6; B.scr(x + math.cos(e) * 3.2 * sc, y + math.sin(e) * 2.6 * sc, (1.9 - .2 * abs(j - 2)) * sc)
            m = B.mask(isle=4); B.draw(lay, m, [AQ[2], AQ[3], AQ[4], AQ[5], AQ[6], AQ[7]]); outline(lay, m)
        st.pool(x, y, (10, 7, 5)[k], wa_GLOW, (.16, .07, .03)[k], 1)
    for l in st.L.values(): l.cut(M6 & (np.hypot(_gx - x, _gy - y) > 9))
    return st


def wa_ground_part(f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + wa_R, FY); wa_ground(st, sum(wa_MS[:f]) / 50); return st


def wa_draw(d, phase, f): return wa_cast(d, f) if phase == 'cast' else wa_splash(d, f) if phase == 'splash' else wa_ground_part(f)


def wa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': wa_R, 'radius_y_px': round(wa_R * K)}
    if phase == 'cast':
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'hand_charged'), (4, 'release')],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, the thrust). Start ground and splash 50 ms after the cast, while this part still runs: the wall rises with her hand and falls when she thrusts.'}
    if phase == 'ground':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': wa_AT, 'events': [(0, 'damage_pulse', {'radius_px': wa_R}), (4, 'wall_falls'), (19, 'ground_clear')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': wa_R, 'active_frames': [0]},
                'note': 'the same for every direction: the water at the foot of the wall, the shallow ring it leaves, and the damp sand (keeps 19 px off her feet). Start it 50 ms after the cast, together with splash; frame 0 is the game\'s one ring (60 ms, radius 40).'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': wa_AT, 'events': [(0, 'wall_rises'), (3, 'full_reach'), (4, 'wall_falls'), (10, 'last_drops')],
            'note': 'drawn for each direction: the wall passes behind her and leaves 6 px round her silhouette (the light keeps off her too). Start it 50 ms after the cast, together with ground.'}


def wa_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 45), (160, 45), (-60, 48), (70, 48))):    # preview only: four slimes at the edge of the ring
        x, y = wa_oval(math.radians(da), r); E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(11)]
    return {'len': wa_AT + sum(wa_MS) + 200, 'moments': [50, 100, 150, 200, 250, 300, 400, 600, 900], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'ground', 'at': wa_AT}, {'part': 'splash', 'at': wa_AT}]}
