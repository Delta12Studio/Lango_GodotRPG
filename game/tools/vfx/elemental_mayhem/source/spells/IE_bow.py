"""IE bow - the Ice Rock arrow (tier 2). While she draws, cold and grains of slate are drawn in onto the arrow head and lock into a small stone of frosted slate with clear ice grown through it:
one long point forward, short barbs swept back. On the release a ring of frost jumps off the point (clear of her), thin splinters and a few slate chips fly on. The arrow flies as that stone point with
a short train of driven frost, powder snow, splinters and grit dropping out of it. Where it strikes an enemy: a white blow, slabs of frosted slate break up out of the ground round him (mostly on his left
and behind him on the right), a tall clear crystal shoots up behind him with two smaller ones, pieces of slate with ice in them are thrown out to the sides and roll to a stop; frost runs out over
the ground and STANDS UP: a broken, lobed crust with a raised rim and tufts of hoarfrost needles. The crystals crack and fall; the slabs settle; the frost stays, glints and breathes mist, then thaws.
The game moves the arrow (260 px/s). Nothing here contains a bow, an arrow shaft or a character, and nothing knows how far it flies.
Also the kit of the ice-earth bow arrows (IEE, IIE, IEW, ILL import it): ib_* names. Built on III_bow (the approved Glacier arrow) and the stone of the accepted IE (forward)."""
from dirs import *
from sim import rotm, tidyq, crystal3, Sparks, _gx, _gy
import III_bow as IB
from III_bow import TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP, dust, split, burst_at, FRONT
from III import TONE, INK, MIST, GRAIN_, COLD, SHEET, fog, Blade, Chips, needle3, puffs, shoot
from IE import ROCK, IC, RIME, MISTC, Fuse, icestone, fused, aim, TURN, POSE
import IE as IEm
from FFE import Debris, rock
from F_bow import fb_meta, fb_timeline, NEXT, view

ID, NAME, TIER = 'IE', 'Ice Rock', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 18, 14, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
NVY = (13, 12, 32)


# ================================================================================================ the kit: the stone point
def axrot(v, th):
    """rotation by th round the axis v"""
    v = np.asarray(v, float); v = v / np.linalg.norm(v); A = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + math.sin(th) * A + (1 - math.cos(th)) * A @ A


def ib_way(d):
    """unit vector of the flight (screen x, y, z toward the viewer) and two unit vectors across it"""
    A = Fly(d).A / np.linalg.norm(Fly(d).A); P = np.cross(A, [0, 0, 1.0]) if abs(A[2]) < .9 else np.cross(A, [1.0, 0, 0]); P /= np.linalg.norm(P); return A, P, np.cross(A, P)


def ib_point(lay, d, x, y, R, roll=0.0, g=1.0, lp=2.3, barbs=((.3, .95, .26), (2.4, .70, .22), (4.3, .80, .24)), seed=8, rime=.42, white=False, lumps=(), vein=0.0, mats=None):
    """the arrow head turned to a small stone of frosted slate with ice grown through it: one long clear point forward, uneven barbs swept back. x, y = middle of the stone, roll = turn round the flight"""
    A, P, Q = ib_way(d); M = axrot(A, roll); sp = [(A, lp, .30, 11)]
    for i, (a, l, w) in enumerate(barbs): v = -A * .62 + (P * math.cos(a) + Q * math.sin(a)) * .78; sp.append((v / np.linalg.norm(v), l, w, 20 + i))
    Fz = Fuse(x, y, int(R * (1.6 + lp)) + 5); icestone(Fz, R, M, seed=seed, sp=sp, g=g, lumps=lumps, rime=rime, vein=vein, faces=12, long=1.1)
    Fz.draw(lay, **(IEm.FLASH if white else (mats or {}))); return Fz


def ib_tipat(d, R, lp=2.3, at=2.0):
    """how far ahead of the arrow's middle the ice point reaches"""
    return at + R * (.92 + lp)


