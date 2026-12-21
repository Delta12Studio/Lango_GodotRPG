"""WW - Strong Jet. Tier 2 spray, 86 px. A hard cord of water, two strands screwed round each other under pressure, shoots out of her palm and bursts open on what it hits: a big torn flower of water with boiling foam on every tongue. What falls back lies as a puddle.
From the original: the screw of white threads round a deep blue beam, the burst with its curling tongues, the white heart that boils where the water strikes, the long shadow under the jet, the wet lane.
The jet is drawn for each direction along its own line through the room; the burst always stands upright, but it opens away from the jet, so every view has its own flower."""
from dirs import *
from WWW import Suds, drop, flat, outline, isl, edge, shift, film, stain, AQ, FOAM, RIM
from W import rope, zsplat, CROSS

ID, NAME, TIER = 'WW', 'Strong Jet', 2
N, GO = 10, 3                                                         # one loop = .50 s; the jet leaves her hand at frame 3 of the start (150 ms)
NP = 16                                                               # the puddle's own slow loop
PH = {'start': (7, 50, False), 'sustain': (N, 50, True), 'end': (11, 50, False), 'interrupt': (7, 50, False), 'residue': (NP, 80, True), 'residue_end': (9, 70, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH = 86.
HIT = {'N': 80, 'NE': 74, 'NW': 74, 'E': 66, 'W': 66, 'SE': 64, 'SW': 64, 'S': 64}      # px in front of her where the jet strikes; farther up the screen, where her raised hand covers a part of the way
HIGH = {'N': 14, 'NE': 15, 'NW': 15, 'E': 16, 'W': 16, 'SE': 15, 'SW': 15, 'S': 14}       # height of that place, px
SUD2, SUD3 = [hx(c) for c in ('#458fd0', '#7cc4e8', '#b4e4f5', '#eafafe')], [hx(c) for c in ('#2f6fb4', '#559fd6', '#86c9ea', '#bfe9f7')]      # foam a little / a lot further back


def hit(d): return d.P(HIT[d.name], 0, HIGH[d.name])


# ================================================================================================ THE JET
def line(d, s, T=0.):
    """the way of the jet on the screen, s = 0 palm .. 1 target: nearly straight, thrown a little upward, it quivers under the pressure"""
    x0, y0 = d.hand; x1, y1 = hit(d); s = np.asarray(s, float); L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L, (x1 - x0) / L; w_ = T / N; up = (5 if abs(d.dx) > .5 else 0) * 4 * s * (1 - s); o = (.2 + 1.2 * s) * np.sin(2 * math.pi * (s * L / 70 - 2 * w_)) * np.minimum(1, s * 5); side = {'S': 10, 'N': -5, 'SE': 4, 'SW': -4}.get(d.name, 0) * 4 * s * (1 - s)
    return lerp(x0, x1, s) + nx * o + side, lerp(y0, y1, s) + ny * o - up


def bore(s, d): return 2.4 + (6.4 if d.name != 'S' else 7.4) * s ** .85       # half width of the whole jet, px


def jet(T, d, s0, s1, slim=0.):
    """two thick strands and a thin one, screwed round each other. -> mask, s, c (across its strand), up (to the light), dp (in front 1 .. behind -1), j (which strand)"""
    if s1 - s0 < .05: return None
    w_ = T / N; L = math.hypot(*np.subtract(hit(d), d.hand)); n = int(L * (s1 - s0) * 1.8) + 8; s = np.linspace(s0, s1, n); x, y = line(d, s, T); gx, gy = np.gradient(x), np.gradient(y); l = np.hypot(gx, gy) + 1e-6; nx, ny = -gy / l, gx / l; R = bore(s, d) * (1 - slim * s * s); lam = 62 if abs(d.dx) > .5 else 50; P = []
    for j, (amp, wd) in enumerate(((.46, .60), (.46, .60), (.86, .27))):
        ph = 2 * math.pi * (s * L / lam - w_ * 1.5) + (0, math.pi, 1.9)[j] if j < 2 else -2 * math.pi * (s * L / 44 - w_ * 1) * -1 + 1.9; o = amp * R * np.sin(ph); dp = np.cos(ph); w = wd * R * (1 + .16 * dp) * (1 + .22 * wavp(5 + j, s * L / 12 - w_ * 8, .5 + j, 8, 32).ravel() * np.minimum(1, s * 4))
        if s0 > 0: w = w * np.clip((s - s0) / (.30 + .12 * j), .08, 1) ** .8
        if s1 < 1: e = np.clip((s - s1 + .22) / .22, 0, 1); w = w * np.clip((s1 - (.0, .05, .02)[j] - s) / .035, 0, 1) ** .35; o = o * (1 + (.45 - slim) * e)      # the head: strands cut off bluntly at ragged points, parting a little
        m = max(9, int(w.max() * 3.8)); c = np.linspace(-1, 1, m)[None]; X = x[:, None] + nx[:, None] * (o[:, None] + c * w[:, None]); Y = y[:, None] + ny[:, None] * (o[:, None] + c * w[:, None]); z = dp[:, None] * R[:, None] * .8 + np.sqrt(1 - c * c) * w[:, None]; z = np.where(w[:, None] < .8, np.nan, z); P.append([np.broadcast_to(a, X.shape).ravel() for a in (X, Y, z, s[:, None], c, -(nx * .55 + ny * .83)[:, None] * c, dp[:, None], np.float32(j))])
    return zsplat(*(np.concatenate([p[k] for p in P]) for k in range(8)))


def paintjet(lay, M, T, d, white=0.):
    """every strand a round bar of water: lit side, dark belly, long streaks that race along it; the thin one is white with foam"""
    on, s, c, up, dp, j = M; w_ = T / N; L = math.hypot(*np.subtract(hit(d), d.hand)); a = wavp(14, c * 1.7 + 3 * j, s * L / 30 - w_ * 5, 32, 5); b = wavp(15, c * 3 + 5 * j, s * L / 16 - w_ * 9, 32, 9)
    t = .46 + .34 * up + .10 * dp + .16 * a + .08 * b; w = .9 * up + .45 * a + .25 * dp; t = np.where(w > .80, np.maximum(t, .84), t); t = np.where((np.abs(c) > .80) & (up < .3), np.minimum(t, .22), t); t = np.where(j > 1.5, np.maximum(t + .28, .66), t) + white
    J = np.where(on, j, -1); cr = np.zeros_like(on)
    for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)): nb = np.roll(J, sh, ax); cr |= on & (nb >= 0) & (np.abs(nb - J) > .5) & (np.roll(dp, sh, ax) > dp + .05)
    t = np.where(cr, np.minimum(t, .20), t)      # the seam where one strand screws over the other
    lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, RIM); flat(lay, on, np.clip(t, .03, .999), AQ, .45, 4)


