"""EEE - Boulder. Tier 3. Her hand calls stones out of the ground and hurls them into the sky; a mountain of sandstone comes down, smashes a crater, rolls on over everything (210 px/s, at most 160 px) and bursts into eight big blocks.
Pure earth: no fire, no glow. The rock is one solid body of eight lumps in real 3D: it rolls exactly as far as it travels, in all eight directions, and it breaks into the very lumps it is made of.
The set's example of an independent projectile: rock, shadow, dust, ground marks, landing and break-up are separate layers and parts; the game moves and ends them."""
from dirs import *
from sim import _rockplanes, SANDROCK, noise as _nz, blur as _blur, tidyq as _tidyq
from mats import stroke
from PIL import Image, ImageDraw

ID, NAME, TIER = 'EEE', 'Boulder', 3
N, SPEED, STEP = 15, 210., 10.5                                         # frames in one loop = one full turn; px per second; px per frame
R = SPEED * .05 * N / (2 * math.pi)                                     # 25.07 px: one turn = 2 pi R = 157.5 px of way = 750 ms
AHEAD = 58                                                              # the boulder lands this far in front of her: the crater stays clear of her feet
END = 7                                                                 # loop frame after which it bursts: exactly one full turn (157.5 px) after the landing, so the rock has come back to the pose it landed in
SZ, RUN, ND, NL, NI = 23.0, 8, 8, 14, 18                                # drawn size; frames of roll_start, drop, land, impact
PH = {'cast': (8, 50, False), 'drop': (ND, [50] * 7 + [40], False, 'any'), 'land': (NL, 50, False, 'any'), 'roll_start': (RUN, 50, False), 'roll': (N, 50, True), 'impact': (NI, 50, False), 'rubble': (1, 100, True), 'rubble_end': (10, 50, False), 'crater': (1, 100, True, 'any'), 'crater_end': (10, 60, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((340, 460), lambda dn: (round(170 - DIRS[dn][0] * 125), round(238 - DIRS[dn][1] * (44 if DIRS[dn][1] < 0 else 40))))}

# ------------------------------------------------------------------------------------------------ THE EARTH KIT of the approved Earth spells (engine/spells/E.py), drawn on transparent layers
INKY = (13, 12, 32); _C = math.sqrt(1 - K * K); VIEWM = np.array([[1, 0, 0], [0, K, -_C], [0, _C, K]]); _LT = np.array([-.52, -.62, .59])
EARTHY = [hx(c) for c in ('#1b1129', '#2c1b30', '#442c38', '#654640', '#8d6749', '#b98f5b')]           # what lies under the sand
GRITC = [hx(c) for c in ('#73565a', '#97765c', '#bd9a6b', '#dcc08e', '#f1e2b8')]                       # flying sand: shade -> sunlit
DIRT = [hx(c) for c in ('#5a3c44', '#8a6250', '#b98e62', '#ecd09a')]


def turn(vx, vy, th, base=None):
    """view matrix of a stone that rolls towards (vx, vy) on the ground (screen direction) by the angle th. base = its own resting pose"""
    l = math.hypot(vx, vy / K) + 1e-6; v = np.array([vx / l, vy / K / l, 0]); u = np.array([0, 0, 1.]); c, s_ = math.cos(th), math.sin(th)
    W_ = np.eye(3) + (c - 1) * (np.outer(v, v) + np.outer(u, u)) + s_ * (np.outer(v, u) - np.outer(u, v)); M = VIEWM @ W_; return M if base is None else M @ base


def _speck(m, n):
    """a mask without its specks (fewer than n pixels)"""
    k, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8); small = np.flatnonzero(st[:, 4] < n); return m & ~np.isin(lab, small[small > 0])


def _calm(q, on):
    """no lone pixels: a pixel without two neighbours of its own tone takes the tone round it"""
    q = q.astype(np.uint8); same = np.zeros(q.shape, np.uint8)
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): same += np.roll(np.where(on, q, 99), (a, b), (0, 1)) == q
    return np.where(on & (same < 2), cv2.medianBlur(q, 3), q)


