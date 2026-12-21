"""LLL - Storm. Tier 3: a thunderhead rolls in over the target and pillars of lightning hammer down out of it, one after another, each further away from her, the last one a giant. Roots of current run over the ground and crack it, stones fly.
From the original: the billowing indigo cloud that is lit from inside, the thick white pillars with their violet rims and magenta side arcs, the crown of forks at the foot, the burnt roots.
Everything that comes out of the sky stands upright and is the same in all eight directions; the cast and the chain arcs lie on the ground and are drawn eight times.
The lightning kit in here (volt, fork, Roots, Wisps, thunder ...) is also used by ILL."""
from dirs import *
from sim import Fluid, stone, rotm, SANDROCK, noise as lumpy

ID, NAME, TIER = 'LLL', 'Storm', 3
ZC = 140                                                              # height of the cloud's middle above its ground point
NC, NK, NR = 20, 16, 24                                               # frames in the loops: cloud, cracks, ring of the area version
STRIKES = ('strike_1', 'strike_2', 'strike_3', 'strike_final')
CRACKS = {'cracks': 0, 'cracks_2': 1, 'cracks_3': 2, 'cracks_final': 3}
PH = {'cast': (8, 50, False), 'cloud': (12, 50, False, 'any'), 'cloud_loop': (NC, 60, True, 'any'), 'cloud_end': (13, 50, False, 'any')}
PH.update({s: (n, 50, False, 'any') for s, n in zip(STRIKES, (9, 9, 9, 12))}); PH['arc'] = (5, 50, False)
for _c in CRACKS: PH[_c] = (NK, 60, True, 'any'); PH[_c + '_end'] = (10, 60, False, 'any')
THRUST = [50, 50, 50, 72]                                              # her arm comes down on frame 4 of cast_area, 222 ms after it began (18 pictures per second)
AP = {'cast': (9, THRUST + [50] * 5, False), 'start': (14, THRUST + [50] * 10, False), 'loop': (NR, 50, True, 'any'), 'strikes': (56, 50, False, 'any'), 'burst': (14, THRUST + [50] * 10, False, 'any'), 'end': (15, 50, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'sky_strike', 'body': 'cast_hold'}, 'area': {'dirs': tuple(DIRS), 'phases': AP, 'kind': 'sky_strike_ring', 'body': 'cast_hold'}}

P_ = lambda *c: [hx(x) for x in c]
VOLT = P_('#4a1fb4', '#8b3df2', '#d58cff', '#ffffff')                 # ultraviolet edge, electric violet, pink-lilac, blinding core
MAGV = P_('#6a1a9e', '#c03cf0', '#ff9df6', '#ffffff')                 # the magenta side arcs
HAZE = P_('#41189c', '#6a2cd8', '#9a50f6', '#cb8cff', '#f0ccff', '#ffffff')
STORM = P_('#0e0a22', '#1b1438', '#2b2058', '#3f3080', '#5f45b4', '#8f62ec', '#c08cff', '#e8ccff', '#ffffff')      # cloud: shadow, body, moonlit crown, then lit from inside
FADE = ((VOLT[1], VOLT[2], HAZE[4]), (VOLT[1], VOLT[2], HAZE[4]), (VOLT[1], VOLT[2]), (VOLT[0], HAZE[3]), (VOLT[0], HAZE[2]), (VOLT[0], VOLT[1]), (VOLT[0], VOLT[1]))
WHT = (255, 255, 255)
closed = lambda m: cv2.morphologyEx(np.asarray(m).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)


# ================================================================================================ THE LIGHTNING KIT
class Zap:
    """one body of plasma: every stroke put in it melts into the same silhouette"""
    def __init__(s): s.im = Image.new('1', (W, H), 0); s.d = ImageDraw.Draw(s.im)

    def rib(s, pts, ws):
        """ribbon with sharp mitred corners and its own width at every point"""
        P = [np.array(p, float) for p in pts]; n = len(P)
        if n < 2: return s
        D = []
        for a, b in zip(P, P[1:]): v = b - a; D.append(v / (np.hypot(*v) + 1e-6))
        A, B = [], []
        for i in range(n):
            d0, d1 = D[max(0, i - 1)], D[min(n - 2, i)]; n0, n1 = np.array([-d0[1], d0[0]]), np.array([-d1[1], d1[0]]); m = n0 + n1; l = np.hypot(*m); m = n0 if l < .2 else m / l; k = max(0, ws[i]) / 2 / max(.42, abs(float(m @ n0))); A.append(P[i] + m * k); B.append(P[i] - m * k)
        R = lambda v: (int(round(v[0])), int(round(v[1])))
        for i in range(n - 1): s.d.polygon([R(A[i]), R(A[i + 1]), R(B[i + 1]), R(B[i])], fill=1, outline=1); s.d.line([R(P[i]), R(P[i + 1])], fill=1)
        return s

    def blob(s, pts): s.d.polygon([(int(round(a)), int(round(b))) for a, b in pts], fill=1, outline=1); return s
    def mask(s): return np.array(s.im)


def volt(lay, T, w=3.0, cols=VOLT, cut=0.0, hot=1.0, halo=(.6, 1.5, 2.4), end=.75, clip=None, seed=0, prof=None, side=None, rough=1.0):
    """a living bolt. T = [(points, rank)] from fork(). w = width of the white core at the root of the main stroke, thick and thin like a brush, branches run out to needles. side = other colours for the branches.
    prof(t) = own thickness along the main stroke. cut 0..1 = it breaks up, always at the same places, every piece tapers. hot < 1 = the core cools from white to violet. end = how fat the main stroke still is where it lands"""
    if w <= 0 or cut >= 1: return
    L = []
    for j, (P, k) in enumerate(T):
        n = len(P)
        if n < 2: continue
        r = np.random.default_rng(n * 131 + j * 17 + seed); b = w * (1, .46, .26, .2)[min(k, 3)]; t = np.linspace(0, 1, n); v = b * (prof(t) if prof and k == 0 else 1 - (1 - end) * t if k == 0 else (1 - t) ** .7) * (1 + (r.uniform(.66, 1.3, n) - 1) * (rough if k == 0 else 1))
        h = r.random(n); h = (h + np.roll(h, 1) + np.roll(h, -1)) / 3; h = (h - h.min()) / (np.ptp(h) + 1e-6); h = h * (1, .50, .30, .25)[min(k, 3)]; v = v * np.clip((h - cut * 1.15 + .22) / .22, 0, 1) if cut > 0 else v; L.append((P, k, v))
    def band(g, kmax=9, wmin=0.0, sc=1.0):
        Z = Zap()
        for P, k, v in L:
            if k > kmax: continue
            a = 0
            while a < len(P) - 1:                                      # runs of living pieces
                if v[a] <= 0 and v[a + 1] <= 0: a += 1; continue
                e = a + 1
                while e < len(P) - 1 and v[e] > 0: e += 1
                u = v[a:e + 1] * sc
                if u.max() >= wmin: Z.rib(P[a:e + 1], [0 if x <= 0 else max(0, x + g * 2 * (1 if k == 0 else .62 if k == 1 else .4)) for x in u])
                a = e
        return closed(Z.mask())
    k_ = True if clip is None else clip; h = [x * min(1, .4 + .6 * w / 3) for x in halo]
    def paint(cols):
        lay.put(band(h[2]) & k_, cols[0]); lay.put(band(h[1], 2) & k_, cols[1])
        if hot > .25: lay.put(band(h[0], 2 if hot >= 1 else 1) & k_, cols[2])
        if hot > .5: lay.put(band(0, 1 if hot >= 1 else 0, .8, min(1, hot)) & k_, cols[-1])
    if side is not None: main = [x for x in L if x[1] == 0]; L = [x for x in L if x[1] > 0]; paint(side); L = main
    paint(cols)


def fork(seed, a, b, f=0, kinks=None, amp=.15, forks=3, reach=.34, wob=.8, fine=.13, rank=0, deep=1, spread=.35):
    """the path of a real bolt -> [(points, rank)]: hard zig-zag strokes of uneven length with fine crackle in them; side branches leave at the kinks and carry on where the main stroke turned away. Same seed = same bolt, f only makes it shiver"""
    r = np.random.default_rng(seed); q = np.random.default_rng(seed * 101 + f * 7 + rank); a, b = np.array(a, float), np.array(b, float); d = b - a; L = math.hypot(*d) + 1e-6; u = d / L; m = np.array([-u[1], u[0]]); n = kinks or max(2, int(round(L / 24))); s = r.choice([-1, 1]); V = [a]
    for i in range(1, n + 1): t = (i + r.uniform(-.34, .34)) / (n + 1); V.append(a + d * t + m * s * (-1) ** i * min(amp * L, 26) * r.uniform(.35, 1.2) + q.normal(0, wob, 2))
    V.append(b); P = [V[0]]
    for p, c in zip(V, V[1:]):
        e = c - p; l = math.hypot(*e); o = np.array([-e[1], e[0]]); k = 3 if l > 26 else 2 if l > 9 else 1
        for j in range(1, k + 1): z = 0 if j == k else r.uniform(.4, 1) * r.choice([-1, 1]) * fine; P.append(p + e * (j / k + (0 if j == k else r.uniform(-.1, .1))) + o * z + (q.normal(0, wob * .5, 2) if j < k else 0))
    out = [([tuple(p) for p in P], rank)]
    if rank < 1 + deep and forks > 0:
        for i in list(r.permutation(np.arange(1, len(V) - 1)))[:forks]:
            e = V[i] - V[i - 1]; g = V[i + 1] - V[i]; an = math.atan2(e[1], e[0]); tn = math.atan2(g[1], g[0]); dv = (an - tn + math.pi) % (2 * math.pi) - math.pi; an += math.copysign(r.uniform(.0, spread), dv); l = L * reach * r.uniform(.45, 1.05); p = V[i]
            out += fork(int(r.integers(1 << 30)), p, p + l * np.array([math.cos(an), math.sin(an)]), f, max(1, int(l / 15)), amp * .9, 1 if rank == 0 and l > 24 else 0, .5, wob, fine, rank + 1, deep, spread)
    return out


def pathmask(T, w):
    """soft mask along a bolt, for feeding gas"""
    m = np.zeros((H, W), np.uint8)
    for P, k in T:
        if k < 3: cv2.polylines(m, [np.int32(np.round(np.array(P)))], False, 255, max(1, int(w * (1, .55, .3)[k])))
    return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), max(.8, w * .16))


