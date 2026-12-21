"""FFE - Lava rock. Tier 3: fire gathers in her hand and shoots into the sky as a burning signal; the ground at the target cracks open and glows; a burning meteor falls straight down, bursts white-hot,
throws up a crown of liquid lava and a mushroom of fire and smoke, and leaves a crater of basalt fangs with a moving skin of lava.
Parts: cast (8 directions) / warn_start > warn (loop) / meteor (loop, the game moves it down) / impact / crater (loop) / crater_end."""
from fire8 import *
from sim import Fluid, SANDROCK, _rockplanes, crystal3, rotm, segm, blob, blur, draw as steps_, cloud as cloud_
from core import _fbm
from flame import comet
from PIL import Image

ID, NAME, TIER = 'FFE', 'Lava Rock', 3
NC, NS, N, NM, NI, NL, NE_ = 8, 6, 12, 12, 18, 16, 14                  # frames of cast, warn_start, warn, meteor, impact, crater, crater_end
FALL, HIGH, REACH = 730., 190., 110                                    # suggested fall speed in px/s, start height in px, distance of the target in the previews
PH = {'cast': (NC, 50, False), 'warn_start': (NS, 50, False, 'any'), 'warn': (N, 50, True, 'any'), 'meteor': (NM, 50, True, 'any'), 'impact': (NI, 50, False, 'any'), 'crater': (NL, 50, True, 'any'), 'crater_end': (NE_, 60, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'target_point', 'origin': 'impact_center', 'body': 'cast_hold'}}
VIEW = {'forward': ((340, 380), lambda dn: (round(170 - DIRS[dn][0] * 62), round(270 - DIRS[dn][1] * (30 if DIRS[dn][1] < 0 else 48))))}

# ------------------------------------------------------------------------------------------------ THE MAGMA KIT of the approved Fire rock (engine/spells/FE.py), drawn on transparent layers
P_ = lambda *c: [hx(x) for x in c]
LAVA = P_('#4a0f1c', '#9c1b1c', '#dc3d16', '#fb7a1c', '#ffb52e', '#ffe27a', '#fffbe0')          # skin of the melt: crust red -> white
BAS6 = P_('#0d0c20', '#1c1628', '#2f2433', '#4a3745', '#6f5557', '#9c7f70')                      # black basalt
STEAM = P_('#8d7b78', '#8a7d88', '#b9adb2')                                                   # thin pale steam
DUSTY = P_('#97765c', '#bd9a6b', '#dcc08e', '#f1e2b8')                                           # sand thrown up
NV = (13, 12, 32); CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def grow1(m): return cv2.dilate(m.astype(np.uint8), CROSS).astype(bool)
def med(m, k=3): return cv2.medianBlur(m.astype(np.uint8), k).astype(bool)
def _tl(seed, octs, gain): t = _fbm(seed, octs=octs, gain=gain); return np.clip((t - t.mean()) / t.std() * .5, -1.2, 1.2).astype(np.float32)
_TX = [_tl(301 + i, (6, 12, 24), .55) for i in range(4)]
_WA = [_tl(331 + i, (5, 10, 20), .6) for i in range(2)]


class Puffs:
    """every puff is a lump in space: it flies, brakes, rises, swells, cools from white to smoke and is torn open at the end. All puffs of one object share one height map, so they melt into one lit mass"""
    def __init__(s): s.P = []
    def add(s, f, x, y, vx=0, vy=0, r0=4, r1=20, grow=2.5, life=14, hot=1.0, cool=.12, drag=.82, rise=.35, z=0, seed=0, tear=.45, stretch=.02):
        s.P.append((f, x, y, vx, vy, r0, r1, grow, life, hot, cool, drag, rise, z, seed, tear, stretch)); return s
    def field(s, f, warp=4):
        h = np.full((H, W), -1e3, np.float32); T = np.zeros((H, W), np.float32)
        for f0, x, y, vx, vy, r0, r1, grow, life, hot, cool, drag, rise, z, seed, tear, st in s.P:
            a = f - f0
            if a < 0 or a > life: continue
            g = (1 - drag ** a) / (1 - drag); px, py = x + vx * g, y + vy * g - rise * (a * a * .5 if a < 6 else 18 + 6 * (a - 6)); r = r0 + (r1 - r0) * (1 - math.exp(-a / grow)); u = a / life
            V = math.hypot(vx, vy); sp = V * drag ** a; el = 1 + st * sp; ca, sa = (vx / V, vy / V) if sp > .5 else (1, 0); m = int(r * 1.5 * el) + 3
            x0, x1, y0, y1 = max(0, int(px) - m), min(W, int(px) + m + 1), max(0, int(py) - m), min(H, int(py) + m + 1)
            if x1 <= x0 or y1 <= y0: continue
            dx, dy = XX[y0:y1, x0:x1] - px, YY[y0:y1, x0:x1] - py; sc = 1.0 if r > 13 else 1.6; ix = (dx * sc + seed * 53).astype(int) & 255; iy = (dy * sc + seed * 91 + a * 1.5).astype(int) & 255; n, n2 = _TX[seed % 4][iy, ix], _TX[(seed + 1) % 4][iy, ix]
            p = (dx * ca + dy * sa) / el; q = (-dx * sa + dy * ca) * math.sqrt(el); d = np.hypot(p, q) / r * (1 - .34 * n); nz = np.sqrt(np.clip(1 - d * d, 0, 1)); hh = z + r * nz + np.abs(n2) * r * .50
            e = clamp((u - tear) / (1 - tear)); on = (d < 1) & ((nz * .22 + .78 * (n2 * .8 + .5) - dy / r * .22 + dx / r * .1) > e * 1.30 - .25 * (e <= 0)); t = hot * math.exp(-cool * a) - .50 * (1 - nz) + .22 * n2 - .25 * e
            hb = h[y0:y1, x0:x1]; k = on & (hh > hb); hb[k] = hh[k]; T[y0:y1, x0:x1][k] = t[k]
        if warp: iy, ix = (_gy + f * 1.5).astype(int) & 255, _gx.astype(int) & 255; mx = np.float32(_gx + warp * _WA[0][iy, ix]); my = np.float32(_gy + warp * _WA[1][iy, ix]); h = cv2.remap(h, mx, my, cv2.INTER_NEAREST, borderValue=-1e3); T = cv2.remap(T, mx, my, cv2.INTER_NEAREST)
        return h, T
    def draw(s, cv, f, fire=None, smoke=None, warp=4, rim=NV, speck=20, where=None):
        fire = FIRE[1:] if fire is None else fire; smoke = SMOKE if smoke is None else smoke; h, T = s.field(f, warp); on = h > -900
        if where is not None: on &= where
        if not on.any(): return
        hb = blur(np.where(on, h, h[on].min() - 6).astype(np.float32), .8); L = blur(np.clip((cv2.Sobel(hb, cv2.CV_32F, 1, 0, ksize=3) * .45 + cv2.Sobel(hb, cv2.CV_32F, 0, 1, ksize=3) * .62) / 13, -1, 1).astype(np.float32), .9)
        sq = np.clip((.42 + .6 * L) * len(smoke), 0, len(smoke) - 1).astype(np.uint8); c = sq + 1
        if fire: q = np.clip(blur(T + .26 * L, .6) / 1.25 * len(fire), 0, len(fire) - 1).astype(np.uint8); c = np.where(blur(T, .8) < .10, c, q + 1 + len(smoke))
        c = c.astype(np.uint8); c[~on] = 0; c = tidyq(c, speck, 8); o = c > 0
        if rim is not None: cv.put(grow1(o) & ~o & ~cv.on(), rim)
        for i, col in enumerate(list(smoke) + list(fire or [])): cv.put(c == i + 1, col)


@lru_cache(64)
def _veinpts(seed, n): r = np.random.default_rng(seed + 900); v = r.normal(size=(n, 3)); return v / np.linalg.norm(v, axis=1)[:, None]


def paste(cv, on, C, x0, y0):
    h, w = on.shape; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    s = np.s_[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; m = on[s]; cv.a[Y0:Y1, X0:X1, :3][m] = C[s][m]; cv.a[Y0:Y1, X0:X1, 3][m] = 255


def rock(cv, x, y, size, R=None, seed=0, cols=BAS6, heat=0.0, flat=1.0, long=1.0, faces=13, cells=11, vein=.16, outline=NV, clip=None, lead=None, grain=.09):
    """one solid with real planes that tumbles. heat 0..1.4 = molten cracks between its plates (dark red lip, orange, yellow core). lead = (dx, dy): that side of it burns"""
    N_, D = _rockplanes(seed, faces, flat, long); R = rotm(.5, .4, 0) if R is None else R; n = N_ @ R.T; m = int(size * 1.75) + 3; x0, y0 = int(round(x)) - m, int(round(y)) - m
    if x0 > W or y0 > H or x0 + 2 * m < 0 or y0 + 2 * m < 0 or size < 1.2: return None
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32); u, v = xx / size, yy / size; front = np.full(u.shape, 9, np.float32); back = np.full(u.shape, -9, np.float32); fid = np.zeros(u.shape, np.int16); ok = np.ones(u.shape, bool)
    for i in range(len(D)):
        a, b, c = n[i]; h = D[i] - a * u - b * v
        if c > 1e-3: z = h / c; k = z < front; front[k] = z[k]; fid[k] = i
        elif c < -1e-3: back = np.maximum(back, h / c)
        else: ok &= h >= 0
    on = med(ok & (front > back))
    if clip is not None: on &= clip[np.clip(yy.astype(int) + int(round(y)), 0, H - 1), np.clip(xx.astype(int) + int(round(x)), 0, W - 1)]
    if on.sum() < 3: return None
    sh = .40 + .58 * (n @ np.array([-.52, -.62, .59])); t = sh[fid]; Q = np.stack([u, v, np.clip(front, -3, 3)], -1) @ R
    if grain and size > 5: s_ = seed * 1.7; g = np.sin(Q[..., 0] * 5.1 + s_ + 2.2 * np.sin(Q[..., 1] * 3.3 + s_)) + np.sin(Q[..., 1] * 6.3 - s_ + 1.9 * np.sin(Q[..., 2] * 4.1)) + np.sin(Q[..., 2] * 5.7 + 2 * s_); t = t + grain * np.round(g * .7) * .6
    q = np.clip(t * len(cols), 0, len(cols) - 1).astype(np.uint8); q = cv2.medianBlur(q, 3) if size > 7 else q; C = np.array(cols, np.uint8)[q]
    if size > 5: e = on & (fid != np.roll(np.roll(fid, 1, 0), 1, 1)) & np.roll(np.roll(on, 1, 0), 1, 1) & (t > .40); C[e] = np.array(cols, np.uint8)[np.minimum(q[e] + 1, len(cols) - 1)]
    if heat > 0 and size > 4.5:
        V = _veinpts(seed, cells if size > 11 else 6); nrm = Q / (np.linalg.norm(Q, axis=-1, keepdims=True) + 1e-6); d = np.sort(np.linalg.norm(nrm[..., None, :] - V, axis=-1) * 1.0, -1); g = (d[..., 1] - d[..., 0]) + .05 * np.sin(nrm[..., 0] * 9 + nrm[..., 1] * 7 + seed); w = max(vein * heat * min(1, size / 13), 1.35 / size) * (.55 + .45 * np.sin(nrm[..., 0] * 3 + seed) * np.sin(nrm[..., 2] * 4 + 1.3 * seed) + .25)
        if size < 12.5: C[on & (g < np.maximum(w, 1.0 / size) * .8) & (w > .7 / size)] = LAVA[2] if heat > .75 else LAVA[1]; C[on & (g < .55 / size) & (w > 1.0 / size)] = LAVA[4] if heat > .85 else LAVA[3] if heat > .6 else LAVA[1]
        else:
            for lv, c in ((1.0, 0), (.78, 2), (.50, 4), (.24, 5)) if heat > .55 else ((1.0, 0), (.70, 1), (.34, 2 if heat < .4 else 3)):
                if c == 5 and heat < .9: continue
                C[on & (g < np.maximum(w * lv, (1.15 if lv > .4 else .9) / size * (w > 0)))] = LAVA[c]
    if outline is not None: cv.put(grow1(on) & ~on, outline, x0, y0)
    paste(cv, on, C, x0, y0); return x0, y0, on


