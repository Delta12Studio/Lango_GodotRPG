"""IWW - Frost Flood. Tier 3 advancing front (the game's "freezing surge"): 158 px in 6 steps of .09 s.
A gush of water leaves her one hand, strikes the ground and rises into a breaker that runs. Where it has passed, the water freezes: the low back of the wave rimes over in lilac frost,
and the ground behind it turns into a slab of cracked blue ice with crystal clusters breaking out of it. At the end of its run the breaker rears up and freezes solid in one sweep
of white rime: a glassy curl with icicles hanging from its lip. It stands and glints, cracks and shatters into plates; the ice path melts last.
From the originals: the surging slab with its white crest that freezes lilac from her end, the crystal clusters, the plates with light cracks (forward), and the pale glassy
frozen breakers with icicles of the area version, the look the client loved. The running water is the approved Tidal Wave (WWW), drawn by its own code."""
from dirs import *
from sim import crystal3, _gx, _gy
from WWW import AQ, FOAM, RIM, STRIKE, wave, begin, isl, shift, edge, drop, at
from III import NEAR, mouth, puffs, MIST, COLD, CROSS
from IW import fall
from ILL import glint

ID, NAME, TIER = 'IWW', 'Frost Flood', 3
N = 12                                                                # frames in one loop of the running wave
PH = {'start': (6, 50, False), 'grow': (6, 50, False), 'travel': (N, 50, True), 'freeze': (12, 50, False), 'frozen': (12, 100, True), 'shatter': (16, 50, False),
      'sheet': (14, 50, False), 'ice': (16, 100, True), 'ice_end': (12, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'advancing_ground_front', 'body': 'cast_hold'}}
REACH, STEPS = 158., 6
VEL = 12.5                                                            # px per frame the front runs (250 px/s): from the end of `start` it reaches 158 px at about 0.7 s, the game's last step is at 0.74 s
GROW = ((26, .62, .78, .50), (29, .69, .85, .60), (31.5, .76, .91, .70), (33.5, .82, .95, .80), (35, .86, .98, .90), (36, .88, 1., .98))      # half width, size, curl, tail
HW, SIZE = 36., .88
OPEN = {'N': 1.0, 'NE': 1.0, 'NW': 1.0, 'E': .40, 'W': .40}                               # toward the viewer and from the side the curl stays open (a lower breaker with a torn crest): never one round dark hole
def opened(d): return OPEN.get(d.name, .60)
def width(u): return 21 + 20 * np.clip(np.asarray(u, float) / REACH, 0, 1)      # the game's half width along the cast
def go(d): return float(STRIKE[d.name][4])                           # px from her feet where the running wave takes over (end of `start`)


P_ = lambda *c: [hx(x) for x in c]
ICE = P_('#202a6e', '#364f9e', '#5a7dc6', '#86a8e0', '#b2cbf0', '#d8e6fa', '#f2f7ff', '#ffffff')      # frozen water: deep .. specular (takes the place of the water's 8 tones)
RIMEF = P_('#9a98dc', '#c2c0f0', '#e4e2fb', '#ffffff')               # lilac rime (takes the place of the white foam)
INKI = hx('#161a4c'); WHT = (255, 255, 255)
CRYS = [ICE[0], ICE[1], ICE[2], ICE[3], ICE[4], ICE[6]]
def key_(c): return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])
SWAP = [(key_(a), b) for a, b in list(zip(AQ, ICE)) + list(zip(FOAM, RIMEF)) + [(RIM, INKI)]]
SWAPR = [(key_(a), b) for a, b in list(zip(AQ, (RIMEF[0], RIMEF[0], RIMEF[1], RIMEF[1], RIMEF[2], RIMEF[2], RIMEF[3], RIMEF[3]))) + list(zip(FOAM, (RIMEF[1], RIMEF[2], RIMEF[3], RIMEF[3]))) + [(RIM, hx('#3c3a8a'))]]


def chill(st, m, table=SWAP, names=('back', 'front', 'debris', 'impact', 'cast', 'cast_back')):
    """the water turns to ice: every water colour on the mask becomes its ice colour (shading and streaks stay, frozen in place)"""
    for n in names:
        if n not in st.L: continue
        a = st.L[n].a; ys, xs = np.nonzero(m & (a[..., 3] > 0))
        if not len(ys): continue
        c = a[ys, xs, :3].astype(np.int32); k = (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]; out = a[ys, xs, :3].copy()
        for s, t in table: out[k == s] = t
        a[ys, xs, :3] = out


def iced(d, S, cut, T, slope=.55):
    """-> (frozen, rime edge) on the wave: the frost climbs from the ground; cut = px along the cast from the front. The pattern of its edge lies still on the ground"""
    u, v = d.field(); z = np.where(S['on'], S['z'], 0.); us = np.where(S['on'], d.inv(_gx, _gy + z)[0], u); x = us + VEL * T
    e = us + slope * z - cut - 6 * wavp(61, x / 25, v / 9, 6, 32) - 2.5 * wavp(62, x / 12.5, v / 4, 12, 32); return e < -4, (e >= -4) & (e < 0)


def frosting(st, d, S, cut, T, n=3):
    fr, rim = iced(d, S, cut, T); chill(st, fr); chill(st, rim, SWAPR); r = np.random.default_rng(int(round(T * 3)) % (3 * N) + 5)
    lay = st.front if 'front' in st.L else st.back; ys, xs = np.nonzero(rim & lay.on())
    for _ in range(n if len(ys) else 0): i = r.integers(len(ys)); glint(lay, xs[i], ys[i], int(r.choice((1, 1, 2))), WHT)
    return fr


def surge(st, d, T, hw, size, curl, tail, cut, rel=None):
    st.mark('wave_front_ground', FX, FY); F, S, on = wave(st, d, T, hw, size, curl, tail=tail, rel=rel)
    if opened(d) < 1: chill(st, S['kind'] == 0, [(key_(AQ[i]), AQ[min(i + 2, 5)]) for i in range(5)], ('back', 'front'))      # seen from the front the hollow is lit water, never a dark cave mouth
    frosting(st, d, S, cut, T); return F, S, on


# ------------------------------------------------------------------------------------------------ the start: water and frost in her hand
def start(st, d, f):
    begin(st, d, f); hx_, hy_ = d.hand; lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(12)
    for i in range(7):                                                # frost needles spin into the water in her palm
        a, r0, o = R.uniform(0, 6.28), R.uniform(12, 22), R.uniform(-1.2, .6); t = (f - o) / 2.4
        if 0 <= t < 1 and f < 3:
            q = r0 * (1 - t) ** 1.3 + 3; e = a + 1.1 * t; x, y = hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .8; l = 2 + 2 * (1 - t)
            lay.line([(x, y), (x + math.cos(e + 1.9) * l, y + math.sin(e + 1.9) * l * .8)], ICE[6] if i % 2 else RIMEF[2], 1)
    if f in (1, 2): glint(lay, hx_ + 1, hy_ - 1, 2 + (f == 2), WHT)
    if f >= 3: glint(st.debris, *d.P(STRIKE[d.name][0] - 6, (-9, 7, -3)[f - 3], 2 + f), (1, 2, 1)[f - 3], WHT)


# ------------------------------------------------------------------------------------------------ the ice path: a slab of cracked plates along the cast, crystal clusters break out of it
BEGIN = {'N': 46, 'NE': 44, 'NW': 44}                                # px in front of her feet where the ice begins: well clear of her feet, and to the north clear of her head


@lru_cache(None)
def plates(name):
    d = Dir(name); u, v = d.field(); r = np.random.default_rng(57); img = np.ones((H, W), np.uint8)
    for a in np.arange(NEAR - 8, REACH + 24, 10.5):
        for b in np.arange(-54, 55, 9.5):
            if r.uniform() < .42: continue                            # plates of very different size
            x, y = d.P(a + r.uniform(-4.5, 4.5), b + r.uniform(-4.5, 4.5)); x, y = int(round(x)), int(round(y))
            if 0 <= x < W and 0 <= y < H: img[y, x] = 0
    _, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); tone = r.uniform(-.5, .5, lab.max() + 2)
    rag = 4.5 * wavp(71, u / 15, v / 11, 32, 32) + 1.5 * wavp(72, u / 5, v / 4, 32, 32)
    s0 = BEGIN.get(name, 30); body = (u > s0 + .6 * np.abs(rag)) & (np.abs(v) < np.minimum(width(u) + 2 + rag, 5 + np.clip(u - s0, 0, 200) * 1.15 + .5 * rag)) & (u < REACH + 6 + rag)
    body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, CROSS).astype(bool); arrive = u + 2.5 * wavp(73, u / 9, v / 7, 32, 32) + .004 * v * v
    a, b = lab, shift(lab, 1, 0); c = shift(lab, 0, 1); h = lambda p, q: ((np.minimum(p, q) * 31 + np.maximum(p, q) * 17) % 7) < 5
    crack = ((a != b) & h(a, b)) | ((a != c) & h(a, c))
    streak = (np.abs(((u + 7 * wavp(74, u / 20, v / 14, 32, 32)) / 19) % 1 - .5) < .045) & (wavp(75, u / 12, v / 9, 32, 32) > .1)
    rime = u + 10 * wavp(76, u / 14, v / 10, 32, 32) < BEGIN.get(name, 30) + 12
    return body, lab, tone, crack, arrive, streak, rime


