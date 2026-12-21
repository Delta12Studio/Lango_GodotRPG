"""IEW - Slush Rock. Tier 3 advancing front (the game's "avalanche"): 158 px in 6 steps of .09 s.
Slush and grit run together in her one hand; she hurls it, it strikes the ground and swells into an avalanche: balls of wet snow that roll over each other,
dirty with grit, rocks and blocks of ice tumbling in it, powder snow boiling up over its crest and left behind. It leaves a field of slush. At the end of its run
it slumps and bursts in a cloud of powder, rocks roll out of it and shards of ice break out of the heap. The heap and the slush melt last.
From the original: the heavy heap of slush balls with grey-brown grit, the rocks, the powder billows bright on top, the dirty slush field, the ice shards at the end."""
from dirs import *
from sim import crystal3, stone, rotm, _gx, _gy
from WWW import Suds, View, STRIKE, isl, shift, edge, flat
from III import NEAR, mouth, puffs, CROSS
from ILL import glint

ID, NAME, TIER = 'IEW', 'Slush Rock', 3
N = 12                                                                # frames in one loop of the running avalanche
PH = {'start': (6, 50, False), 'grow': (6, 50, False), 'travel': (N, 50, True), 'crash': (14, 50, False), 'pile': (12, 100, True), 'pile_end': (12, 60, False),
      'field': (14, 50, False), 'slush': (16, 100, True), 'slush_end': (12, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'advancing_ground_front', 'body': 'cast_hold'}}
REACH, STEPS = 158., 6
VEL = 12.5                                                            # px per frame the front runs (250 px/s), as the Frost Flood
GROW = ((24, .64), (27, .72), (30, .80), (32.5, .87), (34.5, .93), (36, .96))      # half width, size
HW, SIZE = 36., .96
def width(u): return 21 + 20 * np.clip(np.asarray(u, float) / REACH, 0, 1)
SMIN = {'N': 52, 'NE': 56, 'NW': 56, 'E': 44, 'W': 44, 'SE': 40, 'SW': 40, 'S': 34}      # px from her feet (screen, along the cast) where the heap may begin: clear of her and ~25 px past her hand
def strikes(d): s = STRIKE[d.name]; return [max(float(s[k]), SMIN[d.name] + 4 + 3 * k) for k in range(4)]
def go(d): return max(float(STRIKE[d.name][4]), strikes(d)[3] + 6)
def along(d): vw = View(d, 0); x, y, _ = vw(100., 0., 0.); return float(math.hypot(x - FX, y - FY)) / 100      # screen px per world px along the cast
def taper(d, at):
    """the heap fades to nothing toward her: at = screen px from her feet of the heap's own ground point (None: far out, no taper)"""
    if at is None: return lambda U: 1.0
    sc, s0 = along(d), SMIN[d.name]; return lambda U: float(smooth(at + U * sc, s0, s0 + 16))

P_ = lambda *c: [hx(x) for x in c]
SNOWB = P_('#2b3f80', '#4a6fb8', '#82a7dc', '#bdd5f2', '#e8f2fc', '#ffffff')      # snow: white, with clean blue shadows
GRITS = P_('#2c2128', '#4d3a3a', '#71574f', '#957a6c', '#b6a090', '#d8cbbd')      # earth torn up with it: warm taupe, in few big patches
ROCKC = P_('#1d1418', '#3a2a2a', '#5a4238', '#7c5f4a', '#a08262', '#c4aa88')      # brown rocks
ICEC = P_('#1f3f86', '#2f6fc4', '#59aee8', '#9cdcf8', '#d8f5fd', '#ffffff')
POW = P_('#7d98c6', '#adc4e2', '#dce9f5', '#ffffff')                              # powder snow
SLG = P_('#34488a', '#5f80c0', '#93b2e0', '#c0d6f2', '#e4eefa', '#ffffff')        # slush on the ground
INK = hx('#121830'); WHT = (255, 255, 255)


def height(U, V, hw, size, slump=0.0):
    """the heap: steep front (its middle runs ahead), crest, long back slope"""
    q = np.clip(np.abs(V) / hw, 0, 1.3); a = U + 7 * (V / hw) ** 2 * size + 4.5 * size * np.sin(V * .31 + 1.7) * np.sin(V * .13 - .4); H0 = 33 * size * (1 - .62 * slump)
    return H0 * np.clip(1 - q ** 2.2, 0, 1) ** .7 * smooth(-a, -3 - 6 * slump, 13 + 12 * slump) * (1 - smooth(-a, 14, 76 * size + 12 * slump)) ** 1.3


def mass(st, d, T, hw, size, rel=None, stop=None, slump=0.0, u0=0.0, melt=0.0, cloud_=1.0, behind=False, at=None):
    """the avalanche, T frames into its loop. Its own ground point is (FX, FY) + u0 along the cast"""
    vw = View(d, u0); B, C, J = Suds(vw), Suds(vw), Suds(vw); w = T / N; R = np.random.default_rng(3); g = 1 - melt; settle = 1 - slump; tp = taper(d, at); hgt = lambda U, V: float(height(U, V, hw, size, slump)) * tp(U)
    for a in np.arange(-70, 3, 8.5):                                  # the body: big lumps that churn in place
        for j, b in enumerate(np.arange(-48, 48.1, 8.0)):
            U = a + R.uniform(-2.5, 2.5) + (3 if j % 2 else 0); V = b + R.uniform(-2.5, 2.5); rr = R.uniform(.8, 1.15); ph = R.uniform(0, 6.28); dirty = R.uniform() < .09; h = hgt(U, V)
            if h < 1.5 or (h < 7 and ph < 2.2) or tp(U) < .2: continue                 # the tail tears into loose lumps
            r = (3.6 + .36 * h) * rr * g * (1.25 if dirty else 1.0); Z = max(h - r, -.4 * r) - 4 * melt + .8 * settle * math.sin(2 * math.pi * w + ph)
            (C if dirty else B).add(U + 1.2 * settle * math.cos(2 * math.pi * w + ph), V, Z, r)
    for i, age, life, r in cyc(T, N, 34, (6, 9), 41, rel, stop):     # lumps that roll over the crest and down the front
        p = age / life; V = r.uniform(-.85, .85) * hw; sz = r.choice((4.0, 6.0, 8.5)) * r.uniform(.85, 1.15) * size * g; dirty = False; U = lerp(-38 * size, 6, p ** 1.15) - 7 * (V / hw) ** 2 * size
        h = hgt(U, V)
        if tp(U) < .3: continue
        sz *= 1 - smooth(p, .82, 1.0) * settle; Z = h + sz * .35 + 3 * math.sin(math.pi * p) * size * settle - 4 * melt
        (C if dirty else B).add(U, V, Z, sz)
    for i, age, life, r in cyc(T, N, 11, (5, 7), 47, rel, stop):     # the front tears: jets of snow thrown up and ahead, thick at the root, thin and broken at the tip; low ones skid along the ground
        low = i % 3 == 0; vu, vz = r.uniform(3.0, 5.5), (r.uniform(.6, 1.4) if low else r.uniform(4.5, 7.5)); V0 = r.uniform(-.9, .9) * hw; sp = r.uniform(-.5, .5); r0 = r.uniform(3.6, 5.0) * size
        for j in range(8):
            a_ = age - j * .32
            if a_ <= 0 or settle <= .5 or tp(0) < .5 or size < .6: continue
            U = -2 + vu * a_; Z = (2.5 if low else 12 * size) + vz * a_ - (.25 if low else .9) * a_ * a_; rr_ = r0 * (1 - j / 11) * (1 - .5 * smooth(age / life, .6, 1.0))
            if Z > 0 and rr_ > .9 and not (j in (3, 6) and i % 2): J.add(U, V0 + sp * a_, Z, rr_ + .4)
    mB, mC = B.mask(None, 1.5, 10), C.mask(None, 1.5, 6); vis = mC & (C.near >= B.near - .5); on = mB | vis
    if not on.any(): return vw, B, on
    lay = st.back if behind else st.front
    B.draw(lay, mB & ~vis, SNOWB, .7, 10, melt=4.5, up=-.08); C.draw(lay, vis, GRITS, .7, 8, melt=2.5, up=-.08); boulders(lay, d, vw, B, T, hw, size, slump, melt, before=True, tp=tp); boulders(lay, d, vw, B, T, hw, size, slump, melt, rel=rel, stop=stop, tp=tp)
    mJ = (J.near > -9e3) & ~lay.on(); J.draw(lay, mJ, SNOWB[2:], .6, 2, up=.10); on = on | mJ
    rim = cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on & ~lay.on(); lay.put(rim, INK)
    for a in (-30, -8):
        if tp(a * size) < .5: continue
        x, y, _ = vw(a * size, 0, 0); st.shade(x + 2, y + 1, hw * .80 * (1 + .3 * slump), hw * .34)
    if cloud_ > 0: powder(st, d, vw, T, hw, size, rel, stop, cloud_ * (1 - melt), tp)
    return vw, B, on


