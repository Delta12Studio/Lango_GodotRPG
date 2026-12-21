"""III - Glacier. Tier 3 advancing front, 158 px in 6 steps of .09 s. Six rows of enormous upright ice crystals tear out of the cracking ground, each row taller than the last, then the glacier calves: the spires break into slabs and come down.
From the original: the towers (one clear hero blade, darker ones leaning out behind it, low ones at its foot), real 3D glass with clean facets, snow rolling round their feet, the frost sheet with its fern veins, the dark rift with cold light in it.
The PURE ICE kit (glassy, Blade, Chips, needle3, fall ...) is the one of the approved collection, at true game size. III_bow.py uses it too."""
from dirs import *
from sim import noise as _noise, rotm, tree, Sparks, tidyq, _LIGHT, _gx, _gy

ID, NAME, TIER = 'III', 'Glacier', 3
NS, NA, N, NB, NF, NE_ = 6, 18, 24, 24, 24, 12                        # frames: start, advance, hold (loop), shatter, frost (loop), frost_end
PH = {'start': (NS, [50, 50, 50, 50, 50, 40], False), 'advance': (NA, 45, False), 'hold': (N, 50, True), 'shatter': (NB, 50, False), 'frost': (NF, 50, True), 'frost_end': (NE_, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'advancing_ground_front', 'body': 'cast_hold'}}
REACH, STEPS = 158., 6
fog = lru_cache(None)(_noise)
def half(k): return 21 + 20 * k / STEPS                               # the game's half width of step k (1..6)
def width(u): return 21 + 20 * np.clip(np.asarray(u, float) / REACH, 0, 1)

# ------------------------------------------------------------------------------------------------ THE ICE KIT (from the approved I.py)
TONE = [hx(c) for c in ('#131a4e', '#1e3a8a', '#2f67c8', '#4f9ce6', '#8fd0f6', '#cdeefc', '#f4fdff', '#ffffff')]      # deep shadow -> specular
INK = hx('#0f1438')
MIST = [hx(c) for c in ('#869fd4', '#afc6e8', '#d7e8f7', '#f7fdff')]
GRAIN_ = [TONE[7], TONE[6], TONE[5], TONE[4]]
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def glassy(cv, x, y, N, D, s, R, ext, seed=0, up=0, clip=None, out=INK, lines=1.0, h=None, glare=None, glass=.42, edge=True, dim=0, crack=None, gw=2.6):
    """one convex piece of ice, lit from the top left. N, D = planes in its own space, s = px per unit, ext = (lo, hi) corners of its box in its own space.
    up: 0 = clear ice .. 3 = white-hot birth. h = (from, to) along the own y axis: the foot is deep, the tip is pale. glare = screen x + .6 y of a sliding highlight. crack 0..1 = how far it has split"""
    C = np.array([[a, b, c] for a in (ext[0][0], ext[1][0]) for b in (ext[0][1], ext[1][1]) for c in (ext[0][2], ext[1][2])]) @ R.T * s
    x0, y0 = int(math.floor(x + C[:, 0].min())) - 3, int(math.floor(y + C[:, 1].min())) - 3; x1, y1 = int(math.ceil(x + C[:, 0].max())) + 4, int(math.ceil(y + C[:, 1].max())) + 4
    x0, y0, x1, y1 = max(x0, -4), max(y0, -4), min(x1, W + 4), min(y1, H + 4)
    if x1 - x0 < 3 or y1 - y0 < 3: return None
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); u, v = (xx - x) / s, (yy - y) / s; n = N @ R.T
    front = np.full(u.shape, 99, np.float32); back = np.full(u.shape, -99, np.float32); fid = np.zeros(u.shape, np.int16); bid = fid.copy(); ok = np.ones(u.shape, bool)
    for i in range(len(D)):
        a, b, c = n[i]; hh = D[i] - a * u - b * v
        if c > 1e-3: z = hh / c; k = z < front; front[k] = z[k]; fid[k] = i
        elif c < -1e-3: z = hh / c; k = z > back; back[k] = z[k]; bid[k] = i
        else: ok &= hh >= 0
    on = ok & (front > back)
    if clip is not None: on &= clip[np.clip(yy.astype(int), 0, H - 1), np.clip(xx.astype(int), 0, W - 1)]
    if s > 4: on = cv2.medianBlur(on.astype(np.uint8), 3).astype(bool)
    if on.sum() < 3: return None
    sh = .40 + .58 * (n @ _LIGHT); t = sh[fid] * (1 - glass) + glass * (.35 + .65 * sh[bid]) + .16 * glass
    P = np.stack([u, v, np.clip(front, -40, 40)], -1) @ R
    if h is not None: t = t + .20 * (np.clip((P[..., 1] - h[0]) / (h[1] - h[0]), 0, 1) - .55)
    if lines and s > 6:                                             # long clean reflections that run along the crystal and stay glued to it
        tx = N[fid]; q = -tx[..., 2] * P[..., 0] + tx[..., 0] * P[..., 2]; w_ = min(2.2, 9 / s + .5); a = (q / w_ + fid * .37 + seed * .173 + .05 * P[..., 1]) % 1; b = np.sin(P[..., 1] * (.85 + .13 * (fid % 3)) + fid * 2.1 + seed)
        t = t + lines * (.17 * ((a < .24) & (b > -.35)) - .13 * ((a > .52) & (a < .72) & (b < .45)))
    t = (t - .56) * 1.45 + .50
    q = np.clip(t * 6, 0, 5.99).astype(np.int16) + 1; q = cv2.medianBlur(q.astype(np.uint8), 3).astype(np.int16) if s > 4 else q
    q += up - dim
    if edge and s > 3.5:
        rl = lambda a: np.roll(np.roll(a, 1, 0), 1, 1); e = on & (fid != rl(fid)) & rl(on) & (sh[fid] < sh[rl(fid)] + .9) & (t > .34); e = e & (cv2.filter2D(e.astype(np.uint8), -1, np.ones((3, 3), np.uint8)) > 2); q[e] = np.maximum(q[e] + 1, 5 + (up > 0) - dim); rim = on & ~rl(on) & (t > .30); q[rim] += 1
    if glare is not None: g = xx + .6 * yy - glare; q[on & (np.abs(g) < gw)] = 7; q[on & (np.abs(g - gw * 2.3) < gw * .46)] = 6
    q = np.clip(q, 0, 7)
    if crack:                                                         # a white split with a deep edge, it opens from the foot to the tip
        hi, lo = ext[1][1], ext[0][1]; zig = P[..., 0] + .34 * np.abs((P[..., 1] * .75 + seed * .37) % 2 - 1) - .16 + .25 * np.sin(P[..., 1] * .5 + seed); far = (hi - P[..., 1]) / (hi - lo) < crack
        c = on & far & (np.abs(zig) < .62 / s + .02); q[c] = 7; c2 = on & far & np.roll(c, 1, 1) & ~c; q[c2] = 1
    if out is not None: cv.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, out, x0, y0)
    for i in np.unique(q[on]): cv.put(on & (q == i), TONE[i], x0, y0)
    return x0, y0, on


@lru_cache(None)
def blade_planes(seed, sides, tip, flat=1.0):
    """a blade of ice along -y: uneven sides and a chisel tip that is never centred. The tip sits at y = 0, the body goes on downwards (+y): cut it where you need it"""
    r = np.random.default_rng(seed); N, D = [], []; a0 = r.uniform(0, 6.28)
    for i in range(sides): a = a0 + (i + r.uniform(-.22, .22)) * 2 * math.pi / sides; n = np.array([math.cos(a), 0, math.sin(a) / flat]); l = np.linalg.norm(n); N.append(n / l); D.append(r.uniform(.80, 1.0) / l)
    for i in range(sides): a = a0 + (i + .5 + r.uniform(-.3, .3)) * 2 * math.pi / sides; t = tip * r.uniform(.72, 1.35); n = np.array([math.cos(a), -t, math.sin(a) / flat]); l = np.linalg.norm(n); N.append(n / l); D.append(0.0)
    return np.array(N), np.array(D)


def shoot(k, hit=1.12): return 0 if k < 0 else (.60, hit, 1 + (hit - 1) * .35, .985, 1.0)[min(int(k), 4)]      # how far a crystal is out of the ground, k frames after it broke through


class Blade:
    """one crystal standing on (x, y). ln, w in px, lean in radians (+ = right), tip = sharpness (.1 needle .. .5 stubby). Born at frame t0, breaks (or melts) at t1"""
    def __init__(s, x, y, ln, w, lean=0.0, tip=.28, seed=0, t0=0, t1=999, sides=5, tilt=.30, dim=0, flat=1.0, hit=1.12):
        s.x, s.y, s.ln, s.w, s.lean, s.seed, s.t0, s.t1, s.dim, s.tilt, s.hit = x, y, ln, w, lean, seed, t0, t1, dim, tilt, hit; s.N, s.D = blade_planes(seed, sides, tip, flat); s.turn = seed * .77; s.frag = None
        s.R = rotm(0, 0, lean) @ rotm(-tilt, 0, 0) @ rotm(0, s.turn, 0)

    def top(s, g=1.0): v = s.R @ np.array([0, -s.ln * g, 0]); return s.x + v[0], s.y + v[1]

    def piece(s, cv, lo, hi, x, y, R, cut=(), sc=1.0, **k):
        """the part between lo and hi (px from the TIP, downwards), drawn round its own middle at (x, y)"""
        w = s.w; m = np.array([0, (lo + hi) / 2 / w, 0]); N, D = [s.N], [s.D - s.N @ m]
        for n, d in cut: n = np.array(n, float); n /= np.linalg.norm(n); N.append(n[None]); D.append(np.array([d / w * n[1] - n @ m]))
        e = (hi - lo) / 2 / w + .5; return glassy(cv, x, y, np.concatenate(N), np.concatenate(D), w * sc, R, ((-1.15, -e, -1.15), (1.15, e, 1.15)), seed=s.seed, h=(s.ln / w - m[1], -m[1]), dim=s.dim, **k)

    def draw(s, cv, g=1.0, up=0, **k):
        L = s.ln * g
        if L < 2: return
        v = s.R @ np.array([0, -L / 2, 0]); s.piece(cv, 0, L, s.x + v[0], s.y + v[1], s.R, cut=(((0, 1, 0), L),), up=up, **k)

    def foot(s, cv, g=1.0): g = min(1, g); cv.shadow(s.x + s.w * .7 + s.ln * .05, s.y + 1, (s.w * 1.5 + s.ln * .07) * g, s.w * .75 * g)

    def shards(s, n, kick=(0, 0), r=None, floor=(-4, 5), up=(0, 3), spin=.35, g=1.5, side=1.6):
        """breaking: the crystal IS its pieces. Cut into slabs along its length, every slab then falls by itself"""
        r = np.random.default_rng(s.seed + 900) if r is None else r; c = np.sort(np.clip((np.arange(1, n) + r.uniform(-.28, .28, n - 1)) / n, .04, .96)) * s.ln; c = np.concatenate([[0], c, [s.ln]]); s.frag = []
        nn = [None] + [np.array([r.uniform(-.55, .55), 1, r.uniform(-.55, .55)]) for _ in range(n - 1)] + [np.array([0, 1, 0.])]
        for i in range(n):
            lo, hi = c[i], c[i + 1]; cut = ([(-nn[i], lo)] if i else []) + [(nn[i + 1], hi)]; v = s.R @ np.array([0, -(s.ln - (lo + hi) / 2), 0]); hgt = 1 - (lo + hi) / 2 / s.ln
            s.frag.append(dict(i=i, lo=lo, hi=hi, cut=cut, path=fall(r, v[0], -v[1], kick[0] * (.4 + hgt) + r.uniform(-side, side), kick[1] * (.4 + hgt) + r.uniform(*up) * (.3 + hgt), s.lean, s.turn, (hi - lo) / 2, s.w, g, spin * r.choice((-1, 1)) * r.uniform(.5, 1.2), r.uniform(*floor))))
        return s

    def frag_at(s, q, a, sc=1.0, up=0):
        """one slab, a frames after the break: (ground y, how high, draw function)"""
        x, z, az, ro, tl, dy = q['path'][min(a, len(q['path']) - 1)]; gy = s.y + dy * min(1, a / 3); low = .55 * clamp((a - s.landed(q) + 1) / 4) if q['i'] == 0 else 0; z *= 1 - low; R = rotm(0, 0, az) @ rotm(-s.tilt * tl, 0, 0) @ rotm(0, ro, 0)
        def one(cv):
            cv.shadow(s.x + x + 1, gy + 1, ((q['hi'] - q['lo']) * .42 + 2) * sc, (s.w * .5 + 1) * sc * (1 - low * .6)); s.piece(cv, q['lo'], q['hi'], s.x + x, gy - z * (sc if z < s.w * 1.2 else 1), R, cut=q['cut'], up=up, sc=sc)
        return gy, z, one

    def landed(s, q): return next((i for i, p in enumerate(q['path']) if p[4] == 0), 30)


