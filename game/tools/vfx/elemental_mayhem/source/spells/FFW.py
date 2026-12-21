"""FFW - Hot Steam (the game: steam vents). Tier 3 spray, 138 px, 1.20 s. The pressure of fire and water in one palm: a white-hot heart swells in her hand inside a collar of hissing steam,
then a roaring stream leaves it: three strands of white fire wound round each other, and all along them the water boils off into fat billows that are dragged along, yellow and orange inside, salmon, white on top.
Out of the ground under the stream vents burst open: the sand cracks red, a column of fire shoots up through the steam and blows a crown of billows into the air.
When it stops, the fire burns out from her hand forward, the steam climbs, cools and tears; the ground stays dark and damp, its cracks smoulder and breathe little curls of steam.
From the original: the white-hot lance in the middle of the lane, the peach and white billows boiling off both edges, the fire columns that burst up through it, the dark cracked ground that stays.
Every billow and every flame is a thing in the room (along, aside, up), drawn through one depth test, so each view is its own composition.
Game timing (element_caster.gd, Spray): wind-up 330 ms, 1.20 s of spray, a blast of radius 40 at the far end on every second pulse (330, 730, 1130 ms). Here the big vents burst at 400, 800, 1200 ms, near the far end."""
from fire8 import *
import FW
from WWW import drop, flat, isl
from W import CROSS

ID, NAME, TIER = 'FFW', 'Hot Steam', 3
N, GO, NS, NR, NE_, NI = 16, 5, 14, 16, 16, 9                          # one loop = .80 s; the stream leaves her hand at frame 5 of the start (250 ms; the game: wind-up 330 ms); start .70 s
PH = {'start': (NS, 50, False), 'sustain': (N, 50, True), 'end': (NE_, 50, False), 'interrupt': (NI, 50, False), 'residue': (NR, 80, True), 'residue_end': (10, 80, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH, REL = 138., GO - NS                                             # px; loop time of the release
P_ = lambda *c: [hx(x) for x in c]
INF = P_('#7c1530', '#c71c1c', '#ee4a1c', '#ff8a26', '#ffb63e', '#ffdf78', '#fff6cc', '#ffffff')      # superheated: crimson rim, straight into white
COOL, HOT, CORE = FW.COOL, FW.HOT, FW.CORE
SHADE = P_('#5a5482', '#827ea8', '#aeabcb', '#d6d6e8', '#f0f1f8', '#ffffff')      # the steam: white, cool grey-violet in the shade
LIT = P_('#9e3a2a', '#d4622e', '#f2944a', '#fcbf7c', '#ffe2bc', '#fff8ec')        # the steam where the fire inside and below lights it: orange
RIMZ = (hx('#7c1530'), hx('#7a2c2a'), hx('#4d4775'))                             # outlines round hot, lit and cool steam
SH = (.42, .80, 1.14)                                                  # heat steps: lit, hot, white-hot
CRACK = P_('#3a0f1e', '#7c1530', '#c71c1c', '#ff7a26', '#ffd36a')         # a crack: dark lip, red, orange, yellow
GLOW = (255, 128, 44)
OUT = (34, 80, 118, 138)                                               # how far the stream has come, frames after the release
U0, ZH, ZE, UE = 13., 26., 15., 126.                                   # the stream: leaves the palm (px along, height), runs down to this height at its end UE


# ================================================================================================ STATE
def state(phase, f):
    """T = loop time, out = how far the stream has come, s0 = burnt out from the hand (0..1), hot = heat of the stream, cool = how cold the steam turns"""
    if phase == 'start':
        g = f - GO; return dict(T=f - NS, g=g, out=OUT[min(g, 3)] if g >= 0 else 0., s0=0., hot=1. if g >= 0 else 0., rel=REL, stop=None, cool=0., hurry=1., left=None, tear=0.)
    if phase == 'sustain': return dict(T=f, g=99, out=REACH, s0=0., hot=1., rel=None, stop=None, cool=0., hurry=1., left=None, tear=0.)
    if phase == 'end': return dict(T=f, g=99, out=REACH, s0=(.14, .32, .52, .72, .90, 1.1)[f] if f < 6 else 2., hot=(1, .96, .9, .82, .7, .5)[f] if f < 6 else 0., rel=None, stop=0, cool=.06 * f, hurry=1.0, left=f - NE_, tear=clamp((f - 1) / 12) ** .9)
    return dict(T=f, g=99, out=REACH, s0=(.30, .66, 1.1)[f] if f < 3 else 2., hot=(.9, .7, .4)[f] if f < 3 else 0., rel=None, stop=0, cool=.13 * f, hurry=2.0, left=f - NI, tear=clamp((f - 1) / 5) ** .9)


def zl(u): q = np.clip((u - U0) / (UE - U0), 0, 1); return ZH + 4.5 * np.sin(np.pi * q) ** 1.5 - (ZH - ZE) * q ** 1.25      # height of the stream at u


def lw(u): return 2.4 + 11.5 * np.clip((u - U0) / 113, 0, 1) ** .85              # its half width


def axis(d, s, q):
    """screen points of the stream's axis at q (0 palm .. 1 end): thrown in a flat arc, it runs low over the ground; near her it leaves the palm outward, round her, and curves into the cast line"""
    L = U0 + (UE - U0) * min(1., s['out'] / REACH); u = U0 + (L - U0) * q; z = zl(U0 + (UE - U0) * q); x, y = d.P(u, 0, z); ox, oy = ffw_off(d, u); return x + ox, y + oy, u, z


def near_of(d, u, z, v=0.): return .55 * (d.P(u, v)[1] - FY) + .10 * z


def nsplat(x, y, z):
    """like splat, but keeps the nearest value: the depth of a sheet given as points"""
    x, y, z = np.broadcast_arrays(x, y, z); i = np.round(x).astype(int).ravel(); j = np.round(y).astype(int).ravel(); k = (i >= 0) & (i < W) & (j >= 0) & (j < H)
    G = np.full(W * H, -1e4, np.float32); np.maximum.at(G, j[k] * W + i[k], z.ravel()[k]); return cv2.dilate(G.reshape(H, W), np.ones((3, 3), np.uint8))


# ================================================================================================ HER: nothing of the spell lies on her, apart from her palm (9 px round it)
FFW_BODY = {'N': ((6, -1), (-8, -1), (-15, -15), (-12, -40), (-8, -45), (1, -45), (4, -43), (15, -21), (8, -2)),
        'NE': ((25, -33), (25, -30), (15, -6), (7, 0), (-5, -2), (-13, -11), (-11, -30), (-5, -45), (-1, -46)),
        'E': ((20, -27), (5, 0), (1, 0), (-13, -8), (-17, -13), (-16, -30), (-4, -45), (8, -41)),
        'SE': ((7, -41), (15, -25), (13, -6), (8, -1), (-7, 1), (-17, -7), (-24, -15), (-16, -34), (-6, -45), (1, -45)),
        'S': ((7, 0), (-10, -1), (-13, -13), (-7, -39), (-3, -46), (0, -46), (12, -26), (13, -13)),
        'SW': ((7, 1), (-8, -1), (-13, -6), (-15, -25), (-7, -41), (-1, -45), (6, -45), (16, -34), (24, -15), (17, -7)),
        'W': ((17, -13), (13, -8), (1, -1), (-7, 0), (-20, -27), (-9, -41), (-6, -43), (4, -45), (16, -30)),
        'NW': ((13, -11), (5, -2), (-7, 0), (-15, -6), (-25, -30), (-25, -33), (1, -46), (5, -45), (11, -30))}      # her outline in each facing (hull of cast_hold, idle, cast_forward), px from her feet
FFW_ROUTE = {'S': (70, ((15, -21), (16, -7), (13, 8), (7, 24))), 'SE': (48, ((19, -21), (24, -13), (29, -3))), 'E': (30, ()), 'NE': (44, ((27, -38), (30, -47))), 'N': (40, ((-10, -49), (-8, -57))),
         'SW': (48, ((-19, -21), (-24, -13), (-29, -3))), 'W': (30, ()), 'NW': (44, ((-27, -38), (-30, -47)))}      # the stream's way out of her palm: joins the cast line at u, through these points (px from her feet): out to her open side, round her
FFW_BD, FFW_RT = {}, {}


def ffw_gap(d, x, y):
    """px from (x, y) to her outline, 0 on her"""
    if d.name not in FFW_BD: m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32([(FX + a, FY + b) for a, b in FFW_BODY[d.name]])], 1); FFW_BD[d.name] = cv2.distanceTransform(1 - m, cv2.DIST_L2, 3)
    return FFW_BD[d.name][np.clip(np.round(y).astype(int), 0, H - 1), np.clip(np.round(x).astype(int), 0, W - 1)]


def ffw_fitR(d, x, y, R, hand=None):
    """the largest radius <= R that keeps a round thing off her: wholly inside 9 px of her palm, or clear of her"""
    hx_, hy_ = hand or d.hand; return min(R, max(float(ffw_gap(d, x, y)) - 3, 7.5 - math.hypot(x - hx_, y - hy_)))      # room for the outline


def ffw_fitL(d, x, y, b, l, w):
    """how long a tongue from (x, y) toward b may grow without touching her"""
    for k in np.arange(0, l + 1.5, 1.5):
        X, Y = x + math.cos(b) * k, y + math.sin(b) * k
        if float(ffw_gap(d, X, Y)) < w * .5 + 2.5 and math.hypot(X - d.hand[0], Y - d.hand[1]) > 9 - w * .5: return k * .85
    return l


