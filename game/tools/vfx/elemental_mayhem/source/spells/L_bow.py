"""L bow - the Lightning arrow (tier 1). While she draws, a white spark sits on the arrow head, small violet arcs swing round it and the current flickers back along the shaft. On the release a forked violet
spark cone bursts forward from a point past the bow (clear of her) with one jagged ring round its root. The arrow flies as a white point dragging a short jagged bolt with a violet halo; a magenta feeler
flicks off it now and then. Where it strikes an enemy: a white flash in his body, the current splits into a few crooked branches of very different length (no star), one stroke runs down into the ground and
crawls out as burnt roots, small arcs crawl over his outline, sparks fly. The burnt roots stay; a spark runs along them now and then; then they fade.
Colours, brush and bite come from the accepted L (forward) and its kit in LLL.py. Nothing here contains a bow or a character, and nothing knows how far it flies.
Also the kit of the lightning bows (LL, LLL, FL, IL, FFL, IIL, FLL import it): lb_* names."""
from fire8 import *
from functools import lru_cache
from LLL import VOLT, MAGV, HAZE, WHT, volt, fork, Zap, closed, knot, core, Roots, sparks, piece, P_
import L as Lf
from F_bow import TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP, fb_head, fb_start, fb_meta, fb_timeline, NEXT, view
from FFF_bow import fff_clear

ID, NAME, TIER = 'L', 'Lightning', 1
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 14, 10, 16, 10
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
VI = (84, 42, 255)                                                     # the violet light of the current on the ground
ZB = Lf.ZB                                                             # height of the point of a body the bolt hits


# ================================================================================================ the kit
def iv(ink, lay, T, w=3.0, cols=VOLT, **kw):
    """volt, and with ink (a dark colour) a thin dark outline round the whole bolt first: warm bolts need it on sand"""
    if ink:
        D = P_(ink, ink, ink, ink); h = kw.get('halo', (.6, 1.5, 2.4)); k2 = dict(kw, halo=(h[0], h[1], h[2] + .9) if h[2] > 0 else (h[0], h[1], 1.0))
        if k2.get('side') is not None: k2['side'] = D
        volt(lay, T, w, D, **k2)
    volt(lay, T, w, cols, **kw)