# ================================================================================================ the kit: draw, release
def ib_charge(st, d, f, R=4.4, n=11, grit=3, seed=23, lp=2.3, barbs=None, pool=.22, point=None, gcols=ROCK, **pk):
    """cold and grains of slate are drawn in from the front (never across her face) and lock into the stone point; its breath rolls off and sinks; a star twinkles on it"""
    x, y = tip(d); lay = cast_layer(st, d); w = f / NC; s = 1 - .3 * max(0, d.dy)
    for i, age, life, r in cyc(f, NC, n, 6, seed):
        a = d.ang + r.uniform(-1.75, 1.75); r0 = r.uniform(17, 30); t = age / life
        q = lambda t, a=a, r0=r0: (x + math.cos(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 5), y + math.sin(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 5))
        p0, p1 = q(max(0, t - .12)), q(min(1, t + .06))
        if i % 4 < grit and i % 4 == 0: lay.line([p0, p1], gcols[2], 1); lay.px(p1[0] - .5, p1[1] - .5, gcols[4], 2, 2); lay.px(p1[0] + .5, p1[1] + .5, gcols[1], 1, 1)      # a grain of stone
        else: lay.line([p0, p1], TONE[7 if i % 3 else 4], 1)
    P = []
    for i, age, life, r in cyc(f, NC, 4, (8, 11), seed + 14):
        k = age / life; P.append((x - d.dx * 6 + r.uniform(-4, 4) + r.uniform(-4, 4) * k, y - d.dy * 5 + 3 + 9 * k - 3 * math.sin(3 * k), r.uniform(2.4, 3.8) * math.sin(math.pi * (k * .9 + .08)) ** .6, 1.0 if k < .55 else 1.5 - .95 * k))
    puffs(lay, P, w=w, seed=31)
    A, _, _ = ib_way(d); c = (x - A[0] * 5, y - A[1] * 5); (point or ib_point)(lay, d, c[0], c[1], R * s, .35 * math.sin(2 * math.pi * w), 1.0, lp, **({'barbs': barbs} if barbs else {}), **pk)
    for i, age, life, r in cyc(f, NC, 3, 5, seed + 18): k = (0, 1, 2, 1, 0)[int(age)]; a = r.uniform(0, 6.28); X, Y = c[0] + math.cos(a) * 8, c[1] + math.sin(a) * 7; lay.px(X - k, Y, TONE[6], 2 * k + 1, 1); lay.px(X, Y - k, TONE[6], 1, 2 * k + 1); lay.px(X, Y, TONE[7])
    st.pool(x, FY + d.dy * 12, 22 + 2 * math.sin(2 * math.pi * w), COLD, pool)


@lru_cache(None)
def _loose(name, s, n_ch, seed):
    d = Dir(name); x, y = burst_at(name); gy = max(FY + d.dy * 14, y + 8); z = gy - y; g = math.atan2(d.dy, d.dx)
    C = Chips(seed).add(0, max(1, round(3 * s)), x, gy, z=(z - 2, z + 3), ang=(d.ang - 1.0, d.ang + 1.0), sp=(3.5 * s, 8 * s), up=(1, 4.5), size=(1.12, 1.5), g=2.3, spread=2)
    S_ = Sparks(seed + 1).add(0, round(18 * s), x, y, ang=(d.ang - .7, d.ang + .7), speed=(6 * s, 14 * s), life=(3, 6), g=.4, drag=.84, spread=2)
    D = Debris(1.3, .34); r = np.random.default_rng(seed + 2); side = 1 if r.random() < .5 else -1
    for i in range(n_ch):                                               # slate chips: thrown on along the way, all to one side of it
        a = g + side * r.uniform(.15, .75) * (1 if i % 3 else -.6); D.add(1 + (i % 2), x, gy, a, r.uniform(2.6, 4.2) * s, r.uniform(1.5, 3.2), r.uniform(2.4, 3.0), seed * 3 + i, z, .5, 0)
    return C, S_, D