class Massif:
    """rough-hewn rock in real 3D: a union of convex lumps in one depth buffer, every face chipped into smaller facets, strata, black crevices between the lumps.
    The lumps can come apart (place=...) without any change of their surface, so a boulder breaks into exactly the pieces it was made of."""
    def __init__(s, seed, lumps, sub=70, tilt=.22, strata=0.0, freq=5.0):
        r = np.random.default_rng(seed); s.L = []; s.seed = seed; s.strata, s.freq = strata, freq
        for i, (c, rad, n) in enumerate(lumps): N, D = _rockplanes(seed * 31 + i, n, 1.0, 1.0); s.L.append((np.array(c, float), N, D * rad, rad))
        s.ext = 1.45; s.ext1 = 1.25; s.h = 0
        q = r.normal(size=(sub, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; s.S = (q * r.uniform(.55, 1.05, (sub, 1))).astype(np.float32); s.T = (r.normal(0, tilt, (sub, 3))).astype(np.float32); s.ax = np.array([.22, .1, 1.]) / 1.03

    @classmethod
    def lumpy(cls, seed, n=7, core=.80, size=(.48, .62), spread=.42, faces=(13, 11), **k):
        r = np.random.default_rng(seed); L = [((0, 0, 0), core, faces[0])]
        for i in range(n): a = i * 2.4 + r.uniform(-.3, .3); z = 1 - 2 * (i + .5) / n; q = math.sqrt(max(0, 1 - z * z)); L.append((np.array([q * math.cos(a), q * math.sin(a), z]) * spread * r.uniform(.85, 1.15), r.uniform(*size), faces[1]))
        return cls(seed, L, **k)


    def draw(s, cv, x, y, size, R, cols=SANDROCK, which=None, place=None, outline=INKY, ground=None, lift=0.0, crack=0.0, shade=None):
        """x, y = screen centre. ground = screen y of the sand under the centre: everything below the sand is cut off exactly. place(i) -> (R, offset px) for single lumps. lift adds to all tones"""
        if size < 1.6: return None
        I = range(len(s.L)) if which is None else which; m = int(size * (s.ext if which is None else s.ext1)) + 3; x, y = int(round(x)), int(round(y)); x0, y0 = x - m, y - m
        if x0 > W or y0 > H or x0 + 2 * m < 0 or y0 + 2 * m < 0: return None
        yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32); u, v = xx / size, yy / size; Z = np.full(u.shape, -9, np.float32); F = np.full(u.shape, -1, np.int32); J = F.copy(); nrm = []; inv = []
        for j, i in enumerate(I):
            c, N, D, rad = s.L[i]; Ri, o = (R, None) if place is None else place(i); rc = (Ri @ c if which is None or len(I) > 1 else np.zeros(3)) + (0 if o is None else np.array(o) / size); n = N @ Ri.T; uu, vv = u - rc[0], v - rc[1]
            f = np.full(u.shape, 9, np.float32); b = np.full(u.shape, -9, np.float32); fi = np.zeros(u.shape, np.int32); ok = (np.abs(uu) < rad * 1.3) & (np.abs(vv) < rad * 1.3)
            for k in range(len(D)):
                a_, b_, c_ = n[k]; h = D[k] - a_ * uu - b_ * vv
                if c_ > 1e-3: z = h / c_; q = z < f; f[q] = z[q]; fi[q] = k
                elif c_ < -1e-3: b = np.maximum(b, h / c_)
                else: ok &= h >= 0
            on = ok & (f > b); z = f + rc[2]; q = on & (z > Z); Z[q] = z[q]; F[q] = fi[q] + len(nrm); J[q] = j; nrm += list(n); inv.append((Ri, rc, c))
        on = J >= 0
        if ground is not None: on &= (K * Z - _C * v) * size + (ground - y) / _C > 0
        on = cv2.medianBlur(on.astype(np.uint8), 3).astype(bool) & (J >= 0)
        if on.sum() < 4: return None
        P = np.zeros(u.shape + (3,), np.float32); nn = np.array(nrm, np.float32)[np.maximum(F, 0)]
        for j, (Ri, rc, c) in enumerate(inv): q = J == j; P[q] = (np.stack([u[q], v[q], Z[q]], -1) - rc) @ Ri + c
        idx = np.full(u.shape, -1, np.int32); t = np.zeros(u.shape, np.float32); p = P[on]; big = size > 9
        if big:
            S_ = s.S; D_ = 2 * p @ S_.T - (S_ ** 2).sum(1)[None]; k = D_.argmax(1); idx[on] = k; Rv = inv[0][0] if len(inv) == 1 else R; tl = s.T[k] @ Rv.T.astype(np.float32); q = nn[on] + tl; q /= np.linalg.norm(q, axis=1)[:, None]; t[on] = q @ _LT.astype(np.float32)
        else: t[on] = nn[on] @ _LT.astype(np.float32)
        t = .40 + .56 * t + lift
        if s.strata and big:
            w = P @ s.ax; w = w * s.freq + .22 * np.sin(P[..., 0] * 5 + P[..., 1] * 4); b_ = np.floor(w); t += s.strata * (((b_ * .618) % 1) - .5) * 2; t -= np.where(w - b_ < .9 / (size / s.freq + 1) * 1.3, .13, 0)
        if shade is not None: t = t + shade(xx, yy)
        n_ = len(cols); q = np.clip(t * n_, 0, n_ - 1).astype(np.uint8); q = np.where(on, q, 0).astype(np.uint8)
        if size > 6: q = cv2.medianBlur(q, 3)
        key = F * 131 + (idx if big else 0); ul = np.roll(np.roll(key, 1, 0), 1, 1) != key; inn = np.roll(np.roll(on, 1, 0), 1, 1)
        if size > 5: e = on & ul & inn & (q >= n_ // 2) & (np.roll(np.roll(F, 1, 0), 1, 1) != F); e = _speck(e, 4 if size > 9 else 2); q = np.where(e, np.minimum(q + 1, n_ - 1), q)                       # sunlit chipped ridges
        lr = on & ~np.roll(np.roll(on, -1, 0), -1, 1); q = np.where(lr, np.maximum(q.astype(int) - 1, 0), q)
        if size > 7 and len(inv) > 1:                                                                                            # crevices
            cr = np.zeros(on.shape, bool)
            for a_, d_ in ((0, 1), (0, -1), (1, 1), (1, -1)): cr |= on & (np.roll(J, d_, a_) != J) & (np.roll(Z, d_, a_) > Z + .015)
            q = np.where(cr, 0, q); sh = on & ~cr & np.roll(np.roll(cr, 1, 0), 1, 1); q = np.where(sh, np.maximum(q.astype(int) - 1, 0), q)
        if outline is not None: cv.put(cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on & ((yy + y <= ground + 1) if ground is not None else True), outline, x0, y0)
        q = _calm(q, on)
        for i, c in enumerate(cols): cv.put(on & (q == i), c, x0, y0)
        return x0, y0, on


class Billow:
    """heavy dust. Every puff is a ball that flies out, is braked by the air, swells, rolls (its lumps turn with the travel) and is eaten away into crescents. All puffs share one depth buffer, light from the top left"""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.P = []
    def add(s, f, n, x, y, ang=(0, 6.283), speed=(3, 8), size=(7, 14), life=(9, 15), z=(0, 4), up=(0, .6), drag=.80, sq=K, even=False, stagger=0.0, rad=0.0):
        r = s.r; u = lambda a: r.uniform(*a) if isinstance(a, tuple) else float(a)
        for i in range(n):
            a = ang[0] + (i + r.uniform(.15, .85)) / n * (ang[1] - ang[0]) if even else u(ang); v = u(speed); s.P.append(dict(f=f + stagger * r.random(), x=u(x) + math.cos(a) * rad, y=u(y) + math.sin(a) * rad * sq, vx=math.cos(a) * v, vy=math.sin(a) * v * sq, r=u(size), life=u(life), z=u(z), up=u(up), d=drag, ph=r.uniform(0, 6.28), k=int(r.integers(1 << 20)), w=r.uniform(.7, 1.2)))
        return s
    def at(s, p, f):
        k = f - p['f']; d = p['d']; S_ = (1 - d ** k) / (1 - d); t = k / p['life']; g = min(1, .42 + .58 * (1 - (1 - min(1, k / 3.2)) ** 2)) * (1 + .16 * min(1, t)); return p['x'] + p['vx'] * S_, p['y'] + p['vy'] * S_, p['z'] + p['up'] * k * (1 - .25 * t), p['r'] * g, t, S_
    def draw(s, cv, f, cols=GRITC, y0=-99, y1=999, rim=None, lift=0.0, clip=None):
        A = [(q, p) for p in s.P if 0 <= f - p['f'] < p['life'] for q in [s.at(p, f)] if y0 <= q[1] < y1]
        if not A: return
        Z = np.full((H, W), -999, np.float32); T = np.zeros((H, W), np.float32)
        for (x, y, z, r, t, S_), p in A:
            er = max(0, (t - .42) / .58); sg = 1 if p['vx'] >= 0 else -1; roll_ = sg * S_ * math.hypot(p['vx'], p['vy']) / max(4, r) * .75; cy = y - z - r * .55; L = [(0, 0, .84, 0)]
            for j in range(7): a = p['ph'] + j * .8976 + roll_ + .35 * math.sin(j * 7 + p['ph']); q = .60 + .13 * math.sin(j * 3.3 + p['ph']); L.append((math.cos(a) * q * 1.08, math.sin(a) * q * .80, .43 + .15 * math.sin(j * 5 + p['ph'] * 2), .34))
            m = int(r * 1.5) + 2; X0, X1, Y0, Y1 = max(0, int(x) - m), min(W, int(x) + m + 1), max(0, int(cy) - m), min(H, int(cy) + m + 1)
            if X1 <= X0 or Y1 <= Y0: continue
            xx, yy = XX[Y0:Y1, X0:X1] - x, YY[Y0:Y1, X0:X1] - cy; z_ = np.full(xx.shape, -999, np.float32); t_ = np.zeros(xx.shape, np.float32)
            for j, (ax, ay, q, zz) in enumerate(L):
                e_ = min(1, max(0, er * 1.55 - .55 * ((j * .618 + p['ph']) % 1))); rr = r * q * (1 - .55 * e_) * (1 if e_ < 1 else 0); s_ = 1 + .30 * er
                if rr < 1.2: continue
                ddx, ddy = xx - ax * r * s_, (yy - ay * r * s_) / .92; d2 = ddx * ddx + ddy * ddy; o = d2 < rr * rr
                if e_ > 0: o &= np.hypot(ddx - rr * (.75 - .35 * e_), ddy - rr * (.80 - .40 * e_)) > rr * (.25 + .95 * e_)          # each lobe thins into a crescent, open at the lower right
                nz = np.sqrt(np.maximum(0, rr * rr - d2)); h = zz * r + nz; w = o & (h > z_); z_[w] = h[w]; t_[w] = ((-.60 * ddx - .70 * ddy) / rr + .42 * nz / rr)[w]
            o = (z_ > -900) & (yy < (y - cy) + r * .30)
            z_ += y * 1.2; w = o & (z_ > Z[Y0:Y1, X0:X1]); Z[Y0:Y1, X0:X1][w] = z_[w]; T[Y0:Y1, X0:X1][w] = (t_ - .10 * er)[w]
        on = Z > -900
        if clip is not None: on &= clip
        if not on.any(): return
        zz = np.where(on, Z, 0); bl = _blur(zz, 4) / np.maximum(_blur(on.astype(np.float32), 4), .05); ao = np.clip((zz - bl) / 14, -.30, .16); wt = np.maximum(_blur(on.astype(np.float32), 1.7), .05); t = .43 + .46 * _blur(np.where(on, T, 0).astype(np.float32), 1.7) / wt + ao + lift; n = len(cols); q = np.clip(_blur(np.where(on, t, .3).astype(np.float32), .7) * n, 0, n - 1).astype(np.uint8) + 1; q[~on] = 0; q = _tidyq(q, 16, 14); on = q > 0
        if rim is not None: cv.put(cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on, rim)
        for i, c in enumerate(cols): cv.put(q == i + 1, c)


@lru_cache(None)
def _torn(): return _nz(81, 15, 2), _nz(82, 15, 2), _nz(83, 6, 1)


class Jets:
    """earth and sand thrown up by a blow. Every jet is real flight: it keeps pouring out of the ground for `pour` frames with the same speed, so it rises, bends over, tears off at the foot and falls apart"""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.J = []
    def add(s, f, n, x, y, ang=(-2.6, -.5), speed=(8, 16), w=(4, 8), pour=(1.6, 2.8), g=1.3, sq=1.0, rx=8, ry=3, life=(6, 10), drag=.74):
        """ang on screen (-pi/2 = up), rx / ry = size of the hole they come out of. The middle ones are the tallest"""
        r = s.r
        for i in range(n):
            u = (i + r.uniform(.1, .9)) / n; a = lerp(ang[0], ang[1], u); c = 1 - abs(2 * u - 1); v = lerp(speed[0], speed[1], (.30 + .70 * c ** .7) * r.uniform(.62, 1.0)); s.J.append(dict(f=f + r.uniform(0, .7), x=x + math.cos(a) * rx, y=y + r.uniform(-ry, ry), vx=math.cos(a) * v, vy=math.sin(a) * v * sq, w=r.uniform(*w) * (.75 + .45 * c), t=r.uniform(*pour), g=g, d=drag, l=r.uniform(*life), k=r.uniform(0, 6.28)))
        return s
    def draw(s, cv, f, cols=None, y0=-99, y1=999, lift=0):
        """cols = shade, body, light, sunlit edge"""
        cols = cols or DIRT; A = []
        for j in sorted(s.J, key=lambda j: j['y']):
            k = f - j['f'] + .6
            if k <= 0 or k > j['l'] or not y0 <= j['y'] < y1: continue
            P_, W_ = [], []; t_ = min(k, j['t'] + .18 * k); n = 9; fade = (1 - k / j['l']) ** .55; loose = clamp((k - j['t']) / 1.5)
            for i in range(n):
                u = i / (n - 1); e = k - t_ * u; S_ = (1 - j['d'] ** e) / (1 - j['d']); P_.append((j['x'] + j['vx'] * S_, j['y'] + j['vy'] * S_ + .5 * j['g'] * e * e)); q = (u * 3.0) ** .55 if u < .333 else 1 - loose * .95 * ((u - .333) / .667) ** 1.3; W_.append(max(0, j['w'] * fade * min(1, q) * (1 + .20 * math.sin(u * 8 + j['k'])) * (.60 + .40 * min(1, k / 1.5)) * (1 + .35 * u * (1 - loose))))
            A.append((P_, W_, j['vx']))
        if not A: return
        B = np.zeros((H, W), np.uint8); big = max(max(w_) for _, w_, _ in A); n1, n2, n3 = (np.roll(q, -int(f) * v, 0) for q, v in zip(_torn(), (3, 3, 2))); am = min(5.5, 1.0 + big * .50)
        def lay(dst, P_, W_, ox, oy, k, c):                                                                       # one tapered body, as overlapping discs
            for (a, b), (a2, b2), w, w2 in zip(P_[:-1], P_[1:], W_[:-1], W_[1:]):
                m = max(1, int(math.hypot(a2 - a, b2 - b) / 1.6))
                for j in range(m):
                    u = j / m; q = lerp(w, w2, u); rr = q * k
                    if rr >= .5: cv2.circle(dst, (int(round((lerp(a, a2, u) + ox * q) * 8)), int(round((lerp(b, b2, u) + oy * q) * 8))), int(rr * 8), c, -1, cv2.LINE_8, 3)
        for ox, oy, k, c in ((.10, .12, 1.10, 1), (-.16, -.16, .84, 2), (-.36, -.34, .52, 3)):                      # all jets share one body: shade under body under light, so they read as one torn sheet of earth
            for P_, W_, v in A: lay(B, P_, W_, ox, oy, k, c)
        for P_, W_, v in A: lay(B, P_[:5], W_[:5], -.60, -.48, .24, 4)
        B = cv2.remap(B, (XX + n1 * am + n3 * am * .35).astype(np.float32), (YY + n2 * am).astype(np.float32), cv2.INTER_NEAREST, borderValue=0); B = cv2.medianBlur(B, 3)
        for i, c in enumerate(cols): cv.put(B == i + 1, c)


class Rift:
    """cracks that RUN through the sand: thick to thin, forked, with one lit edge. Built once, drawn up to p (0..1)"""
    def __init__(s, seed, x, y, n, r0, r1, w=3.2, kink=.34, arc=(0, 6.283), sq=K, fork=.7, step=8, skip=None, uneven=.5):
        r = np.random.default_rng(seed); s.S = []
        for i in range(n):
            a = arc[0] + (i + .5 + r.uniform(-.32, .32)) / n * (arc[1] - arc[0]); L = (r1 - r0) * r.uniform(1 - uneven, 1.05); s._go(r, x, y, a, r0, L, w * r.uniform(.7, 1.1), kink, sq, step, 0.0, 1.0, fork, 2, skip)
    def _go(s, r, x, y, a, r0, L, w, kink, sq, step, t0, t1, fork, depth, skip):
        n = max(2, int(L / step)); px, py = x + math.cos(a) * r0, y + math.sin(a) * r0 * sq; P_ = [(px, py)]; b = a; kids = []
        for k in range(n):
            b = a + (b - a) * .55 + r.normal(0, kink); l = step * r.uniform(.6, 1.4); px += math.cos(b) * l; py += math.sin(b) * l * sq; P_.append((px, py))
            if depth and r.random() < fork * .34 and 0 < k < n - 1: kids.append((k + 1, b + r.choice((-1, 1)) * r.uniform(.55, 1.0)))
        if skip and any(skip(*p) for p in P_[1:]): P_ = P_[:max(1, [i for i, p in enumerate(P_) if i and skip(*p)][0])]
        if len(P_) > 1: s.S.append((P_, w, t0, t1))
        for k, c in kids:
            if k < len(P_): q = P_[k]; u = k / n; s._go(r, q[0], q[1], c, 0, L * (1 - u) * r.uniform(.4, .75), w * (1 - u) * .75, kink, sq, step, t0 + (t1 - t0) * u, t1, fork * .5, depth - 1, skip)
    def draw(s, cv, p, wide=1.0, col=None, under=None):
        """p 0..1 = how far it has run. under = False where the cracks stay hidden (the hole itself)"""
        if p <= 0 or wide <= .05: return
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
        for P_, w, t0, t1 in s.S:
            u = (p - t0) / max(.05, t1 - t0); n = len(P_) - 1
            if u <= 0: continue
            m = min(1, u) * n
            for i in range(int(math.ceil(m))): a, b = P_[i], P_[i + 1]; f = min(1, m - i); b = (lerp(a[0], b[0], f), lerp(a[1], b[1], f)); ww = w * wide * (1 - i / (n + .6)) ** .8 * min(1, .4 + .6 * (m - i) / 2); d.line([a, b], fill=255, width=max(1, int(round(ww))))
        q = np.array(im) > 0
        if under is not None: q &= under
        lit_ = np.roll(np.roll(q, 1, 0), 1, 1) & ~q; cv.put(_speck(lit_ if under is None else lit_ & under, 4), EARTHY[4]); cv.put(q, col or EARTHY[0]); t = q & ~np.roll(q, 1, 0) & np.roll(q, -1, 0) & np.roll(np.roll(q, -1, 0), -1, 0); cv.put(t, EARTHY[2])


TITAN = Massif.lumpy(40, n=7, core=.78, size=(.48, .64), spread=.55, faces=(12, 9), sub=26, tilt=.10, strata=.05, freq=2.2)
PEBS = [Massif(300 + i, [((0, 0, 0), 1.0, 9)], sub=9, tilt=.10) for i in range(8)]
for _i, _m in enumerate(PEBS): _n, _d = _rockplanes(40 + _i, (7, 8, 9, 7)[_i % 4], (.74, .9, .8, .68)[_i % 4], (1.22, 1.0, 1.3, 1.1)[_i % 4]); _m.L = [(np.zeros(3), _n, _d, 1.35)]          # angular, not round


# ------------------------------------------------------------------------------------------------ the rock
def rock(st, d, a, z=0.0, squash=0.0):
    """the boulder, its contact point at (FX, FY), z px above the ground, turned by the angle a along d"""
    cy = FY - R * _C - z + squash; TITAN.draw(st.projectile, FX, cy, SZ, d.spin(a), ground=FY + 7 if z < 4 else None); x = FX + 5 + z * .05
    st.mark('projectile_ground', FX, FY); st.mark('projectile_center', FX, cy); st.mark('ground_contact', FX, FY); st.mark('shadow_center', x, FY + 2); shadow(st, x, FY + 2, 27 * (1 - .62 * min(1, z / 204)), z)


def shadow(st, x, y, rx, z=0.0):
    """two flat steps: the wide one shows from the beginning, its dark core grows while the rock comes down"""
    st.shade(x, y, rx, rx * .54, .24); q = rx - 3.5 - z * .05
    if q > 3: l = st.shadow; l.a[l._ell(x, y, q, q * .52)] = (14, 9, 26, 112)


def angle(T): return 2 * math.pi * ((T + RUN) % N) / N


def hop(T):
    """height of the rock over the ground: one heavy hop and a short one per turn; it comes down hard at T = 0 and T = 9"""
    if T < 0: s = (T + RUN) / RUN; return 3.2 * 4 * s * (1 - s)
    t = T % N; return 6.5 * 4 * (t / 9) * (1 - t / 9) if t < 9 else 2.6 * 4 * ((t - 9) / 6) * (1 - (t - 9) / 6)


# ------------------------------------------------------------------------------------------------ what it tears up while it rolls
def _puffs():
    """one loop of dust: (birth frame, u, v, speed back, speed aside, size, life, lift, look). Thick where it comes down, thin while it flies"""
    r = np.random.default_rng(77); out = []
    for i, b in enumerate((0, 0, 0, 0, .5, .5, 1, 1.5, 2, 2.5, 3, 4, 4.5, 5, 6, 7, 7.5, 8, 9, 9, 9, 9, 9.5, 10, 10.5, 11, 12, 12.5, 13, 14, 14.5)):
        hard = b < 1 or 9 <= b < 10; sd = 1 if i % 2 else -1; out.append((b, r.uniform(-14, 2) if hard else r.uniform(-16, -8), sd * (r.uniform(13, 19) if hard else r.uniform(5, 15)), r.uniform(-1, 1.5), sd * (r.uniform(2.2, 4.2) if hard else r.uniform(.6, 1.8)), r.uniform(9, 12) if hard else r.uniform(6.5, 9.5), r.uniform(6, 7.9), r.uniform(.3, 1.3), r.uniform(0, 6.28)))
    return out


def _stones():
    r = np.random.default_rng(78); return [(b, r.uniform(-14, 0), (1 if i % 2 else -1) * r.uniform(7, 18), r.uniform(-3.5, 2.5), (1 if i % 2 else -1) * r.uniform(.4, 2.2), r.uniform(4.0, 7.2), r.uniform(1.9, 3.6), i) for i, b in enumerate((0, 0, .5, 1, 3, 5, 9, 9, 9.5, 10, 12))]


PUFFS, STONES = _puffs(), _stones()


def alive(ev, T, life, rel, stop=None):
    """ages of an event that comes back every loop: born at ev, ev + N, ... but not before rel and not after stop"""
    return [T - b for b in (ev + k * N for k in range(-3, 4)) if 0 <= T - b < life and b >= rel and (stop is None or b < stop)]


def back_to(T, a, stop): return a if stop is None else a - (T - END)           # how many frames the ground has run back under the rock since then (after the hit it stands still)


def dust(d, T, rel=-99, stop=None, near=None):
    """the dust of the trail in the rock's own frame: it stays where it was born, so it falls back by STEP px per frame"""
    B = Billow(1)
    for b, u, v, vu, vv, size, life, up, ph in PUFFS:
        for a in alive(b, T, life, rel, stop): x, y = d.P(u - STEP * back_to(T, a, stop), v); B.P.append(dict(f=-a, x=x, y=y, vx=d.dx * vu + d.ax * vv, vy=d.dy * vu + d.ay * vv, r=size, life=life, z=1.0, up=up, d=.80, ph=ph, k=0, w=1.0))
    if near is not None: B.P = [p for p in B.P if (B.at(p, 0)[1] >= FY - 1) == near]
    return B


def pebbles(st, d, T, rel=-99, stop=None):
    """crumbs that are kicked up behind it, fall on true arcs and stay behind"""
    items = []
    for b, u, v, vu, vv, vz, size, i in STONES:
        for a in alive(b, T, 8, rel, stop):
            t = min(a, 2 * vz / 1.5); z = max(0, vz * t - .75 * t * t); x, y = d.P(u + vu * t - STEP * back_to(T, a, stop), v + vv * t); s = size * (1 if a < 6 else (8 - a) / 2)
            if s > 1.6: items.append((y, x, z, s, i, t))
    for y, x, z, s, i, t in sorted(items):
        if s > 2.3: st.shade(x + 1, y + 1, s * 1.1, s * .5)
        pebble(st.trail if y < FY else st.front, x, y - z, s, i, t * .7)


def pebble(lay, x, y, s, i, th):
    if s < 2.3: x, y = round(x), round(y); lay.px(x - 1, y - 3, SANDROCK[1], 4, 3); lay.px(x - 1, y - 3, SANDROCK[4], 2, 1); lay.px(x, y - 3, SANDROCK[3], 2, 2); lay.px(x - 1, y - 3, SANDROCK[5], 1 + (i & 1), 1); return
    PEBS[i % 8].draw(lay, x, y - s * .6, s, turn(1, .3, th + i), outline=INKY if s > 3 else SANDROCK[0])


def furrow(st, d, T, start=None, close=0.0):
    """the torn ground line: dark earth with a thrown-up edge on either side, widest where the rock came down. It lies still on the ground, so in the rock's frame it runs back"""
    u, v = d.field(); w = u + STEP * T; per = STEP * N; p = (w % per) / STEP                             # p = the loop time at which the rock was over this spot
    hit = np.exp(-(np.minimum(p, N - p) / 1.5) ** 2) + .8 * np.exp(-((p - 9) / 1.3) ** 2); n1 = wavp(21, w / per * 15, v / 9, 15, 32); n2 = wavp(22, w / per * 30, v / 5 + 7, 30, 32)
    far = np.clip((u + 78) / 46, 0, 1) * (1 if start is None else np.clip((w - start) / 6, 0, 1)); open_ = np.clip((3 - u) / 5, 0, 1) * far; half = (3.4 + 8.0 * hit + 1.7 * n1) * open_ * (1 - close); e = np.abs(v + 1.6 * n1)
    up = np.where(v > 0, 1, -1) * (d.ax * .62 + d.ay * .74); lip = (e < half + 2.6 + 1.3 * n2) & (half > 1.8); cut = (e < half) & (half > 1.4); deep = (e < half * .55 + .4 * n2) & (half > 3.2)
    put = lambda m, c, k=9: st.ground.put(_speck(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), k), c); put(lip & ~cut & (up < 0), EARTHY[5]); put(lip & ~cut & (up >= 0), EARTHY[3]); put(cut, EARTHY[3]); put(deep, EARTHY[2]); put(deep & (np.roll(np.roll(deep, 3, 0), 2, 1) == 0), EARTHY[1])


def roll(st, d, T, rel=-99):
    furrow(st, d, T, None if rel < -50 else STEP * -RUN - 4); rock(st, d, angle(T), hop(T), squash=1.0 if T >= 0 and T % N in (0, 9) else 0); pebbles(st, d, T, rel)
    dust(d, T, rel, near=False).draw(st.trail, 0); dust(d, T, rel, near=True).draw(st.front, 0); return st


# ------------------------------------------------------------------------------------------------ the landing
HOLE = 27.0


@lru_cache(None)
def _cracks(): return Rift(61, FX, FY + 1, 9, 22, 60, w=3.2, uneven=.5, step=6), Rift(63, FX, FY + 1, 6, 20, 44, w=2.2, uneven=.5, step=5)


def crater(st, grow=1.0, crack=1.0, fill=0.0, fade=1.0):
    """the hole: dark wall on the side of the light, lit wall opposite, a ring of broken clods round it, cracks that run out over the ground. fill 0..1 = it silts up"""
    rho, th = polar(FX, FY + 1, K); r = np.random.default_rng(12); q = r.uniform(0, 6.28, 4); rag = 1 + .10 * np.sin(3 * th + q[0]) + .07 * np.sin(5 * th + q[1]) + .05 * np.sin(9 * th + q[2]); Rr = HOLE * grow * (1 - .5 * fill); u = rho / (Rr * rag); G = st.ground
    for c in _cracks(): c.draw(G, crack, 1 - fill, under=u > 1.0)
    if Rr > 5:
        F = np.zeros((H, W), np.float32)
        for i in range(27):                                            # clods on the rim: uneven, in heaps, with gaps
            a = i / 27 * 6.283 + r.uniform(-.12, .12); s = (2.6 + 3.4 * r.random() ** 1.4) * (1 + .35 * math.sin(2 * a + 1)) * (1 - fill) * min(1, grow * 1.2); k = Rr * (1.06 + r.uniform(-.02, .20)) * (1 + .10 * math.sin(3 * a + q[0]) + .07 * math.sin(5 * a + q[1]) + .05 * math.sin(9 * a + q[2]))
            if s > 1.2: x, y = ground(FX, FY + 1, k, a); F = np.maximum(F, blob(x, y - s * .35, s * 1.25, s, .9))
        cloud(G, F, EARTHY[2:], cut=.16, rim=EARTHY[1], speck=6, soft=.6); inn = u < 1; dx, dy = (XX - FX) / Rr, (YY - FY - 1) / K / Rr
        t = 1.15 + (dx * .62 + dy * .74) * (1.5 + .5 * u) + .25 * _nz(64, 7, 2); z = cv2.medianBlur(np.clip(np.round(t), 0, 3).astype(np.uint8), 5)
        for i, c in enumerate(EARTHY[:4]): G.put(inn & (z == i), c)
    if fade < 1: G.a[..., 3] = (G.a[..., 3] * fade).astype(np.uint8)


def _flight(D, z0, vz, g):
    """a thrown block: three hops and a short roll, and the speed with which it must leave to come to rest exactly D px away. -> f(age) = (way in px, height), time of the first landing, speed"""
    t1 = (vz + math.sqrt(vz * vz + 2 * g * z0)) / g; v2 = .34 * (g * t1 - vz); t2 = 2 * v2 / g; v3 = .30 * v2; t3 = 2 * v3 / g; V = D / (t1 + .5 * t2 + .27 * t3 + .40)
    def at(a):
        if a < t1: return V * a, max(0, z0 + vz * a - g * a * a / 2)
        a -= t1; w = V * t1
        if a < t2: return w + .5 * V * a, max(0, v2 * a - g * a * a / 2)
        a -= t2; w += .5 * V * t2
        if a < t3: return w + .27 * V * a, max(0, v3 * a - g * a * a / 2)
        return w + .27 * V * t3 + V * .40 * (1 - .52 ** (a - t3)), 0.0
    return at, t1, V


def _thrown():
    """stones that the landing throws out: (angle on the ground, way, height, size, number)"""
    r = np.random.default_rng(91); return [(i * 2.4 + r.uniform(-.35, .35), r.uniform(10, 46), r.uniform(5, 13), r.uniform(4.4, 6.4) if i % 5 == 0 else r.uniform(1.8, 4.0), i, r.uniform(6, 24), r.uniform(0, 1.8)) for i in range(16)]


THROWN = _thrown()


def thrown(st, age, lay, sink=0.0):
    items = []
    for a, D, vz, s, i, r0, b in THROWN:
        at, t1, V = _flight(D + 22 - r0, 3, vz, 1.9); t = age - b
        if t >= 0: w, z = at(t); x, y = ground(FX, FY + 1, r0 + w, a); items.append((y, x, z, s * (1 - sink * (.8 + .4 * (i % 3))), i, min(t, t1) * .55))
    for y, x, z, s, i, th in sorted(items):
        if s >= 2.3: st.shade(x + s * .4, y + s * .2, s * 1.15 * (1 - min(.4, z / 90)), s * .55)
        if s >= 1.2: pebble(lay, x, y - z, s, i, th)


@lru_cache(None)
def _landing():
    D, J = Billow(301), Jets(302); X, G = FX, FY + 1
    D.add(0, 11, X, G, ang=(.15, 2.99), speed=(7, 12), size=(6, 9.5), life=(6.5, 10.5), even=True, drag=.79, rad=24); D.add(0, 9, X, G, ang=(3.3, 6.1), speed=(6, 10), size=(6, 9), life=(6, 10), even=True, drag=.78, rad=24)
    D.add(1, 8, X, G, ang=(0, 6.283), speed=(3, 6), size=(5, 8), life=(6, 9.5), even=True, drag=.80, rad=27, up=(.5, 1.4)); D.add(2, 5, X, G - 2, ang=(0, 6.283), speed=(1, 4), size=(5, 7.5), life=(5, 8), even=True, drag=.8, rad=16, up=(.8, 1.8))
    for sg in (-1, 1): J.add(0, 6, X + 15 * sg, G + 2, ang=((-2.9, -1.95) if sg < 0 else (-1.19, -.24)), speed=(8, 18), w=(2.8, 4.8), rx=7, g=1.1, life=(4.5, 7), drag=.76, pour=(1.6, 2.6))
    J.add(0, 5, X, G - 9, ang=(-2.2, -.94), speed=(8, 19), w=(2.4, 4.2), rx=10, g=1.1, life=(4.5, 7), drag=.76, pour=(1.4, 2.4)); return D, J


def land(st, f):
    st.mark('projectile_ground', FX, FY); st.mark('impact_center', FX, FY); D, J = _landing(); crater(st, (.72, .95, 1.06, 1.0)[min(f, 3)], (.35, .65, .9, 1)[min(f, 3)])
    D.draw(st.back, f + .6, y1=FY - 2); J.draw(st.back, f + .4, y1=FY - 2); thrown(st, f + .5, st.debris); J.draw(st.front, f + .4, y0=FY - 2); D.draw(st.front, f + .6, y0=FY - 2); return st


DROP = (204, 191, 173, 149, 119, 85, 45, 0)                             # height per frame: it gets faster and faster


def drop(st, f):
    """it comes straight down. f = 7: contact"""
    z = DROP[f]; top = FY - R * _C - z - 8; L = (0, 22, 34, 46, 58, 70, 78, 0)[f]
    if L:                                                              # the air it tears down with it: sand falling behind the rock
        for o, w, l in ((-17, 4, .60), (-6, 7, 1.0), (7, 6, .82), (17, 4, .55)): stroke(st.trail, [(FX + o, top), (FX + o, top - L * l * .5), (FX + o * .92, top - L * l)], [w, w * .7, 0], GRITC[2]); stroke(st.trail, [(FX + o - 1, top), (FX + o - 1, top - L * l * .7)], [w * .42, 0], GRITC[4])
    rock(st, Dir('E'), -.95 * (1 - f / (ND - 1)), z, squash=1.0 if f == ND - 1 else 0)
    if f == ND - 1: crater(st, .55, .18); _landing()[0].draw(st.front, .25, y0=FY - 2)
    return st


# ------------------------------------------------------------------------------------------------ the break-up
ENDS = ((16, 2), (72, -14), (48, -44), (54, 38), (10, -56), (16, 52), (98, 12), (-22, 20))     # where the eight blocks come to rest: (px along the way, px aside). The first one is the heart


@lru_cache(None)
def _blocks(dn):
    """every lump starts exactly where it sat in the rock, flies to the resting place that lies in its own direction, bounces twice and lies still"""
    from scipy.optimize import linear_sum_assignment
    d = Dir(dn); M = d.spin(angle(END)); B = VIEWM.T @ M; r = np.random.default_rng(15); cy = FY - R * _C; O = [M @ c * SZ for c, *_ in TITAN.L]; F_ = [B @ c for c, *_ in TITAN.L]; E_ = [d.P(*e) for e in ENDS]
    A = np.array([math.atan2(w[1], w[0]) for w in F_[1:]]); Q = np.array([math.atan2((y - FY) / K, x - FX) for x, y in E_[1:]]); i, j = linear_sum_assignment(1 - np.cos(A[:, None] - Q[None])); to = {a + 1: b + 1 for a, b in zip(i, j)}; to[0] = 0; out = []
    for a, (c, N_, D_, rad) in enumerate(TITAN.L):
        sz = rad * SZ * .90; x0, y0 = FX + O[a][0], FY + F_[a][1] * SZ * K; z0 = max(0, y0 - sz * .55 - cy - O[a][1]); x1, y1 = E_[to[a]]; far = math.hypot(x1 - x0, y1 - y0) + 1e-3; at, t1, V = _flight(far, z0, r.uniform(5.0, 9.5) if a else 2.0, 2.3); out.append(dict(i=a, p0=(x0, y0), p1=(x1, y1), far=far, at=at, t1=t1, sz=sz, base=B, w=min(.62, max(.30, V / sz * .95)) if a else .10))
    return out


def blocks(st, d, age, sink=None):
    items = []
    for b in _blocks(d.name):
        w, z = b['at'](age); s = min(1, w / b['far']); th = min(age, b['t1']) * b['w'] + (max(0, w - b['at'](b['t1'])[0]) / b['sz'] * .8 if age > b['t1'] else 0); items.append((lerp(b['p0'][1], b['p1'][1], s), lerp(b['p0'][0], b['p1'][0], s), z, b, th))
    items.sort(key=lambda q: q[0])
    for n, (y, x, z, b, th) in enumerate(items):
        sz = b['sz'] * (1 + .11 * max(0, 1 - age / 2)); dx, dy = b['p1'][0] - b['p0'][0], b['p1'][1] - b['p0'][1]; k = 1 - min(.45, z / 110); dn = 0
        if sink is not None:
            dn = clamp((sink - (n % 4) * .11) / .62) * sz * 1.9; k *= max(0, 1 - dn / (sz * 1.8))
            if dn >= sz * 1.75: continue
        st.shade(x + sz * .40, y + sz * .20, sz * 1.15 * k, sz * .56 * k); TITAN.draw(st.debris, x, y - z - sz * .55 + dn, sz / TITAN.L[b['i']][3], turn(dx, dy + 1e-3, th, b['base']), which=[b['i']], ground=y + sz * .32 if z < 3 else None)
    return items


@lru_cache(None)
def _burst(dn):
    d = Dir(dn); D, J = Billow(311), Jets(312); g = math.atan2(d.dy / K, d.dx); X, G = FX, FY
    D.add(0, 12, X + d.dx * 4, G + d.dy * 4, ang=(g - 1.5, g + 1.5), speed=(7, 13), size=(6, 10), life=(6.5, 10.5), even=True, drag=.80, rad=18); D.add(0, 7, X, G, ang=(g + 1.7, g + 4.58), speed=(3, 6), size=(5.5, 8), life=(5, 8), even=True, drag=.77, rad=18)
    D.add(1, 7, X + d.dx * 10, G + d.dy * 10, ang=(g - 1.2, g + 1.2), speed=(5, 10), size=(6, 9), life=(5, 8.5), even=True, drag=.82, rad=8, z=(6, 22), up=(.4, 1.4))
    for i, o in enumerate((2, 3.5, 5)): D.add(o, 3, X + d.dx * 21 * (i + 1), G + d.dy * 21 * (i + 1), ang=(g - 2, g + 2), speed=(2, 5), size=(4.5, 7), life=(4.5, 7), even=True, drag=.80, rad=8)
    c = -math.pi / 2 + .62 * d.dx; J.add(0, 7, X + d.dx * 8, G + d.dy * 6, ang=(c - .95, c + .95), speed=(8, 19), w=(2.6, 4.6), rx=12, g=1.2, life=(4.5, 7), drag=.77, pour=(1.4, 2.4)); return D, J


def _chips():
    r = np.random.default_rng(95); return [(r.uniform(4, 96) if i % 4 else -r.uniform(4, 30), (1 if i % 2 else -1) * r.uniform(4, 56), r.uniform(6, 12), r.uniform(1.8, 3.8) if i % 4 else r.uniform(3.8, 5.2), i) for i in range(13)]


CHIPS = _chips()


def chips(st, d, age, sink=0.0):
    items = []
    for u, v, vz, s, i in CHIPS:
        D = math.hypot(u, v); at, t1, V = _flight(D, 14, vz, 1.8); t = age - (i % 3) * .3
        if t >= 0: w, z = at(t); x, y = d.P(u * w / D, v * w / D); items.append((y, x, z, s * (1 - sink), i, min(t, t1) * .6))
    for y, x, z, s, i, th in sorted(items):
        if s >= 2.3: st.shade(x + s * .4, y + s * .2, s * 1.1 * (1 - min(.4, z / 90)), s * .5)
        if s >= 1.2: pebble(st.debris, x, y - z, s, i, th)


def burst(st, d, f):
    st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY); D, J = _burst(d.name); furrow(st, d, END, close=clamp((f - 4) / 11))
    if f < 8: dust(d, END + f, stop=END + .01, near=False).draw(st.back, 0)
    D.draw(st.back, f + .5, y1=FY - 1); J.draw(st.back, f + .3, y1=FY - 1); chips(st, d, f); blocks(st, d, f)
    if f < 8: dust(d, END + f, stop=END + .01, near=True).draw(st.dissipate, 0)
    J.draw(st.dissipate, f + .3, y0=FY - 1); D.draw(st.dissipate, f + .5, y0=FY - 1); return st