CLUS = ((50, -16, .55), (70, 18, .80), (96, -5, 1.0), (119, 23, .62), (140, -20, .88))      # u, v, size: three sizes, staggered


def shoot(k): return 0 if k < 0 else (.45, .95, 1.10, 1.02, 1.0)[min(int(k), 4)]


def cluster(st, d, i, g, fall_=0.0):
    """crystals that broke out of the ice: one tall one, the others shorter and leaning out, of different length. g = how far they are out (0..1.1)"""
    if g <= .04: return
    u, v, s = CLUS[i]; x, y = d.P(u, v); lay = st.at(y); R = np.random.default_rng(300 + i); st.shade(x + 2, y + 1, 10 * s, 4 * s)
    parts = [(1.0, 0., 0, 0), (.62, -.62, -5, 1), (.48, .70, 5, -1), (.34, -1.05, -8, 2), (.40, 1.15, 8, 1)]
    for j in sorted(range(len(parts)), key=lambda j: parts[j][3]):
        k, lean, dx_, _ = parts[j]; L = 36 * s * k * R.uniform(.88, 1.1); lean_ = lean * .62 + R.uniform(-.08, .08)
        crystal3(lay, x + dx_ * s, y + abs(dx_) * .12 * s - fall_ * L * .5, L * (1 - fall_), max(2.6, 7.5 * s * (.55 + .45 * k)), lean_, i * .7 + j, .30, 40 + i * 7 + j, CRYS, g, INKI, 5 + (j % 2), .42, WHT, .30)


def icepath(st, d, reach, gone=0.0, T=0):
    """the slab as far as the frost has come. gone 0..1: it thaws from its rim inwards, breaks into islands and is gone"""
    body, lab, tone, crack, arrive, streak, rime = plates(d.name); on = body & (arrive < reach)
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 7 * wavp(77, _gx / 17, _gy / 11, 32, 32); on &= e > -6 + (e.max() + 6) * gone ** .8; on = isl(on, 24)
    if not on.any(): return on
    young = smooth(reach - arrive, 22, 4); lay = st.ground; t = tone[lab] + .5 * young
    q = np.clip(np.rint(2.7 + 1.7 * t), 1, 5).astype(int)
    for i in range(1, 6): lay.put(on & (q == i), ICE[i])
    lay.put(on & rime & (q < 5), RIMEF[1]); lay.put(on & rime & (q == 5), RIMEF[2]); lay.put(on & streak & (young < .5), RIMEF[2])
    c = crack & on & ~edge(on, 0, 1); lay.put(c, ICE[6]); lay.put(shift(c, 0, 1) & on & ~c, ICE[1])
    lay.put(on & (young > .55) & ~c, ICE[6]); lay.put(edge(on, 0, -1), ICE[6]); side = (shift(on, 0, 1) | shift(on, 0, 2)) & ~on; lay.put(side, ICE[1]); lay.put(shift(on, 0, 3) & ~on & ~side, INKI)
    return on


def twinkle(st, d, T, n=10, k=1.0, period=16):
    for i, age, life, r in cyc(T, period, n, (3, 5), 23):
        u = r.uniform(NEAR + 14, REACH - 4); v = r.uniform(-.8, .8) * width(u); s = math.sin(math.pi * age / life) * k
        if s > .3: glint(st.residue, *d.P(u, v), 1 + (s > .8 and i % 3 == 0), WHT if s > .7 else ICE[6])


def ground(st, d, phase, f):
    if phase == 'sheet':
        reach = min(REACH + 10, go(d) + VEL * f - 22); icepath(st, d, reach)
        for i, (u, v, s) in enumerate(CLUS): cluster(st, d, i, shoot((reach - u - 12) / VEL))
        st.pool(*d.P(min(reach, REACH) * .55), 60, COLD, .16)
    elif phase == 'ice':
        icepath(st, d, 999); [cluster(st, d, i, 1.0) for i in range(len(CLUS))]; twinkle(st, d, f); st.pool(*d.P(REACH * .55), 60, COLD, .12)
    else:
        k = (f + 1) / PH['ice_end'][0]; icepath(st, d, 999, k)
        for i in range(len(CLUS)): g = 1 - smooth(k, .05 + .08 * i, .55 + .08 * i); cluster(st, d, i, g, .0)


# ------------------------------------------------------------------------------------------------ the end: the breaker rears up and freezes
FT = (0., .9, 1.6, 2.1, 2.45, 2.65, 2.75, 2.8, 2.8, 2.8, 2.8, 2.8)   # the water slows and stops
CUT = (-70, -58, -42, -24, -6, 12, 99, 99, 99, 99, 99, 99)            # how far the ice has climbed toward the lip
STILL = 2.8


def pose(f, d): q = smooth(f, 0, 5); o = opened(d); return lerp(HW, 40, q) * (1 + .10 * (1 - o)), lerp(SIZE, 1.04, q) * (1 - .15 * (1 - o)), (lerp(1.0, 1.16, q) if o >= 1 else o * (1 - .12 * q))


def icicles(st, d, S, k):
    """icicles hang from the frozen lip into the hollow: three lengths, in irregular clumps, never a row of teeth"""
    if k <= 0: return
    kd = S['kind']; top = (kd >= 1) & (shift(kd, 0, -1) == 0); ys, xs = np.nonzero(top)
    if not len(xs): return
    lay = st.front; R = np.random.default_rng(17); x = xs.min() + R.uniform(0, 3); deep = np.cumsum((kd == 0)[::-1], 0)[::-1]
    while x <= xs.max():
        c = np.flatnonzero(xs == int(x))
        if len(c):
            i = c[np.argmax(ys[c])]; X, Y = int(xs[i]), int(ys[i]); room = 0
            while Y + room + 1 < H and kd[Y + room + 1, X] == 0: room += 1
            L = min(room * .7, R.choice((4.0, 7.0, 12.0), p=(.50, .32, .18)) * R.uniform(.8, 1.2)) * k
            if L >= 2.5 and math.sin(x * .21 + 1.3) > (-.05 if d.near else -.25):      # toward the viewer: few, so the hollow never reads as a mouth
                w = 1.0 + L * .13; t = Lay(); t.poly([(X - w, Y - 1), (X + w, Y - 1), (X + .3, Y + L)], ICE[4]); m = t.on()
                lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), INKI); lay.put(m, ICE[4]); lay.put(m & (_gx > X + .4), ICE[2]); lay.put(m & (_gx < X - w * .3), ICE[6])
        x += R.choice((3.0, 4.2, 6.0, 9.0))


def crestspray(st, d, k):
    """the spray over the crest froze in mid-air: splinters of different length along the top of the wave, leaning out, and frozen beads above them"""
    if k <= 0: return
    on = st.front.on() | (st.back.on() if 'back' in st.L else False); xs = np.flatnonzero(on.any(0))
    if not len(xs): return
    R = np.random.default_rng(23); x = xs[0] + R.uniform(2, 5); cx = (xs[0] + xs[-1]) / 2; hw_ = max(1, (xs[-1] - xs[0]) / 2); lay = st.front; small = .6 if d.away else 1.0
    while x < xs[-1] - 2:
        ys = np.flatnonzero(on[:, int(x)])
        if len(ys):
            y = ys[0] + 2; L = R.choice((0.0, 4.0, 8.0, 13.0, 19.0), p=(.14, .30, .27, .18, .11)) * R.uniform(.8, 1.2) * k * small; lean = (x - cx) / hw_ * .75 + R.uniform(-.25, .25)
            if L > 2: crystal3(lay, x, y + 1, L, max(1.8, 2.2 + L * .08), lean, x * .1, .35, int(x), CRYS, 1.0, INKI, 5, .45, WHT, .30)
            if R.uniform() < .55 * k:
                bx, by = x + math.sin(lean) * (L + R.uniform(3, 7)), y - L - R.uniform(3, 8); r_ = R.choice((1.0, 1.5, 2.0))
                lay.disc(bx, by, r_ + .8, r_ + .8, INKI); lay.disc(bx, by, r_, r_, ICE[5]); lay.px(bx - .4, by - .6, WHT)
        x += R.choice((3.5, 5.0, 7.0, 11.0, 16.0))


