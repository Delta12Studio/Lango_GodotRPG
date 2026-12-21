"""IIL - Frost Arc. Tier 3: a lance of frozen lightning. Splinters of ice fly into her one hand and lock into a white-hot knot, a thick violet-white lance cracks over to the enemy and on to a second one; in the next moment it has frozen into a ridge of big violet crystals with the current still running inside.
At every enemy it strikes a FREEZING BLAST goes off (34 px, the game's blast): a cluster of tall crystals shoots up round him, a ring of crystals bursts out of the ground round it, the frost runs out over the earth. The current dies, everything goes clear and pale, cracks and comes down in chunks; the frost stays a while and thaws.
From the original: that story and its colours (violet glass, white-hot lightning, clear blue ice at the end), the lance, the ridge with lightning inside, the crystals that shatter. Same brush and same joints as IL (read the top of IL.py), but everything thicker, taller and longer alive."""
from dirs import *
from fire8 import cyc
from sim import rotm
from arc import PARTS, END, heading, clips_for, away
from LLL import Zap, closed, VOLT, MAGV, volt, fork, forked, Roots, sparks
from ILL import gem, dart, Shards, RAMP, EDGE, CROSS, line_mask, RAZOR, LILAC, VIOLET, BLUE, WHT, pop
from III import GRAIN_, puffs
from I import Flower, grains, glints, snowburst
from IL import Chunks, Split, beam, stroke, knot, snaps, crackle, fallen, PALE, path as il_path
from L import free

ID, NAME, TIER = 'IIL', 'Frost Arc', 3
DIR_NO = {n: i for i, n in enumerate(DIRS)}
REACH, JUMP, ZB = 168, 64, 12                                          # px: first enemy (96 x 1.75); jump to the next one; height of the point of a body that the bolt hits
BLAST, MISS_R = 34, 58                                                 # px: the game's freezing blast at every enemy; the area wave of a miss
TONES = ('trail', 'projectile', 'front', 'impact')
CR = 12                                                                # frame in which a piece cracks; from here on it falls
NP, NC, NI, NF, NE_, NM = 17, 19, 24, 16, 10, 20                       # frames: piece of the bolt, cast, hit (with the blast), frost (loop), frost_end, miss
GO = 3                                                                 # cast frame in which the lance stands in the air
BRK = 13                                                               # the crystals of the blast break one picture after the bolt
PH = {'cast': (NC, 50, False), **{p: (NP, 50, False, 'any') for p in PARTS + [q.replace('bolt', 'lead') for q in PARTS]}, 'miss': (NM, 50, False), 'hit_1': (NI, 50, False, 'any'), 'hit_2': (NI, 50, False, 'any'), 'frost': (NF, 60, True, 'any'), 'frost_end': (NE_, 60, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'arc', 'body': 'cast_hold'}}


def unit(v): return v / (np.hypot(*v) + 1e-9)
def turn(v, a): return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


# ================================================================================================ THE PIECES OF THE BOLT
NARROW, OPEN = 17, 24                                                  # px from her hand: the first piece is a narrow hot stream up to NARROW and has opened into the full lance by OPEN
LEAD = [p.replace('bolt', 'lead') for p in PARTS]                      # the first piece of the lance from her hand, one for every piece
def lead_of(phase): return heading(phase.replace('lead', 'bolt')) if phase in LEAD else None
CALM = (3, 4, 5, 6)                                                    # on these headings a piece can be the second one of a cast toward the viewer and run past her boots: a small kink, no spike


@lru_cache(None)
def path(h, v):
    """start, kink, end of a piece (as IL); on the CALM headings the kink stands out only a little"""
    a, b, c = il_path(h, v)
    if h in CALM: t = (b @ c) / (c @ c); b = c * t + (b - c * t) * .3
    return a, b, c


@lru_cache(None)
def bars(h, v):
    """the crystals a piece is made of: two thick beams along the stroke, each runs on over the joint and shoots out over the kink like a horn; most kinks carry a tall spike on their outer side (the ridge), some a second, smaller one -> [(tip, tip, half width, seed)]"""
    r = np.random.default_rng(h * 57 + v * 311 + 19); a, b, c = path(h, v); out = []; num = h * 3 + v * 5; d1, d2 = unit(b - a), unit(c - b); far = (14, 9, 12, 16, 8, 13, 11)[num % 7]
    A = (a - d1 * 4.6, b + d1 * (far if v == 0 else 3.0), 4.8, num * 2); B = (b - d2 * (far if v else 3.0), c + d2 * (2.0 if v and h in (3, 4, 5) else 5.0), 4.8, num * 2 + 1); out += [A, B] if v else [B, A]
    m = unit(d1 - d2)
    if num % 3 != 2 and h not in CALM: out.insert(0, (b - m * 1.5, b + turn(m, r.uniform(-.30, .30)) * r.uniform(14, 19), 3.3, num + 60))
    if num % 4 == 1 and h not in CALM: s = a + (b - a) * .55 if np.hypot(*(b - a)) > np.hypot(*(c - b)) else b + (c - b) * .45; out.insert(0, (s, s + turn(m, (.55 if num % 2 else -.55)) * r.uniform(9, 12), 2.4, num + 90))
    return out


def along(P, z):
    """the first point of the polyline P that lies z px from its start -> (point, index of its segment)"""
    for i, (p, q) in enumerate(zip(P, P[1:])):
        if np.hypot(*q) >= z:
            lo, hi = 0.0, 1.0
            for _ in range(24): m = (lo + hi) / 2; lo, hi = (m, hi) if np.hypot(*(p + (q - p) * m)) < z else (lo, m)
            return p + (q - p) * lo, i
    return P[-1], len(P) - 2


@lru_cache(None)
def lbars(h, v):
    """the crystals of the first piece, out of her hand: thin needles up to NARROW px, a slimmer crystal on to the joint; the next piece is full. No spikes"""
    a, b, c = path(h, v); P = [a, b, c]; d1, d2 = unit(b - a), unit(c - b); X, i = along(P, NARROW); num = h * 3 + v * 5; out = []
    if i == 0: out += [(a + d1 * 2.5, X + d1 * .5, 1.4, num * 2), (X - d1 * 2.0, b + d1 * 2.0, 2.8, num * 2 + 1), (b - d2 * 2.0, c + d2 * 5.0, 3.0, num * 2 + 3)]
    else: out += [(a + d1 * 2.5, b + d1 * 1.5, 1.4, num * 2), (b - d2 * 1.5, X + d2 * .5, 1.4, num * 2 + 1), (X - d2 * 2.0, c + d2 * 5.0, 3.0, num * 2 + 3)]
    return out