LUMPS = (((0, 0, 0), .80), ((.50, -.34, .20), .52), ((-.46, .34, .25), .50), ((-.30, -.50, -.15), .46), ((.28, .52, -.20), .44), ((.05, -.1, -.62), .50))


def crag(cv, x, y, size, R, seed=0, cols=BAS6, heat=0.0, seam=None, lead=None, **k):
    """a big stone fused from several lumps: molten seams where they meet, the whole thing turns as one body. lead = the side that burns"""
    tmp = Lay()
    for z, i, o, s in sorted([((R @ np.array(o))[2], i, o, s) for i, (o, s) in enumerate(LUMPS)]):
        p = R @ np.array(o) * size; before = tmp.on(); hit = rock(tmp, x + p[0], y + p[1], size * s * 1.18, R, seed * 10 + i, cols, heat, **k)
        if seam is not None and hit: x0, y0, on = hit; m = Lay(); m.put(on, NV, x0, y0); on = m.on(); e = grow1(on) & ~on & before; tmp.put(grow1(e) & before & ~on, LAVA[1]); tmp.put(e, seam)
    on = tmp.on()
    if lead is not None:
        l = math.hypot(*lead) + 1e-6; ux, uy = lead[0] / l, lead[1] / l
        for w_, c in ((size * .34, LAVA[2]), (size * .22, LAVA[4]), (size * .10, LAVA[6])): tmp.a[med(on & ~np.roll(np.roll(on, -int(round(uy * w_)), 0), -int(round(ux * w_)), 1)), :3] = c
    g = grow1(on); cv.put(g if lead is None else g & (YY < y + size * .35), NV); m = on; cv.a[m] = tmp.a[m]; return on


class Debris:
    """stones thrown out: real arcs, one or two bounces, they roll to a stop and stay"""
    def __init__(s, g=1.35, bounce=.34): s.S = []; s.g = g; s.b = bounce
    def add(s, f, x, y, a, v, vz, size, seed=0, z=0, spin=.45, heat=.9, flat=1.0, long=1.0, burn=12):
        s.S.append(dict(f=f, size=size, seed=seed, heat=heat, flat=flat, long=long, burn=burn)); q = s.S[-1]; vx, vy = math.cos(a) * v, math.sin(a) * v * K; ph = 0.0; T = []; sp = spin; nb = 0
        for k in range(60):
            T.append((x, y, z, ph)); x += vx; y += vy; z += vz; vz -= s.g; ph += sp
            if z <= 0:
                z = 0
                if abs(vz) > 2.6 and nb < 1: nb += 1; vz = -vz * s.b; vx *= .5; vy *= .5; sp *= .55
                else: vz = 0; q_ = .40 if math.hypot(vx, vy) > .7 else 0; vx *= q_; vy *= q_; sp *= q_
        q['T'] = T; return s
    def draw(s, st, lay, f, lo=-999, hi=9999, heat=1.0, sink=0.0, shadow=True):
        L = [(q, q['T'][min(59, f - q['f'])]) for q in s.S if f >= q['f']]
        for _, i, q, (x, y, z, ph) in sorted([(p[1], i, q, p) for i, (q, p) in enumerate(L) if lo <= p[1] < hi], key=lambda t: t[:2]):
            z_ = q['size'] * (1 - sink); k = 1 - min(.55, z / 110)
            if z_ < 1.3: continue
            if shadow: st.shade(x + 1, y + 1, z_ * 1.1 * k, z_ * .5 * k)
            rock(lay, x, y - z - z_ * .55, z_, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], heat=q['heat'] * heat * clamp(1.15 - (f - q['f']) / q['burn']), flat=q['flat'], long=q['long'])


class Rift:
    """torn fissures in the floor. paths = [(points, width px, way)]: prepared once, then draw(layer, reach px, open 0..1, heat)"""
    def __init__(s, paths):
        D = np.full((H, W), 9.0, np.float32); S = np.zeros((H, W), np.float32)
        for P, w, s0 in paths:
            l = s0; T = [l]
            for a, b in zip(P, P[1:]): l += math.hypot(b[0] - a[0], (b[1] - a[1]) / K); T.append(l)
            for i, (a, b) in enumerate(zip(P, P[1:])):
                dx, dy = b[0] - a[0], (b[1] - a[1]) / K; q = dx * dx + dy * dy + 1e-6; t = np.clip(((XX - a[0]) * dx + (YY - a[1]) / K * dy) / q, 0, 1); d = np.hypot(XX - a[0] - t * dx, (YY - a[1]) / K - t * dy); sl = T[i] + t * (T[i + 1] - T[i]); u = (sl - s0) / (l - s0 + 1e-6); ww = w * (np.clip((1 - u) * 1.25, 0, 1) ** .7) * (.78 + .22 * np.sin(sl * .23 + i)); r = d / np.maximum(ww, .35); k = r < D; D[k] = r[k]; S[k] = sl[k]
        s.D, s.S = D, S
    def draw(s, cv, reach, open_=1.0, heat=1.0):
        """heat: number or field (so a pulse can run along the cracks)"""
        o = np.clip((reach - s.S) / 20, 0, 1) * open_; on = s.D < o
        if not on.any(): return on
        L = s.D < o * 1.0 + .34 * (o > 0); L = grow1(on) | med(L & (o > .25)); cv.put(L & ~on, BAS6[0]); e = L & ~np.roll(np.roll(L, 1, 0), 1, 1); cv.put(e & ~on, BAS6[3])
        r = s.D / np.maximum(o, .01); cv.put(on, LAVA[0]); cv.put(on & (np.zeros((H, W)) + heat >= .35), LAVA[1])
        for l, c, h in ((.86, 2, .25), (.66, 3, .45), (.42, 4, .65), (.20, 6, .95)): cv.put(on & (heat > h) & (r < l * np.minimum(1, .45 + .6 * np.asarray(heat))), LAVA[c])
        return on


def jagged(seed, x, y, a, length, step=14, bend=.5):
    """a crack path along the ground"""
    r = np.random.default_rng(seed); P = [(x, y)]; l = 0; s = r.choice((-1, 1))
    while l < length: st = step * r.uniform(.6, 1.35); b = a + s * r.uniform(.15, 1) * bend; s = -s; x += math.cos(b) * st; y += math.sin(b) * st * K; l += st; P.append((x, y))
    return P


def star(seed, x, y, arms, w, fork=.8):
    """arms = [(angle, length)] -> paths for Rift, each with a side crack or two"""
    r = np.random.default_rng(seed); out = []
    for i, (a, l) in enumerate(arms):
        p = jagged(seed * 7 + i, x, y, a, l, 9); out.append((p, w * min(1.15, .55 + l / 90), 0))
        for _ in range(max(1, int(l * fork / 30))): j = int(r.integers(1, max(2, len(p) - 1))); s0 = sum(math.hypot(q[0] - o[0], (q[1] - o[1]) / K) for o, q in zip(p[:j], p[1:j + 1])); out.append((jagged(int(r.integers(9999)), *p[j], a + r.choice((-1, 1)) * r.uniform(.6, 1.1), l * r.uniform(.22, .40), 7), w * .55, s0))
    return out


def fangs(cv, x, y, R, spec, front, g, seed=0):
    """broken teeth round a crater: spec = [(angle, length, width)], g(i) = how far tooth i is out of the ground. They lean outwards"""
    for i, (a, l, w) in sorted(enumerate(spec), key=lambda q: math.sin(q[1][0])):
        if (math.sin(a) > .12) == front and g(i) > .05: crystal3(cv, x + math.cos(a) * R, y + math.sin(a) * R * K + 2, l, w, math.cos(a) * .75 + .1 * math.sin(i * 3.1), i * 1.3, .5, seed + i, BAS6, g(i), outline=NV, sides=4, glass=0, edge=BAS6[-1], tilt=.35 - .55 * max(0, math.sin(a)), grain=.07)


def bez(P0, P1, P2, u): return tuple((1 - u) ** 2 * a + 2 * u * (1 - u) * b + u * u * c for a, b, c in zip(P0, P1, P2))


def slug(F, P0, P1, P2, u0, u1, w, n=12, ph=0.0):
    """one gulp of melt on its way along a curve: rounded head at u1, long thin tail at u0, its body swells and wobbles"""
    q = []
    for i in range(n + 1):
        u = lerp(u0, u1, i / n); (x, y), (x2, y2) = bez(P0, P1, P2, u), bez(P0, P1, P2, u + .02); l = math.hypot(x2 - x, y2 - y) + 1e-6; o = w * .38 * math.sin(u * 13 + ph) * min(1, 3 * u * (1.15 - u)); q.append((x - (y2 - y) / l * o, y + (x2 - x) / l * o))
    for i in range(n):
        (x0, y0), (x1, y1) = q[i], q[i + 1]; w0, w1 = (max(.9, w * ((j + .6) / n) ** 1.1 * (1 + .22 * math.sin(j * 1.7 + ph)) * (1 if j < n else .8)) for j in (i, i + 1)); dx, dy = x1 - x0, y1 - y0; t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1); np.maximum(F, 1 - np.hypot(XX - x0 - t * dx, YY - y0 - t * dy) / (w0 + (w1 - w0) * t), out=F)
    return F


def burst(x, y, T, u, s=1.0):
    """hit star as heat: uneven tapered tongues, white at the root, red at the tip. T = [(angle, length, root width, bend)]"""
    m = blob(x, y - 8 * s, 46 * s * u ** .5, 36 * s * u ** .5, .5) * 1.1
    for a, l, w, b in T:
        l *= u * s; w *= s; X, Y = x, y; n = 7
        for i in range(n): t = i / n; a_ = a + b * t; X1, Y1 = X + math.cos(a_) * l / n, Y + math.sin(a_) * l / n * .95; m = np.maximum(m, segm(X, Y, X1, Y1, w * (1 - t) ** 1.1 + .6, w * (1 - t - 1 / n) ** 1.1 + .3) * (1.08 - .66 * t)); X, Y = X1, Y1
    return m


def flame(cv, h, k=0):
    """the gas of the fluid sim. late = the thin dark rims go first, so dying fire breaks into few clean licks"""
    if k < 6: steps_(cv, h, (.11, .21, .33, .47, .63, .81, 1.02, 1.28), FIRE[1:], soft=1.0, speck=14)
    elif k < 8: steps_(cv, h, (.17, .25, .36, .50, .66, .84, 1.05, 1.3), FIRE[1:], soft=1.2, speck=24)
    else: steps_(cv, h, (.22, .33, .47, .63, .84, 1.05, 1.3), FIRE[2:], soft=1.3, speck=30)


class _Fast:
    """the same plume living faster: small blasts are over sooner"""
    def __init__(s, P, f0, q): s.P, s.f0, s.q = P, f0, q
    def add(s, f, x, y, vx, vy, r0, r1, grow, life, hot, cool, drag=.82, rise=.35, **k): s.P.add(s.f0 + (f - s.f0) * s.q, x, y, vx, vy, r0, r1, grow, life * s.q, hot, cool / s.q, drag, rise, **k)