def breaker(st, d, f):
    hw, size, curl = pose(f, d); F, S, on = wave(st, d, FT[f], hw, size, curl, stop=0); st.mark('wave_front_ground', FX, FY)
    if opened(d) < 1: chill(st, S['kind'] == 0, [(key_(AQ[i]), AQ[min(i + 2, 5)]) for i in range(5)], ('back', 'front'))      # the hollow stays lit water, never a dark cave mouth
    fr = frosting(st, d, S, CUT[f], FT[f], 6) if CUT[f] < 90 else np.ones((H, W), bool)
    if CUT[f] >= 90: chill(st, fr)
    lift = [(key_(ICE[i]), ICE[(3, 3, 4, 4, 5)[i]]) for i in range(0, 5)]; chill(st, fr & (S['kind'] == 0), lift, ('back', 'front'))      # the hollow turns to pale glass
    icicles(st, d, S, smooth(f, 5, 9)); crestspray(st, d, smooth(f, 4, 8)); return F, S, on


@lru_cache(8)
def still(name):
    """the frozen breaker, painted once: {layer: rgba}, and its surface"""
    d = Dir(name); st = Stage(); F, S, on = breaker(st, d, 11); return {k: l.a.copy() for k, l in st.L.items()}, S['z'], st.L['shadow'].a.copy() if 'shadow' in st.L else None


def restore(st, name):
    A, _, _ = still(name)
    for k, a in A.items(): getattr(st, k).a[:] = a


def glare(st, x0, w=7):
    """a band of light slides over the ice"""
    for n in ('back', 'front'):
        if n not in st.L: continue
        a = st.L[n].a; m = (np.abs(_gx + .6 * _gy - x0) < w) & (a[..., 3] > 0); up = [(key_(ICE[i]), ICE[min(7, i + 2)]) for i in range(1, 6)] + [(key_(RIMEF[i]), RIMEF[min(3, i + 1)]) for i in range(3)]; chill(st, m, up, (n,))


def mist(st, d, T, k=1.0, period=12):
    """cold breath rolls off the foot of the ice"""
    for i, age, life, r in cyc(T, period, 7, (8, 11), 61):
        q = age / life; s = r.uniform(-.9, .9); U, V = -r.uniform(4, 26), s * 40; x, y = d.P(U + q * 6, V * (1 + .2 * q)); rr = (3.5 + 4 * math.sin(math.pi * q)) * k * r.uniform(.8, 1.2)
        if rr > 1.5: puffs(st.at(y), [(x, y - 2 - 3 * q, rr, 1.0), (x + rr * .7, y - 1 - 2 * q, rr * .7, 1.0)], MIST, w=q, seed=i)


def end(st, d, phase, f):
    st.mark('wave_front_ground', FX, FY)
    if phase == 'freeze':
        breaker(st, d, f); st.pool(FX, FY - 6, 50, COLD, .10 + .14 * smooth(f, 3, 6))
        if 4 <= f <= 6: glare(st, FX - 70 + (f - 4) * 70, 9)
        return
    if phase == 'frozen':
        restore(st, d.name); st.pool(FX, FY - 6, 50, COLD, .22); g = (f % 12) / 12
        if g < .5: glare(st, FX - 90 + g * 2 * 180, 6)
        mist(st, d, f); return
    shatter(st, d, f)


