"""FWW - Scalding Steam (the game: pressure geysers). Tier 3, lands up to 96 px ahead (the nearest foe in a 30 px lane), blast radius 60, three hits.
The cast: drops and steam are pulled into her open hand into a ball of boiling water that spins and steams; she hurls it from that one hand: it flies up in a short arc, spinning, a tail of steam behind it,
comes down at the spot and plunges into the ground with a splash. The ground answers: it cracks red, water seeps up into three boiling pools, and they blow:
three geysers, a broad column of scalding blue water inside a trunk of steam, lit orange low down, white crowns rolling out on top; scalding drops rain down, light runs over the sand.
The valves shut, the water drops back, the trunks tear off the ground and drift. Left behind: three boiling pools with dark lips and red cracks, bubbles, curls of steam; at last they sink into the sand.
Nothing ever covers her: facing her the geysers stand to both sides and their columns bend away from her (S: the middle one splits into two arms), so no pixel reaches her at 40 px or more.
Game timing (mayhem_wave.gd, blast for FWW): first hit 380 ms after the cast, then 570 and 760 ms, radius 60 every time; steam terrain at the last hit.
Parts, all 8 directions: cast / boil_start (the orb comes down and plunges in) > erupt > pools (loop) > pools_end."""
from fire8 import *
import FW
from FFW import Billows, CRACK, nsplat
from WWW import drop, flat, isl, AQ, FOAM, RIM
from W import CROSS
from WWW import Suds as fwwa_Suds, outline as fwwa_outline

ID, NAME, TIER = 'FWW', 'Scalding Steam', 3
NC, NB, NE_, NP, NX = 9, 3, 24, 16, 10                                  # frames of cast, boil_start, erupt, pools, pools_end
PH = {'cast': (NC, 50, False), 'boil_start': (NB, [50, 50, 30], False), 'erupt': (NE_, 50, False), 'pools': (NP, 80, True), 'pools_end': (NX, 80, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'target_point', 'origin': 'impact_center', 'body': 'cast_hold'}}
REACH, REL, T_BOIL, T_ERUPT = 96, 3, 250, 380                           # preview distance; the orb leaves her hand at cast frame 3; boil_start and erupt start (ms after the cast)
P_ = lambda *c: [hx(x) for x in c]
SCALD = P_('#1f4a7a', '#2f86b4', '#6cc6d8', '#c4f1ee', '#ffffff')          # boiling water
RED = P_('#4a1228', '#8c1c30', '#e2402c', '#ff8f5e', '#ffc9a4')           # cracks glowing from inside
DEEP, WET = hx('#173561'), hx('#2a1a3c')
GLOW, HOTL = (255, 132, 60), (150, 225, 255)

# the geysers per direction: ground place (x, y before the squash), size, erupt frame it bursts (medium = hit 1, small = hit 2, big = hit 3), lean (px aside per px up), curve, split in two arms
_G = {'N': ((-20, 10, .80, 0, .10, .02, 0), (22, 4, .62, 4, .14, .03, 0), (-2, -14, 1.0, 8, .12, .02, 0)),
      'NE': ((-20, 10, .80, 0, .14, .03, 0), (22, 4, .62, 4, .16, .03, 0), (-2, -14, 1.0, 8, .14, .03, 0)),
      'E': ((-2, 12, .80, 0, .12, .03, 0), (36, 4, .62, 4, .16, .03, 0), (16, -14, 1.0, 8, .12, .03, 0)),
      'SE': ((10, 16, .80, 0, .14, .04, 0), (42, -6, .62, 4, .16, .04, 0), (26, 0, 1.0, 8, .14, .04, 0)),
      'S': ((-32, 2, .80, 0, -.10, -.03, 0), (32, -6, .62, 4, .12, .03, 0), (0, 22, 1.0, 8, 0, 0, 1))}      # S: the big one right in front of her bursts low and throws its steam out to both sides
for a, b in (('NW', 'NE'), ('W', 'E'), ('SW', 'SE')): _G[a] = tuple((-gx, gy, s, t0, -ln, -cv, sp) for gx, gy, s, t0, ln, cv, sp in _G[b])


def geo(d): return _G[d.name]


def gp(g, z=0.): return FX + g[0], FY + g[1] * K - z


def gnear(g, z=0.): return .55 * g[1] * K + .10 * z


def bend(g, z, b=0.):
    """how far the column has bent aside at height z (screen px); it bends more as it ages. Always away from her.
    A split one (S) throws its steam out to both sides: upright at the foot, it turns out like the rim of a bowl and rises on the outside"""
    if g[6]: q = np.clip((z - 6) / 42, 0, 1); return (6 + 34 * q * q * (3 - 2 * q) + .30 * np.maximum(0, z - 48)) * g[2] * (1 + .03 * max(0., b))
    return (g[4] * z + g[5] * z * z / 100) * (1 + .05 * max(0., b))


def her(d): return -d.dx, -d.dy                                         # the way to her from the target, on the screen


# ================================================================================================ THE GROUND
def cracks(st, g, i, op, heat, a=1.):
    """crooked cracks round a pool, glowing from inside. op 0..1 = how far they have run"""
    s = g[2]; x, y = gp(g); r = np.random.default_rng(70 + i); lay = st.ground
    if op <= 0 or a <= .02: return
    lay.alpha = a; n = 5 if s > .7 else 4
    for j in range(n):
        e = (j + r.uniform(-.3, .3)) / n * 6.283 + .4; R0 = 10 * s + 5; l = R0 + (9 + 9 * s) * r.uniform(.6, 1.05); P = jag(r, (x + math.cos(e) * R0, y + math.sin(e) * R0 * K), (x + math.cos(e) * l, y + math.sin(e) * l * K), 3, 2.0); P = P[:max(2, int(round(len(P) * op)))]
        taper(lay, P, 2, 1, RED[0])
        if heat > .1: taper(lay, P[:max(2, len(P) - 1)], 1, 1, RED[1 if heat < .4 else 2 if heat < .75 else 3])
    lay.alpha = 1.


def pool(st, g, i, k, T, boil=0., throat=0., a=1.):
    """boiling water standing in the sand: a dark wet lip, water in flat tones, light ripples, two glints off one line; throat = the white mouth while it erupts"""
    if k <= .05 or a <= .02: return
    s = g[2]; x, y = gp(g); rx = (10 * s + 4) * k; ry = rx * K; lay = st.ground; lay.alpha = a
    th = np.arctan2((_gy - y) / K, _gx - x); D = np.hypot(_gx - x, (_gy - y) / K) / (1 + .10 * np.sin(3 * th + i * 2) + .05 * np.sin(5 * th + i)); m = D < rx; lip = (D < rx + 2.2) & ~m
    if not m.any(): lay.alpha = 1.; return
    lay.put(lip, WET); lay.put(m, SCALD[0]); inner = (np.hypot(_gx - x + 1, (_gy - y + .6) / K) < rx - 1.6) & m; lay.put(inner, SCALD[1])
    for j in range(2):                                                  # ripples that run out from the middle
        q = ((T / NP) * 2 + j * .5 + boil * .3) % 1; R = rx * (.25 + .65 * q); rg = (np.abs(D - R) < .7) & (th < -.2) & (th > -2.6) & inner
        if R > 2: lay.put(rg, SCALD[2])
    lay.line([(x - rx * .45, y - ry * .35), (x - rx * .2, y - ry * .35)], SCALD[3], 1); lay.px(x + rx * .1, y - ry * .35, SCALD[4]) if rx > 5 else None
    if throat > .05: lay.disc(x, y - .5, rx * .5 * throat, ry * .5 * throat, SCALD[3]); lay.disc(x - .5, y - 1, rx * .28 * throat, ry * .28 * throat, SCALD[4])
    lay.alpha = 1.


