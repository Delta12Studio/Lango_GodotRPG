"""FLOWING FIRE: the fire engine of the approved Fire, Wide Flames and Inferno (copied from the original collection, engine/spells/F.py).
Every flame is a sheet whose heat runs from the root to the tip, torn open by streaks that travel with the flow."""
import math
import cv2
from functools import lru_cache
from core import *
from mats import HOT
from sim import Fluid, Sparks, FIRE, SMOKE, blob, segm, noise as lumpy, draw as steps, cloud as smoke_, _gx, _gy

# ------------------------------------------------------------------------------------------------ FLOWING FIRE
LV = (.09, .18, .30, .44, .60, .78, 1.0, 1.24)                         # heat steps of the eight fire tones


@lru_cache(None)
def _lumps(seed, n=32):
    r = np.tile(np.random.default_rng(seed).standard_normal((n, n)).astype(np.float32), (3, 3)); b = cv2.resize(r, (n * 24, n * 24), interpolation=cv2.INTER_CUBIC)[n * 8:n * 16, n * 8:n * 16]
    b = cv2.GaussianBlur(np.tile(b, (3, 3)), (0, 0), 3)[n * 8:n * 16, n * 8:n * 16]; return b / b.std()


def wav(seed, u, v):
    """smooth lumps (about -2..2) at any place u, v; one lump = 1, repeats after 32"""
    u, v = np.broadcast_arrays(np.float32(u), np.float32(v)); return cv2.remap(_lumps(seed), np.float32((u % 32) * 8), np.float32((v % 32) * 8), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def burn(cv, h, cols=None, lv=LV, soft=.7, speck=10): steps(cv, h, lv, cols or FIRE[1:], soft=soft, speck=speck)


def lick(h, q, n, amp=1.0): return h + n * (.06 + .66 * np.clip(q, 0, 1.4) ** 1.1) * amp


def splat(x, y, h, on=None):
    """a surface given as sample points -> heat field. The hottest point wins, pinholes are closed"""
    x, y, h = np.broadcast_arrays(x, y, h); i = np.round(x).astype(int).ravel(); j = np.round(y).astype(int).ravel(); k = (i >= 0) & (i < W) & (j >= 0) & (j < H) & (h.ravel() > .02)
    if on is not None: k &= np.broadcast_to(on, x.shape).ravel()
    G = np.zeros(W * H, np.float32); np.maximum.at(G, j[k] * W + i[k], h.ravel()[k]); return cv2.morphologyEx(G.reshape(H, W), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))


def licks(T, f=0, seed=5, tear=.35, cool=.22, root0=.5):
    """a family of flames, each one a tapering S-shaped sheet that carries its own heat; roots melt together, tips stay apart.
    T = [(x, y, angle, length, width, bend, phase, hot, root, sway)]: raise phase a little every frame and the wave runs from root to tip; root 0..1 = torn off that far, the rest flies on"""
    G = np.zeros((H, W), np.float32); s = np.linspace(0, 1, 48, dtype=np.float32); S = s[:, None]
    for i, (x, y, a, L, w, bend, ph, hot, root, sway) in enumerate(T):
        if L < 3 or root > .94 or hot <= .05: continue
        q = a + bend * s + sway * 5 * s ** .7 * np.cos(5 * s - ph); l = L / 47; m = max(1, int(L / 60)); px = x + np.concatenate([[0], np.cumsum(np.cos(q[:-1]) * l)]); py = y + np.concatenate([[0], np.cumsum(np.sin(q[:-1]) * l)]); q_, S_, ws = q, S, s
        if m > 1: ws = np.linspace(0, 1, 48 * m, dtype=np.float32); px, py, q_ = np.interp(ws, s, px), np.interp(ws, s, py), np.interp(ws, s, q); S_ = ws[:, None]
        ww = w * np.where(ws < .30, root0 + (1 - root0) * np.sin(np.pi / 2 * np.minimum(1, ws / .30)), np.clip((1 - ws) / .70, 0, 1) ** .8); b_ = min(1, root * 2.5); ww = ww * (1 - b_) * np.clip((ws - root) / .30 + .05, 0, 1) ** .6 + b_ * w * (.80 - .35 * root) * np.sin(np.pi * np.clip((ws - root) / (1 - root), 0, 1) ** .8) if root > 0 else ww; c = np.linspace(-1, 1, int(max(7, w * 1.7)), dtype=np.float32)[None]; off = c * ww[:, None] / 2
        n = wav(seed + i % 9, c * .9 + i * 3.3, S_ * 2.2 - f * .45); h = (hot - (hot - cool) * S_ ** .75) * (1 - .80 * np.abs(c) ** 2.4) + n * tear * S_
        if root > 0: h = h - 2.6 * np.clip((root - S_) / .12, 0, 1)
        G = np.maximum(G, splat(px[:, None] - np.sin(q_)[:, None] * off, py[:, None] + np.cos(q_)[:, None] * off, h))
    return G


