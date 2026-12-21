"""L - Lightning. Tier 1: ONE snap. Sparks rush into her hand, a thin magenta feeler jumps to the enemy, then the white bolt cracks along it, bites, and hops on to a second enemy; its glowing air tears into violet threads while small arcs crawl over the bodies.
From the original: the pink feeler, the thick and thin white strokes with a violet body and needle forks, the burst of crooked forks at the enemy, the burnt roots.
THE BOLT is laid out of the pieces of lib/arc.py. Why nobody sees the joints:
  * a piece has its one hard kink in the middle of itself, shape a on one side of the line, shape b on the other. So every long stroke runs straight THROUGH a joint, a joint is never a corner;
  * each of the four tones lies on its own layer (trail, projectile, front, impact). The game draws the darkest tone of the whole bolt first, then the next: all pieces melt into one outline, and the burst at the enemy melts with them.
The brush (plasma, shards ...) and the parts of this file are also used by LL."""
from dirs import *
from arc import PARTS, END, STEP, heading, walk, clips_for, away
from scipy.ndimage import gaussian_filter
from LLL import Zap, closed, VOLT, MAGV, HAZE, WHT, P_, fork, forked, Roots, sparks

ID, NAME, TIER = 'L', 'Lightning', 1
DIR_NO = {n: i for i, n in enumerate(DIRS)}
REACH, JUMP, ZB = 96, 64, 10                                           # px: first enemy, jump to the next one (both from the game's code), height of the point of a body that the bolt hits
TONES = ('trail', 'projectile', 'front', 'impact')                      # outer rim, violet body, lilac, white core
ASH = P_('#2c1466', '#4a1fb4', '#8b3df2', '#c98cff')


# ================================================================================================ THE BRUSH
def plasma(st, S, w=1.0, cols=VOLT, side=MAGV, g=(2.7, 1.7, .75, 0), sag=.35, only=None):
    """one body of lightning on four layers. S = [(points, widths of the white core, rank)], rank 0 = main stroke, 1 and more = branches in the colours `side`. g = how far each tone reaches beyond the core, sag = the violet body hangs a little to the lower right, away from the light"""
    for i, l in enumerate(TONES):
        for br in (True, False):
            c = (side if br else cols)[i]
            if c is None: continue
            Z = Zap(); n = 0
            for P, v, k in S:
                if (k > 0) != br: continue
                v = np.asarray(v, float) * w; e = g[i] * (1, .62, .42, .3)[min(k, 3)]
                if i == 3 and v.max() < .55: continue
                a = 0; m = len(P)
                while a < m - 1:                                      # runs of living pieces, each tapers to a needle
                    if v[a] <= 0 and v[a + 1] <= 0: a += 1; continue
                    b = a + 1
                    while b < m - 1 and v[b] > 0: b += 1
                    u = v[a:b + 1]; q = [0 if x <= 0 else x + 2 * e * min(1, x / .7) for x in u]; o = sag * e; Z.rib([(p[0] + o * .6, p[1] + o) for p in P[a:b + 1]], q); n += 1
                    for j, p in ((a, P[a]), (b, P[b])):                  # round ends only where the stroke is cut off at full width: at a joint
                        if v[j] > 0: r = q[j - a] / 2; Z.blob([(p[0] + o * .6 + math.cos(t) * r, p[1] + o + math.sin(t) * r) for t in np.arange(8) * math.pi / 4 + .39]) if r >= .9 else None
                    a = b
            if n: getattr(st, l).put(closed(Z.mask()), c)


def dense(P, step=3.2):
    """the same path with a point every few px; the corners stay"""
    out = [tuple(P[0])]
    for p, q in zip(P, P[1:]):
        n = max(1, int(round(math.dist(p, q) / step)))
        for j in range(1, n + 1): out.append((lerp(p[0], q[0], j / n), lerp(p[1], q[1], j / n)))
    return out


def tears(r, n, k, lasts):
    """how much of a dying stroke is alive (0..1 at n points), k = 1 it frays, 2 it breaks, 3 and 4 only its glowing air is left. lasts = this piece is one of the few whose air lives to the end, as one long curl; of the others only stumps stay at the joints"""
    t = np.linspace(0, 1, n); c = r.uniform(.34, .66); d = np.abs(t - c)
    if k <= 0: return np.ones(n)
    if k == 1: return np.ones(n) if lasts else np.clip(.35 + d / .30, 0, 1)
    if k == 2: return np.clip(.55 + d, 0, 1) if lasts else np.clip((d - r.uniform(.10, .22)) / .20, 0, 1)
    if not lasts: return np.zeros(n)
    a, b = (.04, .98) if k == 3 else (.24, .84); return np.clip(np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) * 2.4, 0, 1) ** .8


# ================================================================================================ THE PIECES OF THE BOLT
#        core width, how far the tones reach, breaking up (see tears), shiver, drift of the glowing air, colours, colours of the branches, size of the violet lumps, light on the ground, length of the needles, shift of the whole piece.
#        All pieces shift together, joints too: the dying bolt rises as one thread
LIFE = ((1.1, (1.5, .8, .1, 0), 0, .5, 0, (MAGV[0], MAGV[1], MAGV[2], None), (MAGV[0], MAGV[1], MAGV[2], None), 0, 0, 0, (0, 0)),
        (3.3, (2.6, 1.7, .8, 0), 0, .6, 0, VOLT, MAGV, .7, .24, .9, (0, 0)),
        (2.7, (2.7, 1.8, .8, 0), 0, 1.0, 0, VOLT, MAGV, 1.15, .22, 1, (0, 0)),
        (1.7, (2.0, 1.2, .5, 0), 1, 1.0, .5, VOLT, MAGV, 1.0, .13, .8, (0, 0)),
        (1.1, (1.6, .9, .1, 0), 2, .8, 1.6, (VOLT[0], VOLT[1], HAZE[4], None), (None,) * 4, 0, 0, 0, (0, -1)),
        (1.5, (1.2, .5, -.2, 0), 3, .6, 3.6, (VOLT[0], VOLT[1], HAZE[3], None), (None,) * 4, 0, 0, 0, (1, -2)),
        (1.2, (.8, 0, 0, 0), 4, .4, 5.6, (VOLT[0], VOLT[1], None, None), (None,) * 4, 0, 0, 0, (1, -4)))


