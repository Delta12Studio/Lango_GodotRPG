"""EW - Mud Rock. Tier 2: a wet river stone in a thick glossy coat of mud. The mud wells over it in her open hand, a string still holds on to her fingers when she throws it; it turns in the air (210 px/s, up to 160 px) and sheds fine drops that leave small spots on the ground. On the hit a crown of mud shoots up: a low bowl round the rock and six long thin jets, each with a drop that tears off its tip; the rock breaks, everything falls back and stays as a flat puddle with half-sunken stones.
Stone, shadow, falling drops, crown and puddle are separate layers and parts; the game moves the stone."""
from E import hold, way, REACHED, VIEWM
from dirs import *
from sim import rotm, stone as simstone
from core import despeck
from scipy.interpolate import CubicSpline

ID, NAME, TIER = 'EW', 'Mud Rock', 2
SPEED, STEP, DELAY, OVER, GO = 210., 10.5, 110, 300, 3.3                # px per second, px per 50 ms, ms after which the game's projectile starts at her feet, ms at which it takes over, frame in which the gob leaves her hand
AHEAD = SPEED * (OVER - DELAY) / 1000                                   # 39.9 px
N, END, S_, ZC = 12, 11, 18.5, 25.0                                     # frames of the loop = one full turn; frame after which it bursts in the preview; radius of the stone (the mud adds 2); height of its middle
NI, NP = 15, 24
PH = {'launch': (6, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'puddle': (NP, 80, True), 'puddle_end': (10, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((320, 320), lambda dn: (round(160 - DIRS[dn][0] * 104), round(180 - DIRS[dn][1] * (104 if DIRS[dn][1] < 0 else 122))))}

P_ = lambda *c: [hx(x) for x in c]
BROWN = P_('#170c18', '#2e161a', '#54291d', '#834a24', '#ab6a31', '#d39a52', '#ffefc6')          # ink, deep, dark, body, light, bright, gloss: warm caramel mud, the approved EW
WET = P_('#2e161a', '#54291d', '#834a24', '#ab6a31', '#d39a52', '#f6d692', '#fff3cf')            # the same mud in the light of the first contact
HUSK = P_('#1c1830', '#3a3244', '#5d5058', '#86736a', '#b39c80', '#dcc9a4')                      # river stones: grey with the mud's warmth
WETROCK = P_('#1c1830', '#2e2838', '#4a4250', '#6e6066', '#97846f', '#c2ae8c')                   # the same stones, wet
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)

# ------------------------------------------------------------------------------------------------ THE MUD ENGINE of the approved mud spells (engine/spells/EW.py), drawn on transparent layers
PU, PD = 40, 60                                                                                # ground rows kept above / below the canvas
ROWS = np.arange(-PU, H + PD).astype(np.float32); GH = len(ROWS); MX, MY = np.meshgrid(np.arange(W).astype(np.float32), ROWS)
_n3 = lambda *v: np.array(v, np.float32) / np.linalg.norm(v)
LGR = _n3(-.60, .10, .79); HGR = _n3(*(LGR + np.array([0, .785, .62]))); LAR = _n3(-.50, -.62, .60); HAR = _n3(*(LAR + np.array([0, 0, 1.0])))      # light and half vector on the ground and in the air


def _crop(m, p=4): ys, xs = np.nonzero(m); return max(0, ys.min() - p), min(m.shape[0], ys.max() + p + 1), max(0, xs.min() - p), min(m.shape[1], xs.max() + p + 1)
def _lone(m, n=3): return despeck(m.astype(np.uint8), n) > 0


@lru_cache(64)
def _gn(seed, cell, oct):
    r = np.random.default_rng(seed); o = np.zeros((GH, W), np.float32); a = 1.0; t = 0; c = cell
    for i in range(oct): n = r.standard_normal((int(GH / (c * K)) + 4, int(W / c) + 4)).astype(np.float32); o += a * cv2.resize(n, o.shape[::-1], interpolation=cv2.INTER_CUBIC); t += a; a *= .55; c = max(3.0, c / 2)
    return np.clip(o / t / 1.3, -1, 1)


def _clean(q, speck=14, hole=12, isle=8):
    """tone map -> clean pixel clusters, thin strings survive"""
    q = cv2.medianBlur(q.astype(np.uint8), 3); on = (q > 0).astype(np.uint8); part = lambda m: cv2.connectedComponentsWithStats(m, connectivity=4)
    n, lab, st, _ = part(on); small = np.flatnonzero(st[:, 4] < speck); q[np.isin(lab, small[small > 0])] = 0
    n, lab, st, _ = part((q == 0).astype(np.uint8)); small = np.flatnonzero(st[:, 4] < hole); h = np.isin(lab, small[small > 0]); q[h] = cv2.dilate(q, np.ones((5, 5), np.uint8))[h]
    for l in range(2, int(q.max()) + 1):
        n, lab, st, _ = part((q >= l).astype(np.uint8)); small = np.flatnonzero(st[:, 4] < isle); q[np.isin(lab, small[small > 0])] = l - 1
        n, lab, st, _ = part(((q < l) & (q > 0)).astype(np.uint8)); small = np.flatnonzero(st[:, 4] < isle - 2); q[np.isin(lab, small[small > 0])] = l
    return q


class _Baked:
    """a finished picture plus the ground row every pixel belongs to, so it can be cut between what is behind and what is in front"""
    ok = False
    def paint(s, lay, y0=-9e3, y1=9e3, tall=None):
        if not s.ok: return
        k = (s.gate >= y0) & (s.gate < y1)
        if tall is not None: k = k & (tall[np.clip(s.gate + PU, 0, GH - 1).astype(int), np.arange(s.c, s.c + k.shape[1])] > 1)          # only what stands up here
        k = k; r, c = s.r, s.c; h, w = k.shape; a = lay.a[r:r + h, c:c + w]; a[..., :3][k] = s.img[k]; a[..., 3][k] = 255


class Relief(_Baked):
    """thick wet ground: height field z (px) on the ground grid, seen from the 3/4 camera. Near slopes hide far ones"""
    def __init__(s, z, on, pal, lv=(.30, .56, .80, .93), gloss=.984, line=7, soft=1.0, bump=1.0, fill=.60, cream=9.0):
        on = cv2.medianBlur(on.astype(np.uint8), 5) > 0
        if not on.any(): return
        a, b, c, d = _crop(on, 4); z = cv2.GaussianBlur(np.where(on, z, 0).astype(np.float32), (0, 0), soft)[a:b, c:d]; on = on[a:b, c:d]; z = np.where(on, z, 0); rows = ROWS[a:b]; n, w = z.shape; sy = np.round(rows[:, None] - z).astype(int); own = np.full((H, w), -1, np.int32); R = np.arange(H)[:, None]
        for j in range(n - 1):
            oj = on[j]
            if not oj.any() and not on[j - 1].any(): continue
            lo = np.minimum(sy[j], sy[j + 1]); hi = np.maximum(np.maximum(sy[j], sy[j + 1]), lo + 1); p, q = max(0, int(lo.min())), min(H, int(hi.max()))
            if q > p: m = (R[p:q] >= lo) & (R[p:q] < hi) & oj; own[p:q][m] = j
        m = own >= 0
        if not m.any(): return
        s.ok = True; s.r, s.c = 0, c; jj = np.maximum(own, 0); ii = np.broadcast_to(np.arange(w), jj.shape); zx = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8 * bump; zy = cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8 * K * bump; k = np.sqrt(zx * zx + zy * zy + 1)
        lam = (-zx * LGR[0] - zy * LGR[1] + LGR[2]) / k; lam = np.maximum(lam, fill * np.clip((-zx * .78 - zy * .30 + .10) / k, 0, 1) ** 1.5); sp = (-zx * HGR[0] - zy * HGR[1] + HGR[2]) / k; lam = lam[jj, ii]; sp = sp[jj, ii]; gy = np.where(m, rows[jj], -999.).astype(np.float32); q = np.ones(m.shape, np.uint8)
        for l in lv: q += (cv2.GaussianBlur(lam, (0, 0), .6) > l).astype(np.uint8)
        q[~m] = 0; q = _clean(q, 20, 10); m = q > 0; s.img = np.zeros((*m.shape, 3), np.uint8); gm = cv2.dilate(gy, CROSS); gy = np.where(gy > -900, gy, gm); s.gate = np.where(m, gy, -1e6)
        for i in range(1, 6): s.img[q == i] = pal[i]
        up = np.full(gy.shape, -999., np.float32); up[1:] = np.where(m, gy, -999.)[:-1]; jump = m & (up > -900) & (gy - up > line); top = m & ((up < -900) | jump); e = np.roll(top, 1, 0) & m | top; s.img[_lone(e & (lam > .50), 5)] = pal[5]; s.img[_lone(top & np.roll(top, 1, 1) & (lam > cream) & (np.sin(np.arange(top.shape[1]) * .55)[None, :] + np.sin(np.arange(top.shape[0]) * .8)[:, None] > -.3), 3)] = pal[6]
        s.img[_lone(cv2.medianBlur((m & (cv2.GaussianBlur(sp, (0, 0), .5) > gloss)).astype(np.uint8), 3).astype(bool), 5)] = pal[6]; ol = (cv2.dilate(m.astype(np.uint8), CROSS) > 0) & ~m; s.img[ol] = pal[0]; s.gate[ol] = gm[ol]; e = _lone(np.roll(jump, -1, 0) & (gm > -900), 4); s.img[e] = pal[1]; s.gate[e] = gm[e]


def thick(M, calm=0.0, hi=3.2, m0=1.5, cut=.16, seed=0, lump=.8):
    """thickness of landed mud -> (height field, where it is wet): a fat rounded rim, soft heaps inside. calm 0 = churned .. 1 = levelled out"""
    on = cv2.medianBlur((M > cut).astype(np.uint8), 5) > 0
    if not on.any(): return np.zeros_like(M), on
    d = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); t = 1 - np.exp(-np.maximum(M - cut * .5, 0) / m0); e = np.clip(d / 4.0, 0, 1); dome = np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1)); rim = np.exp(-((d - 4) / 2.8) ** 2) * (1.3 - .4 * calm); heaps = _gn(seed + 4, 30, 2) * 3.2 + _gn(seed + 9, 11, 1) * .8 * (1 - calm)
    return dome * (hi * (.45 + .55 * t) + rim + heaps * lump * (1 - .55 * calm) * np.clip(d / 8, .25, 1)), on


