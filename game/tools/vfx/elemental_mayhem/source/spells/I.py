"""I - Ice. Tier 1: one slim dart of clear ice. Grains of frost fall into her hand and grow into the dart, she throws it, two threads of frost hang in the air behind it;
where it bites one tall shard of ice is thrown up, leaning the way the dart flew, snow rolls off its foot, then it snaps into blocks and leaves a flower of frost.
The game moves the dart (260 px/s, up to 150 px, 10 px above the ground). Also the home of the flying-ice kit that II uses: Way, lance, trail, wake, Flower."""
from dirs import *
from sim import rotm, Sparks, tidyq, _gx, _gy
from III import TONE, INK, MIST, GRAIN_, COLD, SHEET, fog, Blade, Chips, needle3, puffs, shoot
from III_bow import Fly, dust

ID, NAME, TIER = 'I', 'Ice', 1
NA, NG, N, NI, NF, NE_ = 9, 4, 12, 16, 16, 10                          # frames: launch, fly_start, fly (loop), impact, frost (loop), frost_end
PH = {'launch': (NA, 50, False), 'fly_start': (NG, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'frost': (NF, 60, True, 'any'), 'frost_end': (NE_, 60, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'caster_feet', 'body': 'cast_hold'}}
SPEED, RANGE, FLY, DELAY = 260., 150, 10, 50                            # px/s, px, px above the ground, ms after the cast at which the game lets it start at her feet
STEP = SPEED * .05                                                    # px per frame
def go(d): return 5 if d.away else 4                                  # launch frame at which the game takes over. Up the screen her hand already is at the height of the flight line: there the dart needs one picture more, or it would stand in the air (and look like a hat)
def ahead(d, delay=DELAY): return SPEED * (go(d) * 50 - delay) / 1000     # 39 (52) px in front of her feet: where it is at that moment
LEN, WID = 34, 5.0                                                     # the dart: length, half width


# ================================================================================================ THE FLYING-ICE KIT
class Way:
    """a direction on the screen that is not one of the eight: the cast d, turned by da radians (+ = to her right). Same geometry as Dir, so solid ice is drawn at its true angle"""
    def __init__(s, d, da=0.0):
        s.ang = d.ang + da; s.dx, s.dy = math.cos(s.ang), math.sin(s.ang); gx, gy = s.dx, s.dy / K; n = math.hypot(gx, gy); s.ax, s.ay = -gy / n, gx / n * K; s.name = d.name; s.away, s.near = d.away, d.near
    def P(s, u, v=0., z=0.): return FX + s.dx * u + s.ax * v, FY + s.dy * u + s.ay * v - z


def lance(lay, w, x, y, L, wd, roll=0.0, nose=.5, glare=None, up=0, seed=47, tail=.30, tip=.17, sides=5):
    """a long cut crystal, pointed at both ends, its middle (nose = .5) at x, y. glare 0..1 = a light that runs along it"""
    F = Fly(w); v = F.at(1); c = v[0] + .6 * v[1]; c = c if abs(c) > .25 else math.copysign(.25, c or 1); m = x + .6 * y; gl = None if glare is None else m + c * L * (glare * 1.3 - .65)
    F.needle(lay, x, y, (L * nose, 0, 0), (1, 0, 0), L, wd, seed=seed, roll=roll, tail=tail, tip=tip, sides=sides, lines=0, glare=gl, gw=1.5, up=up)


def ribbon_mask(S, M, c, w, on): return (np.abs(M - c) < w) & on


def threads(lay, S, M, age, w0=1.35, part=1.6, seed=3, phase=0.0, on=True, lit=1, k=2 * math.pi / 52):
    """two threads of frost that hang in the air: they part, thin out and tear. S = place in the world along the way (px), M = across, age = frames since the ice was there"""
    tear = wavp(seed, S / 5.2, M * 0 + 3, 30, 8); out = []
    for sg in (-1, 1):
        c = sg * (part + .62 * np.clip(age, 0, 9)) + (.5 + .26 * np.clip(age, 0, 9)) * np.sin(S * k + sg * 1.1 + phase); w = w0 * np.clip(1.08 - .13 * age, 0, 1) * (1 + .45 * np.sin(S * k * 2 + sg)) - .9 * np.clip(age - 2.2, 0, 1) * (tear > .35) * np.clip(age / 5, 0, 1)
        m = on & (age >= 0) & (np.abs(M - c) < w); out.append((m, sg))
    for m, sg in out: lay.put(m & (age >= 4.2), TONE[3])
    for m, sg in out: lay.put(m & (age < 4.2), TONE[4]); lay.put(m & (age < 2.6), TONE[5 if sg == lit else 4]); lay.put(m & (age < 1.5), TONE[6 if sg == lit else 5])


def trail(lay, w, x, y, f, N, TL=56, k=1.0, seed=51, back=0.0, crumbs=7):
    """what a lance leaves in the air, drawn in the frame of the lance: the world runs back by STEP px per frame. back = px from its middle to where the frost begins"""
    X, Y = _gx - x, _gy - y; S = -(X * w.dx + Y * w.dy); M = X * -w.dy + Y * w.dx; run = STEP * N; W_ = STEP * f - S                        # W_ = place in the world
    age = (S - back) / STEP; on = (S > back) & (S < TL) & (np.abs(M) < 18); lit = 1 if -.5 * -w.dy - .8 * w.dx > 0 else -1; q = np.clip((S - back) / (TL - back), 0, 1)
    rise = 3.0 * q ** 1.5; G = np.where(on, np.clip(1 - ((X + w.dx * S) ** 2 + (Y + w.dy * S + rise) ** 2) / ((2.3 + 4.2 * q) * k) ** 2, 0, 1) * np.minimum(1, (S - back) / 12 + .1) * (1.02 - .66 * q), 0)
    dust(lay, G, wavp(seed + 7, W_ / 6, M / 2.4 + 3, int(run / 6), 32) + .8 * wavp(seed + 8, W_ / 3, M / 1.7, int(run / 3), 32), .64, least=6)
    threads(lay, W_, M, age, 1.35 * k, 1.5 * k, seed, 0.0, on, lit, 2 * math.pi * 3 / run)
    for i, a, life, r in cyc(f, N, crumbs, (3.5, 5.5), seed + 44):      # splinters that come off and fall
        u = a / life; z = r.uniform(.2, 1.6) * a - .62 * a * a; p = Fly(w).at(0, r.uniform(-1, 1) * (2 + .7 * a)); bx, by = x - w.dx * (back * .6 + STEP * a * .9) + p[0], min(y + p[1] - z, y + p[1] + FLY); b = r.uniform(0, 6.28) + a * r.choice((-.7, .7)); l = r.uniform(1.2, 2.2) * k * (1 if u < .7 else .6); c, s = math.cos(b) * l, math.sin(b) * l * .8
        lay.line([(bx - c, by - s + 1), (bx + c, by + s + 1)], TONE[3], 1); lay.line([(bx - c, by - s), (bx + c, by + s)], TONE[7] if i % 3 else TONE[5], 1)


def shadow(st, w, x, y, L, wd, k=1.0):
    """the shadow of a lance: a long leaf flat on the ground"""
    F = Fly(w); (a, b), (c, e) = (F.A[0], F.B[0]), (F.A[1], F.B[1]); D = a * e - b * c; X, Y = _gx - x, _gy - y; u = np.abs((X * e - Y * b) / D) / (L * .46 * k); v = np.abs((Y * a - X * c) / D) / (wd * .80 * k + .6); l = st.shadow; m = (u < 1) & (v < np.clip(1 - u ** 2.2, 0, 1)) & (l.a[..., 3] < 97); l.a[m] = (14, 9, 26, 97)


def flight(st, w, f, N, L, wd, off=(0, 0), seed=47, reach=999, TL=56, light=.24, turns=1, crumbs=7):
    """the lance on its way: everything stands still round it, the game moves it. reach = how much of the trail is there already"""
    x, y = FX + off[0], FY - FLY + off[1]; shadow(st, w, FX, FY, L, wd); st.pool(FX, FY, 13 + L * .32, COLD, light); tr = st.trail; trail(tr, w, x, y, f % N, N, TL, wd / 5.0, 51 + seed % 7, L * .34 * float(np.hypot(*Fly(w).A[:2])), crumbs)
    if reach < TL: S = -((_gx - x) * w.dx + (_gy - y) * w.dy); tr.cut(S > reach - 2 * wavp(57, (_gx * -w.dy + _gy * w.dx) / 2.5, _gy * 0 + f, 64, 16))
    g = (f % N) / N * 2 % 1 / .6; lance(st.projectile, w, x, y, L, wd, roll=.9 + turns * 2 * math.pi * (f % N) / N, glare=g if g < 1 else None, seed=seed)


def wake(lay, x0, y0, x1, y1, f, t0, n, seed=5, k=1.0, life=5.2):
    """the frost that hangs between her hand (x0, y0) and the place where the lance reached its flight line (x1, y1). It was left there from frame t0 on, n frames long; it parts, sinks and tears from the hand outwards"""
    l = math.hypot(x1 - x0, y1 - y0) + 1e-6; cx, cy = (x1 - x0) / l, (y1 - y0) / l; X, Y = _gx - x0, _gy - y0; S = X * cx + Y * cy; M = -X * cy + Y * cx; q = np.clip(S / l, 0, 1); age = f - t0 - n * q; on = (S > -1) & (S < l + 2) & (np.abs(M) < 16) & (age > -.2); lit = 1 if .5 * cy - .8 * cx > 0 else -1
    a = np.clip(age, 0, 20); G = np.where(on, np.clip(1 - (M / ((1.7 + .95 * a) * k)) ** 2, 0, 1) * np.clip(1.06 - a / life, 0, 1) * np.minimum(1, (S + 3) / 4), 0); dust(lay, G, wavp(seed + 7, S / 5 + .4, M / 2.4 - .15 * f, 32, 32) + .8 * wavp(seed + 8, S / 2.6, M / 1.7 - .3 * f, 64, 32), .52, least=6)
    threads(lay, S, M - .25 * a, age * 1.15, 1.3 * k, 1.2 * k, seed, 1.0, on & (age < life), lit, 2 * math.pi / 44)


def grains(lay, x, y, t, n=9, seed=23, far=(13, 24), a0=0.0):
    """grains of frost that fall into her hand. t = 0..1.4; they come from the front side, never across her face"""
    for i in range(n):
        r = np.random.default_rng(seed * 31 + i); b = a0 + r.uniform(-1.6, 1.6); R = r.uniform(*far); q = t - r.uniform(0, .45)
        if 0 <= q < 1: p = lambda u: (x + math.cos(b + u * .9) * (R * (1 - u) ** 1.4 + 3), y + math.sin(b + u * .9) * (R * (1 - u) ** 1.4 + 3) * .88); lay.line([p(max(0, q - .20)), p(q)], TONE[7 if i % 3 else 4], 1)


def breath(lay, x, y, aim, t, k=1.0, seed=9):
    """the cold that jumps off her hand when she throws: short needles of frost that shoot out on both sides of the throw, thin and gone after 4 frames. It never blows back at her"""
    for i, (b, v, l) in enumerate(((-.62, 1.0, 8), (.70, .92, 7), (-1.25, .66, 6), (1.30, .74, 7), (-.30, .80, 5), (1.85, .50, 4))):
        r0 = (3 + 17 * v * (1 - .50 ** t)) * k; q = l * (1.1, 1, .7, .4)[t] * k; a = aim + b; c, s = math.cos(a), math.sin(a) * .9; g = .5 * t * t; p = [(x + c * r0, y + s * r0 + g), (x + c * (r0 + q), y + s * (r0 + q) + g)]
        if t == 0 and i < 4: lay.line(p, TONE[4], 3)
        lay.line(p, (TONE[7], TONE[7 if i % 2 else 6], TONE[5 if i % 2 else 4], TONE[4])[t], 2 if t == 0 and i < 2 else 1)


class Flower:
    """a flat flower of frost on the ground round (FX, FY): crooked stems with side barbs, the gaps filled in. Grows outwards, thaws from the rim inwards"""
    def __init__(s, seed, R, arms, fill=.74):
        r = np.random.default_rng(seed); t = np.full((H, W), 999, np.float32); im = np.ones((H, W), np.uint8); ve = im.copy(); s.R = R
        def stem(u, v, a, L, t0, rank):
            n = max(3, int(L / 2)); st = L / n; b = r.uniform(-.32, .32) / n
            for i in range(n):
                u2, v2 = u + math.cos(a) * st, v + math.sin(a) * st
                for j in range(4):
                    q = j / 3; X, Y = int(round(FX + lerp(u, u2, q))), int(round(FY + lerp(v, v2, q) * K)); im[Y, X] = 0; t[Y, X] = min(t[Y, X], t0 + st * q)
                    if rank == 0 and t0 > R * .18: ve[Y, X] = 0
                u, v, a, t0 = u2, v2, a + b, t0 + st
                if rank < 2 and i % 3 == 2:
                    for sg in (-1, 1): l = L * .42 * (1 - i / n) * r.uniform(.7, 1.2) + 1.6; l > 2.6 and stem(u, v, a + sg * r.uniform(.8, 1.1), l, t0, rank + 1)
        for a, l in arms: stem(0, 0, a, R * l, 0, 0)
        ds, lab = cv2.distanceTransformWithLabels(im, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(im == 0); near = np.zeros(lab.max() + 1, np.float32); near[lab[ys, xs]] = t[ys, xs]; rho = np.hypot(_gx - FX, (_gy - FY) / K); body = rho < R * fill + R * .28 * fog(seed, 11, 2)
        T = np.where(ds < 1.8, near[lab] + ds, 999); s.T = np.where(body, np.minimum(T, rho + 2), T).astype(np.float32); s.ve = ve == 0; s.lit = rho < R * .42 + 5 * fog(seed + 1, 12, 2); s.rag = fog(seed + 2, 9, 2)

    def draw(s, lay, reach=999, gone=0.0, cols=SHEET, sheen=None):
        """reach = px it has grown, gone 0..1 = it thaws into islands, sheen 0..1 = a soft light that wanders over it once per loop"""
        on = tidyq(cv2.medianBlur((s.T < reach).astype(np.uint8), 3), 10, 10) > 0
        if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) / s.R * 17 + 5.5 * s.rag; on = on & (e > -9 + 20 * gone); on = tidyq(on.astype(np.uint8), 7, 10) > 0
        if not on.any(): return on
        e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); q = np.where(e < 1.3, 0, np.where(e < 2.6, 1, 2)); q[(q == 2) & s.lit & (e > 3.4)] = 3; q[s.ve & (q > 0)] += 1
        if sheen is not None: g = (_gx - FX) + .9 * (_gy - FY) - lerp(-s.R * 1.7, s.R * 1.7, sheen); q[(q == 2) & (np.abs(g + 2.5 * s.rag) < s.R * .20)] = 3
        if reach < s.R * 1.4: y_ = (s.T > reach - 5) & (q > 0); q[y_] = np.minimum(q[y_] + 1, 4)
        for i, c in enumerate(cols): lay.put(on & (q == i), c)
        return on