def bubbles(st, g, i, T, n_, k=1., stop=None, rel=None):
    """domes that swell on the pool, ring and burst"""
    s = g[2]; x, y = gp(g); rx = (10 * s + 4) * k; lay = st.residue
    if rx < 4: return
    for j, age, life, r in cyc(T, n_, int(3 + 3 * s), (3.5, 5.5), 40 + i, rel, stop):
        q = age / life; a = r.uniform(0, 6.28); d_ = r.uniform(.1, .62) * rx; X, Y = x + math.cos(a) * d_, y + math.sin(a) * d_ * K; R = (1.2 + 1.4 * s) * r.uniform(.8, 1.2)
        if q < .7: rr = R * (.5 + .7 * q / .7); lay.disc(X, Y - rr * .4, rr, rr * .8, SCALD[2]); lay.px(X - rr * .4, Y - rr * .9, SCALD[4])
        else: rr = R * (1.2 + 1.6 * (q - .7) / .3); ring = (np.abs(np.hypot(_gx - X, (_gy - Y) / .7) - rr) < .6); lay.put(ring & (np.hypot(_gx - x, (_gy - y) / K) < rx), SCALD[3])


def damp(st, G, k, a=1.):
    """the wet sand round the pools"""
    if k <= .02: return
    lay = st.ground; m = np.zeros((H, W), bool)
    for i, g in enumerate(G):
        x, y = gp(g); th = np.arctan2((_gy - y) / K, _gx - x); m |= np.hypot(_gx - x, (_gy - y) / K) * (1 + .16 * wavp(120 + i, th * 5 / 6.283 * 4, 1, 32, 32)) < (17 * g[2] + 8) * k
    m = isl(cv2.medianBlur(m.astype(np.uint8), 5).astype(bool), 20); lay.alpha = .26 * a; lay.put(m & ~lay.on(), WET); lay.alpha = 1.


# ================================================================================================ THE GEYSERS
WH = (.55, 1.0, 1.08, 1.02, .97, 1.0, .95, .90, .62, .30, .10)          # height of the water column, frames after the burst
TOP = (.30, .62, .84, .95, 1.0, 1.04, 1.08, 1.11, 1.14, 1.17, 1.20, 1.22, 1.24, 1.26, 1.28, 1.30)    # top of the steam trunk


def arms(g): return (-1, 1) if g[6] else (1,)


def shaft(g, i, b, arm=1):
    """the water column: scalding blue water, lighter streaks that run up it, a ragged white top that breaks into spray. -> tone field, depth field"""
    s = g[2]
    if not 0 <= b < len(WH): return None
    top = (34 if g[6] else 58) * s * WH[b]; x0, y0 = gp(g); n = int(top) + 4; z = np.linspace(0, top, n, dtype=np.float32)[:, None]; c = np.linspace(-1, 1, 21, dtype=np.float32)[None]; q = z / max(1., top)
    w = (1 + .45 * np.clip((q - .72) / .28, 0, 1) ** 1.5) * (5.2 * s + 1.6) * ((.85 + .60 * q ** 1.3) if not g[6] else (.70 + .45 * q ** 1.5)) * (1 + .22 * wavp(130 + i, z / 6 - b * 2, 3, 32, 32)) * (.85 if g[6] else 1.); cx = x0 + arm * bend(g, z, b) * .9 + 1.2 * np.sin(z / 9 - b * 1.3 + i)
    st_ = .42 * np.clip(wavp(145 + i, c * 3.5 + arm, z / 5 - b * 3, 32, 32), 0, 1) * (1 - np.abs(c))                # light streaks that run up it
    t = (.62 - .40 * np.abs(c) ** 1.5) - .20 * c + st_ + .30 * wavp(140 + i, c * 2, z / 4 - b * 2.5, 32, 32) * (.4 + .6 * q) - 1.6 * np.clip((q - .86) / .14 + .6 * wavp(150 + i, c * 2.5, b * .7, 32, 32), 0, 1) ** 1.2 * (.55 + .30 * np.abs(c))
    t = t + .55 * np.clip((q - .66) / .30, 0, 1) * (1 - np.abs(c)) + (.30 * np.clip((q - .45) / .3, 0, 1) * (1 - np.abs(c)) if g[6] else 0)                                                  # white where it breaks at the top
    X, Y = cx + c * w * (1 + .45 * np.abs(c) * wavp(135 + i, c * 3, z / 4 - b * 3, 32, 32)), y0 - z; G = splat(X, Y, np.clip(t + .12, 0, 2) * (np.ones_like(z) if b < 9 else (1 - .25 * (b - 8))))
    Z = nsplat(X, Y, np.broadcast_to(gnear(g) + 6 + 9 * (1 - q), X.shape).astype(np.float32))                     # in front of the steam low down, inside it higher up
    return G, np.where(G > .05, Z, -1e4).astype(np.float32)


def trunk(C, g, i, b, hd):
    """the steam trunk round the column: billows that roll out at its sides, lit orange low down, a white crown rolling out on top; after the valve shuts it lets go of the ground and tears.
    hd = the way to her: nothing rolls toward her"""
    s = g[2]
    if not 0 <= b < len(TOP): return
    x0, y0 = gp(g); Ht = 118 * s; zt = Ht * TOP[b]; lift = max(0., b - 8) * 10 * s; tear = clamp((b - 9) / 5); nj = 16; grow = min(1., .55 + .15 * b) * (1 - clamp((b - 11) / 4) ** 1.3)
    for j in range(nj):
        q = (j + .5) / nj; z = lift + (zt - lift) * q + 3 * s * math.sin(b * .7 + j)
        if z > zt + 2: continue
        arm = arms(g)[j % len(arms(g))]; sd = 1 if (j + i) % 2 else -1; low = clamp(1 - z / (30 * s + 6))
        R = (8.6 + 8.0 * q) * s * grow * (1 - .30 * tear) * (.66 + .34 * (1 - low)) * (1.0, .80, 1.12, .88, .96)[(j + 2 * i) % 5]
        x = x0 + arm * float(bend(g, z, b)) + sd * ((5.0 + 4.5 * q) * s + 7 * low * s) + 2.0 * math.sin(z / 11 + b * .9 + i * 2) + 1.2 * math.sin(z / 5 + i)
        if R < 2.4: continue
        C.lump(x, y0 - z, R, gnear(g, z) - 2 + 7 * q + sd * 1.0 - 2 * low, 1.15 - .95 * q - .035 * b, z, j * 1.7 + b * .3 + i, i * 13 + j, tear)
    for arm in arms(g):                                                 # the crown rolls out at the top and to the sides
        xc = x0 + arm * float(bend(g, zt, b))
        for j, (ox, oz, rr) in enumerate(((0, 2, 1.0), (-11, -4, .74), (12, -5, .80), (4, 10, .58), (-6, 8, .50))):
            ox = ox * (1.25 if ox * arm * (1 if g[4] >= 0 else -1) > 0 else .8); R = 15 * s * rr * grow * (1 - .35 * tear) * (.78 if g[6] else 1.)
            if R > 2.4: C.lump(xc + ox * s * (1 + .5 * tear), y0 - zt - oz * s, R, gnear(g, zt) + 2, .30 - .05 * b - .1 * j, zt, j * 2.1 + b * .25, i * 7 + j, tear)
    if b < 6:                                                           # the collar the burst throws out along the ground; none rolls toward her
        for j in range(8):
            a = j * 2 * math.pi / 8 + i; to = math.cos(a) * hd[0] + math.sin(a) * hd[1]; r = (7 + 5.5 * b ** .8) * s * (1 - .45 * max(0., to)); R = (3.2 + 1.4 * b) * s * (1 - clamp((b - 3) / 3)) * (.8 + .3 * math.sin(j * 2.3 + i)) * (1 - .6 * max(0., to))
            X, Y = x0 + math.cos(a) * r, y0 + math.sin(a) * r * K; z = R * .7 + b * .8
            if R > 1.3: C.add(X, Y - z, R, R * .9, .55 * (Y - FY) + .1 * z + 2 * math.sin(a), 1.0 - .14 * b, z)