def swellups(z, on, f, B):
    """bubbles that swell out of the mud, open, and leave a ring that widens and fades. B = [(x, y, radius, start, life)]: every stage takes two or three frames, so the loop changes gently"""
    for x, y, r, t0, n in B:
        u = ((f - t0) % NP) / n                                      # round the loop: a bubble may start late and end early in the next pass
        if not 0 <= u < 1: continue
        d = np.hypot(MX - x, (MY - y) / K); sm = lambda a, b: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, (u - a) / (b - a))))
        q = r * (.15 + .85 * min(1.0, u / .5) ** .7 + .10 * min(1.0, max(0.0, (u - .5) / .3))); a = sm(0, .25) * (1 - sm(.48, .80))
        if a > 0: z = np.where((d < q) & on, z + a * .92 * np.sqrt(np.maximum(0, q * q - d * d)), z)
        b = sm(.48, .72) * (1 - sm(.72, 1.0)); qr = r * (.9 + .8 * min(1.0, max(0.0, (u - .48) / .52)))
        if b > 0: z = z + on * b * (2.1 * np.exp(-((d - qr) / 1.8) ** 2) - 1.8 * np.exp(-(d / (qr * .6)) ** 2))
    return z


def mudstone(lay, x, y, size, R, seed, cover=.45, clip=None):
    """a river stone with mud running off its lower half"""
    o = simstone(lay, x, y, size, R, seed=seed, cols=WETROCK, flat=.8, long=1.15, outline=BROWN[0], clip=clip, grain=0, edge=HUSK[4])
    if o is None or cover <= -1: return
    x0, y0, on = o; h, w = on.shape; yy, xx = np.mgrid[0:h, 0:w]; v = (yy - h / 2) / size; u = (xx - w / 2) / size; e = 1 - 2 * cover + .30 * np.sin(u * 5 + seed * 1.3) + .16 * np.sin(u * 11 + seed); k = cv2.medianBlur((on & (v > e)).astype(np.uint8), 3) > 0
    for c, q in ((BROWN[3], k), (BROWN[2], k & (u * .8 + v > .55)), (BROWN[5], k & ~np.roll(k, 1, 0) & on & (u < .5))): lay.put(q & on, c, x0, y0)


def sunk(lay, x, y, size, R, seed, out=.4):
    """a stone half sunk in the mud: y = the surface, out = how far its middle stands above it (in sizes, -1 = gone). The mud closes round it in a wet lip"""
    if out <= -.9: return
    e = y + .10 * size * np.sin((XX - x) / size * 2.2 + seed) + 1.3 * np.sin((XX - x) * .9 + seed * 2); b = lay.a.copy(); mudstone(lay, x, y - out * size, size, R, seed, cover=.10, clip=YY < e); k = (lay.a != b).any(-1) & (YY > e - 1.5) & (YY <= e + .6)
    if k.sum() > 3: lay.put(k, BROWN[1]); lay.put(np.roll(k, 1, 0) & (XX < x + size * .4), BROWN[5])


# ------------------------------------------------------------------------------------------------ strings, jets and drops: thin wet strands with a lit and a dark side
FLASH = P_('#54291d', '#834a24', '#ab6a31', '#d39a52', '#f6d692', '#fff3cf', '#fffdf0')          # the crown in the light of the first contact
PALS = {p: np.array(q + HUSK, np.uint8) for p, q in (('mud', BROWN), ('wet', WET), ('flash', FLASH))}                                  # tone 0 - 6 mud, 7 - 12 stone


class Ink:
    """shapes that share one outline. t = tone of every pixel (-1 = nothing)"""
    def __init__(s): s.t = np.full((H, W), -1, np.int8); s.bare = np.zeros((H, W), bool)

    def strand(s, pts, rad, gloss=(), over=True, root=False):
        """a strand of mud along a smooth curve. rad = radius at evenly spaced points, gloss = parts of it (0..1) that carry a cream light, root = it grows out of something: no outline at its foot"""
        p = np.asarray(pts, float); L = np.hypot(*np.diff(p, axis=0).T).sum(); n = max(2, int(L * 2.2)); u = np.linspace(0, 1, n); q = CubicSpline(np.linspace(0, 1, len(p)), p)(u) if len(p) > 2 else p[0] + (p[-1] - p[0]) * u[:, None]; r = np.interp(u, np.linspace(0, 1, len(rad)), rad); m = int(max(rad)) + 3
        x0, y0 = int(q[:, 0].min()) - m, int(q[:, 1].min()) - m; x1, y1 = int(q[:, 0].max()) + m + 1, int(q[:, 1].max()) + m + 1; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0: return s
        X, Y = XX[y0:y1, x0:x1], YY[y0:y1, x0:x1]; best = np.full(X.shape, 9e9); side = np.zeros(X.shape); U = np.zeros(X.shape); Q = np.zeros(X.shape)
        for (a, b), w, v in zip(q, r, u):
            if w < .5: continue
            d = np.hypot(X - a, Y - b) - w; k = d < best; best[k] = d[k]; side[k] = (-(X[k] - a) * .72 - (Y[k] - b) * .69) / w; U[k] = v; Q[k] = w
        on = best <= .15; t = np.where(side > .42, 5, np.where(side > .02, 4, np.where(side > -.45, 3, 2))); thin = Q < 1.15; t = np.where(thin, np.where(side > .1, 4, 3), t)
        for a, b in gloss: t[(U > a) & (U < b) & (side > .12) & (side < .95) & (Q > .8)] = 6
        T = s.t[y0:y1, x0:x1]; k = on if over else on & (T < 0); T[k] = t[k]
        if root: s.bare |= np.hypot(XX - q[0, 0], YY - q[0, 1]) < r[0] + 2.2
        return s

    def drop(s, x, y, vx, vy, r, l, over=True):
        """a stretched drop: a round head in front, a thin tail behind"""
        n = math.hypot(vx, vy) + 1e-6; return s.strand([(x - vx / n * l, y - vy / n * l), (x, y)], (.55, r * .75, r), over=over)

    def paint(s, lay, pal='mud', line=True):
        on = s.t >= 0; lay.put(on, PALS[pal][np.maximum(s.t, 0)][on] if on.any() else BROWN[0])
        if line: lay.put((cv2.dilate(on.astype(np.uint8), CROSS) > 0) & ~on & ~s.bare, BROWN[0])


# ------------------------------------------------------------------------------------------------ the wet stone
def _ball(n, seed):
    """n directions, spread evenly but not regularly"""
    r = np.random.default_rng(seed); P = r.normal(0, 1, (n, 3)); P /= np.linalg.norm(P, axis=1)[:, None]
    for _ in range(60): D = P[:, None] - P[None]; P += .06 * (D / (np.sum(D * D, -1) + .05)[..., None]).sum(1); P /= np.linalg.norm(P, axis=1)[:, None]
    return P


