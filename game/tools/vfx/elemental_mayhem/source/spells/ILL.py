"""ILL - Ice Storm. Tier 3 in two beats. First a blizzard roars out of her hand: long ribbons of driven snow fan out over the target, snow rolls low over the ground, everything it touches is locked in clusters of ice and the ground turns white.
Then a breath of silence, she brings her arm down, and several razor-thin bolts fall straight out of the sky in the same instant: the ice bursts into tumbling shards.
From the original: the fan of white ribbons, the lumpy ice-blue snow, the clear blue crystals, the white-violet bolts, the lilac arcs on the frost. (LLL is the dark one: cloud and thick pillars. This one is pale, cold and sharp.)
The wind and the frost sheet are drawn eight times; ice and bolts stand upright and are the same from every side."""
from dirs import *
from sim import Fluid, blob, solid, rotm, crystal3, tree, cloud, noise as lumpy
from LLL import volt, fork, Roots, forked, runners, gather, palm, lands, THRUST
from PIL import Image, ImageDraw

ID, NAME, TIER = 'ILL', 'Ice Storm', 3
REACH, GO = 138, 4                                                    # the game's reach; frame of `start` in which the storm leaves her hand
NS, N, NX, NF, NI, HIT = 14, 12, 12, 16, 16, 2                          # frames: start, loop, end, frost loop, ice loop; HIT = impact frame of the strike parts
PH = {'start': (NS, 50, False), 'blizzard': (N, 50, True), 'blizzard_end': (NX, 50, False), 'frost_start': (12, 50, False), 'frost': (NF, 60, True), 'frost_end': (10, 60, False), 'call': (9, THRUST + [50] * 5, False)}
for _s in ('', '_b', '_c'): PH['ice' + _s] = (9, 50, False, 'any'); PH['ice_loop' + _s] = (NI, 60, True, 'any'); PH['strike' + _s] = (12, 50, False, 'any')
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray_then_sky_strike', 'body': 'cast_hold'}}

P_ = lambda *c: [hx(x) for x in c]
GUST = P_('#4f74b8', '#8db4e2', '#cfe6fa', '#ffffff')                    # ribbons: deep, shade, body, crest
MIST = P_('#6f8fca', '#a3c3ea', '#d6ebfb', '#f8fdff')                    # rolling snow
CLEAR = P_('#1e3a8a', '#2f67c8', '#4f9ce6', '#8fd0f6', '#cdeefc', '#f4fdff')      # quiet ice
DUSKY = P_('#2a2690', '#4448c8', '#6a80ea', '#98bdf8', '#cfe4ff', '#ffffff')      # a first trace of current
LIVE = P_('#1f1268', '#33209a', '#4e39c9', '#7364ea', '#a59cfb', '#e9e4ff')       # violet glass, the bolt is in it
BORN = P_('#9a7cf8', '#cbb8ff', '#ece4ff', '#ffffff', '#ffffff', '#ffffff')       # white-hot, the moment of the strike
COLD = P_('#8fd0f6', '#cdeefc', '#e4f7ff', '#ffffff', '#ffffff', '#ffffff')       # white-cold, the moment it freezes
RAMP, EDGE = (CLEAR, DUSKY, LIVE, BORN, COLD), P_('#141e54', '#181a58', '#140c40', '#5a2fd0', '#4f9ce6')
RAZOR, LILAC = P_('#5426c8', '#9a78fa', '#dccfff', '#ffffff'), P_('#5a2fd0', '#a98bff', '#e6dcff', '#ffffff')
HOAR = P_('#5c82c2', '#86abdb', '#a9cbec', '#d2e8f9', '#ffffff')         # frost on the ground: rim, sheet, lit sheet, ferns, glints
BLUE, VIOLET, WHT = (40, 110, 230), (84, 42, 255), (255, 255, 255)
LAND = {'N': 62, 'NE': 48, 'NW': 48, 'E': 34, 'W': 34, 'SE': 32, 'SW': 32, 'S': 34}      # px in front of her where the wind from her hand reaches the ground: no snow and no frost nearer, nothing may seem to start at her feet
half = lambda u: 10 + .45 * np.asarray(u, float)                        # half width of the storm u px in front of her
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


# ================================================================================================ TOOLS
def stroke(pts, w, head=.75):
    """mask of one tapered brush stroke along pts (tail -> head), w = half width at its thickest"""
    p = np.asarray(pts, float); d = np.gradient(p, axis=0); l = np.hypot(d[:, 0], d[:, 1]) + 1e-6; n = np.stack([-d[:, 1] / l, d[:, 0] / l], 1); t = np.linspace(0, 1, len(p)); q = t ** .75 * (1 - t) ** head; q = (q / q.max() * w)[:, None]
    im = Image.new('1', (W, H)); ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in np.concatenate([p + n * q, (p - n * q)[::-1]])], fill=1); return np.array(im)


