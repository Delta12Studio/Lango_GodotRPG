"""FE - Fire rock. Tier 2 projectile, 210 px/s, up to 160 px. Stones run together in her hand, melt into one glowing, cracked rock and catch fire; she throws it; it skips once over the ground and flies on in a flat arc with a
torn, burning trail; it bursts white-hot into molten pieces and leaves a small glowing crater.
Parts: launch (from her hand to the flight path) > fly_start > fly (loop, the game moves it) > impact > residue (loop) > residue_end. Rock, shadow and trail are separate layers."""
from fire8 import *
from sim import Fluid, _rockplanes, rotm, segm, blob, blur, draw as steps_, cloud as cloud_, tidyq
import FFE as M                                                        # the approved magma kit: lava colours, torn cracks, billows, thrown stones
from FFE import LAVA, BAS6, STEAM, DUSTY, NV, Puffs, Debris, Rift, star, grow1, med, burst, flame, surge, torn, slug
from EEE import turn, _calm, _speck, _flight, Billow

ID, NAME, TIER = 'FE', 'Fire Rock', 2
N, NL, NS, NI, NR, NE_ = 12, 9, 6, 16, 16, 12                         # frames of fly, launch, fly_start, impact, residue, residue_end
SPEED, STEP, HO, U0 = 210., 10.5, 6, 40.                               # px/s, px per frame, frame of the handover (300 ms), px ahead of her feet at the handover
PH = {'launch': (NL, 50, False), 'fly_start': (NS, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'residue': (NR, 50, True), 'residue_end': (NE_, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
UMB = [hx(c) for c in ('#1d0f1a', '#37201f', '#573530', '#7d4c38', '#a87349', '#d3a56e')]      # burnt umber stone
SMK = [hx(c) for c in ('#1b1426', '#33293c', '#54454f', '#7c6a6b', '#a8948a')]                # smoke with light tops
FB = [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)]
SZ, Z0, HOP = 12.8, 11.0, 11.0                                         # size of the rock (about 28 px across), height of its middle when it touches the ground, height of the arc


# ------------------------------------------------------------------------------------------------ the rock
class Cinder:
    """a stone of a few big lumps in one depth buffer; molten seams run over it (fixed to the stone, so they turn with it) and glow in the gaps between the lumps"""
    def __init__(s, seed, lumps, cells=7):
        s.L = [(np.array(c, float), *_rockplanes(seed * 31 + i, n, 1.0, 1.0), r) for i, (c, r, n) in enumerate(lumps)]; s.V = [M._veinpts(seed * 17 + i, cells if i == 0 else 4) for i in range(len(lumps))]; s.seed = seed
    def draw(s, cv, x, y, size, R, heat=1.0, apart=0.0, which=None, cols=UMB, rim=NV, ground=None):
        I = range(len(s.L)) if which is None else which; m = int(size * (1.5 + apart * 1.3)) + 3; x, y = int(round(x)), int(round(y)); x0, y0 = x - m, y - m
        if x0 > W or y0 > H or x0 + 2 * m < 0 or y0 + 2 * m < 0 or size < 1.5: return None
        yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32); u, v = xx / size, yy / size; Z = np.full(u.shape, -9, np.float32); J = np.full(u.shape, -1, np.int32); F = J.copy(); t = np.zeros(u.shape, np.float32); g = np.full(u.shape, 9, np.float32)
        for i in I:
            c, Nn, D, rad = s.L[i]; rc = R @ c * (1 + 1.5 * apart) if which is None else np.zeros(3); n = Nn @ R.T; uu, vv = (u - rc[0]) / rad, (v - rc[1]) / rad; f = np.full(u.shape, 9, np.float32); b = -f; fi = np.zeros(u.shape, np.int32); ok = np.ones(u.shape, bool)
            for k in range(len(D)):
                h = D[k] - n[k][0] * uu - n[k][1] * vv
                if n[k][2] > 1e-3: z = h / n[k][2]; q = z < f; f[q] = z[q]; fi[q] = k
                elif n[k][2] < -1e-3: b = np.maximum(b, h / n[k][2])
                else: ok &= h >= 0
            z = f * rad + rc[2]; q = ok & (f > b) & (z > Z); Z[q] = z[q]; J[q] = i; F[q] = fi[q] + 64 * i; t[q] = (.36 + .62 * (n @ np.array([-.52, -.62, .59])))[fi[q]]
            Q = np.stack([uu[q], vv[q], f[q]], -1) @ R; Q /= np.linalg.norm(Q, axis=-1, keepdims=True) + 1e-6; d = np.sort(np.linalg.norm(Q[:, None] - s.V[i][None], axis=-1), -1); g[q] = (d[:, 1] - d[:, 0] + .04 * np.sin(Q[:, 0] * 8 + Q[:, 1] * 6 + i)) * rad * size * .9 - (1.15 if i == 0 else .70) * np.clip(.75 + .9 * np.sin(Q[:, 0] * 2.3 + s.seed + i) * np.sin(Q[:, 2] * 2.9 + 1.7 * i), 0, 1.5)      # px from the middle of a seam, minus its own width
        on = med(J >= 0) & (J >= 0)
        if ground is not None: on &= yy + y < ground
        if on.sum() < 4: return None
        nc = len(cols); q = np.clip(t * nc, 0, nc - 1).astype(np.uint8); q = cv2.medianBlur(q, 3) if size > 6 else q; inn = np.roll(np.roll(on, 1, 0), 1, 1); e = on & inn & (np.roll(np.roll(F, 1, 0), 1, 1) != F) & (q >= 2); q = np.where(_speck(e, 3), np.minimum(q + 1, nc - 1), q); lr = on & ~np.roll(np.roll(on, -1, 0), -1, 1); q = np.where(lr, np.maximum(q.astype(int) - 1, 0), q); q = _calm(q, on); C = np.array(cols, np.uint8)[q]
        gap = np.zeros(on.shape, bool)
        for a_, d_ in ((0, 1), (0, -1), (1, 1), (1, -1)): gap |= on & (np.roll(J, d_, a_) != J) & (np.roll(Z, d_, a_) > Z + .02) & np.roll(on, d_, a_)
        if heat > .08:
            w = min(1.0, size / 11) * (heat - 1); core = _speck(on & (g < w), 4); lip = on & grow1(core) & (g < w + .8); gp = _speck(gap & grow1(grow1(core)), 4); C[gap] = cols[0]; C[lip] = LAVA[0 if heat < .5 else 1]; C[gp] = LAVA[1 if heat < .45 else 2]
            C[core] = LAVA[1 if heat < .3 else 2 if heat < .55 else 3]; hot = (core & (g < w - .55)) | (gp & core)
            if heat > .55: C[hot] = LAVA[4 if heat < 1.0 else 5]
            if heat > 1.2: C[core] = LAVA[5]; C[core & (g < w - 1.0)] = LAVA[6]
        else: C[gap] = cols[0]
        if rim is not None: cv.put(grow1(on) & ~on, rim, x0, y0)
        M.paste(cv, on, C, x0, y0); return x0, y0, on


ROCK = Cinder(9, (((0, 0, 0), .92, 12), ((.46, -.30, .28), .52, 9), ((-.44, .36, .20), .50, 9), ((-.22, -.42, -.42), .50, 9), ((.30, .46, -.34), .46, 9)), 7)


# ------------------------------------------------------------------------------------------------ its way
SIZE = (3.8, 6.4, 8.8, 10.8, 12.0, 12.8)                              # it grows on her hand and on the first px of its flight
AT = (0, 0, 0, .15, .41, .70, 1.0)                                    # place on the way from the hand to the handover
BASE = rotm(.5, .35, .2)
LOOP = 100
FREE = {'S': 4.6, 'SE': 3.8, 'SW': 3.8, 'E': 2.9, 'W': 3.1}                                  # toward the viewer the trail begins when the rock has passed her body: nothing burns in front of her (all others: 2.2)


def hop(T): p = ((T - 6) % N) / N; return Z0 + HOP * 4 * p * (1 - p)     # T = loop time. It touches the ground at T = 6 (also at the handover, T = -6)
def angle(T): return 2 * math.pi * ((T - 6) % N) / N
def grip(d, i): sg = 1 if d.hand[0] >= FX else -1; r = SIZE[min(i, 5)]; hx_, hy = d.hand_at(i); return hx_ + (sg * 2 if d.name in 'NS' else d.dx * (r * .55 + 1.5)), hy + (-r * .55 if d.away else 1)      # the rock lies on her open palm


def where(d, t):
    """middle of the rock on the canvas of her feet, t frames after the start of the cast, and the ground point under it. From t = 60 on: the endless flight of the loop, T = t - LOOP"""
    if t > 60: u = U0 + STEP * (t - LOOP - 6); x, y = d.P(u); return x, y - hop(t - LOOP), x, y
    if t >= HO: u = U0 + STEP * (t - HO); x, y = d.P(u); return x, y - hop(t - 12), x, y
    i = int(t); a, b = AT[max(0, i)], AT[min(6, i + 1)]; s = lerp(a, b, t - i) if t > 2 else 0; hx_, hy = grip(d, min(i, 2)) if t <= 2 else grip(d, 2); x1, y1 = d.P(U0); gx, gy = hx_, FY + 13 * d.dy * K; x, y = lerp(hx_, x1, s), lerp(hy, y1 - Z0, s) - 4 * s * (1 - s) * (9 if abs(d.dy) < .9 else 6); return x, y, lerp(gx, x1, s), lerp(gy, y1, s)


# ------------------------------------------------------------------------------------------------ the burning trail
AGE = 8.4                                                              # frames that the fire behind the rock goes on burning
def path(d, t, amax, n, slip=.90, cut=0):
    """where the rock was: n points from now back to amax frames ago; the burning air is pulled along a little and rises"""
    A = np.linspace(cut, amax, n); P = np.array([where(d, t - a)[:2] for a in A]); q = P[0] * (1 - slip) + P * slip; q[:, 1] -= .55 * A ** 1.35; return A, q


def band(P, T, w, hot, cool, seed, beats=5, sway=3.0, tear=.40, side=0.0, lump=20.0):
    """a sheet of fire along the points P: broad behind the rock, it frays, thins out and cools. Its streaks stay where they are in the world and fit the loop"""
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; Ln = l[-1]
    if Ln < 5: return np.zeros((H, W), np.float32)
    m = int(Ln * 1.6) + 6; U = np.linspace(0, 1, m, dtype=np.float32); px, py = np.interp(U * Ln, l, P[:, 0]), np.interp(U * Ln, l, P[:, 1]); dx, dy = blur1(np.gradient(px)), blur1(np.gradient(py)); n_ = np.hypot(dx, dy) + 1e-6; nx, ny = (-dy / n_)[:, None], (dx / n_)[:, None]
    if abs(dx.mean()) > abs(dy.mean()) and ny.mean() > 0: nx, ny = -nx, -ny      # + = up on the screen
    k = (T % N) / N; V = (U * Ln / lump)[:, None]; U = U[:, None]; c = np.linspace(-1, 1, int(max(9, w * 2.3)), dtype=np.float32)[None]; n = wavp(seed, c * 1.1 + seed, V - k * beats, 32, beats); ww = w * np.clip(U / .10 + .62, 0, 1) * (1 - U) ** .50 * (1 + .34 * wavp(seed + 2, np.float32(.5), V * .8 - k * beats, 32, beats)); o = c * ww / 2 + (sway * wavp(seed + 1, np.float32(.5), V * .8 - k * beats, 32, beats) + side) * np.clip(U * 1.6, 0, 1)
    h = hot - (hot - cool) * U ** .80 - .80 * np.abs(c) ** 2.2 * (.55 + .45 * U) + tear * n * (.25 + U); return splat(px[:, None] + nx * o + .0043, py[:, None] + ny * o + .0043, np.clip(h, 0, 2))


def blur1(a): return np.convolve(np.pad(a, 4, mode='edge'), np.ones(9) / 9, 'valid')


def tongues(d, t, T, amax, rel=None, cut=0):
    """single flames that peel off the rock, stand still in the air, lick upwards and burn out"""
    L = []
    for i, a, l, r in cyc(T, N, 11, (4.2, 7.0), 31, rel):
        if a > (amax if rel is None or cut else amax - 1.9) or a < cut: continue      # none may hang alone beside her hand
        x, y, *_ = where(d, t - a * .92); k = a / l; v = r.uniform(-1, 1); e = math.sin(math.pi * min(1, .16 + k * .95)) ** .7; b = math.atan2(-d.dy * K * .8 - 1.0, -d.dx * .95); L.append((x + d.ax * v * 9, y + d.ay * v * 9 - abs(v) * 2 - .9 * a, b + r.uniform(-.35, .35), r.uniform(16, 27) * e, r.uniform(7, 11) * e * (1 - .35 * k), r.uniform(-.8, .8), i * 1.7, 1.72 - .95 * k, clamp(k * 1.5 - .62), .10))
    return licks8(T % N, N, L, 17, .36, .30, .55) if L else np.zeros((H, W), np.float32)


def face(d, G, o=(0, 0), body=False):
    """no fire in front of her face, and toward the viewer none in front of her chest"""
    if d.away: return G
    sg = 1 if d.hand[0] >= FX else -1; q = np.hypot((_gx - FX - o[0] - sg * 2) / (12 if d.near else 13), (_gy - FY - o[1] + (33 if d.near else 38)) / (15 if d.near else 11)); G = G - 2.2 * np.clip((1.25 - q) / .45, 0, 1)
    return G - 2.2 * np.clip((1.2 - np.hypot((_gx - FX - o[0]) / 13, (_gy - FY - o[1] + 14) / 19)) / .25, 0, 1) if body and d.near else G


def blaze(st, d, t, T, o=(0, 0), lay=None, amax=AGE, size=SZ, rel=None, k=1.0, cut=0):
    """the whole trail. o = shift from the canvas of her feet to the canvas of this part. cut = frames since the rock has burst: nothing younger than that"""
    lay = lay or st.trail; amax = min(AGE, amax); x, y, *_ = where(d, t); n = 26
    G = np.zeros((H, W), np.float32)
    if amax - cut > .4:
        A, P = path(d, t, amax, n, cut=cut); s = size / SZ * (1 - .07 * cut); k *= 1 - .9 * (cut / AGE) ** .8; G = np.maximum.reduce([band(P, T, 27 * s, 1.9 * k, .12, 5, tear=.52), band(P[:max(4, int(n * .74))], T, 13 * s, 1.5 * k, .30, 12, side=9 * s, sway=4), band(P[:max(4, int(n * .62))], T, 12 * s, 1.45 * k, .30, 17, side=-8 * s, sway=3), tongues(d, t, T, amax, rel, cut)])
    if not cut: q = np.hypot(_gx - x, _gy - y); an = np.arctan2(_gy - y, _gx - x); w = wavp(41, an * 10 / (2 * math.pi), np.float32((T % N) / N * 3), 10, 3); fwd = ((_gx - x) * d.dx + (_gy - y) * d.dy) / (q + 1); G = np.maximum(G, np.clip(1.45 * k - np.abs(q - size * .98) / np.clip(2.4 + 1.9 * w - 1.6 * fwd, .9, 7), 0, 2) * (q > size * .5))      # fire clings to the stone all round, thin in front, thick behind
    S = np.zeros((H, W), np.float32)
    for i, a, l, r in cyc(T, N, 12, (4.4, 6.4), 21, rel):               # smoke where the fire dies: billows in three sizes, red inside at first, then black, torn at the end
        a_ = a + 3.8
        lim = 5.8 if d.name == 'N' else 7.2; top = lim if rel is None or cut else min(lim, amax - 1.8); e = clamp((top - a_) / 1.5)      # it ends before it could reach her hand or her head
        if e <= .1 or a < cut - 3: continue
        X, Y, *_ = where(d, t - a_ * .90)
        if rel is not None and (math.hypot((X - FX) / 31, (Y - FY + 38) / 24) < 1 or d.near and math.hypot((X - FX) / 24, (Y - FY + 12) / 34) < 1): continue      # no smoke at her face
        v = r.uniform(-1, 1); u = a / l; S += blob(X + o[0] + d.ax * v * 7, Y + o[1] + d.ay * v * 7 - 4 - 1.7 * a, ((11, 7.5, 9)[i % 3] + 2 * u) * min(1, .55 + u), ((9, 6.5, 7.5)[i % 3] + 2 * u) * min(1, .55 + u), 1.0) * (1.1 if u < .45 else 1.1 * (1 - u) / .55) * e
    sh = lambda F: np.roll(np.roll(F, int(round(o[1])), 0), int(round(o[0])), 1) if o != (0, 0) else F
    if S.any(): cloud_(lay, torn(np.clip(S, 0, 1.15), (T % N) / N), SMK, cut=.27, speck=12, soft=.8)
    G = sh(G) if rel is None or cut else face(d, sh(G), o, True); burn(lay, G, FB, speck=9); E = []
    for i, a, l, r in cyc(T, N, 12, (4, 8), 33, rel):                  # sparks
        if a > amax or a < cut: continue
        X, Y, *_ = where(d, t - a * .8); q = r.choice((-1, 1)); v = r.uniform(.8, 2.4); E.append((X + o[0] + d.ax * q * (7 + v * a), Y + o[1] + d.ay * q * (7 + v * a) - r.uniform(.8, 2.0) * a, -d.dx * 5, -d.dy * 5 - 1.5, a / l, 2 if i % 2 else 1))
    embers(lay, E)


@lru_cache(None)
def _skip(dn): g = math.atan2(DIRS[dn][1] / K, DIRS[dn][0]); return Billow(41).add(0, 5, FX, FY + 1, ang=(g + 1.9, g + 4.4), speed=(3.5, 6.5), size=(5.5, 8), life=(6, 8), even=True, drag=.74, rad=5, up=(.2, .7)).add(0, 4, FX, FY + 1, ang=(g - 1.7, g + 1.7), speed=(3, 5), size=(4, 6), life=(4.5, 6.5), even=True, drag=.72, rad=6, up=(.2, .6))


def skip(st, d, T, rel=None):
    """where it touches the ground: a low spray of sand and sparks, left behind on the spot"""
    a = (T - 6) % N
    if rel is not None and T - a < rel + (d.name == 'N'): return      # (north: the first touch lies hidden behind her head)
    if a < (6 if d.name == 'N' else 8):
        r = np.random.default_rng(8); x0, y0 = d.P(-STEP * a); tmp = Lay(); _skip(d.name).draw(tmp, a + .5); tmp.a = np.roll(np.roll(tmp.a, round(y0 - FY), 0), round(x0 - FX), 1); m = tmp.on(); st.trail.a[m] = tmp.a[m]
        if a < 5: embers(st.trail, [(x0 + math.cos(q) * v * a, y0 + math.sin(q) * v * a * K - (4.2 * a - .75 * a * a), math.cos(q) * v, -3, a / 5.5, 2 if i % 2 else 1) for i, (q, v) in enumerate((r.uniform(0, 6.28), r.uniform(3, 7)) for _ in range(9))])


def shadow(st, x, y, z, s=1.0): k = s * (1 - .30 * clamp((z - Z0) / 22)); st.shade(x, y + 1, SZ * 1.15 * k, SZ * .62 * k, .30); st.shade(x, y + 1, SZ * .85 * k, SZ * .45 * k, .50)


def glow(st, x, y, T, k=1.0): b = 1 + .10 * math.sin(2 * math.pi * (T % N) * 3 / N); st.pool(x, y, 46, (255, 104, 30), .27 * k * b); st.pool(x, y, 25, (255, 150, 60), .18 * k * b)


def fly(st, d, T, rel=None):
    """the rock on its way. The canvas hangs on its ground point"""
    t = T % N + LOOP if rel is None else T + 12; X, Y, gx, gy = where(d, t); o = (FX - gx, FY - gy); z = gy - Y; st.mark('projectile_ground', FX, FY); st.mark('shadow_center', FX, FY); st.mark('projectile_center', FX, FY - z)
    glow(st, FX, FY, T); x, y = d.P(-26); st.pool(x, y, 34, (255, 96, 28), .16); shadow(st, FX, FY, z); skip(st, d, T, rel=rel); blaze(st, d, t, T, o, amax=AGE if rel is None else t - FREE.get(d.name, 2.2), rel=None if rel is None else -9.5)
    ROCK.draw(st.projectile, FX, FY - z, SZ, d.spin(angle(T)) @ BASE, 1.05)
    if d.away: licking(st.projectile, d, T, FX, FY - z, SZ)
    return st


def licking(lay, d, T, x, y, s, k=1.0):
    """a few flames lick over the stone itself"""
    L = []
    for i, a, l, r in cyc(T, N, 5, (3.5, 5), 57):
        u = a / l; q = (-.85, .55, -.35, .95, .1)[i]; e = math.sin(math.pi * u) ** .7; L.append((x - d.dx * s * (.80 + .25 * u) + d.ax * q * s, y - d.dy * s * (.75 + .2 * u) + d.ay * q * s + s * (.30 - .5 * u) * (d.dy > -.5), math.atan2(-d.dy * .5 - 1, -d.dx * 1.1) + r.uniform(-.3, .3), s * 1.0 * e * k, s * .42 * e * k, r.uniform(-.7, .7), i * 2.1, 1.5, 0, .10))
    burn(lay, licks8(T % N, N, L, 23, .30, .35, .5), [FIRE[i] for i in (3, 3, 4, 4, 5, 6, 7, 8)], speck=6)


# ------------------------------------------------------------------------------------------------ the launch: out of her one hand
def launch(st, d, f):
    sg = 1 if d.hand[0] >= FX else -1; hx_, hy = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); away = d.away; cast = st.cast_back if away else st.cast; proj = st.cast_back if away else st.projectile; r = np.random.default_rng(4); T = f - 12
    if f < HO:
        x, y, gx, gy = where(d, f); s = SIZE[f]; st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy)
    if f < 3:                                                          # embers and crumbs of stone run into the hand
        for i in range(20):
            a, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(15, 29), -1.8 + 4.0 * i / 20; q = (f - b) / 2.4
            if not 0 <= q < 1 or math.cos(a) * sg < -.45: continue
            p = lambda q: (x + math.cos(a + 1.3 * q) * (r0 * (1 - q) + s * .6), y + math.sin(a + 1.3 * q) * (r0 * (1 - q) + s * .6) * .85); cast.line([p(max(0, q - z)) for z in (.24, .12, 0)], FIRE[3 if q < .35 else 5 if q < .75 else 7], 1); cast.px(*p(q), FIRE[5 if q < .5 else 7] if i % 3 else UMB[4], 2 if i % 2 else 1)
    k = (.45, .75, 1.0, .85, .62, .42, .28, .15, 0)[f]; st.pool(hx_ + sg * 3, hy, 12 + 16 * k, (255, 130, 40), .48 * k)
    if f < HO:
        if f >= 2: shadow(st, gx, gy, gy - y, s / SZ * (.8 if f == 2 else 1)); glow(st, gx, gy, T, .35 + .16 * (f - 2))
        if f >= 2: blaze(st, d, f, T, (0, 0), st.back if away else st.trail, amax=max(.0, f - FREE.get(d.name, 2.15)), size=s, rel=-9.5)
        else:
            L = s * 2.6; G = licks8(f, 8, [(x - s * .6, y + s * .5, -2.0, L * .7, s * .9, .5, 0, 1.5, 0, .10), (x + s * .6, y + s * .5, -1.15, L * .8, s * .9, -.5, 2, 1.5, 0, .10), (x, y + s * .5, -1.57 + .2 * d.dx, L, s * 1.2, .1, 4, 1.7, 0, .10)], 7, .34, .25, .6); burn(st.back if away else st.trail, np.maximum(G, 1.5 * blob(x, y, s * 1.5, s * 1.5, .6)), FB, speck=6)
        ROCK.draw(proj, x, y, s, (d.spin(angle(T)) if f >= 2 else d.spin(angle(-10) - .5 * (2 - f))) @ BASE, (1.5, 1.35, 1.25, 1.15, 1.1, 1.05)[f], apart=(.85, .30, 0, 0, 0, 0)[f])
        if f >= 2 and away: licking(proj, d, T, x, y, s)
    if 2 <= f < 8:                                                     # the hand that threw it burns on for a moment
        h = (.95, .90, .78, .62, .46, .28)[f - 2]; X, Y = d.hand; out_ = sg if d.near else 0; X += 2 * out_; b = math.atan2(-d.dy * .3 - 1, -d.dx * .25 + .55 * out_); G = licks8(f, 8, [(X - 2.5, Y + 3, b - .5, 12 * h, 5.5 * h, .5, 0, 1.6, 0, .1), (X + 2.5, Y + 3, b + .5, 11 * h, 5.5 * h, -.5, 2, 1.6, 0, .1), (X, Y + 3, b, 16 * h, 6.5 * h, .1, 4, 1.8, 0, .1)], 3, .34, .25, .5); G = np.maximum(G, 1.7 * blob(X, Y + 1, 3.4 * h, 3.0 * h)); G = G * ((_gx - FX) * sg > 6) if d.near else face(d, G); burn(cast, G * ~(grow1(proj.on()) if f < HO else np.zeros((H, W), bool)), FB, speck=5)
    return st


