"""IW - Frost Spray. Tier 2 spray, 86 px. Water and cold thrown in one breath: from her palm a wing of water opens, eight long feathers side by side, arches over the ground and comes down like a claw. Blue and alive near her hand, white with rime toward the tips, and where the tips strike, small crystals grow out of a sheet of frost.
From the original: the wing with its torn feathers, the lilac rime that creeps back from the tips, the moment in which the whole arch stands still as teal ice with icicles under it, the break from her hand outward, the crystals that stay.
The wing is a real surface in the room (how far, how far to the side, how high), so every direction sees another side of it."""
from dirs import *
from sim import crystal3, noise as lumpy
from WWW import Suds, drop, flat, outline, isl, edge, shift, stain, AQ, RIM
from W import zsplat, CROSS
from ILL import glint, line_mask

ID, NAME, TIER = 'IW', 'Frost Spray', 2
N, GO, NR = 12, 3, 16                                                  # one loop = .60 s; the water leaves her hand at frame 3 of the start (150 ms)
PH = {'start': (10, 50, False), 'sustain': (N, 50, True), 'end': (16, [50] * 3 + [70] * 3 + [50] * 10, False), 'interrupt': (11, 50, False), 'residue': (NR, 80, True), 'residue_end': (11, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH = 86.
P_ = lambda *c: [hx(x) for x in c]
RIME = P_('#5a74cc', '#98a8ea', '#c9cbf8', '#e9e6fd', '#ffffff')         # water that has just turned to rime: lilac
ICE = P_('#12406a', '#1d75a2', '#3fadcb', '#7fd8e8', '#c4f3f8', '#f6ffff')      # solid ice: teal, clear
BORN = P_('#7fd8e8', '#c4f3f8', '#e9fbff', '#ffffff', '#ffffff', '#ffffff')      # the moment it freezes
HOAR = P_('#4f95b8', '#83c3d8', '#a9dfea', '#d3f3f7', '#ffffff')           # frost on the ground: rim, sheet, lit sheet, ferns, glints
DK, BLUE = hx('#0c2350'), (40, 130, 225)
ARC = {'N': 3, 'NE': 8, 'NW': 8, 'E': 25, 'W': 25, 'SE': 19, 'SW': 19, 'S': 11}      # how high the wing rises above the straight way, px
OPEN = {'N': .60, 'NE': .46, 'NW': .46, 'E': .62, 'W': .62, 'SE': .58, 'SW': .58, 'S': .66}      # half angle of the fan, radians
HI = {'N': .5, 'S': .9, 'E': 1., 'W': 1., 'NE': .45, 'NW': .45, 'SE': .7, 'SW': .7}      # the far feathers rise higher than the near ones, so seen from the side the wing stands open too
SWEEP = {'N': -.16, 'S': .36, 'NE': .0, 'NW': .0, 'SE': -.12, 'SW': .12}      # the feathers bend to one side on their way
NF = 8


def farside(d): return (1 if d.name == 'S' else -1) if abs(d.ay) < .05 else -float(np.sign(d.ay))      # on which side (of v) the wing stands higher


R0 = np.random.default_rng(5)
LEN = (.84, .95, .90, 1.0, .93, .99, .88, .80); SPL = (.40, .52, .46, .60, .50, .57, .44, .36)
LENS = {'NE': (.64, .97, .74, 1.0, .80, .88, .68, .56), 'NW': (.56, .68, .88, .80, 1.0, .74, .97, .64)}      # seen from behind at a slant the feathers must end at very different lengths, or their tips close into one pointed nose      # where each feather ends and where it tears loose from its neighbour


# ================================================================================================ THE WING
def wing(d, T, op=1.0, thin=1.0):
    """the surface as dense points -> mask, s (0 hand .. 1 tips), c (-1..1 across its feather), i (feather), up (to the light), z (height), gy (ground line under it)"""
    w_ = T / N; s = np.linspace(.0, 1, 210)[:, None]; a = np.linspace(-.999, .999, 8 * 34)[None]; i = np.floor((a + 1) / 2 * NF).astype(int); c = ((a + 1) / 2 * NF - i) * 2 - 1; fi = i.astype(float); ln = np.take(LENS.get(d.name, LEN), i) * (1 + .035 * np.sin(2 * math.pi * w_ + fi * 2.4)); sp = np.take(SPL, i) * ({'NE': .42, 'NW': .42}.get(d.name, .78) if d.away else 1) * (1 + .06 * np.sin(2 * math.pi * w_ * 2 + fi * 1.9)); hw = np.where(s < sp, 1.1, np.clip(1 - (s - sp) / (ln - sp), 0, 1) ** (1.45 if d.name in ('NE', 'NW') else .70) * thin)
    far = farside(d); h = a * far * HI[d.name]; r = s * op; th = a * OPEN[d.name] * (1 + .10 * np.sin(2 * math.pi * (r - w_) + fi) * r) * np.minimum(1, {'S': .06, 'N': .06, 'NE': .16, 'NW': .16}.get(d.name, .30) + 1.15 * r); sw = SWEEP.get(d.name, 0) * (r * r - .55 * r) * 1.6 - (.10 * np.sin(math.pi * np.minimum(1, r * 1.5)) if d.name == 'S' else 0); R = 12 + (90 * (1 - .09 * a * a) - 12) * r; u = R * np.cos(th * (1 - .30 * r)); v = R * np.sin(th * (1 - .22 * r)) + 84 * sw; z = 26 * (1 - r) + {'N': 9, 'NE': 6, 'NW': 6}.get(d.name, 0) * r + {'N': 17, 'NE': 9, 'NW': 9}.get(d.name, 0) * 4 * r * (1 - r) ** 1.3 + ARC[d.name] * 4 * r * (1 - r) * (1 + .55 * h) * (1 + .22 * np.cos(a * 1.5)) + 9 * h * r * (1.1 - r) + (1.2 + 1.2 * r) * np.sin(2 * math.pi * (r * 1.3 - w_) + fi * 1.7) * np.minimum(1, r * 3); z = np.maximum(z, 1.0)
    x, y = d.P(u, v, z); x0, y0 = d.P(12, 0, 26); q_ = {'NE': .55, 'NW': .55, 'N': .3}.get(d.name, 0); k = q_ + (1 - q_) * (1 - r) ** 2; x = x + (d.hand[0] - x0) * k; y = y + (d.hand[1] - y0) * k; gx_, gy_ = np.gradient(x, axis=1), np.gradient(y, axis=1); l = np.hypot(gx_, gy_) + 1e-6; up = -(gx_ * .55 + gy_ * .83) / l * c; gy = d.P(u, v)[1]; near = gy + .55 * z + .8 * np.sqrt(np.clip(1 - c * c, 0, 1)); near = np.where(np.abs(c) > hw, np.nan, near); return mend(zsplat(x, y, near, s, c, fi, up, z, gy))


def mend(M):
    """close the pinholes between two feathers"""
    on, *A = M; h = ~on & ~isl(~on, 11)
    for _ in range(4):
        for sh, ax in ((1, 1), (-1, 1), (1, 0), (-1, 0)):
            q = h & ~on & np.roll(on, sh, ax)
            for a in A: a[q] = np.roll(a, sh, ax)[q]
            on = on | q
    return (on, *A)


def shadow(st, d, M, k=1.):
    on, s, c, i, up, z, gy = M; m = on & (s > .16); Y, X = np.nonzero(m); G = np.zeros((H, W), np.uint8); q = np.rint(gy[m]).astype(int); ok = (q >= 0) & (q < H); G[q[ok], X[ok]] = 1; G = cv2.morphologyEx(G, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); l = st.shadow; l.alpha = .34 * k; l.put(cv2.medianBlur(G, 3) > 0, (14, 9, 26)); l.alpha = 1.


def paintwing(lay, d, M, T, front, white=0.):
    """living water near the hand, rime from `front` (0..1 along the wing) to the tips"""
    on, s, c, i, up, z, gy = M; w_ = T / N; a = wavp(70, c * 1.1 + i * 3, s * 5.0 - w_ * 3, 32, 3); b = wavp(71, c * 2.6 + i * 5, s * 9 - w_ * 6, 32, 6); groove = (np.abs(c) > .80)
    brk = d.name in ('NE', 'NW'); dash = (np.sin(s * 44 + i * 1.7 + c * 1.3 - 2 * math.pi * w_ * 2) > -.15) if brk else True      # seen at a slant, the lights run as short strokes along the strands
    if brk: groove = groove & (s < .62)
    t = .43 + .20 * up + .18 * a + .10 * b + .10 * (1 - np.abs(c)) - .05 * s + white; t = np.where(groove & (b < .6), np.minimum(t, .22), t); t = np.where((up > .45) & (a > .15) & dash, np.maximum(t, .76), t); t = np.where((a + .5 * b > 1.35) & dash, np.maximum(t, .90), t)
    if brk: t = np.where(s > .58, np.maximum(t, .36), t)      # no dark hollow in the front third
    fr = s + .075 * wavp(72, c * 1.4 + i * 4, s * 3 - w_, 32, 1) + .05 * np.sin(i * 2.3 + 2 * math.pi * w_) > front; fr &= on; lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, RIM); flat(lay, on, np.clip(t, .03, .999), AQ, .45, 4, keep=~fr)
    if fr.any(): t2 = .62 + .26 * up + .10 * a + .10 * b - .30 * (np.abs(c) > .78) * (up < .2) + .25 * np.clip((s - .7) * 2, 0, 1); flat(lay, fr, np.clip(t2, .03, .999), RIME, .45, 4); e = fr & (shift(~fr & on, 1, 0) | shift(~fr & on, -1, 0) | shift(~fr & on, 0, 1) | shift(~fr & on, 0, -1)) & dash; lay.put(isl(e, 3), WHT)


WHT = (255, 255, 255)


def spikes(st, lay, d, T, rel, stop, s1=1.):
    """drops and splinters of ice that fly off the tips of the feathers and fall"""
    for j, age, life, r in cyc(T, N, 15, (5, 8), 77, rel, stop):
        k = age / life; i = j % NF; a = (i + .5) / NF * 2 - 1; far = farside(d); s0 = r.uniform(.45, .95) * LEN[i]; th = a * OPEN[d.name] * .85; u = 12 + 78 * s0 + (2.0 + 2 * r.uniform()) * age; v = u * math.sin(th) + 84 * SWEEP.get(d.name, 0) * (s0 * s0 - .55 * s0) * 1.6 + r.uniform(-1.2, 1.2) * age; z = 26 * (1 - s0) + ARC[d.name] * 4 * s0 * (1 - s0) * (1 + .5 * a * far * HI[d.name]) + r.uniform(.5, 3) * age - .42 * age * age
        if z < 0 or u > 96: continue
        x, y = d.P(u, v, z); vx, vy = d.dx * 4, d.dy * 4 * K - 1.5 + .84 * age
        if j % 3: splinter(st.debris, x, y, vx, vy, (4.5, 6.5, 3.5)[j % 3 - 1] * (1 - .3 * k))
        else: drop(st.debris, x, y, (1.3, 1.9, 2.3)[j // 3 % 3], vx, vy)


def splinter(lay, x, y, vx, vy, L):
    l = math.hypot(vx, vy) + 1e-6; ux, uy = vx / l * L / 2, vy / l * L / 2; w = L * .20; q = [(x - ux, y - uy), (x - uy / L * 2 * w, y + ux / L * 2 * w), (x + ux, y + uy), (x + uy / L * 2 * w, y - ux / L * 2 * w)]; t = Lay(); t.poly(q, RIME[3]); m = t.on(); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, RIME[0]); lay.put(m, RIME[3]); lay.line([(x - ux * .6, y - uy * .6), (x + ux * .6, y + uy * .6)], WHT, 1)


# ================================================================================================ THE CRYSTALS AND THE FROST
#   u, v, length, half width, lean (radians, + = right on the screen in view of v), grows out at frame ..
GEMS = ((76, -4, 27, 5.6, .10, 0), (83, 17, 21, 4.8, .34, .9), (70, -24, 19, 4.6, -.36, 1.5), (88, -15, 15, 4.0, -.16, 2.2), (66, 12, 12, 3.6, .22, 1.8), (81, 33, 12, 3.6, .55, 2.6), (79, -37, 10, 3.2, -.60, 3.0), (60, -9, 8, 2.9, -.20, 2.8), (92, 5, 11, 3.4, .12, 3.2))


def pop(t, over=1.16, dur=2.0):
    if t <= 0: return 0
    u = t / dur; return over * eout(min(1, u), 2.2) if u <= 1 else max(1.0, over - (over - 1) * (u - 1) * 1.6)


def spots(d):
    """the crystals on the ground, sorted from far to near: (x, y, length, half width, lean, number)"""
    out = []
    for j, (u, v, L, w, le, t) in enumerate(GEMS):
        x, y = d.P(u - (6 if d.near else 0), v); x1 = d.P(u, 0)[0]; lean = .50 * (x - x1) / 34 + .20 * d.dx + .08 * math.sin(j * 2.1); out.append((x, y, L, w, lean, j))
    return sorted(out, key=lambda q: q[1])


def gems(st, d, g, e=lambda j: 0, part='all'):
    mid = d.P(74)[1]
    for x, y, L, w, lean, j in spots(d):
        k = g(j)
        if k < .1 or (part == 'back' and y > mid) or (part == 'front' and y <= mid): continue
        st.shade(x + 1, y, (w * 1.7) * min(1, k), w * .8 * min(1, k)); lay = st.back if d.away else st.front; crystal3(lay, x, y, L * 1.16, w * .92, lean, j * .7, .26, 40 + j, BORN if e(j) else ICE, k, DK if not e(j) else ICE[1], 5 if j else 6, .42, WHT, .30)


@lru_cache(None)
def sheet(name):
    """the frozen ground as a map: s = how deep inside the sheet every pixel lies (px), n = lumps, F, F2 = feathers of hoarfrost"""
    d = Dir(name); U, V = d.field(); n = lumpy(58, 20, 3); n2 = lumpy(61, 8, 2); q = np.hypot((U - 75) / 25, V / 37); s = np.minimum((1 - q) * 27 + 7 * n + 2.4 * n2, (U - 34) * .9); F = np.zeros((H, W), bool); F2 = F.copy(); r = np.random.default_rng(17)
    for i in range(26):
        u, v = 75 + r.uniform(-22, 20), r.uniform(-32, 32); a = math.atan2(v, 60) + r.uniform(-.5, .5); L = r.uniform(8, 17); c, q = math.cos(a), math.sin(a); g = lambda t, w: d.P(u + c * t - q * w, v + q * t + c * w); M = line_mask([g(0, 0), g(L, 0)], 1)
        for t in np.arange(3, L - 1, 3.6): b = (L - t) * .42; M |= line_mask([g(t, 0), g(t + b * .8, b)], 1) | line_mask([g(t, 0), g(t + b * .8, -b)], 1)
        (F if i % 3 else F2)[M] = True
    return s, n, n2, F, F2


def frost(st, d, g, T=0., n_=NR, dry=0.):
    """the sheet of frost under the crystals. g = grown 0..1, dry = it breaks into patches and dries up from the rim 0..1"""
    s, n, n2, F, F2 = sheet(d.name); U, V = d.field()
    if g < 1: s = np.minimum(s, 46 * g - np.hypot(U - 75, V * .8) + 5 * n)
    if dry: s = s - 20 * dry ** 1.4; s = np.where(n * .5 + .18 * n2 + .55 > dry * 1.55 - .42, s, -9)
    on = cv2.morphologyEx((s > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    if not on.any(): return
    lay = st.ground; rim = on & ~cv2.erode(on.astype(np.uint8), CROSS).astype(bool); sheen = np.sin((U * .9 + V * .35) / 70 * 2 * math.pi - 2 * math.pi * T / n_ + .8 * n); hi = on & (s > 4) & (n2 * .55 + n * .5 + .62 * sheen > .45); lay.alpha = .88 * (1 - .5 * dry); lay.put(on, HOAR[1]); lay.put(hi, HOAR[2]); lay.put(F & on & (s > 2), HOAR[2]); lay.put((F2 | (F & hi)) & on & (s > 2), HOAR[3]); lay.put(rim, HOAR[0]); top = rim & np.roll(on, -1, 0) & ~np.roll(on, 1, 0); lay.put(np.roll(top, 1, 0) & on, HOAR[3]); lay.alpha = 1.


def sparkle(st, d, T, n_, stop=None):
    for j, age, life, r in cyc(T, n_, 6, (4, 5), 93, None, stop):
        x, y, L, w, lean, i = spots(d)[j % 6]; h = L * r.uniform(.3, .8); glint(st.front, x + math.sin(lean) * h + r.uniform(-2, 2), y - h * .9, 3.4 * math.sin(math.pi * age / life))


# ================================================================================================ THE ICE: the wing stands still, cracks, breaks
@lru_cache(None)
def frozen(name):
    """the wing in the pose of loop frame 0, cut into plates. -> maps of wing(), plate number per pixel, how close to a crack, the plates [(number, x, y, height, s)]"""
    d = Dir(name); M = wing(d, 0); on, s, c, i, up, z, gy = M; r = np.random.default_rng(31); S = []
    for k in range(0, NF, 2):                                         # broad plates where the feathers still hang together, one row per feather farther out
        q = r.uniform(.03, .12)
        while q < .50: S.append((q * 84, (k + 1 + r.uniform(-.45, .45)) * 9.5)); q += r.uniform(.12, .20)
    for k in range(NF):
        q = r.uniform(.54, .66)
        while q < LEN[k]: S.append((q * 84, (k + .5) * 9.5)); q += r.uniform(.12, .22)
    S = np.float32(S); Y, X = np.nonzero(on); p = np.stack([s[on] * 84, (i[on] + .5 + c[on] / 2) * 9.5 * (.25 + .75 * np.minimum(1, s[on] * 2.2))], 1); S[:, 1] *= .25 + .75 * np.minimum(1, S[:, 0] / 84 * 2.2); D = np.hypot(p[:, None, 0] - S[None, :, 0], p[:, None, 1] - S[None, :, 1]); o = np.partition(D, 1, 1); lab = np.full((H, W), -1, int); lab[Y, X] = D.argmin(1); gap = np.full((H, W), 99., np.float32); gap[Y, X] = o[:, 1] - o[:, 0]; L = []
    for j in range(len(S)):
        m = lab == j
        if m.sum() < 6: continue
        yy, xx = np.nonzero(m); L.append((j, xx.mean(), yy.mean(), float(z[m].mean()), float(s[m].mean())))
    return M, lab, gap, L


@lru_cache(None)
def hanging(name):
    """where icicles hang: (x, y, length, height above the ground)"""
    M = frozen(name)[0]; on, s, c, i, up, z, gy = M; e = on & ~shift(on, 0, -1) & (s > (.42 if Dir(name).away else .14)) & (s < .90) & (z > 9); Y, X = np.nonzero(e); r = np.random.default_rng(8); o = r.permutation(len(X)); L = []
    for k in o:
        x, y = int(X[k]), int(Y[k])
        if all(abs(x - q[0]) > 4 or abs(y - q[1]) > 9 for q in L) and not on[y + 3:y + 9, x].any(): L.append((x, y, min(r.uniform(4, 10.5), z[y, x] * .8), float(z[y, x])))
        if len(L) > 13: break
    return L


def icicle(lay, x, y, L):
    if L < 2: return
    w = 1.1 + L * .17; t = Lay(); t.poly([(x - w, y), (x + w, y), (x + .2, y + L)], ICE[4]); m = t.on(); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), DK); lay.put(m, ICE[4]); lay.put(m & (_gx > x + .3), ICE[2]); lay.put(m & (_gx < x - w * .4), ICE[5])


@lru_cache(None)
def icy(name, crack):
    """the frozen wing, painted: plates of clear ice, each with its own tone, lit upper left rims, cracks. crack = 0..2"""
    M, lab, gap, L = frozen(name); on, s, c, i, up, z, gy = M; r = np.random.default_rng(3); tone = r.uniform(-.24, .26, 400)[np.maximum(lab, 0)]; lay = Lay(); t = np.clip(.60 + tone + .16 * up - .10 * (np.abs(c) > .8), .05, .999); flat(lay, on, t, ICE, 0, 3); same = lambda dx, dy: shift(lab, dx, dy) == lab; lit_ = on & (~same(1, 0) | ~same(0, 1)) & (tone > -.08); lay.put(isl(lit_, 3), ICE[5]); dk = on & (~same(-1, 0) | ~same(0, -1)) & ~lit_; lay.put(dk & (tone < .10), ICE[1])
    if crack: cr = on & (gap < (1.0, 2.0)[crack - 1]); lay.put(isl(cr, 2 if crack == 1 else 1), DK if crack > 1 else ICE[0])
    return lay.a.copy()


def standing(st, lay, d, front, T, crack=0, drip=0.):
    """ice from the tips back to `front`; before it the rime, then the water"""
    M, lab, gap, L = frozen(d.name); on, s, c, i, up, z, gy = M; shadow(st, d, M)
    for x, y, l, h in hanging(d.name): icicle(lay, x, y, l * drip)
    paintwing(lay, d, M, T, front - .22) if front > .02 else lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, DK); A = icy(d.name, crack); m = on & (s + .05 * wavp(72, c * 1.4 + i * 4, s * 3, 32, 1) > front); lay.a[m] = A[m]
    if .02 < front < .95: e = m & (np.abs(s - front) < .05); lay.put(isl(e, 4), WHT)


def fall(st, lay, A, lab, P, gone=1., k0=.8, g=2.3):
    """plates of broken ice, each for itself: it falls, turns, strikes the ground, lies flat and melts. A = the painted ice, lab = plate number per pixel, P = [(number, x, y, height, frames since it came loose, speed x, y, up)]"""
    out = []
    for j, x, y, h, k, vx, vy, vz, *cr in P:
        r = np.random.default_rng(900 + j); w = r.uniform(-.30, .30); T_ = (vz + math.sqrt(vz * vz + 2 * g * max(1, h))) / g; f = min(max(0, k), T_); z = h + vz * f - .5 * g * f * f; l = max(0, k - T_); out.append((y + h + vy * f, x + vx * f, max(0, z), w * f, min(gone, 1 - clamp((l - k0) / (1.6 + 1.6 * r.uniform())), 1 - (cr[0] * max(0, k) if cr else 0)), min(1, l), j, x, y, k <= 0 or bool(cr and cr[0] > .2)))
    for Y, X, z, a, q, fl, j, cx, cy, whole in sorted(out, key=lambda p: p[0]):
        if q < .25: continue
        ys, xs = np.nonzero(lab == j); R = int(np.hypot(xs - cx, ys - cy).max()) + 2; y1 = Y - z; gx, gy = np.meshgrid(np.arange(int(X) - R, int(X) + R + 1), np.arange(int(y1) - R, int(y1) + R + 1)); ux, uy = (gx - X) / q, (gy - y1) / q / (1 - .38 * fl); ca, sa = math.cos(a), math.sin(a); sx, sy = np.rint(cx + ca * ux + sa * uy).astype(int), np.rint(cy - sa * ux + ca * uy).astype(int); ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H) & (gx >= 0) & (gx < W) & (gy >= 0) & (gy < H); m = np.zeros((H, W), bool); C = np.zeros((H, W, 3), np.uint8); sx, sy, gx, gy = sx[ok], sy[ok], gx[ok], gy[ok]; hit = lab[sy, sx] == j; m[gy[hit], gx[hit]] = True; C[gy[hit], gx[hit]] = A[sy[hit], sx[hit], :3]; m = isl(m, 5)
        if m.sum() < 5: continue
        if not whole: st.shade(X, Y + 1, R * .62 * q, R * .24 * q)
        lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, DK); lay.put(m, C[m])