def glints(lay, f, N, n, R, seed=68, life=6):
    """small cold sparkles on the frost, one at a time here and there"""
    for i, age, l, r in cyc(f, N, n, life, seed): a = r.uniform(0, 6.28); q = R * r.uniform(.1, .72); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K; k = (0, 1, 2, 2, 1, 0)[int(age * 6 / life)]; lay.px(x - k, y, TONE[6], 2 * k + 1, 1); lay.px(x, y - k, TONE[6], 1, 2 * k + 1); lay.px(x, y, TONE[7])


def mist(st, T, N, n, R, life=(8, 12), seed=66, rel=None, stop=None, big=1.0):
    """cold breath over the frost: small banks that lift off, drift and tear"""
    P = []
    for i, age, l, r in cyc(T, N, n, life, seed, rel, stop):
        u = age / l; a = r.uniform(0, 6.28); q = R * r.uniform(.15, .7); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K; sg = 1 if i % 2 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7 * big
        for j in range(3): P.append((x + 6 * u * sg + (j - 1) * 4.4 * (.6 + .5 * u), y - 8 * u ** 1.3 - (0, 2.0, 0)[j] - j * u * sg, (2.5, 3.9, 2.9)[j] * r.uniform(.9, 1.15) * e, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.front, P, w=T / N, seed=45)


def snowburst(st, f, jobs, seed=500, w=14):
    """snow thrown out low over the ground. jobs = [(born, how many, life, R0, R1, (radius), rise, (push x, y))]; its far half goes behind the one who is hit, its near half before him -> [(ground y, function)]"""
    items = []
    for s_, lo in ((-1, FY - 8), (1, FY + 10)):
        P = []
        for t0, n, life, R0, R1, rr, rise, (px, py) in jobs:
            for j in range(n):
                r = np.random.default_rng(seed + j + t0 * 31); a = r.uniform(0, 2 * math.pi); k = (f - t0 - r.uniform(0, 1.5)) / (life * r.uniform(.7, 1.15)); far_ = r.uniform(.45, 1.1)
                if 0 <= k < 1 and (math.sin(a) >= 0) == (s_ > 0): e = 1 - .70 ** (k * life); q = R0 + (R1 - R0) * e * far_; P.append((FX + math.cos(a) * q + px * e, FY + 2 + math.sin(a) * q * K + py * e - rise * r.uniform(.2, 1) * k ** 1.2 - 2 * e, r.uniform(*rr) * (.65 + .45 * e) * clamp(1.6 - k * 1.2) ** .5, clamp(1.28 - .85 * k)))
        items.append((lo, lambda P=P, s_=s_: puffs(st.back if s_ < 0 else st.front, P, w=f / w, seed=41 + s_)))
    return items


def blades(st, B, f, n, items, crack=3, melt=4.0, glare=None):
    """crystals that shoot out of the ground, stand, crack and come apart. n = frames of the whole part: everything is gone with the last one"""
    for b in B:
        a, k = f - b.t0, f - b.t1
        if a < 0: continue
        if k >= 0 and b.frag:
            for q in b.frag:
                ld = b.landed(q); sc = clamp(1 - (k - ld) / melt) * min(1, (n - f) / 4)
                if sc > .30 and k <= ld + melt: gy, z, one = b.frag_at(q, k, sc, up=2 if k == 0 else 1 if k == 1 else 0); items.append((gy, lambda one=one, gy=gy: one(st.at(gy))))
            continue
        g = shoot(a, b.hit) if k < 0 else 1 - clamp((k + 1) / 4.0) ** 1.5; up = (3, 2, 1)[a] if a < 3 else 1 if k == -1 else 0
        if g > .06: items.append((b.y, lambda b=b, g=g, up=up, k=k, a=a: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, up, crack=clamp((k + crack + 1) / crack) if -crack <= k < 0 and b.w > 3 else None, glare=glare(b, a) if glare and 3 <= a and k < -1 else None, gw=1.1 + b.w * .16))))