def fall(r, x, z, vx, vz, az, ro, half, w, g, sp, dy, n=34):
    """flight of one slab: (x, height, axis angle, roll, tilt share, floor offset) per frame. It drops, knocks once, and ends up lying flat"""
    out = []; rest = w * .55; down = False; sr = sp * 1.6; goal = None
    for i in range(n):
        out.append((x, max(z, rest), az, ro, 0.0 if down and goal is not None and abs(az - goal) < .3 else 1.0, dy))
        x += vx; z += vz; vz -= g; az += sp; ro += sr; low = rest + half * abs(math.cos(az)) * (.9 if not down else 0)
        if z <= low or z <= rest:
            if not down: down = True; vz = min(4.5, -vz * .24) if vz < -3 else 0; vx = vx * .45 + sp * 2; goal = round((az - math.pi / 2) / math.pi) * math.pi + math.pi / 2 + r.uniform(-.16, .16)
            elif z <= rest: vz = 0; vx *= .45; sr *= .35
            z = max(z, rest)
        if down: sp = 0; az += (goal - az) * .42; vx *= .86
    return out


@lru_cache(None)
def chip_planes(seed):
    """a loose splinter: short prism, both ends broken off at an angle"""
    r = np.random.default_rng(seed); N, D = [], []; k = int(r.integers(3, 5)); a0 = r.uniform(0, 6.28); L = r.uniform(1.5, 2.6)
    for i in range(k): a = a0 + (i + r.uniform(-.2, .2)) * 2 * math.pi / k; N.append([math.cos(a), r.uniform(-.12, .12), math.sin(a)]); D.append(r.uniform(.55, .85))
    for sg in (-1, 1):
        for _ in range(2): n = np.array([r.uniform(-1, 1) * 1.3, sg, r.uniform(-1, 1) * 1.3]); l = np.linalg.norm(n); N.append(n / l); D.append(L * r.uniform(.8, 1) / l)
    return np.array(N), np.array(D), L


class Chips:
    """loose splinters on real arcs: they tumble, land and melt away"""
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.L = []

    def add(s, f, n, x, y, z=(0, 8), ang=(0, 2 * math.pi), sp=(2, 6), up=(4, 9), size=(2, 5), g=1.5, spread=4, spin=.5, push=(0, 0)):
        r = s.r
        for i in range(n):
            a = r.uniform(*ang); v = r.uniform(*sp); sz = r.uniform(*size); sd = int(r.integers(1, 9999)); fx, fy = x + r.normal(0, spread), y + r.normal(0, spread * K); L = chip_planes(sd)[2]
            P = fall(r, 0, r.uniform(*z), math.cos(a) * v + push[0], r.uniform(*up), r.uniform(0, 6.28), r.uniform(0, 6.28), sz * L * .8, sz, g, r.uniform(.5, 1) * spin * r.choice((-1, 1)), math.sin(a) * v * K * 6 + push[1] * 6); s.L.append((f, fx, fy, sz, sd, P))
        return s

    def draw(s, cv, f, melt=3, top=1):
        o = []
        for t, x, y, sz, sd, P in s.L:
            k = int(f - t)
            if k < 0: continue
            ld = next((i for i, p in enumerate(P) if i > 1 and p[1] <= sz * .55 + .01), 30); sc = sz * clamp(1 - (k - ld) / melt) if k > ld else sz
            if sc < 1.1: continue
            p = P[min(k, len(P) - 1)]; gy = y + p[5] * min(1, k / 8); o.append((gy, x + p[0], gy - p[1], sc, sd, p, k))
        for gy, X, Y, sc, sd, p, k in sorted(o, key=lambda q: q[0]):
            N, D, L = chip_planes(sd); cv.shadow(X, gy + 1, sc * (1.1 if p[1] < 6 else .8), sc * .5); glassy(cv, X, Y, N, D, sc, rotm(0, 0, p[2]) @ rotm(.4 + p[3] * .5, 0, 0) @ rotm(0, p[3], 0), ((-1.2, -L, -1.2), (1.2, L, 1.2)), seed=sd % 50, up=2 if k < 2 else top, lines=0, edge=sc > 3.4)


def needle3(cv, x, y, ang, L, w, roll=0.0, seed=4, up=0, tail=.5, tip=.16, sides=5, pitch=-.18, **k):
    """a loose crystal pointed at both ends, nose at (x, y), flying towards the screen angle ang and turning round its own axis"""
    N, D = blade_planes(seed, sides, tip); n2 = np.array([[a, t, c] for a, t, c in zip(N[:sides, 0], [tail] * sides, N[:sides, 2])]); n2 /= np.linalg.norm(n2, axis=1)[:, None]; l = L / w; N = np.concatenate([N, n2]); D = np.concatenate([D, n2[:, 1] * l]); m = np.array([0, l / 2, 0])
    R = rotm(0, 0, ang + math.pi / 2) @ rotm(pitch, 0, 0) @ rotm(0, roll, 0); c = math.cos(pitch); return glassy(cv, x - math.cos(ang) * L / 2 * c, y - math.sin(ang) * L / 2 * c, N, D - N @ m, w, R, ((-1.2, -l / 2, -1.2), (1.2, l / 2, 1.2)), seed=seed, up=up, h=(l / 2, -l / 2), **k)


# ------------------------------------------------------------------------------------------------ snow and mist
class Off:
    """a layer seen through a window"""
    def __init__(s, cv, x0, y0): s.cv, s.x0, s.y0 = cv, x0, y0
    def put(s, m, c, x0=0, y0=0): s.cv.put(m, c, x0 + s.x0, y0 + s.y0)


def puffs(cv, P, cols=MIST, cut=.30, soft=.7, speck=10, w=0.0, seed=7, amp=2.0):
    """P = [(x, y, radius, strength)]: snow and mist as one rolling body, light from the top left. w = place in the loop: the lumps roll upwards and are back after one round"""
    P = [p for p in P if p[2] > 1.2 and p[3] > .34]
    if not P: return
    x0, x1 = int(min(p[0] - p[2] * 1.5 for p in P)) - 10, int(max(p[0] + p[2] * 1.5 for p in P)) + 11; y0, y1 = int(min(p[1] - p[2] for p in P)) - 12, int(max(p[1] + p[2] for p in P)) + 11
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); wx = wavp(seed, xx / 9, yy / 8 + w * 4, 32, 4) * amp; wy = wavp(seed + 1, xx / 9, yy / 8 + w * 4, 32, 4) * amp * .7; G = np.zeros(xx.shape, np.float32); tn = wavp(seed + 2, xx / 5, yy / 4.5 + w * 7, 32, 7) if any(p[3] < .95 for p in P) else 0
    for x, y, r, k in P: q = np.sqrt(((xx + wx - x) / (r * 1.15)) ** 2 + ((yy + wy - y) / (r * .86)) ** 2); G = np.maximum(G, np.sqrt(np.clip(1 - q * q, 0, 1)) * (k if k >= .95 else k + (1 - k) * (.75 * tn - .35)))      # old mist (k < 1) is torn by the air before it vanishes
    cloud(Off(cv, x0, y0), np.clip(G, 0, 1), cols, cut=cut, speck=speck, soft=soft)


# ------------------------------------------------------------------------------------------------ the wall
#        step  u    side  height     side: -1 = far side (N, S: left), +1 = near side (N, S: right), as a share of the half width. Placed by hand for each view
WALLS = {
    'side': [(1, 25, .10, 20), (2, 45, .72, 27), (2, 49, -.60, 38), (3, 69, .98, 31), (3, 73, -.22, 56), (4, 94, .70, 43), (4, 98, -.85, 66), (5, 119, 1.0, 37), (5, 123, -.15, 81), (6, 146, .62, 60), (6, 149, -.55, 95)],
    'N': [(1, 45, -.66, 14), (1, 44, .74, 18), (2, 48, -.30, 32), (2, 46, .95, 22), (3, 71, .38, 50), (3, 69, -.95, 32), (4, 96, -.28, 66), (4, 94, .92, 41), (5, 121, .30, 80), (5, 118, -.92, 52), (6, 146, -.30, 96), (6, 148, .78, 70)],
    'S': [(1, 32, .62, 12), (1, 33, -.55, 14), (2, 50, .20, 22), (2, 47, -.95, 18), (3, 72, -.45, 36), (3, 70, .85, 27), (4, 95, .35, 50), (4, 93, -.98, 35), (5, 119, -.40, 64), (5, 117, .98, 42), (6, 145, .28, 92), (6, 148, -.72, 62)],
    'NE': [(1, 33, .22, 18), (2, 52, -.50, 33), (2, 45, .80, 24), (3, 71, .10, 50), (3, 67, .98, 28), (4, 96, -.35, 66), (4, 93, .90, 38), (5, 121, .50, 74), (5, 117, -1.0, 50), (6, 147, -.45, 98), (6, 144, .90, 60)],
    'SE': [(1, 27, -.10, 15), (2, 48, .55, 24), (2, 46, -.80, 28), (3, 70, -.20, 42), (3, 72, .98, 27), (4, 94, -.85, 52), (4, 96, .75, 40), (5, 119, .30, 70), (5, 121, 1.05, 30), (6, 147, -.15, 94), (6, 143, -1.0, 62), (6, 150, .78, 48)]}
#        loose low crystals on the rim: step, u, side, height
LOW = [(1, 44, -.50, 8), (2, 54, -1.1, 11), (2, 56, 1.12, 9), (3, 60, -1.12, 12), (4, 84, 1.14, 13), (4, 106, -1.16, 15), (5, 108, 1.16, 11), (5, 131, -1.12, 18), (6, 134, 1.14, 14), (6, 155, .05, 17), (6, 152, 1.14, 12)]
TALL = {'N': .84, 'NE': .92, 'E': 1.0, 'SE': .94, 'S': .90, 'SW': .94, 'W': 1.0, 'NW': .92}      # heights per view: 95 px in the side view is the tallest