def ffw_lit(st, d, x, y, r, col, k):
    """a pool of light on the ground that stops short of her"""
    r = min(r, (float(ffw_gap(d, x, y)) - 2) / .8)
    if r >= 4: st.pool(x, y, r, col, k)


def ffw_route(d):
    if d.name not in FFW_RT:
        uj, wp = FFW_ROUTE[d.name]; P0 = [d.hand] + [(FX + a, FY + b) for a, b in wp] + [d.P(uj, 0, float(zl(uj)))]; nx_ = d.P(uj + 8, 0, float(zl(uj + 8)))
        pts = np.array([(2 * P0[0][0] - P0[1][0], 2 * P0[0][1] - P0[1][1])] + P0 + [nx_], np.float32); t = np.linspace(0, 1, 40, endpoint=False, dtype=np.float32)[:, None]; seg = []
        for i in range(1, len(pts) - 2):
            p0, p1, p2, p3 = pts[i - 1:i + 3]; seg.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        c = np.concatenate(seg + [pts[-2][None]]); a = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))]); FFW_RT[d.name] = (c, a / a[-1], uj)
    return FFW_RT[d.name]


def ffw_off(d, u):
    """how far the stream is moved off the straight cast line at u (screen px): it leaves her palm outward, runs round her and curves into the line"""
    c, a, uj = ffw_route(d); u = np.asarray(u, np.float32); t = np.clip((u - U0) / (uj - U0), 0, 1); ub = U0 + t * (uj - U0); bx, by = d.P(ub, 0, zl(ub)); k = t < 1
    return (np.interp(t, a, c[:, 0]) - bx) * k, (np.interp(t, a, c[:, 1]) - by) * k


# ================================================================================================ STEAM
class Billows(FW.Cloud):
    """FW's billows with one more ramp: where the fire is still inside they glow yellow-white"""
    def paint(s, lay, m, warm=0.):
        """white tops lit by the sky, grey-violet shade, and where the fire is inside or below: orange, yellow, white-hot"""
        if not m.any(): return
        g = lambda a, k: cv2.GaussianBlur(np.where(m, a, 0).astype(np.float32), (0, 0), k) / (cv2.GaussianBlur(m.astype(np.float32), (0, 0), k) + 1e-3)
        nx, ny, nz = g(s.nx, .8), g(s.ny, .8), g(s.nz, .8); nr = np.where(m, s.near, 0); ao = np.clip((nr - g(nr, 3.5)) * .045, -.30, .16); L = -.46 * nx - .74 * ny + .10 * (nz - .6) + 1.2 * ao + .010 * np.clip(g(s.z, 2) - 34, -12, 22); t = np.clip(.56 + .60 * L, .03, .999); h = g(s.h, 2.0) + warm - .55 * L + .10 * wavp(81, _gx / 13, _gy / 11, 64, 64)
        c, a, b = m & (h > SH[2]), m & (h > SH[1]), m & (h > SH[0]); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIMZ[2]); o = cv2.dilate(b.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o & ~cv2.dilate((m & ~b).astype(np.uint8), CROSS).astype(bool), RIMZ[1]); lay.put(cv2.dilate(a.astype(np.uint8), CROSS).astype(bool) & ~m, RIMZ[0])
        flat(lay, m, t, SHADE, .6, 9, keep=m & ~b); flat(lay, m, np.clip(t + .12, 0, .999), LIT, .6, 9, keep=b & ~a); flat(lay, m, np.clip(t + .10, 0, .999), HOT, .6, 9, keep=a & ~c); flat(lay, m, np.clip(t + .16, 0, .999), CORE[2:], .6, 16, keep=c)

    def lump(s, x, y, R, near, heat, z, a, i, tear=0.):
        """a billow with three to five smaller heads rolling over it. tear 0..1: the heads drift apart and rise, the body shrinks: it tears into wisps"""
        s.add(x, y - 6 * tear, R * (1 - .62 * tear), R * (.94 - .70 * tear), near, heat, z); n = 5 if R > 8 else 3
        for j in range(n):
            e = a + j * 2 * math.pi / n + .5 * math.sin(i + j * 2.4); q = (.50, .64, .42, .56, .36)[(i + j) % 5] * (1 - .35 * tear); o = .72 * (1 + .55 * tear); up = 7 * tear * (.6 + .4 * math.sin(j * 1.9 + i))
            s.add(x + math.cos(e) * R * o, y + math.sin(e) * R * .66 * (1 + .6 * tear) - up, R * q, R * q * (1.02 - .38 * tear), near + 1.5 * math.sin(e), heat + .10 * math.sin(e), z - math.sin(e) * R * .5 + up)


SIDE = {'S': 30, 'SE': 24, 'SW': 24, 'N': 20}                           # toward the viewer the billows start farther out, so she stays free


def billows(d, s, C, st):
    """the steam that boils off both edges of the stream and is dragged along: born at the strands, it rolls outward, grows, is carried forward, climbs and cools.
    On the side that faces the viewer it rolls low under the stream, on the far side it climbs behind it: the white-hot strands stay in sight"""
    sc = min(1., s['out'] / REACH); s_ = SIDE.get(d.name, 18)
    for i, age, life, r in cyc(s['T'], N, 56, (10, 14), 47, s['rel'], s['stop']):
        if s['stop'] is not None: age = age + (s['hurry'] - 1) * max(0, s['T'])
        k = age / life
        if k >= 1: continue
        big = (1.0, .62, .84, .50, 1.18, .74)[i % 6]; e = eout(k, 2.2); u0 = s_ + (102 - s_ * .6) * r.uniform(0, 1) ** .8; u = U0 + (u0 + 34 * e - U0) * sc; side = 1 if i % 2 else -1; R = (3.0 + (5.8 + .090 * u) * big) * min(1, (k + .08) / .45) ** .7; fade = clamp((k - .62) / .38); R *= 1 - .75 * fade ** 1.4
        v = side * (lw(u) * .8 + R * .50 + (2.5 + .13 * u) * e * r.uniform(.6, 1.1)); fs = d.ay * side; zs = float(zl(u)); far = max(0., u - 96) * .30 * k
        if fs > .25: R *= .92; z = max(R * .62, zs - .30 * float(lw(u)) - R * .72 - 2) + 3 * k + far * .5              # the near side rolls low, under the white core
        elif fs < -.25: z = zs + 2 + 25 * k ** 1.35 + far * (1 - .7 * s['tear'])                              # the far side climbs behind
        else: z = zs - 3 + 19 * k ** 1.3 + far
        heat = 1.42 - 1.36 * k ** .7 - s['cool'] * (1 - .3 * r.uniform()) - .0015 * u; ox, oy = ffw_off(d, u); x, y = d.P(u, v, z); gx, gy = d.P(u, v); x, y, gx, gy = x + float(ox), y + float(oy), gx + float(ox), gy + float(oy)
        if R < 1.5 or (k > .74 and R < 6 * (1 - s['tear'])): continue
        tr = max(min(1., s['tear'] * (1.2 + .6 * k)), .8 * clamp((k - .70) / .30)); ph = r.uniform(0, 6.28); R = min(R * (1 + .25 * fade), (float(ffw_gap(d, x, y - s['tear'] * 4)) - 2 - 7 * tr) / 1.6)      # it never rolls over her
        if R < 1.5: continue
        C.lump(x, y - s['tear'] * 4, R, near_of(d, u, z, v), heat, z, ph + side * 2.2 * k, i, tr)
        if R > 4 and math.hypot(gx - FX, (gy - FY) / K) > 24: st.shade(gx, gy + 1, R * 1.0, R * .50)


def palm_steam(d, C, T, k):
    """steam that bursts out round her palm where the stream leaves it: small hot billows thrown aside"""
    x, y = d.hand; a = math.atan2(d.dy, d.dx)
    for j in range(5):
        ph = (T / N * 3 + j * .37) % 1; e = a + (1 if j % 2 else -1) * (1.25 + .35 * math.sin(j * 2.1)); q = (2.5 + 9 * ph) * k; R = (2.2 + 2.6 * ph) * (1 - ph ** 3) * k
        if R < 1.2: continue
        X, Y = x + math.cos(e) * q + d.dx * 4 * ph, y + math.sin(e) * q * .8 - 5 * ph * ph; R = ffw_fitR(d, X, Y, R)
        if R < 1.2: continue
        C.add(X, Y, R, R * .92, near_of(d, U0 + 2, ZH) + 2 + 2 * math.sin(e), 1.15 - .9 * ph, ZH)


