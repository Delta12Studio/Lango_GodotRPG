"""IE - Ice rock. Tier 2 projectile, 210 px/s, up to 160 px. Frosted slate stones snap together in her hand and ice crystals grow through them; she throws the spiky stone; it tumbles in a flat arc with a tail of cold light and freezing mist,
leaves hoarfrost and small crystals where it touches the ground, strikes, shoots its crystals out in all directions and bursts into pieces of slate with ice in them. Frost with upright crystals stays behind.
Parts: launch (from her hand to the flight path) > fly_start > fly (loop, the game moves it) > impact > residue (loop) > residue_end. Rock, shadow and trail are separate layers."""
from dirs import *
from sim import rotm, tidyq, blob, _rockplanes, _spike, _LIGHT, _gx, _gy, draw as steps_, cloud as cloud_
import FE as WAY                                                       # the same throw as the fire rock: path, rhythm of the hops, ground shadow
from FE import where, path, band, face, shadow, angle, SZ, Z0, SPEED, STEP, HO, U0, LOOP, BASE, SIZE
from FFE import Puffs, surge, torn
from EEE import turn, _flight
from III import Blade, Chips, needle3, puffs, TONE, GRAIN_, COLD as GLOW, shoot
from III_bow import Fly, patch, split

ID, NAME, TIER = 'IE', 'Ice Rock', 2
N, NL, NS, NI, NR, NE_ = 12, 9, 6, 16, 24, 12                          # frames of fly, launch, fly_start, impact, residue, residue_end
PH = {'launch': (NL, 50, False), 'fly_start': (NS, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'residue': (NR, 50, True), 'residue_end': (NE_, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
C_ = lambda *c: [hx(i) for i in c]
ROCK = C_('#11122a', '#1f2340', '#333b59', '#4c5776', '#6c7b99', '#a4b7cc')              # frosted slate, dark -> light
IC = C_('#1b3384', '#2a5fc4', '#479be8', '#86cff7', '#c6eefd', '#f6feff')                  # glacier ice
RIME = C_('#456cab', '#78acd9', '#b0dbf3', '#e6f8ff')                                      # hoarfrost on stone
WHITE = C_('#86cff7', '#c6eefd', '#e9fbff', '#ffffff', '#ffffff', '#ffffff')               # the flash
COLD = C_('#1d3c96', '#2f74d2', '#5fb4f0', '#a4e0fb', '#e2f8ff', '#ffffff')                # cold light: torn edge -> white heart
MISTC = C_('#6484b8', '#93b6da', '#c8e2f2', '#eef9ff')
NVY, INK = (13, 12, 32), (18, 28, 78)


# ------------------------------------------------------------------------------------------------ the workshop of the approved original: rock and ice as ONE solid
CAM = rotm(-.669, 0, 0)                                  # the game's low camera: world x right, y down, z toward us; a circle on the floor is squashed to K
_DN = CAM @ np.array([0, 1.0, 0])


def aim(d, twist=0.0):
    """rotation that points a crystal (which grows along -y) in direction d"""
    d = np.array(d, float); d /= np.linalg.norm(d) + 1e-9; y = -d; a = np.array([0, 0, 1.0]) if abs(y[2]) < .9 else np.array([1.0, 0, 0]); x = np.cross(y, a); x /= np.linalg.norm(x); z = np.cross(x, y); return np.stack([x, y, z], 1) @ rotm(0, twist, 0)


class Fuse:
    """stones and crystals that share one depth buffer: ice really grows out of the faces, turns with the stone, throws its shadow on it and goes behind it.
    (x, y) = the body's centre on screen. half = half the box in px. floor=True: (x, y) lies on the ground and everything below the ground is cut away"""
    def __init__(s, x, y, half, floor=False):
        s.x, s.y, s.h, s.floor = int(round(x)), int(round(y)), int(half), floor; n = 2 * s.h + 1; g = np.arange(-s.h, s.h + 1, dtype=np.float32); s.g = g
        s.z = np.full((n, n), -1e6, np.float32); s.q = np.zeros((n, n), np.uint8); s.m = np.zeros((n, n), np.uint8); s.id = np.zeros((n, n), np.int16); s.k = 0

    def part(s, planes, size, R, at=(0, 0, 0), reach=1.9, mat=1, grain=.0, seed=0, glass=0.0, roots=(), rime=0.0, vein=0.0, bright=0.0, off=None, axis=None, levels=6, unit=1.0, ridge=True):
        """one convex solid. at = its centre (px, screen axes, z toward us). reach = how far it extends in units of size (a number, or a px box (x0, y0, x1, y1)).
        roots = [(point in own space, radius)] where rime spreads on the stone. rime 0..1 = frost patches. vein = width of ice seams"""
        N, D = planes; n = N @ R.T; D = D.astype(np.float32); h = s.h
        if s.floor: n = np.vstack([n, _DN]); D = np.append(D, -float(_DN @ np.array(at)) / size)
        x0, y0, x1, y1 = (at[0] - reach * size, at[1] - reach * size, at[0] + reach * size, at[1] + reach * size) if np.isscalar(reach) else reach
        a, b, c, d = max(0, int(y0) + h - 2), min(2 * h + 1, int(y1) + h + 3), max(0, int(x0) + h - 2), min(2 * h + 1, int(x1) + h + 3)
        if b - a < 2 or d - c < 2: return s
        u, v = np.meshgrid((s.g[c:d] - at[0]) / size, (s.g[a:b] - at[1]) / size); F = np.full(u.shape, 1e3, np.float32); B = -F.copy(); fi = np.zeros(u.shape, np.int16); bi = fi.copy(); ok = np.ones(u.shape, bool)
        for i in range(len(D)):
            p, q, w = n[i]; e = D[i] - p * u - q * v
            if w > 1e-3: z = e / w; k = z < F; F[k] = z[k]; fi[k] = i
            elif w < -1e-3: z = e / w; k = z > B; B[k] = z[k]; bi[k] = i
            else: ok &= e >= 0
        on = ok & (F > B)
        if on.sum() < 3: return s
        on = cv2.medianBlur(on.astype(np.uint8), 3).astype(bool); sh = .40 + .58 * (n @ _LIGHT); t = sh[fi] + (np.append(bright, 0.0)[fi] if np.ndim(bright) else bright)
        if s.floor: sh[-1] = .2
        Z = np.clip(F, -50, 50) * size + at[2]; mt = np.full(u.shape, mat, np.uint8)
        if glass:
            t = t * (1 - glass) + glass * (.35 + .65 * sh[bi]) + .16 * glass
            if axis is not None: l = np.clip(((u * size) * axis[0] + (v * size) * axis[1]) / (axis[0] ** 2 + axis[1] ** 2 + 1e-6), 0, 1); t = t - .20 * np.clip(1 - l * 3.2, 0, 1)      # deeper blue at the root
        P = None
        if grain or roots or rime or vein:
            P = np.stack([u, v, np.clip(F, -3 * unit, 3 * unit)], -1) @ R / unit; o = seed * 1.7; g = np.sin(P[..., 0] * 5.1 + o + 2.2 * np.sin(P[..., 1] * 3.3 + o)) + np.sin(P[..., 1] * 6.3 - o + 1.9 * np.sin(P[..., 2] * 4.1)) + np.sin(P[..., 2] * 5.7 + 2 * o + 1.7 * np.sin(P[..., 0] * 3.7)); t = t + grain * np.round(g * .7) * .6
        q = np.clip(t * levels, 0, levels - 1).astype(np.uint8); q = cv2.medianBlur(q, 3) if size > 7 else q
        if P is not None and (roots or rime):
            fr = np.full(u.shape, -9.0, np.float32)
            if rime: fr = rime * 2.6 - 1.75 + .42 * g + .55 * (sh[fi] - .4)
            for pt, rr in roots: fr = np.maximum(fr, (rr - np.sqrt(((P - np.array(pt)) ** 2).sum(-1))) / .30 + .28 * g)
            f_ = cv2.medianBlur((fr > 0).astype(np.uint8), 5 if size > 9 else 3).astype(bool); mt[f_] = 3; q[f_] = np.clip((t[f_] * 3.6 + .9), 0, 3).astype(np.uint8)
        if P is not None and vein: mt[cv2.medianBlur(((np.abs(g) < vein) & (np.sin(P[..., 0] * 2.1 + o) + np.sin(P[..., 2] * 2.7) > -.5)).astype(np.uint8), 3).astype(bool)] = 4
        if ridge and (size > 5 or (glass and size > 2.4)):                           # lit ridges
            r_ = np.roll(np.roll(fi, 1, 0), 1, 1); e = on & (fi != r_) & np.roll(np.roll(on, 1, 0), 1, 1) & (sh[fi] < sh[r_] + .9) & (t > .42); q[e & ((mt == 1) | (mt == 2))] = levels - 1
        s.k += 1; win = on & (Z > s.z[a:b, c:d] + .08)
        for A, V in ((s.z, Z), (s.q, q), (s.m, mt)): A[a:b, c:d][win] = V[win]
        s.id[a:b, c:d][win] = s.k if off is None else off; return s

    def rock(s, size, R, at=(0, 0, 0), seed=0, faces=13, flat=1.0, long=1.0, **k):
        return s.part(_rockplanes(seed, faces, flat, long), size, R, at, reach=1.25 * max(1, flat, long), mat=1, seed=seed, **{**dict(grain=.07), **k})

    def ice(s, root, d, length, width, seed=0, tip=.45, sides=5, twist=0.0, glass=.42, **k):
        """crystal from root (px, screen axes) along d (any length), length and width (half) in px"""
        if length < width * 1.2: return s
        d = np.array(d, float); d /= np.linalg.norm(d); R = aim(d, twist); L = round(length / width, 1); N, D = _spike(sides, L, tip, seed); e = np.array(root) + d * length; w = width * 1.25
        box = (min(root[0], e[0]) - w, min(root[1], e[1]) - w, max(root[0], e[0]) + w, max(root[1], e[1]) + w); return s.part((N, D), width, R, tuple(root), reach=box, **{**dict(mat=2, seed=seed, glass=glass, axis=d * length), **k})

    def draw(s, cv, rock=ROCK, ice=IC, rime=RIME, vein=None, line=NVY, iline=INK, shade=True, seam=True):
        on = s.m > 0
        if not on.any(): return s
        n = len(s.g); m, q, z = s.m, s.q.copy(), s.z
        if shade:                                         # every spike and lump throws its shadow on what lies behind it
            S = np.zeros((n, n), bool); sz = np.where(on, z, -1e6)
            for d_ in (2, 4, 6, 9, 13):
                a, b = int(round(d_ * .77)), int(round(d_ * .64)); w = np.full((n, n), -1e6, np.float32); w[a:, b:] = sz[:n - a, :n - b]; S |= w > z + .73 * d_ + 1.0
            S = cv2.medianBlur((S & on & (m != 2)).astype(np.uint8), 5).astype(bool) if n > 40 else S & on & (m != 2); q = np.where(S, np.maximum(q.astype(int) - np.where(q > 3, 2, 1), 0), q).astype(np.uint8)
        x0, y0 = s.x - s.h, s.y - s.h; cr = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8); out = cv2.dilate(on.astype(np.uint8), cr).astype(bool) & ~on; icy = cv2.dilate((m == 2).astype(np.uint8), cr).astype(bool)
        if line is not None: cv.put(out, line, x0, y0); cv.put(out & icy, iline, x0, y0)
        for k, pal in ((1, rock), (2, ice), (3, rime)):
            for i, c in enumerate(pal): cv.put((m == k) & (q == i), c, x0, y0)
        v = vein or ice; cv.put(m == 4, v[3], x0, y0); cv.put((m == 4) & (cv2.erode((m == 4).astype(np.uint8), cr) > 0), v[5], x0, y0)
        if seam and line is not None:                      # where one solid stands in front of another: a thin dark contour on the far one
            e = np.zeros((n, n), bool)
            for ax, d_ in ((0, 1), (0, -1), (1, 1), (1, -1)): w = np.roll(z, d_, ax); i_ = np.roll(s.id, d_, ax); e |= on & np.roll(on, d_, ax) & (i_ != s.id) & (w > z + 2.2)
            cv.put(e & (m != 2), line, x0, y0); cv.put(e & (m == 2), iline, x0, y0)
        s.on = on; return s


def spread(seed, n, lo=.55, hi=1.25, hero=None):
    """n crystal directions spread over a ball, lengths very different: [(direction, length, width, seed)]"""
    r = np.random.default_rng(seed); v = r.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
    for _ in range(40): d = v[:, None] - v[None]; q = (d ** 2).sum(-1) + np.eye(n); v += .05 * (d / q[..., None]).sum(1); v /= np.linalg.norm(v, axis=1)[:, None]
    l = r.uniform(lo, hi, n); l[np.argsort(r.random(n))[: n // 3]] *= .62
    if hero: l[0] = hero
    return [(v[i], l[i], r.uniform(.17, .25) * (.75 + .35 * l[i]), int(r.integers(99))) for i in range(n)]


def icestone(F, R, M, at=(0, 0, 0), seed=0, sp=(), g=1.0, lumps=(), rime=.35, vein=0.0, faces=13, long=1.0, fr=1.0, **k):
    """granite body (core plus lumps) with crystals sp grown out of it, everything turned by M. g = how far the ice has grown"""
    rt = [(d * .86, (.12 + .75 * w) * fr) for d, l, w, _ in sp] if g > .2 else []
    F.rock(R, M, at, seed, faces=faces, long=long, rime=rime, roots=rt, vein=vein, **k)
    for i, (o, sz) in enumerate(lumps): p = M @ np.array(o) * R; F.rock(R * sz, M, (at[0] + p[0], at[1] + p[1], at[2] + p[2]), seed * 7 + i + 1, faces=11, rime=rime, roots=[((np.array(a) - np.array(o)) / sz, b / sz) for a, b in rt], vein=vein, **k)
    for d, l, w, sd in sp:
        v = M @ d; L = R * l * g
        if L > 2: p = v * R * .70; F.ice((at[0] + p[0], at[1] + p[1], at[2] + p[2]), v, L + R * .22, max(1.6, R * w), sd, tip=.30, twist=sd)
    return F


@lru_cache(256)
def shardplanes(seed, ln, sides=5):
    """a loose splinter: pointed at both ends, ln = half its length in units of its half width"""
    r = np.random.default_rng(seed); N, D = [], []; a0 = r.uniform(0, 6.28)
    for i in range(sides): a = a0 + (i + r.uniform(-.2, .2)) * 6.283 / sides; N.append((math.cos(a), 0.0, math.sin(a))); D.append(r.uniform(.8, 1.0))
    for e, tp in ((-1, .27), (1, .55)):
        for i in range(sides): a = a0 + (i + .5 + r.uniform(-.3, .3)) * 6.283 / sides; s_ = tp * r.uniform(.8, 1.3); v = np.array([math.cos(a), e * s_, math.sin(a)]); l = np.linalg.norm(v); N.append(tuple(v / l)); D.append(s_ * ln / l)
    return np.array(N), np.array(D)


# ------------------------------------------------------------------------------------------------ the stone
RS = 10.2                                                              # radius of the slate, the crystals stand out of it up to twice as far
SP = spread(3, 9, .95, 1.30, 1.65)
LUMPS = (((.50, -.34, .30), .52), ((-.46, .38, .26), .50), ((-.20, -.44, -.44), .50))
FLASH = dict(rock=WHITE, ice=WHITE, rime=WHITE[:4], line=RIME[1], iline=RIME[1], shade=False)


def stone(lay, x, y, R, M, g=1.0, apart=0.0, sp=SP, white=False):
    """frosted slate with crystals grown through it. g = how far the ice has grown, apart = the stones have not yet met"""
    F = Fuse(x, y, R * (1.55 + 1.9 * g + 1.2 * apart) + 4); icestone(F, R, M, seed=8, sp=sp if g > .05 else (), g=g, lumps=[(tuple(np.array(o) * (1 + 1.9 * apart)), s) for o, s in LUMPS], rime=.28, faces=12, long=1.12); F.draw(lay, **(FLASH if white else {})); return F


def shard(lay, x, y, L, w, v, seed, up=0):
    """a loose crystal that points along v (screen axes, z toward the viewer)"""
    if L < 3: return
    F = Fuse(x, y, L * .6 + w + 4); F.part(shardplanes(seed, round(L * .5 / w, 1)), w, aim(v, seed * .7), reach=L * .5 / w + 1.2, mat=2, glass=.42); F.draw(lay, **(FLASH if up else {}))


# ------------------------------------------------------------------------------------------------ the freezing trail
AGE = 8.4
FREE = {'S': 4.6, 'SE': 3.8, 'SW': 3.8, 'E': 2.7, 'W': 2.7}              # the trail begins when the stone has left her hand (toward the viewer: when it has passed her body)


def tail(st, d, t, T, o=(0, 0), lay=None, amax=AGE, size=SZ, rel=None, cut=0):
    """cold light behind the stone, then freezing mist that hangs in the air and sinks, splinters that fall out of it. cut = frames since the stone has burst: nothing younger than that"""
    lay = lay or st.trail; amax = min(AGE, amax); sh = lambda F: np.roll(np.roll(F, int(round(o[1])), 0), int(round(o[0])), 1) if o != (0, 0) else F
    S = np.zeros((H, W), np.float32)
    for i, a, l, r in cyc(T, N, 14, (5.0, 7.4), 21, rel):               # mist in three sizes: a ribbon of lumps, light on top, it sinks and tears
        a_ = a + 1.5
        top = 5.4 if d.name == 'N' else 9.6       # straight north the old end of the trail would lie round her head
        if a_ > (top if rel is None or cut else min(top, amax - 2.1)) or a < cut - 2: continue
        X, Y, *_ = where(d, t - a_ * .94)
        if rel is not None and math.hypot((X - FX) / 25, (Y - FY + (14 if not d.away else 34)) / (36 if not d.away else 30)) < 1: continue      # no mist on her body or round her head
        v = r.uniform(-1, 1); u = a / l; q = (11.5, 7.5, 9)[i % 3] * min(1, .5 + 1.2 * u); S += blob(X + o[0] + d.ax * v * 9, Y + o[1] + d.ay * v * 9 + 1 + .8 * a, q * 1.15, q * .85, 1.0) * (1.1 if u < .5 else 1.1 * (1 - u) / .5)
    if S.any(): cloud_(lay, torn(np.clip(S, 0, 1.15), (T % N) / N), MISTC, cut=.26, speck=14, soft=.8)
    if amax - cut > .4:
        n = 26; A, P = path(d, t, amax, n, cut=cut); P[:, 1] += .40 * A ** 1.35; s = size / SZ * (1 - .07 * cut); k = 1 - .9 * (cut / AGE) ** .8
        L = [band(P, T, 19 * s, 1.75 * k, .10, 5, sway=1.6, tear=.30, lump=46)]
        for j, (i0, i1, sd, w_, h_) in enumerate(((1, 17, 10.5, 5.5, 1.15), (3, 23, -9.0, 5.0, 1.0), (8, 26, 6.5, 4.5, .85), (0, 11, -12.0, 4.5, 1.1))):
            if abs(d.dx) < .1 and j in (0, 3): continue      # straight up and down two streaks side by side would look like legs
            L.append(band(P[i0:max(i0 + 4, int(i1 * n / 26))], T, w_ * s, h_ * k, .16, 12 + 5 * j, sway=1.8, side=sd * s, tear=.30, lump=40))      # loose streaks beside it, each with its own beginning and end
        G = sh(np.maximum.reduce(L)); G = G if rel is None or cut else face(d, G, o, True)
        if cut < 3: steps_(lay, G, (.12, .40, .78, 1.18), COLD[1:5], soft=.5, speck=10)
    for i, a, l, r in cyc(T, N, 13, (4.5, 7), 33, rel):                # splinters break off, tumble and drop
        if a > amax or a < cut: continue
        X, Y, gx, gy = where(d, t - a * .9); q = r.uniform(-1, 1); z = r.uniform(.4, 2.2) * a - .50 * a * a; X, Y = X + o[0] + d.ax * q * (5 + 1.4 * a), min(Y + o[1] + d.ay * q * (5 + 1.4 * a) - z, gy + o[1] + 2); an = r.uniform(0, 6.28) + a * r.choice((-.7, .7)); L = r.uniform(1.6, 3.2) * (1 if a < l * .7 else .6); c, s_ = math.cos(an) * L, math.sin(an) * L * .8
        lay.line([(X - c, Y - s_ + 1), (X + c, Y + s_ + 1)], IC[1], 1); lay.line([(X - c, Y - s_), (X + c, Y + s_)], IC[5 if i % 3 else 3], 1)


def hoar(G, x, y, r, seed, k=1.0):
    """one flake of hoarfrost on the ground: uneven, with a lit upper lip. k < 1: it thaws from the edge"""
    if r < 2: return
    m = int(r * 1.7) + 3; x0, y0 = int(round(x)), int(round(y)); yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32); th = np.arctan2(yy / K, xx); rho = np.hypot(xx, yy / K); n = .24 * np.sin(2 * th + seed) + .20 * np.sin(5 * th + 2.1 * seed) + .12 * np.sin(9 * th + seed * 3); e = r * (1 + n) * k - rho; on = e > 0
    if on.sum() < 6: return
    G.put(on, RIME[1], x0 - m, y0 - m); G.put(e > 1.6, RIME[2], x0 - m, y0 - m); G.put(e > r * .52, RIME[3], x0 - m, y0 - m); G.put(on & ~np.roll(on, -1, 0), RIME[0], x0 - m, y0 - m)


TOUCH = ((-4, 2, 17, .12, 0), (-8, 6, 10, .46, .6), (0, -5, 8, -.44, 1.0), (-14, -2, 6, -.22, 1.4), (4, 8, 5, .56, 1.5))      # small crystals that spring up where it touches the ground: px along the way, px aside, height, lean, start


def frostway(st, d, T, rel=None):
    """what the cold leaves on the ground: flakes of hoarfrost under the way, and where the stone touches down a handful of small crystals. All of it stays where it is in the world"""
    for i, a, l, r in cyc(T, N, 8, (4, 5.5) if d.name == 'N' else (7, 9), 47, rel):
        if rel is not None and T - a < rel + 3 * (d.name == 'N'): continue
        x, y = d.P(-STEP * a, r.uniform(-7, 7)); hoar(st.ground, x, y, r.uniform(4.5, 8) * min(1, .45 + .3 * a), i * 1.3, 1 - clamp((a / l - .55) / .45))
    a = (T - 6) % N
    if rel is not None and (T - a < rel or (d.name == 'N' and T - a < rel + 1)): return      # (north: the first touch lies hidden behind her head)
    e = clamp((a - 3) / 2.9) if d.name == 'N' else clamp((a - 7) / 4.2); x0, y0 = d.P(-STEP * a)
    hoar(st.ground, x0, y0, 13.5 * min(1, .6 + .2 * a), 2.0, 1 - e)
    for u, v, h, lean, b in sorted(TOUCH, key=lambda q: q[0] * d.dy + q[1] * d.ay):
        g = shoot(a - b, 1.18) * (1 - e) if a >= b else 0
        if g * h > 2.5: x, y = d.P(-STEP * a + u, v); B = Blade(x, y, h, 1.7 + h * .10, lean, tip=.26, seed=int(h) * 7, tilt=.3); st.shade(x + 2, y + 1, 4, 2); B.draw(st.trail, g, 2 if a - b < 1 else 0)
    if a < 5: P = [(x0 + math.cos(q) * (4 + v * a), y0 + math.sin(q) * (4 + v * a) * K - 1.5 * a, 3.4 + .3 * a, 1.0 if a < 2 else 1.5 - .28 * a) for q, v in ((.5, 3.4), (1.5, 2.6), (2.5, 3.6), (3.4, 3.0), (4.2, 2.2), (5.4, 3.2))]; puffs(st.trail, P, cols=MISTC, w=0, seed=31)


def cool(st, x, y, T, k=1.0): b = 1 + .08 * math.sin(2 * math.pi * (T % N) * 2 / N); st.pool(x, y, 42, GLOW, .30 * k * b); st.pool(x, y, 22, (90, 190, 255), .14 * k * b)


def fly(st, d, T, rel=None):
    """the stone on its way. The canvas hangs on its ground point"""
    t = T % N + LOOP if rel is None else T + 12; X, Y, gx, gy = where(d, t); o = (FX - gx, FY - gy); z = gy - Y; st.mark('projectile_ground', FX, FY); st.mark('shadow_center', FX, FY); st.mark('projectile_center', FX, FY - z)
    cool(st, FX, FY, T); frostway(st, d, T, rel); shadow(st, FX, FY, z); tail(st, d, t, T, o, amax=AGE if rel is None else t - FREE.get(d.name, 2.2), rel=None if rel is None else -9.5); stone(st.projectile, FX, FY - z, RS, d.spin(angle(T)) @ BASE); return st


# ------------------------------------------------------------------------------------------------ the launch: out of her one hand
def launch(st, d, f):
    sg = 1 if d.hand[0] >= FX else -1; hx_, hy = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); away = d.away; cast = st.cast_back if away else st.cast; proj = st.cast_back if away else st.projectile; back_ = st.back if away else st.trail; r = np.random.default_rng(4); T = f - 12
    if f < HO:
        x, y, gx, gy = where(d, f); s = SIZE[f] / SZ * RS; st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy)
    if f < 3:                                                          # splinters of ice and slate are pulled into the hand
        for i in range(18):
            a, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(15, 29), -1.8 + 4.0 * i / 18; q = (f - b) / 2.4
            if not 0 <= q < 1 or math.cos(a) * sg < -.45: continue
            p = lambda q: (x + math.cos(a + 1.3 * q) * (r0 * (1 - q) + s * .6), y + math.sin(a + 1.3 * q) * (r0 * (1 - q) + s * .6) * .85); cast.line([p(max(0, q - z)) for z in (.24, .12, 0)], COLD[2 if q < .35 else 3 if q < .75 else 5], 1); cast.px(*p(q), IC[5] if i % 3 else ROCK[4], 2)
    k = (.5, .8, 1.0, .85, .62, .42, .28, .15, 0)[f]; st.pool(hx_ + sg * 3, hy, 12 + 15 * k, GLOW, .50 * k)
    if f < HO:
        if f >= 2: shadow(st, gx, gy, gy - y, s / RS * (.8 if f == 2 else 1)); cool(st, gx, gy, T, .35 + .16 * (f - 2)); tail(st, d, f, T, (0, 0), back_, amax=max(.0, f - FREE.get(d.name, 2.15)), size=SIZE[f], rel=-9.5)
        stone(proj, x, y, s * (.92 if f < 2 else 1), (d.spin(angle(T)) if f >= 2 else d.spin(angle(-10) - .5 * (2 - f))) @ BASE, (0, .14, .42, .70, .90, 1.0)[f], apart=(.80, .28, 0, 0, 0, 0)[f])
    if 1 <= f < 8:                                                     # cold breath sinks from the hand that threw it
        h = (.7, .95, 1, .9, .74, .52, .34)[f - 1]; X, Y = d.hand; X += 2 * sg * d.near; P = [(X + ox * sg, Y + oy + .9 * (f - 1) * (1 + .2 * j), rr * h, 1.0 if f < 5 else 1.4 - .12 * f) for j, (ox, oy, rr) in enumerate(((0, 2, 4.2), (4, 5, 3.4), (1, 8, 3.0)))]
        tmp = Lay(); puffs(tmp, P, cols=MISTC, w=f / 8, seed=33); m = tmp.on() & ((_gx - FX) * sg > (7 if d.near else 9)) & ~(proj.on() if f < HO else np.zeros((H, W), bool)); cast.a[m] = tmp.a[m]
        for j in range(2): a = j * 2.6 + f * 1.3; X1, Y1 = X + sg * (3 + 5 * math.cos(a)), Y + 5 * math.sin(a); q = (f + j) % 3; cast.px(X1 - q, Y1, IC[4], 2 * q + 1, 1); cast.px(X1, Y1 - q, IC[4], 1, 2 * q + 1); cast.px(X1, Y1, IC[5])
    return st


# ------------------------------------------------------------------------------------------------ the burst
BURST = ((.04, .30, 64, 5.0), (.80, .62, 40, 4.2), (-.66, .50, 50, 4.6), (.35, 1.18, 46, 4.4), (-1.50, .42, 30, 3.8), (1.75, .28, 34, 4.0), (2.70, .78, 36, 4.2), (-2.35, .50, 26, 3.6))      # crystals that shoot out of the stone: (way, steepness, length, width)
RAYS = ((.30, .42, 62), (-.28, .75, 54), (1.15, .9, 40), (-1.0, .95, 46), (2.2, .35, 34), (-2.0, .30, 36), (-.95, .05, 44), (.55, .02, 48))      # needles of white light between them
REST = ((50, -15, 7.4, 9.5, 2.5), (30, 31, 6.2, 12.0, 2.2), (25, -40, 6.6, 11.0, 2.6), (70, 17, 5.2, 7.5, 2.3), (-24, 29, 4.8, 9.0, 2.6), (61, 43, 3.8, 11.0, 2.4), (-22, -33, 4.2, 12.0, 2.3))      # pieces of slate with ice in them: px along the way, px aside, size, upward speed, length of the crystal
POSE = ((.62, -.70, .35), (-.55, -.72, .42), (.30, -.86, .40), (.80, -.48, .36), (-.78, -.50, .38), (-.25, -.88, .40), (.50, -.80, .33))      # where the crystal of each piece points when it lies still
STAND = ((-1.25, 8, 37, .13, 5), (-2.05, 13, 24, -.20, 6), (-.30, 16, 16, .50, 6.6), (2.85, 21, 14, -.62, 7), (1.25, 15, 9, .24, 7.6), (2.15, 17, 7, -.36, 8.2), (.28, 27, 10, .70, 7.8), (-2.75, 25, 8, -.46, 8.6), (-.80, 26, 8, .40, 8.4))      # crystals that grow out of the frost: (angle, distance, height, lean, born)


def vec(d, b, e): return Fly(d).at(math.cos(e) * math.cos(b), math.cos(e) * math.sin(b), math.sin(e))


ODD = {('N', 4): (-11, 37), ('N', 6): (-34, -19), ('S', 4): (23, 42), ('S', 6): (-38, -29), ('S', 1): (-15, 35), ('S', 2): (5, -47)}      # straight up and down these would fly as mirrored pairs: eyes in the snow, horns beside the crystals


@lru_cache(None)
def _pieces(dn):
    """-> every piece with its flight. None comes to rest right behind the tall crystal: together they would look like a figure"""
    d = Dir(dn); O = []
    for i, (u, v, s, vz, l) in enumerate(REST):
        u, v = ODD.get((dn, i), (u, v)); D, g = math.hypot(u, v), math.atan2(v, u); x0 = FX + 5 + 3 * d.dx; x, y = d.P(u, v); t = .05 if x >= x0 else -.05; t = t if d.P(D * math.cos(g + .05), D * math.sin(g + .05))[0] > x else -t
        for _ in range(24):
            x, y = d.P(u, v)
            if not (FY - 50 < y < FY and abs(x - x0) < 19): break
            g += t; u, v = D * math.cos(g), D * math.sin(g)
        O.append((u, v, s, l, _flight(D, 9, vz, 2.5), i))
    return O


def fused(lay, x, y, s, l, M, i):
    """a piece of the stone: slate with a crystal through it"""
    v = M @ np.array([0, -1.0, 0]); L = s * l; F = Fuse(x, y, L + s * 1.4 + 4); c = -v * s * .25; F.rock(s, M @ rotm(0, 0, 1.57), tuple(c), seed=i * 5 + 2, faces=12, long=1.35, rime=.22, roots=[((0, -1.0, 0), .5)]); F.ice(c + v * s * .45, v, L, s * .52, i + 3, tip=.30)
    w = M @ np.array([.75, -.62, .25]); F.ice(c + w * s * .4, w, L * .55, s * .36, i + 4, tip=.34); F.draw(lay)


def pieces(st, d, age, sink=0.0):
    """the stone itself, broken: every piece flies on, hops twice, rolls out and lies still with its crystal up"""
    I = []
    for u, v, s, l, (at, t1, V), i in _pieces(d.name):
        D = math.hypot(u, v); w, z = at(max(0, age - .15 * (i % 3))); k = min(1, lerp((26, 30, 24, 32)[i % 4] / D, 1, w / D)); x, y = d.P(u * k, v * k); s *= 1 - sink * (.75 + .5 * ((i * 3) % 5) / 5); roll = lambda a: min(a, t1) * min(.75, V / s * .5) + max(0, at(max(0, a))[0] - at(t1)[0]) / s * .6 * (a > t1)
        if s > 1.7: I.append((y, lambda x=x, y=y, z=z, s=s, l=l * (1 - .5 * sink), a=roll(age) - roll(60), vx=d.dx * u + d.ax * v, vy=d.dy * u + d.ay * v, i=i: (st.shade(x + s * .4, y + s * .15, s * 1.25 * (1 - min(.5, z / 90)), s * .58 * (1 - min(.5, z / 90))), fused(st.at(y), x, y - z - s * .55, s, l, TURN(vx, vy, a) @ aim(POSE[i]), i))))
    return I


def TURN(vx, vy, th):
    """rolling towards (vx, vy) on the screen by the angle th; nothing at th = 0"""
    l = math.hypot(vx, vy) + 1e-6; v = np.array([vx / l, vy / l, 0]); u = np.array([0, 0, 1.0]); c, s = math.cos(th), math.sin(th); return np.eye(3) + (c - 1) * (np.outer(v, v) + np.outer(u, u)) + s * (np.outer(v, u) - np.outer(u, v))


@lru_cache(None)
def crown(dn):
    d = Dir(dn); B = []
    for i, (a, r_, h, ln, t0) in enumerate(STAND):
        c, s = math.cos(a), math.sin(a); w = 2.0 + h * .115; x, y = FX + c * r_ + 3 * d.dx, FY + s * r_ * K + 3 * d.dy; ln = ln + .14 * d.dx; B.append((Blade(x, y, h, w, ln, tip=.17 if h > 22 else .25, seed=400 + i * 7, tilt=.26 + .26 * s, dim=1 if i == 1 else 0, hit=1.15), t0, i))
        if h > 18: m = 1 if i % 2 else -1; B.append((Blade(x + w * 1.15 * m, y + 2, h * .46, w * .66, ln + .30 * m, tip=.22, seed=430 + i, tilt=.3, hit=1.15), t0 + 1, i + 3))
    return B


def stand(st, d, f, melt=0.0):
    """the upright crystals. f = frames since the burst, melt 0..1 = they shrink, the small ones first"""
    I = []
    for b, t0, i in crown(d.name):
        a = f - t0; g = shoot(a, b.hit) * (1 - clamp((melt - .05 - .035 * (i % 6)) / (.42 + b.ln * .010)) ** 1.15)
        if a >= 0 and g * b.ln > 2.5: I.append((b.y, lambda b=b, g=g, a=a: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, (3, 2, 1)[int(a)] if a < 3 else 0))))
    return I