def boulders(lay, d, vw, B, T, hw, size, slump, melt, rel=None, stop=None, before=False, tp=lambda U: 1.0):
    """rocks and blocks of ice: big ones half buried in the heap (before the snow), small ones that tumble over it (after the snow, hidden where the snow is nearer)"""
    w = T / N; g = 1 - melt
    if before:
        for U, V, s, sd, ice_ in ((-22, -12, 10.5, 1, 0), (-36, 14, 8.0, 2, 1), (-10, 19, 7.5, 3, 0)):
            h = float(height(U, V, hw, size, slump)) * tp(U); x, y, _ = vw(U, V, max(0, h - s * .15) - 4 * melt)
            if h > 3: stone(lay, x, y, s * size * g, d.spin(2 * math.pi * w * (1 - slump) + sd), seed=sd, cols=ICEC if ice_ else ROCKC, flat=.88, long=1.1, faces=9, outline=INK)
        return
    for i, age, life, r in cyc(T, N, 3, (8, 10), 52, rel, stop):
        p = age / life; V = r.uniform(-.7, .7) * hw; s = r.uniform(5.0, 7.5) * size * g; U = lerp(-36 * size, 4, p) - 7 * (V / hw) ** 2 * size; h = float(height(U, V, hw, size, slump)); Z = h + s * .5 - 4 * melt
        if s < 1.5 or p > .9 or tp(U) < .4: continue
        x, y, near = vw(U, V, Z); t = Lay(); stone(t, x, y, s, d.spin(-age * 1.3 + i), seed=60 + i, cols=ICEC if i % 2 == 0 else ROCKC, flat=.9, long=1.1, faces=8, outline=INK)
        m = t.on() & (B.near <= near + s * 1.2); lay.put(m, t.a[..., :3][m])


def powder(st, d, vw, T, hw, size, rel, stop, k, tp=lambda U: 1.0):
    """powder snow bursts up and out of the crest in big billows, bright on top, and is left behind torn"""
    P = []
    for i, age, life, r in cyc(T, N, 8, (8, 11), 63, rel, stop):
        q = age / life; U = -8 * size - VEL * .40 * age; side = 1 if i % 2 else -1; V = (r.uniform(.1, .8) * hw + 1.6 * age) * side; Z = float(height(-12 * size, V, hw, size)) * tp(-12 * size) - 2 + 3.4 * age
        rr = (9 + 14 * q) * size * k * r.uniform(.85, 1.15) * (1 - .5 * smooth(q, .78, 1.0))
        if tp(U) < .5: continue
        for j in range(3): x, y, _ = vw(U - 5 * j, V + (0, 7, -6)[j] * side, Z - 5 * j); P.append((x, y, rr * (1, .76, .60)[j], 1 - .45 * smooth(q, .6, 1.0)))
    for i, age, life, r in cyc(T, N, 4, (5, 7), 66, rel, stop):    # and bursts up at the very front
        q = age / life; V = r.uniform(-.75, .75) * hw; U = 2 - VEL * .2 * age; Z = 10 * size + 4.2 * age; rr = (5 + 10 * q) * size * k * (1 - .6 * smooth(q, .7, 1.0))
        if tp(0) < .5: continue
        x, y, _ = vw(U, V, Z); P.append((x, y, rr, 1.0)); x, y, _ = vw(U - 3, V + 5, Z - 6); P.append((x, y, rr * .7, 1.0))
    if P: puffs(st.front if d.away and 'front' in st.L else st.back, P, POW, w=(T / N) % 1, seed=5, amp=1.4)


# ------------------------------------------------------------------------------------------------ the start: slush in her hand, hurled
def start(st, d, f):
    st.mark('caster_feet', FX, FY); hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(4); s0 = strikes(d)
    x1, y1 = d.P(s0[0]); rise = 10 if d.near else 18; path = lambda q: (lerp(hx_, x1, q), lerp(hy_, y1, q) - rise * 4 * q * (1 - q))
    if f < 2:                                                         # slush and grit run together in the palm
        B, C = Suds(None), Suds(None); B.scr(hx_, hy_, 2.6 + 1.8 * f)
        for i in range(9):
            a, r0, o = R.uniform(0, 6.28), R.uniform(9, 18), R.uniform(-1, .5); t = (f + 1 - o) / 2.4
            if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 3; e = a + 1.0 * t; (C if i % 3 == 0 else B).scr(hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .8, (1.8, 1.3, 2.2)[i % 3])
        m, c = B.mask(isle=4), C.mask(isle=3); c &= ~(m & (B.near > C.near)); B.draw(lay, m & ~c, SNOWB[1:], .5, 4); C.draw(lay, c, GRITS[1:], .5, 3); lay.put(cv2.dilate((m | c).astype(np.uint8), CROSS).astype(bool) & ~(m | c) & ~lay.on(), INK); return
    B, C = Suds(None), Suds(None); a0 = (0, .45, .78, 1.01)[f - 2]; a1 = (.62, 1.0, 1.0, 1.0)[f - 2]
    if a0 < 1:                                                        # the stream of slush from her hand to the ground: thin at the palm, heavy at its head, torn behind
        for q in np.linspace(a0, a1, 26):
            x, y = path(q); sw = 1.4 + 3.4 * q * (1 if f == 2 else .8); e = math.sin(q * 19 + f * 2.3); ok = f == 2 or math.sin(q * 23 + f) > -.3
            if ok: (C if (int(q * 26) % 5 == 2) else B).scr(x + e * 1.2, y + e * .8, sw * (1.15 if q > a1 - .1 and f == 2 else 1.0))
    m, c = B.mask(isle=4), C.mask(isle=3); c &= ~(m & (B.near > C.near)); fl = st.cast_back if d.away else st.debris
    B.draw(fl, m & ~c, SNOWB[1:], .5, 4); C.draw(fl, c, GRITS[1:], .5, 3); fl.put(cv2.dilate((m | c).astype(np.uint8), CROSS).astype(bool) & ~(m | c) & ~fl.on(), INK)
    st.mark('wave_front_ground', *d.P(s0[min(f - 2, 3)]))
    if f >= 3:                                                        # it strikes and swells into a heap
        hw, sz = (15, 19, 22)[f - 3], (.36, .46, .54)[f - 3]; mass(st, d, f - 12, hw, sz, rel=-10, u0=s0[f - 2], cloud_=.8, behind=d.away, at=s0[f - 2])      # caster-anchored: behind her when it runs away from the viewer
        for i in range(8):                                            # and throws clods
            r = np.random.default_rng(90 + i); a = r.uniform(-2.9, -.3); v = r.uniform(3, 6); t = f - 2.6 + r.uniform(0, .6); x, y = x1 + math.cos(a) * v * t, y1 - 4 + math.sin(a) * v * t + .9 * t * t
            if 0 < t < 3: cl = st.cast_back if d.away else st.debris; cl.disc(x, y, 1.5, 1.3, SNOWB[4]); cl.px(x - 1, y - 1, WHT)
    if f == 3: puffs(st.cast_back if d.away else st.debris, [(x1 - 6, y1 - 6, 7, 1.0), (x1 + 6, y1 - 4, 6, 1.0), (x1, y1 - 12, 5, 1.0)], POW, w=0, seed=8, amp=1.4)


