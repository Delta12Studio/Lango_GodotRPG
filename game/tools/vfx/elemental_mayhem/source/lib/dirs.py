"""THE BASE OF THE DIRECTIONAL SET.
One painted pixel = one screen pixel of the game (480 x 270, never scaled).

Every part of a spell has a place on the GROUND (u = px along the cast, v = px sideways) and a HEIGHT z. Dir.P() turns that into the picture:
  * along the cast one unit is one screen px in every direction, because the game measures reach that way;
  * sideways the ground is foreshortened to K = 0.62, the same camera as the game's magic circles;
  * height is always straight up on the screen. So ice stands up, smoke rises and shadows lie flat in all eight directions.
Nothing is ever rotated or mirrored as a finished picture: all eight directions are drawn, so light always falls from the upper left.

Stage = one frame, split into layers (see LAYERS). Draw into st.back / st.front / ..., or st.at(y) which picks back or front by the ground line y."""
import math
from functools import lru_cache
import numpy as np, cv2
from core import *
from core import Canvas
from sim import blur, tidyq, _gx, _gy, lit, cloud, draw as steps, blob

FX, FY = 224, 262                                                     # Kiana's feet on the working canvas
S2 = math.sqrt(.5)
DIRS = {'N': (0., -1.), 'NE': (S2, -S2), 'E': (1., 0.), 'SE': (S2, S2), 'S': (0., 1.), 'SW': (-S2, S2), 'W': (-1., 0.), 'NW': (-S2, -S2)}
GODOT = {'N': (0, -1), 'NE': (1, -1), 'E': (1, 0), 'SE': (1, 1), 'S': (0, 1), 'SW': (-1, 1), 'W': (-1, 0), 'NW': (-1, -1)}
# CLIENT'S RULES: every spell comes out of her HAND, never out of her mouth. She always casts with ONE hand, never two. Kiana always faces the direction of the cast, on diagonals too (lib/poses.py builds the eight poses).
HAND = {'N': (-8, -42), 'NE': (23, -31), 'E': (18, -26), 'SE': (12, -25), 'S': (10, -26), 'SW': (-12, -25), 'W': (-18, -26), 'NW': (-23, -31)}      # where the spell leaves the hand, measured on cast_hold, from the feet (sprite pixel 34,56)
# the same hand in the first two pictures of cast_forward (0 and 50 ms), before the arm is stretched out
RAISED = {'N': ((-8, -42), (-8, -42)), 'NE': ((14, -40), (23, -31)), 'E': ((13, -39), (18, -28)), 'SE': ((14, -37), (15, -24)), 'S': ((10, -25), (10, -25)), 'SW': ((-14, -37), (-15, -24)), 'W': ((-13, -39), (-18, -28)), 'NW': ((-14, -40), (-23, -31))}
HANDS = {}                                                           # always one hand; d.hands = (d.hand,) stays for older code

# layer -> (blend, depth, draw order in the game)
LAYERS = {'ground': ('normal', 'ground', 0), 'shadow': ('normal', 'ground_shadow', 1), 'light': ('additive', 'ground_light', 2), 'residue': ('normal', 'ground', 3), 'back': ('normal', 'behind_character', 4), 'cast_back': ('normal', 'behind_character', 5),
          'trail': ('normal', 'projectile', 7), 'projectile': ('normal', 'projectile', 8), 'cast': ('normal', 'above_character', 9), 'front': ('normal', 'above_character', 10), 'impact': ('normal', 'above_character', 11), 'debris': ('normal', 'above_character', 12),
          'dissipate': ('normal', 'above_character', 13), 'flash': ('additive', 'screen_optional', 14)}