# ================================================================================================ THE CAST
def hold(d, i): x, y = d.hand_at(i); q = Fly(d).at((9, 5, 3)[i]); return x + q[0], y + q[1]      # the middle of the dart while she has it in her hand: it lies before the palm, never across her face


def over(d): return FX + d.dx * ahead(d), FY + d.dy * ahead(d) - FLY            # its middle when the game takes over


def launch(st, d, f):
    """0 grains of frost fall into her raised hand, a splinter is there; 1 the dart has grown, white-cold; 2 thrown; 3 almost on its flight line; from 4 on the game has it, here only the frost in the air is left"""
    far = d.away; lay = st.cast_back if far else st.cast; pr = st.back if far else st.projectile; w = Way(d); x1, y1 = over(d); hx_, hy = d.hand
    if f < 2:
        x, y = d.hand_at(f); grains(lay, x, y, (.42, .86)[f], 10, 23, (13, 23), math.atan2(y - FY + 26, x - FX)); L, wd, up = ((15, 3.2, 3), (27, 4.4, 2))[f]; x, y = hold(d, f); lance(pr, w, x, y, L, wd, roll=.2 + .5 * f, up=up); st.pool(x, FY + d.dy * 10, (13, 20)[f], COLD, (.16, .30)[f])
    elif f < go(d):
        x0, y0 = hold(d, 2); q = ((.36, .70), (.24, .48, .74))[far][f - 2]; x, y = lerp(x0, x1, q), lerp(y0, y1, q); gx, gy = lerp(hx_, x1, q), lerp(FY + d.dy * 14, y1 + FLY, q); shadow(st, w, gx, gy, LEN, WID, .8 + .1 * f); st.pool(gx, gy, 22, COLD, .28)
        wake(st.back if far else st.trail, hx_, hy, x - w.dx * 8, y - w.dy * 8, f, 1.2, .7 * (f - 1), 5, .95); lance(pr, w, x, y, (31, 34, 34)[f - 2], (4.8, 5.0, 5.0)[f - 2], roll=.9 - 2 * math.pi * (go(d) + NG - f) / N, up=(1, 0, 0)[f - 2], glare=(.25, .6, .95)[f - 2])
    else: wake(st.back if far else st.trail, hx_, hy, x1 - w.dx * 14, y1 - w.dy * 14, f, 1.2, 2.2, 5, .95)
    if 2 <= f < 6: breath(lay, hx_, hy, w.ang, f - 2); st.pool(hx_, hy, 15, COLD, (.40, .30, .18, .08)[f - 2])