# ------------------------------------------------------------------------------------------------ the slush field it leaves
BEGIN = {'N': 50, 'NE': 50, 'NW': 50}                                # px from her feet where the slush on the ground begins (30 elsewhere): clear of her feet and hand


@lru_cache(None)
def fieldmap(name):
    d = Dir(name); u, v = d.field(); rag = 5 * wavp(81, u / 13, v / 9, 32, 32) + 2 * wavp(82, u / 5, v / 4, 32, 32)
    s0 = BEGIN.get(name, 30); body = (u > s0 + .6 * np.abs(rag)) & (np.abs(v) < np.minimum(width(u) * 1.04 + rag, 5 + np.clip(u - s0, 0, 200) * 1.15 + .5 * rag)) & (u < REACH + 4 + rag); body = isl(cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, CROSS).astype(bool), 40)
    arrive = u + 3 * wavp(83, u / 8, v / 7, 32, 32) + .004 * v * v; lay = Lay(); T = .55 + .13 * wavp(84, u / 12, v / 8, 32, 32) + .05 * wavp(85, u / 4, v / 3.5, 32, 32) - .10 * (np.abs(v) / width(u)) ** 2
    flat(lay, body, np.clip(T, .02, .98), SLG[1:6], .5, 14); grit = body & (wavp(86, u / 16, v / 11, 32, 32) > .78); flat(lay, grit, np.clip(T - .05, .02, .98), GRITS[2:6], .6, 9)
    vw = View(d); B = Suds(vw); r = np.random.default_rng(87)
    for i in range(9):
        U = r.uniform(s0 + 10, REACH - 2); V = r.uniform(-.8, .8) * float(width(U)); B.add(U, V, -1.5, r.uniform(3.0, 4.5))
    m = B.mask(None, 1.5, 5) & body; B.draw(lay, m, SNOWB[2:], .6, 6, melt=2.5); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & body, SLG[0])
    for i in range(4):
        U = r.uniform(s0 + 16, REACH - 6); V = r.uniform(-.7, .7) * float(width(U)); x, y = d.P(U, V); stone(lay, x, y - 1, r.uniform(3.4, 5.0), rotm(r.uniform(0, 3), r.uniform(0, 3), r.uniform(0, 3)), seed=70 + i, cols=ROCKC, flat=.8, faces=8, outline=INK)
    lay.put(edge(body, 0, -1), SLG[5]); side = (shift(body, 0, 1) | shift(body, 0, 2)) & ~body; lay.put(side, SLG[0]); lay.put(shift(body, 0, 3) & ~body & ~side, INK)
    return lay.a.copy(), arrive, body | side