def spray(g, i, b):
    """scalding drops thrown out of the top of the column, falling back on its far side -> [(x, y, r, vx, vy)]"""
    s = g[2]; x0, y0 = gp(g); r = np.random.default_rng(160 + i); out = []; sg = 1 if g[4] >= 0 else -1
    for j in range(int((16 if g[6] else 10) * s)):
        b0 = r.uniform(.5, 7.5); t = b - b0; arm = arms(g)[j % len(arms(g))]; sg_ = arm if g[6] else sg; a = -math.pi / 2 + sg_ * r.uniform(-.35, 1.25); sp = r.uniform(2.5, 5.5) * s ** .5; zt = (34 if g[6] else 58) * s * .95
        if not 0 <= t < 7: continue
        X = x0 + (0 if g[6] else arm * float(bend(g, zt, b0))) + math.cos(a) * sp * t * 1.3; Y = y0 - zt + math.sin(a) * sp * t + .9 * t * t
        if Y > y0 + 6 * s: continue
        out.append((X, Y, (1.1, 1.6, 2.0)[j % 3] * (1 if t < 5 else .7), math.cos(a) * sp, math.sin(a) * sp + 1.8 * t))
    return out


# ================================================================================================ THE ORB
def water(lay, G, rim=True): steps(lay, G, (.08, .42, .78, 1.08), (SCALD[1], SCALD[2], SCALD[3], SCALD[4]), RIM if rim else None, .4, 5)


def orb(lay, x, y, R, spin, vx=0., vy=0.):
    """the ball of boiling water: flat tones lit from above, a spiral of light that turns as it spins, bubbles inside; at speed it is drawn out behind"""
    v = math.hypot(vx, vy); ux, uy = (vx / v, vy / v) if v > .5 else (1., 0.); sk = 1 + min(.9, v / 30)
    px, py = _gx - x, _gy - y; a = px * ux + py * uy; c = -px * uy + py * ux; a = np.where(a < 0, a / sk, a); D = np.hypot(a, c); th = np.arctan2(py, px)
    sh = -(px * .55 + py * .85) / R; sp = np.sin(2 * th - spin + 2.6 * D / R) * np.clip(D / R, 0, 1)
    G = np.where(D < R, np.clip(.62 + .34 * sh + .34 * sp + .25 * (D < R * .45) * (sh > 0), 0, 2), 0).astype(np.float32); water(lay, G)
    for j in range(2):                                                  # bubbles that rise inside it
        e = spin * .7 + j * 3.1; lay.px(x + math.cos(e) * R * .45, y + math.sin(e) * R * .35, SCALD[4])


def wisp_c(lay, x, y, k):
    """the last of the splash: one curl of mist that rises off the wet spot"""
    b = (1., .6)[k]; P = [(x + 2.5 * math.sin(t * 5 + k), y - 8 - 12 * t - 4 * k) for t in np.linspace(.15 * k, .9, 6)]; lay.alpha = .8; taper(lay, P, max(1, round(4 * b)), 1, FW.COOL[3]); taper(lay, [(a - .6, b_ - .8) for a, b_ in P[:-1]], max(1, round(4 * b) - 2), 1, FW.COOL[5]); lay.alpha = 1.


def side_of(d):
    """screen x sign of her casting hand; the orb swings out on that side"""
    return 1 if d.hand[0] >= FX else -1


def apex(d):
    """the top of the arc, where the orb leaves the part cast: up from her hand, a little forward and out to the side of the hand"""
    x, y = d.hand_at(REL); sx = side_of(d) * (10 if d.near else 4); return x + sx + d.dx * 16, y - 26 + d.dy * 16


def come(d):
    """where the orb is on the first frame of boil_start (relative to the landing spot): it comes down from her side, from the side of her hand when she faces us"""
    lx = side_of(d) * 16 if d.near else 0; return FX - d.dx * 10 + lx, FY - d.dy * 10 - 24, FX - d.dx * 10 + lx, FY - d.dy * 10


def cast(st, d, f):
    """drops and steam are pulled into her hand into a ball of boiling water that turns and steams (0-2); at frame 3 she hurls it: it flies up in a short arc out to the side of her hand,
    spinning, a tail of steam behind it; at frame 5 it has left this part (it comes down in boil_start); the tail drifts and thins"""
    lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); hx_, hy_ = d.hand_at(min(f, REL)); st.mark('emission', hx_, hy_); r = np.random.default_rng(9)
    out = math.atan2(hy_ - FY + 24, hx_ - FX); C0, C = Billows(), Billows(); small = .80 if d.near else 1.
    for i in range(14):                                                 # drops and sparks drawn into her hand
        a, r0, o = out + r.uniform(-1.7, 1.4), r.uniform(15, 30), r.uniform(-1.6, 1.4); t = (f - o) / 2.2
        if 0 <= t < 1:
            q = r0 * (1 - t) ** 1.2 + 4; e = a + (.9 if i % 2 else -.7) * t; X, Y = hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .85
            if i % 3: drop(lay, X, Y, (1.2, 1.7)[i % 2], -math.cos(e) * 4, -math.sin(e) * 4)
            else: lay.line([(X + math.cos(e) * 3, Y + math.sin(e) * 3), (X, Y)], RED[3], 1); lay.px(X, Y, RED[4], 1)
    ax_, ay_ = apex(d); A = d.hand_at(REL)
    path = lambda q: (A[0] + (ax_ - A[0]) * q, A[1] + (ay_ - A[1]) * q - 7 * math.sin(math.pi * q) * (1 - q))
    if f < REL:                                                         # the ball forms and spins in her palm, a thin collar of steam turning behind it
        g = (.5, .75, 1.0)[f] * small
        for j in range(4): e = j * 1.571 + f * .9 + .5; q = (5.2 + 1.0 * (j % 2)) * g; C0.add(hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .7 - 2, (2.0 + .6 * (j % 3)) * g, (1.8 + .6 * (j % 3)) * g, -3, .55 + .3 * math.sin(e), 30)
        m = C0.mask(4); C0.paint(lay, m); orb(lay, hx_, hy_ - 1, (3.2, 4.4, 5.6)[f] * small, f * 1.9); st.pool(hx_, hy_ + 10, 14 + 3 * f, HOTL, .08 + .03 * f)
    t = f - REL
    if 0 <= t < 2:                                                      # thrown: it flies up out of her hand, spinning, drawn out by its speed
        q = (.42, 1.0)[t]; x, y = path(q); x1, y1 = path(q - .25); orb(lay, x, y, 6.0 * small, f * 1.9, (x - x1) * 1.6, (y - y1) * 1.6); st.pool(x, y + 14, 16, HOTL, .10)
        if t == 0: st.pool(hx_, hy_, 14, HOTL, .14)
        for j in range(3):                                              # drops flung off it as it turns
            e = f * 1.9 + j * 2.1; drop(lay, x + math.cos(e) * 8, y + math.sin(e) * 6, 1.2, math.cos(e) * 3, math.sin(e) * 3 + 1)
    for j in range(7):                                                  # the tail of steam it leaves on the arc: puffs that swell, rise and tear
        q0 = .10 + .13 * j; born = REL + (0 if q0 < .42 else 1); k = f - born; qo = (.42, 1.0)[f - REL] if 0 <= f - REL < 2 else 9
        if k < 0 or q0 > qo - .08: continue
        x, y = path(q0); R = (1.6 + .9 * k) * (1 - clamp((k - 1.2) / 3.0)) * small * (1.15 if j % 2 else .85)
        if R > 1.3: C.lump(x + .8 * k * (1 if j % 2 else -1), y - 2.4 * k, R, 2 - j * .2, .55 - .12 * k, 20, j * 1.3 + k, j, clamp((k - .8) / 2.5))
    if f >= 7: wisp_c(lay, *path(.6), f - 7)
    m = C.mask(4)
    if m.any(): C.paint(lay, m)
    return st