def taper(st, L, fell=False):
    """the first piece: nothing of it lies wider than a narrow stream up to NARROW px from her hand (L = its paths), between NARROW and OPEN it opens. fell: what falls is gone near her hand"""
    y0, y1, x0, x1 = FY - OPEN - 2, FY + OPEN + 3, FX - OPEN - 2, FX + OPEN + 3; gx, gy = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; s_ = np.hypot(gx - FX, gy - FY); D = np.full(s_.shape, 99., np.float32)
    for P in L:
        for p, q in zip(P, P[1:]): d = q - p; t = np.clip(((gx - p[0]) * d[0] + (gy - p[1]) * d[1]) / (d @ d + 1e-6), 0, 1); np.minimum(D, np.hypot(gx - p[0] - t * d[0], gy - p[1] - t * d[1]), out=D)
    cut = (s_ < OPEN) & ((D > -1) if fell else (D > np.where(s_ < NARROW, 2.6, 2.6 + 4.4 * (s_ - NARROW) / (OPEN - NARROW))))
    for n, l in st.L.items():
        if LAYERS[n][2] >= 6 and LAYERS[n][0] != 'additive': l.a[y0:y1, x0:x1][cut] = 0


#       size of the crystals, their heat (see ILL: 0 clear ice, 1 trace of current, 2 violet, 3 white-hot, 4 pale before it breaks), current inside (4 the lance itself, 5 the lance going into ice), light on the ground
LIFE = ((0, 3, 4, .40), (.74, 3, 5, .36), (.95, 3, 3, .30), (1.08, 2, 3, .26), (1.03, 2, 3, .22), (1, 2, 2, .20), (1, 2, 2, .18), (1, 2, 2, .16), (1, 2, 1, .14), (1, 1, 1, .10), (1, 0, 0, .06), (1, 0, 0, .04), (1, 4, 0, .08))


def lance(h, v, f):
    """the crooked path of the lightning in a piece: close to the line, a little jitter; the same at both joints"""
    o = np.array([FX, FY], float); q = np.random.default_rng((h * 3 + v * 5) * 11 + f); P = [p + o for p in path(h, v)]; Q = [P[0]]
    for a, b in zip(P, P[1:]): d = b - a; n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * q.choice([-1, 1]); t = q.uniform(.28, .42); Q += [a + d * t + n * q.uniform(.8, 1.4), a + d * (t + q.uniform(.12, .30)) - n * q.uniform(.6, 1.3), b]
    return P, Q


def bolt(h, v, f, first=False):
    """0 the white-violet lance, 1 it bursts into crystals, white-hot, 2-8 violet ice with the current inside, 9-11 the current dies and it goes clear, 12 pale and cracked, then it falls. first: the piece that leaves her hand, see lbars() and taper()"""
    st = Stage(); st.mark('bolt_start', FX, FY); st.mark('bolt_end', FX + END[h][0], FY + END[h][1]); o = np.array([FX, FY], float); num = h * 3 + v * 5; B = lbars(h, v) if first else bars(h, v)
    if f <= CR:
        k, e, cur, lum = LIFE[f]; P, Q = lance(h, v, f)
        for p, q_, w, sd in B if k else ():
            m = (p + q_) / 2; pk = clamp(k * (1.25 if w > 4 else .9)) if f < 3 else k; beam(st.projectile, o + m + (p - m) * pk, o + m + (q_ - m) * pk, w * pk + .2, e, sd)
        V = np.array([clamp(.3 + .7 * (np.hypot(*(p - o)) - NARROW) / (OPEN - NARROW)) for p in Q]) if first else 1
        if cur == 4: stroke(st, Q, 4.6, VOLT, (1.1, .7, .35, 0) if first else (3.3, 2.2, 1.0, 0), np.array([1, .85, 1, 1.25, .85, 1, 1]) * V)
        elif cur == 5: stroke(st, Q, 2.8, (VOLT[0], VOLT[1], VOLT[2], VOLT[3]), (.8, .5, .3, 0) if first else (1.4, .9, .5, 0), np.array([1, .8, 1, 1.2, .8, 1, 1]) * V)
        elif cur: lay = st.impact; lay.line([tuple(p) for p in Q], RAZOR[1], 4) if cur == 3 else lay.line([tuple(p) for p in Q], RAZOR[1], 2) if cur == 2 else None; lay.line([tuple(p) for p in Q], WHT if cur > 1 else LILAC[2], 2 if cur == 3 else 1)
        if f == CR: crackle(st, B, num)
        if lum: z = .8 if first else .5; st.pool(FX + END[h][0] * z, FY + END[h][1] * z + 12, 18 if first else 26, VIOLET if e in (2, 3) else BLUE, lum * (.6 if first else 1))
        if 1 <= f <= 3 and not first:                                               # teeth of frost that fly off while it freezes: forward along the bolt, never far to the side, so none reaches her
            for i in range(4): r = np.random.default_rng(num * 7 + i); t = r.uniform(.1, .9); p = P[0] + (P[2] - P[0]) * t; e_ = P[2] - P[0]; a = math.atan2(e_[1], e_[0]) + r.choice([-1, 1]) * r.uniform(.15, .45); z = 8 + 5 * f * r.uniform(.6, 1.1); st.debris.line([(p[0] + math.cos(a) * z, p[1] + math.sin(a) * z), (p[0] + math.cos(a) * (z + 5 - f), p[1] + math.sin(a) * (z + 5 - f))], (WHT, LILAC[2], LILAC[1])[f - 1], 1)
        if first: taper(st, [np.array(P), np.array(Q)])
        return st
    fallen(st, B, f - CR, num, h, v)
    if first: taper(st, [], True)
    return st