# ================================================================================================ THE STREAM OF FIRE
def lance(d, s):
    """the roaring stream: a white-hot core that twists round itself, white inside, yellow, orange, a crimson skin; it leaves the palm narrow, widens, wobbles,
    frays at the edges and tears into tongues at its end; tongues peel off both sides and run along with it. -> heat field, depth field"""
    w = (s['T'] % N) / N; n = 150; q = np.linspace(s['s0'], 1, n, dtype=np.float32); x, y, u, z = axis(d, s, q); L = float(u[-1] - u[0]) + 1
    dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; nx, ny = (-dy / l)[:, None], (dx / l)[:, None]; Q = q[:, None]; c = np.linspace(-1, 1, 41, dtype=np.float32)[None]
    qa = np.linspace(0, 1, 300, dtype=np.float32); xa, ya = axis(d, s, qa)[:2]; al = np.interp(q, qa, np.concatenate([[0], np.cumsum(np.hypot(np.diff(xa), np.diff(ya)))]))[:, None]; bd = ffw_gap(d, x, y)[:, None]      # px along from her palm, px from her
    side = abs(d.dx) > .5; wide = (18 if side else 15) * (.45 + .55 * min(1., s['out'] / REACH)); half = np.minimum(2.4 + wide * Q ** .85, np.minimum(np.maximum(1., (bd - 2.5) / 1.3), 1. + al / 18 + np.maximum(0, al - 18) * .6))      # a thin white-hot thread for the first 18 px; it widens only clear of her
    wob = (1 + 2.6 * Q) * np.sin(2 * math.pi * (Q * 2.2 - w * 3)) * np.minimum(1, Q * 5) * np.clip((bd - half * 1.3 - 2) / 4, 0, 1)
    edge = 1 + .30 * wavp(8, c * .7 + 9, Q * 6 - w * 4, 32, 4) * np.minimum(1, Q * 3)
    twist = .55 * np.sin(2 * math.pi * (Q * 3.4 - w * 4) + c * 2.8) * np.minimum(1, Q * 4) * min(1., (L - 20) / 80)
    h = (1.90 - .40 * Q) * (1 - .90 * np.abs(c) ** 2.0) + twist * (1 - np.abs(c) ** 3) * 1.05 + .70 * np.minimum(1, Q * 2) * min(1., (L - 10) / 70) * wavp(9, c * 2.2, Q * 5 - w * 4, 32, 4) - 1.7 * np.clip((Q - .80) / .20 + .45 * wavp(10, c * 1.3, w * 2, 32, 2), 0, 1) ** 1.2 * (np.abs(c) ** 1.5 + .40)
    if s['s0'] > 0: h = h - 2.2 * np.clip(1 - (Q - s['s0']) / .12 + .4 * wavp(11, c * 2, Q * 4, 32, 32), 0, 1)
    h = h - 1.5 * np.clip((np.abs(c) - .58) / .42, 0, 1) ** 1.3 * (.55 + .65 * wavp(12, c * 1.6 + 3, Q * 13 - w * 8, 32, 8)) * np.minimum(1, Q * 4)      # the edges tear into flames
    h = np.clip(h * s['hot'] ** .4, 0, 2); o = c * half * edge + wob; Xs, Ys = x[:, None] + nx * o, y[:, None] + ny * o; G = splat(Xs, Ys, h)
    Z = nsplat(Xs, Ys, np.broadcast_to(near_of(d, u, z)[:, None] + 2, Xs.shape)); T_ = []
    for i in range(7):                                                 # tongues that peel off the stream on both sides and run along with it
        r = (w * 2 + i / 7) % 1; sd = 1 if i % 2 else -1; e = math.sin(math.pi * r) ** .6; qq = s['s0'] + (1 - s['s0']) * (.10 + .82 * r); j = min(n - 1, int((qq - s['s0']) / max(1e-3, 1 - s['s0']) * (n - 1))); a = math.atan2(dy[j], dx[j])
        b = a + sd * .60; b = b + .30 * math.atan2(math.sin(-math.pi / 2 - b), math.cos(-math.pi / 2 - b)); o_ = sd * float(half[j, 0]) * .8
        X, Y = x[j] + nx[j, 0] * o_, y[j] + ny[j, 0] * o_; wd = (6 + 4.5 * r) * e; ln = ffw_fitL(d, X, Y, b, (12 + 16 * r) * e * min(1, L / 50) * s['hot'], wd)
        if ln >= 4: T_.append((X, Y, b, ln, min(wd, .6 * ln), -sd * .7, i * 1.1, 1.35, 0, .10))
    if s['s0'] < .85:
        j = n - 8; a = math.atan2(dy[j], dx[j])
        for i, (b, ln, wd) in enumerate(((-.50, 20, 9), (.05, 27, 11), (.58, 19, 8.5), (-.20, 14, 7))):
            b = a + b; b = b + .40 * math.atan2(math.sin(-math.pi / 2 - b), math.cos(-math.pi / 2 - b)); l2 = ffw_fitL(d, x[j], y[j], b, ln * min(1, L / 70) * (.85 + .15 * math.sin(2 * math.pi * w * 2 + i * 1.7)) * s['hot'], wd)
            if l2 >= 4: T_.append((x[j], y[j], b, l2, min(wd, .6 * l2), (.5, -.3, -.5, .4)[i], i * 2.1, 1.40, 0, .14))
    F = licks8(s['T'] % N, N, T_, 80, .32, .20, .55); G = np.maximum(G, F); Z = np.maximum(Z, np.where(F > .05, cv2.dilate(Z, np.ones((25, 25), np.uint8)), -1e4))
    return G, Z


FLARE = ((50, -9, .55, .85), (66, 8, .25, 1.0), (82, -6, .80, .95), (98, 10, .40, 1.1), (112, -11, .10, 1.0), (124, 4, .65, .90), (58, 1, .92, .75))


def flares(d, s):
    """fire licking up through the billows: tongues that rise off the stream, flare and sink twice a loop; orange inside, red, a dark red skin. -> [(heat, depth)]"""
    w = (s['T'] % N) / N; out = []
    for i, (u, v, ph, g) in enumerate(FLARE):
        if s['out'] < u + 6 or s['s0'] * UE > u - 10 or s['hot'] <= 0: continue
        e = math.sin(math.pi * ((w * 2 + ph) % 1)) ** 1.2
        if e < .30: continue
        z = float(zl(u)) + (.55 * float(lw(u)) if abs(d.dx) > .5 else 2); x, y = d.P(u, v * .35, z); fx_, fy_ = ffw_off(d, u); x, y = x + float(fx_), y + float(fy_); sd = 1 if i % 2 else -1; lean = .30 * d.dx + .12 * sd; e = (e - .3) / .7; L = []
        for k_, (o3, an, l_, wm, bn) in enumerate(((0, 0, 16 + 20 * g, 12, .35), (4, .50, 10 + 12 * g, 8, -.35), (-4, -.45, 8 + 9 * g, 7, .3))):
            X, b = x + o3 * sd, -math.pi / 2 + lean + an * sd; wd = min(wm * g, .40 * l_ * e); ln = ffw_fitL(d, X, y + 1, b, l_ * e * s['hot'], wd)
            if ln >= 4: L.append((X, y + 1, b, ln, min(wd, .45 * ln), bn * sd, i * 1.3 + k_ * 2, (.95 - .08 * k_) + .25 * e, 0, .16))
        if not L: continue
        G = licks8(s['T'] % N, N, L, 120 + i, .34, .16, .60); out.append((G, np.where(G > .05, near_of(d, u, float(zl(u))) - 1 + 2 * math.sin(i * 2.3), -1e4).astype(np.float32)))          # behind the white core, among the billows
    return out


def palms(st, d, T, k=1.):
    """white-hot fire that burns on her casting hand: this is where the stream comes from"""
    if k <= .05: return
    lay = st.cast_back if d.away else st.cast; a = math.atan2(d.dy, d.dx); x, y = d.hand; back = a + math.pi; w = (T % N) / N
    L = [(x + math.cos(a) * 2, y + math.sin(a) * 2, back + b + (-.35 if abs(d.dx) > .5 and b == 0 else 0) * np.sign(d.dx or 1) * -1, l * min(k, 1.), wd * k, c, p, 1.95, 0, .1) for b, l, wd, c, p in ((-1.0, 5.5, 4.5, -.5, 0), (0, 6.5, 6, 0, 2), (1.0, 5.5, 4.5, .5, 4))]      # short: all of it stays on her palm
    burn(lay, np.maximum(licks8(T % N, N, L, 5), 2.0 * knot(x + math.cos(a), y + math.sin(a), 3.6 * k, 2 * math.pi * w * 2) / 1.95), INF, speck=3); st.pool(x, y, 9, (255, 150, 60), .34 * k)


def knot(x, y, R, ph, k=1.):
    """the pressure in her palm: a white heart, a crawling skin of flame round it. ph = turn (radians)"""
    if R < 1.2: return np.zeros((H, W), np.float32)
    th = np.arctan2(_gy - y, _gx - x); D = np.hypot(_gx - x, (_gy - y) * 1.05) / (1 + .10 * np.sin(3 * th - ph) + .07 * np.sin(5 * th + 2 * ph)); return np.clip(1.95 - D / R * 1.1, 0, 2) * (D < R * 1.6) * k


# ================================================================================================ THE VENTS
# loop frame it bursts, place (along, aside), size. Two big ones near the far end 400 ms apart (as the game's blasts), two small ones between them, nearer
VENTS = ((2, 118, 12, 1.0), (6, 66, -9, .50), (10, 130, -13, .86), (14, 92, 10, .40))
BURN = 11


def arrive(u): return REL + next((g for g, o in enumerate(OUT) if o >= u - 10), len(OUT))


def vents(s):
    """-> [(number, frames since it burst)] for every vent that is alive or about to burst (-3..-1)"""
    out = []
    for i, (t0, u, v, g) in enumerate(VENTS):
        b = (s['T'] - t0) % N
        if b >= BURN: b -= N
        if b < -3: continue
        b0 = s['T'] - b
        if s['stop'] is not None and b0 >= s['stop']: continue
        if s['rel'] is not None and (b0 < arrive(u) or s['out'] < u - 10): continue        # the stream must be there first
        out.append((i, b))
    return out


