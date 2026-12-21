"""F bow - the Fire arrow (tier 1). Small flames catch on the arrow head while she draws and climb it; on the release a puff of fire jumps off the point; the arrow flies with a short streaming flame and a few sparks;
where it strikes an enemy a small burst of tongues leaps up round him, sparks fly, and a scorch mark with two little fires stays and burns out.
The game moves the arrow (260 px/s). Nothing here contains a bow, an arrow shaft or a character, and nothing knows how far it flies.
Also the kit of the fire family's bow arrows (FF, FFF, FE, FFE, FEE import it): fb_* names."""
from fire8 import *
from III_bow import TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP
from FFF_sword import fine, faceless

ID, NAME, TIER = 'F', 'Fire', 1
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 6, 6, 12, 12, 8, 12, 8           # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
WARM, HOT_ = (255, 110, 34), (255, 160, 64)


# ================================================================================================ the kit
def fb_axis(d):
    """unit screen vector of the drawn arrow, from the string to the point"""
    vx, vy = TIP[d.name][0] - GRIP[d.name][0], TIP[d.name][1] - GRIP[d.name][1]; n = math.hypot(vx, vy) + 1e-6; return vx / n, vy / n


def fb_head(d, L):
    """the burning piece of the drawn arrow: (back end, point)"""
    t = tip(d); ux, uy = fb_axis(d); return (t[0] - ux * L, t[1] - uy * L), t


def fb_core(x, y, r, hot=2.0):
    """the white-hot point of the arrow head"""
    a = np.linspace(0, 2 * math.pi, 24, endpoint=False, dtype=np.float32)[None]; q = np.linspace(0, 1, 6, dtype=np.float32)[:, None]; return splat(x + np.cos(a) * r * q, y + np.sin(a) * r * q * .9, (hot - .55 * q ** 2) + 0 * a)


def fb_charge(st, d, f, k=1.0, L=8, n=3, seed=7, glow=.14, sparks=2, paint=fine, tall=10.0):
    """a clear flame burns on the arrow head: n tongues of about `tall` px stand on it and flicker, the point glows white, a few sparks rise. Never over her face"""
    g, t = fb_head(d, L); lay = cast_layer(st, d); w = f / NC; ux, uy = fb_axis(d); r = np.random.default_rng(seed); Lk = []
    for i in range(n):
        s_ = .15 + .75 * ((i * .618 + .2) % 1); x, y = lerp(g[0], t[0], s_), lerp(g[1], t[1], s_); fl = 1 + .22 * math.sin(2 * math.pi * (w * 2 + i * .41)) + .10 * math.sin(2 * math.pi * (w * 3 + i * .23))
        lean = -.35 * ux + (.18 if i % 2 else -.12); Lk.append((x, y + .5, -math.pi / 2 + lean, tall * k * (1.25 - .35 * abs(s_ - .55) * 2) * fl * (1.15 if i == 0 else .9), (3.0 + .8 * k), (.35 if i % 2 else -.35), i * 2.1, 1.85, 0, .12))
    G = licks8(f, NC, Lk, seed, .30, .40, .75)
    m = max(3, int(L * 2)); q = np.linspace(0, 1, m, dtype=np.float32)[:, None]; c = np.linspace(-1, 1, 7, dtype=np.float32)[None]; G = np.maximum(G, splat(g[0] + (t[0] - g[0]) * q - uy * c * 1.0, g[1] + (t[1] - g[1]) * q + ux * c * 1.0 - .5, np.clip(.95 + .35 * q - .5 * c ** 2, 0, 2)))      # the sheet that clings to the head
    G = np.maximum(G, fb_core(t[0], t[1], 1.2 + .3 * k, 2.0)); paint(lay, faceless(np.clip(G, 0, 2), d.name))
    fb_glint(st, f, NC, g, t, sparks, seed + 12, .8 + .4 * k)
    st.pool(lerp(FX, t[0], .6), FY + 2 + d.dy * 6, 14 + 8 * k, WARM, glow * (1 + .16 * math.sin(2 * math.pi * w * 2)))


def bladefire(T, N_, g, t, k, d, seed, n=6):
    """FFF_sword's flames on the steel, put on the arrow head; never over her face"""
    from FFF_sword import bladefire as bf
    return bf(T, N_, g, t, k, d.name, seed, n=n)