def front(st, lay, d, T, s1):
    """the torn head of the jet while it flies: a flat, broken wall of foam across its front, and drops and streaks thrown on ahead of it"""
    x, y = line(d, np.array([s1 - .04, s1]), T); ux, uy = x[1] - x[0], y[1] - y[0]; l = math.hypot(ux, uy) + 1e-6; ux, uy = ux / l, uy / l; nx, ny = -uy, ux; R = float(bore(s1, d)); B = Suds(None); big = 1.3 if d.away else 1.0; w_ = T / N; x0, y0 = x[1] - ux * 2, y[1] - uy * 2
    for i, (c, a, r) in enumerate(((-1.40, -.5, 1.9), (-1.0, .6, 2.6), (-.55, -.2, 2.4), (-.10, .9, 3.0), (.35, -.1, 2.5), (.80, .6, 2.7), (1.25, -.4, 2.1), (1.60, .3, 1.5), (-.75, -1.6, 2.2), (.55, -1.5, 2.2), (-.80, 1.9, 1.3), (.45, 2.1, 1.5))):
        B.scr(x0 + nx * c * R + ux * a * 2.2 * big, y0 + ny * c * R + uy * a * 2.2 * big, r * big * (.85 + .2 * math.sin(i * 2.1 + 2 * math.pi * w_)), 0)
    m = B.mask(isle=3); m &= ~((_gy - y0) * uy + (_gx - x0) * ux > 4.2 * big + 1.8 * wavp(41, _gx / 2.5, _gy / 2.5, 64, 64))      # cut flat and torn across the front
    lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIM); B.draw(lay, m)
    for i, (c, a, r) in enumerate(((-1.0, 6, 1.9), (-.2, 10, 2.3), (.9, 7, 1.6), (.3, 15, 1.3), (-.7, 13, 1.7)) + (((1.3, 11, 1.5), (-1.4, 9, 1.4)) if d.away else ())): sp = 5 + 2 * (i % 3); drop(st.debris, x[1] + ux * a + nx * c * R * 1.3, y[1] + uy * a + ny * c * R * 1.3, r, ux * sp + nx * c * 1.2, uy * sp + ny * c * 1.2)


def fray(st, lay, T, d, rel, stop, s1=1.0, s0=0.0):
    """tongues that tear loose on both sides of the jet, run along with it, bend outward and end in drops"""
    L = math.hypot(*np.subtract(hit(d), d.hand))
    for i, age, life, r in cyc(T, N, 7, 5.2, 17, rel, stop):
        k = age / life; sd = 1 if i % 2 else -1; s = .12 + (.10 + .10 * (i * 3 % 7) / 6) + .52 * k; e = math.sin(math.pi * min(1, .15 + .85 * k)) ** .8
        if s > s1 - .04 or s < s0 + .06: continue
        q = np.linspace(0, 1, 16); ln = (.20 + .09 * (i % 3)) * e * 62 / L; x, y = line(d, s + ln * q, T); gx, gy = np.gradient(x), np.gradient(y); l = np.hypot(gx, gy) + 1e-6; w = float(bore(s, d)); o = sd * (w * .62 + (6.0 + 7 * k) * e * q ** 1.6); x, y = x - gy / l * o, y + gx / l * o; M = rope(x, y, np.maximum(.75, (2.4 + .7 * (i % 3)) * e * (1 - q) ** .7), 5 * q, 2, .15); on = M[0]; lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, RIM); flat(lay, on, np.clip(.58 + .32 * M[4] + .2 * M[1], .03, .999), AQ, .45, 4)
        if k > .35: drop(st.debris, x[-1] + (x[-1] - x[-4]) * (1.2 + 2 * k), y[-1] + (y[-1] - y[-4]) * (1.2 + 2 * k) + 3 * k * k, (1.2, 1.8, 1.5)[i % 3], (x[-1] - x[-4]) * 2, (y[-1] - y[-4]) * 2)


def nozzle(lay, d, T, k):
    """white water that boils round her palm"""
    if k < .2: return
    B = Suds(None); x, y = d.hand; w_ = T / N; x1, y1 = hit(d); a = math.atan2(y1 - y, x1 - x)
    for i in range(5): u = (i * .418 + w_ * 2) % 1; e = a + (1 if i % 2 else -1) * (.9 + .7 * u); q = (1.2 + 2.6 * u) * k; B.scr(x + math.cos(a) * (1 + 4 * u) + math.cos(e) * q, y + math.sin(a) * (1 + 4 * u) + math.sin(e) * q, (2.1 - 1.0 * u) * k, 0)
    m = B.mask(isle=5); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIM); B.draw(lay, m, up=.1)


# ================================================================================================ THE BURST
def swept(d):
    """the way of the jet on the screen as a unit vector"""
    x0, y0 = d.hand; x1, y1 = hit(d); l = math.hypot(x1 - x0, y1 - y0); return (x1 - x0) / l, (y1 - y0) / l


# the tongues of the two sheets of the burst: turn away from "straight back at her" (radians on the screen, + = clockwise), length, half width
FAR = ((1.15, .86, .56), (-1.60, 1.0, .62), (2.45, .80, .58), (-.80, .72, .50), (3.05, .92, .54), (-2.35, .88, .60), (1.85, 1.0, .62))
NEAR = ((-1.15, .82, .56), (1.50, .94, .60), (-2.75, .74, .52), (.75, .60, .46), (-1.95, .96, .58), (2.75, .80, .56), (2.10, .78, .50), (-.55, .52, .44))


def petals(d, T, rel, stop, quick, TG, seed, a, base=1.):
    """the torn rim of one sheet: how far it reaches at the screen angles a (0..1), and how much of a tongue it is there. Every tongue shoots out, stands, and shrinks back when its tip has torn off"""
    jx, jy = swept(d); bk = math.atan2(-jy, -jx); sg = 1 if d.dx >= -.1 else -1; w_ = T / N; hh = (.48 + .05 * np.sin(5 * a + 1 + 2 * math.pi * w_) + .03 * np.sin(9 * a - 2 * math.pi * w_)) * base; p_ = np.zeros_like(hh); out = []
    for i, age, life, r in cyc(T, N, len(TG), 8.8, seed, rel, stop):
        k = (age + quick) / life
        if k >= 1: continue
        tr, ln, wd = TG[i]; a0 = bk + sg * tr; e = math.sin(math.pi * min(1, (k + .05) ** .60)) ** .75; da = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi); q = np.clip(1 - da / (wd * (1.12 - .25 * k)), 0, 1) ** 1.25; p_ = np.maximum(p_, q * min(1, ln * e * 1.1)); hh = np.maximum(hh, ln * e * q + .10 * q); out.append((a0, ln * e, k, i))
    return hh, p_, out