def ventfire(d, i, b, T):
    """a column of fire shooting up out of the ground through the steam: white root, tongues that wave, tear off the ground and die. -> heat, depth"""
    t0, u, v, g = VENTS[i]; x, y = d.P(u, v); Hm = 94 * g
    if b < 0: return None
    h = Hm * (.72, 1.02, 1.08, 1.02, .94, .84, .72, .58, .44, .30, .18)[b]; root = .55 * clamp((b - 5) / 5) ** 1.2; th = 1 - .62 * clamp((b - 3) / 7); hot = (2.0, 1.95, 1.85, 1.7, 1.55, 1.4, 1.25, 1.1, .95, .8, .7)[b]; lean = .10 * d.dx
    L = [(x, y + 1, -math.pi / 2 + lean, h, (22 * g + 5) * th, .10, i * 1.7, hot, root, .10), (x - 6 * g, y, -math.pi / 2 - .32 + lean, h * .66, (14 * g + 3) * th, .26, i * 1.7 + 2, hot * .95, root, .13), (x + 6.5 * g, y + 1, -math.pi / 2 + .36 + lean, h * .76, (14 * g + 3) * th, -.24, i * 1.7 + 4, hot * .95, root, .13)] + ([(x - 10 * g, y + 2, -math.pi / 2 - .70 + lean, h * .42, (10 * g + 2) * th, .4, i * 1.7 + 1, hot * .85, 0, .14), (x + 10 * g, y + 2, -math.pi / 2 + .72 + lean, h * .38, (10 * g + 2) * th, -.4, i * 1.7 + 3, hot * .85, 0, .14)] if b < 6 else [])
    G = licks8(T % N, N, L, 90 + i, .30 + .05 * max(0, b - 4), .18, .62)
    if b < 3: rb = (14 * g + 6) * (1.0, 1.30, 1.15)[b]; G = np.maximum(G, (2.0 - .40 * b) * np.clip(1.25 - np.hypot(_gx - x, (_gy - y + 6 * g) * 1.4) / rb - .30 * wavp(95, _gx / 4, _gy / 4, 32, 32), 0, 1))      # the burst at the ground
    nr = .55 * (y - FY) + .10 * np.clip(y - _gy, 0, 99) + 12; return G, np.where(G > .05, nr, -1e4).astype(np.float32)


def ventsteam(d, C, i, b):
    """the collar of steam the burst throws out along the ground, and the crown of billows over the column"""
    t0, u, v, g = VENTS[i]; x, y = d.P(u, v)
    if 0 <= b < 7:
        for j in range(7):
            a = j * 2 * math.pi / 7 + i; r = (7 + 7.5 * b ** .8) * g; R = (3.6 + 1.8 * b) * g * (1 - clamp((b - 4) / 3)) * (.8 + .3 * math.sin(j * 2.3 + i)); X, Y = x + math.cos(a) * r, y + math.sin(a) * r * K; z = R * .7 + b * .8
            if R > 1.3: C.add(X, Y - z, R, R * .9, .55 * (Y - FY) + .1 * z + 2 * math.sin(a), 1.1 - .14 * b, z)
    if 1 <= b < BURN:
        c = b - 1
        for j, (ox, oz, rr) in enumerate(((0, 0, 1.0), (-7, -5, .66), (8, -3, .74), (3, 7, .52))):
            R = (7 + 2.2 * c) * rr * g * (1 - clamp((c - 3.5) / 5.5) ** 1.1); z = 94 * g * (.62 - .025 * max(0, c - 3)) + (5 + 1.5 * c) * g + oz * g; X = x + ox * g * (1 + .25 * c) + 1.5 * d.dx * c
            if R > 1.6: C.lump(X, y - z, R * (1 + .04 * c), .55 * (y - FY) + .1 * z + 3, 1.15 - .17 * c, z, j + b * .4, i * 4 + j, clamp((c - 4) / 5))


def cracks(st, d, i, op, heat, a=1.):
    """the ground splits round a vent: short crooked cracks, glowing from inside. op 0..1 = how far they are open"""
    t0, u, v, g = VENTS[i]; x, y = d.P(u, v); r = np.random.default_rng(30 + i); lay = st.ground
    if op <= 0 or a <= .02: return
    lay.alpha = .42 * a; lay.disc(x, y, (8 + 4 * g) * op, (8 + 4 * g) * op * K, (26, 12, 24)); lay.alpha = a
    nb = 5 if g > .7 else 4
    for j in range(nb):
        e = (j + r.uniform(-.3, .3)) / nb * 6.283; l = (11 + 10 * g) * r.uniform(.6, 1.05); P = jag(r, (x + math.cos(e) * 3, y + math.sin(e) * 3 * K), (x + math.cos(e) * l, y + math.sin(e) * l * K), 3, 2.4); P = P[:max(2, int(round(len(P) * op)))]
        taper(lay, P, 3 if g > .7 else 2, 1, CRACK[0])
        if heat > .1: taper(lay, P[:max(2, len(P) - 1)], 1, 1, CRACK[1 if heat < .4 else 2 if heat < .7 else 3])
        if heat > .75: lay.line(P[:2], CRACK[4], 1)
    if heat > .45: lay.alpha = 1.; lay.disc(x, y, 3 + 2 * g, (3 + 2 * g) * K, CRACK[0]); lay.disc(x, y, 1.5 + 1.5 * g, (1.5 + 1.5 * g) * K, CRACK[3 if heat > .7 else 2])
    lay.alpha = 1.


def rest(i, T, dry=0.):
    """heat left in the cracks after the spray, breathing slowly (residue loop time T)"""
    return max(0., (.30 + .06 * math.sin(2 * math.pi * T / NR + i * 1.7)) * (1 - dry * 1.6))


# ================================================================================================ THE GROUND
def damp(st, d, out, dry=0.):
    """the lane where the steam lies: dark and damp, with a darker heart; it never comes nearer than 24 px to her"""
    u, v = d.field(); n = .8 * wavp(86, u / 15 + 9, v / 13 + 9) + .5 * wavp(87, u / 8, v / 8); e = (6 + .30 * np.clip(u, 0, 140)) - np.abs(v) + 4 * n; e = np.minimum(e, np.minimum(u - 24, out + 4 - u) + 5 * n)
    e = np.where(np.hypot(_gx - FX, (_gy - FY) / K) < 26, -9, e); m = isl(cv2.medianBlur((e > 8 * dry).astype(np.uint8), 5).astype(bool), 24); h = isl(cv2.medianBlur((e > 7 + 10 * dry).astype(np.uint8), 5).astype(bool), 16) & m
    l = st.ground; l.alpha = .22 * (1 - .75 * dry); l.put(m & ~h, hx('#2a1a3c')); l.alpha = .38 * (1 - .7 * dry); l.put(h, hx('#2a1a3c')); l.alpha = 1.


def sparks(d, s):
    """hot drops and embers thrown out of the steam and the vents"""
    out, wet = [], []
    for i, age, life, r in cyc(s['T'], N, 16, (6, 10), 31, s['rel'], s['stop']):
        k = age / life; a = r.uniform(-.55, .55); u0 = r.uniform(30, 125); v0 = r.uniform(5, 11); R = u0 + v0 * .5 * age; z = 20 + r.uniform(1, 5) * age - .38 * age * age
        if z < 0 or u0 > s['out'] - 6: continue
        x, y = d.P(R, R * math.tan(a) * .45, z); ox, oy = ffw_off(d, R); x, y = x + float(ox), y + float(oy); vx, vy = d.dx * 3 + d.ax * math.tan(a) * 2, d.dy * 3 + d.ay * math.tan(a) * 2 - (r.uniform(1, 5) - .76 * age)
        (out if i % 3 else wet).append((x, y, vx, vy, k, 2 if i % 4 == 0 else 1))
    for i, b in vents(s):
        if b < 0: continue
        t0, u, v, g = VENTS[i]; x, y = d.P(u, v); R_ = np.random.default_rng(i * 7 + 3)
        for j in range(int(9 * g)):
            a, sp, b0 = R_.uniform(-2.9, -.25), R_.uniform(3, 7), R_.uniform(0, 2); t = b - b0
            if 0 <= t < 6: out.append((x + math.cos(a) * sp * t * 1.4, y - 10 * g + math.sin(a) * sp * t + .7 * t * t, math.cos(a) * sp, math.sin(a) * sp + 1.4 * t, t / 6, 2 if j % 3 == 0 else 1))
    keep = lambda e: min(float(ffw_gap(d, e[0], e[1])), float(ffw_gap(d, e[0] - e[2], e[1] - e[3]))) >= 3      # none flies over her
    return [e for e in out if keep(e)], [e for e in wet if keep(e)]


def glow(st, d, s):
    k = s['hot'] * (.94 + .06 * math.sin(2 * math.pi * s['T'] / 4))
    if k > 0:
        for u, r, a in ((30, 26, .30), (62, 38, .30), (98, 46, .30), (126, 40, .22)):
            if s['out'] > u - 10 and s['s0'] * UE < u: gx, gy = d.P(u); ox, oy = ffw_off(d, u); ffw_lit(st, d, gx + float(ox), gy + float(oy), r * (.6 + .4 * min(1, s['out'] / REACH)), GLOW, a * k)
    for i, b in vents(s):
        t0, u, v, g = VENTS[i]; q = (.25, .45, .70, .95, .85, .70, .56, .44, .34, .26, .20, .15, .1, .06)[b + 3]; ffw_lit(st, d, *d.P(u, v), (18 + 22 * g) * (.6 + .4 * q), (255, 140, 50), .55 * q * g)


def embers_glow(st, d, T, dry=0.):
    for i, (t0, u, v, g) in enumerate(VENTS):
        k = max(0, .16 + .04 * math.sin(2 * math.pi * T / NR + i * 1.7)) * (1 - dry * 1.6)
        if k > .02: st.pool(*d.P(u, v), 14 + 6 * g, (255, 100, 40), k)


