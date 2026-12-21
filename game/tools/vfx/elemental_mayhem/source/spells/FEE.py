"""FEE - Magma Boulder ("lava fragments"). Tier 3 projectile, 210 px/s, up to 160 px. Melt and black stones run together on her one hand into a white-hot core that crusts over to basalt and swells;
she slams it down in front of her; a huge boulder of black basalt with blazing seams flies on in a low heavy arc, drips lava that burns on the ground and drags a short torn fire;
on the hit it breaks white-hot into its own lumps, which fly out as burning lava fragments, a crown of liquid lava splashes up, and the ground stays burning: a lake of moving crust in a burst basalt rim.
Stone and melt, not a fire mountain (that is FFE). Parts: launch (her hand to the flight path) > fly_start > fly (loop, the game moves it) > impact > residue (loop) > residue_end. Rock, shadow and trail are separate layers."""
from fire8 import *
from sim import Fluid, _rockplanes, rotm, segm, blob, draw as steps_, cloud as cloud_
from mats import stroke
import FFE as M
from FFE import LAVA, BAS6, STEAM, NV, Puffs, Rift, star, grow1, med, slug, torn, flame, pool, stain, hush
from FE import Cinder, blur1, face, inside
from EEE import turn, _flight, Billow

ID, NAME, TIER = 'FEE', 'Magma Boulder', 3
N, NL, NS, NI, NR, NE_ = 16, 12, 6, 18, 16, 12                         # frames of fly, launch, fly_start, impact, residue, residue_end
SPEED, STEP, DELAY, HO, GO = 210., 10.5, 260, 9, 5                     # px/s, px per frame, ms until the game's projectile starts at her feet, frame of the handover (450 ms), frame in which it leaves her hand
U0 = SPEED * (HO * 50 - DELAY) / 1000                                  # 39.9 px ahead of her feet at the handover
SZ, Z0, HOP, TD = 18.0, 15.0, 12.0, N - NS                             # size (about 40 px across), height of its middle when it touches the ground, height of the arc, loop frame of the touch (= the handover)
PH = {'launch': (NL, 50, False), 'fly_start': (NS, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'residue': (NR, 50, True), 'residue_end': (NE_, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
assert M.NL == NR                                                      # the lava lake of FFE loops in 16 frames
SMK = [hx(c) for c in ('#1b1426', '#33293c', '#54454f', '#7c6a6b', '#a8948a')]                # warm charcoal smoke with light tops
FB = [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)]
HEAT = 1.12                                                            # its seams in flight: orange with yellow cores


# ------------------------------------------------------------------------------------------------ the boulder
BOULDER = Cinder(57, (((0, 0, 0), .90, 13), ((.50, -.28, .28), .54, 10), ((-.46, .36, .22), .52, 10), ((-.24, -.50, -.38), .50, 9), ((.34, .46, -.34), .48, 9), ((.58, .20, -.28), .40, 8), ((-.56, -.14, .34), .42, 8)), 9)
CHIP = Cinder(71, tuple(((0, 0, 0), 1.0, n) for n in (10, 9, 11, 8, 10, 9, 11, 10)), 7)
BASE = rotm(.45, .30, .25)
LOOP = 100


def hop(T): p = ((T - TD) % N) / N; return Z0 + HOP * 4 * p * (1 - p)       # T = loop time; it touches the ground at T = 10 = -6, the handover
def angle(T): return 2 * math.pi * (T % N) / N


SIZE = (3.4, 5.4, 7.4, 9.0, 10.2, 11.0, 13.4, 15.4, 17.0, SZ)          # it forms on her hand, then swells on its way down
APART = (1.25, .80, .42, .18, .05, 0, 0, 0, 0, 0)                      # the lumps fly together
GLOW = (1.85, 1.75, 1.62, 1.50, 1.40, 1.34, 1.28, 1.22, 1.16, HEAT)     # white-hot at first, the crust closes


def size_at(t): i = int(clamp(t, 0, 8.999)); return lerp(SIZE[i], SIZE[i + 1], t - i) if t < 9 else SZ


# ------------------------------------------------------------------------------------------------ nothing lies on her (shared with IEE and IIE)
from poses import load as pose


@lru_cache(None)
def her(dn, f, grow=0):
    """her silhouette on the canvas of her feet in cast picture f: cast_forward 0..3, from 4 on all pictures of cast_hold together; grown by grow px"""
    F = pose('cast_forward', dn)[f:f + 1] if f < 4 else pose('cast_hold', dn); m = np.zeros((H, W), np.uint8)
    for a in F: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = 1
    if grow: m = cv2.dilate(m, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    return m > 0


def need(m, B, e, kmax=90):
    """smallest shift (px along e) that takes the picture m off the silhouette B"""
    ys, xs = np.nonzero(m)
    for k in range(kmax + 1):
        X = np.rint(xs + e[0] * k).astype(int); Y = np.rint(ys + e[1] * k).astype(int); ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
        if not B[Y[ok], X[ok]].any(): return k
    return kmax


def soft(req, w=2.6):
    """a soft curve over the frames that never falls below what each frame needs"""
    return {t: max([0.0] + [q * max(0.0, 1 - abs(t - s_) / w) for s_, q in req.items()]) for t in req}


def table(Kt, t):
    i = math.floor(t); return lerp(Kt.get(i, 0.0), Kt.get(i + 1, 0.0), t - i)


def escape(d, forming=False):
    """the way a thing near her moves to get off her: up over her head facing away, out to the side of her hand while it forms facing the viewer, else on along its way"""
    sg = 1 if d.hand[0] >= FX else -1
    if d.away: return (0.0, -1.0)
    if forming and d.near: return (float(sg), 0.0)
    n = math.hypot(d.dx, d.dy); return (d.dx / n, d.dy / n)


def hand(d, f): return d.hand_at(min(int(f), 3)) if f < 4 else d.hand


def off_her(st, d, f, o=(0, 0), keep=4):
    """the last check, pixel by pixel: what still lies on her (farther than keep px from her palm; facing away the top of her hair within 9 px of the hand may be touched) is taken away"""
    B = her(d.name, min(int(f), 4)); hx, hy = hand(d, f)
    if o != (0, 0): B = np.roll(np.roll(B, int(round(o[1])), 0), int(round(o[0])), 1); hx += o[0]; hy += o[1]
    q = (_gx - hx) ** 2 + (_gy - hy) ** 2; ys = np.nonzero(B.any(1))[0]; B = B & (q > keep * keep)
    if d.away and len(ys): B = B & ~((_gy < ys.min() + 3) & (q <= 81))
    for n, l in st.L.items():
        if n not in ('ground', 'shadow', 'light', 'residue', 'flash'): l.a[B] = 0
    return st


def stream(lay, d, f, x, y, r, cols, w=2.2, seed=0):
    """a short stream out of her palm that carries the stuff to the rock: thick at the hand, thin where it pours in"""
    hx, hy = hand(d, f); dx, dy = x - hx, y - hy; L = math.hypot(dx, dy) - r * .75
    if L < 2: return
    ux, uy = dx / (L + r * .75), dy / (L + r * .75); nx, ny = -uy, ux; P = []
    for i in range(6):
        q = i / 5; s_ = math.sin(q * math.pi) * 1.3 * math.sin(f * 2.1 + seed + q * 5); P.append((hx + ux * L * q + nx * s_, hy + uy * L * q + ny * s_))
    stroke(lay, P, [w * 1.25, w * 1.1, w, w * .9, w * .8, w * .7], cols[0]); stroke(lay, [(a - .3, b - .4) for a, b in P], [w * .6, w * .55, w * .5, w * .45, w * .4, w * .3], cols[1])


# ------------------------------------------------------------------------------------------------ where it is
@lru_cache(None)
def _spot(dn, i):
    """middle of the rock while it forms (picture i): its own radius and 6 px beyond her palm in the direction of the cast, and moved on until it lies off her"""
    d = Dir(dn); hx, hy = hand(d, i); r = size_at(i) * 1.15; n = math.hypot(d.dx, d.dy); x, y = hx + d.dx / n * (r + 6), hy + d.dy / n * (r + 6) - (0 if d.away else r * .25)
    tmp = Lay(); BOULDER.draw(tmp, x, y, size_at(i), BASE, GLOW[i], apart=APART[i], cols=BAS6); k = need(tmp.on(), her(dn, min(i, 4), 2), escape(d, True)); e = escape(d, True); return x + e[0] * k, y + e[1] * k


def palm(d, t):
    """middle of the rock while it forms in front of her hand in picture t"""
    i = int(clamp(t, 0, GO)); a = _spot(d.name, i); b = _spot(d.name, min(i + 1, GO)); return lerp(a[0], b[0], t - i), lerp(a[1], b[1], t - i)


def where0(d, t):
    if t > 60: T = t - LOOP; x, y = d.P(U0 + STEP * (T + NS)); return x, y - hop(T), x, y
    if t >= HO: x, y = d.P(U0 + STEP * (t - HO)); return x, y - hop(t - HO - NS), x, y
    if t <= GO: x, y = palm(d, t); return x, y, x, FY + 10 * d.dy * K
    s = ((t - GO) / (HO - GO)) ** 1.35; x0, y0 = palm(d, GO); x1, y1 = d.P(U0); g0 = (x0, FY + 10 * d.dy * K); sx = s ** 2 if d.near else s       # the slam: up a little, then down hard onto its path
    return lerp(x0, x1, sx), lerp(y0, y1 - Z0, s) - 4 * s * (1 - s) * (8 if abs(d.dy) < .5 else 14 if d.away else 5), lerp(g0[0], x1, sx), lerp(g0[1], y1, s)      # away from the viewer it is lobbed over her head


@lru_cache(None)
def lift(dn):
    """how far it must go up over her head (facing away) or on along its way (else) after the release and in fly_start, frame by frame, so that it never lies on her"""
    d = Dir(dn); e = escape(d); req = {}
    for t in range(GO + 1, HO + NS):
        x, y, gx, gy = where0(d, t); tmp = Lay(); BOULDER.draw(tmp, x, y, size_at(t), BASE, GLOW[min(t, 9)], cols=BAS6); req[t] = need(tmp.on(), her(dn, 4, 3), e)
    req[GO] = 0; return soft(req)


def where(d, t):
    """middle of the rock on the canvas of her feet, t frames after the start of the cast, and the ground point under it. From t = 60 on: the endless flight of the loop, T = t - LOOP"""
    x, y, gx, gy = where0(d, t)
    if GO < t < HO + NS:
        k = table(lift(d.name), t); e = escape(d)
        if d.away: y -= k
        else: x += e[0] * k; y += e[1] * k; gx += e[0] * k; gy += e[1] * k
    return x, y, gx, gy


def clock(T, rel): return T % N + LOOP if rel is None else T + HO + NS          # loop time -> time since the cast


# ------------------------------------------------------------------------------------------------ its torn fire
AGE = 9.0                                                              # frames that the fire behind it goes on burning
FREE = {'S': 4.8, 'SE': 4.0, 'SW': 4.0, 'E': 2.6, 'W': 2.6, 'NE': 2.2, 'NW': 2.2, 'N': 2.4}      # frames after the release before the trail may burn: nothing burns in front of her


def path(d, t, amax, n, slip=.90, cut=0):
    A = np.linspace(cut, amax, n); P = np.array([where(d, t - a)[:2] for a in A]); q = P[0] * (1 - slip) + P * slip; q[:, 1] -= (.50 + .45 * max(0, -d.dy)) * A ** 1.35; return A, q      # the burning air rises: north it curls up behind the stone


def band(P, T, w, hot, cool, seed, beats=4, sway=3.0, tear=.40, side=0.0, lump=20.0):
    """a sheet of fire along the points P (as in FE, on this loop)"""
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; Ln = l[-1]
    if Ln < 5: return np.zeros((H, W), np.float32)
    m = int(Ln * 1.6) + 6; U = np.linspace(0, 1, m, dtype=np.float32); px, py = np.interp(U * Ln, l, P[:, 0]), np.interp(U * Ln, l, P[:, 1]); dx, dy = blur1(np.gradient(px)), blur1(np.gradient(py)); n_ = np.hypot(dx, dy) + 1e-6; nx, ny = (-dy / n_)[:, None], (dx / n_)[:, None]
    if abs(dx.mean()) > abs(dy.mean()) and ny.mean() > 0: nx, ny = -nx, -ny
    k = (T % N) / N; V = (U * Ln / lump)[:, None]; U = U[:, None]; c = np.linspace(-1, 1, int(max(9, w * 2.3)), dtype=np.float32)[None]; n = wavp(seed, c * 1.1 + seed, V - k * beats, 32, beats); ww = w * np.clip(U / .10 + .62, 0, 1) * (1 - U) ** .50 * (1 + .34 * wavp(seed + 2, np.float32(.5), V * .8 - k * beats, 32, beats)); o = c * ww / 2 + (sway * wavp(seed + 1, np.float32(.5), V * .8 - k * beats, 32, beats) + side) * np.clip(U * 1.6, 0, 1)
    h = hot - (hot - cool) * U ** .80 - .80 * np.abs(c) ** 2.2 * (.55 + .45 * U) + tear * n * (.25 + U); return splat(px[:, None] + nx * o + .0043, py[:, None] + ny * o + .0043, np.clip(h, 0, 2))


def tongues(d, t, T, amax, s=1.0, rel=None, cut=0):
    """single flames that peel off the stone, stand still in the air, lick upwards and burn out"""
    L = []
    for i, a, l, r in cyc(T, N, 12, (4.2, 7.4), 31, rel):
        if a > (amax if rel is None or cut else amax - 1.9) or a < cut: continue
        x, y, *_ = where(d, t - a * .92); k = a / l; v = r.uniform(-1, 1); e = math.sin(math.pi * min(1, .16 + k * .95)) ** .7; b = math.atan2(-d.dy * K * .8 - 1.0, -d.dx * .95); L.append((x + d.ax * v * 12 * s, y + d.ay * v * 12 * s - abs(v) * 2 - .9 * a, b + r.uniform(-.35, .35), r.uniform(19, 32) * e * s, r.uniform(8, 13) * e * (1 - .35 * k) * s, r.uniform(-.8, .8), i * 1.7, 1.45 - .85 * k, clamp(k * 1.5 - .62), .10))
    return licks8(T % N, N, L, 17, .36, .30, .55) if L else np.zeros((H, W), np.float32)


def wake(st, d, t, T, o=(0, 0), lay=None, amax=AGE, size=SZ, rel=None, k=1.0, cut=0):
    """fire torn off the back of the stone, a few charcoal billows where it dies, sparks"""
    lay = lay or st.trail; amax = min(AGE if d.name != 'N' else AGE - 2.5, amax); x, y, *_ = where(d, t); s = size / SZ; G = np.zeros((H, W), np.float32)
    if amax - cut > .4:
        A, P = path(d, t, amax, 28, cut=cut); k *= 1 - .9 * (cut / AGE) ** .8; G = np.maximum.reduce([band(P, T, 32 * s, 1.30 * k, .05, 5, tear=.66), band(P[:max(4, int(28 * .70))], T, 15 * s, 1.18 * k, .20, 12, side=12 * s, sway=4, tear=.5), band(P[:max(4, int(28 * .55))], T, 14 * s, 1.14 * k, .20, 17, side=-11 * s, sway=3, tear=.5), tongues(d, t, T, amax, s, rel, cut)])
    if not cut:                                                        # it burns on the stone all round: thin in front, thick behind and above
        q = np.hypot(_gx - x, _gy - y); an = np.arctan2(_gy - y, _gx - x); w = wavp(41, an * 12 / (2 * math.pi), np.float32((T % N) / N * 3), 12, 3); fwd = ((_gx - x) * d.dx + (_gy - y) * d.dy) / (q + 1); up = (y - _gy) / (q + 1)
        G = np.maximum(G, np.clip(1.12 * k - np.abs(q - size * 1.0) / np.clip(2.2 + 1.8 * w - 1.8 * fwd + 1.0 * up, .9, 7), 0, 2) * (q > size * .55))
    S = np.zeros((H, W), np.float32)
    for i, a, l, r in cyc(T, N, 9, (5.0, 7.0), 21, rel):               # charcoal billows where the fire dies: three sizes, never ahead of the fire
        a_ = a + 3.2; e = clamp((6.8 - a_) / 1.5) if d.name != 'N' else clamp((5.6 - a_) / 1.5)
        if e <= .1 or a < cut - 3 or a_ * .9 > amax + 1.2: continue          # never a lone lump of smoke where no fire burns
        X, Y, *_ = where(d, t - a_ * .9)
        if rel is not None and (math.hypot((X - FX) / 31, (Y - FY + 38) / 24) < 1 or d.near and math.hypot((X - FX) / 24, (Y - FY + 12) / 34) < 1): continue
        if t - a_ * .9 < (GO + 1 if rel is None else HO + 1): continue      # in fly_start: only over the path on the ground, never in the air beside her
        v = r.uniform(-1, 1); u = a / l; S += blob(X + o[0] + d.ax * v * 8, Y + o[1] + d.ay * v * 8 - 6 - 1.8 * a, ((11, 7.5, 9)[i % 3] + 2 * u) * min(1, .55 + u), ((9, 6.5, 7.5)[i % 3] + 2 * u) * min(1, .55 + u), 1.0) * (1.0 if u < .45 else (1 - u) / .55) * e
    sh = lambda F: np.roll(np.roll(F, int(round(o[1])), 0), int(round(o[0])), 1) if o != (0, 0) else F
    if S.any(): cloud_(lay, torn(np.clip(S, 0, 1.1), (T % N) / N), SMK, cut=.30, speck=12, soft=.8)
    G = sh(G) if rel is None or cut else face(d, sh(G), o, True); burn(lay, G, FB, speck=9); E = []
    for i, a, l, r in cyc(T, N, 14, (4, 8), 33, rel):                  # sparks
        if a > amax + 1 or a < cut: continue
        X, Y, *_ = where(d, t - a * .8)
        if t - a * .8 < GO + 1: continue
        q = r.choice((-1, 1)); v = r.uniform(.8, 2.6); E.append((X + o[0] + d.ax * q * (9 + v * a), Y + o[1] + d.ay * q * (9 + v * a) - r.uniform(.8, 2.2) * a, -d.dx * 5, -d.dy * 5 - 1.5, a / l, 2 if i % 2 else 1))
    embers(lay, E)


# ------------------------------------------------------------------------------------------------ it drips lava, the drops burn on the ground
DRIPS = ((0.2, -.55, 4.2, .6), (0.9, .30, 2.8, .2), (1.4, .70, 3.4, .9), (3.8, -.20, 4.6, .4), (4.5, .55, 2.6, .1), (6.9, -.75, 3.2, .7), (7.4, .10, 2.4, .3), (8.1, -.35, 3.8, .8), (10.6, .65, 4.2, .5), (11.2, -.05, 2.8, .2), (13.5, -.60, 3.4, .9), (14.5, .40, 2.6, .4))      # (birth in the loop, side, width, upward kick): in bunches, three sizes
DLIFE, KEEP, GD = 11.0, .40, 1.55                                      # frames a drop lives (fall + burning splat), share of the rock's speed it keeps, gravity in px per frame squared


def _drop(d, t, tb, sd, w, vz):
    """where a drop born at time tb is at time t: (x, y on the ground, height, age at the landing)"""
    X, Y, gx, gy = where(d, tb); z0 = max(2.0, gy - Y - SZ * .45); g = math.sqrt(vz * vz + 2 * GD * z0); aL = (vz + g) / GD; a = t - tb; ac = min(a, aL); z = max(0.0, z0 + vz * ac - .5 * GD * ac * ac) if a < aL else 0.0
    u = -SZ * .42 + KEEP * STEP * ac; v = sd * SZ * (.55 + .25 * min(1, ac / max(aL, .1))); return gx + d.dx * u + d.ax * v, gy + d.dy * u + d.ay * v, z, aL


def drips(st, d, t, T, o=(0, 0), rel=None, cut=None, pools=True):
    """drops of melt tear off the under side of the stone, stretch while they fall, splash flat and burn on, crust over and shrink"""
    tr = st.trail; G = st.ground; ox, oy = o; F = []
    for i, (b0, sd, w, vz) in enumerate(DRIPS):
        for kk in range(-2, 2):
            Tb = b0 + kk * N; a = T - Tb; tb = t - a
            if not 0 <= a < DLIFE or (rel is not None and tb < GO + 1.2) or (cut is not None and Tb > cut): continue
            x, y, z, aL = _drop(d, t, tb, sd, w, vz); x += ox; y += oy
            if a < aL:                                                 # falling: a stretched drop with a thin tail up to where it was
                x2, y2, z2, _ = _drop(d, t - min(a, 1.3), tb, sd, w, vz); x2 += ox; y2 += oy; P = [(x2, y2 - z2), (lerp(x2, x, .55), lerp(y2 - z2, y - z, .55)), (x, y - z)]; F.append((y, P, [.6, w * .62, w * 1.05]))
            elif pools:                                                # on the ground: a flat burning splash that crusts over from the rim and shrinks
                k = (a - aL) / (DLIFE - aL); s = w * (1.75 - 1.1 * k)
                if s < 1.0: continue
                rho, th = polar(x, y, K); q = rho / (s * (1 + .22 * np.sin(3 * th + i) + .12 * np.sin(5 * th + 2 * i)))
                G.put((q < 1.40) & (rho < s + 2.2), LAVA[0] if k < .7 else BAS6[1]); G.put(q < 1, LAVA[1] if k > .55 else LAVA[2]); G.put(q < .62, LAVA[2] if k > .55 else LAVA[3])
                if k < .50: G.disc(x - .8, y - .5, s * .38, s * .38 * K, LAVA[5 if k < .2 else 4])
                if k < .45 and w > 3.0:
                    h = tuft(T % N, N, x, y, 11 * (1 - k / .45) * (w / 4), i, 1.55)
                    if h is not None: burn(tr, h, FB, speck=5)
    for y, P, ws in sorted(F, key=lambda q: q[0]):
        stroke(tr, P, [v + 1.6 for v in ws], LAVA[0]); stroke(tr, P, ws, LAVA[3]); stroke(tr, [(x - .4, y - .5) for x, y in P], [v * .55 for v in ws], LAVA[5]); tr.px(P[-1][0] - .8, P[-1][1] - ws[-1] * .35, LAVA[6], 1)


# ------------------------------------------------------------------------------------------------ the touch at the handover: a burning skid
SLIFE = 10.0


@lru_cache(None)
def _splash(dn):
    g = math.atan2(DIRS[dn][1] / K, DIRS[dn][0]); return Billow(43).add(0, 4, FX, FY + 1, ang=(g + 2.0, g + 4.3), speed=(3.5, 6), size=(4, 6.5), life=(4.5, 6), even=True, drag=.72, rad=9, up=(.2, .6)).add(0, 3, FX, FY + 1, ang=(g - 1.6, g + 1.6), speed=(2.5, 4), size=(3.5, 5), life=(3.5, 5), even=True, drag=.70, rad=10, up=(.2, .5))


def skid(st, d, t, T, o=(0, 0), rel=None):
    """where it comes down: a groove of melt pressed into the ground, small fires on it, a splash of sand and glowing drops; all of it stays on the spot"""
    for kk in (-1, 0, 1):
        Tb = TD - N + kk * N; a = T - Tb
        if not 0 <= a < SLIFE: continue
        tb = t - a
        if d.away and table(lift(d.name), tb) > 2: continue                # facing away it is still up in the air there: no touch
        _, _, gx, gy = where(d, tb); gx += o[0]; gy += o[1]; k = a / SLIFE; u, v = d.inv(_gx - gx + FX, _gy - gy + FY)      # u, v around the touch
        L = 24 * min(1, .35 + a * .9); half = (4.6 + 1.2 * np.sin(u * .45 + 1)) * np.clip((u + 5) / 5, 0, 1) * np.clip((L - u) / 10, 0, 1) * (1 - .45 * k); e = np.abs(v + .9 * np.sin(u * .3))
        on = med((e < half) & (u > -5) & (u < L)); lip = med((e < half + 2.4) & (u > -7) & (u < L + 2)) & ~on
        G = st.ground; G.put(lip, BAS6[2] if k < .8 else BAS6[1]); G.put(lip & (np.roll(on, 2, 0) | np.roll(on, 1, 1)) & (YY < gy), BAS6[3]); G.put(on, LAVA[0] if k > .75 else LAVA[1])
        if k < .80: G.put(on & (e < half * .66), LAVA[2 if k > .45 else 3])
        if k < .45: G.put(on & (e < half * .30) & (u < L * .8), LAVA[4 if k > .2 else 5])
        if k < .7:
            for j, (uu, vv, hh) in enumerate(((2, 1, 13), (11, -1.5, 10), (18, .8, 8))):
                x, y = gx + d.dx * uu + d.ax * vv, gy + d.dy * uu + d.ay * vv; h = tuft(T % N, N, x, y, hh * (1 - k / .7) ** .7, j + 3, 1.6)
                if h is not None: burn(st.trail, h, FB, speck=5)
        if a < 8 and not (rel is not None and d.name == 'N' and a < 1):
            tmp = Lay(); _splash(d.name).draw(tmp, a + .5); tmp.a = np.roll(np.roll(tmp.a, round(gy - FY), 0), round(gx - FX), 1); m = tmp.on(); st.trail.a[m] = tmp.a[m]
        if a < 5:
            r = np.random.default_rng(8); E = []
            for i in range(12):
                q, v_ = r.uniform(0, 6.28), r.uniform(3, 7.5); E.append((gx + math.cos(q) * v_ * a, gy + math.sin(q) * v_ * a * K - (4.4 * a - .8 * a * a), math.cos(q) * v_, -3, a / 5.5, 2 if i % 2 else 1))
            embers(st.trail, E)


# ------------------------------------------------------------------------------------------------ shadow, light, the flight
def shadow(st, x, y, z, s=1.0): k = s * (1 - .30 * clamp((z - Z0) / 22)); st.shade(x + 2, y + 1, SZ * 1.20 * k, SZ * .62 * k, .30); st.shade(x + 2, y + 1, SZ * .88 * k, SZ * .44 * k, .50)


def glow(st, x, y, T, k=1.0): b = 1 + .10 * math.sin(2 * math.pi * (T % N) * 2 / N); st.pool(x, y, 64, (255, 100, 30), .30 * k * b); st.pool(x, y, 34, (255, 150, 60), .20 * k * b)


def licking(lay, d, T, x, y, s, k=1.0):
    """a few flames lick over the top of the stone"""
    L = []
    for i, a, l, r in cyc(T, N, 6, (3.5, 5), 57):
        u = a / l; q = (-.85, .55, -.35, .95, .1, -.6)[i]; e = math.sin(math.pi * u) ** .7; L.append((x - d.dx * s * (.70 + .25 * u) + d.ax * q * s * .8, y - s * (.55 + .25 * u) - d.dy * s * .3, math.atan2(-d.dy * .5 - 1.2, -d.dx * 1.0) + r.uniform(-.3, .3), s * .95 * e * k, s * .40 * e * k, r.uniform(-.7, .7), i * 2.1, 1.5, 0, .10))
    burn(lay, licks8(T % N, N, L, 23, .30, .35, .5), [FIRE[i] for i in (3, 3, 4, 4, 5, 6, 7, 8)], speck=6)


def fly(st, d, T, rel=None):
    """the boulder on its way. The canvas hangs on the game's projectile; in fly_start the boulder may still be a little ahead of it or over it (see lift)"""
    t = clock(T, rel); X, Y, gx, gy = where(d, t); ax, ay = (gx, gy) if rel is None else d.P(U0 + STEP * (t - HO)); o = (FX - ax, FY - ay); x, y, gx, gy = X + o[0], Y + o[1], gx + o[0], gy + o[1]; z = gy - y
    st.mark('projectile_ground', FX, FY); st.mark('shadow_center', gx + 2, gy + 1); st.mark('projectile_center', x, y)
    k = 1 - .65 * clamp(table(lift(d.name), t) / 14) if rel is not None and d.away else 1      # high over her head its shadow and its light on the ground are small and faint
    glow(st, gx, gy, T, k); q = d.P(-30); st.pool(q[0] + gx - FX, q[1] + gy - FY, 40, (255, 96, 28), .14); shadow(st, gx, gy, z, k); skid(st, d, t, T, o, rel)
    wake(st, d, t, T, o, amax=AGE if rel is None else t - GO - FREE.get(d.name, 3.0), rel=None if rel is None else -9.5); drips(st, d, t, T, o, rel)
    BOULDER.draw(st.projectile, x, y, SZ, d.spin(angle(T)) @ BASE, HEAT, cols=BAS6)
    licking(st.projectile, d, T, x, y, SZ, .8 if d.away else .55)
    return st if rel is None else off_her(st, d, 4, o)


# ------------------------------------------------------------------------------------------------ the launch: it forms on her one hand
def launch(st, d, f):
    sg = 1 if d.hand[0] >= FX else -1; hx_, hy = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); away = d.away; cast = st.cast_back if away else st.cast; proj = st.cast_back if away else st.projectile; r = np.random.default_rng(4); T = f - HO - NS
    if f < HO:
        x, y, gx, gy = where(d, f); s = size_at(f); st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy)
    if f < 5:                                                          # threads of melt and black crumbs run into the hand
        for i in range(26):
            a, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(17, 34), -1.8 + 5.4 * i / 26; q = (f - b) / 2.6
            if not 0 <= q < 1 or math.cos(a) * sg < -.45 or (d.near and math.sin(a) < -.6): continue
            p = lambda q: (x + math.cos(a + 1.4 * q) * (r0 * (1 - q) + s * .7), y + math.sin(a + 1.4 * q) * (r0 * (1 - q) + s * .7) * .85); cast.line([p(max(0, q - z)) for z in (.26, .13, 0)], LAVA[2 if q < .35 else 3 if q < .75 else 4], 1); cast.px(*p(q), LAVA[4 if q < .5 else 5] if i % 3 else BAS6[3], 2 if i % 2 else 1)
    k = (.40, .62, .82, .95, 1.0, 1.0, .70, .48, .30, .16, .06, 0)[f]; st.pool(hx_ + sg * 3, hy, 14 + 18 * k, (255, 130, 40), .50 * k)
    if f < HO:
        if f > GO:                                                     # the trail begins once it has left her
            shadow(st, gx, gy, gy - y, s / SZ); glow(st, gx, gy, T, .25 + .14 * (f - GO)); wake(st, d, f, T, (0, 0), st.back if away else st.trail, amax=max(.0, f - GO - FREE.get(d.name, 3.0)), size=s, rel=-9.5); drips(st, d, f, T, (0, 0), rel=-9.5)
            if f < GO + 3: e = (.62, .30)[f - GO - 1]; G = 1.45 * e * blob(x, y, s * 1.25, s * 1.25, .6); burn(st.back if away else st.trail, face(d, G) if not away else G, FB, speck=6)      # the fire ball it grew in dies away on its way
        else:
            st.shade(gx + 1, gy, s * .9, s * .45, .22)
            L = s * 2.2; G = licks8(f, 8, [(x - s * .6, y + s * .4, -2.0, L * .7, s * .9, .5, 0, 1.5, 0, .10), (x + s * .6, y + s * .4, -1.15, L * .8, s * .9, -.5, 2, 1.5, 0, .10), (x, y + s * .3, -1.57 + .2 * d.dx, L, s * 1.1, .1, 4, 1.7, 0, .10)], 7, .34, .25, .6)
            G = np.maximum(G, 1.55 * blob(x, y, s * 1.35, s * 1.35, .6)); burn(st.back if away else st.trail, face(d, G) if not away else G, FB, speck=6)
        R = d.spin(angle(T)) @ BASE if f > GO else d.spin(angle(-10) - .35 * (GO - f)) @ BASE
        if f <= GO: stream(cast, d, f, x, y, s, (LAVA[3], LAVA[5]), w=1.6 + .25 * f, seed=1)      # the melt pours out of her palm into the stone
        BOULDER.draw(proj, x, y, s, R, GLOW[f], apart=APART[f], cols=BAS6)
        if f >= GO - 1: licking(proj, d, T, x, y, s, .7)
    if GO <= f < GO + 6:                                               # the hand that threw it burns on for a moment
        h = (1.0, .92, .78, .60, .42, .24)[f - GO] * (.5 if d.away else 1); X, Y = d.hand;      # facing away her hand is over her head: there it only glows on the palm
        out_ = sg if d.near else 0; X += 2 * out_; b = math.atan2(-d.dy * .3 - 1, -d.dx * .25 + .55 * out_)
        G = licks8(f, 8, [(X - 2.5, Y + 3, b - .5, 13 * h, 6 * h, .5, 0, 1.6, 0, .1), (X + 2.5, Y + 3, b + .5, 12 * h, 6 * h, -.5, 2, 1.6, 0, .1), (X, Y + 3, b, 17 * h, 7 * h, .1, 4, 1.8, 0, .1)], 3, .34, .25, .5); G = np.maximum(G, 1.7 * blob(X, Y + 1, 3.6 * h, 3.2 * h))
        G = G * ((_gx - FX) * sg > 6) if d.near else face(d, G); burn(cast, G * ~(grow1(proj.on()) if f < HO else np.zeros((H, W), bool)), FB, speck=5)
        if f == GO:                                                    # the release: a spray of melt out of the palm after the stone
            E = []
            for i in range(10): q = d.ang + r.uniform(-.9, .9); v = r.uniform(4, 9); E.append((X + math.cos(q) * v, Y + math.sin(q) * v * .8 - 2, math.cos(q) * v * .6, math.sin(q) * v * .5 - 2, .2 + .05 * i, 2 if i % 2 else 1))
            embers(cast, E)
    return off_her(st, d, f)


# ------------------------------------------------------------------------------------------------ the burst
RC = 24.0                                                              # radius of the lava lake (FFE's lake at .8)
GL = RC / M.RC
FRAG = ((.12, 66, 7.4, 7.0), (.86, 50, 5.6, 8.6), (1.66, 40, 4.6, 9.2), (2.34, 46, 6.2, 8.0), (3.04, 38, 4.4, 9.6), (-2.42, 44, 5.2, 8.4), (-1.52, 48, 6.6, 8.0), (-.74, 60, 5.0, 7.2))      # the eight lumps it breaks into: (way off the throw, px, size, upward speed)
FIRES = ((-18, -8, 19, 0), (17, -10, 15, 3), (22, 7, 12, 5))           # small fires on the rim of the lake
SPOTS = ((.05, 33, 5.2), (1.62, 31, 4.2), (-1.52, 33, 4.6), (3.1, 30, 3.6))       # burning splashes round the lake, near the game's four lava pools (32 px out on the four main lines): (way off the throw, px, size)
CROWN = ((-2.9, 58, 30, 7.0, .3, 6.6), (-2.3, 72, 40, 4.2, .6, 7.6), (-2.0, 54, 26, 7.6, .2, 7.0), (-1.05, 78, 30, 3.8, .9, 7.2), (-.45, 60, 46, 6.0, .4, 8.0), (.30, 82, 32, 4.6, .7, 7.0), (.95, 54, 42, 7.2, .3, 7.4), (1.62, 40, 20, 3.6, 1.0, 5.8), (2.3, 48, 40, 5.4, .5, 7.6))      # gulps of melt: (screen angle on the ground, way, apex, width, birth, time of flight). None flies straight away from the viewer: that arc would stand up as a hook


@lru_cache(None)
def _rift(dn):
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); return Rift(star(19, FX, FY, [(g + b, l) for b, l in ((.10, 76), (.78, 50), (-.66, 58), (1.62, 40), (-1.56, 44), (2.45, 36), (-2.55, 40), (3.1, 30))], 4.0, .9))