@lru_cache(None)
def _mist(dn):
    """the bank of freezing mist that the burst throws out along the ground"""
    d = Dir(dn); A, B, P = Puffs(), Puffs(), Puffs(); surge(A, B, 1, FX, FY + 1, 13, 7.0, 8.4, 24, 11, seed=3); sq = 1 if abs(d.dy) < .1 else .78 if abs(d.dy) < .9 else .62
    for i, (u, v, z, r1, vz, b0, life) in enumerate(((2, 2, 8, 17, 1.0, 1.4, 8), (18, -12, 8, 14, .8, 2, 8.5), (14, 15, 9, 12, 1.2, 2, 8), (-13, -8, 7, 12, .8, 2, 7.4), (30, 3, 7, 12, .6, 2.6, 9), (4, -4, 20, 11, 1.4, 2.6, 7), (24, 18, 6, 10, .6, 3, 7.5), (-7, 14, 6, 10, .5, 2.4, 7))):
        u *= sq; x, y = d.P(u, v, z); q = d.P(u * .12, v * .12); P.add(b0, x, y, q[0] - FX, q[1] - FY - vz, r1 * .45, r1, 2.2, life, -1, 0, .86, .06, z=z * .4 + d.dy * u * .3, seed=i * 7 + 2 + ord(dn[0]), tear=.34)
    g = math.atan2(d.dy / K, d.dx); C = Chips(71).add(3, 5, FX, FY, z=(6, 20), ang=(g - 1.5, g + 1.5), sp=(3.5, 9), up=(2, 8), size=(1.15, 2.4), g=2.1, spread=9).add(3, 2, FX, FY, z=(6, 18), ang=(g + 1.6, g + 4.6), sp=(2.5, 6), up=(3, 8), size=(1.15, 2.0), g=2.1, spread=5); return A, B, P, C


