"""mud_formation - reaction: water and earth meet on the ground and it turns to mud (game: MayhemField, a water field + E (or earth + W) -> 'mud' field, radius 32, squash .7, it bogs down every foe standing in it, lives 1.8 s after the reaction).
The mud is EW's approved thick caramel mud (its own relief painter, palette and swelling bubbles), laid out as a round pool.
form: the water darkens, mud wells up out of it in several places, churns and throws a few gobs, the heaps run together and settle. loop: the pool lies still and glossy, bubbles swell, open and leave rings; seamless (EW's puddle timing). dry: it skins over, goes pale and cracks, shrinks and is gone.
bog: on an enemy standing in it: a collar of mud round its feet that swells and sucks, a gob slides down its side; seamless."""
from dirs import *
from FFE import grow1
from EW import thick, swellups, Relief, BROWN, WET, MX, MY, ROWS, GH, PU
from EEW import flat, shine, water
import cv2
from WWW import isl, edge, shift, AQ
from charged_water import water as pond, RX, SQ
from wet_loop import marks, attach, slime

ID, NAME, TIER = 'mud_formation', 'Mud Formation', 0
N, NF, ND, NB = 24, 12, 10, 8
PH = {'form': (NF, 60, False), 'loop': (N, 80, True), 'dry': (ND, 70, False), 'bog': (NB, 100, True)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/mud_formation', 'origin': 'target_feet', 'kind': 'field', 'phases': PH}}
VIEW = {'reaction': ((150, 110), lambda dn: (75, 62))}
RY = RX * SQ
DRY = [hx(c) for c in ('#2a1719', '#4e2c22', '#7a4f33', '#9c7049', '#bc9466', '#d6b585', '#ead3a6')]          # the same mud when it skins over and dries pale
BUBBLES = ((-13, -6, 4.0, 18.2, 12), (9, -9, 3.4, 3.0, 9), (14, 5, 4.4, 13.2, 12), (-4, 8, 3.2, 5.7, 9), (-21, 4, 3.0, 10.7, 8))      # x, y from the middle, radius, start, life (EW's rhythm)
WELLS = ((-12, -4, 0, 1.0), (10, -7, 1, .9), (3, 7, 2, .95), (-18, 6, 3, .7), (20, 3, 2.5, .75))   # where the mud wells up first: x, y, frame, size


@lru_cache(None)
def field():
    """how thick the mud lies when the pool is full (on EW's ground grid)"""
    X, Y = MX - FX, MY - FY; th = np.arctan2(Y / SQ, X); R = RX * (.92 + .07 * np.sin(3 * th + 1) + .05 * np.sin(5 * th + 2) + .04 * np.sin(8 * th + .5) + .22 * np.maximum(0, np.sin(7 * th + 1.3)) ** 6 + .16 * np.maximum(0, np.sin(4 * th + 2.2)) ** 8); return (3 * np.clip(1 - (np.hypot(X, Y / SQ) / R) ** 2, 0, 1)).astype(np.float32)


def wells(t):
    """the pool while it forms: heaps that well up out of the ground and run together"""
    X, Y = MX - FX, MY - FY; M = np.zeros_like(MX)
    for x, y, t0, s in WELLS:
        u = clamp((t - t0) / 6); r = (5 + 15 * u) * s; th = np.arctan2((Y - y) / SQ, X - x); j = int(t0 * 10)
        r = r * (1 + .28 * np.sin(3 * th + j) + .16 * np.sin(5 * th + 2 * j + 1) + .22 * np.maximum(0, np.sin(7 * th + j)) ** 6)          # it spills out in lobes and tongues, never round
        if u > 0: M = np.maximum(M, (.8 + 1.4 * u) * np.clip(1 - (np.hypot(X - x, (Y - y) / SQ) / r) ** 2, 0, 1) ** .6)
    return np.maximum(M, field() * clamp((t - 4) / 6)).astype(np.float32)


def bubbles(): return tuple((FX + x, FY + y, r, t0, n) for x, y, r, t0, n in BUBBLES)


def lie(M, calm, hi):
    """EEW's flat field, with its edge run out to nothing: the pool lies in the ground, no raised wall, no lit lower lip"""
    z, on = flat(M, calm, hi)
    if not on.any(): return z, on
    dd = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); return (z * np.clip((dd - .5) / 6, 0, 1) ** .9).astype(np.float32), on