def slushfield(st, d, reach, gone=0.0, T=0, glints=0):
    A, arrive, body = fieldmap(d.name); on = (A[..., 3] > 0) & ((arrive < reach) | ~body)
    on &= cv2.dilate(((arrive < reach) & body).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 7 * wavp(88, _gx / 15, _gy / 10, 32, 32); on &= e > -6 + (e.max() + 6) * gone ** .8; on = isl(on, 24)
    st.ground.a[on] = A[on]
    for i, age, life, r in cyc(T, 16, glints, (3, 5), 29):
        u = r.uniform(BEGIN.get(d.name, 30) + 14, REACH - 4); v = r.uniform(-.8, .8) * float(width(u)); s = math.sin(math.pi * age / life)
        if s > .4: glint(st.residue, *d.P(u, v), 1, WHT if s > .8 else SLG[4])


def ground(st, d, phase, f):
    st.mark('caster_feet', FX, FY)
    if phase == 'field': slushfield(st, d, min(REACH + 10, go(d) + VEL * f - 22))
    elif phase == 'slush': slushfield(st, d, 999, T=f, glints=6)
    else: slushfield(st, d, 999, (f + 1) / PH['slush_end'][0])


# ------------------------------------------------------------------------------------------------ the end: it slumps, bursts and leaves a heap
CT = (0., .9, 1.7, 2.4, 3.0, 3.5, 3.9, 4.2, 4.4, 4.5, 4.5, 4.5, 4.5, 4.5)
OUT = ((26, -6, 5.5, 1), (20, 16, 4.0, 0), (34, 10, 3.2, 0), (16, -22, 4.6, 0))     # rocks that roll out of it: where they stop, across, size, ice
SHARD = ((-16, -10, 1.0), (-8, 14, .72), (-30, 4, .55))                            # ice that breaks out of the heap: u, v, size


def shards(st, d, vw, k, g):
    for i, (U, V, s) in enumerate(SHARD):
        x, y, _ = vw(U, V, 0); h = 9 * s; lay = st.front
        for j, (L, lean, dx_) in enumerate(((30, 0., 0), (19, -.55, -4), (15, .62, 4), (11, -1.0, -7))):
            if g * k > .04: crystal3(lay, x + dx_ * s, y - h + 2, L * s, max(2.4, 6.5 * s * (.6 + .4 * L / 30)), lean + .1 * math.sin(i * 2 + j), i + j * .7, .30, 20 + 7 * i + j, ICEC, k * g, INK, 5 + (j % 2), .45, WHT, .30)


def rocks_out(st, d, vw, f, g=1.0):
    for i, (U1, V, s, ice_) in enumerate(OUT):
        t = clamp((f - 1 - i * .4) / 7); e = 1 - (1 - t) ** 2; U = lerp(-6, U1, e); h = 5 * math.sin(math.pi * min(1, t * 2.2)) * (t < .45)
        if f < 1 + i * .4: continue
        x, y, _ = vw(U, V, h); s_ = s * g
        if s_ > 1.2: st.shade(x, y + 1, s_ * 1.1, s_ * .45); stone(st.front, x, y - s_ * .7, s_, d.spin(-U / s * 1.0 + i), seed=80 + i, cols=ICEC if ice_ else ROCKC, flat=.88, long=1.1, faces=9, outline=INK)


def burst(st, d, vw, f, size):
    if not 1 <= f <= 10: return
    q = (f - 1) / 9; P = []
    for i in range(7):
        r = np.random.default_rng(120 + i); V = r.uniform(-.9, .9) * HW; U = 2 + 14 * q * r.uniform(.6, 1.2) - 10 * (i % 2); Z = 8 + 18 * q * r.uniform(.6, 1.2); rr = (7 + 9 * math.sin(math.pi * min(1, q * 1.2))) * size * r.uniform(.8, 1.15) * (1 - .6 * smooth(q, .7, 1.0))
        x, y, _ = vw(U, V, Z); P.append((x, y, rr, 1 - .6 * smooth(q, .5, 1.0)))
    puffs(st.debris, P, POW, w=q, seed=9, amp=1.8)


def end(st, d, phase, f):
    st.mark('wave_front_ground', FX, FY)
    if phase == 'crash':
        s = smooth(f, 1, 8); u0 = 10 * smooth(f, 0, 6); vw, B, on = mass(st, d, CT[f], lerp(HW, 40, s), SIZE, stop=0, slump=s, u0=u0, cloud_=1 - smooth(f, 2, 7))
        rocks_out(st, d, View(d), f); shards(st, d, vw, (0, 0, 0, .45, .95, 1.1, 1.02, 1.0)[min(f, 7)], 1.0); burst(st, d, View(d), f, SIZE); return
    k = 0 if phase == 'pile' else (f + 1) / PH['pile_end'][0]; vw, B, on = mass(st, d, 4.5, 40, SIZE, stop=0, slump=1.0, u0=10, melt=k * .9, cloud_=0)
    rocks_out(st, d, View(d), 13, 1 - k); shards(st, d, vw, 1.0, 1 - smooth(k, .1, .8))
    if phase == 'pile':
        for i, age, life, r in cyc(f, 12, 4, (3, 4), 71):
            U, V, s = SHARD[i % 3]; x, y, _ = vw(U, V, 0); sp = math.sin(math.pi * age / life)
            if sp > .4: glint(st.front, x + r.uniform(-4, 4), y - r.uniform(8, 26) * s, 1 + (sp > .85), WHT)


# ------------------------------------------------------------------------------------------------ putting it together
def forward(d, phase, f):
    st = Stage()
    if phase == 'start': start(st, d, f); return st
    if phase == 'grow': hw, k = GROW[f]; st.mark('wave_front_ground', FX, FY); mass(st, d, f - 6, hw, k, rel=-10, at=go(d) + VEL * f); return st
    if phase == 'travel': st.mark('wave_front_ground', FX, FY); mass(st, d, f, HW, SIZE); return st
    if phase in ('crash', 'pile', 'pile_end'): end(st, d, phase, f); return st
    ground(st, d, phase, f); return st


def draw(anim, d, phase, f):
    if anim == 'area': return area_draw(d, phase, f)
    return forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    rows = [{'step': k, 'centre_px': round((k - .5) * REACH / STEPS, 1), 'half_width_px': round(float(width(k * REACH / STEPS)), 1)} for k in range(1, STEPS + 1)]
    nx = {'start': 'grow', 'grow': 'travel', 'travel': 'crash', 'crash': 'pile', 'pile': 'pile_end', 'pile_end': None, 'field': 'slush', 'slush': 'slush_end', 'slush_end': None}[phase]
    ev = {'start': [(0, 'anticipation'), (2, 'release'), (3, 'first_contact')], 'grow': [(0, 'damage_pulse')], 'travel': [(0, 'damage_pulse')], 'crash': [(0, 'full_reach'), (1, 'impact'), (4, 'shards')],
          'pile': [], 'pile_end': [(11, 'gone')], 'field': [(0, 'slush_begins')], 'slush': [], 'slush_end': [(11, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': nx}; mov = {'origin': 'wave_front_ground', 'depth': {k: 'y_sorted' for k in ('back', 'front', 'debris')}}
    if phase == 'start': m.update(start_together_with_next=['field'], strikes_ground_at_px=strikes(d)[0], front_px_per_frame=[0, 0, 0, *strikes(d)[1:4]], next_part_at_px=go(d))
    if phase in ('grow', 'travel'): m.update(mov); m.update(speed_px_per_second=round(VEL * 20), speed_px_per_frame=VEL, ground_footprint={'shape': 'band_bowed_forward', 'half_width_px': [g[0] for g in GROW] if phase == 'grow' else HW, 'depth_px': 62, 'front_at': 'wave_front_ground'}, collision={'shape': 'rectangle', 'along_px': [-62, 6], 'half_width_px': [g[0] for g in GROW] if phase == 'grow' else HW}, status='enemies it touches are bogged (2 s)')
    if phase == 'grow': m['front_px_per_frame'] = [round(go(d) + VEL * f, 1) for f in range(6)]
    if phase in ('crash', 'pile', 'pile_end'): m.update(mov); m.update(place='where the front stops: 158 px from her feet', ground_footprint={'shape': 'band', 'along_px': [-70, 36], 'half_width_px': 44})
    if phase in ('field', 'slush', 'slush_end'): m.update(origin='caster_feet', ground_footprint={'shape': 'widening_strip', 'origin': 'caster_feet', 'from_px': NEAR, 'length_px': int(REACH), 'rows': rows})
    if phase == 'field': m['slush_reach_px_per_frame'] = [round(min(REACH + 10, go(d) + VEL * f - 22), 1) for f in range(PH['field'][0])]
    return m


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    g = go(d); q = lambda p: (d.dx * p, d.dy * p); t1 = 600 + int((REACH - g - 6 * VEL) / (VEL * 20) * 1000); t2 = t1 + 700; t3 = t2 + 1200
    return {'len': 4400, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')], 'moments': [75, 125, 175, 275, 425, 575, t1 + 100, t1 + 300, t1 + 600, t2 + 400, t3 + 300, t3 + 600],
            'clips': [{'part': 'start', 'at': 0}, {'part': 'field', 'at': 300}, {'part': 'grow', 'at': 300, 'pos': q(g), 'vel': VEL * 20}, {'part': 'travel', 'at': 600, 'until': t1, 'pos': q(g + 6 * VEL), 'vel': VEL * 20},
                      {'part': 'crash', 'at': t1, 'pos': q(REACH)}, {'part': 'pile', 'at': t2, 'until': t3, 'pos': q(REACH)}, {'part': 'pile_end', 'at': t3, 'pos': q(REACH)},
                      {'part': 'slush', 'at': 1000, 'until': t3}, {'part': 'slush_end', 'at': t3}]}


def view(dn):
    dx, dy = DIRS[dn]; return round(150 - dx * 92), round(168 - dy * (112 if dy < 0 else 86))
VIEW = {'forward': ((300, 300), view)}


# ================================================================================================ AREA (tier 3, 104 px): slush and grit run together in her raised hand, the ground under her glazes,
# she slams it down at her side and the ground heaves up into a ring of wet snow that rolls out from her: lumps churning over each other, dirty with grit, rocks and blocks of ice
# tumbling in it, powder boiling off its crest. It parts round her and closes behind her. At the edge of the area it crashes in a burst of powder, ice breaks out of the heap
# in clusters of crystals and rocks roll out. It sinks into a field of dirty slush (the game lays ice and bogs enemies down in it), which melts away at the end.
from III import AREA_HOLD, AREA_HERO, AREA_RIN, AREA_HIT, area_hand, area_pt, area_hit, area_polar, area_zone, area_clear, area_start_ms, area_motes

AREA_R = 104
AREA_NS, AREA_NB, AREA_NF, AREA_NX = 12, 16, 16, 12
AREA_PH = {'start': (AREA_NS, AREA_HOLD + [50] * (AREA_NS - 4), False), 'burst': (AREA_NB, 50, False), 'field': (AREA_NF, 100, True), 'field_end': (AREA_NX, 70, False)}      # every part per direction
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_PH, 'kind': 'ground_ring_eruption', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))
AREA_VW = View(Dir('E'), 0)                                              # true px round her feet: U to the right, V toward us, Z up
AREA_ROWS = ((2, .48, 8.0), (-4, .88, 8.5), (-10, 1.0, 9.0), (-17, .72, 9.5), (-25, .42, 10.0), (-33, .20, 10.5))      # the heap across: px from its front, share of its height, spacing
AREA_ROCKS = ((-160, 58, 4.6, 0), (-122, 76, 5.2, 0), (-72, 66, 4.0, 1), (-28, 52, 4.4, 0), (8, 80, 5.4, 0), (48, 60, 4.2, 1), (94, 70, 5.0, 0), (138, 56, 4.6, 0), (174, 86, 4.0, 1),
              (116, 110, 4.8, 0), (-44, 112, 4.4, 0), (62, 113, 4.2, 1))   # rocks and blocks of ice the slush carries: (angle, px out where they come to rest, size, ice). The wall drops them as it passes; the last three roll out of it
AREA_XT = ((-150, 90, .92, 1), (-104, 93, 1.02, 2), (-57, 90, .96, 3), (-14, 94, .84, 4), (31, 92, .80, 5), (79, 97, .76, 6), (126, 92, .80, 7), (167, 94, .88, 8))      # clusters of ice that break out of the heap: angle, px out, size, seed
AREA_PITS = 18
AREA_ICE = [ICEC[0], ICEC[1], ICEC[1], ICEC[2], ICEC[3], ICEC[4]]          # the clusters a shade deeper than the forward shards, so they read on the pale slush
AREA_BIG = ((-132, 9.5, 1, 3), (-44, 8.5, 0, 5), (18, 10.0, 1, 7), (66, 9.0, 0, 9), (112, 9.5, 1, 11), (160, 8.5, 0, 13))      # big rocks and blocks of ice rolled along half buried in the heap: angle, size, ice, seed


def area_wall_r(ms): return 26 + .1733 * clamp(ms - 210, 0, 450)        # the front of the ring: with the game's rings, 26 / 52 / 78 / 104 px at 210 / 360 / 510 / 660 ms


def area_wall_h(ms): return 11 + 19 * smooth(ms, 272, 470)


def _area_add(S, own, U, V, Z, r):
    x, y, _ = S.v(U, V, Z); x0, x1, y0, y1 = max(0, int(x - r)), min(W, int(x + r) + 2), max(0, int(y - r)), min(H, int(y + r) + 2)
    if x0 >= x1 or y0 >= y1: return
    old = S.near[y0:y1, x0:x1].copy(); S.add(U, V, Z, r); own[y0:y1, x0:x1][S.near[y0:y1, x0:x1] != old] = V


def _area_hits(Zm, x, y, r): return Zm[max(0, int(y - r - 1)):max(0, int(y + r + 2)), max(0, int(x - r - 1)):max(0, int(x + r + 2))].any()


def area_rocks(d, ms, R, hh, crash=0.0):
    """where each rock is: (i, x, y, size, ice, in the wall, spin, V)"""
    out = []
    for i, (a, q, s, ice_) in enumerate(AREA_ROCKS):
        e = math.radians(a); p = R - 7
        if p < q * .55 + 8: continue                                     # not yet picked up
        if q > p: p = lerp(p, q, crash)
        p = min(q, p); Z = hh * .55 * clamp((q - R + 13) / 6) * (1 - crash); x, y, _ = AREA_VW(math.cos(e) * p, math.sin(e) * p, Z + s * .6)
        out.append((i, x, y, s, ice_, Z > .5 or (q > R - 7 and crash < 1), p / s * 1.1 + i, math.sin(e) * p))
    return out


def _area_rock(lay, x, y, s, ice_, spin, i): stone(lay, x, y, s, rotm(spin, .5 + .3 * i, .2 * i), seed=80 + i, cols=ICEC if ice_ else ROCKC, flat=.85, long=1.1, faces=9, outline=INK)


def area_wall(st, d, ms, R, hh, kw=1.0, slump=0.0, melt=0.0, crash=0.0, Zm=None):
    """the ring of wet snow rolling out round her: R = its front (true px), hh = its height. Big lumps churn in it and roll over its crest, rocks and blocks of ice ride in it half buried.
    It is drawn as one body, then split: what lies behind her goes in back, the rest in front. melt: the lumps go one by one"""
    if hh < 1: return None, None
    B, C = Suds(AREA_VW), Suds(AREA_VW); oB = np.zeros((H, W), np.float32); oC = oB.copy(); h0 = AREA_HIT[d.name][0]; t = ms / 1000; ok = lambda U, V, Z, r: Zm is None or not _area_hits(Zm, *AREA_VW(U, V, Z)[:2], r)
    app = lambda a: smooth((ms - 250) / 80 * math.pi - abs((a - h0 + math.pi) % (2 * math.pi) - math.pi), 0, .9)      # it heaves up first where the slush struck, then round both ways
    def prof(a, o): return hh * (1 + .2 * math.sin(3 * a + 1) + .13 * math.sin(7 * a + 2.3)) * (1 - .5 * slump) * float(np.interp(o, [-40, -33, -25, -17, -10, -4, 2, 6], [0, .2, .42, .72, 1.0, .88, .48, 0]))
    for k, (o, p, sp) in enumerate(AREA_ROWS):
        q = R + o * kw * (1 + .35 * slump)
        if q < AREA_RIN + 3: continue
        n = max(8, int(2 * math.pi * q / sp)); Rg = np.random.default_rng(17 + k)
        for j in range(n):
            a = 2 * math.pi * (j + Rg.uniform(-.3, .3) + .5 * (k % 2)) / n; rr = Rg.uniform(.75, 1.3); ph = Rg.uniform(0, 6.28); dirty = Rg.uniform() < .08; th = Rg.uniform(0, .75); ap = app(a)
            h = prof(a, o) * ap; gone_ = clamp((melt - th) / .25)
            if h < 1.2 or gone_ >= 1: continue
            r = (3.4 + .40 * hh * p) * rr * (1.2 if dirty else 1.0) * (.55 + .45 * ap) * (1 - gone_) * (1 - .22 * slump); Z = max(h - r, -.4 * r) - r * .6 * gone_ + 1.0 * (1 - slump) * math.sin(t * 13 + ph)
            U, V = math.cos(a) * q + 1.2 * math.cos(t * 11 + ph), math.sin(a) * q
            if ok(U, V, Z, r): _area_add(C if dirty else B, oC if dirty else oB, U, V, Z, r)
    if slump < .9 and melt < .5:
        for i in range(44):                                              # lumps that roll up the back of the heap, over its crest and down its front
            Rg = np.random.default_rng(300 + i); a = 2 * math.pi * (i + Rg.uniform(0, .8)) / 44; per = Rg.uniform(.42, .6); u = (t / per + Rg.uniform(0, 1)) % 1; o = lerp(-22, 5, u); ap = app(a)
            sz = Rg.choice((4.5, 6.0, 8.0)) * Rg.uniform(.85, 1.15) * (hh / 30) ** .5 * ap * (1 - smooth(u, .8, 1.0)) * (1 - slump); q = R + o * kw; h = prof(a, o) * ap
            if sz > 1.5 and q > AREA_RIN + 3:
                U, V, Z = math.cos(a) * q, math.sin(a) * q, h + sz * .3 + 3 * math.sin(math.pi * u)
                if ok(U, V, Z, sz): _area_add(B, oB, U, V, Z, sz)
    mB, mC = B.mask(None, 1.5, 10), C.mask(None, 1.5, 6); vis = mC & (C.near >= B.near - .5); on = mB | vis
    if not on.any(): return None, None
    T = Lay(); B.draw(T, mB & ~vis, SNOWB, .7, 10, melt=3.5, up=-.08); C.draw(T, vis, GRITS, .7, 8, melt=2.5, up=-.08); own = np.where(vis, oC, oB); near = np.maximum(B.near, C.near)
    items = []
    for i, x, y, s_, ice_, inw, spin, V in area_rocks(d, ms, R, hh, crash):        # rocks and ice tumbling in it
        if inw: items.append((x, y - s_ * .2, s_, ice_, spin, 80 + i, V))
    for i, (a_, s_, ice_, sd) in enumerate(AREA_BIG):                    # the big ones, half buried in the heap
        e = math.radians(a_); q = R - 9 * kw; s_ = s_ * (hh / 30) ** .6 * app(e) * (1 - smooth(slump + melt, .3, .9))
        if s_ > 2: U, V = math.cos(e) * q, math.sin(e) * q; x, y, _ = AREA_VW(U, V, max(0, prof(e, -9) - s_ * .1)); items.append((x, y, s_, ice_, q / s_ * .9 + sd, 90 + sd, V))
    for x, y, s_, ice_, spin, sd, V in items:
        if Zm is not None and _area_hits(Zm, x, y, s_ * 1.4): continue
        r_ = Lay(); stone(r_, x, y, s_, rotm(spin, .5 + .3 * sd, .2 * sd), seed=sd, cols=ICEC if ice_ else ROCKC, flat=.85, long=1.1, faces=9, outline=INK); m = r_.on() & (near <= V + K * s_ * 1.4 + 7)
        T.put(m, r_.a[..., :3][m]); own[m] = V; on |= m
    return T, (on, own)


def area_put_wall(st, T, wo):
    """the wall into back and front, with its dark rim"""
    if T is None: return
    on, own = wo; bk = on & (own < 0); fr = on & ~bk
    rf = cv2.dilate(fr.astype(np.uint8), CROSS).astype(bool) & ~on; rb = cv2.dilate(bk.astype(np.uint8), CROSS).astype(bool) & ~on & ~rf
    st.back.put(bk, T.a[..., :3][bk]); st.back.put(rb, INK); st.front.put(fr, T.a[..., :3][fr]); st.front.put(rf, INK)


def area_wallshade(st, R, hh, k=1.0):
    """the ring throws its shadow out to the lower right"""
    if hh * k < 2: return
    for j in range(28):
        a = 2 * math.pi * j / 28; x, y = area_pt(a, R + 3); st.shade(x + 3, y + 1, 4 + hh * .25, 2 + hh * .08, .22 * k)


def area_powder(st, ms, R, hh, k, Zm=None):
    """powder snow boils up off the crest in billows, bright on top, and is left behind it torn"""
    if k <= .03: return
    P = ([], []); t = (ms - 272) / 1000
    if t < 0: return
    for j in range(26):
        a = 2 * math.pi * j / 26 + .13 * math.sin(j * 2.7); q = (t * 2.4 + j * .379) % 1; e = R - 6 - 14 * q; Z = hh * .85 + 3 + 18 * q; rr = (5 + 9 * q) * k * (1 - smooth(q, .72, 1.0)) * (.8 + .4 * math.sin(j * 1.3) ** 2)
        for c, (de, dz, kk) in enumerate(((0, 0, 1.0), (-5, -5, .7))):
            x, y, _ = AREA_VW(math.cos(a) * (e + de), math.sin(a) * (e + de), Z + dz)
            if rr * kk > 1.3 and not (Zm is not None and _area_hits(Zm, x, y, rr * kk * 1.2)): P[math.sin(a) >= 0].append((x, y, rr * kk, 1 - .5 * smooth(q, .5, 1.0)))
    for L, p in zip((st.back, st.front), P): p and puffs(L, p, POW, w=(ms / 600) % 1, seed=12, amp=1.4)


def area_crashpuffs(st, f, R, hh, Zm):
    """at the edge of the area the heap crashes: powder bursts up off it all round in tall billows that tear and drift out"""
    P = ([], [])
    for j in range(22):
        a = 2 * math.pi * j / 22 + .12 * math.sin(j * 1.9); q = clamp((f - .6 - .35 * (j % 3)) / 7.5)
        if q <= 0 or q >= .84: continue
        e = R - 4 + 10 * q; Z = hh * .6 + 46 * q ** .75; rr = (5 + 11 * math.sin(math.pi * min(1, q * 1.5))) * (1 - smooth(q, .5, 1.0)) * (.75 + .5 * math.sin(j * 2.3) ** 2)
        for c, (de, dz, kk) in enumerate(((0, 0, 1.0), (3, -10, .78), (-2, -19, .6), (6, 9, .5))):
            x, y, _ = AREA_VW(math.cos(a) * (e + de), math.sin(a) * (e + de), Z + dz * (.5 + .5 * q))
            if rr * kk > 2.6 and not _area_hits(Zm, x, y, rr * kk * 1.2): P[math.sin(a) >= 0].append((x, y, rr * kk, 1 - .78 * smooth(q, .3, .9)))
    for L, p in zip((st.back, st.front), P): p and puffs(L, p, POW, w=f / 16, seed=14, amp=1.8)


@lru_cache(None)
def area_fieldmap():
    """the slush the ring leaves: blue grey, broad patches of grit torn up with it, pockmarks, lumps of snow, a lit lip and a dark side at its edge"""
    Rr, A = area_polar(); v = A / (2 * math.pi) * 12; u = Rr / 10
    n1, n2, n3 = wavp(91, u * .5, v, 32, 12), wavp(92, u, v * 2, 32, 24), wavp(93, _gx / 7, _gy / 5, 32, 32)
    body = (Rr > AREA_RIN + 2 + 1.5 * n1) & (Rr < AREA_R - 2 + 4 * n2 + 1.5 * n3); body = isl(cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, CROSS).astype(bool), 30)
    lay = Lay(); T = .50 + .13 * wavp(94, _gx / 12, _gy / 8, 32, 32) + .05 * wavp(95, _gx / 4, _gy / 3.5, 32, 32) - .10 * (Rr / AREA_R) ** 2 + .16 * smooth(Rr, AREA_R - 16, AREA_R)
    flat(lay, body, np.clip(T, .02, .98), SLG[0:5], .5, 14); grit = body & (wavp(96, _gx / 22, _gy / 13, 32, 32) > .62) & (Rr < AREA_R - 8); flat(lay, grit, np.clip(T - .06, .02, .98), GRITS[2:6], .6, 12)
    r = np.random.default_rng(97)
    for i in range(AREA_PITS):                                        # pockmarks where lumps fell
        e, q = r.uniform(0, 6.283), r.uniform(30, AREA_R - 12); x, y = area_pt(e, q); s = r.uniform(1.6, 2.8)
        if body[int(y), int(x)]: lay.disc(x, y + 1, s + .8, s * .6 + .6, SLG[4]); lay.disc(x, y, s, s * .55, SLG[0]); lay.disc(x - .5, y - .3, s * .6, s * .3, SLG[1])
    B = Suds(AREA_VW)
    for i in range(11):
        e, q = r.uniform(0, 6.283), r.uniform(34, AREA_R - 10); B.add(math.cos(e) * q, math.sin(e) * q, -2.2, r.uniform(2.8, 4.2))
    m = B.mask(None, 1.5, 5) & body; B.draw(lay, m, SNOWB[2:], .6, 6, melt=2.5); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & body, SLG[0])
    lay.put(edge(body, 0, -1), SLG[5]); side = (shift(body, 0, 1) | shift(body, 0, 2)) & ~body; lay.put(side, SLG[0]); lay.put(shift(body, 0, 3) & ~body & ~side, INK)
    return lay.a.copy(), body | side