@lru_cache(8)
def pieces(name):
    """the frozen breaker cut into plates: picture, plate per pixel, [(plate, x, y, height above its ground)]"""
    A_, Z, _ = still(name); d = Dir(name); A = np.zeros((H, W, 4), np.uint8)
    for k in ('back', 'front', 'debris'):
        if k in A_: m = A_[k][..., 3] > 0; A[m] = A_[k][m]
    on = A[..., 3] > 0; r = np.random.default_rng(9); img = np.ones((H, W), np.uint8); ys, xs = np.nonzero(on)
    for i in r.choice(len(ys), max(8, len(ys) // 150), replace=False): img[ys[i], xs[i]] = 0
    for i in r.choice(len(ys), max(8, len(ys) // 260), replace=False): img[max(0, ys[i] - 3):ys[i] + 4, max(0, xs[i] - 3):xs[i] + 4] &= ~on[max(0, ys[i] - 3):ys[i] + 4, max(0, xs[i] - 3):xs[i] + 4]      # small splinters between the big plates
    _, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP); lab = np.where(on, lab, -1); P = []
    for j in np.unique(lab[on]):
        m = lab == j
        if m.sum() < 4: lab[m] = -1; continue
        yy, xx = np.nonzero(m); h = float(np.median(Z[m])) if Z[m].any() else 0.; P.append((int(j), float(xx.mean()), float(yy.mean()), max(1.0, h)))
    return A, lab, P


def shatter(st, d, f):
    A, lab, P = pieces(d.name)
    if f < 4:                                                         # it cracks: white seams run through it, chips spring off
        restore(st, d.name); _, Z, _ = still(d.name); c = (lab != shift(lab, 1, 0)) | (lab != shift(lab, 0, 1)); on = A[..., 3] > 0; e = np.hypot(_gx - FX + 10 * d.dx, (_gy - FY + 40) * 1.4)
        c &= on & (e < 14 + f * 22) & ((lab * 7) % 3 != 0); lay = st.front; lay.put(c, WHT); lay.put(shift(c, 1, 1) & on & ~c, ICE[1])
        R = np.random.default_rng(f)
        for i in range(2 + f): x, y = FX + R.uniform(-30, 30) * (1 if not d.near else .6), FY - R.uniform(10, 40); drop(st.debris, x, y, (1.2, .6, 1.8)[i % 3], R.uniform(-3, 3), -2)
        st.pool(FX, FY - 6, 50, COLD, .22 + .05 * f); return
    t = f - 4; R = np.random.default_rng(11); o = []
    for j, x, y, h in P:
        r = np.random.default_rng(700 + j); dx_, dy_ = x - FX, y - FY + h
        o.append((j, x, y, h, t - r.uniform(0, 1.2), dx_ * .07 + r.uniform(-1.4, 1.4), (dy_ * .05 + r.uniform(-.8, .8)) * K, r.uniform(0, 2.2)))
    fall(st, st.front, A, lab, o, 1 - smooth(f, 12, 15.5), 2.0, 2.6)
    if t < 6:                                                         # powder and splinters where it breaks
        for i in range(9):
            r = np.random.default_rng(80 + i); a, s = r.uniform(0, 6.28), r.uniform(.5, 1); x, y = FX + math.cos(a) * 30 * s * (t + 1) / 6, FY - 20 - math.sin(a) * 18 * s * (t + 1) / 6 + t * t * .6; rr = (5 - .7 * t) * s
            if rr > 1.4: puffs(st.debris, [(x, y, rr, 1.0)], MIST, w=t / 6, seed=i)
    st.pool(FX, FY - 6, 50, COLD, .22 * (1 - t / 12))


# ------------------------------------------------------------------------------------------------ putting it together
def forward(d, phase, f):
    st = Stage()
    if phase == 'start': start(st, d, f); return st
    if phase == 'grow': hw, k, c, tl_ = GROW[f]; o = opened(d); surge(st, d, f - 6, hw * (1 + .10 * (1 - o)), k * (1 - .15 * (1 - o)), c * o, tl_, (-64, -58, -52, -47, -43, -40)[f], rel=-10); return st
    if phase == 'travel': o = opened(d); surge(st, d, f, HW * (1 + .10 * (1 - o)), SIZE * (1 - .15 * (1 - o)), o, 1.0, -40); return st
    if phase in ('freeze', 'frozen', 'shatter'): end(st, d, phase, f); return st
    st.mark('caster_feet', FX, FY); ground(st, d, phase, f); return st


def draw(anim, d, phase, f): return area(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return areameta(d, phase)
    rows = [{'step': k, 'centre_px': round((k - .5) * REACH / STEPS, 1), 'half_width_px': round(float(width(k * REACH / STEPS)), 1)} for k in range(1, STEPS + 1)]
    nx = {'start': 'grow', 'grow': 'travel', 'travel': 'freeze', 'freeze': 'frozen', 'frozen': 'shatter', 'shatter': None, 'sheet': 'ice', 'ice': 'ice_end', 'ice_end': None}[phase]
    ev = {'start': [(0, 'anticipation'), (2, 'release'), (2, 'gush_strikes'), (3, 'wave_rises')], 'grow': [(0, 'damage_pulse')], 'travel': [(0, 'damage_pulse')], 'freeze': [(0, 'full_reach'), (6, 'frozen_solid')],
          'frozen': [], 'shatter': [(4, 'shatter'), (15, 'gone')], 'sheet': [(0, 'ice_begins')], 'ice': [], 'ice_end': [(11, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': nx}
    wave_ = {'origin': 'wave_front_ground', 'depth': {k: 'y_sorted' for k in ('back', 'front', 'debris', 'impact')}, 'swallow': 'an enemy inside the wave is drawn between the layers back and front'}
    if phase == 'start': m.update(start_together_with_next=['sheet'], gush_strikes_ground_at_px=STRIKE[d.name][0], wave_front_px_per_frame=[0, 0, 0, *STRIKE[d.name][1:4]], next_part_at_px=go(d))
    if phase in ('grow', 'travel'): m.update(wave_); m.update(speed_px_per_second=round(VEL * 20), speed_px_per_frame=VEL, ground_footprint={'shape': 'band_bowed_forward', 'half_width_px': [g[0] for g in GROW] if phase == 'grow' else HW, 'depth_px': 60, 'front_at': 'wave_front_ground'}, collision={'shape': 'rectangle', 'along_px': [-60, 4], 'half_width_px': [g[0] for g in GROW] if phase == 'grow' else HW})
    if phase == 'grow': m['front_px_per_frame'] = [round(go(d) + VEL * f, 1) for f in range(6)]
    if phase in ('freeze', 'frozen', 'shatter'): m.update(wave_); m.update(place='where the front stops: 158 px from her feet', ground_footprint={'shape': 'band', 'along_px': [-64, 8], 'half_width_px': 44})
    if phase in ('sheet', 'ice', 'ice_end'): m.update(origin='caster_feet', layer_note='the ice path lies on the ground; crystal clusters stand in back/front', depth={'back': 'y_sorted', 'front': 'y_sorted'}, ground_footprint={'shape': 'widening_strip', 'origin': 'caster_feet', 'from_px': NEAR, 'length_px': int(REACH), 'rows': rows})
    if phase == 'sheet': m['ice_reach_px_per_frame'] = [round(min(REACH + 10, go(d) + VEL * f - 22), 1) for f in range(PH['sheet'][0])]
    return m


def timeline(anim, d):
    if anim == 'area': return areatimeline(d)
    g = go(d); q = lambda p: (d.dx * p, d.dy * p); t1 = 600 + int((REACH - g - 6 * VEL) / (VEL * 20) * 1000); t2 = t1 + 600; t3 = t2 + 1200
    return {'len': 4600, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')], 'moments': [75, 175, 275, 425, 575, t1 + 100, t1 + 300, t2 + 400, t3 + 150, t3 + 500, t3 + 1300],
            'clips': [{'part': 'start', 'at': 0}, {'part': 'sheet', 'at': 300}, {'part': 'grow', 'at': 300, 'pos': q(g), 'vel': VEL * 20}, {'part': 'travel', 'at': 600, 'until': t1, 'pos': q(g + 6 * VEL), 'vel': VEL * 20},
                      {'part': 'freeze', 'at': t1, 'pos': q(REACH)}, {'part': 'frozen', 'at': t2, 'until': t3, 'pos': q(REACH)}, {'part': 'shatter', 'at': t3, 'pos': q(REACH)},
                      {'part': 'ice', 'at': 1000, 'until': t3 + 700}, {'part': 'ice_end', 'at': t3 + 700}]}


def view(dn):
    dx, dy = DIRS[dn]; return round(150 - dx * 92), round(168 - dy * (112 if dy < 0 else 86))
VIEW = {'forward': ((300, 300), view)}


# ================================================================================================ AREA: the freezing surge
# The game (mayhem_wave.gd): rings at 0.21, 0.36, 0.51 and 0.66 s, radius 26, 52, 78, 104 px; each foe is hit once and thrown out; at the last ring four patches of ice are left (60 px out, 34 px).
# A gush leaves her hand and strikes beside her; a ring of surf breaks out of the ground round her island and runs outward, the flood swirling behind it. Frost bursts from her island and
# chases it; at the rim the breakers rear up, curl over and freeze solid in a sweep of rime, icicles hang from their lips, crystals break out of the ice. It stands and glints, cracks and shatters.
import WWW as _W
AR, AIN = 104, 22                                                     # reach; her dry island (true px)
AHOLD = [50, 50, 50, 72]                                              # cast_area: her arm comes down on frame 4, 222 ms in
AAP = {'cast': (7, AHOLD + [50] * 3, False), 'surge': (16, 50, False, 'any'), 'frozen': (12, 100, True, 'any'), 'shatter': (16, 50, False, 'any'), 'patches': (16, 100, True, 'any'), 'patches_end': (10, 80, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AAP, 'kind': 'freezing_surge_ring', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))
RFRONT = (24, 31, 40, 50, 59, 68, 77, 86, 95, 103, 107, 109, 110, 110, 110, 110)          # the foot of the surf (true px): 26, 52, 78, 104 on frames 0, 3, 6, 9 = the game's rings
CURLS = (.30, .36, .42, .48, .54, .60, .66, .72, .78, .86, .95, 1.02, 1.06, 1.06, 1.06, 1.06)   # how far the lips curl over
REAR = (1, 1, 1, 1, 1, 1, 1, 1, 1, 1.08, 1.20, 1.30, 1.34, 1.34, 1.34, 1.34)             # at the rim the breakers rear up
FROST = (0, 0, 0, 0, 0, 0, 30, 44, 58, 72, 86, 100, 113, 999, 999, 999)                 # the ice on the ground, chasing the water
SETQ = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .45, 1.15, 2.3, 2.3, 2.3)                        # the breakers freeze from the foot up (2 = all of the lip)
NS, NF, NL = 300, 6, 8
ACL = ((-2.30, 60, .80), (-.95, 70, .95), (2.55, 72, .90), (.42, 64, .85), (1.62, 78, 1.0))   # crystal clusters: angle, distance, size
ICEUP = [ICE[min(7, i + 1)] for i in range(8)]                         # frozen water: one step paler, glassy
RIMEP = [RIMEF[0], RIMEF[0], RIMEF[1], RIMEF[1], RIMEF[2], RIMEF[2], RIMEF[3], RIMEF[3], RIMEF[1], RIMEF[2], RIMEF[3], RIMEF[3]]
LIFT = [(key_(AQ[i]), ICE[min(7, i + 1)]) for i in range(8)] + [(key_(FOAM[i]), RIMEF[i]) for i in range(4)] + [(key_(RIM), INKI)]


def arkeep():
    """her silhouette and 6 px round it: nothing is drawn there"""
    w = np.where(_gy < FY - 46, 14, 18); return (np.abs(_gx - FX) <= w) & (_gy >= FY - 60) & (_gy <= FY + 7)


def arheight(a, f):
    """the running surf: a low ring of white water"""
    return (9 + 2.5 * math.sin(5 * a + 1.3) + 1.5 * math.sin(11 * a)) * clamp(RFRONT[f] / AR) ** .6 * (1 + .25 * clamp((f - 8) / 3))


def arsection(h, c, B=None):
    """a breaker cut through, (along, up) from its foot: the face and the back slope at the same heights, and the lip (outer and inner side) that curls forward over the top"""
    z0 = .64 * h; t0 = max(1.5, .16 * h); B = max(t0, .55 * h if B is None else B)
    face = [(.12 * h * (k / NF) ** 2, z0 * k / NF) for k in range(NF + 1)]
    back = [(face[k][0] - t0 - (B - t0) * (1 - k / NF) ** 1.4, face[k][1]) for k in range(NF + 1)]
    Ll = .62 * h; kap = c * 3.7 / max(Ll, 1); x, z = face[-1][0] - t0 / 2, face[-1][1]; th = math.pi / 2 - .2; ds = Ll / NL; outer, inner = [], []
    for s in range(NL + 1):
        tau = t0 * (1 - .7 * s / NL); nx, nz = -math.sin(th), math.cos(th); outer.append((x + nx * tau / 2, max(1., z + nz * tau / 2))); inner.append((x - nx * tau / 2, max(1., z - nz * tau / 2)))
        x += math.cos(th) * ds; z += math.sin(th) * ds; th -= kap * ds
    return face, back, outer, inner


def arcanvas():
    """per layer: what is there (-1 nothing, 0 body, 1 lip, 2 hollow), height share, light, freeze order, height, breaker, depth"""
    L = lambda v, t: {n: np.full((H, W), v, t) for n in ('back', 'front')}
    return {'kind': L(-1, np.int8), 'hk': L(0, np.float32), 'lit': L(0, np.float32), 'q': L(0, np.float32), 'z': L(0, np.float32), 'bid': L(-1, np.int8), 'dim': L(0, np.int8)}


def arfill(C, nm, pts, **v):
    hull = np.rint(cv2.convexHull(np.float32(pts))).astype(np.int32)
    for k, x in v.items(): cv2.fillConvexPoly(C[k][nm], hull, float(x) if C[k][nm].dtype == np.float32 else int(x))


def arwall(f, C):
    """the ring of surf that runs outward: low, its white lip thrown forward. -> crest tops"""
    Rb, c0 = RFRONT[f], CURLS[f]; tops = []; A = 2 * math.pi * (np.arange(NS) + .5) / NS; jag = wavp(421, (np.arange(NS) / NS * 30)[None], .5 + .45 * min(f, 11), 30, 32).ravel()
    for i in sorted(range(NS), key=lambda i: math.sin(A[i])):
        am = A[i]; a0, a1 = am - math.pi / NS - .004, am + math.pi / NS + .004; h = arheight(am, f) * (1 + .10 * jag[i]); bx, by = _W.ground_pt(am, Rb); fr = by >= FY
        if fr and abs(bx - FX) < 36: h = min(h, (by - FY - 9) / .9)
        if h < 2: continue
        face, back, outer, inner = arsection(h, c0 * .6); nm = 'front' if fr else 'back'
        nx, ny = (math.cos(am), math.sin(am)) if fr else (-math.cos(am), -math.sin(am)); lit = _W.LT[0] * nx + _W.LT[1] * ny; htop = max(p[1] for p in outer + face)
        P = lambda a, p: (FX + math.cos(a) * (Rb + p[0]), FY + math.sin(a) * (Rb + p[0]) * K - p[1]); body, lip = [], []
        for k in range(NF): hk = (face[k][1] + face[k + 1][1]) / 2 / htop; body.append(([back[k], back[k + 1], face[k + 1], face[k]], 0, hk, hk))
        for s in range(NL): sl = (s + .5) / NL; lip.append(([outer[s], outer[s + 1], inner[s + 1], inner[s]], 1, sl, 1 + sl))
        for poly, kind, hk, q in (lip + body[::-1] if not fr else body + lip): arfill(C, nm, [P(a, p) for a in (a0, a1) for p in poly], kind=kind, hk=hk, lit=lit, q=q, z=np.mean([p[1] for p in poly]), bid=-1, dim=0)
        tops.append((P(am, max(outer, key=lambda p: p[1])), nm, h))
    return tops


WAVES = ((2.90, 36, 2.25, .30), (-2.32, 48, 2.3, .28), (-1.48, 60, 2.5, .28), (-.62, 46, 2.4, .28), (.30, 32, 2.15, .30))      # five fat waves round the back and sides: angle (- = behind her), height (true px), base width and depth (x height)
BRISE = (0, 0, 0, 0, 0, 0, .16, .34, .52, .72, .88, .98, 1.02, 1.02, 1.02, 1.02)
BCURL = (0, 0, 0, 0, 0, 0, .45, .55, .65, .75, .86, .96, 1.04, 1.04, 1.04, 1.04)
BRISE2 = (0, 0, 0, 0, 0, 0, 0, 0, 0, .30, .60, .86, 1.0, 1.02, 1.02, 1.02)      # the wave straight behind her waits until the surf is past her head, then rears up fast
BCURL2 = (0, 0, 0, 0, 0, 0, 0, 0, 0, .55, .72, .88, 1.0, 1.04, 1.04, 1.04)


def arwdir(a):
    """which way a wave throws its lip: round the way the flood turns, turned toward the screen (at most 29 deg off it) so it is always seen from the side. -> lip way, depth way (toward the viewer)"""
    tx, ty = -math.sin(a), math.cos(a); sx = (1 if tx > 0 else -1) if abs(tx) > .35 else (1 if math.cos(a) > 0 else -1); th = float(np.clip(math.asin(float(np.clip(ty, -1, 1))), -.50, .50))
    ax, ay = sx * math.cos(th), math.sin(th); return (ax, ay), ((-ay, ax) if ax > 0 else (ay, -ax))


def arwprofile(Hf, w, rise, c):
    """a fat breaking wave cut through (along, up): a long back rising from a thin foot, a thick lip rolled forward over a round hollow.
    -> body outline, hollow outline, underside of the lip (where icicles hang), back foot"""
    h = Hf * rise; tau0 = .36 * h; Th = 2.3 * c; Ll = 1.0 * h * (.45 + .55 * c); sb = -(w - .85) * Hf * (.35 + .65 * min(1, rise)); n = 14
    back = [(sb * (1 - t), h * t * t * (3 - 2 * t)) for t in np.linspace(0, 1, 16)]
    th = .12; x, z = 0., h - tau0 / 2; ds = Ll / n; out_, in_, under = [], [], []
    for k in range(n + 1):
        tau = tau0 * (1 - .30 * k / n); nx, nz = -math.sin(th), math.cos(th); out_.append((x + nx * tau / 2, z + nz * tau / 2)); in_.append((x - nx * tau / 2, z - nz * tau / 2))
        if th > -1.05: under.append(in_[-1])
        if k < n: x += math.cos(th) * ds; z += math.sin(th) * ds; th -= Th * (2 * k + 1) / n ** 2      # it runs forward, then rolls over
    r = tau / 2; cap = [(x + r * math.cos(th + math.pi / 2 - j * math.pi / 6), z + r * math.sin(th + math.pi / 2 - j * math.pi / 6)) for j in range(1, 6)]
    cb = min(cap + [in_[-1]], key=lambda p: p[1]); under.append(cb)
    r0 = in_[0]; fd = .16 * h * (.35 + .65 * c); face = [(lerp(r0[0], .10 * h, t) - fd * math.sin(math.pi * t), r0[1] * (1 - t)) for t in np.linspace(0, 1, 9)]
    cl = lambda P: [(a_, max(0., b_)) for a_, b_ in P]
    return cl(back + out_[1:] + cap + in_[::-1] + face[1:]), cl(in_ + [cb, (cb[0], 0.)] + face[::-1]), cl(under), sb


def arwaves(f, C):
    """five fat waves rear up out of the surf at the back and sides and throw their lips forward, round the way the flood turns; seen from the side, a thick lip over a dark hollow, a white cap on top.
    -> per wave what the icicles need"""
    tips = []
    if BRISE[f] <= 0: return tips
    Rb = RFRONT[f]
    for bi in sorted(range(len(WAVES)), key=lambda i: math.sin(WAVES[i][0])):
        a, Hf, w, dp = WAVES[bi]; late = abs(math.cos(a)) < .3; rise, c = (BRISE2[f], BCURL2[f]) if late else (BRISE[f], BCURL[f])
        if rise <= 0: continue
        (ax, ay), (ex, ey) = arwdir(a); h = Hf * rise; body, hol, under, sb = arwprofile(Hf, w, rise, c)
        smid = (sb + .75 * Hf) / 2; half = (.75 * Hf - sb) / 2; R0 = Rb + 4 if late else Rb - half * half / (4 * Rb); u0, v0 = math.cos(a) * R0, math.sin(a) * R0; T = dp * Hf * (.4 + .6 * min(1, rise)); nm = 'front' if v0 >= 0 else 'back'
        S = lambda p, d: (FX + u0 + (p[0] - smid) * ax + d * ex, FY + (v0 + (p[0] - smid) * ay + d * ey) * K - p[1]); lit_f = -.6 * ex + .1 * ey
        ds = np.linspace(-T / 2, T / 2, max(3, int(T / 1.5)))
        for j, d in enumerate(ds):
            fr = j == len(ds) - 1; mk = np.zeros((H, W), np.uint8)
            cv2.fillPoly(mk, [np.rint(np.float32([S(p, d) for p in hol])).astype(np.int32)], 1); cv2.fillPoly(mk, [np.rint(np.float32([S(p, d) for p in body])).astype(np.int32)], 2)
            ys, xs = np.nonzero(mk); k_ = mk[ys, xs]; sp = smid + (xs - FX - u0 - d * ex) / ax; zz = FY + (v0 + (sp - smid) * ay + d * ey) * K - ys; zz = np.maximum(zz, 0)
            hb = k_ == 2; hk = np.where(hb, zz / max(h, 1), np.clip(sp / (.75 * h + 1), 0, 1)); q = np.where(hb, zz / Hf + .8 * np.clip(sp / (.5 * Hf), 0, 1) + (0 if fr else .1), .5)
            kind = np.where(hb, 0 if fr else 3, 2)
            for key, val in (('kind', kind), ('hk', hk), ('lit', np.where(hb, lit_f if fr else .79, 0.)), ('q', q), ('z', zz), ('bid', bi), ('dim', 0 if fr else 1)): C[key][nm][ys, xs] = val
        tips.append((nm, Hf, h, [S(p, T / 2) for p in under], [S(p, T / 2 - .45 * T) for p in under], S((0, h), 0)))
    return tips


@lru_cache(None)
def arstreak(bi):
    """flow lines: for the ring they run round it, for a breaker they slant up and forward into its lip"""
    if bi < 0: R, A = _W.polar(); return wavp(471, _W.round_(A, 120) + .0 * R, R / 40, 120, 32)
    (ax, ay), _ = arwdir(WAVES[bi][0]); vx, vy = ax, -1.4; n = math.hypot(vx, vy); vx, vy = vx / n, vy / n; p = _gx * vx + _gy * vy; q = -_gx * vy + _gy * vx
    return wavp(480 + bi, q / 4.5, p / 18, 32, 32) + .30 * wavp(490 + bi, q / 2.2, p / 8, 32, 32)


def arpaint(st, f, C):
    qf = SETQ[f]; keep = arkeep()
    for nm in ('back', 'front'):
        kd, hk, lit, q, bid, dim = (C[k][nm] for k in ('kind', 'hk', 'lit', 'q', 'bid', 'dim')); kd[keep] = -1; lay = getattr(st, nm); on = kd >= 0
        if not on.any(): continue
        sk = np.zeros((H, W), np.float32)
        for b in np.unique(bid[on]): m = on & (bid == b); sk[m] = arstreak(int(b))[m]
        frz = on & (q < qf); rim = on & ~frz & (q < qf + .25) & (qf > 0); wat = on & ~frz & ~rim
        body = kd == 0; wv = bid >= 0; base = body & (hk < .17) & (dim == 0); top = body & (hk > .86) & ~wv; lipm = (kd == 1) | top; hol = kd == 2; cap = kd == 3; bodym = body & ~base & ~top
        T = .26 + .26 * lit + .34 * hk + np.where(bid >= 0, .10, .15) * np.clip(sk, -1.2, 1.2) - .14 * dim
        for m_, cw, ci in ((wat, AQ[1:7], ICE[1:7]),):
            _W.flat(lay, bodym & wat, np.clip(T, .02, .98), AQ[1:7], .5, 6); _W.flat(lay, bodym & frz, np.clip(T + .05 - .16 * wv, .02, .98), ICE[1:7], .5, 6); _W.flat(lay, bodym & rim, np.clip(T, .02, .98), RIMEF, .5, 6)
        TL = .55 + .30 * lit - .25 * (hk > .8) + .15 * sk - .25 * dim
        _W.flat(lay, lipm & ~frz & ~rim, np.clip(TL, .02, .98), FOAM, .5, 5); _W.flat(lay, lipm & (frz | rim), np.clip(TL, .02, .98), RIMEF, .5, 5)
        TH = .10 + .55 * hk + .12 * sk - .10 * dim; _W.flat(lay, hol & wat, np.clip(TH, .02, .98), AQ[0:4], .5, 6); _W.flat(lay, hol & ~wat, np.clip(TH, .02, .98), ICE[0:4], .5, 6)      # the hollow under the lip: dark, deepest at the back
        TC = .45 + .45 * hk + .12 * sk; snow = cap & (hk > .22); _W.flat(lay, cap & wat & (hk > .55), np.clip(TC, .02, .98), FOAM, .5, 5); _W.flat(lay, cap & wat & (hk <= .55), np.clip(T + .22, .02, .98), AQ[2:7], .5, 5)
        _W.flat(lay, snow & ~wat, np.clip(TC, .02, .98), RIMEF, .5, 5); _W.flat(lay, cap & ~snow & ~wat, np.clip(T + .25, .02, .98), ICE[2:7], .5, 5)      # the top of the wave: white foam, then a cap of snow
        fw = body & wv & (dim == 0) & ~base; dl = lambda m: cv2.dilate(m.astype(np.uint8), CROSS).astype(bool)
        e1 = fw & dl(cap & (hk > .3)); lay.put(e1 & wat, AQ[2]); lay.put(e1 & ~wat, ICE[2]); e2 = fw & dl(hol & (dim == 0)); lay.put(e2 & wat, RIM); lay.put(e2 & ~wat, INKI)      # the edge of the cap, the underside of the lip
        lay.alpha = .5; tb = np.clip(4.6 + 1.5 * lit + sk, 3, 6).astype(int)
        for c in range(3, 7): lay.put(base & wat & (tb == c), AQ[c]); lay.put(base & ~wat & ~wv & (tb == c), ICEUP[c])
        lay.alpha = 1.; _W.flat(lay, base & ~wat & wv, np.clip(T - .10, .02, .98), ICE[1:6], .5, 6)      # a frozen wave stands on a solid foot
        solid = on & ~(base & (wat | ~wv)); _W.outline(lay, solid & wat, RIM); _W.outline(lay, solid & ~wat, INKI); lay.a[keep] = 0; m = lay.a[..., 3] > 0; lay.a[m & ~isl(m, 12)] = 0      # no crumbs left where she cuts through


def arfoam(st, f, tops):
    """while it runs: white billows along the crest of the surf, drops thrown off it"""
    if SETQ[f] > 1.2: return
    B = {'back': _W.Suds(None), 'front': _W.Suds(None)}; keep = arkeep()
    Wv = getattr(st, 'wall_', None)
    for i, ((x, y), nm, h) in enumerate(tops[::3]):
        if Wv is not None and Wv['bid'][nm][int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))] >= 0: continue      # hidden by a wave
        r = (1.6 + 1.4 * min(1, h / 12)) * (.75 + .25 * math.sin(i * 1.9 + f)) * (1 - .5 * clamp((f - 10) / 2))
        if r > 1.2 and not keep[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))]: B[nm].scr(x, y - .5, r, 0)
    for nm, S in B.items(): lay = getattr(st, nm); m = S.mask(isle=4) & ~keep; lay.cut(m); S.draw(lay, m, FOAM if SETQ[f] < .8 else RIMEF); _W.outline(lay, m)
    if f < 11: _W.sprays(st, f, RFRONT[f] + 2, n=14, k=1.0)


def aricicle(lay, X, Y, L, cols):
    w = 1.0 + L * .12; t = Lay(); t.poly([(X - w, Y - 1), (X + w, Y - 1), (X + .3, Y + L)], cols[1]); m = t.on()
    lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), INKI); lay.put(m, cols[1]); lay.put(m & (_gx > X + .4), cols[0]); lay.put(m & (_gx < X - w * .3), cols[2])