def span(d, a, R): s = np.sin(a); return R * (.90 + .16 * np.clip(-s, 0, 1) - .30 * np.clip(s, 0, 1))


def warp(d, X, Y, sag, back=False):
    """the sheets are bent back toward her at their outer parts, and sag when the pressure is gone"""
    jx, jy = swept(d); cr = -X * jy + Y * jx; b = .0125 * np.minimum(cr * cr, 1500); f = sag * .012 * np.minimum(X * X, 1600); return (X + jx * b, Y + jy * b - f) if back else (X - jx * b, Y - jy * b + f)


def sheet(lay, d, T, rel, stop, quick, TG, seed, R, sag, white, dark, cols):
    x, y = hit(d); y += HIGH[d.name] * .6 * sag; w_ = T / N; X, Y = warp(d, _gx - x, _gy - y, sag, True); D = np.hypot(X, Y) + 1e-3; a = np.arctan2(Y, X); hh, pt, TT = petals(d, T, rel, stop, quick, TG, seed, a); r = span(d, a, R) * hh; u = D / np.maximum(r, 1); fl = d.P(HIT[d.name])[1] + 13
    m = isl(cv2.medianBlur(((u < 1) & (_gy < fl)).astype(np.uint8), 3).astype(bool), 14); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, RIM); n = 20; k = a / (2 * math.pi) + .5
    s = wavp(seed + 5, k * n + .5 * wavp(seed + 7, k * 8, D / 26 - w_ * 2, 8, 2), D / 24 - w_ * 4, n, 4); t = .30 + .30 * pt + .22 * s + .14 * u - .05 * np.sin(a) - dark + white; t = np.where((s > .85) & (u > .22), np.maximum(t, .80 - dark * .6), t); t = np.where((s < -.95) & (u < .9), np.minimum(t, .22), t)
    flat(lay, m, np.clip(t, .03, .999), AQ, .55, 7); B = Suds(None)
    for i in range(90):                                               # foam along the torn edge, in clumps: thick on the tongues, a thread in the bays
        b = np.float32(2 * math.pi * (i + .5) / 90); h, q, _ = petals(d, T, rel, stop, quick, TG, seed, b); r = float(span(d, b, R) * h) * .97; X, Y = warp(d, math.cos(b) * r, math.sin(b) * r, sag)
        if y + Y < fl: B.scr(x + X, y + Y, (.35 + 2.1 * float(q) ** .8 * (.62 + .38 * math.sin(i * 1.37 + seed)) + .9 * math.sin(i * .71 + seed) ** 2) * min(1, .4 + R / 60), 0)
    fm = B.mask(isle=5); lay.put(cv2.dilate(fm.astype(np.uint8), CROSS).astype(bool) & ~fm & ~m, RIM); B.draw(lay, fm, cols)
    for a0, e, k, i in TT:                                            # heads that tear off the tips and fly on
        if .46 < k < .98 and TG[i][1] > .6:
            q = k - .46; r = float(span(d, np.float32(a0), R)) * (e + .16) + 44 * q * (1 - .6 * q); X, Y = warp(d, math.cos(a0) * r, math.sin(a0) * r, sag); Y += 34 * q * q; vx, vy = math.cos(a0) * 5, math.sin(a0) * 5 + 16 * q
            if y + Y < fl: drop(lay, x + X, y + Y, (2.6 * TG[i][1]) * (1 - .9 * q), vx, vy)


def flower(st, lay, d, T, rel, stop, g, sag=0., white=0., quick=0., front=False):
    """the burst: two sheets of water torn into tongues, the far one bigger and darker"""
    if front: sheet(lay, d, T, rel, stop, quick, NEAR, 23, 33 * g, sag, white, 0, FOAM)
    else: sheet(lay, d, T, rel, stop, quick, FAR, 27, 39 * g, sag, white, .13, SUD2)


def boil(lay, d, T, g, x, y):
    """the white heart where the water strikes: lumps that well up in the middle and roll outward"""
    C = Suds(None); w_ = T / N; jx, jy = swept(d)
    for i in range(14): u = (i * .618 + w_ * 2) % 1; a = i * 2.4 + .25 * math.sin(2 * math.pi * w_ + i); q = 11.5 * u ** .7; C.scr(x - jx * 2 + math.cos(a) * q * g, y - jy * 2 + math.sin(a) * q * g * .9, (3.0 + 1.5 * (i * 3 % 5) / 4) * g * math.sin(math.pi * min(1, .26 + .74 * u)) ** .8, 3 * (1 - u))
    m = C.mask(isle=9); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIM); C.draw(lay, m, up=.10)