# ================================================================================================ FRAMES
def gather(st, d, f):
    """frames 0-4: drops and sparks are pulled into her palm; a white heart swells there in a collar of steam that turns round it and hisses"""
    lay = st.cast_back if d.away else st.cast; x, y = d.hand_at(f); R_ = np.random.default_rng(23); out = math.atan2(y - FY + 24, x - FX)
    for i in range(14):
        a, r0, o = out + R_.uniform(-.85, .85), R_.uniform(14, 28), R_.uniform(-1.6, 2.8); t = (f - o) / 2.4            # they come in from her open side
        if 0 <= t < 1:
            q = r0 * (1 - t) ** 1.2 + 5; e = a + (.5 if i % 2 else -.4) * t; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85; vx, vy = -math.cos(e) * 4, -math.sin(e) * 4
            if min(float(ffw_gap(d, X, Y)), float(ffw_gap(d, X - vx, Y - vy))) < 3 and math.hypot(X - x, Y - y) > 6: continue
            if i % 2: drop(lay, X, Y, (1.3, 1.8)[i % 4 // 2], vx, vy)
            else: lay.line([(X - vx, Y - vy), (X, Y)], INF[4], 1); lay.px(X, Y, INF[6], 2)
    small = .75 if d.near else 1.; g = (.40, .62, .82, .96, 1.08)[f] * small; C = Billows()
    for j in range(6):
        e = j * 1.047 + f * .8 + .4 * math.sin(j * 2.2); q = (4.0 + 1.4 * (j % 3)) * g; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .8 - 1
        R = ffw_fitR(d, X, Y, (2.8 + .9 * (j * 2 % 3)) * g, (x, y))
        if R > 1.2: C.add(X, Y, R, R * .93, math.sin(e) * 2, .75 + .35 * math.sin(e), 30)
    if f >= 3:                                                         # the pressure hisses out in small jets
        for j, e in enumerate((-.75, .75)):
            e = e + out + .25 * math.sin(f * 2.1 + j)                  # out to her open side
            for q in range(4):
                X, Y = x + math.cos(e) * (6 + 2.6 * q) * g, y + math.sin(e) * (6 + 2.6 * q) * .8 * g - q; R = ffw_fitR(d, X, Y, (2.2 - .3 * q) * g, (x, y))
                if R > 1.: C.add(X, Y, R, R * .9, 3, .6, 30)
    m = C.mask(5); C.paint(lay, m); burn(lay, knot(x, y, (1.4, 2.3, 3.3, 4.2, 5.0)[f] * small, f * 1.3), INF, speck=3); st.pool(x, y, 9, GLOW, .14 + .06 * f)


def stream(st, d, s, phase, f):
    lay = st.back if d.away else st.front; T = s['T']; C = Billows()
    if s['out'] > 20: damp(st, d, s['out'])
    V = vents(s); seen = dict(V)
    for i in range(len(VENTS)):
        t0, u, v, g = VENTS[i]; op = clamp((s['out'] - u + 8) / 18)
        if op <= 0: continue
        b = seen.get(i); heat = 0. if s['left'] is None else rest(i, s['left'])
        if b is not None: heat = max(heat, (.5, .7, .9, 1, 1, .95, .85, .75, .65, .55, .48, .40, .34, .28)[b + 3])
        cracks(st, d, i, op, heat)
    if s['left'] is not None: embers_glow(st, d, s['left'], 0)
    billows(d, s, C, st)
    if s['hot'] > 0 and s['s0'] < .15: palm_steam(d, C, T, s['hot'] * (1 - s['s0'] / .15))
    for i, b in V: ventsteam(d, C, i, b)
    items = []
    if s['hot'] > 0 and s['s0'] < 1:
        items.append(lance(d, s))
    if s['hot'] > 0 and s['s0'] < .1: palms(st, d, T, (1.3, 1.12)[s['g']] if s['g'] < 2 else s['hot'] * (1 - s['s0'] * 8))
    items += flares(d, s)
    for i, b in V:
        q = ventfire(d, i, b, T)
        if q is not None: items.append(q)
    m = C.mask(40); tmp = Lay(); C.paint(tmp, m); on = tmp.on(); Zc = np.where(on, cv2.dilate(np.where(m, C.near, -1e4).astype(np.float32), np.ones((3, 3), np.uint8)), -1e4)
    best = np.where(on, Zc, -1e9).astype(np.float32); lay.a[on] = tmp.a[on]
    for G, Z in items:
        t2 = Lay(); burn(t2, G, INF, speck=8); o2 = t2.on(); Zf = np.where(Z > -9e3, Z, cv2.dilate(Z, np.ones((5, 5), np.uint8))); k = o2 & (Zf + 1.0 > best); k = isl(k, 10) | (k & ~isl(o2, 10)); lay.a[k] = t2.a[k]; best[k] = np.maximum(best[k], Zf[k])
    glow(st, d, s); E, Wt = sparks(d, s); embers(st.debris, E, (INF[7], INF[6], INF[5], INF[4]))


def wisps(st, d, T, n_, stop=None, g=1.):
    """little curls of steam that rise from the damp ground and the cracks: a thin wavy ribbon of mist, thick at its foot; it lets go of the ground, rises, leans and thins out"""
    lay = st.back if d.away else st.front; lay.alpha = .80
    for i, age, life, r in cyc(T, n_, 6, (12, 15), 55, None, stop):
        k = age / life
        if i < len(VENTS): u, v = VENTS[i][1] + 2, VENTS[i][2]
        else: u, v = (48 + (i * .618 % 1) * 70, ((i * .382 + .25) % 1 - .5) * 26)
        x, y = d.P(u, v); sg = 1 if i % 2 else -1; b = (1.0, .8, 1.15)[i % 3] * g * math.sin(math.pi * min(1, (k + .05) ** .85)) ** .7
        t0 = clamp(k * .9 - .15); t1 = clamp(.35 + .9 * k ** .6)
        if b < .25 or t1 - t0 < .12 or float(ffw_gap(d, x, y - 8)) < 6: continue
        P = [(x + sg * (3 * math.sin(2 * math.pi * t * 1.1 + k * 4 + i)) * (.5 + t) + sg * 6 * k * t, y - (2 + 24 * t) * (.8 + .5 * k) - 6 * k) for t in np.linspace(t0, t1, 7)]
        w0 = max(1, round(4.2 * b * (1 - t0))); taper(lay, P, w0, 1, COOL[3]); taper(lay, [(px - .6, py - .8) for px, py in P[:-1]], max(1, w0 - 2), 1, COOL[5])
    lay.alpha = 1.


def residue(st, d, T, dry=0.):
    damp(st, d, REACH, dry)
    for i in range(len(VENTS)): cracks(st, d, i, 1, rest(i, T, dry), 1 - dry ** 1.5)
    embers_glow(st, d, T, dry)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *(d.hand_at(f) if phase == 'start' else d.hand)); st.mark('max_reach', *d.P(REACH))
    if phase == 'residue': residue(st, d, f); wisps(st, d, f, NR); return st
    if phase == 'residue_end': k = ((f + .6) / 10) ** 1.2; residue(st, d, f, k); wisps(st, d, f * 1.4, NR, 0, 1 - .07 * f); return st
    if phase == 'start' and f < GO: gather(st, d, f); return st
    s = state(phase, f); stream(st, d, s, phase, f)
    if s['left'] is not None:
        n = NE_ if phase == 'end' else NI; a = 8 if phase == 'end' else 4
        if f > a: wisps(st, d, f - n, NR, None, clamp((f - a) / (n - 2 - a)))
    return st


def draw(anim, d, phase, f): return ffwa_draw(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return ffwa_meta(d, phase)
    vb = [(t0, 'vent_burst', {'size': 'big' if g > .7 else 'small', 'along_px': u}) for t0, u, v, g in VENTS]
    ev = {'start': [(0, 'anticipation'), (GO, 'release'), (GO + 1, 'first_contact'), (GO + 3, 'full_reach'), (GO + 3, 'vent_burst', {'size': 'big', 'along_px': 130}), (GO + 7, 'vent_burst', {'size': 'small', 'along_px': 92})],
          'sustain': [(0, 'damage_pulse'), (4, 'damage_pulse'), (8, 'damage_pulse'), (12, 'damage_pulse')] + vb,
          'end': [(0, 'emission_stops'), (5, 'fire_out'), (14, 'steam_gone')], 'interrupt': [(0, 'emission_stops'), (2, 'fire_out'), (8, 'steam_gone')], 'residue': [], 'residue_end': [(9, 'ground_clear')]}[phase]
    return {'events': sorted(ev, key=lambda e: e[0]), 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': 40, 'angle_degrees': 32}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase],
            'note': 'big vents burst 400 ms apart near the far end (start frame 8, sustain frames 2 and 10), as the game blasts radius 40 at the end of the spray every second pulse'}


VIEW = {'forward': ((300, 300), lambda dn: (round(150 - DIRS[dn][0] * 86), round(178 - DIRS[dn][1] * 80)))}


def timeline(anim, d):
    if anim == 'area': return ffwa_timeline(d)
    return {'len': 3900, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1550, 'idle')], 'moments': [100, 200, 300, 400, 500, 650, 800, 1200, 1700, 2100, 2700],
            'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 700, 'until': 1500}, {'part': 'end', 'at': 1500}, {'part': 'residue', 'at': 2300, 'until': 3060}, {'part': 'residue_end', 'at': 3060}]}


# ================================================================================================ AREA (tier 3): at the thrust a gout of fire wrapped in steam leaves her hand and strikes the ground 40 px out;
# from there a low wave of fire-lit steam rolls round her both ways and closes behind her. Then it rises into one continuous rolling wall of steam, fire at its foot, taller behind her and
# low in front, that rolls out over the game's rings (52 px at 360 ms, 78 at 510, 104 at 660) and stops just past the edge; there it tears into seven rising columns that thin out.
# The steam is FW's area steam. It leaves one broad soft scorched band and lava cracks (from 42 px out) that cool and fade.
ffwa_R = 104
ffwa_GAME = (210, 360, 510, 660)                                      # the game's hits: 26, 52, 78, 104 px
ffwa_HITS = (255, 360, 510, 660)                                      # when each ring bursts here: the first is the fire from her hand striking the ground, 40 px out
ffwa_SWEEP = 90                                                       # ms the first ring takes to run round her both ways from where it struck
ffwa_RINGS = ((40, 12, 3.4, 6, 21, 2.5, 6, .55), (52, 24, 4.2, 9, 22, 3.5, 9, .70), (78, 38, 5.0, 12, 23, 5.0, 12, .85), (104, 56, 6.0, 15, 24, 6.5, 15, 1.0))      # radius, tallest tower, tower width, towers, seed, tear, rolls, life
ffwa_GT, ffwa_ST = 300, 222                                           # ground and steam start this long after the cast
ffwa_GMS = [50] * 20 + [80] * 14
ffwa_SMS = [50] * 26 + [80] * 6
ffwa_PH = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'ground': (len(ffwa_GMS), ffwa_GMS, False, 'any'), 'steam': (len(ffwa_SMS), ffwa_SMS, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': ffwa_PH, 'kind': 'rolling_wall', 'body': 'cast_hold'}
VIEW['area'] = ((300, 300), lambda dn: (150, 214))
ffwa_SCORCH = hx('#3b2030')
ffwa_WT, ffwa_TEAR = 345, 680                                         # the first ring has closed round her: the wall rises and rolls out; it has reached the edge: it tears
ffwa_COLS = ((-1.95, 1.0, .9), (-1.2, .8, 1.1), (-.45, .95, 1.0), (.35, .8, .85), (1.25, .75, .8), (2.2, .9, 1.0), (2.95, .85, .95))      # the columns it tears into: angle, height, width


def ffwa_wr(t):
    """radius of the wall (ground px) t ms after the cast: it passes the game's rings (52 px at 360 ms, 78 at 510, 104 at 660), slows and stops just past the edge"""
    if t <= 660: return max(41., 26 + (t - 210) * 26 / 150)
    return 104 + 9 * (1 - math.exp(-(t - 660) / 110))


def ffwa_hp(a):
    """how tall the wall stands at angle a (0 east, pi/2 toward the viewer): 28-40 px behind her, low in front of her, never even"""
    sn = math.sin(a); back = max(0., -sn); front = max(0., sn)
    return (17 + 19 * back ** .8 - 6 * front) * (1 + .16 * math.sin(5 * a + 1.3) + .10 * math.sin(11 * a + .4))


def ffwa_gap(a):
    """0 in the few places where the wall tears open, 1 elsewhere"""
    g = math.sin(3 * a + 1.1) + .6 * math.sin(7 * a + 2.3) + .35 * math.sin(13 * a + .7); return clamp((g + 1.45) / .5)


def ffwa_hold(a, tear):
    """how much of the wall at angle a is a column (1) or torn off (0)"""
    return max(math.exp(-((((a - c) + math.pi) % (2 * math.pi) - math.pi) / (.24 * ws)) ** 2) for c, _, ws in ffwa_COLS)


def ffwa_rad(R, b): return R - 5 + 5 * eout(clamp((b + .5) / 2.5), 2) + .5 * max(0., b)      # where ring R stands, b frames (50 ms) after its hit: it races a little past the mark


def ffwa_cast(d, f):
    """0-3: sparks are pulled into her raised palm, a white-hot knot swells there in a collar of steam; 4: she thrusts it down, it bursts: sparks and embers fly out and down; 5-6 they fall, the steam thins"""
    st = Stage(); st.mark('caster_feet', FX, FY); x, y = FW.fwa_hand(d, f); st.mark('emission', x, y); lay = st.cast_back if d.name == 'N' else st.cast; t0, t1 = FW.fwa_CT[f], FW.fwa_CT[f + 1]
    M6 = FW.fwa_keep(d.name, t0, t1, 6); D, Hm, Tm = (np.zeros((H, W), np.float32) for _ in range(3))
    if f <= 3:
        rg = np.random.default_rng(23); tx, ty = FW.fwa_hand(d, 3); out = math.atan2(ty - FY + 24, tx - FX)
        for i in range(12):
            a, r0, o = out + rg.uniform(-1.5, 1.5), rg.uniform(13, 25), rg.uniform(-1.6, 1.4); t = (f - o) / 2.4
            if not 0 <= t < 1: continue
            q = r0 * (1 - t) ** 1.2 + 4; e = a + (.8 if i % 2 else -.6) * t; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85
            if M6[int(round(Y)), int(round(X))] and math.hypot(X - x, Y - y) > 8: continue
            lay.line([(X + math.cos(e) * 3, Y + math.sin(e) * 3), (X, Y)], INF[3 if i % 2 else 4], 1); lay.px(X, Y, INF[6], 2)
        g = (.55, .75, .95, 1.05)[f]
        for j in range(5): e = j * 1.257 + f * .9 + .5; q = 5.2 * g; FW.fwa_add(D, Hm, x + math.cos(e) * q, y + math.sin(e) * q * .7 - 2, 2.3 * g, 2.1 * g, .9, 1.0)
        FW.fwa_vapour(lay, FW.fwa_tear(D, f, .2), Hm); burn(lay, knot(x, y - 1, (2.0, 2.8, 3.6, 4.4)[f], f * 1.3), INF, speck=3); st.pool(x, y, 8 + f, GLOW, .07 + .025 * f, 1)
    else:
        k = f - 4; X0, Y0 = ffwa_p0(d.name); sd = 1 if X0 >= FX else -1; cx_, cy_ = X0 + sd * 5, y - 3; F = np.zeros((H, W), np.float32)
        P = lambda q: ((1 - q) ** 2 * x + 2 * q * (1 - q) * cx_ + q * q * X0, (1 - q) ** 2 * y + 2 * q * (1 - q) * cy_ + q * q * Y0)
        for q in np.linspace((0., .45, .82)[k], 1, 40):              # the gout of fire: out of her hand to the side and down onto the ground
            X, Y = P(q); FW.fwa_add(F, Hm, X, Y, 1.0 + .9 * q, 1.0 + .9 * q, 1., 1.)
            if q > .3: FW.fwa_add(D, Hm, X - sd * 1.5, Y - 2.5 - 2 * k, 2.0 + 1.2 * q + .8 * k, 1.8 + q + .8 * k, .30 + .3 * k, 1.0 - .25 * k, 0., Tm, .3 * k)      # a sheath of steam round it
        for j in range(5): e = j * 1.257 + .4; FW.fwa_add(D, Hm, X0 + math.cos(e) * (3 + 3.5 * k), Y0 - 3 - 4 * k + math.sin(e) * 2, 2.8 + k, 2.6 + k, .9 - .2 * k, 1.05 - .2 * k, 0., Tm, .25 * k)
        FW.fwa_vapour(lay, FW.fwa_tear(D, f, .3 + .15 * k, .05 * k), Hm, Tm=Tm); fl = np.clip(F * .6, 0, 1.35) * (1 - .2 * k) * (.80 + .28 * wavp(121, _gx / 4 + f * 1.7, _gy / 4, 112, 112)); burn(lay, np.where(fl > .09, fl, 0).astype(np.float32), INF, speck=3)
        rg = np.random.default_rng(31)
        for j in range(12):                                            # where it strikes: sparks and embers fly up and out
            b = rg.uniform(0, 2 * math.pi); v = rg.uniform(2.5, 5.0); vz = rg.uniform(2.5, 5.0); t = k + .6; z = vz * t - 1.1 * t * t; X, Y = X0 + math.cos(b) * v * t, Y0 + math.sin(b) * v * t * K - z
            if z > 0 and 3 < X < W - 4 and 3 < Y < H - 4: vx, vy = math.cos(b) * v * .5, (math.sin(b) * v * K - (vz - 2.2 * t)) * .5; lay.line([(X - vx, Y - vy), (X, Y)], INF[(4, 3, 2)[k]], 1); lay.px(X, Y, INF[(6, 5, 4)[k]], 2)
        st.pool(X0, Y0, 18, GLOW, (.30, .18, .08)[k], 1); st.pool(x, y, (10, 6, 4)[k], GLOW, (.10, .05, .02)[k], 1)
    for l in st.L.values(): l.cut(M6 & (np.hypot(_gx - x, _gy - y) > 9))
    return st


def ffwa_band(st, ag, t, lay):
    """the band of burning ground at the foot of the wall: white-hot at its head, orange, red; when the wall stops it breaks up and goes out. ag = ms since the wave passed here (array)"""
    X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); aa = np.arctan2(Y, X); u = (aa / (2 * math.pi) + .5) * 48; R = ffwa_wr(t); out = clamp((t - 680) / 260)
    n = wavp(111, u, rr / 7, 48, 32); n2 = wavp(112, u * 2, rr / 4, 96, 32); hb = np.clip(1 - ag / 420, 0, 1) * (1 - out)
    wb = (2.6 + 2.6 * np.exp(-np.maximum(ag, 0) / 60) + 1.5 * clamp((t - ffwa_WT) / 150)) * (.8 + .3 * n2); d_ = np.abs(rr - R + 1.5 + 1.2 * n)
    if out >= 1: return
    m = isl((d_ < wb) & (ag >= 0) & (n2 > -1.4 + 3.6 * out ** .8), 6); T = hb ** 1.3 * (1 - d_ / np.maximum(wb, .5)) + .12 * n
    for c, th in ((INF[1], -9), (INF[2], .12), (INF[3], .28), (INF[4], .45), (INF[5], .62), (INF[6], .80)): lay.put(m & (T > th), c)


def ffwa_ground(st, t):
    """the band of burning ground under the wall once it has closed round her, the lava cracks that run out behind it (from 42 px out, never at her feet), one broad soft scorched band"""
    X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); aa = np.arctan2(Y, X); u = (aa / (2 * math.pi) + .5) * 48; lay = st.ground; R = ffwa_wr(t)
    end = clamp((t - 1400) / 900)                                     # 0..1: the last part, when the scars fade
    n = wavp(114, u, rr / 9, 48, 32); n3 = wavp(115, u * 3, rr / 5, 144, 32)
    if t > ffwa_HITS[0]:                                              # the broad soft scorch the wall leaves where it passed
        sc = (rr > 50 + 5 * n + 26 * end) & (rr < R - 7 + 5 * n3 - 30 * end) & (n3 > -1.1 + 1.6 * end)
        lay.alpha = .14; lay.put(isl(cv2.medianBlur(sc.astype(np.uint8), 5).astype(bool), 20), ffwa_SCORCH); lay.alpha = 1.
    r_ = np.random.default_rng(81); heat = 1 - clamp((t - 760) / 600); reach = max(42., R - 6)
    for i in range(10):                                                # the lava cracks, from 42 px out behind the wall; they cool to dark scars, then wear away from the tips
        a = (i + .5 + .35 * math.sin(i * 2.1)) / 10 * 2 * math.pi; L = 100 - 7 * (i % 3); P = jag(r_, (FX + math.cos(a) * 42, FY + math.sin(a) * 42 * K), (FX + math.cos(a) * L, FY + math.sin(a) * L * K), 8, 3.0)
        fr = clamp((reach - 42) / (L - 42)) * (1 - end * (1.1 + .15 * (i % 3)))
        if fr <= 0: continue
        P = P[:max(2, int(round(len(P) * fr)))]; taper(lay, P, 3, 1, CRACK[0])
        if heat > .05: taper(lay, P[:max(2, len(P) - 1)], 2, 1, CRACK[1 if heat < .3 else 2 if heat < .6 else 3])
    if t >= ffwa_WT: ffwa_band(st, np.full((H, W), t - ffwa_WT + 60, np.float32), t, lay)
    if ffwa_WT <= t < 950:
        for q in range(18): a = q / 18 * 2 * math.pi; st.pool(FX + math.cos(a) * R, FY + math.sin(a) * R * K, 16, GLOW, .26 * (1 - clamp((t - 680) / 260)))