def aricicles(st, f, tips):
    """a row of icicles hangs from every frozen lip, in clumps of three lengths, a darker row further in"""
    k = clamp((f - 11.5) / 2.5)
    if k <= 0: return
    keep = arkeep()
    for bi, (nm, Hf, h, uf, ub, top) in enumerate(tips):
        lay = getattr(st, nm); n = 5 + int(Hf / 7)
        for row, U, cols in ((1, ub, (ICE[1], ICE[2], ICE[3])), (0, uf, (ICE[2], ICE[4], ICE[6]))):
            R = np.random.default_rng(31 + bi * 7 + row); L_ = np.cumsum([0] + [math.hypot(U[i + 1][0] - U[i][0], U[i + 1][1] - U[i][1]) for i in range(len(U) - 1)])
            for j in range(n - 2 * row):
                t = min(.999, (j + R.uniform(.15, .85)) / (n - 2 * row)) * L_[-1]; i = int(np.searchsorted(L_, t) - 1); i = min(max(i, 0), len(U) - 2); g = (t - L_[i]) / max(1e-3, L_[i + 1] - L_[i])
                X, Y = lerp(U[i][0], U[i + 1][0], g), lerp(U[i][1], U[i + 1][1], g); L = R.choice((.10, .17, .27), p=(.40, .35, .25)) * Hf * k * (.8 if row else 1)
                if L < 2.5 or keep[int(np.clip(Y, 0, H - 1)), int(np.clip(X, 0, W - 1))]: continue
                aricicle(lay, X, Y, L, cols)