# ================================================================================================ IN HER HAND
def cast(d, f):
    """0-2 splinters of ice fly into her palm from the free room round it and lock into a white-hot knot, grains of frost rush in; 3 the lance leaves the hand; while it hangs frozen in the air the current goes on in her palm, splinters stand round it and point the way; they break with the bolt. Nothing crosses her"""
    st = Stage(); x, y = d.hand_at(min(f, 2)); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = st.cast_back if d.away else st.cast; g = f - GO
    R = (1.8, 2.6, 3.2, 4.0, 3.6, 3.2, 3.0, 2.9, 2.8, 2.6, 2.4, 2.1, 1.8, 1.4, 1.0, 0, 0, 0, 0)[f]
    if f < 3: grains(lay, x, y, (.36, .68, .96)[f], 16, 37, (18, 32), math.atan2(y - FY + 26, x - FX))
    if f < 3:                                                          # the splinters that fly in, out of the free room round her hand
        for i in range(5):
            a = free(d, (i + .5) / 5); q = (34, 22, 9)[f] * (1, .85, 1.1, .9, 1.05)[i]; l = (9, 7, 10, 8, 7)[i] * (1, .95, .7)[f]
            if q > 7: dart(lay, x + math.cos(a) * q, y + math.sin(a) * q, l, 1.6, rotm(0, i * .7, math.atan2(math.cos(a), -math.sin(a))), 60 + i, 3 if f else 0, .3, .5, 4)
    s = 1 if d.hand[0] >= FX else -1
    if 2 <= f < GO + CR + 4:                                           # splinters of ice round the palm: they point the way the bolt went
        for i, t_ in enumerate((.18, .52, .86)):
            a = free(d, t_); L, w = (9, 8, 7)[i], (1.4, 1.3, 1.1)[i]; k = (.7, 1.0)[f - 2] if f < 4 else 1; e = 3 if f < 4 else 2 if g < 8 else 0 if g < CR else 4 if g == CR else 0; t = max(0, g - CR); sc = clamp(1 - t * .2); q = 4 + L * k * .5      # thin and small, they stay within about 13 px of the palm, out in the free room
            if sc > .45: dart(st.cast_back if i != 1 else lay, x + math.cos(a) * q, y + math.sin(a) * q + .9 * t * t, L * k * sc, w * (.5 + .5 * sc), rotm(0, i, math.atan2(math.cos(a), -math.sin(a)) + .2 * t * s), 40 + i, e, .3, .6, 4)
    if R:
        T = [(forked(50 + f // 2, x, y, 1, R + 3.5, f * .9, 3, .95), 1.0)] if 1 <= f < 11 else []
        for t, w in T: volt(st.cast_back, t, w, MAGV if f % 3 == 1 else VOLT, halo=(0, .6, 1.2), end=.3, hot=1 if f < 7 else .5)
        knot(st, x, y, R, f, ('cast_back',) * 4 if d.away and f < GO else ('cast',) * 4 if f < GO else TONES, VOLT if f < 11 else (VOLT[0], VOLT[1], LILAC[2], None), (2.2, 1.4, .6, 0) if f < 11 else (1.2, .5, -.3, 0))
    if 0 <= g < 3:                                                     # the release: thin needles of current shoot forward out of the free room round her hand, the lance itself stays narrow at the palm
        r = np.random.default_rng(23 + DIR_NO[d.name]); T = []
        for i, (t_, l) in enumerate(((.20, 16), (.80, 21))): a = free(d, t_ + r.uniform(-.05, .05)); l *= (1, 1.1, .8)[g]; T += fork(90 + i + 7 * DIR_NO[d.name], (x + math.cos(a) * 4, y + math.sin(a) * 4), (x + math.cos(a) * l, y + math.sin(a) * l), g, 2, .16, 0)
        volt(st.impact, T, (1.3, 1.1, .8)[g], VOLT, cut=(0, .2, .5)[g], hot=(1, .8, .5)[g], halo=(0, .5, 1.0), end=.3)
    behind(st, d, f)
    st.pool(x, y, (10, 12, 14, 18, 16, 15, 14, 13, 13, 12, 12, 11, 10, 9, 8, 7, 6, 5, 4)[f], VIOLET, (.16, .26, .34, .46, .36, .30, .26, .24, .22, .18, .15, .12, .08, .05, .02, 0, 0, 0, 0)[f], .9); return st


@lru_cache(None)
def her(dn, f):
    """her silhouette on the canvas in cast picture f: cast_forward 0 and 1, then all pictures of cast_hold together"""
    from poses import load
    F = load('cast_forward', dn)[f:f + 1] if f < 2 else load('cast_hold', dn); m = np.zeros((H, W), bool)
    for a in F: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = True
    return m


def behind(st, d, f):
    """nothing lies on her but the knot in her palm: facing away her hand reaches out beyond her head and whatever lies on her goes behind her (cast_back, in the order of the tones); in the other directions all that lies on her farther than 9 px from the hand goes behind her too"""
    M = her(d.name, f)
    if not d.away: x, y = d.hand_at(min(f, 2)); M = M & ((_gx - x) ** 2 + (_gy - y) ** 2 > 81)
    for n in ('trail', 'projectile', 'cast', 'front', 'impact'):
        l = st.L.get(n)
        if l is None: continue
        m = M & (l.a[..., 3] > 0)
        if m.any(): st.cast_back.a[m] = l.a[m]; l.a[m] = 0


# ================================================================================================ AT THE ENEMY: the freezing blast
#         dx, dy, length, half width, lean: the first ones stand behind him, the last ones low in front of his feet
CLU = (((3, -8, 56, 8.6, .10), (-15, -6, 43, 7.0, -.40), (18, -6, 36, 6.2, .50), (-24, 1, 23, 5.0, -.84), (25, 2, 18, 4.4, .90), (-11, 9, 17, 4.8, -.34), (11, 10, 13, 4.2, .30)),
       ((-5, -8, 50, 8.2, -.14), (15, -7, 47, 7.0, .32), (-19, -5, 32, 6.0, -.58), (25, 0, 24, 5.0, .78), (-26, 3, 16, 4.4, -.92), (10, 9, 18, 5.0, .36), (-8, 11, 12, 4.0, -.20)))
#         angle round him, distance (x BLAST), length, half width: the ring that bursts out of the ground, inner ones first
RING = (((-2.55, .56, 20, 4.4), (-.62, .58, 22, 4.6), (.55, .60, 16, 3.8), (2.55, .62, 17, 4.0), (-1.62, .60, 15, 3.6)),
        ((-2.95, .98, 15, 3.6), (-2.20, .94, 13, 3.2), (-1.30, 1.0, 14, 3.4), (-.25, .96, 16, 3.6), (.40, .92, 12, 3.0), (1.05, 1.0, 13, 3.2), (1.75, .95, 12, 3.0), (2.25, .98, 14, 3.4), (2.75, .90, 11, 3.0)))
ARMS = ((.25, 1.10), (.90, .86), (1.55, 1.12), (2.25, .88), (3.00, 1.16), (3.70, .84), (4.45, 1.06), (5.10, .90), (5.75, 1.08))


@lru_cache(None)
def flower(v=0): return Flower(89, 34, ARMS, .80) if v == 0 else Flower(97, MISS_R, ARMS, .76)
@lru_cache(None)
def veins(v): return Roots(260 + 7 * v, FX, FY, 46, 7, 1.7, r0=5, forks=2, jag=.15, low=.6)


def ring(v):
    """-> [(x, y, length, half width, lean, born)] of the ring crystals"""
    out = []
    for i, part in enumerate(RING):
        for j, (a, q, L, w) in enumerate(part): a += .12 * v * (1 if j % 2 else -1); x, y = FX + math.cos(a) * BLAST * q, FY + math.sin(a) * BLAST * q * K; out.append((x, y, L * (1 + .06 * v), w, .62 * math.cos(a) + .08 * (j % 2), .5 + i * .9 + .15 * (j % 3)))
    return out


@lru_cache(None)
def wreck(v):
    """the crystals snap into chunks that start exactly where they stood"""
    S = Chunks(330 + v); u = S.r.uniform; f = 0
    for j, (dx, dy, L, w, le) in enumerate(CLU[v]):
        n = 3 if L > 40 else 2 if L > 20 else 1
        for q in range(n): c = (q + .5) / n; h = L * .92 * c; sd = 1 if dx + 14 * math.sin(le) > 0 else -1; S.piece(f + .25 * (j % 3), FX + dx + math.sin(le) * h, FY + dy, math.cos(le) * h, sd * u(1.4, 4.4) * (.4 + .8 * c), u(-.8, 1.4), u(.8, 4.2) * (1 - .3 * c), L / n * u(.95, 1.1), w * u(.60, .74) * (1 - .18 * c), (0, j * .7 + q, le), (u(-.3, .3), u(-.3, .3), sd * u(.12, .40)), 2.7, u(1.6, 3.0), j * 10 + q + v * 100, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    for j, (x, y, L, w, le, _) in enumerate(ring(v)):
        sd = 1 if x > FX else -1; S.piece(f + .3 + .2 * (j % 3), x + math.sin(le) * L * .45, y, math.cos(le) * L * .45, sd * u(1.0, 2.6), u(-.6, 1.2), u(.6, 2.6), L * u(.85, 1.0), w * u(.60, .72), (0, j * .9, le), (u(-.3, .3), u(-.3, .3), sd * u(.12, .35)), 2.7, u(1.4, 2.6), 500 + j + v * 100, ((.5, .18), (.12, .42), (.4, .4))[j % 3])
    S.add(f, 9, FX, FY, (8, 34), (3, 7), (2, 7), (6, 11), (0, 6.28), 3.0, 10, 1.2); return S


def hit(v, f):
    """0 the lance bites: crooked forks burst out of the body, frost shoots over the ground; 1 tall crystals stand round him, white-hot, then violet with the current in them, a ring of crystals bursts out of the ground round them (the blast, 34 px); 9 the current dies, they go clear; 12 pale and cracked; 13 they come down in chunks"""
    st = Stage(); x, y = FX, FY - ZB; st.mark('impact_center', FX, FY); st.mark('body_center', x, y); flower().draw(st.ground, (12, 22, 31, 40, 80)[min(f, 4)])
    if f < 10: veins(v).crawl(st.ground, f, .46, hold=2, cols=LILAC)
    if f < BRK:
        cur = (0, 3, 3, 3, 3, 2, 2, 2, 2, 1, 0, 0, 0)[f]; st.shade(FX + 2, FY + 2, 30 * min(1, (f + 1) / 2), 12 * min(1, (f + 1) / 2))
        heat = lambda a: 3 if a < 1.4 else (2 if f < 9 else 1 if f < 10 else 0 if f < BRK - 1 else 4)
        G = [(dy, lambda j=j, dx=dx, dy=dy, L=L, w=w, le=le: gem(st.back if dy < 2 else st.front, FX + dx, FY + dy, L, w, le, 30 + v * 20 + j, pop(f + .55 - .28 * j, 1.14), heat(f - .28 * j) if f else 3, cur if L > 14 else 0, f, sides=6 if j == 0 else 5, tilt=.24, tip=.5 if j == 0 else .30)) for j, (dx, dy, L, w, le) in enumerate(CLU[v])]
        G += [(y_ - FY, lambda j=j, x_=x_, y_=y_, L=L, w=w, le=le, b=b: gem(st.back if y_ < FY + 2 else st.front, x_, y_, L, w, le, 200 + v * 20 + j, pop(f - b, 1.16, 1.6), heat(f - b), 1 if f - b < 6 and L > 14 else 0, f, sides=5, tilt=.30, tip=.34)) for j, (x_, y_, L, w, le, b) in enumerate(ring(v))]
        for _, fn in sorted(G, key=lambda q: q[0]): fn()
        if f == BRK - 1:
            for lay in (st.back, st.front): lay.a[(lay.a[..., :3] == EDGE[4]).all(-1), :3] = PALE
    else: wreck(v).draw(st, f - BRK + .6, NI - BRK + .4)
    if f < 4:                                                          # the burst: wide enough to swallow an end of the bolt that lies beside him
        volt(Split(st), forked(17 + v * 12, x, y, f, (32, 35, 32, 27)[f], (-2.5, -.8)[v], 7, .9), (3.6, 3.0, 2.0, 1.3)[f], VOLT, cut=(0, 0, .25, .55)[f], hot=(1, 1, 1, .5)[f], halo=(.9, 1.9, 3.0) if f < 2 else (.4, 1.1, 1.9), side=MAGV, end=.25)
        if f < 2: knot(st, x, y, (7.4, 5.4)[f], f + 7, TONES, VOLT, (3.4, 2.2, 1.1, 0))
    elif f < 10:                                                       # what is left of it runs over the frozen crystals
        volt(st.impact, forked(60 + v + f // 2, x, y - 6, f % 2, 22, f * 1.1, 3, .9), 1.3, MAGV if f // 2 % 2 else VOLT, halo=(0, .6, 1.2), hot=.8, end=.3)
    for _, fn in snowburst(st, f, [(0, 18, 6, 18, 40, (1.6, 3.8), 4, (0, 0)), (1, 10, 7, 26, 44, (1.4, 3.2), 3, (0, 0)), (BRK, 26, 8, 9, 36, (2.0, 5.0), 9, (0, 0))], 560 + 40 * v): fn()
    sparks(st.debris, 910 + v, 12, FX, FY - 8, f, 0); k = (.66, .64, .56, .48, .42, .38, .35, .32, .28, .24, .20, .16, .22, .14, .10, .08, .06, .05, .04, .03, .02, .01, 0, 0)[f]
    st.pool(FX, FY, 62 if f < 4 else 54, VIOLET if f < 10 else BLUE, k); return st


def frost(st, f, gone=0.0, loop=True):
    """frost on the ground (34 px), a last little arc hops over it now and then, cold sparkles"""
    flower().draw(st.ground, 999, gone, sheen=(f % NF) / NF if loop else None)
    if not loop: return
    glints(st.residue, f, NF, 7, 30)
    for j, age, life, r in cyc(f % NF, NF, 4, (3, 4.5), 88):
        a = r.uniform(0, 6.283); q = r.uniform(12, 22); x0, y0 = FX + math.cos(a) * q, FY + math.sin(a) * q * K; b = a + r.uniform(2.1, 2.9) * r.choice([-1, 1]); s = r.uniform(22, 32); volt(st.residue, fork(int(r.integers(9999)), (x0, y0), (x0 + math.cos(b) * s, y0 + math.sin(b) * s * K), int(age), 4, .16, 0), 1.1 * math.sin(math.pi * clamp(age / life * .8 + .15)), LILAC, halo=(0, .6, 1.2), end=.3)


# ================================================================================================ NOBODY THERE
ROW = ((0, 1, 42, 6.6), (9, -11, 23, 4.6), (15, 11, 30, 5.2), (27, -4, 34, 5.4), (34, 13, 16, 3.8), (42, -9, 20, 4.0), (52, 3, 17, 3.6))      # u along the cast, v beside it, length, half width
MR = (.14, .28, .40, .52, .63, .73, .82, .89, .94, .97, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)      # the game's area wave: four rings 150 ms apart, the last one 58 px
RINGM = ((-2.55, .56, 24, 4.8), (-1.45, .60, 20, 4.2), (-.35, .55, 26, 5.0), (.75, .58, 21, 4.4), (1.85, .60, 23, 4.6), (2.95, .56, 19, 4.0),
         (-2.95, .97, 16, 3.8), (-2.15, 1.0, 14, 3.4), (-1.30, .94, 17, 3.8), (-.45, 1.0, 15, 3.6), (.35, .96, 18, 4.0), (1.20, 1.0, 14, 3.4), (2.0, .95, 16, 3.8), (2.6, 1.0, 13, 3.2))      # angle, distance (x MISS_R), length, half width: two rings of crystals that burst out of the frost, the inner one first


def miss(d, f):
    """nobody in reach: the lance goes into the ground and the freezing wave runs out round the spot, as wide as the game's area wave (58 px): frost races over the earth, rings of crystals burst out of it one after the other, a streak of tall crystals breaks out along the cast. Violet, then clear; it sinks together and thaws"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - 3); flower(1).draw(st.ground, MISS_R * 1.3 * MR[f] if f < 10 else 99, clamp((f - 13) / 6.4)); lean = .55 * d.dx
    G = []
    for j, (u, v, L, w) in enumerate(ROW):
        t = f - u / 14; x, y = d.P(u, v); k = pop(t + .6, 1.15) if f < 12 else clamp(1 - (f - 11 + .25 * (j % 3)) / 6) ** .8; e = 3 if t < 1.2 else 2 if f < 8 else 1 if f < 9 else 0
        if k > .18: G.append((y, lambda x=x, y=y, L=L, w=w, j=j, k=k, e=e, v=v: (st.shade(x + 1, y + 1, w * 1.5 * min(1, k), w * .6 * min(1, k)), gem(st.at(y), x, y, L, w, lean + .35 * (1 if v > 0 else -1) * (d.dy if abs(d.dx) < .3 else .4 * -d.dy) + (.16 if j % 2 else -.12), 70 + j, k, e, (3 if f < 4 else 2 if f < 8 else 0) if L > 14 else 0, f, tilt=.26 + .12 * d.dy, tip=.26))))
    for j, (a, q, L, w) in enumerate(RINGM):
        r_ = MISS_R * q; t = f - 1 - r_ / 13; x, y = FX + math.cos(a) * r_, FY + math.sin(a) * r_ * K; k = pop(t, 1.16, 1.6) if f < 12 else clamp(1 - (f - 11 + .3 * (j % 3)) / 5) ** .8 * (1 if t > 0 else 0); e = 3 if t < 1.2 else 2 if f < 8 else 1 if f < 9 else 0
        if k > .18: G.append((y, lambda x=x, y=y, L=L, w=w, j=j, k=k, e=e, a=a: (st.shade(x + 1, y + 1, w * 1.4 * min(1, k), w * .5 * min(1, k)), gem(st.at(y), x, y, L, w, .72 * math.cos(a) + (.1 if j % 2 else -.1), 120 + j, k, e, 1 if f < 7 and L > 18 else 0, f, tilt=.30, tip=.34))))
    for _, fn in sorted(G, key=lambda q: q[0]): fn()
    if f < 4: volt(Split(st), [q for i, (u, v) in enumerate(((38, 2), (20, 19), (18, -20), (-8, 16))) for q in fork(66 + i, (FX, FY - 3), d.P(u, v), f, 3, .15, 1)], (3.4, 2.8, 1.9, 1.2)[f], VOLT, cut=(0, 0, .25, .55)[f], halo=(.8, 1.7, 2.7) if f < 2 else (.4, 1, 1.7), end=.3); knot(st, FX, FY - 3, (6.0, 4.4, 2.6, 1.2)[f], f + 3)
    for _, fn in snowburst(st, f, [(0, 14, 6, 12, 30, (1.5, 3.6), 4, (10 * d.dx, 9 * d.dy)), (2, 20, 7, 30, 62, (1.4, 3.2), 3, (0, 0))], 620): fn()
    sparks(st.debris, 940, 9, FX, FY, f); x, y = d.P(14); st.pool(x, y, 66, VIOLET if f < 9 else BLUE, (.60, .58, .50, .44, .40, .36, .32, .27, .22, .17, .13, .10, .08, .06, .05, .04, .03, .02, .01, 0)[f]); return st


# ================================================================================================
def draw(anim, d, phase, f):
    if anim == 'area':
        if phase == 'cast': return area_cast(d, f)
        if phase == 'ring': return area_ring(f)
        if phase == 'mark': return area_mark(f)
        if phase.startswith('erupt'): return hit(int(phase[-1]) - 1, f)
    q = heading(phase)
    if q: return bolt(*q, f)
    q = lead_of(phase)
    if q: return bolt(*q, f, True)
    if phase == 'cast': return cast(d, f)
    if phase == 'miss': return miss(d, f)
    if phase.startswith('hit'): return hit(int(phase[-1]) - 1, f)
    st = Stage(); st.mark('impact_center', FX, FY); frost(st, f, 0 if phase == 'frost' else (f + 1) / NE_, phase == 'frost'); return st


# preview: the first enemy stands in the direction of the cast (distance from her feet, sideways), the second one beside him (px on the screen)
FOES = {'E': ((120, 0), (46, 38)), 'W': ((120, 0), (-46, 38)), 'N': ((112, 0), (60, 8)), 'S': ((104, 6), (-58, 16)), 'NE': ((118, 0), (56, 30)), 'NW': ((118, 0), (-56, 30)), 'SE': ((112, 0), (60, -22)), 'SW': ((112, 0), (-60, -22))}
OUT, STEP_MS, HOP = 110, 6, 150                                        # ms after the cast at which the first piece starts; ms between two pieces: the lance and then the frost run out from her hand; ms from one enemy to the next


def foes(d): (u, v), (a, b) = FOES[d.name]; x, y = d.P(u, v); p = (round(x - FX), round(y - FY)); return p, (p[0] + a, p[1] + b)


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    p, q = foes(d); hand = (d.hand[0] - FX, d.hand[1] - FY); t0 = OUT; A = clips_for(hand, (p[0], p[1] - ZB), at=t0, delay=STEP_MS, side=away(hand, (p[0], p[1] - ZB))); A[0] = dict(A[0], part=A[0]['part'].replace('bolt', 'lead')); t1 = t0 + 50; B = clips_for((p[0], p[1] - ZB), (q[0], q[1] - ZB), at=t1 + HOP, delay=STEP_MS); t2 = t1 + HOP + 50; C = [{'part': 'cast', 'at': 0}] + A + B
    for n, (s, t) in enumerate(((p, t1), (q, t2))): e = t + NI * 50; C += [{'part': f'hit_{n + 1}', 'at': t, 'pos': s, 'any': True}, {'part': 'frost', 'at': e, 'until': e + NF * 60 * 2, 'pos': s, 'any': True}, {'part': 'frost_end', 'at': e + NF * 60 * 2, 'pos': s, 'any': True}]
    E = [{'png': f'enemies/slime/frame_{(j * 2 + k) % 6:03d}.png', 'pos': s, 'at': k * 130, 'until': k * 130 + 130} for j, s in enumerate((p, q)) for k in range(32)]
    return {'len': 4200, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (950, 'idle')], 'sprites': E, 'moments': [50, 100, 150, 200, 300, 500, 750, 1000, 2000], 'clips': C}


TONE_NOTE = 'the tones lie on four layers (trail, projectile, front, impact). Draw the same layer of ALL pieces of the bolt and of the burst before the next layer, as the order numbers say: then no joint can be seen'


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    q = heading(phase) or lead_of(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'strike'), (1, 'freezes'), (CR, 'cracks'), (CR + 1, 'falls')], 'height_above_ground_px': ZB, 'note': (f'the FIRST piece of the lance from her hand, used instead of bolt_{phase[5:]}: a narrow stream up to {NARROW} px from the hand that opens by {OPEN} px, so nothing wide lies on her. ' if phase in LEAD else '') + TONE_NOTE}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'anticipation'), (GO - 1, 'release', {'at_ms': OUT, 'starts_part': 'bolt pieces from the anchor emission to the enemy, or to the end of the reach if nobody is there'})], 'max_range_px': REACH, 'max_jump_px': JUMP, 'jumps': 1, 'jump_delay_ms': HOP, 'bolt_starts_ms': OUT, 'piece_delay_ms': STEP_MS, 'blast_radius_px': BLAST,
                                'note': 'lay the bolt from the anchor emission, with the side rule of lib/arc.py: clips_for(hand, target, side=away(hand, target)), so its first joint swings away from her body and no piece or splinter crosses her (only for the bolt that leaves the hand, not for the jump). Its FIRST piece is lead_XXy instead of bolt_XXy (same heading and shape): it is narrow at the hand. The jump uses only bolt_ pieces. Start every piece piece_delay_ms after the one before it: the frost then runs out from her hand. The game strikes all enemies of the chain in the same moment; the preview lets the jump follow ' + f'{HOP} ms later. ' + TONE_NOTE}
    if phase == 'miss': return {'origin': 'impact_center', 'next': None, 'events': [(0, 'ground_contact'), (1, 'damage_pulse'), (4, 'damage_pulse'), (7, 'damage_pulse'), (10, 'damage_pulse'), (NM - 1, 'ground_clear')], 'ground_footprint': {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': MISS_R, 'radius_y_px': round(MISS_R * K)},
                                'note': 'nobody in reach: lay the bolt from the hand to this point (end of the reach or a wall), with the same side rule: clips_for(hand, point, side=away(hand, point)), first piece lead_, and start this part one frame (50 ms) after its first piece. Its frost and rings of crystals grow with the game\'s area wave (radius 58, four rings 150 ms apart, the first 210 ms after the cast)'}
    foot = {'ground_footprint': {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': BLAST, 'radius_y_px': round(BLAST * K)}, 'origin': 'impact_center'}
    if phase.startswith('hit'): return {**foot, 'next': 'frost', 'events': [(0, 'impact'), (0, 'damage_pulse'), (1, 'frozen'), (2, 'blast_full_reach'), (BRK, 'crystal_breaks')], 'collision': None, 'aim_at': 'body_center', 'note': f'the bite of the lance AND the game\'s freezing blast (radius {BLAST}) at the feet of the enemy struck. Start it one frame (50 ms) after the first piece of the bolt that ends here. Layer back goes behind him, the others before him. ' + TONE_NOTE}
    return {**foot, 'next': 'frost_end' if phase == 'frost' else None, 'events': [(NE_ - 1, 'ground_clear')] if phase == 'frost_end' else [], 'note': 'what stays where the blast went off: frost on the ground. Repeat as long as wanted' if phase == 'frost' else ''}


VIEW = {'forward': ((340, 300), lambda dn: (round(170 - DIRS[dn][0] * 124), round(160 - DIRS[dn][1] * (118 if DIRS[dn][1] < 0 else 104))))}


# ================================================================================================ AREA: THE FROST ARC LEAPS ROUND HER FROM BODY TO BODY
# The game (cast_area, mayhem_wave.gd): four pulses centred on her, 150 ms apart, radius 26, 52, 78, 104. Her pose cast_area: the arm goes up (0-3) and comes down on frame 4 (222 ms).
# Story (the chain-and-erupt of Blazing Arc, in frost): splinters of ice fly into the hand she raises and lock into a white-hot knot, and small violet crystals mark every enemy in reach;
# when the arm comes down the lance of frozen lightning leaves her palm (lead pieces) for the nearest enemy and jumps on from body to body (bolt pieces), 150 ms apart, in time with the
# game's pulses. Every enemy it strikes is caught in the forward FREEZING BLAST: tall crystals shoot up round him, a ring of crystals bursts out of the ground, they go clear and break,
# the frost stays a while and thaws. The pulses themselves only show as a faint cold ring of light on the ground.
import FL as area_FL
from FFL import area_near, area_path
from arc import walk as area_walk
from L import slimes as area_slimes
area_THRUST, area_RAISE, area_RAISE1 = area_FL.area_THRUST, area_FL.area_RAISE, area_FL.area_RAISE1
area_R, area_NM, area_NRG, area_HOP = 104, 8, 12, 150                  # radius; pictures of the mark (a loop), of the pulse rings; ms from one enemy to the next
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'ring': (area_NRG, 50, False, 'any'), 'mark': (area_NM, 50, True, 'any'), **{p: (NP, 50, False, 'any') for p in PARTS + LEAD},
           'erupt_1': (NI, 50, False, 'any'), 'erupt_2': (NI, 50, False, 'any'), 'frost': (NF, 60, True, 'any'), 'frost_end': (NE_, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'arc_chain', 'body': 'cast_hold'}
VIEW['area'] = ((460, 330), lambda dn: (230, 200))


def area_cast(d, f):
    """0-3 splinters of ice fly into the hand she raises from the room beside it and lock into a white-hot knot, grains of frost rush in; 4 her arm comes down: the lance leaves the palm
    (lead piece, from the anchor emission), a little ring of frost dust puffs off the hand; 5-8 the knot dies. Nothing above her head: the raised hand is the highest point"""
    q = (area_RAISE1 if f < 2 else area_RAISE)[d.name] if f < 4 else (d.hand[0] - FX, d.hand[1] - FY); x, y = FX + q[0], FY + q[1]
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); ln = 'cast_back' if d.away else 'cast'; lay = getattr(st, ln); out = math.atan2(y - FY + 26, x - FX)
    if f < 4:
        grains(lay, x, y, (.30, .58, .82, 1.0)[f], 12, 37, (14, 26), out)
        for i in range(4):                                             # the splinters that fly in, from her open side and from below the hand, never from above her head
            a = out + (-1.1, -.35, .4, 1.15)[i] + (.5 if math.sin(out) < -.5 else 0) * (1 if math.cos(out) > 0 else -1); r_ = (26, 18, 11, 5)[f] * (1, .85, 1.1, .9)[i]; l = (8, 7, 9, 7)[i] * (1, .95, .8, .5)[f]
            if r_ > 6 and y + math.sin(a) * r_ > FY - 50: dart(lay, x + math.cos(a) * r_, y + math.sin(a) * r_, l, 1.5, rotm(0, i * .7, math.atan2(math.cos(a), -math.sin(a))), 60 + i, 3 if f else 0, .3, .5, 4)
    R = (1.4, 2.2, 3.0, 3.6, 3.0, 2.0, 1.3, .7, 0)[f]
    if 1 <= f < 7: volt(lay, forked(50 + f // 2, x, y, 1, R + 5, f * .9, 3, .95), .8, MAGV if f % 3 == 1 else VOLT, halo=(0, .5, 1.0), end=.3, hot=1 if f < 5 else .5)
    if R: knot(st, x, y, R, f, (ln,) * 4, VOLT if f < 6 else (VOLT[0], VOLT[1], LILAC[2], None), (2.2, 1.4, .6, 0) if f < 6 else (1.1, .4, -.3, 0))
    if f in (4, 5):                                                    # frost dust puffs off the hand as the lance leaves it
        r = np.random.default_rng(700 + f)
        for j in range(9):
            a = r.uniform(0, 6.283); z = (5, 9)[f - 4] + r.uniform(0, 3); px, py = x + math.cos(a) * z, y + math.sin(a) * z * .8
            if py > FY - 50: lay.line([(px, py), (px + .4, py)], WHT if f == 4 else LILAC[2], 1)
    st.pool(x, y, (10, 13, 16, 19, 18, 14, 11, 9, 7)[f], VIOLET, (.10, .16, .22, .28, .28, .14, .07, .03, 0)[f], .9); return st


def area_mark(f):
    """a loop: two small violet crystals stand on the ground at the sides of a marked enemy (never over its body), a thread of current flickers in them, a faint cold light under it"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB)
    for j, (dx, dy, L, w, le) in enumerate(((-15, 1, 14, 3.2, -.40), (15, 2, 11, 2.8, .44), (-10, 4, 7, 2.2, -.16))):
        gem(st.back if dy < 2 else st.front, FX + dx, FY + dy, L * (1 + .05 * math.sin(f * 2 * math.pi / area_NM + j)), w, le, 640 + j, 1.0, 2, 1 if (f + 3 * j) % 4 < 2 else 0, f, sides=5, tilt=.30, tip=.36)
    for j, (dx, L, le) in enumerate(((-15, 14, -.40), (15, 11, .44))):    # a spark hops off the tip of a crystal now and then, outwards, never over the body
        if (f + 4 * j) % area_NM in (1, 2): x0, y0 = FX + dx + math.sin(le) * L * .9, FY - math.cos(le) * L * .9; s = 1 if dx > 0 else -1; volt(st.front, fork(660 + f + 9 * j, (x0, y0), (x0 + s * 7, y0 - 4), f, 2, .2, 0), .6, VOLT, halo=(0, .4, .8), end=.4, hot=.8)
    st.pool(FX, FY, 15, VIOLET, .16 + .04 * math.sin(f * 2 * math.pi / area_NM), .9); return st


def area_ring(f):
    """the game's four pulses (26, 52, 78, 104 px, 150 ms apart): only a faint, broken ring of cold light on the ground, never a hoop, never under her feet"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); q = None
    u, v = _gx - FX, (_gy - FY) / K; a = np.arctan2(v, u) / 6.28318; Rg = np.hypot(u, v)
    from fire8 import wavp
    for k in range(4):
        g = f - 3 * k
        if not 0 <= g < 4: continue
        Rk = 26 * (k + 1) + 3 * g; L = (.12, .10, .06, .02)[g] * (1 + .25 * (k == 3)); band = L * np.exp(-((Rg - Rk) / (5 + 1.5 * g)) ** 2) * np.clip(.35 + .9 * wavp(70 + k, a * (7 + 3 * k), 1.5 + g * .3, 7 + 3 * k, 8), 0, 1) * (Rg > 22)
        q = band if q is None else np.maximum(q, band)
    if q is not None:
        if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
        st.glow += (np.digitize(q, (.02, .045, .07, .095)) / 4.0 * .12)[..., None] * np.float32((120, 96, 255))
    return st


def area_ends(a, b, side=0):
    """where the last piece of a bolt from a to b really ends"""
    q = area_walk(*a, *b, side); return (q[-1][1] + END[q[-1][0]][0], q[-1][2] + END[q[-1][0]][1]) if q else a


def area_chain(hand, P):
    """-> [(from, to, side, enemy)]: the lance from the hand to the first enemy (side = away: it swings away from her body), then from the END of each bolt straight on to the next enemy (side 0)"""
    b = (P[0][0], P[0][1] - ZB); s_ = away(hand, b); out = [(hand, b, s_, 0)]; e = area_ends(hand, b, s_)
    for i, p in enumerate(P[1:], 1): c = (p[0], p[1] - ZB); out.append((e, c, 0, i)); e = area_ends(e, c)
    return out


@lru_cache(None)
def area_foes(dn):
    """preview: four enemies round her, none just in front of or behind her (a blast there would stand on her). The first near where she points, on the side of her hand; the lance runs
    down that side, crosses far in front of her to the other side and runs up it. No leg comes near her (area_near: 26 px to her sides, from 112 px above her feet to 46 below them)"""
    d = Dir(dn); hand = (d.hand[0] - FX, d.hand[1] - FY); g = math.atan2(d.dy / K, d.dx); sg = 1 if hand[0] > 0 else -1
    def pt(a, r): return (round(math.cos(g + math.radians(a)) * r), round(math.sin(g + math.radians(a)) * r * K))
    def good(P): return all(math.dist(p, q) > 42 for i, p in enumerate(P) for q in P[i + 1:]) and not any(area_near(area_path(a, b, s), hand if k == 0 else None) for k, (a, b, s, _) in enumerate(area_chain(hand, P)))
    first = [q for a in (0, 20, -20, 40, -40, 60, -60, 80, -80) for r in (76, 84, 92) for q in [pt(a, r)] if q[0] * sg >= 72]      # the ring of the blast reaches 34 px and its crystals lean out 10 px more: none may stand at her hand
    for e1 in first:
        for e2 in ((72, 60), (88, 30), (92, -8), (66, 58)):
            for e3 in ((-44, 62), (-52, 60), (-36, 63)):
                for e4 in ((-92, 4), (-84, -30), (-94, 22)):
                    P = (e1, (e2[0] * sg, e2[1]), (e3[0] * sg, e3[1]), (e4[0] * sg, e4[1]))
                    if good(P): return P
    return (first[0],)


def area_timeline(d):
    P = area_foes(d.name); h = (d.hand[0] - FX, d.hand[1] - FY); T = [272 + area_HOP * i for i in range(len(P))]; C = [{'part': 'cast', 'at': 0}, {'part': 'ring', 'at': 222, 'any': True}]
    for k, (a, b, g, i) in enumerate(area_chain(h, P)): C += [dict(c, part=c['part'].replace('bolt', 'lead')) if k == 0 and j == 0 else c for j, c in enumerate(clips_for(a, b, at=T[i] - 50, delay=STEP_MS, side=g))]
    for i, (p, t) in enumerate(zip(P, T)):
        e = t + NI * 50; C += [{'part': 'mark', 'at': 100 + 40 * i, 'until': t, 'pos': p, 'any': True}, {'part': 'erupt_1' if p[0] < 0 else 'erupt_2', 'at': t, 'pos': p, 'any': True},
                               {'part': 'frost', 'at': e, 'until': e + NF * 60, 'pos': p, 'any': True}, {'part': 'frost_end', 'at': e + NF * 60, 'pos': p, 'any': True}]
    return {'len': 3600, 'moments': [50, 150, 222, 272, 372, 472, 622, 822, 1100, 1500, 2000, 2600], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1000, 'idle')], 'sprites': area_slimes(list(P), T, 28), 'clips': C}


def area_meta(d, phase):
    if heading(phase) or lead_of(phase): return meta('forward', d, phase)      # the pieces of the lance are the forward ones: same anchors, events and rules
    if phase in ('frost', 'frost_end'): return meta('forward', d, phase)
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (4, 'release', {'starts_part': 'the lance: lead piece from the anchor emission to the first enemy, then bolt pieces from body to body'}), (5, 'strike')],
                                'note': f'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 lay the lance from the anchor emission to the nearest enemy (walk/clips_for with side = away(hand, target), delay {STEP_MS} ms, its FIRST piece lead_XXy instead of bolt_XXy), '
                                        f'then let it jump on from the END of each bolt to the next enemy (side 0), {area_HOP} ms apart, up to four enemies; the pieces of each leg start 50 ms before its erupt. ' + TONE_NOTE}
    if phase == 'ring': return {'origin': 'caster_feet', 'next': None, 'events': [(3 * k, 'damage_pulse', {'ring_radius_px': 26 * (k + 1)}) for k in range(4)] + [(area_NRG - 1, 'ground_clear')], 'ground_footprint': {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)},
                                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [0, 3, 6, 9]}, 'note': 'start it at 222 ms (frame 4 of cast). Only light (glow): a faint broken ring of cold light on each of the game\'s pulses, 150 ms apart; the game hurts first at 210 ms'}
    if phase == 'mark': return {'origin': 'impact_center', 'next': None, 'events': [], 'note': 'on every enemy in reach, from about 100 ms (a little later for each one) until its erupt starts. Small crystals at its sides, never over the body'}
    m = meta('forward', d, 'hit_1' if phase == 'erupt_1' else 'hit_2')
    return {**m, 'note': 'at the enemy the lance strikes, in the same moment its last piece arrives (50 ms after the pieces of its leg start): the forward freezing blast. erupt_1 throws its burst up and to the LEFT, erupt_2 up and to the RIGHT: '
                         'use erupt_1 for an enemy left of her and erupt_2 for one right of her, so the burst never flies toward her. Then frost (one loop) and frost_end, as in forward'}
