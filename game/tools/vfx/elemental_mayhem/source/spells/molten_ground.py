"""molten_ground - reaction: fire meets earth and the ground melts (game: MayhemField, a fire field + E (or earth + F) -> 'lava' field, radius 32, squash .7, it burns every foe standing in it, lives 1.8 s after the reaction).
The melt is FFE's approved lava lake (its drifting basalt plates with glowing gaps, its LAVA and basalt palettes, its swelling bubbles), without the crater: flat molten ground with a low crust rim.
form: glowing cracks run out from the middle, the ground darkens, melts from the middle outward and flares white-hot, then the first plates of crust float on it. loop: plates drift and the gaps between them open and close, bubbles swell and burst, embers rise, the glow beats; seamless (FFE's crater rhythm). cool: the glow goes out from the rim inward, the plates close into black basalt, thin smoke rises, the ground is clear again."""
from dirs import *
import cv2
from FFE import LAVA, BAS6, NL, med, grow1, _TX
from fire8 import embers, FIRE
from WWW import isl, edge, shift
from charged_water import RX, SQ
from wet_loop import marks

ID, NAME, TIER = 'molten_ground', 'Molten Ground', 0
N, NF, NC = NL, 10, 12
PH = {'form': (NF, 60, False), 'loop': (N, 60, True), 'cool': (NC, 80, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/molten_ground', 'origin': 'target_feet', 'kind': 'field', 'phases': PH}}
VIEW = {'reaction': ((150, 110), lambda dn: (75, 62))}
RY = RX * SQ
GLOW = (255, 100, 30)
RAYS = ((-2.9, 30), (-2.2, 24), (-1.5, 21), (-.8, 28), (-.1, 33), (.7, 26), (1.6, 20), (2.4, 29))      # the first cracks: angle, length


@lru_cache(None)
def crust_():
    """the crust: plates of clearly different sizes (a few big slabs, middling ones, small chips), some pairs grown together into one, long cracks across the big slabs. Each plate drifts on its own small circle once a loop, so the loop has no seam"""
    r = np.random.default_rng(23); P, S = [], []
    for s_, n_ in ((1.9, 4), (1.3, 9), (.9, 40)):
        for _ in range(n_ * 60):
            if sum(1 for q in S if q == s_) >= n_: break
            a, q = r.uniform(0, 6.28), RX * 1.15 * math.sqrt(r.random()); p = (math.cos(a) * q, math.sin(a) * q)
            if all(math.hypot(p[0] - o[0], p[1] - o[1]) > 4.5 * (s_ + so) for o, so in zip(P, S)): P.append(p); S.append(s_)
    P = np.array(P); S = np.array(S); n = len(P); grp = np.arange(n)
    for i in np.argsort(-S)[1:9:3]:                                      # some plates have grown into their neighbour: no gap between them
        d = np.hypot(*(P - P[i]).T); d[i] = 1e9; j = int(d.argmin()); grp[grp == grp[j]] = grp[i]
    big = [int(i) for i in np.argsort(-S)[:4]]; cr = []
    for k, i in enumerate(big):                                          # a long crack across each big slab, in its own coordinates
        a = r.uniform(0, 3.14); L = 6.5 * S[i]; m = 6; t = np.linspace(-.5, .5, m) * L; off = np.r_[0, r.uniform(-1.3, 1.3, m - 2), 0]
        cr.append((i, [(math.cos(a) * u - math.sin(a) * o, math.sin(a) * u + math.cos(a) * o) for u, o in zip(t, off)]))
    return P, S, grp, r.uniform(1.0, 2.4, n), r.uniform(0, 6.28, n), r.choice((-1, 1), n), r.random(n), cr


def crust(G, inn, T, heat):
    """FFE's lake painting (heat 1.3 all melt, .8 plates with glowing gaps, 0 black) on the uneven crust above"""
    P, S, grp, am, ph, sg, val, cr = crust_(); q = 2 * math.pi * T / N; n1 = _TX[1][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]
    X = _gx - FX + 2.2 * n1; Y = (_gy - FY) / SQ + 2.2 * _TX[2][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]
    C = np.stack([(x + a * math.cos(q * s + p), y + a * math.sin(q * s + p)) for (x, y), a, p, s in zip(P, am, ph, sg)])
    d = np.stack([np.hypot(X - cx, Y - cy) / s for (cx, cy), s in zip(C, S)]); ix = np.argsort(d, 0)[:2]; i, j = ix[0], ix[1]
    o0 = np.take_along_axis(d, ix[:1], 0)[0]; o1 = np.take_along_axis(d, ix[1:2], 0)[0]; v = (o1 - o0) * S[i] * 1.0; v = np.where(grp[i] == grp[j], 99, v)
    w = (.5 + 4.5 * max(0, heat) ** 1.25) * (.80 + .21 * np.sin(q + ph[i]) + .45 * n1); pl = med(inn & (v > w)); G.put(inn, LAVA[1] if heat > .12 else BAS6[1])
    for l, c, h in ((.92, 2, .22), (.66, 3, .35), (.40, 4, .50), (.17, 5, .80)):
        if heat > h: G.put(med(inn & (v < np.maximum(w * l, .8))), LAVA[c])
    G.put(pl, BAS6[1]); G.put(pl & np.roll(np.roll(pl, 2, 0), 1, 1) & (val[i] > .40), BAS6[2]); e = pl & ~np.roll(np.roll(pl, 1, 0), 1, 1) & np.roll(np.roll(pl, -1, 0), -1, 1); G.put(e, BAS6[3])
    if heat > .15:                                                       # the long cracks ride on their slab and glow
        for k, L in cr:
            cx, cy = C[k]; pts = [(FX + cx + x, FY + (cy + y) * SQ) for x, y in L]; 
            M = np.zeros(pl.shape, np.uint8); cv2.polylines(M, [np.round(np.array(pts)).astype(np.int32)], False, 1, 1); M = M.astype(bool) & pl & (i == k)
            G.put(M, LAVA[3] if heat > .6 else LAVA[2]); G.put(M & np.roll(M, 1, 1) & np.roll(M, -1, 1) & (heat > .75), LAVA[4])


@lru_cache(None)
def outline_():
    X, Y = _gx - FX, _gy - FY; th = np.arctan2(Y / SQ, X); r = np.hypot(X, Y / SQ); n = .07 * np.sin(3 * th + .6) + .05 * np.sin(5 * th + 2.1) + .03 * np.sin(9 * th + 1); return r / (RX * (1 + n))


def ground_(st, g, heat, T, a=1.0):
    """g 0..1 = how far it has melted, heat as FFE's lake (1.3 all melt .. 0 black). A low rim of crust, lit on its far side by the melt"""
    q = outline_(); inn = med(q < g * .90); rim = med(q < g * .90 + .10) & ~inn
    if not (inn | rim).any(): return inn
    G = st.ground; G.alpha = .45 * a; G.put(med(q < g + .22) & ~inn & ~rim, (30, 14, 30)); G.alpha = a
    G.put(grow1(inn | rim) & ~inn & ~rim, BAS6[0]); G.put(rim, BAS6[2]); G.put(rim & (_gy < FY) & (_gx < FX + 10), BAS6[3]); G.put(rim & ~shift(rim | inn, 0, 1) & (_gy > FY), BAS6[1])
    if inn.any():
        crust(G, inn, T, heat); wall = inn & ~shift(inn, 0, 2); G.put(wall, LAVA[0] if heat > .3 else BAS6[0]); G.put(wall & ~shift(wall, 0, -1) & shift(inn, 0, -1), LAVA[3] if heat > .6 else LAVA[1] if heat > .2 else BAS6[2])
    G.alpha = 1.; return inn


def cracks(st, k, heat=1.0):
    """glowing cracks that run out from the middle before it melts"""
    if k <= 0: return
    for i, (a, L) in enumerate(RAYS):
        r = np.random.default_rng(70 + i); l = L * min(1, k * (1.1 - .1 * (i % 3))); P = [(FX, FY)]; n = max(2, int(l / 5))
        for j in range(1, n + 1): t = j / n; P.append((FX + math.cos(a) * l * t + r.uniform(-1.3, 1.3), FY + math.sin(a) * l * t * SQ + r.uniform(-.8, .8)))
        st.ground.line(P, LAVA[1], 2); st.ground.line(P, LAVA[3] if heat > .5 else LAVA[2], 1); st.ground.line(P[:max(2, n // 2)], LAVA[5], 1)


def bubbles(st, T, inn, stop=None):
    """bubbles swell in the melt and burst (FFE)"""
    for i, a, l, r in cyc(T, N, 4, (5, 8), 5, None, stop):
        q, d = r.uniform(0, 6.28), .72 * math.sqrt(r.random()); x, y = FX + math.cos(q) * d * RX, FY + math.sin(q) * d * RY; t = a / l; s = 1.0 + 2.0 * t
        if not inn[int(y), int(x)]: continue
        if t < .8: st.ground.disc(x, y, s + 1, s * .8 + 1, LAVA[1]); st.ground.disc(x, y, s, s * .8, LAVA[4]); st.ground.px(x - 1, y - s * .5, LAVA[6], 1)
        else: st.ground.line([(x - 3, y), (x - 2, y - 3)], LAVA[5], 1); st.ground.line([(x + 2, y), (x + 2, y - 4)], LAVA[4], 1); st.ground.px(x, y - 5, LAVA[4], 1)


def sparks(st, T, n=6, stop=None):
    E = []
    for i, a, l, r in cyc(T, N, n, (7, 11), 15, None, stop): q, d = r.uniform(0, 6.28), .85 * math.sqrt(r.random()); x, y = FX + math.cos(q) * d * RX, FY + math.sin(q) * d * RY; v = r.uniform(1.8, 3.0); E.append((x + 2 * math.sin(a * .7 + i), y - v * a, 0, -v * .9, a / l, 2 if i % 3 == 0 else 1))
    embers(st.front, E)


def light(st, k, b=0.):
    if k > 0: st.pool(FX, FY, 48, GLOW, (.26 + .05 * b) * k); st.pool(FX, FY - 2, 28, (255, 150, 60), (.12 + .04 * b) * k)


def hush(st):
    if st.glow is not None: m = st.ground.a[..., 3] == 255; st.glow[m] *= .30


def form(st, f):
    k = (f + 1) / NF; cracks(st, clamp(f / 3.5), 1.0)
    g = clamp((f - 1.5) / 6) ** .8; heat = 1.3 if f < 7 else (1.3, 1.1, .92)[f - 7]
    if g > 0: inn = ground_(st, g, heat, f - NF + N)                  # it ends exactly where the loop starts
    if f == 2: st.flash.poly([(FX + math.cos(i * .785 + .3) * (9 if i % 2 else 4) , FY + math.sin(i * .785 + .3) * (9 if i % 2 else 4) * SQ) for i in range(8)], LAVA[5]); st.flash.disc(FX, FY, 2.6, 1.8, LAVA[6])
    light(st, min(1, .4 + k)); hush(st)
    if f >= 5: sparks(st, f - NF + N, 6)


def heat_at(T): return .82 + .08 * math.sin(2 * math.pi * T / N)


def loop(st, f):
    T = f % N; b = math.sin(2 * math.pi * T / N); inn = ground_(st, 1.0, heat_at(T), T); bubbles(st, T, inn); sparks(st, T); light(st, 1, b); hush(st)


def wisps(st, t, k):
    """thin threads of smoke off the cooling crust"""
    for j, (x, y, ph) in enumerate(((-12, -3, 0), (9, -6, 2), (2, 6, 4))):
        h = (5 + 9 * k) * (1 - .25 * j); x0, y0 = FX + x, FY + y; P = [(x0 + 1.6 * math.sin(ph + q * .5 + t * .5) * min(1, q / 4), y0 - q) for q in np.arange(1, h + 1, 1.0)]
        if len(P) > 1: st.dissipate.line(P, hx('#7c6a6b'), 1); st.dissipate.line(P[:len(P) // 2], hx('#a8948a'), 1)


def cool(st, f):
    k = (f + 1) / NC; T = N + f * .8; heat = .82 * (1 - k ** .8) ** 1.3
    inn = ground_(st, 1.0, heat, T % N, 1 - clamp((k - .65) / .35))
    if heat > .4: bubbles(st, T, inn, N)
    if heat > .25: sparks(st, T, 6, N)
    if .2 < k < .95: wisps(st, f, k)
    light(st, max(0, 1 - k * 1.3)); hush(st)


def draw(anim, d, phase, f):
    st = Stage(); marks(st)
    {'form': form, 'loop': loop, 'cool': cool}[phase](st, f)
    return st


LAYERS = 'the melt lies on the layer ground (the game may draw its own pool there instead), embers on front, smoke on dissipate, light additive'


def meta(anim, d, phase):
    fp = {'shape': 'ellipse', 'radius_px': RX, 'squash': SQ}
    if phase == 'form': return {'origin': 'target_feet', 'events': [(0, 'cracks'), (2, 'melts'), (NF - 1, 'molten')], 'next': 'loop', 'ground_footprint': fp, 'note': 'the field (lava) at its centre. ' + LAYERS}
    if phase == 'loop': return {'origin': 'target_feet', 'events': [], 'next': None, 'ground_footprint': fp, 'note': 'seamless; every foe standing in it burns: show burn_loop on it. ' + LAYERS}
    return {'origin': 'target_feet', 'events': [(NC - 1, 'ground_clear')], 'next': None, 'ground_footprint': fp, 'note': LAYERS}


def timeline(anim, d):
    from wet_loop import slime
    a = 100; L = a + 60 * NF; Z = L + 60 * N * 2; p = (14, -3)
    return {'len': Z + 80 * NC + 200, 'hero': None, 'sprites': slime(0, Z + 80 * NC + 200, p), 'moments': [a, a + 120, a + 240, a + 360, a + 540, L + 300, L + 700, Z + 240, Z + 640, Z + 900],
            'clips': [{'part': 'form', 'at': a}, {'part': 'loop', 'at': L, 'until': Z}, {'part': 'cool', 'at': Z}]}