FACETS = _ball(15, 4); SHADE = np.random.default_rng(3).uniform(-.12, .12, 15)
WINDOWS = [((.59, -.66, -.46), .85), ((-.84, .51, .17), .86), ((.78, .42, .45), .77), ((-.04, .44, -.90), .88), ((-.29, -.70, .65), .84)]          # where the bare stone looks out of the mud (a third of it from every side): direction, cosine of the half angle
_W = np.array([np.array(v) / np.linalg.norm(v) for v, _ in WINDOWS]); _WC = np.array([c for _, c in WINDOWS])


def _skin(p, coat):
    """p = directions (..., 3) -> radius of the stone, radius of the mud, facet (stone radius = 1)"""
    f = p @ FACETS.T; i = f.argmax(-1); rock = np.minimum(1.02, .925 / np.maximum(f.max(-1), .5)); x, y, z = p[..., 0], p[..., 1], p[..., 2]
    e = (_WC - p @ _W.T).min(-1) + .040 * np.sin(6.2 * x + 4.1 * y + 1) + .035 * np.sin(5.1 * z - 6.4 * y + 2) - (1 - coat) * .42; k = np.clip(e / .13 + .35, 0, 1); k = k * k * (3 - 2 * k)
    return rock, .86 + .29 * k + k * (.030 * np.sin(5.3 * x + 2.1 * z) + .030 * np.sin(4.6 * y - 3.2 * x + 2) + .018 * np.sin(9 * z + 5 * y)), i


def wetstone(lay, x, y, M, R=S_, coat=1.0, drips=(), stretch=(1.0, 0.0), pal='mud', under=None):
    """a faceted river stone in a coat of wet mud, in real 3D (M = its rotation). Where the mud is open the bare stone shows; the mud stands up in a fat rim round it, the light lies broad on it from the upper left. drips = strands that hang from the mud"""
    m = int(R * 1.35) + 4; x0, y0 = int(round(x)) - m, int(round(y)) - m; Y, X = np.mgrid[0:2 * m + 1, 0:2 * m + 1].astype(float); X += x0 - x; Y += y0 - y; k, a = stretch; c, s = math.cos(a), math.sin(a); u, w = (X * c + Y * s) / k, (-X * s + Y * c) * math.sqrt(k); X, Y = (u * c - w * s) / R, (u * s + w * c) / R; q = X * X + Y * Y; z = np.sqrt(np.maximum(1.25 - q, 0))
    for _ in range(6): l = np.sqrt(q + z * z) + 1e-6; p = np.stack([X / l, Y / l, z / l], -1) @ M; rock, mud, fc = _skin(p, coat); B = np.maximum(rock, mud); z = .4 * z + .6 * np.sqrt(np.maximum(B * B - q, 0))
    on = cv2.medianBlur((B * B > q).astype(np.uint8), 3) > 0; bare = cv2.medianBlur((on & (rock >= mud)).astype(np.uint8), 5) > 0; bare = on & (cv2.morphologyEx(bare.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0)
    h = cv2.GaussianBlur((z * R * 1.0).astype(np.float32), (0, 0), .9); nx, ny = -cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, -cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8; n = np.sqrt(nx * nx + ny * ny + .62); nx, ny, nz = nx / n, ny / n, .787 / n
    lam = nx * LAR[0] + ny * LAR[1] + nz * LAR[2]; sp = nx * HAR[0] + ny * HAR[1] + nz * HAR[2]; t = np.ones(on.shape, np.uint8)
    for l in (.02, .30, .60, .84): t += (blur(lam.astype(np.float32), .7) > l).astype(np.uint8)
    a_ = np.arctan2(Y + .44, X + .40); hd = np.hypot(X + .40, Y + .44) / (1 + .16 * np.sin(3 * a_ + 1) + .10 * np.sin(5 * a_)); t[on & (hd < .50) & (lam > .45)] = np.maximum(t[on & (hd < .50) & (lam > .45)], 5); t[on & (hd < .30) & (lam > .40)] = 6
    t[~on] = 0; t = _clean(t, 12, 12, 9).astype(np.int8); g = cv2.medianBlur((on & ~bare & (blur(sp.astype(np.float32), .6) > .942)).astype(np.uint8), 3) > 0; t[_lone(g, 5)] = 6
    N_ = FACETS @ M.T; fl = (N_ @ LAR + SHADE)[fc]; st = np.where(fl > .74, 5, np.where(fl > .46, 4, np.where(fl > .12, 3, np.where(fl > -.25, 2, 1)))); t = np.where(bare, 7 + st, t); up = on & ~bare; edge = bare & (np.roll(up, 1, 0) | np.roll(up, 1, 1)); t = np.where(_lone(edge, 3), 1, t); edge = bare & ~edge & (np.roll(up, -1, 0) | np.roll(up, -1, 1)); t = np.where(_lone(edge, 3), 8, t)
    I = under or Ink()
    for pts, rad, gl in drips: I.strand(pts, rad, gl)
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + 2 * m + 1), min(H, y0 + 2 * m + 1); T = I.t[Y0:Y1, X0:X1]; cut = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0)); T[on[cut]] = t[cut][on[cut]]; I.paint(lay, pal); return bare.sum() / max(1, on.sum())


def spin(d, T): return d.spin(2 * math.pi * T / N) @ VIEWM.T @ rotm(.35, .5, .2)


def hang(x, y, ux, uy, t, k=1.0, R=S_):
    """the mud sags: a fat drip off the back of its underside that narrows to a point with a drop about to fall, and a small one further forward"""
    out = []
    for b, l, r, ph in ((.25, 5.0, 3.6, 0), (-1.0, 2.2, 2.5, 2.1)):
        vx, vy = -ux * .55, -uy * .55 + .85; c, s = math.cos(b), math.sin(b); vx, vy = vx * c - vy * s, vx * s + vy * c; n = math.hypot(vx, vy); vx, vy = vx / n, vy / n; vy = max(vy, .25); n = math.hypot(vx, vy); vx, vy = vx / n, vy / n
        L = (l + .8 * math.sin(t + ph)) * k; e = R * 1.05; p = lambda q: (x + vx * (e * .78 + (e * .22 + L) * q), y + vy * (e * .78 + (e * .22 + L) * q) + .6 * q * q)
        out.append(([p(0), p(.5), p(1)], (r * 1.35 * k ** .5, r * .55, .55), ((.15, .5),)))
        if b > 0: g = 2.4 + 1.2 * math.sin(t + ph + 1); X, Y = p(1); X, Y = X + vx * g, Y + vy * g; out.append(([(X - vx * 1.6, Y - vy * 1.6), (X, Y)], (.55, 1.0, 1.25), ()))
    return out


def rain(st, d, x, y, T):
    """what it loses: fine stretched drops that tear off its back, fall on true arcs and leave small spots on the ground. Periodic in T; they land between frame 0 and 8.6 of the loop, so nothing ever lies at her feet"""
    I = Ink(); n = math.hypot(d.dx, d.dy); ux, uy = d.dx / n, d.dy / n; r = np.random.default_rng(47); G = 2.2
    for i in range(16):
        L = i * 8.6 / 16 + r.uniform(0, .4); s = (.65, 1.0, .7, 1.3)[i % 4]; u0, v, z0, w0, k = r.uniform(-15, -7), r.uniform(-15, 15), ZC + r.uniform(-11, 6), r.uniform(-1, 1.8), r.uniform(1.0, 2.3); tf = (w0 + math.sqrt(w0 * w0 + 2 * G * z0)) / G; b = L - tf
        for a in (T - b + N * j for j in (-1, 0, 1)):
            if 0 <= a < tf: X, Y = x + ux * (u0 - k * a) + d.ax * v, FY + uy * (u0 - k * a) + d.ay * v; z = z0 + w0 * a - G / 2 * a * a; I.drop(X, Y - z, ux * 6, uy * 6 - (w0 - G * a), s, 1.4 + 1.6 * s); s > 1 and st.shade(X + 1, Y + 1, 1.8, 1, .28)
            elif tf <= a < tf + 3.2: u = u0 - k * tf - STEP * (a - tf); X, Y = x + ux * u + d.ax * v, FY + uy * u + d.ay * v; e = s * 1.5 * (1 - .22 * (a - tf)); st.ground.disc(X, Y, e + .9, (e + .9) * .58, BROWN[2]); s > 1 and st.ground.disc(X - .4, Y - .3, e * .8, e * .45, BROWN[3])
    I.paint(st.trail)


