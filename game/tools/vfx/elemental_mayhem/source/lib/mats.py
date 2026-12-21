"""MATERIALS: palettes and building blocks for ice, lightning, water, mud, steam + game-wide status effects and terrain.
These are raw materials. A spell's SHAPES, cast circle, impact and slash are its own and live in spells/<KEY>.py."""
import math
from core import *
from scipy.ndimage import binary_erosion
NAVY = (9, 8, 24)      # (the helpers for enemy bodies, freeze() and shatter() on sprites, are not used in the directional set)

P = lambda *c: [hx(x) for x in c]
# ---- palettes, dark -> light
FIRE = P('#8e1a1a', '#d9381a', '#ff7a1a', '#ffb833', '#fff0b0')
ICE = P('#1c2458', '#2f55a4', '#4f9ad8', '#93dcf2', '#e4fbff', '#ffffff')            # indigo facets -> specular
BOLT = P('#3a1a78', '#7a35e0', '#b48cff', '#ffffff')                                   # violet glow -> blinding core
MAGENTA = hx('#e05cff')
EARTH = P('#2a1f26', '#513b36', '#83603f', '#b98d52', '#e6c27c')                       # sunlit ochre rock
SLATE = P('#1d1d2b', '#363a4b', '#586073', '#8790a0', '#bcc4cc')                        # cool stone
WATER = P('#12285e', '#1c57a8', '#1f95cf', '#54d3e0', '#c9fbf2', '#ffffff')           # ocean -> seafoam
STEAM = P('#8f7f92', '#bdaeb8', '#e2d8d8', '#f7f1ec', '#ffffff')                        # pearl vapour
SCALD = hx('#ffc3a0')                                                                  # faint peach heat
FROST = P('#274a86', '#4a8cc4', '#86cfe6', '#c8f2f7', '#ffffff')                        # cyan mist
PLASMA = P('#6a1f9c', '#e0531f', '#ff9d1f', '#ffe066', '#ffffff')                       # violet rim, amber body, white core
CRYO = P('#3b2f9e', '#5c8df0', '#a5ecff', '#ffffff')                                   # frost bolt
BASALT = P('#140d1c', '#2a1c2a', '#463340', '#6d5054', '#a07f6e')
LAVA = P('#4a0f1c', '#b3201a', '#ff5a14', '#ffa51f', '#ffe14d', '#fffbe0')
MUD = P('#1f1418', '#3d2720', '#63422b', '#8c653a', '#c09a5c', '#efdba0')              # glossy brown
BOG = P('#1b2018', '#36391f', '#5d5c2c', '#8b8a3c', '#c3c468')                         # mossy
SLUSH = P('#1a2238', '#37496b', '#5f7f9e', '#9dbfcb', '#e3f3f2')                       # dirty blue-grey snowmelt
SMOKE = P('#231b27', '#3a2f38', '#5a4a4e', '#86706a')
SNOW = P('#6f94c4', '#a9cfe6', '#dff4fa', '#ffffff')


# ---------------------------------------------------------------- lightning
def zigzag(seed, p, q, n=6, amp=.16):
    """hard angular path; kinks alternate so it never looks like noise"""
    r = np.random.default_rng(seed); L = math.hypot(q[0] - p[0], q[1] - p[1]) + 1e-6
    nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L; s = r.choice([-1, 1]); out = [p]
    for i in range(1, n):
        t = (i + r.uniform(-.28, .28)) / n; o = s * (-1) ** i * r.uniform(.35, 1) * amp * L
        out.append((lerp(p[0], q[0], t) + nx * o, lerp(p[1], q[1], t) + ny * o))
    return out + [q]


def stroke(cv, pts, ws, col):
    """brush stroke with its own width at every point (0 = needle tip): the thick-thin line that makes lightning, wind and smears look drawn"""
    P = [np.array(p, float) for p in pts]; n = len(P); L, R = [], []
    for i in range(n):
        a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]; d = b - a; d = d / (np.hypot(*d) + 1e-6); k = np.array([-d[1], d[0]]) * max(.35, ws[i] / 2)
        L.append(tuple(P[i] + k)); R.append(tuple(P[i] - k))
    for i in range(n - 1): cv.poly([L[i], L[i + 1], R[i + 1], R[i]], col)
    for i in range(1, n - 1):
        if ws[i] > 3: cv.disc(P[i][0], P[i][1], ws[i] / 2 - .4, ws[i] / 2 - .4, col)


def _cut(pts, u0, u1):
    """part of a polyline between fractions u0..u1 of its length"""
    P = [np.array(p, float) for p in pts]; l = [0.0]
    for a, b in zip(P, P[1:]): l.append(l[-1] + np.hypot(*(b - a)))
    A, B = u0 * l[-1], u1 * l[-1]; out = []
    for i in range(len(P) - 1):
        if l[i + 1] < A or l[i] > B: continue
        q = lambda s: tuple(P[i] + (P[i + 1] - P[i]) * clamp((s - l[i]) / (l[i + 1] - l[i] + 1e-6)))
        if not out: out.append(q(A))
        out.append(q(B) if l[i + 1] >= B else tuple(P[i + 1]))
    return out