def collapse(st, lay, d, t, g=1.):
    """the pressure is gone: what stood in the air comes down as one heavy, torn wall of water, strikes the puddle, rolls apart as foam and lies there as white patches that melt away. t = frames since it lost its hold"""
    x0, y0 = d.P(HIT[d.name]); R = (28 + 2.6 * min(t, 5)) * g; w_ = t / 6
    def wall(X):
        q = np.clip(X / R, -1, 1); n = np.tanh(wavp(61, (X + 90) / 5.2, .5, 64, 8)); n2 = np.tanh(wavp(62, (X + 90) / 10, .5, 64, 8)); rim = np.clip(1 - q * q, 0, 1); pk = .34 * d.dx + .12; hump = np.clip(1 - np.abs(q - pk) / np.where(q > pk, 1 - pk, 1 + pk), 0, 1); h = ((HIGH[d.name] + 15) * hump ** .40 * (1 + .30 * n + .30 * n2)) * g - (1.25 + .45 * n2 + .30 * n) * t * t - 8 * max(0, t - 3.6); return h, y0 + R * K * .50 * np.sqrt(rim), rim
    h, yb, rim = wall(_gx - x0); top = y0 + 2 - h; m = (_gy > top) & (_gy < yb) & (h > 2.5) & (np.abs(_gx - x0) < R - 1); m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 14)
    F, G = Suds(None), Suds(None); e = np.random.default_rng(72)
    if m.any():
        v = np.clip((_gy - top) / np.maximum(yb - top, 1), 0, 1); a = wavp(63, (_gx - x0 + 90) / 5.5 + .7 * np.sin(_gy / 6.), _gy / 7.5 - w_ * 5, 64, 64); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, RIM); tt = .56 - .22 * v + .24 * a - .12 * (_gx - x0) / R; tt = np.where((a > .45) & (v < .9), np.maximum(tt, .80 + .12 * (a - .45)), tt); flat(lay, m, np.clip(tt, .04, .999), AQ, .5, 6)
    for i in range(46):                                               # foam on the torn top and a roll of it where the wall strikes the ground
        X = (i / 45 * 2 - 1) * R * .96 + e.uniform(-1, 1); hh, b, r_ = (float(np.ravel(q)[0]) for q in wall(np.array([[X]], float))); s1, s2 = e.uniform(0, 1), e.uniform(0, 1)
        if hh > 2.5: F.scr(x0 + X, y0 + 2 - hh, .9 + 3.2 * s1 ** 1.6, 0)
        if hh > 9 and s2 > .45: q_ = e.uniform(.15, .80); F.scr(x0 + X * .9, lerp(y0 + 2 - hh, b, q_), 1.2 + 2.6 * s1, 1); F.scr(x0 + X * .9 + 3, lerp(y0 + 2 - hh, b, q_) + 1.5, .9 + 1.6 * s1, 1)
        else: e.uniform()
        k = t + .5 - 1.1 * s2; z = min(1, max(0, k / 1.2)) * max(0, 1 - max(0, k - 2.6) / 3.0)
        if z > .15 and s1 > .25: F.scr(x0 + X * (1 + .02 * t), b - 1.2 * z, (1.0 + 3.1 * s2 ** 1.5) * z, 4)
        u = (t - 2.6 - 2.0 * s1) / (2.6 + 2.4 * s2)
        if 0 < u < 1 and i % 2: yy = y0 + e.uniform(-.5, .75) * R * K * .8 * math.sqrt(r_); G.scr(x0 + X * .9, yy, 4.2 * s2 ** .5 * (1 - u) ** .7, 0); G.scr(x0 + X * .9 + 3.5, yy + .6, 2.8 * (1 - u) ** .7, 0); G.scr(x0 + X * .9 - 3.6, yy - .5, 2.3 * (1 - u) ** .7, 0)
        else: e.uniform()
    gm = G.mask(isle=6); gm = gm & st.residue.on(); G.draw(st.residue, gm, FOAM[1:] + FOAM[3:], up=.05); fm = F.mask(isle=6); lay.put(cv2.dilate(fm.astype(np.uint8), CROSS).astype(bool) & ~fm & ~m, RIM); F.draw(lay, fm)


# ================================================================================================ THE GROUND
def pool(st, d, T, k, dry=0., n_=NP, busy=1., damp=1.):
    """the puddle: spreads round the place where the jet strikes, a little farther behind it; flat tones, a light far rim, slow ripples. dry = it sinks away from the rim"""
    if k <= .05: return
    x, y = d.P(HIT[d.name] + 3); X, Y = _gx - x, (_gy - y) / K; c = X * d.dx + (_gy - y) * d.dy; q = list(DIRS).index(d.name); (p0, p1), (r0, r1) = d.P(0), d.P(10); ua, va = p1 - p0, (r1 - r0) / K; l_ = math.hypot(ua, va); ua, va = ua / l_, va / l_
    al, ac = X * ua + Y * va, -X * va + Y * ua; o1, o2 = 90 + 13.7 * q, 90 + 8.3 * q      # every direction its own puddle: laid along the spray, its own lumps
    r = np.hypot(al / 1.22, ac); n = .8 * wavp(36, (al + o1) / 15, (ac + o2) / 12) + .5 * wavp(37, (al + o1) / 8, (ac + o2) / 8); sat = np.maximum.reduce([b - 22 * max(0, 1 - k) - np.hypot(al - a_, ac - c_) for a_, c_, b in ((30, 16, 7.5), (-4, 31, 6.0), (26, -22, 6.5))]); e = np.maximum(24 * k - r * (1 + .10 * np.sin(3 * np.arctan2(ac, al) + 1 + q)), sat) + 3.0 * n; X = X + 11.3 * q
    near = np.hypot(_gx - FX, (_gy - FY) / K) < 24; e = np.where(near, -9, e); s_ = isl(cv2.medianBlur((e > -5).astype(np.uint8), 5).astype(bool), 30)
    if damp > .02: stain(st, s_, .32 * damp)
    m = isl(cv2.medianBlur((e + 10 * dry * wavp(38, (X + 90) / 9, (Y + 90) / 9) > 2 + 40 * dry).astype(np.uint8), 5).astype(bool), 16)
    if not m.any(): return
    w_ = T / n_; t = .45 + .055 * wavp(39, (X + 90) / 13 + .35 * wavp(40, X / 20 + 9, w_, 32, 1), (Y + 90) / 7, 32, 32) + .06 * busy * np.sin(r / 3.2 - 2 * math.pi * w_ * 2); film(st.residue, m, t)
    li = np.abs(Y + 7 * np.sin(X / 13 + 1) + 3.5 * np.sin(2 * math.pi * w_ + X / 30) - 2) < .85; li2 = np.abs(Y - 13 + 5 * np.sin(X / 10 + 4) - 3 * np.sin(2 * math.pi * w_ + X / 24)) < .85; g = wavp(41, (X + 90) / 12 - 0, .5 + 0 * X, 32, 32); st.residue.put(isl((li & (g > .1) | li2 & (g < -.25)) & m & ~edge(m, 0, 1), 4), AQ[5])


def shadow(st, d, s0, s1, w=1.):
    """the long shadow under the jet"""
    if s1 - s0 < .1: return
    u1 = HIT[d.name]; u0 = 18.
    for q in np.linspace(max(s0, .12), s1, 26): x, y = d.P(lerp(u0, u1, q)); r = (2.4 + 5.2 * q) * w; st.shade(x, y, r * (1.5 if abs(d.dx) > .5 else 1), r * .62)


def rain(st, d, T, rel, stop, g=1., hurry=0.):
    """heavy drops thrown out of the burst; they fall and burst on the ground"""
    x0, y0 = d.P(HIT[d.name]); jx, jy = swept(d)
    for i, age, life, r in cyc(T, N, 13, (7, 10), 61, rel, stop):
        age += hurry; a = r.uniform(-math.pi, math.pi); v, vz = r.uniform(2.2, 4.6), r.uniform(2.6, 6.2); z = HIGH[d.name] + vz * age - .80 * age * age; R = 9 + v * age * (1 if math.cos(a) * jx + math.sin(a) * jy > -.3 else .4)
        if z < 0: continue
        sz = (1.2, 1.8, 2.5, 1.5)[i % 4]; drop(st.debris, x0 + math.cos(a) * R - jx * 4, y0 + math.sin(a) * R * K - z, sz * g, math.cos(a) * v, math.sin(a) * v * K - vz + 1.6 * age)