@lru_cache(None)
def arcracks():
    """the ice sheet's plates: cracks between them"""
    u, v = (_gx - FX).astype(np.float32), ((_gy - FY) / K).astype(np.float32); R = np.hypot(u, v); r = np.random.default_rng(58); img = np.ones((H, W), np.uint8)
    for _ in range(80):
        a, d_ = r.uniform(0, 6.283), math.sqrt(r.uniform((AIN + 4) ** 2, (AR + 12) ** 2)); x, y = int(round(FX + math.cos(a) * d_)), int(round(FY + math.sin(a) * d_ * K))
        if 0 <= x < W and 0 <= y < H: img[y, x] = 0
    _, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); a, b, c = lab, shift(lab, 1, 0), shift(lab, 0, 1); h = lambda p, q: ((np.minimum(p, q) * 31 + np.maximum(p, q) * 17) % 7) < 5
    crack = (((a != b) & h(a, b)) | ((a != c) & h(a, c))) & (R > AIN + 6); return crack, lab


@lru_cache(None)
def arsheet():
    """the frozen flood, painted once: the swirl stands still in the ice"""
    st = Stage(); _W.vortex(st, 6, 112); chill(st, st.ground.on(), LIFT, ('ground',)); return st.ground.a.copy()


def arground(st, f):
    """the flood swirls round her behind the surf; the ice chases it from her island outward"""
    Rf = RFRONT[f]; fz = FROST[f]; R, A = _W.polar()
    if fz < 900: _W.vortex(st, f, Rf - 2, spin=.42)
    if fz <= 0: st.pool(FX, FY, Rf + 10, (30, 120, 255), .10); return
    n = wavp(431, _W.round_(A, 26), R / 9, 26, 32); front = fz + 5 * n + 2 * wavp(432, _W.round_(A, 60), .5, 60, 32); frz = R < front; S = arsheet()
    g = st.ground.a; m = frz & (S[..., 3] > 0); g[frz] = 0; g[m] = S[m]
    rime = ~frz & (R < front + 9) & st.ground.on(); chill(st, rime, SWAPR, ('ground',)); band = frz & (R > front - 5) & (fz < 900); chill(st, band, [(key_(c), RIMEF[3 if i > 3 else 2]) for i, c in enumerate(ICE)], ('ground',))      # the frost front: a white band of rime
    if fz < 900:
        Rr = np.random.default_rng(f + 70)
        for i in range(10 + f):                                           # sparkles run with it
            a = Rr.uniform(0, 6.283); x, y = _W.ground_pt(a, fz + Rr.uniform(-3, 5))
            if not arkeep()[int(y), int(x)]: glint(st.residue, x, y, int(Rr.choice((1, 1, 2))), WHT)
    crack, lab = arcracks(); c = crack & m & (R < front - 3); st.ground.put(c, ICE[6]); st.ground.put(shift(c, 0, 1) & m & ~c, ICE[2])
    st.pool(FX, FY, min(fz, Rf) + 10, COLD, .14 + .06 * clamp((f - 4) / 6))