# ================================================================================================ THE HIT
ARMS = ((.38, 1.12), (1.05, .86), (1.75, 1.10), (2.60, .90), (3.42, 1.16), (4.15, .84), (4.80, 1.08), (5.75, .96))
@lru_cache(None)
def flower(): return Flower(77, 17, ARMS, .80)


BREAK = 6
@lru_cache(None)
def hero(name):
    """the one tall shard and two low ones at its foot, broken at BREAK; the loose ice"""
    d = Dir(name); r = np.random.default_rng(12); dx, dy = d.dx, d.dy; s = 1 if dx > .1 or name == 'N' else -1; lean = .40 * dx + (.34 * s if abs(dx) < .1 else 0); ox = 3 * dx + (6 * s if abs(dx) < .1 else 0)      # up and down the screen it leans aside and stands a little aside, or it would sit on the target like a hat
    B = [Blade(FX + ox, FY - 4, 43, 7.4, lean, tip=.28, seed=17, t0=0, t1=BREAK, sides=5, tilt=.30 + .16 * dy, hit=1.12).shards(4, (2.6 * dx + (1.5 * s if abs(dx) < .1 else 0), 0), r, side=2.4, g=2.6, up=(0, 3), spin=.26, floor=(-3 + 7 * dy, 5 + 7 * dy)),
         Blade(FX - 10 * s, FY + 2, 19, 4.0, lean - .46 * s, tip=.24, seed=30, t0=1, t1=BREAK + 1, sides=5, tilt=.30, dim=0, hit=1.16), Blade(FX + 11 * s, FY + 3, 14, 3.6, lean + .50 * s, tip=.26, seed=46, t0=1, t1=BREAK, sides=4, tilt=.30, hit=1.16), Blade(FX + 1 * s, FY + 6, 9, 3.0, lean + .10 * s, tip=.30, seed=52, t0=2, t1=BREAK + 2, sides=4, tilt=.30, hit=1.16)]
    a = d.ang; C = Chips(71).add(0, 5, FX, FY, z=(8, 14), ang=(a - 1.0, a + 1.0), up=(3, 6), sp=(4, 8), size=(1.15, 2.0), g=2.0, spread=3).add(BREAK, 3, FX, FY - 3, z=(10, 26), up=(1, 4), sp=(2, 5), size=(1.4, 2.3), g=2.2, spread=7)
    S_ = Sparks(72).add(0, 10, FX, FY - 12, ang=(a - 1.1, a + 1.1), speed=(5, 12), life=(3, 6), g=.5, drag=.86, spread=2).add(BREAK, 6, FX + 6 * dx, FY - 24, speed=(3, 7), life=(3, 6), g=.4, drag=.9, spread=6); return B, C, S_