class Wall:
    """every crystal of the glacier for one direction: towers = dicts with step k, born t0, breaks t1, x, y, u, h and the blades B"""
    def __init__(s, d):
        s.d = d; sg = 1 if d.dx > .1 or d.name == 'N' else -1; kind = 'side' if abs(d.dx) > .9 else d.name if abs(d.dx) < .1 else 'NE' if d.away else 'SE'; s.towers = []; base = 100 + 37 * list(DIRS).index(d.name)
        for i, (k, u, sd, h) in enumerate(WALLS[kind]):
            x, y = d.P(u, sd * half(k) * sg); h *= TALL[d.name]; first = not any(t['k'] == k for t in s.towers); s.towers.append(s.tower(k, x, y, u, h, 2 * (k - 1) + (not first), base + i, .05 * d.dx + (.05 * sd if abs(d.dx) < .9 else 0)))
        for i, (k, u, sd, h) in enumerate(LOW):
            if kind == 'NE' and k == 2 and sd < 0: u, sd = u + 16, -.95           # not behind her head
            x, y = d.P(u, sd * half(k) * sg); r = np.random.default_rng(base + 50 + i); a = .30 * d.ax * sd * sg + r.uniform(-.10, .10); b0 = 2 * (k - 1) + 1; w = 2.4 + .10 * h; m = 1 if i % 2 else -1
            B = [Blade(x, y, h, w, a, tip=.26, seed=base + 60 + i, t0=b0, hit=1.2), Blade(x + (w * 1.3 + 1) * m, y + 2, h * .55, w * .8, a + .35 * m, tip=.3, seed=base + 80 + i, t0=b0 + 1, hit=1.2)]; s.towers.append(dict(k=k, t0=b0, t1=s.breaks(k) + 1, x=x, y=y, u=u, h=h, B=B, low=True))

    @staticmethod
    def breaks(k): return (1, 2, 4, 5, 7, 8)[k - 1]

    def tower(s, k, x, y, u, h, t0, seed, lean):
        """one hero blade, darker ones leaning out behind it, low ones at its foot"""
        r = np.random.default_rng(seed); w = 2.4 + h * .075 + h * h * .00024; m = 1 if seed % 2 else -1; q = int(r.integers(0, 400)); j = lambda: r.uniform(.92, 1.08); t1 = s.breaks(k) + int(t0 % 2); tilt = .26 + .06 * s.d.dy
        B = lambda dx, dy, l, ww, a, tip, i, dim, dl=0: Blade(x + dx * w, y + dy * (.35 + h / 160), h * l * j(), max(2.4, ww * w), lean + a, tip=tip, seed=q + i, t0=t0 + dl, dim=dim, hit=1.10, tilt=tilt)
        L = [B(0, 0, 1.0, 1.0, .03 * m, .17, 1, 0), B(-.95 * m, -4, .66, .62, -.17 * m, .17, 2, 1), B(1.0 * m, -3, .48, .56, .21 * m, .18, 3, 1, 1)]
        if h > 24: L += [B(-1.25 * m, 4, .34, .50, -.34 * m, .22, 4, 0, 1), B(1.25 * m, 5, .25, .46, .42 * m, .24, 5, 0, 1)]
        if h > 40: L += [B(.15 * m, 7, .15, .42, .12 * m, .36, 6, 0, 1)]
        kick = (1.6 * s.d.dx, 0); fl = (-5 + 5 * s.d.dy, 7 + 5 * s.d.dy); L[0].shards(2 + int(h // 26), kick, r, side=2.2 + h * .02, g=3.2 + h * .016, up=(-1, 3), spin=.22, floor=fl)
        if h > 34: L[1].shards(2, (kick[0] - 2 * m, 0), r, side=2, g=3.6, up=(-1, 2), spin=.28, floor=fl)
        return dict(k=k, t0=t0, t1=t1, x=x, y=y, u=u, h=h, B=L, low=False)


@lru_cache(None)
def wall(name): return Wall(Dir(name))


def front_at(f, d):
    """the furthest crystal foot that stands at frame f of the advance, px along the cast"""
    return max([t['u'] + t['B'][0].w for t in wall(d.name).towers if t['t0'] <= f] or [0])


# ------------------------------------------------------------------------------------------------ the ground: frost sheet and rift
NEAR = 20                                                             # px in front of her feet where the ice begins: nothing under her, nothing behind her heels
LAND = {'N': 78, 'NE': 74, 'NW': 74}                                   # where the blast from her hand strikes the ground; farther when it runs up the screen, else the raised hand would hide it
def land(d): return LAND.get(d.name, 46)
def mouth(d, u): return 5 + np.clip(u - NEAR, 0, 200) * .30 + np.clip(u - 44, 0, 200) * 1.2 if d.name == 'N' else 5 + np.clip(u - 29, 0, 200) * 1.15 if d.away else 5 + np.clip(u - NEAR, 0, 200) * 1.15      # the ice starts narrow and opens: to the north it stays hidden behind her body until it is past her head


SHEET = [hx(c) for c in ('#35498a', '#5a7cba', '#86aad8', '#a9c9e8', '#d6ecf9')]      # rim, inner rim, body, lit body, lit veins


@lru_cache(None)
def sheetmap(name):
    """-> (T, vein, lit): T = how far along the cast (px) the frost has come when it reaches this pixel, vein = px to the nearest vein, lit = the clear ice in the middle.
    One long frost feather: a stem along the cast, barbs to both sides, barbs on the barbs. All of them make the outline, only the big ones are drawn as veins"""
    d = Dir(name); r = np.random.default_rng(141); t = np.full((H, W), 999, np.float32); im = np.ones((H, W), np.uint8); ve = im.copy()
    def stem(u, v, a, L, t0, rank, show):
        n = max(3, int(L / 3)); st = L / n; b = r.uniform(-.25, .25) / n
        for i in range(n):
            u2, v2 = u + math.cos(a) * st, v + math.sin(a) * st
            for j in range(5):
                q = j / 4; X, Y = d.P(lerp(u, u2, q), lerp(v, v2, q)); X, Y = int(round(X)), int(round(Y))
                if 0 <= X < W and 0 <= Y < H:
                    im[Y, X] = 0; t[Y, X] = min(t[Y, X], t0 + st * q)
                    if show and rank: ve[Y, X] = 0
            u, v, a, t0 = u2, v2, a + b, t0 + st * (1 if rank == 0 else .6)
            if rank == 1 and i % 3 == 2 or rank == 2 and i == 2:
                for sg in (-1, 1): l = L * (.40 if rank == 1 else .3) * (1 - i / n) * r.uniform(.7, 1.2) + 2; l > 4 and stem(u, v, a + sg * r.uniform(.8, 1.1), l, t0, rank + 1, show and rank == 1 and sg == (1 if i % 2 else -1))
    stem(NEAR + 2, 0, 0, 144, NEAR + 2, 0, True); p = NEAR + 6.; m = 0
    while p < 164:
        for sg in (-1, 1): q = p + r.uniform(-3, 5); stem(q, 0, sg * r.uniform(.62, 1.02), (width(q) + 14) * r.uniform(.92, 1.38) * (1 if q < 132 else .78 if q < 150 else .5), q + 2, 1, (m + (sg > 0)) % 2 == 0)
        p += 9; m += 1
    ds, lab = cv2.distanceTransformWithLabels(im, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(im == 0); near = np.zeros(lab.max() + 1, np.float32); near[lab[ys, xs]] = t[ys, xs]
    u, v = d.field(); rag = 9 * fog(9, 22, 3); body = (np.abs(v) < width(u) * .80 + rag) & (u > NEAR + .4 * rag) & (u < 152 + rag); T = np.where(ds < 2.7, near[lab] + ds * 1.6, 999); T = np.where(body, np.minimum(T, u + 4 + 8 * fog(8, 20, 2) + .010 * v * v), T)
    T = np.where((u > 163 + 7 * fog(10, 14, 2)) | (u < (29 if d.away else NEAR - 1)) | (np.abs(v) > np.minimum(mouth(d, u) + .45 * rag, width(u) + 4 + .5 * rag + .35 * np.clip(u - 55, 0, 99))), 999, T); return T.astype(np.float32), ve == 0, (np.abs(v) < width(u) * .50 + 1.3 * rag) & (u > 16 + rag + .3 * np.abs(v)) & (u < 146 + rag)


def sheet(st, d, reach, gone=0.0, ring=0):
    """draw the frost as far as it has come. gone 0..1: it thaws from the rim inwards and breaks into islands"""
    if reach < 8: return
    Tm, ve, lit_ = sheetmap(d.name); on = tidyq(cv2.medianBlur((Tm < reach).astype(np.uint8), 3), 16, 12) > 0; lay = st.ground
    if ring: u, v = d.field(); on &= np.hypot(u - land(d), v) + 5 * fog(11, 12, 2) < ring           # it spreads from the point where the blast strikes
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 9 * fog(12, 34, 2); on = on & (e > -8 + (e.max() + 7) * gone); on = tidyq(on.astype(np.uint8), 20, 14) > 0
    if not on.any(): return
    e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); q = np.where(e < 1.3, 0, np.where(e < 3.6 + 1.8 * fog(18, 16, 2), 1, 2)); q[(q == 2) & lit_ & (e > 5)] = 3; young = (Tm > reach - 10) & (e > 1.2) & (reach < 190); q[young] = np.minimum(q[young] + 1, 3); q[ve & (q > 0)] += 1
    for i, c in enumerate(SHEET): lay.put(on & (q == i), c)


@lru_cache(None)
def rift(name):
    d = Dir(name); T = tree(6, (36 if d.away else 30, 0), (166, 5), jag=.11, forks=5, wob=0, depth=2); return [([(d.P(*p), p[0]) for p in P], rk) for P, rk in T]


def fissure(st, d, run, heal=0.0, hot=1.0):
    """the ground splits: a dark rift with cold light in its depth. run = px along the cast it has come, heal 0..1 = it closes again"""
    lay = st.ground; on = lay.on()
    for pas, (col, off) in enumerate(((hx('#171430'), 0), (TONE[2] if hot < .7 else TONE[3], 1.5), (TONE[5], 2.6))):
        if pas == 2 and hot < .9: continue
        for P, rk in rift(d.name):
            n = len(P)
            for i in range(n - 1):
                (a, ua), (b, ub) = P[i], P[i + 1]
                if ua > run: break
                w = (3.6, 2.2, 1.5)[rk] * (1 - .6 * i / n) * min(1, (run - ua) / 16 + .3) * (1 - heal) - off
                if w > .35: lay.line([a, b], col, max(1, int(round(w))))
    lay.cut(~on)                                                      # it only opens where the frost is


# ------------------------------------------------------------------------------------------------ putting it together
def mistbed(d, f, phase):
    """-> per depth band [(y, [(x, y, r, k)], band)]: the snow at the feet (settled) and the mist that drifts out of it (born again and again)"""
    wl = wall(d.name); bands = {}
    for i, t in enumerate(wl.towers):
        w = t['B'][0].w; L = bands.setdefault(round((t['y'] + 4) / 15), []); age = f - t['t0'] if phase == 'advance' else 99; k = 0 if age < 0 else 1.0
        if phase == 'shatter': k = clamp(1 - (f - t['t1'] - 2) / 7)
        r = np.random.default_rng(400 + i)
        m_ = 3 if t['low'] else 5 + int(w > 6)
        for j in range(m_):                                           # settled snow, a ragged collar round the foot; thrown up at the birth, then it sinks back
            a = (2 * (j + .5) / m_ - 1) * 1.65 + r.uniform(-.22, .22); R_ = (1.0, .62, .84, .55, .95, .7)[(j * 2 + i) % 6] * (w * .62 + 1.9); g = min(5, max(0, age)); up = (0.9, 1.5, 1.35, 1.15, 1.05, 1.0)[g]; hop = (2, 6, 6, 4, 2, 0)[g] * (.5 + w / 12)
            L.append((t['x'] + a * w * (1 + .25 * (up - 1)), t['y'] + 2.2 + (.42 - .30 * a * a) * w * .8 + r.uniform(-.8, .8) - hop * .5, R_ * up * (k ** .5 if k < 1 else 1), min(1, k * 1.3)))
        if t['low']: continue
        n = 2 if w > 5 else 1
        T, rel, stop = (f - NA, t['t0'] + 2 - NA, None) if phase == 'advance' else (f, None, 0) if phase == 'shatter' else (f, None, None)
        for c, age_, life, q in cyc(T, N, n, (12, 17), 70 + i, rel, stop):      # drifting mist: rolls out of the snow, along the cast, lifts a little and thins out
            u_ = age_ / life; s_ = q.uniform(-1.6, 1.6); L.append((t['x'] + s_ * w + (d.dx * 7 + (6 if s_ > 0 else -6)) * u_, t['y'] + 4 + (d.dy * 4 + 2) * u_ - 5 * u_ ** 1.5, q.uniform(.7, 1.0) * (w * .6 + 3) * math.sin(math.pi * (u_ * .9 + .08)) ** .6, .75))
        if phase == 'shatter':                                        # the calving: a burst of snow that rises and tears
            a = f - t['t1'] - 1
            if 0 <= a < 11:
                for j in range(5): th = j * 1.26 + i; sp = 1 - .74 ** a; L.append((t['x'] + math.cos(th) * w * (1 + 1.7 * sp), t['y'] - 2 + math.sin(th) * w * .5 * (1 + sp) - (6 + .18 * t['h']) * sp * (.5 + .5 * ((j * 7) % 5) / 4) - .8 * a, (w * .75 + 3) * (.65 + .7 * sp) * clamp((13 - a) / 8) ** .5, clamp(1.15 - a / 14)))
    return [(max(p[1] for p in L) if L else 0, L, b) for b, L in sorted(bands.items())]


@lru_cache(None)
def chips(name, phase):
    d = Dir(name); C = Chips(31 if phase == 'advance' else 57); S_ = Sparks(51 if phase == 'advance' else 77)
    for t in wall(name).towers:
        if t['low']: continue
        h = t['h']
        if phase == 'advance': C.add(t['t0'], 1 + (h > 30) + (h > 60), t['x'], t['y'] + 1, size=(1.5, 2.2 + h * .012), up=(4, 6.5 if t['k'] == 6 else 6 + h * .04), sp=(1.5, 4), g=2.7, spread=4, push=(1.5 * d.dx, 1.5 * d.dy)); S_.add(t['t0'], 3, t['x'], t['y'] - h * .4, ang=(-2.6, -.5), speed=(2.5, 6), life=(4, 6), g=.35, drag=.91, spread=5, size=(1, 1))
        else: C.add(t['t1'], 2 + (h > 50), t['x'], t['y'], z=(h * .2, h * .7), size=(1.6, 3.2), up=(0, 4), sp=(1, 4), g=1.9, spread=4); S_.add(t['t1'], 4, t['x'], t['y'] - h * .6, ang=(-3.0, -.1), speed=(2, 6), life=(5, 8), g=.35, drag=.92, spread=6, size=(1, 1))
    return C, S_


@lru_cache(None)
def rubble(name):
    """the slabs that stay on the ground: mostly the sharp tips, only where the frost is: [(blade, slab, break frame, number)]"""
    out = []; i = 0; d = Dir(name)
    for t in wall(name).towers:
        for b in t['B']:
            for q in b.frag or ():
                i += 1; x, z, az, ro, tl, dy = q['path'][-1]; u, v = d.inv(b.x + x, b.y + dy); L = q['hi'] - q['lo']
                if 26 < u < 150 and not (abs(b.x + x - FX) < 17 and FY - 62 < b.y + dy < FY + 3) and abs(v) < width(u) * .9 and L > 8 and (q['i'] == 0 and i % 3 or L > b.w * 2.3 and i % 2) and not any(math.hypot(b.x + x - o[0], (b.y + dy - o[1]) * 1.7) < 15 for *_, o in out): out.append((b, q, t['t1'], i, (b.x + x, b.y + dy)))
    return out


def lying(st, d, gone=0.0):
    for b, q, t1, i, o in sorted(rubble(d.name), key=lambda k: k[0].y):
        sc = clamp(1 - gone * (1.1 + .5 * ((i * 5) % 7) / 6)) * .9
        if sc > .28: b.frag_at(q, 33, sc)[2](st.residue)


def twinkle(st, d, f, n=9):
    """small cold glints on the frost"""
    for i, age, life, r in cyc(f, NF, n, 6, 88):
        u = r.uniform(30, 150); v = r.uniform(-.8, .8) * np.minimum(width(u), mouth(d, u)); x, y = d.P(u, v); k = (0, 1, 2, 2, 1, 0)[int(age)]; L = st.residue; L.px(x, y, TONE[7])
        if k: L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])


