"""III bow - the Glacier arrow. The cold closes round the arrow head while she draws, a lance of clear ice flies with a train of frost, snow and splinters, and where it strikes an enemy a crown of crystals bursts out of the ground.
The game moves the arrow (260 px/s). Nothing here contains a bow, an arrow shaft or a character, and nothing knows how far it flies."""
from dirs import *
from sim import rotm, tree, Sparks, tidyq, _gx, _gy
import III as ICE
from III import TONE, INK, MIST, GRAIN_, COLD, SHEET, fog, Blade, Chips, needle3, glassy, puffs, shoot

ID, NAME, TIER = 'III', 'Glacier', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 14, 24, 10         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
SPEED, FLY = 260., 24                                                  # px/s and px above the ground (arrow.gd, kiana.gd)
STEP = SPEED * .05                                                     # px per frame
# measured on source/kiana/bow/<direction>/ at full draw, from the feet (sprite pixel 34,56): the tip of the arrow, and the hand that holds the bow
TIP = {'N': (-1, -51), 'NE': (31, -41), 'E': (31, -29), 'SE': (21, -14), 'S': (-1, -13), 'SW': (-21, -14), 'W': (-32, -29), 'NW': (-31, -41)}
GRIP = {'N': (-1, -31), 'NE': (21, -31), 'E': (17, -29), 'SE': (11, -24), 'S': (-1, -21), 'SW': (-11, -24), 'W': (-18, -29), 'NW': (-21, -31)}


class Fly:
    """space round a thing that flies level over the ground: a = forward, b = sideways (right hand side), c = up, in true px -> screen x, y and z toward the viewer.
    So a lance is long in the side view and short, with its point going away or coming closer, to the north and the south"""
    def __init__(s, d):
        n = math.hypot(d.dx, d.dy / K); e = math.cos(math.asin(K)); s.d = d; s.A = np.array([d.dx / n, d.dy / n, d.dy / K / n * e]); s.B = np.array([d.ax, d.ay, d.ay / K * e]); s.C = np.array([0, -e, K])
    def at(s, a, b=0., c=0.): return s.A * a + s.B * b + s.C * c

    def needle(s, lay, x, y, nose, aim, L, w, **k):
        """a crystal whose nose is at nose = (a, b, c) and which points along aim = (a, b, c)"""
        v = s.at(*aim); v = v / np.linalg.norm(v); p = s.at(*nose); needle3(lay, x + p[0], y + p[1], math.atan2(v[1], v[0]), L, w, pitch=-math.asin(clamp(v[2], -.97, .97)), **k)


def tip(d): return FX + TIP[d.name][0], FY + TIP[d.name][1] - 7 * (d.name == 'N')      # where the ice sits on the arrow head (north: held out beyond her head, or it would look like a hat)


def dust(lay, G, T, cut=.5, cols=MIST, least=7):
    """powder snow: G = density 0..1, T = noise that moves with it. Ragged patches, light edge top left, dark edge bottom right"""
    m = tidyq(((G > .02) & (G + T * .24 > cut)).astype(np.uint8), least, 5) > 0
    if not m.any(): return
    sh = lambda n: np.roll(np.roll(m, n, 0), n, 1); lay.put(m, cols[1]); lay.put(m & ~sh(-1), cols[0]); lay.put(m & ~sh(2) & sh(-1), cols[2]); lay.put(m & ~sh(1) & sh(-2), cols[3])


def cast_layer(st, d): return st.cast_back if d.name == 'N' else st.cast      # straight north the arrow head is on the far side of her


# ------------------------------------------------------------------------------------------------ drawing the bow
def head(lay, F, x, y, k=1.0, glare=None, up=0):
    """the ice that has closed round the arrow head: one long sharp point, two pairs of barbs swept back. x, y = tip of the arrow"""
    for b, c, o, l in ((-1, .3, -9, 12), (1, .3, -9, 12), (0, 1, -8, 9), (-.8, -.5, -5, 8), (.8, -.5, -5, 8)): F.needle(lay, x, y, ((o - l * .8) * k, b * 7.5 * k, c * 5.5 * k), (-1, b * .62, c * .5), l * k, 1.9 * k, seed=14 + int(b * 5), tail=.6, tip=.2, sides=4, lines=0, up=up)
    F.needle(lay, x, y, (11 * k, 0, 0), (1, 0, 0), 25 * k, 2.8 * k, seed=11, tail=.75, tip=.12, sides=4, lines=0, glare=glare, gw=1.2, up=up)