def cone(f, x0, y0, ax, reach, w, seed=5, freq=6.0, flow=.15, long=.5, hot=1.75, lift=0.0, root=0.0, sway=.11, spread=.9, tear=.28, fall=1.0, longest=1.45):
    """a whole puff of flames shot from (x0, y0) along the angle ax, half width w (radians), reach px long. Every direction has its own living reach, so long and short tongues stand side by side.
    lift bends the tips up, root 0..1 = they have let go of the hand"""
    dx = _gx - x0; dy = _gy - y0; d = np.hypot(dx, dy) + 1; q = d / reach; dy = dy + lift * reach * np.clip(q, 0, 1.5) ** 2; an = np.arctan2(dy, dx) - ax; an = (an + np.pi) % (2 * np.pi) - np.pi; ph = (q - f * flow) / long
    a = an + wav(seed + 3, an * 3, ph * 1.1) * sway * np.clip(q, 0, 1.2); u = np.abs(an) / w; n1 = wav(seed, a * freq, q * .5 - f * flow * .8); n2 = wav(seed + 1, a * freq * 2, ph)
    rr = np.clip(.42 + .40 * np.exp(spread * n1), .4, longest) * np.clip(1.25 - .75 * u ** 2, .12, 1.3); qq = q / rr
    h = hot - (max(hot, 1.5) - .10) * np.clip(qq, 0, 3) ** fall - .5 * np.clip(u - .75, 0, 3) - 2 * np.clip(u - 1.1, 0, 2) + n2 * tear * np.clip(qq, 0, 1.2)
    if root > 0: h = h - 2.6 * np.clip((root - q) / .22 + .25 * n2, 0, 1)
    return np.clip(h, 0, 2)


def ringfire(f, cx, cy, R, L, hot=1.6, out=.5, up=.85, twist=.5, seed=5, k=3, flow=.40, clump=.5, tip=1.5, curl=1.0, root=0.0, spin=0.0, sq=K, spread=.9, tear=.30, long=.55, low=.42):
    """flames standing on a ring on the floor: up to ~1.5 L px long, leaving the ground outward and climbing, twisted round the ring. k = how many tongues (whole number), clump 0..1 = how much the ring
    gathers into groups with open floor between, root 0..1 = torn off the ground that far. -> back half, front half"""
    n = int(max(200, (R + L * .6) * 9)); m = int(max(14, L * tip * 1.9)); th = np.linspace(0, 2 * np.pi, n, endpoint=False, dtype=np.float32)[None]; q = np.linspace(-.05, tip, m, dtype=np.float32)[:, None]; t = (th - spin * f) * 32 / (2 * np.pi)
    g = np.clip(1 + clump * wav(seed + 9, t * .25, .5 + f * .03), .18, 1.5); s = wav(seed + 8, t * k * .25, q * .8 - f * flow * .5); a = t + s * curl * .7 * np.clip(q, 0, 1.3) / k; n1 = wav(seed, a * k * .5, q * .4 - f * flow * .30); n2 = wav(seed + 1, a * k, q / long - f * flow)
    rr = np.clip(low + .42 * np.exp(spread * n1), .35, 1.5) * g; qq = q / rr; h = hot * (.72 + .28 * np.clip(g, 0, 1.1)) - (max(hot, 1.0) - .10) * np.clip(qq, 0, 3) ** .95 + n2 * tear * np.clip(qq, 0, 1.2)
    if root > 0: h = h - 1.7 * np.clip((root - q) / .45 + .5 + .3 * n2, 0, 1) ** 1.5
    near = np.clip(np.sin(th), 0, 1); tw_ = th + (twist * q + .10 * s * np.clip(q, 0, 1)) * L / max(R, 9); r = R + out * (1 - .55 * near) * L * q; z = up * (1 + .55 * near) * L * q; x = cx + np.cos(tw_) * r; y = cy + np.sin(tw_) * r * sq - z; h = np.clip(h, 0, 2); fr = np.sin(th) >= 0; return splat(x, y, h, ~fr), splat(x, y, h, fr)


