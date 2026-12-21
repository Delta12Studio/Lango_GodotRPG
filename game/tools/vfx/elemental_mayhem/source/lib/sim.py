"""REAL MOTION for the spells: a small fluid simulation (fire, smoke, steam, dust, plasma mist) and a particle system, both drawn as strict pixel art.
Everything runs at native 480x270 and is deterministic. A spell builds its whole sim once (cached) and then just draws frame f."""
import math, os
from functools import lru_cache
import numpy as np, cv2
from scipy.fft import dctn, idctn
import cv2
from core import W, H, K, XX, YY, hx, despeck
cv2.setNumThreads(1)
_gx, _gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
_lam = (2 * np.cos(np.pi * np.arange(W) / W) - 2)[None] + (2 * np.cos(np.pi * np.arange(H) / H) - 2)[:, None]; _lam[0, 0] = 1; _lam = _lam.astype(np.float32)


def noise(seed, cell, oct=3):
    """smooth noise -1..1, cell = size of the biggest lump in px"""
    r = np.random.default_rng(seed); o = np.zeros((H, W), np.float32); a = 1.0; t = 0
    for i in range(oct):
        n = r.standard_normal((int(H / cell) + 4, int(W / cell) + 4)).astype(np.float32); o += a * cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC); t += a; a *= .55; cell = max(2.0, cell / 2)
    return np.clip(o / t / 1.3, -1, 1)


def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


