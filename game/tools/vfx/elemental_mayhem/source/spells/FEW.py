"""FEW - Steam Explosion (the game: steam burst). Tier 3 projectile, 210 px/s, up to 160 px. Fire and water sealed in stone: black volcanic shards and drops of water run into her open hand
and lock into one faceted bomb with glowing seams. She throws it; it flies low and tumbles, its seams hiss out thin jets of steam, water drips off it and boils away under it, a torn steam trail
(peach where it is hot, white and lilac when it cools) stays behind. On the hit the light breaks out through the cracks for a moment, then the pressure lets go: one sphere of ash-steam lobes,
the bomb's own plates ride on its skin and are flung out, hot shards and scalding drops fly, a low ring of steam runs over the ground (the 54 px blast). The plates land and stay on a damp,
scorched patch with glowing cracks; wisps of steam rise from them and from the ground.
Parts: launch (her hand > flight path) > fly_start > fly (loop, the game moves it) > impact > residue (loop) > residue_end. Bomb, shadow and trail are separate layers."""
import FE
from FE import Cinder
from FW import Cloud, CROSS
from WWW import drop, AQ, isl, flat
from E import hold, way
from fire8 import embers
from dirs import *
from sim import rotm, stone as simstone

ID, NAME, TIER = 'FEW', 'Steam Explosion', 3
N, NL, NS, NI, NR, NE_ = 12, 9, 6, 18, 16, 12                          # frames of fly (one loop = .60 s), launch, fly_start, impact, residue, residue_end
SPEED, STEP = 210., 10.5
DELAY, OVER, GO = 260, 450, 4.6                                        # the game's projectile starts at her feet after 260 ms; at 450 ms (end of launch) the game takes over; frame in which it leaves her hand
AHEAD = SPEED * (OVER - DELAY) / 1000                                  # 39.9 px
SZ, Z0, HS = 13.5, 25.0, 8.0                                           # size of the bomb (about 30 px across), height of its middle in flight, its size on her hand
LOOP, END = 111, 5                                                     # time of the loop's frame 0 (= 6 frames after the handover, mod N); loop frame after which it bursts in the preview (155.4 px)
PH = {'launch': (NL, 50, False), 'fly_start': (NS, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'residue': (NR, 80, True, 'any'), 'residue_end': (NE_, 60, False, 'any')}      # the burst is a sphere: the same in every direction
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((350, 340), lambda dn: (round(175 - DIRS[dn][0] * 122), round(196 - DIRS[dn][1] * (104 if DIRS[dn][1] < 0 else 120))))}

P_ = lambda *c: [hx(x) for x in c]
ROCKC = P_('#0e0a17', '#1a1526', '#2a2338', '#3f364e', '#5d556c', '#918ea4')      # black volcanic stone, wet: a cold sheen on the lit planes (the original)
SHEEN = hx('#c3c1d0')
HOTS = P_('#c2331f', '#ee641f', '#ffa33a', '#ffdf88', '#fffdf0')                  # light out of the cracks
ASHC = P_('#4a4158', '#766c84', '#aaa1b2', '#dad3d8', '#fbf6ee')                  # steam full of rock dust: cool
ASHW = P_('#7c3d4a', '#bd6b5c', '#eba882', '#ffdcb8', '#fffaf0')                  # hot: salmon and peach
ASHH = P_('#b8301c', '#e8562a', '#fb8a3c', '#ffbb63', '#ffe3a0', '#fff8dc')       # the fire still in it
RIMA = (hx('#6e1d22'), hx('#5c2a3c'), hx('#2f2840'))
WET = hx('#2a1a3c')
BASE = rotm(.45, .35, .25)
BOMB = Cinder(13, (((0, 0, 0), .95, 14), ((.42, -.30, .30), .50, 9), ((-.44, .30, .24), .48, 9), ((.12, .46, -.40), .46, 8), ((-.30, -.40, -.36), .42, 8)), 8)
FREE = {'S': 2.0, 'SE': 1.5, 'SW': 1.5}              # toward the viewer the trail begins later: no steam in front of her


class Ash(Cloud):
    """FW's billows, painted in the dusty steam of the original"""
    def paint(s, lay, m, T=0., warm=0.):
        if not m.any(): return
        g = lambda a, k: cv2.GaussianBlur(np.where(m, a, 0).astype(np.float32), (0, 0), k) / (cv2.GaussianBlur(m.astype(np.float32), (0, 0), k) + 1e-3)
        nx, ny, nz = g(s.nx, .8), g(s.ny, .8), g(s.nz, .8); nr = np.where(m, s.near, 0); ao = np.clip((nr - g(nr, 3.5)) * .045, -.30, .16); L = -.46 * nx - .74 * ny + .10 * (nz - .6) + 1.2 * ao; t = np.clip(.56 + .62 * L, .03, .999); h = g(s.h, 2.0) + warm - .30 * L + .10 * wavp(81, _gx / 13, _gy / 11, 64, 64)
        a, b = m & (h > .70), m & (h > .22); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIMA[2]); o = cv2.dilate(b.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o & ~cv2.dilate((m & ~b).astype(np.uint8), CROSS).astype(bool), RIMA[1]); o = cv2.dilate(a.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o, RIMA[0])
        flat(lay, m, t, ASHC, .6, 9, keep=m & ~b); flat(lay, m, np.clip(t + .02, 0, .999), ASHW, .6, 9, keep=b & ~a); flat(lay, m, np.clip(t + .08, 0, .999), ASHH, .6, 9, keep=a)


def head(C, x, y, r, near, heat, z, a, i, n=4, sq=1.0):
    """one billow with smaller heads rolling over it: light tops, flat underside"""
    C.add(x, y, r, r * .92 * sq, near, heat, z)
    for j in range(n if r > 4 else 2): e = a + j * 2 * math.pi / n + .5 * math.sin(i + j * 2.4); q = (.52, .66, .44, .58, .38)[(i + j) % 5]; C.add(x + math.cos(e) * r * .70, y + math.sin(e) * r * .55 - r * .18, r * q, r * q * sq, near + 1.2 * math.sin(e), heat + .10 * math.sin(e), z)


def sheen(lay, res):
    """wet stone: the biggest lit planes get a cold sheen in their middle"""
    if res is None: return
    x0, y0, on = res; h, w = on.shape; a = lay.a[max(0, y0):y0 + h, max(0, x0):x0 + w]; o = on[max(0, -y0):, max(0, -x0):][:a.shape[0], :a.shape[1]]; m = o & np.all(a[..., :3] == ROCKC[5], -1)
    m = cv2.erode(m.astype(np.uint8), CROSS).astype(bool); lay.put(m, SHEEN, max(0, x0), max(0, y0))


# ------------------------------------------------------------------------------------------------ its way
def bob(t): return Z0 + 2.2 * math.sin(2 * math.pi * (t - NL) / N)


def grip(d, f, s):
    """middle of the bomb on her open hand. Facing north the hand is above her head: it sits beside it"""
    x, y = hold(d, f, s * 1.05); return (x - .7 * s, y + .1 * s) if d.name == 'N' else (x, y)


def pos(d, t):
    """middle of the bomb and its ground point on the canvas of her feet, t frames after the cast began"""
    if t >= NL: x, y = d.P(AHEAD + STEP * (t - NL)); return x, y - bob(t), x, y
    if t <= GO: x, y = grip(d, min(4, t), HS); gx, gy = d.P(14); return x, y, gx, gy
    x0, y0 = grip(d, 4, HS); return way(d, (t - GO) / (NL - GO), x0, y0, Z0, AHEAD, bow=7.0, drop=1.3)


def angle(T): return 2 * math.pi * (T % N) / N


def heat(T): return .74 + .08 * math.sin(2 * math.pi * 3 * T / N)


# ------------------------------------------------------------------------------------------------ steam behind it
def trail(st, d, t, T, o, rel=None, lay=None, face=False, k=1.0):
    """billows left behind in the air: born at the bomb, they slow down, swell, rise, cool from peach to white and tear. o = shift from the canvas of her feet to this canvas"""
    lay = lay or st.trail; C = Ash(); free = GO + .4 + FREE.get(d.name, 0)
    for i, a, l, r in cyc(T, N, 14, (6.5, 9.6), 61, rel):
        tb = t - a
        if tb < free: continue
        q = a / l; x, y, gx, gy = pos(d, tb); side = r.uniform(-1, 1); big = (1.15, .55, .90, .45, 1.0, .70, .80)[i % 7]
        du, dv, dz = 6 * (1 - math.exp(-a / 2.2)), side * (2.0 + 3.0 * a ** .8), (1.2 + .8 * big) * a + .10 * a * a - 2 * side * side; X, Y = d.P(du, dv, dz); X, Y = x + X - FX + o[0], y + Y - FY + o[1]
        R_ = (2.4 + 7.4 * big * min(1, a / 3.0) ** .7) * (1 - .78 * clamp((q - .60) / .40) ** 1.3) * k
        if R_ < 1.6: continue
        hx_, hy_ = FX + o[0], FY + o[1]
        if not d.away and (math.hypot((X - hx_) / (R_ + 9), (Y - hy_ + 40) / (R_ + 8)) < 1 or d.near and math.hypot((X - hx_) / (R_ + 11), (Y - hy_ + 18) / (R_ + 16)) < 1): continue      # nothing over her face, toward the viewer nothing over her chest
        hgy = gy + o[1] + d.P(du, dv)[1] - FY; head(C, X, Y, R_, .55 * (hgy - FY) + .1 * dz, 1.25 - 1.45 * q ** .85 - .15 * (i % 2), 30 + dz, r.uniform(0, 6.28), i)
        if R_ > 4 and q < .8: st.shade(gx + o[0] + d.P(du, dv)[0] - FX, hgy + 1, R_ * .9, R_ * .42, .16)
    m = C.mask(10); C.paint(lay, m, T); return C, m


def hiss(st, d, x, y, s, T, rel=None, k=1.0):
    """thin jets of steam that hiss out of the seams and are left behind: they bend back along the way"""
    B, F = Ash(), Ash(); bx, by = d.P(-1) ; bx, by = bx - FX, by - FY
    for i, a, l, r in cyc(T, N, 7, (2.8, 3.8), 71, rel):
        e = r.uniform(0, 6.28); ex, ey = math.cos(e), math.sin(e) * .85 - .25; q = a / l; C = B if ey < -.1 or (ex * d.dx + ey * d.dy) < -.4 else F
        for j in range(5):
            aj = a - j * .42
            if aj < 0: continue
            reach = s * .90 + (3.0 + 3.4 * j) * min(1, aj * 1.4); X = x + ex * reach + bx * STEP * aj * .80; Y = y + ey * reach + by * STEP * aj * .80 - 1.4 * aj; w = (.95 + .50 * j) * k * (1 - .55 * q)
            if w > .7: C.add(X, Y, w * 1.3, w, 5 - j, .75 - .25 * j - .5 * q, 30)
    for C, lay in ((B, st.trail), (F, st.front)): m = C.mask(3); C.paint(lay, m, T, .2)


def drips(st, d, x, y, s, gz, T, o=(0, 0), rel=None):
    """water drips off its underside, falls and boils away on the ground in a little puff"""
    C = Ash(); bx, by = d.P(-1); bx, by = bx - FX, by - FY
    for i, a, l, r in cyc(T, N, 5, (5.0, 6.5), 83, rel):
        v = r.uniform(-.55, .55) * s; z0 = gz - s * .78; G = 2.8; tl = math.sqrt(2 * z0 / G); ox, oy = d.ax * v, d.ay * v
        if a < tl: z = z0 - .5 * G * a * a; drop(st.projectile, x + ox + bx * 1.2 * a, y + s * .78 + oy + (z0 - z), 1.5 if i % 2 else 1.2, bx * 1.2, G * a); continue
        b = a - tl; gx, gy = x + ox + bx * (1.2 * tl + STEP * b), y + oy + s * .78 + z0 + by * STEP * b       # landed: it stays in the world
        if b < 2.6: w = (1.4 + 1.3 * b) * (1 - .3 * b / 2.6); head(C, gx, gy - 1.5 - 2.2 * b, w * 1.2, 0, .1 - .3 * b, 2, i, i, 3, .9)
        if b < 1.2: st.ground.px(gx, gy + 1, AQ[5])
    m = C.mask(3); C.paint(st.trail, m, T)