# ================================================================================================ THE SCENE AT THE TARGET
def splash(st, d, C, e):
    """the orb comes down (e -3), plunges into the ground (e -2) and splashes: a crown of drops, a ring of water, a puff of steam that rises and tears; the wet spot it leaves"""
    lay = st.front; x0, y0, gx0, gy0 = come(d); hd = her(d)
    if e == -3:                                                         # coming down, fast, drawn out by its speed; its shadow on the ground under it
        orb(lay, x0, y0, 6.0, 7.0, (FX - x0) * .5, (FY - 3 - y0) * .9); st.shade(gx0, gy0, 4, 2); st.pool(x0, y0 + 12, 14, HOTL, .10); return
    k = e + 2
    if k < 0: return
    if k == 0:                                                          # the plunge: the ball flattens into the ground
        lay.disc(FX, FY - 2, 6.5, 3.4, SCALD[1]); lay.disc(FX - 1, FY - 3, 4.5, 2.2, SCALD[3]); lay.px(FX - 2, FY - 4, SCALD[4], 1)
    R_ = np.random.default_rng(31)
    for j in range(12):                                                 # the crown of drops: thrown up and out, never toward her
        a = -math.pi / 2 + R_.uniform(-1.35, 1.35); sp = R_.uniform(2.0, 4.0); tt = k + R_.uniform(0, .8)
        if math.cos(a) * hd[0] + math.sin(a) * hd[1] > .5: a = a + math.pi * .5 * (1 if math.cos(a) * hd[1] - math.sin(a) * hd[0] > 0 else -1)
        X, Y = FX + math.cos(a) * sp * tt * 1.4, FY + math.sin(a) * sp * tt * .8 + .9 * tt * tt
        if Y < FY + 3 and tt < 4: drop(lay, X, Y, (1.1, 1.6)[j % 2], math.cos(a) * sp, math.sin(a) * sp + 1.8 * tt)
    if k < 4:                                                           # a ring of water that runs out over the sand
        rr = 6 + 6 * k; ring = (np.abs(np.hypot(_gx - FX, (_gy - FY) / K) - rr) < 1.0 + .3 * k); st.ground.alpha = 1 - .25 * k; st.ground.put(ring, SCALD[2 if k < 2 else 1]); st.ground.alpha = 1.
        st.pool(FX, FY, 18 + 6 * k, HOTL, (.30, .22, .14, .07)[k]); st.pool(FX, FY, 14 + 4 * k, GLOW, (.20, .16, .10, .05)[k])
    for j, (ox, oz, rr) in enumerate(((0, 0, 1.), (-6, -2, .75), (6, -1, .68), (2, 5, .6), (-3, 7, .45))):   # the puff of steam: it rises and tears
        R = (3.6 + 1.2 * k) * rr * (1 - clamp((k - 2.2) / 2.6)); X = FX + ox * (1 + .3 * k) + 1.5 * k * (1 if j % 2 else -1) * (k > 2); Y = FY - 3 - oz - 3.2 * k
        if R > 1.6: C.lump(X, Y, R, 2 - j * .4, .95 - .22 * k, 8 + oz, j * 1.9 + k, j, clamp((k - 2) / 3))


def boil(st, d, e):
    """everything at the target at erupt time e (boil_start: e = -3..-1, erupt: 0..23)"""
    G = geo(d); hd = her(d); st.mark('impact_center', FX, FY); C = Billows(); items = []; lay = st.front
    splash(st, d, C, e)
    if e >= -2:
        damp(st, G, clamp(.45 + .25 * (e + 2) + .02 * max(0, e)))
        for i, g in enumerate(G):
            b = e - g[3]; s = g[2]; p = clamp((e + 3) / 3 * (1.1 - .1 * i)); op = clamp(p * 1.2 + .2 * max(0, e))
            hot = (.55 + .45 * clamp((b + 4) / 4)) if b < 0 else (1.0, 1.0, .95, .9, .85, .8, .75, .7, .62, .55, .50, .46, .42)[min(b, 12)]
            cracks(st, g, i, op, hot); k = clamp(.25 + .75 * clamp((b + 4) / 4)) * min(1., (e + 3) / 2.5) if b < 0 else 1.; pool(st, g, i, k, e, 1, (1.0, 1.0, .9, .8, .8, .8, .7, .6, .3)[b] if 0 <= b < 9 else 0)
            if b < 0: bubbles(st, g, i, e, 6, k)
            elif b >= 11: bubbles(st, g, i, e - NE_, NP, 1., rel=None)
            trunk(C, g, i, b, hd)
            for arm in ((0,) if g[6] else (1,)):
                q = shaft(g, i, b, arm)
                if q is not None: items.append(q)
            if b < 0 and e >= -1:                                       # it hisses before it blows: little jets of steam out of the cracks
                for j in range(2):
                    ph = ((e + 4) * .37 + j * .5 + i * .3) % 1; a = j * 3.1 + i * 1.7; x, y = gp(g); X, Y = x + math.cos(a) * (6 * s + 3), y + math.sin(a) * (6 * s + 3) * K; R = (1.6 + 2.6 * ph) * (1 - ph ** 2)
                    if R > 1.2: C.add(X + 2 * ph, Y - 3 - 9 * ph, R, R * .9, .55 * (Y - FY) + 2, .5 - .5 * ph, 8)
            if 0 <= b < 9: lg = (.30, .52, .45, .36, .28, .22, .16, .12, .08)[b] * (.5 + .5 * s) * (.75 if i == 1 else 1.); st.pool(*gp(g), (16 + 26 * s) * (.6 + .12 * min(b, 4)), GLOW, lg)
            if 0 <= b < 4: st.pool(*gp(g), (22 + 34 * s) * (.5 + .25 * b), HOTL, (.20, .14, .08, .04)[b] * s)
            if b < 0: st.pool(*gp(g), 10 + 8 * s, (255, 100, 40), .14 * op)
            for x, y, r, vx, vy in spray(g, i, b): drop(st.debris, x, y, r, vx, vy)
    m = C.mask(30); tmp = Lay(); C.paint(tmp, m); on = tmp.on(); Zc = np.where(on, cv2.dilate(np.where(m, C.near, -1e4).astype(np.float32), np.ones((3, 3), np.uint8)), -1e4)
    best = np.where(on, Zc, -1e9).astype(np.float32); lay.a[on] = tmp.a[on]
    for Gf, Z in items:
        t2 = Lay(); steps(t2, Gf, (.06, .26, .52, .80, 1.06), SCALD, RIM, .5, 8); o2 = t2.on(); Zf = np.where(Z > -9e3, Z, cv2.dilate(Z, np.ones((5, 5), np.uint8))); k = o2 & (Zf + 1.0 > best); k = isl(k, 8) | (k & ~isl(o2, 8)); lay.a[k] = t2.a[k]; best[k] = np.maximum(best[k], Zf[k])
    if e >= NE_ - 9: wisps(st, G, e - NE_, clamp((e - (NE_ - 9)) / 6))
    return st


def wisps(st, G, T, g=1., stop=None):
    """curls of steam off the pools: thin ribbons of mist that let go of the water, rise and lean"""
    lay = st.front; lay.alpha = .80
    for i, age, life, r in cyc(T, NP, 5, (11, 14.5), 77, None, stop):
        k = age / life; gg = G[i % 3]; x, y = gp(gg); s = gg[2]; x += r.uniform(-4, 4) * s; sg = (1 if gg[4] >= 0 else -1) if abs(gg[4]) > .2 else (1 if i % 2 else -1); b = (1.0, .8, 1.2)[i % 3] * g * math.sin(math.pi * min(1, (k + .05) ** .85)) ** .7
        t0 = clamp(k * .9 - .15); t1 = clamp(.35 + .9 * k ** .6); up = .75 if abs(gg[4]) > .2 else 1.
        if b < .25 or t1 - t0 < .12: continue
        P = [(x + sg * (3 * math.sin(2 * math.pi * t * 1.1 + k * 4 + i)) * (.5 + t) + sg * (6 + 10 * (1 - up) * 2) * k * t, y - 3 - (2 + 24 * t) * (.8 + .5 * k) * up - 6 * k) for t in np.linspace(t0, t1, 7)]
        w0 = max(1, round(4.4 * b * (1 - t0))); taper(lay, P, w0, 1, FW.COOL[3]); taper(lay, [(px - .6, py - .8) for px, py in P[:-1]], max(1, w0 - 2), 1, FW.COOL[5])
    lay.alpha = 1.


