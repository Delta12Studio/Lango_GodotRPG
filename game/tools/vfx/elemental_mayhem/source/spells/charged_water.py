"""charged_water - reaction: lightning meets a pool of water on the ground and the water stays charged (game: MayhemField, a water or mud field + L -> 'charge' field, radius 32, squash .7, it zaps every foe standing in it every 0.55 s, lives 1.8 s after the reaction).
The water is W's shallow pond (clear pale water, dark wet rim, slow shimmer, glints); the current is conductive_chain's (white core, electric cyan, violet rim).
charge: a white flash in the middle, forks race out over the water to the rim, the water flares pale and settles. loop: 550 ms = one pulse of the game: a ring of current runs out from the middle, then small arcs crawl over the water and a spark hops up now and then; seamless. end: the arcs go out, the water soaks away.
zap: on an enemy standing in it, at every pulse: current climbs out of the water up its body."""
from dirs import *
from LLL import volt, fork, VOLT, WHT
from L import heart, crawl, limbs, plasma, flood, TONES
from WWW import isl, edge, shift, AQ
from conductive_chain import CUR, SIDE, FADE
from wet_loop import marks, attach, slime

ID, NAME, TIER = 'charged_water', 'Charged Water', 0
N, NC, NE_, NZ = 11, 6, 8, 6
PH = {'charge': (NC, 50, False), 'loop': (N, 50, True), 'end': (NE_, 60, False), 'zap': (NZ, 50, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/charged_water', 'origin': 'target_feet', 'kind': 'field', 'phases': PH}}
VIEW = {'reaction': ((150, 110), lambda dn: (75, 62))}
RX, SQ = 32, .7                                                       # the game's field: radius 32, squashed .7
RY = RX * SQ
UV = (84, 42, 255)
ARC = (VOLT[0], VOLT[1], AQ[6], WHT)                                   # violet body, pale cyan, white core: stands out on the blue water
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


@lru_cache(None)
def shape():
    """the pool: a ragged ellipse, the rim, the deeper middle"""
    X, Y = _gx - FX, _gy - FY; r = np.hypot(X / RX, Y / RY); n = .8 * wavp(36, X / 12, Y / 8) + .45 * wavp(37, X / 6, Y / 4); e = 1 - r + .07 * n
    m = isl(cv2.medianBlur((e > 0).astype(np.uint8), 5).astype(bool), 20); rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=2).astype(bool); core = isl(cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8), iterations=3).astype(bool), 12)
    return m, rim, core, e


def water(st, w, k=1.0, flare=0.):
    """shallow clear water (W's pond): pale blue, the ground shows through, a slow shimmer, glints. k < 1 = it soaks away from the rim"""
    m, rim, core, e = shape()
    if k < 1: m = isl(cv2.medianBlur((e > .02 + .9 * (1 - k) + .12 * wavp(35, _gx / 8, _gy / 4.5)).astype(np.uint8), 5).astype(bool), 14); rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=2).astype(bool); core &= m
    if not m.any(): return m
    lay = st.ground; X, Y = _gx - FX, _gy - FY; r = np.hypot(X / RX, Y / RY) * RX
    lay.alpha = .16 * k; lay.put(cv2.dilate(m.astype(np.uint8), np.ones((3, 5), np.uint8)).astype(bool) & ~m, hx('#1b1633'))         # damp ground round it
    lay.alpha = .30 + .25 * flare; lay.put(m, AQ[4] if flare < .5 else AQ[5]); lay.alpha = .20; lay.put(core, AQ[3])
    sh = np.sin(r / 2.3 - 2 * math.pi * w + 1.6 * wavp(38, (X + 64) / 7, (Y + 64) / 5)) + .5 * wavp(39, (X + 64) / 5, (Y + 64) / 3.5)
    lay.alpha = .32 + .3 * flare; lay.put(isl(m & ~rim & (sh > .95 - .8 * flare), 3), AQ[6])
    lay.alpha = .45; lay.put(rim & ~edge(m, 0, -1), AQ[2]); lay.alpha = .55; lay.put(isl(edge(m, 0, 1), 3), AQ[1])
    lay.alpha = .80; lay.put(isl(edge(m, 0, -1) & (_gy < FY - 1) & (np.cos(np.arctan2(Y, X) * 2 + .7) > -.2), 3), AQ[6]); lay.alpha = 1.
    for i, (aa, q, L) in enumerate(((-2.45, .55, 5), (.35, .45, 2), (-1.0, .80, 2))):
        L = L * (.75 + .25 * math.sin(2 * math.pi * w + i * 2.2)) * k; gx, gy = FX + math.cos(aa) * RX * q, FY + math.sin(aa) * RY * q
        if L >= 1 and m[int(gy), int(gx)]: lay.line([(gx - L / 2, gy), (gx + L / 2, gy)], WHT if i == 0 else AQ[7], 1)
    return m