def ib_release(st, d, f, s=1.0, chips=3, seed=63, cols=ROCK):
    """III_bow's release, scaled by s: a hard white blink, a ring of frost jumps off the point and stands across the way, splinters fly along it; and a few slate chips. Facing the viewer it all bursts at the first point clear of her"""
    F = Fly(d); x, y = burst_at(d.name); lay = cast_layer(st, d); k = (f + 1) / NR; T = wavp(61, _gx / 4 - d.dx * f, _gy / 3 - d.dy * f, 128, 160) + .8 * wavp(63, _gx / 2.2 - d.dx * f, _gy / 1.8, 224, 256)
    if f:
        c = F.at(8 + 22 * s * (1 - .68 ** f)); q = np.hypot((_gx - x - c[0]) / ((9 + 12 * abs(d.dx) * k + 5 * k) * s), (_gy - y - c[1] - 11 * k ** 2) / ((6 + 9 * abs(d.dy) * k + 5 * k) * s)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.15 - .95 * k), T, .46)
    R_, th = ((5, 2.6), (11, 2.3), (15, 1.8), (18, 1.3), (0, 0), (0, 0), (0, 0), (0, 0))[f]; R_ *= s
    if R_:
        P = [F.at(6 + 2.2 * f + 3.2 * math.cos(a), R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 73)]; gp = wavp(62, np.arange(72)[None] / 5., np.full((1, 72), 3 + f * .2), 32, 32)[0]; gap = lambda i: f > 2 and gp[i] > 1.6 - .45 * f
        for back_ in (True, False):
            for i in range(72):
                a, b = P[i], P[i + 1]
                if (a[2] < 0) == back_ and not gap(i): up_ = a[0] * -.5 + a[1] * -.8; c_ = TONE[7] if f < 2 else TONE[6 if up_ > R_ * .2 else 5 if up_ > -R_ * .45 else 4] if not back_ else TONE[4 if f < 3 else 3]; lay.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], c_, max(1, int(round(th * (.6 + .4 * s)))))
    L, o, wd, up = ((16, 5, 2.3, 3), (19, 12, 2.5, 2), (19, 20, 2.3, 1), (15, 27, 2.0, 0), (10, 32, 1.6, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        L, o, wd = L * s, o * s, wd * (.7 + .3 * s)
        W_ = sorted([(b * q, c * q, l) for b, c, q, l in ((.1, 1, .40, .85), (-1, .1, .40, .9), (1, .1, .36, 1.0), (0, -1, .34, .7))], key=lambda q: F.at(0, q[0], q[1])[2])
        for i, (b, c, l) in enumerate(W_): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(lay, x, y, tuple(v * (o + L * l * .9)), tuple(v), L * l, wd, seed=20 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
    if f < 2: F.needle(lay, x, y, ((24 + 8 * f) * s, 0, 0), (1, 0, 0), (34 - 4 * f) * s, (3.4 - f) * (.7 + .3 * s), seed=11, up=3 - f, tail=.5, tip=.12, sides=4, lines=0)
    C, S_, D = _loose(d.name, round(s, 2), chips, seed); C.draw(st.debris, f, melt=2); S_.draw(lay if d.name == 'N' else st.debris, f, GRAIN_, streak=.9)
    for q in D.S:
        if f < q['f']: continue
        X, Y, z, ph = q['T'][min(59, f - q['f'])]; sz = q['size'] * (1 - clamp((f - 5) / 3))
        if sz > 1.3: st.shade(X + 1, Y + 1, sz * 1.1, sz * .5); rock(st.debris if d.name != 'N' else lay, X, Y - z - sz * .55, sz, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], cols, 0, .9, 1.2, 11, 6, .1, NVY)
    st.pool(x + d.dx * 8, max(FY + d.dy * 22, y + 8) if d.name in FRONT else FY + d.dy * 22, 30 * (.8 + .2 * s), COLD, (.40, .44, .36, .26, .17, .09, .04, 0)[f])


# ================================================================================================ the kit: the flight
STREAM2 = ((0.3, 1.9, 50, 3.0, 3), (2.4, 5.2, 42, 2.3, 4))           # phase, swing, length, half width, waves per loop


def ib_train(lay, d, x, y, f, TL=50, streams=STREAM2, cols=None):
    """III_bow's train: bands of driven frost stream off the point, their waves stand still in the air; they run out into points and tear"""
    X, Y = _gx - x, _gy - y; S = -(X * d.dx + Y * d.dy); M = X * -d.dy + Y * d.dx; run = STEP * N; on = (S > -2) & (S < TL) & (np.abs(M) < 20); ln = .5 * d.dy - .8 * d.dx; ln = ln if abs(ln) > .25 else -.5
    T1 = wavp(51, (S - STEP * f) / 6, M / 4.5, 26, 16) * .5; T2 = wavp(52, (S - STEP * f) / 4, M / 2.2, 39, 16)
    for ph, sw, L, hw, wv in streams[::-1]:
        k = np.clip(S / L, 0, 1); c = sw * np.clip((S + 2) / 26, 0, 1) * (1 + .35 * k) * np.sin(2 * math.pi * (S / run * wv - f / N * wv) + ph); w = hw * np.minimum(1, .5 + S / 14) * (1 - k ** 1.6); n = M - c; e = w - np.abs(n) + T1 * (.25 + 1.2 * k) - 3 * np.clip((k - .45) * 2, 0, 1) * (T2 > .75); q = (e > 0) & on
        q = tidyq(q.astype(np.uint8), 8, 4) > 0; u = n * math.copysign(1, ln) / np.maximum(w, .8) + T1 * .35
        C = cols or TONE[3:8]; lay.put(q, C[0]); lay.put(q & ((u > -.62) | (w < 1.3)), C[1]); lay.put(q & (u > -.18), C[2]); lay.put(q & (u > .30), C[3]); lay.put(q & (np.abs(u - .62) < .22) & (k < .45), C[4])


def ib_flight(st, d, f, off=(0, 0), R=4.6, TL=50, streams=STREAM2, pw=62, nsp=9, ngrit=0, lp=2.6, seed=95, point=None, pool=.24, spin=0.0, tcols=None, dcols=MIST):
    """the stone point in flight: powder snow that widens, rises and tears, the train of frost, splinters and grains of slate that drop out of it; the stone rocks a little round the way"""
    F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; w = f / N; tr, pr = st.trail, st.projectile
    for a in range(-10, 12, 3): p = F.at(a); st.shade(FX + p[0], FY + p[1], 2.0 + 2.2 * (1 - abs(a) / 13), 1.1 + 1.3 * (1 - abs(a) / 13))
    st.pool(FX, FY, 26, COLD, pool)
    back = lambda age: (x - d.dx * STEP * age, y - d.dy * STEP * age)
    X, Y = _gx - x, _gy - y; S = -(X * d.dx + Y * d.dy); M = X * -d.dy + Y * d.dx; k = np.clip(S / pw, 0, 1); rise = -8 * k ** 1.6
    G = np.where((S > 2) & (S < pw), np.clip(1 - np.abs((X + d.dx * S) ** 2 + (Y + d.dy * S - rise) ** 2) / (4.5 + 6 * k) ** 2, 0, 1) * np.minimum(1, S / 14) * (1.02 - .62 * k), 0); dust(tr, G, wavp(58, (S - STEP * f) / 6, M / 2.4 + 3, 26, 32) + .8 * wavp(59, (S - STEP * f) / 3, M / 1.7, 52, 32), .62, dcols); ib_train(tr, d, x, y, f, TL, streams, tcols)
    for i, age, life, r in cyc(f, N, nsp, (4.0, 6.5), seed):
        kk = age / life; bx, by = back(age * .86); p = F.at(-6, r.uniform(-1, 1) * (3 + 1.8 * age), r.uniform(-3, 4)); z = r.uniform(.2, 1.8) * age - .66 * age * age; X_, Y_ = bx + p[0], min(by + p[1] - z, by + p[1] + FLY); a = r.uniform(0, 6.28) + age * r.choice((-.7, .7)); l = r.uniform(1.4, 2.6) * (1 if kk < .7 else .6); c, s = math.cos(a) * l, math.sin(a) * l * .8
        tr.line([(X_ - c, Y_ - s + 1), (X_ + c, Y_ + s + 1)], TONE[3], 1); tr.line([(X_ - c, Y_ - s), (X_ + c, Y_ + s)], TONE[7] if i % 3 else TONE[5], 1)
    for i, age, life, r in cyc(f, N, ngrit, (4.5, 6.5), seed + 4):          # grains of slate: heavier, they drop sooner and tumble
        bx, by = back(age * .8); p = F.at(-3, r.uniform(-1, 1) * (2 + age), r.uniform(-2, 2)); z = r.uniform(0, .8) * age - .9 * age * age; X_, Y_ = bx + p[0], min(by + p[1] - z, by + p[1] + FLY); sz = r.uniform(1.6, 2.3) * (1 - .3 * age / life)
        rock(tr, X_, Y_, sz, rotm(age * .9 + i, .6 + age * .7, i), seed + i, ROCK, 0, .9, 1.2, 10, 6, .1, NVY)
    c = F.at(2); (point or ib_point)(pr, d, x + c[0], y + c[1], R, 2 * math.pi * w * spin + .45 * math.sin(2 * math.pi * w) * (1 - spin), 1.0, lp)


def ib_front(st, d, phase, f, lead):
    """III_bow's front_clip, with the reach of this arrow's point: facing the viewer everything is cut 6 px round her outline (feet included) where she stands in this frame, and the trail shows only once the point is past her boot line"""
    if d.name not in FRONT or phase not in ('release', 'arrow_start', 'arrow'): return
    from E_bow import eb_zone, eb_shift, eb_cut
    m, boot = eb_zone(d.name)
    if phase == 'release': eb_cut(st, m); return
    q = 8 + STEP * (f if phase == 'arrow_start' else NL); sx, sy = round(-q * d.dx), round(-q * d.dy); eb_cut(st, eb_shift(m, sx, sy))
    if phase == 'arrow_start':
        tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; hy = FY - FLY + round((ty - along * d.dy) * k) + Fly(d).at(lead)[1]
        if hy <= boot + sy: st.trail.cut(np.ones((H, W), bool))


def ib_start(st, d, f, flight, **kw):
    """the first 78 px of the flight: it comes out of the BOW: nothing lies across her (her outline, an upright oval, + 6 px), and it glides from the line of the drawn arrow onto the line the game moves it on"""
    tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; flight(st, d, (f - NL) % N, (round((tx - along * d.dx) * k), round((ty - along * d.dy) * k)), **kw)
    S = -((_gx - FX) * d.dx + (_gy - FY + FLY) * d.dy); gone = S > 8 + STEP * f - along + 2 - 2 * wavp(57, (_gx * -d.dy + _gy * d.dx) / 2.5, _gy * 0 + f, 64, 16)
    q = 8 + STEP * f; cx, cy = FX - q * d.dx, FY - q * d.dy - 23; gone |= ((_gx - cx) / 16) ** 2 + ((_gy - cy) / 30) ** 2 < 1
    for lay in (st.trail, st.projectile): lay.cut(gone)


# ================================================================================================ the kit: frost that stands up
class Rime:
    """frost on the ground that is NOT a flat puddle: an uneven, lobed crust with sand showing through and a broken edge; its rim is raised (lit lip on top, a dark shadow under it on the sand),
    and tufts of hoarfrost needles stand on it, thickest round its heavy side. lobes = [(x, y, rx, ry)] in ground px round his feet; it grows out from the middle"""
    def __init__(s, seed, lobes, n=24, inner=2, grain=8):
        from sim import noise as lumpy
        X, Y = _gx - FX, (_gy - FY) / K; Fm = np.full((H, W), -9, np.float32)
        for cx, cy, rx, ry in lobes: Fm = np.maximum(Fm, 1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2)
        Fm = Fm + .32 * lumpy(seed, 6, 3); m = Fm > 0
        holes = ((lumpy(seed + 1, 4.2, 2) > .30) & (Fm < .38)) | ((lumpy(seed + 4, 2.6, 1) > .62) & (Fm < .7)); m &= ~holes; m = tidyq(m.astype(np.uint8), 9, 6) > 0       # sand shows through in a few bays, mostly near the edge: a broken rim
        s.m = m; s.T = np.hypot(X, Y) + 5 * lumpy(seed + 2, 8, 2); s.mot = lumpy(seed + 3, 3.5, 2); r = np.random.default_rng(seed)
        rim = m & ~(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0); ys, xs = np.nonzero(rim); wgt = np.clip(Fm[ys, xs] * 0 + 1 + 1.4 * (np.hypot(X[ys, xs], Y[ys, xs]) > 0), 0, None)
        heavy = np.array([max(0.05, 1 - ((X[y_, x_] - lobes[0][0]) / (lobes[0][2] * 1.8)) ** 2 - ((Y[y_, x_] - lobes[0][1]) / (lobes[0][3] * 1.8)) ** 2) for y_, x_ in zip(ys, xs)]) if len(ys) else np.ones(0)
        T_ = []
        if len(ys):
            up_ = np.where(Y[ys, xs] < 1.5, 1.6, .25); p = (wgt * (.35 + heavy) * up_); p = p / p.sum(); pick = r.choice(len(ys), min(n, len(ys)), replace=False, p=p)
            for j in pick: T_.append((float(xs[j]), float(ys[j]) - 1, r.uniform(3.2, 6.0) * (.7 + .5 * heavy[j]), r.uniform(-.3, .3) + .35 * np.sign(xs[j] - FX), int(r.integers(99))))
        ins = np.nonzero(cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
        if len(ins[0]):
            for j in r.choice(len(ins[0]), min(inner, len(ins[0])), replace=False): T_.append((float(ins[1][j]), float(ins[0][j]), r.uniform(2.6, 4.2), r.uniform(-.4, .4), int(r.integers(99))))
        s.tufts = sorted(T_, key=lambda q: q[1])
        if len(ins[0]): G = r.choice(len(ins[0]), min(grain, len(ins[0])), replace=False); s.grains = [(int(ins[1][j]), int(ins[0][j])) for j in G]
        else: s.grains = []

    def on(s, reach=999, gone=0.0):
        on = s.m & (s.T < reach)
        if gone > 0 and on.any():
            e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 6 * fog(23, 9, 2); on = on & (e > -6 + (e.max() + 6) * gone); on = tidyq(on.astype(np.uint8), 12, 6) > 0
        return on

    def draw(s, lay, reach=999, gone=0.0, sheen=None, tufts=True, cols=None):
        """cols = (rim dark, rim, body, lit body, lit veins) like III's SHEET"""
        C = cols or SHEET; on = s.on(reach, gone)
        if not on.any(): return on
        e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 3)
        sh = (np.roll(on, 1, 0) | np.roll(np.roll(on, 1, 0), 1, 1)) & ~on; lay.alpha = .42; lay.put(sh, INK); lay.alpha = 1.     # the raised crust throws a thin shadow on the sand
        lay.put(on, C[1]); lay.put(on & (e > 1.5), C[2]); lay.put(on & (e > 2.5) & (s.mot > .15), C[3]); lay.put(on & (e > 3.5) & (s.mot > .62), C[4])
        top = on & ~np.roll(on, 1, 0); bot = on & ~np.roll(on, -1, 0); bot2 = on & ~np.roll(on, -3, 0) & ~top
        lay.put(bot2, C[1]); lay.put(bot & ~top, C[0]); lay.put(top, TONE[6]); lay.put(on & np.roll(top, 1, 0) & ~bot2 & (e > 1.2), C[3])      # lit upper lip, a front face and a dark lower lip: the crust has thickness
        for x, y in s.grains:
            if on[y, x]: lay.px(x, y, TONE[7])
        if sheen is not None:
            b = (_gx + .6 * _gy) - (FX - 60 + 150 * sheen); lay.put(on & (np.abs(b) < 1.2) & (e > 1.5), TONE[7])
        if tufts:
            for x, y, h, ln, sd in s.tufts:
                X, Y = int(round(x)), int(round(y))
                if not on[min(H - 1, Y), min(W - 1, X)]: continue
                hh = h * (1 - .7 * gone);
                if hh < 1.4: continue
                for j, (dx_, da, lf) in enumerate(((-1, -.42, .66), (0, .02, 1.0), (1, .45, .58))):
                    a = -math.pi / 2 + ln + da + .07 * ((sd >> j) % 3 - 1); L = hh * lf; bx_ = x + dx_; tx, ty = bx_ + math.cos(a) * L, y + math.sin(a) * L
                    lay.line([(bx_, y), (tx, ty)], C[1], 1); lay.line([(bx_ + (.5 if a < -math.pi / 2 else -.5) * 0, y - 1), (tx, ty)], TONE[5] if j != 1 else TONE[6], 1); lay.px(tx, ty, TONE[7])
        return on


# ================================================================================================ the kit: the hit
def ib_slabs(st, f, spec, up, cols=ROCK, edge=None, outline=NVY):
    """slabs of stone pushed up out of the ground round him, leaning outward. spec = [(angle, dist, length, width, born, seed)], up(i) = how far slab i is out (0..1)"""
    for i, (a, r_, l, w, b, seed) in sorted(enumerate(spec), key=lambda q: math.sin(q[1][0])):
        u = up(i)
        if u <= .05: continue
        x, y = FX + math.cos(a) * r_, FY + math.sin(a) * r_ * K + 1; lay = st.back if math.sin(a) < .1 else st.front
        crystal3(lay, x, y, l, w, math.cos(a) * .55 + .08 * math.sin(i * 3.1), i * 1.3 + .4, .42, seed, cols, u, outline, 4, 0, edge or RIME[3], .30 - .5 * max(0, math.sin(a)), _gy < y + 1.5, .07)
        st.shade(x + 1, y + 1, w * .9 * u, w * .4 * u)


@lru_cache(None)
def ib_blades(spec, brk, seed=9):
    """the crystals of the hit: [(angle, dist, height, lean outward, born)], they break into slabs at brk (+0/1)"""
    B = []; r = np.random.default_rng(seed)
    for i, (a, r_, h, ln, t0) in enumerate(spec):
        c, s = math.cos(a), math.sin(a); w = 2.0 + h * .095; x, y = FX + c * r_, FY + s * r_ * K
        b = Blade(x, y, h, w, ln * c, tip=.17 if h > 26 else .24, seed=300 + i * 7, t0=t0, t1=brk + i % 2, tilt=.26 + .30 * s, hit=1.14)
        if h > 16: b.shards(2 + (h > 28), (1.6 * c, 0), r, side=1.6, g=2.7, up=(0, 3), spin=.24, floor=(-3 + 4 * s, 3 + 4 * s))
        B.append(b)
    return B


def ib_blade_items(st, f, B, end, keep=()):
    """III_bow's crown: they shoot up, stand, crack and fall as slabs. keep = indices that never break (they stay for the residue)"""
    items = []
    for j, b in enumerate(B):
        a = f - b.t0; k = f - b.t1 if j not in keep else -9
        if a < 0: continue
        if k >= 0 and b.frag:
            for q in b.frag:
                ld = b.landed(q); sc = clamp(1 - (k - ld) / 4.0) * min(1, (end - f) / 4)
                if sc > .28 and k <= ld + 4: gy, z, one = b.frag_at(q, k, sc, up=2 if k == 0 else 1 if k == 1 else 0); items.append((gy, lambda one=one, gy=gy: one(st.at(gy))))
            continue
        g = shoot(a, b.hit) if k < 0 else 1 - clamp((k + 1) / 4.0) ** 1.5; up = (3, 2, 1)[a] if a < 3 else 1 if k == -1 else 0
        if g > .06: items.append((b.y, lambda b=b, g=g, up=up, k=k: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, up, crack=clamp((k + 4) / 3) if -3 <= k < 0 and b.w > 3 else None))))
    return items