def pools(st, d, T, dry=0.):
    """the loop: three boiling pools, bubbles, breathing cracks, curls of steam"""
    G = geo(d); st.mark('impact_center', FX, FY); damp(st, G, 1., 1 - dry)
    for i, g in enumerate(G):
        s = g[2]; h = (.46 + .06 * math.sin(2 * math.pi * T / NP + i * 2.1)) * (1 - dry * 1.5); cracks(st, g, i, 1, h, 1 - dry ** 1.4); k = 1 - .9 * dry ** 1.3; pool(st, g, i, k, T, 0, 0, 1 - dry ** 3)
        if dry < .6: bubbles(st, g, i, T, NP, k, stop=None if dry == 0 else 0)
        st.pool(*gp(g), 12 + 6 * s, (255, 110, 50), max(0., .12 + .03 * math.sin(2 * math.pi * T / NP + i * 2.1)) * (1 - dry * 1.5))
    wisps(st, G, T, 1 - .9 * dry, None if dry == 0 else 0)
    return st


# ================================================================================================ PARTS
def forward(d, phase, f):
    st = Stage()
    if phase == 'cast': return cast(st, d, f)
    if phase == 'boil_start': return boil(st, d, f - NB)
    if phase == 'erupt': return boil(st, d, f)
    if phase == 'pools': return pools(st, d, f)
    return pools(st, d, f, ((f + .6) / NX) ** 1.1)


def draw(anim, d, phase, f): return fwwa_draw(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return fwwa_meta(d, phase)
    G = geo(d); sz = {0: 'medium', 1: 'small', 2: 'big'}
    ev = {'cast': [(0, 'anticipation'), (REL, 'release'), (REL + 1, 'orb_apex')], 'boil_start': [(0, 'orb_falls'), (1, 'orb_plunges')],
          'erupt': [(G[i][3], 'geyser_burst', {'size': sz[i], 'hit': i + 1}) for i in range(3)] + [(NE_ - 1, 'steam_gone')],
          'pools': [], 'pools_end': [(NX - 1, 'ground_clear')]}[phase]
    nxt = {'cast': None, 'boil_start': 'erupt', 'erupt': 'pools', 'pools': 'pools_end', 'pools_end': None}[phase]
    m = {'events': sorted(ev, key=lambda e: e[0]), 'next': nxt, 'depth': {} if phase == 'cast' else {k: 'y_sorted' for k in ('front', 'debris')}}
    if phase == 'cast': m.update(origin='caster_feet', note=f'the orb leaves her hand at frame {REL} (150 ms) and leaves this part after frame {REL + 1}; start boil_start at the landing spot {T_BOIL} ms after the cast (it shows the orb coming down, then the plunge at {T_BOIL + 50} ms); erupt follows at {T_ERUPT} ms, its geysers burst on its frames 0, 4, 8 ({T_ERUPT}, {T_ERUPT + 200}, {T_ERUPT + 400} ms; the game hits at 380, 570, 760)')
    else: m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 60}, note='drawn for this facing: the geysers stand aside of her and bend away, so nothing covers her when the spot is 40 px or more ahead')
    if phase == 'erupt': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 60})
    return m


VIEW = {'forward': ((340, 420), lambda dn: (round(170 - DIRS[dn][0] * 62), round(300 - DIRS[dn][1] * (40 if DIRS[dn][1] < 0 else 120))))}


def timeline(anim, d):
    if anim == 'area': return fwwa_timeline(d)
    T = (d.dx * REACH, d.dy * REACH); t = T_ERUPT + NE_ * 50
    return {'len': 3700, 'moments': [100, 150, 200, 250, 300, 450, 700, 1000, 2000], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (600, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'boil_start', 'at': T_BOIL, 'pos': T}, {'part': 'erupt', 'at': T_ERUPT, 'pos': T}, {'part': 'pools', 'at': t, 'until': 2830, 'pos': T}, {'part': 'pools_end', 'at': 2830, 'pos': T}]}