def fb_glint(st, T, N_, g, t, n, seed, k=1.0, rel=None, stop=None):
    if n <= 0: return
    from FFF_sword import glint
    glint(st, T, N_, g, t, n, seed, k, rel, stop)


def fb_way(d):
    """screen vector of one px of flight, and its screen angle"""
    F = Fly(d); v = F.at(1); return v, math.atan2(v[1], v[0])


FRONT = ('S', 'SE', 'SW')


@lru_cache(None)
def _clearmap(name):
    from E_bow import eb_zone
    return cv2.distanceTransform((~eb_zone(name)[0]).astype(np.uint8), cv2.DIST_L2, 5)


def fb_clear(d, ring=7.0):
    """facing the viewer: the first point on the arrow's way, from the bow tip on, where a ring of `ring` px lies clear of her whole outline (bow, legs and boots included) grown by 6 px (E_bow's eb_zone)"""
    t = tip(d); v, ax = fb_way(d); n = math.hypot(*v[:2]); ux, uy = v[0] / n, v[1] / n; D = _clearmap(d.name)
    for s in range(0, 200):
        x, y = t[0] + ux * s, t[1] + uy * s; X, Y = int(round(x)), int(round(y))
        if not (0 <= X < W and 0 <= Y < H) or D[Y, X] > ring: break
    return x, y, ux, uy, ax