def plume(P, f0, x, y, s, seed=1, stem=8, cap=10, fast=1.0):
    """the fire mountain of one impact: white dome, rolling skirt along the ground, stem and cap. s = size"""
    r = np.random.default_rng(seed); P = _Fast(P, f0, fast)
    P.add(f0, x, y - 20 * s, 0, -2 * s, 40 * s, 54 * s, 1.5, 8, 2.1, .23, z=12 * s, seed=seed, tear=.6)
    for i in range(11):
        a = math.pi * (1.0 + (i + r.uniform(-.3, .3)) / 10); v = r.uniform(15, 24) * s; P.add(f0 + 1, x + math.cos(a) * 26 * s, y - 14 * s + math.sin(a) * 10 * s, math.cos(a) * v, math.sin(a) * v * .8, 10 * s, r.uniform(16, 25) * s, 1.8, r.integers(10, 14), r.uniform(1.7, 2.1), r.uniform(.20, .26), .78, .30 * s, z=r.uniform(-10, 10) * s, seed=int(r.integers(99)))
    for i in range(cap):
        u = (i + .5) / cap * 2 - 1; P.add(f0 + 1 + (i % 2), x + u * 12 * s, y - 22 * s, u * 9 * s, -(25 - 7 * u * u + r.uniform(-1.5, 1.5)) * s, 10 * s, (27 - 9 * abs(u) + r.uniform(-3, 3)) * s, 3.0, r.integers(13, 16), r.uniform(2.0, 2.3), r.uniform(.20, .24), .84, .22 * s, z=(8 - 12 * abs(u)) * s, seed=int(r.integers(99)), tear=.42)
    for i in range(9):                                      # smoke born inside the fire: it takes over when the colour is gone
        u = (i % 5 - 2) / 2; P.add(f0 + 4 + i // 2, x + u * 20 * s, y - (50 + 9 * i) * s, u * 4 * s, -(7 + i % 3) * s, 8 * s, (25 - 4 * abs(u) - (i % 3) * 3) * s, 3, 11.4 - i * .45, .62, .25, .88, .12 * s, z=-12 * s, seed=i * 5 + seed, tear=.40 if i < 6 else .30)
    for k in range(stem - 1): P.add(f0 + 2 + k, x + r.uniform(-8, 8) * s, y - 12 * s, r.uniform(-1, 1) * s, -r.uniform(13, 16) * s, 13 * s, (22 - 1.4 * k) * s, 2, 9.5 - k * .4, 1.7 - .10 * k, .17 + .012 * k, .83, .25 * s, z=4 * s, seed=int(r.integers(99)), tear=.42 - .03 * k)


def surge(B, Fr, f, x, y, r, v, s, n=26, life=10, seed=0, drag=.76):
    """dust thrown out flat along the ground: many small lumps in uneven bunches that join into one rolling skirt, then thin out. B, Fr = the half behind / in front"""
    g = np.random.default_rng(seed + 5); b = g.uniform(0, 6.28, 3)
    for i in range(n): a = 6.2832 * (i + g.uniform(-.5, .5)) / n; k = .78 + .22 * math.sin(3 * a + b[0]) + .16 * math.sin(5 * a + b[1]); vv = v * k * g.uniform(.8, 1.12); (Fr if math.sin(a) > .05 else B).add(f + (i % 3 == 2), x + math.cos(a) * r, y + math.sin(a) * r * K, math.cos(a) * vv, math.sin(a) * vv * K - .3, s * .7, s * (.65 + .6 * k) * g.uniform(.75, 1.1), 2, life * g.uniform(.7, 1.0), 0, 0, drag, .05, z=math.sin(a) * 8, seed=int(g.integers(99)), tear=.15, stretch=.05)


# ------------------------------------------------------------------------------------------------ the ground at the target: one set of cracks for warn, impact and crater
RC = 30                                                                # radius of the lava lake


@lru_cache(None)
def _rift(): return Rift(star(4, FX, FY, [(-2.95, 78), (-2.2, 46), (-1.35, 40), (-.75, 54), (-.15, 84), (.65, 60), (1.5, 44), (2.35, 70)], 4.6))


def cracks(st, T, reach, open_, heat, n):
    """heat pulses run outwards along the cracks, one beat per loop"""
    R_ = _rift(); h = heat + .22 * np.sin(2 * math.pi * (T / n) - R_.S / 11); R_.draw(st.ground, reach, open_, h)


def stain(st, r, a=.5, seed=62):
    """burnt ground: the only see-through thing on the floor"""
    rho, th = polar(FX, FY, K); n = .10 * np.sin(3 * th + 1) + .08 * np.sin(5 * th + 2.2) + .05 * np.sin(11 * th); st.ground.alpha = a; st.ground.put(rho < r * (1 + n), (30, 14, 30)); st.ground.alpha = a * .55; st.ground.put(rho < r * (.66 + n), (20, 10, 26)); st.ground.alpha = 1.0


def sucked(lay, T, N_, n, r0=66, rel=None, seed=3, stop=None):
    """embers drawn in along the ground in a spiral; they sink into the middle and flare up there"""
    for i, a, l, r in cyc(T, N_, n, (6, 9), seed, rel, stop):
        a0, rr, tu = r.uniform(0, 6.28), r0 * r.uniform(.62, 1.0), r.uniform(.8, 1.5); p = lambda t: (FX + math.cos(a0 + tu * t) * (rr * (1 - t) ** .8 + 5), FY + math.sin(a0 + tu * t) * (rr * (1 - t) ** .8 + 5) * K - 2 - 12 * math.sin(math.pi * t) ** 2); t = a / l
        lay.line([p(max(0, t - q)) for q in (.13, .09, .04, 0)], LAVA[2 if t < .3 else 3 if t < .55 else 4 if t < .8 else 5], 1); lay.px(*p(t), LAVA[4 if t < .5 else 6], 2 if i % 2 and t > .2 else 1)


def hush(st, k=.30):
    """the light of the fire does not bleach what glows itself: on the cracks and the lake it is turned down"""
    if st.glow is not None: m = st.ground.a[..., 3] == 255; st.glow[m] *= k


def warn(st, T, k=1.0, rel=None):
    """k 0..1 = how far it has opened. The ground bursts in irregular cracks, they glow stronger beat by beat, embers are sucked in, the shadow of the thing that comes lies in the middle"""
    b = .5 + .5 * math.sin(2 * math.pi * T / N); st.mark('impact_center', FX, FY); st.pool(FX, FY, 30 + 34 * k, (255, 96, 24), (.22 + .10 * b) * k); st.pool(FX, FY, 14 + 12 * k, (255, 150, 50), (.10 + .10 * b) * k)
    stain(st, 34 * k, .34); cracks(st, T, 18 + 46 * k, .75 * k + .1, .72 + .18 * b, N); st.shade(FX, FY, 25 * k, 25 * k * .56, .34); st.shade(FX, FY, 19 * k, 19 * k * .56, .56); hush(st); m = st.ground.a[..., 3] == 255; st.shadow.a[m] = 0              # the cracks burn through the shadow
    for i, a, l, r in cyc(T, N, 5, (6, 8), 9, rel):                    # chips of the floor tremble up and fall back
        q, d = r.uniform(0, 6.28), r.uniform(14, 40); z = 13 * (a / l) * (1 - a / l) * 4 * r.uniform(.5, 1); x, y = ground(FX, FY, d, q); s = 2.6 + 1.8 * r.random(); st.shade(x + 1, y + 1, s, s * .5); rock(st.residue, x, y - z - 1, s, rotm(a * .7 + i, a * .5, 0), 60 + i % 5, SANDROCK, faces=8, outline=SANDROCK[0])
    sucked(st.residue, T, N, 13, 64, rel)
    return st


# ------------------------------------------------------------------------------------------------ the meteor
MS = 17.5                                                              # 40 px across


def tail(T, N_, x, y, L, w, hot, seed=5, beats=5, sway=3.0, cut=0.0):
    """fire torn upwards off a falling thing: round hot head at (x, y), it thins, frays and cools. The streaks run up it and fit the loop"""
    m = int(L * 1.6) + 4; U = np.linspace(0, 1, m, dtype=np.float32)[:, None]; c = np.linspace(-1, 1, int(max(7, w * 2.4)), dtype=np.float32)[None]; k = T / N_
    n = wavp(seed, c * 1.1 + seed, U * L / 22 - k * beats, 32, beats); ww = w * np.clip(U / .12 + .55, 0, 1) ** .7 * (1 - U) ** .72 * (1 + .24 * wavp(seed + 2, np.float32(.5), U * L / 26 - k * beats, 32, beats)); off = c * ww / 2 + sway * U * wavp(seed + 1, np.float32(.5), U * L / 30 - k * beats, 32, beats)
    h = hot * (1 - .66 * U ** .85) - .85 * np.abs(c) ** 2.4 * (.6 + .4 * U) + .30 * n * (.25 + U); return splat(np.float32(x) + off, np.float32(y) - U * L, np.clip(h, 0, 2))


def torn(S, w):
    """smoke is torn, never a ball. w = place in the loop"""
    u, v = _gx / 13, _gy / 13 + w * 8; return cv2.remap(S, np.float32(_gx + 5 * wavp(61, u, v, 40, 8)), np.float32(_gy + 4 * wavp(62, u, v, 40, 8)), cv2.INTER_LINEAR) * np.clip(1 + .35 * wavp(63, u * 1.5, v * 2, 60, 16), .3, 1.4)


def meteor(st, T, z=0.0):
    """the contact point lies at (FX, FY); it rolls forward over a slanted axis, one turn per loop. Below it the air burns white, above it fire and smoke are torn away"""
    x, y = FX, FY - MS * 1.02 - z; a = 2 * math.pi * T / NM; ax = np.array([.86, .30, .41]); ax /= np.linalg.norm(ax); X_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + math.sin(a) * X_ + (1 - math.cos(a)) * X_ @ X_
    st.mark('projectile_center', x, y); st.mark('projectile_ground', FX, FY); st.mark('shadow_center', FX, FY)
    S = np.zeros((H, W), np.float32)                                   # smoke at the end of the tail
    for i, a_, l, r in cyc(T, NM, 13, (4.5, 6), 21): t = a_ / l; q = r.uniform(-1, 1); S = np.maximum(S, blob(x + q * (9 + 7 * t), y - 46 - a_ * 17, (8 + 11 * math.sin(math.pi * min(1, t * .9 + .12))) * (1 - .25 * abs(q)), None, .8) * (1 if t < .75 else (1 - t) * 4))
    h = np.maximum.reduce([tail(T, NM, x, y + 8, 122, 46, 1.95, 5), tail(T, NM, x - 11, y + 4, 78, 22, 1.65, 12, 4, 4), tail(T, NM, x + 12, y + 3, 92, 22, 1.65, 17, 5, 4)])
    smoke(st.trail, torn(S, T / NM), h); burn(st.trail, h, [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)])
    for i, a_, l, r in cyc(T, NM, 12, (4, 7), 33):                     # sparks torn off at the sides
        q = r.choice((-1, 1)); v = r.uniform(1.0, 3.2); X, Y = x + q * (15 + v * a_), y + 8 - a_ * r.uniform(11, 17); embers(st.trail, [(X, Y, q * v, -10, a_ / l, 2 if i % 2 else 1)])
    head = np.zeros((H, W), np.float32); q = np.hypot(_gx - x, (_gy - y) * .96); n = wavp(41, np.arctan2(_gy - y, _gx - x) * 12 / 2 / math.pi * 2, np.float32(T / NM * 3), 24, 3); head = np.clip(1.55 - np.abs(q - MS * 1.08) / np.clip(4.2 + 1.6 * n, 2.6, 8) - .9 * np.clip((y + 2 - _gy) / 12, 0, 2), 0, 2) * (q > MS * .6)      # the burning bow wave on its lower side
    burn(st.projectile, head, [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)], speck=6); crag(st.projectile, x, y, MS, R, seed=3, heat=1.15, vein=.13, seam=LAVA[4], lead=(0, 1)); return st


# ------------------------------------------------------------------------------------------------ the crater
FANG = ((-2.75, 20, 6.4), (-2.2, 14, 5.6), (-1.25, 12, 5.6), (-.65, 18, 6.2), (-.1, 14, 5.6), (.5, 13, 6.2), (1.15, 9, 5.4), (1.9, 10, 6), (2.5, 16, 6.2), (3.0, 11, 5))
TUFTS = ((-27, -11, 17, 0), (22, -14, 22, 3), (30, 8, 14, 5), (-19, 14, 12, 7))               # small fires on the rim: x, y, height, look