# ================================================================================================ AREA (tier 3, radius 104): red cracks run out from her to a ring round her; at each of the game's four hits
# (210, 400, 590, 780 ms, full radius every time) three geysers of scalding water blow on that ring, in a trunk of steam; a channel of boiling water joins them.
# The steam is FW's area steam (a torn thickness field, three tones, no outline). At the end the steam drifts off in veils, the channel drains, the cracks stay a while.
# Everything but her hand is the same for every direction ('any'); it keeps 6 px off her silhouette in all eight directions and 20 px off her feet.
fwwa_R, fwwa_RC = 104, 94                                             # the game's radius; the ring the geysers stand on
fwwa_GAME = (210, 400, 590, 780)                                      # the game's hits (full radius each time)
fwwa_HITS = (320, 400, 590, 780)                                      # when each wave of geysers blows: the first waits for the water from her hand
fwwa_ARR = (290, 330, 440, 600)                                       # when the runnel reaches the wave's spot: the spots heat from then on
fwwa_NT = 222                                                         # the part runnels starts at the thrust
fwwa_NMS = [50] * 20 + [80] * 6
fwwa_GT = 150                                                         # the part geysers starts 150 ms after the cast (the first ones hiss before they blow)
fwwa_GMS = [50] * 26 + [80] * 8
fwwa_GRT = 100                                                        # the part ground starts 100 ms after the cast
fwwa_RMS = [50] * 24 + [80] * 14
fwwa_PH = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'runnels': (len(fwwa_NMS), fwwa_NMS, False), 'ground': (len(fwwa_RMS), fwwa_RMS, False, 'any'), 'geysers': (len(fwwa_GMS), fwwa_GMS, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': fwwa_PH, 'kind': 'geyser_ring', 'body': 'cast_hold'}
VIEW['area'] = ((300, 300), lambda dn: (150, 220))
# (angle in degrees: 0 east, 90 toward the viewer, size, which hit). None stands straight in front of her or straight behind her
fwwa_SPOTS = ((-135, .80, 0), (-15, .76, 0), (118, .52, 0), (-75, .84, 1), (45, .66, 1), (165, .70, 1), (-165, .74, 2), (-45, .80, 2), (62, .52, 2), (-105, .86, 3), (15, .70, 3), (135, .62, 3))


def fwwa_geo():
    """the geysers as FWW's forward geysers describe them: (x, y before the squash, size, hit, lean, curve, split); they lean away from her"""
    out = []
    for a, sz, h in fwwa_SPOTS:
        r = math.radians(a); c = math.cos(r); out.append((fwwa_RC * c, fwwa_RC * math.sin(r), sz, h, .16 * c, .03 * c, 0))
    return out


def fwwa_kit():
    return FW


@lru_cache(None)
def fwwa_keep(t0, t1, grow):
    """her silhouette in all eight directions at once, grown: the parts drawn once must keep off every one of them"""
    m = np.zeros((H, W), bool)
    for dn in DIRS: m |= FW.fwa_keep(dn, t0, t1, grow)
    return m


def fwwa_room(t0, t1): return cv2.distanceTransform((~fwwa_keep(t0, t1, 0)).astype(np.uint8), cv2.DIST_L2, 5)


def fwwa_cast(d, f):
    """the ball of boiling water forms in her raised palm, steaming (0-3); at the thrust (4) it bursts out of her hand: drops fly the way she faces, a puff of steam; 5-6 they fall, the puff thins"""
    st = Stage(); st.mark('caster_feet', FX, FY); x, y = FW.fwa_hand(d, f); st.mark('emission', x, y); lay = st.cast_back if d.name == 'N' else st.cast; t0, t1 = FW.fwa_CT[f], FW.fwa_CT[f + 1]
    M6 = FW.fwa_keep(d.name, t0, t1, 6); D, Hm, Tm = (np.zeros((H, W), np.float32) for _ in range(3))
    if f <= 3:
        rg = np.random.default_rng(9); tx, ty = FW.fwa_hand(d, 3); out = math.atan2(ty - FY + 24, tx - FX)
        for i in range(12):                                             # drops and sparks pulled into her palm
            a, r0, o = out + rg.uniform(-1.6, 1.4), rg.uniform(14, 26), rg.uniform(-1.6, 1.4); t = (f - o) / 2.4
            if not 0 <= t < 1: continue
            q = r0 * (1 - t) ** 1.2 + 4; e = a + (.9 if i % 2 else -.7) * t; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85
            if M6[int(round(Y)), int(round(X))] and math.hypot(X - x, Y - y) > 8: continue
            if i % 3: drop(lay, X, Y, (1.2, 1.6)[i % 2], -math.cos(e) * 4, -math.sin(e) * 4)
            else: lay.line([(X + math.cos(e) * 3, Y + math.sin(e) * 3), (X, Y)], RED[3], 1); lay.px(X, Y, RED[4], 1)
        g = (.55, .75, .95, 1.05)[f]
        for j in range(4): e = j * 1.571 + f * .9 + .5; q = 5.0 * g; FW.fwa_add(D, Hm, x + math.cos(e) * q, y + math.sin(e) * q * .7 - 2, 2.2 * g, 2.0 * g, .9, .8)
        FW.fwa_vapour(lay, FW.fwa_tear(D, f, .2), Hm); orb(lay, x, y - 1, (3.0, 4.0, 5.0, 5.6)[f], f * 1.9); st.pool(x, y, 10 + 2 * f, HOTL, .08 + .03 * f, 1); st.pool(x, y, 8 + f, GLOW, .06 + .02 * f, 1)
    else:
        k = f - 4; X0, Y0 = fwwa_p0(d.name); sd = 1 if X0 >= FX else -1; cx_, cy_ = X0 + sd * 5, y - 3
        P = lambda q: ((1 - q) ** 2 * x + 2 * q * (1 - q) * cx_ + q * q * X0, (1 - q) ** 2 * y + 2 * q * (1 - q) * cy_ + q * q * Y0)
        B = fwwa_Suds(None); q0 = (0., .42, .80)[k]; l = math.hypot(X0 - x, Y0 - y) + 10
        for q in np.linspace(q0, 1, 44):                              # the stream of boiling water: out of her hand to the side, down to the ground
            X, Y = P(q); w_ = (1.3 + 1.5 * q) * (1 + .16 * math.sin(q * l * .5 - f * 2.4)); B.scr(X, Y, w_, 2 * q)
        m = B.mask(isle=6); B.draw(lay, m, SCALD); fwwa_outline(lay, m)
        rg = np.random.default_rng(13)
        for j in range(9):                                            # where it strikes: a crown of scalding drops
            e = 2 * math.pi * j / 9 + rg.uniform(-.3, .3); v = rg.uniform(2.5, 4.5); vz = rg.uniform(2.5, 4.5); t_ = k + .6; z = vz * t_ - 1.2 * t_ * t_
            if z > 0: drop(lay, X0 + math.cos(e) * v * t_, Y0 + math.sin(e) * v * t_ * K - z, (1.6, 1.2, .9)[j % 3], math.cos(e) * v * .6, (math.sin(e) * v * K - (vz - 2.4 * t_)) * .6)
        for j in range(4): e = j * 1.571 + .4; FW.fwa_add(D, Hm, X0 + math.cos(e) * (3 + 3 * k), Y0 - 3 - 4 * k + math.sin(e) * 2, 2.6 + k, 2.4 + k, .9 - .2 * k, 1.0 - .2 * k, 0., Tm, .25 * k)
        for j in range(3): e = j * 2.1 + .5; FW.fwa_add(D, Hm, x + math.cos(e) * (2 + 2 * k), y - 2 - 2 * k, 1.8 + .5 * k, 1.7 + .5 * k, .7 - .2 * k, .9, 0., Tm, .3 * k)
        FW.fwa_vapour(lay, FW.fwa_tear(D, f, .3 + .15 * k, .05 * k), Hm, Tm=Tm)
        st.pool(X0, Y0, 16, HOTL, (.22, .14, .07)[k], 1); st.pool(x, y, (10, 6, 4)[k], HOTL, (.10, .05, .02)[k], 1)
    for l in st.L.values(): l.cut(M6 & (np.hypot(_gx - x, _gy - y) > 9))
    return st


def fwwa_p0(dn):
    """where the stream from her hand strikes the ground: on the side of her hand, 40 px out (at least 22 px from her feet on screen)"""
    hx_, _ = FW.fwa_hand(Dir(dn), 4); sd = 1 if hx_ > FX + 1 else -1 if hx_ < FX - 1 else (1 if DIRS[dn][0] >= 0 else -1); a = .55 if sd > 0 else math.pi - .55
    return FX + math.cos(a) * 40, FY + math.sin(a) * 40 * K


@lru_cache(None)
def fwwa_paths(dn):
    """the four runnels from where the stream struck to the nearest geyser of each wave: they fan out on her hand's side, never behind her, always 40 px or more from her feet"""
    G = fwwa_geo(); X0, Y0 = fwwa_p0(dn); a0 = math.atan2((Y0 - FY) / K, X0 - FX); out = []
    for h in range(4):
        g = min((g for g in G if g[3] == h), key=lambda g: abs((math.atan2(g[1], g[0]) - a0 + math.pi) % (2 * math.pi) - math.pi)); ah = math.atan2(g[1], g[0]); dl = (ah - a0 + math.pi) % (2 * math.pi) - math.pi; Rg = fwwa_RC - 6; P = []
        for q in np.linspace(0, 1, 30):
            a = a0 + dl * (1 - (1 - q) ** 2); r = 40 + (Rg - 40) * q ** 1.2 + 2.2 * math.sin(q * 11 + h * 2) * 4 * q * (1 - q); P.append((FX + math.cos(a) * r, FY + math.sin(a) * r * K))
        out.append(P)
    return out


def fwwa_runnels(d, f):
    """at the thrust the water splits where it struck into four hot runnels that run out over the ground, each to the spot of one wave; when the wave has blown they break up and leave a damp trace"""
    st = Stage(); st.mark('caster_feet', FX, FY); t = fwwa_NT + sum(fwwa_NMS[:f]); lay = st.ground; X0, Y0 = fwwa_p0(d.name); st.mark('release_point', X0, Y0)
    for h, P in enumerate(fwwa_paths(d.name)):
        tip = eout(clamp((t - 245) / (fwwa_ARR[h] - 245)), 1.5); gone = clamp((t - fwwa_HITS[h] - 120) / 420); dry = clamp((t - fwwa_HITS[h] - 600) / 500)
        n = max(2, int(round(len(P) * tip)))
        if tip <= 0 or dry >= 1: continue
        Q = P[:n]; keep = [j for j in range(n - 1) if math.sin(j * 1.9 + h) * .5 + math.sin(j * .7 + 2 * h) * .5 > -1 + 2.2 * gone]
        for j in keep:                                                 # the damp trace, then the hot water in it
            lay.alpha = .26 * (1 - dry) + .1; lay.line([Q[j], Q[j + 1]], WET, 4); lay.alpha = 1.
        if gone < 1:
            hot = 1 - clamp((t - fwwa_HITS[h]) / 300)
            for j in keep:
                w = 3 if j > 2 else 2; lay.line([Q[j], Q[j + 1]], RED[1] if hot > .3 else SCALD[0], w + 1); lay.line([Q[j], Q[j + 1]], SCALD[1], w); lay.line([Q[j], Q[j + 1]], SCALD[2], max(1, w - 2))
                if (j + f) % 4 == 0: lay.px(Q[j][0], Q[j][1], SCALD[4], 1)
            for j in range(0, n, 4): st.pool(Q[j][0], Q[j][1], 10, GLOW, .10 * hot * (1 - gone))
            if tip < 1: st.pool(Q[-1][0], Q[-1][1], 12, HOTL, .16)
    k = 1 - clamp((t - 420) / 400)                                     # the little pool where the stream struck
    if k > 0:
        m = isl(np.hypot(_gx - X0, (_gy - Y0) / K) < 4.5 * k + 1.2 * wavp(101, _gx / 5, _gy / 5, 90, 90), 4); lay.put(m, SCALD[1]); lay.put(m & (np.hypot(_gx - X0 + 1, (_gy - Y0 + 1) / K) < 2.5 * k), SCALD[3])
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 24) / 8, 0, 1) * np.clip((FW.fwa_room(d.name, t, t + fwwa_NMS[f]) - 4) / 6, 0, 1))[..., None]
    return st