def bent(h, v, k, amp=1.0, wob=1.0, seed=0):
    """the stroke of piece h, shape v in frame k: one hard kink, often with a short kick back, and a fine crack in the long stroke. -> points, width at every point (1 = at the joints), number of the kink"""
    r = np.random.default_rng(h * 31 + v * 977 + 5 + seed); q = np.random.default_rng(h * 31 + v * 977 + k * 7 + 99 + seed); e = np.array(END[h], float); n = np.array([-e[1], e[0]]); s = (1 if v == 0 else -1) * amp; kind = (h * 3 + v * 2 + h // 5) % 4
    u = r.uniform(.26, .40) if v == 0 else r.uniform(.58, .76); o = r.uniform(.29, .43); K_ = [(u, o, 1.5)]; j = 1
    if kind == 1: K_ = [(u + .14, o * 1.08, 1.25), (u - .06, o * .40, .95)] if v == 0 else [(u + .10, o * .38, .95), (u - .10, o * 1.08, 1.25)]; j = 1 if v == 0 else 2      # kick back: a Z
    if kind == 3: K_ = [(u, o, 1.35), (u + .30, .10, .7), (u + .26, -.10, .8)] if v == 0 else [(u - .28, -.10, .8), (u - .32, .10, .7), (u, o, 1.35)]; j = 1 if v == 0 else 3      # a small step in the long stroke
    P = [np.zeros(2)] + [e * a + n * s * b for a, b, _ in K_] + [e]; V = [1] + [c * r.uniform(.85, 1.15) for *_, c in K_] + [1]; out, ws = [P[0]], [1]; jj = 0
    for i, (p, c) in enumerate(zip(P, P[1:])):
        d = c - p; l = math.hypot(*d)
        if l > 12: t = r.uniform(.40, .60); out.append(p + d * t + np.array([-d[1], d[0]]) / l * r.choice([-1, 1]) * (1.1 + .5 * wob * q.uniform(-1, 1))); ws.append((V[i] + V[i + 1]) / 2 * r.uniform(.45, .72))
        out.append(c); ws.append(V[i + 1]); jj = len(out) - 1 if i + 1 == j else jj
    z = len(out) - 1; return [p + (0 if i in (0, z) else np.round(q.uniform(-.8, .8, 2) * wob)) + [FX, FY] for i, p in enumerate(out)], ws, jj


def rise(P, amt, seed, side=0.0):
    """the air of a dead bolt curls upward. The two ends stay where they are. side (-1..1) = it only drifts to this side of the screen"""
    if not amt: return P
    n = len(P); t = np.linspace(0, 1, n); r = np.random.default_rng(seed); a, b = r.uniform(0, 6.28, 2); env = np.sin(np.pi * t) ** .7
    return [(p[0] + amt * e * .8 * (math.sin(a + 5 * u) * (1 - abs(side)) + abs(math.sin(a + 5 * u)) * side), p[1] + amt * e * (.45 * math.sin(b + 4 * u) - .75)) for p, u, e in zip(P, t, env)]


def twig(P, j, seed, k, long, sub, out):
    """a needle that shoots on out of the kink where the bolt itself turns away. out = the side to which this shape bends: needle and fork only ever go there, so the piece that leaves her hand never sends one across her body"""
    r = np.random.default_rng(seed); q = np.random.default_rng(seed * 3 + k); a = np.array(P[j], float); e = a - np.array(P[j - 1], float); g = a - np.array(P[j + 1], float); e = e / (np.hypot(*e) + 1e-6) + .55 * g / (np.hypot(*g) + 1e-6); an = math.atan2(e[1], e[0]) + r.uniform(-.25, .25); lean = lambda a: math.cos(a) * out[0] + math.sin(a) * out[1]; oa = math.atan2(out[1], out[0]); turn = lambda a: (a - oa + math.pi) % (2 * math.pi) - math.pi; an = an if lean(an) > .30 else oa + math.copysign(1.26, turn(an)); s = r.choice([-1, 1]); s = s if lean(an + s * .85) > .10 else -s; d = np.array([math.cos(an), math.sin(an)]); m = np.array([-d[1], d[0]]) * s; t = r.uniform(.40, .55)
    K1 = a + d * long * t + m * long * .10 + q.uniform(-.6, .6, 2); K2 = a + d * long * (t + .10) - m * long * .03; E = a + d * long + m * long * .06 + q.uniform(-.8, .8, 2); T = [([a, K1, K2, E], [1, .72, .6, 0], 1)]
    if sub: b = an + s * r.uniform(.7, 1.0); z = long * r.uniform(.40, .55); F_ = lambda q_, c: K1 + z * q_ * np.array([math.cos(b - c * s), math.sin(b - c * s)]); T.append(([K1, F_(.5, .35), F_(1, 0)], [.62, .45, 0], 2))
    return T


def lumps(st, P, j, k, big, seed, cols=(VOLT[0], '#6a2cd8')):
    """torn lumps of violet plasma that hang behind a kink of the bolt, then come loose and rise"""
    if big <= 0: return
    r = np.random.default_rng(seed); a, b, c = (np.array(P[i], float) for i in (max(0, j - 1), j, min(len(P) - 1, j + 1))); m = b - (a + c) / 2; m = m / (np.hypot(*m) + 1e-6); up = max(0, k - 3) * 2.0; A = (np.arange(11) + r.uniform(-.3, .3, 11)) / 11 * 6.283; R = r.uniform(3.4, 5.0) * big; q = np.where(np.arange(11) % 2, r.uniform(1.0, 1.45, 11), r.uniform(.55, .80, 11)); o = r.uniform(-2, 2, 2); t = np.array([-m[1], m[0]]); sx = r.uniform(1.0, 1.5)
    for l, e, col in (('trail', 0, cols[0]), ('projectile', -1.5, cols[1])):
        if R + e < 1.3: continue
        getattr(st, l).put(closed(Zap().blob([tuple(b + m * (1.0 + .6 * k + (R + e) * u * math.sin(w)) + t * (R + e) * u * math.cos(w) * sx + o + [0, -up]) for w, u in zip(A, q)]).mask()), hx(col) if isinstance(col, str) else col)


TWIG = (16, 0, 11, 19, 0, 13, 17)                                        # how long the needle of a piece is (0 = none)
LUMP = (1, 0, .8, 0, 1.15, 0, 0)                                        # size of its lump of plasma (0 = none)


def bolt(h, v, k, life=LIFE, amp=1.0, twigs=TWIG, lump=LUMP, seed=0, sub=18, lasts=(0, 2, 5), more=None, hold=()):
    """piece h (heading), shape v in frame k of its life. more = lengths of second needles that spring from another corner. hold = frames that the game may repeat: there the needles jump to a new place every frame"""
    st = Stage(); st.mark('bolt_start', FX, FY); st.mark('bolt_end', FX + END[h][0], FY + END[h][1]); w, g, cut, wob, up, cols, side, big, lum, tw, (dx, dy) = life[k]; sd = h * 13 + v * 5 + seed; num = h * 3 + v * 5; kk = k if k in hold else 0
    P, V, j = bent(h, v, 1 if k == 0 else k, amp, wob, seed); S = []; o = np.array([-END[h][1], END[h][0]]) / math.hypot(*END[h]) * (1 if v == 0 else -1); long = twigs[(num + kk) % len(twigs)] * tw; lumps(st, P, j, 2 if hold else k, big * lump[num % len(lump)], sd + 31 + kk)
    if long: S += [(p, np.array(x) * w * .7, q) for p, x, q in twig(P, j, sd + 77 + kk, k, long, long >= sub * tw, o)]
    z = more[(num + 2 * kk) % len(more)] * tw if more else 0; i = j + 1 if j + 1 < len(P) - 1 else j - 1
    if z and 0 < i < len(P) - 1: S += [(p, np.array(x) * w * .5, q + 1) for p, x, q in twig(P, i, sd + 177 + kk, k, z, False, o)]
    Q = dense(P); n = len(Q); L = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(P, P[1:])])]; l = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(Q, Q[1:])])]; ws = w * (np.interp(l / l[-1], L / L[-1], V) if k else 1) * tears(np.random.default_rng(sd + 900), n, cut, num % 7 in lasts); Q = [(x + dx, y + dy) for x, y in rise(Q, up, sd, o[0])]; Q = [tuple(p) for p in gaussian_filter(np.array(Q), (2.2, 0), mode='nearest')] if cut >= 3 else Q
    plasma(st, S + [(Q, ws, 0)], 1.0, cols, side, g)
    if lum: st.pool(FX + END[h][0] / 2, FY + END[h][1] / 2 + 16, 30 * max(1, w / 3.3), (84, 42, 255), lum)
    return st