def impact(st, d, f):
    B, C, S_ = hero(d.name); flower().draw(st.ground, (5, 9, 13, 17, 21, 40)[min(f, 5)]); items = snowburst(st, f, [(0, 16, 7, 4, 19, (2.0, 4.4), 4, (5 * d.dx, 4 * d.dy)), (BREAK, 14, 7, 5, 18, (2.0, 4.6), 9, (4 * d.dx, 3 * d.dy))])
    def slide(b, a): tx, ty = b.top(); q = (a - 3) / 2.2; return None if b.w < 5 or q > 1 else lerp(min(tx, b.x) - 9 + .6 * ty, max(tx, b.x) + 9 + .6 * b.y, q)
    blades(st, B, f, NI, items, glare=slide); depth(items)
    if f < 3:                                                          # the dart itself goes to splinters, and they fly on the way it came
        L, wd, up, o = ((17, 3.4, 3, 4), (17, 2.9, 2, 10), (12, 2.2, 1, 16))[f]; F = Fly(d)
        for i, (b, c, l) in enumerate(((-.62, .50, .85), (.55, .75, 1.0), (-.10, 1.15, .72), (.95, .15, .7))): v = np.array([.95, b, c]); v = v / np.linalg.norm(v); F.needle(st.impact, FX, FY - FLY, tuple(v * (o + L * l)), tuple(v), L * l, wd * (.7 + .3 * l), seed=50 + i, up=up, tail=.5, tip=.2, sides=4, lines=0)
    C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 30, COLD, (.50, .56, .50, .42, .36, .30, .32, .26, .20, .16, .12, .09, .06, .04, .02, 0)[f])