class Dir:
    """one of the eight directions"""
    def __init__(s, name):
        s.name = name; s.dx, s.dy = DIRS[name]; gx, gy = s.dx, s.dy / K; n = math.hypot(gx, gy); s.ax, s.ay = -gy / n, gx / n * K      # screen vector of one px sideways (v > 0 = right hand side of the cast)
        s.body = name; s.hand = (FX + HAND[name][0], FY + HAND[name][1]); s.hands = tuple((FX + x, FY + y) for x, y in HANDS.get(name, (HAND[name],))); s.det = s.dx * s.ay - s.dy * s.ax
        s.ang = math.atan2(s.dy, s.dx); s.away = s.dy < -.1; s.near = s.dy > .1

    def hand_at(s, i):
        """her hand in picture i of cast_forward (50 ms each): 0 raised, 1 on its way, 2 and later stretched out = s.hand"""
        return s.hand if i >= 2 else (FX + RAISED[s.name][i][0], FY + RAISED[s.name][i][1])
    def P(s, u, v=0., z=0.): return FX + s.dx * u + s.ax * v, FY + s.dy * u + s.ay * v - z
    def inv(s, x, y): X, Y = x - FX, y - FY; return (X * s.ay - Y * s.ax) / s.det, (Y * s.dx - X * s.dy) / s.det      # ground point under a screen point
    def field(s): return _uv(s.name)                                  # u, v of every pixel of the canvas (as ground)

    def spin(s, a):
        """rotation of a thing that ROLLS along the ground in this direction by the angle a, as a matrix for sim.solid (x right, y down, z toward the viewer). The camera looks down at the floor"""
        t = math.asin(K); cam = np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]])      # world (x right, up = -y, depth z toward the viewer) -> view
        gx, gz = s.dx, s.dy / K; n = math.hypot(gx, gz); gx, gz = gx / n, gz / n; w = np.array([-gz, 0, gx])                                  # axle: lies on the ground, across the way
        c, q = math.cos(a), math.sin(a); X = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); R = np.eye(3) + q * X + (1 - c) * X @ X; return cam @ R


@lru_cache(None)
def _uv(name): d = Dir(name); u, v = d.inv(_gx, _gy); return u.astype(np.float32), v.astype(np.float32)


# ------------------------------------------------------------------------------------------------ one frame
class Lay:
    """one transparent layer. Same drawing calls as core.Canvas; alpha = how solid the next strokes are (0..1)"""
    def __init__(s, st=None): s.a = np.zeros((H, W, 4), np.uint8); s.alpha = 1.0; s.st = st; s.bare = False; s.tag = None; s.key = ''
    def put(s, mask, col, x0=0, y0=0):
        h, w = mask.shape; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if X1 <= X0 or Y1 <= Y0: return
        m = np.asarray(mask[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]).astype(bool); c = np.asarray(col)
        if s.alpha >= 1: s.a[Y0:Y1, X0:X1, :3][m] = c; s.a[Y0:Y1, X0:X1, 3][m] = 255; return
        q = s.a[Y0:Y1, X0:X1]; b = q[m].astype(np.float32); A = b[:, 3:] / 255; o = s.alpha + A * (1 - s.alpha); q[m] = np.concatenate([(np.float32(c) * s.alpha + b[:, :3] * A * (1 - s.alpha)) / o, o * 255], 1).round().astype(np.uint8)
    def cut(s, mask): s.a[mask] = 0
    def on(s): return s.a[..., 3] > 0
    def shadow(s, x, y, rx, ry, a=3): s.st.shade(x, y, rx, ry)
    def light(s, x, y, r, n=3): pass
    def scorch(s, mask, n=2): pass
    def put_rgba(s, a, x, y): m = a[..., 3] > 0; s.put(m, a[..., :3][m], x, y)
    poly, line, disc, px, bands, sprite, _ell = Canvas.poly, Canvas.line, Canvas.disc, Canvas.px, Canvas.bands, Canvas.sprite, Canvas._ell