def bomb(st, lay, d, x, y, s, T, h=None, apart=0.0, spin=None):
    res = BOMB.draw(lay, x, y, s, d.spin(angle(T) if spin is None else spin) @ BASE, heat(T) if h is None else h, apart=apart, cols=ROCKC); sheen(lay, res); return res


def glow(st, x, y, k=1.0): st.pool(x, y, 28, (255, 112, 36), .12 * k); st.pool(x, y, 14, (255, 160, 70), .08 * k)


def shadow(st, x, y, z, s=1.0): k = s * (1 - .25 * clamp((z - 12) / 30)); st.shade(x, y + 1, SZ * 1.1 * k, SZ * .52 * k, .26); st.shade(x, y + 1, SZ * .75 * k, SZ * .36 * k, .44)


def fly(st, d, T, rel=None):
    """the bomb on its way; the canvas hangs on its ground point"""
    t = T % N + LOOP if rel is None else T + NL + NS; X, Y, gx, gy = pos(d, t); o = (FX - gx, FY - gy); z = gy - Y; y = FY - z
    st.mark('projectile_ground', FX, FY); st.mark('shadow_center', FX, FY); st.mark('projectile_center', FX, y)
    glow(st, FX, FY); shadow(st, FX, FY, z); trail(st, d, t, T, o, rel=rel); drips(st, d, FX, y, SZ, z, T, o, rel); hiss(st, d, FX, y, SZ, T, rel); bomb(st, st.projectile, d, FX, y, SZ, T)
    return st


# ------------------------------------------------------------------------------------------------ the launch: out of her one hand
SIZES = (.36, .56, .74, .88, 1.0)


def launch(st, d, f):
    """0 - 3 black shards, drops of water and sparks run into her open hand and lock into the bomb; it hisses; 4 it lies on her stretched-out hand; 5 - 8 thrown, it swells, the trail begins"""
    st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); away = d.away; rl = st.cast_back if away else st.projectile; tl = st.cast_back if away else st.trail; T = f - NL - NS
    hx_, hy_ = d.hand_at(min(2, f)); sg = 1 if hx_ >= FX else -1
    if f < 5:
        s = HS * SIZES[f]; x, y = grip(d, f, s); r = np.random.default_rng(6); st.mark('projectile_center', x, y)
        for i in range(8):                                             # shards wind in and lock on
            t0 = -1.6 + .42 * i; u = clamp((f + 1 - t0) / 3.4)
            if u >= 1 or f + 1 < t0: continue
            a = i * 2.4 + u * 3.4; dist = 30 * (1 - u) ** 1.25 + s * .85
            if math.cos(a) * sg < -.35: a = math.pi - a
            simstone(rl, x + math.cos(a) * dist, y + math.sin(a) * dist * .8, 2.0 + (i % 3) * .7, rotm(u * 5 + i, u * 4, i), 40 + i, cols=ROCKC, flat=.7, long=1.3, crack=HOTS[1 + i % 2], edge=SHEEN)
        for i in range(12 if f < 4 else 0):                            # drops of water and sparks spiral in with them
            a, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(15, 28), -1.8 + 3.8 * i / 12; q = (f - b) / 2.4
            if not 0 <= q < 1 or math.cos(a) * sg < -.45: continue
            p = lambda q: (x + math.cos(a + 1.3 * q) * (r0 * (1 - q) + s * .7), y + math.sin(a + 1.3 * q) * (r0 * (1 - q) + s * .7) * .85); (X, Y), (X2, Y2) = p(q), p(max(0, q - .15))
            if i % 2: drop(rl, X, Y, 1.3, (X - X2) * 2, (Y - Y2) * 2)
            else: embers(rl, [(X, Y, (X - X2) * 2, (Y - Y2) * 2, .2 + .5 * q, 1)])
        C = Ash()                                                      # where fire meets water it hisses: a collar of steam on her hand, on the far side of the bomb
        for j in range(5 if f else 3): e = -math.pi / 2 + (j - 2) * .75 + .3 * math.sin(f * 1.7 + j); q = s * (.95 + .25 * (j % 2)) + 1.5 * f; head(C, x + math.cos(e) * q, y + math.sin(e) * q * .7 - 1, (2.4 + .5 * (j % 3)) * (.7 + .1 * f), 0, .75 - .1 * f, 30, j, j, 3)
        m = C.mask(4); C.paint(st.cast_back if away else st.back, m)
        bomb(st, rl, d, x, y, s, T, (1.7, 1.5, 1.35, 1.2, 1.12)[f], apart=(.85, .42, .16, .04, 0)[f], spin=angle(T) - .55 * (4 - f))
        k = (.55, .8, 1.0, .9, .8)[f]; st.pool(hx_ + sg * 3, hy_, 14 + 12 * k, (255, 130, 50), .42 * k)
        if f >= 3: hiss(st, d, x, y, s, T, None, .6)
        return st
    t = float(f); x, y, gx, gy = pos(d, t); p = (t - GO) / (NL - GO); s = lerp(HS, SZ, p ** 1.1); z = gy - y
    st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy)
    glow(st, gx, gy, .5 + .5 * p); shadow(st, gx, gy, z, s / SZ); trail(st, d, t, T, (0, 0), rel=-NL - NS + GO + .4, lay=tl, face=True)
    if f > 5: drips(st, d, x, y, s, z, T, (0, 0), -NL - NS + 5.5)
    hiss(st, d, x, y, s, T, -NL - NS + GO + .5, .8); bomb(st, rl, d, x, y, s, T)
    if f < 8:                                                          # the hand that threw it steams on for a moment
        C = Ash(); h = (1.0, .8, .55)[f - 5]
        for j in range(3): head(C, hx_ + sg * (1 + j * 1.6), hy_ - 2 - j * 2.5 * (f - 4), (2.6 - .4 * j) * h, 0, .2 - .2 * j, 30, j, j, 3)
        m = C.mask(3); C.paint(st.cast_back if away else st.cast, m)
    return st


# ------------------------------------------------------------------------------------------------ the blast (round 2): flash, a ring flung over the ground, fire inside billowing steam, shell plates on arcs
STEAM = P_('#aaa1b2', '#dad3d8', '#fbf6ee')                                       # cool steam: shadow, body, light (no outline)
WARM = P_('#c98a86', '#f0c2a2', '#fff1dc')                                        # the same, still hot
FIREB = P_('#c2331f', '#ee641f', '#ffa33a', '#ffdf88', '#fffdf0')                 # the fire inside it
_q = np.random.default_rng(91)
BILL = [(i * 2.39996 + .5, _q.uniform(.55, 1.15), _q.uniform(.35, 1.25), _q.uniform(.75, 1.2), _q.uniform(0, .8)) for i in range(13)]      # turn, out, up, size, delay
RUNS = (.55, 1.0, .75, 1.25, .62, .92, 1.15, .70, 1.05, .82)          # how far each plate flies
CRACKS = ((.25, 7, 34), (1.30, 9, 22), (2.30, 6, 38), (3.45, 8, 27), (4.45, 6, 31), (5.40, 10, 19))      # turn, px from the middle where it begins, length: no two alike, none through the middle
PLATES = [(i * 2.39996 + 1.1, (.70, .35, .05, .50, .20, .62, -.10, .42, .15, .30)[i], (8.5, 6.5, 7.5, 5.5, 9.0, 6.0, 7.0, 5.0, 6.8, 5.8)[i], 70 + i) for i in range(10)]


def rest(a, sd):
    """where a plate comes to lie: in the ring round the scorch"""
    r = 22 + 26 * RUNS[sd - 70]; return FX + math.cos(a) * r, FY + math.sin(a) * r * K


def plate(b, a, h, s, sd):
    """-> ground x, y (canvas), height, turn, lies still: the shell bursts at b = 0 and every plate flies out on its own arc, lands in the ring and skids a little"""
    x1, y1 = rest(a, sd); T = 3.0 + 1.6 * RUNS[sd - 70]; H_ = 10 + 12 * max(0, h)
    if b >= T + 1.2: return x1, y1, 0.0, .48 + .30 * 8, True
    if b >= T: k = (b - T) / 1.2; return x1, y1, 2.2 * 4 * k * (1 - k), .48 + .30 * min(b, 8), False      # one small hop
    s_ = b / T; q = 1 - (1 - s_) ** 1.6; x0, y0 = FX + math.cos(a) * 6, FY + math.sin(a) * 6 * K
    return lerp(x0, x1, q), lerp(y0, y1, q), Z0 * (1 - s_) + H_ * 4 * s_ * (1 - s_), .48 + .30 * min(b, 8), False


def plates(st, b, front, k=1.0, heat_=None):
    """the bomb's own shell: dark plates with glowing seams that cool. front: only those on the near half (True), the far half (False), all (None)"""
    for a, h, s, sd in sorted(PLATES, key=lambda p: plate(max(b, 0), *p)[1]):
        if b < 0: continue
        nearside = math.sin(a) > -.15
        if front is not None and nearside != front: continue
        x, y, z, w, still = plate(b, a, h, s, sd); ht = clamp(1.0 - b / 11) if heat_ is None else heat_; s_ = s * k
        if s_ < 1.5: continue
        if z < 30: st.shade(x, y + 1, s_ * .95, s_ * .42, .34)
        lay = st.at(y, 2) if z > 3 else st.debris; M = rotm(.4 + w * 1.3 * math.sin(sd), sd * 1.3 + w * .8, w * (1 if math.cos(a) > 0 else -1) + sd)
        simstone(lay, x, y - z - s_ * .38, s_, M, sd, cols=ROCKC, flat=.55, long=1.25, crack=HOTS[min(4, int(ht * 4.5))] if ht > .12 else ROCKC[0], edge=SHEEN)


def tear(D, b, k=1.0, holes=0.0):
    """steam is torn, never a ball: the field is pushed about by noise that rises with it, and holes open in it as it thins"""
    u, v = _gx / 11, _gy / 11 + b * .35; wx = wavp(61, u, v, 40, 40); wy = wavp(62, u, v, 40, 40); n3 = wavp(63, _gx / 7, _gy / 6 + b * .5, 64, 64)
    D = cv2.remap(D.astype(np.float32), np.float32(_gx + 4.5 * k * wx), np.float32(_gy + 3.5 * k * wy), cv2.INTER_LINEAR); return D * np.clip(1 - .20 * k + .30 * min(1, k) * n3 - holes, 0, 1.3)


def blastfield(b):
    """thickness of the billowing steam b frames after the burst: thirteen billows go up and out at their own pace, grow, and thin out"""
    D = np.zeros((H, W), np.float32); fade = 1 - clamp((b - 5) / 10) ** 1.2
    for a, so, su, sz, dl in BILL:
        t = max(0.0, b - dl); e = 1 - math.exp(-t / 1.9); r = (5 + 34 * e) * so; z = Z0 * .7 + (3 + 22 * e) * su + 2.2 * max(0, t - 3) * (.5 + su)
        cx, cy = FX + math.cos(a) * r, FY + math.sin(a) * r * K - z; s = (5 + 9 * e) * sz * (1 + .05 * max(0, t - 3))
        D += np.exp(-(((_gx - cx) ** 2 + ((_gy - cy) * 1.15) ** 2) / (2 * s * s))) * (.85 + .15 * math.sin(a * 3))
    return tear(np.clip(D * .9 * fade, 0, 1.4), b, .35 + .13 * b, .045 * max(0, b - 5))