ffwa_RS_ = tuple(r[0] for r in ffwa_RINGS)


def ffwa_p0(dn):
    """where the fire from her hand strikes the ground: on the side of her hand, 40 px out (at least 22 px from her feet on screen)"""
    hx_, _ = FW.fwa_hand(Dir(dn), 4); sd = 1 if hx_ > FX + 1 else -1 if hx_ < FX - 1 else (1 if DIRS[dn][0] >= 0 else -1); a = .55 if sd > 0 else math.pi - .55
    return FX + math.cos(a) * 40, FY + math.sin(a) * 40 * K


def ffwa_late(dn, a):
    """ms after the first ring's start until it has run round to angle a (it runs both ways from where the fire struck)"""
    X0, Y0 = ffwa_p0(dn); a0 = math.atan2((Y0 - FY) / K, X0 - FX); return ffwa_SWEEP * abs((a - a0 + math.pi) % (2 * math.pi) - math.pi) / math.pi


@lru_cache(None)
def ffwa_stacks():
    """the billows the wall is built of, no two alike: (angle, size, phase of its roll, lean)"""
    r = np.random.default_rng(66); M = 30
    return tuple(((j + r.uniform(-.3, .3)) / M * 2 * math.pi, r.uniform(.75, 1.3), r.uniform(0, 6.28), r.uniform(-.25, .25)) for j in range(M))