def eddies(seed, cell, power): q = lumpy(seed, cell, 2); return (np.roll(q, -1, 0) - np.roll(q, 1, 0)) * .5 * cell * power, -(np.roll(q, -1, 1) - np.roll(q, 1, 1)) * .5 * cell * power
def haze(lay, heat, young=True, lev=(.12, .24, .40, .58, .80, 1.05)): steps(lay, heat, lev if young else lev[1:], HAZE if young else HAZE[1:], soft=.9, speck=24, hole=12)


def forked(seed, x, y, g, size, a0=0.0, n=5, lie=.8):
    """the crown of forks that bursts out of a strike: crooked branches of very different length, no star"""
    r = np.random.default_rng(seed); out = []; k = (.72, 1.0, 1.12, 1.18)[min(g, 3)]
    for i in range(n): a = a0 + (i + r.uniform(-.3, .3)) / n * 6.283; l = size * (1, .46, .78, .36, .62, .3, .5)[i % 7] * k; out += [(P, kk + (i % 7 in (1, 3, 5))) for P, kk in fork(seed * 13 + i, (x, y), (x + math.cos(a) * l, y + math.sin(a) * l * lie), g, max(1, int(l / 14)), .18, 1)]
    return out


def ringbolt(seed, x, y, R, f=0, n=9, z=3, amp=.10, fine=.12, forks=5, out=.30):
    """a closed, hard-cornered ring of lightning lying on the ground; short forks are flung outwards. Same seed = same ring at every size"""
    r = np.random.default_rng(seed); q = np.random.default_rng(seed * 31 + f); A = [(i + r.uniform(-.26, .26)) / n * 6.28318 for i in range(n)]; V = [(a, R * (1 + amp * r.uniform(.35, 1) * (1 if i % 2 else -1)) + q.normal(0, .7)) for i, a in enumerate(A)]; T = []
    g = lambda a, rr: np.array([x + math.cos(a) * rr, y - z + math.sin(a) * rr * K]); G = [g(*v) for v in V]
    for i in range(n):
        p, c = G[i], G[(i + 1) % n]; e = c - p; o = np.array([-e[1], e[0]]); k = max(2, int(round(math.hypot(*e) / 9))); P = [p]; rr = np.random.default_rng(seed * 77 + i)
        for j in range(1, k + 1): u = rr.uniform(.3, 1) * rr.choice([-1, 1]) * fine * (2.4 / k + .3); P.append(p + e * (j / k) + (0 if j == k else 1) * o * (u + q.normal(0, .02)))
        T.append(([tuple(v) for v in P], 0))
    for i in r.permutation(n)[:forks]: a = V[i][0] + r.uniform(-.25, .25); l = R * out * r.uniform(.5, 1); T += fork(int(r.integers(1 << 30)), G[i], g(a, V[i][1] + l), f, max(1, int(l / 10)), .18, 1 if l > 14 else 0, .5, .5, .13, 1, 0)
    return T


def piece(P, a, b):
    """the part of a path between a and b (0..1 of its length)"""
    P = np.array(P, float); d = np.hypot(*np.diff(P, axis=0).T); c = np.r_[0, np.cumsum(d)] / max(1e-6, d.sum()); u = [a] + [x for x in c if a < x < b] + [b]; return [(float(np.interp(x, c, P[:, 0])), float(np.interp(x, c, P[:, 1]))) for x in u]


class Wisps:
    """the glowing air a bolt leaves behind: its path as a thread that is blown into curls, thins out and tears into needle-ended pieces"""
    def __init__(s, seed, T, n=12, power=2.6, cell=26, rise=.25, kick=2.2, drag=.90, step=2.5, rank=1):
        r = np.random.default_rng(seed); ex, ey = eddies(seed, cell, power); s.L = []
        for P, k in T:
            if k > rank: continue
            P = np.array(P, float); d = np.hypot(*np.diff(P, axis=0).T); c = np.r_[0, np.cumsum(d)]; m = int(c[-1] / step) + 1
            if m < 6: continue
            u = np.linspace(0, c[-1], m); Q = np.stack([np.interp(u, c, P[:, 0]), np.interp(u, c, P[:, 1])], 1); g = np.gradient(gaussian_filter(Q, (2.5, 0), mode='nearest'), axis=0); t = g / (np.hypot(*g.T)[:, None] + 1e-6); b = np.gradient(t, axis=0); V = -b * kick * 14
            h = np.interp(np.arange(m), np.arange(0, m + 9, 7), r.random(len(range(0, m + 9, 7)))); h = (h - h.min()) / (np.ptp(h) + 1e-6); X = [Q]
            for f in range(n): i, j = np.clip(Q[:, 1], 0, H - 1).astype(int), np.clip(Q[:, 0], 0, W - 1).astype(int); e = np.stack([ex[i, j], ey[i, j] - rise * (1 + f * .25)], 1); V = V * .6 + e * .4; Q = Q + V * drag ** f; X.append(Q)
            s.L.append((X, h, k, r.uniform(.8, 1.25, m)))

    def draw(s, lay, g, w, cut, cols):
        if g < 0 or cut >= 1: return
        Z = [Zap() for _ in cols]
        for X, h, k, q in s.L:
            P = X[min(g, len(X) - 1)]; v = w * (1, .6, .4)[k] * q * np.clip((h - cut * 1.1 + .14) / .3, 0, 1); on = v > .25; i = 0; n = len(P)
            while i < n:
                if not on[i]: i += 1; continue
                e = i
                while e < n - 1 and on[e + 1]: e += 1
                if e - i >= 3:
                    t = np.minimum(np.arange(e - i + 1), np.arange(e - i + 1)[::-1]) / 3.0; u = v[i:e + 1] * np.clip(t, 0, 1)
                    for z, g_ in zip(Z, ((1.6, 0, -1.6) if len(cols) == 3 else (1.6, 0))): z.rib([tuple(a) for a in P[i:e + 1]], np.maximum(0, u + g_ * np.clip(t, 0, 1))) if g_ >= 0 or u.max() > 1.8 else None
                i = e + 1
        for z, c in zip(Z, cols): lay.put(closed(z.mask()), c)


def wisp(lay, S, g, w=4.6, life=7):
    """one wisp over its whole life: wide and bright, then torn, violet, gone"""
    if 0 <= g < life: t = g / life; S.draw(lay, g + 1, w * (1 - .62 * t), .04 + .90 * t ** .8, FADE[min(6, int(t * 7))])


class Roots:
    """lightning running out over the ground from (x, y): crooked forks lying flat. They crawl outward as live arcs and leave their own path cracked and burnt into the earth"""
    def __init__(s, seed, x, y, R, n=6, w=2.0, r0=4, a0=0.0, forks=2, jag=.14, low=.5, proj=None):
        r = np.random.default_rng(seed); s.x, s.y, s.R, s.w, s.T, s.k = x, y, R, w, [], []
        for i in range(n):
            a = a0 + (i + r.uniform(-.34, .34)) / n * 6.283; l = R * r.uniform(low, 1.0); g = lambda q, b: (math.cos(b) * q, math.sin(b) * q)
            for P, k in fork(int(r.integers(1 << 30)), g(r0, a), g(l, a + r.uniform(-.2, .2)), 0, max(2, int(l / 12)), jag, forks, wob=0): s.T.append(([(x + p[0], y + p[1] * K) for p in P], k)); s.k.append([math.hypot(*p) / R for p in P])

    def live(s, u0, u1):
        out = []
        for (P, k), q in zip(s.T, s.k):
            Q = [p for p, c in zip(P, q) if u0 <= c <= u1]
            if len(Q) > 1: out.append((Q, k))
        return out

    def crawl(s, lay, g, speed=.30, w=None, hold=3, cols=VOLT):
        """live arcs, g = frames since the strike: the front runs out and slows down, the tail follows and eats it"""
        if g < 0: return
        u1 = 1 - (1 - min(1, speed * .62 * (g + 1))) ** 2; u0 = max(0, 1 - (1 - min(1, max(0, g - hold) * speed * .55)) ** 1.6)
        if u0 >= .97: return
        T = s.live(u0, u1)
        if T: volt(lay, T, (w or s.w) * (1.15 if g < 2 else 1 - .5 * u0), cols, cut=max(0, u0 - .35), hot=1 if u0 < .5 else .4, halo=(.4, 1.2, 2.2), end=.4)

    def crack(s, lay, u=1.0, heat=0.0, fade=0.0, w=None, pit=0.0, thin=1.0):
        """the cracked earth: dark grooves with a pale lower lip, deeper toward the middle. heat 1..0 = still glowing inside"""
        T = s.live(0, u); w = (w or s.w) * thin
        if not T and pit <= 0: return
        Z, Y, C = Zap(), Zap(), Zap()
        for P, k in T: n_ = len(P); v = [w * (1.25, .80, .6)[min(k, 2)] * (1 - .72 * i / n_) for i in range(n_)]; Z.rib(P, [max(.7, q) for q in v]); C.rib(P[:max(2, int(n_ * .6))], [max(.2, q * .5) for q in v]) if k == 0 else None; Y.rib(P[:max(2, int(n_ * (.35 + .65 * heat)))], [.8] * len(P)) if k == 0 or heat > .6 else None
        if pit > 0: r = np.random.default_rng(int(s.R) * 7 + len(s.T)); A = np.linspace(0, 6.283, 13)[:-1]; q = r.uniform(.6, 1.25, 12); Z.blob([(s.x + math.cos(a) * pit * u_, s.y + math.sin(a) * pit * K * u_) for a, u_ in zip(A, q)]); C.blob([(s.x + math.cos(a) * pit * u_ * .6, s.y + math.sin(a) * pit * K * u_ * .6) for a, u_ in zip(A, q)])
        m = closed(Z.mask()); lip = np.zeros_like(m); lip[1:, :] = m[:-1, :]; lip &= ~m; lip = cv2.morphologyEx(lip.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 2), np.uint8)).astype(bool); a = 1 - fade
        if a < .06: return
        lay.alpha = .26 * a; lay.put(lip, hx('#f3e6ff')); lay.alpha = .66 * a; lay.put(m, hx('#1c1030')); lay.alpha = .60 * a; lay.put(C.mask() & m, hx('#0c0718')); lay.alpha = 1.0
        if heat > .05: lay.put(Y.mask() & m, HAZE[4] if heat > .75 else HAZE[3] if heat > .5 else HAZE[2] if heat > .25 else HAZE[1])