def ringfield(b):
    """the blast runs out over the ground: a low ring of steam and dust, fast, then it thins and stops"""
    R = 12 + 58 * (1 - math.exp(-b / 2.1)); w = 3.2 + .9 * b; rho = np.hypot(_gx - FX, (_gy - FY) / K); th = np.arctan2((_gy - FY) / K, _gx - FX)
    D = np.exp(-((rho - R) / w) ** 2) * (1 - clamp((b - 1.5) / 5.0)) * (1 + .30 * wavp(64, th * 6, b * .3, 38, 8)) * 1.15
    return tear(np.clip(D, 0, 1.3), b * .6, .45)


def steam(lay, D, cols, cut=.2, alpha=1.0):
    if D.max() <= cut: return
    lay.alpha = alpha; cloud(lay, D, cols, cut=cut, rim=None, speck=10, soft=1.0); lay.alpha = 1.0


def core(st, b):
    """the flash: a white-yellow star breaks out of the bomb for two frames, light on the ground"""
    x, y = FX, FY - Z0; R = (15, 11, 6)[b]
    for r_, c in ((R * 1.35, HOTS[1]), (R, HOTS[3]), (R * .62, HOTS[4])):
        an = np.arctan2(_gy - y, _gx - x); m = np.hypot(_gx - x, (_gy - y) * 1.05) < r_ * (1 + .16 * np.cos(5 * an + b) + .10 * np.cos(3 * an + 1) + .07 * np.cos(11 * an + 2))
        st.impact.put(m, c)


def blast(st, b):
    """steam billows up and out, fire inside it for the first frames; the ring runs over the ground"""
    Dr = ringfield(b)
    if b < 7: steam(st.back, Dr * (_gy < FY), WARM if b < 2.5 else STEAM, .30, .9); steam(st.front, Dr * (_gy >= FY), WARM if b < 2.5 else STEAM, .30, .9)
    D = blastfield(b); hot = clamp(1 - b / 3.4)
    if b < 9: st.shade(FX, FY + 2, 26 + 3 * b, 10 + b, .22 * (1 - b / 9))                # the cloud shades the ground under it
    steam(st.front, D, STEAM if b > 2.6 else WARM, .22, 1.0 if b < 9 else max(.70, 1 - (b - 9) * .05))
    if hot > 0:
        F = np.clip((D - .50 + .30 * hot) * 1.8 * hot, 0, 1) * (1 + .25 * wavp(69, _gx / 6, _gy / 5 + b * .8, 64, 64)); n_ = 5 if hot > .6 else 4 if hot > .3 else 3
        steps(st.front, F, (.22, .38, .55, .72, .86)[:n_], FIREB[:n_], soft=1.0, speck=8)          # hot in the middle: red edge, orange, yellow, white core


def rays(st, b):
    """light breaks out through the cracks of the bomb, for two frames"""
    if b > 1: return
    x, y = FX, FY - Z0; r = np.random.default_rng(5); n = 11; Lm = (20, 34)[b]
    for i in range(n):
        a = i / n * 6.283 + r.uniform(-.25, .25); l = Lm * r.uniform(.6, 1.05); w = r.uniform(.04, .075); lay = st.back if math.sin(a) < 0 else st.front
        lay.poly([(x, y), (x + math.cos(a - w) * l, y + math.sin(a - w) * l * .85), (x + math.cos(a + w) * l, y + math.sin(a + w) * l * .85)], HOTS[3]); lay.poly([(x, y), (x + math.cos(a - w * .4) * l * .75, y + math.sin(a - w * .4) * l * .64), (x + math.cos(a + w * .4) * l * .75, y + math.sin(a + w * .4) * l * .64)], HOTS[4])


def scald(st, b):
    """hot shards and scalding drops fly out"""
    if not 0 <= b < 8: return
    r = np.random.default_rng(31); E = []
    for i in range(22):
        a = r.uniform(0, 6.283); v = r.uniform(4.5, 8.5); vz = r.uniform(1, 6); t = b + .6; z = Z0 + vz * t - 1.1 * t * t; R = v * t * (1 - .04 * t)
        if z < 0: continue
        x, y = FX + math.cos(a) * R, FY + math.sin(a) * R * K - z; vx, vy = math.cos(a) * v, math.sin(a) * v * K - (vz - 2.2 * t)
        if i % 3 == 0: drop(st.debris, x, y, 1.4, vx * .6, vy * .6)
        else: E.append((x, y, vx * .5, vy * .5, clamp(t / 8), 2 if i % 4 == 1 else 1))
    embers(st.debris, E)


def floor(st, g=1.0, h=.5, T=0.0, dry=0.0):
    """damp, scorched ground with glowing cracks. g = how far it has spread, h = heat of the cracks"""
    rho, th = polar(FX, FY, K); n = .6 * wavp(91, (_gx - FX + 99) / 12, (_gy - FY + 99) / 10) + .4 * wavp(92, (_gx - FX + 99) / 6, (_gy - FY + 99) / 6); G = st.ground
    dm = isl(cv2.medianBlur((rho < (50 + 7 * n) * g).astype(np.uint8), 5).astype(bool), 30); sc = isl(cv2.medianBlur((rho < (24 + 6 * n) * g).astype(np.uint8), 5).astype(bool), 20)
    G.alpha = .22 * (1 - dry); G.put(dm & ~sc, WET); G.alpha = .45 * (1 - dry); G.put(sc, ROCKC[1]); G.alpha = .30 * (1 - dry); G.put(sc & (rho < 12 * g), ROCKC[0]); G.alpha = 1.0
    if h <= .05 or g < .2: return
    r = np.random.default_rng(12)
    for j, (a, r0, L) in enumerate(CRACKS):
        L *= min(1, g); e = a; q = r0; P = [(FX + math.cos(e) * q, FY + math.sin(e) * q * K)]
        for k in range(8): e += r.uniform(-.5, .5); q += L / 8; P.append((FX + math.cos(e) * q, FY + math.sin(e) * q * K))
        m_ = P[4]; b_ = e + r.choice((-1, 1)) * r.uniform(.6, 1.0); B = [m_] + [(m_[0] + math.cos(b_ + r.uniform(-.3, .3)) * L * .14 * i, m_[1] + math.sin(b_) * L * .14 * i * K) for i in (1, 2, 3)]
        hl = h * (1 + .25 * math.sin(2 * math.pi * T / NR + j)); G.line(P, ROCKC[1], 1); G.line(B, ROCKC[1], 1); G.line(P[:5], ROCKC[0], 2)
        if hl > .08: G.line(P[:6], HOTS[0] if hl < .5 else HOTS[1], 1)
        if hl > .45: G.line(P[:3], HOTS[2] if hl < .9 else HOTS[3], 1)


def wisps(st, T, n_=6, stop=None, g=1.0, period=NR):
    """thin, open wisps of steam rise from the hot plates and the damp ground, lean, thin out and are gone"""
    spots = [rest(a, sd) for a, h, s, sd in PLATES[:6]] + [(FX - 8, FY + 2), (FX + 10, FY - 3)]; D = np.zeros((H, W), np.float32)
    for i, age, life, r in cyc(T, period, n_, (11, 14), 55, None, stop):
        k = age / life; x, y = spots[(i * 3) % len(spots)]; sg = 1 if i % 2 else -1; a = g * math.sin(math.pi * min(1, (k + .05) ** .8)) ** .9
        for j in range(4):
            q = (j + .5) / 4; cx = x + sg * (2 + 7 * k * q) + 1.5 * math.sin(k * 5 + j); cy = y - 4 - (8 + 26 * k) * q - 6 * k; sx, sy = 1.6 + 2.0 * q + 1.6 * k, 4.0 + 3.0 * q + 3 * k
            D += a * (1.0 - .45 * q) * np.exp(-(((_gx - cx) / sx) ** 2 + ((_gy - cy) / sy) ** 2) / 2)
    if D.max() < .2: return
    u, v = _gx / 9, _gy / 9 + 2 * math.pi * 0 + T / period * 8; D = cv2.remap(D, np.float32(_gx + 3.0 * wavp(66, u, v, 40, 8)), np.float32(_gy + 2.0 * wavp(67, u, v, 40, 8)), cv2.INTER_LINEAR) * np.clip(.7 + .45 * wavp(68, _gx / 5, _gy / 5 + T / period * 8, 64, 8), .1, 1.3)
    Fm = _gy >= FY - 6; steam(st.front, D * Fm, STEAM, .34, .72); steam(st.back, D * ~Fm, STEAM, .34, .72)


def impact(st, d, f):
    """0 light breaks out of the cracks, the core flashes white-yellow; 1 the shell bursts: its plates fly out on arcs, fire inside steam billows up and out, a ring runs out over the ground;
    2 - 6 the fire goes out, the steam goes on billowing, torn; 5 - 9 the plates come down in the ring; 8 - 17 the steam rises, thins out and is gone, wisps begin"""
    b = f; st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY)
    floor(st, clamp((b - .5) / 3.5), 1.0 - .04 * b if b >= 1 else 0)
    k = (1.0, 1.0, .85, .7, .55, .42, .32, .24, .18, .13, .10)[min(b, 10)]; st.pool(FX, FY, 40 + 30 * min(1, b / 3), (255, 120, 44), .38 * k); st.pool(FX, FY, 22, (255, 190, 90), .20 * k)
    if b == 0:
        rays(st, 0); res = BOMB.draw(st.projectile, FX, FY - Z0, SZ * 1.06, rotm(.4, .3, .2) @ BASE, 1.9, apart=.12, cols=ROCKC); sheen(st.projectile, res); core(st, 0); shadow(st, FX, FY, Z0); return st
    e = b - .5
    plates(st, e, False); blast(st, e); plates(st, e, True); scald(st, b)
    if b <= 2: core(st, b)
    if b >= 9: wisps(st, b - 9, 6, None, clamp((b - 9) / 7), NI)
    return st


def residue(st, d, f, end=None):
    st.mark('impact_center', FX, FY); e = 0 if end is None else end
    floor(st, 1, .28 * (1 - e) ** 1.5, f if end is None else 0, dry=e ** 1.3); st.pool(FX, FY, 30, (255, 110, 40), .07 * (1 - e) * (1 + .3 * math.sin(2 * math.pi * f / NR)))
    if e < 1: st.residue.alpha = 1 - e ** 2 if e > .5 else 1.0
    plates(st, 30, None, 1.0, .22 * (1 - e)); wisps(st, f if end is None else f * 1.3, 6, None if end is None else 0, 1 - .07 * f if end is not None else 1)
    if end is not None and e > .5:
        for n in ('back', 'front', 'debris'):
            if n in st.L: a = st.L[n].a; m = a[..., 3] > 0; a[m, 3] = (a[m, 3] * (1 - (e - .5) * 2)).astype(np.uint8)
    return st


def draw(anim, d, phase, f):
    if anim == 'area': return fewa_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly_start': return fly(st, d, f - NS, -NS - (NL - GO) + .4)
    if phase == 'fly': return fly(st, d, f % N)
    if phase == 'impact': return impact(st, d, f)
    return residue(st, d, f, (f + 1) / NE_ if phase == 'residue_end' else None)


