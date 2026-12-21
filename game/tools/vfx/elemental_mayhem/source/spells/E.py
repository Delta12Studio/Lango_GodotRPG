"""E - Earth. Tier 1: one chunky slate stone. Sand and chips run into her open hand, click together, and the stone is thrown: 210 px/s, up to 160 px. It cracks apart into the five lumps it is made of.
Blunt and quick, no magic light. Rock, shadow and trail are separate layers; the game moves the stone and ends its flight.
Also holds what E, EE and EW share: the gathering at her hand, the way from the hand to the flight path, rocks that break into their own lumps, the small pit. The earth kit itself (Massif, Billow, Jets, Rift) is EEE's."""
from dirs import *
from EEE import Massif, Billow, Jets, Rift, PEBS, pebble, turn, _flight, _speck, EARTHY, GRITC, DIRT, INKY, VIEWM, _C, _nz
from mats import stroke
from PIL import Image, ImageDraw

ID, NAME, TIER = 'E', 'Earth', 1
SPEED, STEP, DELAY = 210., 10.5, 50                                     # px per second, px per 50 ms, ms after the cast at which the game's projectile starts at her feet
N, GO, OVER = 12, 2.45, 240                                              # frames of the loop = one full turn of the stone; frame in which it leaves her hand; ms at which the game takes over
AHEAD = SPEED * (OVER - DELAY) / 1000                                   # 39.9 px in front of her feet
SZ, ZC, END = 9.6, 13.0, 11                                             # size of the stone, height of its middle over the ground, frame of the loop after which it breaks in the preview
NI = 13
PH = {'launch': (5, [50] * 4 + [40], False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'rubble': (1, 100, True), 'rubble_end': (8, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((250, 270), lambda dn: (round(125 - DIRS[dn][0] * 82), round(150 - DIRS[dn][1] * (88 if DIRS[dn][1] < 0 else 100))))}

SLATE1 = [hx(c) for c in ('#1c1830', '#3a334b', '#615b6c', '#8f8a90', '#bdb7ac', '#ece3cb')]                     # slate with sun on it: the approved E
CRUST = [hx(c) for c in ('#3a2636', '#6a4a46', '#946a50', '#be9262', '#e0bd84', '#f6e2b0')]                      # broken desert floor: sunlit skin, dark earth under it
FIST = Massif(27, [((0, 0, 0), .70, 12), ((-.42, -.34, .12), .56, 10), ((.44, -.30, .16), .54, 10), ((.40, .36, .20), .52, 10), ((-.40, .38, .10), .55, 10)], sub=26, tilt=.10)      # a heart and four knuckles


# ================================================================================================ shared by E, EE, EW
def apart(M, rock, d, size):
    """place() for a rock whose lumps stand d px away from the middle"""
    def q(i): o = M @ rock.L[i][0]; l = np.linalg.norm(o); return M, (o / l * d if l > 1e-3 else o * 0)
    return q


def drawrock(lay, rock, x, y, size, M, cols, **k):
    """Massif.draw without the tiny black holes between its lumps: two of them side by side look like eyes"""
    o = rock.draw(lay, x, y, size, M, cols=cols, **k)
    if o is None: return
    x0, y0, on = o; h, w = on.shape; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h); a = lay.a[Y0:Y1, X0:X1]; on = on[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    for c, least in ((cols[0], 16), (cols[1], 4)):
        m = on & (a[..., :3] == np.uint8(c)).all(-1); n, lab, stat, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8); inner = cv2.erode(on.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        for i in range(1, n):
            q = lab == i
            if stat[i, 4] < least and inner[q].all(): r = (cv2.dilate(q.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~q & on; v, cnt = np.unique(a[r][:, :3], axis=0, return_counts=True); a[..., :3][q] = v[cnt.argmax()]


def hold(d, f, r):
    """the middle of a thing of radius r that lies on her open hand in picture f: pushed out along the arm, so hand and face stay free"""
    hx_, hy_ = d.hand_at(min(2, int(f))); sg = 1 if hx_ >= FX else -1
    ox, oy = {'N': (-.10, -.34), 'NE': (.50, -.18), 'E': (.82, -.10), 'SE': (.80, .10), 'S': (.95, .16), 'SW': (-.80, .10), 'W': (-.82, -.10), 'NW': (-.50, -.18)}[d.name]
    if f < 1 and d.name not in 'NS': ox, oy = ox * .55, oy - .55        # the arm is still raised: it sits on the palm
    return hx_ + ox * r, hy_ + oy * r


REACHED = {'N': 13, 'NE': 14, 'E': 20, 'SE': 6, 'S': 2, 'SW': 6, 'W': 20, 'NW': 14}                                 # px in front of her feet over which the thing hangs while she holds it


def way(d, p, x0, y0, z1, ahead, bow=4.0, drop=1.25):
    """p = 0 in her hand at the screen point (x0, y0) .. 1 at the point where the game takes over -> screen x, y of its middle and its ground point"""
    u0 = REACHED[d.name]; gx, gy = FX + d.dx * u0, FY + d.dy * u0; v0 = ((x0 - gx) * d.ax) / (d.ax ** 2 + 1e-6) if abs(d.ax) > .3 else 0.0; gx0, gy0 = d.P(u0, v0); z0 = gy0 - y0; ex = x0 - gx0
    u, v = lerp(u0, ahead, p), v0 * (1 - p); X, Y = d.P(u, v); z = lerp(z0, z1, p ** drop) + bow * 4 * p * (1 - p); return X + ex * (1 - p), Y - z, X + ex * (1 - p) * .5, Y


def gather(lay, d, cx, cy, f, go, R, n=20, gold=None, seed=4, cols=None, chips=5, size=2.4, rock=None):
    """sand runs in spirals into her open hand; crumbs of stone circle it closer and closer. go = frame in which everything has arrived"""
    r = np.random.default_rng(seed); sg = 1 if cx >= FX else -1; C = cols or (GRITC[3], GRITC[4])
    for i in range(n):
        a, r0, o = i * 2.4 + r.uniform(-.3, .3), R * r.uniform(.75, 1.35), -1.5 + (go + .6) * i / n; t = (f + .5 - o) / 2.1
        if not 0 <= t < 1 or math.cos(a) * sg < -.35 or math.sin(a) > .75: continue
        p = lambda q: (cx + math.cos(a + 1.6 * q) * (r0 * (1 - q) ** 1.2 + 2), cy + math.sin(a + 1.6 * q) * (r0 * (1 - q) ** 1.2 + 2) * .85); g = gold and i % 3 == 0
        lay.line([p(max(0, t - z)) for z in (.32, .16, 0)], (gold[2] if g else C[0]) if t < .5 else (gold[3] if g else C[1]), 1); lay.px(*p(t), gold[4] if g else GRITC[4], 2)
    for i in range(chips):
        t = (f + .9 - i * .25) / go
        if not 0 < t < 1.15: continue
        a = i * 6.283 / chips + f * 1.1 + seed; rr = lerp(R * .72, R * .30, clamp(t)); s = (size * .7 + size * .6 * clamp(t)) * (1 + .25 * (i % 3)); x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr * .8
        if (x - FX) * sg < 4 and y < FY - 30 and not d.away: continue     # never in front of her face
        PEBS[i % 8].draw(lay, x, y, s, turn(1, .2, .7 * f + i), cols=rock or SLATE1) if s > 2.2 else lay.px(x, y, GRITC[1], 2)


class Break:
    """a rock comes apart: every lump starts exactly where it sat in the rock, in the same pose, flies to the resting place that lies in its own direction, bounces twice and lies still.
    ends = (px along the way, px aside), the first one belongs to the heart"""
    def __init__(s, d, rock, size, M, zc, ends, vz=(4, 8), g=2.3, seed=15, cols=None, slim=.92, heart=2.0):
        from scipy.optimize import linear_sum_assignment
        s.rock, s.cols = rock, cols; B = VIEWM.T @ M; r = np.random.default_rng(seed); cy = FY - zc; O = [M @ c * size for c, *_ in rock.L]; F_ = [B @ c for c, *_ in rock.L]; E_ = [d.P(*e) for e in ends]; s.b = []
        A = np.array([math.atan2(w[1], w[0]) for w in F_[1:]]); Q = np.array([math.atan2((y - FY) / K, x - FX) for x, y in E_[1:]]); i, j = linear_sum_assignment(1 - np.cos(A[:, None] - Q[None])); to = {a + 1: b + 1 for a, b in zip(i, j)}; to[0] = 0
        for a, (c, N_, D_, rad) in enumerate(rock.L):
            sz = rad * size * slim; x0, y0 = FX + O[a][0], FY + F_[a][1] * size * K; z0 = max(0, y0 - sz * .55 - cy - O[a][1]); x1, y1 = E_[to[a]]; far = math.hypot(x1 - x0, y1 - y0) + 1e-3; at, t1, V = _flight(far, z0, r.uniform(*vz) if a else heart, g); s.b.append(dict(i=a, p0=(x0, y0), p1=(x1, y1), far=far, at=at, t1=t1, sz=sz, base=B, w=min(.62, max(.30, V / sz * .95)) if a else .10))
    def draw(s, st, lay, age, sink=None, shade=True):
        items = []
        for b in s.b: w, z = b['at'](age); q = min(1, w / b['far']); th = min(age, b['t1']) * b['w'] + (max(0, w - b['at'](b['t1'])[0]) / b['sz'] * .8 if age > b['t1'] else 0); items.append((lerp(b['p0'][1], b['p1'][1], q), lerp(b['p0'][0], b['p1'][0], q), z, b, th))
        items.sort(key=lambda q: q[0])
        for n, (y, x, z, b, th) in enumerate(items):
            sz = b['sz']; dx, dy = b['p1'][0] - b['p0'][0], b['p1'][1] - b['p0'][1]; k = 1 - min(.45, z / 90); dn = 0
            if sink is not None:
                dn = clamp((sink - (n % 4) * .10) / .64) * sz * 1.9; k *= max(0, 1 - dn / (sz * 1.8))
                if dn >= sz * 1.75: continue
            if shade: st.shade(x + sz * .40, y + sz * .20, sz * 1.15 * k, sz * .56 * k)
            drawrock(lay, s.rock, x, y - z - sz * .55 + dn, sz / s.rock.L[b['i']][3], turn(dx, dy + 1e-3, th, b['base']), s.cols, which=[b['i']], ground=y + sz * .32 if z < 3 else None)
        return items


def pit(st, R, clods=14, fill=0.0, fade=1.0, seed=12, rift=None, crack=1.0, size=(1.8, 4.0), lay=None, x=FX, y=FY + 1):
    """a small hole in the sand: dark wall on the side of the light, lit wall opposite, broken clods round it, cracks that run out"""
    rho, th = polar(x, y, K); r = np.random.default_rng(seed); q = r.uniform(0, 6.28, 4); wob = lambda a: 1 + .11 * np.sin(3 * a + q[0]) + .08 * np.sin(5 * a + q[1]); Rr = R * (1 - .5 * fill); u = rho / (Rr * wob(th)); G = lay or st.ground
    if rift: rift.draw(G, crack, 1 - fill, under=u > 1.0)
    F = np.zeros((H, W), np.float32)
    for i in range(clods):
        a = i / clods * 6.283 + r.uniform(-.2, .2); s = lerp(*size, r.random() ** 1.4) * (1 + .35 * math.sin(2 * a + 1)) * (1 - fill); k = Rr * (1.06 + r.uniform(-.02, .20)) * wob(a)
        if s > 1.1: X, Y = ground(x, y, k, a); F = np.maximum(F, blob(X, Y - s * .35, s * 1.25, s, .9))
    if F.any(): cloud(G, F, EARTHY[2:], cut=.16, rim=EARTHY[1], speck=6, soft=.6)
    inn = u < 1; dx, dy = (XX - x) / Rr, (YY - y) / K / Rr; t = 1.15 + (dx * .62 + dy * .74) * (1.5 + .5 * u) + .25 * _nz(64, 7, 2); z = cv2.medianBlur(np.clip(np.round(t), 0, 3).astype(np.uint8), 5)
    for i, c in enumerate(EARTHY[:4]): G.put(inn & (z == i), c)
    if fade < 1: G.a[..., 3] = (G.a[..., 3] * fade).astype(np.uint8)


def _sh(a, fill): o = np.full_like(a, fill); o[1:, 1:] = a[:-1, :-1]; return o


def facets(cv, faces, outline=INKY):
    """faces = (screen points, palette, tone). Flat tones, bright upper-left edge, dark lower-right edge, one outline round it all"""
    P_ = [p for f in faces for p in f[0]]; x0, y0 = int(min(p[0] for p in P_)) - 3, int(min(p[1] for p in P_)) - 3; w, h = int(max(p[0] for p in P_)) + 4 - x0, int(max(p[1] for p in P_)) + 4 - y0; I = np.zeros((h, w), np.int16); Q = np.zeros((h, w), np.int16)
    for k, (pts, pal, t) in enumerate(faces): im = Image.new('1', (w, h), 0); ImageDraw.Draw(im).polygon([(round(a - x0), round(b - y0)) for a, b in pts], fill=1, outline=1); m = np.array(im); I[m] = k + 1; Q[m] = t
    m = I > 0; hi = m & (_sh(I, 0) != I) & (_sh(Q, 0) <= Q) & (Q >= 2); lo = m & ~np.roll(np.roll(m, -1, 0), -1, 1); Q = np.where(hi, Q + 1, np.where(lo, Q - 1, Q)); cv.put(cv2.dilate(m.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~m, outline, x0, y0)
    for k, (pts, pal, t) in enumerate(faces):
        for q in np.unique(Q[I == k + 1]): cv.put((I == k + 1) & (Q == q), pal[int(clamp(q, 0, len(pal) - 1))], x0, y0)


def plates(st, k, r0, L, w, at, th=3.0, seed=0, cols=CRUST):
    """the floor breaks open round the blow: plates of hard sand are levered up, stand for a moment and drop back. k = frames since the blow (0..5), at = their angles on the ground"""
    if not 0 <= k <= 5.9: return
    r = np.random.default_rng(seed); up = float(np.interp(k, (0, 1, 2, 3, 4, 5), (.75, 1.10, 1.0, .66, .28, .04))); gone = float(np.interp(k, (0, 1, 2, 3, 4, 5, 6), (.8, 1, 1, .86, .62, .40, .22))); P = [(math.sin(a), a + r.uniform(-.08, .08), L * r.uniform(.75, 1.2), w * r.uniform(.8, 1.15), r.uniform(-.25, .25, 4), r.uniform(.85, 1.1)) for a in at]
    for _, a, l, ww, j, q in sorted(P, key=lambda p: p[0]):
        l *= gone; c, n = math.cos(a), math.sin(a); t = up * q; rr = r0 + .8 * k
        def at3(rad, tan, dep): R_ = rr + rad * math.cos(t) + dep * math.sin(t); z = rad * math.sin(t) - dep * math.cos(t); return FX + c * R_ - n * tan, FY + 1 + (n * R_ + c * tan) * K - z * _C
        rim = [(0, -.50), (.62 + j[0], -.50 + j[2] * .4), (1.0, -.10 + j[1]), (.72 + j[3], .48), (0, .50)]; top = [at3(u * l, v * ww, 0) for u, v in rim]; bot = [at3(u * l, v * ww, th) for u, v in rim]; mid = at3(.45 * l, .05 * ww, 0); lit_ = 4 if c > .2 else 3 if c > -.5 else 5 if n > -.3 else 4
        facets(st.back if n < 0 else st.front, [([top[m], top[m + 1], bot[m + 1], bot[m]], cols, 1 if top[m + 1][0] < top[m][0] else 0) for m in range(4)] + [(top, cols, lit_ - 1), ([top[0], top[1], top[2], mid], cols, lit_)])


def scatter(seed, n, u, v, vz, size, big=0): r = np.random.default_rng(seed); return [(r.uniform(*u) if i % 4 else -r.uniform(.1, .4) * u[1], (1 if i % 2 else -1) * r.uniform(*v), r.uniform(*vz), r.uniform(*size) * (1.5 if i < big else 1), i) for i in range(n)]


def crumbs(st, lay, d, age, L, sink=0.0, cols=None, z0=10, g=1.8):
    """small stones that are thrown out, bounce and lie still"""
    items = []
    for u, v, vz, s, i in L:
        D = math.hypot(u, v); at, t1, V = _flight(D, z0, vz, g); t = age - (i % 3) * .3
        if t >= 0: w, z = at(t); x, y = d.P(u * w / D, v * w / D); items.append((y, x, z, s * (1 - sink), i, min(t, t1) * .6))
    for y, x, z, s, i, th in sorted(items):
        if s >= 2.3: st.shade(x + s * .4, y + s * .2, s * 1.1 * (1 - min(.4, z / 90)), s * .5)
        if s >= 1.2: bit(lay, x, y - z, s, i, th, cols or SLATE1)


def bit(lay, x, y, s, i, th, cols):
    if s < 2.3: x, y = round(x), round(y); lay.px(x - 1, y - 3, cols[1], 4, 3); lay.px(x - 1, y - 3, cols[4], 2, 1); lay.px(x, y - 3, cols[3], 2, 2); lay.px(x - 1, y - 3, cols[5], 1 + (i & 1), 1); return
    PEBS[i % 8].draw(lay, x, y - s * .6, s, turn(1, .3, th + i), cols=cols, outline=INKY if s > 3 else cols[0])


def streaks(lay, x, y, ux, uy, L, w, cols=None, lines=((-.62, .70, .55, 0), (.02, 1.0, 1.0, 1), (.60, .58, .60, 0))):
    """speed: tapered strokes of air and sand behind something fast that moves along (ux, uy) on the screen"""
    C = cols or (GRITC[3], GRITC[4])
    for o, k, t, c in lines: bx, by = x - uy * o * w, y + ux * o * w; stroke(lay, [(bx, by), (bx - ux * L * k * .5, by - uy * L * k * .5), (bx - ux * L * k, by - uy * L * k)], [w * .34 * t + 1, w * .24 * t + 1, 0], C[c])


# ================================================================================================ the stone
BASE = turn(1, .25, .5) @ np.eye(3)
def pose(d, T): return d.spin(2 * math.pi * T / N) @ VIEWM.T @ BASE


def stone(st, lay, d, x, y, gx, gy, T, size=SZ, gap=0.0, lift=0.0):
    M = pose(d, T); drawrock(lay, FIST, x, y, size, M, SLATE1, place=apart(M, FIST, gap, size) if gap else None, lift=lift); h = gy - y; st.shade(gx + 1 + h * .06, gy + 1, size * (.95 - .006 * h), size * (.95 - .006 * h) * .50, .34)


def wake(lay, x, y, sx, sy, T, L, w, cols=(GRITC[2], GRITC[3], GRITC[4]), seed=41, cell=7.0, loop=N, run=STEP, rag=.50, tails=((-.50, .74, .46), (.06, 1.0, .58), (.56, .60, .40))):
    """the torn sand a fast thing drags behind it: three tongues of different length that flutter, wide at its back, needles at the end. The pattern stands still in the air, so it falls back by `run` px per frame. (sx, sy) = way on the screen"""
    u = -((_gx - x) * sx + (_gy - y) * sy); v = (_gx - x) * -sy + (_gy - y) * sx; per = max(1, round(run * loop / cell)); c = run * loop / per; t = 2 * math.pi * T / loop
    n = .7 * wavp(seed, (u - run * T) / c, v / 3.2, per, 32) + .4 * wavp(seed + 1, (u - run * T) / c * 2, v / 4 + 9, per * 2, 32); F = np.full((H, W), -1, np.float32)
    for i, (o, l, k) in enumerate(tails): ln = L * l * (1 + .16 * math.sin(2 * t + i * 2.2)); q = np.clip(u / ln, 0, 1); half = w * k * (1 - q) ** .85 + .3; f = np.where((u >= 0) & (u < ln), 1 - np.abs(v - w * o * (1 - .45 * q) - 1.6 * q * np.sin(u * .24 - t * 3 + i * 2)) / half - .25 * q, -1); F = np.maximum(F, f)
    F = np.where(F > -1, F + rag * n * np.clip(u / L, .12, 1), -1); steps(lay, F, (.10, .36, .66), cols, soft=.45, speck=7, hole=8)


def grit(lay, x, y, sx, sy, T, b, cols, loop=N, seed=31, n=12, fall=.9, wide=7):
    """grains and crumbs that it loses: they lag behind and rain down"""
    r = np.random.default_rng(seed)
    for i in range(n):
        q, o, s, k = r.uniform(0, 1), r.uniform(-wide, wide), r.random(), r.uniform(.5, 1.0); a = (T - i * loop / n - q) % loop
        if a < 3.6: back_ = b + 8.5 * k * a; X, Y = x - sx * back_ - sy * o, y - sy * back_ + sx * o + fall * a * a; c = cols[i % len(cols)]; lay.px(X, Y, c, 2 if s > .35 and a < 2.4 else 1)


def trail(st, lay, d, x, y, T, grow=1.0):
    """everything is periodic in T, so the loop has no seam"""
    n = math.hypot(d.dx, d.dy); sx, sy = d.dx / n, d.dy / n; wake(lay, x - sx * 3, y - sy * 3, sx, sy, T, 36 * grow, 9.5); grit(lay, x, y, sx, sy, T, SZ * .7, (SLATE1[4], GRITC[4], SLATE1[2], GRITC[3]))


def launch(st, d, f):
    """0 sand and chips run into the raised hand, 1 five lumps click together, 2 the stone lies on the stretched-out hand, 3 it is thrown, 4 it comes down to its way"""
    st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); side = st.cast_back if d.away else st.cast; rl = st.cast_back if d.away else st.projectile; tl = st.cast_back if d.away else st.trail; T0 = -(OVER - GO * 50) / 50
    if f < 3:
        cx, cy = hold(d, f, SZ); gather(side, d, cx, cy, f, 2.1, 20, n=30)
        if f: stone(st, rl, d, cx, cy, *ground_under(d, cx, cy), T0 - .5 + .25 * f, SZ * (.80, 1.0)[f - 1], gap=(3.4, 0)[f - 1], lift=(.08, .05)[f - 1])
        else:
            M = pose(d, T0 - .5); [FIST.draw(side, cx + x, cy + y, s, M, cols=SLATE1, which=[i]) for i, x, y, s in ((1, -5, 1, 6.4), (2, 4, -4, 7.0), (3, 3, 5, 5.6))]
        st.mark('projectile_center', cx, cy); return st
    x0, y0 = hold(d, 2, SZ); p = (f - GO) / (OVER / 50 - GO); x, y, gx, gy = way(d, p, x0, y0, ZC, AHEAD); hx_, hy_ = d.hand; l = math.hypot(x - hx_, y - hy_) + 1e-6; ux, uy = (x - hx_) / l, (y - hy_) / l; e = f - 3
    wake(tl, x - ux * 3, y - uy * 3, ux, uy, f - OVER / 50, l - 1, 9.5)                                        # the throw: the air is torn from the hand to the stone
    B = Billow(3); a = math.atan2(uy, ux); B.add(2.6, 6, hx_ - ux * 1, hy_ - uy * 1 + 2, ang=(a + 1.6, a + 4.68), speed=(1.5, 3.2), size=(2.8, 4.0), life=(1.8, 3.2), even=True, drag=.7, sq=.8, up=(0, .3)); B.draw(tl if d.away else side, f + .2)
    for i in range(7): b = i * 2.4; q = e + .7; side.px(hx_ + math.cos(b) * (3 + 4.2 * q) + ux * 4 * q, hy_ + math.sin(b) * (3 + 3.2 * q) + 1.6 * q * q, (GRITC[4], GRITC[2], SLATE1[3])[i % 3], 2 if i % 2 and not e else 1)
    stone(st, rl, d, x, y, gx, gy, f - OVER / 50); st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy); return st


def ground_under(d, x, y): return x, FY + d.dy * REACHED[d.name] + 2


def fly(st, d, f):
    T = f % N; st.mark('projectile_ground', FX, FY); st.mark('projectile_center', FX, FY - ZC); trail(st, st.trail, d, FX, FY - ZC, T); stone(st, st.projectile, d, FX, FY - ZC, FX, FY, T); return st


# ------------------------------------------------------------------------------------------------ the hit
ENDS = ((7, 2), (28, -20), (40, 11), (-12, -16), (-2, 27))                # no two of them hide each other in any of the eight directions
CHIPS = scatter(51, 8, (8, 44), (5, 28), (3.5, 6.5), (1.4, 2.5), 1)


@lru_cache(None)
def _hit(dn):
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); B = Billow(61); J = Jets(62)
    B.add(0, 9, FX, FY + 1, ang=(g - 1.7, g + 1.7), speed=(4.5, 8), size=(4.8, 7.6), life=(7.5, 12), even=True, drag=.74, rad=9); B.add(0, 5, FX, FY + 1, ang=(g + 2.0, g + 4.3), speed=(2.5, 4.5), size=(4.2, 6), life=(6, 9), even=True, drag=.74, rad=8)
    B.add(1, 4, FX + d.dx * 6, FY + d.dy * 6, ang=(g - 1.2, g + 1.2), speed=(2, 5), size=(4.8, 7), life=(6, 9), even=True, drag=.80, rad=4, z=(4, 12), up=(.4, 1.0)); c = -math.pi / 2 + .6 * d.dx
    J.add(0, 5, FX + d.dx * 5, FY + d.dy * 4, ang=(c - .95, c + .95), speed=(7, 14), w=(2.0, 3.4), rx=6, ry=2, g=1.3, life=(3.8, 5.8), drag=.74, pour=(1.2, 2.0)); return B, J, Break(d, FIST, SZ, pose(d, END), ZC - 3, ENDS, vz=(4.0, 7.5), g=2.9, seed=8, cols=SLATE1, slim=.98), Rift(17, FX, FY + 1, 5, 8, 23, w=1.7, uneven=.5, step=5, fork=.4), (g - 2.5, g - 1.35, g - .42, g + .55, g + 1.6, g + 2.75)


def impact(st, d, f):
    st.mark('impact_center', FX, FY); B, J, R, C, A = _hit(d.name); pit(st, (5, 7.5, 8.5)[min(f, 2)], 12, rift=C, crack=(.35, .75, 1)[min(f, 2)], seed=5)
    if f == 0: stone(st, st.debris, d, FX, FY - ZC + 4, FX, FY, END, SZ, gap=2.2, lift=.10)
    else: R.draw(st, st.debris, f - .6); crumbs(st, st.debris, d, f - .4, CHIPS, z0=8, g=2.6)
    plates(st, f - .2, 7, 10, 8, A, seed=3); B.draw(st.back, f + .5, y1=FY - 1); J.draw(st.back, f + .4, y1=FY - 1); J.draw(st.dissipate, f + .4, y0=FY - 1); B.draw(st.dissipate, f + .5, y0=FY - 1); return st


def rubble(st, d, k=None):
    st.mark('impact_center', FX, FY); _, _, R, C, _ = _hit(d.name); pit(st, 8.5, 12, fill=0 if k is None else clamp(k * 1.05) * .9, fade=1 if k is None or k < .5 else max(0, (1 - k) / .5), rift=C, seed=5)
    crumbs(st, st.debris, d, 60, CHIPS, 0 if k is None else clamp(k * 1.3), z0=8, g=2.6); items = R.draw(st, st.debris, 60, k)
    if k:
        B = Billow(7)
        for n, (y, x, z, b, th) in enumerate(items): B.add(.6 + (n % 4) * .9, 3, x, y + 2, ang=(0, 6.283), speed=(.8, 2), size=(3.0, 4.2), life=(2.8, 4.2), even=True, drag=.8, rad=b['sz'] * .7, up=(.1, .5))
        B.draw(st.dissipate, k * PH['rubble_end'][0])
    return st


def draw(anim, d, phase, f):
    if anim == 'area': return area_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly': return fly(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    return rubble(st, d, (f + 1) / PH['rubble_end'][0] if phase == 'rubble_end' else None)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    ev = {'launch': [(0, 'anticipation'), (3, 'release')], 'fly': [], 'impact': [(0, 'impact'), (9, 'chunks_at_rest')], 'rubble': [], 'rubble_end': [(7, 'ground_clear')]}[phase]; m = {'events': ev, 'next': {'launch': 'fly', 'fly': 'impact', 'impact': 'rubble', 'rubble': 'rubble_end', 'rubble_end': None}[phase], 'depth': {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'debris', 'dissipate')}}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(AHEAD, 1), handover_ms=OVER, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 50 ms; at 240 ms it is 39.9 px ahead: hide launch, show fly there')
    if phase == 'fly': m.update(collision={'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 10}, speed_px_per_s=SPEED, range_px=160, center_height_px=ZC, px_per_full_turn=N * STEP, note='trail: nothing lies on the ground, the whole picture moves with the projectile')
    if phase in ('impact', 'rubble', 'rubble_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 30}, chunks_rest_px=[list(e) for e in ENDS])
    return m


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    t1 = OVER + END * 50; at = lambda u: (d.dx * u, d.dy * u); e = at(AHEAD + END * STEP)
    return {'len': 2300, 'moments': [20, 70, 120, 170, 220, 420, 800, 900, 1150, 1500], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (700, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly', 'at': OVER, 'until': t1, 'pos': at(AHEAD), 'vel': SPEED}, {'part': 'impact', 'at': t1, 'pos': e}, {'part': 'rubble', 'at': t1 + NI * 50, 'until': 1850, 'pos': e}, {'part': 'rubble_end', 'at': 1850, 'pos': e}]}


# ================================================================================================ AREA: she brings her hand down; a burst of sand and slate leaves it and slams into the ground in front of her.
# From there a crack runs round her both ways and slabs of slate are punched up out of the ground along it: one ring, radius 40 (the game's tier 1 area), one hit. They stand, then sink back into the sand.
# The shared area kit of the earth spells is here too: her hand in cast_area, the stream from the hand to the ground, slabs that are punched out of the ground, the clear zone round her.
from sim import _rockplanes
AREA_R = 40.0                                                               # radius of the game's area
AREA_THRUST = [50, 50, 50, 72]                                               # her arm comes down on frame 4 of cast_area (18 pictures a second): 222 ms
AREA_NB, AREA_NEND, AREA_CLOSE = 18, 10, 3.0                                           # frames of burst, of end; frames the crack needs from the release point to the far side
AREA_PH = {'cast': (9, AREA_THRUST + [50] * 5, False), 'burst': (AREA_NB, AREA_THRUST + [50] * (AREA_NB - 4), False), 'rubble': (1, 100, True, 'any'), 'end': (AREA_NEND, 50, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_PH, 'kind': 'ground_ring', 'body': 'cast_hold'}
VIEW['area'] = ((230, 170), lambda dn: (115, 106))
AREA_HAND = {'N': ((-8, -42),) * 3, 'NE': ((21, -31), (15, -38), (14, -38)), 'E': ((16, -19), (17, -25), (14, -38)), 'SE': ((19, -33), (13, -42), (14, -43)), 'S': ((10, -27),) * 3,
         'SW': ((-17, -34), (-12, -42), (-12, -43)), 'W': ((-13, -40), (-12, -43), (-12, -43)), 'NW': ((-20, -32), (-14, -38), (-14, -39))}      # her hand in pictures 1 - 3 of cast_area (measured); from picture 4 on it is d.hand
AREA_HIT = {'E': 0, 'SE': 40, 'S': 60, 'SW': 140, 'W': 180, 'NW': -142, 'N': -128, 'NE': -38}      # where the burst from her hand meets the ring (degrees on the ground, + = toward the viewer): ahead of her, but never across her body


def area_hand(d, f): return d.hand if f >= 4 or f < 1 else (FX + AREA_HAND[d.name][int(f) - 1][0], FY + AREA_HAND[d.name][int(f) - 1][1])
def area_gpt(a, r, z=0.0, x=FX, y=FY): return x + math.cos(math.radians(a)) * r, y + math.sin(math.radians(a)) * r * K - z
def area_gap(a, b): return abs((a - b + 180) % 360 - 180)                    # degrees between two angles
def area_passed(d, a, close=AREA_CLOSE, at=4.0): return at + close * area_gap(a, AREA_HIT[d.name]) / 180      # the frame of burst in which the crack reaches the angle a


def area_bezier(P, C, Q): return lambda q: ((1 - q) ** 2 * P[0] + 2 * q * (1 - q) * C[0] + q * q * Q[0], (1 - q) ** 2 * P[1] + 2 * q * (1 - q) * C[1] + q * q * Q[1])


def area_throwpath(d, e, bow=11.0, lift=5.0):
    """the way of the burst from her hand to the ground point e: it bows out to the side of the hand, so it never crosses her body"""
    H_ = d.hand; m = ((H_[0] + e[0]) / 2, (H_[1] + e[1]) / 2); v = np.subtract(e, H_); v = v / (np.hypot(*v) + 1e-6); p = np.array([v[1], -v[0]]); s = 1 if H_[0] >= FX else -1
    if p[0] * s < 0: p = -p
    return area_bezier(H_, (m[0] + p[0] * bow, m[1] + p[1] * bow - lift), e)


def area_stream(lay, way, head, tail, f, w=5.0, cols=None, chips=SLATE1, seed=3, n=30, nchips=3):
    """a twisting tongue of sand thrown from the hand along way(0..1): three strands that wind round each other, thin at the hand, fat at the head, slate chips riding in it"""
    if head <= tail + .02: return
    C = cols or GRITC; Q = [lerp(tail, head, j / (n - 1)) for j in range(n)]; V = [way(q) for q in Q]; T = [np.subtract(V[min(n - 1, j + 1)], V[max(0, j - 1)]) for j in range(n)]; T = [t / (np.hypot(*t) + 1e-6) for t in T]
    env = [min(1, (j + .6) / 4) * min(1, (n - 1 - j + .5) / 3) for j in range(n)]; L = []
    for i, k in enumerate((1.0, .74, .58)):
        ph = [2 * math.pi * (q * 1.6 - f * .27 + i / 3) for q in Q]; o = [(1 + 2.2 * q) * w * .32 for q in Q]; P = [(x - t[1] * a * math.sin(p), y + t[0] * a * math.sin(p)) for (x, y), t, a, p in zip(V, T, o, ph)]; L.append((P, [w * k * e * (.45 + .75 * q) * (1 + .22 * math.cos(p)) for e, q, p in zip(env, Q, ph)]))
    for P, ws in L: stroke(lay, P, [v + 2 if v > .8 else v for v in ws], C[0])
    for i, (P, ws) in enumerate(L): stroke(lay, P, ws, C[1 + (i == 0)]); stroke(lay, [(x - .7, y - .6) for x, y in P], [v * .55 for v in ws], C[3 if i == 0 else 2]); stroke(lay, [(x - 1, y - .9) for x, y in P], [v * .22 for v in ws], C[4]) if i == 0 else None
    r = np.random.default_rng(seed)
    for i in range(nchips):
        q = r.uniform(.35, .92)
        if tail < q < head - .04: x, y = way(q); o = r.uniform(-1, 1) * w * .4; PEBS[i].draw(lay, x + o, y - 1, 1.8 + .9 * (i % 3) * (.4 + .6 * q), turn(1, .3, .9 * f + i), cols=chips)


def area_gather(lay, d, f, cols=None, chips=SLATE1, gold=None, R0=(11, 19), n=20, seed=7):
    """1 - 3: threads of sand spiral into the hand she raises, only from the side away from her (never past her face); three small chips circle in with them and click together on frame 3"""
    cx, cy = area_hand(d, f); sg = 1 if cx >= FX else -1; r = np.random.default_rng(seed); C = cols or GRITC; up = d.name in ('N', 'S')
    for i in range(n):
        a = r.uniform(-1.25, 1.25) + (0 if sg > 0 else math.pi) - (.5 * sg if up else 0); r0 = r.uniform(*R0); o = -1.2 + 2.6 * i / n; t = (f - o) / 2.0
        if not 0 <= t < 1: continue
        g = gold and i % 3 == 0; p = lambda q: (cx + math.cos(a - sg * 1.4 * q) * (r0 * (1 - q) ** 1.3 + 1.5), cy + math.sin(a - sg * 1.4 * q) * (r0 * (1 - q) ** 1.3 + 1.5) * .8)
        lay.line([p(max(0, t - z)) for z in (.30, .15, 0)], (gold[2] if g else C[2]) if t < .5 else (gold[3] if g else C[3]), 1); lay.px(*p(t), gold[4] if g else C[4], 2 if i % 3 else 1)
    for i in range(3):
        t = clamp((f - .2 - .3 * i) / 2.6); a = (i * 2.1 + f * 1.3) * -sg + (0 if sg > 0 else math.pi); rr = lerp(11, 3.5, t); x, y = cx + math.cos(a) * rr + sg * 1.5, cy + math.sin(a) * rr * .8
        if t > 0: PEBS[i + 2].draw(lay, x, y, 1.5 + .9 * t + .4 * (i == 1), turn(1, .2, .8 * f + i), cols=chips, outline=INKY)
    if f == 3:
        k = 2.2; lay.disc(cx + sg, cy, k + 1, k + .6, (gold or C)[1 if not gold else 2]); lay.disc(cx + sg, cy - .5, k, k * .8, (gold or C)[3])


def area_handburst(st, lay, d, x, y, f, size=1.0, cols=None):
    """the puff of sand that bursts off her hand when she brings it down"""
    B = Billow(5); B.add(0, 6, x, y + 1, ang=(0, 6.283), speed=(1.4, 3.2), size=(2.4 * size, 3.6 * size), life=(2.2, 3.4), even=True, drag=.72, rad=3, sq=.8, up=(0, .3)); B.draw(lay, f + .3, cols=cols or GRITC)


def area_cast(d, f, cols=None, chips=SLATE1, w=5.0, e=None, gold=None):
    """0 nothing yet, 1 - 3 sand and slate chips spiral into the hand she raises, 4 = her arm comes down: the burst leaves her hand and slams into the ground at e, 5 - 8 its tail follows it into the ground"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; e = e or area_gpt(AREA_HIT[d.name], AREA_R - 2); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); st.mark('charge_end', *e)
    if 1 <= f <= 3: area_gather(lay, d, f, cols, chips, gold)
    if f >= 4:
        g = f - 4; way = area_throwpath(d, e); head = (1.0, 1.0, 1.0, 1.0, 1.0)[g]; tail = (0.0, .30, .62, .86, 1.0)[g]; area_stream(lay, way, head, tail, f, w * (1, .9, .7, .5, .3)[g], cols, chips)
        if g < 3: area_handburst(st, lay, d, *d.hand, g, .8)
        r = np.random.default_rng(9)
        for i in range(14):                                             # sand that the burst loses rains down
            q, o = r.uniform(.1, .9), r.uniform(-4, 4); t = g - r.uniform(0, 1.2)
            if 0 <= t < 2.6 and q > tail * .8: x, y = way(q); lay.px(x + o * (1 + .4 * t), y + 1.4 * t * t + 2 * t, (cols or GRITC)[(2, 4, 3, 1)[i % 4]], 2 if i % 3 and t < 1.6 else 1)
    return st


# ------------------------------------------------------------------------------------------------ slabs punched out of the ground
_area_Q = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)                 # turns the long axis of a rock from x to up


@lru_cache(None)
def area_slabrock(seed, long=1.7, flat=.62, faces=9):
    """a slab of rock standing up: long upward, thin in one direction"""
    N_, D_ = _rockplanes(seed, faces, flat, long); m = Massif(seed, [((0, 0, 0), 1.0, faces)], sub=16, tilt=.10); m.L = [(np.zeros(3), N_ @ _area_Q.T, D_, 1.95)]; m.ext = m.ext1 = 1.9; return m


def area_standing(a, lean, spin=0.0):
    """world turn of a slab on the ring at angle a (degrees): its thin side faces her, its top leans outward by lean"""
    t = math.radians(a) - math.pi / 2 + spin; c, s = math.cos(t), math.sin(t); Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]); w = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0])
    X = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); Rl = np.eye(3) + math.sin(lean) * X + (1 - math.cos(lean)) * X @ X; return Rl @ Rz


def area_slab(st, lay, a, r, h, hw, seed, lean, area_rise=1.0, cols=SLATE1, long=1.7, x0=FX, y0=FY, shade=True):
    """a slab at angle a, ground radius r: h px high on the screen when it stands, hw px half wide. rise = how far it has come up (0 = still under the sand, 1 = standing, a little more = overshoot)"""
    M_ = area_slabrock(seed, long); size = hw / (.86 * 1.0); top = .86 * long * size; hc = h / _C - top; hc = hc - (1 - area_rise) * (hc + top)
    if hc + top < 1.0: return
    Rw = area_standing(a, lean, .25 * math.sin(seed * 2.1)); o = Rw @ np.array([0, 0, hc]); gx, gy = area_gpt(a, r, 0, x0, y0); x, y = gx + o[0], gy + K * o[1] - _C * o[2]
    drawrock(lay, M_, x, y, size, VIEWM @ Rw, cols, ground=gy + K * o[1])
    if shade: k = clamp((hc + top) / (h / _C)); st.shade(gx + 2 + h * .22 * k, gy + 1, (hw * 1.1 + h * .22 * k), hw * .55 + 1)


# ------------------------------------------------------------------------------------------------ the clear zone round her (client's rule): nothing upright within 6 px of her, nothing on the ground within 14 px of her feet
@lru_cache(None)
def area_zone(dn=None):
    """-> mask of the canvas where nothing upright may be drawn (her silhouette in every picture of the area cast, grown by 6 px). dn = None: all eight directions"""
    import glob as _g
    from PIL import Image as _I
    U = np.zeros((68, 68), bool); kd = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kiana')
    for an in ('cast_area', 'cast_hold', 'idle'):
        for q in (DIRS if dn is None else (dn,)):
            for p in _g.glob(os.path.join(kd, an, q, '*.png')): U |= np.array(_I.open(p).convert('RGBA'))[..., 3] > 0
    U = cv2.dilate(U.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0; M_ = np.zeros((H, W), bool); M_[FY - 56:FY + 12, FX - 34:FX + 34] = U; return M_


def area_feetzone(): return ((XX - FX) / 23) ** 2 + ((YY - FY) / 10) ** 2 < 1                     # the ground within 14 px of her boots


def area_clearof(B=None, J=None, Z=None):
    """takes every puff of dust (Billow B) and every jet of earth (Jets J) out whose way would ever touch the clear zone round her"""
    Z = area_zone() if Z is None else Z; hit = lambda x, y, r: Z[max(0, int(y - r)):max(0, int(y + r) + 1), max(0, int(x - r)):max(0, int(x + r) + 1)].any()
    if B is not None: B.P = [p for p in B.P if not any(hit(q[0], q[1] - q[2] - q[3] * .55, q[3] * 1.3 + 1) for k in np.arange(0, p['life'] + .5, .5) for q in [B.at(p, p['f'] + k)])]
    if J is not None: J.J = [j for j in J.J if not any(hit(j['x'] + j['vx'] * (1 - j['d'] ** e) / (1 - j['d']), j['y'] + j['vy'] * (1 - j['d'] ** e) / (1 - j['d']) + .5 * j['g'] * e * e, j['w'] + 1) for e in np.arange(0, j['l'] + .5, .5))]
    return B, J


# ------------------------------------------------------------------------------------------------ E: the ring
#        angle, ground radius, height and half width on the screen, seed, lean outward: three sizes, none behind her (they would stand at her back)
AREA_SLABS = ((-32, 47, 13, 5.4, 11, .30), (8, 43, 16, 6.6, 12, .22), (44, 45, 22, 9.4, 13, .24), (90, 42, 11, 5.0, 14, .16), (124, 44, 16, 7.0, 15, .26), (163, 42, 10, 4.8, 16, .20), (-152, 46, 14, 5.8, 17, .30))
AREA_RISE = ((0, .55, 1.1, 1.8, 2.6), (0, .78, 1.10, .97, 1.0))               # frames after the crack passed -> how far a slab has come up: it shoots out, overshoots, settles


def area_rise(age): return float(np.interp(age, *AREA_RISE)) if age >= 0 else 0.0


@lru_cache(None)
def area_ringcrack(seed=5, r=AREA_R - 1.0, n=80):
    """the crack round her: angles (degrees) and screen points of a crooked closed line, and short forks that leave it"""
    q = np.random.default_rng(seed); A = np.linspace(-180, 180, n, endpoint=False) + q.uniform(-1.2, 1.2, n); w = np.convolve(np.r_[q.normal(0, 1, n), q.normal(0, 1, 6)], np.ones(5) / 5, 'same')[:n]; R_ = r + 2.4 * w + 1.3 * q.choice([-1, 1], n) * q.uniform(.2, 1, n)
    P = [area_gpt(a, rr) for a, rr in zip(A, R_)]; F = []
    for i in q.permutation(n)[:13]:
        a = A[i]; out = 1 if i % 3 else -1; L = q.uniform(6, 13) if out > 0 else q.uniform(4, 7); b = a + q.uniform(-14, 14); m = max(2, int(L / 4)); pts = [P[i]]
        for j in range(1, m + 1): pts.append(area_gpt(b + q.normal(0, 4), R_[i] + out * L * j / m))
        F.append((a, pts))
    return A, P, F


def area_crackline(lay, d, g, wide=1.0, fade=1.0, close=AREA_CLOSE, ring=None):
    """the crack, g = frames since the burst hit the ground (99 = long cold). It runs both ways round her from the release point and opens behind its front. ring = another area_ringcrack (default: E's)"""
    A, P, F = ring or area_ringcrack(); a0 = AREA_HIT[d.name] if d is not None else 0; im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    def width(a, base): age = g - close * area_gap(a, a0) / 180; return 0 if age < 0 else base * wide * min(1, .35 + .65 * age / 1.4)
    n = len(P); back = lambda p: 1 if p[1] >= FY else clamp((abs(p[0] - FX) - 12) / 20, .30, 1)            # behind her it thins out: no dark line through her waist
    for i in range(n):
        j = (i + 1) % n; ww = min(width(A[i], 2.6), width(A[j], 2.6)) * (1 + .25 * math.sin(i * 1.7)) * back(P[i])
        if ww > .4: dr.line([P[i], P[j]], fill=255, width=max(1, int(round(ww))))
    for a, pts in F:
        ww = width(a, 1.8) * min(1, max(0, g - close * area_gap(a, a0) / 180 - .5))
        for k in range(len(pts) - 1):
            u = ww * (1 - k / len(pts))
            if u > .4: dr.line([pts[k], pts[k + 1]], fill=255, width=max(1, int(round(u))))
    q = np.array(im) > 0
    if not q.any(): return
    lip = np.roll(np.roll(q, 1, 0), 1, 1) & ~q; top = q & ~np.roll(q, 1, 0) & np.roll(q, -1, 0); a = lay.alpha; lay.alpha = fade; lay.put(_speck(lip, 4), EARTHY[4]); lay.put(q, EARTHY[0]); lay.put(top & np.roll(np.roll(q, -1, 0), -1, 0), EARTHY[2]); lay.alpha = a


def area_shock(lay, d, g, close=AREA_CLOSE, r=AREA_R, band=6.5):
    """the sand that the shock throws up along the ring, flat on the ground: a pale band of churned sand that runs round with the crack and settles"""
    if g < 0 or g > close + 3: return
    rho, th = polar(FX, FY, K); a = np.degrees(th); age = g - close * np.abs((a - AREA_HIT[d.name] + 180) % 360 - 180) / 180; n = wavp(41, _gx / 7, _gy / 5, 32, 32); e = np.abs(rho - r + 1.5 * n) - band * np.clip(1 - age / 3.2, 0, 1) * (.75 + .25 * np.clip(age * 2, 0, 1))
    m = (age >= 0) & (e < 0) & ~area_feetzone()
    if not m.any(): return
    inner = m & (e < -band * .45); al = lay.alpha; lay.alpha = .55; lay.put(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), GRITC[3]); lay.alpha = .5; lay.put(cv2.medianBlur((inner & (age < 1.6)).astype(np.uint8), 3).astype(bool), GRITC[4]); lay.alpha = al


@lru_cache(None)
def _area_ringdust(dn):
    """dust and earth thrown up wherever a slab comes out, and lighter puffs along the running crack where nothing stands behind her"""
    d = Dir(dn); B, J = Billow(400), Jets(401)
    for i, (a, r, h, hw, sd, lean) in enumerate(AREA_SLABS):
        t = area_passed(d, a); x, y = area_gpt(a, r); ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); k = h / 16
        B.add(t + .2, 4, x, y + 1, ang=(ao - 1.3, ao + 1.3), speed=(2.0 * k, 4.4 * k), size=(3.4 * k + 1, 5.2 * k + 1), life=(5, 8), even=True, drag=.76, rad=hw * .8, up=(.1, .6))
        v = np.array([math.cos(math.radians(a)) * .75, -1.0 + .25 * math.sin(math.radians(a))]); c = math.atan2(v[1], v[0]); J.add(t, 3, x, y + 1, ang=(c - .45, c + .45), speed=(6 * k, 11 * k), w=(1.6 * k + .4, 2.6 * k + .4), rx=hw * .7, ry=1.5, g=1.4, life=(3.4, 5.0), drag=.75, pour=(.9, 1.5))
    for a in range(-180, 180, 24):                                     # light puffs along the crack, never at her back
        x, y = area_gpt(a + 7, AREA_R + 1)
        if abs(x - FX) < 37 and y < FY + 6: continue
        ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); B.add(area_passed(d, a + 7) + .1, 2, x, y, ang=(ao - 1.0, ao + 1.0), speed=(1.5, 3.2), size=(2.8, 4.0), life=(4, 6), even=True, drag=.78, rad=2, up=(0, .4))
    return area_clearof(B, J)


def _area_chips():
    r = np.random.default_rng(42); return [(j, r.uniform(-.45, .45), r.uniform(5, 13), r.uniform(4, 6.5), r.uniform(1.3, 2.0) if k else r.uniform(2.4, 3.0), j * 3 + k) for j in range(len(AREA_SLABS)) for k in range(2 if j % 3 else 1)]


AREA_CHIPS = _area_chips()


def area_chipsout(st, d, age_of, sink=0.0):
    """slate chips flung outward off every slab, three hops, then they lie"""
    items = []
    for j, da, D_, vz, s, i in AREA_CHIPS:
        a, r, h, hw = AREA_SLABS[j][:4]; t = age_of(a) - .2
        if t < 0: continue
        at, t1, V = _flight(D_, h * .5, vz, 2.4); w_, z = at(t); b = math.radians(a) + da; x, y = FX + math.cos(b) * (r + hw * .6 + w_), FY + math.sin(b) * (r + hw * .6 + w_) * K; items.append((y, x, z, s * (1 - sink), i, min(t, t1) * .7))
    for y, x, z, s, i, th in sorted(items):
        if s >= 2.3: st.shade(x + s * .4, y + s * .2, s * 1.1, s * .5)
        if s >= 1.2: bit(st.at(y), x, y - z, s, i, th, SLATE1)


def area_ring_e(st, d, f, sink=0.0, cold=False):
    """the whole ring of E. f = frame of burst (or 99 when everything rests); sink 0..1 = it goes back into the sand"""
    g = f - 4; age_of = lambda a: 99 if cold else f - area_passed(d, a)
    area_crackline(st.ground, d, 99 if cold else g, 1 - .7 * sink, 1 - clamp((sink - .3) / .7))
    if not cold: area_shock(st.ground, d, g)
    items = []
    for a, r, h, hw, sd, lean in AREA_SLABS:
        ag = age_of(a)
        if ag < 0: continue
        gx, gy = area_gpt(a, r); pk = min(1, ag / .8)
        items.append((gy, lambda a=a, r=r, h=h, hw=hw, sd=sd, lean=lean, ag=ag, gx=gx, gy=gy, pk=pk: (pit(st, hw * (.75 + .25 * pk), 9, fill=sink * .8, fade=1 - clamp((sink - .78) / .22), seed=sd, size=(1.2, 2.2 + hw * .12), x=gx, y=gy + 1), area_slab(st, st.at(gy), a, r, h, hw, sd, lean, area_rise(ag) * (1 - sink)))))
    depth(items); area_chipsout(st, d, age_of, sink)
    if not cold:
        B, J = _area_ringdust(d.name); B.draw(st.back, f, y1=FY); J.draw(st.back, f, y1=FY); J.draw(st.dissipate, f, y0=FY); B.draw(st.dissipate, f, y0=FY)


def area_sinkdust(st, k):
    """the collar of dust in which the slabs go back into the ground"""
    B = Billow(7)
    for n, (a, r, h, hw, sd, lean) in enumerate(AREA_SLABS):
        x, y = area_gpt(a, r)
        for w0 in (.3 + (n % 3) * .5, 3.2 + (n % 2) * .6): B.add(w0, 4, x, y + 1, ang=(0, 6.283), speed=(.7, 1.9), size=(2.8 + hw * .12, 3.2 + hw * .3), life=(3.6, 5.0), even=True, drag=.8, rad=hw * .85, up=(.1, .45))
    area_clearof(B); f = k * AREA_NEND; B.draw(st.back, f, y1=FY); B.draw(st.dissipate, f, y0=FY)


def area_draw(d, phase, f):
    if phase == 'cast': return area_cast(d, f)
    st = Stage(); st.mark('caster_feet', FX, FY)
    if phase == 'burst': st.mark('release_point', *area_gpt(AREA_HIT[d.name], AREA_R - 2)); area_ring_e(st, d, f) if f >= 4 else None; return st
    if phase == 'rubble': area_ring_e(st, None, 99, cold=True); return st
    k = (f + 1) / AREA_NEND; area_ring_e(st, None, 99, sink=clamp(k * 1.12) ** 1.3, cold=True); area_sinkdust(st, k); return st


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': round(AREA_R), 'radius_y_px': round(AREA_R * K)}
    ev = {'cast': [(1, 'anticipation'), (4, 'release')], 'burst': [(4, 'impact'), (4, 'first_contact'), (5, 'damage_pulse'), (7, 'full_reach')], 'rubble': [], 'end': [(AREA_NEND - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'rubble', 'rubble': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval}
    if phase in ('cast', 'burst'): m.update(kiana_animation='cast_area', start_together_with=['burst' if phase == 'cast' else 'cast'], note='cast and burst share one clock with her area animation: frame 4 (222 ms) is the frame in which her arm comes down and the burst from her hand hits the ground. The game hits 60 ms after the cast (mayhem_wave delay 0.06 s); a delay of 0.22 s would meet the picture')
    if phase != 'cast': m.update(damage_radius_px=AREA_R, slabs_offset_from_feet=[[round(c - o) for c, o in zip(area_gpt(a, r), (FX, FY))] for a, r, *_ in AREA_SLABS])
    return m


def area_timeline(d):
    t0 = sum(AREA_PH['burst'][1]); t1 = t0 + 400
    return {'len': t1 + AREA_NEND * 50 + 250, 'moments': [100, 170, 230, 280, 330, 420, 600, t0 + 200, t1 + 250], 'hero': [(0, 'cast_area'), (950, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 0}, {'part': 'rubble', 'at': t0, 'until': t1}, {'part': 'end', 'at': t1}]}


# ================================================================================================ shared by the bigger earth areas (EE, EEE): sandstone spires that punch out of the ground, each fitted to the clear zone round her
@lru_cache(None)
def area_spirerock(seed, tall=6.0, flat=.8, strata=.08, freq=.9, sides=None):
    """a sandstone spire: a column of 7 - 9 faces that narrows a little upward and ends in a pointed, broken roof of 3 faces, one chip off its shoulder, strata across it.
    Unit = its half width at the foot / 2 (so even thin ones get facets and strata); it stands on z = 0, its foot goes on 1 unit under the sand, it is `tall` units high"""
    r = np.random.default_rng(seed); k = int(r.integers(7, 10)); k = sides or k; N_, D_ = [], []; u = r.uniform(.30, .48)         # sides: 4 or 5 for a squared monolith
    for i in range(k):
        t = 2 * math.pi * (i + r.uniform(-.3, .3)) / k; h = .5 * math.sqrt(math.cos(t) ** 2 + (flat * math.sin(t)) ** 2) * r.uniform(.92, 1.08); n = np.array([math.cos(t), math.sin(t), h / tall * u * r.uniform(.8, 1.2)]); L = np.linalg.norm(n); N_.append(n / L); D_.append(h / L)
    p0 = r.uniform(0, 2 * math.pi); top = tall * r.uniform(.97, 1.03)
    for j in range(3):                                                  # the roof: three faces that meet a little off the middle
        phi, psi = r.uniform(.62, .95) + (.25 if j == 0 else 0), p0 + j * 2.1 + r.uniform(-.3, .3); n = np.array([math.sin(phi) * math.cos(psi), math.sin(phi) * math.sin(psi), math.cos(phi)]); N_.append(n); D_.append(n[2] * top + .06 * j)
    phi, psi = r.uniform(1.0, 1.3), r.uniform(0, 2 * math.pi); n = np.array([math.sin(phi) * math.cos(psi), math.sin(phi) * math.sin(psi), math.cos(phi)]); N_.append(n); D_.append(n[2] * tall * r.uniform(.62, .74) + .18)
    N_.append(np.array([0, 0, -1.])); D_.append(1.0)
    m = Massif(seed, [((0, 0, 0), 1.0, 9)], sub=22, tilt=.10, strata=strata, freq=freq); m.L = [(np.zeros(3), np.array(N_), np.array(D_), tall + 1.0)]; m.ext = m.ext1 = tall + .8
    m.S = (m.S * np.array([.6, .6, tall * .5]) + np.array([0, 0, tall * .45])).astype(np.float32); return m


def area_spire(st, lay, a, r, h, hw, seed, lean, up=1.0, cols=None, x0=FX, y0=FY, shade=True, lift=.15, sides=None):
    """a spire at angle a, ground radius r: h px high on the screen when it stands, hw px half wide at the foot. up = how far it has come out (0 = under the sand, 1 = standing, a little more = overshoot)"""
    if up <= .02 or h < 4: return
    size = 2 * hw; tall = round(h / _C / size * 4) / 4; M_ = area_spirerock(seed, tall, sides=sides) if sides else area_spirerock(seed, tall); hc = -(1 - up) * tall * size
    Rw = area_standing(a, lean, .3 * math.sin(seed * 1.7)); o = Rw @ np.array([0, 0, hc]); gx, gy = area_gpt(a, r, 0, x0, y0); x, y = gx + o[0], gy + K * o[1] - _C * o[2]
    per = 6.5 + (seed % 3) * .8 + hw * .15; ph = seed * 2.7                                     # strata: wavy dark bands 2 px thick across it, measured from its centre, so they rise with the rock
    bands = lambda xx, yy: np.where(((yy + 1.4 * np.sin(xx * .31 + ph) + 50 * per) % per) < 2.1, -.17, 0.0)
    drawrock(lay, M_, x, y, size, VIEWM @ Rw, cols or SLATE1, ground=gy + K * o[1], lift=lift, shade=bands)
    if shade: k = clamp(up); st.shade(gx + 2 + h * .22 * k, gy + 1, hw * 1.1 + h * .22 * k, hw * .55 + 1)


@lru_cache(None)
def area_fit(spec, over=1.12):
    """the spires as tall as the client's clear zone allows: each one is cut down (2 px at a time) until, at its overshoot, it touches nothing of her in any of the eight directions. -> the same spec with fitted heights (0 = no room)"""
    Z = area_zone(); out = []
    for a, r, h, hw, sd, lean in spec:
        while h >= 6:
            S_ = Stage(); area_spire(S_, S_.front, a, r, h, hw, sd, lean, over, shade=False)
            if not (Z & (S_.front.a[..., 3] > 0)).any(): break
            h -= 2
        out.append((a, r, h if h >= 6 else 0, hw, sd, lean))
    return tuple(out)


def area_chipsfly(st, spires, age_of, cols, sink=0.0, seed=42, per=2):
    """chips of rock flung outward off every spire: three hops, then they lie. spires = fitted spec, age_of(i) = frames since spire i came out"""
    r = np.random.default_rng(seed); items = []; Z_ = area_zone()
    for j, (a, rr, h, hw, sd, lean) in enumerate(spires):
        if not h: continue
        for k in range(per if j % 3 else per - 1):
            da, D_, vz, s = r.uniform(-.45, .45), r.uniform(6, 16) * (1 + h / 60), r.uniform(4.5, 7.5), r.uniform(1.4, 2.2) if k else r.uniform(2.4, 3.2); t = age_of(j) - .2
            if t < 0: continue
            at, t1, V = _flight(D_, h * .5, vz, 2.4); b = math.radians(a) + da; pos = lambda q: (FX + math.cos(b) * (rr + hw * .7 + at(q)[0]), FY + math.sin(b) * (rr + hw * .7 + at(q)[0]) * K, at(q)[1])
            if any(Z_[max(0, int(y - z - s - 1)):int(y - z + 2), max(0, int(x - s - 1)):int(x + s + 2)].any() for x, y, z in (pos(q) for q in np.arange(0, t1 + .5, .25))): continue     # its whole flight stays clear of her
            x, y, z = pos(t); items.append((y, x, z, s * (1 - sink), j * 3 + k, min(t, t1) * .7))
    for y, x, z, s, i, th in sorted(items):
        if s >= 2.3: st.shade(x + s * .4, y + s * .2, s * 1.1, s * .5)
        if s >= 1.2: bit(st.at(y), x, y - z, s, i, th, cols)


# ================================================================================================ EEE AREA (tier 3), drawn here for EEE.py (which E imports, so EEE fetches this when it is needed).
# A burst of gold and sand from her raised hand hits the ground beside her; the shock runs out in four beats (radius 26, 52, 78, 104 every 90 ms, like the game) and the ground
# breaks into plates that heave up, tilt and slam back; blocks of sandstone punch out on the middle beats, six monoliths tower up on the last one in a wall of dust.
# Plates, cracks and rocks stay; the monoliths sink back at the end.
def area_eee_R(f): return 26 + (f - 4) * 78 / 5.4                       # radius the shock has reached in burst frame f (26 at 222 ms ... 104 at 492 ms)
def area_eee_at(r): return 4 + max(0.0, r - 26) * 5.4 / 78              # burst frame in which the shock reaches radius r


AREA_EEE_BLOCKS = ((-34, 56, 28, 8.5, 71, .18), (164, 55, 24, 8.0, 72, .22), (-62, 82, 46, 11.0, 73, .20), (-150, 82, 40, 10.5, 74, .24), (24, 80, 32, 9.5, 75, .18))   # the middle beats: few, big, all different
AREA_EEE_MONO = ((-92, 106, 98, 16.0, 91, .08), (-140, 102, 76, 14.0, 92, .14), (-18, 104, 66, 13.0, 93, .12), (170, 104, 54, 12.0, 94, .14))                          # the last beat: four monoliths, the biggest behind her
AREA_EEE_LOW = ((118, 57, 11, 8.0, 61, .50), (64, 82, 16, 10.0, 62, .55), (100, 104, 20, 12.0, 63, .50), (140, 100, 18, 11.0, 64, .55), (40, 102, 16, 10.0, 65, .50))       # the front stays low: broad slabs levered up at a slant


def area_eee_rocks(): return area_fit(AREA_EEE_BLOCKS), area_fit(AREA_EEE_MONO)


@lru_cache(None)
def area_eee_cells():
    """the ground breaks into plates: a crooked Voronoi net round her (cells grow outward), -> label map, crack mask, and every plate: (mask crop, box, centre radius, angle, room to heave)"""
    q = np.random.default_rng(88); S = []
    for r0, n in ((34, 7), (50, 9), (66, 11), (83, 13), (100, 15), (122, 17)):
        for i in range(n): a = 2 * math.pi * (i + q.uniform(-.3, .3)) / n + r0; r = r0 + q.uniform(-5, 5); S.append((math.cos(a) * r, math.sin(a) * r))
    S = np.array(S, np.float32); u = _gx - FX + 3.0 * wavp(91, _gx / 9, _gy / 7, 48, 48); v = (_gy - FY - 1) / K + 3.0 * wavp(92, _gx / 9, _gy / 7, 48, 48); rho = np.hypot(_gx - FX, (_gy - FY - 1) / K)
    y0, y1, x0, x1 = FY - 84, FY + 84, FX - 132, FX + 132; uu, vv = u[y0:y1, x0:x1], v[y0:y1, x0:x1]; lab = np.full((H, W), -1, np.int32)
    lab[y0:y1, x0:x1] = ((uu[..., None] - S[:, 0]) ** 2 + (vv[..., None] - S[:, 1]) ** 2).argmin(-1)
    edge = rho + 4 * wavp(93, _gx / 8, _gy / 6, 40, 40); inside = (edge < 108) & (rho > 22) & ~area_feetzone(); lab[~inside] = -1
    cr = inside & ((np.roll(lab, 1, 0) != lab) | (np.roll(lab, 1, 1) != lab)); Z = area_zone(); F_ = area_feetzone(); P = []
    for c in range(len(S)):
        m = lab == c
        if m.sum() < 30: continue
        ys, xs = np.nonzero(m); b = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1); cy, cx = ys.mean(), xs.mean(); rc = math.hypot(cx - FX, (cy - FY) / K); ac = math.atan2((cy - FY) / K, cx - FX)
        room = 0; Y0, Y1, X0, X1 = max(0, b[0] - 12), b[1], max(0, b[2] - 3), min(W, b[3] + 3); sub = m[Y0:Y1, X0:X1]; acc = sub.copy(); Zs = Z[Y0:Y1, X0:X1]       # how high it may heave without touching her in any direction
        if not (F_ & m).any():
            for L in range(1, 10):
                acc |= np.roll(np.roll(sub, -L, 0), int(round(math.cos(ac) * .25 * L)), 1)
                if (acc & Zs).any(): break
                room = L
        P.append((m[b[0]:b[1], b[2]:b[3]], b, rc, ac, room, c))
    return lab, cr, rho, P


def area_eee_lift(age, room, rc):
    """how high a plate stands, age = frames since the shock reached it: thrown up, it hangs, slams back and bounces once"""
    pk = min(room, 2.5 + 6 * clamp((rc - 30) / 70))
    return 0.0 if age < 0 or pk < 1 else pk * float(np.interp(age, (0, .5, 1.0, 1.7, 2.5, 3.0, 3.3, 3.6, 4.0), (0, .72, 1.0, .92, .86, .25, 0, .3, 0)))


def area_eee_plate(st, sub, b, rc, ac, L):
    """one plate of the broken ground, L px up: its lit top, the broken side under it, the dark gap it left behind; tilted so its outer edge stands higher (the side towards the light is paler)"""
    Li = int(round(L)); dx = int(round(math.cos(ac) * .25 * L))
    if Li < 1: return
    pad = Li + 2; h_, w_ = sub.shape; m = np.zeros((h_ + pad, w_ + 4), bool); m[pad:, 2:-2] = sub; acc = m.copy(); top = np.roll(np.roll(m, -Li, 0), dx, 1)
    for k in range(1, Li + 1): acc |= np.roll(np.roll(m, -k, 0), int(round(dx * k / Li)), 1)
    side = acc & ~top; gap = m & ~acc; Y0, X0 = b[0] - pad, b[2] - 2; lay = st.at(b[1] - 3)
    lit = .52 * math.cos(ac) + .62 * K * math.sin(ac); tone = CRUST[4] if lit > .3 else CRUST[2] if lit < -.3 else CRUST[3]
    lay.put(gap, EARTHY[0], X0, Y0); lay.put(side, CRUST[1], X0, Y0); lay.put(side & ~np.roll(side, -1, 0), EARTHY[1], X0, Y0); lay.put(top, tone, X0, Y0)
    rim = top & ~np.roll(np.roll(top, 1, 0), 1, 1); lay.put(_speck(rim, 3), CRUST[5], X0, Y0); lay.put(top & ~np.roll(top, -1, 0) & ~side, CRUST[1], X0, Y0)


def area_eee_cracks(lay, f, fade=1.0, cold=False):
    """the net of cracks, opened as far as the shock has run; the newest ones glint gold for a moment"""
    lab, cr, rho, P = area_eee_cells(); R_ = 999 if cold else area_eee_R(f)
    F_ = ~area_feetzone(); q = cr & (rho < R_); old = q & (rho < R_ - 22); q2 = (q | np.roll(old, 1, 0)) & F_
    if not q2.any(): return
    a = lay.alpha; lay.alpha = fade; lip = np.roll(np.roll(q2, 1, 0), 1, 1) & ~q2 & F_; lay.put(_speck(lip, 4), EARTHY[4]); lay.put(q2, EARTHY[0]); lay.put(q2 & ~np.roll(q2, 1, 0) & np.roll(q2, -1, 0), EARTHY[2])
    if not cold: from EEE import AMB as _amb; g = q & (rho > R_ - 12); lay.put(g, _amb[2]); lay.put(g & (rho > R_ - 6), _amb[3])
    lay.alpha = a


def area_eee_up(age):
    """how far a monolith has come out: a heavy push, slower than the blocks"""
    return float(np.interp(age, (0, .8, 1.6, 2.4, 3.4), (0, .55, .98, 1.04, 1.0))) if age >= 0 else 0.0


@lru_cache(None)
def _area_eee_dust(dn):
    """dust and earth thrown up by every block and monolith, a wall of dust along the rim, puffs on every beat, puffs where the plates slam back"""
    d = Dir(dn); B, J = Billow(510), Jets(511); S_, M_ = area_eee_rocks(); lab, cr, rho, P = area_eee_cells()
    for big, L_ in ((0, S_), (1, M_), (0, AREA_EEE_LOW)):
        for a, r, h, hw, sd, lean in L_:
            if not h: continue
            t = area_eee_at(r) + (.3 if big else .15); x, y = area_gpt(a, r); ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); k = min(2.6, h / 16)
            B.add(t + .2, 4 + 2 * big, x, y + 1, ang=(ao - 1.4, ao + 1.4), speed=(1.8 * k, 3.8 * k), size=(3.0 * k + 1, 4.4 * k + 1), life=(6, 10) if big else (5, 8), even=True, drag=.77, rad=hw * .8, up=(.1, .6))
            v = np.array([math.cos(math.radians(a)) * .75, -1.0 + .25 * math.sin(math.radians(a))]); c = math.atan2(v[1], v[0]); J.add(t, 3 + 2 * big, x, y + 1, ang=(c - .5, c + .5), speed=(5 * k, 9 * k), w=(1.4 * k + .4, 2.2 * k + .4), rx=hw * .7, ry=1.5, g=1.4, life=(3.6, 5.4), drag=.75, pour=(1.0, 1.7))
    for a in range(-180, 180, 9):                                      # the wall of dust along the rim
        x, y = area_gpt(a + 4, 108); ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); B.add(area_eee_at(104) + .1, 2, x, y, ang=(ao - 1.0, ao + 1.0), speed=(2.2, 5.0), size=(5.0, 8.4), life=(7, 10), even=True, drag=.78, rad=3, up=(.2, .9))
    for rr in (52, 78):                                                # a puff on every beat
        for a in range(-180, 180, 30):
            x, y = area_gpt(a + rr % 17, rr); ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); B.add(area_eee_at(rr) + .1, 2, x, y, ang=(ao - 1.0, ao + 1.0), speed=(1.4, 3.0), size=(2.8, 4.2), life=(4, 6), even=True, drag=.78, rad=2, up=(0, .4))
    for sub, b, rc, ac, room, c in P:                                  # the plates slam back
        if area_eee_lift(1.0, room, rc) < 2: continue
        x, y = (b[2] + b[3]) / 2, b[1] - 2; B.add(area_eee_at(rc) + .2 + 3.0, 2, x, y, ang=(-math.pi, 0), speed=(1.2, 2.6), size=(2.6, 3.8), life=(3.5, 5), even=True, drag=.8, rad=(b[3] - b[2]) * .3, up=(0, .3))
    return area_clearof(B, J)


def area_eee_ring(st, d, f, sink=0.0, cold=False):
    """burst from frame 4 on (cold = what stays). sink 0..1: monoliths, blocks and slabs go back into the ground"""
    from EEE import AMB as _amb
    from sim import SANDROCK as _sr
    S_, M_ = area_eee_rocks(); LO = AREA_EEE_LOW; lab, cr, rho, P = area_eee_cells(); fade = 1 - clamp((sink - .3) / .7)
    area_eee_cracks(st.ground, f, fade, cold)
    if not cold:
        if 4 <= f < 6:
            e = area_gpt(AREA_HIT[d.name], 27); st.pool(e[0], e[1], 16, _amb[3], .45 if f < 5 else .2)
            st.glow *= np.clip((np.sqrt(((XX - FX) / 23) ** 2 + ((YY - FY) / 10) ** 2) - 1) / .45, 0, 1)[..., None].astype(st.glow.dtype)     # the gold light fades out before it reaches her boots
        for rr in (52, 78, 104): area_shock(st.ground, d, f - area_eee_at(rr), .6, rr, 5 + rr / 22)          # a pale band of thrown sand on every beat
    items = []; ages = []
    if not cold:
        for sub, b, rc, ac, room, c in P:
            L = area_eee_lift(f - area_eee_at(rc) - .2, room, rc)
            if L >= 1: items.append((b[1] - 3, lambda sub=sub, b=b, rc=rc, ac=ac, L=L: area_eee_plate(st, sub, b, rc, ac, L)))
    for kind, L_ in ((0, S_), (1, M_), (2, LO)):
        for a, r, h, hw, sd, lean in L_:
            ag = 99 if cold else f - area_eee_at(r) - (.3 if kind == 1 else .15); ages.append(ag)
            if ag < 0 or not h: continue
            gx, gy = area_gpt(a, r); pk = min(1, ag / .8); up = (area_eee_up(ag) if kind == 1 else area_rise(ag)) * (1 - sink)
            def one(a=a, r=r, h=h, hw=hw, sd=sd, lean=lean, gx=gx, gy=gy, pk=pk, up=up, kind=kind):
                pit(st, hw * (.8 + .3 * pk), 10, fill=sink * .8, fade=1 - clamp((sink - .78) / .22), seed=sd, size=(1.4, 2.4 + hw * .14), x=gx, y=gy + 1)
                if kind == 2: area_slab(st, st.at(gy), a, r, h, hw, sd, lean, up, _sr, 1.5)
                else: area_spire(st, st.at(gy), a, r, h, hw, sd, lean, up, _sr, sides=4 + sd % 2 if kind == 1 else None)
            items.append((gy, one))
    depth(items); n1, n2 = len(S_), len(S_) + len(M_)
    area_chipsfly(st, S_, lambda j: ages[j], _sr, sink, 45, 2); area_chipsfly(st, M_, lambda j: ages[n1 + j], _sr, sink, 46, 4); area_chipsfly(st, LO, lambda j: ages[n2 + j], _sr, sink, 47, 2)
    if not cold:
        B, J = _area_eee_dust(d.name); B.draw(st.back, f, y1=FY); J.draw(st.back, f, y1=FY); J.draw(st.dissipate, f, y0=FY); B.draw(st.dissipate, f, y0=FY)
    st.shadow.a[area_feetzone()] = 0


def area_eee_sinkdust(st, k):
    from EEE import AREA_EEE_NEND
    B = Billow(27)
    for n, (a, r, h, hw, sd, lean) in enumerate(area_eee_rocks()[0] + area_eee_rocks()[1] + AREA_EEE_LOW):
        if not h: continue
        x, y = area_gpt(a, r)
        for w0 in (.3 + (n % 3) * .6, 4.0 + (n % 2) * .7): B.add(w0, 3, x, y + 1, ang=(0, 6.283), speed=(.7, 2.0), size=(2.6 + hw * .15, 3.0 + hw * .34), life=(3.8, 5.4), even=True, drag=.8, rad=hw * .85, up=(.1, .45))
    area_clearof(B); f = k * AREA_EEE_NEND; B.draw(st.back, f, y1=FY); B.draw(st.dissipate, f, y0=FY)


def area_eee_draw(d, phase, f):
    from EEE import AMB as _amb, AREA_EEE_NEND
    from sim import SANDROCK as _sr
    if phase == 'cast': return area_cast(d, f, chips=_sr, w=7.5, e=area_gpt(AREA_HIT[d.name], 27), gold=_amb)
    st = Stage(); st.mark('caster_feet', FX, FY)
    if phase == 'burst': st.mark('release_point', *area_gpt(AREA_HIT[d.name], 27)); area_eee_ring(st, d, f) if f >= 4 else None; return st
    if phase == 'rubble': area_eee_ring(st, None, 99, cold=True); return st
    k = (f + 1) / AREA_EEE_NEND; area_eee_ring(st, None, 99, sink=clamp(k * 1.12) ** 1.3, cold=True); area_eee_sinkdust(st, k); return st


def area_eee_meta(d, phase):
    from EEE import AREA_EEE_NEND
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': 104, 'radius_y_px': round(104 * K)}
    ev = {'cast': [(1, 'anticipation'), (4, 'release')], 'burst': [(4, 'impact'), (4, 'first_contact'), (4, 'damage_pulse'), (6, 'damage_pulse'), (8, 'damage_pulse'), (9, 'damage_pulse'), (10, 'full_reach'), (13, 'plates_down')], 'rubble': [], 'end': [(AREA_EEE_NEND - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'rubble', 'rubble': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval}
    if phase in ('cast', 'burst'): m.update(kiana_animation='cast_area', start_together_with=['burst' if phase == 'cast' else 'cast'], note='cast and burst share one clock with her area animation: frame 4 (222 ms) is the frame in which her arm comes down and the burst hits the ground. The shock then runs out in four beats, 90 ms apart, like the game (radius 26, 52, 78, 104 at 222, 312, 402, 492 ms). The game hits after 210, 300, 390, 480 ms (mayhem_wave delay 0.21 s, interval 0.09 s): a delay of 0.22 s would meet the picture exactly')
    if phase != 'cast':
        S_, M_ = area_eee_rocks(); m.update(damage_radius_px=104, stage_radius_px=[26, 52, 78, 104], stage_frames_of_burst=[4, 5.8, 7.6, 9.4], monoliths_offset_from_feet=[[round(c - o) for c, o in zip(area_gpt(a, r), (FX, FY))] for a, r, h, *_ in M_ if h], blocks_offset_from_feet=[[round(c - o) for c, o in zip(area_gpt(a, r), (FX, FY))] for a, r, h, *_ in S_ + AREA_EEE_LOW if h])
    return m


def area_eee_timeline(d):
    from EEE import AREA_EEE_PH, AREA_EEE_NEND
    t0 = sum(AREA_EEE_PH['burst'][1]); t1 = t0 + 600
    return {'len': t1 + AREA_EEE_NEND * 50 + 250, 'moments': [100, 170, 230, 300, 390, 480, 560, 700, 1000, t0 + 300, t1 + 350], 'hero': [(0, 'cast_area'), (950, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 0}, {'part': 'rubble', 'at': t0, 'until': t1}, {'part': 'end', 'at': t1}]}