def knot(lay, x, y, R, f, seed, n=2, w=1.5, cols=(VOLT, MAGV), turn=.55, long=2.3):
    """crooked little arcs that swing round a glowing point: uneven, never a star"""
    for i in range(n):
        r = np.random.default_rng(seed * 61 + i * 7 + (f + i) // 2); a = f * turn * (1 if i % 2 == 0 else -1) + i * 2.5 + seed; l = long * r.uniform(.7, 1.15); Q = R * (1 + .28 * i) + r.uniform(0, 1.5); k = 7
        volt(lay, [([(x + math.cos(a + l * j / k) * Q * r.uniform(.80, 1.22), y + math.sin(a + l * j / k) * Q * r.uniform(.80, 1.22)) for j in range(k + 1)], 0)], w, cols[i % 2], halo=(0, .7, 1.4), end=.3)


def core(lay, x, y, R, f, cols=(VOLT[0], VOLT[1], VOLT[2], WHT), grow=(3.4, 2.2, 1.0, 0), sq=1.0, seed=3):
    """a ragged white-hot heart with violet rims"""
    r = np.random.default_rng(seed + f); A = np.linspace(0, 6.283, 12)[:-1]; q = r.uniform(.70, 1.25, 11)
    for e, c in zip(grow, cols): lay.put(Zap().blob([(x + math.cos(a) * (R * u + e), y + math.sin(a) * (R * u + e) * sq) for a, u in zip(A, q)]).mask(), c)


# ------------------------------------------------------------------------------------------------ the cloud
def billows(L, lights=(), tone=0.0):
    """a thunderhead out of billows L = [(x, y, nearness, rx, ry, lift, number, turn)]: half balls with scalloped edges that cut into each other like real bodies, so nothing pops when they roll past one another.
    lights = [(x, y, power, radius)] burn INSIDE the cloud. -> colour number of every pixel (0 = empty), number of the billow on top"""
    S = np.full((H, W), -1, np.float32); D = np.full((H, W), -1e9, np.float32); O = np.full((H, W), -1, np.int32)
    for k, (x, y, near, rx, ry, up, i, turn) in enumerate(L):
        if rx < 2.5 or ry < 2: continue
        x0, x1, y0, y1 = max(0, int(x - rx * 1.2)), min(W, int(x + rx * 1.2) + 2), max(0, int(y - ry * 1.2)), min(H, int(y + ry * 1.2) + 2)
        if x1 <= x0 or y1 <= y0: continue
        u, v = (_gx[y0:y1, x0:x1] - x) / rx, (_gy[y0:y1, x0:x1] - y) / ry; a = np.arctan2(v, u); p = i * 2.39; n = 2 + (i % 3) * .5 + .5 * (i % 2); R = .90 + .15 * np.abs(np.sin(n * a + p + turn * np.pi)) ** .8 + .05 * np.sin(2 * a + 1.7 * p); d = np.hypot(u, v) / R; z = np.sqrt(np.clip(1 - d * d, 0, 1)); u, v = u / R, v / R; q = near + z * min(rx, ry)
        m = (d < 1) & (q > D[y0:y1, x0:x1]); s = .07 + up * 1.35 + .64 * np.clip(-.52 * u - .64 * v + .56 * z, -.2, 1); D[y0:y1, x0:x1][m] = q[m]; S[y0:y1, x0:x1][m] = s[m]; O[y0:y1, x0:x1][m] = k
    on = S > -1
    if not on.any(): return np.zeros((H, W), np.uint8), O
    q = np.clip(blur(np.where(on, S, 0), .7), 0, .99) * 4; g = np.zeros((H, W), np.float32)
    for x, y, p, r in lights: g = np.maximum(g, p * np.exp(-((_gx - x) / r) ** 2 - ((_gy - y) / (r * .66)) ** 2))
    q = np.clip(q + g * (.50 + 1.0 * np.clip(S, 0, 1)) * 5.2 + tone, 0, 8).astype(np.uint8) + 1; q[~on] = 0; return tidyq(q, 30, 12), O


def paint(lay, q, clip=None):
    for i, c in enumerate(STORM): m = q == i + 1; lay.put(m if clip is None else m & clip, c)


# the thunderhead: x, y from its middle, radius, nearness, light, how long it takes to gather
HEAP = ((-66, -2, 18, 0, .10), (-38, -13, 25, 0, .15), (-4, -19, 29, 0, .17), (31, -12, 26, 0, .14), (62, -3, 19, 0, .09),
        (-84, 10, 12, 10, .04), (-54, 9, 18, 12, .06), (-23, 4, 21, 13, .08), (13, 2, 22, 13, .08), (46, 6, 19, 12, .05), (77, 10, 14, 10, .02),
        (-69, 18, 12, 24, -.03), (-40, 18, 15, 25, .0), (-8, 17, 17, 26, .02), (27, 18, 16, 25, .0), (59, 18, 14, 24, -.03), (88, 17, 8, 22, -.05))
BASE = 27                                                             # its flat belly, px below the middle


def head(T, gather=1.0, gone=0.0):
    """the billows of the cloud at loop time T. gather 0..1 = it boils up from one clump and spreads out; gone 0..1 = it tears into four banks that drift apart and melt"""
    w = T / NC; L = []; R = np.random.default_rng(4); tau = 2 * math.pi
    def add(i, x, y, r, near, up, q, g, k):
        z = (.30 + .70 * g) * (1 - k) ** .70 * min(1, g * 9)
        if r * z < 3.8: return
        bank = -1.5 + (x > -46) + (x > 2) + (x > 48); X = x * (.22 + .78 * g) + bank * 15 * k; Y = y * (.6 + .4 * g) + 7 * (1 - g) - 24 * k ** 1.5 * (1.2 - .3 * abs(bank)); r = r * z; ry = min(r * .80, max(3, BASE + 1 - Y)) if k < .3 else r * .74; L.append((FX + X, FY - ZC + Y, near, r * (1.18 + .25 * k), ry, up, i, w * (1 if i % 2 else -1)))
    for i, (x, y, r, near, up) in enumerate(HEAP):
        q = R.random(4); far = abs(x + 6) / 94; g = eout(clamp(gather * 1.75 - .62 * far - .12 * q[2]), 2); bank = int(x > -46) + (x > 2) + (x > 48); k = clamp(gone * 1.75 - (.34, .62, .72, .42)[bank] - .14 * q[3] + .12 * (near > 20)); a = tau * (w + x / 190 + q[0] * .2); add(i, x + 2.6 * math.cos(a), y + 2.4 * math.sin(a), r * (1 + .045 * math.sin(a + 1)), near, up, q, g, k)
    for i, age, life, r in cyc(T, NC, 5, (17, 24), 8):               # fresh billows well up out of the belly, swell, roll over the top and sink back in
        t = age / life; x = -62 + 30 * i + r.uniform(-7, 7); q = r.random(4); g = eout(clamp(gather * 2.2 - 1.0 - .2 * q[2]), 2); k = clamp(gone * 2.6 - .2 * q[3]); e = math.sin(math.pi * t) ** .7; add(50 + i, x + 9 * t, 17 - 30 * t, (11 + 5 * q[0]) * e, 8 + 24 * math.sin(math.pi * min(1, t * 1.15)), -.02 + .12 * t, q, g, k)
    return L


def flickers(T, power=1.0):
    """the cloud glimmers from inside: four short, weak, violet glows per loop, each at another place"""
    out = []
    for t0, x, y, p in ((2, -40, 2, .46), (7, 34, 4, .40), (11, -6, -6, .52), (16, 60, 8, .34)):
        g = (T - t0) % NC
        if g < 4: out.append((FX + x, FY - ZC + y, p * power * (.55, 1, .7, .35)[int(g)], 30))
    return out


def shade(st, T, k):
    """the soft shadow of the cloud on the ground: three flat steps with a lumpy edge that moves with the cloud"""
    if k <= .05: return
    u, v = (_gx - FX) / 88, (_gy - FY) / (88 * K); a = np.arctan2(v, u); w = 2 * math.pi * T / NC; d = np.hypot(u, v) / (1 + .05 * np.sin(3 * a + w) + .04 * np.sin(5 * a - w + 2) + .03 * np.sin(8 * a + 1)); lay = st.shadow
    for r, al in ((1.0, 48), (.83, 80), (.62, 108)): m = d < r * (.3 + .7 * k); lay.a[m] = (14, 9, 30, int(al * (.35 + .65 * k)))


# ================================================================================================ FORWARD: THE CAST
@lru_cache(None)
def runners():
    """the arcs that run along the cast over the ground, in u (along) and v (sideways): a long one straight ahead, two that swing out like a fan. -> [(strength, points and ranks)]"""
    return [(.62, fork(34, (30, 8), (118, 43), 0, 5, .085, 2, .17, 0, .10, 0, 0, .7)), (.66, fork(45, (28, -8), (134, -46), 0, 6, .080, 2, .16, 0, .10, 0, 0, .7)), (1.0, fork(21, (28, 0), (158, 1), 0, 8, .055, 3, .13, 0, .10, 0, 0, .7))]


def lands(d):
    """where the bolt from her hand meets the ground: behind her it has to fly far enough to be seen past the hand, straight south it drops beside her and not across her body"""
    if d.name == 'S': return (FX + (d.hand[0] - FX) * 1.35, d.P(36)[1]), 36
    u = 96 if d.name == 'N' else 74 if d.away else 40; return d.P(u), u


def gather(lay, d, f, seed=5, late=0.0):
    """sparks that are drawn into the hand from outside"""
    hx_, hy_ = d.hand; r = np.random.default_rng(seed); s = 1 if hx_ >= FX else -1
    for i in range(7):
        a = r.uniform(-1.9, 1.9) if d.dx * s > -.01 else r.uniform(0, 6.28); r0, o = r.uniform(17, 28), r.uniform(-1, 1.4) + late; t = (f - o) / 2.4; a = a if s > 0 else math.pi - a      # only from the side away from her face
        if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 4; e = 6 * (1 - t) + 3; lay.line([(hx_ + math.cos(a + t * .6) * q, hy_ + math.sin(a + t * .6) * q * .9), (hx_ + math.cos(a + t * .6) * (q + e), hy_ + math.sin(a + t * .6) * (q + e) * .9)], VOLT[2] if i % 2 else MAGV[1], 1)


def palm(st, lay, d, f, i):
    """the knot of current that burns in her palm, i = 0..4 = grows, blazes, dies. The arcs that circle it lie behind her, so none of them ever crosses her face"""
    R = (2.2, 3.4, 4.8, 4.2, 1.8)[i]; knot(st.cast_back, *d.hand, R + 4, f, 11, (1, 2, 3, 2, 1)[i], (1, 1.2, 1.6, 1.4, 1.0)[i], turn=.8 if d.hand[0] >= FX else -.8); core(lay, *d.hand, R * .64, f, grow=(3.0, 2.0, .9, 0))


def halo(st, d, r, k): st.pool(d.hand[0], d.hand[1], r, (74, 40, 255), k, .9)      # the light of the spell sits at her hand, never at her feet


def shot(lay, d, e, g, f, w=1.0, bow=0.0, seed=61):
    """a bolt that visibly leaves her hand and flies to the place e: g = 0 on its way, 1 and 2 full, 3 breaking, 4 the last threads. bow = how far it swings out, away from her face"""
    (hx_, hy_), (ex, ey) = d.hand, e
    if not 0 <= g < 5: return
    s = 1 if hx_ >= FX else -1; m = (lerp(hx_, ex, .45) + s * bow, lerp(hy_, ey, .45)); far = math.dist(d.hand, e) > 60; end = (lerp(m[0], ex, .45), lerp(m[1], ey, .45)) if g == 0 else e
    T = fork(seed, d.hand, m, f, 3, .09, 1, .40, .7, .11, 0, 0) + fork(seed + 1, m, end, f, 4 if far else 2, .09, 3 if far else 1, .30, .8, .12, 0, 0); volt(lay, T, (3.6, 4.4, 3.2, 2.0, 1.3)[g] * w, cut=(0, 0, .05, .40, .70)[g], hot=(1, 1, 1, 1, .4)[g], halo=(.8, 1.7, 2.8) if g < 3 else (.5, 1.3, 2.1), end=.9, side=MAGV)
    if 1 <= g < 4: knot(lay, ex, ey, (9, 12, 13)[g - 1] * w, f, 23, (3, 3, 2)[g - 1], (2.0, 1.7, 1.2)[g - 1]); core(lay, ex, ey, (5.5, 4.4, 2.4)[g - 1] * w, f)


def skyward(d): x, y = d.P(CLOUDWAY[d.name][0], 0, ZC - 6); return x, max(34, y)              # the place in the sky where the cloud is born


def cast(d, f):
    """0-1 sparks are drawn to her hand, 2 a knot of current burns in the palm, 3-4 a bolt shoots out of the hand up into the sky and bursts there: out of that burst the cloud grows. 5-7 the thread breaks"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); st.mark('charge_end', *skyward(d)); st.mark('cloud_ground', *d.P(CLOUDWAY[d.name][0])); gather(lay, d, f)
    halo(st, d, (12, 17, 24, 28, 26, 20, 14, 8)[f], (.14, .28, .46, .56, .50, .32, .18, .06)[f])
    if f >= 3: shot(lay, d, skyward(d), f - 3, f, 1, 15 if d.name == 'S' else 5)
    if 1 <= f <= 5: palm(st, lay, d, f, (0, 1, 2, 3, 4)[f - 1])
    return st


# ================================================================================================ FORWARD: THE STRIKES
#        seed, where the cloud lets go (dx), width of the core, reach of the roots, roots, their width, frames at full power, stones, side strands
PIL = ((8, -8, 10.5, 60, 6, 2.2, 2, 4, 11), (23, 10, 11.5, 64, 6, 2.3, 2, 5, 12), (5, -3, 11.0, 62, 6, 2.3, 2, 4, 13), (14, 7, 18.5, 92, 8, 2.8, 3, 8, 19))
TRUNK = lambda t: .72 + .22 * np.sin(t * 9 + .6) + .34 * np.clip(t * 6 - 5, 0, 1) + .25 * np.clip(1 - t * 6, 0, 1)
QW, QC, QH = (1.0, 1.05, .56, .30, .17, .09), (0, 0, .06, .32, .56, .78), (1, 1, 1, 1, 1, .4)
G_ = 2.5                                                              # gravity of the stones, px per frame and frame


def foot(i): return FX, FY
@lru_cache(None)
def roots(i): sd, dx, w, R, n, wr, hold, ns, sw = PIL[i]; return Roots(170 + i * 3, FX, FY, R, n, wr, r0=w * .35, forks=2, jag=.13, low=.62)


def column(i, f, x=FX, y=FY, top=None, scale=1.0, reach=.28):
    """the strokes of pillar i: a wavering trunk and two thinner ones wound round it"""
    sd, dx, w, R, n, wr, hold, ns, sw = PIL[i]; w *= scale; big = i == 3; A = (x + dx, y - ZC - 8 if top is None else top); B = (x, y - 2); L = B[1] - A[1]; kn = 5 if L < 170 else 7
    return fork(sd, A, B, f, kn, .07, 4 if big else 3, reach, 1.3, .10, 0, 1), [fork(sd + 31 + j, (A[0] + s * w * .8, A[1]), (B[0] + s * 2, B[1]), f, kn, .10, 0 if reach == .16 else 2, min(.24, reach), 1.2, .12, 0, 0) for j, s in enumerate((-1, 1))]


def pillar(lay, i, g, x=FX, y=FY, top=None, scale=1.0, prof=None, reach=.28):
    """one strike over its life. g = -1 thin magenta leader feels its way down, 0.. the hammer, then it starves, breaks, and only air is left"""
    sd, dx, w, R, n, wr, hold, ns, sw = PIL[i]; w *= scale
    M, S = column(i, g + 1, x, y, top, scale, reach)
    if g < 0: volt(lay, M, 1.7, MAGV, hot=.6); return
    k = g if g < hold else g - hold + 2
    if hold == 3 and g < 3: k = min(g, 1)
    if k > 5: return
    q, c, h = QW[k], QC[k], QH[k]
    for j, s in enumerate(S): volt(lay, s, max(1.1, w * .24 * q), MAGV if j else VOLT, cut=c, hot=h, halo=(.6, 1.5, 2.4), end=1, seed=j + 1)
    volt(lay, M, max(1.2, w * q), cut=c, hot=h, halo=(1.1, 2.3, 3.8) if k < 3 else (.7, 1.6, 2.6), prof=prof or (TRUNK if k < 3 else None), end=1, side=VOLT)


def crown(lay, i, g, x=FX, y=FY, scale=1.0):
    """where it digs in: a low white-hot dome with torn forks leaping out sideways"""
    sd, dx, w, *_ = PIL[i]; w *= scale
    if not 0 <= g < 5: return
    R = w * (1.25, 1.5, 1.3, .95, .6)[g]; r = np.random.default_rng(sd + g // 2); A = np.linspace(0, 6.283, 20)[:-1]; q = np.where(np.arange(19) % 2, r.uniform(1.0, 1.5, 19), r.uniform(.62, .9, 19)) * np.where(np.sin(A) < 0, 1.15, .95)
    for e, c in zip((4.2, 2.9, 1.4, 0), (VOLT[0], VOLT[1], VOLT[2], WHT) if g < 3 else (VOLT[0], VOLT[1], HAZE[2], VOLT[2])): lay.put(Zap().blob([(x + math.cos(a) * (R * u + e), y - 2 + math.sin(a) * (R * u + e) * .50) for a, u in zip(A, q)]).mask(), c)
    if g < 4: volt(lay, forked(sd + 5, x, y - 5, g, w * 3.9, -2.6, 6, .60), (w * .40, w * .40, w * .27, 1.6)[g], cut=(0, 0, .2, .55)[g], side=MAGV, end=.3)


def clods(seed, n, x, y, k, big=0.0, w=9.0):
    """stones punched out of the ground: real arcs, they tumble, land and stay. k = frames since the strike. -> [(ground x, ground y, height, size, rotation, number)]"""
    r = np.random.default_rng(seed); out = []
    for i in range(n):
        a = i / n * 6.283 + r.uniform(-.45, .45); v, vz, s, q = r.uniform(3.2, 6.5 + 2.5 * big), r.uniform(6.4, 9.2 + 2.6 * big), r.uniform(1.9, 3.1 + 1.6 * big) if i % 3 else 3.5 + 1.8 * big, r.uniform(-.9, .9, 3)
        if k < 0: continue
        tl = 2 * vz / G_; kk = min(k + 1.3, tl); z = max(0, vz * kk - .5 * G_ * kk * kk); e = w * 1.0 + v * 5.0 * (1 - .82 ** kk); out.append((x + math.cos(a) * e, y + math.sin(a) * e * K, z, s, rotm(q[0] * kk + i, q[1] * kk, q[2] * kk), seed + i))
    return out


def put_stones(st, L, lay=None, size=1.0):
    for x, y, z, s, R, sd in sorted(L, key=lambda q: q[1]):
        s = s * size
        if s < 1.3: continue
        st.shade(x, y + 1, s + 1, s * .5 + .6); stone(lay or st.debris, x, y - z - s * .40, s * 1.08, R, seed=sd % 40, flat=(.62, .80, .70)[sd % 3], long=(1.30, 1.12, 1.45)[sd % 3], faces=(8, 9, 10)[sd % 3], grain=.05)


def sparks(lay, seed, n, x, y, k, big=0.0):
    """short streaks flung out of the foot of the bolt"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a, v, l = r.uniform(-2.95, -.2), r.uniform(6, 11 + 5 * big), r.uniform(3, 6 + 2 * big)
        if not 0 <= k < l: continue
        p = lambda t: (x + math.cos(a) * v * (1 - .84 ** t) / .16, y - 6 + math.sin(a) * v * (1 - .84 ** t) / .16 + .55 * t * t); lay.line([p(k + .2), p(k + 1.1)], (WHT, VOLT[2], VOLT[1])[min(2, int(3 * k / l))], 2 if k < 2 and i % 2 else 1)


@lru_cache(None)
def outline(T): return billows(head(T))[0] > 0


@lru_cache(None)
def sky(i):
    """where strike i always has cloud above it: what the outlines of the cloud have in common in all eight directions and as long as the light burns"""
    M = np.ones((H, W), bool); tm, tn = CLOUDT
    for dn in DIRS:
        d = Dir(dn); u, v, p, t = layout(d)[i]; a, b = CLOUDWAY[dn]
        for dt in (0, 60, 140, 240, 340 + 60 * (i == 3)): q = t + dt; T = (q - tm) / 60 if q < tn else (q - tn + (tn - tm) % 1200) / 60; x, y = np.subtract(d.P(lerp(a, b, clamp((q - tm) / (tn - tm)))), d.P(u, v)); M &= np.roll(outline(round(T) % NC), (round(y), round(x)), (0, 1))
    return cv2.erode(M.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)


def lantern(st, x, y, p, r, seed, M):
    """the cloud lit from inside where the bolt leaves it: additive billows, drawn above the cloud (layer flash), never outside its outline M"""
    if p <= 0: return
    q = np.random.default_rng(seed); L = []
    for i in range(11): a, d = i * 2.4, r * (i / 11) ** .6; L.append((x + math.cos(a) * d * 1.25, y + math.sin(a) * d * .62, q.uniform(-6, 6), r * q.uniform(.34, .50) * 1.25, r * q.uniform(.34, .50), 0, i, 0))
    S, _ = billows(L, [(x, y, 1.0, r * .9)]); g = np.exp(-((_gx - x) / (r * 1.15)) ** 2 - ((_gy - y) / (r * .72)) ** 2) * p * (.62 + .10 * S) * (S > 0) * M
    for lv, c in ((.12, (30, 14, 66)), (.26, (62, 34, 126)), (.42, (106, 66, 186)), (.60, (160, 118, 228)), (.80, (214, 186, 250))): st.flash.put(cv2.medianBlur((g > lv).astype(np.uint8), 5).astype(bool) & M, c)


@lru_cache(None)
def air(i):
    """the violet glowing air round pillar i, frame by frame, and the two wisps it leaves"""
    F = Fluid(4 + i, rise=.05, cool=.68, burn=.05, curl=1.0, drag=.88, turb=1.4); ex, ey = eddies(15 + i, 40, 4.0); out = []; sd, dx, w, R, n, wr, hold, ns, sw = PIL[i]
    for g in range(11):
        if g < hold: F.emit(pathmask(column(i, g + 1)[0][:1], w * 1.9) * 1.4, heat=1.1, vx=ex, vy=ey, mix=.8, rough=.7)
        F.step(); F.heat[:FY - ZC - 12] = 0; out.append(F.heat.copy())
    M, S = column(i, 2); return out, Wisps(70 + i, M[:1], n=14, power=4.2, cell=40, rise=.5, kick=2.6), Wisps(64 + i, S[0][:1] + S[1][:1], n=14, power=3.4, cell=28, rise=.3, kick=1.8)


def strike(i, f):
    """f = 0 the leader, f = 1 the impact"""
    st = Stage(); sd, dx, w, R, n, wr, hold, ns, sw = PIL[i]; g = f - 1 - (i == 3); big = i == 3; st.mark('impact_center', FX, FY); st.mark('bolt_top', FX + dx, FY - ZC - 8); lay = st.impact
    if g >= 0: ground_marks(st, i, g)
    if g >= 0: roots(i).crawl(st.ground, g, .42, hold=2 + big)
    L = (.62, .62, .42, .28, .18, .11, .06, 0, 0, 0)[g] if g >= 0 else .10
    st.pool(FX, FY, (104 if not big else 156) * (1 if g >= 0 else .4), (84, 42, 255), L); st.pool(FX, FY, 50 if not big else 80, (206, 196, 255), L * .8 if g >= 0 else 0)
    stones = clods(300 + 20 * i, ns, FX, FY, g, big, w); put_stones(st, [q for q in stones if q[1] < FY and g < 8 and q[2] > 0], st.impact); rest = [q for q in stones if not (q[1] < FY and g < 8 and q[2] > 0)]
    if g >= 0: hz, W1, W2 = air(i); haze(lay, hz[min(g, 10)], g < hold + 1); wisp(st.dissipate, W1, g - hold - 1, w * .46, 5); wisp(st.dissipate, W2, g - hold, w * .34, 5) if big else None
    pillar(lay, i, g if g > -2 else -1, reach=.28 if i else .16) if g >= -1 or big else None; crown(lay, i, g); put_stones(st, rest); sparks(st.debris, 900 + i, 9 if not big else 20, FX, FY, g, big)
    lantern(st, FX + dx, FY - ZC - 2, (.30 if g == -1 else .16) if g < 0 else (1.0, 1.0, .72, .50, .34, .22, .12, 0, 0, 0)[min(9, max(0, g - big))], 34 if not big else 45, sd, sky(i)); return st


def ground_marks(st, i, g, fade=0.0, stones=False):
    """the cracked earth of strike i, g frames after the impact (g large = cold, as it stays)"""
    R = roots(i); w = PIL[i][2]; R.crack(st.ground, min(1, .45 + .24 * g), heat=clamp(1 - (g - 1) / 6.5) if fade == 0 else 0, fade=fade, pit=w * .52)


def cracks(i, phase, f):
    """one strike point afterwards: cold cracks, the stones where they fell, a few last sparks that still run along the grooves"""
    st = Stage(); st.mark('impact_center', FX, FY); end = phase.endswith('_end'); k = clamp((f + 1) / 10) if end else 0; ground_marks(st, i, 99, k); sd, dx, w, R, n, wr, hold, ns, sw = PIL[i]
    put_stones(st, clods(300 + 20 * i, ns, FX, FY, 99, i == 3, w), size=1 - clamp((k - .25) / .7)); B = [P for P, q in roots(i).T if q == 0]
    for j, age, life, r in cyc(f, NK, 5 if i == 3 else 4, (5, 7), 50 + i, None, 0 if end else None):
        P = B[int(r.integers(len(B)))]; t = age / life; c = .05 + 1.0 * t; a, b = max(0, c - .30), min(1, c + .16); env = math.sin(math.pi * clamp(t * .88 + .10)) ** .6
        if b - a > .08: volt(st.ground, [(piece(P, a, b), 0)], 1.9 * env, (VOLT, MAGV)[j % 2], hot=1 if env > .55 else .4, halo=(.2, 1.0, 1.9), end=.8, seed=j)
    return st


def arc(d, f):
    """current that jumps from one strike point to the next (42 px along the cast), low over the ground"""
    st = Stage(); st.mark('arc_start', FX, FY); st.mark('arc_end', *d.P(42)); s = 1 if d.dx >= 0 else -1; T = []
    V = [(0, 0, 2), (9, 7 * s, 9), (17, -6 * s, 7), (27, 6 * s, 10), (34, -5 * s, 6), (42, 0, 2)]; q = np.random.default_rng(40 + f); P = []
    for j, (u, v, z) in enumerate(V): a = 0 < j < 5; P.append(d.P(u + q.normal(0, .9) * a, v * (.8 + .3 * math.sin(f * 1.9 + j)) + q.normal(0, 1.0) * a, z + q.normal(0, .8) * a))
    if f == 0: P = P[:4]
    T = [(P, 0)] + [x for j, (u, v, l) in enumerate(((9, 7 * s, (16, 22 * s)), (27, 6 * s, (38, 24 * s)), (17, -6 * s, (26, -24 * s)))) if j < len(P) - 2 for x in fork(70 + j, P[(1, 3, 2)[j]], d.P(*l, 0), f, 1, .2, 0, .5, .6, .13, 1, 0)]
    volt(st.front if not d.away else st.back, T, (3.0, 4.2, 3.6, 2.4, 1.4)[f], cut=(0, 0, .08, .38, .66)[f], hot=(1, 1, 1, 1, .4)[f], end=.9, side=MAGV, halo=(.6, 1.5, 2.6)); x, y = d.P(21); st.pool(x, y, 44, (74, 40, 255), (.35, .5, .4, .22, .10)[f]); return st


def forward(d, phase, f):
    if phase == 'cast': return cast(d, f)
    if phase == 'arc': return arc(d, f)
    if phase in STRIKES: return strike(STRIKES.index(phase), f)
    if phase.startswith('cracks'): return cracks(CRACKS[phase.removesuffix('_end')], phase, f)
    st = Stage(); st.mark('target_center', FX, FY); st.mark('cloud_center', FX, FY - ZC); st.mark('cloud_base', FX, FY - ZC + BASE); T, g, k = (f - 12, (f + 1.6) / 13.6, 0) if phase == 'cloud' else (f, 1, 0) if phase == 'cloud_loop' else (f, 1, (f + .6) / 12.6)
    q, _ = billows(head(T, g, k), flickers(T % NC, clamp(g * 2 - 1) * (1 - clamp(k * 2)))); paint(st.front, q); shade(st, T, eout(g, 2) * clamp(1.05 - k * 1.1)); return st


# ================================================================================================ AREA: she stands in the eye of the storm
RA, RC = 104, 128                                                     # radius of the spell, middle line of the cloud wall
#        angle (0 = right, clockwise), distance, which pillar, frame of the impact
CLAWS = ((-118, 88, 0, 1), (-52, 92, 1, 9), (6, 90, 2, 17), (52, 92, 0, 25), (126, 94, 1, 33), (184, 90, 2, 41))
BURST = 4                                                             # frame of the burst part in which the ring closes
spot = lambda a, r: (FX + math.cos(math.radians(a)) * r, FY + math.sin(math.radians(a)) * r * K)
TAPER = lambda t: np.clip(t * 5 + .12, 0, 1) * (.72 + .22 * np.sin(t * 9 + .6) + .34 * np.clip(t * 6 - 5, 0, 1))
SPOTS = [spot(a, r) for a, r, *_ in CLAWS]


LIFT = 9                                                              # the cloud ring floats this many px above the ground
TONE = (.10, .25, .44, .62, .77, .90)                                   # where one flat tone of the ring cloud ends and the next begins


@lru_cache(None)
def banks():
    """the banks of cloud that make up the ring, [(angle, distance, height over the belly, half width, row, 4 random numbers)]: few, large, of very different size and deep in each other. Row 0 = the body, 1 = the towers behind it at the back and the sides, 2 = low folds before it"""
    r = np.random.default_rng(38); B = []; add = lambda a, R, z, q, row: B.append((a % 6.28318, R, z, q, row, r.random(4))); back = lambda a: .5 - .5 * math.sin(a)
    for i, k in enumerate((1.10, .78, 1.0, .72, 1.16, .84, .98, .70, 1.10, .80, 1.04, .74, 1.12, .82, .96)): a = .35 + (i + r.uniform(-.18, .18)) / 15 * 6.28318; add(a, RC + r.uniform(-3, 4), 0, lerp(37, 40, back(a)) * k, 0)
    for i, k in enumerate((.80, 1.08, .70, 1.15, .86, 1.12, .68, 1.0, .78)): a = math.pi * (.94 + (i + .5 + r.uniform(-.2, .2)) / 9 * 1.12); add(a, RC + 5, lerp(6, 24, back(a)), lerp(22, 34, back(a)) * k, 1)
    for i, k in enumerate((1.0, .75, 1.15, .82, 1.05, .70, .95)): a = .5 + (i + r.uniform(-.3, .3)) / 7 * 6.28318; add(a, RC - 8, 0, lerp(19, 23, back(a)) * k, 2)
    return B


@lru_cache(None)
def bumps(i):
    """the round heads of bank i, piled up like a thunderhead: [(place along it -1..1, height over the belly 0..1, size, nearness, phase)], three rows of different size"""
    r = np.random.default_rng(700 + i); u = r.uniform; o = []
    for j, k in enumerate(r.permutation([1.50, 1.12, 1.30])): x = -.52 + .50 * j + u(-.09, .09); o.append((x, .64 * (1 - .50 * x * x) + u(-.06, .08), k, 0, r.random()))
    for j, k in enumerate(r.permutation([1.22, .86, 1.06])): x = -.66 + .64 * j + u(-.10, .10); o.append((x, .36 * (1 - .20 * x * x) + u(-.05, .05), k, 11, r.random()))
    for j, k in enumerate((.58, *r.permutation([.96, .78]), .62)): x = -.90 + .60 * j + u(-.08, .08); o.append((x, .14 + u(-.03, .03), k, 20, r.random()))
    return o


def wall(T, stop=None, come=None, gone=0.0):
    """the cloud ring at loop time T: every bank rolls slowly in its place, fresh ones well up out of the belly, swell and sink back.
    come = f(angle) -> 0..1: how far the cloud has grown there (the puffs jump out of the arc that runs round the ring). -> (banks, lights of the places that are just being born)"""
    L, G = [], []; w = T / NR; tau = 2 * math.pi
    def put(i, a, R, z, q, row, up, g):
        if g <= 0: return
        sn = math.sin(a); back = .5 - .5 * sn; e = eout(g, 2.0) if g < 1 else 1; q = q * (.40 + .60 * e) * (1 + .16 * math.sin(math.pi * g)); side = abs(math.cos(a)); R = lerp(99, R + 20 * side ** 2 + 7 * max(0, sn), e); gy = FY + sn * R * K; h = q * lerp(.50, 1.16, back ** .8) * (1, 1, .78)[row]; q = q * lerp(1, .90, side); h = h * lerp(1, 1.22, side); x = FX + math.cos(a) * R; y = gy - LIFT * (.3 + .7 * e) - z * e - 5 * gone
        L.append((x, y, gy * 1.15 + (0, -13, 9)[row], q, h, up, i, w, gy))
        if g < .75: G.append((x, y - h * .4, (.98 if g < .12 else .74) * (1 - g / .75) ** .9, q * 1.25))
    for i, (a, R, z, q, row, u) in enumerate(banks()):
        c = tau * (w + a / tau * 2 + u[0] * .25); g = 1 if come is None else come(a + (.10, .0, .05)[row] * (u[1] - .5)); put(i, a + .020 * math.cos(c), R + 2.0 * math.sin(c), z + 2.4 * math.sin(c + .8), q * (1 + .045 * math.sin(c + 2.2)), row, (.02, .07, -.03)[row], g if row != 1 else clamp(g * 1.25 - .25))
    for i, age, life, r in cyc(T, NR, 6, (20, 30), 78, None, stop):
        t = age / life; a = i * 2.39996 + .9; back = .5 - .5 * math.sin(a); e = math.sin(math.pi * t) ** .7; g = 1 if come is None else come(a)
        if e * lerp(17, 25, back) > 7: put(60 + i, a + .10 * t, RC - 5 + 8 * t, lerp(2, 6 + 20 * back, t), lerp(17, 25, back) * e, 2, -.03 + .08 * t, g)
    return L, G


def soften(q, dark=70, light=34):
    """no pits and no lone spots in the billows: a small island of one tone takes the tone around it, that is what makes them soft and not stony"""
    q = q.copy(); on = q > 0
    for l in range(2, int(q.max()) + 1): m = ((q < l) & on).astype(np.uint8); n, lab, a, _ = cv2.connectedComponentsWithStats(m, connectivity=4); k = np.flatnonzero(a[:, 4] < dark); q[np.isin(lab, k[k > 0])] = l
    for l in range(int(q.max()), 1, -1): n, lab, a, _ = cv2.connectedComponentsWithStats((q >= l).astype(np.uint8), connectivity=4); k = np.flatnonzero(a[:, 4] < light); q[np.isin(lab, k[k > 0])] = l - 1
    return q


def puffs(L, lights=()):
    """draws the banks of the ring, L = [(x, y of the belly, nearness, half width, height, light, number, turn, ground line)]: round heads piled up over a flat belly. Each head has its own light from the upper left and the whole bank has one too, so the tones run over it in scallops.
    lights = [(x, y, power, radius)] burn INSIDE the cloud. -> tone of every pixel (0 = empty), ground line of the bank on top"""
    S = np.full((H, W), -1, np.float32); D = np.full((H, W), -1e9, np.float32); O = np.zeros((H, W), np.float32); Z = np.zeros((H, W), np.float32); tau = 2 * math.pi
    for x, y, near, rx, h, up, i, w, gy in L:
        sz = .28 * h + .205 * rx
        for bx, by, q, dz, p in bumps(i):
            c = tau * (w + p); q = q * sz * (1 + .06 * math.sin(c + 1)); cx, cy = x + bx * rx + 1.6 * math.cos(c), y - max(by * h, q * .60) + 1.5 * math.sin(c); ax, ay = q * 1.10, q * .95; x0, x1, y0, y1 = max(0, int(cx - ax) - 1), min(W, int(cx + ax) + 2), max(0, int(cy - ay) - 1), min(H, int(min(cy + ay, y + 4)) + 2)
            if x1 <= x0 or y1 <= y0 or q < 2: continue
            X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; u, v = (X - cx) / ax, (Y - cy) / ay; d = u * u + v * v; z = np.sqrt(np.clip(1 - d, 0, 1)); n = near + dz * sz / 14 + z * q
            U = (X - x) / rx; m = (d < 1) & (n > D[y0:y1, x0:x1]) & (Y < y - 15 * np.clip(np.abs(U) - .55, 0, 1) ** 1.5 + 1.5 * np.sin(X * .17 + i) + .8 * np.sin(X * .41 + 2 * i)); V = (y - Y) / h
            s = up - .34 * np.clip(1 - V / .30, 0, 1) + .25 * np.clip(V, 0, 1.1) - .07 * np.clip(U, -1, 1) + .66 * np.clip(-.50 * u - .70 * v + .34 * z, -.3, 1); D[y0:y1, x0:x1][m] = n[m]; S[y0:y1, x0:x1][m] = s[m]; O[y0:y1, x0:x1][m] = gy; Z[y0:y1, x0:x1][m] = z[m]
    on = S > -1
    if not on.any(): return np.zeros((H, W), np.uint8), O
    S = blur(np.where(on, S, 0), 1.5) / np.maximum(blur(on.astype(np.float32), 1.5), .3); g = np.zeros((H, W), np.float32)
    for x, y, p, r in lights: g = np.maximum(g, p * np.exp(-((_gx - x) / r) ** 2 - ((_gy - y) / (r * .8)) ** 2))
    q = np.digitize(S, TONE).astype(np.float32); q = np.clip(q + g * (.45 + .55 * Z + .5 * np.clip(S, 0, 1)) * 5.6 + (g > .12) * .3, 0, 8).astype(np.uint8) + 1; q[~on] = 0; return soften(tidyq(q, 60, 30)), O


def tear(q, k):
    """the cloud ring tears: it thins out from the edges and from holes inside, what is left are drawn-out wisps that curl and drift, pale because the light shines through them"""
    w1, w2 = wavp(94, _gx / 46, _gy / 40 - .5 * k, 32, 32), wavp(97, _gx / 50 + 9, _gy / 44 + .4 * k, 32, 32); X, Y = _gx + 15 * w1 - 26 * k, _gy + 10 * w2 + 6 * k; on = q > 0; dp = np.minimum(cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 3) / 15, 1); n = .66 * wavp(92, X / 34 + 5.3, Y / 8 + 11, 32, 64) + .34 * wavp(93, X / 17, Y / 5, 32, 96)
    n = 1.5 * np.tanh(n / 1.5); e = n + (1.35 - 1.30 * k) * dp - lerp(-1.6, 1.75, k ** .9); m = cv2.medianBlur(((e > 0) & on).astype(np.uint8), 3); c, lab, st_, _ = cv2.connectedComponentsWithStats(m, connectivity=8); m = np.isin(lab, [i for i in range(1, c) if st_[i, cv2.CC_STAT_AREA] >= 30 and st_[i, 2] >= 9]); q = np.int16(q)
    if k > .12: q = np.where(e < .55, np.maximum(q, 4), q); q = np.maximum(q, 1 + int(3.2 * k)); q = np.where((e < .22) & (q < 6), 5, q)
    return np.where(m, np.clip(q, 1, 9), 0).astype(np.uint8)