def bolt(cv, seed, p, q, w=4, cols=BOLT, n=6, amp=.16, forks=2, u=1.0, broken=0.0):
    """hand-drawn lightning: fat tapered strokes, needle ends, fat kinks. w = core width at its fattest.
    u 0..1 = how far it has struck. broken 0..1 = it snaps into shrinking hooks round each kink (never a thin dotted line). Returns its points."""
    pts = zigzag(seed, p, q, n, amp); r = np.random.default_rng(seed + 7); W_ = np.array([(.55, 1.35)[(k + seed) % 2] * r.uniform(.8, 1.2) for k in range(len(pts))]); L = math.hypot(q[0] - p[0], q[1] - p[1])
    paths = [(pts, w * W_, 1)]
    for i in range(forks):
        j = int(r.integers(1, max(2, len(pts) - 1))); s = pts[min(j, len(pts) - 1)]; e = pts[min(j + 1, len(pts) - 1)]; a = math.atan2(e[1] - s[1], e[0] - s[0]) + r.choice([-1, 1]) * r.uniform(.5, 1.0); l = L * r.uniform(.14, .28)
        fk = zigzag(seed + 20 + i, s, (s[0] + math.cos(a) * l, s[1] + math.sin(a) * l), 3, .2); paths.append((fk, w * np.array([.7, .55, .35, 0]), 0))
    S = []
    for path, ww, main in paths:
        ww = np.array(ww, float)
        if main: ww[0] *= .3; ww[-1] = 0
        if broken > 0:
            m = len(path) - 1; h = (1 - broken) * .42 / m
            for k in range(1, m):
                if r.random() < broken * .45: continue
                c = k / m; seg_ = _cut(path, max(0, c - h), min(1, c + h))
                if len(seg_) > 1: x = np.linspace(-1, 1, len(seg_)); S.append((seg_, (1 - np.abs(x)) * ww[k] * (1.1 - .6 * broken)))
        else:
            seg_ = _cut(path, 0, u) if u < 1 and main else path
            if u < 1 and not main: continue
            if len(seg_) > 1: S.append((seg_, np.interp(np.linspace(0, 1, len(seg_)), np.linspace(0, 1, len(ww)), ww)))
    for d, c in ((4.4, cols[0]), (2.4, cols[1]), (.6, cols[2])) if not broken else ((2.2, cols[0]), (.4, cols[1])):
        for seg_, ww in S: stroke(cv, seg_, ww + d * np.minimum(1, ww / 2 + .35), c)
    if broken < .45:
        for seg_, ww in S: stroke(cv, seg_, np.maximum(0, ww - 1.3), cols[-1])
    return pts


def arcring(cv, seed, x, y, rx, ry, f, cols=BOLT, w=2, n=30, amp=.09, a0=0.0, a1=6.283):
    """crackling ring: wobbling closed arc, redrawn every frame"""
    r = np.random.default_rng(seed * 50 + f); P = [(x + math.cos(a) * rx * k, y + math.sin(a) * ry * k) for a, k in ((lerp(a0, a1, i / n), 1 + r.uniform(-amp, amp)) for i in range(n + 1))]
    if a1 - a0 > 6.2: P[-1] = P[0]
    ww = r.uniform(.4, 1.3, n + 1) * w
    for d, c in ((3, cols[0]), (1.6, cols[1]), (-.2, cols[-1])): stroke(cv, P, np.maximum(0, ww + d), c)


def swoosh(cv, x, y, rx, ry, a0, a1, w, cols, rot_=0.0):
    """tapered arc of wind / spray / motion smear: needle - belly - needle. cols = outer, (inner)"""
    n = max(5, int(abs(a1 - a0) * 7)); c, s = math.cos(rot_), math.sin(rot_); P = []
    for i in range(n + 1): a = lerp(a0, a1, i / n); u, v = math.cos(a) * rx, math.sin(a) * ry; P.append((x + u * c - v * s, y + u * s + v * c))
    ww = np.sin(np.linspace(0, 1, n + 1) ** .75 * math.pi) * w
    for k, col in enumerate(cols): stroke(cv, P, np.maximum(0, ww - 1.6 * k), col)


def funnel(cv, x, y, w0, w1, h, f, cols, n=9, lean=0.0, seed=0, front=True):
    """tornado = stacked spinning discs (saint11): each disc a fat crescent, two tones for depth, all turning the same way, axis swaying.
    (x, y) = foot. cols dark -> light. Draw back crescents (front=False) first, put things in between, then front=True."""
    for i in range(n):
        s = i / (n - 1); yy = y - h * s; r = lerp(w0, w1, s ** 1.25) * (1 + .10 * math.sin(i * 2.3 + f * 1.1 + seed)); xx = x + lean * s * s + 3.5 * math.sin(s * 5 + f * .7 + seed) * (.3 + s)
        t = h / n * 1.5; spin = f * 1.1 + i * .9 + seed
        if not front: swoosh(cv, xx, yy, r * .96, r * .30, math.pi * 1.05, math.pi * 1.95, t * .8, cols[:1]); continue
        swoosh(cv, xx, yy, r, r * .34, -.25, math.pi + .25, t * 1.5, cols[1:2]); swoosh(cv, xx - r * .06, yy - 1, r * .95, r * .30, .5 + .5 * math.sin(spin), math.pi * (.80 + .18 * math.cos(spin)), t * .9, cols[2:3])
        if i % 2 == 0: swoosh(cv, xx - r * .1, yy - 1, r * .9, r * .28, 1.5 + .6 * math.sin(spin), 2.6 + .4 * math.sin(spin), t * .45, cols[3:4] or cols[-1:])


# ---------------------------------------------------------------- ice
def crystal(cv, bx, by, w, h, lean=0.0, pal=ICE, seed=0, g=1.0, outline=None):
    """glass spire standing at (bx, by): lit left facet, mid front facet, dark right facet, chiselled tip, one hard glint"""
    h *= g
    if h < 3: return
    r = np.random.default_rng(seed); sh = r.uniform(.62, .78); tip = (bx + lean, by - h); m = lean * sh
    a, b, c, d = (bx - w, by - 1), (bx - w * .25, by + w * .34), (bx + w * .55, by + w * .22), (bx + w, by - 2)
    A, B, C, D = (bx - w * .86 + m, by - h * (sh - .05)), (bx - w * .2 + m, by - h * (sh - .13)), (bx + w * .5 + m, by - h * (sh - .09)), (bx + w * .84 + m, by - h * sh)
    k = Chunk().face([a, A, B, b], .70).face([b, B, C, c], .50).face([c, C, D, d], .20).face([A, tip, B], .95).face([B, tip, C], .66).face([C, tip, D], .34)
    k.draw(cv, pal[:5], outline or pal[0], seed, rough=0, hi=True)
    if h > 12:
        x0, y0 = lerp(a[0], A[0], .2) + w * .3, lerp(a[1], A[1], .2); x1, y1 = lerp(a[0], A[0], .85) + w * .3, lerp(a[1], A[1], .85)
        cv.line([(lerp(x0, x1, .35), lerp(y0, y1, .35)), (x1, y1)], pal[-1], 2 if w > 8 else 1); cv.px(x0, y0, pal[-1], 1, 2)
        if h > 30: cv.line([(lerp(b[0], B[0], .3) + w * .3, lerp(b[1], B[1], .3)), (lerp(b[0], B[0], .55) + w * .5, lerp(b[1], B[1], .55))], pal[3], 1)


