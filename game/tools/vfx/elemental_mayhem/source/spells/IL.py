"""IL - Freezing Arc. Tier 2: a bolt of lightning that freezes in the air. Frost and sparks gather in her one hand, the white bolt cracks over to the enemy and on to a second one; in the next moment it has turned to ice:
a zig-zag of violet crystals with the current still running inside. Ice shoots up round the two who were hit. Then the current dies, the crystals go pale and blue, crack, and the whole arc comes down in pieces.
THE BOLT is laid out of the pieces of lib/arc.py. Nobody sees the joints, because
  * each piece has its one hard kink in the middle of itself (shape a on one side of the line, shape b on the other): the long strokes run straight through the joints;
  * the ice is a chain of long crystals that all run on over each other, at a joint exactly as at a kink: a joint looks like any other place;
  * the lightning has its four tones on four layers (trail, projectile, front, impact): the game draws layer by layer, so the strokes of all pieces melt into one. Later the ice lies on projectile and the current on impact."""
from dirs import *
from sim import rotm
from arc import PARTS, END, heading, clips_for, away
from LLL import Zap, closed, VOLT, MAGV, volt, fork, forked, Roots, sparks
from ILL import gem, dart, Shards, RAMP, EDGE, CROSS, line_mask, RAZOR, LILAC, VIOLET, BLUE, WHT, pop
from III import GRAIN_, puffs
from I import Flower, grains, glints, snowburst

ID, NAME, TIER = 'IL', 'Freezing Arc', 2
REACH, JUMP, ZB = 130, 64, 12                                          # px: first enemy; jump to the next one; height of the point of a body that the bolt hits
TONES = ('trail', 'projectile', 'front', 'impact')
CR = 9                                                                # frame in which a piece cracks; from here on it falls
NP, NC, NI, NF, NE_, NM = 14, 16, 21, 16, 10, 16                       # frames: piece of the bolt, cast, hit, frost (loop), frost_end, miss
GO = 3                                                                # cast frame in which the bolt stands in the air; its pieces start a little earlier, see OUT
PH = {'cast': (NC, 50, False), **{p: (NP, 50, False, 'any') for p in PARTS}, 'miss': (NM, 50, False), 'hit_1': (NI, 50, False, 'any'), 'hit_2': (NI, 50, False, 'any'), 'frost': (NF, 60, True, 'any'), 'frost_end': (NE_, 60, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'arc', 'body': 'cast_hold'}}


# ================================================================================================ TOOLS
PALE = (47, 103, 200)                                                  # rim of the pale ice just before it breaks


class Chunks(Shards):
    """broken ice that falls: pale for a moment, then clear blue. It tips over, lies flat and melts. n = frames until all of it is gone"""
    def draw(s, st, f, n):
        out = []
        for f0, x, y, z, vx, vy, vz, L, w, a, sp, g, melt, sd, ends in s.A:
            k = f - f0
            if k < 0: continue
            T = (vz + math.sqrt(vz * vz + 2 * g * z)) / g; vb = min(3.2, (g * T - vz) * .24); T2 = 2 * vb / g; t = min(k, T); h = z + vz * t - .5 * g * t * t; go = t
            if k > T: t2 = min(k - T, T2); h = vb * t2 - .5 * g * t2 * t2; go = T + t2 * .45
            q = min(1 - clamp((k - T - T2) / melt), (n - f) / 4)
            if q < .30: continue
            A = a + sp * t; l, w_ = L * (.50 + .50 * q), w * (.45 + .55 * q)
            if k > T: A = A + (np.array([round(A[0] / math.pi) * math.pi, A[1], (math.floor(A[2] / math.pi) + .5) * math.pi + .35 * math.sin(sd)]) - A) * clamp((k - T) / max(1.6, T2))
            out.append((y + vy * go, x + vx * go, max(0, h), l, w_, rotm(*A), sd, ends))
        for Y, X, h, l, w_, R, sd, ends in sorted(out, key=lambda q: q[0]): near = clamp(1 - h / 40); st.shade(X, Y + 1, l * (.28 + .2 * near), max(1.6, l * .13)); dart(st.debris, X, Y - h - w_ * .6, l, w_, R, sd, 0, *ends, 5 if w_ > 4 else 4)


class Split:
    """takes the place of a layer: every colour of the lightning goes to the layer of its tone"""
    def __init__(s, st): s.st = st
    def put(s, m, c): i = next((c_.index(tuple(c)) for c_ in (list(map(tuple, VOLT)), list(map(tuple, MAGV)), list(map(tuple, RAZOR)), list(map(tuple, LILAC))) if tuple(c) in c_), 1); getattr(s.st, TONES[i]).put(m, c)


def poly(P): im = Image.new('1', (W, H)); ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in P], fill=1, outline=1); return np.array(im)


def beam(lay, p, q, w, e, seed=0):
    """a long crystal from tip p to tip q, half width w: straight hard edges, a slanting point at each end, one ridge along it. The face towards the light (upper left) is pale, the other one deep"""
    p, q = np.array(p, float), np.array(q, float); L = float(np.hypot(*(q - p)))
    if L < 4 or w < .8: return
    r = np.random.default_rng(seed); d = (q - p) / L; n = np.array([-d[1], d[0]]); n = n if n @ (-.50, -.86) > 0 else -n; up = float(n @ (-.50, -.86)); C = RAMP[e] if e != 4 else (*RAMP[0][2:5], RAMP[0][4], WHT, WHT); a, b, c, g = r.uniform(1.0, 1.6), r.uniform(2.2, 3.2), r.uniform(1.0, 1.6), r.uniform(2.2, 3.2)      # how long the slants of the two points are
    if r.random() < .5: a, b = b, a
    if r.random() < .5: c, g = g, c
    at = lambda s, t: p + d * min(max(s, 0), L) + n * t; m = min(1, L / (4.8 * w)); a, b, c, g = (x * w * m for x in (a, b, c, g)); t0, t1, k = r.uniform(-.25, .25) * w, r.uniform(-.25, .25) * w, r.uniform(-.10, .25) * w
    M = poly([at(0, t0), at(a, w), at(L - c, w), at(L, t1), at(L - g, -w), at(b, -w)]); lay.put(cv2.dilate(M.astype(np.uint8), CROSS) > 0, PALE if e == 4 else EDGE[e])
    lay.put(M, C[2 if up > .55 else 1]); lay.put(poly([at((a + b) / 2, k), at(L - (c + g) / 2, k), at(L - g, -w * .55), at(b, -w * .55)]) & M, C[3 if up > .55 else 2])      # deep face, with the light that comes through from the other side
    lay.put(poly([at(0, t0), at(a, w), at(L - c, w), at(L, t1), at(L - (c + g) / 2, k), at((a + b) / 2, k)]) & M, C[4 if up > .40 else 3]); lay.put(poly([at(L - c, w), at(L, t1), at(L - (c + g) / 2, k)]) & M, C[3 if d[0] + d[1] > 0 else 5])
    lay.put(line_mask([at(a, w - .4), at(L - c, w - .4)], 1) & M, C[5]); lay.put(line_mask([at(0, t0), at((a + b) / 2, k)], 1) & M, C[5])