# ================================================================================================ THE PARTS
def gather(st, d, f):
    """frames 0-2: water is sucked in from all sides and pressed into a ball on her hand, tighter and brighter every frame"""
    lay = st.cast_back if d.name == 'N' else st.cast; x, y = d.hand_at(f); R = np.random.default_rng(14); out = math.atan2(y - FY + 24, x - FX)
    for i in range(12):
        a, r0, o = out + R.uniform(-1.6, 1.3), R.uniform(17, 32), R.uniform(-1.6, 1.4); t = (f - o) / 2.6
        if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 5; e = a + .9 * t; e0 = e - .28; q0 = q + 5; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85; drop(lay, X, Y, (1.2, 1.7, 1.2, 2.1)[i % 4], X - x - math.cos(e0) * q0, Y - y - math.sin(e0) * q0 * .85)
    R_ = (5.2, 8.2, 7.2)[f]; X, Y = _gx - x, _gy - y; D = np.hypot(X, Y * 1.08); A = np.arctan2(Y, X); m = D < R_ * (1 + .17 * np.sin(3 * A + D * .30 - f * 2.0)); m = isl(m, 6); z = np.clip(D / R_, 0, 1); t = (.40, .46, .60)[f] + .26 * (-X * .6 - Y * .8) / R_ + .27 * np.sin(3 * A + D * .95 - f * 2.0) * np.clip(z * 2, 0, 1) + .30 * np.clip(1 - z * 2.2, 0, 1)      # three arms of water wound into a ball, white in the middle
    flat(lay, m, np.clip(t, .06, .999), AQ, .4, 3); outline(lay, m); st.pool(FX + d.dx * 14, FY + d.dy * 14, 18 + 5 * f, (40, 130, 235), .14 + .05 * f)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand_at(f) if phase == 'start' else d.hand); st.mark('impact_center', *d.P(HIT[d.name])); st.mark('max_reach', *d.P(REACH))
    if phase == 'residue': pool(st, d, f % NP, 1.0); return st
    if phase == 'residue_end': pool(st, d, f + 1, 1.0, (.03, .07, .12, .18, .25, .33, .42, .54, 1.2)[f], busy=.6, damp=(1, 1, .98, .94, .88, .78, .62, .40, .16)[f]); return st
    if phase == 'start' and f < GO: gather(st, d, f); return st
    T, rel, stop = (f - 7, -4, None) if phase == 'start' else (f % N if phase == 'sustain' else f, None, None if phase == 'sustain' else 0); i = f
    aw = d.away and phase == 'start'; s0, s1 = {'start': (0, ((0, 0, 0, .46, .86, .96, 1) if aw else (0, 0, 0, .46, .90, 1, 1))[min(i, 6)]), 'sustain': (0, 1), 'end': ((.16, .50, .80, 1, 1, 1, 1, 1, 1, 1, 1)[min(i, 10)], 1), 'interrupt': ((.45, .85, 1, 1, 1, 1, 1)[min(i, 6)], 1)}[phase]
    g = {'start': ((0, 0, 0, 0, 0, .36, .98) if aw else (0, 0, 0, 0, 0, .66, .98))[min(i, 6)], 'sustain': 1, 'end': (1, .94, 0, 0, 0, 0, 0, 0, 0, 0, 0)[min(i, 10)], 'interrupt': (.80, 0, 0, 0, 0, 0, 0)[min(i, 6)]}[phase]; sag = {'end': .25 * (i == 1), 'interrupt': .2}.get(phase, 0)
    wet = {'start': (0, 0, 0, 0, 0, .40, .72)[min(i, 6)]}.get(phase, 1.0); lay = st.back if d.away else st.front; x, y = d.P(HIT[d.name])
    pool(st, d, T * NP / N if phase == 'sustain' else T, wet, busy=1.0); shadow(st, d, s0, s1)
    if g > .1: st.shade(x, y + 1, 25 * g, 11 * g); st.pool(x, y, 52 * g, (40, 130, 235), .24 * g)
    q = d.P(34); st.pool(*q, 30, (40, 130, 235), .16 * (s1 - s0)) if s1 - s0 > .1 else None
    J = jet(T, d, s0, s1, {3: .22, 4: .30, 5: .16}.get(f, 0) if aw else 0)      # facing away the flying head must not swell into a round bulb
    def thejet():
        if J is None: return
        fray(st, lay, T, d, None if rel is None else rel, stop, s1, s0); paintjet(lay, J, T, d, .16 if phase == 'start' and f == 3 else 0)
        if s0 < .05: nozzle(lay, d, T, 1.)
        if s1 < .99: front(st, lay, d, T, s1)
    q = (None if rel is None else -2.2, stop, g, sag, .12 if phase == 'start' and f == 5 else 0, {'interrupt': 1.1}.get(phase, 0) * f)
    if g > .1: flower(st, lay, d, T, *q)
    if d.near: thejet()
    if g > .1: flower(st, lay, d, T, *q, front=True)
    if not d.near: thejet()
    if g > .1 and sag < .9: boil(lay, d, T, g * (1 - min(1, sag)), *hit(d))
    if phase == 'end' and f >= 2: collapse(st, lay, d, f - 2 + .4)
    if phase == 'interrupt' and f >= 1: collapse(st, lay, d, (f - 1) * 1.35 + .6, .82)
    rain(st, d, T, None if rel is None else -2, stop, 1, {'end': .35, 'interrupt': 1.2}.get(phase, 0) * f); return st