def breaking(st, lay, d, t, gone=1.):
    """the wing breaks from her hand outward. t = frames since the first crack gave way"""
    M, lab, gap, L = frozen(d.name); P = []
    for j, x, y, h, s in L: r = np.random.default_rng(700 + j); P.append((j, x, y, h, t - 2.2 * s - r.uniform(0, .5), d.dx * r.uniform(.2, 2.2) + r.uniform(-1.1, 1.1), (d.dy * r.uniform(.2, 2.0) + r.uniform(-.8, .8)) * K, r.uniform(-.2, 1.6), (.34 if s < .40 else .12 if s < .55 else 0) if d.away else 0))      # facing away, what breaks near her hand crumbles to nothing in the air instead of raining on her
    for x, y, l, h in hanging(d.name):
        q = t * t * 1.2 - 1
        if q < h - l * .5: icicle(lay, x, y + max(0, q), l)
    fall(st, lay, icy(d.name, 1), lab, P, gone)


@lru_cache(None)
def cut(name):
    """every crystal on the ground, painted alone and cut into plates: {number: (picture, plate number per pixel, [(plate, x, y, height)])}"""
    d = Dir(name); D = {}
    for x, y, L, w, lean, j in spots(d):
        lay = Lay(); crystal3(lay, x, y, L * 1.16, w * .92, lean, j * .7, .26, 40 + j, ICE, 1, DK, 5 if j else 6, .42, WHT, .30); on = lay.on() & (lay.a[..., :3] != np.uint8(DK)).any(-1); r = np.random.default_rng(60 + j); Y, X = np.nonzero(on); n = 2 + (L > 11) + (L > 17) + (L > 24); q = (np.arange(n) + .5) / n; h = y - Y.min(); S = np.stack([x + math.sin(lean) * h * q + r.uniform(-1, 1, n) * w * .6, y - h * q + r.uniform(-1, 1, n)], 1); N_ = np.hypot(X[:, None] - S[None, :, 0], (Y[:, None] - S[None, :, 1] + (X[:, None] - x) * r.uniform(-.6, .6, n)[None]) * 1.2).argmin(1); lab = np.full((H, W), -1, int); lab[Y, X] = j * 10 + N_; D[j] = (lay.a.copy(), lab, [(j * 10 + k, X[N_ == k].mean(), Y[N_ == k].mean(), max(1., y - Y[N_ == k].mean() - 1)) for k in range(n) if (N_ == k).sum() > 5], lean)
    return D