def stroke(st, P, w, cols=VOLT, g=(2.7, 1.7, .75, 0), V=None):
    """a stroke of lightning on the tone layers, cut off round and at full width at both ends"""
    V = np.ones(len(P)) if V is None else np.asarray(V, float)
    for l, e, c in zip(TONES, g, cols):
        if c is None or w + e < .5: continue
        q = w * V + 2 * e; Z = Zap().rib(P, q)
        for p, r in ((P[0], q[0] / 2), (P[-1], q[-1] / 2)):
            if r >= 1: Z.blob([(p[0] + math.cos(t) * r, p[1] + math.sin(t) * r) for t in np.arange(8) * math.pi / 4 + .39])
        getattr(st, l).put(closed(Z.mask()), c)


# ================================================================================================ THE PIECES OF THE BOLT
@lru_cache(None)
def path(h, v):
    """start, kink, end of a piece"""
    r = np.random.default_rng(h * 31 + v * 977 + 5); e = np.array(END[h], float); n = np.array([-e[1], e[0]]) * (1 if v == 0 else -1); u = r.uniform(.30, .42) if v == 0 else r.uniform(.58, .70); o = r.uniform(.27, .38)
    if v == 0 and h in (5, 6, 7): u, o = r.uniform(.52, .58), r.uniform(.15, .19)      # cast towards the viewer these follow the first piece right in front of her boots: they go down first, then aside
    return np.zeros(2), e * u + n * o, e


@lru_cache(None)
def bars(h, v):
    """the crystals a piece is made of: two beams along the stroke, each runs on over the joint and shoots out over the kink like a horn; some kinks carry one more spike -> [(tip, tip, half width, seed)]"""
    r = np.random.default_rng(h * 57 + v * 311 + 9); a, b, c = path(h, v); out = []; num = h * 3 + v * 5; u = lambda p, q: (q - p) / np.hypot(*(q - p)); d1, d2 = u(a, b), u(b, c); far = (12, 8, 10, 14, 7, 11, 9)[num % 7]
    A = (a - d1 * 3.5, b + d1 * (far if v == 0 else 2.5), 3.5, num * 2); B = (b - d2 * (far if v else 2.5), c + d2 * (1.5 if v and h in (3, 4, 5) else 4), 3.5, num * 2 + 1); out += [A, B] if v else [B, A]
    if num % 4 == 0: m = d1 - d2; m = m / np.hypot(*m); z = r.uniform(-.35, .35); m = np.array([m[0] * math.cos(z) - m[1] * math.sin(z), m[0] * math.sin(z) + m[1] * math.cos(z)]); out.insert(0, (b, b + m * r.uniform(9, 13), 2.2, num + 60))
    return out


#       size of the crystals, their heat (see ILL: 0 clear ice, 1 trace of current, 2 violet, 3 white-hot, 4 pale before it breaks), current inside, light on the ground
LIFE = ((0, 3, 4, .30), (.82, 3, 4, .28), (1.06, 2, 3, .24), (1, 2, 3, .20), (1, 2, 2, .18), (1, 2, 2, .17), (1, 2, 1, .14), (1, 1, 1, .10), (1, 0, 0, .05), (1, 4, 0, .10))


def bolt(h, v, f):
    """0 the white bolt, 1 it bursts into crystals, white-hot, 2-6 violet ice with the current inside, 7, 8 the current dies and it goes blue, 9 pale and cracked, then it falls"""
    st = Stage(); st.mark('bolt_start', FX, FY); st.mark('bolt_end', FX + END[h][0], FY + END[h][1]); o = np.array([FX, FY], float); num = h * 3 + v * 5; B = bars(h, v)
    if f <= CR:
        k, e, cur, lum = LIFE[f]; q = np.random.default_rng(num * 11 + f); P = [p + o for p in path(h, v)]
        for p, q_, w, sd in B if k else (): m = (p + q_) / 2; beam(st.projectile, o + m + (p - m) * k, o + m + (q_ - m) * k, w * k + .2, e, sd)
        Q = [P[0]]
        for a, b in zip(P, P[1:]): d = b - a; n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * q.choice([-1, 1]); t = q.uniform(.28, .42); Q += [a + d * t + n * q.uniform(1.2, 2.0), a + d * (t + q.uniform(.12, .30)) - n * q.uniform(1.0, 1.9), b]
        if cur == 4: stroke(st, Q, (2.6, 2.9)[f], VOLT, ((2.1, 1.3, .6, 0), (2.4, 1.5, .7, 0))[f], [1, .8, 1, 1.35, .8, 1, 1])
        elif cur: lay = st.impact; lay.line([tuple(p) for p in Q], RAZOR[1], 3) if cur == 3 else None; lay.line([tuple(p) for p in Q], WHT if cur > 1 else LILAC[2], 1)
        if f == CR: crackle(st, B, num)
        if lum: st.pool(FX + END[h][0] / 2, FY + END[h][1] / 2 + 15, 30, VIOLET if e in (2, 3) else BLUE, lum)
        if 1 <= f <= 3:                                               # needles of frost that fly off while it freezes: forward along the bolt, never far to the side, so none reaches her
            for i in range(3): r = np.random.default_rng(num * 7 + i); t = r.uniform(.1, .9); p = P[0] + (P[2] - P[0]) * t; e_ = P[2] - P[0]; a = math.atan2(e_[1], e_[0]) + r.choice([-1, 1]) * r.uniform(.15, .45); z = 6 + 4.5 * f * r.uniform(.6, 1.1); st.debris.line([(p[0] + math.cos(a) * z, p[1] + math.sin(a) * z), (p[0] + math.cos(a) * (z + 4 - f), p[1] + math.sin(a) * (z + 4 - f))], (WHT, LILAC[2], LILAC[1])[f - 1], 1)
        return st
    fallen(st, B, f - CR, num, h, v); return st