def charge(st, d, f):
    F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); w = f / NC; gy = FY + d.dy * 12
    for i, age, life, r in cyc(f, NC, 11, 6, 23):                     # cold is drawn in from the front, never across her face
        a = d.ang + r.uniform(-1.75, 1.75); r0 = r.uniform(17, 30); q = lambda t: (x + math.cos(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 5), y + math.sin(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 5)); t = age / life; lay.line([q(max(0, t - .12)), q(min(1, t + .06))], TONE[7 if i % 3 else 4], 1)
    P = []
    for i, age, life, r in cyc(f, NC, 5, (8, 11), 37):                # the breath of the ice: rolls off the point and sinks
        k = age / life; P.append((x - d.dx * 6 + r.uniform(-4, 4) + r.uniform(-4, 4) * k, y - d.dy * 5 + 3 + 9 * k - 3 * math.sin(3 * k), r.uniform(2.6, 4.2) * math.sin(math.pi * (k * .9 + .08)) ** .6, 1.0 if k < .55 else 1.5 - .95 * k))
    puffs(lay, P, w=w, seed=31)
    v = F.A[:2] * 30; g0 = x + .6 * y - abs(v[0] + .6 * v[1]) - 5; q = (w * 1.0 % 1) / .45; head(lay, F, x, y, 1.0, glare=g0 + (2 * abs(v[0] + .6 * v[1]) + 10) * q if q < 1 else None)
    for i, age, life, r in cyc(f, NC, 3, 5, 41): k = (0, 1, 2, 1, 0)[int(age)]; a = r.uniform(0, 6.28); X, Y = x + math.cos(a) * 9, y + math.sin(a) * 8; lay.px(X - k, Y, TONE[6], 2 * k + 1, 1); lay.px(X, Y - k, TONE[6], 1, 2 * k + 1); lay.px(X, Y, TONE[7])
    st.pool(x, gy, 24 + 2 * math.sin(2 * math.pi * w), COLD, .22)


@lru_cache(None)
def burst_at(name, ring=4.0):
    """where the release bursts: the arrow head; facing the viewer the first point on the arrow's way that lies `ring` px clear of her outline grown by 6 px (as E_bow's eb_clear)"""
    d = Dir(name); t = tip(d)
    if name not in FRONT: return t
    from E_bow import eb_zone
    m = eb_zone(name)[0]; v = Fly(d).at(1)[:2]; ux, uy = v / np.linalg.norm(v); r = int(math.ceil(ring))
    for s_ in range(120):
        x, y = t[0] + ux * s_, t[1] + uy * s_; X, Y = int(round(x)), int(round(y))
        if not m[Y - r:Y + r + 1, X - r:X + r + 1].any(): break
    return (x, y)


@lru_cache(None)
def loose(name):
    """the splinters of the release"""
    d = Dir(name); x, y = burst_at(name); gy = max(FY + d.dy * 14, y + 8); C = Chips(63); z = gy - y
    C.add(0, 3, x, gy, z=(z - 2, z + 3), ang=(d.ang - 1.0, d.ang + 1.0), sp=(3.5, 8), up=(1, 4.5), size=(1.12, 1.5), g=2.3, spread=2); return C, Sparks(64).add(0, 20, x, y, ang=(d.ang - .7, d.ang + .7), speed=(6, 14), life=(3, 6), g=.4, drag=.84, spread=2)