# ================================================================================================ THE PARTS
def gather(st, d, f):
    """frames 0-2: water swings round her hand and turns cold, rime closes over it"""
    lay = st.cast_back if d.name == 'N' else st.cast; x, y = d.hand_at(f); R = np.random.default_rng(19); out = math.atan2(y - FY + 24, x - FX)
    for i in range(11):
        a, r0, o = out + R.uniform(-1.6, 1.3), R.uniform(15, 29), R.uniform(-1.6, 1.4); t = (f - o) / 2.6
        if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 5; e = a + .9 * t; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85; vx, vy = -math.cos(e + .5) * 4, -math.sin(e + .5) * 4; splinter(lay, X, Y, vx, vy, (4, 5.5, 3.5)[i % 3]) if i % 3 else drop(lay, X, Y, (1.3, 1.9)[i % 2], vx, vy)
    R_ = (4.4, 6.6, 6.4)[f]; X, Y = _gx - x, _gy - y; D = np.hypot(X, Y); A = np.arctan2(Y, X); m = isl(D < R_ * (1 + (.22, .24, .30)[f] * (np.sin(3 * A + D * .3 - f * 2) if f < 2 else np.abs(np.sin(2.5 * A + f)) ** 3)), 6); t = (.46, .50, .64)[f] + .28 * (-X * .6 - Y * .8) / R_ + .22 * np.sin(2 * A + D * .9 - f * 2.0); flat(lay, m, np.clip(t, .06, .999), (AQ, AQ, RIME)[f], .4, 3); outline(lay, m, (RIM, RIM, RIME[0])[f]); st.pool(FX + d.dx * 14, FY + d.dy * 14, 18 + 4 * f, BLUE, .12 + .05 * f)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand_at(f) if phase == 'start' else d.hand); st.mark('impact_center', *d.P(75)); st.mark('max_reach', *d.P(REACH))
    if phase == 'residue': frost(st, d, 1, f); gems(st, d, lambda j: 1); sparkle(st, d, f, NR); st.pool(*d.P(75), 40, BLUE, .12); return st
    if phase == 'residue_end': return melt(st, d, f)
    if phase == 'start' and f < GO: gather(st, d, f); return st
    lay = st.back if d.away else st.front; px, py = d.P(75)
    if phase in ('start', 'sustain'):
        T = f - 10 if phase == 'start' else f; op = (.34, .72, .96, 1, 1, 1, 1)[f - 3] if phase == 'start' else 1; g = (lambda j: pop(f - 5.0 - GEMS[j][5] * .55)) if phase == 'start' else (lambda j: 1); M = wing(d, T, op); rime = (9, 9, .80, .70, .64, .60, .58)[f - 3] if phase == 'start' else .58
        frost(st, d, {5: .35, 6: .6, 7: .8, 8: .95}.get(f, 1) if phase == 'start' else 1, T, N) if phase == 'sustain' or f >= 5 else None; shadow(st, d, M); hot = (lambda j: f - 5.0 - GEMS[j][5] * .55 < 1.3) if phase == 'start' else (lambda j: 0); gems(st, d, g, hot, 'all' if d.away else 'back'); paintwing(lay, d, M, T, rime, .12 if phase == 'start' and f == 3 else 0)
        if not d.away: gems(st, d, g, hot, 'front')
        spikes(st, lay, d, T, -6 if phase == 'start' else None, None); st.pool(*((px, py) if op > .9 else d.P(60 * op)), 50 if op > .9 else 34, BLUE, .20)
        if phase == 'sustain': sparkle(st, d, T, N)
        return st
    frost(st, d, 1, 0); gems(st, d, lambda j: 1, part='all' if d.away else 'back'); t = {'end': f - 7, 'interrupt': f - 2}[phase]
    if phase == 'end' and f < 7: standing(st, lay, d, (.50, .26, .0, 0, 0, 0, 0)[f], f, (0, 0, 0, 0, 0, 1, 2)[f], (.15, .4, .75, 1, 1, 1, 1)[f])
    elif phase == 'interrupt' and f < 2: standing(st, lay, d, (.30, 0)[f], f, (0, 2)[f], (.3, .7)[f])
    else: breaking(st, lay, d, t + 1.3, clamp(({'end': 15.7, 'interrupt': 10.7}[phase] - f) / 3.2))
    if not d.away: gems(st, d, lambda j: 1, part='front')
    spikes(st, lay, d, f, None, 0) if f < 3 else None; st.pool(px, py, 50, BLUE, max(.12, .20 - .01 * f)); return st