def fly(st, d, f):
    T = f % N; t = 2 * math.pi * T / N; n = math.hypot(d.dx, d.dy); ux, uy = d.dx / n, d.dy / n; y = FY - ZC; st.mark('projectile_ground', FX, FY); st.mark('projectile_center', FX, y); st.shade(FX + 2, FY + 1, 17.5, 9.0, .34)
    rain(st, d, FX, y, T); wetstone(st.projectile, FX, y, spin(d, T), drips=hang(FX, y, ux, uy, t), stretch=(1.05 + .02 * math.sin(t * 2), math.atan2(uy, ux))); return st


# ------------------------------------------------------------------------------------------------ the throw
def launch(st, d, f):
    """0 - 2 mud streams into her open hand and wells over a river stone; 3 the whole heavy stone lies on her stretched-out hand, coated and dripping; 4 thrown, a string still holds on to the fingers; 5 the string tears"""
    st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); rl = st.cast_back if d.away else st.projectile; tl = st.cast_back if d.away else st.trail; hx_, hy_ = d.hand_at(min(2, f)); sg = 1 if hx_ >= FX else -1; T0 = -1.6
    if f < 4:
        g = (.44, .68, .89, 1.0)[f]; R = S_ * g; cx, cy = hold(d, f, R * 1.04); r = np.random.default_rng(8); I = Ink(); gy = FY + d.dy * REACHED[d.name] + 2
        for i in range(24 if f < 3 else 0):                            # strings of mud that run in on spirals
            a, r0, o = i * 2.4 + r.uniform(-.3, .3), r.uniform(22, 34), -1.5 + 3.6 * i / 24; t = (f + .4 - o) / 1.9
            if not 0 < t < 1.1 or math.cos(a) * sg < -.40 or math.sin(a) > .9: continue
            p = lambda q: (cx + math.cos(a + 1.5 * q) * r0 * (1 - q) ** 1.1, cy + math.sin(a + 1.5 * q) * r0 * (1 - q) ** 1.1 * .85); s = (.9, 1.4, 1.1)[i % 3]; q = min(1, t); (x1, y1), (x2, y2) = p(max(0, q - .08)), p(q); I.drop(x2, y2, x2 - x1 + 1e-3, y2 - y1, s * (1 - .3 * q), 1 + 2 * (1 - q))
        dr = hang(cx, cy, 0.0, 0.0, f * 1.4, (.35, .55, .8, 1.0)[f], R)
        if f == 3: I.drop(cx + R * .30, cy + R + 10, 0, 1, 1.3, 3)
        if f: st.shade(cx + 2, gy, 17 * g, 8.8 * g, .30)
        wetstone(rl, cx, cy, spin(d, T0 - .2 * (3 - f)), R, coat=(.45, .70, .90, 1)[f], drips=dr, under=I); hb = Ink(); hb.strand([(hx_ - sg, hy_ + 1), (hx_ + sg * 2, hy_ + 2)], (1.6, 2.0)) if f < 2 else None; st.mark('projectile_center', cx, cy); return st
    x0, y0 = hold(d, 3, S_ * 1.04); p = (f - GO) / (OVER / 50 - GO); x, y, gx, gy = way(d, p, x0, y0, ZC, AHEAD, bow=5.5, drop=1.4); l = math.hypot(x - hx_, y - hy_) + 1e-6; ux, uy = (x - hx_) / l, (y - hy_) / l; e = f - 4; T = T0 * (1 - p); t = 2 * math.pi * T / N; I = Ink()
    mid = lambda q, s=0.0: (lerp(hx_, x, q) - uy * s, lerp(hy_, y, q) + ux * s + 4 * math.sin(math.pi * q))
    if e: I.strand([mid(.42), mid(.62, .8), mid(1)], (.6, 1.3, 4)); I.strand([mid(0), mid(.10, .5), mid(.2)], (1.5, 1.1, .6)); I.drop(*mid(.31, 1), ux, uy, 1.2, 2.5)
    else: I.strand([mid(0), mid(.35, 1.2), mid(.7, -.5), mid(1)], (2.0, 1.2, 1.8, 5))
    for i in range(9): b = i * 2.4; q = e + .9; vx, vy = math.cos(b) * 3.6 + ux * 4, math.sin(b) * 3.0; I.drop(hx_ + vx * q, hy_ + vy * q + 1.1 * q * q, vx, vy + 2.2 * q, (.7, 1.3, 1.0)[i % 3], 2.5)
    st.shade(gx + 2, gy + 1, 17.5, 9.0, .32); dr = hang(x, y, ux, uy, t, (.6, .9)[e]); wetstone(rl, x, y, spin(d, T), drips=dr, stretch=((1.12, 1.07)[e], math.atan2(uy, ux)), under=I); st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy); return st


# ------------------------------------------------------------------------------------------------ the hit
GR = 3.0                                                                                                            # px per frame^2
#        angle from the way, speed outwards, lift, radius at the foot, size of the drop that leaves its tip
JETS = [(-.32, 7.4, 12.8, 1.9, 2.2), (.44, 6.4, 10.8, 1.7, 1.9), (-1.52, 3.7, 14.6, 2.0, 2.3), (1.62, 4.2, 10.0, 1.6, 1.7), (2.70, 3.4, 12.0, 1.7, 1.9), (-2.48, 3.0, 9.2, 1.5, 1.5)]
#        tongues of the puddle: angle, length, half width at the root and at the tip, knob at the end
ARMS = [(0.04, 80, 16.2, 5.0, 2.2), (-0.3, 70, 12.5, 2.9, 1.7), (0.36, 63, 18.8, 5.4, 1.4), (0.62, 66, 11.0, 3.4, 1.9), (-0.7, 59, 17.5, 4.6, 2.2), (-1.05, 60, 9.5, 3.2, 1.6), (1.02, 54, 15.0, 3.6, 1.8), (-1.55, 46, 16.2, 4.8, 1.4), (1.55, 51, 8.8, 2.4, 1.7), (2.25, 42, 15.0, 4.1, 1.7), (-2.2, 40, 11.2, 3.1, 1.2), (2.95, 36, 16.2, 5.0, 1.2), (-2.75, 45, 7.5, 2.4, 1.4)]
BITS = [(-.55, 4.6, 5.0, 8.8, 5, .62), (2.05, 3.8, 7.4, 6.6, 11, .55), (-2.35, 4.3, 6.5, 5.4, 21, .50)]          # what the stone breaks into: angle, speed, lift, size, seed, how far it looks out of the mud in the end
_s = np.random.default_rng(31); SPRAY = [(i * 2.4 + _s.uniform(-.3, .3), _s.uniform(3.5, 8.0), _s.uniform(7, 13), (.8, 1.2, .9, 1.5)[i % 4]) for i in range(6)]                       # fine drops between the jets


def at(d, a, r, z=0.0): g = math.atan2(d.dy / K, d.dx) + a; return FX + math.cos(g) * r, FY + 1 + math.sin(g) * r * K - z          # a point r px from the hit, flat on the ground in every direction


@lru_cache(8)
def _polar(dn): d = Dir(dn); X, Y = MX - FX, (MY - FY - 1) / K; g = math.atan2(d.dy / K, d.dx); c, s = math.cos(g), math.sin(g); return X * c + Y * s, -X * s + Y * c


def lies(d, t):
    """how much mud lies on the ground at the time t: it runs out from the hit in uneven tongues; the jets fall back on it"""
    U, V = _polar(d.name); th = np.arctan2(V, U - 5); e = 1 - math.exp(-t / 2.4); R = (42 * (1 + .14 * np.cos(th) + .10 * np.sin(3 * th + 1) + .07 * np.sin(5 * th + 2) + .05 * np.sin(8 * th + 3) + .03 * np.sin(13 * th))) * (.30 + .70 * e); M = 3 * np.clip(1 - (np.hypot(U - 5 * e, V) / R) ** 2, 0, 1)
    def run(a, r0, r1, w0, w1, knob, m=2.0):
        nonlocal M
        c, s = math.cos(a), math.sin(a); l = U * c + V * s; q = np.clip((l - r0) / max(1e-3, r1 - r0), 0, 1); w = w0 + (w1 - w0) * q ** .55 + knob * np.exp(-((q - 1) / .16) ** 2); h = np.hypot(l - (r0 + (r1 - r0) * q), V * c - U * s + 2.6 * np.sin(q * 4 + a * 5) * q); M = np.maximum(M, m * np.clip(1 - (h / w) ** 2, 0, 1))
    for a, l, w0, w1, kn in ARMS: run(a, 12, 12 + (l - 12) * max(0, 1 - math.exp(-max(0, t - .6) / 2.2)) * 1.02, w0, w1 + .6, kn)
    for a, v, vz, w, b in JETS:
        q = GR * t / (2 * vz); far = lambda q: 7 + 2 * v * vz * q * q / GR
        if q > .74: run(a, far(.74), far(min(1, q)) + .1, 1.8, 2.3, .9, 1.6)
        if q > 1.16: run(a, far(1.14), far(1.14) + 3, b * 1.1, b * 1.2, 0, 1.6)
    for a, v, vz, r in SPRAY:                                       # the fine drops lie where they came down
        tl = (vz + math.sqrt(vz * vz + 12 * GR)) / GR
        if t > tl: q = 8 + v * tl; run(a, q - 1, q + 1.5 * r, r * .9, r * 1.1, 0, 1.6)
    return M