def snaps(sd, L): r = np.random.default_rng(sd + 500); return (0, r.uniform(.30, .42) if r.random() < .5 else r.uniform(.58, .70), 1) if L > 17 else (0, 1)      # where a beam breaks


def crackle(st, B, num):
    """dark cracks across the pale crystals, where they will break"""
    for p, q, w, sd in B:
        L = np.hypot(*(q - p)); d = (q - p) / L; n = np.array([-d[1], d[0]])
        for t in snaps(sd, L)[1:-1]: c = np.array([FX, FY]) + p + d * L * t; st.front.line([tuple(c + n * w + d * 1.6), tuple(c + d * .4), tuple(c - d * .8), tuple(c - n * w + d * 1.2)], RAMP[0][1], 1)


def fallen(st, B, k, num, h, v):
    """the pieces: the beams snap, they start exactly where they hung, turn over and fall about 20 px, melting; a little snow goes with them. They drift on in the direction of the bolt and to the side of the kink, so from her hand they always fall away from her"""
    e = np.array(END[h], float) / 24; n = np.array([-e[1], e[0]]) * (1 if v == 0 else -1); push = e * 1.7 + n * 1.3
    for i, (p, q, w, sd) in enumerate(B):
        r = np.random.default_rng(sd + 700); L = np.hypot(*(q - p)); d = (q - p) / L; c = snaps(sd, L); az = math.atan2(d[0], -d[1])
        for j, (u0, u1) in enumerate(zip(c, c[1:])):
            t = k + r.uniform(-.3, .7); sp = r.uniform(.10, .32) * r.choice([-1, 1]); vx, vy = push + r.uniform(-.8, .8, 2); sc = clamp(1.12 - .155 * t); l = L * (u1 - u0) * sc; m = p + d * L * (u0 + u1) / 2
            if sc < .40 or l < 4: continue
            dart(st.debris, FX + m[0] + vx * t, FY + m[1] + (vy - 1.2) * t + 1.08 * t * t, l * 1.05, w * .95 * (.35 + .65 * sc), rotm(.3 * t * sp, r.uniform(0, 6) + .2 * t, az + sp * t), sd + j * 7, 0, *((.5, .5) if len(c) == 2 else (.62, .14) if j == 0 else (.14, .62)), 4)
    for i in range(4):
        r = np.random.default_rng(num * 3 + i + 70); t = k - 1 + r.uniform(0, 1); u = r.uniform(.3, 1); x, y = FX + END_(num)[0] * u + r.uniform(-3, 3) + push[0] * t, FY + END_(num)[1] * u + r.uniform(-3, 3) + push[1] * t + .5 * t * t
        if 0 <= t < r.uniform(2.4, 4.2): st.debris.line([(x, y), (x + r.choice([-1, 1]), y + 1)], GRAIN_[min(len(GRAIN_) - 1, 1 + i % 2)], 1)


def END_(num): return next(END[h] for h in range(16) for v in (0, 1) if h * 3 + v * 5 == num)


# ================================================================================================ IN HER HAND
def knot(st, x, y, R, f, lays=TONES, cols=VOLT, g=(2.8, 1.8, .9, 0)):
    """a ragged white-hot knot of current"""
    r = np.random.default_rng(31 + f); A = np.linspace(0, 6.283, 10)[:-1]; q = np.where(np.arange(9) % 2, r.uniform(1.0, 1.35, 9), r.uniform(.60, .88, 9))
    for l, e, c in zip(lays, g, cols):
        if c is not None and R + e > .6: getattr(st, l).put(closed(Zap().blob([(x + math.cos(a) * (R * u + e), y + math.sin(a) * (R * u + e)) for a, u in zip(A, q)]).mask()), c)


def off(d): a = (d.hand[0] - FX, d.hand[1] - FY); return away(a, (a[0] + d.dx * 100, a[1] + d.dy * 100))      # side of the cast on which her body is not (1 or -1)