@lru_cache(None)
def _frags(dn): return [(a, D, s, _flight(D, 12, vz, 2.4), i) for i, (a, D, s, vz) in enumerate(FRAG)]


def frags(st, d, age, heat, sink=0.0, T=0, fire=0.0, stay=0.0):
    """the lumps of the boulder fly out on true arcs, bounce, roll out and lie there burning"""
    items = []; g = math.atan2(d.dy / K, d.dx)
    for a, D, s, (at, t1, V), i in _frags(d.name):
        w, z = at(max(0, age - .12 * (i % 3))); k = min(1, lerp(14 / D, 1, w / D)); b = g + a; x, y = ground(FX, FY, D * k, b); items.append((y, x, z, s * max(0, 1 - sink * (1.0 + .45 * ((i * 3) % 5) / 5)), i, min(age, t1) * min(.75, V / s * .55), math.cos(b), math.sin(b) * K, age < t1 * 1.6))
    for y, x, z, s, i, ph, vx, vy, flying in sorted(items, key=lambda q: q[0]):
        if s < 1.6: continue
        q = 1 - min(.5, z / 90); st.shade(x + s * .35, y + s * .15, s * 1.15 * q, s * .56 * q); up = st.back if y < FY - 2 or (age < 7 and inside(st, np.hypot(XX - x, YY - (y - z - s * .55)) < s)) else st.debris
        L = s * 2.4 * fire
        if stay > .15 and not flying and i in (0, 3, 6):
            h_ = tuft(T % NR, NR, x, y - s * .7, (14, 11, 12)[(i // 3) % 3] * stay, i, 1.5)
            if h_ is not None: burn(up, h_, FB, speck=6)
        if L > 5:
            ba = math.atan2(-vy * .6 - abs(vx) * .3 - (0 if flying else 30), -vx * (1 if flying else .1)); burn(up, licks8(T % NR, NR, [(x - 1, y - z - s * .5, ba - .3, L * .8, s * .9, .5, i, 1.5, 0, .1), (x + 1, y - z - s * .5, ba + .25, L, s * 1.1, -.4, i + 2, 1.7, 0, .1)], 40 + i, .32, .25, .6), FB, speck=6)
        CHIP.draw(up, x, y - z - s * .55, s, turn(vx, vy + 1e-3, ph, rotm(i * 1.1, i * .7, i)), heat * (1.05 - .05 * (i % 4)), which=[i], cols=BAS6)


def spots(st, d, k, heat, T=0):
    """small lakes of melt round the big one where the biggest gulps came down; two of them burn"""
    g = math.atan2(d.dy / K, d.dx); G = st.ground
    for i, (a, D, s) in enumerate(SPOTS):
        x, y = ground(FX, FY, D, g + a); s *= k
        if s < 1: continue
        rho, th = polar(x, y, K); q = rho / (s * (1 + .22 * np.sin(3 * th + i) + .12 * np.sin(5 * th + 2 * i))); G.put((q < 1.40) & (rho < s + 2.4), BAS6[1] if heat < .3 else LAVA[0]); G.put(q < 1, LAVA[1] if heat < .5 else LAVA[2])
        if heat > .35: G.disc(x - .5, y - .3, s * .5, s * .5 * K, LAVA[4 if heat > .9 else 3])
        if heat > .45 and i < 2:
            h = tuft(T % NR, NR, x, y, (11, 9)[i] * min(1, (heat - .45) * 3), i + 7, 1.5)
            if h is not None: burn(st.front if y > FY else st.back, h, FB, speck=5)


def ground_(st, d, T, heat, g, open_, fire=1.0, spot=1.0, rel=None, stop=None):
    """the burning ground: stain, cracks with running light, the lake, the splashes, small fires on the rim"""
    b = math.sin(2 * math.pi * (T % NR) / NR); w = (T % NR) / NR; R_ = _rift(d.name); st.mark('impact_center', FX, FY)
    if heat > .08: st.pool(FX, FY, 70, (255, 92, 24), (.26 + .05 * b) * min(1, heat * 1.5)); st.pool(FX, FY, 36, (255, 140, 46), (.12 + .04 * b) * min(1, heat * 1.5))
    stain(st, 46, .48 * min(1, open_ * 1.3)); R_.draw(st.ground, 84, open_, (heat + .05) + .20 * np.sin(2 * math.pi * w * 2 - R_.S / 9))
    if g > .05: pool(st.ground, T % NR, heat, GL * g)
    spots(st, d, spot, heat, T)
    if heat > .4 and g > .6:
        for i, a, l, r in cyc(T, NR, 5, (5, 8), 5, rel, stop):         # bubbles swell in the melt and burst
            q, e = r.uniform(0, 6.28), RC * g * .70 * math.sqrt(r.random()); x, y = ground(FX, FY, e, q); t = a / l; s = 1.2 + 2.4 * t
            if t < .8: st.ground.disc(x, y, s + 1, s * .8 + 1, LAVA[1]); st.ground.disc(x, y, s, s * .8, LAVA[4]); st.ground.px(x - 1, y - s * .5, LAVA[6], 1)
            else: st.ground.line([(x - 4, y), (x - 2, y - 4)], LAVA[5], 1); st.ground.line([(x + 3, y), (x + 2, y - 5)], LAVA[4], 1)
    if fire > .08:
        for x, y, L, i in FIRES:
            h = tuft(T % NR, NR, FX + x, FY + y, L * fire * (1 + .10 * math.sin(2 * math.pi * w * 2 + i)), i, 1.6)
            if h is not None: burn(st.back if y < 0 else st.front, h, FB, speck=6)
        E = []
        for i, a, l, r in cyc(T, NR, 9, (7, 11), 15, rel, stop): q, e = r.uniform(0, 6.28), RC * math.sqrt(r.random()); x, y = ground(FX, FY, e, q); v = r.uniform(2.0, 3.4); E.append((x + 2.2 * math.sin(a * .7 + i), y - v * a, 0, -v * .9, a / l, 2 if i % 3 == 0 else 1))
        embers(st.front, E)
    hush(st)


@lru_cache(None)
def _blast(dn):
    """the white-hot break: a short, compact ball of fire that leans on in the direction of the throw. Simulated once per direction"""
    d = Dir(dn); F = Fluid(9, rise=.26, cool=.82, burn=.018, curl=.55, drag=.95, turb=1.1, fade=.92, press=.8, weight=-.10); P = Puffs(); out = []; X, Y = FX, FY - 12
    sq = 1 if abs(d.dy) < .1 else .78 if abs(d.dy) < .9 else .62
    for i, (u, v, z, r1, vz, b0, life, hot) in enumerate(((6, 2, 14, 20, 1.6, 1.4, 7.0, 1.9), (22, -12, 12, 15, 1.2, 1.8, 7.2, 1.7), (14, 15, 18, 13, 2.2, 1.8, 7.6, 1.75), (-10, -8, 10, 12, 1.4, 2, 6.4, 1.6), (8, -4, 30, 13, 2.6, 2.4, 7.8, 1.7))):
        u *= sq; x, y = d.P(u, v, z); q = d.P(u * .10, v * .10); P.add(b0, x, y, q[0] - FX, q[1] - FY - vz, r1 * .45, r1, 2.0, life, hot, .25, .86, .16, z=z * .4 + d.dy * u * .3, seed=i * 7 + 3 + ord(dn[0]), tear=.46)
    dd = np.hypot(XX - X, (YY - Y) / .85) + 1; ux, uy = (XX - X) / dd, (YY - Y) / dd
    for f in range(NI):
        if f < 3:
            m = blob(X, Y, (16, 30, 28)[f], (13, 24, 22)[f], .55) * 1.1
            for j in range(9):                                         # torn tongues, uneven, bent
                a = -math.pi / 2 + (j - 4) * .62 + .25 * math.sin(j * 2.3 + d.ang) + d.dx * .3; l = (52, 34, 46, 30, 58, 36, 44, 28, 40)[j] * (.45, .95, 1.05)[f]; px, py = X, Y; n = 8; wd = (13, 10, 12, 9, 14, 10, 12, 9, 11)[j]; bd = (.2, -.25, .15, -.3, .1, .25, -.2, .3, -.1)[j]
                for e_ in range(n): e = e_ / n; a_ = a + bd * e * 1.6; qx, qy = px + math.cos(a_) * l / n, py + math.sin(a_) * l / n * .9; m = np.maximum(m, segm(px, py, qx, qy, wd * .6 * (1 - e) ** 1.2 + .25, wd * .6 * (1 - e - 1 / n) ** 1.2 + .05) * (1.08 - .74 * e)); px, py = qx, qy
            F.emit(m, heat=(2.0, 1.85, 1.45)[f], mix=0, rough=0); v = (6, 9, 4)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v + d.dx * 2, uy * v - 2 + d.dy * 1.4, .8)
        if f >= 3: F.cool = .70 if f < 6 else .54
        F.step()
        if f < 3: F.heat = np.maximum(F.heat, (1.75, 1.75, 1.45)[f] * blob(X, Y, (14, 26, 24)[f], (11, 20, 19)[f], .25))
        if f >= 3: F.heat *= np.clip(1.75 - np.hypot(_gx - X, _gy - Y) / (64 - 7 * (f - 3) if f < 9 else 18), 0, 1)
        out.append(F.heat.copy())
    return out, P


def crown(st, d, f):
    """the liquid itself: gulps of melt leave the break on arcs, stretch, fall and splash; each splash cools on the ground. It stands up the same way whichever way she threw"""
    FB_, FF_ = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for i, (a, w_, hi, w, b0, dur) in enumerate(CROWN):
        x0, y0 = ground(FX, FY, 10, a); x1, y1 = ground(FX, FY, w_, a); t = (f - b0) / dur
        if t <= 0: continue
        F = np.zeros((H, W), np.float32)
        if t < 1.22: slug(F, (x0, y0 - 10), ((x0 + x1) / 2, (y0 + y1) / 2 - 2 * hi), (x1, y1), clamp(t - .17 - .05 * (i % 2)), clamp(t), w * (1 - .25 * t), ph=i * 1.9)
        L = FF_ if math.sin(a) > .1 and not inside(st, F > .04) else FB_; np.maximum(L, F, out=L)
        if t >= 1:
            k = (f - b0 - dur) / (NI - 1.2 - b0 - dur); s = w * 1.3 * max(0, 1 - .8 * k) * (k < 1) + .01; G = st.ground; rho, th = polar(x1, y1, K); q = rho / (s * (1 + .20 * np.sin(2 * th + i) + .10 * np.sin(3 * th + 2 * i)))
            if k < 1 and s > 1:
                G.put((q < 1.35) & (rho < s + 2.2), LAVA[0]); G.put(q < 1, LAVA[1 + (k < .6)])
                if k < .6: G.disc(x1 - .5, y1, s * .55, s * .55 * K, LAVA[4 if k < .3 else 3])
    for F, lay in ((FB_, st.back), (FF_, st.debris)):
        if F.any(): steps_(lay, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2], LAVA[3], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=8)


FUME = ((6, -3, 30, 14, 2.6, 2.6, 9.0), (18, 5, 24, 11, 2.0, 3.4, 8.0), (-2, 7, 26, 10, 2.3, 3.2, 7.4))      # a little charcoal smoke: px along the way, px aside, height, size, upward speed, start, life


def fume(lay, d, f):
    S = np.zeros((H, W), np.float32); sq = 1 if abs(d.dy) < .1 else .8 if abs(d.dy) < .9 else .62
    for i, (u, v, z, r, vz, b, l) in enumerate(FUME):
        a = f - b; k = a / l
        if not 0 <= k < 1: continue
        e = 1 - .88 ** a; x, y = d.P((u + 12 * e) * sq, v * (1 + .5 * e), z + vz * a * .9); q = r * (.55 + .45 * min(1, k * 3)) * (1 - .62 * clamp((k - .45) / .55)); S += blob(x, y, q * 1.12, q * .92, 1.0) * (1.15 - .55 * clamp((k - .5) / .5))
    if S.any(): cloud_(lay, torn(np.clip(S, 0, 1.25), f * .07), SMK if f < 10 else [SMK[1], SMK[2], SMK[3], SMK[4], SMK[4]], cut=.30 + .03 * max(0, f - 8), speck=45, soft=1.1)


def impact(st, d, f):
    heat, P = _blast(d.name); T = f - NI; w = (1.0, 1.0, .92, .80, .68, .56, .46, .37, .29, .22, .16, .11, .07, .04, .02, 0, 0, 0)[f]; st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY)
    if w: st.pool(FX + d.dx * 8, FY + d.dy * 8, 48 + 44 * w ** .6, (255, 120, 36), .52 * w); st.pool(FX, FY, 28 + 34 * w, (255, 176, 80), .44 * w)
    ground_(st, d, T, lerp(1.30, .62, clamp((f - 2) / 13)), back(clamp((f + .4) / 3.4), 1.3), clamp((f + 1.2) / 3.5), clamp((f - 8) / 7), spot=clamp((f - 7) / 4), rel=-9)
    X, Y, gx, gy = where(d, LOOP + 5); o = (FX - gx, FY - gy)          # it breaks at loop frame 5: 11 frames after the handover
    if f < 7: wake(st, d, LOOP + 5 + f, 5 + f, o, rel=-99, cut=f) if f else wake(st, d, LOOP + 5, 5, o)      # what is left of the trail hangs in the air, reddens and tears
    if f < 9: drips(st, d, LOOP + 5 + f, 5 + f, o, cut=5, pools=False)      # (no splashes back along the way: in the still picture of the burst they would lie there as a row of dots)
    if f == 0: BOULDER.draw(st.impact, FX, FY - Z0 + 1, SZ * 1.03, d.spin(angle(5.5)) @ BASE, 1.95, cols=BAS6)      # it hits: every seam flares
    elif f == 1: BOULDER.draw(st.impact, FX, FY - Z0 - 1, SZ * 1.05, d.spin(angle(5.8)) @ BASE, 2.2, apart=.30, cols=BAS6); flame(st.impact, heat[f], f)
    elif f < 4: flame(st.impact, heat[f], f)
    elif f < 5: steps_(st.impact, heat[f], (.20 + .065 * f, .30 + .065 * f, .52 + .02 * f, .68, .86, 1.05, 1.3), FIRE[2:], soft=1.1, speck=18 + 3 * f)      # the dark rims go first: the dying fire breaks into a few clean tongues
    crown(st, d, f)
    if f > 1: frags(st, d, f - 1.4, lerp(1.30, .55, clamp((f - 2) / 12)), T=T, fire=clamp(1.1 - f / 12) if f < NI - 2 else 0, stay=clamp((f - 10) / 5))
    r = np.random.default_rng(6); E = []
    for i in range(30):                                                # sparks
        b, e = r.uniform(-3.1, 3.1), r.uniform(.2, 1.4); v, b0, l = r.uniform(8, 15), r.uniform(.6, 2), r.uniform(5, 11); t = f - b0
        if 0 <= t < l:
            q = (1 - .86 ** t) / .14; m = lambda q, t: d.P(math.cos(e) * math.cos(b) * (22 + v * q), math.cos(e) * math.sin(b) * (22 + v * q), 10 + math.sin(e) * v * q - .30 * t * t); x, y = m(q, t); x2, y2 = m(q + .86 ** t, t + 1); E.append((x, y, x2 - x, y2 - y, t / l, 2 if i % 3 else 1))
    embers(st.debris, E); return st