def rubble(st, d, k=None):
    st.mark('impact_center', FX, FY); chips(st, d, 60, 0 if k is None else clamp(k * 1.3)); items = blocks(st, d, 60, k)
    if k:                                                              # they sink back into the ground in a collar of dust
        B = Billow(7)
        for n, (y, x, z, b, th) in enumerate(items): B.add(1 + (n % 4) * 1.1, 4, x, y + 2, ang=(0, 6.283), speed=(1, 2.4), size=(3.6, 5.4), life=(3.5, 5.2), even=True, drag=.8, rad=b['sz'] * .7, up=(.2, .6))
        B.draw(st.dissipate, k * 10)
    return st


# ------------------------------------------------------------------------------------------------ the cast: everything comes out of her hand, nothing out of the ground
AMB = [hx(c) for c in ('#4a2a24', '#9c5f22', '#dd9c2e', '#ffd567', '#fff6cf')]                          # the force of the earth: gold like her sigil


def lasso(d, f):
    """the way from her hand up to the under side of the falling boulder; it bows out to the side of the hand, so it never crosses her face"""
    hx_, hy_ = d.hand; sg = 1 if hx_ >= FX else -1; z = DROP[clamp(f - 3, 0, 7)]; x2, y2 = FX + AHEAD * d.dx, FY + AHEAD * d.dy - z - 5; x1 = (max if sg > 0 else min)(hx_, x2) + sg * (30 if abs(d.dx) < .1 else 9); y1 = lerp(hy_, y2, .46)
    return lambda q: ((1 - q) ** 2 * hx_ + 2 * q * (1 - q) * x1 + q * q * x2, (1 - q) ** 2 * hy_ + 2 * q * (1 - q) * y1 + q * q * y2)