def melt(st, d, f):
    """the crystals crack one after another and fall apart into plates that melt; the frost dries up from its rim"""
    frost(st, d, 1, f, NR, (f + .6) / 11.0); T0 = lambda j: .6 + (j * 5 % 9) * .42; C = cut(d.name)
    for x, y, L, w, lean, j in spots(d):
        A, lab, P, _ = C[j]; k = f - T0(j); lay = st.back if d.away else st.front
        if k < 0: st.shade(x + 1, y, w * 1.7, w * .8)
        fall(st, lay, A, lab, [(n, px, py, h, k - .25 * q, (1 if (n + j) % 2 else -1) * (.4 + .5 * q) + 3 * lean, .5 * ((n * 7) % 3 - 1), .5 * q) for q, (n, px, py, h) in enumerate(P)], clamp((10.4 - f) / 2.4), .6, 2.0)
    if f < 6: st.pool(*d.P(75), 40, BLUE, .12 * (1 - f / 6))
    return st


def draw(anim, d, phase, f): return iwa_area(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return iwa_meta(d, phase)
    ev = {'start': [(3, 'release'), (5, 'first_contact'), (6, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (6, 'damage_pulse')], 'end': [(0, 'emission_stops'), (2, 'frozen_solid'), (7, 'ice_breaks'), (15, 'wing_gone')], 'interrupt': [(0, 'emission_stops'), (2, 'ice_breaks'), (10, 'wing_gone')], 'residue': [], 'residue_end': [(1, 'crystals_break'), (10, 'ground_clear')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': 40, 'angle_degrees': 56}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]}


VIEW = {'forward': ((230, 216), lambda dn: (round(115 - DIRS[dn][0] * 54), round(126 - DIRS[dn][1] * (42 if DIRS[dn][1] > 0 else 56))))}


def timeline(anim, d):
    if anim == 'area': return iwa_timeline(d)
    return {'len': 3400, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1050, 'idle')], 'moments': [110, 160, 210, 260, 400, 800, 1100, 1300, 1500, 2100], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 500, 'until': 1100}, {'part': 'end', 'at': 1100}, {'part': 'residue', 'at': 1960, 'until': 2600}, {'part': 'residue_end', 'at': 2600}]}