def residue(st, d, T): ground_(st, d, T, .62, 1.0, 1.0, rel=None); frags(st, d, 60, .55, T=T, stay=1); return st


def cold(st, d, f):
    """the melt goes dark from the rim inwards, the lumps go black and sink, the last wisps of steam, the cracks close"""
    k = (f + 1) / NE_; ground_(st, d, f, max(0, .62 - .95 * k), 1 - .92 * clamp((k - .18) / .52) ** 1.2, 1 - .75 * clamp((k - .25) / .7), clamp(1 - k * 2.4), spot=1 - .6 * clamp((k - .3) / .6), stop=1)
    frags(st, d, 60, max(0, .55 - 1.1 * k), sink=clamp((k - .30) / .55), T=f, stay=clamp(1 - k * 2.4))
    if 1 <= f < 11:
        for i, (ox, oy, b, h, sw) in enumerate(((-9, 1, 1.0, 40, 1), (8, -3, 2.4, 50, -1), (1, 5, 4.0, 36, 1))):      # thin pale wisps that curl up out of the crust
            t = (f - b) / 6.4
            if not 0 < t < 1: continue
            hi, lo = 1 - (1 - t) ** 1.7, clamp((t - .42) / .58) ** 1.3; m = np.zeros((H, W), bool); m2 = m.copy()
            for j in range(61):
                q = j / 60
                if not lo <= q <= hi: continue
                u = clamp((q - lo) / max(.05, hi - lo)); x = FX + ox + sw * (1 + 6 * q ** .8) * math.sin(q * 8.5 - t * 3.4 + i); y = FY + oy - 3 - h * q; w = (.75 + 1.6 * math.sin(math.pi * u) ** .9 * (.55 + .45 * math.sin(q * 15 + i * 2))) * (1 - .40 * t); e = np.hypot(_gx - x, (_gy - y) * .8); m |= e < w; m2 |= np.hypot(_gx - x + .9, (_gy - y) * .8 + .5) < w - .95
            c = STEAM[0 if t > .72 else 1]; st.dissipate.put(m, c); st.dissipate.put(m & m2, STEAM[1 if t > .72 else 2])
    g = clamp((k - .62) / .38)
    if g > 0: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - g)).astype(np.uint8)
    return st