def wisps(st, d, T, rel=None, stop=None):
    """cold mist over the frost: thin lumps that lift off, drift and vanish"""
    P = {}
    for i, age, life, r in cyc(T, NF, 7, (13, 18), 61, rel, stop):
        k = age / life; u = r.uniform(32, 148); v = r.uniform(-.9, .9) * np.minimum(width(u), mouth(d, u)); x, y = d.P(u, v); sg = 1 if r.random() < .5 else -1; e = math.sin(math.pi * (k * .92 + .06)) ** .7; L = P.setdefault(y + 4 < FY, [])
        for j in range(4): L.append((x + 9 * k * sg + (j - 1.5) * 6.5 * (.6 + .5 * k), y - 9 * k ** 1.3 - (0, 2.5, 1.2, -1)[j] - j * k * sg, (3.2, 5.0, 4.2, 2.8)[j] * r.uniform(.85, 1.2) * e, 1.0 if k < .6 else 1.5 - .85 * k))
    for far, L in P.items(): puffs(st.back if far else st.front, L, w=T / NF)


def dust(lay, G, T, cut=.5, cols=MIST, least=7):
    """powder snow: G = density 0..1, T = noise that moves with it. Ragged patches, light edge top left, dark edge bottom right"""
    m = tidyq(((G > .02) & (G + T * .24 > cut)).astype(np.uint8), least, 5) > 0
    if not m.any(): return
    sh = lambda n: np.roll(np.roll(m, n, 0), n, 1); lay.put(m, cols[1]); lay.put(m & ~sh(-1), cols[0]); lay.put(m & ~sh(2) & sh(-1), cols[2]); lay.put(m & ~sh(1) & sh(-2), cols[3])


def gather(st, d, f):
    """start: cold is drawn into her hand, a crystal grows there; nothing on the ground yet. In the last frame it bursts and the blast leaves the hand"""
    x0, y0 = d.hand; lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(19); k = min(1, (f + 1) / 5)
    for i in range(15):
        a, r0, o = math.atan2(y0 - FY + 24, x0 - FX) + R.uniform(-1.5, 1.5), R.uniform(17, 34), R.uniform(0, 2.6); t = (f - o) / 2.6
        if 0 <= t < 1: q = lambda t: (x0 + math.cos(a + t * 1.3) * (r0 * (1 - t) ** 1.4 + 3), y0 + math.sin(a + t * 1.3) * (r0 * (1 - t) ** 1.4 + 3) * .85); lay.line([q(max(0, t - .22)), q(t)], TONE[6 if i % 3 else 4], 1 + (i % 4 == 0))
    if 1 <= f < 5:
        L = (0, 10, 15, 20, 25)[f]; up = (0, 3, 1, 0, 3)[f]; a0 = .12 * d.dx      # a sharp splinter hangs before her palm, smaller ones stand off from it
        for a, l, w, sd in ((-.95, .52, 1.7, 12), (.85, .60, 1.9, 15), (-.42, .66, 2.0, 22), (a0, 1.0, 3.3, 11)): e = L * l; needle3(lay, x0 + math.sin(a) * e * .62, y0 + L * .30 - math.cos(a) * e * .86, -math.pi / 2 + a, e, w * (.62 + .38 * k), seed=sd, up=up, tail=.42, tip=.15, sides=4, lines=0)
    if f == 5: blast(st, d, 0)
    st.pool(x0, y0, 12 + 8 * k, COLD, .30 * k)


BLAST = 14                                                            # frames the stream lives: 0 = last frame of `start`, 1.. = advance 0..


def strike(d):
    """where the stream from her hand hits the ground (canvas px); north and south it stays on the side of the casting hand, clear of her body"""
    x, y = d.P(land(d), 0, 2); return x + (.8 * (d.hand[0] - FX) if abs(d.dx) < .1 else 0), y