@lru_cache(None)
def _behind(name, q0, q1):
    """her whole outline grown by 6 px (E_bow's eb_zone), where she stands seen from the moving part while it has flown q0..q1 px (every whole px), grown by 1 px more for rounding"""
    from E_bow import eb_zone, eb_shift
    m = eb_zone(name)[0]; d = Dir(name); cut = np.zeros_like(m)
    for q in np.arange(q0, q1 + 1e-6, .75): cut |= eb_shift(m, round(-q * d.dx), round(-q * d.dy))
    return cv2.dilate(cut.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0


def fb_front(st, d, phase, f, lead=7, NL_=6):
    """facing the viewer (S, SE, SW), as III_bow: every pixel of the release, arrow_start and arrow (all layers and the light) is cut 6 px round her whole outline, bow and boots included,
    wherever she stands while that frame is shown (arrow: from its first frame on, the same cut in every frame, so the loop stays seamless); and the trail shows only once the head of the arrow is past her boot line"""
    if d.name not in FRONT or phase not in ('release', 'arrow_start', 'arrow'): return
    from E_bow import eb_zone, eb_cut
    m, boot = eb_zone(d.name)
    if phase == 'release': eb_cut(st, m); return
    if phase == 'arrow_start': eb_cut(st, _behind(d.name, 8 + STEP * f, 8 + STEP * (f + 1)))
    else: eb_cut(st, _behind(d.name, 8 + STEP * NL_, 8 + STEP * NL_ + 360))
    if phase == 'arrow_start':
        q = 8 + STEP * f; tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; hy = FY - FLY + round((ty - along * d.dy) * k) + Fly(d).at(lead)[1]
        if hy <= boot + round(-q * d.dy): st.trail.cut(np.ones((H, W), bool))


def fb_root(d, ring=7.5, margin=6.0, exact=False):
    """where the release bursts: the bow tip; facing the viewer (S, SE, SW) the first point on the way of the arrow where its ring lies clear of her whole outline grown by 6 px"""
    t = tip(d)
    if exact and d.name in FRONT: return fb_clear(d, ring)[:2] + tuple(t[2:])        # the fire bows' own release (others keep the old oval)
    if d.dy <= 0: return t
    v, ax = fb_way(d); n = math.hypot(*v[:2]); ux, uy = v[0] / n, v[1] / n; rx, ry = 10 + margin + ring, 24 + margin + ring
    for s in range(0, 80):
        x, y = t[0] + ux * s, t[1] + uy * s
        if ((x - FX) / rx) ** 2 + ((y - FY + 23) / ry) ** 2 > 1: break
    return (x, y) + tuple(t[2:])


def fb_release(st, d, f, reach=(12, 16, 17, 13, 8, 0), k=1.0, seed=11, paint=fine, nsp=12, glow=.30, n=4, ring=1.0, wide=.42, fan=.38, exact=False):
    """the string is let go: the flame on the point is torn forward into a few tongues that shoot on along the way of the arrow, rise, cool and tear off; sparks fly with them"""
    F = Fly(d); t = fb_root(d, 7.5 * ring, exact=exact); lay = cast_layer(st, d); v, ax = fb_way(d); R = (reach[f] if f < len(reach) else 0) * k
    if R > 2:
        r = np.random.default_rng(seed); L = []; c = F.at(3 + 5 * f, 0, 1.2 * f)
        for i in range(n):
            s_ = (i - (n - 1) / 2) / max(1, (n - 1) / 2); a = ax + s_ * (fan + .06 * f) - .22 * f * (1 if math.cos(ax) >= 0 else -1) * (abs(math.cos(ax)) > .3) - (.25 * f if abs(math.cos(ax)) <= .3 else 0) * 0
            L.append((t[0] + c[0], t[1] + c[1], a, R * r.uniform(.75, 1.15) * (1 - .25 * abs(s_)), max(3, R * wide * (1.15 - .3 * abs(s_))), (.5 if i % 2 else -.5), r.uniform(0, 6), (2.0, 1.85, 1.6, 1.3, 1.0)[min(f, 4)], min(.9, .16 * f), .10))
        G = licks8(f, 12, L, seed, .34, .26, .7)
        if f < 2: G = np.maximum(G, fb_core(t[0] + c[0], t[1] + c[1], 2.2 - f * .6, 2.0))
        paint(lay, faceless(G, d.name))
    if f < 2:                                                        # a small ring of flame jumps off the bow, across the way of the arrow
        R_ = (4.5, 7.5)[f] * ring; P_ = [F.at(3 + 3 * f, R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 49)]
        for i in range(48):
            a0, b0 = P_[i], P_[i + 1]
            if (f == 1 and i % 12 in (5, 6)): continue
            lay.line([(t[0] + a0[0], t[1] + a0[1]), (t[0] + b0[0], t[1] + b0[1])], (FIRE[7], FIRE[5])[f] if a0[2] >= 0 else (FIRE[5], FIRE[3])[f], 1 if f else 2)
    r = np.random.default_rng(seed + 1); P = []
    for i in range(nsp):
        a = ax + r.uniform(-.75, .75); sp = r.uniform(3.5, 7.5); q = f - r.uniform(0, 1.2)
        if 0 < q < r.uniform(3.5, 5.5): D = (1 - .78 ** q) / .22; P.append((t[0] + math.cos(a) * sp * D, t[1] + math.sin(a) * sp * D * .9 + .35 * q * q, math.cos(a) * sp * .78 ** q, math.sin(a) * sp * .78 ** q, q / 5.5, 2 if i % 3 == 0 else 1))
    embers(st.debris if d.name != 'N' else lay, P); st.pool(t[0] + d.dx * 8, max(FY + d.dy * 22, t[1] + 8) if d.dy > 0 else FY + d.dy * 18, 22, WARM, glow * (1, .85, .6, .38, .2, .08, 0, 0, 0, 0)[min(f, 9)])


def fb_streams(d, L0, spread=.30, lift=.55, n=5, w0=4.2):
    """the tongues that stream off the flying head: (screen angle, length, width, bend). They lie back along the flight and rise; toward and away from the viewer they fan out sideways"""
    F = Fly(d); A = F.at(-1); B = F.at(0, 1); out = []; side = abs(d.dy) > .5
    for i in range(n):
        s = (i - (n - 1) / 2) / max(1, (n - 1) / 2) + (.55 if side else 0); vx = A[0] + B[0] * s * (spread + (.12 if side else 0)); vy = A[1] + B[1] * s * (spread + (.12 if side else 0)) - lift * (1.6 if side else 1) - .12 * abs(s)
        l = L0 * (1 - .32 * min(1, abs(s))) * (.85 + .15 * (i % 2)) * ((.75 + .3 * i / max(1, n - 1)) if side else 1); out.append((math.atan2(vy, vx), l, w0 * (1 - .25 * min(1, abs(s))), (.45 if i % 2 else -.45) * (1 if s >= 0 else -1)))
    return out


def fb_shaft(lay, x, y, F, lead, length):
    """the arrow itself, so it reads in every direction: a dark shaft behind the burning head"""
    p0 = F.at(lead - 2); p1 = F.at(lead - length); A = [(x + p0[0], y + p0[1]), (x + p1[0], y + p1[1])]
    lay.line([(a[0], a[1] + 1) for a in A], hx('#2a1418'), 1); lay.line(A, hx('#7a4a2c'), 1); lay.px(x + p1[0], y + p1[1], hx('#c9b8a0'), 1)


def fb_trail(d, x, y, T, L0, n, w0, hot, lift=.30, seed=21, spread=.20):
    """the flame streaming off the head: n tongues lie back along the flight in true screen length L0 (white head, orange body, red tail); they rise a little, toward and away from the viewer they lean to one side"""
    F = Fly(d); A = F.at(-1); bx, by = A[0], A[1]; nb = math.hypot(bx, by); bx, by = bx / nb, by / nb; side = abs(d.dy) > .9; w = T / N; L = []
    base = math.atan2(by - lift, bx) + (.38 if side else 0)
    for i in range(n):
        s_ = (i - (n - 1) / 2) * spread * (1.4 if side else 1); e = 1 + .12 * math.sin(2 * math.pi * (w * 2 + i * .37)); l = L0 * (1, .74, .58, .48, .40)[i % 5] * e
        L.append((x + bx * 1.5, y + by * 1.5, base + s_ - (.10 * i if not side else 0), l, w0 * (1, .85, .75, .7, .65)[i % 5], (.4 if i % 2 else -.4), i * 1.9, hot, 0, .10))
    return licks8(T, N, L, seed, .30, .22, .85)


def fb_flight(st, d, f, off=(0, 0), L0=21, n=3, w0=5.2, hot=1.85, lead=6, seed=21, paint=fine, nsp=7, smoke=0, glow=.18, core=2.2, shaft=15, lift=.30, spread=.20):
    """everything here stands still round the arrow: the game moves it. What it loses (sparks, smoke) stays behind in the air, so in this picture it runs back with the speed of the flight"""
    F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; T = f % N; w = T / N; tr, pr = st.trail, st.projectile; hd = F.at(lead); hx_, hy_ = x + hd[0], y + hd[1]
    for a in range(-9, 10, 3): p = F.at(a); st.shade(FX + off[0] + p[0], FY + off[1] + p[1], 1.2 + 1.2 * (1 - abs(a) / 10), .7 + .7 * (1 - abs(a) / 10), .22)
    st.pool(FX + off[0], FY + off[1], 14 + 6 * L0 / 15, WARM, .7 * glow * (1 + .10 * math.sin(2 * math.pi * w * 2)))
    A = F.at(-1); nb = math.hypot(A[0], A[1]); tail = (hx_ + A[0] / nb * L0 * .8, hy_ + A[1] / nb * L0 * .8)
    back = lambda age: (tail[0] - d.dx * STEP * age, tail[1] - d.dy * STEP * age)
    if smoke:                                                          # a thread of smoke torn off the flames, left behind in the air
        S_ = []
        for i, age, life, r in cyc(T, N, smoke, (5, 7), seed + 40):
            k = age / life; bx, by = back(age * .9); S_.append((bx + r.uniform(-2, 2), by - 3 - 6 * k - r.uniform(0, 3), (2.2 + 2.6 * k) * math.sin(math.pi * min(1, k * 1.05 + .05)) ** .5, k))
        fb_puffs(tr, S_)
    P = []
    for i, age, life, r in cyc(T, N, nsp, (3.0, 5.5), seed + 50):  # sparks: left behind at the red tail, they drift and sink
        bx, by = back(age * .85); vz = r.uniform(-.6, 1.4); sx = r.uniform(-1, 1) * (1.5 + 1.2 * age); b = F.at(0, sx, vz * age - .25 * age * age); P.append((bx + b[0], by + b[1], -d.dx * 1.5, -d.dy * 1.5 + .5, age / life, 2 if i % 3 == 0 else 1))
    embers(tr, P)
    paint(tr, fb_trail(d, hx_, hy_, T, L0, n, w0, hot, lift, seed, spread))   # the flame lies under the arrow: the dark shaft is seen through it
    fb_shaft(pr, x, y, F, lead, shaft); paint(pr, fb_core(hx_, hy_, core, 2.0))


def fb_start(st, d, f, flight, **kw):
    """the first 78 px of the flight: the same arrow, but it comes out of the bow: nothing lies across Kiana, and it glides from the line of the drawn arrow to the line on which the game moves it. Its last frame runs straight into arrow 0"""
    tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; flight(st, d, (f - NL) % N, (round((tx - along * d.dx) * k), round((ty - along * d.dy) * k)), **kw)
    S = -((_gx - FX) * d.dx + (_gy - FY + FLY) * d.dy); gone = S > 8 + STEP * f - along + 2 - 2 * wavp(57, (_gx * -d.dy + _gy * d.dx) / 2.5, _gy * 0 + f, 64, 16)
    q = 8 + STEP * f; cx, cy = FX - q * d.dx, FY - q * d.dy - 23                # her outline (an upright oval) + 6 px, where it stands in this frame of the moving part: nothing of the arrow shows there
    gone |= ((_gx - cx) / 16) ** 2 + ((_gy - cy) / 30) ** 2 < 1
    for lay in (st.trail, st.projectile): lay.cut(gone)


def fb_puffs(lay, P, cols=None):
    """small rolling puffs of smoke: P = [(x, y, r, age 0..1)]. Warm charcoal, lit top left"""
    cols = cols or (hx('#3d2a35'), hx('#5a4450'), hx('#7a6468'), hx('#9c8a84'))
    for x, y, r, k in P:
        if r < 1.2: continue
        lay.disc(x, y, r + .7, r * .85 + .7, cols[0]); lay.disc(x, y, r, r * .85, cols[1]); lay.disc(x - r * .28, y - r * .3, r * .62, r * .55, cols[2])
        if r > 2.2 and k < .6: lay.disc(x - r * .42, y - r * .45, r * .3, r * .26, cols[3])


# ------------------------------------------------------------------------------------------------ the hit on an enemy (its own ground point at FX, FY; the arrow strikes 14 px up)
def fb_scorch(st, r, k=1.0, heat=0.0, seed=3):
    """the burnt spot: a ragged dark stain, its edge glows while it is fresh"""
    if r < 1 or k <= .03: return
    X, Y = _gx - FX, (_gy - FY) / K; a = np.arctan2(Y, X); rr = np.hypot(X, Y); n = wavp(seed, a * 3 / math.pi, 3.3, 6, 8) * .14 + wavp(seed + 1, a * 9 / math.pi, 1.2, 18, 8) * .08
    m = rr < r * (1 + n); g = st.ground; g.alpha = .55 * k; g.put(m, hx('#2a1418')); g.alpha = .75 * k; g.put(m & (rr < r * (.62 + n)), hx('#1c0e14')); g.alpha = 1.
    if heat > .05: e = m & (rr > r * (1 + n) - 1.6); g.alpha = min(1, heat); g.put(e, FIRE[2] if heat > .5 else FIRE[1]); g.alpha = 1.


def fb_burst(T, x, y, R, hot, n=7, seed=5, rot=0.0):
    """the white blow where the arrow strikes: a star of short, curling tongues"""
    r = np.random.default_rng(seed); L = []
    for i in range(n):
        a = rot + i * 2 * math.pi / n + r.uniform(-.3, .3); l = R * r.uniform(.6, 1.15) * (1.15 if math.sin(a) < -.2 else .8)
        L.append((x, y, a, l, max(3, l * .42), (.5 if i % 2 else -.5), r.uniform(0, 6), hot, 0, .08))
    return licks8(T, 12, L, seed, .30, .30, .8)


def fb_crown(T, f, spec, born=0, grow=3.0, die=(7, 11), hot=1.7, seed=9, front=None, cool=.45):
    """tongues that leap up round the enemy and burn down. spec = [(angle on the ground, distance, length, width, lean, delay)]. front: True only the near ones, False only the far ones"""
    L = []
    for i, (a, dist, ln, wd, lean, dl) in enumerate(spec):
        if front is not None and (math.sin(a) > 0) != front: continue
        q = f - born - dl
        if q < 0: continue
        up = 1 - (1 - min(1, q / grow)) ** 2; sink = clamp((f - die[0] - dl * .5) / (die[1] - die[0])); root = .55 * sink ** 1.3
        if sink >= 1: continue
        x, y = FX + math.cos(a) * dist, FY + math.sin(a) * dist * K; L.append((x, y, -math.pi / 2 + lean, ln * up * (1 + .25 * (1 - min(1, q / 2))) * (1 - .35 * sink), wd * (.7 + .3 * up), (.5 if i % 2 else -.5), i * 1.3, hot - .35 * sink, root, .12))
    return licks8(T, 12, L, seed, .34, cool, .6) if L else np.zeros((H, W), np.float32)


def fb_spray(st, f, n, seed, v=(3, 7), vz=(2, 5), z0=12, life=(5, 9), lay=None):
    """sparks thrown out of the blow: they fly, fall and cool"""
    r = np.random.default_rng(seed); P = []
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); s = r.uniform(*v); u = r.uniform(*vz); lf = r.uniform(*life); q = f - r.uniform(0, 1.5)
        if 0 < q < lf:
            D = (1 - .85 ** q) / .15; z = z0 + u * q - .45 * q * q
            if z > -1: P.append((FX + math.cos(a) * s * D, FY + math.sin(a) * s * D * K - z, math.cos(a) * s * .85 ** q, math.sin(a) * s * K * .85 ** q - u + .9 * q, q / lf, 2 if i % 3 == 0 else 1))
    embers(lay or st.debris, P)