@lru_cache(None)
def ib_throw(spec, seed=50):
    """pieces of slate with ice in them, thrown out on real arcs: [(way, speed, up, size, crystal length, born)]"""
    D = Debris(1.3, .36)
    for i, (a, v, vz, s, l, b) in enumerate(spec): D.add(b, FX + math.cos(a) * 5, FY + math.sin(a) * 3, a, v, vz, s, seed + i, 9, .45, 0)
    return D


def ib_pieces(st, f, D, spec, sink=0.0, piece=None):
    """they fly, bounce once, roll out and lie still with their crystal up"""
    I = []
    for i, q in enumerate(D.S):
        if f < q['f']: continue
        x, y, z, ph = q['T'][min(59, f - q['f'])]; s = q['size'] * (1 - sink); a = spec[i][0]
        if s < 1.7: continue
        I.append((y, lambda x=x, y=y, z=z, s=s, ph=ph, a=a, i=i: (st.shade(x + s * .4, y + s * .15, s * 1.2 * (1 - min(.5, z / 90)), s * .55 * (1 - min(.5, z / 90))), (piece or fused)(st.at(y), x, y - z - s * .55, s, spec[i][4] * (1 - .5 * sink), TURN(math.cos(a), math.sin(a), ph) @ aim(POSE[i % len(POSE)]), i))))
    return I