# ================================================================================================ AT HER HAND
def heart(st, x, y, R, f, seed, lays=TONES, cols=VOLT, g=(2.9, 1.9, .9, 0), sq=1.0):
    """a ragged white-hot knot of plasma on the four tone layers: crackling spikes all round, every one of another length, and lilac cracks that run through the white"""
    r = np.random.default_rng(seed * 17 + f); n = 11 if R < 4 else 15; m = .85 if R < 3.6 else .5; A = (np.arange(n) + r.uniform(-.22, .22, n)) / n * 6.283 + r.uniform(0, 1); q = np.where(np.arange(n) % 2, r.uniform(1.02, 1.12, n), r.uniform(.74, .88, n)); q[r.permutation(n)[:2 if R < 4 else 3]] *= 1.34
    for l, e, c in zip(lays, g, cols):
        if c is not None and R + e > .6: getattr(st, l).put(closed(Zap().blob([(x + math.cos(a) * ((R + e * m) * u + e * (1 - m)), y + math.sin(a) * ((R + e * m) * u + e * (1 - m)) * sq) for a, u in zip(A, q)]).mask()), c)
    if R >= 3.6 and cols[3]:
        for i in range(1 if R < 5 else 2): a = r.uniform(0, 6.28) + i * 2.6; u = np.array([math.cos(a), math.sin(a) * sq]); v = np.array([-u[1], u[0]]); c = np.array([x, y]) + v * R * (.30 if i else -.28); getattr(st, lays[3]).line([tuple(c - u * R * .62), tuple(c - u * R * .1 + v * 1.3), tuple(c + u * R * .15 - v * .9), tuple(c + u * R * .66)], cols[2], 1)


def limbs(T, w, tip=0.0, ranks=(1, .62, .42, .3)):
    """strokes of fork() / forked() with widths that run out to needles"""
    return [([tuple(p) for p in P], [w * ranks[min(k, 3)] * (1 - (1 - tip) * t) ** .8 for t in np.linspace(0, 1, len(P))], k) for P, k in T if len(P) > 1]


def clear(d): return math.atan2(d.dy * .6 + .1, d.dx + (1.1 if d.hand[0] >= FX else -1.1))      # from her hand into free air: along the cast, out to the side of the hand and a little down


@lru_cache(None)
def room(name, gap=1.25):
    """how far an angle may turn from clear(d), to the left and to the right, before it points at her body or her head -> (lowest, highest)"""
    d = Dir(name); c = clear(d); x, y = d.hand[0] - FX, d.hand[1] - FY; B = [math.atan2(v - y, -x) for v in (-12, -22, -32, -46)]; far = lambda a: min(abs((a - b + math.pi) % (2 * math.pi) - math.pi) for b in B); out = []
    for s in (-1, 1):
        t = 0.0
        while t < 1.6 and far(c + s * (t + .05)) >= gap: t += .05
        out.append(s * t)
    return tuple(out)


def free(d, t): lo, hi = room(d.name); return clear(d) + lerp(lo, hi, clamp(t))      # t = 0..1 across all the free room round her hand


def swing(d, i, l, a):
    lo, hi = room(d.name); w = hi - lo + .9; l = min(l * .8, w * .75); u = (.50, .12, .88)[i % 3] + .22 * math.sin(a); return l, clear(d) + lo - .45 + clamp(u) * (w - l)