# ------------------------------------------------------------------------------------------------ the crater
RC = 16.5                                                              # radius of the hole, px on the ground
CLODS = ((-2.75, 4.8), (-2.2, 2.7), (-1.15, 4.2), (-.25, 3.0), (.35, 5.2), (1.35, 2.6), (2.45, 3.8))      # broken stone on the rim: (angle, size)
FIRES = ((-15, -6, 21, 0),)                                           # one small fire on the rim; a second one burns on the biggest piece


@lru_cache(None)
def _rift(dn):
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); return Rift(star(11, FX, FY, [(g + b, l) for b, l in ((.12, 58), (.75, 40), (-.62, 50), (1.6, 30), (-1.5, 36), (2.5, 27), (-2.6, 31))], 3.4, .9))


def pit(st, d, T, heat=.62, g=1.0, open_=1.0, fire=1.0, rel=None, stop=None, clods=1.0):
    """the small crater: a melt that goes on moving in a burst rim, cracks with running light, two small fires"""
    b = math.sin(2 * math.pi * (T % NR) / NR); w = (T % NR) / NR; G = st.ground; R_ = _rift(d.name); st.mark('impact_center', FX, FY)
    if heat > .08: st.pool(FX, FY, 44, (255, 96, 26), (.30 + .05 * b) * min(1, heat * 1.5)); st.pool(FX, FY, 22, (255, 150, 56), (.16 + .04 * b) * min(1, heat * 1.5))
    M.stain(st, 30 * min(1, g), .46 * min(1, open_ * 1.3)); R_.draw(G, 66, open_, (heat + .05) + .20 * np.sin(2 * math.pi * w * 2 - R_.S / 8))
    if g <= .1: return
    rho, th = polar(FX, FY, K); n = .10 * np.sin(2 * th + .7) + .08 * np.sin(3 * th + 2.1) + .05 * np.sin(7 * th + 1); r_ = RC * g * (1 + n); u = rho / r_; inn = u < 1; G.put(u < 1 + 3.4 / (RC * g), BAS6[0]); rim = (u < 1 + 2.4 / (RC * g)) & ~inn; G.put(rim, UMB[1]); G.put(rim & (YY < FY - 1 + (XX - FX) * .5), UMB[2]); X, Y = (XX - FX + 2.2 * wavp(73, YY / 5, XX / 7)) / 11, (YY - FY) / 6.2
    hk = min(1, heat * 2.2 + .05); h = 1.30 * heat + hk * .20 * wavp(71, X * 1.3 + 4, Y * 1.1 - w * 2, 32, 2) + hk * .20 * wavp(72, X * 2.1 + 3, Y * 1.7 + w * 2, 32, 2) + hk * .34 * np.clip(1 - np.hypot(XX - FX + 5, (YY - FY - 1) / K) / 11, 0, 1) - .50 * np.clip(u, 0, 1) ** 3; G.put(inn, BAS6[1])
    for lv, c in ((.22, LAVA[0]), (.34, LAVA[1]), (.50, LAVA[2]), (.68, LAVA[3]), (.88, LAVA[4]), (1.12, LAVA[5])): G.put(med(inn & (h > lv)), c)
    wall = inn & ~np.roll(inn, 2, 0); G.put(wall, LAVA[0] if heat > .3 else BAS6[0])
    for i, (a, s) in sorted(enumerate(CLODS), key=lambda q: math.sin(q[1][0])):
        s = s * clods * min(1, g * 1.1)
        if s > 1.6: x, y = ground(FX, FY, RC * g * 1.14 + 1.5, a); CHIP.draw(st.residue if math.sin(a) < .35 else st.debris, x, y - s * .45, s, rotm(i * 1.3, i * .9, i * .5), .55 * heat, which=[i % 6])
    M.hush(st)
    if fire > .1:
        for x, y, L, i in FIRES:
            h = tuft(T % NR, NR, FX + x, FY + y, L * fire * (1 + .10 * math.sin(2 * math.pi * w * 2 + i)), i, 1.6)
            if h is not None: burn(st.residue if y < 0 else st.debris, h, FB, speck=6)
        E = []
        for i, a, l, r in cyc(T, NR, 8, (7, 11), 15, rel, stop): q, e = r.uniform(0, 6.28), RC * math.sqrt(r.random()); x, y = ground(FX, FY, e, q); v = r.uniform(1.8, 3.2); E.append((x + 2.2 * math.sin(a * .7 + i), y - v * a, 0, -v * .9, a / l, 2 if i % 3 == 0 else 1))
        embers(st.debris, E)