BLOWR = ((-2.62, 24, 2.6, 0), (-2.05, 9, 1.0, 1), (-1.38, 17, 2.0, 0), (-.80, 6, 1.0, 1), (-.25, 12, 1.4, 0), (.48, 5, 1.0, 1), (2.85, 8, 1.2, 1))      # way, length, width, thin (a line of light, not a splinter): long ones up and to the left


def ib_blow(st, f, s=1.0, rays=BLOWR, z=14):
    """the point breaks open in him, z px above the ground: a ragged, lopsided splash of white, and straight splinters and lines of white light of very different lengths and widths (the long ones to one side) that break off and fade"""
    if f >= 5: return
    lay = st.impact; x0, y0 = FX, FY - z
    if f < 3:
        R = (6.6, 7.6, 4.4)[f] * s; B = ((-1.8, -.6, 1.0), (2.2, .9, .58), (-4.0, 1.8, .46), (.3, -2.6, .52), (-4.6, -1.9, .30))
        for c, g in ((TONE[4], 1.4), (TONE[6], .7), (TONE[7], 0)):
            for dx, dy, k in B[:5 - f]: lay.disc(x0 + dx * s * (1 + .3 * f), y0 + dy * s * (1 + .3 * f), R * k + g, R * k * .78 + g, c)
    for i, (a, L, w, thin) in enumerate(rays):
        o = (2, 4, 7, 11, 15)[f] * s * (.5 + L / 30); l = L * s * (.6, 1.0, .9, .65, .4)[f]
        if l < 3: continue
        if thin:
            if f >= 3: continue
            p0 = (x0 + math.cos(a) * o, y0 + math.sin(a) * o * .85); p1 = (x0 + math.cos(a) * (o + l), y0 + math.sin(a) * (o + l) * .85); lay.line([p0, p1], TONE[5], 2); lay.line([p0, p1], TONE[7], 1)
        else: needle3(lay, x0 + math.cos(a) * (o + l), y0 + math.sin(a) * (o + l) * .85, a, l, w * (1.0, 1.15, 1.0, .75, .55)[f] * (.75 + .25 * s), seed=50 + i, up=(3, 3, 2, 1, 1)[f], tail=.6, tip=.2, sides=4, lines=0, pitch=-.3)