# ------------------------------------------------------------------------------------------------ frames
def forward(d, phase, f):
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly_start': return fly(st, d, f - NS, rel=-NS)
    if phase == 'fly': return fly(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    if phase == 'residue': return residue(st, d, f)
    return cold(st, d, f)


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area_draw(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    up = {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'impact', 'debris', 'dissipate')}; hit = {'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 26}
    ev = {'launch': [(0, 'anticipation'), (GO, 'release'), (HO, 'handover', {'starts_part': 'fly_start'}), (NL - 1, 'hand_clear')], 'fly_start': [(0, 'ground_hit')], 'fly': [(TD, 'ground_hit')], 'impact': [(0, 'impact'), (14, 'pieces_at_rest')], 'residue': [], 'residue_end': [(NE_ - 1, 'ground_clear')]}[phase]
    nxt = {'launch': 'fly_start', 'fly_start': 'fly', 'fly': 'impact', 'impact': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': up}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(U0, 1), handover_ms=HO * 50, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 260 ms; at 450 ms it is 39.9 px ahead and the boulder comes down there: start fly_start at that point and move it at 210 px/s; launch plays on to its end (only the fire on her hand)')
    if phase in ('fly_start', 'fly'): m.update(collision=hit, speed_px_per_s=SPEED, px_per_frame=STEP, range_px=160, px_per_full_turn=STEP * N, height_px_per_frame=[round(hop(f - (NS if phase == 'fly_start' else 0)), 1) for f in range(PH[phase][0])], note='fire, drops, the burning skid and the splashes on the ground stay where they are: move the layers trail and ground only when the frame changes (10.5 px every 50 ms), rock and shadow on every tick')
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54}, pieces_rest_px=[[round(D * math.cos(a)), round(D * math.sin(a))] for a, D, *_ in FRAG], burning_pools_px=[[round(D * math.cos(a)), round(D * math.sin(a))] for a, D, _ in SPOTS], pieces_note='px along the throw and to its right. The game throws its eight fragments evenly round the hit (up to 66 px) and puts lava pools 32 px out on four of those lines; the painted lumps and pools lie near those lines')
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54})
    return m