CHIP = Cinder(23, tuple(((0, 0, 0), 1.0, n) for n in (10, 9, 11, 8, 10, 9, 11, 10)), 7)
REST = ((54, -10, 8.4, 9.0), (36, 33, 7.0, 12.0), (30, -42, 6.2, 10.5), (74, 16, 5.6, 7.0), (-27, 27, 5.0, 8.5), (64, 44, 4.0, 11.0), (-18, -38, 3.6, 12.5), (82, -24, 3.4, 8.0))      # where the molten pieces come to rest: px along the way, px aside, size, upward speed
GOBS = ((.15, 66, 30, 4.6, .6, 7.5), (-.75, 52, 38, 5.2, .9, 8.2), (.85, 46, 33, 4.2, 1.1, 7.4), (-1.75, 36, 40, 4.4, .8, 8.0), (1.95, 34, 30, 3.8, 1.4, 7.0), (-.25, 88, 24, 3.8, 1.2, 7.8), (2.9, 30, 36, 3.6, 1.0, 7.6))      # drops of lava: (way, distance, height, width, start, time of flight)
JET = ((.05, .20, 88, 19, .14), (.50, .50, 64, 15, -.20), (-.48, .42, 76, 18, .18), (1.05, .80, 50, 14, .22), (-1.10, .90, 58, 16, -.25), (.15, .95, 66, 20, .12), (-.4, 1.42, 72, 21, -.16), (2.0, .75, 40, 13, .22), (-2.2, .65, 44, 14, -.22), (2.9, 1.0, 46, 15, .2))      # tongues of the burst: (way, steepness, length, width at the root, bend)


@lru_cache(None)
def _pieces(dn): return [(u, v, s, _flight(math.hypot(u, v), 9, vz, 2.5), i) for i, (u, v, s, vz) in enumerate(REST)]


def inside(st, m, part=.22):
    """True while the shape m (a mask) still lies over the ball of fire: then it is drawn behind it. Two dark drops in front of a bright ball look like eyes"""
    n = m.sum(); return n > 0 and (m & (st.impact.a[..., 3] > 0)).sum() > part * n