def kite(cv, x, y, L, w, ang, pal=ICE, outline=None, stub=.35):
    """flat ice shard / dart / splinter pointing along ang: one bright half, one dark half, white edge"""
    ux, uy = math.cos(ang), math.sin(ang); nx, ny = -uy, ux
    T, B, S, R = (x + ux * L, y + uy * L), (x - ux * L * stub, y - uy * L * stub), (x + nx * w, y + ny * w), (x - nx * w, y - ny * w)
    lit = nx + ny < 0
    if L < 4: cv.px(x, y, pal[3], 2); return
    Chunk().face([B, S, T], .84 if lit else .36).face([B, R, T], .36 if lit else .84).draw(cv, pal[:5], outline or pal[0], rough=0, hi=False)
    if L > 8: e = S if lit else R; cv.line([(lerp(e[0], T[0], .1), lerp(e[1], T[1], .1)), (lerp(e[0], T[0], .75), lerp(e[1], T[1], .75))], pal[-1], 1)


def glint(cv, x, y, s, col=(255, 255, 255)):
    """small sparkle: a short slanted streak, only for ice/wet highlights (the brief bans four-point stars). s 1..3"""
    h = max(1, s - 1); cv.line([(x - s, y + h), (x + s, y - h)], col, 1)


def needle(cv, x, y, L, w, ang, pal=ICE, tone=0, outline=None, flash=False):
    """one long blade of crystal from (x, y) along ang, widest at a third of its length. tone 0 front/bright .. 2 back/dark. flash = white birth frame"""
    if L < 4: return
    ux, uy = math.cos(ang), math.sin(ang); nx, ny = -uy, ux
    if nx + .5 * ny > 0: nx, ny = -nx, -ny                                        # n = the lit side (top left)
    at = lambda s, o: (x + ux * L * s + nx * w * o, y + uy * L * s + ny * w * o); T = at(1, 0)
    if flash: a, b, o = ICE[5], (205, 198, 240), (150, 140, 214)
    else: a, b, o = pal[[4, 3, 2][tone]], pal[[2, 1, 1][tone]], outline or pal[0]
    cv.poly([at(0, .62), at(.34, 1), T, at(.30, -1), at(0, -.62)], b, o); cv.poly([at(0, .62), at(.34, 1), T, at(.10, .12)], a)
    if not flash and L > 16:
        m = pal[[3, 2, 1][tone]]; cv.poly([at(.06, .10), at(.42, .42), T, at(.40, .02)], m)
        if tone < 2: cv.line([at(.22, .62), at(.62, .46)], pal[5] if tone == 0 else pal[4], 2 if w > 6 else 1)
        if L > 34: cv.line([at(.16, -.35), at(.44, -.52)], pal[3 - min(2, tone)], 1)