def area_field_ground(st, reach=999.0, gone=0.0):
    A, body = area_fieldmap(); Rr, _ = area_polar(); on = (A[..., 3] > 0) & (Rr < reach)
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 7 * wavp(98, _gx / 15, _gy / 10, 32, 32); on &= e > -6 + (e.max() + 6) * gone ** .8; on = isl(on, 24)
    st.ground.a[on] = A[on]


def area_plate(st, k, crack=0.0):
    """the ground round her glazes: a plate of ice, ragged at the edge, a thin ring in it and fine cracks running out (the sigil of the original)"""
    if k <= .02: return
    Rr, A = area_polar(); n = wavp(99, A / (2 * math.pi) * 9, Rr / 30, 9, 32); r = AREA_RIN + 2 + 22 * k; G = st.ground
    on = (Rr > AREA_RIN + 1) & (Rr < r + 2.5 * n); G.put(on, SLG[3]); G.put(on & (n > .5), SLG[4]); G.put(on & (np.abs(Rr - r + 6) < .5) & (n > -.8), SLG[2]); G.put(on & ~shift(on, 0, -1), SLG[5]); G.put(shift(on, 0, 1) & ~on, SLG[1])
    for j in range(7):
        e = j * .898 + .3 * math.sin(j * 2.9); l = (r - AREA_RIN - 6) * (.45 + .45 * math.sin(j * 1.7) ** 2) * (1 + .3 * crack); pts = [area_pt(e, AREA_RIN + 3)]
        for m_ in range(1, 4): pts.append(area_pt(e + .07 * math.sin(j * 3 + m_ * 2.1), AREA_RIN + 3 + l * m_ / 3))
        G.line(pts, SLG[2], 1)
        if j % 2 == 0: xb, yb = area_pt(e + .2, AREA_RIN + 3 + l * .9); G.line([pts[2], (xb, yb)], SLG[2], 1)