def pieces(st, d, age, heat, sink=0.0, T=0, fire=0.0, stay=0.0):
    """the rock itself, broken: every piece flies on, bounces twice, rolls out and lies there glowing"""
    items = []
    for u, v, s, (at, t1, V), i in _pieces(d.name):
        D = math.hypot(u, v); w, z = at(max(0, age - .15 * (i % 3))); k = min(1, lerp((17, 20, 15, 22)[i % 4] / D, 1, w / D)); x, y = d.P(u * k, v * k); items.append((y, x, z, s * (1 - sink * (.75 + .5 * ((i * 3) % 5) / 5)), i, min(age, t1) * min(.75, V / s * .55) + max(0, w - at(t1)[0]) / s * .7 * (age > t1), d.dx * u + d.ax * v, d.dy * u + d.ay * v, age < t1 * 1.6))
    for y, x, z, s, i, a, vx, vy, flying in sorted(items, key=lambda q: q[0]):
        if s < 1.6: continue
        q = 1 - min(.5, z / 90); st.shade(x + s * .35, y + s * .15, s * 1.15 * q, s * .56 * q); up = st.back if y < FY - 2 or (age < 9 and inside(st, np.hypot(XX - x, YY - (y - z - s * .55)) < s)) else st.debris
        hb = heat * (1.05 - .05 * (i % 4)); L = s * 2.5 * fire
        if i == 0 and stay > .15 and not flying:
            h_ = tuft(T % NR, NR, x, y - s * .75, 15 * stay, 3, 1.5)
            if h_ is not None: burn(up, h_, FB, speck=6)
        if i in (0, 1, 2, 3) and L > 5:
            ba = math.atan2(-vy * .6 - abs(vx) * .3 - (0 if flying else 30), -vx * (1 if flying else .1)); burn(up, licks8(T % NR, NR, [(x - 1, y - z - s * .5, ba - .3, L * .8, s * .9, .5, i, 1.5, 0, .1), (x + 1, y - z - s * .5, ba + .25, L, s * 1.1, -.4, i + 2, 1.7, 0, .1)], 40 + i, .32, .25, .6), FB, speck=6)
        CHIP.draw(up, x, y - z - s * .55, s, turn(vx, vy + 1e-3, a, rotm(i * 1.1, i * .7, i)), hb, which=[i])


@lru_cache(None)
def _blast(dn):
    """the fire of the burst, simulated once per direction"""
    d = Dir(dn); F = Fluid(5, rise=.24, cool=.84, burn=.018, curl=.6, drag=.95, turb=1.15, fade=.93, press=.8, weight=-.10); P, DB, DF = Puffs(), Puffs(), Puffs(); out = []; X, Y = FX, FY - 8; tg = []
    for b, e, L, w, bend in JET:
        x, y = d.P(math.cos(e) * math.cos(b) * L, math.cos(e) * math.sin(b) * L, math.sin(e) * L); l = math.hypot(x - FX, y - FY); tg.append((math.atan2(y - FY, x - FX), max(44 + 6 * (len(tg) % 4), l), w, bend))
    for _ in range(40):                                                # the tongues push each other apart: no two run side by side
        tg.sort()
        for i in range(len(tg)):
            j = (i + 1) % len(tg); gap = (tg[j][0] - tg[i][0]) % (2 * math.pi)
            if gap < .46: tg[i] = (tg[i][0] - .03, *tg[i][1:]); tg[j] = (tg[j][0] + .03, *tg[j][1:])
    g0 = math.atan2(d.dy * .8 - .42, d.dx); near = lambda q: abs((q - g0 + math.pi) % (2 * math.pi) - math.pi); order = sorted(range(len(tg)), key=lambda i: near(tg[i][0])); rank = {j: i for i, j in enumerate(order)}
    tg = [(a + .16 * math.sin(3.1 * i + g0), lerp(l, 72, .55) * (1.16, .74, 1.0, .60, .92, .56, .82, .50, .72, .56)[rank[i]], w * (1.40, .95, 1.3, .8, 1.2, .8, 1.15, .75, 1.0, .8)[rank[i]], b) for i, (a, l, w, b) in enumerate(tg)]
    sq = 1 if abs(d.dy) < .1 else .78 if abs(d.dy) < .9 else .62
    for i, (u, v, z, r1, vz, b0, life, hot) in enumerate(((4, 2, 10, 22, 1.5, 1.6, 7.6, 2.0), (20, -13, 11, 18, 1.3, 2, 8.0, 1.8), (13, 17, 16, 14, 2.2, 2, 8.4, 1.85), (-12, -9, 8, 14, 1.4, 2, 7, 1.7), (33, 2, 10, 14, .9, 2.6, 7.5, 1.7), (6, -5, 28, 15, 2.6, 2.6, 8.4, 1.85), (2, 3, 4, 15, .5, 2, 7.5, 1.6), (25, 15, 9, 13, 1.2, 3, 6.5, 1.6), (12, 5, 3, 15, .9, 2.4, 7.6, 1.6))):      # one leaning ball of fire that rolls on in the direction of the throw
        u *= sq
        x, y = d.P(u, v, z); q = d.P(u * .10, v * .10); P.add(b0, x, y, q[0] - FX, q[1] - FY - vz, r1 * .45, r1, 2.2, life, hot, .235, .86, .16, z=z * .4 + d.dy * u * .3 + (12 if hot < .5 else 0), seed=i * 7 + 2 + ord(dn[0]), tear=.46 if hot > .5 else .30)
    surge(DB, DF, 1, FX, FY + 1, RC, 6.4, 6.2, 24, 9, seed=3); dd = np.hypot(XX - X, (YY - Y) / .85) + 1; ux, uy = (XX - X) / dd, (YY - Y) / dd
    for f in range(NI):
        if f < 3:
            u = (.34, .95, 1.08)[f]; m = blob(X, Y, (15, 31, 30)[f], (12, 25, 24)[f], .55) * 1.1
            for a, l, w, b in tg:                                      # broad at the root, a long thin tip, bent like a claw
                px, py = X - math.cos(a) * 4, Y - math.sin(a) * 4; l *= u; w *= (.75, 1, .92)[f]; n = 9
                for i in range(n): e = i / n; a_ = a + b * e * 1.6; qx, qy = px + math.cos(a_) * l / n, py + math.sin(a_) * l / n; m = np.maximum(m, segm(px, py, qx, qy, w * .62 * (1 - e) ** 1.2 + .25, w * .62 * (1 - e - 1 / n) ** 1.2 + .05) * (1.08 - .74 * e)); px, py = qx, qy
            F.emit(m, heat=(1.9, 1.85, 1.45)[f], mix=0, rough=0); v = (6, 9, 4)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v + d.dx * 2, uy * v - 2 + d.dy * 1.4, .8)
        if f >= 3: F.cool = .70 if f < 6 else .56
        F.step()
        if f < 3: F.heat = np.maximum(F.heat, (1.7, 1.75, 1.5)[f] * blob(X, Y, (13, 27, 26)[f], (11, 21, 20)[f], .25))
        if f >= 3: F.heat *= np.clip(1.75 - np.hypot(_gx - X, _gy - Y) / (62 - 7 * (f - 3) if f < 9 else 20), 0, 1)      # the long tips go out first
        out.append(F.heat.copy())
    return out, P, DB, DF


def lava(st, d, f):
    """thick drops of the melt leave the burst on arcs, stretch, fall and splash"""
    g = math.atan2(d.dy / K, d.dx)
    F_, B_ = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for front in (False, True):
        for i, (b, w_, hi, w, b0, dur) in enumerate(GOBS):
            a = g + b
            if (math.sin(a) > .1) != front: continue
            x0, y0 = ground(FX, FY, 9, a); x1, y1 = ground(FX, FY, w_, a) if abs(d.dy) < .1 else d.P(w_ * math.cos(b), w_ * math.sin(b)); t = (f - b0) / dur
            if t <= .30: continue
            F = np.zeros((H, W), np.float32)
            if t < 1.22: slug(F, (x0, y0 - 6), ((x0 + x1) / 2, (y0 + y1) / 2 - 2 * hi), (x1, y1), clamp(t * 1.10 - .22 + .10 * t), clamp(t), w * (1 - .25 * t), ph=i * 1.9)
            L = F_ if front and not inside(st, F > .04) else B_; np.maximum(L, F, out=L)
            if t >= 1:
                k = (f - b0 - dur) / (NI - 1.2 - b0 - dur); s = w * 1.3 * max(0, 1 - .8 * k) * (k < 1) + .01; G = st.ground; rho, th = polar(x1, y1, K); q = rho / (s * (1 + .20 * np.sin(2 * th + i) + .10 * np.sin(3 * th + 2 * i)))
                if k < 1 and s > 1: G.put((q < 1.35) & (rho < s + 2.2), LAVA[0]); G.put(q < 1, LAVA[1 + (k < .6)]); (k < .6) and G.disc(x1 - .5, y1, s * .55, s * .55 * K, LAVA[4 if k < .3 else 3])
    for F, lay in ((B_, st.back), (F_, st.debris)):
        if F.any(): steps_(lay, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2], LAVA[3], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=8)


FUME = ((10, -4, 22, 17, 2.4, 3.2, 11.0), (24, 5, 17, 14, 1.9, 4.0, 9.0), (-3, 8, 19, 13, 2.2, 3.6, 8.4), (15, -13, 31, 12, 2.6, 4.4, 10.4), (33, -7, 13, 10, 1.4, 4.6, 7.2), (4, 1, 40, 11, 2.8, 5.0, 9.8))      # smoke of the burst: px along the way, px aside, height, size, upward speed, start, life


def fume(lay, d, f):
    """one leaning bank of smoke rises behind the fire ball, drifts on in the direction of the throw, thins out from the edges and breaks into islands"""
    S = np.zeros((H, W), np.float32); sq = 1 if abs(d.dy) < .1 else .8 if abs(d.dy) < .9 else .62
    for i, (u, v, z, r, vz, b, l) in enumerate(FUME):
        a = f - b; k = a / l
        if not 0 <= k < 1: continue
        e = 1 - .88 ** a; x, y = d.P((u + 13 * e) * sq, v * (1 + .5 * e), z + vz * a * .9); q = r * (.55 + .45 * min(1, k * 3)) * (1 - .62 * clamp((k - .45) / .55)); S += blob(x, y, q * 1.12, q * .92, 1.0) * (1.15 - .55 * clamp((k - .5) / .5))
    if S.any(): cloud_(lay, torn(np.clip(S, 0, 1.25), f * .07), SMK if f < 10 else [SMK[1], SMK[2], SMK[3], SMK[4], SMK[4]], cut=.30 + .03 * max(0, f - 8), speck=45, soft=1.1)