class Fluid:
    """velocity u,v in px per frame (v < 0 = up). heat = burning gas, smoke = cold gas.
    rise: lift of heat, weight: pull on smoke (+ sinks, - rises), cool/fade: loss per frame, curl: how much it curls up into licks, drag: air brake"""
    def __init__(s, seed=0, rise=.55, weight=0.0, cool=.90, burn=.02, fade=.96, curl=.35, drag=.97, turb=.5, sub=2, press=.8):
        s.u = np.zeros((H, W), np.float32); s.v = s.u.copy(); s.heat = s.u.copy(); s.smoke = s.u.copy(); s.seed = seed; s.t = 0
        s.rise, s.weight, s.cool, s.burn, s.fade, s.curl, s.drag, s.turb, s.sub, s.press = rise, weight, cool, burn, fade, curl, drag, turb, sub, press; s.wall = None

    def emit(s, mask, heat=0.0, smoke=0.0, vx=None, vy=None, mix=.8, rough=.5):
        """mask 0..1 (float): pour gas in here. vx, vy (numbers or arrays) push the velocity towards that value. rough: how ragged the source is"""
        m = np.clip(mask, 0, 1).astype(np.float32)
        if rough: m = m * np.clip(1 + rough * 1.6 * noise(s.seed * 977 + s.t * 7 + 1, 22, 3), 0, 1.4)
        if heat: s.heat = np.maximum(s.heat, m * heat)
        if smoke: s.smoke = np.maximum(s.smoke, m * smoke)
        k = np.clip(m, 0, 1) * mix
        if vx is not None: s.u += (vx - s.u) * k
        if vy is not None: s.v += (vy - s.v) * k

    def steer(s, mask, vx, vy, mix=.5):
        """art direction: inside the mask the gas is bent towards this flow (numbers or arrays). This is how fire becomes a cone, a wave, a dragon"""
        k = np.clip(mask, 0, 1) * mix; s.u += (vx - s.u) * k; s.v += (vy - s.v) * k

    def push(s, x, y, r, power, squash=1.0):
        """shock: throws everything away from (x, y)"""
        dx, dy = _gx - x, (_gy - y) / squash; d = np.hypot(dx, dy) + 1e-3; g = power * np.exp(-(d / r) ** 2) * np.minimum(1, d / 4); s.u += g * dx / d; s.v += g * dy / d * squash

    def swirl(s, x, y, r, power, squash=K):
        """spin round (x, y): power > 0 clockwise on screen"""
        dx, dy = _gx - x, (_gy - y) / squash; d = np.hypot(dx, dy) + 1e-3; g = power * np.exp(-((d - r) / (r * .55)) ** 2); s.u += -g * dy / d; s.v += g * dx / d * squash

    def _adv(s, a, mx, my, sharp=True):
        b = cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if not sharp: return b
        c = cv2.remap(b, 2 * _gx - mx, 2 * _gy - my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); d = b + .5 * cv2.remap(a - c, mx, my, cv2.INTER_LINEAR)
        ker = np.ones((3, 3), np.uint8); hi = cv2.remap(cv2.dilate(a, ker), mx, my, cv2.INTER_NEAREST); lo = cv2.remap(cv2.erode(a, ker), mx, my, cv2.INTER_NEAREST)
        return np.clip(d, lo, hi)

    def step(s):
        """one GIF frame"""
        n = s.sub; dt = 1.0 / n
        for _ in range(n):
            s.v += dt * (-s.rise * 3 * s.heat + s.weight * 3 * s.smoke)
            if s.turb:
                q = noise(s.seed * 31 + s.t // 2 * 13 + 5, 26, 3); w_ = np.clip(s.heat + s.smoke, 0, 1) * s.turb * 14 * dt
                s.u += w_ * (np.roll(q, -1, 0) - np.roll(q, 1, 0)) * 1.0; s.v -= w_ * (np.roll(q, -1, 1) - np.roll(q, 1, 1)) * 1.0
            if s.curl:                                    # vorticity confinement: keeps the small curls alive
                w = (np.roll(s.v, -1, 1) - np.roll(s.v, 1, 1) - np.roll(s.u, -1, 0) + np.roll(s.u, 1, 0)) * .5; a = np.abs(blur(w, 1)); gx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * .5; gy = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) * .5; l = np.hypot(gx, gy) + 1e-4
                s.u += dt * s.curl * 3 * gy / l * w; s.v -= dt * s.curl * 3 * gx / l * w
            if s.wall is not None: s.u[s.wall] = 0; s.v[s.wall] = 0
            div = np.zeros_like(s.u); div[:, :-1] += s.u[:, :-1]; div[:, 1:] -= s.u[:, :-1]; div[:-1] += s.v[:-1]; div[1:] -= s.v[:-1]
            if getattr(s, 'grow', None) is not None: div = div - s.grow * dt
            p = idctn(dctn(div, type=2, norm='ortho') / _lam, type=2, norm='ortho').astype(np.float32)
            p *= s.press; s.u[:, :-1] -= p[:, 1:] - p[:, :-1]; s.v[:-1] -= p[1:] - p[:-1]
            mx, my = _gx - dt * s.u, _gy - dt * s.v; mx = np.float32(mx); my = np.float32(my)
            u = s._adv(s.u, mx, my, False); v = s._adv(s.v, mx, my, False); s.heat = s._adv(s.heat, mx, my); s.smoke = s._adv(s.smoke, mx, my); d = s.drag ** dt; s.u, s.v = u * d, v * d
            lost = s.heat; s.heat = np.clip(s.heat * s.cool ** dt - s.burn * dt, 0, 2); s.smoke *= s.fade ** dt
        s.t += 1; s.grow = None

    def boom(s, mask, power):
        """gas expands from here during the next step (explosions): power ~ .2 - 1.5"""
        s.grow = mask.astype(np.float32) * power if getattr(s, 'grow', None) is None else s.grow + mask * power


def blob(x, y, rx, ry=None, soft=.35):
    """0..1 ellipse mask with a short soft edge"""
    ry = ry or rx; d = np.sqrt(((_gx - x) / rx) ** 2 + ((_gy - y) / ry) ** 2); return np.clip((1 - d) / soft, 0, 1).astype(np.float32)


def ringm(x, y, r, w, sq=K):
    d = np.hypot(_gx - x, (_gy - y) / sq); return np.clip(1 - np.abs(d - r) / w, 0, 1).astype(np.float32)


def segm(x0, y0, x1, y1, w0, w1=None):
    """tapered line mask from (x0,y0) to (x1,y1)"""
    w1 = w0 if w1 is None else w1; dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy + 1e-6; t = np.clip(((_gx - x0) * dx + (_gy - y0) * dy) / L, 0, 1); d = np.hypot(_gx - x0 - t * dx, _gy - y0 - t * dy); return np.clip((w0 + (w1 - w0) * t - d) / 2 + .5, 0, 1).astype(np.float32)