def pool(st, M, calm, f=None, pal=BROWN, hi=1.3, gloss=.962, wet=1.0, ring=1.0):
    """the pool lies flat (EEW's accepted field): a thin wet lip at its edge, soft wide mottles, broad shine, a little sky water standing in its hollows, a dark wet rim in the ground round it. No lit lower lip"""
    z, on = lie(M, calm, hi); z0 = z
    if f is not None: z = swellups(z, on, f, bubbles())
    if not on.any(): return
    G = st.ground; o = on[PU:PU + H].astype(np.uint8)
    r1 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0) & ~on[PU:PU + H]; r2 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 7))) > 0) & ~on[PU:PU + H] & ~r1
    G.alpha = .30 * ring; G.put(r2, BROWN[1]); G.alpha = .55 * ring; G.put(r1, BROWN[1]); G.alpha = 1.
    before = G.a[..., 3].copy(); old = G.a.copy()
    Relief(z, on, pal, bump=1.45, lv=(.28, .52, .78, .93), gloss=gloss, cream=.72).paint(G)
    mud = (G.a != old).any(-1); low = mud & ~shift(mud, 0, -1); G.put(low, BROWN[1]); G.put(mud & ~shift(mud, 0, 1) & ~low, BROWN[2])      # a thin dark wet rim all round, darkest along the near edge
    shine(G, z, on, pal, max(calm, .5))
    if calm > .4 and wet > .05: water(G, z0, on, calm * wet)


def gobs(st, t):
    """gobs of mud thrown up while it churns: round, wet, a lit top"""
    r = np.random.default_rng(31)
    for i in range(4):
        x0, y0, t0, s = WELLS[i % len(WELLS)]; a = r.uniform(0, 6.28); v = r.uniform(1.2, 2.6); vz = r.uniform(3.2, 5.0); age = t - t0 - r.uniform(1, 3)
        if age <= 0: continue
        z = 2 + vz * age - .55 * age * age
        if z < 0: continue
        x, y = FX + x0 + math.cos(a) * v * age, FY + y0 + math.sin(a) * v * age * SQ - z; R = r.uniform(1.8, 2.5)
        st.shade(x, FY + y0 + math.sin(a) * v * age * SQ, R, R * .5, .25); st.debris.disc(x, y + .5, R + .6, R + .5, BROWN[1]); st.debris.disc(x, y, R, R * .9, BROWN[3]); st.debris.disc(x - R * .3, y - R * .3, R * .45, R * .4, BROWN[4]); st.debris.px(x - R * .4, y - R * .5, BROWN[6])


def form(st, f):
    t = f * 1.2 + .5
    if f < 7: pond(st, f / 11, 1 - clamp((f - 2) / 5) * .9, 0)       # the water: the mud spreads under it and takes it
    if f < 4:                                                         # earth clouds the water from below
        X, Y = _gx - FX, _gy - FY
        for x, y, t0, s in WELLS:
            u = clamp((t - t0 + 1.5) / 4)
            if u > 0: m = np.hypot(X - x, (Y - y) / SQ) < (4 + 9 * u) * s * (1 + .18 * wavp(int(t0 * 7) + 3, X / 5, Y / 4)); st.ground.alpha = .45; st.ground.put(m, BROWN[2]); st.ground.alpha = 1.
    if 1 <= f < 4: before = st.ground.a.copy()
    if f >= 1: pool(st, wells(t), 1.0 if f < 3 else clamp((f - 3) / 8), pal=BROWN, f=None if f < NF - 1 else 0, hi=(.5, .6, .8, 1.0)[f] if f < 4 else 1.3, wet=clamp((f - 6) / 4), ring=clamp((f - 1) / 4))      # it wells up flat, dark and glossy: wet mud spreading, not heaps
    if 1 <= f < 4: wetlook(st, before, t, f)
    gobs(st, t)


def wetlook(st, before, t, f):
    """what makes the welling mud read wet and soft, not like stones: no hard ink edge in the water, a shining rim of water hugging it, glossy streaks on top"""
    G = st.ground; mud = (G.a != before).any(-1) & (G.a[..., 3] > 0); edge = mud & ~(shift(mud, 1, 0) & shift(mud, -1, 0) & shift(mud, 0, 1) & shift(mud, 0, -1))
    k = (1, 1, .6)[f - 1]; G.alpha = k; G.put(edge & (_gy < FY + 30), BROWN[2]); G.put(edge & ~shift(mud, 0, 1), BROWN[1]); G.alpha = 1.
    rim = grow1(mud) & ~mud & (before[..., 3] > 0); G.alpha = .8 * k; G.put(rim & (_gy <= FY + 40) & ~shift(mud, 0, -1), AQ[6]); G.alpha = 1.
    for x, y, t0, sz in WELLS:
        u = clamp((t - t0) / 6)
        if u <= .05: continue
        r = (5 + 15 * u) * sz; x0, y0 = FX + x - r * .35, FY + y - r * .30 * SQ; L = max(2, int(r * .35))
        m = mud & (np.abs(_gy - y0) < .6) & (_gx >= x0) & (_gx < x0 + L); G.put(m, BROWN[5]); G.put(m & (_gx < x0 + 1), BROWN[6])
        m2 = mud & (np.abs(_gy - y0 - 2) < .6) & (_gx >= x0 + L * .6) & (_gx < x0 + L * .6 + 2); G.put(m2, BROWN[5])


def loop(st, f): pool(st, field(), 1.0, f % N)