class Stage:
    """one frame: st.back, st.front, st.ground ... are made when first used; st.pool() = additive light; st.mark(name, x, y) = an anchor"""
    def __init__(s): s.L = {}; s.glow = None; s.anchors = {}; s.flashes = 0.0
    def __getattr__(s, n):
        if n in LAYERS: s.L[n] = s.L.get(n) or Lay(s); return s.L[n]
        raise AttributeError(n)
    def at(s, y, lead=0): return s.back if y + lead < FY else s.front
    def mark(s, n, x, y): s.anchors[n] = (round(float(x), 1), round(float(y), 1))

    def pool(s, x, y, r, col, k=.5, sq=K):
        """a soft pool of coloured light on the ground (additive). r = radius in px, k = strength in its middle"""
        if r < 2 or k <= .01: return
        if s.glow is None: s.glow = np.zeros((H, W, 3), np.float32)
        x0, x1, y0, y1 = max(0, int(x - r)), min(W, int(x + r) + 2), max(0, int(y - r * sq)), min(H, int(y + r * sq) + 2)
        if x1 <= x0 or y1 <= y0: return
        q = ((_gx[y0:y1, x0:x1] - x) / r) ** 2 + ((_gy[y0:y1, x0:x1] - y) / (r * sq)) ** 2; g = np.clip(1 - q, 0, 1) ** 1.6 * k; s.glow[y0:y1, x0:x1] += g[..., None] * np.float32(col)

    def shade(s, x, y, rx, ry=None, a=.38):
        """the shadow of a solid thing: flat on the ground, never darker where two of them meet"""
        l = s.shadow; m = l._ell(x, y, rx, ry if ry is not None else rx * K); m &= l.a[..., 3] < int(a * 255); l.a[m] = (14, 9, 26, int(a * 255))

    def done(s):
        """-> {layer: RGBA array}, only the layers that hold something"""
        o = {n: l.a for n, l in s.L.items() if l.a[..., 3].any()}
        if s.glow is not None:
            g = np.minimum(s.glow, 255 * .62); a = g.max(-1) / 255; n = 18; q = np.ceil(a * n - .25) / n; m = q > 0; r = np.zeros((H, W, 4), np.uint8); c = g[m] / np.maximum(g[m].max(-1, keepdims=True), 1e-3) * 255
            r[m, :3] = np.round(c / 8) * 8 * (255 / 256); r[m, 3] = np.round(q[m] * 255)
            if m.any(): o['light'] = r
        return o


# ------------------------------------------------------------------------------------------------ loops
@lru_cache(512)
def _tile(seed, pu, pv):
    r = np.tile(np.random.default_rng(seed * 7919 + pu * 131 + pv).standard_normal((pv, pu)).astype(np.float32), (3, 3)); b = cv2.resize(r, (pu * 24, pv * 24), interpolation=cv2.INTER_CUBIC); b = cv2.GaussianBlur(b, (0, 0), 3)[pv * 8:pv * 16, pu * 8:pu * 16]; b = b - b.mean(); return b / b.std()


def wavp(seed, u, v, pu=32, pv=32):
    """smooth lumps (about -2..2), one lump = 1, repeating after pu and pv lumps (whole numbers). Let v run by pv (or u by pu) during one loop and the loop has no seam"""
    u, v = np.broadcast_arrays(np.float32(u), np.float32(v)); t = _tile(seed, int(pu), int(pv)); return cv2.remap(t, np.float32((u % pu) * 8), np.float32((v % pv) * 8), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def cyc(T, N, n, life, seed=0, rel=None, stop=None, even=True):
    """things that are born again and again: n of them per loop of N frames, each lives `life` frames (number or (lo, hi)).
    T = time in frames, the loop runs 0..N. rel < 0: the spell was released then, and everything that would be older grows up in time, so the first loop frame fits (start phase). stop: nothing is born from then on (end phase).
    -> list of (i, age, life, rng)"""
    out = []; R = np.random.default_rng(seed * 101 + 7)
    for i in range(n):
        b0 = (i + R.uniform(0, .9)) * N / n if even else R.uniform(0, N); l = R.uniform(*life) if isinstance(life, tuple) else float(life); s = int(R.integers(1 << 30))
        for k in range(int((T - b0 - l) // N), int((T - b0) // N) + 1):
            b = b0 + k * N
            if stop is not None and b >= stop: continue
            if rel is not None and b < rel:
                if T < rel or T >= 0 or -b >= l: continue
                a = (T - rel) / -rel * -b
            else: a = T - b
            if 0 <= a < l: out.append((i, a, l, np.random.default_rng(s)))
    return out


def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def depth(items):
    """[(ground y, function)] -> called from far to near"""
    for _, fn in sorted(items, key=lambda q: q[0]): fn()


__all__ = [n for n in globals() if not n.startswith('__')]      # also hands on the pixel grids _gx, _gy