def impact(st, d, f):
    A, B, P, C = _mist(d.name); w = (1.0, 1.0, .88, .74, .62, .52, .44, .36, .30, .25, .22, .20, .19, .18, .18, .18)[f]; st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY); Z = Z0 + 2; F = Fly(d)
    st.pool(FX + d.dx * 8, FY + d.dy * 8, 38 + 46 * w ** .6, GLOW, .60 * w); f < 9 and st.pool(FX, FY, 24 + 32 * w, (130, 214, 255), .30 * w)
    patch(st, (9, 16, 24, 30, 38, 60)[min(f, 5)]); split(st, clamp((f + 1.4) / 3.5), hot=1 if f < 8 else 0); A.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    if f < 7: x, y = d.P(U0 + STEP * 11); tail(st, d, 17 + f, 5 + f, (FX - x, FY - y), rel=-99, cut=f)
    lay = st.impact; x, y = FX, FY - Z
    if f < 4:                                                          # needles of white light, long beside short
        for i, (b, e, L) in enumerate(RAYS):
            v = vec(d, b, e); q = math.hypot(v[0], v[1]); L = L * (.62, 1.0, .80, .46)[f]; o = (4, 8, 26, 46)[f]
            if q > .25: needle3(lay, x + v[0] * (o + L), y + v[1] * (o + L), math.atan2(v[1], v[0]), L * q, (2.2, 2.6, 2.0, 1.3)[f], seed=50 + i, up=3, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=IC[3])
    M = d.spin(angle(5.4)) @ BASE
    if f == 0: stone(lay, x, y, RS * 1.05, M, 1.0, white=True)
    elif f < 3:                                                        # its crystals shoot out, farthest in the direction of the throw
        R = RS * (1.12, 1.22)[f - 1]; F_ = Fuse(x, y, 82); F_.rock(R, M, seed=8, faces=12, long=1.12, rime=.3)
        for o, s in LUMPS: p = M @ np.array(o) * R * (1, 1.25)[f - 1]; F_.rock(R * s, M, tuple(p), seed=57, faces=11, rime=.3)
        for i, (b, e, L, wd) in enumerate(BURST): v = vec(d, b, e); F_.ice(v * R * (.6, .84)[f - 1], v, L * (.80, .92)[f - 1], wd * (1, .92)[f - 1], i * 3 + 1, tip=.24, twist=i)
        F_.draw(lay, **(FLASH if f == 1 else {}))
    else:                                                              # they tear loose and fly on
        a = f - 3
        for i, (b, e, L, wd) in enumerate(BURST):
            v = vec(d, b, e); q = L * .62 + (10 + (i * 5) % 5) * (1 - .84 ** (a + 1)) / .16; z = Z + math.sin(e) * q * .78 - .55 * a * a; l = L * .70 * (1 - clamp((a - 1 - i % 3) / 3.5)); v2 = v + np.array([0, .10 * a, 0]); X, Y = d.P(math.cos(e) * math.cos(b) * q, math.cos(e) * math.sin(b) * q)
            if z > 1 and l > 4: st.shade(X, Y, l * .22, l * .12); shard(st.debris, X, Y - z, l, wd * .62 * (.5 + .5 * l / (L * .74)), v2, i * 3 + 1)
    P.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    I = stand(st, d, f)
    if f > 2: I += pieces(st, d, f - 1.6)
    depth(I); C.draw(st.debris, f, melt=3); B.draw(st.dissipate, f, fire=[], smoke=MISTC, rim=None); breath(st, f - NI, rel=10 - NI); return st