def release(st, d, f):
    """the string is let go: a hard white blink at the arrow head, a ring of frost jumps off it, thin splinters fly along the way of the arrow"""
    F = Fly(d); x, y = burst_at(d.name); lay = cast_layer(st, d); k = (f + 1) / NR; T = wavp(61, _gx / 4 - d.dx * f, _gy / 3 - d.dy * f, 128, 160) + .8 * wavp(63, _gx / 2.2 - d.dx * f, _gy / 1.8, 224, 256)
    if f:                                                             # cold powder: shot forward, then it sinks
        c = F.at(8 + 22 * (1 - .68 ** f)); q = np.hypot((_gx - x - c[0]) / (9 + 12 * abs(d.dx) * k + 5 * k), (_gy - y - c[1] - 11 * k ** 2) / (6 + 9 * abs(d.dy) * k + 5 * k)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.15 - .95 * k), T, .46)
    R_, th = ((5, 2.6), (11, 2.3), (15, 1.8), (18, 1.3), (0, 0), (0, 0), (0, 0), (0, 0))[f]
    if R_:                                                            # the ring stands across the way of the arrow
        P = [F.at(6 + 2.2 * f + 3.2 * math.cos(a), R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 73)]; gp = wavp(62, np.arange(72)[None] / 5., np.full((1, 72), 3 + f * .2), 32, 32)[0]; gap = lambda i: f > 2 and gp[i] > 1.6 - .45 * f
        for back_ in (True, False):
            for i in range(72):
                a, b = P[i], P[i + 1]
                if (a[2] < 0) == back_ and not gap(i): up_ = a[0] * -.5 + a[1] * -.8; c_ = TONE[7] if f < 2 else TONE[6 if up_ > R_ * .2 else 5 if up_ > -R_ * .45 else 4] if not back_ else TONE[4 if f < 3 else 3]; lay.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], c_, max(1, int(round(th))))
    L, o, wd, up = ((16, 5, 2.3, 3), (19, 12, 2.5, 2), (19, 20, 2.3, 1), (15, 27, 2.0, 0), (10, 32, 1.6, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        W_ = sorted([(b * q, c * q, l) for b, c, q, l in ((.1, 1, .40, .85), (-1, .1, .40, .9), (1, .1, .36, 1.0), (0, -1, .34, .7))], key=lambda q: F.at(0, q[0], q[1])[2])
        for i, (b, c, l) in enumerate(W_): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(lay, x, y, tuple(v * (o + L * l * .9)), tuple(v), L * l, wd, seed=20 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
    if f < 2: F.needle(lay, x, y, (24 + 8 * f, 0, 0), (1, 0, 0), 34 - 4 * f, 3.4 - f, seed=11, up=3 - f, tail=.5, tip=.12, sides=4, lines=0)
    C, S_ = loose(d.name); C.draw(st.debris, f, melt=2); S_.draw(lay if d.name == 'N' else st.debris, f, GRAIN_, streak=.9); st.pool(x + d.dx * 8, FY + d.dy * 22, 30, COLD, (.40, .44, .36, .26, .17, .09, .04, 0)[f])


# ------------------------------------------------------------------------------------------------ the flight
TL = 70                                                                # length of the train
STREAM = ((0.3, 2.2, TL, 3.6, 3), (2.4, 6.5, 60, 2.7, 4), (4.6, 8.0, 50, 2.4, 3))      # phase, swing, length, half width, waves per loop


def train(lay, d, x, y, f):
    """three bands of driven frost stream off the lance, their waves stand still in the air; they run out into points and tear"""
    X, Y = _gx - x, _gy - y; S = -(X * d.dx + Y * d.dy); M = X * -d.dy + Y * d.dx; run = STEP * N; on = (S > -2) & (S < TL) & (np.abs(M) < 20); ln = .5 * d.dy - .8 * d.dx; ln = ln if abs(ln) > .25 else -.5      # which edge of a band looks to the light
    T1 = wavp(51, (S - STEP * f) / 6, M / 4.5, 26, 16) * .5; T2 = wavp(52, (S - STEP * f) / 4, M / 2.2, 39, 16)
    for ph, sw, L, hw, wv in STREAM[::-1]:
        k = np.clip(S / L, 0, 1); c = sw * np.clip((S + 2) / 26, 0, 1) * (1 + .35 * k) * np.sin(2 * math.pi * (S / run * wv - f / N * wv) + ph); w = hw * np.minimum(1, .5 + S / 14) * (1 - k ** 1.6); n = M - c; e = w - np.abs(n) + T1 * (.25 + 1.2 * k) - 3 * np.clip((k - .45) * 2, 0, 1) * (T2 > .75); q = (e > 0) & on
        q = tidyq(q.astype(np.uint8), 8, 4) > 0; u = n * math.copysign(1, ln) / np.maximum(w, .8) + T1 * .35
        lay.put(q, TONE[3]); lay.put(q & ((u > -.62) | (w < 1.3)), TONE[4]); lay.put(q & (u > -.18), TONE[5]); lay.put(q & (u > .30), TONE[6]); lay.put(q & (np.abs(u - .62) < .22) & (k < .45), TONE[7])


def arrow(st, d, f, off=(0, 0)):
    """everything here stands still round the arrow: the game moves it. What the lance loses stays behind in the air, so in this picture it runs back with the speed of the flight"""
    F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; w = f / N; tr, pr = st.trail, st.projectile
    for a in range(-15, 17, 3): p = F.at(a); st.shade(FX + p[0], FY + p[1], 2.2 + 2.4 * (1 - abs(a) / 18), 1.2 + 1.5 * (1 - abs(a) / 18))
    st.pool(FX, FY, 27, COLD, .26)
    back = lambda age: (x - d.dx * STEP * age, y - d.dy * STEP * age)   # where a thing is now that was let go `age` frames ago
    X, Y = _gx - x, _gy - y; S = -(X * d.dx + Y * d.dy); M = X * -d.dy + Y * d.dx; k = np.clip(S / 84, 0, 1); rise = -9 * k ** 1.6      # powder snow: grows wide, rises and tears behind the train
    G = np.where((S > 2) & (S < 84), np.clip(1 - np.abs((X + d.dx * S) ** 2 + (Y + d.dy * S - rise) ** 2) / (5 + 7 * k) ** 2, 0, 1) * np.minimum(1, S / 14) * (1.02 - .62 * k), 0); dust(tr, G, wavp(58, (S - STEP * f) / 6, M / 2.4 + 3, 26, 32) + .8 * wavp(59, (S - STEP * f) / 3, M / 1.7, 52, 32), .62); train(tr, d, x, y, f)
    for i, age, life, r in cyc(f, N, 12, (4.0, 6.5), 95):               # splinters break off and fall
        k = age / life; bx, by = back(age * .86); p = F.at(-8, r.uniform(-1, 1) * (3 + 1.8 * age), r.uniform(-3, 4)); z = r.uniform(.2, 1.8) * age - .66 * age * age; X, Y = bx + p[0], min(by + p[1] - z, by + p[1] + FLY); a = r.uniform(0, 6.28) + age * r.choice((-.7, .7)); l = r.uniform(1.4, 2.6) * (1 if k < .7 else .6); c, s = math.cos(a) * l, math.sin(a) * l * .8
        tr.line([(X - c, Y - s + 1), (X + c, Y + s + 1)], TONE[3], 1); tr.line([(X - c, Y - s), (X + c, Y + s)], TONE[7] if i % 3 else TONE[5], 1)
    for i, age, life, r in cyc(f, N, 14, (3, 6), 97): bx, by = back(age * .95); p = F.at(0, r.uniform(-10, 10), r.uniform(-7, 9)); c = GRAIN_[min(3, int(4 * age / life))]; tr.line([(bx + p[0] + d.dx * 3, by + p[1] + d.dy * 3 + .4 * age), (bx + p[0], by + p[1] + .4 * age)], c, 1)
    # the lance: a long clear point, a collar of swept back crystals behind it
    roll = .22 * math.sin(2 * math.pi * w); collar = [(0, 1.0, 13, 2.3), (-1.0, .25, 17, 2.7), (1.0, .25, 16, 2.7), (-.62, -.80, 12, 2.1), (.62, -.80, 13, 2.1)]; z = lambda q: F.at(0, q[0], q[1])[2]
    def spike(i, q): b, c, l, wd = q; n_ = math.hypot(b, c); sp = .52 + .05 * math.sin(2 * math.pi * w + i * 2); v = (-1, b / n_ * sp, c / n_ * sp); F.needle(pr, x, y, (-3 - l * .86, b * 2.0 + v[1] * l * .86, c * 2.0 + v[2] * l * .86), v, l, wd, seed=24 + i, tail=.5, tip=.2, sides=4, lines=0)
    for i, q in enumerate(collar):
        if z(q) <= 0: spike(i, q)
    v = F.at(1); reach = abs(v[0] + .6 * v[1]) * 24 + 6; q = (w * 2 % 1) / .7; c0 = x + .6 * y + (v[0] + .6 * v[1]) * 4; s_ = 1 if v[0] + .6 * v[1] >= 0 else -1
    F.needle(pr, x, y, (25, 0, 0), (1, 0, 0), 43, 5.0, seed=47, roll=.9 + roll, tail=.34, tip=.13, sides=5, lines=0, glare=c0 - s_ * reach + 2 * s_ * reach * q if q < 1 else None, gw=1.6)
    for i, q in enumerate(collar):
        if z(q) > 0: spike(i, q)


def arrow_start(st, d, f):
    """the first 78 px of the flight: the same arrow, but it comes out of the BOW: nothing lies across Kiana, and it glides from the line of the drawn arrow to the line on which the game moves it.
    Its last frame runs straight into arrow 0"""
    tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; arrow(st, d, (f - NL) % N, (round((tx - along * d.dx) * k), round((ty - along * d.dy) * k)))
    S = -((_gx - FX) * d.dx + (_gy - FY + FLY) * d.dy); gone = S > 8 + STEP * f - along + 2 - 2 * wavp(57, (_gx * -d.dy + _gy * d.dx) / 2.5, _gy * 0 + f, 64, 16)
    for lay in (st.trail, st.projectile): lay.cut(gone)


# ------------------------------------------------------------------------------------------------ the frost patch
@lru_cache(None)
def patchmap(R_=27.):
    """-> (T, vein, lit) like III.sheetmap, but a flower of frost round the point (FX, FY)"""
    r = np.random.default_rng(77); t = np.full((H, W), 999, np.float32); im = np.ones((H, W), np.uint8); ve = im.copy()
    def stem(u, v, a, L, t0, rank):
        n = max(3, int(L / 2)); st = L / n; b = r.uniform(-.3, .3) / n
        for i in range(n):
            u2, v2 = u + math.cos(a) * st, v + math.sin(a) * st
            for j in range(4):
                q = j / 3; X, Y = int(round(FX + lerp(u, u2, q))), int(round(FY + lerp(v, v2, q) * K)); im[Y, X] = 0; t[Y, X] = min(t[Y, X], t0 + st * q)
                if rank == 0 and t0 > 5: ve[Y, X] = 0
            u, v, a, t0 = u2, v2, a + b, t0 + st
            if rank < 2 and i % 3 == 2:
                for sg in (-1, 1): l = L * .42 * (1 - i / n) * r.uniform(.7, 1.2) + 2; l > 3 and stem(u, v, a + sg * r.uniform(.8, 1.1), l, t0, rank + 1)
    for a, l in ((.12, 1.22), (.85, .80), (1.45, .95), (2.35, 1.12), (2.95, .86), (3.65, 1.20), (4.45, .98), (5.05, .74), (5.6, 1.14)): stem(0, 0, a, R_ * l, 0, 0)
    ds, lab = cv2.distanceTransformWithLabels(im, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(im == 0); near = np.zeros(lab.max() + 1, np.float32); near[lab[ys, xs]] = t[ys, xs]; rho = np.hypot(_gx - FX, (_gy - FY) / K); body = rho < R_ * .76 + 8 * fog(21, 12, 2)
    T = np.where(ds < 2.0, near[lab] + ds, 999); T = np.where(body, np.minimum(T, rho + 2), T); return T.astype(np.float32), ve == 0, rho < R_ * .42 + 6 * fog(22, 13, 2)


def patch(st, reach, gone=0.0):
    Tm, ve, lit_ = patchmap(); on = tidyq(cv2.medianBlur((Tm < reach).astype(np.uint8), 3), 12, 10) > 0; lay = st.ground
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 7 * fog(23, 9, 2); on = on & (e > -7 + (e.max() + 7) * gone); on = tidyq(on.astype(np.uint8), 14, 10) > 0
    if not on.any(): return
    e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); q = np.where(e < 1.3, 0, np.where(e < 2.9, 1, 2)); q[(q == 2) & lit_ & (e > 4)] = 3; q[ve & (q > 0)] += 1
    for i, c in enumerate(SHEET): lay.put(on & (q == i), c)


@lru_cache(None)
def cracks(): return [tree(40 + i, (FX + 5 * math.cos(a), FY + 5 * math.sin(a) * K), (FX + l * math.cos(a), FY + l * math.sin(a) * K), jag=.16, forks=2, wob=0, depth=1) for i, (a, l) in enumerate(((.42, 24), (2.65, 23), (3.5, 24), (4.35, 19), (5.75, 25)))]


def split(st, u, heal=0.0, hot=0.0):
    lay = st.ground; on = lay.on()
    for off, col in ((0, hx('#171430')), (1.4, TONE[3] if hot > .5 else TONE[2])):
        for T in cracks():
            for P, rk in T:
                n = len(P)
                for i in range(min(n - 1, int(math.ceil((n - 1) * clamp(u * (1 if rk == 0 else 1.4) - (0 if rk == 0 else .5)))))):
                    w = (2.2, 1.2)[min(1, rk)] * (1 - .6 * i / n) * (1 - heal) - off
                    if w > .35: lay.line([tuple(P[i]), tuple(P[i + 1])], col, max(1, int(round(w))))
    lay.cut(~on)


# ------------------------------------------------------------------------------------------------ the hit
#         angle on the ground, distance, height, lean outward, born. The tall ones stand BEHIND the enemy, the ones in front are low: he stays visible
CROWN = [(-1.62, 15, 50, .10, 1), (-2.35, 17, 41, .34, 1), (-.85, 18, 36, .42, 2), (3.10, 21, 28, .58, 2), (.02, 21, 31, .56, 1), (2.55, 20, 17, .62, 2), (.62, 21, 15, .66, 3), (1.95, 17, 13, .34, 3), (1.15, 18, 11, .40, 2), (-1.2, 23, 24, .36, 3), (-2.75, 24, 18, .60, 3)]
BREAK = 9


@lru_cache(None)
def crown():
    """-> blades of the hit, broken into slabs at frame BREAK, and the loose ice"""
    B = []; r = np.random.default_rng(9)
    for i, (a, r_, h, ln, t0) in enumerate(CROWN):
        c, s = math.cos(a), math.sin(a); w = 2.0 + h * .095; x, y = FX + c * r_, FY + s * r_ * K; b = Blade(x, y, h, w, ln * c, tip=.17 if h > 30 else .24, seed=300 + i * 7, t0=t0, t1=BREAK + i % 3, tilt=.26 + .30 * s, dim=1 if i in (1, 9) else 0, hit=1.14)
        if h > 22: b.shards(2 + (h > 34), (1.6 * c, 0), r, side=1.6, g=2.7, up=(0, 3), spin=.24, floor=(-3 + 4 * s, 3 + 4 * s))
        B.append(b)
        if h > 26: B.append(Blade(x + w * 1.1 * (1 if i % 2 else -1), y + 2, h * .45, w * .62, ln * c + (.30 if i % 2 else -.30), tip=.22, seed=330 + i, t0=t0 + 1, t1=BREAK + 1 + i % 3, tilt=.3, hit=1.14))
    C = Chips(71).add(1, 7, FX, FY, z=(6, 16), up=(3, 8), sp=(4, 8), size=(1.15, 2.1), g=2.2, spread=4).add(BREAK, 4, FX, FY - 3, z=(10, 28), up=(1, 4), sp=(2, 5), size=(1.5, 2.6), g=2.2, spread=10); S_ = Sparks(72).add(0, 14, FX, FY - 14, speed=(5, 12), life=(4, 7), g=.5, drag=.86, spread=3).add(BREAK, 8, FX, FY - 20, speed=(3, 7), life=(4, 7), g=.4, drag=.9, spread=10); return B, C, S_


def impact(st, f):
    """the lance bursts in the enemy: a white blow at the point of contact, then the ground answers with a crown of crystals. They stand for a moment, crack and fall"""
    B, C, S_ = crown(); patch(st, (6, 14, 22, 30, 38, 60)[min(f, 5)]); split(st, clamp(f / 4), hot=1 if f < 9 else 0); items = []
    for b in B:
        a = f - b.t0; k = f - b.t1
        if a < 0: continue
        if k >= 0 and b.frag:
            for q in b.frag:
                ld = b.landed(q); sc = clamp(1 - (k - ld) / 4.0) * min(1, (NI - f) / 4)
                if sc > .28 and k <= ld + 4: gy, z, one = b.frag_at(q, k, sc, up=2 if k == 0 else 1 if k == 1 else 0); items.append((gy, lambda one=one, gy=gy: one(st.at(gy))))
            continue
        g = shoot(a, b.hit) if k < 0 else 1 - clamp((k + 1) / 4.0) ** 1.5; up = (3, 2, 1)[a] if a < 3 else 1 if k == -1 else 0
        if g > .06: items.append((b.y, lambda b=b, g=g, up=up, k=k: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, up, crack=clamp((k + 4) / 3) if -3 <= k < 0 and b.w > 3 else None))))
    for s_, lo in ((-1, FY - 9), (1, FY + 12)):                       # snow: thrown out low in all directions, then the second cloud when the crown falls
        P = []
        for t0, n, life, R0, R1, rr, rise in ((0, 26, 8, 5, 30, (2.2, 5.6), 5), (BREAK, 24, 9, 9, 29, (2.4, 6.4), 13)):
            for j in range(n):
                r = np.random.default_rng(500 + j + t0 * 31); a = r.uniform(0, 2 * math.pi); k = (f - t0 - r.uniform(0, 1.6)) / (life * r.uniform(.7, 1.15)); far_ = r.uniform(.45, 1.1)
                if 0 <= k < 1 and (math.sin(a) >= 0) == (s_ > 0): e = 1 - .70 ** (k * life); q = R0 + (R1 - R0) * e * far_; P.append((FX + math.cos(a) * q, FY + 2 + math.sin(a) * q * K - rise * r.uniform(.2, 1) * k ** 1.2 - 2 * e, r.uniform(*rr) * (.65 + .45 * e) * clamp(1.6 - k * 1.2) ** .5, clamp(1.28 - .85 * k)))
        items.append((lo, lambda P=P, s_=s_: puffs(st.back if s_ < 0 else st.front, P, w=f / 14, seed=41 + s_)))
    depth(items)
    if f < 5:                                                         # the lance breaks open at the point of contact, 14 px above the ground
        L = (15, 24, 25, 18, 9)[f]; up = (3, 3, 2, 1, 1)[f]; o = (2, 5, 9, 14, 18)[f]
        for i, (a, l) in enumerate(((-2.75, .9), (-2.1, .72), (-1.35, 1.0), (-.62, .80), (-.08, .95), (.55, .62), (2.5, .66))): needle3(st.impact, FX + math.cos(a) * (o + L * l), FY - 14 + math.sin(a) * (o + L * l) * .85, a, L * l, (3.0, 3.4, 3.0, 2.2, 1.6)[f] * (.7 + .3 * l), seed=50 + i, up=up, tail=.6, tip=.2, sides=4, lines=0, pitch=-.3)
    C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 46, COLD, (.5, .6, .56, .48, .42, .36, .30, .26, .22, .26, .22, .18, .14, .10, .06, .03, 0, 0, 0, 0)[f])
    stay(st, f - NI, rel=BREAK + 3 - NI)