@lru_cache(None)
def _plates():
    """the crust of the lake: about thirty black plates, each one is pushed round on its own small circle, so the gaps open and close and the loop has no seam"""
    r = np.random.default_rng(8); P = [(0, 0)]
    for _ in range(900):
        a, q = r.uniform(0, 6.28), RC * 1.25 * math.sqrt(r.random()); p = (math.cos(a) * q, math.sin(a) * q)
        if all(math.hypot(p[0] - o[0], p[1] - o[1]) > 9.6 for o in P): P.append(p)
    P = np.array(P); return P, r.uniform(1.4, 2.9, len(P)), r.uniform(0, 6.28, len(P)), r.choice((-1, 1), len(P)), r.random(len(P))


def lake(G, inn, T, heat):
    """heat 1.3 = all melt, .6 = plates with orange gaps, 0 = cold and black"""
    P, am, ph, sg, val = _plates(); q = 2 * math.pi * T / NL; X, Y = XX - FX, (YY - FY) / K; n = _TX[1][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]; X, Y = X + 2.4 * n, Y + 2.4 * _TX[2][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]; d = np.stack([np.hypot(X - x - a * math.cos(q * s + p), Y - y - a * math.sin(q * s + p)) for (x, y), a, p, s in zip(P, am, ph, sg)])
    o = np.partition(d, 1, 0); i = d.argmin(0); v = o[1] - o[0]; w = (.5 + 4.6 * max(0, heat) ** 1.25) * (.80 + .35 * np.sin(q + ph[i]) * .6 + .45 * n); pl = med(inn & (v > w)); G.put(inn, LAVA[1] if heat > .12 else BAS6[1])
    for l, c, h in ((.92, 2, .22), (.66, 3, .35), (.40, 4, .50), (.17, 5, .80)):
        if heat > h: G.put(med(inn & (v < np.maximum(w * l, .8))), LAVA[c])
    G.put(pl, BAS6[1]); G.put(pl & np.roll(np.roll(pl, 2, 0), 1, 1) & (val[i] > .40), BAS6[2]); e = pl & ~np.roll(np.roll(pl, 1, 0), 1, 1) & np.roll(np.roll(pl, -1, 0), -1, 1); G.put(e, BAS6[3])


def pool(G, T, heat, g=1.0):
    """lake of lava in a burst rim of basalt: far wall lit by the melt, near lip dark against it"""
    d, a = polar(FX, FY, K); rr = np.random.default_rng(40); n = sum(rr.uniform(.4, 1) / (i ** .6) * np.sin(i * a + rr.uniform(0, 6.28)) for i in (2, 3, 5, 8)) * .5; R_ = RC * g * (1 + .13 * n); inn = d < R_; out = d < R_ + 4.4 * min(1, g * 1.3) * (1 + .45 * np.sin(7 * a) * np.sin(3 * a + 1))
    rim = out & ~inn; G.put(grow1(out), BAS6[0]); G.put(rim, BAS6[2]); G.put(med(rim & (YY < FY - 1 + (XX - FX) * .5)), BAS6[3]); G.put(rim & ~np.roll(np.roll(rim, 1, 0), 1, 1) & (YY < FY + RC * .2), BAS6[4]); G.put(rim & (YY > FY + RC * K * .35) & np.roll(inn, 2, 0), BAS6[3]); lake(G, inn, T, heat)
    wall = inn & ~np.roll(inn, 3, 0); G.put(wall, LAVA[0] if heat > .3 else BAS6[0]); e = wall & ~np.roll(wall, -1, 0) & np.roll(inn, -1, 0); G.put(e, LAVA[3] if heat > .6 else LAVA[1] if heat > .2 else BAS6[2]); return inn


def crater(st, T, heat=.62, fire=1.0, g=1.0, teeth=lambda i: 1.0, rel=None, stop=None, sink=0.0, open_=1.0):
    """T runs on through impact (T < 0), loop and end. fire = size of the small flames"""
    b = .5 + .5 * math.sin(2 * math.pi * T / NL); st.mark('impact_center', FX, FY)
    if heat > .1: st.pool(FX, FY, 62, (255, 92, 24), (.24 + .06 * b) * min(1, heat * 1.5)); st.pool(FX, FY - 2, 34, (255, 140, 46), (.10 + .05 * b) * min(1, heat * 1.5))
    stain(st, 50, .5 * min(1, open_ * 1.4)); cracks(st, T, 92, open_, heat * .95, NL); fangs(st.back, FX, FY, RC + 3.5, FANG, False, teeth); pool(st.ground, T, heat, g)
    if heat > .4:
        for i, a, l, r in cyc(T, NL, 5, (5, 8), 5, rel, stop):         # bubbles swell in the melt and burst
            q, d = r.uniform(0, 6.28), RC * .72 * math.sqrt(r.random()); x, y = ground(FX, FY, d, q); t = a / l; s = 1.2 + 2.6 * t
            if t < .8: st.ground.disc(x, y, s + 1, s * .8 + 1, LAVA[1]); st.ground.disc(x, y, s, s * .8, LAVA[4]); st.ground.px(x - 1, y - s * .5, LAVA[6], 1)
            else: st.ground.line([(x - 4, y), (x - 2, y - 4)], LAVA[5], 1); st.ground.line([(x + 3, y), (x + 2, y - 5)], LAVA[4], 1); st.ground.px(x, y - 6, LAVA[4], 1)
    if fire > .08:
        for x, y, L, i in TUFTS:
            h = tuft(T, NL, FX + x, FY + y, L * fire * (1 + .10 * math.sin(2 * math.pi * T / NL * 2 + i)), i, 1.6)
            if h is not None: burn(st.back if y < 0 else st.front, h)
    fangs(st.front, FX, FY, RC + 3.5, FANG, True, teeth); hush(st)
    if fire > .3:
        E = []
        for i, a, l, r in cyc(T, NL, 10, (7, 12), 15, rel, stop): q, d = r.uniform(0, 6.28), RC * math.sqrt(r.random()); x, y = ground(FX, FY, d, q); v = r.uniform(2.2, 3.8); E.append((x + 2.4 * math.sin(a * .7 + i), y - v * a, 0, -v * .9, a / l, 2 if i % 3 == 0 else 1))
        embers(st.front, E)
    return st


# ------------------------------------------------------------------------------------------------ the impact
TONGUES = ((-3.10, 150, 11, .16), (-2.80, 92, 13, .2), (-2.52, 176, 15, -.10), (-2.26, 108, 14, .25), (-2.02, 136, 13, -.12), (-1.74, 200, 18, .10), (-1.44, 120, 15, -.2), (-1.10, 152, 12, .22), (-.80, 98, 14, -.25), (-.52, 126, 11, .2), (-.20, 82, 11, -.1), (-.02, 124, 8, -.12))
S_ = .56                                                               # size of the blast: 1 = the full screen one of the collection
AHEAD = _gy > FY + np.maximum(2, np.sqrt(np.clip(1 - ((_gx - FX) / RC) ** 2, 0, 1)) * RC * K - 1)          # in front of the hole: fire stands IN it, it never hangs over the near lip


def _crown():
    """gulps of liquid lava: (angle, way, apex, width, birth, time of flight)"""
    r = np.random.default_rng(27); return [(i / 13 * 6.283 + r.uniform(-.16, .16), r.uniform(50, 84) * (1 if i % 2 else .8), (24, 42, 33, 54)[i % 4] * r.uniform(.85, 1.15), (6.6, 4.2, 5.4)[i % 3], r.uniform(.3, 1.6), r.uniform(6.0, 9.0), i) for i in range(13)]


CROWN = _crown()


@lru_cache(None)
def _blast():
    """the whole explosion, simulated once"""
    F = Fluid(3, rise=.26, cool=.86, burn=.016, curl=.5, drag=.955, turb=1.0, fade=.90, press=.8, weight=-.08); P = Puffs(); D = Debris(g=2.7, bounce=.27); DB, DF = Puffs(), Puffs(); out = []; X, Y = FX, FY
    plume(P, 0, X, Y, S_, fast=.92)
    for i, (dx, dy, z, a, v, vz, s, sd) in enumerate(((-30, -6, 14, -2.80, 5.6, 9, 7.5, 1), (26, -7, 18, -.45, 5.8, 8.6, 6.0, 2), (34, 5, 3, .55, 5.8, 10, 6.8, 4), (-33, 6, 3, 2.50, 5.2, 9, 5.2, 5), (-6, -8, 22, -1.85, 7.0, 8.4, 4.4, 3), (-21, 12, 4, 1.95, 5.4, 10, 5.0, 9), (30, -10, 8, -.95, 6.8, 9.6, 4.2, 11))): D.add(1, X + dx, Y + dy, a, v, vz, s, seed=sd, z=z)
    q = D.S[0]
    for j in range(7): x, y, z, _ = q['T'][j + 1]; x0, y0, z0, _ = q['T'][j]; P.add(2 + j, x, y - z - 3, (x - x0) * .12, ((y - z) - (y0 - z0)) * .12, 5 - .3 * j, 4.4 - .4 * j, 2, 5, 1.1 - .05 * j, .22, .8, .10, z=-30, seed=j, tear=.25)          # the biggest stone drags its own fire
    surge(DB, DF, 1, X, Y + 1, RC, 8.5, 8, 28, 10)
    dd = np.hypot(XX - X, (YY - Y + 6) / .80) + 1; ux, uy = (XX - X) / dd, (YY - Y + 6) / dd
    for f in range(NI):
        if f < 3: m = burst(X, Y - 5, TONGUES, (.70, .95, 1.08)[f], S_ * .98); F.emit(m, heat=(2.0, 1.8, 1.45)[f], mix=0, rough=0); v = (15, 10, 5)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v, uy * v - 3, .8)
        if f >= 3: F.cool = .74 if f < 6 else .62
        F.heat[AHEAD] = 0; F.step(); out.append(F.heat.copy())
    return out, P, D, DB, DF


def crown(st, f, front):
    """the liquid itself: thick gulps leave the hole on arcs, stretch, fall and splash; each splash cools on the ground"""
    F = np.zeros((H, W), np.float32)
    for a, w_, hi, w, b, dur, i in CROWN:
        if (math.sin(a) > .1) != front: continue
        x0, y0 = ground(FX, FY, 15, a); x1, y1 = ground(FX, FY, w_, a); t = (f - b) / dur
        if t <= 0: continue
        if t < 1.22: slug(F, (x0, y0 - 4), ((x0 + x1) / 2, (y0 + y1) / 2 - 2 * hi), (x1, y1), clamp(t * 1.10 - .36 + .14 * t), clamp(t), w * (1 - .25 * t), ph=i * 1.9)
        if t >= 1 and f < 16.5:                                              # splash
            k = (f - b - dur) / min(1.1 * dur, 16.5 - b - dur); s = w * 1.25 * max(0, 1 - .75 * k) * (k < 1) + .01; G = st.ground; rho, th = polar(x1, y1, K); q = rho / (s * (1 + .24 * np.sin(3 * th + i) + .16 * np.sin(5 * th + 2 * i))); G.put((q < 1.35) & (rho < s + 2.5), LAVA[0]); G.put(q < 1, LAVA[1 + (k < .6)])
            if k < .55: G.disc(x1 - .5, y1, s * .55, s * .55 * K, LAVA[4 if k < .3 else 3])
            if k < .45: [st.debris.px(x1 + c * (3 + 13 * k), y1 - 18 * k * (1 - k) * 2 - 2, LAVA[4], 2) for c in (-1, 1)]
    if F.any(): steps_(st.front if front else st.back, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2], LAVA[3], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=10)