def breath(st, T, rel=None, stop=None, k=1.0):
    """cold mist creeps through the crystals"""
    P = {0: [], 1: []}
    for i, age, l, r in cyc(T, NR, 5, (13, 18), 66, rel, stop):
        u = age / l; a = i * 2.2 + r.uniform(-.5, .5); q = r.uniform(12, 24); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K + 2; sg = 1 if i % 2 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7
        for j in range(3): P[int(y > FY)].append((x + 8 * u * sg + (j - 1) * 5 * (.6 + .5 * u), y - 5 * u ** 1.3 - (0, 2.2, 0)[j] - j * u * sg, (2.8, 4.6, 3.2)[j] * r.uniform(.9, 1.15) * e * k, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.back, P[0], cols=MISTC, w=T / NR, seed=45); puffs(st.front, P[1], cols=MISTC, w=T / NR, seed=46)


def residue(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); b = math.sin(2 * math.pi * (T % NR) / NR); st.pool(FX, FY, 40, GLOW, (.20 + .03 * b) * (1 - gone)); patch(st, 999, gone); split(st, 1, heal=clamp(gone * 1.3)); depth(stand(st, d, 99, gone) + pieces(st, d, 60, clamp((gone - .25) / .6))); breath(st, T, stop=None if loop else 0, k=clamp(1.25 - 1.5 * gone))
    if loop:
        S = [b for b, *_ in crown(d.name)]
        for i, age, l, r in cyc(T, NR, 7, 6, 68): B_ = S[int(r.integers(len(S)))]; q = r.uniform(.35, 1); v = B_.R @ np.array([0, -B_.ln * q, 0]); x, y = B_.x + v[0], B_.y + v[1]; k = (0, 1, 2, 2, 1, 0)[int(age)]; L = st.dissipate; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])
    return st


