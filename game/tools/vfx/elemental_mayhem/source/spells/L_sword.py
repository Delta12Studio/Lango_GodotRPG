"""L - Lightning on the sword (tier 1), and the kit of every lightning sword (LL, LLL, FL, IL, FFL, IIL, FLL subclass Bolt and change looks, sizes and the heavy blow).
Thin magenta feelers jump in from the air and the current runs up the steel: the blade glows white in a violet sleeve and small arcs crackle along it, one spark hops off now and then.
Every swing tears a crescent of glowing violet air, and along its leading edge the white bolt cracks, jagged, with needle forks thrown outward; the bolt cools and breaks, the air tears into violet threads, sparks fly on.
The heavy third blow is L's own bite (L.py): crooked forks, burnt roots, a flood of light. The spin closes the bolt into a ring. At the end the current sputters, pops off the point and goes out.
Only the lightning is painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
import sys
from E_sword import Sword, module, faceless, behind, silhouette, P_
from LLL import VOLT, MAGV, HAZE, WHT, volt, fork, forked, closed, Zap, Roots
import L as Lf
from FFF_sword import CLIP, SPRITE, HIT, TS, steel, hidden, mark

DEEPV = hx('#1c0a44')
SCORCH = hx('#2b1838')                                                     # the cold crack: a thin dark line


class Scar(Roots):
    """the burnt cracks the current leaves in the earth (every lightning sword). 4 or 5 jagged cracks of clearly different lengths at uneven angles, a gap on the side she stands on,
    each long one branching once. They glow violet near the middle and cool outward to a thin dark line that thins to nothing: no blobs, no knots, no pit.
    The live arcs of Roots.crawl run along the same cracks."""
    def __init__(s, seed, x, y, R, gap, w=2.0, wide=1.75, away=False):
        r = np.random.default_rng(seed * 31 + 977); s.x, s.y, s.R, s.w, s.T, s.k, s.S = x, y, R, w, [], [], []
        n = 4 + int(r.random() < .6); wt = r.uniform(.5, 1.7, n); c = (np.cumsum(wt) - wt / 2) / wt.sum()
        A = gap + wide / 2 + (6.2832 - wide) * c + r.uniform(-.06, .06, n); Ls = [1.0, .70, .50, .36, .25][:n]; r.shuffle(Ls)
        if away:                                                           # seen from behind the hit is right over her head: no crack runs straight up the screen from it (that reads as horns), they lie out to the sides
            o = gap + math.pi; q = (A - o + math.pi) % 6.2832 - math.pi; A = np.where(np.abs(q) < 1.0, o + np.sign(q + 1e-6) * (1.0 + .3 * np.abs(q)), A); R = R * .8
        for a, l in zip(A, Ls):
            P, sv = s.walk(r, a, 3.4, l * R, (0.0, 0.0), 0.0); s.add(P, sv, 0)
            if l * R > 11:                                                 # one branch, off the middle of the crack
                j = int(round((len(P) - 1) * r.uniform(.38, .6))); b = a + r.choice([-1, 1]) * r.uniform(.5, .85)
                Q, sq = s.walk(r, b, 0.0, (l * R - sv[j]) * r.uniform(.45, .7), P[j], sv[j])
                if len(Q) > 1: s.add(Q, sq, 1)

    @staticmethod
    def walk(r, a, r0, l, o, s0):
        P = [(o[0] + math.cos(a) * r0, o[1] + math.sin(a) * r0)]; sv = [s0 + r0]; h = a; t = r0
        while t < l - .5:
            q = min(r.uniform(2.4, 4.4), l - t); h = a + float(np.clip(h - a + r.uniform(-.6, .6), -.48, .48)); P.append((P[-1][0] + math.cos(h) * q, P[-1][1] + math.sin(h) * q)); t += q; sv.append(s0 + t)
        return P, sv

    def add(s, P, sv, k):
        Ps = [(s.x + p[0], s.y + p[1] * K) for p in P]; s.T.append((Ps, k)); s.k.append([v / s.R for v in sv]); s.S.append((Ps, sv, k, sv[-1]))

    def burn(s, lay, g, end=14, hot=None):
        """g = frames since the strike, gone at g = end: the cracks race out in two frames, glow, cool from the tips inward, then the tips thin away and the rest fades"""
        if g < 0: return
        fade = clamp((g - .5 * end) / (.5 * end)); a = 1 - fade
        if a < .05: return
        grow = min(1.0, .5 + .26 * g); hr = s.R * .72 * clamp(1 - (g - 1) / (.66 * end)); Z, Zt = Zap(), Zap()
        for P, sv, k, Lt in s.S:
            lim = min(grow * s.R, Lt * (1 - .55 * fade)); i_ = [i for i, v in enumerate(sv) if v <= lim + .01]
            if len(i_) < 2: continue
            Q, V = [P[i] for i in i_], [sv[i] for i in i_]; wv = [max(.7, s.w * (1 - v / Lt) ** .8 * (1 if k == 0 else .72)) for v in V]
            c = next((i for i, v in enumerate(V) if v / Lt > .68), len(V)); c = max(2, c)
            Z.rib(Q[:c], wv[:c])
            if c < len(Q): Zt.rib(Q[c - 1:], [.7] * (len(Q) - c + 1))
        m = Z.mask().astype(bool); mt = Zt.mask().astype(bool) & ~m
        lay.alpha = .42 * a; lay.put(mt, SCORCH); lay.alpha = .80 * a; lay.put(m, SCORCH)
        if hr > 1.5:
            D = np.hypot(_gx - s.x, (_gy - s.y) / K)
            for j, (lv, c_) in enumerate(zip((1.0, .66, .36, .18), hot or (VOLT[1], HAZE[3], VOLT[2], HAZE[4]))):
                if j == 3 and g > 3: continue
                lay.alpha = min(1.0, 1.25 * a); lay.put((m | mt) & (D < hr * lv), c_)
        lay.alpha = 1.0


@lru_cache(None)
def scar(seed, R, gap, w=2.0, away=False): return Scar(seed, FX, FY, R, gap, w, away=away)


@lru_cache(None)
def _her(body, tx, ty, r=6):
    """her outline in every picture of the swing and at rest, grown by r px, moved to where she stands seen from the hit"""
    M = silhouette('idle', body, 0)
    for i in range(6): M = M | silhouette('attack', body, i)
    M = cv2.dilate(M.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    return cv2.warpAffine(M, np.float32([[1, 0, tx], [0, 1, ty]]), (W, H), flags=cv2.INTER_NEAREST) > 0


def _rib(paths, w):
    """a wide ribbon over the paths: which side of the swing a stroke belongs to"""
    Z = Zap()
    for P in paths:
        if len(P) > 1: Z.rib(P, [w] * len(P))
    return Z.mask().astype(bool)


class Bolt(Sword):
    ID, NAME, TIER = 'L', 'Lightning', 1
    NA, NB = 12, Lf.NH
    BAND = P_('#26105a', '#3a1690', '#5424c0', '#7a3ce8', '#a86cff', '#d8a8ff', '#f4e0ff')      # the glowing air of the crescent: dark ultraviolet where it trails -> pale lilac at the leading edge
    BLV = (.05, .17, .30, .45, .60, .76, .90)
    RIM = DEEPV
    TEETH = .10
    FADE = 2.2                                                             # how fast the air of the crescent dims
    CLEAR = .80                                                            # how solid the glowing air is (the bolt and its edge stay solid)
    LIGHT = (35, 13.0, 4, (1, 1), 5)                                       # radius, width, sparks, -, seed (slash_2 the same, seed + 12)
    HEAVY = (44, 18.0, 6, (1, 1), 29)
    SPIN = (38, 15.0, 7, (1, 1))
    CW = 1.5                                                               # white core of the current on the steel
    EDGE = (2.1, 2.7, 2.4)                                                 # white core of the bolt on the crescent: light, heavy, spin
    STRANDS = ((0.0, 1.0, 0, None, True),)                                # bolts along the crescent: where across it (v), width, seed, colours, needle forks
    RIMA = .62                                                             # how solid the outline of a young crescent is
    GAIN = 1.0                                                             # how full the body of the crescent is (its air sheet times this)
    VEIL = .5                                                              # the old veil of the crescent thins out and goes (over this much of the cooling), tier 3 on
    HALO = 0.0                                                             # tier 3: a dark glow round the crescent (its blur in px), in HALOC
    HALOC = P_('#2b2058', '#4a2f9a')
    FEEL = 5                                                               # feelers that jump in while the blade drinks current
    WHIPS = 0                                                              # long magenta needles off the steel that jump to a new place every picture
    NEEDLE = 1.0                                                           # how long its needle forks are
    JAG = (1.2, 3.0)                                                       # how far its kinks swing out, px
    ARCS = 2                                                               # crackles on the steel at a time
    V, M, HZ, W_, DV = VOLT, MAGV, HAZE, WHT, DEEPV                  # the palette: main bolt, side arcs, air tones, white, deepest
    HOT = (VOLT[1], HAZE[3], VOLT[2], HAZE[4])                             # the glowing middle of the cracks, outer -> core
    SLV, CRK = VOLT, (VOLT, MAGV)                                          # colours of the sleeve and of the crackles
    POOL = (96, 50, 255)
    DUST = 0.0
    FIN_R = 22
    FIN_LIGHT = (40, .8)                                                    # radius and strength of the light of the bite on the ground
    FIN_EVENTS = [(0, 'impact'), (2, 'arcs_crawl'), (Lf.NH - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe that was hit: the bite of L (forward, hit_1). Note: mayhem_weapon.gd plays no burst for one-letter keys today; this bite is the heavy blow of the original L imbue and may be left out'

    # -------------------------------------------------------------------------------------------- the current on the steel
    def sleeve(s, lay, g, t, w, lo=0.0, hi=1.0, T=0.0, body=None, hot=1.0, arcs=None, seed=3, N=None, rel=None, stop=None, life=(1.6, 2.8), cols=None):
        """the steel in a sleeve of current: a white core with lilac, violet and ultraviolet round it, small arcs that crackle along it. lo..hi = the charged piece of the steel"""
        tmp = Lay(); bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by); cols = cols or s.SLV; arcs = s.ARCS if arcs is None else arcs; kf = int(round((T % N if N else T) * 2))      # N: a loop of N frames, the last picture leads into the first
        if hi <= lo or w < .25: return
        if Lb < 5:                                                          # the steel points at the viewer: a knot of current over the fist
            if hi > .5:
                for c, r_ in zip(cols, (w + 2.4, w + 1.5, w + .7, w * .55)):
                    if r_ > .5: tmp.put(closed(Zap().blob([(t[0] + math.cos(a) * r_ * (1 + .25 * ((i + kf) % 2)), t[1] - 1 + math.sin(a) * r_ * (1 + .25 * ((i + kf) % 2))) for i, a in enumerate(np.arange(8) * math.pi / 4 + .2)]).mask()), c)
        else:
            ux, uy = bx / Lb, by / Lb; nx, ny = -uy, ux; s0 = max(lo, 2.5 / Lb); L0, L1 = Lb * s0, Lb * hi + (1.5 if hi > .97 else .5)
            if L1 - L0 >= 1.5:
                m = max(2, int((L1 - L0) / 4)); D = np.linspace(L0, L1, m + 1); q = np.random.default_rng(seed * 13 + kf); o = q.uniform(-.5, .5, m + 1); o[0] = o[-1] = 0
                volt(tmp, [([(g[0] + ux * D[k] + nx * o[k], g[1] + uy * D[k] + ny * o[k]) for k in range(m + 1)], 0)], w, cols, hot=hot, halo=(.55, 1.25, 2.0), end=.85, rough=.35, seed=seed + kf)
            for i, age, lf, r in cyc(T, N or s.NA, arcs, life, seed + 5, rel, stop):
                q1 = r.uniform(.10, .62) * hi; q2 = min(hi + .06, q1 + r.uniform(.24, .40)); sd = r.choice([-1, 1])
                if q2 - q1 < .14 or Lb * (q2 - q1) < 3.5: continue
                p1 = (g[0] + bx * max(q1, lo) + nx * sd * .6, g[1] + by * max(q1, lo) + ny * sd * .6); p2 = (g[0] + bx * q2 - nx * sd * .6, g[1] + by * q2 - ny * sd * .6)
                P = fork(int(r.integers(1 << 30)), p1, p2, int(age * 2), 2, .42, 0, .3, .4, .2)
                volt(tmp, P, (.95 if i % 2 else 1.15) * min(1.2, .55 + .45 * w / s.CW), s.CRK[i % 2], hot=hot if age < lf * .6 else min(hot, .6), halo=(.45, 1.0, 1.6), end=.5, seed=i)
            for i in range(s.WHIPS if hi > .5 else 0):                     # long magenta needles that jump off the steel, somewhere else in every picture
                r = np.random.default_rng(seed * 7 + kf * 13 + i); q1 = r.uniform(.35, .98) * hi; sd = 1 if (kf + i) % 2 else -1; b = r.uniform(.25, .9); l = r.uniform(6, 11) * min(1, w / s.CW)
                p1 = (g[0] + bx * q1, g[1] + by * q1); p2 = (p1[0] + (nx * sd * math.cos(b) + ux * math.sin(b)) * l, p1[1] + (ny * sd * math.cos(b) + uy * math.sin(b)) * l)
                volt(tmp, fork(int(r.integers(1 << 30)), p1, p2, 0, 2, .3, 1, .5, .4, .15), .85, s.M, hot=hot, halo=(.45, 1.0, 1.5), end=.25, seed=i)
        faceless(tmp, body); m = tmp.on(); lay.a[m] = tmp.a[m]

    def onblade(s, st, g, t, w, back, body, **k): s.sleeve(st.cast_back if back else st.cast, g, t, w, body=body, T=k.get('T', 0.0), seed=k.get('seed', 3))

    def glow(s, st, g, t, k, r=24): x = (g[0] + t[0]) / 2; st.pool(lerp(FX, x, .55), FY + 1, r, s.POOL, k)

    def trickle(s, lay, T, N, g, t, n, seed, rel=None, stop=None, fall=1.0, life=(2.5, 4.0), gh=2):
        """sparks that hop off the steel and die"""
        for i, age, lf, r in cyc(T, N, n, life, seed, rel, stop):
            q = r.uniform(.3, .98); x0, y0 = lerp(g[0], t[0], q), lerp(g[1], t[1], q); a = r.uniform(-2.8, -.35) if i % 3 else r.uniform(.3, 2.8); v = r.uniform(1.3, 2.3)
            p = lambda e: (x0 + math.cos(a) * v * e, y0 + math.sin(a) * v * e * .8 + .3 * e * e * fall)
            c = (s.W_, s.V[2], s.V[1], s.V[0])[min(3, int(4 * age / lf))]; lay.line([p(max(0, age - .7)), p(age)], c, 1)

    # -------------------------------------------------------------------------------------------- the crescent
    def band(s, T, C, R, w, arc, lift, head, tail, cool=0.0, age=0.0, seed=5, sq=.68, root=.72, drop=0.0, span=1.0, hot=1.0, teeth=None):
        drop, cool = 0.0, cool * s.FADE                                     # glowing air does not fall: it dims and tears
        s._geo = (T, C, R, w, arc, lift, head, tail, cool, age, seed, sq, root, drop, span)
        return super().band(T, C, R, w, arc, lift, head, tail, cool=cool, age=age, seed=seed, sq=sq, root=root, drop=drop, span=span, hot=hot, teeth=teeth)

    def slab(s, far, near, k): return [(far, near, s.BLV, s.BAND)]           # glowing air has no underside

    def edge(s, geo, strand=(0.0, 1.0, 0, None, True)):
        """the white bolt along the leading edge of the crescent -> [(points, rank)] and the paths that lie on her far side and on her near side.
        Its kinks sit on a fixed grid along the swing, so the bolt keeps its shape while it grows and only shivers from frame to frame"""
        T, C, R, w, arc, lift, head, tail, cool, age, seed, sq, root, drop, span = geo; vS, sdo, ndl = strand[0], strand[2], strand[4]; seed = seed + sdo
        if head - tail < .05: return [], [], []
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; Ln = abs(a1 - a0) * R; kf = int(round(T * 2)); du = 6.0 / Ln
        op = lambda u: root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2); z = lambda u: lerp(lift[0], lift[1], u)
        def at(u, v, o=0.0):
            t = (u - tail) / (head - tail); Wd = w * math.sin(min(t / .58, 1) * math.pi / 2) ** 1.2 * clamp((1 - t) / .24) ** .75 * span; A = a0 + (a1 - a0) * u; Ru = R * op(u) + v * Wd
            nx, ny = math.cos(A), math.sin(A) * sq; l = math.hypot(nx, ny) or 1; o = o * min(1, Wd / 4.5)
            return (C[0] + math.cos(A) * Ru + nx / l * o, C[1] + math.sin(A) * Ru * sq - z(u) + drop * (.5 + .5 * t) + ny / l * o), A, Wd, (nx / l, ny / l)
        h = lambda j, k=0: ((math.sin(j * 12.9898 + seed * 3.1 + k * 7.7) * 43758.5453) % 1.0)
        S_, O_, sg_ = [0.0], [0.0], 1                                         # the kinks: uneven steps along the swing, now and then a big swing out, mostly to the other side
        for j in range(1, 99):
            S_.append(S_[-1] + lerp(3.5, 10.5, h(j, 6) ** 1.3)); sg_ = -sg_ if h(j, 4) < .74 else sg_; O_.append(sg_ * lerp(*s.JAG, h(j)) * (1.7 if h(j, 5) > .86 else 1))
            if S_[-1] > Ln: break
        J = [j for j in range(1, len(S_)) if tail < S_[j] / Ln < head]; U = [tail] + [S_[j] / Ln for j in J] + [head]; K_ = [None] + J + [None]
        q = np.random.default_rng(seed * 101 + kf); P, side, nd = [], [], []
        for k_, (u, j) in enumerate(zip(U, K_)):
            o = 0.0 if j is None else O_[j] + q.normal(0, .45)
            if k_ and (u - U[k_ - 1]) * Ln > 7:                              # fine crackle inside a long stroke
                um = (u + U[k_ - 1]) / 2 + (q.uniform(-.12, .12)) * (u - U[k_ - 1]); om = (O_[K_[k_ - 1]] if K_[k_ - 1] else 0) * .5 + o * .5 + q.choice([-1, 1]) * q.uniform(.5, 1.0); pm, Am, _, _ = at(um, vS, om); P.append(pm); side.append(math.sin(Am) >= 0)
            p, A, Wd, n = at(u, vS, o); P.append(p); side.append(math.sin(A) >= 0)
            if ndl and j is not None and j % 3 == 1 and h(j, 1) < .8 and .1 < (u - tail) / (head - tail) < .9 and Wd > 3: nd.append((p, A, Wd, n, j))
        out = [(P, 0)]; far, near = [], []
        for k in range(len(P) - 1): (near if side[k] and side[k + 1] else far).append([P[k], P[k + 1]])
        for p, A, Wd, n, j in nd:                                          # needle forks thrown outward, leaning back along the swing
            tx, ty = -math.sin(A) * sg, math.cos(A) * sg * sq; l_ = math.hypot(tx, ty) or 1; tx, ty = tx / l_, ty / l_; b = .45 + .35 * h(j, 2); l = (3.5 + 5.5 * h(j, 3)) * min(1, Wd / w * 1.6) * s.NEEDLE
            e = (p[0] + (n[0] * math.cos(b) - tx * math.sin(b)) * l, p[1] + (n[1] * math.cos(b) - ty * math.sin(b)) * l)
            F = [(Q, k + 1) for Q, k in fork(seed * 7 + j, p, e, kf, 1 if l < 6 else 2, .25, 1 if l > 7 else 0, .5, .5, .1, 0, 0)]; out += F
            (near if math.sin(A) >= 0 else far).extend([Q for Q, k in F])
        return out, far, near

    def halves(s, st, *sheets, d=None, speck=6, T=0.0):
        """the glowing air painted in one piece, the bolt over it; then every pixel goes behind her or in front of her"""
        F_, N_ = (np.maximum.reduce([q[i] for q in sheets]) for i in (0, 1)); tmp = Lay(); bk, fr_ = Lay(), Lay()
        if s.HALO and max(F_.max(), N_.max()) >= .1:                         # a storm-dark glow round the whole crescent, under it
            age = getattr(s, '_geo', (0,) * 10)[9]; k = max(0.0, 1 - .40 * age); Hf, Hn = (cv2.GaussianBlur(np.minimum(q, 1), (0, 0), s.HALO) * 2.6 * k for q in (F_, N_)); G = np.maximum(Hf, Hn); hl = Lay()
            for lv, c, a_ in zip((.12, .30), s.HALOC, (.55, .70)): hl.alpha = a_; hl.put(G > lv, c)
            frh = Hn >= Hf; m = hl.on(); bk.a[m & ~frh] = hl.a[m & ~frh]; fr_.a[m & frh] = hl.a[m & frh]; s._hm = m
        if max(F_.max(), N_.max()) >= .1:
            for far, near, lv, cols in sheets:
                G = np.maximum(far, near) * s.GAIN
                if G.max() > .1:
                    steps(tmp, G, lv, cols, rim=s.RIM, soft=.40, speck=speck, hole=6); body = tmp.on() & ~(tmp.a[..., :3] == np.uint8(s.RIM)).all(-1)
                    for j in (len(lv) - 2, len(lv) - 1): tmp.put(body & (G > lv[j]), cols[j])
            s.gloss(tmp, np.maximum(F_, N_), T)
        fr = cv2.blur(N_, (5, 5)) >= cv2.blur(F_, (5, 5)); on = tmp.on(); bk.a[on & ~fr] = tmp.a[on & ~fr]; fr_.a[on & fr] = tmp.a[on & fr]
        if s.HALO: bk.a[on & fr] = 0; fr_.a[on & ~fr] = 0                    # the crescent itself covers its glow on both sides
        geo = getattr(s, '_geo', None)
        if geo is not None and geo[7] < .97:
            T_, C, R, w, arc, lift, head, tail, cool, age, seed, sq = geo[:12]; B = Lay(); far, near = [], []
            k = 0 if R < s.HEAVY[0] - 2 else 1
            if sq < .66: k = 2
            hot = clamp(1.35 - .26 * age); cut = clamp(.24 * (age - 1.2)); prof = lambda t: np.clip(.32 + .68 * np.sin(np.minimum(1, t / .55) * np.pi / 2), 0, 1) * np.clip((1.06 - t) / .16, .5, 1)
            for st_ in s.STRANDS:                                           # the inner strands first, the bolt of the leading edge over them
                Tb, f_, n_ = s.edge(geo, st_); far += f_; near += n_; c_ = st_[3] or s.V
                if Tb: volt(B, Tb, s.EDGE[k] * st_[1] * max(.35, 1 - .10 * age), c_ if hot > .5 else (c_[0], c_[1], s.HZ[4], s.W_), side=s.M, cut=cut, hot=hot, halo=(.6, 1.4, 2.2), end=.5, prof=prof, seed=seed + st_[2] + int(round(T_ * 2)))
            if B.on().any():
                NM, FM = _rib(near, 11), _rib(far, 11); on = B.on(); nr = on & ((NM & ~FM) | (NM & FM & fr) | (~NM & ~FM & fr))
                bk.a[on & ~nr] = B.a[on & ~nr]; fr_.a[nr] = B.a[nr]
        if s.HALO and getattr(s, '_hm', None) is not None:                 # the glow never outlives the crescent: none of it further than 4 px from what still shows
            vis = (tmp.a[..., 3] > 200) | (B.on() if geo is not None and geo[7] < .97 else False); far_ = s._hm & ~(cv2.dilate(np.uint8(vis), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0)
            bk.a[far_] = 0; fr_.a[far_] = 0; s._hm = None
        if d is not None and (d.near or d.away):                            # beside her body a swing toward the viewer stays whole in front, one away whole behind
            side = np.abs(_gx - FX) > 20
            if d.near: m = side & bk.on(); m2 = m & ~fr_.on(); fr_.a[m2] = bk.a[m2]; bk.a[m] = 0
            else: m = side & fr_.on(); m2 = m & ~bk.on(); bk.a[m2] = fr_.a[m2]; fr_.a[m] = 0
        for lay, src in ((st.back, bk), (st.front, fr_)):
            m = src.on()
            if m.any(): lay.a[m] = src.a[m]

    def gloss(s, tmp, G, T):
        """the glowing air is see-through; the lit edge and the outline stay solid"""
        from I_sword import keys, key_
        ky = keys(tmp.a[..., :3]); clear = tmp.on() & np.isin(ky, [key_(c) for c in s.BAND[1:5]]); tmp.a[..., 3][clear] = int(255 * s.CLEAR); dim = tmp.on() & np.isin(ky, [key_(s.BAND[0]), key_(s.RIM)]); age = getattr(s, '_geo', (0,) * 10)[9]; k = clamp((age - .8) / 2.6)
        if k > .3: tmp.a[..., :3][dim] = s.BAND[2]                          # old air: no dark rim any more, only a thin violet veil
        tmp.a[..., 3][dim] = int(255 * s.CLEAR * lerp(s.RIMA, .26, k))
        if s.VEIL and k > .3:                                              # the veil does not linger as a grey smudge: it thins and is gone
            v = clamp((k - .3) / s.VEIL); tmp.a[..., 3][dim] = int(255 * s.CLEAR * s.RIMA * (1 - v) ** 1.5)
            if v > .6: tmp.a[dim] = 0

    def riders(s, st, d, arc, C, R, lift, sq, head_at, now, end, n, size, seed, root=.72, g=2.0, inset=4.0):
        """sparks the bolt throws off where the blade passes: they fly on along the swing and outward and die"""
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(seed); z = lambda u: lerp(lift[0], lift[1], u)
        for i in range(n):
            u = (.38, .64, .86, .52, .95, .74, .45, .90)[i % 8] + r.uniform(-.04, .04); V, life, out, sd = r.uniform(2.4, 3.8), r.uniform(2.6, 3.8), r.uniform(.25, .9), r.uniform(-.5, .5); tb = head_at(min(1, u))
            if tb is None or now < tb: continue
            q = (now - tb) / 40
            if q >= life: continue
            A = a0 + (a1 - a0) * u; Ru = R * (root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2)); ca, sa = math.cos(A), math.sin(A); tx, ty = -sa * sg, ca * sg * sq; nx, ny = ca, sa * sq
            vx, vy = tx * .85 + nx * out, ty * .85 + ny * out + sd * .3; l = math.hypot(vx, vy) or 1; vx, vy = vx / l * V, vy / l * V
            p = lambda e: (C[0] + ca * (Ru + 2) + vx * (1 - .8 ** e) / .2, C[1] + sa * (Ru + 2) * sq - z(u) + vy * (1 - .8 ** e) / .2 + .25 * e * e)
            L = st.front if sa >= 0 else st.back; c = (s.W_, s.V[2], s.V[1], s.V[0])[min(3, int(4 * q / life))]; L.line([p(max(0, q - .9)), p(q)], c, 1)

    def shower(s, st, arc, C, R, lift, sq, head, age, n, seed, root=.72):
        """where the crescent breaks up the glowing air tears into violet wisps: they drift outward, curl, shrink and go dark"""
        geo = getattr(s, '_geo', None)
        if geo is None: return
        tail = geo[7]; a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(seed); z = lambda u: lerp(lift[0], lift[1], u); W_ = geo[3]
        for i in range(max(3, n * 2 // 3)):
            u = (i + r.uniform(.1, .9)) / max(3, n * 2 // 3) * head; v = r.uniform(-.6, .1); ln = r.uniform(3.0, 5.0); e = (tail - u) / .15 - r.uniform(0, .8); tw = r.uniform(-.5, .5); ov = r.uniform(1.0, 1.8)
            if not 0 < e < 4.2: continue
            A = a0 + (a1 - a0) * u; Ru = R * (root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2)) + v * W_ * .8 + ov * e; ca, sa = math.cos(A), math.sin(A)
            b = math.atan2(ca * sg * sq, -sa * sg) + tw + (.35 if i % 2 else -.35) * e; tx, ty = math.cos(b), math.sin(b); x, y = C[0] + ca * Ru, C[1] + sa * Ru * sq - z(u) - .6 * e; h = ln * (1 - .17 * e); bend = (1 if i % 2 else -1) * (1.0 + .25 * e)
            P = [(x - tx * h, y - ty * h), (x - ty * bend * .6, y + tx * bend * .6), (x + tx * h * .8, y + ty * h * .8)]; L = st.front if sa >= 0 else st.back; k = min(3, int(e / 1.05))
            L.line(P, (s.HZ[2], s.HZ[1], s.V[1], s.V[0])[k], 2 if e < 2.2 else 1)
            if e < 1.6: L.line(P[:2], (s.HZ[4], s.HZ[3])[int(e > .8)], 1)

    def extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd):
        """the light of the bolt on the ground under the swing"""
        a = math.radians(lerp(arc[0], arc[1], min(head, .62))); k = max(0.0, 1 - .2 * age) * min(1.0, head * 2)
        st.pool(FX + math.cos(a) * R * .5, FY + math.sin(a) * R * .35, (34 if R < s.HEAVY[0] - 2 else 46) * (.6 + .4 * k), s.POOL, (.16 if R < s.HEAVY[0] - 2 else .20) * k)

    # -------------------------------------------------------------------------------------------- parts
    def aura(s, d, f):
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); s.sleeve(st.cast, g, t, s.CW, body=d.body, T=f, N=s.NA); s.trickle(st.debris, f, s.NA, g, t, 3, 17)
        s.glow(st, g, t, .12 + .02 * math.sin(2 * math.pi * f / s.NA)); return st

    def feelers(s, st, d, f, N, n, mx, my, r0, life, seed, sil, w=.95, rel=None, stop=None, bk=False):
        """thin magenta feelers that jump in from the air round her and touch the steel"""
        fr = Lay(); vw = math.atan2(d.dy, d.dx)
        for i, age, lf, r in cyc(f, N, n, life, seed, rel, stop if stop is not None else (None if N < 50 else N * .5)):
            q = age / lf; a = i * 2.399 + r.uniform(-.3, .3) + vw; ro = r.uniform(*r0); x0, y0 = mx + math.cos(a) * ro, my + math.sin(a) * ro * .72 - 2; e = clamp(q * 2.2)
            ex, ey = lerp(x0, mx, e), lerp(y0, my, e); L = st.cast_back if (math.sin(a) < -.25 or bk) else fr
            P = fork(int(r.integers(1 << 30)), (x0, y0), (ex, ey), int(age * 2), 2 if ro > 16 else 1, .22, 1 if i % 3 == 0 else 0, .4, .5, .14)
            if e > .1: volt(L, P, w * (1.25 if q > .4 else .9), s.M if i % 2 else s.V, hot=1.0 if q < .7 else .55, halo=(.45, 1.0, 1.6), end=.7, seed=i)
        behind(st, fr, sil)

    def charge(s, d, f):
        """the blade drinks current: feelers jump in from all sides, the sleeve swells and crackles harder"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); mx, my = lerp(g[0], t[0], .55), lerp(g[1], t[1], .55); sil = silhouette('idle', d.body, 0)
        s.feelers(st, d, f, s.NA, s.FEEL + 1, mx, my, (15, 24), (2.6, 3.4), 31, sil)
        w = s.CW * (1.25 + .1 * math.sin(2 * math.pi * f / s.NA)); s.sleeve(st.cast, g, t, w, body=d.body, T=f, N=s.NA, arcs=s.ARCS + 1, seed=5); s.trickle(st.debris, f, s.NA, g, t, 4, 23)
        faceless(st.cast, d.body); s.glow(st, g, t, .17 + .04 * math.sin(4 * math.pi * f / s.NA), 30); return st

    def infuse(s, d, f):
        """feelers jump in and touch the grip; the current runs up the steel from the grip to the point, a small crown of forks flashes off the point, then it settles into the sleeve"""
        st = Stage(); i = SPRITE['infuse'][1][f]; g, t = steel('imbue_sword', d.body, i); mark(st, g, t); hi = clamp((f - 2) / 4.5) ** .8; bk = hidden('imbue_sword', d.body, i)
        low = CLIP[d.body][0] in ('south', 'west') and 1 <= i <= 6; sil = silhouette('imbue_sword', d.body, i); T = f * 31.25 / 50
        if f <= 5: s.feelers(st, d, f + .6, 5, s.FEEL, lerp(g[0], t[0], .25), lerp(g[1], t[1], .25), (14, 22), (2.4, 3.0), 61, sil, .9, stop=4.6, bk=bk)
        w = float(np.interp(f, (2, 4, 6, 7, 9, 15), (1.0, 1.4, s.CW * 1.35, s.CW * 1.3, s.CW * 1.1, s.CW))) * (.8 if low else 1); L = st.cast_back if bk else st.cast
        if f >= 2: s.sleeve(L, g, t, w, hi=max(.15, hi), T=T + 8, body=d.body, arcs=s.ARCS if f >= 7 else 1, seed=3)
        if 2 <= f <= 6:                                                     # the head of the current: a white knot running up the steel
            x, y = lerp(g[0], t[0], hi), lerp(g[1], t[1], hi); B = Lay()
            for c, r_ in zip(s.V, (3.8, 2.8, 1.9, 1.0)): B.put(closed(Zap().blob([(x + math.cos(a) * r_ * (1.15 if k % 2 else .8), y + math.sin(a) * r_ * (1.15 if k % 2 else .8)) for k, a in enumerate(np.arange(8) * math.pi / 4 + f * .4)]).mask()), c)
            faceless(B, d.body); m = B.on(); L.a[m] = B.a[m]
        if 6 <= f <= 8:                                                     # the point flashes: a small crown of crooked forks
            B = Lay(); volt(B, forked(17, t[0], t[1], f - 6, (7.5, 6.5, 5.0)[f - 6], -1.2, 5, .8), (1.3, 1.0, .6)[f - 6], s.V, side=s.M, hot=(1, .8, .5)[f - 6], halo=(.5, 1.1, 1.8), end=.4, seed=f)
            faceless(B, d.body, 1.5); m = B.on(); L.a[m] = B.a[m]
        if f >= 7: s.trickle(st.debris, f, 16, g, t, 3, 29)
        s.glow(st, g, t, .06 + .14 * hi * (1.2 if 5 <= f <= 8 else 1), 20 + 14 * hi); return st

    def expire(s, d, f):
        """no more current comes: the sleeve flickers, the last arc pops off the point, a thin violet line cools on the steel and goes out"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t)
        if f in (0, 1, 3): s.sleeve(st.cast, g, t, s.CW * (1, .95, .7)[min(f, 2) if f < 3 else 2], body=d.body, T=f, N=s.NA, hot=(1, 1, .7, .7)[f], arcs=(s.ARCS, 1, 0, 1)[f], seed=3)
        elif f in (2, 4, 5, 6, 7):                                          # out, or only the cooling line on the steel
            c = {2: (s.V[1], s.V[0]), 4: (s.V[2], s.V[1]), 5: (s.V[1], s.V[0]), 6: (s.V[0], s.DV), 7: (s.DV, None)}[f]; B = Lay()
            for k, col in enumerate(c):
                if col is not None: B.line([(lerp(g[0], t[0], .25), lerp(g[1], t[1], .25)), (lerp(g[0], t[0], .95 - .1 * k), lerp(g[1], t[1], .95 - .1 * k))], col, 1 if f > 4 or k else 2)
            if f == 7: B.alpha = .6
            faceless(B, d.body); m = B.on(); st.cast.a[m] = B.a[m]
        if f == 4:                                                          # the last arc leaps off the point into the air
            a = math.atan2(t[1] - g[1], t[0] - g[0]); e = (t[0] + math.cos(a) * 8 + 2, t[1] + math.sin(a) * 6 - 4); B = Lay(); volt(B, fork(23, t, e, 0, 2, .3, 1, .5, .4, .15), 1.1, s.V, side=s.M, halo=(.45, 1.0, 1.6), end=.3); faceless(B, d.body); m = B.on(); st.cast.a[m] = B.a[m]
        r = np.random.default_rng(8)
        for j in range(5):                                                  # its sparks
            e = f - 4 - j * .25; a = -.4 - j * .55 + r.uniform(-.2, .2); v = r.uniform(1.6, 2.6)
            if 0 < e < 4: p = lambda q: (t[0] + math.cos(a) * v * q, t[1] + math.sin(a) * v * q * .8 + .45 * q * q); st.debris.line([p(max(0, e - .7)), p(e)], (s.W_, s.V[2], s.V[1], s.V[0])[min(3, int(e))], 1)
        s.trickle(st.debris, f, s.NA, g, t, 3, 17, stop=0); s.glow(st, g, t, .12 * (1, .9, .35, .7, .9, .3, .15, .05, 0, 0)[f]); return st

    # -------------------------------------------------------------------------------------------- the heavy blow: L's own bite at the foe
    CRACK = (20, 1.8)                                                      # longest crack of the bite (px) and its width at the middle

    def toward(s, d): return math.atan2(-d.dy / K, -d.dx)                  # from the hit toward her, on the ground

    def clear(s, st, d, at):
        """seen from behind (N, NE, NW) the hit lies right behind her head: nothing on the ground and no debris within 6 px of her outline"""
        if d.dy > -.2 or (s.ox(d) and not s._own()): return                 # a hit drawn aside is cleared round her after it moved (aside)
        m = _her(d.body, -round(d.dx * at), -round(d.dy * at))
        for n in ('ground', 'debris', 'shadow'):
            if n in st.L: st.L[n].cut(m)

    def bitten(s, d, f, at, crack, end, fn, *a, **k):
        """L's own bite (L.hit), with its burnt track drawn as the new cracks; its live arcs crawl along them"""
        R, w = crack; gap = round(s.toward(d), 2); m = sys.modules[fn.__module__]; old = {n: getattr(m, n) for n in ('burnt', 'root', 'scorch') if hasattr(m, n)}
        if 'root' in old: m.root = lambda seed, R_, n, w_=1.6: scar(seed, R, gap, w, d.away)
        if 'burnt' in old: m.burnt = lambda st, h, *a_, **k_: scar(h[4], R, gap, w, d.away).burn(st.ground, f, end, s.HOT)
        if 'scorch' in old: m.scorch = lambda st, seed, *a_, **k_: scar(seed, R, gap, w, d.away).burn(st.ground, f, end, s.HOT)
        try: st = fn(*a, **k)
        finally:
            for n, v in old.items(): setattr(m, n, v)
        st.mark('caster_feet', FX - d.dx * at, FY - d.dy * at); s.clear(st, d, at); return st

    def finisher(s, d, f): return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, Lf.hit, 0, f, r=s.FIN_LIGHT[0], light=s.FIN_LIGHT[1], ns=5)

    ROOM = 0                                                               # px of air the heavy blow and the bursts keep round her outline in N, NE, NW (Sword.halo); 0 = HALO as before

    SIDE = 0                                                               # px: elsewhere (E, W and toward the viewer) nothing of the hit lies over her outline either (0 = off)

    # -------------------------------------------------------------------------------------------- seen from behind: the hit beside her, not on her head
    SWORD = {'N': -1, 'NE': 1, 'NW': -1}                                   # the side of her sword hand on screen, seen from behind
    SHIFT, BSHIFT, HEAD = 30, 24, 10                                       # px: seen from behind (N, NE, NW) the heavy blow (a burst) is drawn this far to her sword-hand side of the foe (meta: visual_offset_px); nothing of it within HEAD px of her

    def ox(s, d, burst=False): return round((s.BSHIFT if burst else s.SHIFT) * s.SWORD.get(d.name, 0)) if d.away else 0

    def _own(s): return type(s).aside is not Bolt.aside                    # IIL and FLL move their hits aside themselves, inside the part

    def aside(s, st, d, ox, at):
        """the whole hit moves ox px to her sword-hand side (its anchor, impact_center, stays on the foe), then nothing of it may lie within HEAD px of her outline"""
        if not ox: return
        def mv(a):
            b = np.zeros_like(a)
            if ox > 0: b[:, ox:] = a[:, :-ox]
            else: b[:, :ox] = a[:, -ox:]
            a[:] = b
        for lay in st.L.values(): mv(lay.a)
        if st.glow is not None: mv(st.glow)
        m = _her(d.body, -round(d.dx * at), -round(d.dy * at), s.HEAD)
        for n, lay in st.L.items():
            if n != 'light': lay.cut(m)

    def halo(s, st, d, dist):
        if not s._own(): s.aside(st, d, s.ox(d, dist != s.FIN_AT), dist)
        if s.SIDE and d.name not in s.HALO_DIRS:
            m = _her(d.body, -round(d.dx * dist), -round(d.dy * dist), s.SIDE)
            for n, lay in st.L.items():
                if n not in ('ground', 'shadow', 'light', 'residue'): lay.cut(m)
        if not s.ROOM: return                                              # (HALO is the crescent's glow in this kit, not the room round her)
        s.__dict__['HALO'] = s.ROOM                                         # HALO is the crescent's glow in this kit
        lit = st.L['light'].a.copy() if 'light' in st.L else None; glow = None if st.glow is None else st.glow.copy()
        try: Sword.halo(s, st, d, dist)
        finally: del s.__dict__['HALO']
        if lit is not None: st.L['light'].a[:] = lit                        # the light on the ground may lie round her: a hole in it would draw her outline
        if glow is not None: st.glow[:] = glow

    def meta(s, anim, d, phase):
        m = super().meta(anim, d, phase)
        if phase in ('finisher', 'burst'): m['depth'] = {k: 'y_sorted' for k in ('trail', 'projectile', 'cast', 'front', 'impact', 'debris', 'dissipate', 'back')}
        if 'carries_blade_coat' in m: m.pop('carries_blade_coat'); m['carries_blade_current'] = True
        ox, bx = s.ox(d), s.ox(d, True)
        if ox and not s._own():
            if phase in ('finisher', 'burst'):
                v = ox if phase == 'finisher' else bx; m['visual_offset_px'] = [v, 0]
                if 'ground_footprint' in m: m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[v, 0])
                if 'placement' in m: m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) it is drawn {abs(v)} px to her sword-hand side of the anchor (visual_offset_px), off her head line'
            for e in m.get('events', []):
                if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') in ('finisher', 'burst'): e[2]['visual_offset_px'] = [ox if e[2]['starts_part'] == 'finisher' else bx, 0]
        return m


if __name__ != '__main__': module(Bolt(), globals())
