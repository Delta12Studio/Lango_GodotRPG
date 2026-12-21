"""FIRE IN EIGHT DIRECTIONS. The flowing fire of the approved collection (flame.py), with two changes: every sheet can loop without a seam, and a sheet stands on any line of the ground.
A fire on the ground is cut into ROWS at constant depth. Each row is a curtain of flame; far rows are drawn first. Rows and tongues travel with the cast, so north really runs away from the viewer and south really comes closer."""
from dirs import *
from flame import FIRE, SMOKE, LV, splat, burn, steps
from sim import noise as lumpy

DEEP = [hx('#3a0b25')] + FIRE[0:7]                                     # one step cooler: flames at the back
DEEPER = [hx('#2c0a1e'), hx('#3a0b25')] + FIRE[0:6]


def flamerow(T, N, x0, x1, base, high, hot, d=None, lean=.35, seed=5, lump=9.0, travel=0.0, spread=.8, tear=.30, long=.62, low=.46, root=0.0, sway=.16, tip=1.45, longest=1.5, amp=1.0, bend=0.0, rate=1.0):
    """one curtain of flame from screen x0 to x1. base(x) = ground line, high(x) = height in px, hot(x) = heat 0..2 (numbers or functions of x). lean = how far the tips go along the cast.
    travel = px the tongues move in one loop (signed). T/N = place in the loop. root 0..1 = torn off the ground that far"""
    Ln = x1 - x0
    if Ln < 3: return np.zeros((H, W), np.float32)
    F = lambda q, X: np.broadcast_to(np.float32(q(X) if callable(q) else q), X.shape); n = int(Ln * 1.7) + 2; X = np.linspace(x0, x1, n, dtype=np.float32)[None]; hh = np.maximum(0, F(high, X)); top = max(6.0, float(hh.max()))
    if top <= 6 and hh.max() <= 1: return np.zeros((H, W), np.float32)
    m = int(top * tip * 1.5) + 8; q = np.linspace(-.02, tip, m, dtype=np.float32)[:, None]; w = T / N; hs = F(hot, X)
    if abs(travel) > 1: pa = max(3, int(round(abs(travel) / lump))); lump = abs(travel) / pa; pp = pa
    else: pp = 32
    sx = (X - travel * w) / lump; p1, p2, p3 = max(1, round(2 * rate)), max(2, round(4 * rate)), max(3, round(7 * rate))
    s = wavp(seed + 8, sx * .5 if pp % 2 == 0 else sx, q * .9 - w * p1, pp // 2 if pp % 2 == 0 else pp, p1); a = sx + s * .55 * np.clip(q, 0, 1.3)
    n1 = wavp(seed, a, q * .35 - w * p1, pp, p1); n2 = wavp(seed + 1, a * 2, q * top / 31 / long - w * p2, pp * 2, p2) * .75 + wavp(seed + 2, a * 4, q * top / 18 / long - w * p3, pp * 4, p3) * .45
    rr = np.clip(low + .42 * np.exp(spread * n1), .32, longest); qq = q / rr
    h = hs - (np.maximum(hs, 1.0) - .10) * np.clip(qq, 0, 3) ** .92 + n2 * tear * np.clip(qq, .12, 1.2) * amp; h = np.where(hh > 2, h, 0) - .9 * np.clip(1 - hh / 8, 0, 1)
    if np.max(root) > 0: h = h - 1.8 * np.clip((F(root, X) - q) / .35 + .4 + .3 * n2, 0, 1) ** 1.4 * (F(root, X) > 0)
    dx, dy = (d.dx, d.dy) if d is not None else (0, 0); g = np.clip(q, 0, 1.6); px = dx * lean * hh * g ** 1.5 + hh * (sway * s * g * .8 + bend * g ** 2.4); py = -hh * g + dy * lean * K * hh * g ** 1.5; return splat(X + px, F(base, X) + py, np.clip(h, 0, 2))


def licks8(T, N, L, seed=5, tear=.35, cool=.22, root0=.5, rate=5):
    """single flames, each a tapering S-shaped sheet. L = [(x, y, angle, length, width, bend, phase, hot, root, sway)]. They wave once round per loop, so they loop without a seam"""
    G = np.zeros((H, W), np.float32); s = np.linspace(0, 1, 48, dtype=np.float32); S = s[:, None]; w_ = T / N
    for i, (x, y, a, ln, w, bend, ph, hot, root, sway) in enumerate(L):
        if ln < 2.5 or root > .94 or hot <= .05: continue
        q = a + bend * s + sway * 5 * s ** .7 * np.cos(5 * s - ph - 2 * math.pi * w_ * max(1, round(N / 6))); l = ln / 47; px = x + np.concatenate([[0], np.cumsum(np.cos(q[:-1]) * l)]); py = y + np.concatenate([[0], np.cumsum(np.sin(q[:-1]) * l)]); q_, S_, ws = q, S, s
        ww = w * np.where(ws < .30, root0 + (1 - root0) * np.sin(np.pi / 2 * np.minimum(1, ws / .30)), np.clip((1 - ws) / .70, 0, 1) ** .8); b_ = min(1, root * 2.5)
        if root > 0: ww = ww * (1 - b_) * np.clip((ws - root) / .30 + .05, 0, 1) ** .6 + b_ * w * (.80 - .35 * root) * np.sin(np.pi * np.clip((ws - root) / (1 - root), 0, 1) ** .8)
        c = np.linspace(-1, 1, int(max(7, w * 1.8)), dtype=np.float32)[None]; off = c * ww[:, None] / 2; n = wavp(seed + i % 9, c * .9 + i * 3.3, S_ * 2.2 - w_ * rate, 32, rate); h = (hot - (hot - cool) * S_ ** .75) * (1 - .80 * np.abs(c) ** 2.4) + n * tear * S_
        if root > 0: h = h - 2.6 * np.clip((root - S_) / .12, 0, 1)
        G = np.maximum(G, splat(px[:, None] - np.sin(q_)[:, None] * off, py[:, None] + np.cos(q_)[:, None] * off, h))
    return G


def cone8(T, N, x0, y0, ax, reach, w, seed=5, freq=6.0, long=.5, hot=1.75, lift=0.0, root=0.0, sway=.11, spread=.9, tear=.28, fall=1.0, longest=1.45, p=(2, 4)):
    """a puff of flames shot from (x0, y0) along the screen angle ax, half width w (radians), reach px long"""
    dx = _gx - x0; dy = _gy - y0; r = np.hypot(dx, dy) + 1; q = r / reach; dy = dy + lift * reach * np.clip(q, 0, 1.5) ** 2; an = np.arctan2(dy, dx) - ax; an = (an + np.pi) % (2 * np.pi) - np.pi; k = T / N; ph = q / long - k * p[1]
    a = an + wavp(seed + 3, an * 3, ph, 32, p[1]) * sway * np.clip(q, 0, 1.2); u = np.abs(an) / w; n1 = wavp(seed, a * freq, q * .5 - k * p[0], 32, p[0]); n2 = wavp(seed + 1, a * freq * 2, ph, 32, p[1])
    rr = np.clip(.42 + .40 * np.exp(spread * n1), .4, longest) * np.clip(1.25 - .75 * u ** 2, .12, 1.3); qq = q / rr; h = hot - (max(hot, 1.5) - .10) * np.clip(qq, 0, 3) ** fall - .5 * np.clip(u - .75, 0, 3) - 2 * np.clip(u - 1.1, 0, 2) + n2 * tear * np.clip(qq, 0, 1.2)
    if root > 0: h = h - 2.6 * np.clip((root - q) / .22 + .25 * n2, 0, 1)
    return np.clip(h, 0, 2)


def tuft(T, N, x, y, L, i=0, hot=1.7):
    """a small fire left on the ground: three tongues"""
    if L < 2.5: return None
    return licks8(T, N, [(x - L * .28, y, -1.95, L * .62, L * .36, .5, i, hot * .9, 0, .10), (x + L * .30, y, -1.2, L * .74, L * .36, -.5, i + 2, hot * .9, 0, .10), (x, y + 1, -1.57, L * 1.15, L * .46, .12, i * 2, hot * 1.1, 0, .10)], i, .3, .2, .6)


def smoke(lay, field, fire=None, cols=None, cut=.20, soft=1.2):
    """black smoke; where fire burns below it, its underside turns red"""
    s = np.clip(field, 0, 1).astype(np.float32); cloud(lay, s, cols or SMOKE[:4], cut=cut, soft=soft)
    if fire is not None:
        near = blur(np.clip(fire, 0, 1).astype(np.float32), 6); b = blur(s, soft)
        for lv, c in ((.14, '#3d1826'), (.34, '#5c1a24'), (.62, '#8a2420')): lay.put(cv2.medianBlur(((b > cut + .10) & (near > lv + .22 * lumpy(77, 9, 2))).astype(np.uint8), 5).astype(bool), hx(c))


def embers(lay, P, cols=(FIRE[7], FIRE[5], FIRE[4], FIRE[2])):
    """P = [(x, y, vx, vy, age 0..1, size)]: 1-2 px sparks with a short tail along their flight"""
    for x, y, vx, vy, k, w in P:
        c = cols[min(len(cols) - 1, int(k * len(cols)))]
        if w > 1 and k > .6: w -= 1
        if abs(vx) + abs(vy) > 2.2 and k < .7: lay.line([(x - vx * .5, y - vy * .5), (x, y)], c, w)
        else: lay.px(x, y, c, w)


__all__ = [n for n in globals() if not n.startswith('__')]      # also hands on the pixel grids _gx, _gy