# ------------------------------------------------------------------------------------------------ frames
def draw(anim, d, phase, f):
    if anim == 'area': return area_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly_start': return fly(st, d, f - NS, rel=-6)
    if phase == 'fly': return fly(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    if phase == 'residue': return residue(st, d, f)
    return residue(st, d, f, (f + 1) / NE_, False)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    up = {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'impact', 'debris', 'dissipate')}; hit = {'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 13}
    ev = {'launch': [(0, 'anticipation'), (2, 'release'), (HO, 'handover', {'starts_part': 'fly_start'}), (NL - 1, 'hand_clear')], 'fly_start': [(0, 'ground_hit')], 'fly': [(6, 'ground_hit')], 'impact': [(0, 'impact'), (3, 'stone_breaks'), (13, 'pieces_at_rest')], 'residue': [], 'residue_end': [(NE_ - 1, 'ground_clear')]}[phase]
    nxt = {'launch': 'fly_start', 'fly_start': 'fly', 'fly': 'impact', 'impact': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': up}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=U0, handover_ms=HO * 50, note='at handover_ms the game starts fly_start handover_px ahead of her feet and moves it at 210 px/s; launch plays on to its end (only the cold breath on her hand)')
    if phase in ('fly_start', 'fly'): m.update(collision=hit, speed_px_per_s=SPEED, px_per_frame=STEP, range_px=160, px_per_full_turn=STEP * N, height_px_per_frame=[round(WAY.hop(f - (NS if phase == 'fly_start' else 0)), 1) for f in range(PH[phase][0])], note='mist, hoarfrost and small crystals stand still in the world: move trail and ground only when the frame changes (10.5 px every 50 ms), or everything together')
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 34}, pieces_rest_px=[[round(u, 1), round(v, 1)] for u, v, *_ in _pieces(d.name)])
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 34})
    return m


