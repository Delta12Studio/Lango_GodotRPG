"""IEW bow - the Slush Rock arrow (tier 3). While she draws, slush and grit run together on the arrow head into a wet, lumpy snowball, dirty with grit.
On the release a ring of frost jumps off it (clear of her), clods of slush slap off to the sides and a few brown pebbles fly. The arrow flies as a heavy wet clod that rolls over once a loop,
a short train of powder behind it and drops of slush that fall off it. Where it strikes an enemy it SPLATS, there is no crystal: jets of wet snow are thrown up and out in round, heavy clods
(most to his left and behind him on the right) and fall back in lumps; a heap of wet snow balls piles up round his feet, high behind him and on his left, low before him;
brown rocks tumble out of it, a block of ice breaks out of its back, powder snow billows up behind him, and the slush runs out under it all in a dirty, lumpy crust with a raised, broken edge.
The heap sags and glistens, then melts down. The game moves the arrow (260 px/s). Built on the ib_* kit of IE_bow (III_bow's arrow), the wet snow of the accepted IEW (forward)."""
from IE_bow import *
from IE_bow import ib_charge, ib_release, ib_flight, ib_throw, ib_pieces, ib_blow, ib_mist, ib_glints, ib_wall, ib_draw, ib_way, Rime
from III_bow import STREAM
from sim import _gx, _gy, stone
from WWW import Suds, View, CROSS
from IEW import SNOWB, GRITS, ROCKC, ICEC, POW, SLG, INK as WINK

ID, NAME, TIER = 'IEW', 'Slush Rock', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 14, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
VW = View(Dir('E'))                                                      # round the enemy: U to the right, V toward us, Z up, true px
RC = 5.0                                                                 # the clod on the arrow
WHT = (255, 255, 255)


def paint(lay, B, C, cols=SNOWB, dcols=GRITS, rim=WINK, isle=3, melt=0.0, up=-.06, over=False):
    """balls of wet snow (B) and dirty ones (C) melt into one lumpy mass with a dark rim"""
    z = np.zeros((H, W), bool); mB = B.mask(None, 1.5, isle) if B.n else z; mC = C.mask(None, 1.5, isle) if C.n else z
    vis = mC & (C.near >= B.near - .5); on = mB | vis
    if not on.any(): return on
    if (mB & ~vis).any(): B.draw(lay, mB & ~vis, cols, .7, isle + 2, melt=melt, up=up)
    if vis.any(): C.draw(lay, vis, dcols, .7, isle + 2, melt=melt * .6, up=up)
    if rim is not None: lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on & (over | ~lay.on()), rim)
    return on


CLOD = ((.50, .3, .60, 0), (-.15, 2.3, .55, 0), (-.50, 4.1, .52, 0), (.15, 5.3, .46, 1))      # lumps round the ball: along the way, angle round it, size, grit


def clumps(lay, items, rim=WINK, white=False, cols=SNOWB):
    """small round clods drawn by hand, far ones first: a dark rim round them all, then each one shaded (dark below right, lit above left, a white spark); items = [(x, y, r, near, grit)]"""
    for x, y, r, n, g in items: lay.disc(x, y, r + 1.5, r + 1.5, rim)
    for x, y, r, n, g in sorted(items, key=lambda q: q[3]):
        c = (SNOWB[3], SNOWB[4], WHT, WHT, WHT, WHT) if white else GRITS if g else cols
        lay.disc(x, y, r + .4, r + .4, c[2]); lay.disc(x - .2 * r, y - .24 * r, r * .80, r * .80, c[4]); lay.disc(x - .36 * r, y - .44 * r, r * .40, r * .40, c[5])
        if r > 3.0: lay.px(x + .35 * r, y + .55 * r, c[1], 2, 1)


def clod(lay, d, x, y, R, roll=0.0, g=1.0, lp=0, white=False, **k):
    """the wet snowball: a round core with lumps stuck all over it, two of them grey-brown with grit; it rolls round the way"""
    A, P, Q = ib_way(d); I = [(x, y, R, 0.0, 0)]
    for a_, t, s_, gr in CLOD:
        v = A * a_ * R + (math.cos(t + roll) * P + math.sin(t + roll) * Q) * R * .95; I.append((x + v[0], y + v[1], R * s_ * g, float(v[2]), gr and not white))
    clumps(lay, I, TONE[4] if white else WINK, white)


def charge(st, d, f): ib_charge(st, d, f, RC * .95, 12, 3, 31, 0, point=clod, gcols=GRITS, pool=.24)