def cluster(cv, x, y, R, h, n=9, seed=0, g=1.0, pal=ICE, flash=False, spread=1.0, lean=0.0, collar=True):
    """CreativeKind-style crystal burst: blades of VERY different length fanning from one root. One hero blade, dark blades behind, tiny collar shards.
    g 0..1 = growth (use 1 frame of flash=True at full size, then normal)"""
    r = np.random.default_rng(seed); B = [(0, -math.pi / 2 + lean + r.uniform(-.08, .08), 1.0, 0)]
    for i in range(1, n):
        s = (-1) ** i; a = ((i + 1) // 2) / (n / 2) * 1.12 * spread; B.append((i, -math.pi / 2 + lean + s * a + r.uniform(-.1, .1), r.uniform(.34, .86) * (1 - .30 * a), 2 if i % 3 == 0 else 1 if i % 3 == 1 else 0))
    for i, a, l, t in sorted(B, key=lambda b: (-b[3], b[2])):
        L = h * l * g; needle(cv, x + math.cos(a) * R * .35, y - 1 + 2 * (2 - t), L, max(2.2, R * .20 * (.55 + .6 * l)), a, pal, t, flash=flash)
    if collar:
        for i in range(max(5, n)):
            a = math.pi * (1.02 + .96 * (i + r.uniform(.1, .9)) / max(5, n)); k = r.uniform(.12, .26); needle(cv, x + math.cos(a) * R * .62, y + 2 - math.sin(a) * 2, h * k * g, max(2, R * .10), a + .25 * math.cos(a), pal, int(r.integers(0, 2)), flash=flash)


def spirecol(cv, x, y, w, h, seed=0, g=1.0, pal=ICE, flash=False, lean=0.0, n=14):
    """tall serrated glacier tower: overlapping upward blades stacked along one axis, ragged both sides, dark foot"""
    r = np.random.default_rng(seed); h *= g
    if h < 8: return
    L = []
    for i in range(n):
        s = i / (n - 1) * .62; side = (-1) ** i; o = side * w * (1 - s) ** .8 * r.uniform(.25, .95); L.append((s, o, h * (.46 - .28 * s) * r.uniform(.8, 1.15), side * r.uniform(.02, .16)))
    L.append((.30, 0, h * .72, 0))
    for k, (s, o, l, a) in enumerate(sorted(L, key=lambda q: (abs(q[1]) < w * .3, -q[0]))):
        needle(cv, x + o + lean * s, y - h * s, l, max(2.5, w * .30 * (1.1 - .5 * s)), -math.pi / 2 + a + lean / (h + 1) * .6, pal, 0 if abs(o) < w * .3 else (1 if o < 0 else 2), flash=flash)
    for i in range(7): needle(cv, x + (i - 3) * w * .42, y + 2 - abs(i - 3) * .6, h * r.uniform(.10, .24), max(2.5, w * .2), -math.pi / 2 + (i - 3) * .24, pal, i % 2, flash=flash)


# ---------------------------------------------------------------- liquids
def liquid(cv, F, lv=(.10, .22, .40, .62), cols=None, gloss=None, shift=(2, 3)):
    """Field -> liquid. Opposite of fire: the BRIGHT colour is the thin outer rim (foam / wet edge), the body gets deeper inward.
    cols = rim, shallow, body, deep. gloss = hard highlight along the top-left inside edge."""
    cols = cols or [WATER[4], WATER[3], WATER[2], WATER[1]]; f = gaussian_filter(F.f if isinstance(F, Field) else F, .85)
    if not (f > lv[0]).any(): return
    q = np.zeros(f.shape, np.uint8)
    for l in lv: q += (f > l).astype(np.uint8)
    q = despeck(median_filter(q, 3), 6)
    for i, c in enumerate(cols): cv.put(q == i + 1, c)
    if gloss is not None:
        b = q >= 2; s = np.zeros_like(b); s[shift[1]:, shift[0]:] = b[:-shift[1], :-shift[0]]
        e = np.zeros_like(b); e[1:, 1:] = b[:-1, :-1]; m = b & e & ~s & (noise(N1, XX, YY, 7) > .42); cv.put(despeck(m.astype(np.uint8), 4) > 0, gloss)


def drops(cv, f, seed, n, x, y, t0, sp, up, cols, g=1.1, life=12, size=3, sq=1.0, ang=None, spread=math.pi):
    """thrown droplets: round bead with a short tail, splat to a 3px dash on landing. cols = light, mid, dark"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.uniform(0, 6.283) if ang is None else ang + r.uniform(-spread, spread); s = size * r.uniform(.6, 1.2)
        c = Chip(r, x, y, r.uniform(*sp), r.uniform(*up), s, t0 + int(r.integers(0, 2)), a, g, life, 4); p = c.at(f, 0)
        if not p: continue
        X, Y, z, k, v = p
        if z <= 0:
            if k < life - 2: cv.px(X - 1, Y, cols[1], 3, 1)
            continue
        L = math.hypot(*v) + .01; q = (X, Y - z); t = (X - v[0] / L * s * 1.6, Y - z - v[1] / L * s * 1.6)
        cv.line([q, t], cols[2], max(1, int(s * .8))); cv.disc(q[0], q[1], s * .62, s * .62, cols[1]); cv.px(q[0] - s * .3, q[1] - s * .3, cols[0], 1 if s < 3 else 2)


def foamnet(cv, mask, f, flow=(0.0, 2.0), net=1.5, sc=1.0, cols=None, holes=0.0, deep=None):
    """fill any mask with living water: flat blue cells in a white foam net that drifts with `flow` px/frame. net = line thickness (1 thin .. 5 thick).
    holes 0..1 = cells open up so the water tears into lace as it dies (how a splash should dissolve). cols = foam, light, mid, deep. deep = bool mask of shaded area"""
    c = cols or (WATER[4], WATER[3], WATER[2], WATER[1]); X, Y = XX - flow[0] * f, YY - flow[1] * f; v = noise(VOR, X, Y, sc); i_ = noise(VID, X, Y, sc)
    q = np.where(v < net, 1, np.where(v < net + 1.6, 2, np.where(i_ > .62, 4, 3))).astype(np.uint8)
    if deep is not None: q[deep & (q == 3)] = 4; q[deep & (q == 2)] = 3
    edge = mask & ~binary_erosion(mask, iterations=1); q[edge] = 1; q[~mask] = 0
    if holes > 0: q[(q > 1) & (v > lerp(9.0, net + .4, holes))] = 0
    q = despeck(q, 5)
    for k in range(4): cv.put(q == k + 1, c[k])


def streaks(cv, mask, f, cols, v=5.0, sx=.9, horiz=False):
    """fill any mask with falling / rushing streaks (waterfall, geyser, curtain): ragged bands in 3-4 flat tones, cols dark -> light. v = px/frame, negative = upward"""
    a, b = (YY, XX) if horiz else (XX, YY); n = noise(N1, a * 11.3 * sx, (b - v * f) * .55, 1.6) * .55 + noise(N2, a * 4.7 * sx + 17, (b - v * f) * .8, 1.6) * .45; m = n[mask]
    if not m.size: return
    e = np.quantile(m, np.linspace(0, 1, len(cols) + 1)[1:-1]); q = np.zeros(mask.shape, np.uint8); q[mask] = 1 + np.searchsorted(e, m); q = despeck(median_filter(q, 3) * mask, 5)
    q[mask & (q == 0)] = 1
    for k, c in enumerate(cols): cv.put(q == k + 1, c)


# ---------------------------------------------------------------- ground helpers
def gring(cv, x, y, R, w, col, wob=0.0, n=5, ph=0.0, a0=None, a1=None):
    """flat ring drawn ON the floor (squashed). wob = lumpy edge in px. a0..a1 = only part of it"""
    rho, th = polar(x, y, K); e = R + (wob * np.sin(n * th + ph) if wob else 0); m = np.abs(rho - e) < w
    if a0 is not None: m &= ((th - a0) % (2 * math.pi)) < ((a1 - a0) % (2 * math.pi))
    cv.put(m, col)


def gpoly(cv, x, y, pts, col, outline=None):
    """polygon lying on the floor; pts = (radius, angle)"""
    cv.poly([ground(x, y, r, a) for r, a in pts], col, outline)


def gline(cv, x, y, pts, col, w=1): cv.line([ground(x, y, r, a) for r, a in pts], col, w)


def gdisc(x, y, R, wob=.06, ph=0.0):
    """boolean mask of a lumpy floor patch"""
    rho, th = polar(x, y, K); return rho < R * (1 + wob * np.sin(3 * th + ph) + wob * .8 * np.sin(5 * th + ph * 2))


# ---------------------------------------------------------------- terrain left behind (game-wide, so the same terrain always looks the same)
def terrain(cv, kind, x, y, R, f, u=1.0, seed=0):
    """kind: fire ice water steam mud lava. u 0..1 = how far it has spread. Draw it before sprites."""
    R *= u
    if R < 4: return
    m = gdisc(x, y, R, .06, seed); rim = m & ~gdisc(x, y, R - 3, .06, seed); rho, th = polar(x, y, K)
    if kind == 'fire':
        cv.scorch(m, 3); cv.light(x, y, R * 1.15, 1); F = Field(); n = max(5, int(R / 5))
        for i in range(n):
            a = i * 2.4 + seed; rr = R * .86 * ((i * .618) % 1) ** .5; px, py = ground(x, y, rr, a); F.tongue(px, py, 9 + 6 * ((i + f // 2) % 2) + 3 * (i % 3), 3.4, curl=.7 * (-1) ** (i + f // 2))
        cv.bands(F.f, (.12, .28, .46, .66, .84), FIRE)
    elif kind == 'ice':
        cv.put(m, ICE[2]); cv.put(gdisc(x - 2, y - 1, R - 3, .06, seed), ICE[3]); v = noise(VOR, XX + seed * 31, (YY + seed * 17) / K, 1.1)
        cv.put(m & (v < 1.3) & (rho < R * .9), ICE[4]); cv.put(m & (noise(VID, XX + seed * 31, (YY + seed * 17) / K, 1.1) > .74) & (rho < R * .84), ICE[2]); cv.put(rim & (YY < y), ICE[4]); cv.put(rim & (YY >= y), ICE[1])
        for i in range(3): px, py = ground(x, y, R * .55, i * 2.1 + seed); cv.line([(px - 5, py + 2), (px + 2, py - 2)], ICE[5], 1)
        px, py = ground(x, y, R * .5, f // 3 * 2.4); glint(cv, px, py, 2)
    elif kind == 'water':
        cv.put(m, WATER[2]); cv.put(gdisc(x, y + 1, R - 4, .06, seed), WATER[1]); k = np.sin(rho * .62 - f * .9 + 1.3 * np.sin(2 * th + seed)); cv.put(m & (k > .86) & (rho < R - 5), WATER[3]); cv.put(rim & (YY < y), WATER[4]); cv.put(rim & (YY >= y), WATER[3])
        px, py = ground(x, y, R * .45, 3.9); cv.line([(px - 4, py), (px + 4, py)], WATER[5], 1)
    elif kind == 'mud':
        cv.put(m, MUD[1]); cv.put(gdisc(x - 1, y - 1, R - 3, .06, seed), MUD[2]); k = np.sin(rho * .5 + 2 * np.sin(3 * th + seed)); cv.put(m & (k > .8) & (rho < R * .85), MUD[3]); cv.put(rim & (YY < y), MUD[3])
        for i in range(3):
            q = ((f + i * 5) % 14) / 14; px, py = ground(x, y, R * .6, i * 2.1 + seed)
            if q < .8: s = 1.5 + 2.6 * q; cv.disc(px, py, s + 1, s, MUD[1]); cv.disc(px, py - 1, s, s * .8, MUD[3]); cv.px(px - 1, py - s * .6, MUD[5], 2, 1)
    elif kind == 'steam':
        cv.scorch(m, 2); cv.scorch(gdisc(x, y, R * .6, .06, seed), 3)
        for i in range(max(4, int(R / 8))):
            q = ((f + i * 4.7) % 16) / 16; a = i * 2.4 + seed; px, py = ground(x, y, R * .8 * ((i * .618) % 1) ** .5, a); puff(cv, px + 2 * math.sin(f * .4 + i), py - 4 - 22 * q, 4 + 6 * q, STEAM[1:], i, clamp(q * 1.15 - .2))
    elif kind == 'lava':
        from spells.FFE import lava_pool; lava_pool(cv, x, y, R, f, .75)


# ---------------------------------------------------------------- status effects on targets (game-wide)
FROZEN = P('#1c2458', '#2f55a4', '#4f9ad8', '#93dcf2')
CHILLED = P('#1c2458', '#2c4480', '#5a8cc0', '#93c8e4', '#e4fbff')
SOAKED = P('#0e1a3c', '#1f3f78', '#3a78b0', '#6fb9d8', '#c9fbf2')
ZAP = [P('#7a35e0', '#b48cff', '#ffffff'), P('#1a0f38', '#1a0f38', '#3a1a78')]
MUDDY = P('#1f1418', '#3d2720', '#63422b', '#8c653a')


def freeze(cv, t, f, crack=0, seed=0):
    """draw a target locked inside a mound of fused upright crystals (call INSTEAD of t.draw): dark body seen through the facets, vertical planes, slanted tips. crack 0 none, 1-2 fracture lines"""
    x, y, z, _ = t.pos(f); wolf = t.kind == 'wolf'; w, h = (30, 50) if wolf else (18, 60); r = np.random.default_rng(seed + 5); m = -1 if seed % 2 else 1
    cv.shadow(x, y + 1, w + 3, 8)
    for s, a, l, k in ((-1, -.46, .66, 1), (1, .62, .52, 2)): needle(cv, x + m * s * w * .5, y - 3, h * l * r.uniform(.9, 1.1), w * .24, -math.pi / 2 + m * a, ICE, k)      # dark blades leaning out behind
    keep = cv.fl.copy(); cv.fl[:] = True
    # fused prisms: (centre, half width, height, tip shift). One clear leader, off-centre; the low ones lean away from it
    B = ((-.66, .34, r.uniform(.60, .70), -.30), (.70, .30, r.uniform(.42, .52), .35), (.30, .40, r.uniform(.70, .78), .25), (-.18, .44, r.uniform(.98, 1.06), .10)) if wolf else ((-.55, .42, r.uniform(.50, .60), -.25), (.58, .38, r.uniform(.64, .72), .30), (.0, .50, r.uniform(1.0, 1.06), .12))
    for c, b, hh, tip in B:
        cx, bw, H_ = x + m * c * w, b * w, h * hh; L, R_ = cx - bw, cx + bw; sl, sr = (.80, .62) if m > 0 else (.62, .78); tx = cx + m * tip * bw; rx = cx - bw * .25; fy = y + 4 - abs(c) * 5; hm = H_ * (sl + sr) / 2 * .94
        Chunk().face([(L, fy - 3), (L, y - H_ * sl), (rx, y - hm), (rx, fy)], .78).face([(rx, fy), (rx, y - hm), (R_, y - H_ * sr), (R_, fy - 4)], .58).face([(L, y - H_ * sl), (tx, y - H_), (rx, y - hm)], .97).face([(rx, y - hm), (tx, y - H_), (R_, y - H_ * sr)], .70).draw(cv, ICE[:5], ICE[0], rough=0)
        if bw > 8: cv.line([(R_ - bw * .45, y - H_ * sr * .92), (R_ - bw * .45, y - H_ * .16)], ICE[2], 1)
    ice = ~cv.fl; cv.fl[:] = keep & cv.fl
    # the victim, refracted: every facet shows it in its own tone
    sp = target_sprite(t.kind, 0, 0, t.flip); X0, Y0 = int(round(x - BX)), int(round(y - BY - 2)); hh_, ww_ = sp.shape[:2]; A = np.zeros((H, W), bool); D = np.zeros((H, W), bool)
    ys, xs = np.nonzero(sp[..., 3] > 0); yy, xx = ys + Y0, xs + X0; ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W); ys, xs, yy, xx = ys[ok], xs[ok], yy[ok], xx[ok]
    A[yy, xx] = True; D[yy, xx] = sp[ys, xs, :3].astype(int).sum(1) < 170; A &= ice; lum = cv.p.astype(int).sum(-1); edge = A & ~binary_erosion(A, iterations=1)
    for lo, hi, c0, c1 in ((0, 480, (30, 44, 104), ICE[0]), (480, 999, (40, 68, 140), (24, 34, 84))):
        q = A & (lum >= lo) & (lum < hi); cv.put(q, c0); cv.put(q & (D | edge), c1)
    for dx, u0, u1, n in ((-.72, .14, .44, 2), (-.20, .66, .86, 3), (.16, .10, .42, 2)): cv.line([(x + m * dx * w, y - h * u0), (x + m * dx * w + 3, y - h * u1)], ICE[4], n)      # reflections cross body and ice
    for i in range(5): needle(cv, x + (i - 2) * w * .46 + r.uniform(-2, 2), y + 5 - abs(i - 2) * 1.5, h * r.uniform(.10, .24), w * .13, -math.pi / 2 + (i - 2) * .30, ICE, i % 2)           # collar of small shards
    for i in range(crack * 2): q = zigzag(seed + i, (x + r.uniform(-w * .4, w * .4), y - h * .42), (x + r.uniform(-w * .8, w * .8), y - h * (.05 + .65 * (i % 2))), 4, .2); cv.line(q, ICE[5], 1)


def shatter(cv, x, y, f, t0, seed, n=9, size=9, pal=ICE, up=(5, 12), sp=(3, 9)):
    """ice block bursting into spinning kite splinters"""
    r = np.random.default_rng(seed)
    for i in range(n):
        c = Chip(r, x, y - 2, r.uniform(*sp), r.uniform(*up), size * r.uniform(.6, 1.25), t0, i / n * 6.283 + r.uniform(-.3, .3), 1.9, 14, 12); p = c.at(f, .2)
        if p and p[3] < 13: cv.shadow(p[0], p[1], 4, 2); kite(cv, p[0], p[1] - p[2], c.size * (1 if p[3] < 9 else .6), c.size * .36, c.ph[0] + c.spin[0] * 1.4 * min(p[3], 9), pal)


def shock_look(f): return lambda a: remap(a, ZAP[f % 2 * 0]) if f % 3 else remap(a, ZAP[1])


def static(cv, x, y, f, seed, cols=BOLT, n=2):
    """little arcs crawling over a shocked target"""
    r = np.random.default_rng(seed * 100 + f)
    for i in range(n): a = r.uniform(0, 6.28); bolt(cv, seed * 31 + f * 7 + i, (x + math.cos(a) * 14, y - 16 + math.sin(a) * 12), (x - math.cos(a) * 12, y - 16 - math.sin(a) * 14), 1, cols, 4, .22, 0)


def stun(cv, x, y, f, col=None):
    """three pebbles-of-light circling a stunned head"""
    for i in range(3): a = f * .7 + i * 2.094; cv.px(x + math.cos(a) * 11, y - 40 + math.sin(a) * 3.5, col or hx('#f6dc98'), 3, 2)


def drip(cv, x, y, f, seed, cols=None):
    """wet target: a few beads running off"""
    cols = cols or (WATER[4], WATER[3]); r = np.random.default_rng(seed)
    for i in range(4): q = (f * .28 + r.random()) % 1; dx = r.uniform(-13, 13); cv.px(x + dx, y - 22 + 22 * q, cols[i % 2], 2, 2 if q > .3 else 3)


def ballistic(f, t0, x, y, vx, vy, vz, g=1.5):
    """x, ground_y, height at frame f"""
    n = f - t0; return x + vx * n, y + vy * n, max(0, vz * n - .5 * g * n * n)


# ---------------------------------------------------------------- fire (CreativeKind / pimen / saint11 bar)
HOT = P('#7c1420', '#c9281c', '#f0601c', '#ffa024', '#ffdc50', '#fff6cf')               # torn tip -> white-hot root


def lick(x, y, L, w, ang=-math.pi / 2, sway=.16, ph=0.0, bend=0.0, n=12, belly=.30):
    """one S-shaped flame tongue as (points, widths): fat root, swaying body, needle tip. Draw a group with blaze()."""
    P_, W_ = [], []; a = ang; px, py = x, y
    for i in range(n + 1):
        s = i / n; o = math.sin(s * 5.2 + ph) * sway * L * s ** .8; q = a + bend * s; nx, ny = -math.sin(q), math.cos(q)
        P_.append((px + nx * o, py + ny * o)); W_.append(w * ((.72 + .28 * math.sin(math.pi * .5 * min(1, s / belly))) if s < belly else ((1 - s) / (1 - belly)) ** .82))
        px += math.cos(q) * L / n; py += math.sin(q) * L / n
    return P_, W_


def blaze(cv, licks, pal=HOT, heat=1.0, rim=1.0):
    """paint tongues tone by tone, so roots melt into one white-hot mass while tips stay separate with dark gaps between.
    heat 1 = fresh (big white heart), .5 = orange, 0 = dying red. rim = thickness of the dark outline"""
    T = ((0, 1.0, 1.0, 2.2 * rim), (1, .97, 1.0, .4), (2, lerp(.45, .84, heat), lerp(.55, .86, heat), -.6), (3, lerp(.18, .70, heat), lerp(.30, .72, heat), -1.4), (4, lerp(0, .56, heat), lerp(.1, .58, heat), -1.8), (5, lerp(-.3, .42, heat), lerp(0, .46, heat), -2.0))
    for k, ln, ws, d in T:
        if ln <= .06: continue
        for pts, w in licks:
            p = _cut(pts, 0, ln) if ln < 1 else pts
            if len(p) < 2: continue
            s = np.linspace(0, ln, len(p)); ww = np.interp(s, np.linspace(0, 1, len(w)), w) * ws * np.clip((ln - s) / (ln * .55), 0, 1) ** .7 + d * np.minimum(1, (1 - s) * 2.5)
            if ww.max() > .9:
                stroke(cv, p, np.maximum(0, ww), pal[k])
                if ww[0] > 3: cv.disc(p[0][0], p[0][1], ww[0] * .5, ww[0] * .42, pal[k])          # round root, never a flat cut


def sliver(cv, x, y, L, w, ang, cols, curl=.25):
    """torn-off flame: thin almond, pointed both ends, slightly curved. cols outer -> inner"""
    n = 6; c, s = math.cos(ang), math.sin(ang); pts = [(x + c * L * (u := i / n - .5) - s * (o := math.sin((u + .5) * math.pi) * curl * L * .5), y + s * L * u + c * o) for i in range(n + 1)]; b = np.sin(np.linspace(0, 1, n + 1) ** 1.25 * math.pi)
    for k, col in enumerate(cols): stroke(cv, pts, np.maximum(0, b * w - 1.7 * k), col)


def slivers(cv, f, seed, n, x, y, t0, ang, spread, sp, L=12, w=4, life=8, lift=.25, pal=HOT, drag=.82):
    """the way fire dies: slivers tear loose and keep flying the way the flame leaned, cooling as they shrink"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = ang + r.uniform(-spread, spread); v = sp * r.uniform(.6, 1.25); l, k, cu, t = L * r.uniform(.6, 1.3), r.uniform(.7, 1.2), r.uniform(-.5, .5), f - t0 - int(r.integers(0, 3)); lf = life * r.uniform(.7, 1.1)
        if not 0 <= t < lf: continue
        u = t / lf; d = v * (1 - drag ** t) / (1 - drag); vx, vy = math.cos(a) * v * drag ** t, math.sin(a) * v * drag ** t - lift * t; h = max(0, 4 - int(u * 5))
        sliver(cv, x + math.cos(a) * d, y + math.sin(a) * d - lift * t * t * .5, l * (1 - .6 * u), w * k * (1 - .7 * u), math.atan2(vy, vx), [pal[max(0, h - 2)], pal[h], pal[min(5, h + 1)]][:3 if u < .5 else 2], cu)


def bubble(cv, x, y, r, age, ph=0.0, out=-math.pi / 2, pal=HOT, smoke=None, span=5.0):
    """one explosion cell (pimen): white ball -> hot-hearted ball -> opens from inside into a hollow crescent -> thin broken arc.
    out = direction away from the blast centre: the thick side of the crescent. smoke = 2 tones, dark rim that outlives the fire. span = frames until gone"""
    if age < 0 or r < 2: return
    u = age / span; x, y = round(x), round(y); R = int(r * 1.35) + 3; yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32); th = np.arctan2(yy, xx)
    rr = r * (1 + .07 * np.sin(3 * th + ph) + .05 * np.sin(5 * th + ph * 2.3)); d = np.hypot(xx, yy); q = np.full(xx.shape, -1, np.int8); D = np.hypot(xx - math.cos(out) * r * .18, yy - math.sin(out) * r * .18) / rr
    if u < .12: q[d <= rr] = 5; q[(d <= rr) & (d > rr - 1.6)] = 4
    else:
        c = min(1, (u - .12) / .45)                                                           # cooling
        for lim, k in ((1.2, 1), (.88, 2), (lerp(.80, .62, c), 3), (lerp(.68, .34, c), 4), (lerp(.52, .0, c), 5)): q[(D <= lim) & (d <= rr)] = k
        q[(d <= rr) & (d > rr - 1.3)] = 0 if u > .3 else 1
        hh = clamp((u - .34) / .62)                                                          # the hole eats outward
        if hh > 0:
            hx_, hy_ = -math.cos(out) * r * .42 * (1 - .35 * hh), -math.sin(out) * r * .42 * (1 - .35 * hh); H_ = np.hypot(xx - hx_, yy - hy_) / (1 + .10 * np.sin(4 * th + ph * 1.7)); hr = r * (.15 + 1.16 * hh)
            q[(H_ < hr + 2.0) & (q > 0) & (u < .75)] = 4 if u < .6 else 3
            q[H_ < hr] = -1
            if u > .72: q[(q >= 0) & (np.sin(th * 4 + ph * 3) > .55)] = -1
    col = list(pal)
    if smoke and u > .45: col[0], col[1] = smoke
    q = despeck((q + 1).astype(np.uint8), 4).astype(np.int8) - 1
    for k in range(6): cv.put(q == k, col[k], x - R, y - R)