def frost(st, f, gone=0.0, loop=True):
    flower().draw(st.ground, 999, gone, sheen=(f % NF) / NF if loop else None)
    if loop: glints(st.residue, f, NF, 5, 17)


# ================================================================================================
def draw(anim, d, phase, f):
    if anim == 'area': return ia_area(d, phase, f)
    st = Stage()
    if phase == 'launch': st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand_at(min(f, 2))); x, y = over(d); st.mark('handover', x, y + FLY); launch(st, d, f)
    elif phase in ('fly', 'fly_start'):
        st.mark('projectile_ground', FX, FY); st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(LEN / 2); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('shadow_center', FX, FY)
        if phase == 'fly': flight(st, Way(d), f, N, LEN, WID)
        else: flight(st, Way(d), (f - NG) % N, N, LEN, WID, reach=15 + STEP * f)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - FLY); impact(st, d, f)
    else: st.mark('impact_center', FX, FY); frost(st, f, 0 if phase == 'frost' else (f + 1) / NE_, phase == 'frost')
    return st


HIT_NOTE = 'layer back goes behind the one who is hit, layer front before him. Without a target (after 150 px, or on a wall) play it at the last ground point of the dart'


def meta(anim, d, phase):
    if anim == 'area': return ia_meta(d, phase)
    ev = {'launch': [(0, 'anticipation'), (2, 'release'), (go(d), 'handover', {'starts_part': 'fly_start'})], 'impact': [(0, 'impact'), (0, 'damage_pulse'), (BREAK, 'crystal_breaks'), (NI - 2, 'crystal_gone')], 'frost_end': [(NE_ - 1, 'ground_clear')]}.get(phase, [])
    m = {'events': ev, 'next': {'launch': 'fly_start', 'fly_start': 'fly', 'fly': 'impact', 'impact': 'frost', 'frost': 'frost_end', 'frost_end': None}[phase]}
    if phase == 'launch': m.update(handover_px=ahead(d), handover_ms=go(d) * 50, lance_layers=['back', 'shadow'] if d.away else ['projectile', 'trail', 'shadow'], note='start fly_start at handover_ms, handover_px in front of her feet; the later frames only hold the frost that hangs in the air. If the dart hits something before that, hide lance_layers and play impact')
    if phase in ('fly', 'fly_start'):
        m.update(origin='projectile_ground', speed_px_per_s=SPEED, px_per_frame=STEP, range_px=RANGE, height_above_ground_px=FLY, collision={'shape': 'circle', 'center': 'projectile_center', 'radius_px': 5}); m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if phase == 'impact': m.update(note=HIT_NOTE)
    if phase in ('impact', 'frost', 'frost_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': 19, 'radius_y_px': 12})
    return m


HITS = 550                                                            # ms in the preview: the dart has flown 130 px


def timeline(anim, d):
    if anim == 'area': return ia_timeline(d)
    at = lambda u: (round(d.dx * u), round(d.dy * u)); t0 = go(d) * 50; u0 = ahead(d); u2 = u0 + SPEED * (HITS - t0) / 1000
    return {'len': 3000, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (500, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at(u2), 'at': 0, 'until': HITS + 350}], 'moments': [0, 50, 150, 250, 400, 600, 750, 950, 1700],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly_start', 'at': t0, 'pos': at(u0), 'vel': SPEED}, {'part': 'fly', 'at': t0 + NG * 50, 'until': HITS, 'pos': at(u0 + STEP * NG), 'vel': SPEED}, {'part': 'impact', 'at': HITS, 'pos': at(u2)}, {'part': 'frost', 'at': HITS + NI * 50, 'until': HITS + NI * 50 + NF * 60, 'pos': at(u2), 'any': True}, {'part': 'frost_end', 'at': HITS + NI * 50 + NF * 60, 'pos': at(u2), 'any': True}]}


def view(dn): dx, dy = DIRS[dn]; return round(120 - dx * 62), round(134 - dy * (70 if dy < 0 else 56))
VIEW = {'forward': ((240, 240), view)}