SLAP = ((-1, 2.4, 3.0, 1), (1, 2.0, 3.4, 0), (-.35, 3.0, 2.4, 0), (.7, 1.6, 2.6, 1))      # clods of slush that slap off on the release: side, speed, size, grit


def release(st, d, f):
    ib_release(st, d, f, .9, 3, 73, ROCKC)
    x, y = burst_at(d.name); F = Fly(d); t = f + 1; I = []
    for i, (sd, v, r0, gr) in enumerate(SLAP):
        p = F.at(7 + v * t * 2.2, sd * (3 + 2.6 * t)); rr = r0 * (1 - t / 8.5)
        if rr > 1.2: I.append((x + p[0], y + p[1] - 3.2 * t + .75 * t * t, rr, float(p[2]), gr))
    clumps(cast_layer(st, d), I)


def drips(st, d, f, x, y):
    """drops of slush that fall off the clod and are left behind, and powder snow that boils up behind it"""
    tr = st.trail; P = []
    for i, age, life, r in cyc(f, N, 5, (3.0, 4.0), 103):
        p = Fly(d).at(-5 - 2 * age, r.uniform(-1, 1) * 3, r.uniform(-1, 1)); fall = 2 + 1.6 * age * age
        if fall > FLY - 4: continue
        X_, Y_ = x - d.dx * STEP * age * .7 + p[0], y - d.dy * STEP * age * .7 + p[1] + fall; c = GRITS if i % 3 == 0 else SNOWB
        tr.px(X_, Y_ - 2, c[4], 1, 2); tr.px(X_ - 1, Y_, c[3], 3, 1); tr.px(X_, Y_ - 1, c[5], 1, 1); tr.px(X_ - 1, Y_ + 1, c[1], 3, 1)
    for i, age, life, r in cyc(f, N, 6, (6, 8), 107):
        k = age / life; p = Fly(d).at(-9 - 3.2 * age, r.uniform(-1, 1) * (1.5 + age), 0); P.append((x - d.dx * STEP * age * .55 + p[0], y - d.dy * STEP * age * .55 + p[1] - 2.2 * age, (2.2 + 4.2 * k) * r.uniform(.85, 1.15), 1.0 if k < .5 else 1.6 - 1.2 * k))
    puffs(tr, P, POW, w=f / N, seed=33, amp=1.3)


def flight(st, d, f, off=(0, 0)):
    ib_flight(st, d, f, off, RC, 22, STREAM, 44, 0, 0, 0, 99, clod, .24, 1.0, (SLG[1], SLG[2], SNOWB[3], SNOWB[4], WHT), POW)
    drips(st, d, f, FX + off[0], FY - FLY + off[1])


# ------------------------------------------------------------------------------------------------ the hit
JETS = ((2.85, 3.9, 6.0, 3.8, 1.0, 0), (-2.55, 3.4, 7.2, 3.4, 1.2, 1), (-1.95, 2.5, 8.4, 3.0, 1.1, 0), (-.75, 3.6, 6.4, 3.4, 1.4, 0), (-.30, 2.4, 5.0, 2.6, 1.8, 1), (2.25, 2.8, 4.2, 2.8, 1.5, 0), (.65, 2.0, 3.2, 2.4, 2.0, 0))      # jets of wet snow: way, speed, up, size, born, grit
Z0 = 11.0


def land(j):
    a, v, vz, r0, b, gr = JETS[j]; t = (vz + math.sqrt(vz * vz + 4 * Z0)) / 2; return t, math.cos(a) * (v * t + 4), math.sin(a) * (v * t + 4)


WET = [hx(c) for c in ('#20273f', '#36436a', '#566890', '#8193b4', '#b0bed3', '#dfe7f0')]      # wet slush: the dark wet underside .. pale grey-blue; white only on the top lumps
WETB = (WET[0], WET[1], WET[3], WET[4], WET[5], WHT)                    # flying clods
UG, VG = np.arange(-50, 51, 1.0), np.arange(-38, 32, .5)                # the ground round him, true px (U to the right, V toward us)
#        U, V, r, height, born. Flat-topped, sagging lumps: a big lopsided mass behind him on his left, smaller ones round him, low ones before him, a thin skin under his feet
HEAP = ((-14, -11, 13, 9.0, 1.0), (-3, -18, 11, 7.0, 1.4), (10, -14, 9, 5.5, 1.8), (-21, 1, 9, 5.0, 1.3), (17, -1, 7, 3.6, 2.0), (-10, 10, 8, 2.4, 1.6), (6, 12, 6, 1.9, 2.2),
        (-27, -7, 6, 3.4, 2.4), (0, 2, 10, 1.5, 1.0), (-12, -12, 5.5, 12.0, 1.5), (3, -16, 4.5, 9.0, 2.0), (-19, -4, 4.0, 7.0, 1.9))