def impact(st, d, f):
    heat, P, DB, DF = _blast(d.name); T = f - NI; w = (1.0, 1.0, .90, .78, .66, .55, .45, .36, .28, .21, .15, .10, .06, .03, 0, 0)[f]; st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY)
    if w: st.pool(FX + d.dx * 10, FY + d.dy * 10, 46 + 48 * w ** .6, (255, 120, 36), .56 * w); st.pool(FX, FY, 26 + 34 * w, (255, 176, 80), .44 * w)
    pit(st, d, T, lerp(1.25, .62, clamp((f - 2) / 11)), back(clamp((f + .6) / 3), 1.3), clamp((f + 1.2) / 3.5), clamp((f - 7) / 7), rel=-9, clods=clamp((f - 1) / 2.5)); DB.draw(st.back, f, fire=[], smoke=DUSTY, rim=None)
    if f < 7: x, y = d.P(U0 + STEP * 11); blaze(st, d, 17 + f, 5 + f, (FX - x, FY - y), rel=-99, cut=f) if f else blaze(st, d, 17, 5, (FX - x, FY - y))      # what is left of the trail hangs in the air, reddens and tears
    fume(st.impact, d, f); flame(st.impact, heat[f], f); P.draw(st.impact, f, smoke=SMK, rim=LAVA[0] if f < 8 else SMK[0]) if f else ROCK.draw(st.impact, FX, FY - Z0 - 1, SZ * 1.06, d.spin(angle(5.4)) @ BASE, 2.1); lava(st, d, f)
    if f > 2: pieces(st, d, f - 1.6, lerp(1.25, .52, clamp((f - 2) / 12)), T=T, fire=clamp(1.15 - f / 11) if f < NI - 2 else 0, stay=clamp((f - 10) / 5))
    DF.draw(st.dissipate, f, fire=[], smoke=DUSTY, rim=None); r = np.random.default_rng(6); E = []
    for i in range(26):                                                # sparks
        b, e = r.uniform(-1.6, 1.6) if i % 4 else r.uniform(1.6, 4.6), r.uniform(.2, 1.4); v, b0, l = r.uniform(7, 14), r.uniform(.6, 2), r.uniform(5, 11); t = f - b0
        if 0 <= t < l:
            q = (1 - .86 ** t) / .14; m = lambda q, t: d.P(math.cos(e) * math.cos(b) * (27 + v * q), math.cos(e) * math.sin(b) * (27 + v * q), 8 + math.sin(e) * v * q - .30 * t * t); x, y = m(q, t); x2, y2 = m(q + .86 ** t, t + 1); E.append((x, y, x2 - x, y2 - y, t / l, 2 if i % 3 else 1))
    embers(st.debris, E); return st


def residue(st, d, T): pit(st, d, T, rel=None); pieces(st, d, 60, .52, T=T, stay=1); return st


def cold(st, d, f):
    """the melt goes dark from the rim inwards, the pieces crumble into the ground, a last wisp of steam, the cracks close"""
    k = (f + 1) / NE_; pit(st, d, f, max(0, .62 - .95 * k), 1 - .12 * clamp((k - .5) * 2), 1 - .75 * clamp((k - .25) / .7), clamp(1 - k * 2.4), stop=1, clods=clamp(1.3 - 1.3 * clamp((k - .30) / .55))); pieces(st, d, 60, max(0, .52 - 1.1 * k), sink=clamp((k - .30) / .55), T=f, stay=clamp(1 - k * 2.4))
    if 1 <= f < 11:
        for i, (ox, oy, b, h, sw) in enumerate(((-6, 1, 1.0, 34, 1), (7, -2, 2.4, 42, -1), (1, 4, 4.0, 30, 1))):      # thin pale wisps that curl up out of the crust
            t = (f - b) / 6.4
            if not 0 < t < 1: continue
            hi, lo = 1 - (1 - t) ** 1.7, clamp((t - .42) / .58) ** 1.3; m = np.zeros((H, W), bool); m2 = m.copy()
            for j in range(61):
                q = j / 60
                if not lo <= q <= hi: continue
                u = clamp((q - lo) / max(.05, hi - lo)); x = FX + ox + sw * (1 + 5.5 * q ** .8) * math.sin(q * 8.5 - t * 3.4 + i); y = FY + oy - 3 - h * q; w = (.7 + 1.5 * math.sin(math.pi * u) ** .9 * (.55 + .45 * math.sin(q * 15 + i * 2))) * (1 - .40 * t); e = np.hypot(_gx - x, (_gy - y) * .8); m |= e < w; m2 |= np.hypot(_gx - x + .9, (_gy - y) * .8 + .5) < w - .95
            c = STEAM[0 if t > .72 else 1]; st.dissipate.put(m, c); st.dissipate.put(m & m2, STEAM[1 if t > .72 else 2])
    g = clamp((k - .62) / .38)
    if g > 0: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - g)).astype(np.uint8)
    return st


# ------------------------------------------------------------------------------------------------ frames
def forward(d, phase, f):
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly_start': return fly(st, d, f - NS, rel=-6)
    if phase == 'fly': return fly(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    if phase == 'residue': return residue(st, d, f)
    return cold(st, d, f)


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area_draw(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    up = {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'impact', 'debris', 'dissipate')}; hit = {'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 13}
    ev = {'launch': [(0, 'anticipation'), (2, 'release'), (HO, 'handover', {'starts_part': 'fly_start'}), (NL - 1, 'hand_clear')], 'fly_start': [(0, 'ground_hit')], 'fly': [(6, 'ground_hit')], 'impact': [(0, 'impact'), (13, 'pieces_at_rest')], 'residue': [], 'residue_end': [(NE_ - 1, 'ground_clear')]}[phase]
    nxt = {'launch': 'fly_start', 'fly_start': 'fly', 'fly': 'impact', 'impact': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': up}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=U0, handover_ms=HO * 50, note='at handover_ms the game starts fly_start handover_px ahead of her feet and moves it at 210 px/s; launch plays on to its end (only the fire on her hand)')
    if phase in ('fly_start', 'fly'): m.update(collision=hit, speed_px_per_s=SPEED, px_per_frame=STEP, range_px=160, px_per_full_turn=STEP * N, height_px_per_frame=[round(hop(f - (NS if phase == 'fly_start' else 0)), 1) for f in range(PH[phase][0])], note='fire and dust hang still in the air: move trail and ground only when the frame changes (10.5 px every 50 ms), or everything together')
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 34}, pieces_rest_px=[[u, v] for u, v, *_ in REST])
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 34})
    return m