def tidyq(q, speck=14, hole=10):
    """clean clusters: no stray specks, no pinholes, rounded steps"""
    q = cv2.medianBlur(q, 5); on = (q > 0).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(on, connectivity=4); small = np.flatnonzero(st[:, 4] < speck); q[np.isin(lab, small[small > 0])] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - (q > 0).astype(np.uint8), connectivity=4); small = np.flatnonzero(st[:, 4] < hole); h = np.isin(lab, small[small > 0]); q[h] = cv2.dilate(q, np.ones((5, 5), np.uint8))[h]
    for l in range(2, int(q.max()) + 1):                  # tiny islands of a brighter step sink into the step below
        m = (q >= l).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); small = np.flatnonzero(st[:, 4] < 7); q[np.isin(lab, small[small > 0])] = l - 1
    return q


def draw(cv, field, levels, cols, rim=None, soft=.9, speck=14, hole=10):
    """field -> flat colour clusters. cols dark (edge) -> bright (core), one per level. rim: thin outline colour. soft: smoothing before the steps (higher = cleaner, calmer)"""
    f = blur(np.asarray(field, np.float32), soft) if soft else field; q = np.zeros((H, W), np.uint8)
    for l in levels: q += (f > l).astype(np.uint8)
    if not q.any(): return
    q = tidyq(q, speck, hole); on = q > 0
    if rim is not None: cv.put(cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on, rim)
    for i, c in enumerate(cols):
        if c is not None: cv.put(q == i + 1, c)


def lit(field, s=1.6):
    """light from the top left on a gas cloud, about -1..1"""
    b = blur(np.asarray(field, np.float32), s); return np.clip(cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3) * .7 + cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3), -1, 1)


def cloud(cv, field, cols, cut=.18, rim=None, speck=24, soft=1.3):
    """smoke, steam, dust, snow: cols dark -> light (3-5). Thickness plus light from the top left, in clean steps"""
    field = np.asarray(field, np.float32); b = blur(field, soft); on = (b > cut)
    if not on.any(): return
    t = np.clip((b - cut) / (1 - cut), 0, 1); l = .40 + .62 * lit(field, 2.6) + .30 * (blur(t, 2) - .35); q = np.clip(blur(l.astype(np.float32), 1.2) * len(cols), 0, len(cols) - 1).astype(np.uint8) + 1; q[~on] = 0; q = tidyq(q, speck, 16); on = q > 0
    if rim is not None: cv.put(cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on, rim)
    for i, c in enumerate(cols): cv.put(q == i + 1, c)