def fwwa_b(g, t):
    """frames (50 ms) since this geyser blew, at t ms after the cast"""
    return (t - fwwa_HITS[g[3]]) / 50


def fwwa_pre(g, t):
    """-3..0 while the spot heats up before the geyser blows (from when the runnel from her hand reaches its wave); None before that"""
    h = fwwa_HITS[g[3]]; p0 = fwwa_ARR[g[3]]
    return None if t < p0 else -3 + 3 * clamp((t - p0) / (h - p0))


def fwwa_ground(st, t):
    """the geysers' cracks and pools, the channel of boiling water that joins them in uneven arcs, the damp ring: all out on the ring, nothing near her feet"""
    G = fwwa_geo(); X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); aa = np.arctan2(Y, X); u = (aa / (2 * math.pi) + .5) * 48
    end = clamp((t - 1500) / 760)                                     # 0..1: the last part of ground, when everything sinks into the sand
    if t > 300:                                                        # damp: a broad ring under the channel; it dries by shrinking
        w = 9 + 7 * clamp((t - 300) / 700); n = .9 * wavp(86, u, rr / 9, 48, 32) + .5 * wavp(87, u * 2, rr / 5, 96, 32); e_ = w - np.abs(rr - fwwa_RC) + 3 * n
        m = isl(cv2.medianBlur((e_ > 14 * end ** .8).astype(np.uint8), 5).astype(bool), 20) & (rr > 24)
        lay = st.ground; lay.alpha = .16; lay.put(m & ~lay.on(), WET); lay.alpha = 1.
    r = np.random.default_rng(71); lay = st.ground
    for i, g in enumerate(G):                                          # each geyser's own cracks and pool
        b = fwwa_b(g, t); pb = fwwa_pre(g, t)
        if pb is None or end >= .9: continue
        b = b if b >= 0 else pb; op = clamp((b + 3) / 3); hot = 1.0 if b < 0 else max(.3, 1 - b / 16)
        cracks(st, g, i, op, hot * (1 - end)); k = clamp((b + 3) / 3) * (1 - clamp((t - 1350) / 600)); pool(st, g, i, k, b, 1, (1.0, 1.0, .9, .8, .8, .8, .7, .6, .3)[int(b)] if 0 <= b < 9 else 0)
        if -3 <= b < 0: bubbles(st, g, i, b, 6, max(.4, k))
    for g in G:                                                        # the scalded ground glows round every geyser and along its channel
        b = fwwa_b(g, t)
        if 0 <= b < 16:
            a0 = math.atan2(g[1], g[0]); L = min(math.pi / 3.2, .14 + .07 * b)
            for j in range(-2, 3): a = a0 + L * j / 2.5; st.pool(*gp((fwwa_RC * math.cos(a), fwwa_RC * math.sin(a))), 14 + 6 * g[2], GLOW, .14 * (1 - b / 16) ** 1.3 * (1 - .3 * abs(j) / 2))
    if 380 < t < 1900:                                                 # the channel: from every geyser that has blown, boiling water runs along the ring both ways and joins the next
        on = np.zeros((H, W), bool)
        for g in G:
            b = fwwa_b(g, t)
            if b < 0: continue
            j_ = G.index(g); a0 = math.atan2(g[1], g[0]) + (.05, -.06, .03)[j_ % 3]; L = min(math.pi / 3.2, .14 + .07 * b) * (.55, .95, .70, .85, .60, 1.0)[j_ % 6]; da = np.abs((aa - a0 + math.pi) % (2 * math.pi) - math.pi); on |= da < L * (1 + .25 * wavp(98, u, 1, 48, 32))
        wd = 3.3 * (1 - clamp((t - 1350) / 450)) + 1.6 * wavp(91, u, t / 400, 48, 32); band = (np.abs(rr - fwwa_RC + 1.5 * wavp(92, u * 2, 1, 96, 32)) < wd) & on
        band &= wavp(97, u * 2, 1, 96, 32) > -.55 + .25 * wavp(99, u, 1, 48, 32)                       # it runs in uneven arcs with gaps, never a closed hoop
        if t > 1350: band &= wavp(93, u * 1.5, 1, 72, 32) > -1 + (t - 1350) / 300
        band = isl(cv2.medianBlur(band.astype(np.uint8), 3).astype(bool), 10)
        if band.any():
            T = .62 + .22 * wavp(94, u * 3, t / 150, 144, 32) + .2 * np.clip((fwwa_RC - rr) / 4, -1, 1); steps(lay, np.where(band, np.clip(T, .05, 1.05), 0).astype(np.float32), (.04, .30, .62, .95), (SCALD[0], SCALD[1], SCALD[2], SCALD[3]), RIM, .4, 4)
            bb = band & (wavp(95, u * 4, t / 60, 192, 32) > .9) & (rr < fwwa_RC); lay.put(bb, SCALD[3])          # it boils: light specks run along it


def fwwa_steam(D, Hm, Tm, g, i, b, t):
    """the trunk of steam round one geyser: billows that roll out at both sides of the water (it shows between them), a crown that rolls over on top and tears off,
    hot low down; when the valve shuts the trunk lets go of the ground and stretches into a veil that rises and thins"""
    s = g[2]; x0, y0 = gp(g); sd = 1 if g[4] >= 0 else -1; grow = min(1., .30 + .22 * b); tq = clamp((b - 9) / 11); v = clamp((b - 8) / 12)
    if b < -.5 or v >= 1: return
    zt = 78 * s * (.35 + .65 * eout(clamp(b / 6), 2)) * (1 + .25 * tq)
    if tq < 1:
        for j in range(8):                                              # the billows up its sides
            q = (j + .5) / 8; z = zt * q * (1 + .8 * tq) + 12 * tq * s; side = 1 if (j + i) % 2 else -1; low = clamp(1 - z / (24 * s + 6))
            x = x0 + float(bend(g, z, b)) + side * (7.0 + 5.5 * q) * s * (1 + .3 * low) + 1.6 * math.sin(z / 9 + b * .8 + i * 2); w = (5.4 + 5.6 * q) * s * grow * (1.0, .78, 1.15, .86, .96)[(j + 2 * i) % 5]
            FW.fwa_add(D, Hm, x, y0 - z, w * (1 + .2 * low), w * (1.0 + 1.2 * tq), (.95 - .2 * q) * (1 - .7 * tq), 1.25 - .85 * q - .05 * b + .3 * low, 0., Tm, tq)
        xc = x0 + float(bend(g, zt, b)); hq = clamp((b - 3) / 6)                     # the crown: it rolls over to the outside, then tears off and rises away
        for j, (ox, oz, rr) in enumerate(((0, 1, 1.0), (-9, -3, .66), (10, -4, .74), (3, 8, .52))):
            ox = ox * (1.35 if ox * sd > 0 else .75); R = 11.5 * s * rr * grow * (1 - .4 * tq)
            if R > 1.4: FW.fwa_add(D, Hm, xc + ox * s + sd * 6 * hq * s, y0 - zt - oz * s - 10 * hq * s - 14 * tq * s, R * 1.15, R * (.9 + .7 * hq), .95 * (1 - .5 * tq), .60 - .07 * b, .25 * sd * hq, Tm, max(.5 * hq, tq))
    if v > 0:                                                           # the veil: a long ribbon that climbs from where it stood, sways, stretches and thins out
        b0 = 10 * v * s + zt * .25 * v; L = min(zt * (.8 + .9 * v) + 8, 100 - b0)                 # it never climbs past 100 px over its spot
        for j in range(7):
            f_ = (j + .5) / 7; z = b0 + L * f_; x = x0 + float(bend(g, min(z, zt), b)) + sd * (3 + 10 * v) * f_ * f_ + 2.2 * math.sin(3.2 * f_ + b * .45 + i)
            FW.fwa_add(D, Hm, x, y0 - z, 4.2 * s * (1 - .3 * f_) * (1 - .3 * v), L / 7 * 1.05, .9 * min(1, (b - 8) / 2) * (1 - .25 * f_) * (1 - .6 * v * v), -.2, .1 * sd * f_, Tm, .3 + .7 * v)
    if b < 5:                                                           # the collar the burst throws out along the ground
        for j in range(7):
            a = j * 2 * math.pi / 7 + i; r = (6 + 5 * b ** .8) * s; R = (2.8 + 1.2 * b) * s * (1 - clamp((b - 2.5) / 2.5)); X, Y = x0 + math.cos(a) * r, y0 + math.sin(a) * r * K
            if R > 1.2: FW.fwa_add(D, Hm, X, Y - R * .7 - b * .8, R, R * .9, .9, 1.1 - .15 * b)