def blast(st, d, t):
    """the cast: out of her hand shoots a jagged stream of frost, splinters and white cold air, strikes the ground in front of her and feeds the ice there. t = frames since the crystal in her hand burst.
    From t = 10 it thins out, tears off the hand and is gone before `hold`"""
    if t >= BLAST + 4: return
    lay = st.cast_back if d.away else st.front; hx_, hy = d.hand; x1, y1 = strike(d); a = math.atan2(y1 - hy, x1 - hx_); ca, sa = math.cos(a), math.sin(a); L = math.hypot(x1 - hx_, y1 - hy); thin = (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, .88, .74, .58, .42)[t] if t < BLAST else 0
    head = min(1, .62 + .6 * t); tail = (0, .20, .46, .74)[max(0, t - 10)] if 10 <= t < BLAST else 0; X, Y = _gx - hx_, _gy - hy; S = X * ca + Y * sa; M = -X * sa + Y * ca; q = np.clip(S / L, 0, 1); V = 11.0 * t
    P = []                                                            # snow thrown up at the strike
    for j in range(30):
        r = np.random.default_rng(900 + j); k = (t - 1 - j * .40) / r.uniform(5, 7.5)
        if 0 <= k < 1: e = 1 - .70 ** (k * 7); b = r.uniform(-1, 1); g = 4 + 16 * e; P.append((x1 + d.dx * g * (.8 - .5 * abs(b)) + d.ax * b * g * 1.05, y1 + 1 + d.dy * K * g * (.8 - .5 * abs(b)) + d.ay * b * g * 1.05 - r.uniform(2, 9) * e + 3 * k * k, r.uniform(3.0, 5.8) * (.6 + .5 * e) * clamp(1.6 - 1.2 * k) ** .5, clamp(1.3 - .85 * k)))
    puffs(lay, P, w=t / N, seed=77)
    for j in range(13):                                               # ice splinters that spring off the ground there, nose first, on real arcs
        r = np.random.default_rng(930 + j); b = t - 1 - (0, 0, 0, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9)[j]
        if 0 <= b < 6: vx = (-1) ** j * r.uniform(1.0, 4.4) + 1.6 * d.dx; vy = -r.uniform(5.2, 8.2); g = 1.9; x, y, vy_ = x1 + vx * (b + .8), y1 + vy * (b + .8) + g * (b + .8) ** 2 / 2, vy + g * (b + .8); l = r.uniform(11, 15) * (1, 1, 1, .9, .75, .55)[b]; needle3(lay, x + math.cos(math.atan2(vy_, vx)) * l * .4, y + math.sin(math.atan2(vy_, vx)) * l * .4, math.atan2(vy_, vx), l, 2.3 * (1, 1, 1, .95, .85, .7)[b], seed=30 + j, up=2 if b < 1 else 0, tail=.42, tip=.15, sides=4, lines=0)
    if t < BLAST:
        n1 = wavp(71, (S - V) / 5, M / 2.6, 64, 32); n2 = wavp(72, (S - V) / 14, M / 1.5 + 5, 64, 32); on = (S > L * tail + 3 * n1) & (S < L * head + 4 - 1.3 * np.abs(M) + 2 * n1)
        n3 = wavp(73, (S - V) / 3.2, M / 1.9, 64, 32); G = np.where((S > 3) & on, np.clip(1.2 - np.abs(M) / (4.5 + 11 * q), 0, 1) * thin, 0); dust(lay, G, 1.1 * n1 + 1.3 * n3, .58, least=6)                      # the cold air round it, torn
        w = (2.0 + 5.2 * q) * thin; e = -99 + 0 * S
        for sd, l, off in ((1, 13, 0), (-1, 15, 6)):                  # thorns of frost along both edges, they point where the blast goes and run with it
            z = (S - V * (1 if sd > 0 else 1.08) + off) / l; big = .45 + .55 * np.abs(np.sin(np.floor(z) * 2.17 + sd)); e = np.where(M * sd >= 0, w * (.62 + 1.25 * big * (z % 1.0) ** 1.6 * np.minimum(1, q * 3.2)) - np.abs(M), e)
        m = tidyq(((e > 0) & on & (S > -1)).astype(np.uint8), 8, 2) > 0; lit = 1 if .5 * sa - .8 * ca < 0 else -1; u = M * lit / np.maximum(w, 1)                    # u < 0: the side towards the light
        rim = m & ~(cv2.erode(m.astype(np.uint8), CROSS) > 0); c = np.where(n2 + 1.1 * u > 1.15, 3, np.where(n2 + .9 * u > .55, 4, np.where(n2 + .7 * u > .05, 5, np.where(n2 + .6 * u > -.45, 6, 7))))
        for i in (3, 4, 5, 6, 7): lay.put(m & (c == i), TONE[i])
        lay.put(m & (np.abs(M + .8 * n1) < .35 + w * .16) & (q < .9), TONE[7]); lay.put(rim & (u > 0), TONE[1]); lay.put(rim & (u <= 0), TONE[2])
        for j in range(9):                                            # long splinters that race along outside of it
            r = np.random.default_rng(950 + j); k = (t + .7 - j * 1.35) * 14 / L; sd = 1 if j % 2 else -1
            if tail < k < min(1.0, head + .1): o = sd * (3.0 + 10.5 * k) * r.uniform(.85, 1.2); needle3(lay, hx_ + ca * (L * k + 8) - sa * o, hy + sa * (L * k + 8) + ca * o, a + o * .022, r.uniform(13, 17) * (.75 + .25 * min(1, k * 3)), 2.1, seed=70 + j, up=1 if k < .4 else 0, tail=.36, tip=.14, sides=4, lines=0)
    if t < 12:                                                        # the hand itself: the crystal bursts (t 0, 1), then a small crown of frost stays on it. No spike ever points back at her face or body
        out = math.atan2(hy - FY + 26, hx_ - FX); big = (18, 14, 10)[t] if t < 3 else (8, 7, 9, 7, 8, 7, 9, 6, 4)[t - 3]; R = np.random.default_rng(40 + t)
        for b in ((-1.5, -.95, -.4, .15, .7, 1.25) if t < 2 else (-1.1, -.3, .5, 1.2)):
            l = big * R.uniform(.75, 1.1); z = out + b + R.uniform(-.15, .15)
            if abs((z - a + math.pi) % (2 * math.pi) - math.pi) > .42: needle3(lay, hx_ + math.cos(z) * (l + 2), hy + math.sin(z) * (l + 2), z, l, 2.2 if t < 2 else 1.7, seed=60 + t, up=3 if t < 2 else 1, tail=.6, tip=.2, sides=4, lines=0)
        st.pool(hx_, hy, 22 if t < 3 else 16, COLD, (.5, .5, .42)[t] if t < 3 else .30)


def crystals(st, d, phase, f, items):
    wl = wall(d.name); keep = {id(r_[1]) for r_ in rubble(d.name)}
    for n_, t in enumerate(wl.towers):
        for j, b in enumerate(t['B']):
            g, up, gl, cr = 1.0, 0, None, None
            if phase == 'advance':
                a = f - b.t0
                if a < 0: continue
                g, up = shoot(a, b.hit), (3, 2, 1)[a] if a < 3 else 0
            if b.w > 3.6 and g == 1.0:                                # one glint per crystal per round, it slides down from the tip; neighbours follow each other
                tx, ty = b.top(); ph = (t['u'] / 190 + .13 * j + .07 * (n_ % 3)) % 1; q = (((f - NA if phase == 'advance' else f) / N - ph) % 1) / .34; a0 = min(tx, b.x) - b.w * 1.6 + .6 * ty; a1 = max(tx, b.x) + b.w * 1.6 + .6 * b.y; gl = a0 + (a1 - a0) * q if q < 1 else None
            if phase == 'shatter':
                a = f - t['t1']
                if a >= -1: gl = None
                if a >= 0 and b.frag:
                    for q in b.frag:
                        ld = b.landed(q); stay = id(q) in keep; sc = 1.0 - .1 * clamp((a - ld) / 4) if stay else clamp(1 - (a - ld - 1) / 5.0)
                        if sc > .28: gy, z, one = b.frag_at(q, a, sc, up=2 if a == 0 else 1 if a == 1 else 0); gy = min(gy, FY - 2) if d.away else gy; items.append((gy, lambda one=one, gy=gy, low=stay and a > 18: one(st.residue if low else st.at(gy))))
                    continue
                g = 1.0 if a < 0 else 1 - clamp((a + 1) / 5.0) ** 1.6; up = 1 if a == -1 else 0; cr = clamp((f + 3.6 - t['t1']) / 3) if a < 0 and b.w > 3.4 and a >= -3 else None
            if g <= .05: continue
            def one(b=b, g=g, up=up, gl=gl, cr=cr): L = st.at(b.y); b.foot(L, g); b.draw(L, g, up, glare=gl, crack=cr, gw=1.2 + b.w * .16)
            items.append((b.y, one))


COLD = (16, 116, 222)                                                 # the cold light on the ground
def glow(st, d, k, reach=REACH):
    for u, r in ((50, 30), (84, 46), (124, 54)):
        if u < reach - 14 and k > 0: x, y = d.P(u); st.pool(x, y, r, COLD, .22 * k)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); st.mark('strike', *strike(d)); st.mark('max_reach', *d.P(REACH)); items = []
    if phase == 'start': gather(st, d, f); return st
    if phase in ('frost', 'frost_end'):
        k = 0 if phase == 'frost' else (f + 1) / NE_; sheet(st, d, 999, k); fissure(st, d, 999, heal=clamp(k * 1.35), hot=.5); lying(st, d, k); wisps(st, d, f, stop=None if phase == 'frost' else 0)
        if phase == 'frost': twinkle(st, d, f)
        return st
    run = max(34 + 13.2 * (f + 1), land(d) + 15 + 6 * f) if phase == 'advance' else 999; sheet(st, d, run, ring=(19, 37, 56, 76, 98, 122)[f] if phase == 'advance' and f < 6 else 0);      # the ice runs outward from the point where the blast strikes
    fissure(st, d, run - 6 if run < 180 else 999, hot=1 if phase == 'advance' and f < 14 else .75 if phase != 'shatter' else max(.5, .75 - .03 * f))
    glow(st, d, (1.35 if f < 12 else 1.35 - .35 * (f - 11) / 6) if phase == 'advance' else 1 if phase == 'hold' else clamp(1 - f / 16), run)
    st.mark('front', *d.P(front_at(f if phase == 'advance' else 99, d)))
    crystals(st, d, phase, f, items)
    for y, L, b in mistbed(d, f, phase): m = (b + .5) * 15; items.append((m + 3, lambda L=L, m=m, b=b: puffs(st.at(m - 2), L, w=(f - NA if phase == 'advance' else f) / N, seed=7 + b)))
    depth(items)
    if phase == 'shatter': wisps(st, d, f - NB, rel=10 - NB)
    if phase in ('advance', 'shatter'): C, S_ = chips(d.name, phase); lay = st.back if d.away else st.debris; C.draw(lay, f); S_.draw(lay, f, GRAIN_, streak=.8)
    if phase == 'advance': blast(st, d, f + 1)
    return st