def ringcloud(st, T, lights=(), come=None, gone=0.0, stop=None):
    """the whole ring: soft shadow on the ground, the cloud that floats over it, split into what stands behind her and what stands before her"""
    L, G = wall(T, stop, come, gone); q, O = puffs(L, list(lights) + G)
    if gone > 0: q = tear(q, gone)
    far = O < FY
    for lay, m in ((st.back, far), (st.front, ~far)):
        for i, c in enumerate(STORM): lay.put((q == i + 1) & m, c)
    F = np.zeros((H, W), np.float32)                                    # the shadow: every bank throws its own oval, they melt together
    for x, y, near, rx, h, up, i, w, gy in L: F = np.maximum(F, 1.12 - ((_gx - x - 2) / (rx * 1.22)) ** 2 - ((_gy - gy - 2) / (rx * .50)) ** 2)
    F = blur(F, 2.2) - 1.25 * gone ** 1.6
    for lv, al in ((.10, 40), (.34, 66), (.62, 92)): st.shadow.a[F > lv] = (14, 9, 30, int(al * (1 - .5 * gone)))


def flare(st, T, lights, loose=False):
    """the clouds of the ring burn up from inside: exactly the billows that stand there at loop time T, as light to be added on top of the loop (layer flash).
    loose: the part does not change its pictures at the same moment as the loop (the burst lands at 222 ms): then the light also fits the next picture of the loop, so that no dark lines stay between the tones"""
    lights = [l for l in lights if l[2] > .05]
    if not lights: return
    L, _ = wall(T % NR); q, O = puffs(L); p, _ = puffs(L, lights); Q = np.int16(STORM); p[st.debris.on()] = 0      # the stones in front stay stones
    if loose: n, _ = puffs(wall((T + 1) % NR)[0]); q = np.where((q > 0) & (n > 0), np.where(p > q, np.minimum(q, n), q), 0)
    for i in range(1, 10):
        for j in range(i + 1, 10):
            m = (q == i) & (p == j)
            if m.any(): st.flash.put(m, np.clip(Q[j - 1] - Q[i - 1], 0, 255))