def impact(st, f):
    heat, P, D, DB, DF = _blast(); T = f - NI; w = (1.0, 1.0, .92, .82, .74, .66, .58, .50, .42, .35, .28, .22, .16, .12, .08, .05, .02, 0)[f]
    if w: st.pool(FX, FY, 60 + 76 * w ** .6, (255, 120, 36), .62 * w); st.pool(FX, FY, 34 + 50 * w, (255, 176, 80), .50 * w)
    grow = lambda i: back(clamp((f - 1 - (i % 3) * .5) / 2.4), 2.2) if f > 1 else 0
    crater(st, T, lerp(1.35, .62, clamp((f - 2) / 12)), clamp((f - 8) / 8), back(clamp((f + 1) / 3), 1.4), grow, rel=-11); DB.draw(st.back, f, fire=[], smoke=DUSTY, rim=None)
    D.draw(st, st.back if f < 10 else st.debris, f, hi=FY - 4); crown(st, f, False); flame(st.impact, heat[f], f); P.draw(st.impact, f, where=~AHEAD); crown(st, f, True); D.draw(st, st.debris, f, lo=FY - 4); DF.draw(st.dissipate, f, fire=[], smoke=DUSTY, rim=None)
    r = np.random.default_rng(6); E = []
    for i in range(34):                                                # sparks on even rays, they only ever move apart
        a = -3.1 + 3.06 * (i + r.uniform(.1, .9)) / 34; v, b, l = r.uniform(9, 19), r.uniform(1, 2.4), r.uniform(6, 13); t = f - b
        if 0 <= t < l: q = (1 - .88 ** t) / .12; vx, vy = math.cos(a) * v * .88 ** t, math.sin(a) * v * .88 ** t + .45 * t; E.append((FX + math.cos(a) * (26 + v * q), FY - 14 + math.sin(a) * (22 + v * q) + .225 * t * t, vx, vy, t / l, 2 if i % 3 else 1))
    embers(st.debris, E); hush(st); return st


def cold(st, f):
    """it cools from the rim to the middle, goes black, the teeth break down into the ground and the ground closes"""
    k = (f + 1) / NE_; D = _blast()[2]; crater(st, f, max(0, .62 - .95 * k), clamp(1 - k * 2.2), 1 - .10 * clamp((k - .5) * 2), lambda i: clamp(1.25 - 1.25 * clamp((k - .30 - .05 * (i % 4)) / .50)), stop=2, open_=1 - .75 * clamp((k - .25) / .7))
    D.draw(st, st.debris, 99, sink=clamp((k - .35) / .5)); g = clamp((k - .62) / .38)
    if 2 <= f < 13:                                                    # the last steam: thin pale wisps that curl up out of the crust, thin out and tear from below
        for i, (ox, oy, b, h, sw) in enumerate(((-15, 2, 1.6, 50, 1), (4, -4, 2.8, 62, -1), (18, 3, 2.2, 44, -1), (-5, 7, 4.4, 50, 1))):
            t = (f - b) / 7.0
            if not 0 < t < 1: continue
            hi, lo = 1 - (1 - t) ** 1.7, clamp((t - .42) / .58) ** 1.3; m = np.zeros((H, W), bool); m2 = m.copy()
            for j in range(81):
                q = j / 80
                if not lo <= q <= hi: continue
                u = clamp((q - lo) / max(.05, hi - lo)); x = FX + ox + sw * (1 + 7.5 * q ** .8) * math.sin(q * 9.5 - t * 3.4 + i); y = FY + oy - 3 - h * q; w = (.75 + 1.75 * math.sin(math.pi * u) ** .9 * (.55 + .45 * math.sin(q * 17 + i * 2))) * (1 - .40 * t)
                e = np.hypot(_gx - x, (_gy - y) * .8); m |= e < w; m2 |= np.hypot(_gx - x + .9, (_gy - y) * .8 + .5) < w - .95
            c = STEAM[0 if t > .72 else 1]; st.dissipate.put(m, c); st.dissipate.put(m & m2, STEAM[1 if t > .72 else 2])
    if g > 0: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - g)).astype(np.uint8)
    return st


# ------------------------------------------------------------------------------------------------ the cast: out of her hand
def cast(st, d, f):
    """fire is drawn into her open hand, flares up white (the hand arrives at frame 2) and shoots out of it into the sky, up and away along the cast; sparks rain back"""
    hx_, hy_ = d.hand; sg = 1 if hx_ >= FX else -1; lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); st.mark('emission', hx_, hy_); t = f - 3.0
    k = (.06, .22, .80, 1.10, .86, .56, .32, .12)[f]; st.pool(hx_ + sg * 3, hy_, 13 + 17 * k, (255, 130, 40), .46 * k); k *= 1 if d.away else .80      # seen from the front it stays small: her face is always free
    r = np.random.default_rng(4); E = []; X, Y = hx_ + sg * (2 if d.away else 6), hy_ - (2 if d.away else 0)
    for i in range(22):                                                # embers pulled into the hand
        a, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(15, 30), -1.6 + 4.2 * i / 22; q = (f - b) / 2.4
        if 0 <= q < 1 and math.cos(a) * sg > -.55: p = lambda q: (X + math.cos(a + 1.3 * q) * (r0 * (1 - q) + 2), Y + math.sin(a + 1.3 * q) * (r0 * (1 - q) + 2) * .8); lay.line([p(max(0, q - z)) for z in (.24, .12, 0)], FIRE[4 if q < .35 else 6 if q < .75 else 8], 1); lay.px(*p(q), FIRE[6 if q < .5 else 8], 2 if i % 2 else 1)
    L = 27 * k; G = licks8(f, 8, [(X - 3.5, Y + 4, -2.05, L * .76, 9 * k ** .5, .5, 0, 1.5, 0, .10), (X + 3.5, Y + 4, -1.1, L * .84, 9 * k ** .5, -.5, 2, 1.5, 0, .10), (X, Y + 5, -1.57 + .25 * d.dx, L * 1.15, 11 * k ** .5, .1, 4, 1.7, 0, .10)], 7, .34, .25, .6) if L > 6 else np.zeros((H, W), np.float32)
    if f: G = np.maximum(G, np.clip(1.80 - (np.hypot(_gx - X, _gy - Y) + 1.3 * wavp(51, np.arctan2(_gy - Y, _gx - X) * 8 / 2 / math.pi, np.float32(f * .7), 8, 32)) / (2.0 + 4.4 * k), 0, 2))
    if t > 0:                                                          # the signal: a comet that gets faster, frays and burns out high above
        way = lambda q: (X + d.dx * 62 * q + sg * 5 * min(1, q * 4) * (abs(d.dx) < .9), Y + d.dy * 30 * q - 172 * q); at = lambda t: clamp(.10 * t + .060 * t * t); s1 = at(t); hot = (1.72, 1.72, 1.66, 1.25, .80)[int(t)]; thin = (1, 1, 1, .72, .42)[int(t)]
        def arm(o, w, ln, h_, sd): s0 = max(0, s1 - ln * (.14 + .09 * t)); P = [way(q) for q in np.linspace(s1, s0, 18)]; P = [(x + o * math.sin(min(1, j / 9) * 1.57) + 1.6 * math.sin(j * .8 + f * 2 + sd), y) for j, (x, y) in enumerate(P)]; return comet(P, w * thin, h_, -f * 2, sd)
        G = np.maximum.reduce([G, arm(0, 15 * (1 - .25 * s1), 1.25, hot, 7), arm(-4.5, 8, .80, hot * .86, 9), arm(4.5, 8, 1.0, hot * .86, 12)])
        for i in range(30): b = r.uniform(.8, 3.6); a = t - b; v = r.uniform(-2.2, 2.2); x, y = way(at(b)); (0 <= a < 3) and E.append((x + v * (a + 1), y + .9 * a * a + 3, v, 2, a / 3, 2 if i % 3 == 0 else 1))
        tie = (0, 1, 1, .78, 0)[int(t)]
        if tie:                                                        # the burning rope between hand and comet: the viewer sees who throws it
            Q = np.linspace(0, max(.02, s1 - .03), 26); V = [way(q) for q in Q]; V = [(x + (1.2 + 3.2 * math.sin(math.pi * j / 25)) * math.sin(j * .62 - f * 2.1), y) for j, (x, y) in enumerate(V)]
            for j, (x, y) in enumerate(V): G = np.maximum(G, (1.95 - .55 * j / 25) * tie * np.clip(1.45 - np.hypot(_gx - x, _gy - y) / ((4.6 - 1.4 * math.sin(math.pi * j / 25)) * tie), 0, 1))
    if f in (3, 4):                                                    # the burst of the throw
        a0 = math.atan2(-172, d.dx * 62 + .01)
        for j, (b, l) in enumerate(((-1.9, 13), (-1.25, 19), (-.6, 15), (.6, 15), (1.25, 19), (1.9, 13))):
            a = a0 + b; g, l = ((4, l), (13, l * .75))[f - 3]
            if math.cos(a) * sg < -.35 and not d.away: continue        # never towards her face
            for m in np.linspace(0, 1, 9): G = np.maximum(G, (1.9, 1.35)[f - 3] * (1 - .35 * m) * np.clip(1.5 - np.hypot(_gx - X - math.cos(a) * (g + l * m), _gy - Y - math.sin(a) * (g + l * m)) / ((3.1, 2.1)[f - 3] * (1 - .75 * m)), 0, 1))
    if f == 7: nc, lab, stat, _ = cv2.connectedComponentsWithStats((G > .42).astype(np.uint8), connectivity=8); keep = (lab > 0) & (stat[lab, 4] >= 22); G = np.where(cv2.dilate(keep.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0, G, 0).astype(np.float32)      # no loose crumbs of flame
    burn(lay, G, speck=8); embers(lay, E); return st


# ------------------------------------------------------------------------------------------------ frames
def forward(d, phase, f):
    st = Stage()
    if phase == 'cast': return cast(st, d, f)
    if phase == 'warn_start': return warn(st, f - NS, smooth((f + 1) / (NS + 1), 0, 1), rel=-NS)
    if phase == 'warn': return warn(st, f)
    if phase == 'meteor': return meteor(st, f)
    if phase == 'impact': return impact(st, f)
    if phase == 'crater': crater(st, f, rel=-11); _blast()[2].draw(st, st.debris, 99); return st
    return cold(st, f)


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area_draw(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    ev = {'cast': [(0, 'anticipation'), (3, 'release')], 'warn_start': [(0, 'warning')], 'warn': [], 'meteor': [], 'impact': [(0, 'impact'), (NI - 4, 'smoke_gone')], 'crater': [], 'crater_end': [(NE_ - 1, 'ground_clear')]}[phase]
    nxt = {'cast': None, 'warn_start': 'warn', 'warn': 'impact', 'meteor': 'impact', 'impact': 'crater', 'crater': 'crater_end', 'crater_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': {} if phase == 'cast' else {k: 'y_sorted' for k in ('trail', 'projectile', 'front', 'impact', 'debris', 'dissipate')}}
    if phase == 'cast': m.update(origin='caster_feet', note='start the part warn_start at the target on the event release (150 ms), never before: the ground cracks because she throws')
    if phase == 'meteor': m.update(origin='projectile_center', fall_speed_px_per_s=FALL, start_height_px=HIGH, starts_ms_before_impact=260, note='drawn with its contact point at projectile_ground, height 0: the game lifts trail and projectile by the height and lowers them at the fall speed. Its shadow is in the part warn')
    if phase in ('impact', 'crater', 'crater_end', 'warn', 'warn_start'): m.update(ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 60})
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 60})
    return m


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    T = (d.dx * REACH, d.dy * REACH); t = 600
    return {'len': 3400, 'moments': [100, 200, 300, 400, 550, 600, 700, 850, 1050, 1350, 2000], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'warn_start', 'at': 150, 'pos': T}, {'part': 'warn', 'at': 450, 'until': t, 'pos': T}, {'part': 'meteor', 'at': t - 260, 'until': t, 'pos': T, 'z': HIGH, 'fall': FALL}, {'part': 'impact', 'at': t, 'pos': T}, {'part': 'crater', 'at': t + NI * 50, 'until': 2600, 'pos': T}, {'part': 'crater_end', 'at': 2600, 'pos': T}]}