def sweep(f, cx, cy, R, w, a0, a1, head, tail=0.0, hair=11, L=26, hot=1.95, seed=5, cool=0.0, sq=.8, out=.26, age=0):
    """sword crescent made of fire: a white-hot band on the arc a0 -> a1 (degrees) between tail and head (0..1), cooling toward the tail; tongues stream back off it and go on burning where the blade has been"""
    a0, a1 = math.radians(a0), math.radians(a1); sg = 1 if a1 > a0 else -1; Ln = abs(a1 - a0) * R; n = int(Ln * 1.8); u = np.linspace(tail, head, max(10, n), dtype=np.float32)[None]; t = (u - tail) / max(.05, head - tail)
    W_ = w * np.clip(np.sin(np.minimum(t / .70, 1) * np.pi / 2), 0, 1) ** 1.15 * np.clip((1 - t) / .26, 0, 1) ** .55; v = np.linspace(-1, .25, 16, dtype=np.float32)[:, None]; s_ = u * Ln / 26; nb = wav(seed + 2, v * 1.3 + 4, s_ + f * .55); A = a0 + (a1 - a0) * u
    G = splat(cx + np.cos(A) * (R + v * W_), cy + np.sin(A) * (R + v * W_) * sq, np.where(W_ > .7, np.clip(hot - cool - .95 * np.clip(1 - t, 0, 1) ** 1.2 - .9 * np.clip(-v, 0, 1) ** 2.5 + .22 * nb * (.4 + 1 - t), 0, 2), 0)); r = np.random.default_rng(seed); T = []
    for i in range(hair):
        k = (i + .5 + r.uniform(-.3, .3)) / hair; l, ww, ph = r.uniform(.55, 1.35), r.uniform(.75, 1.2), r.uniform(0, 6.3)
        if k > head - .03 or (age > 2 and (i % 3 == 1 or k > .62)): continue
        a = a0 + (a1 - a0) * k; x, y = cx + math.cos(a) * (R - w * .25), cy + math.sin(a) * (R - w * .25) * sq; back_ = math.atan2(-math.cos(a) * sg * sq, math.sin(a) * sg); o = math.atan2(math.sin(a) * sq, math.cos(a)); d = (o - back_ + math.pi) % (2 * math.pi) - math.pi; lose = clamp((tail - k) * 1.7 + .10) if tail > k else 0; e = min(1, k / .18) * (.75 + .45 * math.sin(math.pi * min(1, k * 1.1)))
        T.append((x + math.cos(o) * 2.2 * age, y + math.sin(o) * 2.0 * age - .5 * age, back_ + d * (out + .06 * age), L * l * e * (1 + .07 * age), min(w * .95, L * .36) * ww * (.6 + .4 * e), -.5 * d * out, f * 1.2 + ph, (hot - cool) * (.52 + .36 * k), min(.95, lose), .08))
    return np.maximum(G, licks(T, f, seed, .30, .14, .5))


def braid(f, x, y, Hh, rad, w, n=4, turns=.8, spin=.30, hot=1.8, seed=5, axis=None, cool=.30, root=0.0, flat=.36, tip=.62, tear=.34, short=0.0, shade=.34):
    """flames that wind round one another as they climb: n strands on a turning helix, Hh px tall. rad(s), axis(s): radius and sideways drift of the column at height s (0 foot .. 1 top), w = width of a strand.
    short 0..1 = how unequal the strands are. -> far side, near side"""
    m = int(max(40, Hh * 1.3)); s = np.linspace(0, 1, m, dtype=np.float32); r = np.random.default_rng(seed); A = np.zeros((H, W), np.float32); B = A.copy(); ax = axis or (lambda s: 0 * s)
    for i in range(n):
        k = 1 - short * r.uniform(0, 1) * (i % 3 > 0); ang = i * 2 * np.pi / n + r.uniform(-.25, .25) + turns * 2 * np.pi * s - spin * f; R_ = rad(s * k); px = x + ax(s * k) + R_ * np.cos(ang); py = y - Hh * k * s + R_ * np.sin(ang) * flat; dx, dy = np.gradient(px), np.gradient(py); l = np.hypot(dx, dy) + 1e-6
        ww = w * r.uniform(.8, 1.2) * np.where(s < .16, .55 + .45 * np.sin(np.pi / 2 * s / .16), 1) * np.where(s > tip, np.clip((1 - s) / (1 - tip), 0, 1) ** .7, 1) * (.55 + .45 * np.clip(R_ / max(1e-3, rad(np.float32(.6))), 0, 1.4)); c = np.linspace(-1, 1, int(max(9, w * 2.2)), dtype=np.float32)[None]; off = c * ww[:, None] / 2
        S = s[:, None]; nz = wav(seed + i, c * 1.1 + i * 3.1, S * Hh / 34 - f * .50); h = (hot - (hot - cool) * S ** .8) * (1 - .75 * np.abs(c) ** 2.2) + nz * tear * (.25 + S) - shade * (np.sin(ang)[:, None] < -.1)
        if root > 0: h = h - 2.6 * np.clip((root - S) / .14 + .4 * nz * .3, 0, 1)
        X_, Y_ = px[:, None] - (dy / l)[:, None] * off, py[:, None] + (dx / l)[:, None] * off; near = (np.sin(ang) >= -.1)[:, None]; A = np.maximum(A, splat(X_, Y_, h, ~near)); B = np.maximum(B, splat(X_, Y_, h, near))
    return A, B