def streaks_polar(seed, x, y, f, speed=14, tongues=9, long=70, sq=1.0):
    """-1..1 noise stretched along rays from (x, y) and flying outwards: tongues for cones, jets and rings"""
    dx, dy = _gx - x, (_gy - y) / sq; d = np.hypot(dx, dy); a = np.arctan2(dy, dx); r = np.random.default_rng(seed); n = r.standard_normal((64, 4 * tongues)).astype(np.float32); n = np.concatenate([n, n[:, :4]], 1)
    u = (a / (2 * np.pi) + .5) * 4 * tongues; v = ((d - f * speed) / long) % 60; return np.clip(cv2.remap(cv2.GaussianBlur(n, (0, 0), .6) * 1.5, np.float32(u), np.float32(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), -1, 1)


class Sparks:
    """particles with real flight: embers, sparks, drops, ice dust, sand. Simulated once, drawn as 1-2 px dots or short streaks along their flight"""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.P = []
    def add(s, f, n, x, y, ang=(0, 2 * math.pi), speed=(2, 6), life=(8, 18), g=.25, drag=.96, spread=3, size=(1, 1), floor=None, sq=1.0, wob=0.0):
        """born in frame f. x, y: numbers or (lo, hi). ang in radians (0 right, -pi/2 up). g gravity per frame, floor: y where they land (they bounce once, then lie)"""
        r = s.r; u = lambda a: r.uniform(*a, n) if isinstance(a, tuple) else np.full(n, float(a)); a = u(ang); v = u(speed)
        s.P.append(dict(f=f, x=u(x) + r.normal(0, spread, n), y=u(y) + r.normal(0, spread * .7, n), vx=np.cos(a) * v, vy=np.sin(a) * v * sq, life=u(life), g=g, drag=drag, size=r.integers(size[0], size[1] + 1, n), floor=None if floor is None else floor + r.uniform(-6, 6, n), ph=r.uniform(0, 6.28, n), wob=wob))
        return s
    def draw(s, cv, f, cols, streak=1.0, flow=None):
        """cols hot -> cold over the life. streak: length of the trail in frames of flight (0 = dot)"""
        for p in s.P:
            k = f - p['f']
            if k < 0: continue
            d = p['drag']; S = k if d == 1 else (1 - d ** k) / (1 - d); S0 = k - streak; S0 = max(0, S0) if d == 1 else (1 - d ** max(0, S0)) / (1 - d); k0 = max(0, k - streak)
            x, y = p['x'] + p['vx'] * S, p['y'] + p['vy'] * S + .5 * p['g'] * k * k; x0, y0 = p['x'] + p['vx'] * S0, p['y'] + p['vy'] * S0 + .5 * p['g'] * k0 * k0
            if p['wob']: x = x + p['wob'] * np.sin(p['ph'] + k * .5); x0 = x0 + p['wob'] * np.sin(p['ph'] + k0 * .5)
            if p['floor'] is not None: hit = y > p['floor']; y = np.where(hit, p['floor'], y); y0 = np.where(hit, p['floor'], y0); x0 = np.where(hit, x, x0)
            for i in np.flatnonzero(k < p['life']):
                c = cols[min(len(cols) - 1, int(len(cols) * k / p['life'][i]))]; w = int(p['size'][i])
                if not (-20 < x[i] < W + 20 and -20 < y[i] < H + 20): continue
                if w > 1 and k > p['life'][i] * .6: w -= 1
                if streak and abs(x[i] - x0[i]) + abs(y[i] - y0[i]) > 1.5: cv.line([(x0[i], y0[i]), (x[i], y[i])], c, w)
                else: cv.px(x[i], y[i], c, w)


def run(n, build):
    """build() -> (list of things with .step(), feed(f)); returns per-frame snapshots [(heat, smoke), ...] for every Fluid"""
    fl, feed = build(); out = []
    for f in range(n):
        feed(f)
        for q in fl: q.step()
        out.append([(q.heat.copy(), q.smoke.copy()) for q in fl])
    return out


FIRE = [hx(c) for c in ('#4d0e2b', '#861531', '#c71c1c', '#e2481c', '#f57a1f', '#ffa62e', '#ffd04f', '#fff0a0', '#fffdf0')]
SMOKE = [hx(c) for c in ('#15101f', '#26253a', '#3a3348', '#544a58', '#71656c')]


# ---------------------------------------------------------------- LIQUID: water, mud, lava as thousands of drops that stick together
class Liquid:
    """drops with a place on the ground (x, y in screen px of the foot point) and a height z. They pull together, share their speed, fall, splash and run out.
    pour() in feed(f), step() once per frame, then snap() -> (air, ground) density fields for that frame"""
    def __init__(s, seed=0, g=.9, stick=.35, pull=.5, drag=.985, bounce=.22, run=.80, dry=26):
        s.r = np.random.default_rng(seed); s.A = np.zeros((0, 9), np.float32); s.g, s.stick, s.pull, s.drag, s.bounce, s.run, s.dry = g, stick, pull, drag, bounce, run, dry      # columns x y z vx vy vz age mass tone

    def pour(s, n, x, y, z=0, vx=0, vy=0, vz=0, spread=4, jit=.6, mass=1.0, tone=None):
        """numbers or arrays of length n. vz > 0 = up. tone -1..1 (dark..light) travels with the drops and draws the flow lines: pass the one from fan()"""
        r = s.r; B = np.zeros((n, 9), np.float32); B[:, 0] = x + r.normal(0, spread, n); B[:, 1] = y + r.normal(0, spread * K, n); B[:, 2] = np.maximum(0, z + r.normal(0, spread, n)); B[:, 3] = vx + r.normal(0, jit, n); B[:, 4] = vy + r.normal(0, jit * K, n); B[:, 5] = vz + r.normal(0, jit, n); B[:, 7] = mass; B[:, 8] = np.sin((B[:, 0] - np.mean(x)) * .9 + (B[:, 2] - B[:, 1] + np.mean(y)) * 1.3 + r.uniform(0, 6.28)) if tone is None else tone
        s.A = np.concatenate([s.A, B])

    def _grid(s, w, c=5):
        gx = np.clip((s.A[:, 0] / c).astype(int) + 8, 0, W // c + 15); gy = np.clip(((s.A[:, 1] - s.A[:, 2]) / c).astype(int) + 40, 0, H // c + 79); g = np.zeros((H // c + 80, W // c + 16), np.float32); np.add.at(g, (gy, gx), w); return g, gy, gx

    def step(s, force=None):
        """force(A) -> (ax, ay, az) arrays: art direction (swirls, waves, columns)"""
        if not len(s.A): return
        A = s.A; m, gy, gx = s._grid(A[:, 7]); bm = cv2.GaussianBlur(m, (0, 0), 1.0) + 1e-3
        for i in (3, 4, 5): q, _, _ = s._grid(A[:, i] * A[:, 7]); q = cv2.GaussianBlur(q, (0, 0), 1.0) / bm; A[:, i] += (q[gy, gx] - A[:, i]) * s.stick
        d = np.minimum(cv2.GaussianBlur(m, (0, 0), 1.6), 3); fx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3); fy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3); air = A[:, 2] > .5
        A[:, 3] += s.pull * .18 * fx[gy, gx]; A[:, 5] -= s.pull * .18 * fy[gy, gx] * air
        if force is not None: ax, ay, az = force(A); A[:, 3] += ax; A[:, 4] += ay; A[:, 5] += az
        A[:, 5] -= s.g * air; A[:, 3:6] *= s.drag; A[:, :3] += A[:, 3:6]; land = A[:, 2] <= 0; A[land, 2] = 0; hit = land & (A[:, 5] < 0); A[hit, 5] *= -s.bounce; A[hit & (A[:, 5] < 1.0), 5] = 0; A[land, 3:5] *= s.run; A[land, 6] += 1; s.A = A[A[:, 6] < s.dry]

    def snap(s, rad=1.8, drops=2.2):
        """-> air, ground: each a pair (density field, tone field). drops: how many particles make a solid pixel (lower = thicker water)"""
        out = []
        for m in (s.A[:, 2] > 1.5, s.A[:, 2] <= 1.5):
            B = s.A[m]; g = np.zeros((H, W), np.float32); h = g.copy(); x = np.round(B[:, 0]).astype(int); y = np.round(B[:, 1] - B[:, 2]).astype(int); ok = (x >= 0) & (x < W) & (y >= 0) & (y < H); w = B[ok, 7] * np.clip(1.25 - B[ok, 6] / s.dry, 0, 1); np.add.at(g, (y[ok], x[ok]), w); np.add.at(h, (y[ok], x[ok]), w * B[ok, 8])
            d = blur(g, rad); t = blur(h, rad * .62) / (blur(g, rad * .62) + 1e-3); out.append((d * 2 * np.pi * rad * rad / drops * .5, t))
        return out