# ================================================================================================ AREA
# Frost Spray round her: water swings into her one hand and whips down beside her; from the edge of her clear zone a crown of water feathers bursts up
# and surges outward (the game's two rings: 33 px at 100 ms, 66 px at 250 ms), thrown outward like claws, a pool of dark water behind it.
# Lilac rime creeps down from the tips, the crown stands still as clear teal ice, the pool freezes from the rim inward, small crystals shoot up round the rim.
# It stands, cracks, and breaks into plates that fall outward; a ring of hoarfrost and the crystals stay a moment and melt.
import WWW as _W
from III import MIST, puffs
from WWW import FOAM
IWA_R, IWA_IN = 66, 18                                                 # the game's radius for tier 2, her clear island
IWA_P = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'surge': (14, 50, False, 'any'), 'stand': (8, 80, True, 'any'), 'break': (13, [50] * 10 + [70] * 3, False, 'any'), 'thaw': (10, 70, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': IWA_P, 'kind': 'frost_crown_ring', 'body': 'cast_hold'}
VIEW['area'] = ((230, 176), lambda dn: (115, 104))
IWA_FRONT = (27, 38, 50, 61, 66, 67, 67, 67, 67, 67, 67, 67, 67, 67)     # where the crown stands (true px), surge frames from 100 ms: 33 px near 100 ms, 66 px at 250 ms
IWA_UP = (.42, .62, .82, .98, 1.08, 1.06, 1.02, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0)      # how high the feathers are thrown
IWA_RIME = (0, 0, 0, 0, .06, .16, .32, .52, .74, .95, 1, 1, 1, 1)        # how far the rime has crept down from the tips
IWA_GEMS = ((.30, 74, 12, 3.2), (.95, 72, 9, 2.8), (1.30, 75, 14, 3.4), (1.95, 73, 10, 3.0), (2.55, 74, 13, 3.2), (3.05, 72, 9, 2.8), (-2.75, 75, 12, 3.2), (-2.15, 73, 9, 2.6), (-.95, 73, 10, 2.8), (-.38, 75, 13, 3.2), (.62, 76, 8, 2.6))      # angle, distance, length, half width


@lru_cache(None)
def iwa_blades():
    """the feathers of the crown: angle, height, half width, how far they are thrown outward, how they curl; low in front of her and right behind her"""
    r = np.random.default_rng(41); B = []
    for i in range(26):
        a = 2 * math.pi * (i + r.uniform(-.22, .22)) / 26 + .05; h = (40, 24, 33, 19, 37, 27, 22, 35, 29)[i % 9] * r.uniform(.9, 1.1)
        j_ = r.uniform(.62, 1.25); h *= j_
        if math.sin(a) > 0: h *= 1 - .55 * math.sin(a)
        if abs(math.atan2(math.sin(a), math.cos(a)) + math.pi / 2) < .55: h *= .35
        B.append(dict(i=i, a=a, h=h, w=(3.5 + h * .20) * (1 + .5 * max(0, math.sin(a))) * (1.25 - .25 * j_), lean=r.uniform(.28, .50), curl=r.uniform(-.18, .18), dr=r.uniform(-2, 2)))
    return sorted(B, key=lambda b: math.sin(b['a']))


def iwa_keep():
    """her silhouette and 6 px round it"""
    w = np.where(_gy < FY - 46, 14, 18); return (np.abs(_gx - FX) <= w) & (_gy >= FY - 60) & (_gy <= FY + 7)


def iwa_blade(b, Rf, up):
    """one feather standing on the ring at Rf: -> on, along (0 foot .. 1 tip), across (+1 lit left edge .. -1 right edge), foot"""
    a = b['a']; x0, y0 = _W.ground_pt(a, Rf + b['dr']); h = b['h'] * up
    if h < 1.5: return None
    ox, oy, tx, ty = math.cos(a), math.sin(a) * K, -math.sin(a), math.cos(a) * K; side = .62 + .38 * abs(math.sin(a)); S = np.linspace(0, 1, 28)
    X = x0 + ox * b['lean'] * h * S ** 1.6 + tx * b['curl'] * h * S * S; Y = y0 - h * S + oy * b['lean'] * h * S ** 1.6 + ty * b['curl'] * h * S * S; Wd = b['w'] * side * (1 - S) ** .85 + .35
    dX, dY = np.gradient(X), np.gradient(Y); L = np.hypot(dX, dY) + 1e-6; nx, ny = dY / L, -dX / L
    poly = np.concatenate([np.stack([X + nx * Wd, Y + ny * Wd], 1), np.stack([X - nx * Wd, Y - ny * Wd], 1)[::-1]]); x_0, y_0 = int(poly[:, 0].min()) - 2, int(poly[:, 1].min()) - 2
    m = np.zeros((int(poly[:, 1].max()) + 3 - y_0, int(poly[:, 0].max()) + 3 - x_0), np.uint8); cv2.fillPoly(m, [np.round(poly - [x_0, y_0]).astype(np.int32)], 1); ys, xs = np.nonzero(m); px, py = xs + x_0, ys + y_0
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H); px, py = px[ok], py[ok]; k = ((px[:, None] - X[None]) ** 2 + (py[:, None] - Y[None]) ** 2).argmin(1)
    on = np.zeros((H, W), bool); s = np.zeros((H, W), np.float32); c = np.zeros((H, W), np.float32); on[py, px] = True; s[py, px] = S[k]; c[py, px] = np.clip(((px - X[k]) * nx[k] + (py - Y[k]) * ny[k]) / Wd[k], -1, 1)
    k_ = iwa_keep(); on2 = on & ~k_
    if (on & k_).any(): on2 = cv2.morphologyEx(on2.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)      # no thin slivers beside her
    return on2, s, c, x0, y0, h