def lb_charge(st, d, f, R=1.0, n=2, long=9.0, seed=7, light=.14, w=1.1, N_=12, grow=(1.9, 1.1, .5, 0), cols=VOLT, side=MAGV, lc=VI, cc=None):
    """on the drawn arrow: a white spark on the point, n small arcs swinging round it (one turn per loop), the current flickering back along the shaft"""
    g, t = fb_head(d, long); lay = cast_layer(st, d); x, y = t; T = f % N_; S = d.name == 'S'
    if S: R, n, long, grow = R * .7, 1, long * .7, tuple(g * .75 for g in grow)
    q = fork(seed * 7 + T // 2, (x, y), g, T, 2, .16, 0, .3, .4, .12); volt(lay, q, w, side if (T // 2) % 2 else cols, hot=.8, halo=(0, .8, 1.6), end=.4)
    knot(lay, x, y, R + 2.6, T, seed, n, w, cols=(cols, side), turn=2 * math.pi / N_)
    core(lay, x, y, R, T, grow=grow, **({'cols': cc} if cc else {}))
    st.pool(x, FY + 2 + d.dy * 6, 24, lc, light * (1 + .25 * math.sin(2 * math.pi * T / N_ * 2)))


def lb_release(st, d, f, reach=(16, 26, 28, 20, 11, 0, 0, 0), n=5, fan=.70, w=(1.5, 1.4, 1.1, .8, .5, 0, 0, 0), seed=11, ring=(4.5, 7.0), light=.40, cols=VOLT, side=MAGV, heart=(1.4, .8), deep=99, lc=VI, cc=None, ink=None):
    """the string is let go: a forked spark cone bursts forward from a point past the bow, clear of her silhouette by 6 px; n crooked strokes of uneven length fan along the way, one jagged ring round its root"""
    x, y, ux, uy, ax = fff_clear(d, 6.0, ring[-1]); lay = cast_layer(st, d); R = reach[f] if f < len(reach) else 0; r = np.random.default_rng(seed)
    if R > 2:
        for i in range(n):                                             # every stroke is its own bolt, so the fan never melts into one blob
            s_ = (i - (n - 1) / 2) / max(1, (n - 1) / 2); a = ax + s_ * fan + r.uniform(-.06, .06); l = R * (1.1 - .45 * s_ * s_) * r.uniform(.86, 1.05); o = 2.5
            T = fork(seed * 13 + i, (x + math.cos(a) * o, y + math.sin(a) * o), (x + math.cos(a) * l, y + math.sin(a) * l), f, max(2, int(l / 8)), .11, (1 if l > 18 and i % 2 == 0 else 0) + (1 if l > deep else 0), .45, .4, .08)      # deep: strokes longer than this fork twice
            iv(ink, lay, T, w[f] * (1 - .3 * abs(s_)), cols, hot=(1, 1, .8, .5, .3, .2, .2, .2)[f], halo=(.4, 1.0, 1.6), end=.2, side=side, seed=i)
        if f < len(heart): core(lay, x, y, heart[f], f, grow=(1.8, 1.1, .5, 0), **({'cols': cc} if cc else {}))
    if f < len(ring):                                                    # one jagged ring across the way, round the root of the cone
        R_ = ring[f]; F = Fly(d); q = np.random.default_rng(seed + 5); A = np.linspace(0, 2 * math.pi, 12)
        P = [F.at(1.5 * f, R_ * (1 + .2 * (-1) ** i * q.uniform(.4, 1)) * math.sin(a), R_ * (1 + .2 * (-1) ** i * q.uniform(.4, 1)) * math.cos(a) * .9) for i, a in enumerate(A)]; P[-1] = P[0]
        iv(ink, lay, [([(x + p[0], y + p[1]) for p in P], 0)], 1.0 - .2 * f, cols, hot=(1, .6, .4)[f], halo=(0, .6, 1.3), end=1.0)
    py = FY + d.dy * 14 if d.dy <= 0 else max(FY + d.dy * 14, y + 6); pr = 28 if d.dy <= 0 else min(28, max(10, (py - FY - 5) / K))      # facing the viewer the light moves forward with the burst and stays off her feet
    st.pool(x, py, pr, lc, light * (1, .85, .55, .3, .12, 0, 0, 0)[min(f, 7)])


def lb_flight(st, d, f, off=(0, 0), L0=28, w=2.0, seed=21, R=1.1, light=.16, feel=1, N_=12, cols=VOLT, side=MAGV, twin=0.0, grow=(2.0, 1.2, .5, 0), amp=.16, halo=(.5, 1.2, 2.0), lc=VI, cc=None, ink=None):
    """the arrow: a white point dragging a jagged bolt with a violet halo (L0 px of flight long, thick at the point, thin at its tail); it jumps to a new shape every second frame.
    feel = magenta feelers that flick off its side. twin > 0: a second, thinner bolt twists round the first one"""
    T = f % N_; F = Fly(d); u = F.at(1); L0 = L0 * min(1.45, 1 / max(.5, math.hypot(u[0], u[1]))); x0, y0 = FX + off[0], FY - FLY + off[1]; h = F.at(7); x, y = x0 + h[0], y0 + h[1]; b = F.at(7 - L0); tx, ty = x0 + b[0], y0 + b[1]      # the bolt keeps its length on screen when it flies toward or away from the viewer
    if twin > 0: iv(ink, st.trail, fork(seed * 11 + T // 2 + 3, (x, y), (x0 + F.at(7 - L0 * .85)[0], y0 + F.at(7 - L0 * .85)[1]), T, max(3, int(L0 / 5)), .20, 0, .3, .6, .10), w * twin, side, hot=.7, halo=(0, .5, 1.0), end=.4)      # thin, it twists across the main bolt
    P = fork(seed * 7 + T // 2, (x, y), (tx, ty), T, max(2, round(L0 / 12)), amp, 2, .42, .4, .12, 0, 1, .7); iv(ink, st.trail, P, w, cols, hot=1, halo=halo, end=.25, side=side)      # few long kinks of uneven length, a fork or two flicking out sideways: a bolt, not a spring
    for j in range(feel):                                                # a feeler flicks off its side on every other pair of frames
        if (T // 2 + j) % 2: continue
        r = np.random.default_rng(seed + 40 + T // 2 * 3 + j); u = r.uniform(.25, .6); m = F.at(7 - L0 * u); px, py = x0 + m[0], y0 + m[1]; s = r.choice((-1, 1)); a = math.atan2(b[1] - h[1], b[0] - h[0]) + s * r.uniform(.9, 1.5); l = r.uniform(6, 10)
        iv(ink, st.trail, fork(seed + 90 + T // 2 * 5 + j, (px, py), (px + math.cos(a) * l, py + math.sin(a) * l), T, 2, .2, 0), .9, side, hot=.8, halo=(0, .8, 1.5), end=.3)
    core(st.projectile, x, y, R, T, sq=.9, grow=grow, **({'cols': cc} if cc else {}))
    st.pool(x, FY + off[1] + h[1] + FLY * 0, 22, lc, light)


def lb_flood(st, x, y, r, k, seed, c0=(84, 42, 255), c1=(110, 130, 0), edge=.07):
    """the light of a hit on the ground (as L.flood): five flat steps with a ragged, crackling edge; c0 = its colour, c0 + c1 in the middle"""
    if k <= .02: return
    if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
    u, v = (_gx - x) / r, (_gy - y) / (r * K); a = np.arctan2(v, u) / 6.28318; d0 = np.hypot(u, v); d = d0 * (1 + edge * (.6 * wavp(seed, a * 11, 3.3, 11, 8) + .6 * wavp(seed + 1, a * 31, d0 * 3, 31, 8))); q = np.zeros((H, W), np.float32)
    for lv, p in ((1.0, .22), (.78, .42), (.56, .66), (.36, .84), (.20, 1.0)): q[d < lv] = p
    c = np.float32(c0) + np.float32(c1) * np.clip((q - .5) / .5, 0, 1)[..., None]; st.glow += (q * k)[..., None] * c


class LbRoots(Roots):
    """burnt roots of the current with uneven ways and lengths, given by hand: spec = [(angle on the ground, length)]. No star"""
    def __init__(s, seed, x, y, spec, w=1.6, r0=3, forks=2, jag=.15):
        r = np.random.default_rng(seed); s.x, s.y, s.R, s.w, s.T, s.k = x, y, max(l for _, l in spec), w, [], []; g = lambda q, b: (math.cos(b) * q, math.sin(b) * q)
        for a, l in spec:
            for P, k in fork(int(r.integers(1 << 30)), g(r0, a), g(l, a + r.uniform(-.2, .2)), 0, max(2, int(l / 12)), jag, forks, wob=0): s.T.append(([(x + p[0], y + p[1] * K) for p in P], k)); s.k.append([math.hypot(*p) / s.R for p in P])

    hc = None                                                            # other colours for the groove: (lip, dark, deep, glow cooling .. hot x4); None = the violet ones of Roots

    def crack(s, lay, u=1.0, heat=0.0, fade=0.0, w=None, pit=0.0, thin=1.0):
        if s.hc is None: return Roots.crack(s, lay, u, heat, fade, w, pit, thin)
        T = s.live(0, u); w = (w or s.w) * thin
        if not T: return
        Z, Y, C = Zap(), Zap(), Zap()
        for P, k in T: n_ = len(P); v = [w * (1.25, .80, .6)[min(k, 2)] * (1 - .72 * i / n_) for i in range(n_)]; Z.rib(P, [max(.7, q) for q in v]); C.rib(P[:max(2, int(n_ * .6))], [max(.2, q * .5) for q in v]) if k == 0 else None; Y.rib(P[:max(2, int(n_ * (.35 + .65 * heat)))], [.8] * len(P)) if k == 0 or heat > .6 else None
        m = closed(Z.mask()); lip = np.zeros_like(m); lip[1:, :] = m[:-1, :]; lip &= ~m; lip = cv2.morphologyEx(lip.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 2), np.uint8)).astype(bool); a = 1 - fade; c = s.hc
        if a < .06: return
        lay.alpha = .26 * a; lay.put(lip, hx(c[0])); lay.alpha = .66 * a; lay.put(m, hx(c[1])); lay.alpha = .60 * a; lay.put(C.mask() & m, hx(c[2])); lay.alpha = 1.0
        if heat > .05: lay.put(Y.mask() & m, hx(c[6] if heat > .75 else c[5] if heat > .5 else c[4] if heat > .25 else c[3]))


@lru_cache(None)
def lb_roots(seed, spec, w=1.6, hc=None): R_ = LbRoots(seed, FX, FY, spec, w); R_.hc = hc; return R_


def lb_split(seed, spec, f, x, y, lie=.9):
    """the strike splits into crooked branches: spec = [(screen angle, length)], every one of another length, no star. -> (back, front) paths"""
    B, Fr = [], []
    for i, (a, l) in enumerate(spec):
        q = fork(seed * 13 + i, (x, y), (x + math.cos(a) * l, y + math.sin(a) * l * lie), min(f, 2), 3 if l > 18 else 2, .17, 1 if l > 16 else 0, .46, .6, .12)
        (B if math.sin(a) < -.35 else Fr).extend(q)
    return B, Fr


def lb_impact(st, f, split, roots, seed=7, w=(2.4, 2.2, 1.5, .9, .5), heart=(5.0, 4.0, 2.2), body=(12, 10, 10), arcs=2, ns=7, light=.70, flood=40, rw=1.6, cols=VOLT, side=MAGV, fl=None, cc=None, hc=None, ink=None):
    """the bite: a white flash in his body, the current splits into uneven branches, one stroke runs down into the ground and crawls out as burnt roots, small arcs crawl over his outline, sparks fly"""
    x, y = FX, FY - ZB; R_ = lb_roots(seed + 30, roots, rw, hc); st.mark('body_center', x, y)
    R_.crack(st.ground, min(1, .5 + .22 * f), heat=clamp(1 - (f - 2) / 4.5), fade=.3, thin=.65); R_.crawl(st.ground, f, .46, 1.9 * rw / 1.6, hold=2, cols=cols)
    if f < len(w):
        B, Fr = lb_split(seed, split, f, x, y); hot = (1, 1, .8, .5, .3)[min(f, 4)]
        Fr = Fr + fork(seed + 50, (x, y), (FX + 2, FY), f, 2, .16, 0, .4, .6, .1)      # the last stroke goes through the body into the ground
        if B: iv(ink, st.back, B, w[f], cols, hot=hot, side=side)
        iv(ink, st.front, Fr, w[f], cols, hot=hot, side=side)
        if f < len(heart): core(st.impact, x, y, heart[f], f, grow=(3.0, 2.0, 1.0, 0) if f < 2 else (2.0, 1.2, .5, 0), **({'cols': cc} if cc else {}))
    if f >= 2: Lf.crawl(st.front, f, seed, [(j, f - 2 - j * .7 + .3, 5.2, np.random.default_rng(seed * 9 + j)) for j in range(arcs) if 0 <= f - 2 - j * .7 + .3 < 5.2], body, sides=(cols, side))
    if ns: sparks(st.debris, 900 + seed, ns, FX, FY - ZB + 6, f)
    lb_flood(st, FX, FY, flood * (.90, 1, .98, .92, .84, .74, .62, .5)[min(f, 7)], Lf.HL[min(f, 7)] * light, seed + f // 2, *(fl or ()))


def lb_residue(st, f, roots, seed=7, end=False, N_=16, NE=10, runs=3, rw=1.6, cols=VOLT, side=MAGV, light=.07, lc=VI, hc=None):
    """the burnt roots stay; a spark runs along one of them now and then; the end: the runs stop, the roots fade"""
    R_ = lb_roots(seed + 30, roots, rw, hc); k = clamp((f + 1) / NE) if end else 0.0; T = (N_ + f) if end else f % N_
    R_.crack(st.ground, 1, 0, .3 + .7 * k, thin=.65)
    B = [P for P, q in R_.T if q == 0]
    for j, age, life, r in cyc(T, N_, runs, (4, 6), 50 + seed, None, N_ if end else None):
        P = B[int(r.integers(len(B)))]; c = 1.1 * age / life; a, b = max(0, c - .34), min(1, c + .16)
        if b - a > .08: volt(st.ground, [(piece(P, a, b), 0)], 1.2, (cols, side)[j % 2], hot=.6, halo=(0, .7, 1.4), end=.6, seed=j)
    q = light * (1 - k) * (1 + .4 * math.sin(2 * math.pi * T * 4 / N_))
    if q > .01: st.pool(FX, FY, 30, lc, q)


def lb_wall(st, d, f, spec=((-2.1, 16), (-.5, 13), (1.8, 11), (2.8, 8)), seed=5, w=(2.2, 1.9, 1.3, .8, .4), heart=(4.0, 2.6), ns=6, NW=10, cols=VOLT, side=MAGV, light=.40, lc=VI, cc=None, mark='#1c1030', ink=None, back=.32):
    """on a wall: a white flash, the current spreads flat over the wall in a few uneven branches and leaves a burnt mark that fades; sparks fall.
    back: the branches are thrown back the way the arrow came (against its flight on the screen), so every direction has its own picture"""
    if back: spec = tuple((math.atan2(math.sin(a) - back * .6 * d.dy, math.cos(a) - back * d.dx), l * math.hypot(math.cos(a) - back * d.dx, math.sin(a) - back * .6 * d.dy) ** .5) for a, l in spec)
    x, y = FX, FY - FLY; B, Fr = lb_split(seed, spec, min(f, 4), x, y, 1.0); T = B + Fr
    if f < len(w): iv(ink, st.impact, T, w[f], cols, hot=(1, 1, .8, .5, .3)[f], side=side)
    if 1 <= f:                                                           # the burnt mark of the branches, fading
        a = 1 - clamp((f - 3) / (NW - 4))
        if a > .05:
            Z = Zap()
            for P, k in T:
                if k < 2: Z.rib(P, [(1.6, 1.0)[k] * (1 - .6 * i / len(P)) + .4 for i in range(len(P))])
            m = closed(Z.mask()); st.front.alpha = .55 * a; st.front.put(m, hx(mark)); st.front.alpha = 1.0
    if f < len(heart): core(st.impact, x, y, heart[f], f, **({'cols': cc} if cc else {}))
    if ns: sparks(st.debris, 700 + seed, ns, x, y + 6, f)
    st.pool(x, FY + 2, 30, lc, light * (1, .8, .5, .3, .15, .05, 0, 0, 0, 0, 0, 0)[min(f, 11)])


def lb_draw(M, anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (M.charge if phase == 'charge' else M.release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        M.flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, M.flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - ZB); M.impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); M.wall(st, d, f)
    else: st.mark('impact_center', FX, FY); M.residue(st, f, phase == 'residue_end')
    from F_bow import fb_front
    fb_front(st, d, phase, f, 7, M.NL)
    return st


# ================================================================================================ L itself
SPLIT = ((-2.45, 22), (-.55, 15), (.85, 10))                           # where the branches of the bite go and how long: uneven, a wide gap
ROOTS = ((-.35, 26), (2.75, 20), (1.25, 11), (-2.05, 13))              # the burnt roots on the ground: uneven, never a star


def charge(st, d, f): lb_charge(st, d, f)
def release(st, d, f): lb_release(st, d, f)
def flight(st, d, f, off=(0, 0)): lb_flight(st, d, f, off)
def impact(st, f): lb_impact(st, f, SPLIT, ROOTS)
def residue(st, f, end=False): lb_residue(st, f, ROOTS, end=end, N_=NF, NE=NE_)
def wall(st, d, f): lb_wall(st, d, f, NW=NW_)
def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (2, 'arcs_on_body')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 30)


def timeline(anim, d):
    T = fb_timeline(d, NI, NF, NE_, 2600, 2200); return T