def draw(anim, d, phase, f): return wwa_draw(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return wwa_meta(d, phase)
    ev = {'start': [(3, 'release'), (5, 'first_contact'), (6, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (5, 'damage_pulse')], 'end': [(0, 'emission_stops'), (3, 'jet_gone'), (7, 'burst_gone')], 'interrupt': [(0, 'emission_stops'), (3, 'burst_gone')], 'residue': [], 'residue_end': [(8, 'ground_clear')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': 26, 'angle_degrees': 34}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]}


VIEW = {'forward': ((220, 210), lambda dn: (round(110 - DIRS[dn][0] * 50), round(122 - DIRS[dn][1] * (42 if DIRS[dn][1] > 0 else 56))))}


def timeline(anim, d):
    if anim == 'area': return wwa_timeline(d)
    return {'len': 2800, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')], 'moments': [110, 160, 210, 260, 400, 700, 900, 1100, 1600], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 350, 'until': 850}, {'part': 'end', 'at': 850}, {'part': 'residue', 'at': 1400, 'until': 2040}, {'part': 'residue_end', 'at': 2040}]}


# ================================================================================================ AREA (tier 2, radius 66): a rolling wave of water, a thick tube with a foaming crest, wells up round her,
# surges out to the edge when she thrusts, breaks and lays itself flat as a ring of water that drains into damp sand. Plain water, no steam.
from W import wa_cast as wwa_wcast, wa_oval as wwa_oval
wwa_R = 66                                                            # the game's radius for tier 2: rings at 100 ms (33 px) and 250 ms (66 px)
wwa_AT = 100
wwa_MS = [50] * 16 + [80] * 8                                         # ground: 0-5 the pool inside the wave, 6-9 the wave lies down as a ring of water, 10-15 it drains, then the damp ring dries
wwa_NW = 12                                                           # wave: 0-2 it wells up (33 px), 3-5 it surges out (66 px), 6-9 it breaks and lies down, 10-11 the last foam and drops
wwa_PH = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'ground': (len(wwa_MS), wwa_MS, False, 'any'), 'wave': (wwa_NW, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': wwa_PH, 'kind': 'water_ring', 'body': 'cast_hold'}
VIEW['area'] = ((230, 176), lambda dn: (115, 104))
wwa_GLOW = (40, 130, 235)


def wwa_kit():
    import FW; return FW


def wwa_ring(e): return 20 + 13 * eout(clamp((e + .5) / 2), 2) + 33 * eout(clamp((e - 2.2) / 2.8), 2)      # where the tube stands (ground px), e = 50 ms steps from 100 ms
def wwa_tube(e): return float(np.interp(e, (-.5, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10), (0, 3, 5.5, 6.5, 9, 10.5, 11, 10.5, 8.5, 5.5, 2.5, 0)))     # the tube's radius
def wwa_lie(e): return clamp((e - 5.6) / 3.6)                          # 0 = round, 1 = lying flat


# the wave is surf, as WWW's area wave at tier-2 size: separate crests of different heights (tallest behind her and at her sides, low in front) with low saddles between them;
# the water is see-through and light at the base, streaked by flow lines that slant up into the crests, white foam on top; the lips curl outward and tear into foam and spray
wwa_ENV = (.30, .46, .54, .68, .88, 1.0, .97, .82, .60, .38, .18, .06)          # per wave frame (50 ms from 100 ms): how high
wwa_LEAN = (0, 1, 1.5, 2.5, 4, 6, 9, 13, 17, 20, 22, 23)                       # how far the tops have been thrown outward (px)
wwa_TEAR = (0, 0, 0, 0, 0, .04, .14, .28, .45, .62, .78, .92)                  # how far it has torn down from the top
wwa_CRESTS = ((-1.62, 50, .62, 0), (-2.55, 40, .52, -1), (-.72, 44, .54, 1), (2.85, 31, .50, 1), (.25, 29, .50, -1), (1.80, 15, .46, 0))      # angle (- = behind her), height (px), half width (rad), frames early/late
wwa_NA, wwa_NB, wwa_LIP, wwa_SKEW, wwa_OVER = 240, 12, .62, .32, .13
wwa_LT = (-.60, .10)
wwa_FLOW = wavp(324, (np.arange(2048) / 2048 * 72)[None], .5, 72, 32).ravel()
wwa_FLOW2 = wavp(325, (np.arange(2048) / 2048 * 31)[None], .5, 31, 32).ravel()


def wwa_rb(f): return wwa_ring(f) + 1.2 * max(0., f - 5)                     # where the foot of the surf stands (ground px)


def wwa_env(f, dt=0):
    g = clamp(f - dt, 0, len(wwa_ENV) - 1); i = int(g); j = min(i + 1, len(wwa_ENV) - 1); return lerp(wwa_ENV[i], wwa_ENV[j], g - i)


def wwa_surf(a, f):
    """height of the surf at angle a and the crest it belongs to"""
    h, c = (5 + 1.6 * math.sin(5 * a + 1.3) + 1.2 * math.sin(9 * a)) * wwa_env(f), None
    for cr in wwa_CRESTS:
        ac, H_, w, dt = cr; x = ((a - ac + math.pi) % 6.28319 - math.pi) / w; t = (x - wwa_SKEW) / (1 - wwa_SKEW) if x > wwa_SKEW else (wwa_SKEW - x) / (1 + wwa_SKEW)
        if -1 < x < 1 and t < 1:
            q = H_ * wwa_env(f, dt) * (1 - t * t) ** 1.3
            if q > h: h, c = q, cr
    return h, c


def wwa_flow(a, q, f):
    """-1..1: streaks of the water rushing up, along lines that slant up into the crest"""
    i = int((a / 6.28319 % 1) * 2048); j = int(((a + .9 * q) / 6.28319 % 1) * 2048); return float(np.clip(.75 * wwa_FLOW[i] + .35 * wwa_FLOW2[j] * math.sin(q * 7 - f * 1.3 + 3 * a), -1, 1))


def wwa_wall(st, f):
    """the water of the surf, column by column round the ring, far ones first; returns the tops for the foam"""
    Rb, lean, tear = wwa_rb(f), wwa_LEAN[f], wwa_TEAR[f]; I = {n: np.full((H, W), -1, np.int16) for n in ('back', 'front')}; tops = []; NA, NB = wwa_NA, wwa_NB
    A = 2 * math.pi * (np.arange(NA) + .5) / NA; jag = wavp(321, (np.arange(NA) / NA * 24)[None], .5 + .45 * f, 24, 32).ravel()
    for i in sorted(range(NA), key=lambda i: math.sin(A[i])):
        am = A[i]; a0, a1 = am - math.pi / NA - .004, am + math.pi / NA + .004; h, c = wwa_surf(am, f); h *= 1 + .08 * jag[i]; bx, by = FX + math.cos(am) * Rb, FY + math.sin(am) * Rb * K; fr = by >= FY
        if fr and abs(bx - FX) < 26: h = min(h, by - FY - 8)            # in front of her it stays below her feet
        if h < 1.5 + 7 * tear: continue                                   # as it breaks, the low saddles go first: the crests fall as separate arcs
        big = min(1., h / 40); L = lean * (.30 + .70 * big); da = ((c[0] - am + math.pi) % 6.28319 - math.pi) if c else 0.
        nx, ny = (math.cos(am), math.sin(am)) if fr else (-math.cos(am), -math.sin(am)); lit = wwa_LT[0] * nx + wwa_LT[1] * ny
        top = 1 - tear * (.7 + .3 * jag[i]); lip = wwa_LIP - .07 * jag[i] - .16 * (1 - big); ov = wwa_OVER * big * wwa_env(f) if c else 0.
        P = lambda a, q: (FX + math.cos(a + ov * q ** 3) * (Rb + L * q * q), FY + math.sin(a + ov * q ** 3) * (Rb + L * q * q) * K - h * q)
        for j in range(NB):
            q0, q1 = j / NB, (j + 1) / NB
            if q1 > top + .02: break
            q = (q0 + q1) / 2; s = wwa_flow(am + da * q * .9, q, f)                      # the lines bend up toward the crest
            if q > lip + .07 * s: idx = 8 if q - lip < .08 else 8 + int(np.clip((q - lip) / (1 - lip) * 2.6 + .7 * s + 1.2, 1, 3))      # the top: foam, a thin shaded line at its foot
            elif q < .30: idx = 20 + int(np.clip(4.6 + 1.6 * lit + 1.2 * s, 3, 6))                              # the base: light, see-through
            else: idx = int(np.clip((.30 + .26 * lit + .20 * (q - .30) / .4 + .10 * s + (.05 if fr else -.08)) * 6 + (2 if s > .55 else -1 if s < -.6 else 0), 0, 5)) + 1      # streaks
            o = .7 / h; cv2.fillConvexPoly(I['front' if fr else 'back'], np.int32(np.round([P(a0, q0), P(a1, q0), P(a1, q1 + o), P(a0, q1 + o)])), int(idx))
        qt = min(1., top + .02); tops.append((am + ov * qt ** 3, h * qt, Rb + L * qt * qt, fr, c))
    cols = AQ + FOAM
    for name, img in I.items():
        lay = getattr(st, name); lay.alpha = .5
        for c in range(20, 28): lay.put(img == c, AQ[c - 20])
        lay.alpha = 1.
        for c in range(12): lay.put(img == c, cols[c])
        outline(lay, (img >= 0) & (img < 20))
    return tops


def wwa_crown(st, f, tops):
    """white water all along the top; each crest's lip curls outward and over, tears into lumps of foam and throws jets of spray"""
    if not tops or f > 10: return
    B = {True: Suds(None), False: Suds(None)}; br = (1.6, 2.2, 2.7, 3.1, 3.4, 3.3, 3.0, 2.6, 2.0, 1.4, 1.0)[f]
    for i, (am, h, r, fr, c) in enumerate(tops[::3]):
        x, y = FX + math.cos(am) * r, FY + math.sin(am) * r * K - h; e = math.sin(i * 1.9) * .5 + math.sin(i * .7 + f) * .5
        B[fr].scr(x + math.cos(am), y - .6 - .8 * e, br * (.65 + .35 * e) * (.5 + .5 * min(1, h / 18)), 0)
    for k, (ac, H_, w, dt) in enumerate(wwa_CRESTS):
        g = clamp((f - dt - 1.5) / 5.5)                                    # how far the lip has thrown over
        if g <= 0 or wwa_env(f, dt) < .2: continue
        for s in (-.30, 0., .30):
            a = ac + (wwa_SKEW + s) * w; t = max(tops, key=lambda q: q[1] if abs((q[0] - a + math.pi) % 6.283 - math.pi) < .06 else -1); am, h, r, fr, _ = t
            if h < 12: continue
            for q in range(8):
                e = q / 7; da = (.05 + .20 * g) * e * (H_ / 50); out = (2.5 + 9 * g) * e; z = h + (3.5 - 2.5 * g) * e - (3 + 19 * g) * e ** 2.5
                if g > .7 and e > 1.65 - g: continue                      # the lip tears into loose lumps
                B[fr].scr(FX + math.cos(am + da) * (r + out), FY + math.sin(am + da) * (r + out) * K - z, (3.8 - 2.2 * e) * (1 - .30 * g) * (.6 + .4 * H_ / 50), 0)
    for j in range(12 if 3 <= f <= 8 else 0):                           # thin jets of spray thrown out of the crests
        ac, H_, w, dt = wwa_CRESTS[j % len(wwa_CRESTS)]; a = ac + w * .55 * math.sin(j * 2.3 + .4); t = min(tops, key=lambda q: abs((q[0] - a + math.pi) % 6.283 - math.pi)); am, h, r, fr, _ = t
        g = f - 3; L = (5, 10, 14, 15, 12, 7)[g] * (.45 + .55 * math.sin(j * 1.7) ** 2) * min(1, h / 28)
        if h < 14: continue
        for q in range(6):
            e = q / 5; B[fr].scr(FX + math.cos(am) * (r + L * e * 1.1), FY + math.sin(am) * (r + L * e * 1.1) * K - h - L * e * .8 + 3 * e * e * max(0, g - 2), (2.0 - 1.4 * e) * (1 - .10 * g), 0)
    for fr, S in B.items(): lay = st.front if fr else st.back; m = S.mask(isle=4); lay.cut(m); S.draw(lay, m, FOAM); outline(lay, m)


def wwa_falling(st, f):
    """drops and lumps thrown off the crests, flying outward and down"""
    r = np.random.default_rng(7)
    for i in range(54):
        ac, H_, w, dt = wwa_CRESTS[i % len(wwa_CRESTS)]; a = ac + r.uniform(-.7, .7) * w; b = int(r.integers(3, 8)); v = r.uniform(2, 4.5); vz = r.uniform(0, 2.6); hk = r.uniform(.75, 1.0); sz = (.9, 1.3, 1.8, .8)[i % 4]; age = f - b
        if age < 0 or age > 5: continue
        Rb = wwa_rb(b); h0 = wwa_surf(a, b)[0] * hk; bx, by = FX + math.cos(a) * Rb, FY + math.sin(a) * Rb * K
        if h0 < 10 or (by > FY and abs(bx - FX) < 26): continue
        rr = Rb + wwa_LEAN[b] + v * age; z = h0 + vz * age - 1.6 * age * age
        if z <= 0: continue
        x, y = FX + math.cos(a) * rr, FY + math.sin(a) * rr * K - z
        if 3 < x < W - 4 and 3 < y < H - 4: drop(st.at(y + z), x, y, sz, math.cos(a) * v * .6, 3.2 * age - vz)


def wwa_wavepart(d, f):
    F = wwa_kit(); st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + wwa_R, FY); t0 = wwa_AT + 50 * f; t1 = t0 + 50
    M6 = F.fwa_keep(d.name, t0, t1, 6); tops = wwa_wall(st, f); wwa_crown(st, f, tops); wwa_falling(st, f)
    for l in (st.back, st.front): l.cut(M6)
    k = (.12, .18, .22, .28, .34, .34, .30, .24, .16, .10, .05, .02)[f]
    for j in range(16): st.pool(*wwa_oval(j / 16 * 2 * math.pi + .2, wwa_rb(f)), 15, wwa_GLOW, k)
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 15) / 8, 0, 1) * np.clip((F.fwa_room(d.name, t0, t1) - 4) / 6, 0, 1))[..., None]
    return st


def wwa_ground(st, tt):
    """the pool inside the wave with its rings, the ring of water the wave leaves when it lies down, and the damp sand"""
    X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); aa = np.arctan2(Y, X); u = (aa / (2 * math.pi) + .5) * 40
    n = wavp(41, u, tt * .35, 40, 32); n2 = wavp(43, u * 1.5, rr / 4, 60, 32); n3 = wavp(44, u * 2.5, rr / 6, 100, 32)
    if tt >= 1:                                                        # damp sand, out to where the water reached; it dries from the edges
        dry = clamp((tt - 12) / 16); rd = wwa_ring(min(tt, 8)) + 4 + 9 * clamp((tt - 5) / 4); e_ = np.minimum(rr - 19, rd - rr) + 3.5 * (.9 * wavp(86, u, rr / 9, 40, 32) + .5 * wavp(87, u * 2, rr / 5, 80, 32))
        m = isl(cv2.medianBlur((e_ > 1 + ((rd - 19) / 2 + 3) * dry ** .8).astype(np.uint8), 5).astype(bool), 20) & (rr > 18)      # it dries by shrinking, never by going faint
        stain(st, m, max(.11, .18 * (1 - .75 * dry))); stain(st, m & ~cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), .10) if dry < .5 else None
    if tt >= 15: return
    lay = st.residue; R = wwa_ring(min(tt, 7)); lie = wwa_lie(tt); fade = 1 - clamp((tt - 9) / 6)
    pool = (rr > 19 + 1.5 * n2) & (rr < R - 2 + 2 * n) & (tt > .8)     # the shallow pool inside the wave: the sand shows through
    if tt > 9: pool &= n2 + .6 * n > -1.1 + .32 * (tt - 9)
    pool = isl(cv2.medianBlur(pool.astype(np.uint8), 3).astype(bool), 12)
    if pool.any():
        lay.alpha = .30 + .14 * fade; lay.put(pool, AQ[4]); lay.alpha = .18 * fade; lay.put(isl(pool & (n3 > .35) & (rr > 26), 14), AQ[3])
        for j in range(3):                                             # rings that run out over it from her feet
            q = ((tt - .8) / 4.5 + j / 3) % 1; rj = 20 + q * (R - 22); lay.alpha = .55 * fade * (1 - q) ** .5; lay.put(isl(pool & (np.abs(rr - rj - 1.2 * np.sin(aa * 4 + j)) < .7) & (np.sin(aa * 3 + j * 2) + .5 * n > -.4), 4), AQ[6])
        lay.alpha = 1.0
    if tt < 5.6: return
    hp = wwa_fallmap(); ro = wwa_ring(tt) + wwa_tube(min(tt, 6)) * (1 + .9 * lie) + 2 + 6 * hp; wd = float(np.interp(tt, (5.6, 7, 9, 11, 13, 15), (6, 16, 19, 13, 6, 0)))     # the water the surf lays down:
    wd_ = wd * (.30 + .95 * hp) * (1 + .3 * n2); ri = ro - wd_                                                                          # thick arcs where the tall crests fell, puddles and gaps between
    m = (rr < ro + 1.8 * n) & (rr > ri - 2 * n2) & (1.5 * hp + .55 * n3 + .35 * n > .42)
    if tt > 9.5: m &= n2 + .6 * n > -1.2 + .36 * (tt - 9.5)
    m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 12)
    if not m.any(): return
    T = .30 + .16 * n2 + .12 * n3 + .25 * np.clip((ro - rr) / np.maximum(wd_, 1), 0, 1) * (rr > ri + wd_ * .45); a_ = .90 if tt < 10 else .90 - .08 * (tt - 10)
    lay.alpha = a_; flat(lay, m, np.clip(T, .02, .98), AQ[1:6], .6, 6); lay.alpha = 1.0
    rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=1).astype(bool); lay.put(isl(rim & (rr >= ro - 3) & (hp > .3) & (wavp(47, u * 3, tt * .5, 120, 32) > -.2 + .9 * clamp((tt - 8) / 5)), 3), FOAM[2])      # foam only on the outer lip of the big arcs