def cast(d, f):
    """0, 1 sparks and grains of frost rush into the palm, splinters of ice stand round it; 2 the knot is full; 3 the bolt leaves the hand; while it hangs frozen in the air the current goes on in her palm; 12 it breaks. Splinters and sparks stand only ahead of the hand and on the side where she is not: nothing may cross her"""
    st = Stage(); s = off(d); x, y = d.hand_at(min(f, 2)); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = st.cast_back if d.away else st.cast; g = f - GO
    R = (1.5, 2.6, 3.3, 4.3, 3.6, 2.7, 2.4, 2.6, 2.2, 1.8, 1.3, .9)[f] if f < 12 else 0
    if f < 3: grains(lay, x, y, (.36, .68, .96)[f], 12, 37, (15, 27), math.atan2(y - FY + 26, x - FX))
    if 1 <= f < GO + CR + 4:                                            # splinters of ice round the palm: they point the way the bolt will go
        for i, (b, L, w) in enumerate(((s * 1.30, 12, 2.3), (s * .62, 10, 2.1), (s * 1.95, 8, 1.8))):
            k = (.55, .95, 1.1)[f - 1] if f < 4 else 1; e = 3 if f < 4 else 2 if g < 7 else 0 if g < CR else 4 if g == CR else 0; a = d.ang + b; t = max(0, g - CR); sc = clamp(1 - t * .2); q = 4.5 + L * k * .5
            if sc > .45: dart(st.cast_back if i < 2 else lay, x + math.cos(a) * q, y + math.sin(a) * q + .9 * t * t, L * k * sc, w * (.5 + .5 * sc), rotm(0, i, math.atan2(math.cos(a), -math.sin(a)) + .2 * t * (1 if b > 0 else -1)), 40 + i, e, .3, .6, 4)
    if R:
        T = [(forked(50 + f // 2, x, y, 1, R + 6.5, f * .9, 3, .95), 1.2)] if 1 <= f < 9 else []
        for t, w in T: volt(st.cast_back, t, w, MAGV if f % 3 == 1 else VOLT, halo=(0, .6, 1.2), end=.3, hot=1 if f < 6 else .5)
        knot(st, x, y, R, f, ('cast_back',) * 4 if d.away and f < GO else ('cast',) * 4 if f < GO else TONES, VOLT if f < 9 else (VOLT[0], VOLT[1], LILAC[2], None), (2.6, 1.7, .8, 0) if f < 9 else (1.4, .6, -.3, 0))
    if 0 <= g < 2: volt(Split(st), [q for i, (b, l) in enumerate(((s * .85, 17), (s * .38, 15), (s * 1.7, 10))) for q in fork(90 + i, (x, y), (x + math.cos(d.ang + b) * l, y + math.sin(d.ang + b) * l), g, 2, .15, 0)], (2.2, 1.5)[g], VOLT, halo=(.5, 1.2, 2.0), end=.1)
    st.pool(x, y, (12, 16, 20, 30, 28, 24, 22, 22, 20, 19, 18, 17, 16, 14, 12, 10)[f], VIOLET, (.16, .28, .36, .55, .42, .32, .28, .28, .24, .20, .15, .10, .06, .03, 0, 0)[f], .9); return st


# ================================================================================================ ROUND THE ENEMY
#         dx, dy, length, half width, lean: the first ones stand behind him, the last ones low in front of his feet
CLU = (((3, -7, 43, 7.2, .12), (-12, -5, 33, 5.8, -.42), (15, -5, 27, 5.2, .52), (-19, 1, 17, 4.2, -.86), (20, 2, 13, 3.6, .92), (-9, 8, 13, 4.0, -.36), (9, 9, 10, 3.6, .30)),
       ((-4, -7, 38, 6.8, -.16), (12, -6, 36, 5.8, .34), (-15, -4, 24, 5.0, -.60), (20, 0, 18, 4.2, .80), (-21, 3, 12, 3.6, -.95), (8, 8, 14, 4.2, .38), (-6, 10, 9, 3.4, -.20)))
BRK = 10                                                              # the clusters break one picture after the bolt
ARMS = ((.25, 1.10), (.90, .86), (1.55, 1.12), (2.25, .88), (3.00, 1.16), (3.70, .84), (4.45, 1.06), (5.10, .90), (5.75, 1.08))
@lru_cache(None)
def flower(v=0): return Flower(89, 23, ARMS, .78) if v == 0 else Flower(71, 15, ARMS[::2], .76)
@lru_cache(None)
def veins(v): return Roots(260 + 7 * v, FX, FY, 34, 6, 1.6, r0=4, forks=2, jag=.15, low=.6)


@lru_cache(None)
def wreck(v):
    """the crystals snap into chunks that start exactly where they stood"""
    S = Chunks(330 + v); u = S.r.uniform; f = 0
    for j, (dx, dy, L, w, le) in enumerate(CLU[v]):
        n = 2 if L > 20 else 1
        for q in range(n): c = (q + .5) / n; h = L * .92 * c; sd = 1 if dx + 14 * math.sin(le) > 0 else -1; S.piece(f + .25 * (j % 3), FX + dx + math.sin(le) * h, FY + dy, math.cos(le) * h, sd * u(1.2, 4.0) * (.4 + .8 * c), u(-.8, 1.4), u(.8, 3.8) * (1 - .3 * c), L / n * u(.95, 1.1), w * u(.60, .74) * (1 - .18 * c), (0, j * .7 + q, le), (u(-.3, .3), u(-.3, .3), sd * u(.12, .40)), 2.7, u(1.6, 3.0), j * 10 + q + v * 100, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    S.add(f, 6, FX, FY, (8, 30), (3, 6), (2, 6), (6, 10), (0, 6.28), 3.0, 8, 1.2); return S


def hit(v, f):
    """0 the bolt bites: crooked forks burst out of the body, frost shoots over the ground; 1 crystals stand round him, white-hot, then violet with the current in them; 7 it dies, they go clear; 9 pale and cracked; 10 they come down in chunks"""
    st = Stage(); x, y = FX, FY - ZB; st.mark('impact_center', FX, FY); st.mark('body_center', x, y); flower().draw(st.ground, (9, 17, 24, 30, 60)[min(f, 4)])
    if f < 8: veins(v).crawl(st.ground, f, .46, hold=2, cols=LILAC)
    if f < BRK:
        e = (3, 3, 2, 2, 2, 2, 2, 1, 0, 4)[f]; cur = (0, 3, 3, 3, 2, 2, 2, 1, 0, 0)[f]; st.shade(FX + 2, FY + 2, 22 * min(1, (f + 1) / 2), 9 * min(1, (f + 1) / 2))
        for j, (dx, dy, L, w, le) in sorted(enumerate(CLU[v]), key=lambda q: q[1][1]):
            gem(st.back if dy < 2 else st.front, FX + dx, FY + dy, L, w, le, 30 + v * 20 + j, pop(f + .55 - .28 * j, 1.14), e if f - .28 * j > .6 or f == 0 else 3, cur if L > 14 else 0, f, sides=6 if j == 0 else 5, tilt=.24, tip=.5 if j == 0 else .30)
        if e == 4:
            for lay in (st.back, st.front): lay.a[(lay.a[..., :3] == EDGE[4]).all(-1), :3] = PALE
    else: wreck(v).draw(st, f - BRK + .6, NI - BRK + .4)
    if f < 4:                                                          # the burst: wide enough to swallow an end of the bolt that lies beside him
        volt(Split(st), forked(17 + v * 12, x, y, f, (25, 27, 25, 22)[f], (-2.5, -.8)[v], 6, .9), (3.0, 2.6, 1.7, 1.2)[f], VOLT, cut=(0, 0, .25, .55)[f], hot=(1, 1, 1, .5)[f], halo=(.8, 1.7, 2.7) if f < 2 else (.4, 1.1, 1.9), side=MAGV, end=.25)
        if f < 2: knot(st, x, y, (6.0, 4.4)[f], f + 7, TONES, VOLT, (3.2, 2.1, 1.1, 0))
    elif f < 8:                                                        # what is left of it runs over the frozen body
        volt(st.impact, forked(60 + v + f // 2, x, y, f % 2, 15, f * 1.1, 2, .9), 1.2, MAGV if f // 2 % 2 else VOLT, halo=(0, .6, 1.2), hot=.8, end=.3)
    for _, fn in snowburst(st, f, [(0, 14, 5, 15, 29, (1.4, 3.4), 3, (0, 0)), (BRK, 22, 8, 7, 28, (1.8, 4.6), 8, (0, 0))], 560 + 40 * v): fn()
    sparks(st.debris, 910 + v, 8, FX, FY - 6, f, 0); k = (.62, .60, .50, .42, .38, .35, .32, .26, .20, .24, .16, .12, .09, .07, .05, .04, .03, .02, .01, 0, 0)[f]
    st.pool(FX, FY, 52 if f < 4 else 46, VIOLET if f < 8 else BLUE, k); return st


def frost(st, f, gone=0.0, loop=True):
    """frost on the ground, a last little arc hops over it now and then"""
    flower().draw(st.ground, 999, gone, sheen=(f % NF) / NF if loop else None)
    if not loop: return
    glints(st.residue, f, NF, 5, 22)
    for j, age, life, r in cyc(f % NF, NF, 3, (3, 4.5), 88):
        a = r.uniform(0, 6.283); q = r.uniform(10, 16); x0, y0 = FX + math.cos(a) * q, FY + math.sin(a) * q * K; b = a + r.uniform(2.1, 2.9) * r.choice([-1, 1]); s = r.uniform(17, 26); volt(st.residue, fork(int(r.integers(9999)), (x0, y0), (x0 + math.cos(b) * s, y0 + math.sin(b) * s * K), int(age), 4, .16, 0), 1.0 * math.sin(math.pi * clamp(age / life * .8 + .15)), LILAC, halo=(0, .6, 1.2), end=.3)


# ================================================================================================ NOBODY THERE
ROW = ((0, 1, 31, 5.0), (7, -8, 17, 3.5), (11, 8, 23, 4.0), (20, -3, 25, 4.0), (25, 10, 12, 2.8), (31, -7, 15, 3.0), (39, 2, 13, 2.8))      # u along the cast, v beside it, length, half width


def miss(d, f):
    """nobody in reach: the bolt goes into the ground, and ice breaks out of it in a ragged streak that runs on in the direction of the cast, one crystal after another. Violet, then clear; it sinks together and thaws"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - 3); flower(1).draw(st.ground, (7, 12, 16, 60)[min(f, 3)], clamp((f - 10) / 5.9)); lean = .55 * d.dx

    for j, (u, v, L, w) in sorted(enumerate(ROW), key=lambda q: d.P(q[1][0], q[1][1])[1]):
        t = f - u / 12; x, y = d.P(u, v); k = pop(t + .6, 1.15) if f < 11 else clamp(1 - (f - 10 + .25 * (j % 3)) / 5.5) ** .8; e = 3 if t < 1.2 else 2 if f < 7 else 1 if f < 8 else 0
        if k > .18: st.shade(x + 1, y + 1, w * 1.5 * min(1, k), w * .6 * min(1, k)); gem(st.at(y), x, y, L, w, lean + .35 * (1 if v > 0 else -1) * (d.dy if abs(d.dx) < .3 else .4 * -d.dy) + (.16 if j % 2 else -.12), 70 + j, k, e, (3 if f < 4 else 2 if f < 7 else 0) if L > 14 else 0, f, tilt=.26 + .12 * d.dy, tip=.26)
    if f < 4: x, y = d.P(10); volt(Split(st), [q for i, (u, v) in enumerate(((30, 2), (16, 15), (14, -16))) for q in fork(66 + i, (FX, FY - 3), d.P(u, v), f, 3, .15, 1)], (2.8, 2.4, 1.6, 1.1)[f], VOLT, cut=(0, 0, .25, .55)[f], halo=(.7, 1.5, 2.4) if f < 2 else (.4, 1, 1.7), end=.3); knot(st, FX, FY - 3, (4.4, 3.4, 2, 1)[f], f + 3)
    for _, fn in snowburst(st, f, [(0, 9, 5, 9, 19, (1.3, 3.0), 3, (9 * d.dx, 8 * d.dy))], 620): fn()
    sparks(st.debris, 940, 6, FX, FY, f); x, y = d.P(12); st.pool(x, y, 42, VIOLET if f < 7 else BLUE, (.55, .52, .42, .36, .32, .28, .24, .18, .14, .11, .08, .06, .04, .03, .02, 0)[f]); return st


# ================================================================================================
def draw(anim, d, phase, f):
    if anim == 'area': return area_cast(d, f) if phase == 'cast' else area_bolt(d, f) if phase == 'bolt' else area_ring(d, f)
    q = heading(phase)
    if q: return bolt(*q, f)
    if phase == 'cast': return cast(d, f)
    if phase == 'miss': return miss(d, f)
    if phase.startswith('hit'): return hit(int(phase[-1]) - 1, f)
    st = Stage(); st.mark('impact_center', FX, FY); frost(st, f, 0 if phase == 'frost' else (f + 1) / NE_, phase == 'frost'); return st


# preview: the first enemy stands in the direction of the cast (distance from her feet, sideways), the second one beside him (px on the screen)
FOES = {'E': ((104, 0), (44, 34)), 'W': ((104, 0), (-44, 34)), 'N': ((106, 0), (52, -22)), 'S': ((98, 6), (-52, 22)), 'NE': ((106, 0), (54, 16)), 'NW': ((106, 0), (-54, 16)), 'SE': ((100, 0), (54, -14)), 'SW': ((100, 0), (-54, -14))}
OUT, STEP_MS, HOP = 110, 6, 100                                         # ms after the cast at which the first piece starts; ms between two pieces: the bolt and then the frost run out from her hand; ms from one enemy to the next


def foes(d): (u, v), (a, b) = FOES[d.name]; x, y = d.P(u, v); p = (round(x - FX), round(y - FY)); return p, (p[0] + a, p[1] + b)


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    p, q = foes(d); hand = (d.hand[0] - FX, d.hand[1] - FY); t0 = OUT; A = clips_for(hand, (p[0], p[1] - ZB), at=t0, delay=STEP_MS, side=away(hand, (p[0], p[1] - ZB))); t1 = t0 + 50; B = clips_for((p[0], p[1] - ZB), (q[0], q[1] - ZB), at=t1 + HOP, delay=STEP_MS); t2 = t1 + HOP + 50; C = [{'part': 'cast', 'at': 0}] + A + B
    for n, (s, t) in enumerate(((p, t1), (q, t2))): e = t + NI * 50; C += [{'part': f'hit_{n + 1}', 'at': t, 'pos': s, 'any': True}, {'part': 'frost', 'at': e, 'until': e + NF * 60, 'pos': s, 'any': True}, {'part': 'frost_end', 'at': e + NF * 60, 'pos': s, 'any': True}]
    return {'len': 3150, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (850, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': s} for s in (p, q)], 'moments': [50, 100, 150, 200, 250, 400, 600, 750, 1250], 'clips': C}


TONE_NOTE = 'the tones lie on four layers (trail, projectile, front, impact). Draw the same layer of ALL pieces of the bolt and of the burst before the next layer, as the order numbers say: then no joint can be seen'


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    q = heading(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'strike'), (1, 'freezes'), (CR, 'cracks'), (CR + 1, 'falls')], 'height_above_ground_px': ZB, 'note': TONE_NOTE}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'anticipation'), (GO - 1, 'release', {'at_ms': OUT, 'starts_part': 'bolt pieces from the anchor emission to the enemy, or to the end of the reach if nobody is there'})], 'max_range_px': REACH, 'max_jump_px': JUMP, 'jumps': 1, 'jump_delay_ms': HOP, 'bolt_starts_ms': OUT, 'piece_delay_ms': STEP_MS, 'note': 'lay the bolt from the anchor emission, with the side rule of lib/arc.py: clips_for(hand, target, side=away(hand, target)), so its first joint swings away from her body and no piece or splinter crosses her (only for the bolt that leaves the hand, not for the jump). Start every piece piece_delay_ms after the one before it: the frost then runs out from her hand. ' + TONE_NOTE}
    if phase == 'miss': return {'origin': 'impact_center', 'next': None, 'events': [(0, 'ground_contact'), (NM - 1, 'ground_clear')], 'note': 'nobody in reach: lay the bolt from the hand to this point (end of the reach or a wall), with the same side rule: clips_for(hand, point, side=away(hand, point)), and start this part one frame (50 ms) after its first piece'}
    foot = {'ground_footprint': {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': 26, 'radius_y_px': 16}, 'origin': 'impact_center'}
    if phase.startswith('hit'): return {**foot, 'next': 'frost', 'events': [(0, 'impact'), (0, 'damage_pulse'), (1, 'frozen'), (BRK, 'crystal_breaks')], 'collision': None, 'aim_at': 'body_center', 'note': 'single target. Start it one frame (50 ms) after the first piece of the bolt that ends here. Layer back goes behind him, the others before him. ' + TONE_NOTE}
    return {**foot, 'next': 'frost_end' if phase == 'frost' else None, 'events': [(NE_ - 1, 'ground_clear')] if phase == 'frost_end' else []}


def view(dn): dx, dy = DIRS[dn]; return round(140 - dx * 72), round(158 - dy * (86 if dy < 0 else 66))
VIEW = {'forward': ((280, 280), view)}


# ================================================================================================ AREA: A RING OF FREEZING LIGHTNING ROUND HER
# The game (cast_area, mayhem_wave.gd): two pulses centred on her, 150 ms apart, radius 33 then 66. Her pose cast_area: the arm goes up (0-3) and comes down on frame 4 (222 ms).
# Story (as in the original): frost and sparks gather in the hand she raises; when the arm comes down a thin thread of current leaves her palm to her open side and strikes the ground
# beside her as a white bolt; from there a ring of lightning runs round her (33), then bursts out to the edge of the area (66) and freezes there: clusters of violet crystals with the
# current still running in them, big where the bolt struck, small and few elsewhere, gaps of frosted ground between. The current dies, the ice goes clear, pale, cracks and falls in chunks that melt.
import FL as area_FL
from I import grains as area_grains
from ILL import CLEAR as area_CLEAR
area_THRUST, area_RAISE, area_RAISE1 = area_FL.area_THRUST, area_FL.area_RAISE, area_FL.area_RAISE1
area_R, area_NR, area_NBO, area_BRK = 66, 26, 8, 11                     # radius, pictures of ring and bolt, picture in which the ice breaks
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'bolt': (area_NBO, 50, False), 'ring': (area_NR, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'ice_ring', 'body': 'cast_hold'}
VIEW['area'] = ((330, 260), lambda dn: (165, 150))
area_DN = {n: i for i, n in enumerate(DIRS)}
area_RUN = (.36, .72, 1.0)                                              # how far the lightning ring has run round at 33 px, as a share of each half


class area_Up:
    """her direction, but with the hand raised (frames 0 - 3 of cast_area)"""
    def __init__(s, d, p): s._d = d; s.hand = p
    def __getattr__(s, k): return getattr(s._d, k)
    def hand_at(s, i): return s.hand


def area_cast(d, f):
    """0-3 grains of frost and sparks rush into the hand she raises, a small white-hot knot of current grows in it; 4 her arm comes down and the thread leaves the palm (part bolt); 5-8 the knot dies"""
    q = (area_RAISE1 if f < 2 else area_RAISE)[d.name] if f < 4 else (d.hand[0] - FX, d.hand[1] - FY); x, y = FX + q[0], FY + q[1]
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); ln = 'cast_back' if d.away else 'cast'; lay = getattr(st, ln)
    if f < 4: area_grains(lay, x, y, (.30, .58, .82, 1.0)[f], 10, 37, (12, 22), math.atan2(y - FY + 26, x - FX))
    R = (1.2, 1.9, 2.5, 3.0, 2.2, 1.5, 1.0, .6, 0)[f]
    if 1 <= f < 7: volt(lay, forked(50 + f // 2, x, y, 1, R + 4.5, f * .9, 3, .95), .8, MAGV if f % 3 == 1 else VOLT, halo=(0, .5, 1.0), end=.3, hot=1 if f < 5 else .5)
    if R: knot(st, x, y, R, f, (ln,) * 4, VOLT if f < 6 else (VOLT[0], VOLT[1], LILAC[2], None), (2.0, 1.3, .6, 0) if f < 6 else (1.1, .4, -.3, 0))
    st.pool(x, y, (10, 13, 16, 19, 18, 14, 11, 9, 7)[f], VIOLET, (.10, .16, .22, .28, .26, .14, .07, .03, 0)[f], .9); return st


def area_bolt(d, f):
    """0 a thin feeler of current runs from her palm out to her open side and down to the ground; 1-2 the white bolt strikes there (the first 17 px from the palm stay a thread); 3-5 it breaks up and dies.
    Its way is the one of Burning Arc (FL.area_route): it strikes at radius 33 on her open side, 13 px off her body"""
    a0, P, h = area_FL.area_route(d.name); st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); hand = (FX + h[0], FY + h[1]); Q = [(FX + x, FY + y) for x, y in P]; lead, spot = Q[0], Q[-1]
    ln = 'cast_back' if d.away else 'cast'; sd = 70 + area_DN[d.name]
    tw = (.7, .8, .7, .5, 0, 0, 0, 0)[f]; mw = (.8, 1.4, 1.2, .9, .6, 0, 0, 0)[f]; cut = (0, 0, 0, .3, .6, 1, 1, 1)[f]
    if tw: volt(getattr(st, ln), fork(sd, hand, lead, f, 1, .10, 0), tw, VOLT, halo=(0, .5, 1.0), end=.6, hot=1 if f < 3 else .5)
    if mw: volt(st.front, [(p, 0) for p, _ in fork(sd + 9, lead, spot, f, 2, .12, 0)][:1], mw, VOLT, cut=cut, halo=(.3, .9, 1.5) if f < 3 else (.2, .7, 1.2), end=.9, hot=1 if f < 3 else .5)
    if 1 <= f < 4: knot(st, *spot, (2.4, 1.8, 1.0)[f - 1], f, ('front',) * 4, VOLT, (1.8, 1.2, .5, 0))
    st.pool(*spot, 22, VIOLET, (.16, .28, .24, .16, .09, .04, .02, 0)[f], .9); return st


def area_hole(x, y): return (abs(x - FX) < 24) & (y > FY - 62) & (y < FY + 4)      # behind her: the ring is broken off here, it never touches her silhouette


def area_arcs(a0, R, run, sd, f):
    """the lightning ring at radius R, run = share of each half it has covered from the spot where the bolt struck -> [(fork paths, mid y)], short pieces, none behind her"""
    out = []
    for sg in (1, -1):
        n = 9 if R < 45 else 12; pts = []
        for i in range(n + 1):
            t = i / n * math.pi
            if t > run * math.pi + 1e-6: break
            a = a0 + sg * t; rr = R * (1 + .07 * np.random.default_rng(sd * 7 + i * 3 + (sg > 0)).uniform(-1, 1)) if 0 < i < n else R; pts.append((FX + math.cos(a) * rr, FY + math.sin(a) * rr * K))
        for i in range(len(pts) - 1):
            T = fork(sd * 31 + i * 2 + (sg > 0), pts[i], pts[i + 1], f, 1, .14, 1 if i % 3 == 1 else 0)
            if not any(area_hole(x, y) for p, _ in T for x, y in p): out.append((T, (pts[i][1] + pts[i + 1][1]) / 2))
    return out


@lru_cache(None)
def area_clusters(dn):
    """the clusters of crystals on the edge of the area: big where the bolt struck, small and few elsewhere, gaps between; none behind her -> [(angle from the spot, x, y, heat, [(x, y, length, half width, lean, seed)])]"""
    a0 = area_FL.area_route(dn)[0]; sd = 40 + area_DN[dn]; r = np.random.default_rng(sd); out = []
    for i in range(17):
        t = (i + (r.uniform(-.25, .25) if i else 0)) / 17 * 2 * math.pi; rel = min(t, 2 * math.pi - t); h = float(area_FL.area_heat(rel, 1 if t < math.pi else -1, sd)); a = a0 + t; rr = area_R + r.uniform(-3, 4); x, y = FX + math.cos(a) * rr, FY + math.sin(a) * rr * K
        if h < .46 or (y < FY and abs(x - FX) < 30): continue
        C = []
        for j in range(2 + (h > .62) + (h > .85) + (h > 1.05)):
            dx = (r.uniform(3, 7) * (1 if j % 2 else -1)) if j else 0; L = (11 + 15 * min(.85, h - .3)) * (1, .74, .62, .52, .45)[j] * r.uniform(.85, 1.1); w = (2.4 + 1.8 * min(.85, h - .3)) * (1, .84, .74, .66, .6)[j]
            C.append((x + dx, y + (r.uniform(-1.5, 2.5) if j else 0), L, w, .45 * math.cos(a) + r.uniform(-.3, .3) + (.22 * np.sign(dx) if j else 0), sd * 100 + i * 10 + j))
        out.append((rel, x, y, h, C))
    return out


@lru_cache(None)
def area_wreck(dn):
    """the crystals snap into chunks that start where they stood and fall outwards, away from her"""
    S = Chunks(530 + area_DN[dn]); u = S.r.uniform
    for rel, x0, y0, h, C in area_clusters(dn):
        ox, oy = x0 - FX, (y0 - FY) / K; o = math.hypot(ox, oy) or 1; ox, oy = ox / o, oy / o
        for j, (x, y, L, w, le, sd) in enumerate(C):
            n = 2 if L > 13 else 1
            for q in range(n):
                c = (q + .5) / n; hg = L * .9 * c
                S.piece(.25 * (j % 3) + u(0, .5), x + math.sin(le) * hg, y, math.cos(le) * hg, ox * u(.8, 2.4), oy * K * u(.8, 2.4), u(.8, 3.2) * (1 - .3 * c), L / n * u(.95, 1.1), w * u(.60, .74) * (1 - .18 * c), (0, j * .7 + q, le), (u(-.3, .3), u(-.3, .3), u(.12, .4) * (1 if ox > 0 else -1)), 2.7, u(1.6, 3.0), sd + q, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    return S


def area_frost(st, dn, f):
    """frost on the ground along the edge: it shoots out with the ice, broken where the ring is cold, never behind her; it thaws into islands"""
    if f < 3: return
    a0 = area_FL.area_route(dn)[0]; sd = 40 + area_DN[dn]; X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); a = np.arctan2(Y, X); dd = (a - a0 + math.pi) % (2 * math.pi) - math.pi; hh = area_FL.area_heat(np.abs(dd), np.where(dd >= 0, 1, -1), sd)
    grow = clamp((f - 2.4) / 1.6); gone = clamp((f - 15) / 9)
    e = (1.2 + 6 * np.clip(hh - .4, 0, .8)) * grow + 2.2 * wavp(sd, a / 6.283 * 11, 1.5, 9, 8) - np.abs(rr - area_R - 1) - 9 * gone - 3 * gone * wavp(sd + 5, _gx / 4.0, _gy / 4.0, 64, 64)
    m = (e > 0) & (hh > .40) & (rr > 26) & ~area_hole(_gx, _gy)
    hx_, hy_ = Dir(dn).hand; sg = 1 if hx_ >= FX else -1; m &= ~((np.abs(_gy - hy_) < 10) & ((_gx - hx_) * sg > -6) & ((_gx - hx_) * sg < 56))      # no frost on the line of her outstretched hand: it would read as a beam from the palm
    m = tidyq(cv2.medianBlur(m.astype(np.uint8), 3), 6, 6) > 0
    if not m.any(): return
    ed = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); st.ground.put(m & (ed < 1.5), area_CLEAR[3]); st.ground.alpha = .8; st.ground.put(m & (ed >= 1.5), area_CLEAR[4]); st.ground.alpha = 1.0; st.ground.put(m & (ed >= 3.5) & (wavp(sd + 9, _gx / 3.0, _gy / 2.0, 64, 64) > .55), area_CLEAR[5])


def area_ring(d, f):
    """0-2 a ring of lightning runs round her at 33 px from the spot where the bolt struck; 3 it bursts out to the edge (66) and freezes into clusters of violet crystals, the current still in them;
    7 the current dies, they go clear; 10 pale and cracked; 11 they fall in chunks that melt. Thin arcs hop between the clusters while the current lives"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); dn = d.name; a0 = area_FL.area_route(dn)[0]; sd = 40 + area_DN[dn]
    area_frost(st, dn, f)
    if f < 5:                                                           # the lightning ring: at 33 px, then it bursts out to the edge
        R, run = ((33, area_RUN[0]), (33, area_RUN[1]), (34, area_RUN[2]), (52, 1.0), (63, 1.0))[f]
        for T, my in area_arcs(a0, R, run, sd + f // 2 * 0, f):
            volt(st.back if my < FY else st.front, T, (1.1, 1.3, 1.3, 1.1, .7)[f], VOLT, cut=(0, 0, 0, .3, .62)[f], hot=1 if f < 3 else .6, halo=(.4, 1.1, 1.8) if f < 3 else (.3, .9, 1.5), end=1, side=MAGV)
            if f < 3: st.pool(*T[0][0][len(T[0][0]) // 2], 14, VIOLET, .07, .9)
    if 3 <= f < area_BRK:                                               # the clusters
        e = (3, 2, 2, 2, 2, 1, 0, 4)[f - 3]; cur = (3, 3, 2, 2, 2, 1, 0, 0)[f - 3]; G = sorted(((y, x, L, w, le, s, rel, j) for rel, _, _, h, C in area_clusters(dn) for j, (x, y, L, w, le, s) in enumerate(C)), key=lambda q: q[0])
        for y, x, L, w, le, s, rel, j in G:
            g = pop(f - 3 + .7 - rel / math.pi * 1.1 - .25 * j, 1.14)
            if g > .08: st.shade(x + 1, y + 1, w * 1.8 * min(1, g), w * .7 * min(1, g)); gem(st.at(y), x, y, L, w, le, s, g, e if f > 3 or g > .6 else 3, cur if L > 12 else 0, f, sides=5, tilt=.26, tip=.4)
        if e == 4:
            for lay in (st.back, st.front): lay.a[(lay.a[..., :3] == EDGE[4]).all(-1), :3] = PALE
        if f < 8:                                                       # thin arcs hop from cluster to cluster
            Cl = sorted(area_clusters(dn), key=lambda q: math.atan2(q[2] - FY, (q[1] - FX) * K))
            for i, (p, q) in enumerate(zip(Cl, Cl[1:] + Cl[:1])):
                if (i + f) % 2 or math.dist(p[1:3], q[1:3]) > 46: continue
                A, B = (p[1], p[2] - 6), (q[1], q[2] - 6)
                if any(area_hole(lerp(A[0], B[0], t), lerp(A[1], B[1], t)) for t in np.linspace(0, 1, 9)): continue
                volt(st.back if (A[1] + B[1]) / 2 < FY else st.front, fork(sd * 13 + i * 3 + f, A, B, f, 2, .18, 0), (.9, .8, .7, .6, .5)[f - 3], VOLT if (i + f) % 3 else MAGV, cut=(0, .1, .25, .4, .55)[f - 3], hot=.7, halo=(.2, .7, 1.2), end=.8)
        for rel, x, y, h, C in area_clusters(dn):
            k = (.30, .24, .20, .15, .10, .06, .04, .06)[f - 3] * min(1, h)
            if k > .02: st.pool(x, y - 4, 16 + 8 * min(1, h), VIOLET if f < 8 else BLUE, k, .9)
    if f >= area_BRK: area_wreck(dn).draw(st, f - area_BRK + .6, area_NR - area_BRK + .4)
    return st


def area_timeline(d):
    P = area_FL.area_foes(d); T = []
    for p in P: rg = math.hypot(p[0], p[1] / K); T.append(272 + (0 if rg < 40 else 150))
    return {'len': 2200, 'moments': [50, 150, 222, 272, 322, 372, 422, 522, 650, 800, 900, 1000, 1200, 1500], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1000, 'idle')], 'sprites': area_FL.area_L.slimes(P, T, 17),
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'bolt', 'at': 222}, {'part': 'ring', 'at': 272}]}


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (4, 'release', {'starts_part': 'bolt (same direction) at her feet'}), (5, 'strike')],
                                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 start bolt, one frame later (272 ms) ring, both at her feet'}
    if phase == 'bolt': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'feeler'), (1, 'strike'), (area_NBO - 1, 'gone')], 'strikes_ground_px': [round(v) for v in area_FL.area_route(d.name)[1][-1]],
                                'note': 'start it with frame 4 of cast (222 ms). A thread of current runs from her palm 17 px out to her open side, then the bolt strikes the ground at radius 33 on that side, 13 px off her body; the ring starts there'}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'ground_contact'), (0, 'damage_pulse', {'ring_radius_px': 33}), (3, 'damage_pulse', {'ring_radius_px': area_R}), (3, 'frozen'), (area_BRK - 1, 'cracks'), (area_BRK, 'crystal_breaks'), (area_NR - 1, 'ground_clear')], 'ground_footprint': oval,
            'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': list(range(0, 8))},
            'note': 'start it at 272 ms (one frame after bolt); it starts where the bolt strikes, so it is drawn for each direction. Frame 0 = the first pulse (33 px), frame 3 = the second (66 px), as in the game 150 ms apart; the game hurts first at 100 ms. '
                    'Frozen or chilled enemies: the game shows that itself (element_status.gd), this set draws nothing on them. Layer back goes behind her, the others before her. Nothing within 22 px of her feet, nothing on her: behind her the ring is broken off'}