def fan(r, n, a0, a1, s0, s1, seed, fingers=9, lines=5):
    """n angles + speeds + tones for a splash or jet between the angles a0..a1: the speed changes smoothly with the angle (so the sheet tears into fingers), the tone makes flow lines"""
    a = r.uniform(a0, a1, n); z = np.random.default_rng(seed); q = z.normal(size=fingers + 3); full = abs(a1 - a0) > 6.2; q[fingers] = q[0] if full else q[fingers]; u = (a - a0) / (a1 - a0) * fingers; i = u.astype(int); t = u - i; t = t * t * (3 - 2 * t); m = q[i] * (1 - t) + q[i + 1] * t
    k = fingers * lines; c = z.uniform(-1, 1, k + 2); c[k] = c[0]; i = ((a - a0) / (a1 - a0) * k).astype(int); return a, (s0 + (s1 - s0) * np.clip(.5 + .38 * m, 0, 1)) * r.uniform(.25, 1.0, n) ** .35, c[i]


def wet(cv, snap, cols, foam=None, spec=None, cut=.5, rim=None, speck=9, gloss=1.0, flow=.34, holes=8):
    """liquid from Liquid.snap(): cols deep -> light (4-5), foam = colour of the lit upper edge, spec = small hard highlights, flow = how strong the flow lines are"""
    d, tone = snap; on = d > cut
    if not on.any(): return
    t = np.log1p(np.minimum(d, 30)); l = .40 + .34 * lit(t, 1.5) * gloss + flow * tone; q = np.clip(blur(l.astype(np.float32), .55) * len(cols), 0, len(cols) - 1).astype(np.uint8) + 1; q[~on] = 0; q = tidyq(q, speck, holes); on = q > 0
    if rim is not None: cv.put(cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on, rim)
    for i, c in enumerate(cols): cv.put(q == i + 1, c)
    thin = on & (d < cut * 2.1); e = on & ~np.roll(np.roll(on, 1, 0), 1, 1)
    if foam is not None: cv.put(cv2.medianBlur((e | (thin & (tone > -.25))).astype(np.uint8), 3).astype(bool) & on, foam)
    if spec is not None: cv.put(cv2.medianBlur((on & ((tone > .72) & (lit(t, 1.5) > .12))).astype(np.uint8), 3).astype(bool) & on, spec)