def area_splat(st, d, k=1.0):
    """where she slammed the slush down at her side: a dirty splat, the grit thrown out of it"""
    if k <= .05: return
    tx, ty = area_hit(d); G = st.ground; s = .5 + .5 * k; R_ = np.random.default_rng(len(d.name) * 7 + int(abs(AREA_HIT[d.name][0]) * 10))
    G.disc(tx, ty + 1, 9 * s, 5 * s, SLG[0]); G.disc(tx, ty, 8 * s, 4.4 * s, GRITS[2]); G.disc(tx - 1, ty - .5, 5 * s, 2.6 * s, GRITS[3]); G.disc(tx - 2, ty - 1, 2.5 * s, 1.2 * s, GRITS[4])
    for j in range(7):
        e = R_.uniform(0, 6.283); q = R_.uniform(9, 15) * s; G.disc(tx + math.cos(e) * q, ty + math.sin(e) * q * K, R_.uniform(1, 2) * s, R_.uniform(.7, 1.2) * s, (GRITS[2], SLG[1], GRITS[3])[j % 3])


def area_clods(st, x0, y0, f, seed, n=10, k=1.0):
    """clods of slush thrown up and falling back"""
    for i in range(n):
        r = np.random.default_rng(seed + i); a = r.uniform(-2.9, -.25); v = r.uniform(2.5, 5.5) * k; t = f + r.uniform(0, .6); x, y = x0 + math.cos(a) * v * t, y0 - 3 + math.sin(a) * v * t + .9 * t * t
        if 0 < t < 3.2: c = (SNOWB[4], GRITS[3], SNOWB[3])[i % 3]; st.debris.disc(x, y, 1.5, 1.3, c); st.debris.px(x - 1, y - 1, WHT if i % 3 != 1 else GRITS[4])