def meta(anim, d, phase):
    if anim == 'area': return fewa_meta(d, phase)
    ev = {'launch': [(0, 'anticipation'), (5, 'release')], 'fly_start': [], 'fly': [], 'impact': [(0, 'impact'), (2, 'burst'), (8, 'blast_full')], 'residue': [], 'residue_end': [(NE_ - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'launch': 'fly_start', 'fly_start': 'fly', 'fly': 'impact', 'impact': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase], 'depth': {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'debris')}}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(AHEAD, 1), handover_ms=OVER, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 260 ms; at 450 ms it is 39.9 px ahead: hide launch, show fly_start there')
    if phase.startswith('fly'): m.update(collision={'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 26}, speed_px_per_s=SPEED, range_px=160, height_px_per_frame=[round(bob(f + NL if phase == 'fly_start' else f + LOOP), 1) for f in range(PH[phase][0])], note='it bursts at the first enemy it touches (or at 160 px): then play impact at its ground point. The steam trail, the hiss jets and the puffs where drops land stay in the air where they were born: move the layers trail and front only when the frame changes (10.5 px every 50 ms), bomb and shadow on every tick', range_note='after fly_start and 5 frames of fly it is 155.4 px in front of her')
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 58}, plates_rest_px=[[round(plate(30, *p)[0] - FX, 1), round(plate(30, *p)[1] - FY, 1)] for p in PLATES])
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54}, note='the game\'s blast of 54 px starts with frame 1, when the shell bursts and the steam billows out (frame 0: the flash)')
    return m


def timeline(anim, d):
    if anim == 'area': return fewa_timeline(d)
    at = lambda u: (d.dx * u, d.dy * u); t1 = OVER + NS * 50; t2 = t1 + END * 50; e = at(AHEAD + (NS + END) * STEP); t3 = t2 + NI * 50 + NR * 80
    return {'len': t3 + NE_ * 60 + 200, 'moments': [50, 150, 250, 400, 550, 800, 1100, 1300, 1600, 2600], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (950, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly_start', 'at': OVER, 'until': t1, 'pos': at(AHEAD), 'vel': SPEED}, {'part': 'fly', 'at': t1, 'until': t2, 'pos': at(AHEAD + NS * STEP), 'vel': SPEED},
                      {'part': 'impact', 'at': t2, 'pos': e}, {'part': 'residue', 'at': t2 + NI * 50, 'until': t3, 'pos': e}, {'part': 'residue_end', 'at': t3, 'pos': e}]}