# ---------------------------------------------------------------- LIGHTNING: a branching tree that lives for a few frames
def tree(seed, a, b, jag=.20, forks=5, f=0, wob=.05, depth=2):
    """-> [(points, rank)] rank 0 = main bolt. The seed fixes the path, f lets it crawl: same seed + next f = the same bolt, alive"""
    r = np.random.default_rng(seed); r2 = np.random.default_rng(seed * 101 + f); out = []
    def path(a, b, jag, n):
        P = [np.array(a, float), np.array(b, float)]
        for k in range(n):
            Q = [P[0]]
            for p, q in zip(P[:-1], P[1:]): d = q - p; L = np.hypot(*d); o = np.array([-d[1], d[0]]) * (r.uniform(-1, 1) * jag + r2.uniform(-1, 1) * wob); Q += [p + d * r.uniform(.38, .62) + o, q]
            P = Q
        return P
    def grow(a, b, rank, forks):
        L = math.dist(a, b); P = path(a, b, jag, max(2, min(5, int(math.log2(max(4, L)) - 1.6)))); out.append((P, rank))
        if rank >= depth: return
        for _ in range(forks): i = int(r.uniform(.12, .85) * len(P)); p = P[i]; d = P[min(len(P) - 1, i + 2)] - P[max(0, i - 2)]; an = math.atan2(d[1], d[0]) + r.choice((-1, 1)) * r.uniform(.35, .95); l = L * r.uniform(.14, .34); grow(tuple(p), (p[0] + math.cos(an) * l, p[1] + math.sin(an) * l), rank + 1, max(1, forks // 3))
    grow(a, b, 0, forks); return out


def zap(cv, T, age, cols, w=3):
    """draw a tree. age 0 = full power, 1-2 strong, 3-5 thin and breaking up, 6+ gone. cols = (outer, mid, core)"""
    if age > 5: return
    W0 = max(1, [w + 2, w + 1, w, w - 1, w - 2, 1][age]); r = np.random.default_rng(int(abs(T[0][0][0][0]) * 7) + age)
    segs = [(P, k) for P, k in T if age < 3 or k < 2]
    def paint(c, f_):
        for P, k in segs:
            n = len(P)
            for i in range(n - 1):
                if age > 3 and ((i * 7 + k * 3) % 5 < age - 3 + (age > 4)): continue
                t = 1 - (i / n) * (.35 if k == 0 else .8); v = f_(max(1, W0 * (1, .5, .3)[min(k, 2)]) * t, k)
                if v >= 1: cv.line([tuple(P[i]), tuple(P[i + 1])], c, int(round(v)))
    paint(cols[0], lambda v, k: v + 2 if age < 4 else v); paint(cols[1], lambda v, k: v + (k < 2) if age < 4 else 0)
    if age < 5: paint(cols[2], lambda v, k: v if k < 2 or age == 0 else 0)


# ---------------------------------------------------------------- SOLIDS: stones and crystals with real planes, they tumble and grow without popping
def rotm(ax=0, ay=0, az=0):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


_LIGHT = np.array([-.52, -.62, .59])
@lru_cache(256)
def _rockplanes(seed, n, flat, long):
    r = np.random.default_rng(seed); v = r.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
    for _ in range(30): d = v[:, None] - v[None]; q = (d ** 2).sum(-1) + np.eye(n); v += .04 * (d / q[..., None]).sum(1); v /= np.linalg.norm(v, axis=1)[:, None]      # spread the faces
    v += r.normal(0, .16, v.shape); v /= np.linalg.norm(v, axis=1)[:, None]; d = r.uniform(.72, 1.0, n) * np.sqrt((v[:, 0] * long) ** 2 + (v[:, 1] * flat) ** 2 + v[:, 2] ** 2); return v, d


def solid(cv, x, y, planes, size, R, cols, edge=None, outline=(13, 12, 32), grain=.10, seed=0, crack=None, glass=0.0, clip=None):
    """draw a convex solid: planes = (normals n x 3, distances n) in its own space, size px, R = rotm(...). Faces are lit from the top left and cut into clean steps.
    cols dark -> light. edge = colour of the lit ridges. crack = colour of cracks (or glowing veins). glass > 0: light passes through (ice). returns the mask's box or None"""
    N, D = planes; n = N @ R.T; m = int(size * 1.9) + 3; x0, y0 = int(round(x)) - m, int(round(y)) - m
    if x0 > W or y0 > H or x0 + 2 * m < 0 or y0 + 2 * m < 0: return None
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32); u, v = xx / size, yy / size; front = np.full(u.shape, 9, np.float32); back = np.full(u.shape, -9, np.float32); fid = np.zeros(u.shape, np.int16); bid = fid.copy(); ok = np.ones(u.shape, bool)
    for i in range(len(D)):
        a, b, c = n[i]; h = D[i] - a * u - b * v
        if c > 1e-3: z = h / c; k = z < front; front[k] = z[k]; fid[k] = i
        elif c < -1e-3: z = h / c; k = z > back; back[k] = z[k]; bid[k] = i
        else: ok &= h >= 0
    on = ok & (front > back)
    if clip is not None: on &= clip[np.clip(yy.astype(int) + int(round(y)), 0, H - 1), np.clip(xx.astype(int) + int(round(x)), 0, W - 1)]
    on = cv2.medianBlur(on.astype(np.uint8), 3).astype(bool)
    if on.sum() < 3: return None
    sh = .40 + .58 * (n @ _LIGHT); t = sh[fid]
    if glass: t = t * (1 - glass) + glass * (.35 + .65 * sh[bid]) + .16 * glass
    P = np.stack([u, v, np.clip(front, -3, 3)], -1) @ R                       # point on the surface in the stone's own space: the grain tumbles with it
    if grain or crack is not None:
        s_ = seed * 1.7; g = np.sin(P[..., 0] * 5.1 + s_ + 2.2 * np.sin(P[..., 1] * 3.3 + s_)) + np.sin(P[..., 1] * 6.3 - s_ + 1.9 * np.sin(P[..., 2] * 4.1)) + np.sin(P[..., 2] * 5.7 + 2 * s_ + 1.7 * np.sin(P[..., 0] * 3.7)); t = t + grain * np.round(g * .7) * .6
    q = np.clip(t * len(cols), 0, len(cols) - 1).astype(np.uint8); q = cv2.medianBlur(q, 3) if size > 7 else q
    if outline is not None: cv.put(cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~on, outline, x0, y0)
    for i, c in enumerate(cols): cv.put(on & (q == i), c, x0, y0)
    if crack is not None: c_ = on & (np.abs(g) < .13 + .5 / size) & ((np.sin(P[..., 0] * 2.1 + s_) + np.sin(P[..., 2] * 2.7)) > -.3); cv.put(c_, crack, x0, y0)
    if edge is not None and size > 5:
        e = on & (fid != np.roll(np.roll(fid, 1, 0), 1, 1)) & np.roll(np.roll(on, 1, 0), 1, 1) & (sh[fid] < sh[np.roll(np.roll(fid, 1, 0), 1, 1)] + .9) & (t > .42); cv.put(e, edge, x0, y0)
    return x0, y0, on


def stone(cv, x, y, size, R=None, seed=0, cols=None, flat=1.0, long=1.0, faces=13, **k):
    """a rock. cols default = the game's sandstone"""
    return solid(cv, x, y, _rockplanes(seed, faces, flat, long), size, rotm(.5, .4, 0) if R is None else R, cols or SANDROCK, edge=k.pop('edge', (cols or SANDROCK)[-1]), seed=seed, **k)


@lru_cache(512)
def _spike(sides, ln, taper, seed):
    r = np.random.default_rng(seed); N, D = [], []; a0 = r.uniform(0, 6.28)
    for i in range(sides): a = a0 + (i + r.uniform(-.18, .18)) * 2 * np.pi / sides; N.append((math.cos(a), 0.0, math.sin(a))); D.append(r.uniform(.80, 1.0))
    for i in range(sides): a = a0 + (i + .5 + r.uniform(-.3, .3)) * 2 * np.pi / sides; s_ = taper * r.uniform(.8, 1.25); v = np.array([math.cos(a), -s_, math.sin(a)]); l = np.linalg.norm(v); N.append(tuple(v / l)); D.append(s_ * ln / l)
    N.append((0, 1, 0)); D.append(.15); return np.array(N), np.array(D)


def crystal3(cv, x, y, length, width, lean=0.0, turn=0.0, tip=.45, seed=0, cols=None, grow=1.0, outline=(20, 30, 84), sides=5, glass=.42, edge=(255, 255, 255), tilt=.35, clip=None, grain=.0):
    """an ice crystal standing on (x, y): length and width in px, lean in radians (+ = right), grow 0..1(.1) = it shoots out of the ground"""
    L = max(.2, length * min(1.15, grow) / width); R = rotm(0, 0, lean) @ rotm(-tilt, 0, 0) @ rotm(0, turn, 0)
    N, D = _spike(sides, round(L, 2), tip, seed); m = width
    # draw in a canvas big enough for the length: shift the origin to the middle of the crystal
    mid = np.array([0, -L / 2, 0]); D2 = D - N @ mid; o = R @ mid; s_ = width
    n = N @ R.T; half = int(s_ * (L / 2 + 1.6)) + 3; cx, cy = x + o[0] * s_, y + o[1] * s_
    return _solidbox(cv, cx, cy, N, D2, s_, R, cols or ICE5, edge, outline, glass, half, seed, clip, grain)


def _solidbox(cv, x, y, N, D, size, R, cols, edge, outline, glass, half, seed, clip, grain):
    k = max(1.0, half / (size * 1.9)); N2, D2 = N, D / 1.0
    # same painter as solid(), but with its own box size
    return solid(_Box(cv), x, y, (N2, D2), size, R, cols, edge=edge, outline=outline, glass=glass, seed=seed, clip=clip, grain=grain) if k == 1.0 else _wide(cv, x, y, N2, D2, size, R, cols, edge, outline, glass, half, seed, clip, grain)


class _Box:
    def __init__(s, cv): s.put = cv.put


def _wide(cv, x, y, N, D, size, R, cols, edge, outline, glass, half, seed, clip, grain):
    z = half / 1.9; return solid(cv, x, y, (N, D * size / z), z, R, cols, edge=edge, outline=outline, glass=glass, seed=seed, clip=clip, grain=grain)


SANDROCK = [hx(c) for c in ('#2a1b33', '#4a3040', '#6f4c48', '#97704f', '#bd955f', '#dcb878')]
GREYROCK = [hx(c) for c in ('#1c1830', '#322c45', '#4d4760', '#6f6a7e', '#97949f', '#c3c1c4')]
BASALT = [hx(c) for c in ('#0d0c20', '#1c1628', '#2f2433', '#473541', '#6b5052')]
ICE5 = [hx(c) for c in ('#1e3a8a', '#2f67c8', '#4f9ce6', '#8fd0f6', '#cdeefc', '#f4fdff')]
WATER5 = [hx(c) for c in ('#153a86', '#1f5cb8', '#2d88dc', '#46b6ee')]
MUD5 = [hx(c) for c in ('#26141c', '#46291f', '#6b4226', '#936236', '#b98a4e')]
DUSTC = [hx(c) for c in ('#8a6650', '#b08a5c', '#d0ac6e', '#ead093')]
STEAMC = [hx(c) for c in ('#7f89b1', '#aab6d6', '#d4def0', '#f6fbff')]
PLASMA = [hx(c) for c in ('#2a1560', '#4a22a8', '#7c3ae8', '#b06cff', '#dcb4ff', '#ffffff')]