VIEW = WAY.VIEW


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    t0, n = HO * 50, 11; t1 = t0 + n * 50; hit = U0 + STEP * n; at = lambda u: (d.dx * u, d.dy * u); e = t1 + NI * 50 + NR * 50
    return {'len': e + NE_ * 60 + 100, 'moments': [50, 100, 200, 300, 600, 850, 900, 1050, 1900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly_start', 'at': t0, 'until': t0 + NS * 50, 'pos': at(U0), 'vel': SPEED}, {'part': 'fly', 'at': t0 + NS * 50, 'until': t1, 'pos': at(U0 + STEP * NS), 'vel': SPEED}, {'part': 'impact', 'at': t1, 'pos': at(hit)}, {'part': 'residue', 'at': t1 + NI * 50, 'until': e, 'pos': at(hit)}, {'part': 'residue_end', 'at': e, 'pos': at(hit)}]}


# ================================================================================================ AREA (tier 2, 66 px): she slams a frosted stone down at her side, the ground freezes round her
# and a ring of fat slate blocks heaves up out of it into a jagged wall, rimed on top, icicles hanging off it, snow pushed out round its foot. It stands, then sinks back.
from III import AREA_HOLD, AREA_HERO, AREA_RIN, AREA_SNOW, AREA_HIT, area_hand, area_pt, area_hit, area_polar, area_clear, area_zone, area_start_ms, area_motes, area_palmice, Chips as AreaChips

AREA_R = 66
AREA_NS, AREA_NB, AREA_NF, AREA_NX = 4, 12, 16, 10
AREA_PH = {'start': (AREA_NS, AREA_HOLD, False), 'burst': (AREA_NB, 50, False), 'field': (AREA_NF, 100, True), 'field_end': (AREA_NX, 70, False)}      # every part per direction
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_PH, 'kind': 'ground_ring_eruption', 'body': 'cast_hold'}
VIEW = {**WAY.VIEW, 'area': ((300, 216), lambda dn: (150, 140))}      # a dict of its own: the fire rock's VIEW, which IE used to share, stays untouched
AREA_UP = -_DN                                                          # straight up, in screen axes
AREA_WALL = ((-118, 46, 9.0, 15, .24, -.22, 3), (-62, 46, 9.0, 14, .20, .26, 5), (-146, 45, 8.5, 13, .30, .14, 7), (-34, 45, 8.5, 14.5, .28, -.30, 9), (-90, 48, 9.0, 16, .20, .05, 27),
             (-173, 44, 8.0, 10.5, .40, -.25, 11), (-6, 44, 8.0, 12.5, .44, .22, 13), (153, 44, 7.5, 11.5, .50, .30, 15), (27, 44, 7.5, 9, .52, -.28, 17),
             (126, 44, 7.0, 7, .66, -.40, 19), (54, 44, 7.0, 8.5, .58, .34, 21), (101, 45, 7.5, 5.5, .85, .45, 23), (77, 47, 6.0, 7.5, .55, -.50, 25))
# one wall of fat slate blocks round her: (angle: 0 = east, + = toward us; true px out; half width; height in px when upright; lean out (radians); tilt to the side; seed).
# Tall behind her (the one straight behind is left out where it would hide her), low and broken in front
AREA_ROCK = [ROCK[0], ROCK[1], ROCK[3], ROCK[4], ROCK[5], RIME[3]]           # the wall's slate: dark sides against the pale frost, the rime on top
AREA_LIFT = (-1.62, -.55, .12, .04, -.02, 0.0)                          # a stone's middle over its rest height (in half heights), frame by frame after it breaks out


def _area_chest(d): return FX + 2 * d.dx, FY - 26


@lru_cache(None)
def _area_box(seed, ln, fl=.62, wd=1.0):
    """a fat block of slate in its own space: x up, y out from her, z along the wall. Flat faces, the top cut a little aslant, the upright edges knocked, one top corner broken off"""
    r = np.random.default_rng(seed); N, D = [], []
    def add(n, k): n = np.array(n, float); n /= np.linalg.norm(n); N.append(n); D.append(k * (ln * abs(n[0]) + fl * abs(n[1]) + wd * abs(n[2])))
    for n in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)): add(n, 1.0)
    add((1, r.uniform(-.25, .25), r.uniform(-.45, .45)), r.uniform(.95, .99))
    for sy in (1, -1):
        for sz in (1, -1): add((0, sy, sz), r.uniform(.90, .96))
    j = int(r.integers(4)); add((.9, (1, 1, -1, -1)[j] * .6, (1, -1, 1, -1)[j] * .8), r.uniform(.80, .88)); add((.7, .7, 0), .93); add((.7, -.7, 0), .95)
    return np.array(N), np.array(D)


def area_stone(lay, x, y, a, r, ln, sd, c, lean, tilt, g=1.0):
    """one fat block of slate on the ground at (x, y): its middle c px over the ground, leaning out by `lean` and to the side by `tilt`; rimed on top; icicles grown g (0..1) hang off its outer face"""
    e = math.radians(a); o = np.array([math.cos(e), 0, math.sin(e)]); u = np.array([0, -1.0, 0]); t = np.cross(u, o)
    M = CAM @ np.stack([u, o, t], 1) @ rotm(.25 * math.sin(sd * 1.3), tilt, lean); hh = r * ln; at = AREA_UP * c
    F = Fuse(x, y, int(hh * 2 + r * 3 + 14), floor=True)
    F.part(_area_box(sd, round(ln, 2), round(5.4 / r, 2)), r, M, tuple(at), reach=1.2 * ln + .9, mat=1, seed=sd, grain=.03, rime=.34 * min(1, ln / 1.6), vein=.02, roots=[((ln * 1.0, 0, 0), min(.75, .40 * ln))])
    if g > .06:
        dn = CAM @ (o * .72 - u * .69); fo = 5.4 / r; h0 = min(.80, max(.35, 1 - 2.2 / (r * ln)))      # icicles hang off the outer face, out and down
        for j, (z_, L, w) in enumerate(((-.55, 6.5, 1.3), (.10, 9.0, 1.5), (.62, 5.5, 1.2))):
            p = at + M @ (np.array([h0 * ln + .05 * j, fo * .96, z_]) * r); F.ice(tuple(p), dn, L * g * min(1.2, r / 7) + w, w, sd * 3 + j, tip=.16, sides=5, twist=sd * .4 + j)
        for sg in (1, -1):                                               # and spikes out of both ends, out to the side and a little up
            p = at + M @ (np.array([.55 * ln, fo * .4, .97 * sg]) * r); F.ice(tuple(p), CAM @ (t * sg * .62 + o * .62 + u * .30), 7.0 * g * min(1, ln / 1.2) + 1.2, 1.25, sd * 3 + 6 + sg, tip=.2, sides=5, twist=sd)
    F.draw(lay, rock=AREA_ROCK)


def _area_hh(vis, lean): return vis / 1.42 / max(.55, math.cos(lean)) / 1.0