def ib_snow(st, f, clouds, seed=500):
    """snow thrown out low, then a second cloud: clouds = [(born, n, life, R0, R1, (r), rise)]; behind him / before him"""
    for s_, lo in ((-1, FY - 9), (1, FY + 12)):
        P = []
        for t0, n, life, R0, R1, rr, rise in clouds:
            for j in range(n):
                r = np.random.default_rng(seed + j + t0 * 31); a = r.uniform(0, 2 * math.pi); k = (f - t0 - r.uniform(0, 1.6)) / (life * r.uniform(.7, 1.15)); far_ = r.uniform(.45, 1.1)
                if 0 <= k < 1 and (math.sin(a) >= 0) == (s_ > 0): e = 1 - .70 ** (k * life); q = R0 + (R1 - R0) * e * far_; P.append((FX + math.cos(a) * q, FY + 2 + math.sin(a) * q * K - rise * r.uniform(.2, 1) * k ** 1.2 - 2 * e, r.uniform(*rr) * (.65 + .45 * e) * clamp(1.6 - k * 1.2) ** .5, clamp(1.28 - .85 * k)))
        puffs(st.back if s_ < 0 else st.front, P, w=f / 14, seed=41 + s_)


def ib_mist(st, T, NF_, rel=None, stop=None, k=1.0, n=4, R=(11, 24)):
    """cold mist that creeps low over the frost round him (III_bow's stay, on this residue's loop, kept off the enemy): behind him on the back layer, before him on the front"""
    P = {0: [], 1: []}
    for i, age, life, r in cyc(T, NF_, n, (13, 18), 66, rel, stop):
        u = age / life; a = r.uniform(0, 6.28); q = r.uniform(*R); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K + 1; sg = 1 if math.cos(a) > 0 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7
        for j in range(3): P[int(y > FY)].append((x + 6 * u * sg + (j - 1) * 4.5 * (.6 + .5 * u), y - 4 * u ** 1.3 - (0, 1.6, 0)[j], (2.4, 3.6, 2.8)[j] * r.uniform(.9, 1.15) * e * k, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.back, P[0], w=T / NF_, seed=45); puffs(st.front, P[1], w=T / NF_, seed=46)


def ib_glints(st, f, NF_, pts, n=5, seed=68):
    """stars that twinkle on the frost and the crystals: pts = [(x, y)] to pick from"""
    for i, age, l, r in cyc(f, NF_, n, 6, seed): x, y = pts[int(r.integers(len(pts)))]; k = (0, 1, 2, 2, 1, 0)[int(age)]; L = st.residue; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])