TUFTS = ((-9, -3, 10.5, 0), (8, 2, 8.0, 3))                               # the little fires that stay: x, y, size, phase


def fb_tufts(st, T, k=1.0, spec=TUFTS, N_=NF, hot=1.7, paint=fine):
    for x, y, s, i in spec:
        G = tuft(T, N_, FX + x, FY + y, s * k, i, hot)
        if G is not None: paint(st.back if y < 0 else st.front, G)


def fb_rising(st, T, n, seed, N_=NF, stop=None, R=10):
    P = []
    for i, age, life, r in cyc(T, N_, n, (7, 10), seed, None, stop):
        a = r.uniform(0, 6.28); q = r.uniform(2, R); vx = r.uniform(-.4, .4); P.append((FX + math.cos(a) * q + vx * age + .8 * math.sin(age * .7 + i), FY + math.sin(a) * q * K - 4 - age * r.uniform(1.4, 2.2), vx, -1.8, age / life, 1))
    embers(st.debris, P)


def fb_wisps(lay, t, spec, seed=3):
    """thin grey threads of smoke where a fire went out: they rise, curl and break. t = 0..1"""
    r = np.random.default_rng(seed)
    for j, (x0, y0, dl, tall) in enumerate(spec):
        t_ = (t - dl) / (1 - dl)
        if t_ <= 0 or t_ > .95: continue
        h = (5 + 10 * t_) * tall; ph = r.uniform(0, 6.28); lo = 1 + 8 * t_ ** 1.4
        P = [(FX + x0 + 1.6 * math.sin(ph + q * .55 + t_ * 3) * min(1, q / 4), FY + y0 - q) for q in np.arange(lo, lo + h * (1 - .5 * t_), 1.0)]
        if len(P) > 1: lay.line(P, hx('#988a8a') if t_ < .5 else hx('#7d7078'), 1); lay.line(P[:max(2, len(P) // 2)], hx('#c4b8b0'), 1) if t_ < .45 else None


# ------------------------------------------------------------------------------------------------ the hit on a wall (its own point: the arrow at FX, FY - FLY; the wall stands across the way)
def fb_wall(st, d, f, R=11, n=8, seed=31, hot=1.9, nsp=10, paint=fine, glow=.26, frames=NW_, back=.32):
    """the fire splashes flat on the wall: a star of tongues spreads in the wall's plane, they bend up (fire climbs), tear and go out; sparks drop down the wall to the ground.
    back: the splash is thrown back the way the arrow came (against its flight on the screen), so every direction has its own splash"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; x, y = FX, FY - FLY; r = np.random.default_rng(seed); L = []; k = f / (frames - 1)
    for i in range(n):
        a = i * 2 * math.pi / n + r.uniform(-.25, .25); l = R * r.uniform(.7, 1.2) * (1 + .7 * min(1, f / 2)) * (1 - .55 * k ** 1.5); up = .9 * min(1, f / 4)
        ca, sa = math.cos(a) * sx - back * d.dx, math.sin(a) - up * (1 + math.sin(a)) * .6 - back * .6 * d.dy; L.append((x, y, math.atan2(sa, ca), l * math.hypot(ca, sa) ** .5, max(3, l * .32), (.5 if i % 2 else -.5), i * 1.1, hot - 1.0 * k, .3 * clamp((k - .55) / .45), .10))
    G = licks8(f, 12, L, seed, .32, .26, .8)
    if f < 3: G = np.maximum(G, fb_core(x, y, (3, 2.4, 1.6)[f], 2.0))
    paint(st.impact, G); P = []
    for i in range(nsp):                                                # sparks drop down the wall
        a = r.uniform(0, 2 * math.pi); s = r.uniform(1.5, 4); q = f - r.uniform(0, 1.5)
        if 0 < q < 7: D = (1 - .8 ** q) / .2; P.append((x + (math.cos(a) * sx - back * d.dx) * s * D, y + math.sin(a) * s * D * .8 + .5 * q * q, 0, 1 + q, q / 7, 1 + (i % 4 == 0)))
    embers(st.debris, P); st.pool(FX, FY, 26, WARM, glow * max(0, 1 - k * 1.2))


# ================================================================================================ F itself
CROWN = ((-1.65, 6, 34, 7.5, -.10, 1), (-2.6, 13, 22, 6.0, -.40, 1), (-.55, 14, 26, 6.2, .38, 2), (-2.15, 15, 13, 4.6, -.62, 3), (2.55, 13, 11, 4.6, -.55, 2), (.5, 12, 13, 4.8, .50, 3))      # angle, distance, length, width, lean, delay: the tall ones stand behind him, beside his body, so they are seen


def impact(st, f):
    """a small burst: a white blow at the point of contact, tongues leap up round him and burn down to two little fires; sparks fly; the ground is scorched"""
    fb_scorch(st, (8, 11, 13, 14)[min(f, 3)] if f < 12 else 14, 1, (1, .8, .55, .3, .15, 0)[min(f, 5)])
    if f < 4: fine(st.impact, fb_burst(f, FX, FY - 14, (6, 10, 11, 8)[f], (2.0, 1.85, 1.55, 1.2)[f], 7, 5))
    fine(st.back, fb_crown(f, f, CROWN, 1, 2.5, (5, 10), 1.75, front=False)); fine(st.front, fb_crown(f, f, CROWN, 1, 2.5, (5, 10), 1.75, front=True))
    if f >= 6: fb_tufts(st, f - NI, clamp((f - 5) / 5))                 # the little fires that stay: the last frame runs into residue 0
    fb_spray(st, f, 12, 61, (2.5, 6), (2, 4.5), 13, (5, 8))
    st.pool(FX, FY, 34, WARM, (.42, .46, .40, .34, .28, .24, .20, .17, .15, .14, .13, .12)[f]); st.pool(FX, FY - 2, 16, HOT_, (.30, .26, .18, .12, .08, .05, .03, 0, 0, 0, 0, 0)[f])


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF
    fb_scorch(st, 14, 1 if not end else clamp(k * 1.6)); fb_tufts(st, T, k ** .8 if end else 1)
    fb_rising(st, T, 3, 71, stop=NF if end else None)
    if end and f >= 2: fb_wisps(st.dissipate, (f - 2) / 5.5, ((-9, -6, 0, 1.0), (8, -2, .25, .7)))
    st.pool(FX, FY, 22, WARM, .13 * k * (1 + .12 * math.sin(2 * math.pi * T / NF * 2)))


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        fb_charge(st, d, f) if phase == 'charge' else fb_release(st, d, f, exact=True)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(6); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        fb_flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, fb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); fb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    fb_front(st, d, phase, f, 6)
    return st


def fb_meta(phase, d, ev, nexts, foot, extra=None):
    m = {'events': ev.get(phase, []), 'next': nexts[phase]}
    if phase == 'release': m['starts_together_with'] = 'arrow_start'
    if phase in ('arrow', 'arrow_start'): m.update(origin='projectile_center', projectile={'made_for_speed_px_per_s': SPEED, 'height_above_ground_px': FLY, 'moved_by': 'game'}, collision={'shape': 'circle', 'radius_px': 3, 'center': 'projectile_center'})
    if phase in ('arrow', 'arrow_start') and d.away: m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if phase == 'impact_wall': m.update(origin='projectile_center')
    if phase == 'impact': m['depth_relative_to'] = 'target'             # back = behind the enemy, front = before him
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_px': foot, 'radius_y_px': round(foot * K)})
    if extra: m.update(extra.get(phase, {}))
    return m


NEXT = {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'flames_up'), (6, 'small_fires')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 14)


SHOT, HIT, FLIGHT = 720, 1220, 500                                     # ms in the preview


def fb_timeline(d, NI_, NF_, NE__, len_=2600, end=2200):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY)
    return {'len': len_, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 50 * NI_ - 100}], 'moments': [250, 550, 750, 850, 1000, 1170, 1270, 1500, end - 100],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': HIT + 50 * NI_, 'until': end, 'pos': at}, {'part': 'residue_end', 'at': end, 'pos': at}]}


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