def fwwa_geysers(t, t0, t1):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + fwwa_R, FY); G = fwwa_geo(); M6, M7 = fwwa_keep(t0, t1, 6), fwwa_keep(t0, t1, 7)
    Db, Hb, Tb, Df, Hf, Tf = (np.zeros((H, W), np.float32) for _ in range(6)); shafts = []
    for i, g in enumerate(G):
        b = fwwa_b(g, t); x0, y0 = gp(g); back = y0 < FY; D, Hm, Tm = (Db, Hb, Tb) if back else (Df, Hf, Tf); pb = fwwa_pre(g, t)
        if b < 0 and pb is None: continue
        if b < 0: b = pb
        if -3 <= b < 0:                                                 # it hisses before it blows: jets of steam out of the cracks
            for j in range(3):
                ph = ((b + 4) * .37 + j * .33 + i * .3) % 1; a = j * 2.1 + i * 1.7; X, Y = x0 + math.cos(a) * (6 * g[2] + 3), y0 + math.sin(a) * (6 * g[2] + 3) * K; R = (1.4 + 2.4 * ph) * (1 - ph ** 2)
                if R > 1.0: FW.fwa_add(D, Hm, X + 2 * ph, Y - 3 - 9 * ph, R, R * 1.3, .9, .9 - .5 * ph)
        if b >= 0:
            fwwa_steam(D, Hm, Tm, g, i, b, t); bi = int(b)
            if bi < len(WH):
                q = shaft(g, i, bi)
                if q is not None: shafts.append((q, back))
            for x, y, r_, vx, vy in spray(g, i, bi): shafts.append(((x, y, r_, vx, vy), back))
            if bi < 9: st.pool(x0, y0, (16 + 24 * g[2]) * (.6 + .1 * min(bi, 4)), GLOW, (.30, .52, .45, .36, .28, .22, .16, .12, .08)[bi] * (.5 + .5 * g[2]))
            if bi < 4: st.pool(x0, y0, (20 + 30 * g[2]) * (.5 + .25 * bi), HOTL, (.20, .14, .08, .04)[bi] * g[2])
        elif b >= -3: st.pool(x0, y0, 10 + 8 * g[2], (255, 100, 40), .12)
    k_ = .20 + .04 * (t / 100)
    for lay, D, Hm, Tm, back in ((st.back, FW.fwa_tear(Db, t / 50, k_), Hb, Tb, True), (st.front, FW.fwa_tear(Df, t / 50, k_), Hf, Tf, False)):
        FW.fwa_vapour(lay, D, Hm, keep=~M7, Tm=Tm); fog = lay.a.copy(); lay.a[:] = 0
        for item, bk in shafts:                                         # the water columns: in front of the steam low down, inside it higher up
            if bk != back: continue
            if len(item) == 5: continue
            Gf, Z = item; t2 = Lay(); steps(t2, Gf, (.06, .26, .52, .80, 1.06), SCALD, RIM, .5, 8); o2 = t2.on(); lay.a[o2] = t2.a[o2]
        lowz = np.zeros((H, W), bool)
        for item, bk in shafts:
            if bk != back or len(item) == 5: continue
            Gf, Z = item; lowz |= (Gf > .05) & (Z > -9e3) & (Z - Z[Z > -9e3].min() > 2.0 if (Z > -9e3).any() else False)
        over = (fog[..., 3] > 0) & ~(lowz & (lay.a[..., 3] > 0)); lay.a[over] = fog[over]
        for item, bk in shafts:
            if bk == back and len(item) == 5: x, y, r_, vx, vy = item; drop(lay, x, y, r_, vx, vy) if 3 < x < W - 4 and 3 < y < H - 4 else None
        lay.cut(M6)
    if st.glow is not None:
        X, Y = _gx - FX, (_gy - FY) / K; st.glow *= (np.clip((np.hypot(X, Y) - 18) / 10, 0, 1) * np.clip((fwwa_room(t0, t1) - 4) / 6, 0, 1))[..., None]
    return st


def fwwa_draw(d, phase, f):
    if phase == 'cast': return fwwa_cast(d, f)
    if phase == 'runnels': return fwwa_runnels(d, f)
    if phase == 'ground':
        st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + fwwa_R, FY); t0 = fwwa_GRT + sum(fwwa_RMS[:f]); fwwa_ground(st, t0)
        if st.glow is not None: st.glow *= np.clip((fwwa_room(t0, t0 + fwwa_RMS[f]) - 4) / 6, 0, 1)[..., None]                 # no light on her
        return st
    t0 = fwwa_GT + sum(fwwa_GMS[:f]); return fwwa_geysers(t0, t0, t0 + fwwa_GMS[f])


def fwwa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': fwwa_R, 'radius_y_px': round(fwwa_R * K)}
    if phase == 'cast':
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'hand_charged'), (4, 'release')],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, the thrust). Start ground 100 ms and geysers 150 ms after the cast, while this part still runs.'}
    def fr(ms, T0, MS):
        acc = T0
        for i, m in enumerate(MS):
            if acc + m > ms: return i
            acc += m
        return len(MS) - 1
    if phase == 'runnels':
        return {'origin': 'caster_feet', 'next': None, 'starts_ms_after_cast': fwwa_NT, 'events': [(0, 'water_strikes_ground')] + [(fr(a, fwwa_NT, fwwa_NMS), 'runnel_reaches_spot', {'wave': i + 1}) for i, a in enumerate(fwwa_ARR)],
                'note': 'ground only, drawn for each direction: the stream from her hand strikes the ground 40 px out on the side of her hand (the release_point anchor) and splits into four runnels of boiling water, one to each wave of geysers; they keep 40 px off her feet. Start it at the thrust, 222 ms after the cast.'}
    if phase == 'ground':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': fwwa_GRT, 'geyser_ring_radius_px': fwwa_RC,
                'events': [(fr(h, fwwa_GRT, fwwa_RMS), 'damage_pulse', {'radius_px': fwwa_R}) for h in fwwa_GAME] + [(len(fwwa_RMS) - 1, 'ground_clear')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': fwwa_R, 'active_frames': [fr(h, fwwa_GRT, fwwa_RMS) for h in fwwa_GAME]},
                'note': 'the same for every direction: the geysers\' cracks and pools, the channel of boiling water in uneven arcs and the damp ring (all on the ring of 94 px). Start it 100 ms after the cast. The game also lays its steam terrain down. The first wave of geysers blows at 320 ms, when the water from her hand has reached it (the game hits at 210 ms).'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': fwwa_GT, 'depth': {'front': 'over_caster', 'back': 'under_caster'},
            'events': [(fr(h, fwwa_GT, fwwa_GMS), 'geysers_blow', {'hit': i + 1, 'count': 3}) for i, h in enumerate(fwwa_HITS)] + [(len(fwwa_GMS) - 1, 'steam_gone')],
            'note': 'the same for every direction: twelve geysers in four waves of three, on a ring of 94 px, in trunks of steam. It keeps 6 px off her silhouette in all eight directions; back = behind her, front = in front of her. Start it 150 ms after the cast.'}


def fwwa_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 104), (160, 104), (-60, 108), (70, 100))):    # preview only: four slimes at the edge of the ring
        x, y = FX + math.cos(math.radians(da)) * r, FY + math.sin(math.radians(da)) * r * K; E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(18)]
    return {'len': fwwa_GRT + sum(fwwa_RMS) + 200, 'moments': [100, 222, 300, 450, 600, 800, 1000, 1400, 1900], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'runnels', 'at': fwwa_NT}, {'part': 'ground', 'at': fwwa_GRT}, {'part': 'geysers', 'at': fwwa_GT}]}