def ib_wall(st, d, f, n=3, seed=81, cols=ROCK):
    """III_bow's ice flower on the wall, and a few slate chips that drop off it"""
    IB.impact_wall(st, d, f)
    for q in _wallgrit(d.name, n, seed).S:
        x, y, z, ph = q['T'][min(59, f)]; s = q['size'] * (1 - clamp((f - 9) / 4))
        if s > 1.3: rock(st.debris, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], cols, 0, .9, 1.2, 11, 6, .1, NVY)


@lru_cache(None)
def _wallgrit(dn, n, seed):
    d = Dir(dn); D = Debris(1.1, .3); a0 = math.atan2(-d.dy, -d.dx); r = np.random.default_rng(seed)
    for i in range(n): D.add(1 + i % 2, FX + r.uniform(-4, 4), FY, a0 + r.uniform(-1.0, .6), r.uniform(1.6, 2.6), r.uniform(1.5, 3.0), r.uniform(2.0, 2.8), seed + i, FLY, .6, 0)
    return D


def ib_draw(mod, anim, d, phase, f, lead=12):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (mod.charge if phase == 'charge' else mod.release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(lead); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        mod.flight(st, d, f) if phase == 'arrow' else ib_start(st, d, f, mod.flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); st.mark('body_center', FX, FY - 10); mod.impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); mod.wall(st, d, f)
    else: st.mark('impact_center', FX, FY); mod.residue(st, f, phase == 'residue_end')
    ib_front(st, d, phase, f, lead)
    return st