def wallfire(f, x0, x1, base, high, lean, hot=1.8, seed=5, lump=17.0, flow=.34, bend=0.0, spread=.8, tear=.30, long=.62, low=.46, root=0.0, sway=.16, tip=1.45, longest=1.5, amp=1.0):
    """a wall of flames on a line across the floor from x0 to x1. base(u) = floor y, high(u) = height in px, lean(u) = tilt in radians (+ = right) along the line (u 0..1), bend = how much the tips curl over.
    lump = px between two tongues, flow = how fast the streaks climb"""
    Ln = x1 - x0
    if Ln < 4: return np.zeros((H, W), np.float32)
    n = int(Ln * 1.5) + 2; u = np.linspace(0, 1, n, dtype=np.float32)[None]; hh = np.maximum(0, high(u)); top = max(8.0, float(hh.max())); m = int(top * tip * 1.35) + 8; q = np.linspace(-.02, tip, m, dtype=np.float32)[:, None]; X = (x0 + Ln * u) / lump
    s = wav(seed + 8, X * .5, q * .9 - f * flow * .55); a = X + s * .55 * np.clip(q, 0, 1.3); n1 = wav(seed, a, q * .35 - f * flow * .32); n2 = wav(seed + 1, a * 2, q * top / 60 / long - f * flow) * .75 + wav(seed + 2, a * 4.1, q * top / 34 / long - f * flow * 1.6) * .45; rr = np.clip(low + .42 * np.exp(spread * n1), .32, longest); qq = q / rr
    h = hot - (max(hot, 1.0) - .10) * np.clip(qq, 0, 3) ** .92 + n2 * tear * np.clip(qq, .12, 1.2) * amp; h = np.where(hh > 3, h, 0) - .9 * np.clip(1 - hh / 14, 0, 1)
    if root > 0: h = h - 1.8 * np.clip((root - q) / .35 + .4 + .3 * n2, 0, 1) ** 1.4
    A = -np.pi / 2 + lean(u) + bend * np.clip(q, 0, 1.4) ** 1.4 + sway * s * np.clip(q, 0, 1); dq = tip / m; px = np.cumsum(np.cos(A) * hh * dq, 0); py = np.cumsum(np.sin(A) * hh * dq, 0); return splat(x0 + Ln * u + px, base(u) + py, np.clip(h, 0, 2))


def comet(P, w, hot, f, seed=5, cut=0.0):
    """a streamer of fire along the path P (head first): hot round head, tail that thins, frays and cools"""
    P = np.asarray(P, np.float32)
    if len(P) < 3: return np.zeros((H, W), np.float32)
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if l[-1] < 4: return np.zeros((H, W), np.float32)
    m = int(l[-1] * 1.6) + 4; u = np.linspace(0, 1, m); px, py = (np.interp(u * l[-1], l, P[:, i]).astype(np.float32) for i in (0, 1)); dx, dy = np.gradient(px), np.gradient(py); d = np.hypot(dx, dy) + 1e-6; U = u[:, None].astype(np.float32); c = np.linspace(-1, 1, int(max(7, w * 2.4)), dtype=np.float32)[None]
    n = wav(seed, c * 1.1 + seed, U * l[-1] / 22 + f * .5); ww = w * np.clip(U / .16, 0, 1) ** .7 * (1 - U) ** .7 * (1 + .22 * wav(seed + 2, np.float32(.5), U * l[-1] / 26 + f * .4)); off = c * ww / 2 + 2.2 * U * wav(seed + 1, np.float32(.5), U * l[-1] / 30 + f * .3); h = hot * (1 - .62 * U ** .8) - .85 * np.abs(c) ** 2.4 * (.6 + .4 * U) + .26 * n * (.3 + U) - (2.4 * np.clip((U - 1 + cut) / .2, 0, 1) if cut else 0)
    return splat(px[:, None] - (dy / d)[:, None] * off, py[:, None] + (dx / d)[:, None] * off, np.clip(h, 0, 2))