def coil(lay, x, y, R, f, seed, n=2, w=1.2, cols=(VOLT, MAGV), hot=1.0, away=None):
    """crooked little arcs that swing round the knot in her palm, each of another length; every one keeps its shape for two pictures while it turns. away = her direction: the arcs only swing through the free room round her hand, so that none comes near her face or lies on her body"""
    from LLL import volt
    for i in range(n):
        r = np.random.default_rng(seed * 61 + i * 7 + (f + i) // 2); a = f * .75 * (1 if i % 2 == 0 else -1) + i * 2.3 + seed; l = r.uniform(1.3, 2.3) * (1, .7, .85)[i % 3]; Q = R * (1 + .30 * i); l, a = (l, a) if away is None else swing(away, i, l, a); m = max(3, min(6, round(l * Q / 4.6) + 1)); P = [(x + math.cos(a + l * t) * (Q + (1.5 if j % 2 else -1.1)), y + math.sin(a + l * t) * (Q + (1.5 if j % 2 else -1.1))) for j, t in enumerate(np.linspace(0, 1, m))]; volt(lay, [(P, 0)], w, cols[i % 2], halo=(0, .6, 1.2), end=.3, hot=hot)


def pull(lay, d, f, seed=5, n=6, r0=(15, 24), start=(-1.2, .9)):
    """crooked sparks that rush into her palm from outside, never across her face. They get shorter and faster on the way in"""
    r = np.random.default_rng(seed); s = 1 if d.hand[0] >= FX else -1; x, y = d.hand_at(f)
    for i in range(n):
        a = -1.35 + 2.35 * (i + r.uniform(.1, .9)) / n; R, o, e, b = r.uniform(*r0), start[0] + (start[1] - start[0]) * ((i * 5) % n) / n, r.uniform(7, 12), r.uniform(.8, 1.6) * r.choice([-1, 1]); t = (f - o) / 2.4; a = a if s > 0 else math.pi - a
        if 0 <= t < 1: q = R * (1 - t) ** 1.2 + 4; e = e * (1 - .5 * t); p = lambda z, o_: (x + math.cos(a) * z - math.sin(a) * o_, y + math.sin(a) * z + math.cos(a) * o_); lay.line([p(q + e * .45, b), p(q + e, 0)], (VOLT, MAGV)[i % 3 == 2][1], 1); lay.line([p(q, 0), p(q + e * .45, b)], (VOLT[2], WHT)[i % 2] if f else VOLT[2], 1)


def cast(d, f, R=(1.4, 2.5, 3.3, 4.2, 3.5, 2.2, 1.0), long=15, spikes=3, seed=11, arcs=(1, 2, 2, 2, 2, 1, 1), light=1.0):
    """0 and 1 sparks rush into the palm, 2 the feeler goes out (the bolt pieces start here), 3 the white bolt leaves the hand, 4-6 the knot dies"""
    st = Stage(); x, y = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = st.cast_back if d.away else st.cast; pull(lay, d, f, seed); n = len(R); g = f - 3
    if f < n - 1: coil(st.cast_back, x, y, R[f] + 4.2, f, seed, arcs[f], 1.0 if f in (0, n - 2) else 1.3, away=d)
    if 0 <= g < 3:
        r = np.random.default_rng(seed); T = []
        for i in range(spikes): a = free(d, (.85, .15, .5, .3, .7)[i] + r.uniform(-.07, .07)); l = long * (1, .72, .9, .5, .6)[i] * (1, 1.1, .8)[g]; T += fork(seed * 7 + i, (x, y), (x + math.cos(a) * l, y + math.sin(a) * l), g, 2, .13, 0, .4, .6, .12, 0 if i == 0 else 1, 0)
        plasma(st, limbs(T, (2.6, 2.3, 1.3)[g]), 1, VOLT, MAGV, (2.0, 1.3, .6, 0))
    if f < 2: heart(st, x, y, R[f], f, seed, ('cast_back',) * 4 if d.away else ('cast',) * 4)
    else: heart(st, x, y, R[f], f, seed, TONES, VOLT if f < n - 2 else (VOLT[0], VOLT[1], HAZE[4], None), (2.6, 1.7, .8, 0) if f < n - 1 else (1.2, .2, -1, 0))
    k = (.14, .28, .34, .56, .42, .22, .08)[min(f, 6)] * light; st.pool(x, y, (12, 16, 20, 30, 27, 20, 14)[min(f, 6)] * (.6 + .4 * light), (74, 40, 255), k, .9); return st


# ================================================================================================ AT THE ENEMY
BODY = (14, 13, 11)                                                    # half width, half height and middle of the body the arcs crawl over (px)
#        seed, how far the forks of the burst reach, where the first one points, how many, seed and reach of the roots in the ground, how many
HITS = ((7, 26, -2.3, 6, 31, 30, 5), (12, 26, -1.6, 6, 8, 34, 6))


@lru_cache(None)
def root(seed, R, n, w=1.6): return Roots(seed, FX, FY, R, n, w, r0=3, forks=2, jag=.15, low=.55)


def burnt(st, hit, u=1.0, heat=0.0, fade=0.0, thin=.8, soft=.30):
    """the burnt track of the current on the ground"""
    s, l, a0, n, rs, R, rn = hit; root(rs, R, rn).crack(st.ground, u, heat=heat, fade=soft + (1 - soft) * fade, thin=thin)


def crawl(lay, f, seed, T, size=BODY, w=1.4, power=1.0, sides=(VOLT, MAGV)):
    """small arcs that crawl along the outline of a body, as in the original. T = [(number, age, life, rng)] from cyc(). Each one glides, flickers out, and the next starts somewhere else"""
    from LLL import volt
    rx, ry, zc = size
    for i, age, life, r in T:
        t = age / life; a = i * 2.4 + r.uniform(-.5, .5); sp = r.choice([-1, 1]) * r.uniform(.10, .18); l = r.uniform(1.0, 2.1) * (1, .6, .8)[i % 3]; env = math.sin(math.pi * clamp(t * .84 + .12)) ** .6 * power; q = np.random.default_rng(int(r.integers(1 << 30)) + int(age) // 2)
        if env < .3: continue
        l = l * (.55 + .45 * env); m = max(4, int(l * (rx + ry) / 2 / 4.2) + 1); J = (np.linspace(-.5, .5, m) + np.r_[0, q.uniform(-.28, .28, m - 2) / m, 0]) * l + a + sp * age; P = [(FX + math.cos(b) * (rx + (1.5 if j % 2 else -1.1) + q.uniform(-.6, .9)), FY - zc + math.sin(b) * (ry + (1.5 if j % 2 else -1.1) + q.uniform(-.6, .9))) for j, b in enumerate(J)]; volt(lay, [(P, 0)], w * (.4 + .6 * env), sides[1 if i % 3 == 2 else 0], hot=1 if env > .6 else .4, halo=(.1, .8, 1.5), end=.25)


def claws(seed, x, y, g, long, a0, n, lie=.9):
    """crooked forks that shoot out of the body to all sides, thin and long, every one of another length"""
    r = np.random.default_rng(seed); out = []; k = (.86, 1.0, 1.10, 1.16, 1.2)[min(g, 4)]
    for i in range(n): a = a0 + (i + r.uniform(-.26, .26)) / n * 6.283; l = long * (1, .60, .84, .52, .92, .46, .72, .58)[i % 8] * k; out += [(P, q + (i % 4 == 3)) for P, q in fork(seed * 13 + i, (x, y), (x + math.cos(a) * l, y + math.sin(a) * l * lie), min(g, 2), 3 if l > 18 else 2, .17, 1 if i % 2 == 0 else 0, .46, .6, .12, 0, 0)]
    return out


def flying(st, seed, n, g, z=10, big=0.0): sparks(st.debris, seed, n, FX, FY - z + 6, g, big)


def flood(st, x, y, r, k, seed, edge=.07):
    """the light of a hit on the ground: five flat steps with a ragged, crackling edge, white in the middle"""
    if k <= .02: return
    if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
    u, v = (_gx - x) / r, (_gy - y) / (r * K); a = np.arctan2(v, u) / 6.28318; d0 = np.hypot(u, v); d = d0 * (1 + edge * (.6 * wavp(seed, a * 11, 3.3, 11, 8) + .6 * wavp(seed + 1, a * 31, d0 * 3, 31, 8))); q = np.zeros((H, W), np.float32)
    for lv, p in ((1.0, .22), (.78, .42), (.56, .66), (.36, .84), (.20, 1.0)): q[d < lv] = p
    c = np.float32((84, 42, 255)) + np.float32((110, 130, 0)) * np.clip((q - .5) / .5, 0, 1)[..., None]; st.glow += (q * k)[..., None] * c


HL = (.62, .60, .46, .33, .24, .17, .11, .06)                          # light on the ground, frame by frame


def hit(i, f, hits=HITS, w=(2.3, 2.2, 1.4, .8, .5), R=(5.4, 4.6, 2.4), r=60, size=BODY, ns=7, rw=1.0, big=0.0, light=1.0):
    """the bolt bites: f = 0 in the same picture in which the bolt turns white. Crooked forks burst out of the body, current runs out over the ground and burns its track, then small arcs crawl over the body"""
    st = Stage(); h = hits[i]; s, l, a0, n, rs, RR, rn = h; x, y = FX, FY - ZB; st.mark('impact_center', FX, FY); st.mark('body_center', x, y)
    burnt(st, h, min(1, .5 + .22 * f), clamp(1 - (f - 2) / 4.5)); root(rs, RR, rn).crawl(st.ground, f, .46, 1.9 * rw, hold=2)
    if f < len(w):
        T = limbs(claws(s, x, y, f, l, a0, n)[::1 if f < 3 else 2], w[f]) + limbs(fork(s + 50, (x, y), (FX + (3 if i % 2 else -3), FY), f, 2, .16, 0, .4, .6, .1, 0, 0), w[f] * 1.15, .6)      # the last stroke goes through the body into the ground
        plasma(st, T, 1, VOLT if f < 3 else (VOLT[0], VOLT[1], HAZE[4], None), MAGV if f < 3 else (VOLT[0], VOLT[1], None, None), ((2.1, 1.3, .6, 0), (2.2, 1.4, .6, 0), (1.6, 1.0, .4, 0), (1.1, .4, -.2, 0), (.8, 0, -.3, 0))[f])
        if f < len(R): heart(st, x, y, R[f], f, s + 40, TONES, VOLT if f < 3 else (VOLT[0], VOLT[1], HAZE[4], None), (3.0, 2.0, 1.0, 0) if f < 2 else (2.0, 1.2, .5, 0))
    if f >= 2: crawl(st.front, f, s, [(j, f - 2 - j * .7 + .3, 5.2, np.random.default_rng(s * 9 + j)) for j in range(2) if 0 <= f - 2 - j * .7 + .3 < 5.2], size)
    flying(st, 900 + s, ns, f, ZB, big); flood(st, FX, FY, r * (.90, 1, .98, .92, .84, .74, .62, .5)[min(f, 7)], HL[min(f, 7)] * light, s + f // 2); return st


NS = 8                                                                # frames in the loop of the arcs on the body


def shock(i, phase, f, hits=HITS, size=BODY, n=3, w=1.4, ne=6):
    """while the enemy is stunned: arcs crawl over it, a spark now and then runs along the burnt track. The end: the last arcs go out, the track fades"""
    from LLL import volt, piece
    st = Stage(); h = hits[i]; st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB); end = phase.endswith('_end'); k = clamp((f + 1) / ne) if end else 0; burnt(st, h, 1, 0, k); T = cyc(f if end else f % NS, NS, n, (4.5, 6.5), 60 + h[0], None, 0 if end else None); crawl(st.front, f, h[0], T, size, w)
    B = [P for P, q in root(h[4], h[5], h[6]).T if q == 0]
    for j, age, life, r in cyc(f if end else f % NS, NS, 3, (4, 6), 50 + h[0], None, 0 if end else None):
        P = B[int(r.integers(len(B)))]; c = 1.1 * age / life; a, b = max(0, c - .34), min(1, c + .16)
        if b - a > .08: volt(st.ground, [(piece(P, a, b), 0)], 1.2, (VOLT, MAGV)[j % 2], hot=.6, halo=(0, .7, 1.4), end=.6, seed=j)
    k = .07 * (1 - k) * (1 + .4 * math.sin(2 * math.pi * f / 4)); st.pool(FX, FY, 30, (84, 42, 255), k) if not end or k > .02 else None; return st


# ================================================================================================ NOBODY THERE
#       where on its way the current runs (from, to), core width, how far the tones reach, still white, size of the knot, light, how far the burnt mark is gone
RUN = ((0, .62, 3.0, (2.4, 1.6, .7, 0), 1, 4.4, .50, 0), (0, 1, 2.8, (2.4, 1.6, .7, 0), 1, 3.4, .48, 0), (.16, 1, 1.7, (1.8, 1.0, .4, 0), 1, 0, .37, 0), (.46, 1, 1.1, (1.2, .5, -.1, 0), 0, 0, .26, 0),
       (.74, 1, .8, (.9, .1, -.2, 0), 0, 0, .19, .2), (1, 1, 0, None, 0, 0, .13, .4), (1, 1, 0, None, 0, 0, .09, .6), (1, 1, 0, None, 0, 0, .05, .8))


def miss(d, f, table=RUN, long=38, r=44, seed=47, off=((.14, -1, .80, .46), (.40, 1, .95, .38), (.64, -1, .60, .24)), ns=6):
    """no enemy in reach: the bolt goes into the ground at the end of its way (or at a wall) and runs out over it, on in the direction of the cast: one crooked streak that throws its side forks forward, every one from another point. off = (where on the streak, side, angle, length)"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - 2); rr = np.random.default_rng(seed + DIR_NO[d.name] * 7); sw = 1 if DIR_NO[d.name] % 2 else -1; z = [(0, 0)]; m = 6
    for i in range(1, m + 1): z.append((long * i / m + rr.uniform(-1.5, 1.5) * (i < m), sw * ((1 if i % 2 else -1) * rr.uniform(1.6, 4.2)) * (i < m)))
    def at(u): q = u * m; i = min(m - 1, int(q)); return lerp(z[i][0], z[i + 1][0], q - i), lerp(z[i][1], z[i + 1][1], q - i)
    G = [(z, 0, 0)]
    for o, side, an, l in off:
        x, y = at(o); l = l * long; a = an * side * sw; n = np.array([-math.sin(a), math.cos(a)]); e = np.array([math.cos(a), math.sin(a)]); b = rr.choice([-1, 1]); G.append(([(x, y), *[tuple(np.array([x, y]) + e * l * t + n * b * c) for t, c in ((.38, 2.4), (.52, -.8), (1, 1.0))]], o, 1))
    def run(u0, u1, g):
        T = []
        for P, o, k in G:
            q = np.random.default_rng(seed + g * 5 + int(o * 99)); P = [p if i == 0 else (p[0], p[1] + q.uniform(-.7, .7)) for i, p in enumerate(dense(P, 3.0))]; l = np.linspace(o, o + (1 - o) * (1 if not k else .9), len(P)); Q = [d.P(*p) for p, v in zip(P, l) if u0 <= v <= u1]
            if len(Q) > 1: T.append((Q, k))
        return T
    u0, u1, w, g, white, R, lum, gone = table[f]; lay = st.ground; M_ = Zap()
    for P, q in run(0, .6 if f == 0 else 1, 0): M_.rib(P, [max(.8, 1.7 * (1, .7, .5)[min(q, 2)] * (1 - .6 * t)) for t in np.linspace(0, 1, len(P))])
    lay.alpha = .46 * (1 - gone); lay.put(closed(M_.mask()), hx('#1c1030')); lay.alpha = 1.0
    if w: plasma(st, limbs(run(u0, u1, f), w), 1, VOLT if white else (VOLT[0], VOLT[1], HAZE[4], None), MAGV if white else (VOLT[0], VOLT[1], None, None), g)
    if R: heart(st, FX, FY - 2, R, f, seed, TONES, VOLT, (2.6, 1.7, .8, 0), .7)
    sparks(st.debris, 930 + seed, ns, FX, FY + 2, f); x, y = d.P(8); flood(st, x, y, r * (.62 + .62 * lum ** .5), lum, seed + f // 2); return st


# ================================================================================================ ALL PARTS
NC, NH, NE_, NM = 7, 8, 6, 8
PH = {'cast': (NC, 50, False), **{p: (len(LIFE), 50, False, 'any') for p in PARTS}, 'miss': (NM, 50, False)}
for _i in range(2): PH.update({f'hit_{_i + 1}': (NH, 50, False, 'any'), f'shock_{_i + 1}': (NS, 50, True, 'any'), f'shock_{_i + 1}_end': (NE_, 50, False, 'any')})
VIEW = {'forward': ((240, 226), lambda dn: (round(120 - DIRS[dn][0] * 74), round(122 - DIRS[dn][1] * 64)))}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'arc', 'body': 'cast_hold'}}


def draw(anim, d, phase, f):
    if anim == 'area':
        if phase == 'cast': return area_cast(d, f)
        if phase == 'ring': return area_ring(f)
        i = int(phase.split('_')[1]) - 1; return hit(i, f, area_HITS, r=30, light=.55, ns=5) if phase.startswith('hit') else shock(i, phase, f, area_HITS)
    q = heading(phase)
    if q: return bolt(*q, f)
    if phase == 'cast': return cast(d, f)
    if phase == 'miss': return miss(d, f)
    i = int(phase.split('_')[1]) - 1; return hit(i, f) if phase.startswith('hit') else shock(i, phase, f)


# the preview: first enemy along the cast, the second one 50 px beside it. (distance from her feet, sideways), then the jump in screen px
FOES = {'E': ((76, 0), (40, 30)), 'W': ((76, 0), (-40, 30)), 'N': ((78, 0), (44, -24)), 'S': ((72, 8), (-46, 22)), 'NE': ((80, 0), (48, 14)), 'NW': ((80, 0), (-48, 14)), 'SE': ((74, 0), (50, -10)), 'SW': ((74, 0), (-50, -10))}
GO, HOP = 100, 100                                                     # ms: the feeler leaves the hand; from one enemy to the next


def foes(d, table):
    (u, v), *J = table[d.name]; x, y = d.P(u, v); P = [(round(x - FX), round(y - FY))]
    for a, b in J: P.append((P[-1][0] + a, P[-1][1] + b))
    return P


def side_of(i, a, b): return away(a, b) if i == 0 else 0              # the bolt that leaves her hand bends away from her body, the jumps bend as they like
def chain(hand, P):
    """the way of the current: from the hand to the first enemy, then from the END of every bolt on to the next enemy -> [(from, to, side)]. So nothing is ever open between two bolts"""
    out, a = [], hand
    for i, p in enumerate(P): b = (p[0], p[1] - ZB); g = side_of(i, a, b); out.append((a, b, g)); h, x, y = (walk(*a, *b, g) or [(0, a[0] - END[0][0], a[1])])[-1]; a = (x + END[h][0], y + END[h][1])
    return out


def slimes(P, hits, n=40, ms=130, pic='enemies/slime/frame_%03d.png', k=6):
    """preview only: slimes that wobble and are pushed for a moment when they are hit"""
    out = []
    for j, (p, h) in enumerate(zip(P, hits)):
        for t in range(n): q = (j * 2 + t) % k; a, b = t * ms, (t + 1) * ms; out.append({'png': pic % q, 'pos': p, 'at': a, 'until': b})
    return out


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    P = foes(d, FOES); hand = (d.hand[0] - FX, d.hand[1] - FY); t1 = GO + 50; t2 = t1 + HOP; C = [{'part': 'cast', 'at': 0}] + [c for (a, b, g), t in zip(chain(hand, P), (t1, t2)) for c in clips_for(a, b, at=t - 50, side=g)]
    for i, (p, t) in enumerate(zip(P, (t1, t2))): a = t + NH * 50; b = a + NS * 50; C += [{'part': f'hit_{i + 1}', 'at': t, 'pos': p, 'any': True}, {'part': f'shock_{i + 1}', 'at': a, 'until': b, 'pos': p, 'any': True}, {'part': f'shock_{i + 1}_end', 'at': b, 'pos': p, 'any': True}]
    return {'len': 1800, 'moments': [50, 100, 150, 200, 250, 300, 400, 500, 800], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (650, 'idle')], 'sprites': slimes(P, (t1, t2), 14), 'clips': C}


SIDE_NOTE = 'nothing may cross Kiana: the bolt that leaves her hand swings away from her body. Lay it with side = away(hand, target): its first joint swings to that side and its first piece has the shape that bends there (a = side 1, b = side -1), then the shapes alternate; when the enemy stands below her on the far side of her hand, walk() goes round her feet by itself (around() in arc.py). All jumps use side 0. '
TONE_NOTE = 'the four tones of the lightning lie on four layers (trail, projectile, front, impact). Draw the same layer of ALL pieces of the bolt and of the burst before the next layer, as the order numbers say: then no joint can be seen'


def meta(anim, d, phase):
    """what the metadata says beyond what the exporter measures itself"""
    if anim == 'area': return area_meta(d, phase)
    q = heading(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'feeler'), (1, 'strike')], 'note': TONE_NOTE}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(2, 'release', {'starts_part': 'bolt pieces from the anchor emission to the enemy, or to the end of the reach if nobody is there'}), (3, 'strike')], 'max_range_px': REACH, 'max_jump_px': JUMP, 'jumps': 1, 'jump_delay_ms': HOP, 'first_bolt_side': 'away_from_body', 'note': SIDE_NOTE + 'lay the bolt from the anchor emission; the jump starts where the last piece of the first bolt ends, not at the middle of the enemy. ' + TONE_NOTE}
    if phase == 'miss': return {'origin': 'impact_center', 'next': None, 'events': [(0, 'ground_contact'), (7, 'ground_clear')], 'note': 'nobody in reach: lay the bolt (with the same side rule as in cast) from the hand to the end of the reach (or to a wall), put this part exactly on the end of its last piece and start it one frame (50 ms) after the pieces'}
    i = phase.split('_')[1]; end = phase.endswith('_end'); h = HITS[int(i) - 1]
    if phase.startswith('hit'): return {'origin': 'impact_center', 'next': f'shock_{i}', 'events': [(0, 'first_contact'), (0, 'impact'), (0, 'damage_pulse')], 'ground_footprint': {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': h[5], 'radius_y_px': round(h[5] * K)}, 'collision': None, 'aim_at': 'body_center', 'note': 'single target. Start it one frame (50 ms) after the pieces of the bolt that ends here. ' + TONE_NOTE}
    return {'origin': 'impact_center', 'next': None if end else f'shock_{i}_end', 'events': [(NE_ - 1, 'ground_clear')] if end else [], 'made_for_body_px': [BODY[0] * 2, BODY[1] * 2]}


# ================================================================================================ AREA: ONE SNAP ALL ROUND HER
# The game (cast_area, mayhem_wave.gd): a ring centred on her, radius 40 px, that hurts once. Her pose cast_area: the arm goes up (0-3) and comes down on frame 4 (222 ms).
# Story: sparks rush into the hand she raises, a knot of current grows in it; when the arm comes down the bolt leaves her palm for the enemies round her (the bolt pieces of the forward version)
# and at the same moment a crooked ring of current bursts out of the ground round her, from the edge of her clear zone out to the edge of the area, tears into threads and leaves burnt cracks.
from LLL import ringbolt as area_ringbolt, volt as area_volt
area_THRUST = [50, 50, 50, 72]                                             # the pose clock (as in LLL area): frame 4 begins at 222 ms
area_RAISE1 = {'N': (-7, -45), 'NE': (20, -30), 'E': (15, -18), 'SE': (18, -35), 'S': (10, -30), 'SW': (-17, -35), 'W': (-14, -41), 'NW': (-19, -38)}      # her hand on its way up (frame 1 of cast_area)
area_RAISE = {'N': (-8, -45), 'NE': (15, -38), 'E': (14, -38), 'SE': (14, -42), 'S': (8, -29), 'SW': (-13, -42), 'W': (-9, -44), 'NW': (-13, -41)}      # her raised hand (frames 2 - 3)
area_R, area_NRG = 40, 12
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'ring': (area_NRG, 50, False, 'any')}
area_PH.update({f'{p}_{j + 1}{e}': (n, 50, lp, 'any') for j in range(2) for p, e, n, lp in (('hit', '', NH, False), ('shock', '', NS, True), ('shock', '_end', NE_, False))})
area_HITS = ((7, 24, -2.3, 6, 31, 15, 5), (12, 24, -1.6, 6, 8, 16, 5))    # the hits of the forward version, a little smaller: the enemies stand only 40 px from her, so the burnt tracks stay short and her feet clear
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'arc_ring', 'body': 'cast_hold'}
VIEW['area'] = ((256, 204), lambda dn: (128, 128))


class area_At:
    def __init__(s, p): s.hand = p
    def hand_at(s, i): return s.hand


def area_cast(d, f):
    """0-3 sparks rush into the hand she raises, the knot grows; 4 her arm comes down: the feeler leaves the palm (the bolt pieces and the ring start here), 5 the white bolt, 6-8 the knot dies (= frames 2-6 of the forward cast)"""
    if f >= 4: return cast(d, f - 2)
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); p = (FX + (area_RAISE1 if f < 2 else area_RAISE)[d.name][0], FY + (area_RAISE1 if f < 2 else area_RAISE)[d.name][1]); st.mark('emission', *p)
    pull(lay, area_At(p), f + .5, 11)
    if f >= 1: heart(st, *p, (1.4, 2.4, 3.2)[f - 1], f, 11, ('cast_back',) * 4 if d.away else ('cast',) * 4)
    st.pool(*p, (10, 14, 18, 22)[f], (74, 40, 255), (.08, .16, .24, .32)[f], .9); return st


@lru_cache(None)
def area_roots(): return Roots(331, FX, FY, 47, 7, 1.6, r0=21, forks=2, jag=.15, low=.55)


def area_ring(f):
    """the ring of current: it bursts out of the ground just outside her clear zone (22 px) and races out to the edge of the area (40 - 46 px) in three pictures, flings short forks outwards,
    tears into threads; the current it drove into the ground runs on as live arcs along the cracks it burns, then they cool"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); Rr = (22, 31, 38, 42, 44, 45, 46, 46, 46, 46, 46, 46)[f]; far = _gy < FY - 1; behind = far & (np.abs(_gx - FX) < 21) & (_gy > FY - 58)      # the far half of the ring stays off her silhouette (6 px), it seems to pass behind her
    if f >= 1: area_roots().crack(st.ground, min(1, .35 + .22 * (f - 1)), heat=clamp(1 - (f - 3) / 4), fade=clamp((f - 6) / 5.5), pit=2.5)
    if 1 <= f <= 9: area_roots().crawl(st.ground, f - 1, .42, 1.4, hold=2)
    if f < 7:
        T = area_ringbolt(331, FX, FY, Rr, f, 6 if Rr < 30 else 8, 2, .12, .14, (1, 2, 3, 4, 3, 2, 1)[f], .45)
        for lay, clip in ((st.back, far & ~behind), (st.front, ~far)): area_volt(lay, T, (1.5, 2.3, 2.5, 2.2, 1.6, 1.1, .7)[f], cut=(0, 0, 0, .12, .36, .60, .82)[f], hot=(1, 1, 1, 1, .6, .4, .4)[f], halo=(.4, 1.2, 2.0) if f < 4 else (.3, .9, 1.6), end=1, clip=clip, side=MAGV)
    L = (.22, .26, .22, .17, .12, .08, .05, .02)[f] if f < 8 else 0
    if L > .02:                                                         # the light on the ground: a crooked band under the ring, in steps, never a disc under her
        if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
        u, v = _gx - FX, (_gy - FY) / K; a = np.arctan2(v, u) / 6.28318; R = np.hypot(u, v) * (1 + .06 * wavp(97, a * 13, 2.1, 13, 8)); dd = R - Rr
        q = np.where(dd < 0, np.exp(-(dd / 11) ** 2), np.exp(-(dd / 7) ** 2)) * (R > 14); q = np.digitize(q, (.18, .40, .66, .88)) / 4.0; st.glow += (q * L)[..., None] * np.float32((96, 52, 255))
    return st


def area_foes(d):
    """preview: two enemies in reach round her: the first near where she points, the second about a quarter round, both where a bolt reaches them without crossing her"""
    hand = (d.hand[0] - FX, d.hand[1] - FY); g = math.atan2(d.dy / K, d.dx); box = (-10, -48, 10, 3)
    def pt(a, r=40): return (round(math.cos(g + math.radians(a)) * r), round(math.sin(g + math.radians(a)) * r * K))
    def ok(p): return not (abs(p[0]) < 22 and -58 < p[1] < 12)
    def path(a, b, side): J = walk(*a, *b, side); return [(x, y) for h, x, y in J] + ([(J[-1][1] + END[J[-1][0]][0], J[-1][2] + END[J[-1][0]][1])] if J else [])
    def clear_(P, hx_=None):
        Q = [(lerp(a[0], b[0], t), lerp(a[1], b[1], t)) for a, b in zip(P, P[1:]) for t in np.linspace(0, 1, 9)]
        return all(max(box[0] - x, x - box[2], box[1] - y, y - box[3]) > 7 for x, y in Q if hx_ is None or math.dist((x, y), hx_) > 7)
    for a in (0, 32, -32, 56, -56, 80, -80):
        p = pt(a); b = (p[0], p[1] - ZB)
        if ok(p) and clear_([hand] + path(hand, b, away(hand, b)), hand): break
    for da in (100, -100, 120, -120, 80, -80, 140, -140, 60, -60):
        q = pt(a + da, 38); e = path(hand, b, away(hand, b))[-1]
        if ok(q) and clear_(path(e, (q[0], q[1] - ZB), 0)): return [p, q]
    return [p]


def area_timeline(d):
    P = area_foes(d); hand = (d.hand[0] - FX, d.hand[1] - FY); t1 = 272; t2 = t1 + 100; C = [{'part': 'cast', 'at': 0}, {'part': 'ring', 'at': 222, 'any': True}]
    C += [dict(c, anim='forward') for (a, b, g), t in zip(chain(hand, P), (t1, t2)) for c in clips_for(a, b, at=t - 50, side=g)]
    for i, (p, t) in enumerate(zip(P, (t1, t2))): a = t + NH * 50; b = a + NS * 50; C += [{'part': f'hit_{i + 1}', 'at': t, 'pos': p, 'any': True}, {'part': f'shock_{i + 1}', 'at': a, 'until': b, 'pos': p, 'any': True}, {'part': f'shock_{i + 1}_end', 'at': b, 'pos': p, 'any': True}]
    return {'len': 1600, 'moments': [50, 150, 222, 272, 322, 372, 472, 650, 1000], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': slimes(P, (t1, t2), 13), 'clips': C}


def area_meta(d, phase):
    if phase.startswith(('hit', 'shock')): return meta('forward', d, phase)      # the hits of the forward version, a little smaller (area_HITS): same anchors and events
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (4, 'release', {'starts_part': 'ring, and the bolt pieces of the forward version from the anchor emission'}), (5, 'strike')],
                                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 start ring at her feet and lay the bolt (forward parts bolt_XXa/b) from the anchor emission to the first enemy in reach, side = away(hand, target); then jump on to the others round her (side 0), 100 ms apart, each with forward hit_N / shock_N. Never lay a bolt to an enemy that stands behind her body on screen, nor a jump that passes her body: jump round her instead. ' + TONE_NOTE}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'release'), (1, 'first_contact'), (1, 'damage_pulse', {'ring_radius_px': area_R}), (3, 'full_reach'), (area_NRG - 1, 'ground_clear')], 'ground_footprint': oval, 'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [1, 2, 3]},
            'note': 'start it on frame 4 of cast (222 ms). The game hurts at 60 ms after the cast: the picture leads with the arm coming down, so start the pulse at 222 ms if you can. Nothing is drawn within 21 px of her feet'}