# ================================================================================================ AREA: a rain of meteors round her
# The game (element_caster.gd cast_area, mayhem_wave.gd): tier 3, radius 104 px round her, four stages; at the last one it leaves lava on the ground.
# Story, as in the original: she raises her hand, fire pours into it, a seal of molten runes burns round her feet; she flings the fire down and the seal flares: the call.
# Burning reticles open on the ground round her, four meteors fall into them one after another, then a giant one; each bursts white-hot, throws a mountain of fire,
# stones and dust, and leaves a fanged crater with a moving skin of lava (the approved forward meteor, here at five places and two sizes). The craters cool and close.
# Parts: cast (8 directions) / shower ('any') / craters ('any', loop) / craters_end ('any'). Every new name starts with area_.
from poses import load as area_pose

area_R = 104
area_THRUST = [50, 50, 50, 72]
area_NS, area_NL, area_NE = 30, 16, 14                                 # frames of the shower, the crater loop, the end
area_T0 = 222                                                          # the shower starts when her arm comes down
#            angle on the ground (deg: 0 right, 90 toward the viewer), distance (ground px), size (1 = the forward meteor), landing frame of the shower, seed
area_SPOTS = ((25, 78, .46, 4, 2), (160, 76, .48, 6, 5), (-150, 78, .46, 8, 11), (118, 88, .44, 10, 8), (-52, 100, .86, 14, 14))
area_HANDS = {'N': ((-7, -42), (-8, -45), (-8, -45)), 'NE': ((21, -30), (15, -38), (15, -38)), 'E': ((15, -19), (18, -27), (14, -38)), 'SE': ((18, -33), (14, -42), (14, -42)),
              'S': ((10, -31), (8, -29), (8, -29)), 'SW': ((-16, -33), (-13, -42), (-13, -42)), 'W': ((-14, -40), (-13, -44), (-12, -44)), 'NW': ((-20, -30), (-13, -41), (-13, -41))}
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'shower': (area_NS, 50, False, 'any'), 'craters': (area_NL, 50, True, 'any'), 'craters_end': (area_NE, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'meteor_rain', 'body': 'cast_hold'}
area_WARM = (255, 104, 30)


def area_hand(d, f):
    if f >= 4: return d.hand
    p = area_HANDS[d.name][max(0, f - 1)]; return FX + p[0], FY + p[1]


@lru_cache(None)
def area_body(dn, grow=6, frames=None):
    """her silhouette (cast_area from frame 4, cast_hold, idle; frames='rise': cast_area 0-3; dn='all': every direction), grown by `grow` px"""
    if dn == 'all': return np.logical_or.reduce([area_body(q, grow, frames) for q in DIRS])
    m = np.zeros((H, W), np.uint8)
    for anim, sl in ((('cast_area', slice(0, 4)),) if frames == 'rise' else (('cast_area', slice(4, None)), ('cast_hold', slice(None)), ('idle', slice(None)))):
        for a in area_pose(anim, dn)[sl]: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = 1
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0 if grow else m > 0


@lru_cache(None)
def area_clear():
    """what must stay free in every facing: her silhouette + 6 px, and 14 ground px round her feet"""
    return area_body('all', 6) | (np.hypot(_gx - FX, (_gy - FY) / K) < 14)


def area_spot(i): a, r = math.radians(area_SPOTS[i][0]), area_SPOTS[i][1]; return FX + math.cos(a) * r, FY + math.sin(a) * r * K


def area_side(i): return int(area_spot(i)[1] > FY)                     # 0 = behind her line (back layers), 1 = in front


# ------------------------------------------------------------------------------------------------ the seal round her feet
def area_seal(lay, f, k, flare=0.0):
    """two rings of molten runes round her feet (from 17 ground px out), turning slowly; flare = the moment she flings the fire down"""
    if k <= .03: return
    X, Y = _gx - FX, (_gy - FY) / K; rho = np.hypot(X, Y); th = np.arctan2(Y, X) + f * .05
    ring = np.clip(1 - np.abs(rho - 27) / 1.7, 0, 1) + np.clip(1 - np.abs(rho - 19.5) / 1.1, 0, 1) * .8
    p = ((th * 8 / (2 * np.pi)) % 1); rune = (np.abs(rho - 23.2) < 2.4) & ((np.abs(p - .5) < .09) | ((np.abs(p - .25) < .05) & (np.abs(rho - 23.2) < 1.2)))
    G = np.maximum(ring, rune * 1.0) * (.55 + .75 * k + flare) * (rho > 16)
    steps_(lay, G, (.30, .55, .85, 1.15, 1.45), (LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[6]), soft=.4, speck=3)