def area_crystals(st, k, g=1.0, sink=0.0, behind=None):
    """the clusters of ice, grown k (0..1.1), g: how much is left of them as they melt"""
    if k * g <= .04: return
    for a, q, s, sd in AREA_XT:
        x, y = area_pt(math.radians(a), q); lay = st.at(y)
        if behind is not None and (y < FY) != behind: continue
        st.shade(x + 4, y + 1, 10 * s * g, 3 * s * g, .3)
        for j, (L, lean, dx_) in enumerate(((30, 0., 0), (19, -.55, -4), (15, .62, 4), (11, -1.0, -7))):
            crystal3(lay, x + dx_ * s, y + 1 + sink * 12 * s, L * s * g, max(2.4, 6.0 * s * (.6 + .4 * L / 30) * (.5 + .5 * g)), lean + .1 * math.sin(sd * 2 + j), sd + j * .7, .30, 20 + 7 * sd + j, AREA_ICE, k, INK, 5 + (j % 2), .32, WHT, .30)


def area_restrocks(st, d, ms, R, hh, crash=0.0, front=None, g=1.0, sink=0.0):
    for i, x, y, s, ice_, inw, spin, V in area_rocks(d, ms, R, hh, crash):
        if inw or (front is not None and (V >= 0) != front): continue
        s_ = s * g
        if s_ > 1.2: st.shade(x + 1, y + s * .6 + 1, s_ * 1.2, s_ * .45, .3); _area_rock(st.at(y + s * .6), x, y - s * .2 + sink * s, s_, ice_, spin, i)


def area_slushhand(st, d, f, hx_, hy_):
    """slush and grit run together in her palm"""
    lay = st.cast; B, C = Suds(None), Suds(None); B.scr(hx_, hy_ - 1, (2.4, 3.3, 4.2, 5.0)[f]); R_ = np.random.default_rng(4)
    for i in range(9):
        a, r0, o = R_.uniform(0, 6.28), R_.uniform(9, 18), R_.uniform(-1, .8); t = (f + 1 - o) / 2.8
        if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 3; e = a + 1.0 * t; (C if i % 3 == 0 else B).scr(hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .8, (1.8, 1.3, 2.2)[i % 3])
    if f >= 2: C.scr(hx_ + 1.5, hy_ - .5, 1.6 + .4 * f)
    m, c = B.mask(isle=4), C.mask(isle=3); c &= ~(m & (B.near > C.near)); B.draw(lay, m & ~c, SNOWB[1:], .5, 4); C.draw(lay, c, GRITS[1:], .5, 3); lay.put(cv2.dilate((m | c).astype(np.uint8), CROSS).astype(bool) & ~(m | c) & ~lay.on(), INK)