def iwa_paint(lay, b, G, state, T=0.0, rime=0.0, glare=None):
    """one feather: living water with rime from the tips (state 'water'), the white flash as it freezes ('born'), clear teal ice with frosted tips ('ice')"""
    on, s, c, x0, y0, h = G; i = b['i']
    if not on.any(): return
    lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, RIM if state == 'water' else DK)
    if state == 'water':
        n1 = wavp(90, c * 1.3 + i * 3.1, s * 4 - T * .45, 32, 4); fr = on & (s + .07 * wavp(92, c * 1.4 + i * 4, s * 3, 32, 3) > 1 - rime) if rime > 0 else np.zeros_like(on)
        flat(lay, on, np.clip(.40 + .28 * c + .14 * n1 + .10 * s, .03, .999), AQ, .45, 3, keep=~fr)
        lay.put(on & ~fr & (np.abs(wavp(91, c * 2 + i * 5, s * 7 - T * .9, 32, 7)) < .07) & (c > -.3), AQ[6]); lay.put(on & ~fr & (s > .82 + .08 * n1), FOAM[2]); lay.put(on & ~fr & (s > .93), WHT)
        if fr.any(): flat(lay, fr, np.clip(.60 + .26 * c + .25 * (s - .7), .03, .999), RIME, .45, 3); e = fr & (shift(~fr & on, 1, 0) | shift(~fr & on, -1, 0) | shift(~fr & on, 0, 1) | shift(~fr & on, 0, -1)); lay.put(isl(e, 3), WHT)
        return
    if state == 'born': flat(lay, on, np.clip(.50 + .30 * c + .15 * s, .03, .999), BORN, .3, 3); return
    n = wavp(93, c + i * 3, s * 2.5, 32, 3); flat(lay, on, np.clip(.50 + .26 * c + .10 * s + .08 * n, .03, .999), ICE, 0, 3)
    lay.put(on & (np.abs(c - .05) < .14) & (s < .88), ICE[4]); lay.put(on & ~shift(on, 1, 0), ICE[5]); lay.put(on & ~shift(on, -1, 0) & (s < .8), ICE[1])
    tip = on & (s > .76 + .06 * n); lay.put(tip, RIME[3]); lay.put(tip & ((s > .92) | ~shift(on, 0, 1)), WHT)
    if glare is not None: lay.put(on & (np.abs(s - glare + .25 * c) < .045), WHT)


def iwa_spray(lay, b, G, T, k=1.0):
    """drops thrown off the tip of a feather, outward"""
    on, s, c, x0, y0, h = G; a = b['a']; tx_, ty_ = x0 + math.cos(a) * b['lean'] * h, y0 - h + math.sin(a) * K * b['lean'] * h
    for j in range(2):
        e = ((T * .45 + j * .5 + b['i'] * .29) % 1); vx, vy = math.cos(a) * 3.2, math.sin(a) * K * 3.2 - 2.4 + 4.5 * e
        if k > .2: drop(lay, tx_ + math.cos(a) * 9 * e + (j - .5) * 2, ty_ + math.sin(a) * K * 9 * e - 5 * e + 9 * e * e, (1.5, 1.0)[j] * k, vx, vy)


@lru_cache(None)
def iwa_polar():
    u = (_gx - FX).astype(np.float32); v = ((_gy - FY) / K).astype(np.float32); R = np.hypot(u, v); return R, np.arctan2(v, u), lumpy(58, 20, 3), lumpy(61, 8, 2)


def iwa_pool(st, Rf, T, ice=99.0, n_=None):
    """the pool behind the crown: dark water whirling outward, foam at the feathers' feet and round her island; from `ice` outward it is frozen into teal ice"""
    R, A, n, n2 = iwa_polar(); on = (R > IWA_IN + 1.5 * n) & (R < Rf - 2 + 2 * n)
    if not on.any(): return on
    lay = st.ground; fz = on & (R + 3 * n > ice); wt = on & ~fz
    if wt.any():
        sw = wavp(95, (A / (2 * math.pi) + R / 260) * 32, R / 6 - T * .6, 32, 32); flat(lay, wt, np.clip(.24 + .16 * sw + .16 * (R / 66) + .06 * n2, .03, .999), AQ, .5, 6)
        lay.put(wt & (np.abs(wavp(96, (A / (2 * math.pi) + R / 200) * 48, R / 9 - T * .5, 48, 32)) < .06), AQ[4]); lay.put(wt & (R > Rf - 7 + 2 * n2), FOAM[1]); lay.put(wt & (R > Rf - 4 + 2 * n2), FOAM[2]); lay.put(wt & (R < IWA_IN + 4 + 1.5 * n), FOAM[2])
    if fz.any():
        sheen = 0 if n_ is None else .14 * np.sin(R / 30 * 2 * math.pi - 2 * math.pi * T / n_ + .8 * n); flat(lay, fz, np.clip(.46 + .20 * n + .10 * n2 + sheen, .03, .999), ICE, 0, 5)
        lay.put(fz & (R < IWA_IN + 3 + 1.5 * n), ICE[5]); lay.put(fz & (R > Rf - 5 + 2 * n2), RIME[3]); lay.put(fz & (R > Rf - 3 + 2 * n2), WHT)
        if ice > IWA_IN + 2: lay.put(fz & (R + 3 * n < ice + 2.5), BORN[2])
    return on


def iwa_gems(st, g, back):
    """small crystals round the rim, just outside the crown"""
    for j, (a, u, L, w) in enumerate(IWA_GEMS):
        if (math.sin(a) < 0) != back or g(j) < .1: continue
        x, y = _W.ground_pt(a, u); st.shade(x + 1, y, w * 1.7 * min(1, g(j)), w * .7 * min(1, g(j))); crystal3(st.at(y), x, y, L, w, .45 * math.cos(a) + .1 * math.sin(j * 2.1), j * .7, .26, 40 + j, ICE, g(j), DK, 5 if j % 3 else 6, .42, WHT, .30)


def iwa_foot(st, Rf, back, k=1.0, cols=FOAM, T=0.0):
    """foam (or snow) where the feathers stand on the ground"""
    P = []
    for j in range(30):
        a = 2 * math.pi * (j + .5) / 30
        if (math.sin(a) < 0) != back: continue
        x, y = _W.ground_pt(a, Rf + 1); r = (2.6 + 1.2 * math.sin(j * 2.3) + .6 * math.sin(T * 1.3 + j)) * k * (.7 + .3 * min(1, Rf / 60)); P.append((x, y + 1, r, 1.0))
    puffs(st.back if back else st.front, P, cols, w=0, seed=31 if back else 32)


def iwa_crown(st, Rf, up, state, T=0.0, rime=0.0, spray=0.0, glare=None):
    """the whole crown: the half behind her first, then the half in front; each half with its feet"""
    for back in (True, False):
        lay = st.back if back else st.front
        for b in iwa_blades():
            if (math.sin(b['a']) < 0) != back: continue
            G = iwa_blade(b, Rf, up)
            if G is None: continue
            st.shade(G[3] + G[5] * .2, G[4] + 1, b['w'] * 1.5, b['w'] * .55); iwa_paint(lay, b, G, state, T, rime, None if glare is None else glare(b))
            if spray > 0: iwa_spray(lay, b, G, T, spray)
        iwa_foot(st, Rf, back, 1.0 if state == 'water' else .8, FOAM if state == 'water' else MIST, T if state == 'water' else 0)