VIEW = {'forward': ((300, 310), lambda dn: (round(150 - DIRS[dn][0] * 95), round(168 - DIRS[dn][1] * (118 if DIRS[dn][1] < 0 else 108))))}


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    t0, n = HO * 50, 11; t1 = t0 + n * 50; hit = U0 + STEP * n; at = lambda u: (d.dx * u, d.dy * u)
    return {'len': 3400, 'moments': [50, 100, 200, 300, 600, 850, 950, 1150, 1700], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly_start', 'at': t0, 'until': t0 + NS * 50, 'pos': at(U0), 'vel': SPEED}, {'part': 'fly', 'at': t0 + NS * 50, 'until': t1, 'pos': at(U0 + STEP * NS), 'vel': SPEED}, {'part': 'impact', 'at': t1, 'pos': at(hit)}, {'part': 'residue', 'at': t1 + NI * 50, 'until': 2600, 'pos': at(hit)}, {'part': 'residue_end', 'at': 2600, 'pos': at(hit)}]}



# ================================================================================================ area: the fire rock breaks the ground open round her
# The rock forms on her one hand and she hurls it down beside her. Where it smashes, the ground cracks open; the cracks run round her (outside her clear zone) and out.
# Stone slabs heave up out of them, fire bursts up between the slabs and throws molten gobs and stones. Then the slabs stand in a ring of glowing cracks; at the end they sink and the cracks go dark.
# Parts: cast (per direction) > quake (per direction: where the rock lands decides where the cracks start) > erupt ('any') > residue (loop, 'any') > residue_end ('any').
import FF as area_FF                                                   # the way down from her hand to the ground beside it, as in the accepted Wide Flames area
from dirs import Lay as area_Lay
from sim import crystal3 as area_crystal3
area_R = 66                                                            # the game's radius (tier 2)
area_T0, area_T1 = 272, 572                                            # quake starts (cast frame 5: the rock strikes), erupt starts
area_NQ, area_NX, area_NR, area_NE = 6, 20, 16, 12
area_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'quake': (area_NQ, 50, False), 'erupt': (area_NX, 50, False, 'any'), 'residue': (area_NR, 50, True, 'any'), 'residue_end': (area_NE, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'ground_eruption', 'body': 'cast_hold'}
area_WARM = (255, 110, 34)
area_hand = M.area_hand                                               # her hand in frame f of the part cast (the same pose clock as Lava Rock)
area_RING = 22.0                                                       # the round crack, ground px from her feet: just outside her 14 px clear zone
area_SLABS = ((-160, 44, 27, 17, 3), (-134, 42, 33, 18, 5), (-46, 42, 32, 18, 7), (-20, 45, 26, 16, 11), (14, 44, 23, 16, 13), (52, 43, 19, 15, 17), (95, 44, 14, 17, 19), (134, 43, 19, 15, 23), (170, 44, 25, 16, 29))
# stone slabs: angle (deg), ground px from her feet, height, width, seed. None stands straight behind her: it would be hidden by her and cut round her
area_TONGUES = ((-147, 31, 48, 11, -.30), (-165, 36, 30, 9, .15), (-176, 33, 38, 10, -.10), (-33, 31, 50, 11, .30), (-14, 36, 30, 9, -.15), (-3, 34, 40, 10, .15), (33, 35, 28, 10, .2), (73, 36, 15, 9, .1), (114, 36, 15, 9, -.1), (152, 35, 28, 10, -.2), (-157, 54, 36, 10, -.35), (-23, 54, 38, 10, .35))
# fire between the slabs: angle, ground px, height, width, bend. Low in front of her, high at the back and the sides
area_GOBS = ((-150, 64, 26, 3.6, 1, 6.5), (-35, 66, 30, 4.0, 0, 7), (5, 62, 22, 3.4, 2, 6), (40, 64, 18, 3.6, 1, 6.5), (140, 62, 18, 3.4, 0, 6.5), (175, 66, 24, 3.8, 2, 7), (-122, 70, 26, 3.2, 1, 7), (100, 60, 14, 3.2, 2, 6))
# drops of melt: angle, ground px where they land, height of the arc, width, start frame, frames of flight


@lru_cache(None)
def area_web():
    """the crack net, the same for every facing: one round crack, arms that run out of it, a fork on each arm.
    -> D (distance / width), the line each pixel belongs to, its way along that line (ground px), the lines"""
    r = np.random.default_rng(41); n = 44; P = []
    for j in range(n + 1):
        t = 2 * math.pi * (j % n) / n; rr = area_RING + 1.8 * math.sin(3 * t + 1) + (1.3 if j % 2 else -1.0) * r.uniform(.4, 1); P.append((FX + math.cos(t) * rr, FY + math.sin(t) * rr * K))
    P[-1] = P[0]; lines = [dict(P=P, w=2.4, taper=False, root=0, at=0.0)]
    for k, (deg, l) in enumerate(((-165, 36), (-130, 40), (-95, 30), (-60, 42), (-25, 38), (8, 42), (40, 36), (72, 30), (108, 32), (140, 38), (172, 40))):
        a = math.radians(deg + r.uniform(-6, 6)); j = int(round((a % (2 * math.pi)) / (2 * math.pi) * n)) % n; Q = M.jagged(300 + k, *P[j], a, l * r.uniform(.9, 1.1), 8, .55); lines.append(dict(P=Q, w=2.9, taper=True, root=j, at=0.0))
        m = int(r.integers(2, max(3, len(Q) - 1))); s0 = sum(math.hypot(q[0] - o[0], (q[1] - o[1]) / K) for o, q in zip(Q[:m], Q[1:m + 1]))
        lines.append(dict(P=M.jagged(500 + k, *Q[m], a + r.choice((-1, 1)) * r.uniform(.6, 1.0), r.uniform(11, 17), 6, .5), w=1.7, taper=True, root=j, at=s0))
    D = np.full((H, W), 9.0, np.float32); ID = np.zeros((H, W), np.int16); PL = np.zeros((H, W), np.float32)
    for li, Ln in enumerate(lines):
        Q = Ln['P']; T = [0.0]
        for a, b in zip(Q, Q[1:]): T.append(T[-1] + math.hypot(b[0] - a[0], (b[1] - a[1]) / K))
        Ln['T'] = T; Ln['len'] = T[-1]
        for i, (a, b) in enumerate(zip(Q, Q[1:])):
            dx, dy = b[0] - a[0], (b[1] - a[1]) / K; q = dx * dx + dy * dy + 1e-6; t = np.clip(((XX - a[0]) * dx + (YY - a[1]) / K * dy) / q, 0, 1); d = np.hypot(XX - a[0] - t * dx, (YY - a[1]) / K - t * dy); sl = T[i] + t * (T[i + 1] - T[i])
            if Ln['taper']: ww = Ln['w'] * np.clip((1 - sl / (T[-1] + 1e-6)) * 1.25, 0, 1) ** .7 * (.80 + .20 * np.sin(sl * .23 + li))
            else: ww = Ln['w'] * (.82 + .18 * np.sin(sl * .31 + 1.3) + .10 * np.sin(sl * .9))
            rr = d / np.maximum(ww, .35); k_ = rr < D; D[k_] = rr[k_]; ID[k_] = li; PL[k_] = sl[k_]
    return D, ID, PL, lines


def area_ringpos(a):
    """way along the round crack (ground px) at angle a"""
    L0 = area_web()[3][0]; return L0['T'][int(round((a % (2 * math.pi)) / (2 * math.pi) * 44)) % 44]


@lru_cache(None)
def area_arrive(dn):
    """ground px along the cracks from the point where the rock struck (dn = None: from the round crack outward, for the pulse of the glow)"""
    D, ID, PL, lines = area_web(); T0 = lines[0]['T']; Lr = lines[0]['len']
    if dn is None: rd = lambda c: c * 0
    else: c0 = area_ringpos(area_FF.area_land(dn)[0]); rd = lambda c: np.minimum(np.abs(c - c0), Lr - np.abs(c - c0))
    base = np.zeros(len(lines), np.float32)
    for i, Ln in enumerate(lines[1:], 1): base[i] = rd(np.float32(T0[Ln['root']])) + Ln['at']
    A = base[ID] + PL; ring = ID == 0; A[ring] = rd(PL[ring]); return A.astype(np.float32)


def area_crack(cv, o, heat):
    """draw the open cracks: o = how far open (0..1, number or field), heat = number or field"""
    D = area_web()[0]; o = np.zeros((H, W), np.float32) + o; heat = np.zeros((H, W), np.float32) + heat; on = D < o
    if not on.any(): return on
    L = D < o + .34 * (o > 0); L = grow1(on) | med(L & (o > .25)); cv.put(L & ~on, BAS6[0]); e = L & ~np.roll(np.roll(L, 1, 0), 1, 1); cv.put(e & ~on, BAS6[3])
    r = D / np.maximum(o, .01); cv.put(on, LAVA[0]); cv.put(on & (heat >= .35), LAVA[1])
    for l, c, h in ((.86, 2, .25), (.66, 3, .45), (.42, 4, .65), (.20, 6, .95)): cv.put(on & (heat > h) & (r < l * np.minimum(1, .45 + .6 * heat)), LAVA[c])
    return on


def area_stain(st, k):
    """the broken, burnt floor of the ring (her own clear zone stays clean)"""
    if k <= .02: return
    rho, th = polar(FX, FY, K); n = .08 * np.sin(3 * th + 1) + .06 * np.sin(5 * th + 2.2) + .04 * np.sin(11 * th); G = st.ground
    G.alpha = .22 * k; G.put((rho < 54 * (1 + n)) & (rho > 17), (30, 14, 30)); G.alpha = .18 * k; G.put((rho < 40 * (1 + n)) & (rho > 18.5), (20, 10, 24)); G.alpha = 1.0


def area_clipz(P):
    """the part of a face (3D points: ground x, ground y, height) above the ground"""
    out = []
    for j in range(len(P)):
        a, b = P[j], P[(j + 1) % len(P)]
        if a[2] >= 0: out.append(a)
        if (a[2] >= 0) != (b[2] >= 0): t = a[2] / (a[2] - b[2]); out.append(a + (b - a) * t)
    return out


def area_slab(st, lay, i, g, heat=.9):
    """stone slab i: a thick plate that leans out, its top broken off at a slant. g = how far it stands out of the ground (0..1.15); molten veins run up the face we see"""
    deg, R, h, w, sd = area_SLABS[i]
    if g <= .04: return
    a = math.radians(deg); r = np.random.default_rng(sd); tw = r.uniform(-.28, .28); th = 5.2; lean = .22 + .14 * r.random()
    u = np.array([-math.sin(a + tw), math.cos(a + tw), 0.]); v = np.array([math.cos(a + tw), math.sin(a + tw), 0.]); up = np.array([0, 0, math.cos(lean)]) + v * math.sin(lean)
    c0 = np.array([R * math.cos(a), R * math.sin(a), 0.]) - up * h * (1 - g); hl, hr = (1.0, r.uniform(.70, .86)) if r.random() < .5 else (r.uniform(.70, .86), 1.0)
    C = {(su, sv, sz): c0 + u * su * w / 2 + v * sv * th / 2 + up * sz * h * ((hl if su < 0 else hr) if sz else 1) for su in (-1, 1) for sv in (-1, 1) for sz in (0, 1)}
    faces = [((-1, -1, 0), (1, -1, 0), (1, -1, 1), (-1, -1, 1)), ((-1, 1, 0), (1, 1, 0), (1, 1, 1), (-1, 1, 1)), ((-1, -1, 0), (-1, 1, 0), (-1, 1, 1), (-1, -1, 1)),
             ((1, -1, 0), (1, 1, 0), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    view = np.array([0, 1, K]); Lg = np.array([-.50, -.55, .67]); Lg /= np.linalg.norm(Lg); mid = np.mean(list(C.values()), 0); t = area_Lay(); M_ = np.zeros((H, W), bool)
    proj = lambda p: (FX + p[0], FY + p[1] * K - p[2]); broad = None
    for F in faces:
        P = [C[k] for k in F]; n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n) + 1e-9
        if np.dot(n, np.mean(P, 0) - mid) < 0: n = -n
        if np.dot(n, view) <= 0: continue
        Q = area_clipz(P)
        if len(Q) < 3: continue
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.array([proj(q) for q in Q])).astype(np.int32)], 1); m = m.astype(bool)
        b = .60 + .52 * float(np.dot(n, Lg)); t.put(m & ~M_, UMB[int(np.clip(b * len(UMB), 1, len(UMB) - 1))]); M_ |= m
        if F[0][2] == 0 and F[0][1] == F[1][1] and (broad is None or np.dot(n, view) > broad[0]): broad = (np.dot(n, view), F[0][1], m)
    if not M_.any(): return
    st.shade(FX + c0[0] + 3, FY + c0[1] * K + 1, w * .55 * min(1, g * 1.5), w * .26 * min(1, g * 1.5), .30)
    t.put(M_ & ~np.roll(M_, 1, 0) & np.roll(M_, -1, 0), UMB[-1])                              # light on the upper edges
    if broad is not None and heat > .12:
        sv, m = broad[1], broad[2]; inn = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1); V = np.zeros((H, W), np.uint8); nv = 2
        for k in range(nv):
            s_ = -.6 + 1.2 * (k + r.uniform(.2, .8)) / nv; Q = []; z = 0.0; top = r.uniform(.55, .9)
            while z < top: Q.append(proj(c0 + u * s_ * w / 2 + v * sv * th / 2 + up * z * h)); s_ += r.uniform(-.24, .24); z += r.uniform(.10, .18)
            if len(Q) > 1: cv2.polylines(V, [np.round(np.array(Q)).astype(np.int32)], False, 1, 1)
        V = V.astype(bool) & inn
        t.put(grow1(V) & inn & ~V, UMB[0] if heat < .6 else LAVA[0]); t.put(V, LAVA[1 if heat < .45 else 2 if heat < .7 else 3]); t.put(V & ~np.roll(V, 1, 0), LAVA[4] if heat > .95 else LAVA[3] if heat > .5 else LAVA[2])
    t.put(grow1(M_) & ~M_, NV); lay.put_rgba(t.a, 0, 0)


def area_slabs(st, back_lay, front_lay, g, heat):
    for i in sorted(range(len(area_SLABS)), key=lambda i: math.sin(math.radians(area_SLABS[i][0]))):
        area_slab(st, back_lay if math.sin(math.radians(area_SLABS[i][0])) < .05 else front_lay, i, g(i) if callable(g) else g, heat)


@lru_cache(None)
def area_starts(dn):
    """frame of the quake in which slab i heaves up: after the crack under it has opened"""
    c0 = area_ringpos(area_FF.area_land(dn)[0]); Lr = area_web()[3][0]['len']; out = []
    for deg, R, L, w, sd in area_SLABS: c = area_ringpos(math.radians(deg)); A = min(abs(c - c0), Lr - abs(c - c0)) + (R - area_RING); out.append(.3 + A / 34)
    return tuple(out)


def area_land(d, r1=27, n=24):
    """the way of the rock from her hand down to where it strikes: the ground beside her hand (the side the Wide Flames area drives its flame into), bowing out away from her"""
    a0, bow = area_FF.area_land(d.name); hx_, hy = d.hand; x1, y1 = FX + math.cos(a0) * r1, FY + math.sin(a0) * r1 * K; mx, my = (hx_ + x1) / 2, (hy + y1) / 2; ox, oy = mx - FX, my - (FY - 22); l = math.hypot(ox, oy) + 1e-6
    cx, cy = mx + ox / l * bow, my + oy / l * bow; return [((1 - t) ** 2 * hx_ + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * hy + 2 * t * (1 - t) * cy + t * t * y1) for t in np.linspace(0, 1, n)]