def ribbon(lay, pts, w, cols=GUST, head=.75):
    """a ribbon of driven snow: one long brush stroke, its lower rim in shade, the crest white, a loose strand flying beside it"""
    if len(pts) < 4 or w < .7: return
    p = np.asarray(pts, float); n = len(p)
    if w > 2.6 and n > 9: i = n // 4; lay.put(stroke(p[i:n - n // 5] + (0, w * 1.5 + .6), max(.8, w * .28), head), cols[1])
    m = stroke(p, w, head); lay.put(m, cols[1]); lay.put(stroke(p - (0, max(.8, w * .34)), w * .82, head) & m, cols[2])
    if w > 1.5: lay.put(stroke(p[n // 4:] - (0, w * .46), max(.7, w * .38), head) & m, cols[3])


def full(b):
    """the box that solid() returns -> a mask of the whole picture"""
    M = np.zeros((H, W), bool)
    if b is None: return M
    x0, y0, on = b; h, w = on.shape; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 > X0 and Y1 > Y0: M[Y0:Y1, X0:X1] = on[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    return M


def line_mask(pts, w): im = Image.new('1', (W, H)); ImageDraw.Draw(im).line([(float(x), float(y)) for x, y in pts], fill=1, width=int(w), joint='curve'); return np.array(im)


def gem(lay, x, y, L, w, lean=0.0, seed=0, g=1.0, e=0, v=0, f=0, tilt=.30, tip=.5, sides=5):
    """a crystal standing on (x, y). g = grown 0..1.1, e = heat (0 clear ice, 1 trace, 2 violet-lit, 3 white-hot, 4 just frozen), v = thread of current inside (0..3)"""
    if g <= .08: return
    M = full(crystal3(lay, x, y, L, w, lean, seed * .7, tip, seed, RAMP[e], g, EDGE[e], sides, .42, WHT, tilt))
    if v and L * g > 14:
        h = L * min(1.1, g) * math.cos(tilt) * .84; T = tree(seed * 7 + 3, (x, y - 2), (x + math.sin(lean) * h, y - math.cos(lean) * h), jag=.14, forks=0, f=f, wob=.05)[0][0]
        if v > 1: lay.put(line_mask(T, min(v, 3) + 1) & M, RAZOR[1])
        lay.put(line_mask(T, max(1, v - 1)) & M, WHT if v > 1 else LILAC[2])


@lru_cache(4096)
def _dart(sides, seed, w, L, t0, t1):
    r = np.random.default_rng(seed); N_, D = [], []; a0 = r.uniform(0, 6.28)
    for i in range(sides): a = a0 + (i + r.uniform(-.2, .2)) * 2 * np.pi / sides; N_.append((math.cos(a), 0, math.sin(a))); D.append(w * r.uniform(.78, 1))
    for s, t in ((-1, t1), (1, t0)):
        if t <= 1: a = r.uniform(0, 6.28); v = np.array([math.cos(a) * 1.15, s, math.sin(a) * 1.15]); l = np.linalg.norm(v); N_.append(tuple(v / l)); D.append(L / 2 / l); continue      # snapped off: one slanting break
        for i in range(sides): a = a0 + (i + .5 + r.uniform(-.3, .3)) * 2 * np.pi / sides; k = w / t * r.uniform(.8, 1.25); v = np.array([math.cos(a), s * k, math.sin(a)]); l = np.linalg.norm(v); N_.append(tuple(v / l)); D.append(k * L / 2 / l)
    return np.array(N_), np.array(D)


def dart(lay, x, y, L, w, R, seed=0, e=0, t0=.2, t1=.5, sides=5):
    """a loose piece of ice, L long and 2 w wide, turned by R"""
    if L < 3: return
    L, w = round(L), round(w, 1); n_, D = _dart(sides, seed, w, L, L * t0, L * t1); z = (L / 2 + w + 3) / 1.9; solid(lay, x, y, (n_, D / z), z, R, RAMP[e], edge=WHT if w > 1.8 else None, outline=EDGE[e], glass=.42, grain=0, seed=seed)


class Shards:
    """broken ice with weight: every piece is a small solid crystal that flies, tumbles, bounces once, tips over, lies flat and melts"""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.A = []
    def piece(s, f, x, y, z, vx, vy, vz, L, w, rot, spin, g=4.0, melt=3.0, seed=0, ends=(.2, .7)): s.A.append((f, x, y, z, vx, vy, vz, L, w, np.array(rot, float), np.array(spin, float), g, melt, int(seed), ends))
    def add(s, f, n, x, y, z, out, up, size, ang, g=3.6, spread=4, melt=2.0):
        u = s.r.uniform
        for i in range(n): a = ang[0] + (ang[1] - ang[0]) * (i + u(.1, .9)) / n; v = u(*out); L = size[0] + (size[1] - size[0]) * u(0, 1) ** 1.6; s.piece(f, x + u(-spread, spread), y + u(-spread, spread) * K, u(*z), math.cos(a) * v, math.sin(a) * v * K, u(*up), L, L * u(.17, .25), u(0, 6.28, 3), u(-.5, .5, 3), g, melt + u(0, 1.5), u(0, 900))
    def draw(s, st, f):
        out = []
        for f0, x, y, z, vx, vy, vz, L, w, a, sp, g, melt, sd, ends in s.A:
            k = f - f0
            if k < 0: continue
            T = (vz + math.sqrt(vz * vz + 2 * g * z)) / g; vb = min(4.5, (g * T - vz) * .28); T2 = 2 * vb / g; t = min(k, T); h = z + vz * t - .5 * g * t * t; go = t
            if k > T: t2 = min(k - T, T2); h = vb * t2 - .5 * g * t2 * t2; go = T + t2 * .45
            q = min(1 - clamp((k - T - T2) / melt), (12.4 - f) / 3.5)          # all gone with the last frame
            if q < .34: continue
            X, Y = x + vx * go, y + vy * go; h = max(0, h); A = a + sp * t; l = L * (.45 + .55 * q); w_ = w * (.4 + .6 * q)
            if k > T: fl = np.array([round(A[0] / math.pi) * math.pi, A[1], (math.floor(A[2] / math.pi) + .5) * math.pi + .35 * math.sin(sd)]); A = A + (fl - A) * clamp((k - T) / max(1.6, T2))      # tips over and lies flat
            out.append((Y, X, h, l, w_, rotm(*A), sd, ends, 3 if k < 1 else 2 if k < 2 else 1 if k < 3.5 else 0))
        for Y, X, h, l, w_, R, sd, ends, e in sorted(out, key=lambda q: q[0]): near = clamp(1 - h / 40); st.shade(X, Y + 1, l * (.28 + .2 * near), max(1.6, l * .13)); dart(st.debris, X, Y - h - w_ * .6, l, w_, R, sd, e, *ends, 5 if w_ > 4.5 else 4)


def glint(lay, x, y, s, col=WHT):
    """a small four-pointed sparkle"""
    if s < 1: return
    x, y, s = int(round(x)), int(round(y)), int(round(s)); lay.line([(x - s, y), (x + s, y)], col, 1); lay.line([(x, y - s), (x, y + s)], col, 1)


# ================================================================================================ BEAT 1: THE BLIZZARD
def root(d):
    """her hand as a place in the world: how far along the cast, how far sideways, how high"""
    u, v = d.inv(d.hand[0], d.hand[1] + 28); return u, v, 28.0


def stream(d, r, s, low=False):
    """one streamline of the gale: it leaves the hand, fans out into the cone and runs level. s = place across the cone, -1..1. -> points every 4 px on the screen, the same on the ground"""
    u0, v0, z0 = root(d); u = np.arange(u0, REACH + 14, 4.0); q = np.clip((u - u0) / 62, 0, 1); q = q * q * (3 - 2 * q); z1 = r.uniform(2, 9) if low else r.uniform(6, 36) * (1 - .35 * abs(s)); A, lam, ph = r.uniform(2.0, 4.5), r.uniform(17, 26), r.uniform(0, 6.28)
    v = v0 * (1 - q) + s * half(u) * q + A * q * np.sin(u / lam + ph); z = z0 * (1 - q) + z1 * q + .7 * A * q * np.sin(u / lam * 1.2 + ph + 1.4)
    if r.random() < .4 and not low: c = r.uniform(80, 118); z = z + r.uniform(9, 15) * np.exp(-((u - c) / 17) ** 2)      # thrown up over a gust on the way
    return np.stack(d.P(u, v, z), 1), np.stack(d.P(u, v, 0), 1)


def side(st, d, y): return st.back if d.away or (not d.near and y < FY - 1) else st.front


def ribbons(st, d, T, rel=None, stop=None):
    """the gale itself: long white ribbons that race along their streamlines"""
    L = []
    for i, age, life, r in cyc(T, N, 13, (12.5, 15.5), 31, rel, stop):
        s = ((i * .618 + .07) % 1) * 2 - 1; w = (4.6, 3.2, 5.2, 2.6, 4.0, 2.2)[i % 6]; n = (15, 19, 12, 17)[i % 4]; P, G = stream(d, r, s); h = age / life * (len(P) + n); a, b = int(max(0, h - n)), int(min(len(P), h))
        if b - a >= 5: L.append((G[-1][1], P[a:b], w * min(1, .12 + 1.15 * (b - a) / n)))
    for y, p, w in sorted(L, key=lambda q: q[0]): ribbon(side(st, d, y), p, w)


def flakes(st, d, T, rel=None, stop=None):
    """driven snow: short bright streaks between the ribbons, faster than they are"""
    for i, age, life, r in cyc(T, N, 26, (5, 8), 57, rel, stop):
        s = r.uniform(-1, 1); P, G = stream(d, r, s, i % 3 == 0); o = r.uniform(0, 9); k = int(o + age / life * (len(P) - o)); m = min(len(P) - 1, k + (2 if i % 2 else 3))
        if m - k >= 2 and 0 < age / life < .97: side(st, d, G[-1][1]).line([tuple(P[k]), tuple(P[m])], (WHT, GUST[2])[i % 2], 1)


def snow(st, d, T, rel=None, stop=None, k=1.0, front=999):
    """the snow that rolls low over the ground under the wind: many small lumps, torn into streaks, with a ragged head that piles up where the storm ends. It lies under everybody who stands in it"""
    F = np.zeros((H, W), np.float32); U, V = d.field(); t = 6.0 * T / N; n = wavp(71, U / 25 - t, V / 9, 6, 32) * .55 + wavp(73, U / 12 - 2 * t, V / 5, 12, 32) * .45
    for i, age, life, r in cyc(T, N, 30, (12, 16), 43, rel, stop):
        q = age / life; u0 = LAND[d.name] + 4; u = u0 + (REACH + 4 - u0) * (1 - (1 - q) ** 1.25); s = ((i * .618 + .31) % 1) * 2 - 1; v = s * half(u) * .86 + 2 * math.sin(i); e = clamp(q * 7) * clamp((1 - q) * 3.4) ** .8; a, b = lerp(9, 19, q) * r.uniform(.8, 1.25), lerp(4.5, 9.5, q) * r.uniform(.8, 1.2); z = 2 + 6 * q * (i % 3 == 0)
        if e > .03: U_, V_ = d.inv(_gx, _gy + z); F += np.exp(-(((U_ - u) / a) ** 2 + ((V_ - v) / b) ** 2) * 1.1) * e * .92
    g = wavp(77, U / 19 - 4.0 * T / N, V / 2.9, 4, 64) + .5 * n; F = F * np.clip(1 + .62 * n + .22 * g, .06, 2.0) * smooth(U, LAND[d.name] - 8, LAND[d.name] + 10) * (.6 + .4 * k) * np.clip((front + 12 - U + 6 * n) / 16, 0, 1); cloud(st.residue, F, MIST, cut=.36, speck=34, soft=.7)
    on = st.residue.on(); in_ = on & cv2.erode(on.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); st.residue.put(in_ & (g > 1.55) & (F > .5), MIST[3]); st.residue.put(in_ & (g < -1.60), MIST[1])      # thin streaks: the wind combs it


def crest(st, d, T, rel=None, stop=None, front=999):
    """the head of the storm: torn gusts that curl up and over where the wind runs out"""
    for i, age, life, r in cyc(T, N, 7, (6, 8), 83, rel, stop):
        q = age / life; s = ((i * .618 + .5) % 1) * 2 - 1; u = min(REACH - 22 + 26 * q, front + 8 * q); v = s * half(u) * .92; R = lerp(5, 11, q) * r.uniform(.85, 1.25); t = np.linspace(0, 1, 12); b = -2.0 + 3.9 * q - 2.5 * (1 - t); x, y = d.P(u, v, R * .7 + 2); sg = 1 if d.dx > .05 or (abs(d.dx) <= .05 and i % 2) else -1
        ribbon(side(st, d, d.P(u, v)[1]), np.stack([x + sg * np.cos(b) * R * 1.25, y + np.sin(b) * R], 1), 2.9 * math.sin(math.pi * clamp(q * .9 + .08)), head=.6)


def breath(st, d, f):
    """the first frames: cold air is drawn into her hand, strokes of wind wind round it into a white knot"""
    lay = st.cast_back if d.away else st.cast; x, y = d.hand; sg = 1 if x >= FX else -1
    for i in range(7):                                                  # long thin strokes sucked in from the front and from below; they pass behind her, never across her face or body
        r = np.random.default_rng(60 + i); b = r.uniform(-1.25, 1.9); b = b if sg > 0 else math.pi - b; t = (f - r.uniform(-1.2, 1.6)) / 3.0
        if not 0 <= t < 1: continue
        r1 = lerp(r.uniform(22, 34), 3, t ** .8); L = np.linspace(1, 0, 9); R = r1 + 13 * L * (1 - .5 * t); c = b + sg * (.95 * (1 - t) + .55 * L); ribbon(st.cast_back, np.stack([x + np.cos(c) * R, y + np.sin(c) * R * .86], 1), (2.2, 1.6, 1.9)[i % 3] * math.sin(math.pi * clamp(.2 + t * .7)))
    R = (0, 2.6, 5.2, 7.4, 8.2, 6.0, 3.0)[min(f, 6)]
    if R > 1.5:
        for j in range(3): h = f * 1.15 * sg + j * 2.094; t = np.linspace(0, 1, 12); b = h - sg * 1.9 * (1 - t); ribbon(st.cast_back, np.stack([x + np.cos(b) * R * 1.2, y + np.sin(b) * R * .80], 1), max(1.0, R * .27))      # bent blades of wind that turn round the palm, behind her
        for r_, c in ((R * .62, GUST[1]), (R * .46, GUST[2]), (R * .28, WHT)): lay.disc(x, y, r_, r_ * .9, c) if r_ >= 1 else None


def palmwind(st, d, T, k=1.0):
    """where the gale leaves the palm: two short blades that turn with it and a white core, so it is plain that the hand makes the wind"""
    lay = st.cast_back if d.away else st.cast; x, y = d.hand; sg = 1 if x >= FX else -1; R = 5.4 * k
    if R < 1.6: return
    for j in range(2): h = sg * (T / N * 4 * math.pi) + j * math.pi; t = np.linspace(0, 1, 10); b = h - sg * 1.8 * (1 - t); ribbon(st.cast_back, np.stack([x + np.cos(b) * R * 1.25, y + np.sin(b) * R * .85], 1), 1.7 * k)
    for r_, c in ((3.4 * k, GUST[1]), (2.5 * k, GUST[2]), (1.5 * k, WHT)): lay.disc(x, y, r_, r_ * .9, c) if r_ >= 1 else None


def jet(st, d, g):
    """the moment of release: a fist of white wind leaves the palm, flies in a narrow fan to the ground in front of her and only there the snow begins. g = 0 just out of the hand, 1 almost there, 2 it hits the ground, 3 the tail follows"""
    if not 0 <= g < 4: return
    lay = st.cast_back if d.away else st.cast; hx_, hy_ = d.hand; h0, t0 = (.50, .96, 1.0, 1.0)[g], (0, .04, .34, .70)[g]
    for j, (s_, du, w) in enumerate(((-.62, 16, 3.4), (.62, 18, 3.4), (-.30, 24, 4.4), (.34, 26, 4.2), (0, 32, 5.8))):
        u = LAND[d.name] + du; x, y = d.P(u, s_ * float(half(u)), 3); x = lerp(x, hx_ + 6, .5) if d.name == 'S' else x; t = np.linspace(t0, h0 * (1 - .05 * (j % 3)), 14); b = 4.0 * s_ * np.sin(t * math.pi)
        n = math.hypot(x - hx_, y - hy_) + 1e-6; ribbon(lay, np.stack([lerp(hx_, x, t) - (y - hy_) / n * b, lerp(hy_, y, t) + (x - hx_) / n * b], 1), w * (1.0, 1.05, .85, .5)[g], head=.8)
    x, y = lerp(hx_, d.P(LAND[d.name] + 20)[0], h0 * .8), lerp(hy_, d.P(LAND[d.name] + 20)[1], h0 * .8); st.pool(x, y, (20, 26, 28, 24)[g], BLUE, (.42, .40, .30, .18)[g], .8)


def wind(st, d, T, rel=None, stop=None, k=1.0, front=999, glow=1.0):
    snow(st, d, T, rel, stop, k if rel is not None else 1, front); ribbons(st, d, T, rel, stop); flakes(st, d, T, rel, stop); crest(st, d, T, None if rel is None else rel + 3, stop, front)
    for u, q in ((LAND[d.name] + 12, .28), (84, .34), (114, .30)): x, y = d.P(max(LAND[d.name], min(u, front))); st.pool(x, y, 30 + u * .30, BLUE, q * k * glow) if glow > 0 else None


def blizzard(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); st.mark('max_reach', *d.P(REACH))
    if phase == 'start':
        k = clamp((f - GO + 1) / (NS - GO)); st.mark('front', *d.P(lerp(16, REACH, k) if f >= GO else 0))
        if f < 7: breath(st, d, f); st.pool(d.hand[0], d.hand[1], 12 + 3 * f, BLUE, .14 + .07 * f if f < 5 else .3, .9)
        if f >= GO: jet(st, d, f - GO); g = clamp((f - GO - 1) / (NS - GO - 2)); wind(st, d, f - NS, GO - NS - .6, None, k, lerp(LAND[d.name] - 20, REACH, g), clamp((f - GO - 1) / 4)); palmwind(st, d, f - NS, clamp((f - GO) / 3)) if f > 5 else None
    elif phase == 'blizzard': wind(st, d, f); palmwind(st, d, f)
    else: wind(st, d, f, None, 0, 1 - clamp((f + 1) / 8)); palmwind(st, d, f, 1 - clamp((f + 1) / 3))
    return st


# ------------------------------------------------------------------------------------------------ the frost on the ground
@lru_cache(None)
def sheet(name):
    """the frozen ground as a map: s = how deep inside the sheet every pixel lies (px, < 0 = outside), n = lumps, two sets of ferns = feathers of hoarfrost that grow along the wind"""
    d = Dir(name); U, V = d.field(); n = lumpy(58, 26, 3); n2 = lumpy(61, 9, 2); s = np.minimum(np.minimum(REACH + 2 - np.hypot(U, V * .80), (U - LAND[d.name]) * 1.2), half(U) * .94 - np.abs(V)); s = s + 8 * n + 2.4 * n2; F = np.zeros((H, W), bool); F2 = F.copy(); r = np.random.default_rng(17)
    for i in range(34):                                                 # a spine with short side barbs, in ground space
        u = r.uniform(LAND[name] + 6, REACH - 10); v = r.uniform(-.85, .85) * float(half(u)); a = math.atan2(v, 70) + r.uniform(-.5, .5); L = r.uniform(9, 19); c, q = math.cos(a), math.sin(a); g = lambda t, w: d.P(u + c * t - q * w, v + q * t + c * w); M = line_mask([g(0, 0), g(L, 0)], 1)
        for t in np.arange(3, L - 1, 3.6): b = (L - t) * .42; M |= line_mask([g(t, 0), g(t + b * .8, b)], 1) | line_mask([g(t, 0), g(t + b * .8, -b)], 1)
        (F if i % 3 else F2)[M] = True
    return s, n, n2, F, F2


def frost(d, phase, f):
    """a sheet of hoarfrost, flat on the ground. It grows with the head of the storm, then lies still: a slow sheen drifts over it and crystals wink. At the end it breaks into patches and dries up from the rim"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', *d.P(REACH)); s, n, n2, F, F2 = sheet(d.name); U, V = d.field(); T = f if phase == 'frost' else 0; lay = st.ground; al = .86
    if phase == 'frost_start': s = np.minimum(s, lerp(LAND[d.name], REACH + 16, eout(clamp((f + 1) / 12), 1.35)) - U + 7 * n)
    if phase == 'frost_end': k = (f + 1) / 10.5; s = s - 26 * k ** 1.5; s = np.where(n * .5 + .18 * n2 + .55 > k * 1.5 - .42, s, -9); al = .86 * (1 - clamp((k - .55) / .45) * .6)
    on = cv2.morphologyEx((s > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    if not on.any(): return st
    rim = on & ~cv2.erode(on.astype(np.uint8), CROSS).astype(bool); sheen = np.sin((U * .9 + V * .35) / 92 * 2 * math.pi - 2 * math.pi * T / NF + .8 * n); lit_ = on & (s > 5) & (n2 * .55 + n * .5 + .62 * sheen > .50); deep = on & (n * .7 + n2 * .5 < -.80) & (s > 4) & ~lit_
    lay.alpha = al; lay.put(on, HOAR[1]); lay.put(deep, tuple(int(lerp(a, b, .45)) for a, b in zip(HOAR[1], HOAR[0]))); lay.put(lit_, HOAR[2]); lay.put(F & on & (s > 3), HOAR[2]); lay.put((F2 | (F & lit_)) & on & (s > 3), HOAR[3]); lay.put(rim, HOAR[0]); top = rim & np.roll(on, -1, 0) & ~np.roll(on, 1, 0); lay.put(np.roll(top, 1, 0) & on, HOAR[3]); lay.alpha = 1.0
    if phase == 'frost' or (phase == 'frost_end' and f < 4):
        for i, age, life, r in cyc(f, NF, 9, (4, 6), 23, None, 0 if phase == 'frost_end' else None):
            u = r.uniform(LAND[d.name] + 8, REACH - 12); v = r.uniform(-.75, .75) * float(half(u)); x, y = d.P(u, v)
            if 0 <= int(y) < H and on[int(y), int(x)]: glint(lay, x, y, 3.2 * math.sin(math.pi * age / life))
    return st


# ================================================================================================ THE ICE
#   dx, dy, length, half width, lean; (behind the one who is frozen), (low in front of his feet)
CL = ((((0, -5, 60, 10, .04), (-14, -3, 43, 8.5, -.20), (14, -3, 38, 8, .25), (-24, 0, 24, 6.5, -.52), (24, 0, 21, 6, .60)), ((-9, 5, 20, 5.5, -.30), (12, 5, 16, 5, .36), (2, 7, 13, 4.6, .05))),
      (((9, -5, 56, 9.5, .14), (-7, -4, 48, 9, -.10), (-20, -2, 30, 7, -.42), (23, -1, 28, 7, .50)), ((-13, 5, 17, 5, -.45), (1, 7, 19, 5.5, -.06), (14, 5, 14, 4.6, .42))),
      (((-5, -5, 64, 9.5, -.07), (11, -4, 40, 8.5, .22), (-18, -2, 34, 7.5, -.34), (21, -1, 22, 6, .66), (-27, 1, 16, 5, -.80)), ((8, 6, 21, 5.5, .22), (-8, 6, 15, 5, -.24), (19, 4, 12, 4.4, .6))))

SZ = (1.0, .80, 1.20)                                                # three sizes: medium, small, large
CL = tuple(tuple(tuple((dx * .76 * z, dy * .85 * z, L * .78 * z, w * .80 * z ** .8, le) for dx, dy, L, w, le in part) for part in c) for c, z in zip(CL, SZ))      # the medium one is about 58 px wide and 48 px high: one body fits in it, and four of them stand in the cone without growing together


def pop(t, over=1.12, dur=2.0):
    """growth of something that shoots out: 0 -> over -> 1"""
    if t <= 0: return 0
    u = t / dur; return over * eout(min(1, u), 2.2) if u <= 1 else max(1.0, over - (over - 1) * (u - 1) * 1.6)


@lru_cache(None)
def drift(i):
    """snow blown against the foot of the cluster: one lumpy bank. -> (field for the part behind, field for the part in front)"""
    B, F = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); r = np.random.default_rng(90 + i)
    for j in range(9): a = j / 9 * 6.283 + r.uniform(-.2, .2); x, y = FX + math.cos(a) * 19 * SZ[i], FY + math.sin(a) * 19 * SZ[i] * K * .66 + 2; q = np.exp(-(((_gx - x) / r.uniform(7, 11)) ** 2 + ((_gy - y) / r.uniform(3.2, 4.8)) ** 2) * 1.2); (B if math.sin(a) < 0 else F)[:] += q
    return B, F


def cluster(st, i, grow, e=lambda k: 0, v=0, f=0, bank=1.0):
    """cluster i. grow(number of the crystal) = how far it is out of the ground"""
    back, front = CL[i]; B, F = drift(i); g0 = min(1, grow(0))
    if g0 > .2: st.shade(FX, FY + 1, 26 * g0 * SZ[i], 9.5 * g0 * SZ[i])
    if bank > .25: cloud(st.back, B * bank, MIST, cut=.40, speck=20, soft=.8)
    for lay, Q, o in ((st.back, back, 0), (st.front, front, len(back))):
        for j, (dx, dy, L, w, le) in sorted(enumerate(Q), key=lambda q: q[1][1]): gem(lay, FX + dx, FY + dy, L, w, le, i * 20 + o + j, grow(o + j), e(o + j), v if L > 15 else 0, f, sides=6 if o + j == 0 else 5)
    if bank > .25: cloud(st.front, F * bank, MIST, cut=.40, speck=20, soft=.8)


def ice(i, f):
    """the target freezes: snow is whipped up round it, the crystals shoot out one after another, white-cold, then clear"""
    st = Stage(); st.mark('impact_center', FX, FY); t = lambda j: f - .2 - j * .42; cluster(st, i, lambda j: pop(t(j) + .35), lambda j: 4 if t(j) < 1 else 0, bank=clamp((f + 1) / 6)); st.pool(FX, FY, 38, BLUE, (.22, .40, .48, .42, .34, .28, .24, .20, .18)[f])
    if f < 6:
        for j in range(5): h = f * .95 + j * 1.2566; R = 16 + 3.0 * f + 3 * (j % 2); t_ = np.linspace(0, 1, 14); b = h - 1.25 * (1 - t_); y = FY - (3, 10, 18, 6, 14)[j] - 1.6 * f; ribbon(st.front if math.sin(h - .5) > 0 else st.back, np.stack([FX + np.cos(b) * R, y + np.sin(b) * R * .5], 1), (2.6, 3.2, 2.8, 2.2, 1.5, .9)[f])
    return st


def iceloop(i, f):
    """the frozen cluster: cold air creeps down its sides, light wanders over the facets"""
    st = Stage(); st.mark('impact_center', FX, FY); cluster(st, i, lambda j: 1.0); st.pool(FX, FY, 38, BLUE, .18)
    for j, age, life, r in cyc(f, NI, 5, (9, 12), 130 + i):              # wisps of cold that sink from the crystals and crawl away over the ground
        q = age / life; s = 1 if j % 2 else -1; x = FX + s * (r.uniform(9, 16) + 20 * q); y = FY + r.uniform(0, 7) + 2 * q; t = np.linspace(0, 1, 10); ribbon(st.front, np.stack([x + s * (t - 1) * 17, y - 2.2 * np.sin(t * 3 + 6.283 * q) - (1 - t) * 5 * (1 - q)], 1), 1.9 * math.sin(math.pi * q) ** .7)
    for j, age, life, r in cyc(f, NI, 4, (4, 5), 140 + i):
        dx, dy, L, w, le = CL[i][0][j % 4]; h = L * r.uniform(.45, .8); glint(st.front, FX + dx + math.sin(le) * h + r.uniform(-2, 2), FY + dy - h * .92, 3.6 * math.sin(math.pi * age / life))
    return st


# ================================================================================================ BEAT 2: THE BOLTS
TOP = 7                                                               # the bolts come in at the upper edge of the canvas, 255 px above the ground
BOLT = ((11, 9), (37, -12), (58, 5))                                    # seed, how far sideways it comes in
SLIM = lambda t: np.clip(t * 5 + .10, 0, 1) * (.80 + .20 * np.clip(t * 3 - 1.6, 0, 1))


def razor(i, f, stop=1.0):
    sd, ox = BOLT[i]; a, b = (FX + ox, TOP), (FX, FY - 25 * SZ[i]); b = (lerp(a[0], b[0], stop), lerp(a[1], b[1], stop)); return fork(sd, a, b, f, 7, .026, 4, .15, .5, .045, 0, 0)


@lru_cache(None)
def wreck(i):
    """the cluster flies to pieces: every crystal snaps into chunks that start exactly where it stood, the upper ones fly furthest; splinters between them"""
    S = Shards(300 + i); u = S.r.uniform; f = HIT + .55
    for j, (dx, dy, L, w, le) in enumerate(CL[i][0] + CL[i][1]):
        n = 2 if L > 27 else 1
        for q in range(n):
            c = (q + .5) / n; h = L * .92 * c; sd = 1 if dx + 14 * math.sin(le) + u(-5, 5) > 0 else -1; v = u(3.5, 8.0) * (.45 + .8 * c); S.piece(f, FX + dx + math.sin(le) * h, FY + dy, math.cos(le) * h, sd * v, u(-1.6, 2.4), u(3.5, 9.5) * (1.0 - .35 * c), L / n * u(.9, 1.15), w * u(.40, .62) * (1 - .15 * c), (0, j * .7 + q, le), (u(-.35, .35), u(-.3, .3), sd * u(.22, .60)), 3.5, u(1.2, 2.6), j * 10 + q + i * 100, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    S.add(f, 8, FX, FY, (8, 36), (4, 9), (3, 9), (7, 13), (0, 6.28), 3.5, 8, 1.2); return S


@lru_cache(None)
def powder(i):
    """the snow that the burst throws out low over the ground"""
    M = Fluid(150 + i, weight=.012, fade=.86, curl=.5, drag=.90, turb=.8); out = []
    for k in range(12):
        if k == 0: M.emit(blob(FX, FY - 3, 21, 8), smoke=1.25, mix=0, rough=.7); M.push(FX, FY - 1, 34, 15, K)
        if k == 1: M.emit(blob(FX, FY - 2, 25, 7), smoke=.8, mix=0, rough=.9)
        if k > 5: M.fade = .74
        M.step(); out.append(M.smoke.copy())
    return out


@lru_cache(None)
def veins(i): return Roots(250 + 9 * i, FX, FY, 48, 7, 1.8, r0=8, forks=2, jag=.15, low=.6)


def strike(i, f):
    """0-1 a hair-thin leader feels its way down and the ice begins to glow from inside, 2 the bolt, 3.. the ice is gone: shards, powder, arcs on the frost"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('bolt_top', FX + BOLT[i][1], TOP); g = f - HIT; lay = st.impact
    L = .20 + .12 * f if g < 0 else (.58, .50, .36, .25, .16, .10, .05, .02, 0, 0, 0)[g]; st.pool(FX, FY, 34 if g < 0 else 78, VIOLET, L); st.pool(FX, FY, 40, (190, 214, 255), L * .9 if g >= 0 else 0)
    if g < 1: cluster(st, i, lambda j: 1.0 if g < 0 else 1.04, lambda j: f + 1, (1, 2, 3)[f], f, bank=1 if g < 0 else .8)
    if g >= 1: cloud(st.residue, powder(i)[min(g - 1, 11)], MIST, cut=.26, speck=40); wreck(i).draw(st, f)
    if g >= 0: veins(i).crawl(st.ground, g, .46, hold=2, cols=LILAC)
    if f == 0: volt(lay, razor(i, 0, .52), 1.5, LILAC, hot=.5, halo=(.3, .9, 1.7), end=.3)
    if f == 1: volt(lay, razor(i, 1, 1), 1.7, LILAC, hot=1, halo=(.4, 1.0, 1.9), end=.6)
    if 0 <= g < 4: volt(lay, razor(i, f, 1), (4.8, 3.6, 2.0, 1.4)[g], RAZOR, cut=(0, 0, .34, .62)[g], hot=(1, 1, 1, .4)[g], halo=(.9, 1.9, 3.1) if g < 2 else (.5, 1.2, 2.1), prof=SLIM, end=1)
    if 0 <= g < 2:                                                      # where it bites: a jagged star, not a ball
        x, y = FX, FY - 25 * SZ[i]; A = np.linspace(0, 6.283, 15)[:-1] + .2 * g; q = np.where(np.arange(14) % 2, 1.0, .36) * np.random.default_rng(i * 5 + g).uniform(.75, 1.25, 14) * (18, 13)[g]
        for k, c in ((1.0, RAZOR[1]), (.78, RAZOR[2]), (.56, WHT)): lay.poly([(x + math.cos(a) * r_ * k, y + math.sin(a) * r_ * k * .9) for a, r_ in zip(A, q)], c)
    if 1 <= g < 5: volt(lay, forked(i * 7 + 3 + g // 2, FX, FY - 12, g, 34 + 4 * g, -2.8, 6, .62), (2.4, 2.0, 1.6, 1.2)[g - 1], LILAC, cut=(0, .10, .36, .60)[g - 1], hot=(1, 1, 1, .4)[g - 1], halo=(.4, 1.1, 1.9), end=.4)      # lilac arcs jump from piece to piece
    return st


def call(d, f):
    """her hand calls the bolts down: 1-3 sparks come to the raised hand, 4 = the arm comes down and the current races over the frost, under the ice"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); gather(lay, d, f, 8, 1.6)
    if f < 8: st.pool(*d.hand, (8, 12, 16, 20, 28, 26, 20, 14)[f], VIOLET, (.06, .14, .22, .30, .50, .42, .24, .12)[f], .9)
    if 4 <= f <= 6: palm(st, lay, d, f, f - 2)
    if f >= 4:
        i = f - 4; a, far = lands(d); u0, u1 = (far - 4, far - 4, far + 8, max(84, far + 20), 124)[i], (far + 34, 132, 150, 150, 150)[i]
        if i < 2: volt(lay, fork(64, d.hand, a, f, 4, .12, 2, .3, .7, .12, 0, 0), (3.4, 2.4)[i], LILAC, hot=1, end=1, halo=(.5, 1.2, 2.1))
        for p, R in runners():
            T = []
            for P, k in R:
                Q = [q for q in P if u0 <= q[0] <= u1]
                if len(Q) > 1: T.append((([a] if i < 2 and k == 0 else []) + [d.P(u, v * 1.1, 1) for u, v in Q], k))      # the branches grow out of the point that the bolt hits
            volt(st.ground, T, (2.0, 2.2, 2.0, 1.6, 1.2)[i] * p, LILAC, cut=(0, 0, .05, .25, .55)[i], hot=(1, 1, 1, 1, .4)[i], halo=(.4, 1.1, 1.9), end=.6)
    return st


# ================================================================================================ THE WHOLE SPELL
def forward(d, phase, f):
    if phase in ('start', 'blizzard', 'blizzard_end'): return blizzard(d, phase, f)
    if phase.startswith('frost'): return frost(d, phase, f)
    if phase == 'call': return call(d, f)
    i = {'_b': 1, '_c': 2}.get(phase[-2:], 0); return strike(i, f) if phase.startswith('strike') else iceloop(i, f) if phase.startswith('ice_loop') else ice(i, f)


def draw(anim, d, phase, f):
    if anim == 'area': return area_ill_draw(d, phase, f)
    return forward(d, phase, f)


SPOT = ((66, -12, '_b', 700), (92, 38, '_c', 820), (106, -38, '', 900), (140, 6, '', 1080))      # u, v, which cluster, when it freezes there (preview). Staggered and of three sizes, with room for a body in the middle; the first one keeps off her
NEAR = {'S': ((62, -38), (82, 48), (114, -54), (134, 34)), 'SE': ((68, -30), (94, 34), (112, -42), (142, 4)), 'SW': ((68, 30), (94, -34), (112, 42), (142, -4))}      # toward the viewer the bolts pass her left and right, never over her
BOOM = 2850                                                           # preview: the moment in which all bolts strike


def spots(d): return [(*(NEAR[d.name][i] if d.name in NEAR else (u, v)), c, t) for i, (u, v, c, t) in enumerate(SPOT)]


def timeline(anim, d):
    if anim == 'area': return area_ill_timeline(d)
    at = lambda u, v=0: tuple(round(a - b, 1) for a, b in zip(d.P(u, v), (FX, FY))); t0 = NS * 50; C = [{'part': 'start', 'at': 0}, {'part': 'frost_start', 'at': GO * 50 + 100}, {'part': 'frost', 'at': 900, 'until': 3330}, {'part': 'frost_end', 'at': 3330}, {'part': 'blizzard', 'at': t0, 'until': t0 + 1200}, {'part': 'blizzard_end', 'at': t0 + 1200}, {'part': 'call', 'at': BOOM - 222}]
    for u, v, s, t in spots(d): p = at(u, v); b = BOOM - HIT * 50; C += [{'part': 'ice' + s, 'at': t, 'pos': p}, {'part': 'ice_loop' + s, 'at': t + PH['ice'][0] * 50, 'until': b, 'pos': p}, {'part': 'strike' + s, 'at': b, 'pos': p}]
    return {'len': 4000, 'moments': [100, 250, 400, 700, 1200, 1700, 2800, 2850, 3000], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (2100, 'idle'), (BOOM - 222, 'cast_area'), (BOOM + 223, 'idle')], 'clips': C}


VIEW = {'forward': ((330, 330), lambda dn: (round(165 - DIRS[dn][0] * 88), 236 if DIRS[dn][1] < 0 else 184 if DIRS[dn][1] == 0 else 150))}


def meta(anim, d, phase):
    """what the metadata says beyond what the exporter measures itself"""
    if anim == 'area': return area_ill_meta(d, phase)
    oval = lambda x, y: {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': x, 'radius_y_px': y}; cone = {'shape': 'cone', 'origin': 'caster_feet', 'length_px': REACH, 'half_width_at_end_px': round(float(half(REACH * .94))), 'angle_degrees': round(2 * math.degrees(math.atan(.45)))}; base, v = (phase[:-2], phase[-2:]) if phase[-2:] in ('_b', '_c') else (phase, '')
    ev = {'start': [(GO, 'release'), (GO + 2, 'first_contact'), (NS - 1, 'full_reach')], 'blizzard': [(0, 'damage_pulse'), (4, 'damage_pulse'), (8, 'damage_pulse')], 'blizzard_end': [(0, 'emission_stops'), (NX - 1, 'air_clear')], 'frost_start': [(11, 'full_reach')], 'frost_end': [(9, 'ground_clear')], 'call': [(4, 'release')], 'ice': [(1, 'frozen')], 'strike': [(HIT, 'impact'), (HIT, 'first_contact'), (HIT, 'damage_pulse')]}.get(base, [])
    m = {'events': ev, 'next': {'start': 'blizzard', 'blizzard': 'blizzard_end', 'frost_start': 'frost', 'frost': 'frost_end', 'ice': 'ice_loop' + v, 'ice_loop': 'strike' + v}.get(base)}
    if base in ('ice', 'ice_loop', 'strike'): m.update(origin='impact_center', ground_footprint=oval(26, 10) if base != 'strike' else oval(48, 30), depth={k: 'y_sorted' for k in ('back', 'front', 'impact', 'debris')}, note='back goes behind the one who is frozen, front before him. All strikes of one cast start in the same moment')
    else: m['ground_footprint'] = cone if base != 'call' else None
    if base == 'strike': m['collision'] = dict(oval(28, 17), active_frames=[HIT, HIT + 1])
    if base == 'call': m.update(kiana_animation='cast_area', note='frame 4 = her arm comes down; the strikes hit on that frame: start them %d ms after this part' % (sum(THRUST) - HIT * 50))
    return m


# ================================================================================================ AREA (tier 3, 104 px round her). The game: four blows over the whole circle at 210 / 400 / 590 / 780 ms, chill on the first.
# Beat 1, the blizzard: snow and lilac sparks are drawn into her raised hand; she brings it down, a gust leaves her palm, slams into the ground at her side and bursts out into a cyclone
# of snow ribbons that races round her from there and widens to the rim; the ground freezes behind it, and six clusters of ice shoot up on the ring (400 ms).
# Beat 2, the bolts: the wind dies, a breath of silence, thin lilac leaders feel their way down, and at 780 ms all six bolts fall in the same instant. The ice bursts into shards
# that fly outward and on round the circle, lilac arcs jump from cluster to cluster. The big pieces lie on the frost, then all of it melts.
from III import (AREA_HOLD, AREA_HIT, AREA_RIN, AREA_HERO, area_hand, area_pt, area_hit, area_zone, area_clear, area_start_ms, area_ground, area_cracks, area_comein, area_motes)
from III import puffs as area_ill_puffs

AREA_ILL_R = 104
AREA_ILL_NS, AREA_ILL_NB, AREA_ILL_NE = 12, 14, 16
AREA_ILL_PH = {'start': (AREA_ILL_NS, AREA_HOLD + [50] * (AREA_ILL_NS - 4), False), 'burst': (AREA_ILL_NB, 50, False, 'any'), 'end': (AREA_ILL_NE, 60, False, 'any')}
AREA_ILL_BOLT = 3                                                         # frame of `burst` in which all bolts fall (772 ms, the game's last blow at 780)
AREA_ILL_SPOT = ((-150, 88, 2, 10), (-28, 90, 0, -12), (16, 92, 1, 8), (64, 84, 0, -10), (118, 86, 1, 12), (166, 90, 2, -8))      # the clusters: angle (0 east, + toward the viewer), px out, which cluster, how far sideways its bolt comes in
AREA_ILL_SC = .88
AREA_ILL_TOP = 30                                                         # the bolts come in above the picture


def area_ill_ms(g): return area_start_ms(g) if g < AREA_ILL_NS else area_start_ms(AREA_ILL_NS) + 50 * (g - AREA_ILL_NS)


def area_ill_turn(ms): return .0024 * ms + .0036 * max(0, ms - 222)      # how far the wind has turned (rad): slowly round her before the arm comes down, fast after


def area_ill_rc(ms): return 46 + 56 * eout(clamp((ms - 222) / 300), 1.6)      # radius of the cyclone: it starts where her hand struck the ground


def area_ill_born(a, d): return 4 + 2.4 * abs((a - AREA_HIT[d.name][0] + math.pi) % 6.28319 - math.pi) / math.pi      # start: the frame in which the storm reaches angle a (from where her hand struck)


def area_ill_spot(j): a, q, i, ox = AREA_ILL_SPOT[j]; return area_pt(math.radians(a), q)


@lru_cache(None)
def area_ill_whirl():
    """the ribbons of the cyclone: (angle, share of the radius, height, width, length in rad, own speed, wobble)"""
    r = np.random.default_rng(21); out = []
    for i in range(24): out.append(((i * 2.4) % 6.283, (.62, .80, .95, 1.06, .70, .88, 1.0, .76, .92, 1.10)[i % 10], (3, 16, 8, 28, 4, 36, 20, 12, 32, 6, 24)[i % 11], (5.0, 3.4, 6.0, 3.8, 4.6, 3.0, 4.2, 5.4)[i % 8] * .8, r.uniform(1.0, 1.8), r.uniform(.9, 1.12), r.uniform(0, 6.28)))
    return out


def area_ill_rib(items, st, h, l, R, z, w, ph):
    """one ribbon of the cyclone, head at angle h: the part behind her into the back layer, the rest in front, each sorted by where it is on the ground"""
    if w < .8 or l < .1: return
    t = np.linspace(0, 1, 26); a = h - l * (1 - t); r = R * (1 + .05 * np.sin(3 * a + ph)); zz = z * (.6 + .4 * t) + 2.5 * np.sin(2 * a + ph) + 2
    gy = FY + np.sin(a) * r * K; P = np.stack([FX + np.cos(a) * r, gy - zz], 1); T = Lay(); ribbon(T, P, w); on = T.on()
    if not on.any(): return
    bk = np.sin(a) < 0; col = T.a[..., :3]
    mb = on if bk.all() else (line_mask(P[bk], 2 * w + 8) & on) if bk.sum() > 1 else np.zeros_like(on); mf = on & ~mb
    if mb.any(): items.append((float(gy[bk].mean()), lambda m=mb: st.back.put(m, col[m])))
    if mf.any(): items.append((float(gy[~bk].mean()), lambda m=mf: st.front.put(m, col[m])))


def area_ill_cyclone(st, items, g, d=None, k=1.0, fling=0.0):
    ms = area_ill_ms(g); H_ = area_ill_turn(ms); Rc = area_ill_rc(ms) * (1 + fling)
    for i, (a0, q, z, w, l, sp, ph) in enumerate(area_ill_whirl()):
        h = a0 + H_ * sp
        if ms < 222: return                                             # nothing round her before the arm comes down
        c = clamp((g + 1 - area_ill_born(h, d)) / 2) if d is not None else 1.0
        if c > 0: area_ill_rib(items, st, h, l * (.5 + .5 * c), max(34, Rc * q), z * (.4 + .6 * c), w * c * k, ph)


def area_ill_flakes(st, g, d=None, k=1.0, fling=0.0):
    """driven snow: short streaks along the wind"""
    ms = area_ill_ms(g)
    if ms < 222: return
    H_ = area_ill_turn(ms); Rc = area_ill_rc(ms) * (1 + fling); r = np.random.default_rng(77)
    for i in range(64):
        a0, q, z, sp, keep = r.uniform(0, 6.283), r.uniform(.45, 1.2), r.uniform(0, 46), r.uniform(1.05, 1.5), r.uniform(0, 1)
        h = a0 + H_ * sp
        if keep > k or (d is not None and g + .5 < area_ill_born(h, d)): continue
        R = q * Rc; x1, y1 = FX + math.cos(h) * R, FY + math.sin(h) * R * K - z; e = h - .10 * sp; x0, y0 = FX + math.cos(e) * R, FY + math.sin(e) * R * K - z
        (st.back if math.sin(h) < 0 else st.front).line([(x0, y0), (x1, y1)], WHT if i % 3 else GUST[2], 1)


def area_ill_mist(st, g, d=None, k=1.0, fling=0.0):
    """snow rolling low along the rim of the storm"""
    ms = area_ill_ms(g)
    if ms < 222 or k <= .05: return
    H_ = area_ill_turn(ms); Rc = area_ill_rc(ms) * (1 + fling); P = ([], [])
    for i in range(18):
        e = i / 18 * 6.283 + H_ * .45; c = clamp((g + 1 - area_ill_born(e, d)) / 2) if d is not None else 1.0
        if c <= 0: continue
        x, y = area_pt(e, Rc * (.97 + .07 * math.sin(i * 2.1))); P[y >= FY].append((x, y - 1, (4.6 + 1.8 * math.sin(i * 1.7)) * c * k * (.6 + .4 * Rc / 102), 1.0))
    for L_, p in zip((st.back, st.front), P): p and area_ill_puffs(L_, p, cols=MIST, w=g / 16, seed=61)


@lru_cache(None)
def area_ill_bank(j):
    """snow blown against the foot of cluster j -> (field behind it, field in front of it)"""
    i = AREA_ILL_SPOT[j][2]; x0, y0 = area_ill_spot(j); s = SZ[i] * AREA_ILL_SC; B, F = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); r = np.random.default_rng(90 + j)
    for k in range(9):
        e = k / 9 * 6.283 + r.uniform(-.2, .2); x, y = x0 + math.cos(e) * 19 * s, y0 + math.sin(e) * 19 * s * K * .66 + 2; q = np.exp(-(((_gx - x) / r.uniform(7, 11)) ** 2 + ((_gy - y) / r.uniform(3.2, 4.8)) ** 2) * 1.2); (B if math.sin(e) < 0 else F)[:] += q
    return B, F


def area_ill_cluster(st, items, j, grow, e=lambda k: 0, v=0, f=0, bank=1.0):
    """cluster j on the ring (the clusters of the forward cast). grow(number of the crystal) = how far it is out of the ground"""
    i = AREA_ILL_SPOT[j][2]; x0, y0 = area_ill_spot(j); s = AREA_ILL_SC; back, front = CL[i]; lay = st.at(y0)
    def one():
        g0 = min(1, grow(0)); B, F = area_ill_bank(j)
        if g0 > .2: st.shade(x0, y0 + 1, 26 * g0 * SZ[i] * s, 9.5 * g0 * SZ[i] * s)
        if bank > .25: cloud(lay, B * bank, MIST, cut=.40, speck=20, soft=.8)
        for Q, o in ((back, 0), (front, len(back))):
            for k, (dx, dy, L, w, le) in sorted(enumerate(Q), key=lambda q: q[1][1]): gem(lay, x0 + dx * s, y0 + dy * s, L * s, w * s, le, j * 20 + o + k, grow(o + k), e(o + k), v if L * s > 15 else 0, f, sides=6 if o + k == 0 else 5)
        if bank > .25: cloud(lay, F * bank, MIST, cut=.40, speck=20, soft=.8)
    items.append((y0, one))


def area_ill_rise(d, j): a = math.radians(AREA_ILL_SPOT[j][0]); return 7 + 1.4 * abs((a - AREA_HIT[d.name][0] + math.pi) % 6.28319 - math.pi) / math.pi      # start: the frame in which cluster j shoots up


def area_ill_razor(j, f, stop=1.0):
    x0, y0 = area_ill_spot(j); i, ox = AREA_ILL_SPOT[j][2:]; a, b = (x0 + ox, AREA_ILL_TOP), (x0, y0 - 25 * SZ[i] * AREA_ILL_SC); b = (lerp(a[0], b[0], stop), lerp(a[1], b[1], stop)); return fork(13 + 17 * j, a, b, f, 7, .026, 4, .15, .5, .045, 0, 0)


@lru_cache(None)
def area_ill_wreck():
    """every cluster flies to pieces where it stood: outward and on round the circle with the wind; the tips are big and stay lying"""
    S = Shards(377); u = S.r.uniform; f0 = AREA_ILL_BOLT + .55; s = AREA_ILL_SC
    for jj in range(6):
        a, q, i, ox = AREA_ILL_SPOT[jj]; x0, y0 = area_ill_spot(jj); A = math.radians(a); ca, sa = math.cos(A), math.sin(A)
        for j, (dx, dy, L, w, le) in enumerate(CL[i][0] + CL[i][1]):
            dx, dy, L, w = dx * s, dy * s, L * s, w * s; n = 2 if L > 27 else 1
            for qq in range(n):
                c = (qq + .5) / n; h = L * .92 * c; v = u(2.2, 6.0) * (.45 + .8 * c); tg = u(.4, 2.6); big = qq == n - 1 and L > 22
                S.piece(f0, x0 + dx + math.sin(le) * h, y0 + dy, math.cos(le) * h, ca * v - sa * tg + u(-.8, .8), (sa * v + ca * tg) * K + u(-.8, .8), u(3.5, 9.5) * (1.0 - .35 * c), L / n * u(.9, 1.15), w * u(.40, .62) * (1 - .15 * c),
                        (0, j * .7 + qq, le), (u(-.35, .35), u(-.3, .3), u(.22, .60) * (1 if u(0, 1) > .5 else -1)), 3.5, 99.0 if big else u(1.2, 2.6), jj * 100 + j * 10 + qq, (.12, .6) if qq == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + qq) % 3])
        S.add(f0, 6, x0, y0, (8, 30), (3, 7), (3, 8), (5, 10), (0, 6.28), 3.5, 6, 1.2)
    return S


def area_ill_shards(st, f, stay=1.0):
    """the pieces (as Shards.draw of the forward cast, but the big ones stay lying until `stay` lets them melt)"""
    out = []
    for f0, x, y, z, vx, vy, vz, L, w, a, sp, g, melt, sd, ends in area_ill_wreck().A:
        k = f - f0
        if k < 0: continue
        T = (vz + math.sqrt(vz * vz + 2 * g * z)) / g; vb = min(4.5, (g * T - vz) * .28); T2 = 2 * vb / g; t = min(k, T); h = z + vz * t - .5 * g * t * t; go = t
        if k > T: t2 = min(k - T, T2); h = vb * t2 - .5 * g * t2 * t2; go = T + t2 * .45
        q = min(1 - clamp((k - T - T2) / melt), stay)
        if q < .34: continue
        X, Y = x + vx * go, y + vy * go; h = max(0, h); A = a + sp * t; l = L * (.45 + .55 * q); w_ = w * (.4 + .6 * q)
        if k > T: fl = np.array([round(A[0] / math.pi) * math.pi, A[1], (math.floor(A[2] / math.pi) + .5) * math.pi + .35 * math.sin(sd)]); A = A + (fl - A) * clamp((k - T) / max(1.6, T2))
        out.append((Y, X, h, l, w_, rotm(*A), sd, ends, 3 if k < 1 else 2 if k < 2 else 1 if k < 3.5 else 0))
    for Y, X, h, l, w_, R, sd, ends, e in sorted(out, key=lambda q: q[0]): near = clamp(1 - h / 40); st.shade(X, Y + 1, l * (.28 + .2 * near), max(1.6, l * .13)); dart(st.debris, X, Y - h - w_ * .6, l, w_, R, sd, e, *ends, 5 if w_ > 4.5 else 4)


@lru_cache(None)
def area_ill_veins(j): x0, y0 = area_ill_spot(j); return Roots(250 + 9 * j, x0, y0, 44, 7, 1.8, r0=8, forks=2, jag=.15, low=.6)


def area_ill_gust(st, d, f):
    """frame 4 - 6 of start: the wind leaves her palm, slams into the ground at her side and runs on round her"""
    hx_, hy_ = d.hand; a0, r0 = AREA_HIT[d.name]; tx, ty = area_hit(d); lay = st.cast_back if d.away else st.cast; i = f - 4
    for n, (o, w) in enumerate(((0, 4.6), (.22, 3.0), (-.18, 2.4))):
        t = np.linspace(0, 1, 12); mx, my = lerp(hx_, tx, .5) + 6 * math.cos(a0 + 1.2), lerp(hy_, ty, .5) - 4
        P = [((1 - u) ** 2 * hx_ + 2 * (1 - u) * u * mx + u * u * tx, (1 - u) ** 2 * hy_ + 2 * (1 - u) * u * my + u * u * ty - 3) for u in t]
        P += [(FX + math.cos(a0 + e) * r0 * (1 + .9 * e), FY + math.sin(a0 + e) * r0 * (1 + .9 * e) * K - 3 - 4 * e) for e in np.linspace(.08, .9 + .5 * i, 10)]
        P = np.array(P)[[0, 4, 8, 12, 18, 21][i]:] if i else np.array(P); P[:, 1] += o * 10
        ribbon(lay if i == 0 else st.at(ty), P, w * (1.0, .8, .55)[i])
    st.pool(tx, ty, 30 + 6 * i, (190, 214, 255), (.36, .24, .12)[i])


def area_ill_start(st, d, f):
    hx_, hy_ = area_hand(d, f); st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; ms = area_start_ms(f); items = []
    if f < 4: area_motes(lay, hx_, hy_, f, 5 + len(d.name), 14, (GUST[2], LILAC[2], WHT)); st.pool(hx_, hy_, 10 + 4 * f, BLUE, .10 + .06 * f, .9)
    if 4 <= f <= 6: area_ill_gust(st, d, f)
    if f >= 4:
        R = min(AREA_ILL_R + 6, area_ill_rc(ms) + 10); c = area_comein(d, f, (.3, .7, 1.1, 1.5, 2, 2, 2, 2)[f - 4]); on = area_ground(st, R, c); area_cracks(st, R, c & on, glow=.7 - .05 * (f - 4))
    area_ill_cyclone(st, items, f, d)
    for j in range(6):
        t = f - area_ill_rise(d, j)
        if t < -.2: continue
        tj = lambda k, t=t: t - .2 - k * .3; area_ill_cluster(st, items, j, lambda k, tj=tj: pop(tj(k) + .35), lambda k, tj=tj: 4 if tj(k) < 1 else 0, bank=clamp((t + 1) / 4))
        if t < 3: x0, y0 = area_ill_spot(j); st.pool(x0, y0, 40, (190, 214, 255), (.40, .30, .18)[int(max(0, t))])
    depth(items); area_ill_flakes(st, f, d); area_ill_mist(st, f, d)
    st.mark('release_point', *area_hit(d)); return area_clear(st, d, ms, area_start_ms(f + 1), hand=(hx_, hy_) if f < 7 else None)


def area_ill_bolts(st, f):
    """the strike, f = frame of `burst`"""
    s = f - AREA_ILL_BOLT; lay = st.impact
    for j in range(6):
        x0, y0 = area_ill_spot(j); i = AREA_ILL_SPOT[j][2]; L = .16 + .10 * (f - 1) if s < 0 else (.58, .50, .36, .25, .16, .10, .05, .02, 0, 0, 0, 0)[s]
        if L > 0: st.pool(x0, y0, 34 if s < 0 else 78, VIOLET, L); st.pool(x0, y0, 40, (190, 214, 255), L * .9 if s >= 0 else 0)
        if f == 1: volt(lay, area_ill_razor(j, 0, .52), 1.5, LILAC, hot=.5, halo=(.3, .9, 1.7), end=.3)
        if f == 2: volt(lay, area_ill_razor(j, 1, 1), 1.7, LILAC, hot=1, halo=(.4, 1.0, 1.9), end=.6)
        if 0 <= s < 4: volt(lay, area_ill_razor(j, f, 1), (4.8, 3.6, 2.0, 1.4)[s], RAZOR, cut=(0, 0, .34, .62)[s], hot=(1, 1, 1, .4)[s], halo=(.9, 1.9, 3.1) if s < 2 else (.5, 1.2, 2.1), prof=SLIM, end=1)
        if 0 <= s < 2:                                                  # where it bites: a jagged star
            x, y = x0, y0 - 25 * SZ[i] * AREA_ILL_SC; A = np.linspace(0, 6.283, 15)[:-1] + .2 * s; q = np.where(np.arange(14) % 2, 1.0, .36) * np.random.default_rng(j * 5 + s).uniform(.75, 1.25, 14) * (16, 12)[s]
            for k, c in ((1.0, RAZOR[1]), (.78, RAZOR[2]), (.56, WHT)): lay.poly([(x + math.cos(a) * r_ * k, y + math.sin(a) * r_ * k * .9) for a, r_ in zip(A, q)], c)
        if s >= 0: area_ill_veins(j).crawl(st.ground, s, .46, hold=2, cols=LILAC)
        if 1 <= s < 5: volt(st.at(y0), forked(j * 7 + 3 + s // 2, x0, y0 - 10, s, 30 + 4 * s, -2.8, 5, .62), (2.2, 1.8, 1.4, 1.0)[s - 1], LILAC, cut=(0, .10, .36, .60)[s - 1], hot=(1, 1, 1, .4)[s - 1], halo=(.4, 1.1, 1.9), end=.4)
    for j in range(6):                                                  # lilac arcs jump on round the circle from cluster to cluster (not across behind her)
        t0 = AREA_ILL_BOLT + 1 + (j * 2) % 3; e = f - t0
        if j == 0 or not 0 <= e < 3: continue
        (ax, ay), (bx, by) = area_ill_spot(j - 1), area_ill_spot(j % 6); m = (ay + by) / 2
        volt(st.at(m), fork(j * 11 + 3, (ax, ay - 26), (bx, by - 26), f, 4, .12, 2, .3, .7, .12, 0, 0), (3.0, 2.2, 1.4)[e], LILAC, cut=(0, .3, .6)[e], hot=(1, 1, .4)[e], halo=(.4, 1.1, 1.9), end=.6)
    if 0 <= s < 2:                                                      # one flash over the whole circle, never to the edge of the canvas
        E = ((_gx - FX) / 140) ** 2 + ((_gy - FY) / (140 * K)) ** 2; st.flash.put(E < 1, (228, 214, 255)); st.flash.a[..., 3] = np.select([E < .41, E < .70, E < 1], [(54, 24)[s], (40, 18)[s], (26, 10)[s]], 0)


def area_ill_burst(st, f):
    g = AREA_ILL_NS + f; ms = area_ill_ms(g); st.mark('impact_center', FX, FY); on = area_ground(st, AREA_ILL_R + 6); area_cracks(st, AREA_ILL_R + 6, on, glow=.4 if f < AREA_ILL_BOLT else clamp(1.2 - .15 * (f - AREA_ILL_BOLT)))
    items = []; k = clamp(1 - f / 3); fl = .05 * f
    if k > 0: area_ill_cyclone(st, items, g, None, k, fl)
    s = f - AREA_ILL_BOLT
    for j in range(6):
        if s < 1: area_ill_cluster(st, items, j, lambda q: 1.0 if s < 0 else 1.04, lambda q: (0, 1, 2, 3)[f], (0, 1, 2, 3)[f], f, bank=1.0 if s < 0 else .8)
    depth(items); area_ill_flakes(st, g, None, k, fl); area_ill_mist(st, g, None, clamp(1 - f / 5), fl)
    area_ill_bolts(st, f)
    if s >= 1:
        area_ill_shards(st, f)
        for j in range(6):                                              # the powder the burst throws out low over the ground
            x0, y0 = area_ill_spot(j); e = s - 1; P = [(x0 + math.cos(a) * (6 + 5 * e), y0 + math.sin(a) * (6 + 5 * e) * K - 2, (8.5 - .9 * e) * (1, .8, .9)[n % 3], 1.0) for n, a in enumerate(np.linspace(0, 6.283, 8)[:-1] + .4 * j)]
            if e < 7: area_ill_puffs(st.residue, P, cols=MIST, w=f / 14, seed=70 + j)
    return area_clear(st, None, ms, ms + 50)


def area_ill_end(st, f):
    """the big pieces lie on the frost, then all of it melts: the shards first, the ground breaks into islands and is gone with the last frame"""
    st.mark('impact_center', FX, FY); gone = clamp((f - 2) / 12.5) ** 1.1; on = area_ground(st, AREA_ILL_R + 6, gone=gone); area_cracks(st, AREA_ILL_R + 6, on, glow=0, gone=gone)
    area_ill_shards(st, AREA_ILL_NB + 1.2 * f, stay=1 - clamp((f - 3) / 9))
    for i, age, life, r in cyc(f, AREA_ILL_NE, 7, (4, 5), 23, None, 0):
        e, q = r.uniform(0, 6.283), r.uniform(AREA_RIN + 10, AREA_ILL_R - 4); x, y = area_pt(e, q)
        if 0 <= int(y) < H and on[int(y), int(x)] and f < 11: glint(st.ground, x, y, 3.0 * math.sin(math.pi * age / life))
    return area_clear(st, None)


def area_ill_draw(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AREA_ILL_R, FY)
    if phase == 'start': return area_ill_start(st, d, f)
    if phase == 'burst': return area_ill_burst(st, f)
    return area_ill_end(st, f)


def area_ill_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AREA_ILL_R, 'radius_y_px': round(AREA_ILL_R * K)}
    blow = lambda n: {'blow': n, 'radius_px': AREA_ILL_R}
    ev = {'start': [(0, 'anticipation'), (4, 'release'), (4, 'first_contact'), (4, 'damage_pulse', blow(1)), (7, 'damage_pulse', blow(2)), (7, 'ice_up'), (11, 'damage_pulse', blow(3))],
          'burst': [(1, 'leaders'), (AREA_ILL_BOLT, 'impact'), (AREA_ILL_BOLT, 'damage_pulse', blow(4)), (AREA_ILL_BOLT, 'flash'), (AREA_ILL_BOLT + 1, 'ice_bursts')], 'end': [(AREA_ILL_NE - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AREA_RIN}
    if phase == 'start': m.update(kiana_animation='cast_area', release_point_offset=[round(a - b) for a, b in zip(area_hit(d), (FX, FY))], note='the game strikes the whole circle four times (210 / 400 / 590 / 780 ms) and chills on the first: frame 4 (222 ms) her arm comes down and the storm leaves her hand, frame 7 the ice shoots up, frame 11 the third blow')
    else: m.update(bolts=[[round(a - b) for a, b in zip(area_ill_spot(j), (FX, FY))] for j in range(6)], note='frame %d of burst (772 ms) = the game\'s last blow (780 ms): all six bolts fall in the same instant. The same from every side' % AREA_ILL_BOLT)
    return m


def area_ill_timeline(d):
    t0 = area_start_ms(AREA_ILL_NS); t1 = t0 + AREA_ILL_NB * 50; t2 = t1 + AREA_ILL_NE * 60
    return {'len': t2 + 250, 'moments': [100, 222, 322, 422, 572, t0 + 50, t0 + 100, t0 + 150, t0 + 250, t0 + 500, t1 + 300, t1 + 700], 'hero': AREA_HERO,
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'end', 'at': t1}]}


ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_ILL_PH, 'kind': 'ground_ring_storm', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))