# ================================================================================================ AREA (tier 3, radius 104): Steam Explosion all round her.
# Black shards and drops of water lock into the bomb in her raised hand; at the thrust she slams it down beside her, 42 px out on the side of her hand. It bursts (the first of the game's
# four hits): a flash, fire inside a ball of steam, its shell flung out. The pressure runs under the ground round her in a glowing crack, then out along cracks to vents all over the ring.
# At the game's next three hits (360, 510, 660 ms, full radius every time) the vents blow: clusters of tall basalt columns burst up through the steam at six of the vents, fire inside billowing steam bursts
# out of every vent, hot shards and scalding drops fly, and a low bank of steam boils over the ring between them. The columns stand and cool while the steam climbs away in veils;
# then they crack at the foot and topple outward into big boulders with glowing lava cracks between them, which sink back while the cracks cool to dark red and fade. The steam is FW's area steam. Her hand, the bomb and the crack round her are drawn per direction; the rest is the same for every direction
# ('any'). It keeps 6 px off her silhouette in all eight directions and 40 px off her feet.
import FW as fewa_FW
from WWW import outline as fewa_outline
from core import polymask as fewa_polymask
fewa_R, fewa_RING = 104, 46                                            # the game's radius; the crack the pressure runs round her in (ground px)
fewa_GAME = (210, 360, 510, 660)                                       # the game's hits, full radius every time
fewa_HITS = (272, 360, 510, 660)                                       # here: the first is the bomb bursting beside her
fewa_SWEEP = 70                                                        # ms the crack takes to run round her both ways from the bomb
fewa_ST, fewa_SMS = 222, [50] * 14 + [80] * 15                         # part strike (per direction) starts at the thrust
fewa_GT, fewa_GMS = 290, [50] * 16 + [80] * 14                         # part ground
fewa_ET, fewa_EMS = 300, [50] * 20 + [80] * 12                         # part eruption
fewa_END = 1760                                                        # the pillars begin to sink back, the cracks to fade
fewa_PH = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'strike': (len(fewa_SMS), fewa_SMS, False), 'ground': (len(fewa_GMS), fewa_GMS, False, 'any'), 'eruption': (len(fewa_EMS), fewa_EMS, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': fewa_PH, 'kind': 'steam_explosion_ring', 'body': 'cast_hold'}
VIEW['area'] = ((300, 300), lambda dn: (150, 214))
# the vents: (angle in degrees: 0 east, 90 toward the viewer; ground px from her feet; size; which hit 1-3). None straight in front of her or straight behind her
fewa_VENTS = ((-140, 68, .80, 1), (-35, 70, .85, 1), (22, 62, .70, 1), (150, 64, .74, 1), (112, 80, .62, 1),
              (-165, 88, .92, 2), (-114, 92, .84, 2), (-64, 90, .90, 2), (50, 86, .80, 2), (174, 84, .86, 2), (74, 94, .64, 2),
              (-150, 102, 1.0, 3), (-98, 104, .92, 3), (-30, 102, 1.0, 3), (6, 104, .90, 3), (36, 102, .74, 3), (132, 100, .76, 3), (160, 102, .88, 3))
fewa_BILL = ((.55, .9), (1.0, .5), (.75, 1.2), (.9, .7), (.6, 1.0), (1.1, .4), (.8, .8), (.7, 1.1), (.95, .6))     # the billows of a blast: how far out, how far up
fewa_PILLAR = Cinder(23, (((0, -.62, 0), .60, 10), ((.06, 0, .03), .70, 11), ((-.05, .62, -.02), .64, 10)), 6)
fewa_BLOCK = Cinder(29, (((0, -.32, 0), .70, 10), ((.12, .36, .05), .70, 10)), 6)
fewa_SHELL = tuple((k, (.75, .40, .10, .55, .25, .65, .0)[k], (4.2, 3.4, 3.8, 3.0, 4.4, 3.2, 3.6)[k], 90 + k) for k in range(7))     # the bomb's shell: which, how high it flies, size, seed
fewa_GL, fewa_GW = (255, 112, 36), (255, 190, 90)


def fewa_gp(v): a = math.radians(v[0]); return FX + math.cos(a) * v[1], FY + math.sin(a) * v[1] * K


def fewa_ff(v): return 1 - .45 * max(0., math.sin(math.radians(v[0])))          # low in front of her


def fewa_b(v, t): return (t - fewa_HITS[v[3]]) / 50


@lru_cache(None)
def fewa_keep(t0, t1, grow):
    """her silhouette in all eight directions at once, grown: the parts drawn once keep off every one of them"""
    m = np.zeros((H, W), bool)
    for dn in DIRS: m |= fewa_FW.fwa_keep(dn, t0, t1, grow)
    return m


def fewa_room(t0, t1): return cv2.distanceTransform((~fewa_keep(t0, t1, 0)).astype(np.uint8), cv2.DIST_L2, 5)


def fewa_p0(dn):
    """where the bomb strikes the ground: on the side of her hand, 42 px out"""
    hx_, _ = fewa_FW.fwa_hand(Dir(dn), 4); sd = 1 if hx_ > FX + 1 else -1 if hx_ < FX - 1 else (1 if DIRS[dn][0] >= 0 else -1); a = .55 if sd > 0 else math.pi - .55
    return FX + math.cos(a) * 42, FY + math.sin(a) * 42 * K


def fewa_heat(h0, t, lead=80):
    """how hot a crack is that opened at h0: it glows as the pressure comes, cools, and flares again at every later hit"""
    if t < h0 - lead: return 0.
    if t < h0: return .55 + .45 * (t - h0 + lead) / lead
    k = math.exp(-(t - h0) / 260)
    for h in fewa_HITS:
        if h > h0 and t >= h: k = max(k, .62 * math.exp(-(t - h) / 160))
    return k


def fewa_hot(lay, P, heat, w=3, a=1.0):
    """a crack: dark red, with molten light in it while it is hot; a = how much of it is left"""
    if len(P) < 2 or a <= .03: return
    lay.alpha = a * (.30 + .70 * clamp(heat / .25)); taper(lay, P, w if heat > .1 else max(1, w - 1), 1, fewa_COLDC[0]); lay.alpha = a
    if heat > .06: taper(lay, P[:max(2, len(P) - 1)], max(1, w - 1), 1, HOTS[0] if heat < .3 else HOTS[1] if heat < .62 else HOTS[2])
    if heat > .72: lay.line(P[:max(2, len(P) // 2)], HOTS[3], 1)
    lay.alpha = 1.0


# ------------------------------------------------------------------------------------------------ her hand
def fewa_cast(d, f):
    """0-3 black shards, drops of water and sparks run into her raised hand and lock into the bomb, steam hisses off it; 4 the thrust: it has gone (part strike), 4-6 her hand steams"""
    st = Stage(); st.mark('caster_feet', FX, FY); x, y = fewa_FW.fwa_hand(d, f); st.mark('emission', x, y); lay = st.cast_back if d.name == 'N' else st.cast; t0, t1 = fewa_FW.fwa_CT[f], fewa_FW.fwa_CT[f + 1]
    M6 = fewa_FW.fwa_keep(d.name, t0, t1, 6); D, Hm, Tm = (np.zeros((H, W), np.float32) for _ in range(3)); sg = 1 if x >= FX else -1
    if f <= 3:
        s = 7.0 * (.42, .62, .82, .96)[f]; r = np.random.default_rng(6)
        for i in range(7):                                             # shards wind in and lock on
            t_ = -1.4 + .42 * i; u = clamp((f + 1 - t_) / 3.2)
            if u >= 1 or f + 1 < t_: continue
            a = i * 2.4 + u * 3.4; dist = 22 * (1 - u) ** 1.25 + s * .85
            if math.cos(a) * sg < -.35: a = math.pi - a
            X, Y = x + math.cos(a) * dist, y + math.sin(a) * dist * .8
            if not M6[int(Y), int(X)] or dist < 9: simstone(lay, X, Y, 1.8 + (i % 3) * .6, rotm(u * 5 + i, u * 4, i), 40 + i, cols=ROCKC, flat=.7, long=1.3, crack=HOTS[1 + i % 2], edge=SHEEN)
        for i in range(10 if f < 3 else 4):                            # drops of water and sparks spiral in with them
            a, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(12, 22), -1.8 + 3.8 * i / 10; q = (f - b) / 2.4
            if not 0 <= q < 1 or math.cos(a) * sg < -.45: continue
            p = lambda q: (x + math.cos(a + 1.3 * q) * (r0 * (1 - q) + s * .7), y + math.sin(a + 1.3 * q) * (r0 * (1 - q) + s * .7) * .85); (X, Y), (X2, Y2) = p(q), p(max(0, q - .15))
            if M6[int(Y), int(X)] and math.hypot(X - x, Y - y) > 9: continue
            if i % 2: drop(lay, X, Y, 1.2, (X - X2) * 2, (Y - Y2) * 2)
            else: embers(lay, [(X, Y, (X - X2) * 2, (Y - Y2) * 2, .2 + .5 * q, 1)])
        for j in range(4):                                             # where fire meets water it hisses: a collar of steam over the bomb
            e = -math.pi / 2 + (j - 1.5) * .8 + .3 * math.sin(f * 1.7 + j); q = s * (.9 + .2 * (j % 2)) + 1.2 * f
            fewa_FW.fwa_add(D, Hm, x + math.cos(e) * q, y + math.sin(e) * q * .7 - 2, 2.0 + .35 * f, 1.8 + .35 * f, .85, .85 - .05 * f)
        fewa_FW.fwa_vapour(lay, fewa_FW.fwa_tear(D, f, .2), Hm)
        res = BOMB.draw(lay, x, y - 1, s, rotm(.4 + .5 * f, .3, .2) @ BASE, (1.7, 1.5, 1.35, 1.2)[f], apart=(.85, .42, .16, .04)[f], cols=ROCKC); sheen(lay, res)
        k = (.55, .8, 1.0, .95)[f]; st.pool(x, y, 10 + 8 * k, fewa_GL, .30 * k, 1)
    else:
        k = f - 4
        for j in range(3):                                             # the hand that threw it steams
            fewa_FW.fwa_add(D, Hm, x + sg * (1 + 1.6 * j), y - 2 - j * 2.4 * (k + 1), (2.5 - .4 * j) * (1 - .2 * k), (2.3 - .4 * j) * (1 - .1 * k), .85 - .2 * k, .75 - .1 * j, 0., Tm, .3 * k)
        fewa_FW.fwa_vapour(lay, fewa_FW.fwa_tear(D, f, .25 + .1 * k), Hm, Tm=Tm)
        r = np.random.default_rng(17)
        for j in range(4):                                             # a few sparks fall off it
            vx, vy = r.uniform(-1.5, 1.5) + sg, r.uniform(-1.5, .5); t_ = k + .7; X, Y = x + vx * t_ * 2, y + vy * t_ * 2 + 1.2 * t_ * t_
            embers(lay, [(X, Y, vx, vy + 2 * t_, .4 + .2 * k, 1)])
        st.pool(x, y, (9, 6, 4)[k], fewa_GL, (.12, .06, .03)[k], 1)
    for l in st.L.values(): l.cut(M6 & (np.hypot(_gx - x, _gy - y) > 9))
    if st.glow is not None: st.glow *= np.where(np.hypot(_gx - x, _gy - y) <= 8.5, 1., np.clip((fewa_FW.fwa_room(d.name, t0, t1) - 4.5) / 6, 0, 1))[..., None]
    return st


# ------------------------------------------------------------------------------------------------ steam of one blast
def fewa_vsteam(D, Hm, Tm, Fh, Sc, x0, y0, s, ff, b, i):
    """b frames after a blast: fire inside a ball of steam that bursts up and out (0-5), a column climbs from it (2-12), then it lets go of the ground and climbs away as a veil that thins out (9-24)"""
    if b < 0: return
    hot = clamp(1 - b / 3.0); e = 1 - math.exp(-b / 1.7); fade = 1 - clamp((b - 4) / 6)
    if fade > 0:
        for j, (so, su) in enumerate(fewa_BILL):
            a = j * 2.39996 + i * .9; r = (2 + 9 * e) * so * s; z = ((4 + 17 * e * su) * s + 1.2 * b) * ff; R = (2.0 + 4.0 * e) * s * (.75 + .3 * so)
            X, Y = x0 + math.cos(a) * r, y0 + math.sin(a) * r * K - z
            fewa_FW.fwa_add(D, Hm, X, Y, R, R * .92, .95 * fade, 1.30 - .15 * b, 0., Tm, clamp((b - 3) / 6))
            if hot > 0: fewa_FW.fwa_add(Fh, Sc, X, Y + R * .1, R * .74, R * .68, hot * (1.15 - .3 * su), 0.)
    if 2 <= b < 13:                                                    # the column
        g = eout(clamp((b - 2) / 5), 2); tq = clamp((b - 8) / 5); zt = 52 * s * ff * (.35 + .65 * g)
        for j in range(6):
            q = (j + .5) / 6; z = 6 * s + zt * q * (1 + .5 * tq); w = (2.8 + 3.4 * q) * s * (1.0, .8, 1.15, .9, 1.05, .85)[(j + i) % 6]
            fewa_FW.fwa_add(D, Hm, x0 + 2.0 * math.sin(z / 8 + b * .6 + i), y0 - z, w, w * (1 + .8 * tq), .85 * (1 - .65 * tq) * clamp((b - 2) / 1.5), 1.15 - .7 * q - .05 * b, 0., Tm, tq)
    if 9 <= b < 24:                                                    # the veil
        v = clamp((b - 9) / 15); b0 = 12 * s + 40 * s * ff * v; L = min(30 * s * ff * (1 + .8 * v) + 8, 100 - b0); sd = 1 if i % 2 else -1
        for j in range(6):
            f_ = (j + .5) / 6; z = b0 + L * f_
            fewa_FW.fwa_add(D, Hm, x0 + sd * (2 + 8 * v) * f_ * f_ + 2 * math.sin(3 * f_ + b * .4 + i), y0 - z, 3.6 * s * (1 - .3 * f_) * (1 - .3 * v), L / 6 * 1.05, .85 * min(1, (b - 9) / 2) * (1 - .25 * f_) * (1 - .7 * v * v), -.2, 0., Tm, .35 + .65 * v)
    if b < 5:                                                          # the collar it throws out along the ground
        for j in range(5):
            a = j * 2 * math.pi / 5 + i; r = (4 + 3.4 * b ** .8) * s; R = (3.0 + 1.0 * b) * s * (1 - clamp((b - 2.5) / 2.5))
            if R > 1.2: fewa_FW.fwa_add(D, Hm, x0 + math.cos(a) * r, y0 + math.sin(a) * r * K - R * .5 - .6 * b, R * 1.5, R * .85, .85, 1.1 - .15 * b, math.atan2(math.cos(a) * K, -math.sin(a)))


def fewa_fire(lay, Fh, b, keep):
    """the fire inside the steam: red edge, orange, yellow, a white core"""
    if Fh.max() < .3: return
    n = .55 * wavp(69, _gx / 4, _gy / 3 + b * 1.1, 112, 150) + .35 * wavp(70, _gx / 2.5, _gy / 2 + b * 1.6, 180, 224)
    F = np.clip((blur(Fh, 1.0) - .34) * 1.6 + .45 * n, 0, 1.2); F[~keep] = 0
    steps(lay, F, (.16, .38, .62, .90), FIREB[:4], soft=1.0, speck=8)


def fewa_scald(st, x0, y0, s, b, i, M6, n=9):
    """hot shards and scalding drops fly out of a blast"""
    if not 0 <= b < 7: return
    r = np.random.default_rng(31 + i); E = {}
    for j in range(n):
        a = r.uniform(0, 2 * math.pi); v = r.uniform(2.5, 5.0) * (.6 + .4 * s); vz = r.uniform(3, 6); t_ = b + .5; z = vz * t_ - 1.1 * t_ * t_
        if z < 0: continue
        gy = y0 + math.sin(a) * v * t_ * K; X, Y = x0 + math.cos(a) * v * t_, gy - z; vx, vy = math.cos(a) * v, math.sin(a) * v * K - (vz - 2.2 * t_)
        if not (3 < X < W - 4 and 3 < Y < H - 4) or M6[int(Y) - 2:int(Y) + 3, int(X) - 2:int(X) + 3].any(): continue
        lay = st.at(gy)
        if j % 3 == 0: drop(lay, X, Y, 1.2, vx * .6, vy * .6)
        else: E.setdefault(id(lay), (lay, []))[1].append((X, Y, vx * .5, vy * .5, clamp(t_ / 8), 2 if j % 4 == 1 else 1))
    for lay, L in E.values(): embers(lay, L)


def fewa_star(st, x, y, R, b=0):
    """the flash of a blast: a ragged burst of white-hot light, its edge torn by noise; on the second frame it has broken up"""
    an = np.arctan2(_gy - y, _gx - x); dd = np.hypot(_gx - x, (_gy - y) * 1.1); u = (an / (2 * math.pi) + .5) * 16
    n = wavp(76, u, dd / 4 + 3 * b, 16, 32); n2 = wavp(77, u * 2, dd / 3, 32, 32)
    edge = R * (1 + .32 * n + .14 * n2); hole = (dd < R * .55 * b) & (n2 > -.2)
    for r_, c in ((1.0, HOTS[1]), (.78, HOTS[2]), (.56, HOTS[3]), (.32, HOTS[4])):
        st.impact.put((dd < edge * r_) & ~hole, c)


# ------------------------------------------------------------------------------------------------ the bomb and the crack round her (per direction)
@lru_cache(None)
def fewa_ring(dn):
    """the crack the pressure runs round her in: from where the bomb struck, both ways, closing behind her. -> [(points, when each point opens in ms after the burst)] for each way"""
    X0, Y0 = fewa_p0(dn); a0 = math.atan2((Y0 - FY) / K, X0 - FX); r = np.random.default_rng(71); out = []
    for sd in (1, -1):
        P, T = [], []
        for u in np.linspace(0, 1, 37):
            rr = fewa_RING + 3.5 * math.sin(u * 7 + 2 * sd) + 2.2 * math.sin(u * 19 + sd) + r.uniform(-1.4, 1.4); a = a0 + sd * u * math.pi; P.append((FX + math.cos(a) * rr, FY + math.sin(a) * rr * K)); T.append(u * fewa_SWEEP)
        out.append((P, T))
    return out


def fewa_shell(k, a0, b):
    """one plate of the bomb's shell: it flies out away from her on its own arc, lands and skids. -> ground x, y, height, turn, how hot"""
    _, h, s, sd = fewa_SHELL[k]; a = a0 + (-1.2 + 2.4 * (k + .5) / 7); X0, Y0 = FX + math.cos(a0) * 42, FY + math.sin(a0) * 42 * K; L = 22 + 20 * ((k * 3) % 7) / 6; T = 3.0 + 1.2 * h
    x1, y1 = X0 + math.cos(a) * L, Y0 + math.sin(a) * L * K
    if b >= T: return x1, y1, 0., .5 + .3 * min(b, 8), clamp(1 - b / 11)
    q = b / T; e = 1 - (1 - q) ** 1.6; return lerp(X0, x1, e), lerp(Y0, y1, e), 4 + (8 + 14 * h) * 4 * q * (1 - q), .5 + .3 * b, 1.


def fewa_strike(d, f):
    st = Stage(); t = fewa_ST + sum(fewa_SMS[:f]); t1 = t + fewa_SMS[f]; X0, Y0 = fewa_p0(d.name); a0 = math.atan2((Y0 - FY) / K, X0 - FX); end = clamp((t - fewa_END) / 420)
    st.mark('caster_feet', FX, FY); st.mark('release_point', X0, Y0); M6, M7 = fewa_FW.fwa_keep(d.name, t, t1, 6), fewa_FW.fwa_keep(d.name, t, t1, 7)
    D, Hm, Tm, Fh, Sc = (np.zeros((H, W), np.float32) for _ in range(5)); lay = st.front if Y0 >= FY else st.back
    if t < fewa_HITS[0]:                                               # the bomb on its way down from her hand
        hx_, hy_ = fewa_FW.fwa_hand(d, 4); q = clamp((t - fewa_ST + 28) / (fewa_HITS[0] - fewa_ST))
        P = lambda q: (lerp(hx_, X0, q), lerp(hy_, Y0 - 6, q) - 9 * math.sin(math.pi * q))
        for j, w in enumerate((.12, .25, .38)):
            if q - w > 0: X, Y = P(q - w); fewa_FW.fwa_add(D, Hm, X, Y - 1, 2.6 - .4 * j, 2.2 - .3 * j, .85 - .2 * j, .95 - .2 * j)
        fewa_FW.fwa_vapour(lay, fewa_FW.fwa_tear(D, t / 50, .2), Hm, keep=~M7)
        x, y = P(q); res = BOMB.draw(lay, x, y, 6.8, rotm(.4 + 2.4 * q, .3, .2) @ BASE, 1.25, cols=ROCKC); sheen(lay, res); st.mark('projectile_center', x, y)
        st.pool(x, Y0 - 2, 16, fewa_GL, .22); st.shade(x, lerp(FY, Y0, q) + 1, 5, 2.5, .26)
    else:
        b = (t - fewa_HITS[0]) / 50; G = st.ground
        sc = np.hypot(_gx - X0, (_gy - Y0) / K) < (10 + 2.5 * min(b, 3)) * (1 - .8 * end) + 2.2 * wavp(73, _gx / 5, _gy / 5, 90, 90)      # the scorch and the pit it leaves
        pf = 1 - clamp((t - 1300) / 400)                               # the pit fades with the cracks: gone by 1700 ms
        G.alpha = .22 * (1 - clamp((t - 1450) / 450)); G.put(isl(sc, 8), WET); G.alpha = .45 * pf; G.put(isl(sc & (np.hypot(_gx - X0, (_gy - Y0) / K) < 6.5 * (1 - .8 * end)), 6), ROCKC[1]); G.alpha = pf
        pit = np.hypot(_gx - X0, (_gy - Y0) / K) < 3.6 * (1 - end); G.put(pit, ROCKC[0]); G.alpha = 1.
        hp = fewa_heat(fewa_HITS[0], t, 1)
        if hp > .15: G.put(pit & (np.hypot(_gx - X0, (_gy - Y0) / K) < 2.2), HOTS[1 if hp < .6 else 2])
        for P, T in fewa_ring(d.name):                                 # the crack runs round her both ways
            for j in range(len(P) - 1):
                gap = math.sin(j * .9 + 1.3 * (P is fewa_ring(d.name)[0][0])) + .7 * math.sin(j * 2.3 + .5)
                if t - fewa_HITS[0] < T[j + 1] or gap < -1.0 or ((j * 7) % 11) / 11 < clamp((t - 950) / 500) * 1.15: continue
                hj = fewa_heat(fewa_HITS[0] + T[j], t, 1); fewa_hot(G, [P[j], P[j + 1]], hj, 2 if gap > .2 else 1)
                if j % 4 == 0 and hj > .15: st.pool(P[j][0], P[j][1], 12, fewa_GL, .14 * hj)
        if b < 2: fewa_star(st, X0, Y0 - 4, (10, 8)[int(b)], int(b))
        fewa_vsteam(D, Hm, Tm, Fh, Sc, X0, Y0, .95, .92, b, 3)
        Dt = fewa_FW.fwa_tear(D, b, .25 + .05 * b); fewa_FW.fwa_vapour(lay, Dt, Hm, keep=~M7, Tm=Tm); fewa_fire(lay, Fh, b, ~M7 & (blur(Dt, .9) > .24))
        for k in sorted((1, 3, 5), key=lambda k: fewa_shell(k, a0, b)[1]):     # three plates of its shell fly out away from her; gone when they come down
            x, y, z, w, ht = fewa_shell(k, a0, b); s_ = fewa_SHELL[k][2] * (1 - end)
            if s_ < 1.5 or b >= 3.0 + 1.2 * fewa_SHELL[k][1]: continue
            if z < 26: st.shade(x, y + 1, s_ * .9, s_ * .4, .32)
            sd = fewa_SHELL[k][3]; L_ = st.at(y, 2) if z > 3 else st.debris; M = rotm(.4 + w * 1.3 * math.sin(sd), sd * 1.3 + w * .8, w + sd)
            simstone(L_, x, y - z - s_ * .38, s_, M, sd, cols=ROCKC, flat=.55, long=1.25, crack=HOTS[min(4, int(ht * 4.5))] if ht > .12 else ROCKC[0], edge=SHEEN)
        fewa_scald(st, X0, Y0, 1.0, b, 3, M6, 12)
        bi = int(b)
        if bi < 8: st.pool(X0, Y0, 34 * (.7 + .1 * min(bi, 3)), fewa_GL, (.40, .52, .42, .32, .24, .17, .11, .07)[bi])
        if bi < 3: st.pool(X0, Y0 - 6, 22, fewa_GW, (.26, .16, .07)[bi])
    for l in st.L.values(): l.cut(M6)
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 24) / 8, 0, 1) * np.clip((fewa_FW.fwa_room(d.name, t, t1) - 4) / 6, 0, 1))[..., None]
    return st


# ------------------------------------------------------------------------------------------------ the ground and the vents (the same for every direction)
@lru_cache(None)
def fewa_cracks():
    """a crack from the ring round her out to each vent, and a branch off it: (vent, points, branch?)"""
    r = np.random.default_rng(83); out = []
    for i, v in enumerate(fewa_VENTS):
        a = math.radians(v[0]); a1 = a + r.uniform(-.14, .14); s = v[2]; R0 = fewa_RING + 1
        P = jag(r, (FX + math.cos(a1) * R0, FY + math.sin(a1) * R0 * K), (FX + math.cos(a) * (v[1] - 4 * s), FY + math.sin(a) * (v[1] - 4 * s) * K), 7, 2.4); out.append((i, P, False))
        m_ = P[len(P) // 2 + 1]; e = a + r.choice((-1, 1)) * r.uniform(.6, 1.0); L = r.uniform(8, 13)
        out.append((i, jag(r, m_, (m_[0] + math.cos(e) * L, m_[1] + math.sin(e) * L * K), 3, 1.4), True))
    return out


@lru_cache(None)
def fewa_slabs():
    """the pillars that punch up round each vent: (vent, ground x, ground y, size, lean, turn, tall, delay in frames)"""
    r = np.random.default_rng(57); out = []
    for i, v in enumerate(fewa_VENTS):
        x0, y0 = fewa_gp(v); a0 = math.radians(v[0]); s = v[2]
        for k in range(2):
            e = a0 + (-1.6, 1.5)[k] + r.uniform(-.3, .3); q = (5.0 + 1.0 * k) * s; x, y = x0 + math.cos(e) * q, y0 + math.sin(e) * q * K
            if math.hypot(x - FX, (y - FY) / K) < 50: continue
            out.append((i, x, y, (6.4, 4.8)[k] * s * r.uniform(.9, 1.1), (.28 if math.cos(e) > 0 else -.28) * r.uniform(.5, 1.2), r.uniform(0, 6.28), k == 0 or s > .85, .3 * k))
    return out


# the basalt columns stand in clusters at the vents: (vent, [(width, height, outward lean, sideways tilt), ...] side by side along the ring). Tallest behind her, low in front, unevenly spaced
fewa_CLU = ((0, ((14, 33, .10, -.10),)),
            (6, ((13, 42, .12, .06), (12, 34, .10, -.16), (11, 26, .16, .22))),
            (7, ((14, 45, .10, -.08), (12, 37, .14, .18), (10, 23, .18, -.25))),
            (14, ((13, 30, .14, .10), (11, 23, .18, -.20))),
            (10, ((13, 19, .16, .15),)),
            (17, ((12, 28, .13, -.12), (11, 22, .17, .20), (10, 17, .20, -.10))))


@lru_cache(None)
def fewa_cols():
    """every column: (vent, ground offset along the ring, width, height, lean, tilt, delay ms, seed, cluster)"""
    out = []
    for ci, (vi, cs) in enumerate(fewa_CLU):
        n = len(cs); xs = [0.]
        for j in range(1, n): xs.append(xs[-1] + (cs[j - 1][0] + cs[j][0]) * .40)
        m = (xs[0] + xs[-1]) / 2
        for j, (w, h, lean, tilt) in enumerate(cs): out.append((vi, (xs[j] - m) * 1.25, (-2.5, 1.5, -1.0)[j % 3], w * 1.25, h, lean, tilt, (0, 45, 85)[j], 31 + 7 * ci + j, ci))
    return tuple(out)


fewa_COLS = fewa_cols()
fewa_STONE = P_('#2e2632', '#473b46', '#64545a', '#8c786e', '#b09a89', '#d6c0aa')      # warm grey-brown basalt, dark -> lit
fewa_UNDER = P_('#6a3436', '#9c4630', '#cc622c', '#ef8a38')              # the faces lit orange from below by the fire
fewa_EDGE = hx('#1c1520')
fewa_COLDC = P_('#4a1d24', '#6e2a28')                                  # a crack that has cooled: dark red, never black
fewa_TT = 1250                                                         # the first cluster cracks at its foot and topples outward
fewa_SINK = 1840                                                       # the first boulder begins to sink


def fewa_cpos(k):
    """the foot of column k on the ground, and its outward direction"""
    vi, o, ro = fewa_COLS[k][:3]; v = fewa_VENTS[vi]; a = math.radians(v[0]); ca, sa = math.cos(a), math.sin(a)
    return FX + ca * (v[1] + ro) - sa * o, FY + (sa * (v[1] + ro) + ca * o) * K, ca, sa


def fewa_ctime(k):
    """when column k topples"""
    c = fewa_COLS[k]; return fewa_TT + 70 * ((c[9] * 3) % 6) + 30 * (k % 3)


@lru_cache(None)
def fewa_vtop(vi):
    """when the columns at vent vi begin to fall (None: no columns there)"""
    ts = [fewa_ctime(k) for k, c in enumerate(fewa_COLS) if c[0] == vi]; return min(ts) if ts else None


def fewa_pm(pts):
    m, x0, y0 = fewa_polymask(pts); M = np.zeros((H, W), bool)
    if m is None: return M
    h, w = m.shape; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 > X0 and Y1 > Y0: M[Y0:Y1, X0:X1] = m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    return M


def fewa_hc(heat):
    """the colour of a seam or a crack at this heat: white-gold, orange, red, then dark red"""
    return HOTS[3] if heat > .85 else HOTS[2] if heat > .55 else HOTS[1] if heat > .30 else HOTS[0] if heat > .14 else fewa_COLDC[1]


def fewa_prism(lay, bx, by, w, h, phi, psi, heat, glow, seed, ground):
    """one basalt column standing on (bx, by): an uneven five-sided prism w px across and h px tall, tipped phi toward the ground angle psi.
    Clearly faceted: the face toward the light warm grey-brown, the side faces darker, a dark broken top at a slant; the faces lit orange from below by the fire;
    a joint across it and seams up its faces that glow while it is hot. Nothing below the ground line `ground` is drawn"""
    r_ = np.random.default_rng(seed); rw = w / 2; tu = r_.uniform(0, 6.28)
    an = [tu + (j + r_.uniform(-.16, .16)) * 2 * math.pi / 5 for j in range(5)]; rr = [rw * r_.uniform(.86, 1.08) for _ in range(5)]
    B = [(bx + math.cos(a) * q, by + math.sin(a) * q * K) for a, q in zip(an, rr)]
    zf = [1 - r_.uniform(0, .16) for _ in range(5)]; lo = int(r_.integers(5)); zf[lo] -= r_.uniform(.14, .26); zf[(lo + 2) % 5] = min(1.04, zf[(lo + 2) % 5] + .05)      # a broken top: a slant and a notch
    Ax, Ay = math.cos(psi) * math.sin(phi) * h, math.sin(psi) * K * math.sin(phi) * h - math.cos(phi) * h; A2 = Ax * Ax + Ay * Ay + 1e-6
    T_ = [(x + Ax * z, y + Ay * z) for (x, y), z in zip(B, zf)]
    tmp = Lay(); fz = np.clip(((_gx - bx) * Ax + (_gy - by) * Ay) / A2, 0, 1.1); allm = np.zeros((H, W), bool); faces = []
    for j in range(5):
        m_ = math.atan2(B[j][1] - by + B[(j + 1) % 5][1] - by, (B[j][0] - bx + B[(j + 1) % 5][0] - bx) * K)
        if math.sin(m_) > -.12: faces.append((math.sin(m_), j, m_))
    for _, j, m_ in sorted(faces):
        M = fewa_pm([B[j], B[(j + 1) % 5], T_[(j + 1) % 5], T_[j]]) & ~allm; allm |= M; lt = -.80 * math.cos(m_) + .35 * math.sin(m_)
        tone = 4 if lt > .22 else 3 if lt > -.15 else 2 if lt > -.55 else 1; tmp.put(M, fewa_STONE[tone])
        wm = glow * (1 - fz / .46) * (1.0 if tone >= 3 else .7) + (fewa_FW.fwa_BY - .5) * .28; ix = np.clip((wm * 4).astype(int), -1, 3)
        for q in range(4): tmp.put(M & (ix == q), fewa_UNDER[q])
        if tone >= 3: tmp.line([B[j], T_[j]], fewa_STONE[5] if tone == 4 else fewa_STONE[4], 1)      # the lit edge where the face turns
    top = fewa_pm(T_) & ~allm; hi = max(range(5), key=lambda j: zf[j])
    tmp.put(top, fewa_STONE[1]); tmp.put(top & fewa_pm([T_[hi], T_[(hi + 1) % 5], T_[(hi + 2) % 5]]), fewa_STONE[2])      # the broken top in two planes
    c = fewa_hc(heat); jz = .48 + .10 * math.sin(seed * 2.3)
    J = [(lerp(B[j][0], T_[j][0], jz + .05 * math.sin(j * 1.7 + seed)), lerp(B[j][1], T_[j][1], jz + .05 * math.sin(j * 1.7 + seed))) for j in range(5)]
    for sn, j, _m in faces:
        if sn < .05: continue
        tmp.line([J[j], J[(j + 1) % 5]], c, 1)
        p0 = (lerp(B[j][0], B[(j + 1) % 5][0], .5), lerp(B[j][1], B[(j + 1) % 5][1], .5)); top_ = .72 + .2 * math.sin(seed + j)
        p1 = (lerp(lerp(B[j][0], B[(j + 1) % 5][0], .55), lerp(T_[j][0], T_[(j + 1) % 5][0], .4), top_), lerp(lerp(B[j][1], B[(j + 1) % 5][1], .55), lerp(T_[j][1], T_[(j + 1) % 5][1], .4), top_))
        tmp.line(jag(np.random.default_rng(seed * 7 + j), p0, p1, 4, 1.1), c, 1)
        if heat > .55: tmp.px((J[j][0] + J[(j + 1) % 5][0]) / 2, (J[j][1] + J[(j + 1) % 5][1]) / 2, HOTS[4])
    fewa_outline(tmp, tmp.on(), fewa_EDGE); m = tmp.on() & (_gy <= ground); lay.a[m] = tmp.a[m]


def fewa_column(st, k, t, lay, foot):
    """column k: it bursts up through the steam at its vent's hit with its seams glowing, stands lit from below and cools; at the end it cracks at its foot and topples outward
    into two boulders (fewa_boulders)"""
    vi, o, ro, w, h, lean, tilt, dl, sd, ci = fewa_COLS[k]; v = fewa_VENTS[vi]; bx, by, ca, sa = fewa_cpos(k); b = (t - fewa_HITS[v[3]] - dl) / 50; tt = fewa_ctime(k)
    if b < 0 or t >= tt + 150: return
    up = eout(clamp(b / 1.4), 2); z = -h * (1 - up) + h * .06 * math.sin(math.pi * clamp(b / 2.4)); heat = max(.32, 1.4 * math.exp(-b / 9))
    for hh in fewa_HITS:
        if hh > fewa_HITS[v[3]] and t >= hh: heat = max(heat, .9 * math.exp(-(t - hh) / 160))
    q = clamp((t - tt) / 150)
    if t > tt - 60: heat = max(heat, .75 * clamp((t - tt + 60) / 60))      # it cracks at the foot before it falls
    psi = math.atan2(sa, ca) + tilt * (1 - q); phi = lean * (.4 + .6 * up) + 1.30 * q * q
    fewa_prism(lay, bx, by - z, w, h, phi, psi, heat, clamp(.62 + .45 * min(1, heat)) * (1 - .5 * q), sd, by + w / 2 * K * .8)
    if z > -h * .6: st.shade(bx + 2, by + 1, w * .8, w * .3, .30)
    st.pool(bx, by - 4, w * 1.4, fewa_GL, .15 * min(1, heat))
    if b < 14:                                                         # steam boils round its foot as it comes up
        e = clamp(1 - b / 14)
        for j in range(3): fewa_FW.fwa_add(foot[0], foot[1], bx + (j - 1) * w * .42, by + 1 + (j % 2), w * (.30 + .02 * b), w * .22, .9 * e, .9 - .04 * b)
    if b < 7 and k % 2 == 0:                                           # a few chips fly when it bursts up
        r_ = np.random.default_rng(200 + k)
        for j in range(2):
            e_ = r_.uniform(-1.3, 1.3); V = r_.uniform(2.2, 3.4); vz = r_.uniform(3, 5); tq = b + .4; zz = vz * tq - .9 * tq * tq
            if zz < 0: continue
            gx_, gy_ = bx + (ca * math.cos(e_) - sa * math.sin(e_)) * V * tq, by + (sa * math.cos(e_) + ca * math.sin(e_)) * V * tq * K
            simstone(st.at(gy_), gx_, gy_ - zz - h * .5, 1.9 + .4 * j, rotm(tq + j, tq * .7, j), 500 + k * 3 + j, cols=fewa_STONE, flat=.6, long=1.2, crack=HOTS[1], edge=fewa_STONE[5])


@lru_cache(None)
def fewa_rocks():
    """the boulders each column breaks into when it falls: (column, ground x, ground y, size, seed, when it lands)"""
    out = []
    for k, c in enumerate(fewa_COLS):
        w, h = c[3], c[4]; bx, by, ca, sa = fewa_cpos(k); tb = fewa_ctime(k) + 150; psi = math.atan2(sa, ca)
        for j, (dd, sz) in enumerate(((.30, .56), (.74, .46))):
            e = .16 * math.sin(k * 2.1 + j * 1.7); D = h * dd; out.append((k, bx + math.cos(psi + e) * D, by + math.sin(psi + e) * D * K, clamp(w * sz * (1.0 + .06 * math.sin(k + j)), 5.0, 7.6), 600 + k * 5 + j, tb + 30 * j))
    return tuple(out)


def fewa_boulders(st, t):
    """the fallen columns lie round her as big boulders lit like the columns, hot in their cracks at first, then they sink back into the ground"""
    for k, x, y, sz, sd, tb in sorted(fewa_rocks(), key=lambda q: q[2]):
        if t < tb: continue
        q = (t - tb) / 50; zz = max(0., 5 * math.sin(math.pi * clamp(q / 2.2)) * (1 - clamp(q / 2.2))); sink = clamp((t - fewa_SINK - 35 * (k % 4)) / 300) ** 1.2
        if sink >= 1: continue
        heat = .9 * math.exp(-q / 7); M = rotm(.5 + k * .9 + sd * .3, .4 * math.sin(sd), 1.1 + sd * .7)
        simstone(st.at(y), x, y - zz - sz * .45 + sz * 1.5 * sink, sz, M, sd, cols=fewa_STONE, flat=.66, long=1.15, crack=fewa_hc(heat + .15), edge=fewa_STONE[5], clip=_gy <= y + sz * .35)
        if sink < .3: st.shade(x + 1.5, y + 1, sz * 1.1, sz * .45, .30 * (1 - sink / .3))
        if heat > .2: st.pool(x, y - 2, sz * 2.4, fewa_GL, .10 * heat)


def fewa_lava(lay, P, heat, w=3, a=1.0):
    """a glowing lava crack: jagged and tapering, a dark red lip, a bright core while it is hot; it cools from white-gold to orange to dark red"""
    if len(P) < 2 or a <= .05: return
    lay.alpha = a; n = len(P)
    if heat > .30 and w > 1: taper(lay, P, w, 1, HOTS[0])                    # a red lip round the hot core
    taper(lay, P[:max(2, n - (1 if w > 1 else 0))], max(1, w - 1), 1, fewa_hc(heat))
    if heat > .62: lay.line(P[:max(2, n // 3)], fewa_hc(heat + .3), 1)
    lay.alpha = 1.0


def fewa_slab(st, sl, t, lay):
    i, x, y, s, lean, turn, tall, dl = sl; v = fewa_VENTS[i]; b = fewa_b(v, t) - dl
    if b < 0: return
    up = eout(clamp(b / 1.3), 2); sink = clamp((t - fewa_END - 35 * (i % 5)) / 360) ** 1.3; hh = (2.3 if tall else 1.4) * s
    z = -hh * 1.05 + hh * 1.85 * up + hh * .30 * math.sin(math.pi * clamp(b / 1.8)) - hh * 1.9 * sink
    if z < -hh * .85: return
    heat = 1.7 * math.exp(-b / 5.5)
    for h in fewa_HITS:
        if h > fewa_HITS[v[3]] and t >= h: heat = max(heat, .75 * math.exp(-(t - h) / 140))
    lg = 2.4 if tall else 1.45; M = rotm(.18 + .1 * math.sin(turn), .35 * math.cos(turn), math.pi / 2 + lean * (.4 + .6 * up)); cr = HOTS[min(4, int(heat * 2.6))] if heat > .14 else ROCKC[0]
    simstone(lay, x, y - z, s, M, 300 + i * 7 + int(turn * 5), cols=ROCKC, flat=.62, long=lg, crack=cr, edge=SHEEN, clip=_gy <= y + 1)
    if heat > .9 and up > .3: m = (np.abs(_gx - x) < s * .55) & (_gy > y - 2) & (_gy <= y + 1) & lay.on(); lay.put(m, HOTS[2])           # molten rock wells up at its foot
    if z > 0: st.shade(x + 1.5, y + 1, s * (1.0 + .3 * up), s * .45, .30)
    if heat > .35: st.pool(x, y - z * .5, 6 + s, fewa_GL, .07 * min(1, heat))


def fewa_ground(st, t):
    """the cracks run out from the ring to the vents and glow as the pressure comes; the vents leave pits in damp, scorched ground; at the end it all fades"""
    lay = st.ground; end = clamp((t - fewa_END) / 420); wet = np.zeros((H, W), bool); scorch = wet.copy(); pit = wet.copy(); hotpit = wet.copy(); n = wavp(97, _gx / 6, _gy / 5, 75, 90)
    for i, v in enumerate(fewa_VENTS):
        x0, y0 = fewa_gp(v); s = v[2]; b = fewa_b(v, t)
        if b < 0: continue
        dd = np.hypot(_gx - x0, (_gy - y0) / K); g = clamp(b / 3) * (1 - .85 * end)
        wet |= dd < (16 * s * (.5 + .5 * g) + 2.5 * n) * (1 - .6 * end); scorch |= dd < (9 * s + 1.8 * n) * g; pit |= dd < 2.6 * s * (1 - end) * clamp(1 - b / 8); hotpit |= dd < 1.8 * s * fewa_heat(fewa_HITS[v[3]], t, 1)
    pf = 1 - clamp((t - 1300) / 400)                                   # the dark vent pits fade with the cracks: gone by 1700 ms
    lay.alpha = .22 * (1 - clamp((t - 1450) / 450)); lay.put(isl(wet, 10), WET); lay.alpha = .42 * pf; lay.put(isl(scorch, 8), ROCKC[1]); lay.alpha = pf; lay.put(pit, ROCKC[0]); lay.put(hotpit & pit, HOTS[1]); lay.alpha = 1.
    for i, P, br in fewa_cracks():
        v = fewa_VENTS[i]; h0 = fewa_HITS[v[3]]; g0 = h0 - (60 if v[3] == 1 else 80); grow = clamp((t - g0) / (h0 - 10 - g0))
        if br: grow = clamp((t - h0) / 60)
        tv = fewa_vtop(i); fl = 0.0
        if tv is not None and t > tv - 60: fl = 1.15 * clamp((t - tv + 60) / 90) * (1 - clamp((t - tv - 150) / 560)) ** .8      # it splits open again and glows when the columns at its vent fall
        fa = (1 - clamp((t - fewa_SINK - 120) / 380)) if tv is not None else (1 - clamp((t - 1150) / 420))      # the cracks to the bare vents are gone before the columns fall
        if grow <= 0 or fa <= 0: continue
        Q = P[:max(2, int(round(len(P) * grow)))]; ht = max(fewa_heat(h0, t, h0 - g0), fl)
        if fl > .05 or tv is not None: fewa_lava(lay, Q, ht, 2 if br else 3, fa)
        else: fewa_hot(lay, Q, ht, 2 if br else 3, fa)
        if not br and ht > .15:
            for j in range(0, len(Q), 3): st.pool(Q[j][0], Q[j][1], 11, fewa_GL, .12 * ht)
    for k, c in enumerate(fewa_COLS):                                  # where a column fell, the ground split open along it: glowing lava cracks between the boulders
        w, h = c[3], c[4]; tb = fewa_ctime(k) + 150; sink = clamp((t - fewa_SINK - 35 * (k % 4)) / 300)
        if t < tb - 80 or sink >= 1: continue
        bx, by, ca, sa = fewa_cpos(k); r_ = np.random.default_rng(700 + k); g = clamp((t - tb + 80) / 130); ht = 1.2 * (1 - clamp((t - tb - 120) / 520)) ** .8 * (1 - .5 * sink); psi = math.atan2(sa, ca)
        for e, L, wd in ((.95 + .1 * math.sin(k), h * .62, 2), (-.90, h * .50, 2), (.45, h * .40, 1)):
            a_ = psi + e; L *= g; x0, y0 = (bx, by) if wd > 1 else (bx + math.cos(psi) * h * .52, by + math.sin(psi) * h * .52 * K)
            P = jag(r_, (x0, y0), (x0 + math.cos(a_) * L, y0 + math.sin(a_) * L * K), max(3, int(L / 3.5)), .9)
            fewa_lava(lay, P, ht if wd > 1 else ht * .85, wd, 1 - sink)
        if ht > .2: st.pool(bx + ca * h * .4, by + sa * h * .4 * K, 16, fewa_GL, .12 * ht * (1 - sink))

def fewa_bank(t, B, F):
    """one low bank of steam boiling over the ring between the vents, so the blasts run together: it swells at every hit, glows from the fire under it, rolls slowly outward,
    stands taller behind her than in front, and thins away. B, F = (D, Hm, Tm) behind / in front of her"""
    lv = sum(.42 * eout(clamp((t - h) / 150), 2) for h in fewa_HITS[1:] if t > h)
    if lv <= 0: return
    fade = clamp((t - 1050) / 750); cool = clamp((t - 700) / 500); roll = clamp((t - 360) / 1000)
    for j in range(44):
        a = (j + .5) / 44 * 2 * math.pi + .05 * math.sin(j * 1.3); sn, cs = math.sin(a), math.cos(a); D, Hm, Tm = B if sn < 0 else F; pr = 0.
        for v in fewa_VENTS:                                           # it spreads out sideways from the vents that have blown
            b = fewa_b(v, t)
            if b > 0: w = .30 + .55 * clamp(b / 7); da = ((a - math.radians(v[0]) + math.pi) % (2 * math.pi) - math.pi) / w; pr = max(pr, math.exp(-da * da) * clamp(b / 1.5))
        if pr < .05: continue
        for q, rr in enumerate((74, 92)):
            r = rr + 8 * roll + 3 * math.sin(3 * a + j + q); hg = (4 + 8 * lv) * (1 + .6 * max(0., -sn)) * (1 - .4 * max(0., sn)) * (.75 + .35 * (.5 + .5 * math.sin(5 * a + 2.1 * q + 1)))
            s_ = (4.5 + 3.5 * lv) * (.85 + .3 * ((j * 7 + q * 3) % 5) / 4); X, Y = FX + cs * r, FY + sn * r * K; k = min(1., .55 + .4 * lv) * (1 - fade) * pr; s_ *= .6 + .4 * pr
            if k < .05: continue
            fewa_FW.fwa_add(D, Hm, X, Y - 2.5, s_ * 1.35, s_ * .55, k * .9, 1.45 - .6 * cool, math.atan2(cs * K, -sn), Tm, .8 * fade)                # its hot foot
            fewa_FW.fwa_add(D, Hm, X + 2 * roll * cs, Y - hg - 1 + 2 * math.sin(t / 90 + j), s_ * 1.05, s_ * .8, k * .8, .55 - .3 * cool, 0., Tm, .3 + .7 * fade)      # its top


def fewa_eruption(t, t0, t1):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + fewa_R, FY); M6, M7 = fewa_keep(t0, t1, 6), fewa_keep(t0, t1, 7)
    Db, Hb, Tb, Fb, Df, Hf, Tf, Ff, Sc = (np.zeros((H, W), np.float32) for _ in range(9)); e_ = t / 50
    for i, v in enumerate(fewa_VENTS):
        b = fewa_b(v, t); x0, y0 = fewa_gp(v); s = v[2]; D, Hm, Tm, Fh = (Db, Hb, Tb, Fb) if y0 < FY else (Df, Hf, Tf, Ff)
        if -2 <= b < 0:                                                # it hisses before it blows: jets of steam out of the cracks
            for j in range(3):
                ph = ((b + 3) * .37 + j * .33 + i * .3) % 1; a = j * 2.1 + i * 1.7; X, Y = x0 + math.cos(a) * (5 * s + 2), y0 + math.sin(a) * (5 * s + 2) * K; R = (1.3 + 2.2 * ph) * (1 - ph ** 2)
                if R > 1.0: fewa_FW.fwa_add(D, Hm, X + 2 * ph, Y - 3 - 8 * ph, R, R * 1.3, .9, .9 - .5 * ph)
            st.pool(x0, y0, 9 + 6 * s, fewa_GL, .10)
        if b >= 0:
            fewa_vsteam(D, Hm, Tm, Fh, Sc, x0, y0, s, fewa_ff(v), b, i); bi = int(b)
            if bi < 8: st.pool(x0, y0, (18 + 20 * s) * (.7 + .1 * min(bi, 3)), fewa_GL, (.36, .50, .42, .32, .24, .17, .11, .07)[bi] * (.6 + .4 * s))
            if bi < 3: st.pool(x0, y0 - 6, 14 + 10 * s, fewa_GW, (.22, .14, .07)[bi])
    fewa_bank(t, (Db, Hb, Tb), (Df, Hf, Tf))
    for lay, D, Hm, Tm, Fh, back in ((st.back, Db, Hb, Tb, Fb, True), (st.front, Df, Hf, Tf, Ff, False)):
        Dt = fewa_FW.fwa_tear(D, e_, .22 + .04 * min(e_, 20)); fewa_FW.fwa_vapour(lay, Dt, Hm, keep=~M7, Tm=Tm); fewa_fire(lay, Fh, e_, ~M7 & (blur(Dt, .9) > .24))
        foot = (np.zeros((H, W), np.float32), np.zeros((H, W), np.float32))
        for k in sorted(range(len(fewa_COLS)), key=lambda k: fewa_cpos(k)[1]):      # nearer columns of a cluster stand in front of the farther ones
            if (fewa_cpos(k)[1] < FY) == back: fewa_column(st, k, t, lay, foot)
        if foot[0].max() > .2: fewa_FW.fwa_vapour(lay, fewa_FW.fwa_tear(foot[0], e_, .2), foot[1], keep=~M7)
    fewa_boulders(st, t)
    for i, v in enumerate(fewa_VENTS): x0, y0 = fewa_gp(v); fewa_scald(st, x0, y0, v[2], fewa_b(v, t), i, M6)
    for l in st.L.values(): l.cut(M6)
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 24) / 10, 0, 1) * np.clip((fewa_room(t0, t1) - 4) / 6, 0, 1))[..., None]
    return st


def fewa_draw(d, phase, f):
    if phase == 'cast': return fewa_cast(d, f)
    if phase == 'strike': return fewa_strike(d, f)
    if phase == 'ground':
        st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + fewa_R, FY); t0 = fewa_GT + sum(fewa_GMS[:f]); fewa_ground(st, t0); st.ground.cut(fewa_keep(t0, t0 + fewa_GMS[f], 3))
        if st.glow is not None:
            X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 24) / 10, 0, 1) * np.clip((fewa_room(t0, t0 + fewa_GMS[f]) - 4) / 6, 0, 1))[..., None]
        return st
    t0 = fewa_ET + sum(fewa_EMS[:f]); return fewa_eruption(t0, t0, t0 + fewa_EMS[f])