SCAT = ((24, 15, 4.0, 1.4), (-31, 12, 3.5, 1.2), (31, -9, 3.0, 1.3), (-37, -1, 3.5, 1.5), (13, 21, 3.0, 1.1))      # small pancakes of slush on the crust: U, V, r, height
LIGHT = np.array([-.52, -.42, .74]); LIGHT /= np.linalg.norm(LIGHT); HALF = LIGHT + np.array([0, .55, .83]); HALF /= np.linalg.norm(HALF)


@lru_cache(None)
def grain():
    """lumpiness, grit patches, grit specks and a dice for the wet gloss, fixed to the slush (not the screen)"""
    r = np.random.default_rng(193); sh = (len(VG), len(UG)); nz = cv2.GaussianBlur(r.standard_normal(sh).astype(np.float32), (0, 0), sigmaX=2.2, sigmaY=3.6); nz /= nz.std()
    lo = cv2.GaussianBlur(r.standard_normal(sh).astype(np.float32), (0, 0), sigmaX=2.6, sigmaY=4.2); lo /= lo.std()
    return nz, lo > 1.55, r.uniform(size=sh) > .972, r.uniform(size=sh)


def mound(st, items):
    """wet slush as one height field: lumps [(U, V, r, height)] melt into a lopsided mound; drawn row by row from the back (back layer) to the front (front layer):
    lit grey-blue tops, white only on the high lumps, glossy wet sparks, a dark wet wall under every lip and a darker band where it meets the sand, grit in patches and specks"""
    nz, patch, speck, dice = grain(); UU, VV = np.meshgrid(UG, VG); acc = np.zeros(UU.shape, np.float32)
    for U0, V0, r, Hh in items:
        if Hh < .3 or r < 1: continue
        d2 = ((UU - U0) ** 2 + ((VV - V0) * 1.15) ** 2) / (r * r); acc += np.expm1(.8 * Hh * np.clip(1.4 * (1 - d2), 0, 1) ** .5)
    h = np.log1p(acc) / .8; h = h + .45 * nz * np.clip(h / 2, 0, 1); h[h < .35] = 0
    if not (h > 0).any(): return
    hs = cv2.GaussianBlur(h.astype(np.float32), (0, 0), sigmaX=1.0, sigmaY=1.8); gu = np.gradient(hs, axis=1); gv = np.gradient(hs, axis=0) / .5; nn = np.sqrt(gu * gu + gv * gv + 1)
    lam = (-gu * LIGHT[0] - gv * LIGHT[1] + LIGHT[2]) / nn; spec = (-gu * HALF[0] - gv * HALF[1] + HALF[2]) / nn
    T = .16 + .60 * np.clip(lam, 0, 1) + .26 * np.clip((h - 6.0) / 4, 0, 1)
    B = {}
    for side in (0, 1):
        Tb = np.full((H, W), -1.0, np.float32); Mb = np.zeros((H, W), np.uint8)
        for j in np.nonzero((VG >= 0) == bool(side))[0]:
            ok = h[j] > 0
            if not ok.any(): continue
            hr = h[j][ok]; xs = (FX + UG[ok]).astype(int); yg = round(FY + K * VG[j]); yt = np.round(yg - hr).astype(int)
            ys = np.arange(yt.min(), yg + 1)[:, None]; yy, cc = np.nonzero((ys >= yt[None]) & (ys <= yg)); Y = ys[yy, 0]; X = xs[cc]; dp = Y - yt[cc]
            v = np.where(dp >= 2, .07, T[j][ok][cc])
            m = np.where(patch[j][ok][cc], 2, np.where(speck[j][ok][cc] & (dp < 2), 3, np.where((spec[j][ok][cc] > .975) & (dice[j][ok][cc] > .5) & (dp < 1) & (hr[cc] > 2), 4, 1)))
            Tb[Y, X] = v; Mb[Y, X] = m
        B[side] = (Tb, Mb, Tb >= 0)
    both = B[0][2] | B[1][2]; C = WET + [WHT]
    for side, lay in ((0, st.back), (1, st.front)):
        Tb, Mb, on = B[side]
        if not on.any(): continue
        below = np.roll(both if side == 0 else on, -1, 0); bt = on & ~below; Tb[bt] = .02; b2 = on & ~bt & ~np.roll(both if side == 0 else on, -2, 0); Tb[b2] = np.minimum(Tb[b2], .12)      # the dark wet band where it meets the sand
        idx = np.digitize(Tb, (.10, .24, .38, .53, .68, .86))
        for i in range(7): lay.put(on & (Mb != 2) & (idx == i), C[i])
        g = on & (Mb == 2); lay.put(g & (Tb < .3), GRITS[1]); lay.put(g & (Tb >= .3) & (Tb < .55), GRITS[2]); lay.put(g & (Tb >= .55), GRITS[3])
        lay.put(on & (Mb == 3), GRITS[1]); lay.put(on & (Mb == 4), WHT)
        lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on & ~B[1 - side][2] & ~lay.on(), hx('#141827'))