def cast(st, d, f):
    """sand and gold are drawn out of the air into her open hand and harden to stones; on the throw a twisting rope of gold, sand and stones bursts out of the hand, catches the boulder in the sky and pulls it down"""
    hx_, hy_ = d.hand; st.mark('caster_feet', FX, FY); st.mark('emission', hx_, hy_); side = st.cast_back if d.away else st.cast; sg = 1 if hx_ >= FX else -1; cx, cy = hx_ + sg * (2 if d.away else 5), hy_ - (2 if d.away else 0); r = np.random.default_rng(4)
    if f < 3:
        cx += sg * (3 if d.near else 0)
        for i in range(26):                                            # threads of sand and gold run into the hand
            a, r0, o = i * 2.4 + r.uniform(-.3, .3), r.uniform(17, 33), -1.8 + 3.8 * i / 26; t = (f - o) / 2.5
            if not 0 <= t < 1 or math.cos(a) * sg < -.40 or math.sin(a) > .72: continue
            p = lambda q: (cx + math.cos(a + 1.5 * q) * (r0 * (1 - q) ** 1.2 + 2), cy + math.sin(a + 1.5 * q) * (r0 * (1 - q) ** 1.2 + 2) * .85); w = 2 if i % 3 else 1; side.line([p(max(0, t - z)) for z in (.30, .15, 0)], AMB[2 if t < .55 else 3], 1); side.px(*p(t), AMB[3 if t < .6 else 4] if i % 2 else GRITC[4], 2)
        for i in range(5):                                             # they harden to stones that circle the hand closer and closer
            t = (f + .9 - i * .28) / 2.2
            if t <= 0: continue
            a = i * 1.2566 + f * 1.1; rr = lerp(15, 6.5, clamp(t)); PEBS[i].draw(side, cx + math.cos(a) * rr + sg * 1.5, cy + math.sin(a) * rr * .78, 1.6 + 2.6 * clamp(t) + .5 * (i % 2), turn(1, .2, .7 * f + i))
        k = (2.0, 3.4, 5.2)[f]; side.disc(cx, cy, k, k, AMB[2]); side.disc(cx, cy, k * .72, k * .72, AMB[3]); side.disc(cx, cy, k * .42, k * .42, AMB[4]); st.pool(cx, cy, 10 + 5 * f, (255, 190, 80), .16 + .10 * f)
        return st
    way = lasso(d, f); e = f - 3; head = (.46, .86, 1, 1, 1)[e]; tail = (0, 0, 0, .34, .74)[e]; thick = (1, 1.12, 1, .78, .46)[e]
    n = 34; Q = [lerp(tail, head, j / (n - 1)) for j in range(n)]; V = [way(q) for q in Q]; T = [np.subtract(V[min(n - 1, j + 1)], V[max(0, j - 1)]) for j in range(n)]; T = [t / (np.hypot(*t) + 1e-6) for t in T]
    env = [min(1, (j + (1.2 if tail == 0 else .2)) / 7) * (min(1, (n - 1 - j) / 5 + .30) if head < 1 else min(1, (n - 1 - j + .3) / (3 if tail == 0 else 7))) for j in range(n)]; open_ = [(1.2 + 5.4 * min(1, q * 2.4)) * thick * (min(1, (n - 1 - j) / 8 + .15) if head < 1 else 1) for j, q in enumerate(Q)]; L = []
    for i, (w, A) in enumerate(((7.5, AMB), (6.0, None), (5.0, AMB))):  # three strands wind round each other: gold, sand, gold
        ph = [2 * math.pi * (q * 2.0 - f * .31 + i / 3) for q in Q]; P = [(x - t[1] * o * math.sin(p), y + t[0] * o * math.sin(p)) for (x, y), t, o, p in zip(V, T, open_, ph)]; L.append((i, P, [w * thick * v * (1 + .20 * math.cos(p)) for v, p in zip(env, ph)], A))
    for i, P, w, A in L: stroke(side, P, [v + 2.2 if v > .8 else v for v in w], AMB[0] if A else EARTHY[2])
    for i, P, w, A in (L[1], L[0], L[2]):
        C = (A[1], A[2], A[3], A[4]) if A else (GRITC[0], GRITC[2], GRITC[3], GRITC[4]); hot = 1 if e < 3 else 0
        stroke(side, P, w, C[hot]); stroke(side, [(x - .7, y - .5) for x, y in P], [v * .62 for v in w], C[1 + hot]); stroke(side, [(x - 1, y - .7) for x, y in P], [v * .28 for v in w], C[2 + hot] if e < 4 else C[2])
    for i in range(7):                                                 # the stones run up the rope and melt into the boulder
        q = (e + .55) * .30 - i * .115 + .05
        if 0 < q < min(.97, head + .06) and q > tail and (e < 4 or i % 3 == 0): x, y = way(q); o = (4 + 4 * min(1, 3 * q)) * (1 if i % 2 else -1); PEBS[i].draw(side, x + o, y + 2 * (i % 3) - 2, (3.4 + .9 * (i % 3)) * (1 if e < 4 else .6), turn(1, .3, .8 * f + i))
    k = (1, .78, .50, .26, .0)[e]                                      # the hand itself: a star of gold on the throw that stays lit as long as the rope holds
    if k:
        x, y = way(.05); a0 = math.atan2(way(.16)[1] - y, way(.16)[0] - x); st.pool(cx, cy, 14 + 14 * k, (255, 190, 80), .42 * k)
        if e < 2:
            for j, (b, l) in enumerate(((-1.75, 15), (-1.1, 20), (-.5, 15), (.5, 15), (1.1, 20), (1.75, 15))):
                a = a0 + b; l *= (1, .8)[e]; g = (3, 12)[e]; m = lambda u: (cx + math.cos(a) * u, cy + math.sin(a) * u)
                if math.cos(a) * sg < -.55 and not d.away: continue    # never towards her face
                stroke(side, [m(g), m(g + l * .4), m(g + l)], [(6, 2)[e], (5, 3.6)[e], 0], AMB[0]); stroke(side, [m(g), m(g + l * .4), m(g + l * .86)], [(4.4, 1)[e], (3.2, 2)[e], 0], AMB[3 if e == 0 else 2])
        side.disc(cx, cy, 7.5 * k + .8, 7.5 * k + .8, AMB[2]); side.disc(cx, cy, 5.8 * k, 5.8 * k, AMB[3]); side.disc(cx, cy, 3.8 * k, 3.8 * k, AMB[4])
    for i in range(22):                                                # sand that the rope loses rains down again
        q, o = r.uniform(.05, .95), r.uniform(-6, 6); b = 3 + q * 2.4 + r.uniform(.2, 1.8); t = f - b
        if 0 <= t < 3.2: x, y = way(q); y += 1.3 * t * t + 2 * t; x += o * (1 + .3 * t); side.px(x, y, (AMB[3], GRITC[4], AMB[2], GRITC[1])[i % 4], 2 if i % 3 and t < 2 else 1)
    if e in (2, 3, 4): C = Billow(9); x, y = way(1); C.add(0, 7, x, y, ang=(.15, 2.99), speed=(2, 5), size=(3, 5), life=(2.4, 3.6), even=True, drag=.75, rad=12, sq=.6); C.draw(side, e - 2 + .4)      # it catches the boulder: sand bursts off the under side
    return st