# ------------------------------------------------------------------------------------------------ cast
def area_cast(d, f):
    """0-3 fire pours into the hand she raises and swells into a ball of melt; 4 she flings it up into the sky, a comet that frays high above (the call); 5-8 the hand cools"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); x, y = area_hand(d, f); st.mark('emission', x, y)
    k = (.12, .45, .85, 1.15, .25, .12, .05, 0, 0)[f]; sg = 1 if x >= FX else -1
    if f <= 3:                                                         # fire drawn in along spirals, never across her
        tx, ty = area_hand(d, 3); U = area_body(d.name, 6, 'rise'); R_ = np.random.default_rng(29)
        for i in range(16):
            b, r, o = R_.uniform(0, 2 * math.pi), R_.uniform(17, 30), R_.uniform(-1.2, 1.4); q = (f - o) / 2.6
            if not 0 <= q < 1: continue
            if (math.cos(b) * (FX - tx) + math.sin(b) * (FY - 24 - ty)) > 0: b += math.pi
            P = [(tx + math.cos(b + 1.3 * v) * (r * (1 - v ** 1.4) + 2), ty + math.sin(b + 1.3 * v) * (r * (1 - v ** 1.4) + 2) * .8) for v in (q, max(0, q - .16))]
            if any(U[int(round(v)), int(round(u))] and math.hypot(u - x, v - y) > 9 for u, v in P): continue
            lay.line([P[1], P[0]], LAVA[5] if q > .55 else LAVA[4] if q > .25 else LAVA[3], 2 if i % 4 == 0 else 1)
    if k > .05:                                                        # the ball of fire on her palm (seen from the front it stays small: her face is always free)
        k = k * (1 if d.away else .62); L = 20 * k; G = licks8(f, 8, [(x - 3, y + 3, -2.0, L * .7, 7 * k ** .5, .5, 0, 1.6, 0, .10), (x + 3, y + 3, -1.15, L * .8, 7 * k ** .5, -.5, 2, 1.6, 0, .10), (x, y + 4, -1.57 + .2 * sg, L, 9 * k ** .5, .1, 4, 1.8, 0, .10)], 7, .34, .25, .6) if L > 5 else np.zeros((H, W), np.float32)
        G = np.maximum(G, 2.0 * blob(x, y, 5 * k, 4.6 * k)); G[(area_body(d.name, 6, 'rise') if f < 4 else area_body(d.name)) & ((_gx - x) ** 2 + (_gy - y) ** 2 > 81)] = 0; burn(lay, G, speck=5)
    t = f - 3
    if 1 <= t <= 4:                                                    # the call: the fire leaves her raised hand and shoots up and away into the sky, it frays and burns out high above
        X, Y = area_hand(d, 4); way = lambda q: (X + sg * (80 * q * (1 - q) + 92 * q * q), Y - 16 * q * (1 - q) - 205 * q * q);       # out from her side first, then up: never past her head
        at = lambda t: clamp(.10 * t + .060 * t * t); s1 = at(t); hot = (1.72, 1.66, 1.25, .80)[t - 1]; thin = (1, 1, .72, .42)[t - 1]
        def arm(o, w, ln, h_, sd): s0 = max(0, s1 - ln * (.14 + .09 * t)); P = [way(q) for q in np.linspace(s1, s0, 18)]; P = [(px + o * math.sin(min(1, j / 9) * 1.57) + 1.6 * math.sin(j * .8 + f * 2 + sd), py) for j, (px, py) in enumerate(P)]; return comet(P, w * thin, h_, -f * 2, sd)
        G = np.maximum.reduce([arm(0, 9 * (1 - .30 * s1), 1.25, hot, 7), arm(-3, 5, .80, hot * .86, 9), arm(3, 5, 1.0, hot * .86, 12)]) * area_TOP; r = np.random.default_rng(4); E = []
        for i in range(24): b = r.uniform(.6, 3.4); a = t - b; v = r.uniform(-2.2, 2.2); px, py = way(at(b)); (0 <= a < 3) and E.append((px + v * (a + 1), py + .9 * a * a + 3, v, 2, a / 3, 2 if i % 3 == 0 else 1))
        if t == 1:                                                     # the burst of the throw, up and away from her
            a0 = math.atan2(-16, sg * 80)
            for j, (b, l) in enumerate(((-.9, 10), (-.45, 13), (0, 15), (.45, 13), (.9, 10))):
                a = a0 + b * sg
                for m in np.linspace(0, 1, 9): G = np.maximum(G, 1.8 * (1 - .35 * m) * np.clip(1.5 - np.hypot(_gx - X - math.cos(a) * (4 + l * m), _gy - Y - math.sin(a) * (4 + l * m)) / (3.0 * (1 - .75 * m)), 0, 1))
        B = area_body(d.name); G[B & ((_gx - X) ** 2 + (_gy - Y) ** 2 > 20)] = 0; burn(lay, G, speck=8)
        embers(lay, [e for e in E if 0 <= e[0] < W and 0 <= e[1] < H and not B[int(e[1]), int(e[0])]])
    st.pool(x, y, 10 + 18 * k, area_WARM, .40 * k); return st


# ------------------------------------------------------------------------------------------------ the pieces of each meteor, at its place and size
def area_reticle(st, x, y, R, f, show):
    """the burning mark the meteor aims at: a broken ring with four ticks, closing in as it comes"""
    if show <= .02: return
    rho = np.hypot(_gx - x, (_gy - y) / K); th = np.arctan2((_gy - y) / K, _gx - x) + f * .12; gap = np.abs(((th * 4 / (2 * np.pi)) % 1) - .5) > .07
    m = (np.abs(rho - R) < 1.3) & gap; t = (np.abs(((th * 4 / (2 * np.pi) + .5) % 1) - .5) < .035) & (rho > R - 5) & (rho < R + .5)
    G = st.ground; G.put(med(m | t), LAVA[2] if show < .6 else LAVA[3]); G.put(med(m) & (np.abs(rho - R) < .6), LAVA[4] if show > .6 else LAVA[3])


@lru_cache(None)
def area_tongues(i):
    """the hit star of meteor i: the forward tongues, without those that would reach her"""
    x, y = area_spot(i); s = area_SPOTS[i][2] * S_ * .98; M = area_body('all', 8); out = []
    for a, l, w, b in TONGUES:
        X, Y, ok = x, y - 5, True
        for j in range(7):
            a_ = a + b * j / 7; X, Y = X + math.cos(a_) * l * 1.1 * s / 7, Y + math.sin(a_) * l * 1.1 * s / 7 * .95
            if not (0 <= X < W and 0 <= Y < H) or M[int(Y), int(X)]: ok = False; break
        if ok: out.append((a, l, w, b))
    return tuple(out)


@lru_cache(None)
def area_ahead(i):
    """in front of the hole of crater i: fire stands IN it, it never hangs over the near lip"""
    x, y = area_spot(i); rc = RC * area_SPOTS[i][2]
    return (_gy > y + np.maximum(2, np.sqrt(np.clip(1 - ((_gx - x) / rc) ** 2, 0, 1)) * rc * K - 1)) & (np.abs(_gx - x) < rc * 2.4) & (_gy < y + rc * 2.2)


@lru_cache(None)
def area_sim():
    """all five explosions, simulated once: fire behind her line and in front of it apart, so each lies on its own side of her"""
    F = [Fluid(3 + q, rise=.26, cool=.86, burn=.016, curl=.5, drag=.955, turb=1.0, fade=.90, press=.8, weight=-.08) for q in (0, 1)]; P = [Puffs(), Puffs()]; D = [Debris(g=2.7, bounce=.27), Debris(g=2.7, bounce=.27)]; DB, DF = Puffs(), Puffs(); out = []
    for i, (a, r, s, L, sd) in enumerate(area_SPOTS):
        x, y = area_spot(i); q = area_side(i); big = s > .6; out_a = math.atan2((y - FY) / K, x - FX); rr = np.random.default_rng(sd)
        plume(P[q], L, x, y, S_ * s, seed=sd, stem=8 if big else 3, cap=10 if big else 5, fast=.92 if big else .50)
        for j in range(7 if big else 3):                               # stones thrown outward, never at her
            b = out_a + rr.uniform(-1.3, 1.3); D[q].add(L + 1, x + math.cos(b) * 14 * s, y + math.sin(b) * 8 * s, b, rr.uniform(4.5, 7) * s ** .5, rr.uniform(8, 10), rr.uniform(4.4, 7.5) * s ** .6, seed=sd * 3 + j, z=rr.uniform(3, 18) * s)
        surge(DB, DF, L + 1, x, y + 1, RC * s, 8.5 * s ** .7, 8 * s ** .7, 26 if big else 16, 10 if big else 8, seed=sd)
    C = area_clear()
    for f in range(area_NS):
        for q in (0, 1):
            ages = [f - L for i, (a, r, s, L, sd) in enumerate(area_SPOTS) if area_side(i) == q and f >= L]
            for i, (a, r, s, L, sd) in enumerate(area_SPOTS):
                k = f - L
                if area_side(i) != q or not 0 <= k < 3: continue
                x, y = area_spot(i); m = burst(x, y - 5, area_tongues(i), (.70, .95, 1.08)[k], S_ * .98 * s); F[q].emit(m, heat=(2.0, 1.8, 1.45)[k], mix=0, rough=0)
                dd = np.hypot(XX - x, (YY - y + 6) / .80) + 1; v = (15, 10, 5)[k] * s ** .5; F[q].steer(np.clip(m * 3, 0, 1), (XX - x) / dd * v, (YY - y + 6) / dd * v - 3, .8)
            g = min(ages) if ages else 99; F[q].cool = .86 if g < 3 else .74 if g < 6 else .62
            for i in range(len(area_SPOTS)):
                if area_side(i) == q: F[q].heat[area_ahead(i)] = 0
            F[q].heat[C] = 0; F[q].step()
        out.append((F[0].heat.copy(), F[1].heat.copy()))
    return out, P, D, DB, DF


@lru_cache(None)
def area_rift(i):
    """the torn cracks round crater i: they all run away from her"""
    x, y = area_spot(i); s = area_SPOTS[i][2]; sd = area_SPOTS[i][4]; me = math.atan2((FY - y) / K, FX - x); r = np.random.default_rng(sd + 70); arms = []
    for j in range(8):
        a = j / 8 * 2 * math.pi + r.uniform(-.3, .3)
        if math.cos(a - me) > -.05: continue                           # not toward her
        arms.append((a, (40 + 44 * r.random()) * s))
    return Rift(star(sd + 4, x, y, arms, 4.6 * s ** .5))


@lru_cache(None)
def area_plates(i):
    """the crust of lake i: black plates, each pushed round its own small circle, so the loop has no seam"""
    R = RC * area_SPOTS[i][2]; sp = 9.6 * max(.6, R / RC); r = np.random.default_rng(8 + i); P = [(0, 0)]
    for _ in range(900):
        a, q = r.uniform(0, 6.28), R * 1.25 * math.sqrt(r.random()); p = (math.cos(a) * q, math.sin(a) * q)
        if all(math.hypot(p[0] - o[0], p[1] - o[1]) > sp for o in P): P.append(p)
    P = np.array(P); return P, r.uniform(1.4, 2.9, len(P)) * max(.6, R / RC), r.uniform(0, 6.28, len(P)), r.choice((-1, 1), len(P)), r.random(len(P))


def area_lake(G, inn, i, T, heat):
    """the forward lake at the place and size of crater i (heat 1.3 = all melt, .6 = plates with orange gaps, 0 = cold and black)"""
    x, y = area_spot(i); P, am, ph, sg, val = area_plates(i); q = 2 * math.pi * T / area_NL; ys, xs = np.where(inn)
    if not len(xs): return
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; gx, gy = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; ix, iy = (gx * 1.1).astype(int) & 255, (gy * 1.2).astype(int) & 255; n = _TX[1][iy, ix]
    X, Y = gx - x + 2.4 * n, (gy - y) / K + 2.4 * _TX[2][iy, ix]; d = np.stack([np.hypot(X - px - a * math.cos(q * s + p), Y - py - a * math.sin(q * s + p)) for (px, py), a, p, s in zip(P, am, ph, sg)])
    o = np.partition(d, 1, 0) if len(P) > 1 else np.concatenate([d, d + 9]); j = d.argmin(0); v = o[1] - o[0]; w = (.5 + 4.6 * max(0, heat) ** 1.25) * (.80 + .35 * np.sin(q + ph[j]) * .6 + .45 * n) * max(.65, area_SPOTS[i][2])
    V = np.full((H, W), 99, np.float32); V[y0:y1, x0:x1] = v; Wd = np.zeros((H, W), np.float32); Wd[y0:y1, x0:x1] = w; VL = np.zeros((H, W), np.float32); VL[y0:y1, x0:x1] = val[j]
    pl = med(inn & (V > Wd)); G.put(inn, LAVA[1] if heat > .12 else BAS6[1])
    for l, c, h in ((.92, 2, .22), (.66, 3, .35), (.40, 4, .50), (.17, 5, .80)):
        if heat > h: G.put(med(inn & (V < np.maximum(Wd * l, .8))), LAVA[c])
    G.put(pl, BAS6[1]); G.put(pl & np.roll(np.roll(pl, 2, 0), 1, 1) & (VL > .40), BAS6[2]); e = pl & ~np.roll(np.roll(pl, 1, 0), 1, 1) & np.roll(np.roll(pl, -1, 0), -1, 1); G.put(e, BAS6[3])


def area_pool(G, i, T, heat, g=1.0):
    """lake of lava in a burst rim of basalt: far wall lit by the melt, near lip dark against it"""
    x, y = area_spot(i); s = area_SPOTS[i][2]; R = RC * s; d, a = polar(x, y, K); rr = np.random.default_rng(40 + i); n = sum(rr.uniform(.4, 1) / (j ** .6) * np.sin(j * a + rr.uniform(0, 6.28)) for j in (2, 3, 5, 8)) * .5
    R_ = R * g * (1 + .13 * n); inn = d < R_; out = d < R_ + 4.4 * s ** .5 * min(1, g * 1.3) * (1 + .45 * np.sin(7 * a) * np.sin(3 * a + 1)); rim = out & ~inn
    G.put(grow1(out), BAS6[0]); G.put(rim, BAS6[2]); G.put(med(rim & (YY < y - 1 + (XX - x) * .5)), BAS6[3]); G.put(rim & ~np.roll(np.roll(rim, 1, 0), 1, 1) & (YY < y + R * .2), BAS6[4]); G.put(rim & (YY > y + R * K * .35) & np.roll(inn, 2, 0), BAS6[3])
    area_lake(G, inn, i, T, heat); sh = max(2, round(3 * s ** .5)); wall = inn & ~np.roll(inn, sh, 0); G.put(wall, LAVA[0] if heat > .3 else BAS6[0]); e = wall & ~np.roll(wall, -1, 0) & np.roll(inn, -1, 0); G.put(e, LAVA[3] if heat > .6 else LAVA[1] if heat > .2 else BAS6[2])
    return inn


@lru_cache(None)
def area_fangs(i):
    s, sd = area_SPOTS[i][2], area_SPOTS[i][4]; return tuple((a + .2 * math.sin(sd + j), l * s ** .6, w * s ** .4) for j, (a, l, w) in enumerate(FANG))


def area_stain(st, x, y, r, a=.5, seed=62):
    rho, th = polar(x, y, K); n = .10 * np.sin(3 * th + 1 + seed) + .08 * np.sin(5 * th + 2.2 + seed) + .05 * np.sin(11 * th); st.ground.alpha = a; st.ground.put(rho < r * (1 + n), (30, 14, 30)); st.ground.alpha = a * .55; st.ground.put(rho < r * (.66 + n), (20, 10, 26)); st.ground.alpha = 1.0


def area_crater(st, i, T, heat=.62, fire=1.0, g=1.0, teeth=lambda j: 1.0, rel=None, stop=None, open_=1.0):
    """crater i (the forward crater at its place and size). T runs on through the shower (T < 0), the loop and the end"""
    x, y = area_spot(i); s = area_SPOTS[i][2]; q = area_side(i); b = .5 + .5 * math.sin(2 * math.pi * T / area_NL + i)
    if heat > .1: st.pool(x, y, 62 * s, (255, 92, 24), (.24 + .06 * b) * min(1, heat * 1.5)); st.pool(x, y - 2, 34 * s, (255, 140, 46), (.10 + .05 * b) * min(1, heat * 1.5))
    area_stain(st, x, y, 50 * s, .5 * min(1, open_ * 1.4), i); R_ = area_rift(i); h = heat * .95 + .22 * np.sin(2 * math.pi * (T / area_NL) - R_.S / 11); R_.draw(st.ground, 92 * s, open_, h)
    fangs(st.back if q == 0 else st.front, x, y, (RC + 3.5) * s, area_fangs(i), False, teeth); area_pool(st.ground, i, T, heat, g)
    if heat > .4:
        for j, a, l, r in cyc(T, area_NL, max(2, int(5 * s)), (5, 8), 5 + i, rel, stop):     # bubbles swell in the melt and burst
            u, d = r.uniform(0, 6.28), RC * s * .72 * math.sqrt(r.random()); bx, by = ground(x, y, d, u); t = a / l; z = (1.2 + 2.6 * t) * max(.6, s)
            if t < .8: st.ground.disc(bx, by, z + 1, z * .8 + 1, LAVA[1]); st.ground.disc(bx, by, z, z * .8, LAVA[4]); st.ground.px(bx - 1, by - z * .5, LAVA[6], 1)
            else: st.ground.line([(bx - 3, by), (bx - 2, by - 3)], LAVA[5], 1); st.ground.line([(bx + 2, by), (bx + 2, by - 4)], LAVA[4], 1)
    if fire > .08:
        for tx, ty, L, j in TUFTS:
            hh = tuft(T, area_NL, x + tx * s, y + ty * s, L * s ** .7 * fire * (1 + .10 * math.sin(2 * math.pi * T / area_NL * 2 + j)), j + i, 1.6)
            if hh is not None: burn(st.back if q == 0 or ty < 0 else st.front, hh)
    fangs(st.back if q == 0 else st.front, x, y, (RC + 3.5) * s, area_fangs(i), True, teeth)
    if fire > .3:
        E = []
        for j, a, l, r in cyc(T, area_NL, max(3, int(10 * s)), (7, 12), 15 + i, rel, stop): u, d = r.uniform(0, 6.28), RC * s * math.sqrt(r.random()); ex, ey = ground(x, y, d, u); v = r.uniform(2.2, 3.8); E.append((ex + 2.4 * math.sin(a * .7 + j), ey - v * a, 0, -v * .9, a / l, 2 if j % 3 == 0 else 1))
        embers(st.back if q == 0 else st.debris, E)


def area_meteor(st, i, z, T):
    """meteor i in its fall, its contact point z px above its spot: below it the air burns white, above it the fire is torn off"""
    x, y = area_spot(i); s = area_SPOTS[i][2]; q = area_side(i); ms = MS * s ** .8; ym = y - ms * 1.02 - z; a = 2 * math.pi * T / NM; ax = np.array([.86, .30, .41]); ax /= np.linalg.norm(ax)
    X_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + math.sin(a) * X_ + (1 - math.cos(a)) * X_ @ X_; t_lay, p_lay = (st.back, st.back) if q == 0 else (st.trail, st.projectile)
    h = np.maximum.reduce([tail(T, NM, x, ym + 8 * s, 122 * s, 46 * s, 1.95, 5 + i), tail(T, NM, x - 11 * s, ym + 4 * s, 78 * s, 22 * s, 1.65, 12 + i, 4, 4 * s), tail(T, NM, x + 12 * s, ym + 3 * s, 92 * s, 22 * s, 1.65, 17 + i, 5, 4 * s)])
    if s > .6:
        S = np.zeros((H, W), np.float32)
        for j, a_, l, r in cyc(T, NM, 13, (4.5, 6), 21): u = a_ / l; v = r.uniform(-1, 1); S = np.maximum(S, blob(x + v * (9 + 7 * u) * s, ym - 46 * s - a_ * 17 * s, (8 + 11 * math.sin(math.pi * min(1, u * .9 + .12))) * (1 - .25 * abs(v)) * s, None, .8) * (1 if u < .75 else (1 - u) * 4))
        smoke(t_lay, torn(S, T / NM) * area_TOP, h)
    h = h * area_TOP; h[area_clear()] = 0; burn(t_lay, h, [FIRE[j] for j in (1, 2, 3, 4, 5, 6, 7, 8)])
    qd = np.hypot(_gx - x, (_gy - ym) * .96); n = wavp(41 + i, np.arctan2(_gy - ym, _gx - x) * 12 / 2 / math.pi * 2, np.float32(T / NM * 3), 24, 3)
    head = np.clip(1.55 - np.abs(qd - ms * 1.08) / np.clip(4.2 + 1.6 * n, 2.6, 8) * (1.4 - .4 * s) - .9 * np.clip((ym + 2 - _gy) / 12, 0, 2), 0, 2) * (qd > ms * .6)
    burn(p_lay, head, [FIRE[j] for j in (1, 2, 3, 4, 5, 6, 7, 8)], speck=4); crag(p_lay, x, ym, ms, R, seed=3 + i % 2, heat=1.15, vein=.13, seam=LAVA[4], lead=(0, 1))


# ------------------------------------------------------------------------------------------------ the shower and the craters
area_TOP = np.clip((_gy - 4) / 36, 0, 1).astype(np.float32)          # the sky above the picture: what falls comes out of it
area_FALL = (5, 5, 5, 5, 7)                                            # frames each meteor is seen falling
area_HIGH = (150, 150, 150, 150, 172)                                  # px above its spot where it comes into view


def area_shower(f):
    """reticles open, the meteors fall one after another and burst, the craters fill with lava. f = frames since her arm came down (222 ms)"""
    st = Stage(); st.mark('caster_feet', FX, FY); heat, P, D, DB, DF = area_sim(); C = area_clear(); last = area_SPOTS[-1][3]
    T = f - area_NS
    for i in sorted(range(len(area_SPOTS)), key=lambda j: area_spot(j)[1]):
        a, r, s, L, sd = area_SPOTS[i]; x, y = area_spot(i); k = f - L; st.mark(f'impact_{i}', x, y)
        if k < 0:
            g = clamp((k + 7) / 7)
            if g > 0: area_reticle(st, x, y, RC * s * (1.25 + .9 * (1 - g)), f, g); st.shade(x, y, (6 + 28 * g * g) * s, (6 + 28 * g * g) * s * .56, .30); st.pool(x, y, (14 + 46 * g * g) * s, area_WARM, .30 * g)
            n = area_FALL[i]
            if k >= -n: u = (k + n) / n; area_meteor(st, i, area_HIGH[i] * (1 - u) ** 1.08, f)
        else:
            w = (1.0, 1.0, .92, .82, .74, .66, .58, .50, .42, .35, .28, .22, .16, .12, .08, .05, .02, 0)[min(k, 17)] * s ** .6
            if w: st.pool(x, y, (60 + 76 * w ** .6) * s ** .7, (255, 120, 36), .62 * w); st.pool(x, y, (34 + 50 * w) * s ** .7, (255, 176, 80), .50 * w)
            grow = (lambda kk: lambda j: back(clamp((kk - 1 - (j % 3) * .5) / 2.4), 2.2) if kk > 1 else 0)(k)
            area_crater(st, i, T, lerp(1.35, .62, clamp((k - 2) / 12)), clamp((k - 8) / 8), back(clamp((k + 1) / 3), 1.4), grow, rel=-(area_NS - L))
            if k < 12:                                                  # sparks on even rays, they only ever move apart
                rr = np.random.default_rng(6 + i); E = []; nn = int(34 * s)
                for j in range(nn):
                    b = -3.1 + 3.06 * (j + rr.uniform(.1, .9)) / nn; v, b0, l = rr.uniform(9, 19) * s ** .6, rr.uniform(1, 2.4), rr.uniform(6, 13); t = k - b0
                    if 0 <= t < l: qq = (1 - .88 ** t) / .12; E.append((x + math.cos(b) * (26 * s + v * qq), y - 14 * s + math.sin(b) * (22 * s + v * qq) + .225 * t * t, math.cos(b) * v * .88 ** t, math.sin(b) * v * .88 ** t + .45 * t, t / l, 2 if j % 3 else 1))
                embers(st.debris if area_side(i) else st.back, [e for e in E if 0 <= e[0] < W and 0 <= e[1] < H and not C[int(e[1]), int(e[0])]])
    age = [min([f - L for i, (a, r, s, L, sd) in enumerate(area_SPOTS) if f >= L and area_side(i) == q] or [0]) for q in (0, 1)]
    h0, h1 = heat[f]; DB.draw(st.back, f, fire=[], smoke=DUSTY, rim=None); D[0].draw(st, st.back, f)
    if h0.max() > .05: flame(st.back, h0, age[0])
    P[0].draw(st.back, f, where=~C); D[1].draw(st, st.front, f)
    if h1.max() > .05: flame(st.impact, h1, age[1])
    aheads = np.logical_or.reduce([area_ahead(i) for i in range(len(area_SPOTS)) if area_side(i)]); P[1].draw(st.impact, f, where=~(aheads | C)); DF.draw(st.dissipate, f, fire=[], smoke=DUSTY, rim=None)
    if last <= f < last + 2: x4, y4 = area_spot(len(area_SPOTS) - 1); st.flash.put(np.hypot(_gx - x4, (_gy - y4 + 10) / K) < (58, 76)[f - last], (120, 56, 16) if f == last else (60, 26, 8))
    return area_finish(st)


def area_finish(st):
    """nothing on her or under her feet; the light of the fire does not bleach what glows itself"""
    C = area_clear()
    for n, lay in st.L.items():
        if n not in ('light', 'flash'): lay.a[C] = 0
    hush(st); return st


def area_craters(f):
    st = Stage(); st.mark('caster_feet', FX, FY); D = area_sim()[2]
    for i in sorted(range(len(area_SPOTS)), key=lambda j: area_spot(j)[1]): area_crater(st, i, f); st.mark(f'impact_{i}', *area_spot(i))
    D[0].draw(st, st.back, 99); D[1].draw(st, st.front, 99); return area_finish(st)


def area_cold(f):
    """they cool from the rim to the middle, go black, the teeth break down and the ground closes"""
    st = Stage(); st.mark('caster_feet', FX, FY); k = (f + 1) / area_NE; D = area_sim()[2]
    for i in sorted(range(len(area_SPOTS)), key=lambda j: area_spot(j)[1]):
        area_crater(st, i, f, max(0, .62 - .95 * k), clamp(1 - k * 2.2), 1 - .10 * clamp((k - .5) * 2), lambda j: clamp(1.25 - 1.25 * clamp((k - .30 - .05 * (j % 4)) / .50)), stop=2, open_=1 - .75 * clamp((k - .25) / .7))
    D[0].draw(st, st.back, 99, sink=clamp((k - .35) / .5)); D[1].draw(st, st.front, 99, sink=clamp((k - .35) / .5)); g = clamp((k - .62) / .38)
    if g > 0: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - g)).astype(np.uint8)
    return area_finish(st)


def area_draw(d, phase, f):
    if phase == 'cast': return area_cast(d, f)
    if phase == 'shower': return area_shower(f)
    if phase == 'craters': return area_craters(f)
    return area_cold(f)


def area_timeline(d):
    E = []
    for j, (da, r) in enumerate(((25, 112), (160, 110), (-150, 110), (118, 118), (-52, 140), (75, 118))):      # preview only: slimes near the marks
        b = math.radians(da); x, y = FX + math.cos(b) * r, FY + math.sin(b) * r * K; E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(26)]
    t1 = area_T0 + area_NS * 50; t2 = t1 + area_NL * 50
    return {'len': t2 + area_NE * 60 + 150, 'moments': [100, 222, 322, 422, 472, 622, 722, 922, 972, 1122, 1522, 2200, 2800], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1300, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'shower', 'at': area_T0, 'any': True}, {'part': 'craters', 'at': t1, 'until': t2, 'any': True}, {'part': 'craters_end', 'at': t2, 'any': True}]}


def area_meta(d, phase):
    foot = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    spots = [{'offset_from_feet': [round(area_spot(i)[0] - FX), round(area_spot(i)[1] - FY)], 'crater_radius_px': round(RC * s), 'lands_on_frame': L, 'size': 'giant' if s > .6 else 'small'} for i, (a, r, s, L, sd) in enumerate(area_SPOTS)]
    if phase == 'cast':
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release', {'starts_part': 'shower'})],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). Fire gathers in her raised hand; on frame 4 it leaves her hand as a comet up into the sky (frames 4-7). Start shower on frame 4 (222 ms).'}
    if phase == 'shower':
        ev = [(0, 'call')] + [(L, 'impact', {'meteor': i, 'offset_from_feet': spots[i]['offset_from_feet']}) for i, (a, r, s, L, sd) in enumerate(area_SPOTS)] + [(4, 'damage_pulse', {'stage': 1, 'radius_px': 26}), (6, 'damage_pulse', {'stage': 2, 'radius_px': 52}), (10, 'damage_pulse', {'stage': 3, 'radius_px': 78}), (14, 'damage_pulse', {'stage': 4, 'radius_px': 104}), (14, 'flash'), (area_NS - 1, 'craters_ready')]
        return {'origin': 'caster_feet', 'next': 'craters', 'ground_footprint': foot, 'events': ev, 'meteors': spots, 'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [4, 14]},
                'note': 'drawn once for every facing (it leaves her and her feet free). Meteors land on frames 4/6/8/10 (small) and 14 (the giant), i.e. 422/522/622/722/922 ms after the cast. The game hits its stages 0.21/0.36/0.51/0.66 s after the cast; to match the picture use 0.42/0.52/0.72/0.92 s. '
                        'At the last stage the game leaves lava at four points 0.58 R round her: the craters lie at meteors[].offset_from_feet (radius crater_radius_px); put the lava there to match. The layer flash (frames 14-15) may be left out.'}
    if phase == 'craters':
        return {'origin': 'caster_feet', 'next': 'craters_end', 'events': [], 'meteors': spots, 'note': 'the five craters of lava, a seamless loop of 800 ms; play it while the lava lies on the ground, then craters_end.'}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'cooling'), (area_NE - 1, 'ground_clear')], 'note': 'the craters cool, the teeth sink and the ground closes (60 ms a frame).'}


VIEW['area'] = ((320, 300), lambda dn: (160, 232))