def fewa_fr(ms, T0, MS):
    acc = T0
    for i, m in enumerate(MS):
        if acc + m > ms: return i
        acc += m
    return len(MS) - 1


def fewa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': fewa_R, 'radius_y_px': round(fewa_R * K)}
    if phase == 'cast':
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'hand_charged'), (4, 'release')],
                'note': 'her hand: the bomb forms in it (0-3); at the thrust (frame 4 = 222 ms) it has left (part strike). Start strike at 222 ms, ground at 290 ms and eruption at 300 ms after the cast, while this part still runs.'}
    if phase == 'strike':
        return {'origin': 'caster_feet', 'next': None, 'starts_ms_after_cast': fewa_ST, 'depth': {'front': 'over_caster', 'back': 'under_caster'},
                'events': [(0, 'bomb_thrown'), (1, 'bomb_bursts'), (fewa_fr(fewa_HITS[0] + fewa_SWEEP, fewa_ST, fewa_SMS), 'crack_closes_round_her')],
                'note': 'drawn for each direction: the bomb from her hand strikes the ground 42 px out on the side of her hand (release_point) and bursts: fire in a ball of steam, its shell flung out; a glowing crack runs round her both ways (46 px out, never at her feet). Start it at the thrust, 222 ms after the cast.'}
    if phase == 'ground':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': fewa_GT, 'game_hits_ms': list(fewa_GAME),
                'events': [(fewa_fr(h, fewa_GT, fewa_GMS), 'damage_pulse', {'radius_px': fewa_R}) for h in fewa_GAME] + [(len(fewa_GMS) - 1, 'ground_clear')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': fewa_R, 'active_frames': [fewa_fr(h, fewa_GT, fewa_GMS) for h in fewa_GAME]},
                'note': 'the same for every direction: the cracks from the ring round her out to the vents, the pits, the damp and scorched ground (all at least 46 px from her feet). Start it 290 ms after the cast. The game hits at 210 ms (the bomb bursts here at 272 ms), 360, 510 and 660 ms, full radius every time, and lays its steam terrain down at the last hit.'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': fewa_ET, 'depth': {'front': 'over_caster', 'back': 'under_caster'},
            'events': [(fewa_fr(h, fewa_ET, fewa_EMS), 'vents_blow', {'hit': i + 2, 'count': sum(v[3] == i + 1 for v in fewa_VENTS)}) for i, h in enumerate(fewa_HITS[1:])] + [(fewa_fr(fewa_TT, fewa_ET, fewa_EMS), 'columns_topple'), (fewa_fr(fewa_SINK, fewa_ET, fewa_EMS), 'boulders_sink'), (len(fewa_EMS) - 1, 'gone')],
            'note': 'the same for every direction: eighteen vents in three waves blow fire and steam, fourteen basalt columns in four clusters and two lone ones burst up through the steam at the hits, stand, then topple outward into boulders with lava cracks between them, which sink, a low bank of steam boils over the ring between them. It keeps 6 px off her silhouette in all eight directions; back = behind her, front = in front of her. Start it 300 ms after the cast.'}


def fewa_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 112), (160, 112), (-60, 114), (70, 108))):    # preview only: four slimes just outside the ring
        x, y = FX + math.cos(math.radians(da)) * r, FY + math.sin(math.radians(da)) * r * K; E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(20)]
    return {'len': fewa_ET + sum(fewa_EMS) + 200, 'moments': [100, 222, 272, 330, 400, 560, 700, 1000, 1500, 2100], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'strike', 'at': fewa_ST}, {'part': 'ground', 'at': fewa_GT}, {'part': 'eruption', 'at': fewa_ET}]}
