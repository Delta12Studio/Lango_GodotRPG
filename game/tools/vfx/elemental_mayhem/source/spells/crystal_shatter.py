"""crystal_shatter - reaction: a frozen enemy is struck by a heavy attack and its shell of ice bursts.
crack: cracks race over the shell from the place of the blow, light leaks out of them. shatter: a white-blue burst, faceted shards fly on real arcs, tumble, land, bounce and lie still; small ones glitter, cold mist rolls out over the ground.
frost: the shards lie on a patch of frost. The shards land exactly where frost shows them. No enemy is painted: the shell is glassy, whoever stands in it shines through."""
from dirs import *
from sim import solid, rotm, _rockplanes, crystal3
from WWW import Suds, flat, isl, edge, shift, outline

ID, NAME, TIER = 'crystal_shatter', 'Crystal Shatter', 0
MS = [40, 40, 50, 50, 50, 60, 60, 60, 60, 70, 70, 80]
PH = {'crack': (4, [70, 60, 60, 50], False), 'shatter': (12, MS, False), 'frost': (16, 100, True), 'frost_end': (8, 80, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/crystal_shatter', 'origin': 'target_feet', 'kind': 'reaction_on_target', 'phases': PH}}
VIEW = {'reaction': ((160, 140), lambda dn: (80, 100))}
TIME = [sum(MS[:i]) / 50 for i in range(12)]                          # when each picture of shatter is shown, in steps of 50 ms
ICE = [hx(c) for c in ('#1b3f94', '#2f6fd0', '#58a8ec', '#95d6f8', '#d3f2fd', '#ffffff')]
MIST = [hx(c) for c in ('#86aede', '#b5d3f0', '#def0fc', '#ffffff')]
FROST = [hx(c) for c in ('#5f9fd8', '#8cc4ec', '#b6dff6', '#dcf3fd')]
NAVY = hx('#0d1d54')
CX, CY = FX, FY - 20                                                  # middle of the shell
HIT = (CX - 7, CY - 9)                                                # where the blow lands


# ------------------------------------------------------------------------------------------------ the shell
@lru_cache(None)
def shell():
    """-> colour picture, mask, number of the piece every pixel belongs to, the middles of the pieces"""
    st = Stage(); lay = st.front; C = ICE[:5]
    for x, y, l, w, a, s in ((-8, -5, 34, 5.0, -.26, 3), (9, -5, 31, 4.8, .30, 7), (1, -6, 42, 6.4, .03, 5)): crystal3(lay, FX + x, FY + y, l, w, a, .4 * s, .55, s, cols=C, outline=NAVY, glass=.25, edge=ICE[5])
    solid(lay, CX, CY + 5, _rockplanes(21, 13, 1.10, .96), 14.5, rotm(.35, .5, .1), C, edge=ICE[5], outline=None, glass=.35, grain=0)
    for x, y, l, w, a, s in ((-12, 2, 20, 4.2, -.42, 11), (12, 2, 18, 4.2, .44, 13), (-4, 3, 15, 4.4, -.12, 17), (5, 3, 12, 3.8, .2, 19)): crystal3(lay, FX + x, FY + y, l, w, a, .7 * s, .6, s, cols=C, outline=None, glass=.25, edge=ICE[5])
    m = isl(lay.on(), 20); a = lay.a.copy(); r = np.random.default_rng(6); P = []
    while len(P) < 15:
        x, y = CX + r.uniform(-16, 16), CY + r.uniform(-22, 21)
        if m[int(y), int(x)] and all(math.hypot(x - q[0], y - q[1]) > 7.2 for q in P): P.append((x, y))
    d = np.stack([np.hypot(_gx - x + .9 * np.sin(_gy * .5 + i), (_gy - y) * .9 + .9 * np.sin(_gx * .45 + i)) for i, (x, y) in enumerate(P)]); n = np.where(m, d.argmin(0), -1)
    return a, m, n, tuple(P)


def paint(lay, a, m, dx=0, dy=0, alpha=1.):
    for c in np.unique(a[m][:, :3], axis=0): lay.alpha = alpha if c.sum() < 760 else 1.; lay.put(shift(m & (a[..., :3] == c).all(-1), dx, dy), tuple(int(v) for v in c))
    lay.alpha = 1.


def crack(st, f):
    a, m, n, P = shell(); lay = st.front; st.mark('target_feet', FX, FY); st.mark('target_center', CX, CY); st.mark('impact_center', *HIT); r = np.hypot(_gx - HIT[0], _gy - HIT[1]); reach = (11, 23, 60, 60)[f]
    line = m & ((n != shift(n, 1, 0)) | (n != shift(n, 0, 1))) & ~edge(m, 1, 0) & ~edge(m, 0, 1) & ~edge(m, -1, 0) & ~edge(m, 0, -1); jag = reach * (.72 + .28 * np.sin(np.arctan2(_gy - HIT[1], _gx - HIT[0]) * 5 + 1)); line &= r < jag
    if f < 3: paint(lay, a, m, alpha=.66)
    else:
        for i, (x, y) in enumerate(P): q = math.hypot(x - CX, y - CY) + .1; paint(lay, a, (n == i) & ~line, round((x - CX) / q * 1.4), round((y - CY) / q * 1.2), .74)
        hole = cv2.morphologyEx(lay.on().astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & ~lay.on(); lay.put(hole, ICE[5])
    outline(lay, lay.on(), NAVY)
    if f < 2: lay.put(shift(line, 1, 1) & m, ICE[5]); lay.put(line, ICE[0])
    elif f == 2: lay.put(cv2.dilate(line.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & m, ICE[4]); lay.put(line, ICE[5])
    s = (5, 2.5, 0, 0)[f]                                             # the blow itself: a short hard glint
    if s:
        for k in range(4): e = k * math.pi / 2 + .5; l = s * (2.1, 1.3)[k % 2]; st.flash.poly([(HIT[0] + math.cos(e + 1.57) * 1.3, HIT[1] + math.sin(e + 1.57) * 1.3), (HIT[0] + math.cos(e) * l, HIT[1] + math.sin(e) * l), (HIT[0] - math.cos(e + 1.57) * 1.3, HIT[1] - math.sin(e + 1.57) * 1.3)], ICE[5])
    if f >= 2:                                                        # light leaks out between the pieces
        g = np.random.default_rng(3); n_ = (7, 12)[f - 2]
        for i in range(n_):
            e = 2 * math.pi * (i + g.uniform(-.25, .25)) / n_ - .3; x, y = CX + math.cos(e) * 12, CY + math.sin(e) * 17
            while m[int(round(y)), int(round(x))]: x += math.cos(e); y += math.sin(e)
            l = g.uniform(5, 9) * (1, 1.7)[f - 2]; w = (1.0, 1.7)[f - 2]; px, py = -math.sin(e) * w, math.cos(e) * w; x -= math.cos(e) * 2; y -= math.sin(e) * 2
            st.flash.poly([(x + px, y + py), (x + math.cos(e) * l, y + math.sin(e) * l), (x - px, y - py)], ICE[4]); st.flash.line([(x, y), (x + math.cos(e) * l * .6, y + math.sin(e) * l * .6)], ICE[5], 1)
        st.flash.cut(lay.on())
    for i in range((0, 3, 6, 8)[f]):                                  # chips jump off
        g = np.random.default_rng(40 + i); t = f + .6 - g.uniform(.6, 1.6) - (i > 2) * .8 - (i > 5) * .7
        if t > 0: e = g.uniform(-2.9, -.2); x = CX + math.cos(e) * (13 + 4.5 * t); y = CY - 4 + math.sin(e) * (13 + 5 * t) + 1.1 * t * t; chip(st.debris, x, y, g.uniform(1.4, 2.2), i + f)
    if f > 1: st.pool(FX, FY, (26, 34)[f - 2], (40, 120, 255), (.22, .36)[f - 2])
    pool_ = np.hypot((_gx - FX) / (20 + 2 * f), (_gy - FY) / (12 + f)) < 1; st.shadow.alpha = .30; st.shadow.put(pool_, hx('#0e091a')); st.shadow.alpha = 1.


# ------------------------------------------------------------------------------------------------ the pieces
def chip(lay, x, y, r, turn, dim=0):
    """a splinter of a few pixels: one lit and one dark side"""
    a = turn * 1.1; c, s = math.cos(a), math.sin(a); A, B, C, D = (x + c * r * 1.5, y + s * r * 1.5), (x - s * r * .8, y + c * r * .8), (x - c * r * 1.3, y - s * r * 1.3), (x + s * r * .8, y - c * r * .8)
    lay.poly([A, B, C, D], ICE[2 - dim]); up = B if B[1] < D[1] else D; lay.poly([A, up, C], ICE[4 - dim]); lay.px(*A, ICE[5 - dim])


G = 2.1                                                               # gravity, px per step of 50 ms squared


LAMP = np.array([-.55, -.60, .58])


@lru_cache(512)
def splinter(seed, wide, deep):
    """a long faceted shard: corners and three-cornered faces, 1 = its half length"""
    r = np.random.default_rng(seed); n = 4 + seed % 2; a0 = r.uniform(0, 6.28); mid = r.uniform(-.05, .45); P = [(r.uniform(-.10, .10), -1., 0.), (r.uniform(-.16, .16), r.uniform(.78, .95), 0.)]
    for i in range(n): a = a0 + (i + r.uniform(-.22, .22)) * 2 * math.pi / n; k = r.uniform(.82, 1.12); P.append((math.cos(a) * wide * k, mid + r.uniform(-.20, .20), math.sin(a) * deep * k))
    return np.array(P), [(e, 2 + i, 2 + (i + 1) % n) for i in range(n) for e in (0, 1)]


@lru_cache(None)
def shards():
    """every piece with its whole flight: start, first landing, rest. They rest where frost shows them. up = this one sticks in the ground"""
    r = np.random.default_rng(12); L = []
    big = ((-35, -4, 12.5, 1.02, 0), (-27, 24, 13.5, -.34, 1), (-3, 35, 11.0, 1.72, 0), (23, 25, 9.6, 1.02, 0), (36, 6, 11.5, -1.22, 0), (27, -24, 13.0, .22, 1), (-22, -27, 10.4, -1.10, 0), (5, -36, 8.6, 1.45, 0))      # x, y, half length, lean, up
    for i, (x, y, z, lean, up) in enumerate(big): k = r.uniform(.82, .88) if not up else 1.; L.append(dict(a=(x * .25, y * .15, r.uniform(16, 36)), b=(x * k, y * k), c=(x, y), T1=r.uniform(6.0, 8.2), T2=0 if up else r.uniform(2.6, 3.8), size=z, wide=r.uniform(.44, .56), deep=r.uniform(.32, .46), lean=lean, spin=(r.uniform(-.25, .25), r.uniform(-.6, .6), r.choice((-1, 1)) * r.uniform(.45, .85)), roll=r.uniform(0, 6.28), seed=50 + i, big=True, up=up, lost=False))
    for i in range(11): a = 2 * math.pi * (i + r.uniform(-.3, .3)) / 11; q = r.uniform(20, 45); x, y = q * math.cos(a), q * math.sin(a); L.append(dict(a=(x * .3, y * .2, r.uniform(8, 40)), b=(x * .84, y * .84), c=(x, y), T1=r.uniform(4.6, 8.0), T2=r.uniform(1.8, 2.8), size=r.uniform(4.4, 6.4), wide=.56, deep=.46, lean=r.uniform(.8, 2.3), spin=(0, r.uniform(-.8, .8), r.choice((-1, 1)) * r.uniform(.6, 1.1)), roll=r.uniform(0, 6.28), seed=80 + i, big=False, up=0, lost=i % 2 == 1))
    return L


def where(s, t):
    """-> x, y on the ground, height, how much it still has to turn"""
    T1, T2 = s['T1'], s['T2']; (x0, y0, z0), (x1, y1), (x2, y2) = s['a'], s['b'], s['c']; h = s['size'] * (.55 if s['up'] else .22); end = T1 + T2 * .7
    if t < T1: u = t / T1; w = 1 - (1 - u) ** 1.55; vz = (h - z0 + .5 * G * T1 * T1) / T1; return lerp(x0, x1, w), lerp(y0, y1, w), z0 + vz * t - .5 * G * t * t, end - t
    t -= T1
    if t < T2: u = t / T2; vz = .5 * G * T2; return lerp(x1, x2, u), lerp(y1, y2, u), h + (vz * t - .5 * G * t * t) * .62, end - T1 - t * .7
    return x2, y2, h, 0


def shard(lay, s, x, y, turn, size=None, ground=None):
    z = s['size'] if size is None else size
    if z < 3: return chip(lay, x, y, max(1.1, z * .55), s['seed'] + turn) if z > 1 else None
    P, T = splinter(s['seed'], s['wide'], s['deep']); P = P @ (rotm(0, 0, s['lean'] - s['spin'][2] * turn) @ rotm(.30 + s['spin'][0] * turn, 0, 0) @ rotm(0, s['roll'] - s['spin'][1] * turn, 0)).T; tmp = Stage().debris
    for i, j, k in T:
        n = np.cross(P[j] - P[i], P[k] - P[i]); n = n * np.sign(n @ (P[i] + P[j] + P[k] - 3 * P.mean(0))); n = n / (np.linalg.norm(n) + 1e-6)
        if n[2] <= 0: continue
        c = int(np.clip((.37 + .60 * (n @ LAMP)) * 6, 0, 5)); tmp.poly([(x + P[q][0] * z, y + P[q][1] * z) for q in (i, j, k)], ICE[c])
        if n @ LAMP > .25 and z > 6: q = max((i, j, k), key=lambda q: -P[q][0] - P[q][1]); o = min((i, j, k), key=lambda q: -P[q][0] - P[q][1]); tmp.line([(x + P[q][0] * z, y + P[q][1] * z), (x + P[o][0] * z, y + P[o][1] * z)], ICE[5], 1)      # the lit ridge
    m = tmp.on()
    if ground is not None: tmp.cut(_gy > ground + 1.5); m = tmp.on()
    if not m.any(): return
    lay.put(cv2.dilate(m.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~m, NAVY)
    for c in ICE: lay.put(m & (tmp.a[..., :3] == c).all(-1), c)


def on_ground(st, s, x, y, z):                                        # the shadow of a piece
    k = max(.35, 1 - z / 70); r = s['size'] * (.42 if s['up'] else .78) * k; st.shadow.alpha = .34; st.shadow.put(np.hypot((_gx - FX - x) / r, (_gy - FY - K * y - 1) / (r * .55)) < 1, hx('#0e091a')); st.shadow.alpha = 1.


# ------------------------------------------------------------------------------------------------ frost on the ground
@lru_cache(None)
def patch():
    """how deep every pixel lies in the patch (0 edge .. 1 middle) and the feathers that run through it"""
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X); e = 0
    for n_, s, w in ((7, .4, .15), (11, 1.9, .10), (17, .8, .07)): e = e + w * (1 - 2 * np.abs(((a + s) * n_ / (2 * math.pi)) % 1 - .5) * 2)
    e = np.where(e > .10, .10 + (e - .10) * .35, e)
    P_ = 1 - r / (36 * (1 + e)) + .10 * wavp(3, X / 9, Y / 9, 32, 32); arm = np.abs(((a + .4) * 7 / (2 * math.pi)) % 1 - .5) * 2 * math.pi / 7 * r; side = np.abs(((r - arm * 1.1) / 6.5) % 1 - .5) * 6.5; L = (arm < .8) | ((side < .8) & (arm < 8 * np.clip(1.2 - r / 42, 0, 1)))
    return P_.astype(np.float32), L & (r > 4)


def frosted(st, grow, w=0., wet=1.):
    """grow 0..1(+) = how far the frost has spread"""
    P_, L = patch(); m = P_ > 1.02 - grow; m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 20)
    s = isl(cv2.medianBlur(((P_ > .86 - max(grow, wet)) & (np.hypot(_gx - FX, (_gy - FY) / K) < 43)).astype(np.uint8), 5).astype(bool), 30) & ~m; st.ground.alpha = .22 * wet; st.ground.put(s, hx('#16204a')); st.ground.alpha = 1.
    if not m.any(): return
    d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); X, Y = _gx - FX, (_gy - FY) / K; t = .30 + .07 * np.minimum(d, 6) + .16 * wavp(5, X / 13, Y / 9, 32, 32); lay = st.residue; flat(lay, m, np.clip(t, .02, .98), FROST, .6, 8)
    lay.put(L & m & (d > 2), FROST[3]); lay.put(isl(edge(m, 0, 1), 2), hx('#3f78bd')); lay.put(isl(edge(m, 0, -1), 2), FROST[3])
    if w is not None: band = np.abs((X * .7 + Y * .5) - (-46 + 92 * ((w * 2) % 1))) < 3.0; lay.put(L & m & band & (d > 2), ICE[5])


def glint(lay, x, y, s):
    """a four-pointed sparkle, s = 0..1"""
    if s <= .15: return
    x, y = int(round(x)), int(round(y)); l = int(round(1 + 2.4 * s))
    for k in range(-l, l + 1): c = ICE[5] if abs(k) < l else ICE[3]; lay.px(x + k, y, c); lay.px(x, y + k, c)
    if s > .7:
        for a in (-1, 1): lay.px(x + a, y + a, ICE[4]); lay.px(x + a, y - a, ICE[4])


# ------------------------------------------------------------------------------------------------ it bursts
def star(lay, r0, r1, n, seed, col, turn=0., hole=0., thin=0.):
    """blades of light from the middle. hole = they have let go of it, thin = how much is trimmed off their sides"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = turn + 2 * math.pi * (i + r.uniform(-.25, .25)) / n; l = r0 + (r1 - r0) * r.uniform(.6, 1) * (1.0 if i % 2 else .66); w = (4.6 if i % 2 else 3.2) * (1 - .75 * hole) - thin; c, s = math.cos(a), math.sin(a); b = hole * l; l -= thin * 3; b += thin * 2 * (hole > 0); h = b + (l - b) * .22
        if w > .3 and l > b: lay.poly([(CX + c * b, CY + s * b), (CX + c * h - s * w, CY + s * h + c * w), (CX + c * l, CY + s * l), (CX + c * h + s * w, CY + s * h - c * w)], col)


def mist(st, f, far, cover=None):
    """cold air rolls out over the ground and lifts. far = the half behind the enemy"""
    if f < 1: return
    B = Suds(None); r = np.random.default_rng(31)
    for i in range(38):
        a = r.uniform(0, 6.28); b = r.uniform(.2, 1.6); q0 = r.uniform(.62, 1.0); R = r.uniform(3.8, 7.0); life = r.uniform(6.5, 10.5); up = r.uniform(.2, 1.4) if i % 3 else r.uniform(1.4, 2.6); t = TIME[f] + .5 - b
        if not 0 < t < life or (math.sin(a) < 0) != far: continue
        u = t / life; d = 9 + 33 * q0 * (1 - (1 - min(1, t / 8)) ** 2.4); x = FX + d * math.cos(a) + 1.6 * math.sin(t * .6 + i); y = FY + K * d * math.sin(a) - up * t * (.5 + .5 * u) - 3; B.scr(x, y, R * math.sin(math.pi * min(1, .20 + .80 * u)) ** .7, K * d * math.sin(a) * 1.6)
    m = B.mask(isle=30 if f < 6 else 70); m = m if far else isl(m & ~cover, 12)
    if m.any(): lay = st.back if far else st.dissipate; B.draw(lay, m, MIST, 1.0, 14, 1.4)


def shatter(st, f):
    t = TIME[f]; st.mark('target_feet', FX, FY); st.mark('target_center', CX, CY); st.mark('impact_center', CX, CY); a, m, n, P = shell()
    frosted(st, (.30, .55, .78, .92, 1.0)[min(f, 4)], None if f < 11 else 0., min(1, .5 + f * .15))
    if f < 4: st.pool(FX, FY, (44, 49, 45, 34)[f], (40, 120, 255), (.42, .50, .34, .18)[f])
    if f == 0:                                                        # the shell jumps apart around a white heart
        star(st.impact, 14, 44, 14, 4, ICE[2], .1); star(st.impact, 14, 44, 14, 4, ICE[4], .1, 0, .9); st.impact.put(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool), ICE[5])
        for i, (x, y) in enumerate(P): q = math.hypot(x - CX, y - CY) + .1; k = 5.5 + (i % 3) * 1.6; e = cv2.erode((n == i).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool); paint(st.debris, a, e, round((x - CX) / q * k), round((y - CY) / q * k))
        outline(st.debris, st.debris.on(), NAVY)
    if f in (1, 2, 3):
        q = (None, (16, 50, 0.), (22, 52, .46), (30, 53, .74))[f]
        for i, c in enumerate((ICE[1], ICE[3], ICE[5]) if f < 3 else (ICE[2], ICE[5])): star(st.impact, q[0], q[1], 16, 9, c, .3, q[2], (0, .9, 1.9)[i] if f < 3 else (0, .5)[i])
    if f == 1: st.flash.poly([(CX + math.cos(i * .785 + .2) * (13 if i % 2 else 7.5), CY + math.sin(i * .785 + .2) * (13 if i % 2 else 7.5)) for i in range(8)], ICE[5])
    if f:
        S = sorted(((where(s, t), s) for s in shards() if not (s['lost'] and t > s['T1'] + s['T2'] * .8)), key=lambda q: q[0][1])
        for (x, y, z, w), s in S: on_ground(st, s, x, y, z)
        mist(st, f, True)
        for (x, y, z, w), s in S: shard(st.back if y < 0 else st.debris, s, FX + x, FY + K * y - z, w, ground=FY + K * y if s['up'] else None)
    r = np.random.default_rng(77)                                     # ice dust: splinters first, then glitter that hangs in the air and sinks
    for i in range(30):
        e = r.uniform(0, 6.28); v = r.uniform(5, 13); life = r.uniform(5, 12); ph = r.uniform(0, 6.28); q = v * (1 - .80 ** t) / .22; x = CX + math.cos(e) * q; y = CY + math.sin(e) * q * .8 + .10 * t * t - 2; size = r.uniform(1.0, 1.9)
        if f and t < life and y < FY + 22 and abs(x - CX) < 49:
            if i % 3: chip(st.debris, x, y, size * (1 - .5 * t / life), ph + t * .9)
            elif f > 2: glint(st.debris, x, y, abs(math.sin(ph + t * .9)) * (1 - .4 * t / life))
    mist(st, f, False, st.debris.on() | st.impact.on() | st.flash.on())


# ------------------------------------------------------------------------------------------------ what stays
def lying(st, w, size=1.0, gl=1.0):
    S = sorted(((where(s, 99), s) for s in shards() if not s['lost']), key=lambda q: q[0][1])
    for (x, y, z, t), s in S:
        if s['size'] * size > 2: on_ground(st, dict(s, size=s['size'] * size), x, y, 0)
    for i, ((x, y, z, t), s) in enumerate(S):
        lay = st.back if y < 0 else st.debris; shard(lay, s, FX + x, FY + K * y - z * size, t, s['size'] * size, FY + K * y if s['up'] else None)
        if s['big'] and gl: q = (w * 2 + i * .37) % 1; glint(lay, FX + x - s['size'] * .25, FY + K * y - z - s['size'] * .35, gl * math.sin(math.pi * q / .22) if q < .22 else 0)


def breath(st, w, T=16):
    """a little cold air that creeps over the patch"""
    B = Suds(None)
    for i, age, life, r in cyc(w * T, T, 5, (12, 15), 9):
        u = age / life; a = r.uniform(.1, 3.0); d = r.uniform(12, 26); x = FX + d * math.cos(a) + (u - .5) * 10; y = FY + K * d * math.sin(a) - 2 - 7 * u
        for k in range(4): B.scr(x + (k - 1.5) * 4.2, y + 1.2 * math.sin(k * 2 + i), (3.6 - .8 * abs(k - 1.5)) * math.sin(math.pi * u) ** .8)
    m = B.mask(isle=14) & ~st.debris.on()
    if m.any(): st.dissipate.alpha = .62; B.draw(st.dissipate, m, MIST[1:], 1.0, 10, 1.2); st.dissipate.alpha = 1.


def draw(anim, d, phase, f):
    st = Stage()
    if phase == 'crack': crack(st, f)
    if phase == 'shatter': shatter(st, f)
    if phase in ('frost', 'frost_end'): st.mark('target_feet', FX, FY); st.mark('target_center', CX, CY); st.mark('impact_center', CX, CY)
    if phase == 'frost': w = f / PH['frost'][0]; frosted(st, 1.0, w % 1); lying(st, w % 1); breath(st, w % 1)
    if phase == 'frost_end': k = (f + 1) / PH['frost_end'][0]; frosted(st, 1 - .98 * k ** 1.3, None, clamp((1 - k) * 1.6)); lying(st, 0, max(0, 1 - k ** 1.5 * 1.05), 0)
    return st


def meta(anim, d, phase):
    ev = {'crack': [(0, 'heavy_hit'), (2, 'light_leaks')], 'shatter': [(0, 'impact', {'shake': 'strong', 'hit_stop_ms': 60}), (5, 'shards_land')], 'frost': [], 'frost_end': [(7, 'ground_clear')]}[phase]
    return {'events': ev, 'next': {'crack': 'shatter', 'shatter': 'frost', 'frost': 'frost_end', 'frost_end': None}[phase], 'ground_footprint': {'shape': 'ellipse', 'radius_px': 36 if phase != 'crack' else 20}, 'shell_px': [34, 46], 'fits_target_height_px': [26, 45], 'note': 'draw the enemy between the layers back and front: the shell is glassy, pieces and mist of the far half lie in back'}


def timeline(anim, d):
    return {'len': 3400, 'hero': None, 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': (0, 0), 'at': 0, 'until': 3400}], 'moments': [30, 160, 215, 255, 300, 395, 560, 1000, 2820], 'clips': [{'part': 'crack', 'at': 0}, {'part': 'shatter', 'at': 240}, {'part': 'frost', 'at': 240 + sum(MS), 'until': 240 + sum(MS) + 1600}, {'part': 'frost_end', 'at': 240 + sum(MS) + 1600}]}