VIEW = {'forward': ((320, 330), lambda dn: (round(160 - DIRS[dn][0] * 100), round(180 - DIRS[dn][1] * (118 if DIRS[dn][1] < 0 else 108))))}


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    t0, n = HO * 50, 11; t1 = t0 + n * 50; hit = U0 + STEP * n; at = lambda u: (d.dx * u, d.dy * u)
    return {'len': 3600, 'moments': [50, 150, 250, 350, 450, 650, 1000, 1150, 1900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1000, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly_start', 'at': t0, 'until': t0 + NS * 50, 'pos': at(U0), 'vel': SPEED}, {'part': 'fly', 'at': t0 + NS * 50, 'until': t1, 'pos': at(U0 + STEP * NS), 'vel': SPEED}, {'part': 'impact', 'at': t1, 'pos': at(hit)}, {'part': 'residue', 'at': t1 + NI * 50, 'until': 2800, 'pos': at(hit)}, {'part': 'residue_end', 'at': 2800, 'pos': at(hit)}]}


# ================================================================================================ AREA (tier 3, radius 104): she slams a magma boulder down beside her; trenches of melt run out of the ring round her
# to a wide trench of melt at the rim, which bursts: a wall of liquid lava fountains up all round, black basalt blocks heave up outside it,
# lumps of lava fly out. What stays: a ring river of moving crust, glowing trenches, the blocks standing round it.
# Every name of the area starts with area_ (IEE and IIE import from this file).
import FE as area_FE                                                   # the way down from her hand (as the accepted Fire Rock area) and the 3D faces of its slabs
from dirs import Lay as area_Lay
area_R = 104                                                           # the game's radius (tier 3)
area_T0, area_T1 = 272, 572                                            # quake starts (cast frame 5: the boulder strikes), erupt starts
area_NQ, area_NX, area_NR, area_NE = 6, 24, 16, 12
area_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'quake': (area_NQ, 50, False), 'erupt': (area_NX, 50, False, 'any'), 'residue': (area_NR, 50, True, 'any'), 'residue_end': (area_NE, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'ground_eruption', 'body': 'cast_hold'}
area_WARM = (255, 110, 34)
area_hand = M.area_hand                                                # her hand in frame f of the part cast (the same pose clock as Lava Rock)
area_RING, area_RIM = 22.0, 98.0                                       # ground px from her feet: the round crack just outside her clear zone, the middle of the trench of melt
area_ARMS = ((-152, 7, .75, .55), (-100, 11, .22, .40), (-38, 13, .55, .50), (30, 17, .40, .62), (112, 19, .36, .30))
# the trenches from the ring to the rim: angle, seed, and how far the rim tears open from the end of each (rad, each way): five arcs of different lengths with gaps between
area_BOULDERS = ((-171, 112, 14.4, 3, .72, 1.35), (-160, 118, 8.0, 5, .85, 1.2), (-178, 107, 4.6, 7, .9, 1.0), (-127, 115, 15.5, 11, .70, 1.4), (-116, 110, 7.5, 13, .9, 1.1),
                 (-67, 113, 13.2, 17, .75, 1.3), (-56, 118, 9.0, 19, .8, 1.25), (-74, 108, 4.8, 23, .9, 1.0), (2, 113, 12.1, 29, .75, 1.35), (12, 108, 6.0, 31, .9, 1.1),
                 (72, 112, 8.0, 37, .8, 1.3), (82, 117, 5.5, 41, .9, 1.1), (64, 109, 3.8, 43, .9, 1.0))
# basalt boulders heaved up outside the rim in five clusters, between the bursts: angle, ground px, size (px from the middle), seed, flat, long


@lru_cache(None)
def area_jets():
    """gulps of melt thrown high and wide out of the five bursts: (angle of the burst, apex px, px they fly, width, birth frame, frames of flight, way they fly)"""
    r = np.random.default_rng(12); out = []
    for k, (deg, *_) in enumerate(area_ARMS):
        a = math.radians(deg); s = math.sin(a)
        for i in range(2):
            ap = r.uniform(44, 66) if s < -.3 else r.uniform(30, 44) if s < .3 else r.uniform(18, 28); out.append((a, ap, r.uniform(34, 60), (9.0, 5.6)[i] * r.uniform(.9, 1.1), r.uniform(0, 2.2), 6 + ap / 12, a + (1 if (i + k) % 2 else -1) * (.45 + .45 * i) * r.uniform(.85, 1.15)))
        for i in range(1):
            ap = r.uniform(24, 36) if s < -.3 else r.uniform(16, 24) if s < .3 else r.uniform(10, 15); out.append((a, ap, r.uniform(16, 30), r.uniform(4.0, 5.2), r.uniform(3.5, 6.0), 5 + ap / 14, a + r.uniform(-.8, .8)))
    return tuple(out)


@lru_cache(None)
def area_web():
    """the net of trenches, the same for every facing: one round crack, five trenches out to the rim (a short fork on each); at the end of each the rim tears open
    both ways as a jagged crack that widens in pieces (five arcs of different lengths, gaps between), with side cracks.
    -> D (distance / half width), the line each pixel belongs to, its way along that line (ground px), the lines"""
    lines = []
    def ring(R, n, wob, seed):
        g = np.random.default_rng(seed); p = g.uniform(0, 6.28, 3); P = []
        for j in range(n):
            t = 2 * math.pi * j / n; rr = R + wob * (.55 * math.sin(3 * t + p[0]) + .30 * math.sin(5 * t + p[1]) + .15 * math.sin(9 * t + p[2])) + g.uniform(-.3, .3) * wob; P.append((FX + math.cos(t) * rr, FY + math.sin(t) * rr * K))
        return P + [P[0]]
    lines.append(dict(P=ring(area_RING, 44, 1.6, 41), w=2.4, kind='ring'))
    for k, (deg, sd, am, ap) in enumerate(area_ARMS):
        g = np.random.default_rng(sd); a = math.radians(deg); j = int(round((a % (2 * math.pi)) / (2 * math.pi) * 44)) % 44
        (x0, y0), (x1, y1) = lines[0]['P'][j], ground(FX, FY, area_RIM + g.uniform(-1.5, 1.5), a); ux, uy = x1 - x0, (y1 - y0) / K; l = math.hypot(ux, uy); ux, uy = ux / l, uy / l; P = [(x0, y0)]; n = 8
        for i in range(1, n + 1): u = i / n; z = (-1) ** i * g.uniform(1.4, 3.4) * (i < n); P.append((x0 + (x1 - x0) * u - uy * z, y0 + (y1 - y0) * u + ux * z * K))
        lines.append(dict(P=P, w=3.3, kind='arm', root=j)); ia = len(lines) - 1; m = int(g.integers(3, 6)); s0 = sum(math.hypot(q[0] - o[0], (q[1] - o[1]) / K) for o, q in zip(P[:m], P[1:m + 1]))
        lines.append(dict(P=M.jagged(600 + k, *P[m], a + g.choice((-1, 1)) * g.uniform(.7, 1.1), g.uniform(12, 19), 6, .5), w=1.8, kind='fork', parent=ia, at=s0))
        for sg, span in ((-1, am), (1, ap)):
            n = max(2, int(span / .075)); Q = [(x1, y1)]
            for i in range(1, n + 1): t = a + sg * span * i / n; Q.append(ground(FX, FY, area_RIM + 2.0 * math.sin(t * 7 + k) + g.uniform(-1.4, 1.4) + (-1) ** i * g.uniform(.5, 1.5), t))
            lines.append(dict(P=Q, w=7.5, kind='rim', parent=ia, at=None)); ir = len(lines) - 1; T = [0.0]
            for o, q in zip(Q, Q[1:]): T.append(T[-1] + math.hypot(q[0] - o[0], (q[1] - o[1]) / K))
            for q in range(1 + int(span / .22)):
                i = int(g.integers(1, len(Q) - 1)); t = a + sg * span * i / n; b = (t if g.random() < .65 else t + math.pi) + g.uniform(-.55, .55)
                lines.append(dict(P=M.jagged(800 + 20 * k + q + 10 * (sg > 0), *Q[i], b, g.uniform(8, 16), 5, .5), w=1.7, kind='spur', parent=ir, at=T[i]))
    D = np.full((H, W), 9.0, np.float32); ID = np.zeros((H, W), np.int16); PL = np.zeros((H, W), np.float32)
    for li, Ln in enumerate(lines):
        Q = Ln['P']; T = [0.0]
        for a, b in zip(Q, Q[1:]): T.append(T[-1] + math.hypot(b[0] - a[0], (b[1] - a[1]) / K))
        Ln['T'] = T; Ln['len'] = T[-1]; pad = Ln['w'] * 2.1 + 3
        for i, (a, b) in enumerate(zip(Q, Q[1:])):
            x0, x1 = int(max(0, min(a[0], b[0]) - pad)), int(min(W, max(a[0], b[0]) + pad + 1)); y0, y1 = int(max(0, min(a[1], b[1]) - pad * K - 2)), int(min(H, max(a[1], b[1]) + pad * K + 3))
            if x1 <= x0 or y1 <= y0: continue
            xx, yy = XX[y0:y1, x0:x1], YY[y0:y1, x0:x1]; dx, dy = b[0] - a[0], (b[1] - a[1]) / K; q = dx * dx + dy * dy + 1e-6; t = np.clip(((xx - a[0]) * dx + (yy - a[1]) / K * dy) / q, 0, 1); d = np.hypot(xx - a[0] - t * dx, (yy - a[1]) / K - t * dy); sl = T[i] + t * (T[i + 1] - T[i]); u = sl / (T[-1] + 1e-6)
            if Ln['kind'] in ('fork', 'spur'): ww = Ln['w'] * np.clip((1 - u) * 1.25, 0, 1) ** .7 * (.80 + .20 * np.sin(sl * .23 + li))
            elif Ln['kind'] == 'arm': ww = Ln['w'] * (.62 + .50 * np.sin(math.pi * u)) * (.90 + .10 * np.sin(sl * .4 + li))
            elif Ln['kind'] == 'rim': ww = Ln['w'] * np.clip((1 - u) * 1.6, 0, 1) ** .5 * (.50 + .55 * (.5 + .5 * np.sin(sl * .19 + li * 1.7)) ** 1.3)
            else: ww = Ln['w'] * (.82 + .18 * np.sin(sl * .31 + 1.3) + .10 * np.sin(sl * .9))
            rr = d / np.maximum(ww, .35); sub, sid, spl = D[y0:y1, x0:x1], ID[y0:y1, x0:x1], PL[y0:y1, x0:x1]; k_ = rr < sub; sub[k_] = rr[k_]; sid[k_] = li; spl[k_] = sl[k_]
    return D, ID, PL, lines


@lru_cache(None)
def area_isrim():
    """the pixels that belong to the torn rim"""
    D, ID, PL, lines = area_web(); return np.isin(ID, [i for i, Ln in enumerate(lines) if Ln['kind'] == 'rim'])


def area_tips():
    """the ends of the five trenches on the rim: (angle, x, y)"""
    return [(math.radians(area_ARMS[k][0]), *Ln['P'][-1]) for k, Ln in enumerate(Ln for Ln in area_web()[3] if Ln['kind'] == 'arm')]


@lru_cache(None)
def area_arrive(dn):
    """ground px along the trenches from the point where the boulder struck (dn = None: from the round crack outward, for the pulse of the glow)"""
    D, ID, PL, lines = area_web(); L0 = lines[0]; Lr = L0['len']
    if dn is None: rd = lambda c: c * 0
    else: c0 = L0['T'][int(round((area_FE.area_FF.area_land(dn)[0] % (2 * math.pi)) / (2 * math.pi) * 44)) % 44]; rd = lambda c: np.minimum(np.abs(c - c0), Lr - np.abs(c - c0))
    base = np.zeros(len(lines), np.float32)
    for i, Ln in enumerate(lines):
        if Ln['kind'] == 'arm': base[i] = rd(np.float32(L0['T'][Ln['root']]))
        elif Ln['kind'] == 'rim': base[i] = base[Ln['parent']] + lines[Ln['parent']]['len']
        elif Ln['kind'] in ('fork', 'spur'): base[i] = base[Ln['parent']] + Ln['at']
    A = base[ID] + PL; ring = ID == 0; A[ring] = rd(PL[ring]); return A.astype(np.float32)


def area_crack(cv, o, heat):
    """draw the open trenches: o = how far open (0..1, number or field), heat = number or field"""
    D = area_web()[0]; o = np.zeros((H, W), np.float32) + o; heat = np.zeros((H, W), np.float32) + heat; on = D < o
    if not on.any(): return on
    L = D < o + .34 * (o > 0); L = grow1(on) | med(L & (o > .25)); cv.put(L & ~on, BAS6[0]); e = L & ~np.roll(np.roll(L, 1, 0), 1, 1); cv.put(e & ~on, BAS6[3])
    r = D / np.maximum(o, .01); cv.put(on, LAVA[0]); cv.put(on & (heat >= .35), LAVA[1])
    for l, c, h in ((.86, 2, .25), (.66, 3, .45), (.42, 4, .65), (.20, 6, .95)): cv.put(on & (heat > h) & (r < l * np.minimum(1, .45 + .6 * heat)), LAVA[c])
    return on


@lru_cache(None)
def area_plates():
    """the crust on the trench of the rim: plates along the ring, each pushed round its own small circle, so the gaps open and close and the loop has no seam"""
    r = np.random.default_rng(8); P = []
    for _ in range(4000):
        t, q = r.uniform(0, 2 * math.pi), area_RIM + r.uniform(-5, 5); p = (math.cos(t) * q, math.sin(t) * q)
        if all((p[0] - o[0]) ** 2 + (p[1] - o[1]) ** 2 > 6.2 ** 2 for o in P): P.append(p)
    P = np.array(P); n = len(P); return P[:, 0], P[:, 1], r.uniform(1.0, 2.1, n), r.uniform(0, 6.28, n), r.choice((-1, 1), n), r.random(n)


def area_crust(G, inn, T, heat):
    """heat 1.3 = all melt, .6 = black plates with orange gaps, 0 = cold. heat: number or field"""
    ys, xs = np.nonzero(inn)
    if not len(ys): return
    px, py, am, ph, sg, val = area_plates(); q = 2 * math.pi * T / area_NR; X, Y = xs - FX + .8 * np.sin(ys * .7), (ys - FY) / K + .8 * np.sin(xs * .6)
    d = np.hypot(X[:, None] - (px + am * np.cos(q * sg + ph))[None], Y[:, None] - (py + am * np.sin(q * sg + ph))[None]); o = np.partition(d, 1, 1); i = d.argmin(1); v = o[:, 1] - o[:, 0]
    h = (np.zeros((H, W), np.float32) + heat)[ys, xs]; w = (.5 + 4.0 * np.maximum(0, h) ** 1.25) * (.80 + .25 * np.sin(q + ph[i])); a = G.a; pl = v > w
    def put(m, c): a[ys[m], xs[m], :3] = c; a[ys[m], xs[m], 3] = 255
    put(np.ones(len(ys), bool), LAVA[1]); put(h <= .12, BAS6[1])
    for l, c, hh in ((.92, 2, .22), (.66, 3, .35), (.40, 4, .50), (.17, 5, .80)): put(~pl & (h > hh) & (v < np.maximum(w * l, .8)), LAVA[c])
    put(pl, BAS6[1]); put(pl & (v > w + 1.6) & (val[i] > .40), BAS6[2]); put(pl & (v < w + .9) & (Y < py[i] + am[i] * np.sin(q * sg[i] + ph[i])), BAS6[3])


def area_stain(st, k):
    """the burnt floor of the ring, darker along the torn rim (her own clear zone stays clean)"""
    if k <= .02: return
    rho, th = polar(FX, FY, K); n = .05 * np.sin(3 * th + 1) + .04 * np.sin(5 * th + 2.2) + .03 * np.sin(11 * th); G = st.ground
    G.alpha = .16 * k; G.put((rho < 110 * (1 + n)) & (rho > 17), (30, 14, 30)); G.alpha = .20 * k; G.put(cv2.dilate((area_isrim() & (area_web()[0] < 2.6)).astype(np.uint8), np.ones((5, 9), np.uint8)) > 0, (22, 10, 24)); G.alpha = 1.0


def area_boulder(st, lay, i, g, heat=.9):
    """boulder i: an angular block of black basalt, tilted, with molten cracks. g = how far it has come up out of the ground"""
    deg, R, s, sd, fl, lo = area_BOULDERS[i]
    if g <= .05: return
    a = math.radians(deg); r = np.random.default_rng(sd); x, y0 = ground(FX, FY, R, a); y = y0 - s * .52 * g + s * .9 * (1 - g); Rm = rotm(r.uniform(.3, .9), r.uniform(-.6, .6), r.uniform(0, 6.28))
    st.shade(x + 2, y0 + 1, s * 1.25 * min(1, g * 1.4), s * .55 * min(1, g * 1.4), .34)
    M.rock(lay, x, y, s, Rm, sd, BAS6, heat if s > 5 else 0, fl, lo, faces=10, clip=YY < y0 + s * .30, grain=.08)


def area_boulders(st, back_lay, front_lay, g, heat):
    for i in sorted(range(len(area_BOULDERS)), key=lambda i: math.sin(math.radians(area_BOULDERS[i][0])) * area_BOULDERS[i][1]):
        area_boulder(st, back_lay if math.sin(math.radians(area_BOULDERS[i][0])) < .05 else front_lay, i, g(i) if callable(g) else g, heat)


@lru_cache(None)
def area_bstart(dn):
    """ground px of the crack front at which boulder i begins to rise: when the rim next to it has torn open"""
    A = area_arrive(dn); on = area_isrim() & (area_web()[0] < 1); out = []
    for deg, R, *_ in area_BOULDERS:
        x, y = ground(FX, FY, R, math.radians(deg)); m = on & (np.hypot(XX - x, (YY - y) / K) < 26); out.append(float(A[m].min()) + 6 if m.any() else float(A[on].max()))
    return tuple(out)


def area_land(d): return area_FE.area_land(d)


def area_gulps(st, F_b, F_f, f, jets, base_r, x0=None, y0=None, splash=8.0, fade=1.0, cool=0.0, tail=None, trail=None):
    """gulps of melt on arcs: they stretch, fall and splash; each splash cools on the ground. jets = [(angle, apex, out, width, birth, flight)]"""
    for i, (a, ap, out, w, b0, dur, *b) in enumerate(jets):
        t = (f - b0) / dur
        if t <= 0: continue
        if x0 is None: xs, ys = ground(FX, FY, base_r, a); b = b[0] if b else a; xe, ye = xs + math.cos(b) * out, ys + math.sin(b) * out * K
        else: xs, ys = x0, y0; xe, ye = x0 + math.cos(a) * out, y0 + math.sin(a) * out * K
        F = np.zeros((H, W), np.float32)
        if t < 1.22: slug(F, (xs, ys - 2), ((xs + xe) / 2, (ys + ye) / 2 - 2 * ap), (xe, ye), clamp(t * 1.4 - .32) if tail is None else clamp(t - tail * (1 - .3 * t) * min(1, .4 + 2 * t)), clamp(t), w * (1 - .25 * t), ph=i * 1.9); F *= 1 - cool * clamp(t) ** 1.3      # cool: it darkens on its way down
        if trail is not None and .3 < t < 1.1 and tail is not None: Tg = slug(np.zeros((H, W), np.float32), (xs, ys - 2), ((xs + xe) / 2, (ys + ye) / 2 - 2 * ap), (xe, ye), clamp(t - tail * 1.6), clamp(t - tail * .5), w * .34, n=8, ph=i * 1.9); np.maximum(trail[math.sin(a) > .1], Tg, out=trail[math.sin(a) > .1])      # the short glowing streak it leaves
        L = F_f if math.sin(a) > .1 else F_b; np.maximum(L, F * fade, out=L)
        if t >= 1:
            k = (f - b0 - dur) / splash; s = w * 1.25 * max(0, 1 - .8 * k) * (k < 1) + .01; G = st.ground; rho, th = polar(xe, ye, K); q = rho / (s * (1 + .20 * np.sin(2 * th + i) + .10 * np.sin(3 * th + 2 * i)))
            if k < 1 and s > 1: G.put((q < 1.35) & (rho < s + 2.2), LAVA[0]); G.put(q < 1, LAVA[1 + (k < .6)]); (k < .6) and G.disc(xe - .5, ye, s * .55, s * .55 * K, LAVA[4 if k < .3 else 3])


def area_melt(lay, F, hot=0.0):
    if F.any(): steps_(lay, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2 + (hot > .5)], LAVA[3 + (hot > .5)], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=8)


def area_cooling(lay, F, f):
    """the gulps of the eruption: white-hot at first; a gulp that has flown a while shows only its dark crust and a red heart"""
    c = 0 if f < 3 else 1 if f < 5 else 2; cols = ((LAVA[4], LAVA[5], LAVA[5], LAVA[6], LAVA[6]), (LAVA[2], LAVA[3], LAVA[4], LAVA[5], LAVA[6]), (LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[6]))[c]      # inside the white fans they are white-hot too
    if F.any(): steps_(lay, np.clip(F, 0, 1), (.04, .24, .44, .64, .84), cols, rim=(LAVA[3], LAVA[1], LAVA[0])[c], soft=.6, speck=8)


def area_streak(lay, G):
    if G.max() > .2: steps_(lay, np.clip(G, 0, 1), (.20, .55), (LAVA[3], LAVA[4]), soft=.4, speck=3)


# ------------------------------------------------------------------------------------------------ cast: the boulder forms on her hand and she slams it down
def area_cast(d, f):
    """0-3 threads of melt and black crumbs run into the hand she raises and grow into a white-hot boulder that crusts over; 4 she slams it down beside her; 5-8 the hand burns out"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; x, y = M.area_hand(d, f); st.mark('caster_feet', FX, FY); st.mark('emission', x, y); sg = 1 if x >= FX else -1
    U = M.area_body(d.name, 6, 'rise') if f < 4 else M.area_body(d.name); hand = (XX - x) ** 2 + (YY - y) ** 2 <= 81
    if f <= 3:
        tx, ty = M.area_hand(d, 3); R_ = np.random.default_rng(33)
        for i in range(20):
            b, r, o = R_.uniform(0, 2 * math.pi), R_.uniform(17, 30), R_.uniform(-1.0, 1.2); q = (f - o) / 2.4
            if not 0 <= q < 1: continue
            if (math.cos(b) * (FX - tx) + math.sin(b) * (FY - 24 - ty)) > 0: b += math.pi                      # they come out of the open air, never out of her body
            P = [(tx + math.cos(b + 1.3 * v) * (r * (1 - v ** 1.4) + 2), ty + math.sin(b + 1.3 * v) * (r * (1 - v ** 1.4) + 2) * .8) for v in (q, max(0, q - .14), max(0, q - .28))]
            if any(U[int(round(v)), int(round(u))] and math.hypot(u - x, v - y) > 9 for u, v in P): continue
            if i % 3 == 0: lay.px(*P[0], BAS6[3 if q < .5 else 4], 2)
            else: lay.line([P[2], P[1], P[0]], LAVA[2 if q < .35 else 3 if q < .75 else 4], 1); lay.px(*P[0], LAVA[4 if q < .5 else 5], 1)
        s = (3.4, 5.0, 6.4, 7.2)[f] * (1 if d.away else .85); cx, cy = x + sg * 2, y - s * .8; t = area_Lay()
        G = licks8(f, 8, [(cx - s * .5, cy - s * .1, -1.95, s * 1.6, s * .8, .4, 0, 1.5, 0, .10), (cx + s * .5, cy - s * .1, -1.2, s * 1.8, s * .8, -.4, 2, 1.5, 0, .10), (cx, cy - s * .3, -1.57 + .2 * sg, s * 2.1, s, .1, 4, 1.6, 0, .10)], 7, .34, .25, .6)
        G = np.maximum(G, 1.5 * blob(cx, cy, s * 1.3, s * 1.3, .6) * (.9, .7, .45, .25)[f]); burn(t, G * (.55, .8, .95, 1.0)[f], FB, speck=5)
        BOULDER.draw(t, cx, cy, s, d.spin(angle(-10) - .5 * (3 - f)) @ BASE, GLOW[f], apart=APART[f], cols=BAS6); t.a[U & ~hand] = 0; lay.put_rgba(t.a, 0, 0)
    if f == 4:                                                         # slammed down: the boulder with its torn fire on the way from her hand to the ground beside it
        P = area_land(d); t = area_Lay(); hx_, hy_ = P[13]; G = M.comet(P[13:2:-1], 7.0, 1.6, f, 7); burn(t, G, FB, speck=5)
        BOULDER.draw(t, hx_, hy_, 7.0, d.spin(angle(-4)) @ BASE, 1.45, cols=BAS6); t.a[U & ~hand] = 0; (st.front if hy_ > FY + 2 else lay).put_rgba(t.a, 0, 0); st.mark('boulder', hx_, hy_)
    if 4 <= f <= 8:                                                    # the hand that slammed it burns on for a moment
        h = (.95, .74, .52, .32, .14)[f - 4]; X, Y = d.hand
        G = licks8(f, 8, [(X - 2.5, Y + 2, -1.95, 11 * h, 5.2 * h, .5, 0, 1.6, 0, .1), (X + 2.5, Y + 2, -1.2, 10 * h, 5.2 * h, -.5, 2, 1.6, 0, .1)], 9, .3, .3, .6); G[U & ~hand] = 0; burn(lay, G, FB, speck=4)
    st.pool(x, y, (12, 15, 19, 22, 20, 14, 10, 6, 4)[f], area_WARM, (.16, .24, .32, .38, .32, .20, .11, .06, .03)[f]); return st


# ------------------------------------------------------------------------------------------------ quake: it strikes, the trenches run round her and out to the rim, the rim opens (per direction)
@lru_cache(None)
def area_quake_dust(dn):
    P = Puffs(); x1, y1 = area_land(Dir(dn))[-1]; s_ = area_bstart(dn)
    P.add(0, x1, y1 - 2, 0, -1.3, 5, 13, 1.6, 5.5, 1.3, .30, .84, .30, seed=3, tear=.40)
    for i, (deg, R, sz, sd, *_) in enumerate(area_BOULDERS):
        b0 = (s_[i] - 14) / 36 + .4
        if b0 < area_NQ and sz > 5: a = math.radians(deg); x, y = ground(FX, FY, R + 2, a); P.add(b0, x, y, math.cos(a) * 1.8, math.sin(a) * .9, 2, 4 + sz * .35, 1.5, 4.0, 0, .3, .8, .18, seed=sd, tear=.50)
    return P


@lru_cache(None)
def area_smash(dn):
    """gulps of melt the strike throws out, away from her"""
    x1, y1 = area_land(Dir(dn))[-1]; o = math.atan2((y1 - FY) / K, x1 - FX); r = np.random.default_rng(6)
    return tuple((o + b, ap, out, w, b0, dur) for b, ap, out, w, b0, dur in ((-1.0, 14, 24, 4.6, 0, 3.4), (-.45, 20, 32, 5.4, 0, 3.8), (.1, 17, 36, 5.0, .3, 3.6), (.6, 12, 28, 4.4, .2, 3.2), (1.1, 10, 20, 3.8, .5, 3.0)))


def area_quake(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); x1, y1 = area_land(d)[-1]; st.mark('impact_center', x1, y1); A = area_arrive(d.name); s_ = area_bstart(d.name)
    reach = 14 + 36 * f; o = np.clip((reach - A) / 14, 0, 1); h = 1.55 - .55 * np.clip((reach - A) / 60, 0, 1); 
    area_crack(st.ground, o, h); st.pool(x1, y1, 44, area_WARM, (.55, .44, .32, .24, .18, .14)[f]); st.pool(FX, FY, 70, (255, 96, 26), .05 + .03 * f)
    if f >= 3:                                                         # the rim glows where it has opened
        for a_, xx, yy in area_tips(): k = float(np.clip((reach - A[int(yy), int(xx)]) / 30, 0, 1)); st.pool(xx, yy, 36, (255, 100, 30), .26 * k)
    lay = st.front if y1 > FY + 2 else st.back
    if f < 3:                                                          # the strike: white-hot, it bursts up and away from her, the boulder breaks
        out = math.atan2(y1 - FY + 10, x1 - FX); u = (.9, 1.12, 1.2)[f]; G = blob(x1, y1 - 6, 13 * u, 9 * u, .5) * (1.3, 1.05, .6)[f]
        for b, l, rw, bd in ((-1.1, 22, 5.0, -.3), (-.45, 32, 6.2, -.1), (.2, 29, 5.8, .15), (.85, 20, 4.8, .3), (out + math.pi / 2, 18, 5.0, 0)):
            px, py = x1, y1 - 4; l *= u; n = 7
            for i in range(n): e = i / n; a_ = -math.pi / 2 + b + bd * e * 1.5 if b < 3 else b - math.pi / 2 + bd * e; qx, qy = px + math.cos(a_) * l / n, py + math.sin(a_) * l / n; G = np.maximum(G, segm(px, py, qx, qy, rw * (1 - e) ** 1.2 + .3, rw * (1 - e - 1 / n) ** 1.2 + .1) * (1.3 - .8 * e) * (1.0, .9, .55)[f]); px, py = qx, qy
        G[M.area_clear()] = 0; burn(lay, G * 1.4, FB, speck=5)
        if f < 2: BOULDER.draw(lay, x1, y1 - 5 + 2 * f, 7.0 - 1.5 * f, d.spin(angle(-2)) @ BASE, (1.9, 1.7)[f], apart=(.25, .85)[f], cols=BAS6)
    Fb, Ff = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); area_gulps(st, Fb, Ff, f, area_smash(d.name), 0, x1, y1 - 3, splash=2.2)
    area_melt(st.back, Fb, .8); area_melt(st.debris if y1 > FY + 2 else st.back, Ff, .8)
    area_quake_dust(d.name).draw(st.back, f, fire=[], smoke=M.DUSTY, rim=None, where=YY < FY); area_quake_dust(d.name).draw(st.dissipate, f, fire=[], smoke=M.DUSTY, rim=None, where=YY >= FY)
    area_boulders(st, st.residue, st.debris, lambda i: .35 * clamp((reach - s_[i]) / 40), 1.1)
    E = []; r = np.random.default_rng(9)
    for i in range(22):                                                # sparks out of the strike
        b = -math.pi / 2 + r.uniform(-1.4, 1.4); v = r.uniform(3, 7); t = f + r.uniform(0, 1.2)
        if t < 4: x, y = x1 + math.cos(b) * v * t, y1 + math.sin(b) * v * t + .7 * t * t; E.append((x, y, math.cos(b) * v, math.sin(b) * v + 1.4 * t, t / 4, 2 if i % 3 == 0 else 1))
    embers(st.debris, E); return M.area_finish(st)


# ------------------------------------------------------------------------------------------------ erupt: the rim bursts, a wall of melt fountains up all round ('any')
@lru_cache(None)
def area_sim():
    """the fire of the bursts behind her line and in front of it, simulated once each; it is fed by the fans of area_wall"""
    F = [Fluid(17 + q, rise=.28, cool=.84, burn=.016, curl=.6, drag=.955, turb=1.1, fade=.91, press=.8, weight=-.08) for q in (0, 1)]; DB, DF = Puffs(), Puffs(); out = []; C = M.area_clear(); rho, th = polar(FX, FY, K)
    for a, x, y in area_tips(): M.surge(DB, DF, 1, x, y, 6, 3.0, 5.0, 12, 9, seed=int(a * 10) % 97 + 9)
    for f in range(area_NX):
        for q in (0, 1):
            if f < 5:
                m = area_wall(min(f, 3))[q] * (1, 1, .8, .55, .35)[f]
                F[q].emit(m, heat=(2.0, 1.85, 1.45, 1.1, .85)[f], smoke=(0, .35, .7, .9, .9)[f], mix=0, rough=.25 if f else 0); F[q].steer(np.clip(m * 3, 0, 1), np.cos(th) * 4.5, (-8, -5, -3, -1.5, -1)[f] * (1 if q == 0 else .7) + np.sin(th) * 2.0, .8)
            F[q].cool = (.84 if f < 3 else .74 if f < 7 else .60) - (.04 if q else 0); F[q].heat[C] = 0; F[q].step()
        out.append((F[0].heat.copy(), F[1].heat.copy(), F[0].smoke.copy(), F[1].smoke.copy()))
    return out, DB, DF


@lru_cache(None)
def area_chips():
    """lumps of lava thrown out of the rim: real arcs, a bounce, then they lie there glowing"""
    D = M.Debris(g=2.4, bounce=.30); r = np.random.default_rng(5)
    for i in range(16):
        a = 2 * math.pi * (i + r.uniform(-.3, .3)) / 16 + .15; x, y = ground(FX, FY, area_RIM + 2, a); D.add(r.uniform(0, 2.5), x, y, a, r.uniform(1.6, 2.8), r.uniform(8, 11), r.uniform(3.0, 4.8), seed=i, z=r.uniform(8, 20))
    return D


def area_rocks(st, f, heat, sink=0.0):
    for q in sorted(area_chips().S, key=lambda q: q['T'][min(59, max(0, int(f - q['f'])))][1]):
        if f < q['f']: continue
        x, y, z, ph = q['T'][min(59, int(f - q['f']))]; s = q['size'] * (1 - sink * (.8 + .4 * (q['seed'] % 3) / 3))
        if s < 1.5: continue
        k = 1 - min(.55, z / 110); st.shade(x + 1, y + 1, s * 1.1 * k, s * .5 * k)
        CHIP.draw(st.back if y < FY - 2 else st.debris, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), heat * (1.25 if z > 1 else 1), which=[q['seed'] % 8], cols=BAS6)


def area_smoke(lay, S, h, f):
    """the smoke the burst leaves: charcoal and torn, it thins from the edges"""
    S = np.clip(S * (1.25 - .05 * f) - .15 * np.clip(h, 0, 1), 0, 1.2)
    if S.max() > .25: cloud_(lay, torn(S, f * .07), SMK if f < 12 else [SMK[1], SMK[2], SMK[3], SMK[4], SMK[4]], cut=.32 + .025 * max(0, f - 6), speck=45, soft=1.1)


def area_flame(cv, h, f):
    """the fire of the burst: white-hot, then it breaks into orange licks (no dark red lumps)"""
    if f < 4: steps_(cv, h, (.14, .24, .36, .50, .66, .84, 1.05, 1.3), FIRE[1:], soft=1.0, speck=14)
    else: steps_(cv, h, (.30 + .02 * (f - 4), .42, .56, .72, .92, 1.15), FIRE[3:], soft=1.2, speck=24)


def area_glow(T):
    """the heat of the trenches after the burst: a slow pulse runs out along them (period = the residue loop)"""
    return .62 + .20 * np.sin(2 * math.pi * T / area_NR - area_arrive(None) / 9)


@lru_cache(None)
def area_wall(f):
    """the bursts (erupt 0-3): at the end of each trench a big fan of white-hot fire, high behind her, low in front, leaning out; along the torn rim between them only low broken flames"""
    B, Fr = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); r = np.random.default_rng(77); C = M.area_clear(); pf = (.6, 1.0, 1.08, .78)[f]; hot = (1.25, 1.15, .95, .70)[f]
    def tongue(L, x, y, hh, ww, ang, bd):
        px, py = x, y + 1; m = 7
        for e_ in range(m): e = e_ / m; a_ = ang + bd * e * 1.5; qx, qy = px + math.cos(a_) * hh / m, py + math.sin(a_) * hh / m; np.maximum(L, segm(px, py, qx, qy, ww * .6 * (1 - e) ** 1.05 + .3, ww * .6 * (1 - e - 1 / m) ** 1.05 + .1) * (1.25 - .75 * e) * hot, out=L); px, py = qx, qy
    for a, x0, y0 in area_tips():
        s = math.sin(a); Hk = 44 - 20 * s; L = Fr if s > .15 else B
        for i in range(9):
            e = (i - 4) / 4 + r.uniform(-.1, .1); x, y = x0 - math.sin(a) * e * 10, y0 + math.cos(a) * e * 10 * K
            tongue(L, x, y, Hk * (1 - .42 * abs(e)) * r.uniform(.72, 1.15) * pf, r.uniform(8, 11.5) * (1 - .25 * abs(e)), -math.pi / 2 + e * (.55 + .1 * f) + math.cos(a) * .2, r.uniform(-.3, .3))
    for Ln in area_web()[3]:
        if Ln['kind'] != 'rim': continue
        for (x, y) in Ln['P'][2::2]:
            if r.random() < .55: tongue(Fr if y > FY + 8 else B, x, y, r.uniform(6, 13) * pf, r.uniform(5, 7), -math.pi / 2 + r.uniform(-.3, .3), r.uniform(-.3, .3))
    B[C] = 0; Fr[C] = 0; return B, Fr


def area_rimlight(st, k, b=0.0):
    for j, (a, x, y) in enumerate(area_tips()): st.pool(x, y, 42, (255, 100, 30), k * 1.25 * (1 + b * math.sin(j * 2.1)))
    for j, Ln in enumerate(L for L in area_web()[3] if L['kind'] == 'rim'): x, y = Ln['P'][len(Ln['P']) // 2]; st.pool(x, y, 26, (255, 100, 30), k * .8 * (1 + b * math.sin(j * 1.3)))


def area_erupt(f):
    st = Stage(); st.mark('caster_feet', FX, FY); heat, DB, DF = area_sim(); hb, hf, sb, sf = heat[f]; w = clamp(1 - f / 16)
    area_rimlight(st, .26 * w ** 1.2 + .14); st.pool(FX, FY - 6, 120, (255, 110, 34), .10 * w + .04); area_stain(st, clamp((f + 1) / 4))
    u = clamp((f - 3) / 13); hc = lerp(1.5, 1.0, clamp(f / 3)) * (1 - u) + area_glow(f - area_NX) * u; on = area_crack(st.ground, 1.0, hc)
    if f >= 5: area_crust(st.ground, on & area_isrim(), f - area_NX, hc + .30 * clamp((f - 5) / 10))                 # the crust closes over the melt of the rim
    area_fires(st, f - area_NX, clamp((f - 13) / 7))
    DB.draw(st.back, f, fire=[], smoke=M.DUSTY, rim=None)
    g = lerp(.35, 1.0, back(clamp((f + .6) / 3.2), 1.6)) - .1 * clamp((f - 12) / 6); area_boulders(st, st.residue, st.debris, g, lerp(1.2, .62, clamp((f - 4) / 12)))
    area_smoke(st.back, sb, hb, f); area_flame(st.back, hb, f)
    if f < 4: wb, wf = area_wall(f); burn(st.back, wb, FB, speck=5)
    Fb, Ff = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); TR = {False: np.zeros((H, W), np.float32), True: np.zeros((H, W), np.float32)}; area_gulps(st, Fb, Ff, f, area_jets(), area_RIM, splash=8.0, cool=.6, tail=.2, trail=TR)
    area_streak(st.back, TR[False]); area_cooling(st.back, Fb, f); area_rocks(st, f, lerp(1.2, .52, clamp((f - 2) / 16)))
    area_smoke(st.front, sf, hf, f); area_flame(st.front, hf, f); f < 4 and burn(st.front, area_wall(f)[1], FB, speck=5); area_streak(st.front, TR[True]); area_cooling(st.front, Ff, f); DF.draw(st.dissipate, f, fire=[], smoke=M.DUSTY, rim=None)
    if f < 2: st.flash.put(np.hypot(_gx - FX, (_gy - FY + 12) / K) < (104, 118)[f], (66, 30, 10) if f == 0 else (30, 12, 4))
    r = np.random.default_rng(16); E = []
    for i in range(44):                                                # sparks
        b = r.uniform(0, 2 * math.pi); v = r.uniform(4, 8); b0 = r.uniform(0, 4); l = r.uniform(5, 9); t = f - b0
        if 0 <= t < l: x0, y0 = ground(FX, FY, area_RIM + r.uniform(-4, 4), b); x, y = x0 + math.cos(b) * v * t * .5, y0 - v * t + .45 * t * t; E.append((x, y, math.cos(b) * v * .5, -v + .9 * t, t / l, 2 if i % 3 == 0 else 1))
    embers(st.debris, E); return M.area_finish(st)


# ------------------------------------------------------------------------------------------------ what stays: a ring river of moving crust, glowing trenches, the blocks round it ('any')
area_FIRES = ((-152, 16, 0), (-100, 17, 1), (-38, 15, 2), (30, 11, 3), (112, 8, 4), (-136, 9, 5), (-56, 8, 6))      # small fires left on the rim: angle, height, seed
def area_fires(st, T, fire):
    for deg, L, j in area_FIRES:
        x, y = ground(FX, FY, area_RIM, math.radians(deg)); hh = tuft(T % area_NR, area_NR, x, y, L * fire * (1 + .10 * math.sin(2 * math.pi * T / area_NR * 2 + j)), j, 1.6)
        if hh is not None: burn(st.back if math.sin(math.radians(deg)) < .1 else st.front, hh, FB, speck=6)


def area_onrim(r):
    """an angle on one of the torn arcs of the rim (not in the gaps)"""
    k = int(r.integers(len(area_ARMS))); deg, sd, am, ap = area_ARMS[k]; return math.radians(deg) + r.uniform(-am * .85, ap * .85)


def area_rest(st, T, heat, open_=1.0, g=.9, sink=0.0, fire=1.0, rel=None, stop=None):
    b = .5 + .5 * math.sin(2 * math.pi * T / area_NR); hm = float(np.max(heat))
    if hm > .08: area_rimlight(st, (.12 + .04 * b) * min(1, hm * 1.4), .15); st.pool(FX, FY, 50, (255, 96, 26), .05 * min(1, hm * 1.4))
    area_stain(st, min(1, open_ * 1.3)); A = area_arrive(None)
    o = open_ if open_ >= 1 else np.where(area_isrim(), open_ ** .8, np.clip((open_ * 200 - A) / 24, 0, 1))      # closing: the trenches from their tips, the rim thins all round
    on = area_crack(st.ground, o, heat); m = on & area_isrim(); area_crust(st.ground, m, T, heat + .30 * min(1, hm / .6))
    area_rocks(st, 60, .52 * hm / .82 if hm > 0 else 0, sink); area_boulders(st, st.residue, st.debris, g, .62 * min(1, hm / .62))
    if fire > .08:
        area_fires(st, T, fire)
        for i, a, l, r in cyc(T, area_NR, 9, (4, 6), 21, rel, stop):    # bubbles rise in the melt and burst
            q = area_onrim(r); x, y = ground(FX, FY, area_RIM + r.uniform(-2, 2), q); k = a / l; s = 1.2 + 1.6 * k
            if k < .7: st.ground.disc(x, y - s * .3, s, s * .75, LAVA[4]); st.ground.px(x - s * .4, y - s * .7, LAVA[6], 1)
            else: st.ground.put(((XX - x) ** 2 + ((YY - y) / .75) ** 2 < (s + 1) ** 2) & ((XX - x) ** 2 + ((YY - y) / .75) ** 2 >= s * s), LAVA[5])
        E = []
        for i, a, l, r in cyc(T, area_NR, 14, (7, 11), 15, rel, stop): q, e = area_onrim(r), area_RIM + r.uniform(-4, 4); x, y = ground(FX, FY, e, q); v = r.uniform(1.8, 3.2); E.append((x + 2.2 * math.sin(a * .7 + i), y - v * a, 0, -v * .9, a / l, 2 if i % 3 == 0 else 1))
        embers(st.debris, E)


def area_residue(T):
    st = Stage(); st.mark('caster_feet', FX, FY); area_rest(st, T, area_glow(T), rel=-area_NR); return M.area_finish(st)


@lru_cache(None)
def area_sink_dust():
    P = Puffs()
    for i, (deg, R, sz, sd, *_) in enumerate(area_BOULDERS):
        if sz > 5: a = math.radians(deg); x, y = ground(FX, FY, R + 2, a); P.add(1 + i % 3, x, y, math.cos(a) * 1.6, math.sin(a) * .8, 2, 4 + sz * .35, 1.6, 4.5, 0, .3, .80, .16, seed=sd + 1, tear=.55)
    return P


def area_end(f):
    """the crust closes and goes dark, the trenches close from the tips inward, the blocks sink back, the lumps crumble"""
    st = Stage(); st.mark('caster_feet', FX, FY); k = (f + 1) / area_NE
    area_rest(st, f, np.maximum(0, area_glow(f) - .95 * k), 1 - .9 * clamp((k - .25) / .7), .9 * (1 - clamp((k - .05) / .6)), clamp((k - .30) / .55), clamp(1 - k * 2.4), stop=1)
    area_sink_dust().draw(st.back, f, fire=[], smoke=M.DUSTY, rim=None, where=YY < FY); area_sink_dust().draw(st.dissipate, f, fire=[], smoke=M.DUSTY, rim=None, where=YY >= FY)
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
    for j, (da, r) in enumerate(((8, 132), (174, 132), (-30, 134), (-150, 132), (64, 126), (116, 128))):      # preview only: slimes just outside the ring
        b = math.radians(da); x, y = FX + math.cos(b) * r, FY + math.sin(b) * r * K; E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(36)]
    t2 = area_T1 + area_NX * 50; t3 = t2 + area_NR * 50 * 2
    return {'len': t3 + area_NE * 60 + 150, 'moments': [100, 222, 272, 322, 372, 472, 572, 622, 722, 872, 1172, 1772, 3000], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1500, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'quake', 'at': area_T0}, {'part': 'erupt', 'at': area_T1, 'any': True}, {'part': 'residue', 'at': t2, 'until': t3, 'any': True}, {'part': 'residue_end', 'at': t3, 'any': True}]}


def area_meta(d, phase):
    foot = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast':
        x1, y1 = area_land(d)[-1]
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release'), (5, 'impact', {'starts_part': 'quake'})], 'impact_offset_from_feet': [round(x1 - FX), round(y1 - FY)],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). A magma boulder forms on her raised hand; on frame 4 she slams it down beside her hand. Start the part quake on frame 5 (272 ms after the cast), where it strikes.'}
    if phase == 'quake':
        return {'origin': 'caster_feet', 'next': 'erupt', 'ground_footprint': foot, 'events': [(0, 'impact'), (1, 'damage_pulse', {'stage': 1, 'radius_px': 26}), (2, 'damage_pulse', {'stage': 2, 'radius_px': 52}), (4, 'damage_pulse', {'stage': 3, 'radius_px': 78}), (5, 'rim_open')],
                'note': 'drawn for each direction: the trenches start where the boulder struck (beside her hand), run round her both ways and out to the rim, and the rim opens; the blocks begin to rise. Then erupt (572 ms after the cast).'}
    if phase == 'erupt':
        return {'origin': 'caster_feet', 'next': 'residue', 'ground_footprint': foot, 'events': [(0, 'eruption'), (0, 'damage_pulse', {'stage': 4, 'radius_px': area_R}), (16, 'fire_out')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [0, 3]},
                'note': 'drawn once for every facing. The game hits its four stages 0.21, 0.36, 0.51 and 0.66 s after the cast; to match the picture use 0.32 s (26 px), 0.37 s (52 px), 0.47 s (78 px) and 0.57 s (the rim bursts, 104 px). '
                        'The layer flash (frames 0-1) may be left out. Nothing is drawn on her or within 14 px of her feet.'}
    if phase == 'residue':
        return {'origin': 'caster_feet', 'next': 'residue_end', 'ground_footprint': foot, 'events': [], 'note': 'seamless loop of 800 ms: five torn arcs of melt with moving crust, glowing trenches, basalt boulders in clusters round them. Play it as long as the effect should stay, then residue_end.'}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'cooling'), (area_NE - 1, 'ground_clear')], 'note': 'the crust closes and cools, the trenches close, the boulders sink back (60 ms a frame).'}


VIEW['area'] = ((360, 300), lambda dn: (180, 176))