def dry(st, f):
    k = (f + 1) / ND; pal = BROWN if k < .3 else DRY
    z, on = lie(np.clip(field() - 2.2 * k ** 2.2, 0, None), 1.0, 1.3 * (1 - .6 * k))
    if on.any() and k > .2:                                           # it cracks as it dries
        X, Y = MX - FX, MY - FY; c = np.abs(wavp(91, X / 9, Y / 6)) < .05 + .05 * k; z = np.where(c & on, z - 1.2, z)
    if on.any():
        o = on[PU:PU + H].astype(np.uint8); r1 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0) & ~on[PU:PU + H]; st.ground.alpha = .55 * max(0, 1 - k * 1.4); st.ground.put(r1, BROWN[1]); st.ground.alpha = 1.
        Relief(z, on, pal, bump=1.45, lv=(.28, .52, .78, .93), gloss=.962 if k < .3 else .999, cream=.72 if k < .3 else 9).paint(st.ground)
        if k < .3: shine(st.ground, z, on, pal, 1.0); water(st.ground, z, on, 1 - k / .3)
    if k > .55: st.ground.a[..., 3] = (st.ground.a[..., 3] * max(0, (1 - k) / .45)).astype(np.uint8)


def bog(st, f):
    """mud round the feet (it only plays in the mud pool, which is the ground): a low ragged lip of mud that covers the feet; it swells and sucks once a loop, a bubble opens in it, a thin run of mud slides down the side"""
    T = f % NB; w = T / NB; s = math.sin(2 * math.pi * w); X, Y = _gx - FX, _gy - FY; A = np.arctan2(Y, X)
    top = -2.6 - .5 * s + .9 * np.sin(X * .75 + 2 * math.pi * w) + .5 * np.sin(X * 1.6 - 4 * math.pi * w + 1)                                  # the lip: ragged top, it swells and sinks
    lip = (np.hypot(X / (12.8 + .4 * s), Y / 4.2) < 1) & (Y > top) & (Y < 3)
    lip = isl(lip, 4); lay = st.front; lay.put(lip, BROWN[3]); lay.put(lip & ~shift(lip, 0, 1), BROWN[4])
    lay.put(lip & ~shift(lip, 0, 1) & (X < -2) & ((X.astype(int) % 5) < 2), BROWN[5]); lay.put(lip & shift(lip, 0, 1) & ~shift(lip, 0, -1), BROWN[1])
    lay.put(edge(lip, 1, 0) | edge(lip, -1, 0), BROWN[2])
    u = (w * 2) % 1                                                   # a bubble swells in the lip and opens
    if u < .7: q = u / .7; bx, by = FX + (5 if w < .5 else -6), FY - .5; rr = .6 + 1.2 * q; lay.disc(bx, by, rr, rr * .8, BROWN[4] if q < .85 else BROWN[2]); lay.px(bx - .4, by - .5, BROWN[6]) if q < .85 else None
    for j, (side, ph) in enumerate(((-1, 0.), (1, .5))):                # a thin run of mud slides down the side of the body
        u = (w + ph) % 1
        if u < .7:
            q = u / .7; x = FX + side * (10.5 - 1.0 * q); y = FY - 9 + 6 * q ** 1.3
            st.front.line([(x, y - 2 - 2 * q), (x, y)], BROWN[2], 1); st.front.px(x, y + 1, BROWN[1]); st.front.px(x, y, BROWN[3])


def draw(anim, d, phase, f):
    st = Stage(); marks(st)
    {'form': form, 'loop': loop, 'dry': dry, 'bog': bog}[phase](st, f)
    return st


LAYERS = 'the mud lies on the layer ground (the game may draw its own pool there instead); thrown gobs on debris'


def meta(anim, d, phase):
    fp = {'shape': 'ellipse', 'radius_px': RX, 'squash': SQ}
    if phase == 'form': return {'origin': 'target_feet', 'events': [(0, 'mud_forms'), (NF - 1, 'settled')], 'next': 'loop', 'ground_footprint': fp, 'note': 'the field (mud) at its centre. ' + LAYERS}
    if phase == 'loop': return {'origin': 'target_feet', 'events': [], 'next': None, 'ground_footprint': fp, 'note': 'seamless; every foe standing in it shows bog. ' + LAYERS}
    if phase == 'dry': return {'origin': 'target_feet', 'events': [(ND - 1, 'ground_clear')], 'next': None, 'ground_footprint': fp, 'note': LAYERS}
    return attach({'events': [], 'next': None, 'note': 'status while a foe stands in the mud (it is slowed): draw the enemy between back and front, the near half of the collar covers its feet. Seamless'})


def timeline(anim, d):
    a = 100; L = a + 60 * NF; Z = L + 80 * N; p = (8, -2)
    return {'len': Z + 70 * ND + 200, 'hero': None, 'sprites': slime(0, Z + 70 * ND + 200, p), 'moments': [a, a + 120, a + 240, a + 360, a + 540, L, L + 640, L + 1280, Z + 210, Z + 560],
            'clips': [{'part': 'form', 'at': a}, {'part': 'loop', 'at': L, 'until': Z}, {'part': 'dry', 'at': Z}, {'part': 'bog', 'at': L, 'until': Z, 'pos': p}]}