def aflame(f, hand, tip, k, seed=41):
    """the living blade: four flames stand on the steel, k = how big (.4 idle .. 1.6 full of fire)"""
    if k <= .05: return np.zeros((H, W), np.float32)
    at = lambda s: (lerp(hand[0], tip[0], s), lerp(hand[1], tip[1], s) + 2); return licks([(*at(s), -math.pi / 2 + d, L * (.30 + .72 * k), L * .40 * (.52 + .40 * k), b, f * 1.35 + s * 9, min(2.0, 1.3 + .6 * k), 0, .10) for s, L, d, b in ((.24, 20, .22, -.5), (.48, 30, .08, .4), (.74, 38, -.05, -.4), (.97, 31, -.30, .6))], f, seed, .3, .2, .5)


def hearth(f, x, y, L, i=0, hot=1.6):
    """a small fire left standing on the sand, L px tall"""
    return licks([(x - L * .30, y, -1.85, L * .62, L * .36, .5, f * 1.3 + i, hot * .9, 0, .10), (x + L * .30, y, -1.25, L * .72, L * .36, -.5, f * 1.3 + i + 2, hot * .9, 0, .10), (x, y + 1, -1.57, L * 1.15, L * .46, .12, f * 1.4 + i * 2, hot * 1.1, 0, .10)], f, i, .3, .2, .6)


def drunk(f, t, x, y, to, w, i=0, trip=4.0):
    """a fire that has been lifted off the sand t frames ago and is being drunk by the blade: it runs along the sand to her side and then climbs into the point `to`, faster and faster. None = it has arrived"""
    e = lambda t: clamp(t / trip) ** 1.45; u, v = e(t + .8), e(t - .9)
    if v >= 1 or t <= 0: return None
    cx, cy = lerp(to[0], x, .06) + 5 * (i % 3 - 1), y + 2 - 5 * (i % 3); P = [((1 - q) ** 2 * x + 2 * q * (1 - q) * cx + q * q * to[0], (1 - q) ** 2 * (y - 4) + 2 * q * (1 - q) * cy + q * q * to[1]) for q in np.linspace(u, v, 14)]; return cv2.morphologyEx(comet(P, w * (1 - .35 * u), 1.5, f, i + 3), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))


def keep_to(h, hand, tip, r=15):
    """only the fire near the blade stays: nothing hangs in the air where the blade was before"""
    ax, ay = tip[0] - hand[0], tip[1] - hand[1]; s = np.clip(((_gx - hand[0]) * ax + (_gy - hand[1]) * ay) / (ax * ax + ay * ay + 1e-6), 0, 1); d = np.hypot(_gx - hand[0] - s * ax, (_gy - hand[1] - s * ay) * .8); return np.clip(h - np.clip((d - r) / 10, 0, 3), 0, 2)


def alight(f, x, y, k, seed=3, w=9, L=26, front=1, h=21):
    """a burning target (x, y = its feet, h = its height, k = strength): flames climb off its back and shoulders, one small one licks over its flank. -> back, front"""
    if k <= .12: return None
    sd = 1 if seed % 2 else -1; g = lambda i, dx, dy, a, l, ww, hot: (x + sd * dx, y + dy, -math.pi / 2 + sd * a, L * l * k ** .8 * (1 + .10 * math.sin(f * 1.7 + i * 2)), L * ww * k ** .5, -1.1 * sd * a, f * 1.35 + i * 1.9 + seed, hot * (.55 + .45 * k), 0, .10)
    return licks([g(0, -w * .70, -h * .42, -.22, .80, .30, 1.5), g(1, w * .10, -h * .52, .05, 1.40, .42, 1.7), g(2, w * .80, -h * .40, .30, 1.0, .32, 1.5)], f, seed), licks([g(4, w * .55, -h * .22, .10, .62, .22, 1.35)][:front], f, seed + 3, root0=.25)


