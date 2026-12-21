"""ILL bow - the Ice Storm arrow (tier 3): a violet current locked inside clear ice. While she draws, frost locks onto the arrow head as a long point of clear ice and violet sparks creep into it;
a thread of violet current flickers inside the ice. On the release a ring of frost jumps off it (clear of her) and a crown of lilac forks crackles round it.
The arrow flies as that point of clear ice, the current flickering inside it, a train of frost behind it with a lilac thread of current running back along it.
Where it strikes an enemy (two beats, like the forward spell): the point bursts in a ragged white blow and frost races out over the ground in a raised, broken crust, and violet current crawls
out INSIDE the frost as glowing veins. A breath later one razor-thin bolt falls straight out of the sky onto him: the frost round him bursts into plates of ice, white-hot, then violet,
then clear, that tumble out (most to his left and behind him on the right) and lie flat; lilac arcs jump between them. The frost stays with the dim violet veins in it and a pulse of current
running out along them, a lilac arc hops over it now and then, the plates glint; then the current dies and it all thaws.
Built on the ib_* kit of IE_bow (III_bow's arrow) and the accepted ILL (forward): its razor bolt, its broken ice, its violet / lilac / clear palettes. No standing crystals."""
from IE_bow import *
from IE_bow import ib_charge, ib_release, ib_flight, ib_blow, ib_snow, ib_mist, ib_glints, ib_wall, ib_draw, Rime
from III_bow import tip
from sim import _gx, _gy
from LLL import volt, fork, forked, Roots
from ILL import dart, Shards, RAZOR, LILAC, LIVE, VIOLET, HOAR, SLIM, TOP, CROSS

ID, NAME, TIER = 'ILL', 'Ice Storm', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 14, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
RP = 4.8                                                                 # the ice point: about 16 px long
WHT = (255, 255, 255)


def over(dst, src, m):
    """src over dst where m"""
    s = src.a[m].astype(np.float32); d_ = dst.a[m].astype(np.float32); a = s[:, 3:] / 255
    dst.a[m] = np.concatenate([s[:, :3] * a + d_[:, :3] * (1 - a), np.maximum(s[:, 3], d_[:, 3])[:, None]], 1).round().astype(np.uint8)


def lance(lay, d, x, y, R, roll=0.0, g=1.0, lp=0, white=False, **k):
    """a long point of clear ice along the way, round (x, y); a thread of violet current flickers inside it (a new shape for every roll)"""
    v = Fly(d).A / np.linalg.norm(Fly(d).A); ang = math.atan2(v[1], v[0]); pitch = -math.asin(clamp(v[2], -.97, .97)); c = math.cos(pitch); L, w = R * 3.6 * g, R * .86 * g
    nx, ny = x + math.cos(ang) * R * 1.4 * c, y + math.sin(ang) * R * 1.4 * c; kw = dict(roll=roll * 2, seed=13, up=3 if white else 1, tail=.45, tip=.16, sides=5, pitch=pitch)
    needle3(lay, nx, ny, ang, L, w, **kw)
    if white or L < 6: return
    t = Lay(); needle3(t, nx, ny, ang, L, w, **kw); inner = cv2.erode(t.on().astype(np.uint8), CROSS) > 0; fl = int(abs(roll) * 997) % 89
    a = (nx - math.cos(ang) * L * c * .80, ny - math.sin(ang) * L * c * .80); b = (nx - math.cos(ang) * 2.5 * c, ny - math.sin(ang) * 2.5 * c); q = Lay()
    for P, rk in fork(70 + fl, a, b, fl, 3, .30, 1, .35, .4, .10, 0, 0):
        q.line(P, LIVE[2], 2 if rk == 0 else 1); q.line(P, LILAC[2] if rk == 0 else LIVE[4], 1)
    m = inner & q.on(); over(lay, q, m)