FL = .38


def ring(d, t):
    """the crown at the time t: ground angle from the way, radius and height of its wall all round, the wall's ground and top points on the screen"""
    Rc = 12 + 24 * (1 - math.exp(-t / 2.2)); h = 13 * (t / 2.2) * math.exp(1 - t / 2.2) * clamp((8.5 - t) / 2.5); th = np.linspace(-math.pi, math.pi, 121)[:-1]
    R = Rc * (1 + .12 * np.cos(th) + .06 * np.sin(3 * th + 2) + .04 * np.sin(7 * th + 1)); hr = h * (.70 + .14 * np.sin(3 * th + 1) + .10 * np.sin(7 * th + 2) + .45 * np.maximum(0, np.sin(11 * th + 2)) ** 6 + .32 * np.maximum(0, np.sin(17 * th + 4)) ** 8)
    for a, *_ in JETS: hr = hr + h * .50 * np.exp(-((np.abs((th - a + np.pi) % (2 * np.pi) - np.pi)) / .20) ** 2)
    g = math.atan2(d.dy / K, d.dx) + th; c, s = np.cos(g), np.sin(g); ox, oy = FX + c[60] * 2, FY + 1 + s[60] * 2 * K
    fl = FL * (1 + .5 * (hr / max(h, 1e-3) - .7)); wp = lambda i, z: (ox + c[i] * R[i] * (1 + fl[i] * z ** 1.5), oy + s[i] * R[i] * (1 + fl[i] * z ** 1.5) * K - hr[i] * z)          # a point of the wall, z = 0 at its foot .. 1 on its rim: it flares out
    return th, g, R, hr, wp, h


def _poly(img, pts, v): cv2.fillPoly(img, [np.round(np.asarray(pts, float) * 16).astype(np.int32)], int(v), cv2.LINE_8, 4)


def crown(d, t, front, I):
    """one half of the crown into the strands I: behind = the floor of the bowl and the inside of its far wall, in front = the outside of its near wall. Light from the upper left, the lit walls wet and cream"""
    th, g, R, hr, wp, h = ring(d, t); A = np.arange(len(th))
    if h < 4.5: return
    img = np.zeros((H, W), np.uint8); n = len(th); s_ = np.sin(g) > 0
    if not front and t < 1.5:
        _poly(img, np.stack(wp(A, .12), 1), 3); fl = img > 0; img[:] = 0; _poly(img, np.stack(wp(A, 1.0), 1), 1); fl &= img > 0; img[:] = 0; ys = np.nonzero(fl)[0]; v = (YY - ys.min()) / max(1, ys.max() - ys.min()) if len(ys) else YY * 0
        dk = 0 if h > 8.5 else 1; sp = (np.sin(XX * .45 + YY * .8) + np.sin(XX * .23 - YY * 1.1 + 2) > 1.1) & (v > .25) & (v < .8); img[fl] = np.where(v < .30, 4, np.where(v < .80, 3 + dk + sp, 2 + dk))[fl]
    for i in range(n):
        j = (i + 1) % n
        if s_[i] != front or s_[j] != front: continue
        lam = (-.55 * math.cos(g[i]) - .45 * math.sin(g[i])) * (1 if front else -1); tone = 2 if lam < -.30 else 3 if lam < .10 else 4 if lam < .42 else 5
        for z0, z1, dt in ((0, .38, -1), (.38, .72, 0), (.72, 1.0, 1 if lam > .1 else 0)):
            if not front and z0 == 0: tone_ = 1; _poly(img, [wp(i, -.05), wp(j, -.05), wp(j, .2), wp(i, .2)], 2)
            v = max(1, min(6, tone + dt)) + (1 if lam > .28 and z0 > .3 and (z0 > .5 or i % 5 < 3) else 0); _poly(img, [wp(i, z0), wp(j, z0), wp(j, z1), wp(i, z1)], min(7, v + 1))
    k = img > 0; I.t[k] = img[k].astype(np.int8) - 1
    half = [i for i in range(n) if s_[i] == front]
    if half:
        hs = set(half); lo = next((i for i in half if (i - 1) % n not in hs), half[0]); idx = sorted(half, key=lambda i: (i - lo) % n); idx = [(idx[0] - 1) % n] + idx + [(idx[-1] + 1) % n]
        I.strand([wp(i, 1.0) for i in idx], [1.1 + .07 * h] * 3, ((.0, 1.0),) if front else ())


def jets(d, t):
    """the six jets: every part of a jet has its own speed, so it stretches, thins out, falls back into the bowl and tears into drops -> [(in front?, strand or drop)]"""
    th, g, R, hr, wp, h = ring(d, t); out = []
    for i, (a, v, vz, w, b) in enumerate(JETS):
        k = int(np.argmin(np.abs((th - a + np.pi) % (2 * np.pi) - np.pi))); r0, z0 = R[k] * (1 + FL), hr[k]; fr = math.sin(g[k]) > 0; P = lambda q: (r0 + v * q * t, z0 * .7 + 5 * q + vz * q * t - GR / 2 * t * t)
        q0 = (max(z0, 3) - z0 * .7 + GR / 2 * t * t) / (vz * t + 5); thin = max(.45, 1 - .07 * max(0, t - 2))
        if q0 < .97:
            m = 7; qs = [q0 + (1 - q0) * j / m for j in range(m + 1)]; pts = [at(d, a, *P(q)) for q in qs]; sw = [1.0 * math.sin(q * 6 + i * 2 + t * .35) * (q - q0) for q in qs]; pts = [(x + s * 1.4, y_) for (x, y_), s in zip(pts, sw)]
            if h > 4.5 and P(q0)[0] - r0 < 6: pts[0] = wp(k, .85)
            neck = [1 + min(.5, .08 * max(0, t - 2.5)) * math.sin(q * 15 + i) for q in qs]; rad = [max(.55, (w * (1 - j / m) ** 1.4 + .5) * thin * nk) for j, nk in enumerate(neck)]; rad[0] = max(rad[0], w + .9); out.append((fr, 'strand', pts, rad, ((.10, .55),) if i % 2 == 0 else ((.05, .25), (.40, .62)), h > 4.5 and P(q0)[0] - r0 < 6))
        q = 1.14 + .02 * t; r_, z = P(q)
        if z > 2 and t > 1.6: x, y_ = at(d, a, r_, z); x2, y2 = at(d, a, r_ + v * q, z + vz * q - GR * t); out.append((fr, 'drop', x, y_, x2 - x, y2 - y_, b, 1.6 + b * max(0, 1.6 - .1 * t)))
    for a, v, vz, r in SPRAY:
        z = 6 + vz * t - GR / 2 * t * t; x, y_ = at(d, a, 8 + v * t, z); x2, y2 = at(d, a, 8 + v * (t + 1), z + vz - GR * t)
        if z > 1: out.append((math.sin(math.atan2(d.dy / K, d.dx) + a) > 0, 'drop', x, y_, x2 - x, y2 - y_, r * .8, 2.5 + 2.0 * r))
    return out


def bits(st, d, k, sink=0.0, R=0.0):
    """the pieces of the stone fly up out of the bowl, fall into the mud and stay stuck in it"""
    for a, v, vz, s, sd, out in sorted(BITS, key=lambda b: at(d, b[0], 9)[1]):
        g = 2.0; tl = (vz + math.sqrt(vz * vz + 2 * g * 7)) / g; q = min(k, tl); z = 7 + vz * q - g / 2 * q * q; x, y = at(d, a, 3 + v * q); w = v * q / 7; M = rotm(sd + w * 1.5, w * 1.2, w * .6)
        if k < tl: (st.back if R and 3 + v * q < R else st.at(y)) and mudstone(st.back if R and 3 + v * q < R else st.at(y), x, y - z - s * .3, s, M, sd, cover=.30); st.shade(x + 1, y + 1, s, s * .5, .30)
        else: sunk(st.debris, x, y, s, M, sd, out * min(1, .6 + .0 * k) * (1 + .5 * max(0, 1 - (k - tl) / 2)) - sink * 1.5)