# ================================================================================================ IE itself
#         angle, distance, length, width, born, seed. Slabs of the slate floor: heavy on his left, one behind him on the right, nothing big in front of him
SLABS = ((-2.75, 17, 17, 7.5, 1, 11), (2.80, 19, 12, 6.0, 2, 23), (-.62, 17, 14, 6.5, 1, 37), (-2.15, 20, 9, 5.0, 2, 41))
#         angle, distance, height, lean outward, born. The tall one stands behind him a little to the left
CROWN = ((-1.85, 12, 30, .16, 1), (-.95, 15, 17, .42, 2), (2.55, 15, 11, .55, 2), (-2.6, 21, 10, .5, 3))
BRK = 10
#         way, speed, up, size, crystal length, born. Thrown mostly to his left and back right
THROW = ((-2.85, 3.4, 3.6, 3.6, 2.2, 1), (2.65, 2.8, 4.0, 3.0, 2.4, 1), (-.45, 3.2, 3.2, 3.2, 2.0, 2), (-2.35, 2.2, 4.4, 2.6, 2.6, 2))
LOBES = ((-10, -1, 21, 14), (8, -5, 15, 10), (-24, 5, 10, 8), (15, 5, 9, 7), (-2, 9, 12, 7))      # the frost: heavy on his left


@lru_cache(None)
def rime(): return Rime(141, LOBES)


def charge(st, d, f): ib_charge(st, d, f)
def release(st, d, f): ib_release(st, d, f, .78, 3)
def flight(st, d, f, off=(0, 0)): ib_flight(st, d, f, off)


def slab_up(f):
    return lambda i: clamp((f - SLABS[i][4]) / 2.0) ** .7 * (1 - .18 * clamp((f - BRK) / 4))


def impact(st, f):
    """a white blow; slate slabs break up out of the ground round him, the crystals shoot up behind him, pieces of slate with ice are thrown to the sides; the frost runs out and stands up. The crystals crack and fall, the slabs settle"""
    R_ = rime(); R_.draw(st.ground, (6, 12, 19, 26, 33, 60)[min(f, 5)]); split(st, clamp(f / 4), hot=1 if f < BRK else 0)
    ib_slabs(st, f, SLABS, slab_up(f))
    items = ib_blade_items(st, f, ib_blades(CROWN, BRK), NI) + (ib_pieces(st, f, ib_throw(THROW), THROW) if f >= 1 else [])
    depth(items)
    if f == 0: ib_point(st.impact, Dir('E'), FX, FY - 14, 5.2, 0, 1.0, white=True)
    ib_blow(st, f, .72)
    ib_snow(st, f, ((0, 20, 7, 5, 26, (2.0, 5.0), 4), (BRK, 16, 8, 8, 24, (2.2, 5.4), 10)))
    Chips(71).add(1, 5, FX, FY, z=(6, 14), up=(3, 7), sp=(3, 7), size=(1.15, 1.9), g=2.2, spread=4).draw(st.debris, f, melt=2)
    st.pool(FX, FY, 44, COLD, (.5, .58, .52, .44, .38, .32, .27, .23, .20, .18, .22, .18, .14, .11, .08, .06, .04, .02)[f])
    ib_mist(st, f - NI, NF, rel=BRK + 3 - NI)


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = rime().draw(st.ground, 999, k, sheen=None if end else T / NF); split(st, 1, heal=clamp(k * 1.3))
    ib_slabs(st, 99, SLABS, lambda i: .82 * (1 - clamp(k * 1.4 - .1 * i)))
    items = ib_pieces(st, 60, ib_throw(THROW), THROW, clamp((k - .2) / .6)); depth(items)
    ib_mist(st, T, NF, stop=0 if end else None, k=.8 * (1 - k), n=3)
    if not end:
        ys, xs = np.nonzero(on[::3, ::3]); pts = list(zip(xs * 3, ys * 3)) or [(FX, FY)]; ib_glints(st, T, NF, pts)
    st.pool(FX, FY, 38, COLD, .18 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


def wall(st, d, f): ib_wall(st, d, f)


def draw(anim, d, phase, f): return ib_draw(__import__(__name__), anim, d, phase, f, ib_tipat(d, 4.6, 2.6))


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'slabs_rise'), (1, 'crystals_burst'), (1, 'stones_thrown'), (BRK, 'crystals_break')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 34)
    if phase == 'impact': m['tall_px'] = 34
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 2800, 2400)