# ------------------------------------------------------------------------------------------------ cast: the rock forms on her hand and she hurls it down
def area_cast(d, f):
    """0-3 crumbs of stone and embers run into the hand she raises and melt into a small burning rock; 4 she hurls it down beside her; 5-8 the hand burns out"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; x, y = M.area_hand(d, f); st.mark('caster_feet', FX, FY); st.mark('emission', x, y); sg = 1 if x >= FX else -1
    U = M.area_body(d.name, 6, 'rise') if f < 4 else M.area_body(d.name); hand = (XX - x) ** 2 + (YY - y) ** 2 <= 81
    if f <= 3:
        tx, ty = M.area_hand(d, 3); R_ = np.random.default_rng(31)
        for i in range(16):
            b, r, o = R_.uniform(0, 2 * math.pi), R_.uniform(16, 28), R_.uniform(-1.0, 1.2); q = (f - o) / 2.4
            if not 0 <= q < 1: continue
            if (math.cos(b) * (FX - tx) + math.sin(b) * (FY - 24 - ty)) > 0: b += math.pi                      # they come out of the open air, never out of her body
            P = [(tx + math.cos(b + 1.3 * v) * (r * (1 - v ** 1.4) + 2), ty + math.sin(b + 1.3 * v) * (r * (1 - v ** 1.4) + 2) * .8) for v in (q, max(0, q - .16))]
            if any(U[int(round(v)), int(round(u))] and math.hypot(u - x, v - y) > 9 for u, v in P): continue
            if i % 3 == 0: lay.px(*P[0], UMB[3 if q < .5 else 4], 2)
            else: lay.line([P[1], P[0]], FIRE[6] if q > .55 else FIRE[5] if q > .25 else FIRE[4], 1)
        s = (2.8, 4.0, 5.0, 5.6)[f] * (1 if d.away else .85); cx, cy = x + sg * 2, y - s * .75; t = area_Lay()
        G = licks8(f, 8, [(cx - s * .5, cy - s * .2, -1.95, s * 1.7, s * .8, .4, 0, 1.5, 0, .10), (cx + s * .5, cy - s * .2, -1.2, s * 1.9, s * .8, -.4, 2, 1.5, 0, .10), (cx, cy - s * .4, -1.57 + .2 * sg, s * 2.3, s, .1, 4, 1.6, 0, .10)], 7, .34, .25, .6)
        burn(t, G * (.5, .75, .95, 1.0)[f], FB, speck=5); ROCK.draw(t, cx, cy, s, d.spin(angle(-10) - .5 * (3 - f)) @ BASE, (1.6, 1.5, 1.4, 1.35)[f], apart=(1.0, .55, .2, 0)[f]); t.a[U & ~hand] = 0; lay.put_rgba(t.a, 0, 0)
    if f == 4:                                                         # hurled down: the rock with its torn fire on the way from her hand to the ground beside it
        P = area_land(d); t = area_Lay(); hx_, hy_ = P[13]; G = M.comet(P[13:2:-1], 6.0, 1.55, f, 7); burn(t, G, FB, speck=5)
        ROCK.draw(t, hx_, hy_, 5.0, d.spin(angle(-4)) @ BASE, 1.5); t.a[U & ~hand] = 0; (st.front if hy_ > FY + 2 else lay).put_rgba(t.a, 0, 0); st.mark('rock', hx_, hy_)
    if 4 <= f <= 8:                                                    # the hand that hurled it burns on for a moment
        h = (.85, .66, .46, .28, .12)[f - 4]; X, Y = d.hand
        G = licks8(f, 8, [(X - 2.5, Y + 2, -1.95, 10 * h, 4.8 * h, .5, 0, 1.6, 0, .1), (X + 2.5, Y + 2, -1.2, 9 * h, 4.8 * h, -.5, 2, 1.6, 0, .1)], 9, .3, .3, .6); G[U & ~hand] = 0; burn(lay, G, FB, speck=4)
    st.pool(x, y, (10, 13, 16, 19, 18, 13, 9, 6, 4)[f], area_WARM, (.14, .20, .28, .34, .30, .18, .10, .06, .03)[f]); return st


# ------------------------------------------------------------------------------------------------ quake: it strikes, the cracks run round her, the slabs heave up (per direction)
@lru_cache(None)
def area_quake_dust(dn):
    P = Puffs(); s_ = area_starts(dn); x1, y1 = area_land(Dir(dn))[-1]
    P.add(0, x1, y1 - 2, 0, -1.2, 4, 11, 1.5, 5, 1.3, .30, .84, .30, seed=3, tear=.40)
    for i, (deg, R, L, w, sd) in enumerate(area_SLABS):
        a = math.radians(deg); x, y = ground(FX, FY, R + 3, a); P.add(s_[i] + .4, x, y, math.cos(a) * 2.0, math.sin(a) * 1.0, 2, 4 + w * .12, 1.4, 3.2, 0, .3, .8, .18, seed=sd, tear=.50)
    return P


def area_quake(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); P = area_land(d); x1, y1 = P[-1]; st.mark('impact_center', x1, y1); s_ = area_starts(d.name); A = area_arrive(d.name)
    reach = 14 + 30 * f; o = np.clip((reach - A) / 14, 0, 1); h = 1.45 - .55 * np.clip((reach - A) / 50, 0, 1); area_stain(st, clamp((f - 1.5) / 4))
    area_crack(st.ground, o, h); st.pool(x1, y1, 40, area_WARM, (.50, .40, .30, .22, .16, .12)[f]); st.pool(FX, FY, 62, (255, 96, 26), .06 + .04 * f)
    lay = st.front if y1 > FY + 2 else st.back
    if f < 3:                                                          # the smash: white-hot, it bursts up and away from her
        out = math.atan2(y1 - FY + 10, x1 - FX); u = (.8, 1.0, 1.08)[f]; G = blob(x1, y1 - 5, 11 * u, 8 * u, .5) * (1.25, 1.0, .6)[f]
        for b, l, rw, bd in ((-1.05, 19, 4.6, -.3), (-.4, 28, 5.6, -.1), (.25, 25, 5.2, .15), (.9, 17, 4.4, .3), (out + math.pi / 2, 16, 4.6, 0)):
            px, py = x1, y1 - 4; l *= u; n = 7
            for i in range(n): e = i / n; a_ = -math.pi / 2 + b + bd * e * 1.5 if b < 3 else b - math.pi / 2 + bd * e; qx, qy = px + math.cos(a_) * l / n, py + math.sin(a_) * l / n; G = np.maximum(G, segm(px, py, qx, qy, rw * (1 - e) ** 1.2 + .3, rw * (1 - e - 1 / n) ** 1.2 + .1) * (1.3 - .8 * e) * (1.0, .9, .55)[f]); px, py = qx, qy
        G[M.area_clear()] = 0; burn(lay, G * 1.4, FB, speck=5)
        if f == 0: ROCK.draw(lay, x1, y1 - 3, 5.0, d.spin(angle(-2)) @ BASE, 2.0)
    area_quake_dust(d.name).draw(st.back, f, fire=[], smoke=DUSTY, rim=None, where=YY < FY); area_quake_dust(d.name).draw(st.dissipate, f, fire=[], smoke=DUSTY, rim=None, where=YY >= FY)
    area_slabs(st, st.residue, st.debris, lambda i: back(clamp((f - s_[i]) / 1.5), 1.6) if f > s_[i] else 0, 1.0)
    E = []; r = np.random.default_rng(9)
    for i in range(18):                                                # sparks out of the smash
        b = -math.pi / 2 + r.uniform(-1.4, 1.4); v = r.uniform(3, 6); t = f + r.uniform(0, 1.2)
        if t < 4: x, y = x1 + math.cos(b) * v * t, y1 + math.sin(b) * v * t + .7 * t * t; E.append((x, y, math.cos(b) * v, math.sin(b) * v + 1.4 * t, t / 4, 2 if i % 3 == 0 else 1))
    embers(st.debris, E); return M.area_finish(st)


# ------------------------------------------------------------------------------------------------ erupt: fire bursts up between the slabs ('any')
@lru_cache(None)
def area_sim():
    """the fire behind her line and in front of it, simulated once each: each lies on its own side of her"""
    F = [Fluid(7 + q, rise=.26, cool=.84, burn=.016, curl=.55, drag=.955, turb=1.05, fade=.91, press=.8, weight=-.08) for q in (0, 1)]; P = [Puffs(), Puffs()]; DB, DF = Puffs(), Puffs(); out = []; C = M.area_clear()
    surge(DB, DF, 1, FX, FY + 1, 40, 6.0, 5.6, 30, 9, seed=7)
    web = area_web()[0] < .9; keep = ~((np.abs(XX - FX) < 24) & (YY > FY - 64) & (YY < FY + 20))
    for f in range(area_NX):
        for q in (0, 1):
            if f < 3:
                m = np.zeros((H, W), np.float32)
                for deg, R, h, w, b in area_TONGUES:
                    a = math.radians(deg)
                    if (0 if math.sin(a) < .15 else 1) != q: continue
                    x, y = ground(FX, FY, R, a); l = h * (.55, 1.0, 1.06)[f]; px, py = x, y; n = 9; ww = w * (.8, 1, .9)[f]; ang = -math.pi / 2 + math.cos(a) * .25
                    for i in range(n): e = i / n; a_ = ang + b * e * 1.4; qx, qy = px + math.cos(a_) * l / n, py + math.sin(a_) * l / n; m = np.maximum(m, segm(px, py, qx, qy, ww * .6 * (1 - e) ** 1.1 + .3, ww * .6 * (1 - e - 1 / n) ** 1.1 + .1) * (1.1 - .7 * e)); px, py = qx, qy
                    m = np.maximum(m, blob(x, y - 3, w * .9, w * .45, .5))
                F[q].emit(m, heat=(1.95, 1.85, 1.45)[f], smoke=(0, .5, .9)[f], mix=0, rough=.25 if f else 0); F[q].steer(np.clip(m * 3, 0, 1), 0, (-9, -6, -3)[f], .8)
            F[q].cool = .86 if f < 3 else .74 if f < 7 else .62; F[q].heat[C] = 0; F[q].step()
        out.append((F[0].heat.copy(), F[1].heat.copy(), F[0].smoke.copy(), F[1].smoke.copy()))
    return out, P, DB, DF


@lru_cache(None)
def area_stones():
    """stones thrown out of the ring: real arcs, a bounce, then they lie there glowing"""
    D = Debris(g=2.4, bounce=.30); r = np.random.default_rng(5)
    for i in range(9):
        a = 2 * math.pi * (i + r.uniform(-.3, .3)) / 9 + .2; x, y = ground(FX, FY, 40, a); D.add(1 + i % 3, x, y, a, r.uniform(2.6, 4.0), r.uniform(7, 10), r.uniform(3.4, 5.0), seed=i, z=r.uniform(6, 16))
    return D


def area_rocks(st, f, heat, sink=0.0):
    for q in sorted(area_stones().S, key=lambda q: q['T'][min(59, max(0, f - q['f']))][1]):
        if f < q['f']: continue
        x, y, z, ph = q['T'][min(59, f - q['f'])]; s = q['size'] * (1 - sink * (.8 + .4 * (q['seed'] % 3) / 3))
        if s < 1.5: continue
        k = 1 - min(.55, z / 110); st.shade(x + 1, y + 1, s * 1.1 * k, s * .5 * k)
        CHIP.draw(st.back if y < FY - 2 else st.debris, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), heat * (1.25 if z > 1 else 1), which=[q['seed'] % 8])


def area_lava(st, f):
    """thick drops of melt leave the ring on arcs, stretch, fall and splash; the splashes cool before the fire is out"""
    Fb, Ff = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for i, (deg, w_, hi, w, b0, dur) in enumerate(area_GOBS):
        a = math.radians(deg); x0, y0 = ground(FX, FY, 34, a); x1, y1 = ground(FX, FY, w_, a); t = (f - b0) / dur
        if t <= .0: continue
        F = np.zeros((H, W), np.float32)
        if t < 1.22: slug(F, (x0, y0 - 6), ((x0 + x1) / 2, (y0 + y1) / 2 - 2 * hi), (x1, y1), clamp(t * 1.10 - .22 + .10 * t), clamp(t), w * (1 - .25 * t), ph=i * 1.9)
        np.maximum(Ff if math.sin(a) > .1 else Fb, F, out=Ff if math.sin(a) > .1 else Fb)
        if t >= 1:
            k = (f - b0 - dur) / 8.0; s = w * 1.3 * max(0, 1 - .8 * k) * (k < 1) + .01; G = st.ground; rho, th = polar(x1, y1, K); q = rho / (s * (1 + .20 * np.sin(2 * th + i) + .10 * np.sin(3 * th + 2 * i)))
            if k < 1 and s > 1: G.put((q < 1.35) & (rho < s + 2.2), LAVA[0]); G.put(q < 1, LAVA[1 + (k < .6)]); (k < .6) and G.disc(x1 - .5, y1, s * .55, s * .55 * K, LAVA[4 if k < .3 else 3])
    for F, lay in ((Fb, st.back), (Ff, st.debris)):
        if F.any(): steps_(lay, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2], LAVA[3], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=8)


def area_smoke(lay, S, h, f):
    """the smoke the fire leaves: dark and torn, it thins from the edges"""
    S = np.clip(S * (1.25 - .05 * f) - .15 * np.clip(h, 0, 1), 0, 1.2)
    if S.max() > .25: cloud_(lay, torn(S, f * .07), SMK if f < 12 else [SMK[1], SMK[2], SMK[3], SMK[4], SMK[4]], cut=.32 + .025 * max(0, f - 6), speck=45, soft=1.1)


def area_glow(T):
    """the heat of the cracks after the burst: a slow pulse runs out along them (period = the residue loop)"""
    return .62 + .20 * np.sin(2 * math.pi * T / area_NR - area_arrive(None) / 8)


def area_erupt(f):
    st = Stage(); st.mark('caster_feet', FX, FY); heat, P, DB, DF = area_sim(); hb, hf, sb, sf = heat[f]; C = M.area_clear(); w = clamp(1 - f / 14)
    st.pool(FX, FY - 6, 64 + 20 * w, (255, 110, 34), .32 * w ** 1.2 + .12); st.pool(FX, FY - 4, 40, (255, 170, 70), .18 * w ** 1.5); area_stain(st, 1.0)
    u = clamp((f - 3) / 11); area_crack(st.ground, 1.0, lerp(1.2, 1.0, u) * (1 - u) + area_glow(f - area_NX) * u)
    DB.draw(st.back, f, fire=[], smoke=DUSTY, rim=None)
    g = 1 - .2 * clamp((f - 10) / 4); area_slabs(st, st.residue, st.debris, g, lerp(1.15, .62, clamp((f - 4) / 10)))
    area_smoke(st.back, sb, hb, f); flame(st.back, hb, f)
    area_lava(st, f); area_rocks(st, f, lerp(1.1, .52, clamp((f - 2) / 14)))
    area_smoke(st.front, sf, hf, f); flame(st.front, hf, f); DF.draw(st.dissipate, f, fire=[], smoke=DUSTY, rim=None)
    if f < 2: st.flash.put(np.hypot(_gx - FX, (_gy - FY + 14) / K) < (62, 70)[f], (70, 32, 10) if f == 0 else (34, 14, 4))
    r = np.random.default_rng(16); E = []
    for i in range(30):                                                # sparks
        b = r.uniform(0, 2 * math.pi); v = r.uniform(4, 8); b0 = r.uniform(0, 3); l = r.uniform(5, 9); t = f - b0
        if 0 <= t < l: x0, y0 = ground(FX, FY, r.uniform(28, 46), b); x, y = x0 + math.cos(b) * v * t * .6, y0 - v * t + .45 * t * t; E.append((x, y, math.cos(b) * v * .6, -v + .9 * t, t / l, 2 if i % 3 == 0 else 1))
    embers(st.debris, E); return M.area_finish(st)


# ------------------------------------------------------------------------------------------------ what stays: slabs in a ring of glowing cracks ('any')
def area_rest(st, T, heat, open_=1.0, g=.8, sink=0.0, fire=1.0, rel=None, stop=None):
    b = .5 + .5 * math.sin(2 * math.pi * T / area_NR)
    if np.max(heat) > .08:
        for j in range(8): x, y = ground(FX, FY, 34, j * math.pi / 4 + .3); st.pool(x, y, 30, (255, 96, 26), (.13 + .04 * b) * min(1, float(np.max(heat)) * 1.4))
    area_stain(st, min(1, open_ * 1.3)); A = area_arrive(None)
    o = open_ if open_ >= 1 else np.clip((open_ * 120 - A) / 20, 0, 1)                        # closing: the tips go first
    area_crack(st.ground, o, heat); area_rocks(st, 60, .52 * float(np.max(heat)) / .82 if np.max(heat) > 0 else 0, sink)
    area_slabs(st, st.residue, st.debris, g, .62 * min(1, float(np.max(heat)) / .62))
    if fire > .08:
        for j, (deg, R, L) in enumerate(((-150, 26, 13), (-12, 27, 16), (160, 26, 11))):
            x, y = ground(FX, FY, R, math.radians(deg)); hh = tuft(T % area_NR, area_NR, x, y, L * fire * (1 + .10 * math.sin(2 * math.pi * T / area_NR * 2 + j)), j, 1.6)
            if hh is not None: hh[M.area_clear()] = 0; burn(st.back, hh, FB, speck=6)
        E = []
        for i, a, l, r in cyc(T, area_NR, 10, (7, 11), 15, rel, stop): q, e = r.uniform(0, 6.28), r.uniform(20, 46); x, y = ground(FX, FY, e, q); v = r.uniform(1.8, 3.2); E.append((x + 2.2 * math.sin(a * .7 + i), y - v * a, 0, -v * .9, a / l, 2 if i % 3 == 0 else 1))
        embers(st.debris, [p for p in E if not (abs(p[0] - FX) < 20 and p[1] > FY - 62)])


def area_residue(T):
    st = Stage(); st.mark('caster_feet', FX, FY); area_rest(st, T, area_glow(T), rel=-area_NR); return M.area_finish(st)


@lru_cache(None)
def area_sink_dust():
    P = Puffs()
    for i, (deg, R, L, w, sd) in enumerate(area_SLABS): a = math.radians(deg); x, y = ground(FX, FY, R + 2, a); P.add(1 + i % 3, x, y, math.cos(a) * 1.6, math.sin(a) * .8, 2, 4 + w * .12, 1.6, 4.5, 0, .3, .80, .16, seed=sd + 1, tear=.55)
    return P


def area_end(f):
    """the slabs sink back, the cracks go dark from the tips inward and close, the stones crumble into the ground"""
    st = Stage(); st.mark('caster_feet', FX, FY); k = (f + 1) / area_NE
    area_rest(st, f, np.maximum(0, area_glow(f) - .95 * k), 1 - .9 * clamp((k - .25) / .7), .8 * (1 - clamp((k - .05) / .6)), clamp((k - .30) / .55), clamp(1 - k * 2.4), stop=1)
    area_sink_dust().draw(st.back, f, fire=[], smoke=DUSTY, rim=None, where=YY < FY); area_sink_dust().draw(st.dissipate, f, fire=[], smoke=DUSTY, rim=None, where=YY >= FY)
    g_ = clamp((k - .62) / .38)
    if g_ > 0:
        for n in ('ground', 'residue', 'debris'):
            if n in st.L: st.L[n].a[..., 3] = (st.L[n].a[..., 3] * (1 - g_)).astype(np.uint8)
    return M.area_finish(st)


def area_draw(d, phase, f):
    if phase == 'cast': return area_cast(d, f)
    if phase == 'quake': return area_quake(d, f)
    if phase == 'erupt': return area_erupt(f)
    if phase == 'residue': return area_residue(f)
    return area_end(f)


def area_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 88), (172, 88), (-40, 92), (-140, 90), (60, 90), (118, 92))):      # preview only: slimes just outside the ring
        b = math.radians(da); x, y = FX + math.cos(b) * r, FY + math.sin(b) * r * K; E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(32)]
    t2 = area_T1 + area_NX * 50; t3 = t2 + area_NR * 50 * 2
    return {'len': t3 + area_NE * 60 + 150, 'moments': [100, 222, 272, 322, 372, 472, 572, 622, 722, 872, 1122, 1572, 3000], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1300, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'quake', 'at': area_T0}, {'part': 'erupt', 'at': area_T1, 'any': True}, {'part': 'residue', 'at': t2, 'until': t3, 'any': True}, {'part': 'residue_end', 'at': t3, 'any': True}]}


def area_meta(d, phase):
    foot = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast':
        x1, y1 = area_land(d)[-1]
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release'), (5, 'impact', {'starts_part': 'quake'})], 'impact_offset_from_feet': [round(x1 - FX), round(y1 - FY)],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). A burning rock forms on her hand; on frame 4 she hurls it down beside her hand. Start the part quake on frame 5 (272 ms after the cast), where it strikes.'}
    if phase == 'quake':
        return {'origin': 'caster_feet', 'next': 'erupt', 'ground_footprint': foot, 'events': [(0, 'impact'), (2, 'crack_ring_closed'), (2, 'damage_pulse', {'stage': 1, 'radius_px': 33}), (4, 'slabs_up')],
                'note': 'drawn for each direction: the cracks start where the rock struck (beside her hand) and run round her both ways and out; the slabs heave up as the cracks reach them. Then erupt (572 ms after the cast).'}
    if phase == 'erupt':
        return {'origin': 'caster_feet', 'next': 'residue', 'ground_footprint': foot, 'events': [(0, 'eruption'), (1, 'damage_pulse', {'stage': 2, 'radius_px': 66}), (13, 'fire_out')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [0, 3]},
                'note': 'drawn once for every facing. The game hits its two stages 0.10 s and 0.25 s after the cast; to match the picture use 0.37 s (cracks closed round her) and 0.62 s (the fire bursts up to 66 px). '
                        'The layer flash (frames 0-1) may be left out. Nothing is drawn on her or within 14 px of her feet.'}
    if phase == 'residue':
        return {'origin': 'caster_feet', 'next': 'residue_end', 'ground_footprint': foot, 'events': [], 'note': 'seamless loop of 800 ms: the slabs stand in the ring of glowing cracks. Play it as long as the effect should stay, then residue_end.'}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'cooling'), (area_NE - 1, 'ground_clear')], 'note': 'the slabs sink back, the cracks go dark and close (60 ms a frame).'}


VIEW['area'] = ((264, 236), lambda dn: (132, 160))