def blast(cv, x, y, R, spikes, seed=0, cols=(HOT[2], HOT[4], HOT[5]), core=.42):
    """one-frame sharp blast: an uneven angular tear, NOT a star. spikes = [(angle, length 0..1, half-width rad)], give 4-7 of very different size on one side"""
    r = np.random.default_rng(seed); B = [(x + math.cos(a) * R * core * r.uniform(.85, 1.15), y + math.sin(a) * R * core * r.uniform(.85, 1.15)) for a in np.linspace(0, 6.283, 11)[:-1]]
    for k, c in enumerate(cols):
        s = (1, .84, .62)[k]; cv.poly([(x + (px - x) * s, y + (py - y) * s) for px, py in B], c)
        for a, l, w in spikes:
            e = R * l * s; b = R * core * .92 * s; cv.poly([(x + math.cos(a - w) * b, y + math.sin(a - w) * b), (x + math.cos(a - w * .15) * lerp(b, e, .5), y + math.sin(a - w * .15) * lerp(b, e, .5)), (x + math.cos(a) * e, y + math.sin(a) * e), (x + math.cos(a + w * .5) * lerp(b, e, .35), y + math.sin(a + w * .5) * lerp(b, e, .35)), (x + math.cos(a + w) * b, y + math.sin(a + w) * b)], c)