def state(f, sag=0.0, melt=0.0):
    """the lumps at this moment: they grow out of the splash, the clods squash flat where they land, then it all sags lower and spreads"""
    I = []
    for U, V, r, Hh, b in HEAP:
        g = shoot(f - b, 1.08) if f < 40 else 1.0
        if g > 0: I.append((U, V * (1 + .08 * sag), r * (.55 + .45 * min(1, g)) * (1 + .22 * sag + .4 * melt), Hh * g * (1 - .42 * sag) * (1 - melt)))
    for j, (a, v, vz, r0, b, gr) in enumerate(JETS):
        T, lu, lv = land(j)
        if f >= b + T: k = clamp((f - b - T) / 2); I.append((lu, lv, r0 * (1.15 + .85 * k) * (1 + .3 * melt), r0 * (1.0 - .58 * k) * (1 - .3 * sag) * (1 - melt)))
    for i, (U, V, r, Hh) in enumerate(SCAT):
        g = clamp((f - 3 - i * .6) / 2)
        if g > 0: I.append((U, V, r * (1 + .3 * melt), Hh * g * (1 - .3 * sag) * (1 - melt)))
    return I


def snow(st, f, sag=0.0, melt=0.0):
    """the slush mound, and the jets of clods in the air (behind him on the back layer, before him on the front)"""
    mound(st, state(f, sag, melt)); I = {0: [], 1: []}
    for j, (a, v, vz, r0, b, gr) in enumerate(JETS):
        T, lu, lv = land(j); age = f - b
        if age < 0: continue
        for i in range(4):
            t = age - i * .34
            if t <= 0 or t >= T: continue
            q = v * t + 4; Z = Z0 + vz * t - t * t; U, V = math.cos(a) * q, math.sin(a) * q; x, y, n = VW(U, V, Z); I[int(V >= 0)].append((float(x), float(y), r0 * (1 - i / 5) * (1 - .2 * t / T), float(n), gr and i == 0))
    clumps(st.back, I[0], cols=WETB); clumps(st.front, I[1], cols=WETB)


LOBES = ((-6, 0, 25, 12), (15, -4, 16, 8), (-27, 3, 12, 7), (23, 6, 9, 6), (-4, 9, 15, 6), (8, -11, 11, 5))     # a wide, ragged spread of slush


@lru_cache(None)
def crust(): return Rime(181, LOBES, n=2, inner=0, grain=10)


def field(st, reach, gone=0.0, sheen=None):
    """the slush on the ground: a lumpy crust with a raised, broken edge, dirty with grit in a few big patches"""
    on = crust().draw(st.ground, reach, gone, sheen, False, (WET[1], WET[2], WET[3], WET[4], WET[5]))
    gm = on & (wavp(186, _gx / 7, _gy / 4.5, 64, 64) > .45) & (cv2.erode(on.astype(np.uint8), CROSS) > 0)
    st.ground.put(gm, GRITS[3]); st.ground.put(gm & ~np.roll(gm, 1, 0), GRITS[4]); st.ground.put(gm & ~np.roll(gm, -1, 0), GRITS[2])
    sp = on & (wavp(187, _gx / 1.3, _gy / 1.3, 256, 256) > 1.25); st.ground.put(sp, GRITS[1])      # grit specks all through it
    return on


THROW = ((-2.75, 3.4, 3.8, 3.4, 0, 1), (-.35, 3.0, 4.2, 3.0, 0, 1), (2.45, 2.4, 4.6, 2.6, 0, 2))      # brown rocks that tumble out of the splash