def ffwa_wall(st, d, t, B, F, fire, Sc):
    """the low wave and the wall: thirty billows side by side, each a body that climbs from a hot foot, a crown of two heads and a roll that turns forward over its front as it moves out.
    The foot is continuous and lit orange by the fire in it; the crown is uneven. B, F = (D, Hm, Tm) behind / in front of her; fire = fields of the flames at its foot"""
    if t < ffwa_HITS[0]: return
    R = ffwa_wr(t); grow = eout(clamp((t - 330) / 170), 2); tear = clamp((t - ffwa_TEAR) / 360); cool = clamp((t - 600) / 400); hot = 1 - clamp((t - 520) / 380)
    if tear >= 1: return
    S = ffwa_stacks(); M = len(S)
    for j, (a, sz, ph0, ln) in enumerate(S):
        ag = t - ffwa_HITS[0] - ffwa_late(d.name, a)
        if ag < -10: continue
        lw = clamp((ag + 10) / 30) * (.40 + .60 * math.exp(-max(ag, 0) / 70))     # the low wave: thick at its head, thinner behind
        h = lerp(10 * lw * (.8 + .3 * sz), ffwa_hp(a) * (.35 + .65 * ffwa_gap(a)) * (.62 + .62 * (sz - .75) / .55), grow); T = lerp(9 * lw + 3, 15 + 5 * sz, grow)
        w_ = ffwa_hold(a, tear); k = lerp((1 - tear) ** 2, 1 - .5 * tear, w_); lift = 26 * tear * (1 - w_)      # torn off: it rises and thins; the columns hold
        if h < 2 or k < .05: continue
        ca, sa = math.cos(a), math.sin(a); D, Hm, Tm = B if sa < 0 else F; Fh = fire[0] if sa < 0 else fire[1]; ph = ph0 + t / 50 * .5; tg = math.atan2(ca * K, -sa); th = .5 * tear + .5 * (1 - w_) * tear
        P = lambda rad, z: (FX + ca * rad + ln * z * .25, FY + sa * rad * K - z - lift)
        for q in range(3):                                             # the body
            z = h * (.14 + .30 * q); rb = (.30 * T * K + .15 * h) * (1.12 - .22 * q) * (.85 + .2 * sz); X, Y = P(R + T * .18, z)
            FW.fwa_add(D, Hm, X, Y, rb * 1.1, rb, k * .9, 1.45 - .55 * q - .35 * cool, 0., Tm, th)
        for q, (da, dz, rs) in enumerate(((-.32, .04, 1.0), (.30, -.06, .78))):     # the crown: two heads, never level
            phi = ph + 1.7 * q; rr_ = (.21 * h + 3.4) * rs * (.9 + .2 * sz); e = a + da * 2 * math.pi / M; X, Y = FX + math.cos(e) * (R + T * (.12 + .22 * math.cos(phi))) + ln * h * .25, FY + math.sin(e) * (R + T * (.12 + .22 * math.cos(phi))) * K - h * (.90 + dz + .06 * math.sin(phi)) - lift
            FW.fwa_add(D, Hm, X, Y, rr_ * 1.08, rr_, k, .55 - .2 * q - .3 * cool, 0., Tm, th)
        phi = ph % (2 * math.pi); u = phi / (2 * math.pi)                  # the roll: a head comes over the top and tumbles down its front
        X, Y = P(R + T * (.25 + .45 * u), h * (.80 - .62 * u)); rr_ = (.16 * h + 2.2) * (1 - .3 * u)
        FW.fwa_add(D, Hm, X, Y, rr_ * 1.1, rr_, k * math.sin(math.pi * u) ** .5, .7 + .6 * u - .3 * cool, 0., Tm, th)
        rad = R + T * .30; X, Y = FX + ca * rad, FY + sa * rad * K - 2 - lift; s_ = .42 * T * K + 2.2; L_ = math.pi * 2 * R * (1 + K) / 2 / M          # its foot, long along the ring: no gaps at the ground
        FW.fwa_add(D, Hm, X, Y, max(s_ * 1.2, L_ * .75), s_, k * .9, 1.6 - .5 * cool, tg, Tm, th)
        if hot > 0: FW.fwa_add(Fh, Sc, X, Y + 1, max(s_ * 1.1, L_ * .7), s_ * .6, hot * k * (.75 + .25 * grow), 0., tg)       # the fire burning in its foot
        if grow > .3: st.shade(X, Y + 2, max(s_ * 1.3, L_ * .7), s_ * .5, .18 * k)
        if j % 2 == 0: st.pool(X, Y, 14 + 4 * grow, GLOW, .24 * k * max(hot, .25 * (1 - tear)))


def ffwa_columns(t, B, F):
    """at the edge the wall tears into seven columns of mixed heights: they grow out of it, let go of the ground, climb, sway and thin out"""
    v = clamp((t - ffwa_TEAR) / 900)
    if t < ffwa_TEAR - 60 or v >= 1: return
    R = ffwa_wr(t); g = eout(clamp((t - ffwa_TEAR + 40) / 300), 2)
    for i, (c, hs, ws) in enumerate(ffwa_COLS):
        ca, sa = math.cos(c), math.sin(c); x0, y0 = FX + ca * (R + 5), FY + sa * (R + 5) * K; D, Hm, Tm = B if sa < 0 else F; Hc = (max(ffwa_hp(c), 22) * hs * (1 + .9 * v) + 12) * (.6 + .4 * g); b0 = 2 + 26 * clamp((v - .35) / .65) ** 1.3 * hs; sd = 1 if ca >= 0 else -1
        for j in range(11):                                            # billows up it, each its own size, the top ones torn and swaying
            f_ = (j + .5) / 11; z = b0 + (Hc - b0 * .4) * f_; sw = (2.5 + 4 * v) * math.sin(4.2 * f_ + t / 110 + i * 1.3) * f_
            x = x0 + sd * (2 + 10 * v) * f_ * f_ + sw + 2.2 * ((j * 5 + i) % 3 - 1) * (1 - f_); w = 10.5 * ws * (1 - .45 * f_) * (1 - .35 * v) * (1.0, .72, 1.15, .84, 1.06, .78, .95)[(i + j) % 7]
            FW.fwa_add(D, Hm, x, y0 - z, w, w * .9, .95 * g * (1 - .25 * f_) * (1 - .9 * v * v), 1.25 - .75 * f_ - .5 * v, 0., Tm, .2 + .8 * v * (.5 + .5 * f_))
        if v < .3: FW.fwa_add(D, Hm, x0, y0 - 3, 11 * ws * (1 - v), 4.5, .9 * g * (1 - v / .3), 1.3, math.atan2(ca * K, -sa))                 # its foot, until it lets go of the ground