def arcluster(st, i, g):
    """crystals that break out of the ice: one tall, the others shorter, leaning out"""
    if g <= .04: return
    a, r_, s = ACL[i]; x, y = _W.ground_pt(a, r_); lay = st.at(y); R = np.random.default_rng(400 + i); st.shade(x + 2, y + 1, 10 * s, 4 * s)
    parts = [(1.0, 0., 0, 0), (.62, -.62, -5, 1), (.48, .70, 5, -1), (.34, -1.05, -8, 2), (.40, 1.15, 8, 1)]
    for j in sorted(range(len(parts)), key=lambda j: parts[j][3]):
        k, lean, dx_, _ = parts[j]; L = 34 * s * k * R.uniform(.88, 1.1); lean_ = lean * .62 + R.uniform(-.08, .08)
        crystal3(lay, x + dx_ * s, y + abs(dx_) * .12 * s, L, max(2.6, 7.5 * s * (.55 + .45 * k)), lean_, i * .7 + j, .30, 60 + i * 7 + j, CRYS, g, INKI, 5 + (j % 2), .42, WHT, .30)


def arsurge(st, f):
    st.mark('caster_feet', FX, FY); arground(st, f); C = arcanvas(); tops = arwall(f, C); tips = arwaves(f, C); arpaint(st, f, C); st.wall_ = C; arfoam(st, f, tops); aricicles(st, f, tips)
    for i in range(len(ACL)): arcluster(st, i, shoot(f - 11 - .5 * i))
    if 10 <= f <= 12: arglare(st, FX - 130 + (f - 10) * 120, 9)
    return st


@lru_cache(1)
def arfrozen():
    st = Stage(); arsurge(st, 15); return {k: l.a.copy() for k, l in st.L.items()}, st.wall_


def arglare(st, x0, w=7):
    """a band of light slides over the ice"""
    up = [(key_(ICE[i]), ICE[min(7, i + 2)]) for i in range(1, 6)] + [(key_(ICEUP[i]), ICE[min(7, i + 2)]) for i in range(1, 6)] + [(key_(RIMEF[i]), RIMEF[min(3, i + 1)]) for i in range(3)]
    chill(st, np.abs(_gx + .6 * _gy - x0 - .6 * FY) < w, up, ('ground', 'back', 'front'))


def artwinkle(st, T, n=12, period=12):
    for i, age, life, r in cyc(T, period, n, (3, 5), 29):
        a, d_ = r.uniform(0, 6.283), r.uniform(AIN + 8, AR + 4); x, y = _W.ground_pt(a, d_); s = math.sin(math.pi * age / life)
        if s > .3 and not arkeep()[int(y), int(x)]: glint(st.residue, x, y, 1 + (s > .8 and i % 3 == 0), WHT if s > .7 else ICE[6])


def armist(st, T, period=12):
    """cold breath rolls off the foot of the frozen surf"""
    for i, age, life, r in cyc(T, period, 9, (8, 11), 67):
        q = age / life; a = r.uniform(0, 6.283); d_ = 112 + 6 * q; x, y = _W.ground_pt(a, d_); rr = (3.5 + 4 * math.sin(math.pi * q)) * r.uniform(.8, 1.2)
        if rr > 1.5: puffs(st.at(y), [(x, y - 2 - 3 * q, rr, 1.0), (x + rr * .7, y - 1 - 2 * q, rr * .7, 1.0)], MIST, w=q, seed=i)


def arrestore(st):
    A, _ = arfrozen()
    for k, a in A.items(): getattr(st, k).a[:] = a


# ------------------------------------------------------------------------------------------------ it shatters; four patches of ice stay (the game's ice terrain)
APATCH = ((0., 60.), (1.5708, 60.), (3.1416, 60.), (-1.5708, 60.))


@lru_cache(None)
def arpatchmap():
    u, v = (_gx - FX).astype(np.float32), ((_gy - FY) / K).astype(np.float32); D = np.full((H, W), -99., np.float32)
    for k, (a, r) in enumerate(APATCH):
        cx, cy = math.cos(a) * r, math.sin(a) * r; D = np.maximum(D, 30 - np.hypot(u - cx, (v - cy) * 1.15) + 3.5 * wavp(441 + k, u / 8, v / 6, 32, 32) + 1.2 * wavp(451 + k, u / 4, v / 3, 32, 32))
    return np.where(np.hypot(u, v) < AIN + 8, -99, D)


