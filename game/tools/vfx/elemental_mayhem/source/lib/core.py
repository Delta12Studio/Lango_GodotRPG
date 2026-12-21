"""STRICT PIXEL ART plumbing: every pixel is a flat palette colour. No blur, no alpha, no blending.
Light on the floor = whole steps along one sandstone ramp. Shapes are cleaned into pixel clusters.
Spell looks (shapes, impacts, cast circles, slashes) live in spells/<KEY>.py and are never shared."""
import math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, binary_dilation, median_filter, label
from scipy.spatial import ConvexHull

W, H = 448, 448                 # working canvas of the directional set: hero feet at (224, 262)
K = 0.62                      # ground-plane squash of the low 3/4 camera
NAVY = (9, 8, 24)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W].astype(np.float32)


def hx(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def lerp(a, b, t):
    return a + (b - a) * t


def seg(f, a, b):
    """progress 0..1 of frame f through [a,b]"""
    return clamp((f - a) / float(b - a)) if b != a else float(f >= a)


def eout(t, p=3):
    return 1 - (1 - t) ** p


def ein(t, p=2):
    return t ** p


def back(t, s=1.9):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


# ---------------------------------------------------------------- noise
def _fbm(seed, n=256, octs=(4, 8, 16, 32), gain=0.55):
    r = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    amp = 1.0
    for o in octs:
        g = r.random((o, o)).astype(np.float32)
        t = np.arange(n) * o / n
        i = t.astype(int)
        fr = t - i
        fr = fr * fr * (3 - 2 * fr)
        j = (i + 1) % o
        a = g[np.ix_(i, i)]; b = g[np.ix_(i, j)]; c = g[np.ix_(j, i)]; d = g[np.ix_(j, j)]
        fx = fr[None, :]; fy = fr[:, None]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        amp *= gain
    out -= out.min()
    return out / out.max()


N1, N2, N3 = _fbm(11, octs=(4, 8)), _fbm(23, octs=(4, 8)), _fbm(37, octs=(4, 8), gain=.6)   # low octaves only: big clean shapes


def noise(tex, x, y, s=1.0):
    return tex[(np.asarray(y * s).astype(np.int32)) & 255, (np.asarray(x * s).astype(np.int32)) & 255]


def _voronoi(seed, cells=14, n=256):
    r = np.random.default_rng(seed)
    g = np.arange(cells) * n / cells
    px = (g[None, :] + r.random((cells, cells)) * n / cells * .9).ravel()
    py = (g[:, None] + r.random((cells, cells)) * n / cells * .9).ravel()
    yy, xx = np.mgrid[0:n, 0:n]
    d1 = np.full((n, n), 1e9); d2 = np.full((n, n), 1e9); idx = np.zeros((n, n), int)
    for i in range(len(px)):
        dx = np.abs(xx - px[i]); dx = np.minimum(dx, n - dx)
        dy = np.abs(yy - py[i]); dy = np.minimum(dy, n - dy)
        d = np.hypot(dx, dy)
        m = d < d1
        d2 = np.where(m, d1, np.minimum(d2, d))
        idx = np.where(m, i, idx)
        d1 = np.where(m, d, d1)
    return (d2 - d1).astype(np.float32), (idx * 0.618 % 1).astype(np.float32)


VOR, VID = _voronoi(5)


# ---------------------------------------------------------------- canvas
# THE GAME'S SAND (training ground, cut from the style reference). Steps 4-6 are the tile's own tones, 0-3 its shade, 7-10 light.
# Floor pixels store a step, never a blended colour.
FLOOR = np.array([hx(c) for c in ('#241730', '#3f2a40', '#5d4250', '#6f5158', '#a27e4e', '#c09b61', '#cfab6b', '#dcbb7a', '#eacd8c', '#f6e2a8', '#fff5d3')], np.uint8)
DAY = 5                                                   # the step the sand rests on in daylight
# the sand grain: a darker and a lighter speck of the SAME light level, as in the game's tile. Steps 3-7 only; deep shade and hot light stay clean.
GRAIN = np.stack([FLOOR, FLOOR, FLOOR]).astype(int)
for _i, _d in ((1, 3), (2, 4), (3, 6), (4, 8), (5, 9), (6, 8), (7, 6)): GRAIN[0, _i] -= (_d, _d, _d // 2); GRAIN[2, _i] += (_d // 2 + 1, _d // 2 + 1, 1)
GRAIN = GRAIN.astype(np.uint8)


class Canvas:
    def __init__(self, base):
        self.p = np.zeros((H, W, 3), np.uint8)
        self.base = base                                  # floor steps
        self.fl = np.ones((H, W), bool)                   # still bare floor?
        self.up = np.zeros((H, W), np.int16)              # light steps
        self.dn = np.zeros((H, W), np.int16)              # shadow / scorch steps
        self.sp = np.zeros((H, W), bool)                  # a character sprite on top? (sprites do not glow)
        self.bare = False                                 # True = leave the characters out (render.py needs the empty ground for the loop)
        self.act = []; self.tag = None                    # who was drawn where: (name, lying down?, feet, box, mask, colours), for the loop
        self.key = ''                                     # spell key: decides the glow colours

    def put(self, mask, col, x0=0, y0=0):
        h, w = mask.shape
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if X1 <= X0 or Y1 <= Y0: return
        m = mask[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        self.p[Y0:Y1, X0:X1][m] = col
        self.fl[Y0:Y1, X0:X1][m] = False; self.sp[Y0:Y1, X0:X1][m] = False

    def _ell(self, x, y, rx, ry):
        x, y = round(x), round(y)
        return ((XX - x) / max(rx, .5)) ** 2 + ((YY - y) / max(ry, .5)) ** 2 <= 1

    def light(self, x, y, r, n=3):
        """stepped light pool on the ground: hard-edged ellipses, each one ramp step brighter"""
        if r < 3: return
        for i in range(n):
            q = r * (1 - i / (n + .35))
            m = self._ell(x, y, q, q * K)
            self.up[m] = np.maximum(self.up[m], i + 1)

    def shadow(self, x, y, rx, ry, a=3):
        m = self._ell(x, y, rx, ry); self.dn[m] = np.maximum(self.dn[m], 1 if a <= 3 else 2)

    def scorch(self, mask, n=2):
        self.dn[mask] = np.maximum(self.dn[mask], n)

    def poly(self, pts, col, outline=None):
        m, x0, y0 = polymask(pts)
        if m is None: return
        if outline is not None: self.put(binary_dilation(m) & ~m, outline, x0, y0)
        self.put(m, col, x0, y0)

    def line(self, pts, col, w=1):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; pad = w + 1
        x0, y0 = int(math.floor(min(xs))) - pad, int(math.floor(min(ys))) - pad
        x1, y1 = int(math.ceil(max(xs))) + pad + 1, int(math.ceil(max(ys))) + pad + 1
        if x1 < 0 or y1 < 0 or x0 > W or y0 > H: return
        im = Image.new('1', (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(im).line([(round(x - x0), round(y - y0)) for x, y in pts], fill=1, width=w)
        self.put(np.array(im), col, x0, y0)

    def disc(self, x, y, rx, ry, col):
        x0, y0 = int(x - rx) - 1, int(y - ry) - 1
        yy, xx = np.mgrid[y0:int(y + ry) + 2, x0:int(x + rx) + 2]
        self.put(((xx - x) / max(rx, .5)) ** 2 + ((yy - y) / max(ry, .5)) ** 2 <= 1, col, x0, y0)

    def px(self, x, y, col, w=1, h=None):
        x, y = int(round(x)), int(round(y)); h = h or w
        if -w < x < W and -h < y < H: self.put(np.ones((h, w), bool), col, x, y)

    def bands(self, F, levels, cols, clean=6):
        """field -> flat colour clusters. Smooth first, then step, then drop stray specks."""
        on = F > 0
        if not on.any(): return
        ys, xs = np.nonzero(on)
        a, b, c, d = max(0, ys.min() - 4), min(H, ys.max() + 5), max(0, xs.min() - 4), min(W, xs.max() + 5)
        f = gaussian_filter(F[a:b, c:d], .85)
        q = np.zeros(f.shape, np.uint8)
        for l in levels: q += (f > l).astype(np.uint8)
        q = median_filter(q, 3)
        if clean: q = despeck(q, clean)
        for i, col in enumerate(cols): self.put(q == i + 1, col, c, a)

    def sprite(self, rgba, x, y):
        self.put_rgba(rgba, int(round(x)), int(round(y)))

    def put_rgba(self, a, x, y):
        if self.bare: return
        h, w = a.shape[:2]
        X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if X1 <= X0 or Y1 <= Y0: return
        s = a[Y0 - y:Y1 - y, X0 - x:X1 - x]; m = s[..., 3] > 0
        self.p[Y0:Y1, X0:X1][m] = s[..., :3][m]; self.fl[Y0:Y1, X0:X1][m] = False; self.sp[Y0:Y1, X0:X1][m] = True
        if self.tag: self.act.append((*self.tag, (X0, Y0, X1, Y1), m.copy(), s[..., :3].copy()))

    def glow(self, out):
        """the game's magic glow, in hard pixel steps: hot effect pixels tint the sand round them (3 clear bands, one or two element colours)"""
        T = [] if set(self.key) == {'E', 'W'} else [GLOWS[k] for k in dict.fromkeys(self.key) if k in GLOWS]; em = ~self.fl & ~self.sp
        if not T or not em.any(): return out
        c = self.p.astype(np.float32); hi, lo = c.max(-1), c.min(-1); sat = (hi - lo) / 255; steel = (self.p == hx('#e7f6f8')).all(-1) | (self.p == hx('#b9d6f2')).all(-1); hot = em & ~steel & (hi > 190) & ((sat > .42) | (lo > 205))
        if hot.sum() < 12: return out
        a = hot.astype(np.float32); I = np.maximum(gaussian_filter(a, 4.5) * 1.5, gaussian_filter(a, 11) * 2.1)
        S = [gaussian_filter(np.where(hot, np.clip(1.15 - np.abs(c - t[1]).sum(-1) / 330, 0, 1), 0).astype(np.float32), 9) for t in T]; who = np.argmax(S, 0)
        dusk = self.base < DAY; q = (I > .16).astype(int) + (I > .34) + (I > .58); self.near = q > 0; q[(q == 0) & (self.up > 0)] = 0 if getattr(self, 'lit', None) is not None else 4; g = self.fl & (q > 0)
        if len(T) > 1: far = np.argmax([gaussian_filter(x, 30) for x in S], 0); who = np.where(np.max(S, 0) > .02, who, far)
        l = (out.astype(np.float32) * (.3, .5, .2)).sum(-1) / 255
        for i, t in enumerate(T):                         # the sand keeps its light and dark, but takes the element's hue
            for n, k, up in ((1, .38, .05), (2, .58, .12), (3, .74, .22), (4, .45, 0)):
                m = g & (q == n) & (who == i)
                if not m.any(): continue
                v = np.clip(l[m] + up, 0, 1)[:, None]; r = np.where(v < .5, t[0] + (t[1] - t[0]) * v * 2, t[1] + (t[2] - t[1]) * (v * 2 - 1)); k = np.interp(self.up[m], (1, 2, 3, 5), (.26, .48, .68, .80)) if n == 4 and t[1][2] > t[1][0] - 1 else (np.maximum(k, np.interp(self.up[m], (0, 1, 2, 3, 5), (0, .26, .48, .68, .80))) if t[1][2] > t[1][0] - 1 else np.full(m.sum(), k)); kk = np.where(dusk[m], k, k * .55)[:, None]
                out[m] = (out[m] + (r - out[m]) * kk).astype(np.uint8) & 0xFC
        # rim light: the sprite edge that faces the magic takes its colour (1 px)
        gy, gx = np.gradient(gaussian_filter(a, 9)); near = self.sp & (gaussian_filter(a, 7) > (.10 if dusk.any() else .16))
        if near.any():
            big = np.hypot(gx, gy) + 1e-9
            for ax, d, g_ in ((1, 1, gx), (1, -1, -gx), (0, 1, gy), (0, -1, -gy)):
                e = near & ~np.roll(self.sp, -d, ax) & (g_ / big > .62)
                for i, t in enumerate(T): out[e & (who == i)] = (t[1] * .55 + t[2] * .45).astype(np.uint8) & 0xFC
        return out

    def hue(self):
        """which sand ramp the light pools use: None = warm"""
        k = set(self.key); return LITSAND['I'] if k & {'I', 'W'} and k <= {'I', 'E', 'W'} and k != {'E', 'W'} else LITSAND['L'] if k == {'L'} else None

    def finish(self, shake=(0, 0), remap=None):
        up = np.where(self.base < DAY, np.array([0, 1, 2, 3, 5, 6])[np.clip(self.up, 0, 5)], np.array([0, 1, 2, 3, 4, 5])[np.clip(self.up, 0, 5)])      # the outer edge of a light pool is only one step: no hard plate
        st = np.clip(self.base + up - np.where(up > 0, self.dn // 2, self.dn), 0, len(FLOOR) - 1)
        out = np.where(self.fl[..., None], GRAIN[grain(), st], self.p)
        self.lit = self.hue()
        if remap is None and self.lit is not None:        # cold or violet light: the sand takes that hue, a little at the rim of the pool, fully in its middle (mixed with the UNLIT sand, so no khaki ring)
            m = self.fl & (self.up > 0); u = np.clip(self.up, 0, 5); k = (np.array([0, .46, .78, 1, 1, 1])[u] * np.where(self.base < DAY, 1, .62))[..., None]
            w = GRAIN[grain(), np.clip(self.base - self.dn, 0, 10)].astype(int); c = self.lit[st].astype(int) + np.array([(-7, -6, -4), (0, 0, 0), (5, 5, 3)])[grain()]; out[m] = np.clip(w + (c - w) * k, 0, 255)[m]
        self.near = None
        if remap is None: out = self.glow(out)
        if remap is None and self.lit is None:            # warm light: the outermost ring is only a hint on the tier 2 and 3 dusk, never a plate
            m = self.fl & (self.up == 1) & (self.base < DAY - 1)
            if self.near is not None: m &= ~self.near
            if m.any(): w = GRAIN[grain(), np.clip(self.base - self.dn, 0, 10)].astype(int); k = np.where(self.base == DAY - 2, .45, .7)[..., None]; out[m] = (w + (out - w) * k).astype(np.uint8)[m]
        if remap is not None:                             # impact frame: whole picture -> few flat colours
            l = (out.astype(int) * (3, 5, 2)).sum(-1) / 2550.0
            out = np.array(remap, np.uint8)[np.clip((l * len(remap)).astype(int), 0, len(remap) - 1)]
        sx, sy = int(shake[0]), int(shake[1])
        if sx or sy:
            was = out; out = np.roll(out, (sy, sx), (0, 1))      # the strip that slides in keeps the picture that was there: no smeared rows
            if sx > 0: out[:, :sx] = was[:, :sx]
            if sx < 0: out[:, sx:] = was[:, sx:]
            if sy > 0: out[:sy] = was[:sy]
            if sy < 0: out[sy:] = was[sy:]
        return out.copy()


def polymask(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = int(math.floor(min(xs))) - 2, int(math.floor(min(ys))) - 2
    x1, y1 = int(math.ceil(max(xs))) + 3, int(math.ceil(max(ys))) + 3
    if x1 < 0 or y1 < 0 or x0 > W or y0 > H or x1 - x0 > 1500 or y1 - y0 > 1500: return None, 0, 0
    im = Image.new('1', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).polygon([(round(x - x0), round(y - y0)) for x, y in pts], fill=1, outline=1)
    return np.array(im), x0, y0


def despeck(q, n):
    """remove loose blobs smaller than n pixels"""
    lb, k = label(q > 0)
    if k:
        sz = np.bincount(lb.ravel()); q = np.where(sz[lb] < n, 0, q)
    return q


# the sand under cold and under violet light, step by step
LITSAND = {k: np.array([hx(c) for c in v.split()], np.uint8) for k, v in {'I': '#211d42 #2d2c5a #3f4578 #536096 #6a7fae #829dc2 #9cb9d2 #b6d0de #cbe0e8 #e2f1f3 #ffffff', 'L': '#150c2e #251648 #3a2364 #513480 #6b479c #8961b8 #a67dd0 #bf9ae2 #d4b6f0 #e6d0fa #ffffff'}.items()}

# glow colours per element letter in the spell key (earth does not glow)
GLOWS = {k: np.array([hx(c) for c in v.split()], np.float32) for k, v in {'F': '#3c1420 #e8742a #ffe2a0', 'L': '#24104a #9a55ea #f0dcff', 'I': '#1e3260 #6cb4e0 #f2fcff', 'W': '#142a62 #3f8ede #dcf2ff'}.items()}      # dark, mid, bright
_g = []


def grain():
    if not _g:
        q = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'game', 'sand_steps.npy')); _g.append(np.tile(q, (H // 16 + 1, W // 16 + 1))[:H, :W].astype(int))
    return _g[0]


def make_floor(seed=3, dim=0):
    """the light level of every floor pixel. dim = how many steps the light has gone down (the arena darkens while a big spell lasts)"""
    return np.full((H, W), DAY - dim, np.int16)


def dimming(f, n, tier):
    """lights down for the cast, back up at the very end: tier 1 one step, tier 2 two steps, tier 3 three steps"""
    top = (0, 1, 2, 3)[tier]
    return int(min(top, max(0, f - 0), max(0, n - 2 - f)))


# ---------------------------------------------------------------- shapes
class Field:
    """builds flame silhouettes out of soft primitives; Canvas.bands() turns them into flat clusters"""
    def __init__(self): self.f = np.zeros((H, W), np.float32)

    def blob(self, x, y, r, v=1.0, sy=1.0):
        if r < .6: return
        ry = r * sy
        x0, x1, y0, y1 = max(0, int(x - r)), min(W, int(x + r) + 2), max(0, int(y - ry)), min(H, int(y + ry) + 2)
        if x1 <= x0 or y1 <= y0: return
        a = np.clip(1 - np.hypot(XX[y0:y1, x0:x1] - x, (YY[y0:y1, x0:x1] - y) / sy) / r, 0, 1) * v
        s = self.f[y0:y1, x0:x1]; np.maximum(s, a, out=s)

    def tongue(self, x, y, h, w, ang=-math.pi / 2, curl=0.0, v=1.0, n=14, belly=.22):
        """teardrop lick: narrow root, full belly, long whip tip"""
        if h < 2 or w < .6: return
        a, st = ang, h / n
        for i in range(n):
            s = i / (n - 1)
            r = w * (math.sin(math.pi * min(1, (s + .12) / (belly * 2 + .12)) / 1.0) if s < belly else ((1 - s) / (1 - belly)) ** .9) + 1.0
            r = max(r, w * .62 * (1 - s) + 1.0)
            self.blob(x, y, r * 1.12, v * (1 - .42 * s))
            a += curl * (s + .25) / n * 1.5; x += math.cos(a) * st; y += math.sin(a) * st

    def sway(self, t, amp=3.0, sc=4.0, rise=9.0):
        nx = noise(N1, XX, YY + t * rise, sc) - .5; ny = noise(N2, XX + 40, YY + t * rise, sc) - .5
        self.f = self.f[np.clip(YY + ny * amp, 0, H - 1).astype(np.int32), np.clip(XX + nx * 2 * amp, 0, W - 1).astype(np.int32)]
        return self


def puff(cv, x, y, r, ramp, ph=0.0, hole=0.0, off=(-.20, -.26)):
    """one lobe of smoke / fireball: stacked offset discs = flat crescents. ramp: rim -> light.
    hole 0..1 eats it away from below so it breaks into clean crescents, not noise."""
    if hole > .86: return
    r *= 1 - .5 * hole                                     # dying smoke shrinks while it is eaten
    if r < 1.8: return
    x, y = round(x), round(y); R = int(r * 1.2) + 2
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    th = np.arctan2(yy, xx); lump = 1 + .07 * np.sin(3 * th + ph) + .05 * np.sin(5 * th + ph * 2.3)
    q = np.zeros(xx.shape, np.uint8); n = len(ramp)
    for i in range(n):
        s = i / max(1, n - 1)
        q[np.hypot(xx - off[0] * r * s * 1.5, yy - off[1] * r * s * 1.5) <= r * (1 - .74 * s) * lump] = i + 1
    if hole > 0:
        hr = r * 1.25 * hole; a = ph * 1.7
        q[np.hypot(xx - .35 * r * math.cos(a), yy - r * (.75 - .55 * hole)) < hr] = 0
    q = despeck(median_filter(q, 3) if r > 4 else q, 4)
    for i, c in enumerate(ramp): cv.put(q == i + 1, c, x - R, y - R)


class Chunk:
    """solid object from shaded faces. Adds chipped tone edges, catch-lights and an outline, then cleans clusters."""
    def __init__(self): self.f = []

    def face(self, pts, sh): self.f.append((pts, sh)); return self

    def draw(self, cv, pal, outline=NAVY, seed=0, rough=.16, hi=True):
        P = [p for f, _ in self.f for p in f]
        x0 = int(min(p[0] for p in P)) - 3; y0 = int(min(p[1] for p in P)) - 3
        w = int(max(p[0] for p in P)) + 4 - x0; h = int(max(p[1] for p in P)) + 4 - y0
        if w < 1 or h < 1 or w > 600 or h > 600: return None
        S = np.full((h, w), -1.0, np.float32)
        for pts, sh in self.f:
            im = Image.new('1', (w, h), 0)
            ImageDraw.Draw(im).polygon([(round(px - x0), round(py - y0)) for px, py in pts], fill=1, outline=1)
            S[np.array(im)] = sh
        return shade_out(cv, S, x0, y0, pal, outline, seed, rough, hi)


def shade_out(cv, S, x0, y0, pal, outline, seed, rough, hi):
    h, w = S.shape; m = S >= 0; n = len(pal)
    yy, xx = np.mgrid[0:h, 0:w]
    big = min(h, w) > 14
    v = S + ((noise(N3, xx + seed * 37, yy + seed * 91, 9 if big else 14) - .5) * rough * 2 if rough else 0)
    q = np.clip((v * n).astype(int), 0, n - 1)
    if big: q = np.where(m, median_filter(np.where(m, q, 0), 3), 0)
    if hi:
        up = np.zeros_like(m); up[1:, 1:] = m[:-1, :-1]
        rim = m & ~up & (S > .34)                           # catch-light on the top-left silhouette
        dr = np.zeros_like(S); dr[:-1, :-1] = S[1:, 1:]
        edge = m & (S - dr > .2) & (dr >= 0) & (S > .4)     # lit plane meeting a dark one
        q = np.where(rim | edge, np.minimum(q + 1, n - 1), q)
        dn = np.zeros_like(m); dn[:-1, :-1] = m[1:, 1:]
        q = np.where(m & ~dn, np.maximum(q - 1, 0), q)
    if outline is not None: cv.put(binary_dilation(m) & ~m, outline, x0, y0)
    for i, c in enumerate(pal): cv.put(m & (q == i), c, x0, y0)
    return m


# ---------------------------------------------------------------- tumbling rocks
def rot(ax, ay, az):
    ca, sa, cb, sb, cc, sc = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    X = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]); Y = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Z = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Z @ Y @ X


LIGHT = np.array([-.55, -.70, .46]); LIGHT = LIGHT / np.linalg.norm(LIGHT)


class Rock:
    """few big planes, so each one reads as a hand-placed cluster; cracks are surface paths that tumble with it"""
    def __init__(self, seed, n=14, stretch=(1, 1, 1), rough=.34, cracks=7, crack_len=6, step=.26, kink=.75, dark=0.0):
        r = np.random.default_rng(seed)
        v = r.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
        for _ in range(14):
            d = v[:, None] - v[None]; l = np.linalg.norm(d, axis=2) + 1e-6
            v += (d / l[..., None] ** 3).sum(1) * .02; v /= np.linalg.norm(v, axis=1)[:, None]
        v = v * r.uniform(1 - rough, 1, (n, 1)) * np.array(stretch); h = ConvexHull(v)
        self.v, self.tri, self.eq, self.seed = v, h.simplices, h.equations, seed
        self.dark = dark; self.nrm = h.equations[:, :3]; self.tint = r.uniform(-.08, .08, len(self.tri)); self.cracks = []
        for _ in range(cracks):
            d = r.normal(size=3); d /= np.linalg.norm(d); g = r.normal(size=3); path = []
            for _ in range(crack_len):
                path.append(self._surf(d)); g = g * (1.35 - kink) + r.normal(size=3) * kink
                d = d + g * step; d /= np.linalg.norm(d)
            self.cracks.append(np.array(path))

    def _surf(self, d):
        dn = self.eq[:, :3] @ d
        return d * np.where(dn > 1e-6, -self.eq[:, 3] / np.maximum(dn, 1e-6), 1e9).min()

    def draw(self, cv, x, y, R, M, pal, outline=NAVY, vein=None, w=2, rough=.16):
        v = self.v @ M.T * R; nr = self.nrm @ M.T; x, y = round(x), round(y); c = Chunk()
        for i in np.nonzero(nr[:, 2] > .02)[0]:
            c.face([(x + v[j, 0], y + v[j, 1]) for j in self.tri[i]], clamp(.40 - self.dark + .66 * float(nr[i] @ LIGHT) + self.tint[i], .02, .98))
        c.draw(cv, pal, outline, self.seed, rough if R > 8 else 0)
        if vein:
            for path in self.cracks:
                q = path @ M.T * R; run = []
                for p in list(q) + [None]:
                    if p is not None and p[2] > R * .12: run.append((x + p[0] * .95, y + p[1] * .95)); continue
                    if len(run) > 1:
                        if w > 1: cv.line(run, vein[0], w)
                        cv.line(run[:-1] if len(run) > 2 and w > 1 else run, vein[1], max(1, w - 1))
                    run = []


class Boulder:
    """craggy mass: overlapping lumps with black crevices between them, bites torn open to the molten core"""
    def __init__(self, seed, lumps=5, wounds=2):
        r = np.random.default_rng(seed); self.parts = [(np.zeros(3), Rock(seed, n=13, rough=.36, cracks=4, crack_len=7, step=.24, kink=.45, dark=.06), .88)]
        for i in range(lumps):
            a = i * 2.4 + r.uniform(0, .6); z = 1 - 2 * (i + .5) / lumps; q = math.sqrt(1 - z * z); d = np.array([q * math.cos(a), q * math.sin(a), z])
            self.parts.append((d * r.uniform(.36, .47), Rock(seed * 10 + i, n=10, rough=.42, cracks=2, crack_len=5, step=.28, kink=.4, dark=.03), r.uniform(.50, .64)))
        self.w = []
        for i in range(wounds):
            d = r.normal(size=3); d /= np.linalg.norm(d); self.w.append((d, r.uniform(.75, 1.2, 8)))

    def draw(self, cv, x, y, R, M, pal, vein, w=2, outline=NAVY, hot=None):
        L = sorted(((M @ o)[2], i) for i, (o, _, _) in enumerate(self.parts)); lim = self.parts; union = np.zeros((H, W), bool)
        for z, i in L:
            o, rk, s = lim[i]; p = M @ o * R; keep = cv.fl.copy(); cv.fl[:] = True
            rk.draw(cv, x + p[0], y + p[1], R * s, M, pal, outline or pal[0], vein if z > -.1 and (i == 0 or R < 24 or i % 2) else None, w if i == 0 else max(1, w - 1))
            new = ~cv.fl; cv.fl[:] = keep & ~new
            if hot is not None and z > -.25 and i % 4 != 3:            # where one lump presses on another, the seam glows
                seam = new & union & (cv.p == np.array(outline or pal[0], np.uint8)).all(-1)
                if w > 1: cv.put(binary_dilation(seam) & (union | new), hot[1])
                cv.put(seam, hot[2])
            union |= new
        for d, rr in self.w:
            v = M @ d
            if v[2] < .5 or hot is None: continue
            px, py = x + v[0] * R * .70, y + v[1] * R * .70; a0 = math.atan2(v[1], v[0])
            for sc, c in zip((.34, .27, .18, .09), hot):
                P = []
                for k in range(8):
                    a = k / 8 * 6.283; u, t = math.cos(a) * v[2], math.sin(a); q = R * sc * rr[k]; P.append((px + (u * math.cos(a0) - t * math.sin(a0)) * q, py + (u * math.sin(a0) + t * math.cos(a0)) * q))
                cv.poly(P, c)


def ground(cx, cy, r, a, z=0.0):
    return cx + math.cos(a) * r, cy + math.sin(a) * r * K - z


def fang(cv, bx, by, w, h, lean, pal, seed=0, hot=None):
    """jagged rock tooth: bright left plane, dark right plane, notched shoulder"""
    if h < 3: return
    r = np.random.default_rng(seed); tx, ty = bx + lean, by - h
    s1 = (bx - w * .62 + lean * .45, by - h * r.uniform(.45, .62)); s2 = (bx + w * .55 + lean * .55, by - h * r.uniform(.55, .75))
    foot = (bx + w * .05, by + w * .34); rid = (bx + lean * .5 + w * .08, by - h * .45)
    c = Chunk()
    c.face([(bx - w, by), s1, (tx, ty), rid, foot], .74).face([(tx, ty), s2, (bx + w, by + 1), foot, rid], .24)
    c.face([s1, (tx, ty), rid], .9)
    c.draw(cv, pal, seed=seed)
    if hot: cv.line([foot, (rid[0] + 1, rid[1] + 2)], hot, 1)


# ---------------------------------------------------------------- debris
class Chip:
    """ballistic 3D debris: ground x,y + height"""
    def __init__(self, r, x, y, sp, up, size, t0=0, ang=None, g=.85, life=99, z=0):
        a = r.uniform(0, 2 * math.pi) if ang is None else ang
        self.x, self.y, self.z = x, y, z
        self.vx, self.vy, self.vz = math.cos(a) * sp, math.sin(a) * sp, up
        self.size, self.t0, self.g, self.life = size, t0, g, life
        self.spin = r.uniform(-.7, .7, 3); self.ph = r.uniform(0, 6, 3); self.k = int(r.integers(1000))

    def at(self, f, bounce=.35):
        """simulate to age (f-t0); returns (sx, ground_y, z, age, speedvec) or None"""
        n = f - self.t0
        if n < 0 or n > self.life: return None
        x, y, z, vx, vy, vz = self.x, self.y, self.z, self.vx, self.vy, self.vz
        whole = int(n)
        for i in range(whole):
            x += vx; y += vy * K; z += vz; vz -= self.g
            if z < 0:
                z = 0; vz = -vz * bounce if abs(vz) > 1.6 else 0; vx *= .55; vy *= .55
        return x, y, z, n, (vx, vy * K - vz)


# ---------------------------------------------------------------- text
_F = {'A': '757', 'B': '', }
FONT = {
 'A': ['010','101','111','101','101'],'B':['110','101','110','101','110'],'C':['011','100','100','100','011'],
 'D': ['110','101','101','101','110'],'E':['111','100','110','100','111'],'F':['111','100','110','100','100'],
 'G': ['011','100','101','101','011'],'H':['101','101','111','101','101'],'I':['111','010','010','010','111'],
 'J': ['001','001','001','101','010'],'K':['101','101','110','101','101'],'L':['100','100','100','100','111'],
 'M': ['10001','11011','10101','10001','10001'],'N':['1001','1101','1011','1001','1001'],'O':['010','101','101','101','010'],
 'P': ['110','101','110','100','100'],'Q':['010','101','101','110','011'],'R':['110','101','110','101','101'],
 'S': ['011','100','010','001','110'],'T':['111','010','010','010','010'],'U':['101','101','101','101','111'],
 'V': ['101','101','101','101','010'],'W':['10001','10001','10101','11011','10001'],'X':['101','101','010','101','101'],
 'Y': ['101','101','010','010','010'],'Z':['111','001','010','100','111'],' ':['00','00','00','00','00'],
 '1': ['01','11','01','01','01'],'2':['110','001','010','100','111'],'3':['110','001','010','001','110'],
 '[': ['11','10','10','10','11'],']':['11','01','01','01','11'],'.':['0','0','1','0','0'],'-':['000','000','111','000','000'],
}


def text(img, s, x, y, col=(236, 226, 206), sh=NAVY):
    for dx, dy, c in ((1, 1, sh), (1, 0, sh), (0, 1, sh), (-1, 0, sh), (0, -1, sh), (0, 0, col)):
        cx = x
        for ch in s.upper():
            g = FONT.get(ch, FONT[' '])
            for j, row in enumerate(g):
                for i, b in enumerate(row):
                    if b == '1': img[y + j + dy, cx + i + dx] = c
            cx += len(g[0]) + 1


# ---------------------------------------------------------------- export
def to_u8(a): return a.astype(np.uint8)


def palettise(a):
    u, inv = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True)
    assert len(u) <= 255, f'{len(u)} colours: something is blending'
    p = Image.fromarray(inv.reshape(a.shape[:2]).astype(np.uint8), 'P')
    p.putpalette(np.concatenate([u, np.zeros((256 - len(u), 3), np.uint8)]).astype(np.uint8).tobytes())
    return p


def save_gif(frames, path, ms, hold=350, scale=2, pause=None):
    ps = [palettise(f).resize((W * scale, H * scale), Image.Resampling.NEAREST) for f in frames]
    ps[0].save(path, 'GIF', save_all=True, append_images=ps[1:], duration=[hold if i == (len(ps) - 1 if pause is None else pause) else ms for i in range(len(ps))], loop=0, disposal=1, optimize=False)


def sheet(frames, path, idx=None, cols=3, crop=None, scale=1):
    idx = list(range(len(frames))) if idx is None else idx
    fs = [frames[i] if crop is None else frames[i][crop[1]:crop[3], crop[0]:crop[2]] for i in idx]
    h, w = fs[0].shape[:2]; out = np.zeros(((len(fs) + cols - 1) // cols * (h + 2), cols * (w + 2), 3), np.uint8)
    for k, f in enumerate(fs):
        g = f.copy(); text(g, str(idx[k]), 4, 4, (255, 255, 0))
        y, x = k // cols * (h + 2), k % cols * (w + 2); out[y:y + h, x:x + w] = g
    im = Image.fromarray(out)
    if scale != 1: im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
    im.save(path)


DIG = ['111101101101111', '010110010010111', '110001010100111', '110001010001110', '101101111001001',
       '111100110001110', '011100111101111', '111001010010010', '111101111101111', '111101111001110']
for _d in range(10): FONT[str(_d)] = [DIG[_d][i * 3:i * 3 + 3] for i in range(5)]


def polar(cx, cy, sq=1.0):
    dx, dy = XX - cx, (YY - cy) / sq
    return np.hypot(dx, dy), np.arctan2(dy, dx)


def jag(r, p, q, n=5, amp=4.0):
    """few long kinks, alternating sides"""
    L = math.hypot(q[0] - p[0], q[1] - p[1]) + 1e-6; nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L; s = r.choice([-1, 1])
    return [p] + [(lerp(p[0], q[0], i / n) + nx * (o := s * (-1) ** i * r.uniform(.4, 1) * amp), lerp(p[1], q[1], i / n) + ny * o) for i in range(1, n)] + [q]


def taper(cv, pts, w0, w1, col):
    n = len(pts) - 1
    for i in range(n): cv.line([pts[i], pts[i + 1]], col, max(1, int(round(lerp(w0, w1, i / max(1, n - 1))))))


def crescent(cx, cy, R, w, a0, a1, p, tail, sq=.8):
    """clean sword arc as a field: pointed tail, fat head. p = head progress, tail = eaten from the back"""
    rho, th = polar(cx, cy, sq); sg = 1 if a1 > a0 else -1
    u = (((th - a0) * sg) % (2 * math.pi)) / abs(a1 - a0)
    s = np.clip((u - tail) / max(.05, p - tail), 0, 1); on = (u >= tail) & (u <= p)
    t = w * np.sin(np.minimum(s * 1.12, 1) * math.pi * .5) ** 1.3 * np.clip((1.04 - s) * 9, 0, 1)
    return np.where(on & (t > .4), np.clip(1 - np.abs(rho - (R - t * .5)) / np.maximum(t * .5, .5), 0, 1), 0).astype(np.float32)


def ease_streak(cv, x, y, vx, vy, cols, age, big=2):
    """spark that stretches with speed, then shrinks to a glint"""
    c = cols[min(age, len(cols) - 1)]; L = math.hypot(vx, vy)
    if L > 4 and age < 5: cv.line([(x, y), (x - vx / L * min(L, 9) * .8, y - vy / L * min(L, 9) * .8)], c, big if age < 2 else 1)
    else: cv.px(x, y, c, big if age < 6 else 1)