def _area_rest(dn, a, q, r, vis, lean, tilt, sd):
    tmp = Lay(); x, y = area_pt(math.radians(a), q); hh = _area_hh(vis, lean); area_stone(tmp, x, y, a, r, hh / r, sd, hh * .82, lean, tilt); return tmp.on()


@lru_cache(None)
def area_layout(dn):
    """the blocks for one direction: one that would come within 6 px of her turns on round the ring (5 degrees at a time, up to 25, away from behind and before her), then a little out;
    if it is still not clear it is left out (so the wall stays open behind her). -> (angle, px out, half width, height in half widths, lean, tilt, seed, burst frame it heaves up)"""
    Z = area_zone(dn, 222); out = []; h0 = math.degrees(AREA_HIT[dn][0])
    for a0, q, r, vis, lean, tilt, sd in AREA_WALL:
        sg = 1 if math.cos(math.radians(a0)) >= 0 else -1; sg = -sg if a0 > 0 else sg; best = None
        for dq in (0, 3, 6):
            for k in range(6):
                if not (_area_rest(dn, a0 + 5 * k * sg, q + dq, r, vis, lean, tilt, sd) & Z).any(): best = (a0 + 5 * k * sg, q + dq); break
            if best: break
        if best:
            gap = abs((best[0] - h0 + 180) % 360 - 180); out.append(best + (r, _area_hh(vis, lean) / r, lean, tilt, sd, 1 + .13 * gap / 30))      # the wall heaves up from where the stone struck, round both ways
    return tuple(out)


def _area_lift(k): i = int(k); return AREA_LIFT[-1] if i >= len(AREA_LIFT) - 1 else lerp(AREA_LIFT[i], AREA_LIFT[i + 1], k - i)


def area_stones(st, d, f, melt=0.0, sink=0.0):
    """the wall, f = frames since the burst began (99: at rest). melt 0..1: the icicles go, sink 0..1: the blocks go back into the ground"""
    I = []
    for i, (a, q, r, ln, lean, tilt, sd, b) in enumerate(area_layout(d.name)):
        k = f - b
        if k < 0: continue
        x, y = area_pt(math.radians(a), q); hh = r * ln; s_ = clamp((sink - .04 * (i % 5)) / .8) ** 1.2; c = hh * (.82 + _area_lift(k)) - s_ * hh * 1.95
        if c < -hh * 1.05: continue
        ln_ = lean + .30 * (1 - clamp(k / 3)) + .15 * s_; g = (shoot(k - 1.5, 1.12) if k >= 1.5 else 0) * (1 - clamp((melt - .03 * (i % 4)) / .45)) ** 1.3
        sh = clamp(.3 + c / hh) * (1 - s_)
        I.append((y, lambda x=x, y=y, a=a, r=r, ln=ln, sd=sd, c=c, ln_=ln_, tilt=tilt, g=g, sh=sh: (sh > .05 and st.shade(x + r * .8, y + 1, r * 1.6 * sh, r * .7 * sh, .30), area_stone(st.at(y), x, y, a, r, ln, sd, c, ln_, tilt, g))))
    return I


def area_skirt(st, d, f, w=0.0, melt=0.0):
    """snow pushed out round the outside foot of the wall: one puffy body. Its far half lies behind the blocks, its near half in front of their feet. -> (back mask, front mask) of a picture to put"""
    P = []; h0 = AREA_HIT[d.name][0]
    for j in range(48):
        e = 2 * math.pi * j / 48 + .05 * math.sin(j * 2.3); gap = abs((math.degrees(e - h0) + 180) % 360 - 180); k = f - (1 + .13 * gap / 30); n = math.sin(j * 1.9) + .6 * math.sin(j * .7 + 1)
        if k < 0 or n < -1.0: continue
        push = clamp(k / 2.5) ** .6; q = 49 + 5 * push + 1.8 * math.sin(j * 1.7) + 2 * max(0, math.sin(e)); x, y = area_pt(e, q); r = (2.4 + 1.1 * (n + 1.6)) * (.45 + .55 * clamp(k / 1.5)) * (1 - .7 * melt) * (1 - .22 * max(0, math.sin(e)))
        up = 3 * math.sin(math.pi * clamp(k / 2)) if k < 2 else 0; P.append((x, y - r * .3 - up, r, 1.0))
        if k < 2 and j % 3 == 0: P.append((x + 2 * math.cos(e), y - r - 2 - 3 * k, r * .7 * (1 - k / 2.2), 1.0))       # thrown up as the blocks heave
    t = Lay(); puffs(t, P, cols=AREA_SNOW, w=w, seed=85, amp=1.3); m = t.on(); return t, m & (_gy < FY), m & (_gy >= FY)


def area_grit(st, k=1.0):
    """ice grit and frost bits scattered on the ground inside the wall"""
    if k <= .05: return
    R = np.random.default_rng(91); G = st.ground
    for j in range(46):
        e = R.uniform(0, 6.283); q = R.uniform(21, 40); x, y = area_pt(e, q)
        if R.uniform() > k: continue
        if j % 6 == 0: G.line([(x - 1.5, y), (x + 1.5, y - .8)], IC[2], 1); G.px(x + 1.5, y - .8, IC[4])
        else: G.px(x, y, (IC[3], IC[4], WHITE[3], RIME[3])[j % 4], 1 + (j % 5 == 1), 1)


@lru_cache(None)
def _area_fmap():
    Rr, A = area_polar(); v = A / (2 * math.pi) * 9; u = Rr / 8 * .3
    return Rr, wavp(61, u, v, 32, 9), wavp(62, u, v, 32, 9), wavp(63, _gx / 9, _gy / 7, 32, 32)


def area_floor(st, r, gone=0.0):
    """the frozen ground round her: pale rime with snow banked against the wall, a lit upper lip, loose snow past the edge. gone: it thaws from the edge and breaks into islands"""
    if r < 6 or gone >= .98: return
    Rr, n1, n2, n3 = _area_fmap(); ri = 16 + 2 * n1 + 8 * gone; ro = r * (1 + .04 * n1) + 3 * n2 + 1.5 * n3 - gone * (r * .25)
    on = (Rr > ri) & (Rr < ro) & (n3 + .5 * n1 > -3.2 + 5.4 * gone ** .9); on = cv2.medianBlur(on.astype(np.uint8), 5).astype(bool)
    if on.sum() < 8: return
    G = st.ground; up = on & ~np.roll(on, 1, 0); dn = on & ~np.roll(on, -1, 0)
    dr = on & (np.abs(Rr - 39) < 2.5 + 2 * n3) & (r > 40) & (n2 > -2 + 6 * gone); dr = cv2.medianBlur(dr.astype(np.uint8), 3).astype(bool)      # snow banked at the inner foot of the wall
    fl = (Rr >= ro) & (Rr < ro + 3 + 2 * n3) & ((_gx * 3 + _gy * 5) % 7 < 2) & ~on
    G.put(fl, RIME[1]); G.put(np.roll(dn, 1, 0) & ~on, RIME[0]); G.put(on, RIME[2]); G.put(on & (n3 < -.9), RIME[1]); G.put(on & (n3 > .8) & (Rr < ro - 3), RIME[3])
    G.put(dr, AREA_SNOW[3]); G.put(dr & ~np.roll(dr, 1, 0), AREA_SNOW[4]); G.put(dr & ~np.roll(dr, -1, 0), AREA_SNOW[2]); G.put(up & ~dr, WHITE[2]); G.put(dn, RIME[1])


def area_mark(st, d, k=1.0, g=1.0):
    """where the thrown stone struck at her side: a flake of hoarfrost with a little star of cracks and the bits of the stone"""
    tx, ty = area_hit(d)
    if k <= .03: return
    hoar(st.ground, tx, ty + 1, 7 * g, 3 + len(d.name), k)
    if k > .4:
        for j in range(5): e = .5 + j * 1.25 + .3 * math.sin(j * 3.1 + len(d.name)); l = (5, 8, 6, 9, 5)[j] * g; st.ground.line([(tx + math.cos(e) * 2, ty + math.sin(e) * 1.3), (tx + math.cos(e) * l, ty + math.sin(e) * l * K)], RIME[0], 1)