def forward(d, phase, f):
    st = Stage()
    if phase == 'cast': return cast(st, d, f)
    if phase == 'drop': return drop(st, f)
    if phase == 'land': return land(st, f)
    if phase == 'roll_start': return roll(st, d, f - RUN, -RUN)
    if phase == 'roll': return roll(st, d, f)
    if phase == 'impact': return burst(st, d, f)
    if phase == 'rubble': return rubble(st, d)
    if phase == 'rubble_end': return rubble(st, d, (f + 1) / 10)
    st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY)
    if phase == 'crater': crater(st); thrown(st, 60, st.residue); return st
    k = (f + 1) / 10; thrown(st, 60, st.residue, sink=k); crater(st, fill=clamp(k * 1.05) * .9, fade=1 if k < .55 else max(0, (1 - k) / .45)); return st


def draw(anim, d, phase, f):
    if anim != 'area': return forward(d, phase, f)
    st = area_eee_kit().area_eee_draw(d, phase, f)
    if phase == 'burst' and f >= 4: area_eeefix_scar(st, d, f)
    return st


def area_eeefix_scar(st, d, f):
    """where the blow from her hand hit the ground (the release point, 27 px out on her side): a blasted hollow with clods round it. It stays while the shock runs out, then the sand slides back in (gone by the last frame, so rubble follows on)"""
    E = area_eee_kit(); x, y = E.area_gpt(E.AREA_HIT[d.name], 27); g = f - 4; fade = 1 - clamp((f - 19) / 8)
    if fade <= 0: return
    T = Lay(); E.pit(st, 4.2 + 1.6 * min(1, g / 2), 9, fill=.5 * clamp((f - 19) / 8), seed=77, size=(1.2, 2.6), lay=T, x=x, y=y + 1); m = T.on() & ~E.area_feetzone()
    if m.any(): G = st.ground; G.alpha = fade; G.put(m, T.a[..., :3][m]); G.alpha = 1.0