def stay(st, T, rel=None, stop=None, k=1.0):
    """cold mist over the patch"""
    P = []
    for i, age, life, r in cyc(T, NF, 4, (13, 18), 66, rel, stop):
        u = age / life; a = r.uniform(0, 6.28); q = r.uniform(3, 17); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K; sg = 1 if i % 2 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7
        for j in range(3): P.append((x + 7 * u * sg + (j - 1) * 5 * (.6 + .5 * u), y - 10 * u ** 1.3 - (0, 2.2, 0)[j] - j * u * sg, (2.8, 4.4, 3.2)[j] * r.uniform(.9, 1.15) * e, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.front, P, w=T / NF, seed=45)


def residue(st, f, gone=0.0, loop=True):
    patch(st, 999, gone); split(st, 1, heal=clamp(gone * 1.3)); stay(st, f, stop=None if loop else 0)
    if loop:
        for i, age, life, r in cyc(f, NF, 6, 6, 68): a = r.uniform(0, 6.28); q = r.uniform(2, 19); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K; k = (0, 1, 2, 2, 1, 0)[int(age)]; st.residue.px(x - k, y, TONE[6], 2 * k + 1, 1); st.residue.px(x, y - k, TONE[6], 1, 2 * k + 1); st.residue.px(x, y, TONE[7])


# ------------------------------------------------------------------------------------------------ the hit on a wall
@lru_cache(None)
def spall(name):
    d = Dir(name); C = Chips(81); g = FY + 2; a = d.ang + math.pi; C.add(1, 5, FX, g, z=(FLY - 4, FLY + 6), ang=(a - 1.2, a + 1.2), sp=(2, 5.5), up=(0, 5), size=(1.15, 1.9), g=1.9, spread=3).add(6, 4, FX, g, z=(FLY - 8, FLY + 6), ang=(a - 1.4, a + 1.4), sp=(.4, 2), up=(-1, 1), size=(1.15, 1.8), g=1.9, spread=6)
    return C, Sparks(82).add(0, 16, FX, FY - FLY, ang=(a - 1.3, a + 1.3), speed=(4, 11), life=(3, 6), g=.5, drag=.86, spread=2).add(6, 6, FX, FY - FLY, speed=(1, 4), life=(4, 6), g=.7, drag=.9, spread=8)


PETAL = [(.10, 19, 4), (.82, 13, 6), (1.35, 18, 5), (2.05, 12, 7), (2.62, 18, 4), (3.30, 14, 6), (3.92, 20, 7), (4.55, 15, 5), (5.08, 21, 8), (5.72, 14, 6)]      # direction on the wall, length, when it lets go


def impact_wall(st, d, f):
    """the lance splinters flat on a wall: a hard flower of ice sticks there for a moment, cracks, and petal after petal falls straight down"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; lay = st.impact; C, S_ = spall(d.name); x, y = FX, FY - FLY; grow = (.55, 1.12, 1.04, 1.0)[min(f, 3)]; up = (3, 2, 1)[f] if f < 3 else 0
    X, Y = (_gx - x) / sx, _gy - y; T = wavp(64, _gx / 4, _gy / 3 - f * .5, 128, 160) + .8 * wavp(65, _gx / 2.2, _gy / 1.8 - f * .5, 224, 256)
    if f < 11:                                                        # frost breath on the wall: spreads, then runs down
        k = f / 11; q = np.hypot(X / (12 + 16 * k ** .5), (Y - 12 * k ** 2) / (10 + 13 * k ** .5)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.0 - .75 * k) * np.clip(q * 3 - .2, .25, 1), T, .50)
    for i in np.argsort([-l for a, l, t in PETAL]):
        a, L, t0 = PETAL[i]; L = L * grow; k = f - t0; dy = .9 * k * k + .6 * k if k > 0 else 0; ca, sa = math.cos(a), math.sin(a); u = X * ca + (Y - dy) * sa; v = -X * sa + (Y - dy) * ca; w = 3.1 * np.minimum(1, np.maximum(u, 0) / (L * .34)) ** .8 * np.clip((L - u) / (L * .66), 0, 1) ** .9 * (1 if sx > .6 else 1.35)
        if sa * L * .5 + dy > FLY + 3: continue                       # down on the ground: broken
        m = (np.abs(v) < w) & (u > (3 if k > 0 else 0)) & (u < L); m &= ~((np.abs(u - L * (.45 + .1 * (i % 3)) - v * .5) < .6) & (k >= -2))
        if not m.any(): continue
        n1 = 4.1 + 2.3 * (-.5 * -sa * -1 + -.8 * ca * -1); n2 = 4.1 + 2.3 * (-.5 * sa * -1 + .8 * ca * -1); lay.put(cv2.dilate(m.astype(np.uint8), ICE.CROSS).astype(bool) & ~m, INK)
        for side, n_ in ((v < 0, n1), (v >= 0, n2)): lay.put(m & side, TONE[int(clamp(round(n_) + up, 1, 7))])
        lay.put(m & (np.abs(v) < .55) & (u > L * .2), TONE[7 if n1 + n2 > 6 else 6])
    if f < 7: q = np.hypot(X, Y); lay.put(q < (5, 5, 4.4, 4, 3.6, 3, 2.2)[f], TONE[7 if f < 3 else 6]); lay.put((q < 2.6) & (X + Y > .5) & (f > 3), TONE[4])
    C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 34, COLD, (.4, .46, .38, .3, .24, .18, .14, .1, .06, .03, 0, 0, 0, 0)[f])


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'): st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy); (charge if phase == 'charge' else release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'): st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(25); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY); (arrow if phase == 'arrow' else arrow_start)(st, d, f)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); impact_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, 0 if phase == 'residue' else (f + 1) / NE_, phase == 'residue')
    if d.name in FRONT and phase in ('release', 'arrow_start', 'arrow'): front_clip(st, d, phase, f)
    return st


FRONT = ('S', 'SE', 'SW')                                              # the bow is held in front of her body (GUIDE_WEAPONS)


def front_clip(st, d, phase, f):
    """facing the viewer: every pixel of the release, the trail, the spray and the light is cut 6 px round her whole outline, feet included (E_bow's eb_zone),
    where she stands in this frame of the moving part; and the trail shows only once the head of the arrow is past her boot line"""
    from E_bow import eb_zone, eb_shift, eb_cut
    m, boot = eb_zone(d.name)
    if phase == 'release': eb_cut(st, m); return
    q = 8 + STEP * (f if phase == 'arrow_start' else NL); sx, sy = round(-q * d.dx), round(-q * d.dy); eb_cut(st, eb_shift(m, sx, sy))
    if phase == 'arrow_start':
        tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; hy = FY - FLY + round((ty - along * d.dy) * k) + Fly(d).at(25)[1]
        if hy <= boot + sy: st.trail.cut(np.ones((H, W), bool))


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'crystals_burst'), (BREAK, 'crystals_break'), (NI - 4, 'crystals_down')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}.get(phase, [])
    m = {'events': ev, 'next': {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}[phase]}
    if phase == 'release': m['starts_together_with'] = 'arrow_start'
    if phase in ('arrow', 'arrow_start'): m.update(origin='projectile_center', projectile={'made_for_speed_px_per_s': SPEED, 'height_above_ground_px': FLY, 'moved_by': 'game'}, collision={'shape': 'circle', 'radius_px': 3, 'center': 'projectile_center'})
    if phase in ('arrow', 'arrow_start') and d.away: m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if phase == 'impact_wall': m.update(origin='projectile_center')
    if phase == 'impact': m['depth_relative_to'] = 'target'             # back = behind the enemy, front = before him
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_px': 30, 'radius_y_px': 19})
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500                                     # ms in the preview


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY)
    return {'len': 3000, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 450}], 'moments': [250, 550, 750, 850, 1000, 1170, 1300, 1500, 2200],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': HIT + 50 * NI, 'until': 2500, 'pos': at}, {'part': 'residue_end', 'at': 2500, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