# ================================================================================================ AREA
# Ice round her: grains of frost fall into her one hand and become a dart; on frame 1 (50 ms) she drives it into the ground beside her. From the edge of her
# clear island a star of frost races out over the ground and covers the game's 40 px ring by 100 ms; at the tips of its arms clumps of crystals shoot up, where
# enemies would stand. They stand, crack and break into slabs that fall and melt; the star stays a while, glinting, then thaws into islands.
import WWW as _W
IA_R, IA_IN = 40, 16                                                    # the game's radius for tier 1, her clear island (true px)
IA_P = {'cast': (6, 50, False), 'burst': (16, 50, False, 'any'), 'frost': (16, 60, True, 'any'), 'frost_end': (10, 70, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': IA_P, 'kind': 'frost_star_ring', 'body': 'cast_hold'}
VIEW['area'] = ((190, 150), lambda dn: (95, 92))
IA_ARMS = ((.22, 1.10), (.98, .90), (1.62, 1.14), (2.40, .94), (3.20, 1.12), (3.92, .86), (5.30, .90), (5.95, .84))   # no arm straight behind her
IA_REACH = (30, 46, 999)                                                # how far the star has grown on burst frames 0, 1, 2+


@lru_cache(None)
def ia_star():
    """the star of frost: the flower of the dart's hit, grown to the ring, with her clear island left bare"""
    s = Flower(81, IA_R, IA_ARMS, .64); rho = np.hypot(_gx - FX, (_gy - FY) / K); s.T = np.where(rho < IA_IN + 2 * fog(83, 10, 2), 999, s.T).astype(np.float32); return s


def ia_clumps():
    """five clumps of crystals at the tips of the arms, not behind her: angle, distance, size, frame it breaks through, frame it breaks"""
    return ((.22, 40, 1.0, 1, 9), (1.62, 42, .92, 1, 10), (3.20, 40, 1.05, 2, 10), (3.92, 35, .80, 2, 11), (5.55, 37, .86, 1, 11))


@lru_cache(None)
def ia_blades():
    B = []; r = np.random.default_rng(14)
    for i, (a, q, s, t0, t1) in enumerate(ia_clumps()):
        x, y = _W.ground_pt(a, q); o = .42 * math.cos(a)                 # they lean outward
        B.append(Blade(x, y, 17 * s, 4.4 * s, o, tip=.26, seed=20 + 7 * i, t0=t0, t1=t1, sides=5, tilt=.30, hit=1.14).shards(3, (2.2 * math.cos(a), 1.4 * math.sin(a)), r, side=1.8, g=2.4, up=(0, 2), spin=.30, floor=(-2, 4)))
        for j, (dx, ln, w, dl) in enumerate(((-5.5, 10, 3.2, -.42), (5.0, 8, 2.8, .46), (1.5, 5, 2.2, .15))[:3 if s > .9 else 2]):
            B.append(Blade(x + dx * s, y + 1.5 + j, ln * s * r.uniform(.85, 1.15), w * s, o + dl, tip=.24, seed=21 + 7 * i + j, t0=t0 + (j > 0), t1=t1 + (j % 2), sides=4, tilt=.30, dim=j == 0, hit=1.16))
    return B


def ia_hit(d): return _W.ground_pt(-2.45, 36) if d.name == 'N' else _W.ground_pt(_W.HIT[d.name], _W.HITR)      # where the dart strikes the ground (facing N: beside her, on the side of her hand)


def ia_keep():
    w = np.where(_gy < FY - 46, 14, 18); return (np.abs(_gx - FX) <= w) & (_gy >= FY - 60) & (_gy <= FY + 7)


def ia_cast(st, d, f):
    """0 grains of frost fall into her raised hand and a dart grows there; 1 she drives it down beside her; 2 it strikes and bursts into snow and needles"""
    hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; x1, y1 = ia_hit(d); st.mark('release_point', x1, y1); a = math.atan2(y1 - hy_, x1 - hx_)
    if f == 0:
        grains(lay, hx_, hy_, .80, 10, 23, (12, 21), math.atan2(hy_ - FY + 26, hx_ - FX)); needle3(lay, hx_ + math.cos(a) * 9, hy_ + math.sin(a) * 9, a, 14, 2.6, seed=48, up=2, tail=.45, tip=.18, sides=4, lines=0); st.pool(hx_, hy_, 14, COLD, .22); return
    if f == 1:                                                          # on its way down: the dart and the frost it drags from her hand
        q = .58; bx, by = lerp(hx_, x1, q), lerp(hy_, y1, q); lay.line([(hx_ + math.cos(a) * 4, hy_ + math.sin(a) * 4), (bx - math.cos(a) * 7, by - math.sin(a) * 7)], TONE[5], 1)
        needle3(lay, bx + math.cos(a) * 7, by + math.sin(a) * 7, a, 15, 2.6, seed=48, up=1, tail=.45, tip=.18, sides=4, lines=0); breath(lay, hx_, hy_, a, 0, .7); st.pool(bx, by, 16, COLD, .26); return
    if f > 4: return
    g = f - 2; L2 = st.at(y1)
    if g == 0: needle3(L2, x1 + math.cos(a) * 2, y1 + 1, a, 10, 2.4, seed=48, up=1, tail=.45, tip=.18, sides=4, lines=0)
    if g < 2: breath(lay, hx_, hy_, a, g + 1, .7)
    puffs(L2, [(x1 + math.cos(2 * math.pi * j / 5 + .5) * (4 + 4 * g), y1 + math.sin(2 * math.pi * j / 5 + .5) * (4 + 4 * g) * K - 1 - g, 3.0 - .7 * g, 1.0) for j in range(5)], MIST, seed=23)
    for j in range(5): b = -math.pi / 2 + (j - 2) * .55; needle3(L2, x1 + math.cos(b) * (4 + 6 * g), y1 - 2 + math.sin(b) * (3 + 5 * g) + 2 * g * g, b, 5 - 1.2 * g, 1.3, seed=60 + j, up=1, tail=.4, tip=.16, sides=4, lines=0)
    L2.cut(ia_keep()); st.pool(x1, y1, 20, COLD, .28 - .08 * g)


def ia_puffs(st, f):
    """snow kicked up at the foot of each clump as it breaks through, and again when it breaks"""
    for i, (a, q, s, t0, t1) in enumerate(ia_clumps()):
        x, y = _W.ground_pt(a, q + 1)
        for t, n, big in ((t0, 6, 1.0), (t1, 5, .8)):
            k = (f - t) / 5
            if 0 <= k < 1:
                e = 1 - .45 ** (k * 5); P = [(x + math.cos(2 * math.pi * j / n + i) * (3 + 7 * e) * s, y + 1 + math.sin(2 * math.pi * j / n + i) * (3 + 7 * e) * s * K - 3 * e, (2.8 - 1.4 * k) * s * big, 1.0 if k < .5 else 1.6 - 1.2 * k) for j in range(n)]
                B_ = [p for p in P if p[1] < y + 1]; F_ = [p for p in P if p[1] >= y + 1]; puffs(st.at(y - 1), B_, MIST, w=f / 9, seed=30 + i); puffs(st.at(y + 2), F_, MIST, w=f / 9, seed=40 + i)


def ia_burst(st, f):
    n = IA_P['burst'][0]; ia_star().draw(st.ground, IA_REACH[min(f, 2)]); items = []; blades(st, ia_blades(), f, n, items, crack=3, melt=3.5); depth(items); ia_puffs(st, f)
    glints(st.residue, f, n, 4, IA_R)
    if f < 4: st.pool(FX, FY, (32, 44, 46, 44)[f], COLD, (.34, .40, .30, .18)[f])
    st.back.cut(ia_keep()); st.front.cut(ia_keep())


def ia_frost(st, f):
    """the star lies there: two soft lights glide over it, half a loop apart, and it glints"""
    n = IA_P['frost'][0]; S = ia_star(); on = S.draw(st.ground, 999); inner = cv2.erode(on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); g = (_gx - FX) + .9 * (_gy - FY) + 2.5 * S.rag
    for c in (f / n, f / n + .5): c = -72 + 144 * (c % 1); st.ground.put(inner & (np.abs(g - c) < 5), SHEET[3]); st.ground.put(inner & (np.abs(g - c) < 1.6) & S.lit, SHEET[4])
    glints(st.residue, f, n, 5, IA_R, life=6)


def ia_area(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + IA_R, FY)
    if phase == 'cast': ia_cast(st, d, f)
    elif phase == 'burst': ia_burst(st, f)
    elif phase == 'frost': ia_frost(st, f)
    else: ia_star().draw(st.ground, 999, .26 + f / (IA_P['frost_end'][0] - 1) * .58)
    return st


def ia_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': IA_R, 'radius_y_px': round(IA_R * K)}
    ev = {'cast': [(0, 'anticipation'), (1, 'release')], 'burst': [(0, 'first_contact'), (0, 'damage_pulse'), (1, 'full_reach'), (1, 'crystals_grow'), (9, 'crystals_break')], 'frost': [], 'frost_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'frost', 'frost': 'frost_end', 'frost_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': IA_IN}
    if phase == 'cast': m.update(kiana_animation='cast_area', start_together_with_next=['burst at frame 1 (50 ms)'], release_point_offset=[round(a - b) for a, b in zip(ia_hit(d), (FX, FY))])
    if phase == 'burst': m.update(note='starts on cast frame 1 (50 ms); the star of frost covers 30 px at once and the whole 40 px ring on frame 1 (the game hits the ring at 60 ms); five clumps of crystals stand at the tips of its arms and break on frames 9-11', frost_reach_px_per_frame=[30, 40])
    return m


def ia_timeline(d):
    t0 = 50; t1 = t0 + IA_P['burst'][0] * 50; t2 = t1 + IA_P['frost'][0] * 60
    return {'len': t2 + IA_P['frost_end'][0] * 70 + 160, 'moments': [0, 50, 100, 150, 250, 450, 650, t1 + 300, t2 + 300], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'frost', 'at': t1, 'until': t2}, {'part': 'frost_end', 'at': t2}]}