def draw(anim, d, phase, f):
    if anim == 'area': return area_iii_draw(d, phase, f)
    return forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_iii_meta(d, phase)
    rows = [{'step': k, 'centre_px': round((k - .5) * REACH / STEPS, 1), 'half_width_px': round(half(k), 1)} for k in range(1, STEPS + 1)]
    ev = {'start': [(4, 'cast')], 'advance': [(0, 'release'), (0, 'first_contact')] + [(2 * (k - 1), 'damage_pulse', rows[k - 1]) for k in range(1, STEPS + 1)] + [(10, 'full_reach')], 'hold': [], 'shatter': [(Wall.breaks(k), 'row_breaks', {'step': k}) for k in range(1, STEPS + 1)] + [(13, 'crystals_down')], 'frost': [], 'frost_end': [(NE_ - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'ground_footprint': {'shape': 'widening_strip', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_start_px': round(half(1), 1), 'half_width_at_end_px': half(6), 'rows': rows}, 'next': {'start': 'advance', 'advance': 'hold', 'hold': 'shatter', 'shatter': 'frost', 'frost': 'frost_end', 'frost_end': None}[phase],
         'tallest_crystal_px': round(max(t['h'] for t in wall(d.name).towers))}
    if phase == 'advance': m['front_px_per_frame'] = [round(float(front_at(f, d)), 1) for f in range(NA)]; m['collision'] = {'shape': 'rectangle_per_step', 'length_px': 42, 'rows': rows}
    return m


def timeline(anim, d):
    if anim == 'area': return area_iii_timeline(d)
    return {'len': 4400, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1200, 'idle')], 'moments': [150, 300, 450, 600, 900, 1500, 2550, 2800, 3700], 'clips': [{'part': 'start', 'at': 0}, {'part': 'advance', 'at': 290}, {'part': 'hold', 'at': 1100, 'until': 2300}, {'part': 'shatter', 'at': 2300}, {'part': 'frost', 'at': 3500, 'until': 3800}, {'part': 'frost_end', 'at': 3800}]}


def view(dn):
    dx, dy = DIRS[dn]; return round(150 - dx * 88), round(168 - dy * (110 if dy < 0 else 84))
VIEW = {'forward': ((300, 300), view)}


# ================================================================================================ AREA KIT (batch 3): shared by the area versions of III, IE, IEE, IIE, IEW and ILL
# The game (mayhem_wave.gd, cast_area): rings round her feet with radius 26 / 52 / 78 / 104 at .21 s and then every .15 s (tier 3; ILL every .19 s and every ring hits the full 104); tier 2: 33 / 66 at .10 and .25 s.
AREA_HOLD = [50, 50, 50, 72]                                              # cast_area: her arm comes down on frame 4, 222 ms in (18 pictures per second)
AREA_RAISE = {'N': (-8, -45), 'NE': (15, -38), 'E': (14, -38), 'SE': (14, -42), 'S': (8, -29), 'SW': (-13, -42), 'W': (-9, -44), 'NW': (-13, -41)}      # her raised hand in frames 2 - 3 of cast_area
AREA_HIT = {'N': (-2.79, 38), 'NE': (-.50, 50), 'E': (0., 36), 'SE': (.35, 40), 'S': (.70, 40), 'SW': (2.79, 40), 'W': (3.1416, 36), 'NW': (-2.64, 50)}      # where the cast strikes the ground (angle: 0 = east, + = toward the viewer; true px from her feet): on her hand's side, clear of her, never under her
AREA_RIN = 20                                                              # true px round her feet that stay bare (the client asks for 14)
AREA_HERO = [(0, 'cast_area'), (389, 'cast_hold'), (1300, 'idle')]       # her poses in the previews of every area cast


def area_hand(d, f):
    """her hand in frame f of the part start (cast_area): raised on 1 - 3, thrust down from 4 on"""
    if f >= 4: return d.hand
    x, y = AREA_RAISE[d.name]; x0, y0 = d.hand[0] - FX, d.hand[1] - FY; k = (.25, .7, 1, 1)[int(f)]; return FX + lerp(x0, x, k), FY + lerp(y0 + 6, y, k)


def area_pt(a, r, z=0.0): return FX + math.cos(a) * r, FY + math.sin(a) * r * K - z      # ground point at angle a, r true px from her feet


def area_hit(d): a, r = AREA_HIT[d.name]; return area_pt(a, r)


@lru_cache(None)
def area_polar():
    """true px from her feet and the angle of every pixel of the canvas (as ground)"""
    u = (_gx - FX).astype(np.float32); v = ((_gy - FY) / K).astype(np.float32); return np.hypot(u, v), np.arctan2(v, u)


def area_round(A, P): return (A / 6.28319 % 1) * P                       # an angle as a coordinate that repeats after P lumps: noise that closes round the circle


def area_ring(ms, tier=3, ll=False):
    """radius of the game's damage ring at ms after the cast (true px)"""
    if tier == 2: return 0 if ms < 100 else 33 if ms < 250 else 66
    t0, dt = .21, (.19 if ll else .15); k = int((ms / 1000 - t0) // dt) + 1 if ms >= 210 else 0; return 0 if k <= 0 else 104 if ll else 26 * min(k, 4)


@lru_cache(None)
def _area_sprites(anim, dn):
    from poses import load
    out = []
    for a in load(anim, dn): m = np.zeros((H, W), bool); ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = True; out.append(m)
    return out


@lru_cache(None)
def area_zone(dn, t0=389, t1=99999, grow=6):
    """her silhouette (grown by `grow` px) in every picture the previews show between t0 and t1 ms of an area cast; dn = None: every direction (for the parts that are the same from every side)"""
    m = np.zeros((H, W), bool)
    for n in ([dn] if dn else list(DIRS)):
        for i in range(len(_area_sprites('cast_area', n))):
            if t0 < (i + 1) * 1000 / 18 and i * 1000 / 18 < min(t1, 389): m |= _area_sprites('cast_area', n)[i]
        if t1 > 389:
            for s in _area_sprites('cast_hold', n) + _area_sprites('idle', n): m |= s
    return cv2.dilate(m.astype(np.uint8), np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)) > 0


def area_clear(st, d=None, t0=389, t1=99999, hand=None, feet=14, palm=9):
    """the last pass of every area picture: nothing on her (6 px round her silhouette), nothing on the ground within `feet` true px of her feet. Her palm may glow; facing away, the very top of her hair may be touched near the hand"""
    B = area_zone(d.name if d else None, int(t0), int(t1)).copy()
    if hand is not None:
        q = (_gx - hand[0]) ** 2 + (_gy - hand[1]) ** 2; B &= q > palm * palm
        if d is not None and d.away: ys = np.nonzero(_area_sprites('cast_hold', d.name)[0].any(1))[0]; B &= ~((_gy < ys.min() + 3) & (q <= 121))
    F = ((_gx - FX) / feet) ** 2 + ((_gy - FY) / (feet * K)) ** 2 <= 1
    for n, l in st.L.items():
        if n in ('ground', 'residue', 'shadow'): l.a[F] = 0
        elif n not in ('light', 'flash'): l.a[B] = 0
    return st


def area_start_ms(f, held=AREA_HOLD, rest=50): return sum((held + [rest] * 30)[:f])      # ms at which frame f of a start part begins


# ------------------------------------------------------------------------------------------------ the frozen ground of the area casts and the cast from her hand (first drawn for IEE)
from EEE import _speck as _area_speck
_AC = lambda *c: [hx(i) for i in c]
AREA_SNOW = _AC('#5a6ea6', '#88a2d0', '#b8d2ee', '#e2f1fb', '#fbfeff')                     # snow: shade -> sunlit
AREA_SHEET = _AC('#35498a', '#5a7cba', '#86aad8', '#a9c9e8', '#d6ecf9')                    # frozen ground: rim -> lit
AREA_IC = _AC('#1b3384', '#2a5fc4', '#479be8', '#86cff7', '#c6eefd', '#f6feff')            # glacier ice
AREA_COLD = _AC('#1d3c96', '#2f74d2', '#5fb4f0', '#a4e0fb', '#e2f8ff', '#ffffff')          # cold light: torn edge -> white heart
AREA_MIST = _AC('#6484b8', '#93b6da', '#c8e2f2', '#eef9ff')


@lru_cache(None)
def _area_cracks():
    """the cracks in the frozen ground: from near her out to the rim, forking, in true px (angle, radius) pairs"""
    r = np.random.default_rng(71); C = []
    for i in range(11):
        a = (i + r.uniform(-.3, .3)) / 11 * 6.2832; q = r.uniform(24, 30); P = [(a, q)]
        while q < 108: q += r.uniform(7, 11); a += r.uniform(-.13, .13); P.append((a, q))
        C.append(P)
        for _ in range(2):
            k = int(r.integers(2, len(P) - 2)); a, q = P[k]; s = 1 if r.random() < .5 else -1; Q = [(a, q)]
            for j in range(int(r.integers(2, 4))): q += r.uniform(6, 9); a += s * r.uniform(.10, .22); Q.append((a, q))
            C.append(Q)
    return C


def area_cracks(st, reach, come=None, glow=0.0, gone=0.0):
    """dark seams with a lit lip; new ones burn with cold light"""
    m = np.zeros((H, W), np.uint8)
    for P in _area_cracks():
        pts = [area_pt(a, q) for a, q in P if q < reach - 2]
        if len(pts) > 1: cv2.polylines(m, [np.int32(np.round(pts))], False, 1, 1)
    m = m > 0; R, A = area_polar(); m &= (R > AREA_RIN + 6)
    if come is not None: m &= come
    if gone: m &= wavp(60, (_gx - FX) / 10, (_gy - FY) / 7, 32, 32) > -1.2 + 3.2 * gone
    G = st.ground; G.put(m, AREA_SHEET[0]); G.put(area_shift(m, 0, 1) & ~m, AREA_IC[4] if glow > .3 else AREA_SHEET[4])
    if glow > .05: g = m & (wavp(61, area_round(A, 40), R / 9, 40, 32) > .6 - 1.6 * glow); G.put(g, AREA_COLD[4] if glow > .5 else AREA_COLD[3])


def area_shift(m, dx, dy): return np.roll(np.roll(m, dy, 0), dx, 1)


def area_ground(st, reach, come=None, gone=0.0, inner=None):
    """the frozen ground round her: hoarfrost with glassy ice in it and a ragged, lit rim of snow; bare round her feet. gone: it thaws from the rim and breaks into islands"""
    R, A = area_polar(); n = .07 * np.sin(5 * A + 1.3) + .05 * np.sin(9 * A + 4.1) + .05 * wavp(57, area_round(A, 24), R / 14, 24, 32); e = reach * (1 + n) - R; i = R - (AREA_RIN if inner is None else inner) - 2.5 * wavp(58, area_round(A, 16), 1, 16, 32) - 2
    if gone: w = wavp(59, (_gx - FX) / 11, (_gy - FY) / 8, 32, 32); e = e - gone * reach * 1.05 + 9 * gone * w; i = i - gone * 40 + 9 * gone * w
    on = (e > 0) & (i > 0)
    if come is not None: on &= come
    on = cv2.medianBlur(on.astype(np.uint8), 3).astype(bool)
    if not on.any(): return on
    G = st.ground; put = lambda m, c, k=9: G.put(_area_speck(cv2.medianBlur((m & on).astype(np.uint8), 3).astype(bool), k), c)
    hi = _gy < FY - (R * K * .25); X, Y = (_gx - FX) / 1.0, (_gy - FY) / K; glass = wavp(62, X / 13, Y / 13, 32, 32) + .45 * wavp(63, X / 5, Y / 5, 32, 32); fr = wavp(65, X / 4, Y / 3, 32, 32)
    put(on, AREA_SHEET[3]); put(fr > .55, AREA_SNOW[2], 5); put((fr > 1.1) & hi, AREA_SNOW[3], 4); put(fr < -.9, AREA_SHEET[2], 5)
    put(glass > 1.15, AREA_IC[3], 7); put((glass > 1.15) & (glass < 1.3) & ~hi, AREA_IC[2], 4); put((glass > 1.5) & (np.sin(X * .45 + Y * .2 + glass * 4) > .7), AREA_IC[4], 4)
    put(e < 6 + 10 * n, AREA_SNOW[2]); put((e < 6 + 10 * n) & (area_shift(e, 0, 2) > e - .9) & hi, AREA_SNOW[3], 6); put((e < 3) & hi, AREA_SNOW[4], 6); put((e < 3.2) & ~hi, AREA_SNOW[1], 6); put((e < 1.4) & ~hi, AREA_SHEET[1], 6)
    put(i < 2.6, AREA_SNOW[3], 6); put((i < 1.2) & ~hi, AREA_SNOW[2], 6)
    G.put(cv2.dilate(on.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~on & (R > reach * .6) & (_gy > FY - 4), AREA_SHEET[0])
    return on


def area_comein(d, f, sweep):
    """start: where the frost has already run, from where her hand struck round both ways and outward"""
    R, A = area_polar(); a0, r0 = AREA_HIT[d.name]; dist = np.abs((A - a0 + math.pi) % 6.28319 - math.pi) / math.pi; n = wavp(64, area_round(A, 16), R / 10, 16, 32)
    c = sweep + .05 * n - dist - .0025 * np.maximum(0, R - 30) * (sweep < 1.1); hx, hy = area_hit(d)
    if f < 8: c = np.minimum(c, (f - 4) * 15 + 5 * n - np.hypot(_gx - hx, (_gy - hy) / K) + 12)
    return c > 0


def area_motes(lay, x, y, f, seed=5, n=16, cols=None):
    """snow and splinters of ice are pulled into the hand, spiralling in from the side away from her"""
    r = np.random.default_rng(seed); sg = 1 if x >= FX else -1; cols = cols or (AREA_SNOW[3], AREA_IC[4], AREA_SNOW[4])
    for i in range(n):
        a0, r0, o = r.uniform(-1.9, 1.9), r.uniform(15, 30), r.uniform(-1.6, 1.8); a0 = a0 if sg > 0 else math.pi - a0; t = (f - o) / 2.6
        if 0 <= t < 1:
            q = r0 * (1 - t) ** 1.3 + 3; e = a0 + 1.2 * t * sg; x1, y1 = x + math.cos(e) * q, y + math.sin(e) * q * .8; x0, y0 = x + math.cos(e - .35 * sg) * (q + 5), y + math.sin(e - .35 * sg) * (q + 5) * .8
            if i % 3: lay.line([(x0, y0), (x1, y1)], cols[0] if t < .6 else cols[1], 1)
            else: lay.px(x1 - 1, y1, cols[2], 2, 1); lay.px(x1, y1 - 1, cols[2], 1, 2)


def area_palmice(st, lay, x, y, f, k):
    """the knot of ice that grows in her palm: a few splinters pointing out of a white heart"""
    if k <= 0: return
    st.pool(x, y, 10 + 12 * k, COLD, .26 * k, .9)
    for j, (a, l) in enumerate(((-2.2, 6), (-1.0, 7), (.3, 5), (1.6, 5), (2.8, 6))): L = l * k * (.85 + .15 * math.sin(f * 1.7 + j)); needle3(lay, x + math.cos(a) * 1.5, y + math.sin(a) * 1.2, a, L, 1.3 * k + .6, seed=40 + j, up=1)
    lay.px(x - 1, y - 1, TONE[7], 3, 3)


def area_jet(st, d, f):
    """frame 4: she thrusts her hand down and a comet of ice leaves the palm and strikes the ground at her side, splinters and snow torn off it (5: it hits, 6: its tail goes)"""
    g = f - 4; hx_, hy_ = d.hand; x1, y1 = area_hit(d); side = 1 if x1 >= FX else -1; rise = 4 if d.near else 9 if not d.away else 12; bow = 8 if d.near else 4
    path = lambda q: (lerp(hx_, x1, q) + side * bow * 4 * q * (1 - q), lerp(hy_, y1, q) - rise * 4 * q * (1 - q)); lay = st.cast_back if d.away else st.cast
    a0 = (0., .68, .92)[g]; Q = np.linspace(a0, 1, 30); M = [np.zeros((H, W), np.uint8) for _ in range(3)]
    for q in Q:
        x, y = path(q); w = (1.0 + 2.6 * q ** 1.5) * (1, .55, .3)[g] * (1 + .28 * math.sin(q * 23 + f * 2.1)); o = .9 * math.sin(q * 17 + f)
        for k, f_ in enumerate((1.0, .58, .22)): cv2.circle(M[k], (int(round((x + o * (k == 1)) * 4)), int(round(y * 4))), int(round(max(.5, w * f_) * 4)), 1, -1, shift=2)
    for k, c in enumerate((AREA_COLD[2], AREA_COLD[4], AREA_COLD[5])): lay.put(M[k] > 0, c)
    lay.put(cv2.dilate(M[0], np.ones((3, 3), np.uint8)).astype(bool) & ~(M[0] > 0), AREA_COLD[0])
    r = np.random.default_rng(f)
    for i in range(5):                                                # splinters torn off its sides
        q = a0 + (1 - a0) * r.uniform(.25, .9); x, y = path(q); x2, y2 = path(min(1, q + .05)); e = math.atan2(y2 - y, x2 - x) + math.pi + (1 if i % 2 else -1) * r.uniform(.5, 1.0)
        needle3(lay, x + math.cos(e) * 4, y + math.sin(e) * 4, e, r.uniform(3, 5.5) * (1, .8, .5)[g], 1.1, seed=70 + i)
    for i in range(6): q = a0 + (1 - a0) * r.uniform(.1, .95); x, y = path(q); lay.px(x + r.uniform(-6, 6), y + r.uniform(-5, 3), AREA_SNOW[4], 2, 1 + (i % 2))
    st.pool(*path(.9), 24, COLD, .40 - .12 * g)


@lru_cache(None)
def area_splinters(dn):
    x, y = area_hit(Dir(dn)); return [Blade(x + o, y + 1 + abs(o) * .15, l, w, lean, tip=.22, seed=600 + j, tilt=.3) for j, (o, l, w, lean) in enumerate(((0, 11, 2.6, -.05), (-3.5, 8, 2.2, -.55), (3.5, 8.5, 2.2, .5), (-6, 5, 1.7, -.95), (6, 5.5, 1.7, .9), (-1.5, 6, 1.6, -.25), (2, 6.5, 1.7, .25)))]


def area_splash(st, d, f):
    """where it struck: a crown of ice splinters bursts up and out, and a low puff of snow rolls off"""
    g = f - 5; x, y = area_hit(d)
    if g < 0 or g > 4: return
    lay = st.at(y)
    for j, b in enumerate(area_splinters(d.name)):
        k = g - (j % 3) * .5; gg = shoot(k, 1.2) * (1 - clamp((g - 2.5) / 2.5))
        if gg * b.ln > 2: b.draw(lay, gg, (2, 1, 0)[min(2, int(k))] if k >= 0 else 0)
    P = [(x + math.cos(a) * (6 + 3 * g), y + 2 + math.sin(a) * (2.4 + 1.6 * g) - .6 * g, (3.0, 3.8, 3.6, 3.0, 2.2)[g] * (.85 + .15 * math.sin(a * 3)), 1.0 if g < 3 else 1.35) for a in np.linspace(.15, 3.0, 6)]
    puffs(st.front, P, cols=AREA_MIST + [AREA_SNOW[4]], w=g / 5, seed=48)
    g < 2 and st.pool(x, y, 30, (200, 240, 255), .40 - .2 * g)


# ================================================================================================ AREA (tier 3, 104 px): the Glacier round her. Ice knots in her raised hand; at 222 ms she throws the knot down,
# it strikes the ground at her side and the frost runs round her from there. With the game's rings, clumps of big ice blades break out of it round her, the tallest at the back
# and the sides leaning outward, low ones in front of her, thick snow drifts at their feet. The glacier stands, glints sliding down the blades. At the end it shatters
# from her outward: every blade breaks into big slabs that fall outward and lie on the cracked frost, then melt away with it.
AREA_III_NS, AREA_III_NB, AREA_III_NF, AREA_III_NX = 12, 16, 16, 20
AREA_III_PH = {'start': (AREA_III_NS, AREA_HOLD + [50] * (AREA_III_NS - 4), False), 'burst': (AREA_III_NB, 50, False), 'field': (AREA_III_NF, 100, True), 'shatter': (AREA_III_NX, 60, False)}      # every part per direction
AREA_III_R = 104
AREA_III_GROUPS = ((-118, 92, 72, 4), (-62, 94, 66, 4), (178, 97, 62, 3), (2, 97, 64, 3), (-152, 70, 42, 3), (-28, 72, 37, 3), (146, 80, 40, 2), (34, 80, 35, 2), (76, 70, 22, 2), (106, 66, 17, 2))      # clumps of blades: angle (0 east, + toward the viewer), px out, height of the tallest, how many
AREA_III_SHARE = {4: (.58, 1.0, .74, .42), 3: (.70, 1.0, .50), 2: (1.0, .62)}       # heights in a clump, from one side to the other


def area_iii_ms(g): return area_start_ms(g) if g < AREA_III_NS else area_start_ms(AREA_III_NS) + 50 * (g - AREA_III_NS)


def area_iii_reach(g): ms = area_iii_ms(g); return 0 if ms < 260 else min(AREA_III_R + 4, 24 + .1733 * (ms - 210) + 10)


def area_iii_born(q): return 7 if q < 68 else 8.5 if q < 76 else 10 if q < 86 else 13      # the game ring that reaches a clump: 52 px at 372 ms, 78 px at 522 ms, 104 px at 672 ms (burst 1)


def area_iii_group(x, y, a, h, n, seed, t0, shards=True):
    """one clump: n big blades side by side along the ring, the tallest in the middle, all leaning outward and fanning apart, lit face and dark face as the forward glacier"""
    r = np.random.default_rng(seed); ca, sa = math.cos(a), math.sin(a); tilt = .26 + .06 * sa; m = 1 if seed % 2 else -1; W0 = min(6.6, 3.7 + h * .042)
    tl = math.hypot(sa, ca * K); tx, ty = -sa / tl, ca * K / tl; sp = W0 * 2.4 * .60; L = []; sh = AREA_III_SHARE[n][::m]
    for i, hk in enumerate(sh):
        s = i - (n - 1) / 2; rad = (1.5 if i % 2 else -1.5) + r.uniform(-.8, .8); ln = h * hk * r.uniform(.94, 1.06); w = W0 * (.70 + .30 * hk) * r.uniform(.94, 1.06)
        lean = .22 * ca + .13 * s + r.uniform(-.04, .04); rank = sorted(sh, reverse=True).index(hk)
        L.append(Blade(x + s * sp * tx + rad * ca, y + s * sp * ty + rad * sa * K, ln, w, lean, tip=.17 if ln > 30 else .21, seed=seed * 7 + i, t0=t0 + .4 * rank, dim=1 if rank == 1 else 0, hit=1.10, tilt=tilt))
    if shards:
        for b in L:
            fl = (-5 + 8 * sa, 6 + 8 * sa); b.shards(2 + int(b.ln // 24), (2.2 * ca, 0), r, side=2.2 + b.ln * .02, g=3.2 + b.ln * .016, up=(-1, 3), spin=.22, floor=fl)
    return L


def _area_iii_test(dn, a, q, h, n, seed, t0):
    x, y = area_pt(a, q); t = Lay()
    for b in area_iii_group(x, y, a, h, n, seed, t0, False): b.draw(t, 1.0)
    return t.on() | area_iii_driftmask(x, y, a, h, n)


def area_iii_driftmask(x, y, a, h, n):
    W0 = min(6.6, 3.7 + h * .042); e = (n / 2 + .9) * W0 * 2.4 * .60; m = np.zeros((H, W), bool); m[((_gx - x) / e) ** 2 + ((_gy - y - 2) / 6) ** 2 < 1] = True; return m


@lru_cache(None)
def area_iii_layout(dn):
    """the clumps for one direction: [(angle, px out, height, how many, birth frame, break frame, seed, blades)]. One that would come within 6 px of her turns on round the ring,
    away from behind her, then is cut lower; if it is still not clear it is left out"""
    h0 = AREA_HIT[dn][0]; out = []; base = 500 + 31 * list(DIRS).index(dn)
    for k, (ad, q, h, n) in enumerate(AREA_III_GROUPS):
        a0 = math.radians(ad); g0 = area_iii_born(q); gap = abs((a0 - h0 + math.pi) % (2 * math.pi) - math.pi); t0 = g0 + round(gap / math.pi * (1.2 if g0 < 12 else .5), 1)
        Z = area_zone(dn, int(area_iii_ms(int(t0)))); sd = base + 7 * k; sg = 1 if math.cos(a0) >= 0 else -1; sg = -sg if math.sin(a0) > 0 else sg; best = None
        for hk in (1.0, .85, .7):
            for s in range(7):
                a = a0 + math.radians(5 * s) * sg
                if not (_area_iii_test(dn, a, q, h * hk, n, sd, t0) & Z).any(): best = (a, h * hk); break
            if best: break
        if best: out.append((best[0], q, best[1], n, t0, clamp((q - 62) / 36) * 4 + .5 * (k % 2), sd, area_iii_group(*area_pt(best[0], q), best[0], best[1], n, sd, t0)))
    return out


@lru_cache(None)
def area_iii_rubble(dn):
    """the slabs that stay lying: the big pieces, out on the frost, not near her, not on top of each other -> set of id(slab)"""
    keep = []; Z = area_zone(dn, 389)
    for a, q, h, n, t0, t1, sd, L in area_iii_layout(dn):
        for b in L:
            for fr in b.frag or ():
                x, z, az, ro, tl, dy = fr['path'][-1]; X, Y = b.x + x, b.y + dy; ln = fr['hi'] - fr['lo']
                if ln > 9 and not Z[max(0, int(Y) - 8):int(Y) + 4, max(0, int(X) - 8):int(X) + 8].any() and math.hypot(X - FX, (Y - FY) / K) > AREA_RIN + 10 and not any(math.hypot(X - o[0], (Y - o[1]) * 1.7) < 12 for o in keep):
                    keep.append((X, Y, id(fr)))
    return {o[2] for o in keep}


@lru_cache(None)
def area_iii_chips(dn, phase):
    C = Chips(331 if phase == 'up' else 357)
    for a, q, h, n, t0, t1, sd, L in area_iii_layout(dn):
        x, y = area_pt(a, q)
        if phase == 'up': C.add(t0, 2 + n // 2 + (h > 45), x, y + 1, size=(1.6, 2.4 + h * .014), up=(4, 6 + h * .05), sp=(1.5, 4), g=2.7, spread=6, push=(1.6 * math.cos(a), 1.6 * math.sin(a)))
        else: C.add(t1, 2 + n, x, y, z=(h * .2, h * .7), size=(1.8, 3.4), up=(0, 4), sp=(1, 4), g=1.9, spread=6, push=(1.4 * math.cos(a), 1.0 * math.sin(a)))
    return C


def area_iii_spires(st, d, g, items, T=None, brk=None, melt=0.0):
    """every spire at frame g (start 0 - 11, burst 12 on; 99 = all up). T: place in the loop (glints). brk: frames into the shatter"""
    Lo = area_iii_layout(d.name); keep = area_iii_rubble(d.name) if brk is not None else ()
    for n_, (a, q, h, k, t0, t1, sd, L) in enumerate(Lo):
        for j, b in enumerate(L):
            G_, up, gl, cr = 1.0, 0, None, None; e = g - b.t0
            if e < 0: continue
            if e < 4: G_, up = shoot(e, b.hit), (2, 1, 0, 0)[int(e)]
            if T is not None and b.w > 3.6:                                   # one glint per blade per round, it slides down from the tip
                tx, ty = b.top(); ph = (q / 190 + .13 * j + .07 * (n_ % 3) + .11 * k) % 1; qq = ((T / AREA_III_NF - ph) % 1) / .34; a0_ = min(tx, b.x) - b.w * 1.6 + .6 * ty; a1_ = max(tx, b.x) + b.w * 1.6 + .6 * b.y; gl = a0_ + (a1_ - a0_) * qq if qq < 1 else None
            if brk is not None:
                c = brk - t1
                if c >= 0 and b.frag:
                    for fr in b.frag:
                        ld = b.landed(fr); stay = id(fr) in keep; sc = (1.0 - .1 * clamp((c - ld) / 4)) * (1 - melt) if stay else clamp(1 - (c - ld - 1) / 5.0)
                        if sc > .28: gy, z, one = b.frag_at(fr, int(c), sc, up=2 if c < 1 else 1 if c < 2 else 0); items.append((gy, lambda one=one, gy=gy, low=stay and c > 14: one(st.residue if low else st.at(gy))))
                    continue
                G_ = 1.0 if c < 0 else 1 - clamp((c + 1) / 5.0) ** 1.6; up = 1 if -1 <= c < 0 else 0; cr = clamp((brk + 3.6 - t1) / 3) if c < 0 and b.w > 3.4 and c >= -3 else None
            if G_ <= .05: continue
            def one(b=b, G_=G_, up=up, gl=gl, cr=cr): L_ = st.at(b.y); b.foot(L_, G_); b.draw(L_, G_, up, glare=gl, crack=cr, gw=1.2 + b.w * .16)
            items.append((b.y, one))

def area_iii_drifts(st, d, g, items, T=None, k=1.0):
    """thick snow drifts heaped at the feet of every clump: thrown up as it breaks out, then lying, rolling slowly"""
    if k <= .02: return
    for a, q, h, n, t0, t1, sd, L in area_iii_layout(d.name):
        e = g - t0
        if e < 0: continue
        x, y = area_pt(a, q); ca, sa = math.cos(a), math.sin(a); W0 = min(6.6, 3.7 + h * .042); tl = math.hypot(sa, ca * K); tx, ty = -sa / tl, ca * K / tl; sp = W0 * 2.4 * .6; span = (n + 1.4) * sp
        gr = clamp((e + .6) / 2.5); boil = 1 + .6 * math.exp(-e / 2) if e < 10 else 1.0; r = np.random.default_rng(sd); P = []
        for i in range(2 * n + 3):
            s = (i / (2 * n + 2) - .5) * span; rr = r.uniform(4.2, 5.6) + h * .05 * (1 - abs(s) / span); off = r.uniform(1.0, 3.5); w = .7 * math.sin(2 * math.pi * T / AREA_III_NF + sd + i) if T is not None else 0
            P.append((x + s * tx + w, y + s * ty + off + 1.5 - (1.5 * math.exp(-e / 1.5) if e < 6 else 0), rr * gr * boil * k, 1.0))
        items.append((y + 3, lambda P=P, L_=st.at(y): puffs(L_, P, cols=AREA_SNOW, w=(T or 0) / AREA_III_NF, seed=58)))


def area_iii_pools(st, d, g, k=1.0):
    for a, q, h, kk, t0, t1, sd, L in area_iii_layout(d.name):
        e = g - t0
        if 0 <= e < 6: x, y = area_pt(a, q); st.pool(x, y, 10 + h * .35, COLD, (.34, .24, .16, .10, .06, .03)[int(e)] * k)


def area_iii_start(st, d, f):
    hx_, hy_ = area_hand(d, f); st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; ms = area_start_ms(f)
    if f < 4: area_motes(lay, hx_, hy_, f, 5 + len(d.name)); area_palmice(st, lay, hx_, hy_, f, (.35, .6, .85, 1.0)[f])
    if 4 <= f <= 6: area_jet(st, d, f); area_palmice(st, lay, hx_, hy_, f, (.7, .4, .15)[f - 4])
    items = []
    if f >= 5:
        R = area_iii_reach(f); c = area_comein(d, f, (.4, .8, 1.2, 1.6, 2, 2, 2)[f - 5]); on = area_ground(st, R, c); area_cracks(st, R, c & on, glow=1.0 - .08 * (f - 5)); area_splash(st, d, f)
        area_iii_pools(st, d, f); area_iii_spires(st, d, f, items); area_iii_drifts(st, d, f, items); depth(items)
        C = area_iii_chips(d.name, 'up'); C.draw(st.debris, f)
    st.mark('release_point', *area_hit(d)); return area_clear(st, d, ms, area_start_ms(f + 1), hand=(hx_, hy_) if f < 7 else None)


def area_iii_burst(st, d, f):
    g = AREA_III_NS + f; ms = area_iii_ms(g); st.mark('impact_center', FX, FY); R = area_iii_reach(g); on = area_ground(st, R); area_cracks(st, R, on, glow=clamp(1.1 - .1 * f))
    if 1 <= f <= 2:                                                    # the outer ring breaks out: a cold flash over the whole forest, never to the edge of the canvas
        E = ((_gx - FX) / 134) ** 2 + ((_gy - FY) / (134 * K)) ** 2; st.flash.put(E < 1, (170, 220, 255)); st.flash.a[..., 3] = np.select([E < .41, E < .70, E < 1], [(50, 22)[f - 1], (38, 16)[f - 1], (24, 10)[f - 1]], 0)
    area_iii_pools(st, d, g); items = []; area_iii_spires(st, d, g, items, T=g if f >= 6 else None); area_iii_drifts(st, d, g, items, f if f >= 6 else None); depth(items)
    C = area_iii_chips(d.name, 'up'); C.draw(st.debris, g)
    return area_clear(st, d, ms, ms + 50)


def area_iii_field(st, d, T):
    st.mark('impact_center', FX, FY); b_ = math.sin(2 * math.pi * T / AREA_III_NF); on = area_ground(st, AREA_III_R + 4); area_cracks(st, AREA_III_R + 4, on, glow=.15 + .05 * b_)
    st.pool(FX, FY, 90, COLD, .10 + .02 * b_); items = []; area_iii_spires(st, d, 99, items, T=T); area_iii_drifts(st, d, 99, items, T); depth(items)
    for i, age, l, r in cyc(T, AREA_III_NF, 9, 6, 88):                  # small cold glints on the frost
        e, q = r.uniform(0, 6.283), r.uniform(AREA_RIN + 8, AREA_III_R - 4); x, y = area_pt(e, q); kk = (0, 1, 2, 2, 1, 0)[int(age)]; L = st.residue; L.px(x, y, TONE[7])
        if kk: L.px(x - kk, y, TONE[6], 2 * kk + 1, 1); L.px(x, y - kk, TONE[6], 1, 2 * kk + 1); L.px(x, y, TONE[7])
    return area_clear(st, d)


def area_iii_shatter(st, d, f):
    """0 - 4: the rings break from her outward, every blade into slabs that fall outward; then they lie on the cracked frost; from 11 all of it melts"""
    st.mark('impact_center', FX, FY); gone = clamp((f - 10) / 9) ** 1.1; on = area_ground(st, AREA_III_R + 4, gone=gone); area_cracks(st, AREA_III_R + 4, on, glow=0, gone=gone)
    items = []; area_iii_spires(st, d, 99, items, brk=f, melt=clamp((f - 11) / 8)); area_iii_drifts(st, d, 99, items, f * AREA_III_NF / AREA_III_NX, k=clamp(1 - f / 9)); depth(items)
    C = area_iii_chips(d.name, 'down'); C.draw(st.debris, f, melt=3)
    for a, q, h, k, t0, t1, sd, L in area_iii_layout(d.name):
        if 0 <= f - t1 < 2: x, y = area_pt(a, q); st.pool(x, y - h * .3, 12 + h * .3, COLD, .22 * (1 - (f - t1) / 2))
    return area_clear(st, d)


def area_iii_draw(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AREA_III_R, FY)
    if phase == 'start': return area_iii_start(st, d, f)
    if phase == 'burst': return area_iii_burst(st, d, f)
    if phase == 'field': return area_iii_field(st, d, f)
    return area_iii_shatter(st, d, f)


def area_iii_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AREA_III_R, 'radius_y_px': round(AREA_III_R * K)}
    ev = {'start': [(0, 'anticipation'), (4, 'release'), (4, 'damage_pulse', {'ring_px': 26}), (5, 'first_contact'), (5, 'ring_1_up'), (7, 'damage_pulse', {'ring_px': 52}), (7, 'ring_2_up'), (10, 'damage_pulse', {'ring_px': 78}), (10, 'ring_3_up')],
          'burst': [(1, 'damage_pulse', {'ring_px': 104}), (1, 'ring_4_up'), (1, 'flash'), (6, 'at_rest')], 'field': [], 'shatter': [(0, 'breaks'), (4, 'all_broken'), (AREA_III_NX - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'field', 'field': 'shatter', 'shatter': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AREA_RIN}
    Lo = area_iii_layout(d.name)
    if phase == 'start': m.update(kiana_animation='cast_area', release_point_offset=[round(a - b) for a, b in zip(area_hit(d), (FX, FY))], note='frame 4 is the frame in which her arm comes down (222 ms): the ice knot leaves her hand and strikes the ground at her side (36 - 50 px from her feet) on frame 5, the frost runs round her from there and the clumps of blades break out with the game rings (52 / 78 px; the outer ones with burst frame 1)')
    else: m.update(clumps=len(Lo), blades=sum(len(x[7]) for x in Lo), tallest_blade_px=round(max(h for a, q, h, *_ in Lo)), note='burst frame 1 (672 ms) = the last game ring (104 px, 660 ms). The game lays its own ice (4 patches 60 px out); the frost here is the picture of it. Spires behind her are cut lower or left out so she stays clear')
    return m


def area_iii_timeline(d):
    t0 = area_start_ms(AREA_III_NS); t1 = t0 + AREA_III_NB * 50; t2 = t1 + 1600
    return {'len': t2 + AREA_III_NX * 60 + 250, 'moments': [100, 222, 322, 472, 622, t0 + 50, t0 + 300, t1 + 800, t2 + 180, t2 + 600, t2 + 1050], 'hero': AREA_HERO,
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'field', 'at': t1, 'until': t2}, {'part': 'shatter', 'at': t2}]}


ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_III_PH, 'kind': 'ground_ring_eruption', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))