@lru_cache(8)
def _bubbles(dn): d = Dir(dn); return tuple((*at(d, a, q), r, t0, n) for a, q, r, t0, n in ((2.8, 17, 4.0, 18.2, 12), (-.6, 20, 3.4, 3.0, 9), (.9, 15, 4.7, 13.2, 12), (.1, 36, 3.2, 5.7, 9), (-1.9, 16, 3.0, 10.7, 8)))


def mudpool(M, calm, up=None, f=None, dn=None, cut=.16, hi=3.0, pal=BROWN):
    z, on = thick(M, calm, cut=cut, hi=hi)
    if f is not None: z = swellups(z, on, f, _bubbles(dn))
    if up is not None: on = on | (up > 1.2); z = z * np.exp(-up / 5) + up
    return Relief(z, on, pal, bump=1.45, lv=(.28, .52, .78, .93), gloss=.972, cream=.80)


def impact(st, d, f):
    """0 the stone sinks into a light, wet crown; 1 - 5 the crown stands: a low bowl, six thin jets that lean out, drops tear off their tips, the broken stone flies out; 6 - 9 everything falls back; 10 - 14 the mud runs out and settles"""
    st.mark('impact_center', FX, FY); t = f + 1.0; M = lies(d, t); pal, key = (WET, 'flash') if f == 0 else (WET, 'wet') if f == 1 else (BROWN, 'mud'); mudpool(M, clamp((f - 2) / 9), pal=pal).paint(st.residue)
    J = jets(d, t); R = ring(d, t)[2].mean()
    for lay, front in ((st.back, False), (st.front, True)):
        I = Ink(); crown(d, t, front, I)
        for j in J:
            if j[0] != front: continue
            if j[1] == 'strand': I.strand(j[2], j[3], j[4], root=j[5])
            else: I.drop(*j[2:])
        I.paint(lay, key)
        if not front:
            if f == 0: wetstone(st.back, FX + 1, FY - 8, spin(d, END + 1), S_ * .80, coat=.85)
            else: bits(st, d, f - .2, R=R)
    return st


def puddle(st, d, f=0, k=None):
    st.mark('impact_center', FX, FY); M = lies(d, NI + 5.)
    if k is None: mudpool(M, 1.0, f=f % NP, dn=d.name).paint(st.residue); bits(st, d, 60); return st
    mudpool(M, 1.0, cut=.16 + 2.2 * k ** 2.2, hi=3.0 * (1 - .75 * k)).paint(st.residue); bits(st, d, 60, sink=clamp(k * 1.15))
    if k > .5: st.residue.a[..., 3] = (st.residue.a[..., 3] * max(0, (1 - k) / .5)).astype(np.uint8)
    return st


def draw(anim, d, phase, f):
    if anim == 'area': return area_ew_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly': return fly(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    return puddle(st, d, f, (f + 1) / PH['puddle_end'][0] if phase == 'puddle_end' else None)


@lru_cache(None)
def _reach(dn): m = lies(Dir(dn), NI + 5.) > .16; ys, xs = np.nonzero(m); d = Dir(dn); u, v = d.inv(xs.astype(float), ys.astype(float) - PU); return [round(float(q)) for q in (np.percentile(u, 2), np.percentile(u, 98), np.percentile(np.abs(v), 98))]
def reach(d): a, b, c = _reach(d.name); return {'from_px': a, 'to_px': b, 'half_width_px': c}