def shine(st, k, x=FX, y=FY, rx=RX, ry=RY, inside=True):
    """the light of the current: cool cyan, and only on the water itself, so it never stains the ground round it"""
    if k <= .02: return
    if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
    d = np.hypot((_gx - x) / rx, (_gy - y) / ry); q = np.clip(1 - d, 0, 1) ** .6
    if inside: q = q * shape()[0]
    st.glow += (q * k)[..., None] * np.float32((40, 150, 255))


def ring(st, R, k, seed, f, w=1.0):
    """a ring of current that runs out over the water: three crooked arcs"""
    r = np.random.default_rng(seed); m = shape()[0]
    for j in range(3):
        a0 = j * 2.094 + r.uniform(-.3, .3); span = r.uniform(1.3, 1.8); q = np.random.default_rng(seed * 7 + j + f * 13)
        P = [(FX + (R + q.uniform(-1.3, 1.3)) * math.cos(a), FY + (R + q.uniform(-1.3, 1.3)) * math.sin(a) * SQ) for a in np.linspace(a0, a0 + span, 10)]
        volt(st.residue, [(P, 0)], w * (1.1 - .6 * k), CUR, cut=clamp((k - .5) * 1.8), hot=1 if k < .6 else .4, halo=(.2, .8, 1.3), end=.4, clip=cv2.dilate(m.astype(np.uint8), CROSS).astype(bool))


def crawlers(st, T, power=1.0):
    """small arcs that crawl over the water and flicker. T = [(number, age, life, rng)]"""
    m = shape()[0]
    for i, age, life, r in T:
        u = age / life; env = math.sin(math.pi * clamp(u * .9 + .05)) ** .6 * power
        if env < .3: continue
        a = r.uniform(0, 6.28); d = r.uniform(.25, .75); x, y = FX + math.cos(a) * RX * d + (u - .5) * 6 * math.cos(a + 1.6), FY + math.sin(a) * RY * d + (u - .5) * 6 * math.sin(a + 1.6) * SQ; L = r.uniform(10, 16) * (.6 + .4 * env); h = r.uniform(-.5, .5)
        q = np.random.default_rng(int(r.integers(1 << 30)) + int(age))
        P = [(x + (t - .5) * L * math.cos(h), y + (t - .5) * L * math.sin(h) * SQ + (1.5 if j % 2 else -1.5) * q.uniform(.4, 1)) for j, t in enumerate(np.linspace(0, 1, 6))]
        volt(st.residue, [(P, 0)], 1.1 * env, ARC if i % 2 else CUR, hot=1 if env > .6 else .4, halo=(.2, .8, 1.4), end=.3, clip=m)


def hops(st, T):
    """a spark hops up off the water and falls back"""
    for i, age, life, r in T:
        a = r.uniform(0, 6.28); d = r.uniform(.2, .8); x0, y0 = FX + math.cos(a) * RX * d, FY + math.sin(a) * RY * d; u = age / life; z = 9 * 4 * u * (1 - u); x = x0 + (u - .5) * 4
        st.debris.px(x, y0 - z, WHT if u < .5 else AQ[6]); st.debris.px(x, y0 - z + 1, AQ[4]) if u < .7 else None


def charge(st, f):
    w = f / N; water(st, w, 1.0, (1, .8, .55, .3, .12, 0)[f])
    x, y = FX, FY
    if f < 4:                                                         # forks race out over the water from the middle
        reach = (10, 20, 28, 31)[f]; T = []
        for i in range(7): a = i * .898 + .3; T += fork(60 + i, (x, y), (x + math.cos(a) * reach, y + math.sin(a) * reach * SQ), f, 2, .2, 1, .4)
        volt(st.residue, T, (1.6, 1.4, 1.0, .6)[f], CUR, side=SIDE[:3] + (WHT,), cut=(0, 0, .2, .55)[f], halo=(.3, 1.0, 1.6), clip=cv2.dilate(shape()[0].astype(np.uint8), CROSS).astype(bool))
    if f < 2: heart(st, x, y - 2, (3.6, 2.4)[f], f, 5, TONES, CUR, (2.4, 1.6, .7, 0))
    if f >= 3: crawlers(st, cyc(f - NC + N, N, 4, (4, 6), 71, None, None), clamp((f - 2) / 3))
    shine(st, (.80, .70, .52, .38, .28, .22)[f])