def charge(st, d, f):
    ib_charge(st, d, f, RP * .9, 10, 0, 23, 0, point=lance, pool=.20)
    x, y = tip(d); lay = cast_layer(st, d)
    for i, age, life, r in cyc(f, NC, 3, 3, 41):                         # violet sparks creep in from the front and sink into the ice
        a = d.ang + r.uniform(-1.4, 1.4); r0 = r.uniform(11, 16) * (1 - .45 * age / life); s = (x + math.cos(a) * r0, y + math.sin(a) * r0)
        volt(lay, fork(int(r.integers(999)), s, (x - d.dx * 4, y - d.dy * 4), int(age), 2, .22, 0, .3, .4, .1, 0, 0), .8, LILAC, hot=.9, halo=(.2, .7, 1.2), end=.3, cut=.2 * age / life)
    st.pool(x, y, 12, VIOLET, .10 + .04 * math.sin(2 * math.pi * f / NC))


def release(st, d, f):
    ib_release(st, d, f, .95, 0, 77)
    if f < 4:
        x, y = burst_at(d.name); volt(cast_layer(st, d), forked(29 + f // 2, x, y, f, (12, 18, 22, 24)[f], d.ang + .4, 5, .8), (1.5, 1.2, .9, .6)[f], LILAC, cut=(0, .1, .35, .6)[f], hot=(1, 1, .8, .4)[f], halo=(.3, .9, 1.6), end=.3)
        st.pool(x, y, 22, VIOLET, (.30, .22, .14, .07)[f])


def flight(st, d, f, off=(0, 0)):
    ib_flight(st, d, f, off, RP, 56, STREAM2, 62, 7, 0, 0, 95, lance, .20, 0.0)
    F = Fly(d); x0, y0 = FX + off[0], FY - FLY + off[1]; h = F.at(2 - RP * .6); b = F.at(-34)      # a lilac thread of current runs back along the train
    volt(st.trail, fork(61 + (f % N) // 2, (x0 + h[0], y0 + h[1]), (x0 + b[0], y0 + b[1] - 2), f % 2, 3, .14, 1, .3, .5, .1, 0, 0), .9, LILAC, hot=.7, halo=(.2, .7, 1.2), end=.15, cut=.12)
    st.pool(FX, FY, 18, VIOLET, .12)


# ------------------------------------------------------------------------------------------------ the hit
LOBES = ((-8, 0, 26, 13), (12, -5, 18, 10), (-28, 4, 11, 8), (20, 6, 10, 7), (-2, 10, 14, 7))     # the frost, longest to his left
HIT = 5                                                                  # the bolt falls
SKY = (FX + 14, FY - 86)                                                 # where it comes out of the air: a knot of current 86 px above his feet (never from the top of the screen: facing the viewer that would cross her)


@lru_cache(None)
def rime(): return Rime(211, LOBES, n=26)


@lru_cache(None)
def roots(): return Roots(271, FX, FY, 40, 6, 1.5, r0=6, forks=2, jag=.15, low=.55)


def current(st, on, u1=1.0, dim=1.0, pulse=None, live=None, bright=False):
    """violet current INSIDE the frost: dim threads, a pulse that runs out along them, live arcs that crawl; all of it kept 1 px inside the crust's edge"""
    q = Lay(); R_ = roots()
    if dim > .05:
        if dim > .5:
            q.alpha = .5
            for P, k in R_.live(0, u1): q.line(P, LIVE[4], 4 if k == 0 else 3)      # the ice round the current glows a little
            q.alpha = 1.
        for P, k in R_.live(0, u1): q.line(P, LIVE[1] if dim < .5 else LIVE[2], 2 if k == 0 and dim > .5 else 1)
        if dim > .5:
            for P, k in R_.live(0, u1):
                if k == 0: q.line(P, LIVE[3], 1)
    if pulse is not None and 0 < pulse < 1.15:
        for P, k in R_.live(max(0, pulse - .16), min(1, pulse)): q.line(P, LILAC[2] if k == 0 else LILAC[1], 1)
    if live is not None: R_.crawl(q, live, .42, w=1.3 if bright else 1.0, hold=2, cols=RAZOR if bright else LILAC)
    m = (cv2.erode(on.astype(np.uint8), CROSS) > 0) & q.on(); over(st.ground, q, m)


def razor(f, stop=1.0):
    a, b = SKY, (FX, FY - 13); b = (lerp(a[0], b[0], stop), lerp(a[1], b[1], stop)); return fork(11, a, b, f, 4, .05, 3, .18, .5, .05, 0, 0)


def bolt(st, f):
    """a hair-thin leader feels its way down, then one razor bolt falls straight out of the sky onto him and bites in a jagged star"""
    lay = st.impact; g = f - HIT; st.mark('bolt_top', *SKY)
    if HIT - 2 <= f < HIT + 3: volt(lay, forked(41 + f, SKY[0], SKY[1], min(3, f - HIT + 2), (8, 12, 16, 14, 10)[f - HIT + 2], -1.2, 5, .9), (.9, 1.1, 1.4, 1.0, .7)[f - HIT + 2], LILAC, cut=(0, 0, 0, .3, .6)[f - HIT + 2], hot=1, halo=(.4, 1.1, 2.0), end=.3)      # the knot of current in the air it falls from
    if f == HIT - 2: volt(lay, razor(f, .5), 1.2, LILAC, hot=.5, halo=(.3, .9, 1.7), end=.3)
    if f == HIT - 1: volt(lay, razor(f, 1), 1.5, LILAC, hot=1, halo=(.4, 1.0, 1.9), end=.6)
    if 0 <= g < 4: volt(lay, razor(f, 1), (4.4, 3.2, 1.9, 1.2)[g], RAZOR, cut=(0, 0, .34, .62)[g], hot=(1, 1, 1, .4)[g], halo=(.9, 1.9, 3.1) if g < 2 else (.5, 1.2, 2.1), prof=SLIM, end=1)
    if 0 <= g < 2:
        x, y = FX, FY - 13; A = np.linspace(0, 6.283, 13)[:-1] + .3 * g; q = np.where(np.arange(12) % 2, 1.0, .34) * np.random.default_rng(71 + g).uniform(.6, 1.35, 12) * (15, 10)[g]
        for k, c in ((1.0, RAZOR[1]), (.76, RAZOR[2]), (.52, WHT)): lay.poly([(x + math.cos(a) * r_ * k, y + math.sin(a) * r_ * k * .9) for a, r_ in zip(A, q)], c)
    if g >= 0: st.pool(FX, FY, 76, VIOLET, (.56, .46, .32, .22, .14, .09, .05, .02)[g] if g < 8 else 0); st.pool(FX, FY, 40, (190, 214, 255), (.5, .4, .25, .15, .08)[g] if g < 5 else 0)


@lru_cache(None)
def burst():
    """the frost round him bursts into plates of ice: six to his left, three behind him on the right, one short one before him"""
    S = Shards(311); f0 = HIT + .4
    S.add(f0, 6, FX - 4, FY, (3, 12), (3.5, 7.5), (4, 8), (6, 12), (2.3, 4.0), 3.6, 9, 2.0)
    S.add(f0, 3, FX + 4, FY - 2, (3, 10), (3.0, 6.5), (4, 7), (5, 10), (4.5, 5.6), 3.6, 6, 2.0)
    S.add(f0, 1, FX + 3, FY + 2, (2, 6), (2.0, 3.0), (3, 4), (5, 6), (.5, .9), 3.6, 3, 2.0); return S


def plates(st, f, gone=0.0):
    """ILL's broken ice: they fly white-hot, go violet, then clear, bounce once, tip over and lie flat; some keep a trace of current; gone 0..1 = they melt, unevenly"""
    out = []
    for f0, x, y, z, vx, vy, vz, L, w, a, sp, g, melt, sd, ends in burst().A:
        k = f - f0
        if k < 0: continue
        T = (vz + math.sqrt(vz * vz + 2 * g * z)) / g; vb = min(4.5, (g * T - vz) * .28); T2 = 2 * vb / g; t = min(k, T); h = z + vz * t - .5 * g * t * t; go = t
        if k > T: t2 = min(k - T, T2); h = vb * t2 - .5 * g * t2 * t2; go = T + t2 * .45
        q = 1 - clamp(gone * (.75 + .5 * ((sd % 7) / 7)))
        if q < .34: continue
        X, Y = x + vx * go, y + vy * go; h = max(0, h); A = a + sp * t; l = L * (.45 + .55 * q); w_ = w * (.4 + .6 * q)
        if k > T: fl = np.array([round(A[0] / math.pi) * math.pi, A[1], (math.floor(A[2] / math.pi) + .5) * math.pi + .35 * math.sin(sd)]); A = A + (fl - A) * clamp((k - T) / max(1.6, T2))
        e = 3 if k < 1 else 2 if k < 2.5 else 1 if k < 4 else (1 if sd % 3 == 0 and gone < .3 else 0)
        out.append((Y, X, h, l, w_, rotm(*A), sd, ends, e))
    for Y, X, h, l, w_, R, sd, ends, e in sorted(out, key=lambda q: q[0]):
        st.shade(X, Y + 1, l * (.28 + .2 * clamp(1 - h / 40)), max(1.6, l * .13)); dart(st.debris if h > 2 else st.at(Y), X, Y - h - w_ * .6, l, w_, R, sd, e, *ends, 5 if w_ > 4.5 else 4)


def arcs(st, f):
    """lilac arcs jump from plate to plate"""
    g = f - HIT - 1
    if 0 <= g < 4: volt(st.impact, forked(17 + g // 2, FX, FY - 8, g, 30 + 4 * g, -2.8, 6, .62), (2.0, 1.7, 1.3, .9)[g], LILAC, cut=(0, .10, .36, .60)[g], hot=(1, 1, 1, .4)[g], halo=(.4, 1.0, 1.8), end=.4)


def impact(st, f):
    """the ragged blow; frost races out and the current crawls inside it; then the bolt from the sky, the frost bursts into tumbling plates of ice, lilac arcs jump between them"""
    on = rime().draw(st.ground, (8, 16, 26, 36, 46, 80)[min(f, 5)])
    current(st, on, min(1, .2 + .2 * f), dim=clamp((f - 1) / 3), live=f - 1 if f < HIT else f - HIT, bright=f >= HIT)
    split(st, clamp(f / 4), hot=1 if f < 10 else 0)
    if f == 0: lance(st.impact, Dir('E'), FX - 6, FY - 14, RP * 1.1, white=True)
    ib_blow(st, f, .9); bolt(st, f); plates(st, f); arcs(st, f)
    ib_snow(st, f, ((HIT, 14, 8, 6, 30, (1.8, 4.6), 5),), 520)
    st.pool(FX, FY, 46, COLD, (.46, .52, .44, .36, .30, .26, .22, .2, .18, .16, .15, .14, .13, .12, .11, .1, .09, .09, .08, .08, .07, .07)[f])
    ib_mist(st, f - NI, NF, rel=10 - NI, R=(12, 28))


def hops(st, T):
    """now and then a small lilac arc hops over the frost from one vein to the next"""
    for i, age, life, r in cyc(T, NF, 2, 2, 131):
        P, k = roots().T[int(r.integers(len(roots().T)))]; p = P[min(len(P) - 1, 1 + int(r.integers(max(1, len(P) - 1))))]; a = r.uniform(0, 6.28); e = (p[0] + math.cos(a) * 9, p[1] + math.sin(a) * 5)
        volt(st.residue, fork(int(r.integers(999)), p, e, int(age), 2, .25, 0, .3, .3, .1, 0, 0), .8, LILAC, hot=1 if age < 1 else .5, halo=(.2, .7, 1.2), end=.3)


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = rime().draw(st.ground, 999, k, sheen=None if end else T / NF)
    current(st, on, 1.0, dim=1 - clamp(k * 2.2), pulse=None if end else T / NF * 1.3 - .12)
    split(st, 1, heal=clamp(k * 1.3)); plates(st, 99, k)
    ib_mist(st, T, NF, stop=0 if end else None, k=.8 * (1 - k), n=3, R=(12, 28))
    if not end:
        hops(st, T); ys, xs = np.nonzero(on[::4, ::4]); ib_glints(st, T, NF, list(zip(xs * 4, ys * 4))[::3][:10], 5)
    st.pool(FX, FY, 40, VIOLET, .07 * (1 - k) * (1 + .3 * math.sin(2 * math.pi * T / NF)))


def wall(st, d, f): ib_wall(st, d, f, 0, 89)
def draw(anim, d, phase, f): return ib_draw(__import__(__name__), anim, d, phase, f, 2 + RP * 1.6)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'frost_runs'), (HIT, 'sky_bolt'), (HIT, 'damage_pulse'), (HIT + 1, 'ice_bursts')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 44)
    if phase == 'impact': m['tall_px'] = FY - SKY[1] + 8; m['blast_radius_px'] = 44; m['note'] = 'the bolt falls from a knot of current 86 px above his feet (anchor bolt_top)'
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3000, 2600)