def meta(anim, d, phase):
    if anim == 'area': return area_ew_meta(d, phase)
    ev = {'launch': [(0, 'anticipation'), (4, 'release')], 'fly': [], 'impact': [(0, 'impact'), (10, 'mud_at_rest')], 'puddle': [], 'puddle_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'launch': 'fly', 'fly': 'impact', 'impact': 'puddle', 'puddle': 'puddle_end', 'puddle_end': None}[phase], 'depth': {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'debris')}}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(AHEAD, 1), handover_ms=OVER, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 110 ms; at 300 ms it is 39.9 px ahead: hide launch, show fly there')
    if phase == 'fly': m.update(collision={'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 18}, speed_px_per_s=SPEED, range_px=160, center_height_px=ZC, note='the layer ground holds the fresh spots of the drops: move it, like the layer trail, only when the frame changes (10.5 px every 50 ms)')
    if phase in ('impact', 'puddle', 'puddle_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'center': 'impact_center', **reach(d)})
    return m


def timeline(anim, d):
    if anim == 'area': return area_ew_timeline(d)
    t1 = OVER + END * 50; at_ = lambda u: (d.dx * u, d.dy * u); e = at_(AHEAD + END * STEP); t2 = t1 + NI * 50
    return {'len': 4200, 'moments': [20, 120, 220, 270, 520, 860, 1010, 1160, 2200], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (850, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly', 'at': OVER, 'until': t1, 'pos': at_(AHEAD), 'vel': SPEED}, {'part': 'impact', 'at': t1, 'pos': e}, {'part': 'puddle', 'at': t2, 'until': t2 + NP * 80, 'pos': e}, {'part': 'puddle_end', 'at': t2 + NP * 80, 'pos': e}]}


# ================================================================================================ AREA (tier 2): a gob of mud from her raised hand hits the ground; a wall of glossy mud rears up round her (low behind her: her clear zone), runs round,
# rolls outward as a wave to the game's second ring, throws wet river stones and drops, and settles into four pools where the game puts its mud patches.
AREA_EW_NB, AREA_EW_NEND = 24, 12                                       # frames of burst, of end
AREA_EW_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'burst': (AREA_EW_NB, [50, 50, 50, 72] + [50] * (AREA_EW_NB - 4), False), 'puddle': (1, 100, True, 'any'), 'end': (AREA_EW_NEND, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_EW_PH, 'kind': 'ground_ring', 'body': 'cast_hold'}
VIEW['area'] = ((270, 196), lambda dn: (135, 116))
AREA_EW_POOLS = ((0, 38, 24), (90, 61, 22), (180, 38, 24), (-90, 61, 18))           # the game's four mud patches (38 px right, below, left, above her on the screen): ground angle, ground radius, size
AREA_EW_STONES = ((24, 5.6, 21, 1.2), (70, 4.6, 22, 1.5), (128, 6.2, 23, 1.0), (160, 4.4, 24, 1.6), (-20, 5.0, 25, 1.3), (-160, 4.8, 26, 1.4))     # river stones thrown out of the wall: angle, size, seed, when (frames after the wall rose there)


def area_ew_kit():
    import E as _E
    return _E


@lru_cache(None)
def _area_ew_grid():
    """polar coordinates of the ground grid round her feet, and how high anything may stand on every ground pixel before it comes within 6 px of her (any direction)"""
    X = MX - FX; Y = (MY - FY - 1) / K; rho = np.hypot(X, Y); th = np.degrees(np.arctan2(Y, X)); Z = area_ew_kit().area_zone(); room = np.full(MX.shape, 99.0, np.float32)
    zc = cv2.dilate(Z.astype(np.uint8), np.ones((1, 9), np.uint8)) > 0; idx = np.where(zc, np.arange(H)[:, None], -1); last = np.maximum.accumulate(idx, axis=0)            # the nearest row of the zone above every pixel
    r = np.arange(GH) - PU; ok = (r >= 0) & (r < H); rr = r[ok]; L = last[rr]; room[ok] = np.where(L >= 0, (rr[:, None] - L - 2).astype(np.float32), 99.0); room[ok] = np.where(zc[rr], 0, room[ok])
    feet = ((MX - FX) / 31) ** 2 + ((MY - FY) / 15) ** 2 < 1; return rho, th, room, feet                     # 8 px more than her feet zone: the mud's fat rim and outline stay out of it too


def area_ew_age(d, t):
    """frames since the wall rose at every ground pixel: it runs both ways round her from the hit in 2 frames"""
    rho, th, room, feet = _area_ew_grid(); a0 = area_ew_kit().AREA_HIT[d.name] if d is not None else 0; return t - 2.0 * np.abs((th - a0 + 180) % 360 - 180) / 180


@lru_cache(None)
def _area_ew_noise(): return _gn(31, 9, 2), _gn(32, 5, 1)                    # where the thinning sheet tears open; lumps on the crest


def area_ew_field(d, t, settle=None):
    """the mud at t = frames since the gob hit (burst frame - 4): the sheet lying on the ground (M) and the standing wave (up, px). The wave is thick where the gob landed, thin and torn elsewhere,
    its crest broken; it rolls out, falls and spreads into a sheet that thins and tears open. settle 0..1: what is left draws together into the four pools"""
    rho, th, room, feet = _area_ew_grid(); tr = np.radians(th); E = area_ew_kit(); hole, lump = _area_ew_noise()
    a0 = E.AREA_HIT[d.name]; near = np.exp(-(np.abs((th - a0 + 180) % 360 - 180) / 80) ** 2); age = area_ew_age(d, t)
    Rc = (35 + 33 * np.clip((age - .9) / 2.2, 0, 1) ** .8) * (1 + .06 * np.sin(3 * tr + 1) + .05 * np.sin(7 * tr + 2) + .13 * np.clip(age - 1.5, 0, 1) * np.maximum(0, np.sin(7 * tr + 1.3)) ** 6)     # tongues run out ahead
    hk = np.interp(age, (0, .45, 1.0, 1.6, 2.3, 3.0, 3.8), (0, .8, 1.0, .72, .40, .15, 0)); crest = np.clip(.85 + .35 * np.sin(11 * tr + 2) + .25 * np.sin(17 * tr + 4) + .2 * np.sin(5 * tr) + .9 * lump, 0, None)
    tear = np.clip((np.sin(6 * tr + 1.7) + .55 * np.sin(13 * tr + .4) + .35 + 2.2 * near) / .7, 0, 1)                       # gaps in the wave away from where the gob landed
    w = 3.2 + 1.5 * np.clip(age, 0, 3); up = np.minimum((5.5 + 10.5 * near) * hk * crest * tear * np.exp(-((rho - Rc) / w) ** 2), room)
    Rin = 27 + (5 + 15 * (1 - near)) * np.clip(age - 1.2, 0, 3) + 4 * (1 - near) * np.sin(5 * tr + 2.3); thin = np.clip(age / .8, 0, 1) * (1.1 + 1.6 * near) * np.clip(1 - .13 * np.clip(age - 1.4, 0, 6), .3, 1)          # a broad sheet behind the wave, thinning
    band = np.clip((rho - Rin) / 5, 0, 1) * np.clip((Rc + 3 - rho) / 4, 0, 1); torn = hole > .58 - .10 * np.clip(age - 1.3, 0, 6) + .60 * near
    M = np.maximum(np.where(torn, 0, thin * band), up * .3)
    if settle is not None: M = np.maximum(area_ew_pools_field() * settle, M * (1 - settle) ** 1.6 * _area_ew_off()); up = up * 0 if settle > .3 else up          # the pools grow out of the sheet as it drains into them; what drains stays off her
    M = np.where(feet | (rho < 20), 0, M).astype(np.float32); return M, (up if up.max() > .5 else None)


@lru_cache(None)
def _area_ew_off():
    """0 on the ground grid where a lying sheet would show on her (silhouette + 6 px, with its wet ring), running up to 1 over 6 px"""
    E = area_ew_kit(); Z = (cv2.dilate(E.area_zone().astype(np.uint8), np.ones((7, 11), np.uint8)) > 0) | E.area_feetzone(); G = np.zeros(MX.shape, np.uint8); G[PU:PU + H] = Z
    return np.clip(cv2.distanceTransform((G == 0).astype(np.uint8), cv2.DIST_L2, 3) / 6, 0, 1).astype(np.float32)


def _area_ew_poolshape(a, s, phi): return s * (1 + .10 * np.sin(3 * phi + math.radians(a)) + .07 * np.sin(5 * phi + 1))


def _area_ew_poolhits(Z, a, r, s):
    cx, cy = math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r; phi = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    for q in (1.0, .7, .4):
        R = _area_ew_poolshape(a, s, phi) * q; x = np.round(FX + cx + np.cos(phi) * R).astype(int); y = np.round(FY + (cy + np.sin(phi) * R) * K).astype(int); ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        if Z[y[ok], x[ok]].any(): return True
    return False


@lru_cache(None)
def area_ew_pools():
    """the four pools where the game puts its mud patches (right, below, left, above her on the screen), each moved out or round the least it takes to lie clear of her (silhouette + 6 px, with its wet ring)"""
    E = area_ew_kit(); Z = (cv2.dilate(E.area_zone().astype(np.uint8), np.ones((7, 11), np.uint8)) > 0) | E.area_feetzone(); out = []
    for a, r, s in AREA_EW_POOLS:
        best = None
        for da in range(-70, 71, 5):
            for dr in range(0, 31, 2):
                c = 2 * abs(da) + dr
                if (best is None or c < best[0]) and not _area_ew_poolhits(Z, a + da, r + dr, s): best = (c, a + da, r + dr, s)
        if best is not None: out.append(best[1:])
    return tuple(out)


@lru_cache(None)
def area_ew_pools_field():
    M = np.zeros(MX.shape, np.float32)
    for a, r, s in area_ew_pools():
        X, Y = MX - FX - math.cos(math.radians(a)) * r, (MY - FY) / K - math.sin(math.radians(a)) * r; q = np.hypot(X, Y) / _area_ew_poolshape(a, s, np.arctan2(Y, X)); M = np.maximum(M, 3 * np.clip(1 - q ** 2, 0, 1))
    return M


def area_ew_paint(st, M, up, calm, pal=BROWN, wet=1.0, ring=1.0):
    """mud_formation's accepted pool look (EEW's flat field: its edge runs out to nothing, a thin dark wet rim, broad shine, sky water in the hollows, a dark wet ring in the ground round it), with the
    standing wave raised out of it. Painted once, then cut: what stands up goes to back / front, the rest lies on residue"""
    from mud_formation import lie
    from EEW import shine, water
    from WWW import shift
    E = area_ew_kit(); z, on = lie(M, calm, 1.5); z0 = z
    if up is not None: on = on | (up > 1.2); z = z + up
    if not on.any(): return
    Rl = Relief(z, on, pal, bump=1.45, lv=(.28, .52, .78, .93), gloss=.962, cream=.72)
    if not Rl.ok: return
    A = Lay(); Rl.paint(A); mud = A.a[..., 3] > 0; low = mud & ~shift(mud, 0, -1); A.put(low, BROWN[1]); A.put(mud & ~shift(mud, 0, 1) & ~low, BROWN[2]); shine(A, z, on, pal, max(calm, .5))
    if calm > .4 and wet > .05: water(A, z0, on, calm * wet)
    h, w = Rl.img.shape[:2]; Rl.img = A.a[Rl.r:Rl.r + h, Rl.c:Rl.c + w, :3].copy()
    o = on[PU:PU + H].astype(np.uint8); r1 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0) & ~on[PU:PU + H]; r2 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 7))) > 0) & ~on[PU:PU + H] & ~r1
    G = st.ground; ft = E.area_feetzone(); G.alpha = .30 * ring; G.put(r2 & ~ft, BROWN[1]); G.alpha = .55 * ring; G.put(r1 & ~ft, BROWN[1]); G.alpha = 1.0
    b0, f0 = st.back.a[..., 3] > 0, st.front.a[..., 3] > 0; Rl.paint(st.residue)
    if up is not None: Rl.paint(st.back, y1=FY, tall=up); Rl.paint(st.front, y0=FY, tall=up); st.residue.a[((st.back.a[..., 3] > 0) & ~b0) | ((st.front.a[..., 3] > 0) & ~f0)] = 0


@lru_cache(None)
def _area_ew_drops(dn):
    """drops that tear off the top of the wall: (angle, when, speed out, speed up, size) - only those whose whole flight stays clear of her"""
    E = area_ew_kit(); d = Dir(dn); q = np.random.default_rng(66); Z = E.area_zone(); out = []
    for i in range(34):
        a = q.uniform(-180, 180); t0 = 2.0 * E.area_gap(a, E.AREA_HIT[dn]) / 180 + q.uniform(.4, 1.2); v, vz, s = q.uniform(2.0, 4.5), q.uniform(3, 6.5), q.uniform(1.1, 2.2)
        ok = True
        for k in np.arange(0, 6, .5):
            r = 36 + v * k; z = 10 + vz * k - 1.5 * k * k
            if z < 0: break
            x, y = E.area_gpt(a, r); y -= z
            if Z[max(0, int(y) - 3):int(y) + 4, max(0, int(x) - 3):int(x) + 4].any(): ok = False; break
        if ok: out.append((a, t0, v, vz, s))
    return out


AREA_EW_ARMS = ((-8, 12, .9, 3.6, 1), (18, 10, .7, 3.2, 2), (40, 13, .8, 3.8, 3), (62, 9, .9, 3.2, 4), (118, 9, .9, 3.2, 5), (140, 13, .8, 3.8, 6), (162, 10, .7, 3.2, 7), (188, 12, .9, 3.6, 8),
                (-30, 10, .8, 3.4, 9), (-150, 10, .8, 3.4, 10), (-48, 8, .7, 3.0, 11), (-132, 8, .7, 3.0, 12), (90, 7, 1.0, 3.2, 13), (28, 8, .6, 3.0, 14), (152, 8, .6, 3.0, 15))       # tendrils of mud the wall throws up: angle, length, lean outward, width, phase