@lru_cache(None)
def wwa_fallmap():
    """0..1 per pixel, by angle round her: how tall the surf stood there at its peak"""
    a = np.linspace(-math.pi, math.pi, 721); hp = np.array([wwa_surf(x, 5)[0] for x in a]) / 50.; aa = np.arctan2((_gy - FY) / K, _gx - FX)
    return np.clip(hp[np.round((aa + math.pi) / (2 * math.pi) * 720).astype(int)], 0, 1).astype(np.float32)


def wwa_ground_part(f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + wwa_R, FY); wwa_ground(st, sum(wwa_MS[:f]) / 50); return st


def wwa_draw(d, phase, f): return wwa_wcast(d, f, 1.35) if phase == 'cast' else wwa_wavepart(d, f) if phase == 'wave' else wwa_ground_part(f)


def wwa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': wwa_R, 'radius_y_px': round(wwa_R * K)}
    if phase == 'cast':
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'hand_charged'), (4, 'release')],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, the thrust). Start ground and wave 100 ms after the cast, while this part still runs: the wave wells up with her hand and surges out when she thrusts.'}
    if phase == 'ground':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': wwa_AT, 'events': [(0, 'damage_pulse', {'radius_px': 33}), (3, 'damage_pulse', {'radius_px': wwa_R}), (6, 'wave_lies_down'), (23, 'ground_clear')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': wwa_R, 'active_frames': [0, 3]},
                'note': 'the same for every direction: the pool inside the wave, the ring of water it lays down and the damp sand (keeps 19 px off her feet). Start it 100 ms after the cast, together with wave. The game also puts its water terrain down: this part fades into it.'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': wwa_AT, 'events': [(0, 'wave_wells_up'), (3, 'surge'), (5, 'full_reach'), (7, 'wave_breaks'), (11, 'last_foam')],
            'note': 'drawn for each direction: the wave passes behind her and leaves 6 px round her silhouette (the light keeps off her too). Start it 100 ms after the cast, together with ground.'}


def wwa_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 70), (160, 70), (-60, 74), (70, 74))):    # preview only: four slimes at the edge of the ring
        x, y = wwa_oval(math.radians(da), r); E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(14)]
    return {'len': wwa_AT + sum(wwa_MS) + 200, 'moments': [50, 150, 225, 300, 400, 500, 650, 900, 1300], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'ground', 'at': wwa_AT}, {'part': 'wave', 'at': wwa_AT}]}