def firecells(cv, mask, f, u, seed=0, sc=1.0, pal=HOT, flow=(0, -2.0)):
    """fill any mask with a cracked fireball skin (pimen's dome): cream plates split by orange-red seams. u 0 = just lit (thin seams) .. 1 = plates burn through and only torn seams remain"""
    X, Y = XX + seed * 31 - flow[0] * f, YY + seed * 17 - flow[1] * f; v = noise(VOR, X, Y, sc); i_ = noise(VID, X, Y, sc); net = lerp(1.2, 6.0, min(1, u * 1.2)); hot = i_ * .6 + (1 - u) * .75
    q = np.where(v < net * .5, 1, np.where(v < net, 2, np.where(hot > .95, 6, np.where(hot > .62, 5, np.where(hot > .34, 4, 3))))).astype(np.uint8)
    if u > .5: q[(v > lerp(13, net + .6, (u - .5) * 2)) & (i_ < u * 1.1)] = 0
    e = mask & ~binary_erosion(mask, iterations=1); q[e] = 1; q[~mask] = 0; q = despeck(q, 6)
    for k in range(6): cv.put(q == k + 1, pal[k])


def fissures(cv, seed, x, y, n, R, u=1.0, heat=1.0, w=4, pal=LAVA, a0=0.0, arc=6.283, dark=NAVY):
    """molten floor cracks: tapered, kinked, forked; fat and bright at the impact, needle-thin at the end. u = how far they have run, heat 1 glowing .. 0 cold black"""
    r = np.random.default_rng(seed); S = []
    for i in range(n):
        a = a0 + arc * (i + r.uniform(-.32, .32)) / n; L = R * r.uniform(.5, 1.0); m = 6; off = r.uniform(-1, 1, m + 1) * .17; off[0] = 0
        pts = [ground(x, y, L * (.06 + .94 * k / m), a + off[k] * (-1) ** k) for k in range(m + 1)]; k0 = r.uniform(.7, 1.2); S.append((pts, np.linspace(1, 0, m + 1) ** .7 * w * k0))
        j = int(r.integers(2, 5)); b = a + r.choice([-1, 1]) * r.uniform(.35, .6); S.append(([pts[j]] + [ground(x, y, L * (j / m + .16 * q), lerp(a, b, q / 2.2)) for q in (1, 2)], np.array([.6, .4, 0]) * w * k0 * (1 - j / m * .6)))
    lay = [(dark, 2.2 if heat > .3 else .4, 1)] + [(pal[k], d, h) for k, d, h in ((1, .9, .15), (2, 0, .35), (4, -1.2, .6), (5, -2.4, .88)) if heat > h]
    for col, d, _ in lay:
        for i, (pts, ws) in enumerate(S):
            u_ = u if i % 2 == 0 else clamp((u - .45) / .55)                                  # forks run after the main crack passed them
            p = _cut(pts, 0, u_) if u_ < 1 else pts
            if len(p) < 2 or u_ <= 0: continue
            t = np.linspace(0, u_, len(p)); q = np.interp(t, np.linspace(0, 1, len(ws)), ws) + d
            if u_ < 1: q = q * np.clip((u_ - t) * 4, 0, 1)
            k = len(q)
            while k > 1 and q[k - 1] < .5 - (d > 0) * .4: k -= 1
            if k > 1 and q.max() > .6: stroke(cv, p[:k + 1], np.maximum(0, q[:k + 1]), col)