@lru_cache(None)
def arpieces():
    """the frozen surf and crystals cut into plates: per layer (picture, plate per pixel, [(plate, x, y, height)])"""
    A_, C = arfrozen(); Z = C['z']; out = {}
    for nm in ('back', 'front'):
        A = A_[nm].copy(); on = A[..., 3] > 0; r = np.random.default_rng(19 if nm == 'back' else 23); img = np.ones((H, W), np.uint8); ys, xs = np.nonzero(on)
        if not len(ys): out[nm] = (A, np.full((H, W), -1), []); continue
        for i in r.choice(len(ys), max(8, len(ys) // 110), replace=False): img[ys[i], xs[i]] = 0
        _, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); lab = np.where(on, lab, -1); P = []
        zz = Z[nm]; base = FY + (_gy - FY) * 0
        for j in np.unique(lab[on]):
            m = lab == j
            if m.sum() < 4: lab[m] = -1; continue
            yy, xx = np.nonzero(m); h = float(np.median(zz[m])) if zz[m].any() else float(max(1, 8)); P.append((int(j), float(xx.mean()), float(yy.mean()), max(1.0, h)))
        out[nm] = (A, lab, P)
    return out


def arshatter(st, f):
    """white seams run out through the ice, the breakers and crystals break into plates that fall outward and melt; the sheet thaws, the four patches stay"""
    A_, _ = arfrozen(); R, Aa = _W.polar(); PM = arpatchmap(); g = st.ground.a; G = A_['ground']
    t = f - 3; e = R + 9 * wavp(461, _W.round_(Aa, 20), R / 12, 20, 32)
    keep_sheet = (PM > 0) | (e > AIN + 8 + clamp(t / 11) ** .9 * 120) if t > 0 else np.ones((H, W), bool)
    if t > 0: keep_sheet &= ~((PM <= 0) & (e < AIN + 8 + 120 * clamp(t / 11) ** .9))      # it thaws from her island outward, the patches stay
    m = (G[..., 3] > 0) & keep_sheet; g[m] = G[m]
    if t > 0: rim = isl(m & ~cv2.erode(m.astype(np.uint8), CROSS).astype(bool), 3) & (PM <= 0); st.ground.put(rim, RIMEF[1])
    crack, lab = arcracks()
    if f < 6: c = crack & m & (R < 30 + 26 * f); st.ground.put(c, WHT)
    if f < 4:                                                             # seams run out through the frozen surf, chips spring off
        for nm in ('back', 'front'): getattr(st, nm).a[:] = A_[nm]
        for nm, (A, lab_, P) in arpieces().items():
            c = (lab_ != shift(lab_, 1, 0)) | (lab_ != shift(lab_, 0, 1)); on = A[..., 3] > 0; e2 = np.hypot(_gx - FX, (_gy - FY) / K)
            c &= on & (e2 < 40 + f * 28) & ((lab_ * 7) % 3 != 0); lay = getattr(st, nm); lay.put(c, WHT); lay.put(shift(c, 1, 1) & on & ~c, ICE[1])
        Rr = np.random.default_rng(f)
        for i in range(3 + 2 * f): a = Rr.uniform(0, 6.283); x, y = _W.ground_pt(a, Rr.uniform(70, 112), Rr.uniform(10, 50)); drop(st.debris, x, y, (1.2, .6, 1.8)[i % 3], Rr.uniform(-3, 3), -2)
        st.pool(FX, FY, 110, COLD, .20 + .04 * f); return st
    for nm, (A, lab_, P) in arpieces().items():
        o = []
        for j, x, y, h in P:
            r = np.random.default_rng(700 + j); dx_, dy_ = x - FX, (y + h - FY) / K; d_ = max(1., math.hypot(dx_, dy_))
            o.append((j, x, y, h, f - 4 - r.uniform(0, 1.4), dx_ / d_ * r.uniform(.6, 2.2) + r.uniform(-.5, .5), dy_ / d_ * r.uniform(.6, 2.2) * K, r.uniform(-.2, 1.6)))
        fall(st, getattr(st, nm), A, lab_, o, 1 - smooth(f, 12, 15.5), 1.6, 2.6)
    if f < 10:                                                            # powder where it breaks
        for i in range(10):
            r = np.random.default_rng(90 + i); a = r.uniform(0, 6.283); tt = f - 4; x, y = _W.ground_pt(a, 104 + 2 * tt, 20 - 2 * tt); rr = (5 - .7 * tt) * r.uniform(.6, 1)
            if rr > 1.4: puffs(st.debris, [(x, y, rr, 1.0)], MIST, w=tt / 6, seed=i)
    st.pool(FX, FY, 110, COLD, .22 * clamp(1 - (f - 4) / 6)); return st


def arpatches(st, T, k=1.0):
    """four patches of ice (the game's ice terrain): the frozen swirl, a lilac rime edge, a lit far edge, a dark side toward the viewer; glints"""
    A_, _ = arfrozen(); G = A_['ground']; PM = arpatchmap(); D = cv2.distanceTransform((PM > 0).astype(np.uint8), cv2.DIST_L2, 5)
    m = isl((PM > 0) & (G[..., 3] > 0) & (D > 15 * (1 - k)) if k < 1 else (PM > 0) & (G[..., 3] > 0), 10)
    if not m.any(): return
    g = st.ground.a; g[m] = G[m]; lay = st.ground; rim = m & ~cv2.erode(m.astype(np.uint8), CROSS).astype(bool); lay.put(rim, RIMEF[1]); lay.put(isl(edge(m, 0, -1), 3), ICE[6])
    side = (shift(m, 0, 1) | shift(m, 0, 2)) & ~m; lay.put(side, ICE[1]); lay.put(shift(m, 0, 3) & ~m & ~side, INKI)
    for i, age, life, r in cyc(T, 16, 8, (3, 5), 37):
        p = APATCH[i % 4]; x, y = _W.ground_pt(p[0], p[1]); x += r.uniform(-18, 18) * k; y += r.uniform(-8, 8) * k; s = math.sin(math.pi * age / life)
        if s > .3 and m[int(y), int(x)]: glint(st.residue, x, y, 1 + (s > .8 and i % 3 == 0), WHT if s > .7 else ICE[6])


def area(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AR, FY)
    if phase == 'cast': arcast(st, d, f); return st
    if phase == 'surge': return arsurge(st, f)
    if phase == 'frozen':
        arrestore(st); g = f / AAP['frozen'][0]; st.pool(FX, FY, 110, COLD, .20)
        artwinkle(st, f); armist(st, f); return st
    if phase == 'shatter': return arshatter(st, f)
    if phase == 'patches': arpatches(st, f); return st
    k = 1 - (f + 1) / AAP['patches_end'][0]; arpatches(st, 99, k); return st


def arcast(st, d, f):
    """water and frost run together in her raised hand; on frame 4 she thrusts it down and a gush strikes the ground beside her, at the edge of her island"""
    _W.handwater(st, d, f); hx_, hy_ = d.hand; lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(12)
    for i in range(8):                                                # frost needles spin into the water in her palm
        a, r0, o = R.uniform(0, 6.28), R.uniform(12, 22), R.uniform(-1.2, 1.2); t = (f - o) / 2.4
        if 0 <= t < 1 and f < 4:
            q = r0 * (1 - t) ** 1.3 + 3; e = a + 1.1 * t; x, y = hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .8; l = 2 + 2 * (1 - t)
            lay.line([(x, y), (x + math.cos(e + 1.9) * l, y + math.sin(e + 1.9) * l * .8)], ICE[6] if i % 2 else RIMEF[2], 1)
    if f in (2, 3): glint(lay, hx_ + 1, hy_ - 2, 2, WHT)
    if 4 <= f <= 6:
        x1, y1 = _W.ground_pt(_W.HIT[d.name], _W.HITR); Rr = np.random.default_rng(f)
        for i in range(3): glint(st.debris, x1 + Rr.uniform(-10, 10), y1 - Rr.uniform(2, 14), (2, 1, 1)[i], WHT if i == 0 else ICE[6])


def areameta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AR, 'radius_y_px': round(AR * K)}
    ev = {'cast': [(0, 'anticipation'), (4, 'release')], 'surge': [(0, 'first_contact'), (0, 'damage_pulse'), (3, 'damage_pulse'), (6, 'damage_pulse'), (9, 'damage_pulse'), (9, 'full_reach'), (13, 'frozen_solid')],
          'frozen': [], 'shatter': [(0, 'cracks'), (4, 'shatter')], 'patches': [], 'patches_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'surge': 'frozen', 'frozen': 'shatter', 'shatter': 'patches', 'patches': 'patches_end', 'patches_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AIN}
    if phase == 'cast': m.update(kiana_animation='cast_area', start_together_with_next=['surge at frame 4 (222 ms)'], release_point_offset=[round(a - b) for a, b in zip(_W.ground_pt(_W.HIT[d.name], _W.HITR), (FX, FY))])
    if phase == 'surge': m.update(note='starts on cast frame 4 (222 ms); the foot of the surf runs 24-110 px, 26/52/78/104 px on frames 0/3/6/9 (the game rings at 210/360/510/660 ms); the ice follows from frame 4 and the breakers freeze on frames 11-13', surf_radius_px_per_frame=list(RFRONT), ice_radius_px_per_frame=[min(r, 113) for r in FROST])
    if phase in ('shatter', 'patches', 'patches_end'): m.update(patches=[{'offset_from_feet': [round(math.cos(a) * r), round(math.sin(a) * r * K)], 'radius_x_px': 30, 'radius_y_px': round(26 * K)} for a, r in APATCH], note='four patches of ice where the game puts ice terrain')
    return m


def areatimeline(d):
    t0 = 222; t1 = t0 + AAP['surge'][0] * 50; t2 = t1 + 1200; t3 = t2 + AAP['shatter'][0] * 50; t4 = t3 + 1200
    return {'len': t4 + 1000, 'moments': [100, 222, 322, 422, 522, 672, 822, t1 + 100, t2 + 100, t2 + 400, t3 + 300, t4 + 400], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1100, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'surge', 'at': t0}, {'part': 'frozen', 'at': t1, 'until': t2}, {'part': 'shatter', 'at': t2}, {'part': 'patches', 'at': t3, 'until': t4}, {'part': 'patches_end', 'at': t4}]}