def area_throw(st, d, hx_, hy_):
    """her arm comes down: the slush leaves her hand in a heavy stream to the ground at her side"""
    tx, ty = area_hit(d); B, C = Suds(None), Suds(None)
    for q in np.linspace(.08, .78, 22):
        x, y = lerp(hx_, tx, q), lerp(hy_, ty, q) - 6 * 4 * q * (1 - q); e = math.sin(q * 19); (C if int(q * 22) % 5 == 2 else B).scr(x + e * 1.2, y + e * .8, 1.4 + 3.6 * q)
    m, c = B.mask(isle=4), C.mask(isle=3); c &= ~(m & (B.near > C.near)); lay = st.cast; B.draw(lay, m & ~c, SNOWB[1:], .5, 4); C.draw(lay, c, GRITS[1:], .5, 3); lay.put(cv2.dilate((m | c).astype(np.uint8), CROSS).astype(bool) & ~(m | c) & ~lay.on(), INK)


def area_startpart(st, d, f):
    ms = area_start_ms(f); hx_, hy_ = area_hand(d, f); tx, ty = area_hit(d); st.mark('release_point', tx, ty); Zm = area_zone(d.name, ms, area_start_ms(f + 1))
    if f < 4:
        area_plate(st, (0, .35, .7, 1.0)[f]); area_motes(st.cast, hx_, hy_, f, 21 + len(d.name), cols=(SNOWB[4], GRITS[3], SNOWB[3])); area_slushhand(st, d, f, hx_, hy_)
        return area_clear(st, d, ms, area_start_ms(f + 1), hand=(hx_, hy_))
    if f == 4: area_plate(st, 1.0); area_throw(st, d, hx_, hy_); return area_clear(st, d, ms, ms + 50, hand=(hx_, hy_))
    R, hh = area_wall_r(ms), area_wall_h(ms); kw = .55 + .45 * smooth(ms, 272, 460)
    area_plate(st, 1.0, .6); area_field_ground(st, R - 10 * kw); area_splat(st, d); area_wallshade(st, R, hh)
    area_restrocks(st, d, ms, R, hh, front=True); T, wo = area_wall(st, d, ms, R, hh, kw, Zm=Zm); area_put_wall(st, T, wo); area_restrocks(st, d, ms, R, hh, front=False)
    area_powder(st, ms, R, hh, smooth(ms, 300, 420), Zm)
    if f <= 7: area_clods(st, tx, ty, f - 5, 60 + len(d.name)); f == 5 and puffs(st.debris, [(tx - 5, ty - 5, 6, 1.0), (tx + 5, ty - 3, 5, 1.0), (tx, ty - 10, 4.5, 1.0)], POW, w=0, seed=8, amp=1.4)
    return area_clear(st, d, ms, ms + 50)


def area_burst(st, d, f):
    """0 - 1: it reaches the edge; 1 - 8: it crashes, powder bursts up all round, ice breaks out of the heap, rocks roll out; then it sinks into the slush"""
    ms = area_start_ms(AREA_NS) + 50 * f; Zm = area_zone(d.name, ms, ms + 50); st.mark('impact_center', FX, FY)
    s = smooth(f, 1, 8); R = min(AREA_R, area_wall_r(ms)) + 4 * s; hh = area_wall_h(ms); cr = smooth(f, 1, 7); melt = smooth(f, 5, 13)
    area_field_ground(st, R - 10 + 14 * s); area_splat(st, d); area_wallshade(st, R, hh * (1 - .8 * s), 1 - melt)
    area_restrocks(st, d, ms, R, hh * (1 - s), cr, front=True)
    if melt < .98: T, wo = area_wall(st, d, ms, R, hh * (1 - .45 * melt), 1.0, s, melt, cr, Zm); area_put_wall(st, T, wo)
    area_restrocks(st, d, ms, R, hh * (1 - s), cr, front=False)
    area_crystals(st, (0, 0, .35, .8, 1.08, 1.03, 1.0)[min(f, 6)]); area_powder(st, ms, R, hh * (1 - s), 1 - smooth(f, 0, 3), Zm); area_crashpuffs(st, f, R, hh, Zm)
    for j in range(8):
        if 1 <= f <= 4: a = 2 * math.pi * j / 8 + .3; x, y = area_pt(a, R); area_clods(st, x, y, f - 1, 200 + 10 * j, 4, 1.2)
    return area_clear(st, d, ms, ms + 50)


def area_field(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); ms = 9999
    area_field_ground(st, 999, gone); area_splat(st, d, 1 - smooth(gone, .7, 1.0))
    g = 1 - smooth(gone, .05, .75); area_restrocks(st, d, ms, AREA_R + 4, 0, 1.0, g=1 - smooth(gone, .3, .9), sink=smooth(gone, .3, .9)); area_crystals(st, 1.0, g, smooth(gone, .2, .8))
    if loop:
        for i, age, life, r in cyc(T, AREA_NF, 7, (3, 5), 29):
            a, q, s, sd = AREA_XT[int(r.integers(len(AREA_XT)))]; x, y = area_pt(math.radians(a), q); sp = math.sin(math.pi * age / life)
            if sp > .4: glint(st.front if y >= FY else st.back, x + r.uniform(-5, 5) * s, y - r.uniform(6, 24) * s, 1 + (sp > .85), WHT)
        for i, age, life, r in cyc(T, AREA_NF, 6, (3, 5), 31):
            e, q = r.uniform(0, 6.283), r.uniform(30, AREA_R - 8); x, y = area_pt(e, q); sp = math.sin(math.pi * age / life)
            if sp > .4 and area_fieldmap()[1][int(y), int(x)]: glint(st.residue, x, y, 1, WHT if sp > .8 else SLG[4])
    return area_clear(st, d)


def area_draw(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AREA_R, FY)
    if phase == 'start': return area_startpart(st, d, f)
    if phase == 'burst': return area_burst(st, d, f)
    if phase == 'field': return area_field(st, d, f)
    return area_field(st, d, f * AREA_NF / AREA_NX, (f + 1) / AREA_NX, False)


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AREA_R, 'radius_y_px': round(AREA_R * K)}
    ev = {'start': [(0, 'anticipation'), (4, 'release'), (4, 'damage_pulse', {'ring_px': 26}), (5, 'first_contact'), (7, 'damage_pulse', {'ring_px': 52}), (10, 'damage_pulse', {'ring_px': 78})],
          'burst': [(1, 'impact'), (1, 'damage_pulse', {'ring_px': 104}), (2, 'ice_breaks_out'), (12, 'slush_settled')], 'field': [], 'field_end': [(AREA_NX - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'field', 'field': 'field_end', 'field_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AREA_RIN}
    if phase == 'start': m.update(kiana_animation='cast_area', release_point_offset=[round(a - b) for a, b in zip(area_hit(d), (FX, FY))],
                                  note='frame 4 is the frame in which her arm comes down (222 ms): the slush strikes the ground at her side on frame 5 and the ring of slush rolls out with the game rings (26 / 52 / 78 px at 210 / 360 / 510 ms)')
    else: m.update(ice_clusters=[{'offset_from_feet': [round(x - FX), round(y - FY)]} for x, y in (area_pt(math.radians(a), q) for a, q, s, sd in AREA_XT)],
                   note='burst frame 1 (672 ms) = the last game ring (104 px, 660 ms). The game lays its own ice (4 patches 60 px out, 34 px across) and bogs enemies down for 2 s; the slush field is the picture of that ground')
    return m


def area_timeline(d):
    t0 = area_start_ms(AREA_NS); t1 = t0 + AREA_NB * 50; t2 = t1 + 1200
    return {'len': t2 + AREA_NX * 70 + 250, 'moments': [100, 222, 322, 472, 622, t0 + 50, t0 + 150, t0 + 400, t1 + 800, t2 + 500], 'hero': AREA_HERO,
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'field', 'at': t1, 'until': t2}, {'part': 'field_end', 'at': t2}]}