def area_ew_arm(a, g, L, lean, ph, droop=0.0, h0=11.0):
    """the points of a tendril grown to g (0..1) out of the top of the wall, leaning outward; droop 0..1: it bends over and sinks"""
    E = area_ew_kit(); x0, y0 = E.area_gpt(a, 37, h0); ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a)) * K; P = []
    for s in np.linspace(0, 1, 6):
        q = s * g; up = L * q * (1 - .6 * droop * q); out = (lean * L * q ** 1.6 + droop * L * .5 * q * q) * (1 + .3 * droop); wig = 1.2 * math.sin(q * 3.4 + ph) * q
        P.append((x0 + ux * out - uy * wig, y0 + uy * out + ux * wig * .5 - up))
    return P


@lru_cache(None)
def _area_ew_arms():
    """the tendrils whose whole life stays clear of her (any direction)"""
    Z = area_ew_kit().area_zone(); out = []
    for a, L, lean, w, ph in AREA_EW_ARMS:
        ok = True
        for g, dr in ((1, 0), (1, .5), (.8, 1)):
            for x, y in area_ew_arm(a, g, L, lean, ph, dr):
                m = int(w) + 2
                if Z[max(0, int(y) - m):int(y) + m + 1, max(0, int(x) - m):int(x) + m + 1].any(): ok = False
        if ok: out.append((a, L, lean, w, ph))
    return tuple(out)


def area_ew_arms(st, d, t):
    """the crown: tendrils shoot up out of the wall as it rises, a drop tears off each tip, they bend over and sink back into the mud"""
    E = area_ew_kit(); Ib, If = Ink(), Ink()
    for a, L, lean, w, ph in _area_ew_arms():
        age = t - 2.0 * E.area_gap(a, E.AREA_HIT[d.name]) / 180 - .15; g = float(np.interp(age, (0, .35, .9, 1.6, 2.4), (0, .6, 1.0, .85, 0))); dr = clamp((age - 1.0) / 1.3)
        if g < .12: continue
        P = area_ew_arm(a, g, L, lean, ph, dr); I = Ib if P[0][1] < FY else If; I.strand(P, [w * 1.15, w * .9, w * .72, w * .62, w * .66, w * .8], ((.2, .75),), root=True)          # a fat tongue of mud with a round head
        if .7 < age < 1.9: x, y = P[-1]; k = age - .7; I.drop(x + math.cos(math.radians(a)) * k * 3, y - 2 + k * k * 3, math.cos(math.radians(a)), .6, w * .55, 2.5)
    Ib.paint(st.back); If.paint(st.front)


def area_ew_spray(st, d, t):
    """the drops in flight (back / front of her by their ground point); where they land they are part of the mud already"""
    E = area_ew_kit(); Ib, If = Ink(), Ink()
    for a, t0, v, vz, s in _area_ew_drops(d.name):
        k = t - t0
        if k < 0: continue
        r = 36 + v * k; z = 10 + vz * k - 1.5 * k * k
        if z < 0: continue
        x, y = E.area_gpt(a, r); vx, vy = math.cos(math.radians(a)) * v, math.sin(math.radians(a)) * v * K - (vz - 3 * k); (Ib if y < FY else If).drop(x, y - z, vx, vy, s, 1.5 + s)
    Ib.paint(st.back); If.paint(st.front)


def area_ew_stones(st, d, t, sink=0.0, cold=False):
    """wet river stones thrown out of the wave: they arc out, land in the pools and stay there half sunk"""
    E = area_ew_kit(); P = area_ew_pools()
    for a, s, sd, w0 in AREA_EW_STONES:
        k = 99 if cold else t - 2.0 * E.area_gap(a, E.AREA_HIT[d.name]) / 180 - w0
        if k < 0: continue
        x0, y0 = E.area_gpt(a, 38); pa, pr, ps = min(P, key=lambda p: math.hypot(*(np.subtract(E.area_gpt(p[0], p[1]), (x0, y0)))))
        cx, cy = E.area_gpt(pa, pr); tx, ty = cx + math.cos(sd * 2.1) * ps * .38, cy + math.sin(sd * 2.1) * ps * .38 * K
        g = 2.0; vz = 6.0; tl = (vz + math.sqrt(vz * vz + 2 * g * 8)) / g; q = min(k, tl); z = 8 + vz * q - g / 2 * q * q; x, y = x0 + (tx - x0) * q / tl, y0 + (ty - y0) * q / tl; M = rotm(sd + q * 1.4, q * 1.1, q * .5)
        if k < tl: mudstone(st.at(y), x, y - z - s * .3, s, M, sd, cover=.32); st.shade(x + 1, y + 1, s, s * .5, .30)
        else: sunk(st.debris, x, y, s, M, sd, .12 + .3 * max(0, 1 - (k - tl) / 2) - sink * 1.2)


def area_ew_draw(d, phase, f):
    E = area_ew_kit()
    if phase == 'cast': return E.area_cast(d, f, cols=(BROWN[1], BROWN[2], BROWN[3], BROWN[4], BROWN[5]), chips=HUSK, w=6.0, e=E.area_gpt(E.AREA_HIT[d.name], 32))
    st = Stage(); st.mark('caster_feet', FX, FY); ft = E.area_feetzone()
    if phase == 'burst':
        st.mark('release_point', *E.area_gpt(E.AREA_HIT[d.name], 32))
        if f < 4: return st
        t = f - 4.0 + .5; settle = None if t < 4.8 else clamp((t - 4.8) / 7.5); M, up = area_ew_field(d, t, settle); area_ew_paint(st, M, up, clamp((t - 3) / 9), pal=WET if t < 1.6 else BROWN, ring=clamp(t / 2))
        area_ew_arms(st, d, t); area_ew_spray(st, d, t); area_ew_stones(st, d, t); Z = E.area_zone()
        for L in (st.back, st.front, st.debris): L.a[Z] = 0                    # the last stray pixel of a drop or a tendril never touches her
        st.residue.a[ft] = 0; st.ground.a[ft] = 0; return st
    if phase == 'puddle': area_ew_paint(st, area_ew_pools_field(), None, 1.0); area_ew_stones(st, None, 99, cold=True); return st
    k = (f + 1) / AREA_EW_NEND; area_ew_paint(st, area_ew_pools_field() * (1 - .8 * k ** 1.3), None, 1.0, wet=1 - k, ring=1 - k); area_ew_stones(st, None, 99, sink=clamp(k * 1.15), cold=True)
    if k > .5:
        for L in (st.residue, st.ground): L.a[..., 3] = (L.a[..., 3] * max(0, (1 - k) / .5)).astype(np.uint8)
    return st


def area_ew_meta(d, phase):
    E = area_ew_kit(); oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': 66, 'radius_y_px': round(66 * K)}
    ev = {'cast': [(1, 'anticipation'), (4, 'release')], 'burst': [(4, 'impact'), (4, 'first_contact'), (5, 'damage_pulse'), (7, 'damage_pulse'), (8, 'full_reach'), (AREA_EW_NB - 1, 'mud_pools_formed')], 'puddle': [], 'end': [(AREA_EW_NEND - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'puddle', 'puddle': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval}
    if phase in ('cast', 'burst'): m.update(kiana_animation='cast_area', start_together_with=['burst' if phase == 'cast' else 'cast'], note='cast and burst share one clock with her area animation: frame 4 (222 ms) is the frame in which her arm comes down and the gob hits the ground; the wall stands at radius 35 there and has rolled out to radius 66 by frame 7 (150 ms later, like the game). The game hits after 100 and 250 ms (delay 0.10 s, interval 0.15 s); a delay of 0.22 s would meet the picture')
    if phase != 'cast': m.update(damage_radius_px=66, stage_radius_px=[33, 66], stage_frames_of_burst=[4, 7], mud_pools_offset_from_feet=[[round(c - o) for c, o in zip(E.area_gpt(a, r), (FX, FY))] for a, r, s in area_ew_pools()], mud_pool_note='the four pools stand for the game\'s four mud patches (38 px right, below, left and above her). Each is drawn smaller than its patch and moved out (the one above her moved to the side) the least it takes to stay clear of her silhouette + 6 px; the offsets above are where they lie')
    return m


def area_ew_timeline(d):
    t0 = sum(AREA_EW_PH['burst'][1]); t1 = t0 + 700
    return {'len': t1 + AREA_EW_NEND * 60 + 300, 'moments': [100, 170, 230, 280, 330, 400, 500, 650, 900, t0 + 300, t1 + 400], 'hero': [(0, 'cast_area'), (950, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 0}, {'part': 'puddle', 'at': t0, 'until': t1}, {'part': 'end', 'at': t1}]}