def pebble(lay, x, y, s, g, M, i): stone(lay, x, y, s, M, seed=80 + i, cols=ROCKC, flat=.88, long=1.1, faces=9, outline=WINK)


def block(st, f, k=1.0):
    """a block of ice breaks out of the back of the heap, on his left"""
    x, y = VW(-12, -15, 0)[:2]; g = clamp((f - 3) / 3) * k
    if g > .05:
        for j, (L, lean, dx_) in enumerate(((15, -.30, 0), (9, .55, 4))): crystal3(st.back, x + dx_, y - 4, L, (6.0, 4.0)[j], lean, j * .7, .30, 31 + j, ICEC, g, WINK, 5 + j, .45, WHT, .30)


PUFF = ((-2.4, 8, 28, 14, 5, 12, 2, 9), (-1.3, 6, 22, 18, 4, 10, 3, 9), (-.4, 8, 26, 11, 4, 9, 2.5, 8), (2.9, 8, 30, 6, 4, 8, 2, 8), (1.9, 6, 20, 3, 3, 5, 3, 7))      # powder snow: way, from, to, rise, size from, size to, born, life


def powder(st, f):
    P = {0: [], 1: []}
    for a, q0, q1, z1, r0, r1, b, life in PUFF:
        t = (f - b) / life
        if 0 <= t < 1: e = 1 - .72 ** (t * life); q = q0 + (q1 - q0) * e; P[int(math.sin(a) > .3)].append((FX + math.cos(a) * q, FY + math.sin(a) * q * K - z1 * e - 4, (r0 + (r1 - r0) * e) * clamp(1.5 - t) ** .5, clamp(1.35 - t)))
    puffs(st.back, P[0], POW, w=f / 14, seed=51, amp=1.6); puffs(st.front, P[1], POW, w=f / 14, seed=52, amp=1.4)


def impact(st, f):
    """the clod splats: a ragged white blow, jets of wet snow thrown up and out that fall back in lumps, a heap of wet snow round his feet, rocks rolling out, a block of ice, powder, the slush crust"""
    field(st, ((6, 11, 16, 20, 23, 25)[f] if f < 6 else 25 + 13 * clamp((f - 5) / 16)))
    block(st, f); snow(st, f, clamp((f - 8) / 12))
    depth(ib_pieces(st, f, ib_throw(THROW, 66), THROW, piece=pebble) if f >= 1 else [])
    if f == 0: clod(st.impact, Dir('E'), FX - 2, FY - 14, RC * 1.15, 0, 1.0, white=True)
    ib_blow(st, f, .85); powder(st, f)
    st.pool(FX, FY, 44, COLD, (.44, .5, .44, .38, .32, .27, .23, .2, .18, .16, .15, .14, .13, .12, .11, .1, .09, .09, .08, .08, .07, .07)[f])


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = field(st, 38 + 26 * k, clamp((k - .45) / .55), None if end else T / NF)
    block(st, 99, 1 - clamp(k * 1.4)); snow(st, 99, 1.0, k)
    depth(ib_pieces(st, 60, ib_throw(THROW, 66), THROW, clamp((k - .2) / .6), piece=pebble))
    ib_mist(st, T, NF, stop=0 if end else None, k=.6 * (1 - k), n=3, R=(14, 30))
    if not end:
        P = [tuple(map(float, VW(U, V * 1.08, Hh * .58)[:2])) for U, V, r_, Hh, b in HEAP if Hh > 5]; ys, xs = np.nonzero(on[::4, ::4]); ib_glints(st, T, NF, P + list(zip(xs * 4, ys * 4))[:6], 5)
        for i, age, life, r in cyc(T, NF, 3, (5, 6), 117):              # melt water runs off the heap
            U, V, r_, Hh, b = HEAP[int(r.integers(5))]; x, y = VW(U + r_ * .3, V * 1.08 + r_ * .5, 0)[:2]; yy = y - Hh * .45 + 1.1 * age
            if age < life - .5: st.residue.px(x, yy, WET[5]); st.residue.px(x, yy + 1, WET[2])
    st.pool(FX, FY, 40, COLD, .14 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


def wall(st, d, f): ib_wall(st, d, f, 4, 87, ROCKC)
def draw(anim, d, phase, f): return ib_draw(__import__(__name__), anim, d, phase, f, 2 + RC * 1.7)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'splat'), (3, 'heap_up'), (9, 'clods_down')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 46)
    if phase == 'impact': m['tall_px'] = 30; m['blast_radius_px'] = 42
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3000, 2600)