def area_spray(st, d, f):
    """grit of slate and snow thrown up where the stone struck and at the foot of each stone as it breaks out: single pixels on short arcs"""
    L = st.debris; tx, ty = area_hit(d); src = [(tx, ty, 1.0, 0.0, 10, 77 + len(d.name), 1.6)] + [(*area_pt(math.radians(a), q), b, math.radians(a), 5, sd, r * .4) for a, q, r, ln, lean, tilt, sd, b in area_layout(d.name)]
    for x0, y0, b, e, n, sd, w in src:
        k = f - b
        if not 0 <= k < 3.2: continue
        R = np.random.default_rng(sd * 13 + 5)
        for j in range(n):
            a = (R.uniform(0, 6.283) if n > 5 else e + R.uniform(-1.3, 1.3)); sp = R.uniform(1.4, 3.2); up = R.uniform(3, 6); t = k + .5
            x = x0 + math.cos(a) * (w + sp * t); y = y0 + math.sin(a) * (w + sp * t) * K - max(0, up * t - .9 * t * t)
            c = (ROCK[2], ROCK[4], AREA_SNOW[3], AREA_SNOW[4], IC[4])[j % 5]; L.px(x, y, c, 2 if j % 3 == 0 and k < 1.5 else 1, 1 if j % 2 else 2)


def area_startpart(st, d, f):
    """a frosted stone forms in her raised hand out of snow pulled in from the air"""
    ms = area_start_ms(f); hx_, hy_ = area_hand(d, f); lay = st.cast; tx, ty = area_hit(d); st.mark('release_point', tx, ty)
    area_motes(lay, hx_, hy_, f, 9 + len(d.name), cols=(AREA_SNOW[3], IC[4], RIME[3])); area_palmice(st, lay, hx_, hy_, f, (.3, .55, .8, 1.0)[f])
    cx, cy = _area_chest(d); u, v = hx_ - cx, hy_ - cy; n = math.hypot(u, v) or 1; s = (1.8, 2.6, 3.3, 3.8)[f]; x, y = hx_ + u / n * (s * .8 + 3), hy_ + v / n * (s * .8 + 3) - 1
    F = Fuse(x, y, int(s * 3 + 6)); F.rock(s, CAM @ rotm(.4 + .5 * f, .7 * f, .3), (0, 0, 0), 41 + len(d.name), faces=11, long=1.25, flat=.85, rime=.45, roots=[((0, -1.0, 0), .7)]); F.draw(lay)
    st.pool(x, y, 10 + 3 * f, GLOW, .16 + .05 * f)
    return area_clear(st, d, ms, area_start_ms(f + 1), hand=(hx_, hy_))


def area_burst(st, d, f):
    """0: she throws it down; 1: it strikes and breaks, the frost runs out; 1 - 3: the rings of stones heave up; 3 - 7: icicles grow on them"""
    st.mark('impact_center', FX, FY); ms = 222 + f * 50; tx, ty = area_hit(d); hx_, hy_ = d.hand
    area_floor(st, 58 * clamp((f - .2) / 2.2) ** .7); f >= 2 and area_grit(st, clamp((f - 1) / 3))
    if f == 0:
        ang = math.atan2(ty - hy_, tx - hx_); x, y = lerp(hx_, tx, .58), lerp(hy_, ty, .58)
        for w, c in ((2, COLD[2]), (1, COLD[4])): st.cast.line([(hx_ + math.cos(ang) * 4, hy_ + math.sin(ang) * 4), (x - math.cos(ang) * 4, y - math.sin(ang) * 4)], c, w)
        F = Fuse(x, y, 20); F.rock(4.2, CAM @ rotm(2.4, 2.1, .3), (0, 0, 0), 41 + len(d.name), faces=11, long=1.25, flat=.85, rime=.45, roots=[((0, -1.0, 0), .7)]); F.draw(st.at(y)); st.pool(x, y, 14, GLOW, .3)
    else:
        area_mark(st, d, 1.0, min(1, .4 + .3 * f))
        L = (.0, .55, .38, .26, .18, .12, .08, .05)[f] if f < 8 else 0; L and st.pool(tx, ty, 24, GLOW, L); f < 3 and st.pool(tx, ty, 10, (210, 240, 255), (.4, .22)[f - 1])
        for a, q, r, ln, lean, tilt, sd, b in area_layout(d.name):
            k = f - b
            if 0 <= k < 4: x, y = area_pt(math.radians(a), q); st.pool(x, y, 10 + r * 2, GLOW, (.26, .17, .10, .05)[int(k)])
        area_spray(st, d, f)
    t, mb, mf = area_skirt(st, d, f); st.back.put(mb, t.a[..., :3][mb])
    depth(area_stones(st, d, f)); st.front.put(mf, t.a[..., :3][mf])
    return area_clear(st, d, ms, ms + 50, hand=(hx_, hy_) if f == 0 else None)


def area_field(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); Lo = area_layout(d.name)
    area_floor(st, 58, clamp((gone - .1) / .9)); area_grit(st, 1 - clamp((gone - .2) / .5)); area_mark(st, d, 1 - clamp((gone - .55) / .45))
    t, mb, mf = area_skirt(st, d, 99, 0.0, clamp((gone - .12) / .8)); st.back.put(mb, t.a[..., :3][mb])
    depth(area_stones(st, d, 99, melt=clamp(gone / .6), sink=clamp((gone - .2) / .75))); st.front.put(mf, t.a[..., :3][mf]); area_mist(st, d, T, stop=None if loop else 0, k=1 - gone)
    if loop:
        for i, age, l, r_ in cyc(T, AREA_NF, 6, 5, 74):
            a, q, r, ln, lean, tilt, sd, b = Lo[int(r_.integers(len(Lo)))]; x, y = area_pt(math.radians(a) + r_.uniform(-.06, .06), q + r_.uniform(2, 5)); y -= r * ln * r_.uniform(.5, 1.3)
            k = (0, 1, 2, 1, 0)[int(age)]; L = st.dissipate; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])
    return area_clear(st, d)


def area_mist(st, d, T, stop=None, k=1.0):
    """cold mist creeps from the feet of the stones"""
    if k <= .02: return
    P = {0: [], 1: []}; Lo = area_layout(d.name)
    for i, age, l, r in cyc(T, AREA_NF, 7, (10, 14), 79, None, stop):
        a, q, rr, ln, lean, tilt, sd, b = Lo[(i * 5) % len(Lo)]; u = age / l; e = math.sin(math.pi * (u * .92 + .06)) ** .7; sg = 1 if i % 2 else -1; x0, y0 = area_pt(math.radians(a), q + 8 + 6 * u)
        for jj in range(3): P[int(y0 > FY)].append((x0 + 6 * u * sg + (jj - 1) * 4 * (.6 + .5 * u), y0 + 1 - 3 * u ** 1.3 - (0, 2, 0)[jj], (2.6, 3.8, 2.8)[jj] * e * k, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.back, P[0], cols=MISTC, w=T / AREA_NF, seed=83); puffs(st.front, P[1], cols=MISTC, w=T / AREA_NF, seed=84)


def area_draw(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AREA_R, FY)
    if phase == 'start': return area_startpart(st, d, f)
    if phase == 'burst': return area_burst(st, d, f)
    if phase == 'field': return area_field(st, d, f)
    return area_field(st, d, f * AREA_NF / AREA_NX, (f + 1) / AREA_NX, False)


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AREA_R, 'radius_y_px': round(AREA_R * K)}
    ev = {'start': [(0, 'anticipation'), (2, 'damage_pulse', {'ring_px': 33})], 'burst': [(0, 'release'), (0, 'damage_pulse', {'ring_px': 66}), (1, 'impact'), (1, 'wall_up'), (7, 'at_rest')],
          'field': [], 'field_end': [(AREA_NX - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'field', 'field': 'field_end', 'field_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AREA_RIN}
    if phase == 'start': m.update(kiana_animation='cast_area', release_point_offset=[round(a - b) for a, b in zip(area_hit(d), (FX, FY))], note='a frosted stone forms in her raised hand (cast_area frames 0 - 3). The game rings (33 px at 100 ms, 66 px at 250 ms) sit in start frame 2 and burst frame 0.')
    else: m.update(stones=[{'offset_from_feet': [round(x - FX), round(y - FY)], 'half_width_px': r, 'height_px': round(2 * r * ln * .91)} for x, y, r, ln in ((*area_pt(math.radians(a), q), r, ln) for a, q, r, ln, lean, tilt, sd, b in area_layout(d.name))],
                   note='burst frame 0 is the frame her arm comes down (222 ms): the stone flies to her side, strikes on frame 1, and the wall of slate blocks heaves up on frames 1 - 3, from where it struck round both ways. Pictures only: IE places no terrain.')
    return m


def area_timeline(d):
    t0 = area_start_ms(AREA_NS); t1 = t0 + AREA_NB * 50; t2 = t1 + 1200
    return {'len': t2 + AREA_NX * 70 + 250, 'moments': [100, 200, 250, 300, 372, 472, 772, 1600, t2 + 420], 'hero': AREA_HERO,
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'field', 'at': t1, 'until': t2}, {'part': 'field_end', 'at': t2}]}