def meta(anim, d, phase):
    if anim == 'area': return area_eee_kit().area_eee_meta(d, phase)
    hit = {'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 26}; up = {k: 'y_sorted' for k in ('projectile', 'trail', 'front', 'debris', 'dissipate')}
    ev = {'cast': [(0, 'anticipation'), (3, 'release')], 'drop': [(7, 'first_contact')], 'land': [(0, 'impact')], 'roll_start': [(0, 'release')], 'roll': [(0, 'ground_hit'), (9, 'ground_hit')], 'impact': [(0, 'impact'), (14, 'blocks_at_rest')], 'rubble': [], 'rubble_end': [(9, 'ground_clear')], 'crater': [], 'crater_end': [(9, 'ground_clear')]}[phase]
    nxt = {'cast': None, 'drop': 'land', 'land': 'crater', 'roll_start': 'roll', 'roll': 'impact', 'impact': 'rubble', 'rubble': 'rubble_end', 'rubble_end': None, 'crater': 'crater_end', 'crater_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': up}
    if phase == 'drop': m['start_together_with_next'] = ['roll_start']
    if phase == 'cast': m.update(origin='caster_feet', depth={}, landing_point_px_ahead=AHEAD, note='start the part drop on the event release (150 ms), 58 px in front of her (nearer, and the crater opens under her feet): the rope out of her hand catches the boulder at 250 ms and follows it down')
    if phase in ('drop', 'roll_start', 'roll'): m.update(collision=hit, rolling_radius_px=round(R, 2))
    if phase == 'drop': m['height_px_per_frame'] = list(DROP)
    if phase.startswith('roll'): m.update(range_px=STEP * N, range_note='after 157.5 px = 750 ms = one full turn (roll frame 7) the rock shows the pose in which the part impact begins; a burst at another moment is covered by the dust', speed_px_per_s=SPEED, px_per_frame=STEP, px_per_full_turn=round(STEP * N, 1), height_px_per_frame=[round(hop(f - RUN if phase == 'roll_start' else f), 1) for f in range(PH[phase][0])], note='dust, crumbs and furrow lie still on the ground: move the layers trail, front and ground only when the frame changes (10.5 px every 50 ms), rock and shadow on every tick')
    if phase in ('land', 'crater', 'crater_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 42})
    if phase in ('impact', 'rubble', 'rubble_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54}, blocks_rest_px=[list(e) for e in ENDS])
    return m


def timeline(anim, d):
    if anim == 'area': return area_eee_kit().area_eee_timeline(d)
    u0, way = AHEAD, STEP * N; t0 = 150; t1 = t0 + 390; t2 = t1 + 400; t3 = t1 + round(way / SPEED * 1000); at = lambda u: (d.dx * u, d.dy * u)
    return {'len': 3300, 'moments': [100, 200, 300, 450, 540, 700, 950, 1250, 1450, 1900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1100, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'land', 'at': t1, 'pos': at(u0)}, {'part': 'crater', 'at': t1 + NL * 50, 'until': 2500, 'pos': at(u0)}, {'part': 'crater_end', 'at': 2500, 'pos': at(u0)}, {'part': 'drop', 'at': t0, 'pos': at(u0)},
                      {'part': 'roll_start', 'at': t1, 'until': t2, 'pos': at(u0), 'vel': SPEED}, {'part': 'roll', 'at': t2, 'until': t3, 'pos': at(u0 + 84), 'vel': SPEED}, {'part': 'impact', 'at': t3, 'pos': at(u0 + way)}, {'part': 'rubble', 'at': t3 + NI * 50, 'until': 2600, 'pos': at(u0 + way)}, {'part': 'rubble_end', 'at': 2600, 'pos': at(u0 + way)}]}


# ================================================================================================ AREA (tier 3): the ground breaks in four beats round her, plates heave, blocks and monoliths punch out of it in a wall of dust.
# Drawn by the earth area kit in E.py (area_eee_*): E imports this file, so the kit is fetched only when an area picture is asked for.
AREA_EEE_NB, AREA_EEE_NEND = 28, 14                                     # frames of burst, of end
AREA_EEE_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'burst': (AREA_EEE_NB, [50, 50, 50, 72] + [50] * (AREA_EEE_NB - 4), False), 'rubble': (1, 100, True, 'any'), 'end': (AREA_EEE_NEND, 50, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_EEE_PH, 'kind': 'ground_ring', 'body': 'cast_hold'}
VIEW['area'] = ((340, 280), lambda dn: (170, 190))


def area_eee_kit():
    import E as _E
    return _E