def loop(st, f):
    T = f % N; w = T / N; c = math.cos(2 * math.pi * w); water(st, w, 1.0, .17 + .17 * c)            # the water flares with every pulse and dims between them, smoothly
    if T < 4: ring(st, (8, 16, 23, 29)[T], T / 3.5, 11, T)              # the pulse
    crawlers(st, cyc(T, N, 4, (4, 6), 71)); hops(st, cyc(T, N, 3, (3, 4), 81))
    shine(st, .28 + .10 * c)


def end(st, f):
    k = (f + 1) / NE_; w = (N + f * 1.2) / N; water(st, w % 1, 1 - clamp((k - .3) / .7) ** .9)
    crawlers(st, cyc(N + f * 1.2, N, 4, (4, 6), 71, None, N), 1 - k)
    shine(st, .18 * (1 - k) ** 1.5)


def zap(st, f):
    """current climbs out of the water up the enemy standing in it"""
    x, y = FX, FY - 11
    if f < 4:
        T = []
        for i, (dx, dy) in enumerate(((-9, 2), (8, 3))): T += fork(90 + i, (FX + dx * 1.5, FY + dy), (x + dx * .35, y + 2), f, 2, .25, 1, .35)
        plasma(st, limbs(T, (1.0, .9, .6, .4)[f]), 1, CUR if f < 2 else FADE[0], SIDE, ((1.5, .9, .3, 0), (1.5, .9, .3, 0), (1.1, .6, .2, 0), (.8, .3, -.2, 0))[f])
    if f >= 1: crawl(st.front, f, 21, [(j, f - 1 - j * .9, 4.5, np.random.default_rng(210 + j)) for j in range(2) if 0 <= f - 1 - j * .9 < 4.5], (12.5, 11, 11), 1.0, 1.0, (CUR, CUR))
    for i in range(5):                                                # the water jumps where the current leaves it
        g = np.random.default_rng(400 + i); a = g.uniform(0, 6.28); d = g.uniform(5, 11); t = f - g.uniform(0, .8)
        if 0 < t < 3: x0, y0 = FX + math.cos(a) * d * 1.3, FY + math.sin(a) * d * SQ; z = 6 * t - 2 * t * t; st.debris.px(x0 + math.cos(a) * t, y0 - max(0, z), AQ[6] if t < 1.5 else AQ[5])
    shine(st, (.6, .45, .3, .18, .08, .03)[f], FX, FY, 14, 6, False)


def draw(anim, d, phase, f):
    st = Stage(); marks(st)
    {'charge': charge, 'loop': loop, 'end': end, 'zap': zap}[phase](st, f)
    return st


LAYERS = 'water on the layer ground (the game may draw its own pool there instead), the current on residue, sparks on debris, light additive'


def meta(anim, d, phase):
    fp = {'shape': 'ellipse', 'radius_px': RX, 'squash': SQ}
    if phase == 'charge': return {'origin': 'target_feet', 'events': [(0, 'charge')], 'next': 'loop', 'ground_footprint': fp, 'note': 'the field (charge) at its centre. ' + LAYERS}
    if phase == 'loop': return {'origin': 'target_feet', 'events': [(0, 'pulse', {'zaps_foes_in_field': True})], 'next': None, 'ground_footprint': fp, 'pulse_ms': 550, 'note': 'one loop = one pulse of the game (0.55 s): play zap on every foe standing in it at frame 0. ' + LAYERS}
    if phase == 'end': return {'origin': 'target_feet', 'events': [(NE_ - 1, 'ground_clear')], 'next': None, 'ground_footprint': fp, 'note': LAYERS}
    return attach({'events': [(0, 'impact'), (0, 'damage_pulse')], 'next': None, 'note': 'on an enemy standing in the charged water, at every pulse. Then shock_loop'})


def timeline(anim, d):
    a = 100; L = a + 50 * NC; Z = L + 50 * N * 2; p = (10, -4)
    return {'len': Z + 60 * NE_ + 200, 'hero': None, 'sprites': slime(0, Z + 60 * NE_ + 200, p), 'moments': [a, a + 50, a + 100, a + 200, L, L + 50, L + 100, L + 300, Z + 60, Z + 300],
            'clips': [{'part': 'charge', 'at': a}, {'part': 'loop', 'at': L, 'until': Z}, {'part': 'end', 'at': Z}, {'part': 'zap', 'at': L, 'pos': p}, {'part': 'zap', 'at': L + 550, 'pos': p}]}