@lru_cache(None)
def track(v):
    """the crooked path of the current on the ground ring, as one closed line (three versions that take turns: it crackles)"""
    P = []
    for p, _ in [t for t in ringbolt(91, FX, FY, 99, v, 13, 1, .045, .12, 0)]: P += p[:-1]
    return P + [P[0]]


def runs(st, T, power=1.0):
    """arcs that race round the ring on the ground: one whole turn per loop, each of another length, one against the others"""
    P = track(int(T // 2) % 3); n = len(P) - 1
    for j, (a0, ln, w, way) in enumerate(((.02, .20, 2.6, 1), (.40, .11, 2.0, 1), (.70, .15, 2.3, 1), (.22, .08, 1.7, -1), (.86, .07, 1.6, -1))):
        h = (a0 + way * T / NR) % 1.0; i0 = h * n; k = int(ln * n) + 1; Q = [P[int(i0 + m) % n] for m in range(k + 1)]
        if way < 0: Q = Q[::-1]
        w = w * power
        if w > .7: volt(st.ground, [(Q[::-1], 0)] , w, MAGV if way < 0 else VOLT, hot=1 if power > .6 else .4, halo=(.4, 1.3, 2.2), end=.2); x, y = Q[-1 if way > 0 else -1]; st.pool(x, y, 30, (74, 40, 255), .34 * power)


def glimmer(T, power=1.0):
    """three short weak glows per loop inside the cloud, each at another place. They come in the same frames as the bolts of the part `strikes`, so there are never more than three flashes in a second"""
    out = []
    for t0, a, p in ((1, 60, .46), (9, 172, .50), (17, -86, .48)):
        g = (T - t0) % NR
        if g < 4: x, y = spot(a, RC + 4 + 14 * math.cos(math.radians(a)) ** 2); out.append((x, y - (17 if y > FY + 25 else 28), p * power * (.6, 1, .7, .35)[int(g)], 32))
    return out


@lru_cache(None)
def aroots(j): x, y = SPOTS[j]; return Roots(230 + j * 7, x, y, (46, 50, 44, 48, 46, 44)[j], 6, 2.1, r0=4, forks=2, jag=.13, low=.6)


@lru_cache(None)
def awisps(j, burst=False): x, y = SPOTS[j]; M, S = column(CLAWS[j][2], 2, x, y, 40, .9 if not burst else .75); return Wisps(160 + j, M[:1], n=14, power=4.0, cell=40, rise=.4, kick=2.2)


def claw(st, j, g, burst=False):
    """bolt j of the area version, g = frames since its impact. It comes straight out of the sky beyond the picture and is thin at the top"""
    a, r, i, t0 = CLAWS[j]; x, y = SPOTS[j]; lay = st.at(y); sc = .92 if not burst else .74; top = 8
    if g >= 0: aroots(j).crawl(st.ground, g, .42, hold=2)
    if -1 <= g < 7:
        if burst: volt(lay, fork(500 + j * 3, (x + (j % 2 * 2 - 1) * 5, top), (x, y - 2), g + 1, 8, .045, 3, .13, 1.2, .11, 0, 0), (1.6, 6.4, 6.8, 3.8, 2.4, 1.5, 1.0, .6)[g + 1], MAGV if g < 0 else VOLT, cut=(0, 0, 0, .22, .50, .74, 1, 1)[g + 1], hot=(.6, 1, 1, 1, 1, 1, .4, .4)[g + 1], halo=(1, 2, 3.2) if g in (0, 1, 2) else (.6, 1.5, 2.4), prof=TAPER, end=1, side=MAGV)
        else: pillar(lay, i, g, x, y, top, sc, TAPER, .10)
        crown(lay, i, g, x, y, (.9 if y < FY else .6) if not burst else .6)
        if g >= 0: L = (.60, .60, .40, .26, .16, .09, .04)[g] * (1 if not burst else .6); st.pool(x, y, 70, (84, 42, 255), L); st.pool(x, y, 42, (206, 196, 255), L * .8)
    if g >= 0: sparks(st.debris, 940 + j, 8, x, y, g)
    wisp(st.dissipate, awisps(j, burst), g - 3, 4.6, 5); rest = clods(420 + 20 * j, 4, x, y, g, 0, 8)
    if g >= 0: put_stones(st, rest, st.back if y < FY else st.debris)


def lamp(j, g, p=1.0):
    """the light that bolt j lights inside the cloud next to it, g frames after its impact"""
    if not -1 <= g < 6: return (0, 0, 0, 1)
    a = CLAWS[j][0]; x, y = spot(a, RC + 4 + 14 * math.cos(math.radians(a)) ** 2); return (x, y - (34 if y < FY - 30 else 26 if y < FY + 25 else 17), p * (.34, 1.04, .94, .70, .50, .32, .16)[g + 1], 35 if y < FY - 30 else 30 if y < FY + 25 else 29)


def scars(st, upto, fade=0.0, glow=None):
    """the cracked earth under all bolts that have already come down"""
    for j, (a, r, i, t0) in enumerate(CLAWS):
        g = upto - t0
        if g >= 0: aroots(j).crack(st.ground, min(1, .45 + .24 * g), heat=clamp(1 - (g - 1) / 6.5) if glow is None else glow, fade=fade, pit=4.5)


@lru_cache(None)
def ringwisp(): return Wisps(180, [t for t in ringbolt(94, FX, FY, 103, 2, 12, 4, .05, .12, 0) if t[1] == 0], n=14, power=3.6, cell=34, rise=.35, kick=1.0)


def rim(d, k=1.0):
    """the point of the ground ring that lies in front of her (the ring is an oval)"""
    q = 99 * k / math.hypot(d.dx, d.dy / K); return FX + d.dx * q, FY + d.dy * q


def areacast(d, f):
    """1-3 sparks come to the hand she holds up, 4 = the arm comes down: a bolt leaves the palm and strikes the ring in front of her, from there the current races round both ways until the ring is closed. Played again with the burst"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); g = f - 4; c = rim(d); up = 46 if d.name == 'N' else 32 if d.away else 5; e = (c[0] + (6 if d.name == 'S' else 0), c[1] - up); st.mark('charge_end', *e)      # away from the viewer the bolt hits the bank of cloud that stands there, else the ring on the ground
    gather(lay, d, f, 8, 1.6)
    if f < 9: halo(st, d, (8, 12, 16, 20, 28, 26, 20, 14, 8)[f], (.06, .14, .24, .34, .58, .50, .32, .18, .06)[f])
    if 0 <= g:
        shot(lay, d, e, g + 1 if g < 2 else g, f, 1.0, 0, 71); P = track(int(f // 2) % 3); n = len(P) - 1; i0 = min(range(n), key=lambda i: math.dist(P[i], c)); h = (.14, .30, .44, .50, .50)[g]; t = (0, .03, .16, .32, .43)[g]
        for way in (1, -1): Q = ([e] if g < 2 else []) + [P[(i0 + way * m) % n] for m in range(max(int(t * n), int(.05 * n) if g < 2 and d.away else 0), int(h * n) + 1)]; volt(st.ground, [(Q, 0)], (3.0, 3.2, 2.8, 2.4, 1.6)[g], VOLT if way > 0 else MAGV, cut=(0, 0, 0, .1, .45)[g], halo=(.5, 1.5, 2.5), end=.5) if len(Q) > 1 else None
        st.pool(*c, 46, (74, 40, 255), (.50, .42, .28, .15, .06)[g])
    if 3 <= f <= 6: palm(st, lay, d, f, (1, 2, 3, 4)[f - 3])
    return st


def glowring(st, g, L):
    """the light of the burst on the ground: strongest under the closed ring, in crooked steps weaker toward her and outwards"""
    if L <= .02: return
    u, v = _gx - FX, (_gy - FY) / K; a, R = np.arctan2(v, u) / 6.28318, np.hypot(u, v); n = .6 * wavp(95, a * 11, R / 24 - .3 * max(0, g), 11, 16) + .4 * wavp(96, a * 27, R / 11 - .5 * max(0, g), 27, 32); d = R - 100 + 6.5 * n; q = np.where(d < 0, .20 + .80 * np.exp(-(d / 34) ** 2) - .10 * np.clip(1 - R / 40, 0, 1), np.exp(-(d / 26) ** 2)) + .05 * n; q = np.digitize(q, (.16, .30, .46, .64, .84)) / 5.0
    if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
    st.glow += (q * L * 1.15)[..., None] * np.float32((96, 52, 255))


def area(phase, f, d=None):
    if phase == 'cast': return areacast(d, f)
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + RA, FY)
    if phase == 'start':                                                # nothing happens before her arm comes down (frame 4). Then the arc out of her hand runs round the ring both ways (part `cast`) and puffs of cloud jump out of it wherever it has passed
        T = f - 14; c = rim(d); a0 = math.atan2((c[1] - FY) / K, c[0] - FX); st.mark('release_point', *c); way = lambda a: abs((a - a0 + math.pi) % (2 * math.pi) - math.pi) / (2 * math.pi); come = lambda a: clamp((f - .2 - float(np.interp(way(a), (0, .14, .30, .44, .5), (3.6, 4, 5, 6, 7)))) / 5.6)
        if f >= 4: ringcloud(st, T, glimmer(T % NR, clamp((f - 9) / 4)), come)
        runs(st, T % NR, clamp((f - 7) / 5)); return st
    if phase == 'loop': ringcloud(st, f, glimmer(f)); runs(st, f % NR); return st
    if phase == 'strikes':
        scars(st, f)
        for j in sorted(range(6), key=lambda j: SPOTS[j][1]):
            g = f - CLAWS[j][3]
            if g >= -1: claw(st, j, g)
        flare(st, f, [lamp(j, f - CLAWS[j][3]) for j in range(6)]); return st
    if phase == 'burst':                                                # all six once more, and the ring on the ground closes in one white stroke
        g = f - BURST; scars(st, 99); far = _gy < FY; L = (.46, .46, .36, .28, .20, .14, .09, .05, .02, 0)[g] if g >= 0 else .06 * (f + 1)
        if g < 0: runs(st, f, 1.25)
        if g >= -1:
            for j in sorted(range(6), key=lambda j: SPOTS[j][1]): claw(st, j, g, True)
            flare(st, 8 + f, [lamp(j, g, .80) for j in range(6)], True)
        if 0 <= g < 6:
            R = ringbolt(94, FX, FY, 103 + 2.0 * g, g, 12, 4, .05, .12, 6, .15)
            for lay, clip in ((st.back, far), (st.front, ~far)): volt(lay, R, (6.6, 7.2, 4.4, 2.7, 1.6, 1.1)[g], cut=(0, 0, .10, .38, .62, .8)[g], hot=(1, 1, 1, 1, .4, .4)[g], halo=(1, 2.1, 3.4) if g < 3 else (.6, 1.5, 2.4), end=1, clip=clip, side=MAGV)
        if g >= 2: wisp(st.dissipate, ringwisp(), g - 2, 5.2, 6)
        glowring(st, g, L); st.mark('impact_center', FX, FY); return st
    k = (f + .6) / 14.4; ringcloud(st, f, glimmer(f % NR, 1 - clamp(k * 2.4)), None, k, 0); scars(st, 99, clamp((f - 3) / 11), 0)                                # end
    for j, (x, y) in enumerate(SPOTS): put_stones(st, clods(420 + 20 * j, 4, x, y, 99, 0, 8), st.back if y < FY else st.debris, 1 - clamp((f - 5) / 8))
    runs(st, f, 1 - clamp(f / 4)); return st


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area(phase, f, d)


# the walk of the storm in the previews: (u along the cast, v sideways, part, ms when the part starts). The impact comes 50 ms later, 100 ms later for the last one: never more than three flashes in a second
WALK = ((50, -8, 'strike_1', 850), (88, 11, 'strike_2', 1250), (122, -9, 'strike_3', 1650), (156, 2, 'strike_final', 2100))
WALKS = {'S': ((54, -46), (61, 51), (66, -54), (74, 58)), 'SE': ((50, -8), (82, 10), (108, -9), (126, 5)), 'SW': ((50, 8), (82, -10), (108, 9), (126, -5)),      # toward the viewer the cloud has to stay above her head, so the bolts come down left and right of her
         'N': ((98, -14), (112, 26), (128, -28), (142, 6)), 'NE': ((100, -14), (122, 18), (142, -16), (160, 4)), 'NW': ((100, 14), (122, -18), (142, 16), (160, -4))}      # away from the viewer the foot of a bolt lies right above her in the picture: the first one needs so much room that its cracks, its light and the shadow of the cloud stay off her. All four lie within 90 px (on the ground) of their middle
CLOUDWAY = {'S': (52, 64), 'SE': (54, 96), 'SW': (54, 96), 'N': (106, 136), 'E': (76, 140), 'W': (76, 140), 'NE': (110, 152), 'NW': (110, 152)}      # where the cloud starts and where it stops, px along the cast
CLOUDT = (800, 2200)                                                 # ms in which it walks from one to the other
COLD = (2400, 2850, 3300, 3740)                                      # when the cracks of each strike begin to close: the oldest first


def layout(d): return [(*(WALKS[d.name][i] if d.name in WALKS else (u, v)), p, t) for i, (u, v, p, t) in enumerate(WALK)]


VIEW = {'forward': ((330, 370), lambda dn: (round(165 - DIRS[dn][0] * 112), round(212 - DIRS[dn][1] * (138 if DIRS[dn][1] < 0 else 58)))), 'area': ((404, 330), lambda dn: (202, 196))}


def timeline(anim, d):
    if anim == 'area':                                                  # every discharge lies on the frame in which her arm comes down
        t0 = sum(AP['start'][1]); t1 = t0 + 2800; t2 = t1 + sum(AP['burst'][1]); return {'len': t2 + 750, 'moments': [150, 250, 300, t0 + 50, t0 + 450, t0 + 1250, t0 + 2050, t1 + 240, t2 + 350], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (t1, 'cast_area'), (t1 + 445, 'idle')], 'clips': [
            {'part': 'cast', 'at': 0}, {'part': 'start', 'at': 0}, {'part': 'loop', 'at': t0, 'until': t2}, {'part': 'strikes', 'at': t0}, {'part': 'cast', 'at': t1}, {'part': 'burst', 'at': t1}, {'part': 'end', 'at': t2}]}
    at = lambda u, v=0: tuple(round(a - b, 1) for a, b in zip(d.P(u, v), (FX, FY))); u0, u1 = CLOUDWAY[d.name]; sp = (u1 - u0) / (CLOUDT[1] - CLOUDT[0]) * 1000; C = [{'part': 'cast', 'at': 0}, {'part': 'cloud', 'at': 200, 'pos': at(u0)}, {'part': 'cloud_loop', 'at': 800, 'until': 2200, 'pos': at(u0), 'vel': sp}, {'part': 'cloud_loop', 'at': 2200, 'until': 3200, 'pos': at(u1), 'skip': 1400 % 1200}, {'part': 'cloud_end', 'at': 3200, 'pos': at(u1)}]; Q = layout(d)
    for i, (u, v, p, t) in enumerate(Q):
        n = PH[p][0] * 50; c = list(CRACKS)[i]; C += [{'part': p, 'at': t, 'pos': at(u, v)}, {'part': c, 'at': t + n, 'until': COLD[i], 'pos': at(u, v)}, {'part': c + '_end', 'at': COLD[i], 'pos': at(u, v)}]
        if i and d.name != 'S':                                         # the current jumps 42 px along the cast: from the earlier strike that lies that far back
            j = min(range(i), key=lambda j: abs(u - Q[j][0] - 42))
            if abs(u - Q[j][0] - 42) < 12: C.append({'part': 'arc', 'at': t + (100 if i < 3 else 150), 'pos': at(*Q[j][:2])})
    return {'len': 4500, 'moments': [100, 150, 200, 300, 900, 1350, 1750, 2250, 3450], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (2800, 'idle')], 'clips': C}


def meta(anim, d, phase):
    """what the metadata says beyond what the exporter measures itself"""
    oval = lambda r, at='impact_center': {'shape': 'ellipse', 'origin': at, 'radius_x_px': round(r), 'radius_y_px': round(r * K)}
    if anim == 'area':
        hits = [(t0, 'impact', {'strike': j + 1, 'offset_from_feet': [round(x - FX), round(y - FY)]}) for j, (x, y) in enumerate(SPOTS) for t0 in (CLAWS[j][3],)]
        ev = {'cast': [(4, 'release')], 'start': [(4, 'release'), (10, 'full_reach')], 'loop': [], 'strikes': sorted([e for h in hits for e in (h, (h[0], 'first_contact', h[2]), (h[0], 'damage_pulse', h[2]))], key=lambda e: e[0]), 'burst': [(BURST, 'impact'), (BURST, 'first_contact'), (BURST, 'damage_pulse')], 'end': [(14, 'ground_clear')]}[phase]
        return {'events': ev, 'next': {'cast': None, 'start': 'loop', 'loop': 'end', 'strikes': 'burst', 'burst': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval(RA, 'caster_feet'), **({'plays_over': 'loop'} if phase in ('strikes', 'burst') else {}), **({'kiana_animation': 'cast_area', 'note': 'start, burst and cast share one clock: frame 4 is the frame in which her arm comes down'} if phase in ('cast', 'start', 'burst') else {}), **({'loop_sync': {'strikes_start_on_loop_frame': 0, 'burst_starts_on_loop_frame': 8}, 'loop_sync_note': 'the layer flash is the light inside the clouds of the part loop and fits its billows only with these start frames: start strikes together with loop, start burst 2800 ms later'} if phase in ('strikes', 'burst') else {})}
    hit = 1 + (phase == 'strike_final'); base = phase[:-4] if phase.endswith('_end') else phase; i = STRIKES.index(phase) if phase in STRIKES else CRACKS.get(base); reach = PIL[i][3] if i is not None else 0
    m = {'next': {'cast': None, 'cloud': 'cloud_loop', 'cloud_loop': 'cloud_end'}.get(phase, list(CRACKS)[i] if phase in STRIKES else phase + '_end' if phase in CRACKS else None), 'origin': 'caster_feet' if phase == 'cast' else 'target_center' if phase.startswith('cloud') else 'arc_start' if phase == 'arc' else 'impact_center',
         'events': [(2, 'hand_charged'), (3, 'release'), (4, 'cloud_called')] if phase == 'cast' else [(hit, 'impact'), (hit, 'first_contact'), (hit, 'damage_pulse')] if phase in STRIKES else [(11, 'cloud_ready')] if phase == 'cloud' else [(1, 'first_contact')] if phase == 'arc' else [(9, 'ground_clear')] if phase.endswith('_end') and i is not None else [],
         'ground_footprint': oval(reach) if i is not None else None, 'depth': {} if phase in ('cast', 'arc') or phase.startswith('cloud') else {k: 'y_sorted' for k in ('impact', 'debris', 'dissipate', 'front', 'back')}}
    if phase in STRIKES: m['collision'] = {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': round(reach * .5), 'radius_y_px': round(reach * .5 * K), 'active_frames': [hit, hit + 1]}; m['note'] = 'never tilt this part. It comes out of the cloud %d px above the ground point of the cloud' % ZC
    if phase.startswith('cloud'): m['height_above_ground_px'] = ZC
    if phase == 'arc': m['length_px'] = 42
    if phase == 'cast': at = lambda u, v=0: [round(a - b) for a, b in zip(d.P(u, v), (FX, FY))]; m['walk'] = {'cloud_from': at(CLOUDWAY[d.name][0]), 'cloud_to': at(CLOUDWAY[d.name][1]), 'cloud_moves_ms': list(CLOUDT), 'strikes': [{'part': p, 'start_ms': t, 'offset_from_feet': at(u, v)} for u, v, p, t in layout(d)]}; m['note'] = 'walk = where the cloud and the strikes go in this direction. The light inside the cloud fits its outline only with these places. The bolt ends at the anchor charge_end: start the part cloud on frame 4 of this part, with its target_center at the anchor cloud_ground'
    return m