def ffwa_flame(lay, Fh, t, keep):
    """the fire burning at the foot of the wall, inside its steam: tongues of flame that lick up out of it, each its own length, flickering"""
    if Fh.max() < .25: return
    b = blur(Fh, 1.0); L = 3 + 14 * np.clip(.5 + .6 * wavp(118, _gx / 2.6, t / 30 + 0 * _gy, 173, 64), 0, 1) ** 2; acc = b.copy()
    for k in range(1, 14):                                              # carried upward: a tongue is the fire below it, fading with height
        sh = np.zeros_like(b); sh[:-k] = b[k:]; acc = np.maximum(acc, sh * np.clip(1 - k / L, 0, 1))
    n = .55 * wavp(116, _gx / 3, _gy / 2.5 + t / 22, 150, 180) + .35 * wavp(117, _gx / 2, _gy / 1.8 + t / 16, 224, 250)
    g = np.clip(.5 + .5 * wavp(120, _gx / 9, _gy / 7 + t / 60, 50, 64), 0, 1)                 # brighter in some places, dull red in others: never an even hoop
    aa = np.arctan2((_gy - FY) / K, _gx - FX); ga = np.sin(3 * aa + t / 210 + .4) + .6 * np.sin(5 * aa - t / 170 + 2.1) + .35 * np.sin(9 * aa + t / 90)
    F = np.clip((acc - .34) * 1.3 + .30 * n, 0, 1.1) * (.62 + .42 * g) * (.58 + .48 * np.clip((ga + .6) / .9, 0, 1)); F[~keep] = 0       # it burns bright in long stretches, dull red between them
    burn(lay, np.where(F > .14, F, 0).astype(np.float32), INF, speck=3)


def ffwa_fire(st, d, t, M6):
    """embers and sparks thrown up out of the fire at the foot of the wall"""
    rg = np.random.default_rng(41)
    for i in range(46):
        tb = rg.uniform(ffwa_HITS[0] + 40, 820); a = rg.uniform(0, 2 * math.pi); v = rg.uniform(1.0, 2.6); vz = rg.uniform(4, 7.5); life = rg.uniform(3, 5.5); b = (t - tb) / 50
        if not 0 <= b < life or t - ffwa_HITS[0] - ffwa_late(d.name, a) < 0: continue
        r = ffwa_wr(tb) + 4 + v * b; z = vz * b - .55 * b * b
        if z < 0: continue
        gy = FY + math.sin(a) * r * K; x, y = FX + math.cos(a) * r, gy - z
        if not (3 < x < W - 4 and 3 < y < H - 4) or M6[int(y) - 2:int(y) + 3, int(x) - 2:int(x) + 3].any(): continue
        hot = 1 - b / life; vx, vy = math.cos(a) * v * .5, (math.sin(a) * v * K - (vz - 1.1 * b)) * .5; lay = st.at(gy)
        lay.line([(x - vx, y - vy), (x, y)], INF[2 if hot < .4 else 3], 1); lay.px(x, y, INF[4 if hot < .4 else 6], 1)


def ffwa_steam(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + ffwa_R, FY); st.mark('release_point', *ffwa_p0(d.name)); t0 = ffwa_ST + sum(ffwa_SMS[:f]); t1 = t0 + ffwa_SMS[f]
    M6, M7 = FW.fwa_keep(d.name, t0, t1, 6), FW.fwa_keep(d.name, t0, t1, 7); Z = lambda: np.zeros((H, W), np.float32)
    B, F, fire, Sc = (Z(), Z(), Z()), (Z(), Z(), Z()), (Z(), Z()), Z()
    if ffwa_HITS[0] <= t0 < ffwa_WT:                                  # the first ring's burning band runs round her (from the closing on, the part ground has it)
        X0, Y0 = ffwa_p0(d.name); a0 = math.atan2((Y0 - FY) / K, X0 - FX); aa = np.arctan2((_gy - FY) / K, _gx - FX)
        ffwa_band(st, (t0 - ffwa_HITS[0] - ffwa_SWEEP * np.abs((aa - a0 + math.pi) % (2 * math.pi) - math.pi) / math.pi).astype(np.float32), t0, st.ground)
    ffwa_wall(st, d, t0, B, F, fire, Sc); ffwa_columns(t0, B, F)
    for lay, (D, Hm, Tm), Fh in ((st.back, B, fire[0]), (st.front, F, fire[1])):
        Dt = FW.fwa_tear(D, t0 / 50, .22 + .30 * clamp((t0 - 700) / 600)); Hn = Hm * (1 + .30 * wavp(119, _gx / 5, _gy / 4 + t0 / 45, 90, 112)); FW.fwa_vapour(lay, Dt, Hn, keep=~M7, Tm=Tm); ffwa_flame(lay, Fh, t0, ~M7 & (blur(Dt, .9) > .24))
    ffwa_fire(st, d, t0, M6)
    for l in st.L.values(): l.cut(M6)
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 18) / 10, 0, 1) * np.clip((FW.fwa_room(d.name, t0, t1) - 4) / 6, 0, 1))[..., None]
    return st


def ffwa_draw(d, phase, f):
    if phase == 'cast': return ffwa_cast(d, f)
    if phase == 'steam': return ffwa_steam(d, f)
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + ffwa_R, FY); t0 = ffwa_GT + sum(ffwa_GMS[:f]); ffwa_ground(st, t0)
    if st.glow is not None:
        m = np.zeros((H, W), bool)
        for dn in DIRS: m |= FW.fwa_keep(dn, t0, t0 + ffwa_GMS[f], 0)
        st.glow *= np.clip((cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) - 4) / 6, 0, 1)[..., None]      # no light on her
    return st


def ffwa_fr(ms, T0, MS):
    acc = T0
    for i, m in enumerate(MS):
        if acc + m > ms: return i
        acc += m
    return len(MS) - 1


def ffwa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': ffwa_R, 'radius_y_px': round(ffwa_R * K)}
    if phase == 'cast':
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'hand_charged'), (4, 'release')],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, the thrust: the gout of fire leaves her hand). Start steam at 222 ms and ground at 300 ms after the cast, while this part still runs.'}
    if phase == 'ground':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': ffwa_GT,
                'events': [(ffwa_fr(h, ffwa_GT, ffwa_GMS), 'damage_pulse', {'radius_px': r}) for h, r in zip(ffwa_GAME, (26, 52, 78, 104))] + [(len(ffwa_GMS) - 1, 'ground_clear')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': ffwa_R, 'active_frames': [ffwa_fr(h, ffwa_GT, ffwa_GMS) for h in ffwa_GAME]},
                'note': 'the same for every direction: the band of burning ground under the wall once it has closed round her (from 345 ms), the lava cracks (from 42 px out) and one broad soft scorched band. Start it 300 ms after the cast. The game hits at 210 ms (26 px), 360 (52), 510 (78), 660 (104): the wall passes 52, 78 and 104 px at those times; the first hit is the fire from her hand striking the ground 40 px out at 255 ms.'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': ffwa_ST, 'depth': {'front': 'over_caster', 'back': 'under_caster'},
            'events': [(0, 'fire_strikes_ground'), (ffwa_fr(ffwa_HITS[0], ffwa_ST, ffwa_SMS), 'wave_runs_round'), (ffwa_fr(ffwa_WT, ffwa_ST, ffwa_SMS), 'wall_rises')] + [(ffwa_fr(h, ffwa_ST, ffwa_SMS), 'wall_passes', {'radius_px': r}) for h, r in zip(ffwa_GAME[1:], (52, 78, 104))] + [(ffwa_fr(ffwa_TEAR, ffwa_ST, ffwa_SMS), 'wall_tears'), (len(ffwa_SMS) - 1, 'steam_gone')],
            'note': 'drawn for each direction: the fire from her hand strikes the ground 40 px out on the side of her hand (release_point); a low wave of fire-lit steam rolls round her both ways (its burning band is in this part\'s ground layer until it closes at 345 ms), rises into one rolling wall that moves out over the game\'s rings and stops at 113 px, then tears into seven rising columns. It keeps 6 px off her silhouette (the light too); back = behind her, front = in front of her. Start it at the thrust, 222 ms after the cast.'}


def ffwa_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 104), (160, 104), (-60, 108), (70, 100))):    # preview only: four slimes at the edge of the area
        x, y = FX + math.cos(math.radians(da)) * r, FY + math.sin(math.radians(da)) * r * K; E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(18)]
    return {'len': ffwa_GT + sum(ffwa_GMS) + 200, 'moments': [100, 222, 300, 350, 450, 600, 800, 1000, 1300, 1900], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'ground', 'at': ffwa_GT}, {'part': 'steam', 'at': ffwa_ST}]}