# ------------------------------------------------------------------------------------------------ the ice breaks
@lru_cache(None)
def iwa_frozen():
    """the crown as it stands frozen, painted once, every feather cut across into plates -> picture, plate number per pixel, [(plate, x, y, height, angle, layer behind?)]"""
    st = Stage(); iwa_crown(st, IWA_FRONT[-1], 1.0, 'ice'); A = np.zeros((H, W, 4), np.uint8); lab = np.full((H, W), -1, int); P = []
    for b in iwa_blades():
        G = iwa_blade(b, IWA_FRONT[-1], 1.0)
        if G is None: continue
        on, s, c, x0, y0, h = G; r = np.random.default_rng(300 + b['i']); n = 2 + (h > 15) + (h > 22); cuts = np.sort(r.uniform(.2, .85, n - 1)); k = np.searchsorted(cuts, s + .10 * c * r.uniform(-1, 1), side='right'); m = cv2.dilate(on.astype(np.uint8), CROSS).astype(bool)
        lay = st.back if math.sin(b['a']) < 0 else st.front; A[m] = lay.a[m]; lab[m] = b['i'] * 10 + np.where(on, k, np.searchsorted(cuts, cv2.dilate((s * on).astype(np.float32), CROSS), side='right'))[m]
    for code in np.unique(lab[lab >= 0]):
        ys, xs = np.nonzero(lab == code)
        if len(ys) < 5: continue
        b = next(q for q in iwa_blades() if q['i'] == code // 10); y0 = _W.ground_pt(b['a'], IWA_FRONT[-1] + b['dr'])[1]; P.append((int(code), float(xs.mean()), float(ys.mean()), max(1.0, y0 - float(ys.mean())), b['a'], math.sin(b['a']) < 0))
    gap = np.zeros((H, W), bool); L_ = lab
    for dx, dy in ((1, 0), (0, 1)): gap |= (L_ >= 0) & (np.roll(L_, dx, 1) >= 0) & (np.roll(L_, dy, 0) >= 0) & (np.roll(np.roll(L_, dx, 1), dy, 0) != L_) & (np.roll(np.roll(L_, dx, 1), dy, 0) // 10 == L_ // 10)
    return A, lab, P, gap


@lru_cache(None)
def iwa_cells():
    """the frozen pool as plates: plate number per pixel and how near a seam"""
    R, A, n, n2 = iwa_polar(); r = np.random.default_rng(77); S = []
    for k in range(70):
        q = math.sqrt(r.uniform(0, 1)) * 70; a = r.uniform(0, 6.283); S.append((FX + math.cos(a) * q, FY + math.sin(a) * q * K))
    S = np.float32(S); d = (_gx[..., None] - S[:, 0]) ** 2 + ((_gy[..., None] - S[:, 1]) / .8) ** 2; o = np.sort(d, -1); lab = d.argmin(-1); gap = np.sqrt(o[..., 1]) - np.sqrt(o[..., 0])
    cr = np.array([math.hypot(x - FX, (y - FY) / K) for x, y in S]); return lab, gap, cr


def iwa_breakpool(st, t, k):
    """the frozen pool: cracks run from her island outward (t), then the plates thaw away from her outward (k 0..1), a ring of hoarfrost stays at the rim"""
    R, A, n, n2 = iwa_polar(); lab, gap, cr = iwa_cells(); on = (R > IWA_IN + 1.5 * n) & (R < IWA_FRONT[-1] - 2 + 2 * n); r = np.random.default_rng(78); dly = r.uniform(0, .25, len(cr))
    gone = (cr[lab] - IWA_IN) / 50 + dly[lab] < k * 1.35 - .1; ice = on & ~gone
    if ice.any(): flat(st.ground, ice, np.clip(.46 + .20 * n + .10 * n2 - .10 * k, .03, .999), ICE, 0, 5); lay = st.ground; lay.put(ice & (R < IWA_IN + 3 + 1.5 * n), ICE[5]); lay.put(ice & (R > IWA_FRONT[-1] - 5 + 2 * n2), RIME[3])
    seam = ice & (gap < 1.1) & (R < IWA_IN + 6 + 60 * clamp(t / 3)); st.ground.put(seam, WHT); st.ground.put(shift(seam, 0, 1) & ice & ~seam, ICE[1])
    s = np.minimum(np.minimum(R - 50 + 4 * n, 74 - R + 4 * n), 12); hoar = cv2.morphologyEx(((s > 0) & gone & (R > IWA_IN)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    if hoar.any(): lay = st.ground; lay.alpha = .85 * (1 - .4 * 1 / IWA_P['thaw'][0]); lay.put(hoar, HOAR[1]); lay.put(hoar & (n2 > .2), HOAR[2]); lay.put(hoar & ~cv2.erode(hoar.astype(np.uint8), CROSS).astype(bool), HOAR[0]); lay.alpha = 1.


def iwa_hoar(st, k):
    """the ring of hoarfrost the pool leaves at the rim; k = it dries away"""
    R, A, n, n2 = iwa_polar(); s = np.minimum(np.minimum(R - 50 + 4 * n, 74 - R + 4 * n), 12) - 12 * k ** 1.6 * (1 + .5 * n2); m = cv2.morphologyEx(((s > 0) & (n * .5 + .18 * n2 + .55 > k * 1.3 - .42) & (R > IWA_IN)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    if not m.any(): return
    lay = st.ground; lay.alpha = .85 * (1 - .4 * k); lay.put(m, HOAR[1]); lay.put(m & (n2 > .2), HOAR[2]); lay.put(m & ~cv2.erode(m.astype(np.uint8), CROSS).astype(bool), HOAR[0]); lay.alpha = 1.


# ------------------------------------------------------------------------------------------------ the parts
def iwa_cast(st, d, f):
    """water swings into her raised hand and turns cold; on frame 2 (100 ms) it whips down beside her, on the side of that hand, where the crown is born"""
    hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; x1, y1 = _W.ground_pt(_W.HIT[d.name], _W.HITR); st.mark('release_point', x1, y1); R = np.random.default_rng(19)
    if f < 2:
        for i in range(10):
            a, r0, o = R.uniform(0, 6.283), R.uniform(12, 24), R.uniform(-1.4, 1.2); t = (f - o) / 2.2
            if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 4; e = a + .9 * t; X, Y = hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .85; vx, vy = -math.cos(e + .5) * 4, -math.sin(e + .5) * 4; splinter(lay, X, Y, vx, vy, 4) if i % 3 == 0 else drop(lay, X, Y, (1.3, 1.8)[i % 2], vx, vy)
        r_ = (3.6, 5.4)[f]; X, Y = _gx - hx_, _gy - hy_; D = np.hypot(X, Y); A_ = np.arctan2(Y, X); m = isl(D < r_ * (1 + .22 * np.sin(3 * A_ + D * .3 - f * 2)), 5); flat(lay, m, np.clip(.50 + .28 * (-X * .6 - Y * .8) / r_ + .2 * np.sin(2 * A_ + D * .9 - f * 2), .06, .999), AQ, .4, 3); outline(lay, m, RIM)
        if f == 1: lay.put(isl(m & (D > r_ * .7) & (A_ < -1.2), 2), RIME[3])
        st.pool(hx_, hy_, 12 + 6 * f, BLUE, .16 + .06 * f); return
    if f > 5: return
    g = f - 2; side = 1 if x1 >= FX else -1; rise = 4 if d.near else 9 if not d.away else 12; bow = 7 if d.near else 3
    path = lambda q: (lerp(hx_, x1, q) + side * bow * 4 * q * (1 - q), lerp(hy_, y1, q) - rise * 4 * q * (1 - q)); q0, q1 = (0, .15, .66, 1)[g], (.80, 1.0, 1.0, 1)[g]
    B = Suds(None); l = math.hypot(x1 - hx_, y1 - hy_) + rise                  # a twisting rope of water
    for q in np.linspace(q0, q1, 36):
        x, y = path(q); w_ = (1.4 + 2.2 * q) * (1 + .22 * math.sin(q * l * .5 - f * 2.4)) * (1, 1, .62, 0)[g]
        for hh in range(2): e = q * l * .22 - f * 2 + hh * 3.14; B.scr(x + math.sin(e) * 1.0, y + math.cos(e) * .6, w_ * (.9 + .12 * math.cos(e)), 2 * math.cos(e))
    m = B.mask(isle=5) if g < 3 else np.zeros((H, W), bool); B.draw(lay, m, AQ[1:6]); outline(lay, m, RIM); lay.put(isl(m & (np.abs(wavp(83, _gx / 3 + _gy / 5, f * 1.0, 64, 32)) < .10), 3), AQ[6])
    if g >= 1:
        for j in range(5): a = -math.pi / 2 + (j - 2) * .6; e = g - 1 + .3; drop(st.at(y1), x1 + math.cos(a) * (4 + 6 * e), y1 - 3 + math.sin(a) * (3 + 5 * e) + 2.5 * e * e, (1.8, 1.3, 2.1, 1.3, 1.6)[j] * (1 - .25 * e), math.cos(a) * 3, math.sin(a) * 3 + 3 * e)
        st.pool(x1, y1, 22, BLUE, .22 - .06 * g)


def iwa_surge(st, f):
    T = f; Rf = IWA_FRONT[f]; ice = 99.0 if f < 9 else Rf + 2 - (Rf + 2 - IWA_IN) * clamp((f - 8.5) / 3.5); iwa_pool(st, Rf, T, ice); st.pool(FX, FY, Rf + 10, BLUE, .14 + .06 * clamp(f / 4))
    state = 'water' if f < 9 else 'born' if f == 9 else 'ice'; g = lambda j: iapop_(f - 9.5 - (j * 5 % 11) * .12)
    iwa_gems(st, g, True); iwa_crown(st, Rf, IWA_UP[f], state, T, IWA_RIME[f], clamp(1 - (f - 5) / 3) if state == 'water' else 0); iwa_gems(st, g, False)
    if f == 9: st.pool(FX, FY, 80, (170, 225, 245), .22)


def iapop_(t): return pop(t, 1.14, 1.6)


def iwa_glare(T):
    return lambda b: (lambda ph: ph * 1.4 - .2 if ph < 1 else None)(((T / IWA_P['stand'][0] - .13 * b['i']) % 1) / .45)


def iwa_stand(st, T):
    n_ = IWA_P['stand'][0]; iwa_pool(st, IWA_FRONT[-1], T, -9, n_); st.pool(FX, FY, 76, BLUE, .16); iwa_gems(st, lambda j: 1.0, True); iwa_crown(st, IWA_FRONT[-1], 1.0, 'ice', T, glare=iwa_glare(T)); iwa_gems(st, lambda j: 1.0, False)
    for j, age, life, r in cyc(T, n_, 6, (2, 3), 151):
        b = iwa_blades()[int(r.uniform(0, 22))]; x0, y0 = _W.ground_pt(b['a'], IWA_FRONT[-1] + b['dr']); h = b['h'] * r.uniform(.4, .8); s_ = math.sin(math.pi * age / life)
        glint(st.at(y0), x0 + math.cos(b['a']) * b['lean'] * h * .6, y0 - h + math.sin(b['a']) * K * b['lean'] * h * .6, 1 + (s_ > .8), WHT if s_ > .5 else ICE[4])


def iwa_break(st, f):
    """cracks run through the crown and the pool, then the feathers break into plates that fall outward; the pool thaws from her outward"""
    t = f + 1.0; k = clamp((f - 3) / 9); iwa_breakpool(st, t, k); st.pool(FX, FY, 76, BLUE, .16 * clamp(1 - f / 10)); iwa_gems(st, lambda j: 1.0, True)
    A, lab, P, gap = iwa_frozen(); r = np.random.default_rng(5); dl = {b['i']: r.uniform(0, 1.6) for b in iwa_blades()}
    if f < 3:
        for back in (True, False):
            bk = np.zeros(400, bool); bk[[b['i'] for b in iwa_blades() if math.sin(b['a']) < 0]] = True; lay = st.back if back else st.front; m = (lab >= 0) & (A[..., 3] > 0) & (bk[np.maximum(lab, 0) // 10] == back); lay.put(m, A[..., :3][m]); cr = m & gap & ((lab % 10) >= 0)
            if f >= 1: lay.put(cr, WHT if f == 1 else DK)
    else:
        for back in (True, False):
            Q = [(j, x, y, h, f - 3 - dl[j // 10] - .3 * (j % 10 == 0), math.cos(a) * r.uniform(.6, 2.0) + r.uniform(-.6, .6), (math.sin(a) * r.uniform(.6, 1.8) + r.uniform(-.4, .4)) * K, r.uniform(0, 1.2)) for j, x, y, h, a, bk in P if bk == back]
            fall(st, st.back if back else st.front, A, lab, Q, clamp((15.6 - f) / 3), .7, 2.6)
    iwa_gems(st, lambda j: 1.0, False)


def iwa_thaw(st, f):
    """the hoarfrost dries from the rim, the crystals sink into the ground one after another"""
    k = .08 + f / (IWA_P['thaw'][0] - 1); iwa_hoar(st, k); g = lambda j: clamp(1 - (f - .5 - (j * 4 % 11) * .32) / 3.5); iwa_gems(st, g, True); iwa_gems(st, g, False)


def iwa_area(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + IWA_R, FY)
    if phase == 'cast': iwa_cast(st, d, f)
    elif phase == 'surge': iwa_surge(st, f)
    elif phase == 'stand': iwa_stand(st, f)
    elif phase == 'break': iwa_break(st, f)
    else: iwa_thaw(st, f)
    return st


def iwa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': IWA_R, 'radius_y_px': round(IWA_R * K)}
    ev = {'cast': [(0, 'anticipation'), (2, 'release')], 'surge': [(0, 'first_contact'), (0, 'damage_pulse'), (3, 'damage_pulse'), (4, 'full_reach'), (9, 'frozen_solid')], 'stand': [], 'break': [(0, 'cracks'), (3, 'ice_breaks')], 'thaw': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'surge': 'stand', 'stand': 'break', 'break': 'thaw', 'thaw': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': IWA_IN}
    if phase == 'cast': m.update(kiana_animation='cast_area', start_together_with_next=['surge at frame 2 (100 ms)'], release_point_offset=[round(a - b) for a, b in zip(_W.ground_pt(_W.HIT[d.name], _W.HITR), (FX, FY))])
    if phase == 'surge': m.update(note='starts on cast frame 2 (100 ms); the crown stands at 27-67 px, 33 px near 100 ms and 66 px at 250 ms (the game rings), then freezes', front_radius_px_per_frame=list(IWA_FRONT))
    return m


def iwa_timeline(d):
    t0 = 100; t1 = t0 + 14 * 50; t2 = t1 + IWA_P['stand'][0] * 80; t3 = t2 + sum(IWA_P['break'][1])
    return {'len': t3 + IWA_P['thaw'][0] * 70 + 160, 'moments': [50, 100, 200, 300, 500, 650, t1 + 200, t2 + 300, t3 + 200], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'surge', 'at': t0}, {'part': 'stand', 'at': t1, 'until': t2}, {'part': 'break', 'at': t2}, {'part': 'thaw', 'at': t3}]}
