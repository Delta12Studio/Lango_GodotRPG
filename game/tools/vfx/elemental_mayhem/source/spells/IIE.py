"""IIE - Frozen Rock. Tier 3 projectile, 210 px/s, up to 160 px. Splinters of ice and slate are pulled into her one hand; a wedge of slate forms there and the ice grows back from it into a sheaf, like the shaft of a lance.
She throws it: it flies level, nose first, turning slowly round its own axis, with a ribbon of cold light and freezing mist behind it and hoarfrost on the ground under it.
On the hit it shatters: a cluster of crystals breaks up out of the ground, the slate flies apart and the sheaf bursts into a spray of icicles that stick in the frozen ground all round.
Parts: launch (from her hand to the flight path) > fly_start > fly (loop, the game moves it) > impact > residue (loop) > residue_end. Rock, shadow and trail are separate layers."""
from dirs import *
from sim import rotm, blob, draw as steps_, cloud as cloud_
from IE import Fuse, shard, hoar, vec, fused, TURN, cool, aim, IC, RIME, WHITE, COLD, MISTC, ROCK, FLASH
from III import Blade, needle3, puffs, shoot, TONE, COLD as GLOW
from III_bow import Fly
from FE import band, face
from FFE import torn
from EEE import _flight
from IEE import sheet, breath, _mist, SNOW
from FEE import her, need, soft, table, escape, hand, off_her, stream

ID, NAME, TIER = 'IIE', 'Frozen Rock', 3
N, NL, NS, NI, NR, NE_ = 12, 12, 6, 18, 16, 12                         # frames of fly, launch, fly_start, impact, residue, residue_end
SPEED, STEP, DELAY, HO, GO = 210., 10.5, 260, 9, 5                      # the game's projectile starts at her feet after 260 ms; at 450 ms (frame HO) the game takes over; frame in which it leaves her hand
U0 = SPEED * (HO * 50 - DELAY) / 1000                                   # 39.9 px
ZF, LOOP = 18.0, 100                                                    # height of its flight
PH = {'launch': (NL, 50, False), 'fly_start': (NS, 50, False), 'fly': (N, 50, True), 'impact': (NI, 50, False), 'residue': (NR, 50, True), 'residue_end': (NE_, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((320, 330), lambda dn: (round(160 - DIRS[dn][0] * 100), round(180 - DIRS[dn][1] * (118 if DIRS[dn][1] < 0 else 108))))}

RS = 13.5                                                               # size of the slate
LS = 44.0                                                               # length of the main crystal of the sheaf
SHEAF = ((0, .05, 1.0, .105), (.3, .30, .78, .085), (1.55, .34, .62, .075), (2.8, .26, .84, .085), (4.0, .36, .58, .07), (5.2, .30, .70, .08))      # the crystals behind the slate: (angle round its axis, how far they spread, length, width) as shares of LS
CUFF = ((.9, 1.1, .30, .07), (3.0, 1.2, .26, .065), (4.9, 1.0, .28, .07))        # short crystals that grow out of the back of the slate and hold it: it is wrapped in ice
FREE = {'S': 4.4, 'SE': 3.6, 'SW': 3.6, 'E': 2.0, 'W': 2.0, 'NE': 1.6, 'NW': 1.6, 'N': 2.2}      # frames after the release before the ribbon of light begins (toward the viewer: when it has passed her body)


def spinm(a, t):
    """rotation by t round the unit axis a"""
    X = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * X + (1 - math.cos(t)) * X @ X


def lance(lay, d, x, y, T, s=1.0, g=1.0, white=False):
    """the frozen rock, nose first: a wedge of slate with a pointed nose, rimed, the ice grows back out of it as a sheaf. (x, y) = middle of the slate.
    g = how far the ice has grown back from it. One turn round its own axis per loop"""
    F_ = Fly(d); A = F_.at(1, 0, 0); A = A / np.linalg.norm(A); Bv = F_.at(0, 1, 0); Bv = Bv - A * (Bv @ A); Bv = Bv / np.linalg.norm(Bv); Cv = np.cross(A, Bv); ph = 2 * math.pi * T / N
    q0 = math.cos(ph) * Bv + math.sin(ph) * Cv; q1 = np.cross(A, q0); M = np.stack([A, q0, q1], 1)            # its own axes: x along the flight, turning round it
    r = RS * s; F = Fuse(x, y, int(LS * s * max(g, .3) + r * 2.6 + 10))
    F.rock(r * .78, M, (0, 0, 0), seed=21, faces=13, long=1.35, flat=.85, rime=.30, vein=.05, roots=[((-1.2, .3, 0), .55)])
    F.ice(tuple(A * r * .35), A, r * 1.55, r * .62, 23, tip=.62, sides=6, twist=ph, glass=0.0, mat=1, rime=.10, grain=.07)      # the nose: a pointed wedge of slate
    if g > .05:
        for i, (t, sp, l, w) in enumerate(SHEAF):
            q = ph + t; v = -A + sp * (math.cos(q) * Bv + math.sin(q) * Cv); v /= np.linalg.norm(v); L = LS * l * g * s
            if L > 3: F.ice(tuple(-A * r * .55 + (v + A) * r * .35), v, L + r * .4, max(1.6, LS * w * s * (.55 + .45 * g)), 30 + i * 3, tip=.22 if i else .16, twist=i)
        for i, (t, sp, l, w) in enumerate(CUFF):
            q = ph + t; v = -A * .45 + sp * (math.cos(q) * Bv + math.sin(q) * Cv); v /= np.linalg.norm(v); L = LS * l * min(1, g * 1.6) * s
            if L > 3: F.ice(tuple(-A * r * .30 + v * r * .25), v, L, max(1.4, LS * w * s), 50 + i, tip=.30, twist=i)
    F.draw(lay, **(FLASH if white else {})); return F


SIZE = (.42, .56, .68, .78, .86, .92, .96, .98, 1.0)
ICE = (0, .05, .10, .15, .20, .24)                                      # the ice grows back out of the slate on her hand; it stays short while it is near her and shoots back as it leaves


def grow(d, t):
    """how far the sheaf is out, t frames after the start: no longer than the room between the slate and her body"""
    if t <= GO: return ICE[int(t)]
    X, Y, gx, gy = where0(d, t); u = ((gx - FX) * d.dx + (gy - FY) * d.dy) / (d.dx ** 2 + d.dy ** 2); return max(ICE[-1], clamp((u - 28) / 38))


def bob(T): return 1.5 * math.sin(2 * math.pi * T / N)


@lru_cache(None)
def _spot(dn, i):
    """middle of the slate while it forms (picture i): its own radius and 6 px beyond her palm in the direction of the cast, and moved on until it lies off her"""
    d = Dir(dn); hx, hy = hand(d, i); r = RS * SIZE[i]; n = math.hypot(d.dx, d.dy); x, y = hx + d.dx / n * (r + 6), hy + d.dy / n * (r + 6) - (0 if d.away else r * .3)
    tmp = Lay(); lance(tmp, d, x, y, (GO - HO - NS) - .25 * (GO - i), SIZE[i], ICE[i]); e = escape(d, True); k = need(tmp.on(), her(dn, min(i, 4), 2), e); return x + e[0] * k, y + e[1] * k


def palm(d, t):
    i = int(clamp(t, 0, GO)); a = _spot(d.name, i); b = _spot(d.name, min(i + 1, GO)); return lerp(a[0], b[0], t - i), lerp(a[1], b[1], t - i)


def where0(d, t):
    if t > 60: T = t - LOOP; x, y = d.P(U0 + STEP * (T + NS)); return x, y - ZF - bob(T), x, y
    if t >= HO: x, y = d.P(U0 + STEP * (t - HO)); return x, y - ZF - bob(t - HO - NS), x, y
    if t <= GO: x, y = palm(d, t); return x, y, x, FY + d.dy * 8 + 1
    s = (t - GO) / (HO - GO); x0, y0 = palm(d, GO); g0 = FY + d.dy * 8 + 1; x1, y1 = d.P(U0); sx = s ** 1.8 if d.near else s
    return lerp(x0, x1, sx), lerp(y0, y1 - ZF - bob(-NS), s) - (3 if d.near else 6) * 4 * s * (1 - s), lerp(x0, x1, sx), lerp(g0, y1, s)


@lru_cache(None)
def lift(dn):
    """how far it must go up over her head (facing away) or on along its way (else) after the release and in fly_start, frame by frame, so that it never lies on her"""
    d = Dir(dn); e = escape(d); req = {GO: 0}
    for t in range(GO + 1, HO + NS):
        x, y, gx, gy = where0(d, t); tmp = Lay(); lance(tmp, d, x, y, t - HO - NS, SIZE[min(t, 8)], grow(d, t)); req[t] = need(tmp.on(), her(dn, 4, 3), e)
    return soft(req)


def where(d, t):
    """middle of the slate on the canvas of her feet, t frames after the start of the cast, and the ground point under it. From t = 60 on: the endless flight of the loop, T = t - LOOP"""
    x, y, gx, gy = where0(d, t)
    if GO < t < HO + NS:
        k = table(lift(d.name), t); e = escape(d)
        if d.away: y -= k
        else: x += e[0] * k; y += e[1] * k; gx += e[0] * k; gy += e[1] * k
    return x, y, gx, gy


def path(d, t, amax, n, cut=0):
    A = np.linspace(cut, amax, n); P = np.array([where(d, t - a)[:2] for a in A]); P[:, 1] -= .35 * A ** 1.3; return A, P


def shadow(st, d, x, y, s=1.0):
    st.shade(x - d.dx * 10 * s, y - d.dy * 6 * s + 1, 22 * s, 8 * s, .22); st.shade(x + 1, y + 1, 11 * s, 5 * s, .40)


# ------------------------------------------------------------------------------------------------ the trail: cold light, freezing mist, splinters, hoarfrost on the ground
AGE = 9.0


def tail(st, d, t, T, o=(0, 0), lay=None, amax=AGE, rel=None, cut=0):
    lay = lay or st.trail; amax = min(AGE, amax); sh = lambda F: np.roll(np.roll(F, int(round(o[1])), 0), int(round(o[0])), 1) if o != (0, 0) else F
    S = np.zeros((H, W), np.float32)
    for i, a, l, r in cyc(T, N, 9, (5.0, 7.4), 21, rel):               # mist in three sizes: a ribbon of lumps, it sinks and tears
        a_ = a + 2.2; top = 6.0 if d.name == 'N' else 9.6
        if a_ > (top if rel is None or cut else min(top, amax - 1.5)) or a < cut - 2: continue
        X, Y, *_ = where(d, t - a_ * .94)
        if rel is not None and math.hypot((X - FX) / 25, (Y - FY + (14 if not d.away else 34)) / (36 if not d.away else 30)) < 1: continue
        v = r.uniform(-1, 1); u = a / l; q = (9.0, 6.0, 7.5)[i % 3] * min(1, .5 + 1.2 * u); S += blob(X + o[0] + d.ax * v * 10, Y + o[1] + d.ay * v * 10 + 2 + 1.0 * a, q * 1.15, q * .85, 1.0) * (1.1 if u < .5 else 1.1 * (1 - u) / .5)
    if S.any(): cloud_(lay, torn(np.clip(S, 0, 1.15), (T % N) / N), MISTC, cut=.26, speck=14, soft=.8)
    if amax - cut > .4:
        n = 28; A, P = path(d, t, amax, n, cut=cut); k = 1 - .9 * (cut / AGE) ** .8
        L = [band(P, T, 22, 1.80 * k, .10, 5, sway=1.8, tear=.32, lump=48)]
        for j, (i0, i1, sd, w_, h_) in enumerate(((1, 18, 12.0, 6.0, 1.15), (3, 24, -10.0, 5.5, 1.0), (8, 28, 7.0, 5.0, .85), (0, 12, -13.5, 5.0, 1.1))):
            if abs(d.dx) < .1 and j in (0, 3): continue
            L.append(band(P[i0:max(i0 + 4, int(i1 * n / 28))], T, w_, h_ * k, .16, 12 + 5 * j, sway=2.0, side=sd, tear=.32, lump=42))
        G = sh(np.maximum.reduce(L)); G = G if rel is None or cut else face(d, G, o, True)
        if cut < 3: steps_(lay, G, (.12, .40, .78, 1.18), COLD[1:5], soft=.5, speck=10)
    for i, a, l, r in cyc(T, N, 15, (4.5, 7), 33, rel):                # splinters break off the sheaf, tumble and drop
        if a > amax or a < cut: continue
        X, Y, gx, gy = where(d, t - a * .9); q = r.uniform(-1, 1); z = r.uniform(.4, 2.2) * a - .50 * a * a; X, Y = X + o[0] + d.ax * q * (5 + 1.4 * a), min(Y + o[1] + d.ay * q * (5 + 1.4 * a) - z, gy + o[1] + 2); an = r.uniform(0, 6.28) + a * r.choice((-.7, .7)); L = r.uniform(1.8, 3.6) * (1 if a < l * .7 else .6); c, s_ = math.cos(an) * L, math.sin(an) * L * .8
        lay.line([(X - c, Y - s_ + 1), (X + c, Y + s_ + 1)], IC[1], 1); lay.line([(X - c, Y - s_), (X + c, Y + s_)], IC[5 if i % 3 else 3], 1)


def frostway(st, d, T, rel=None):
    """flakes of hoarfrost on the ground under its way: they stay where they are in the world and thaw from the rim"""
    for i, a, l, r in cyc(T, N, 9, (5, 6.5) if d.name == 'N' else (7.5, 9.5), 47, rel):
        if rel is not None and T - a < rel + 3 * (d.name == 'N'): continue
        x, y = d.P(-STEP * a, r.uniform(-8, 8)); hoar(st.ground, x, y, r.uniform(5, 9) * min(1, .45 + .3 * a), i * 1.3, 1 - clamp((a / l - .55) / .45))


def fly(st, d, T, rel=None):
    """the frozen rock on its way. The canvas hangs on the game's projectile; in fly_start the rock may still be up over it or a little ahead (see lift)"""
    t = T % N + LOOP if rel is None else HO + NS + T; X, Y, gx, gy = where(d, t); ax, ay = (gx, gy) if rel is None else d.P(U0 + STEP * (t - HO)); o = (FX - ax, FY - ay); x, y, gx, gy = X + o[0], Y + o[1], gx + o[0], gy + o[1]; z = gy - y
    st.mark('projectile_ground', FX, FY); st.mark('shadow_center', gx, gy); st.mark('projectile_center', x, y)
    k = 1 - .65 * clamp(table(lift(d.name), t) / 14) if rel is not None and d.away else 1      # high over her head its shadow and its light on the ground are small and faint
    cool(st, gx, gy, T, 1.1 * k); frostway(st, d, T, rel); shadow(st, d, gx, gy, k); tail(st, d, t, T, o, amax=AGE if rel is None else t - GO - FREE.get(d.name, 2.0), rel=None if rel is None else -9.5)
    lance(st.projectile, d, x, y, T, g=1.0 if rel is None else grow(d, t)); return st if rel is None else off_her(st, d, 4, o)


# ------------------------------------------------------------------------------------------------ the launch: out of her one hand
def launch(st, d, f):
    sg = 1 if d.hand[0] >= FX else -1; hx_, hy = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); away = d.away; cast = st.cast_back if away else st.cast; proj = st.cast_back if away else st.projectile; back_ = st.back if away else st.trail; r = np.random.default_rng(4)
    k = (.5, .8, 1.0, .95, .85, .70, .45, .28, .15, .06, 0, 0)[f]; k and st.pool(hx_ + sg * 3, hy, 14 + 18 * k, GLOW, .50 * k)
    if f < HO:
        x, y, gx, gy = where(d, f); s = SIZE[f]; st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy)
        if f >= 2: shadow(st, d, gx, gy, s * (.6 + .4 * clamp((f - 2) / 4)))
        if f > GO: cool(st, gx, gy, f, .3 + .15 * (f - GO)); tail(st, d, f, f - HO - NS, (0, 0), back_, amax=max(.0, f - GO - FREE.get(d.name, 2.0)), rel=-9.5)
        if f < 4:                                                      # splinters of ice and slate are pulled into her hand
            for i in range(22):
                a0, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(18, 34), -1.6 + 4.6 * i / 22; q = (f - b) / 2.4
                if not 0 <= q < 1 or math.cos(a0) * sg < -.5: continue
                p = lambda q: (x + math.cos(a0 + 1.3 * q) * (r0 * (1 - q) + RS * s * .6), y + math.sin(a0 + 1.3 * q) * (r0 * (1 - q) + RS * s * .6) * .85); cast.line([p(max(0, q - z_)) for z_ in (.24, .12, 0)], COLD[2 if q < .35 else 3 if q < .75 else 5], 1); cast.px(*p(q), IC[5] if i % 3 else ROCK[4], 2)
        if f <= GO: stream(cast, d, f, x, y, RS * s, (COLD[2], COLD[4]), w=1.4 + .2 * f, seed=3)      # cold light pours out of her palm into the slate
        lance(proj, d, x, y, f - HO - NS if f > GO else (GO - HO - NS) - .25 * (GO - f), s, grow(d, f))
    if f >= GO:                                                        # cold breath sinks from the hand that threw it, frost sparkles round it
        e = f - GO; h = (.8, 1, .95, .85, .7, .52, .36)[e]; X, Y = d.hand; X += 2 * sg * d.near; P = [(X + ox * sg, Y + oy + .9 * e * (1 + .2 * j), rr_ * h, 1.0 if e < 4 else 1.4 - .1 * (e + 1)) for j, (ox, oy, rr_) in enumerate(((0, 2, 4.0), (4, 5, 3.2), (1, 8, 2.8)))]
        tmp = Lay(); puffs(tmp, P, cols=MISTC, w=e / 7, seed=33); m = tmp.on() & ((_gx - FX) * sg > (7 if d.near else 9)); cast.a[m] = tmp.a[m]
        for j in range(3): a_ = j * 2.1 + f * 1.3; X1, Y1 = X + sg * (3 + 6 * math.cos(a_)), Y + 5 * math.sin(a_) - e; q = (f + j) % 3; cast.px(X1 - q, Y1, IC[4], 2 * q + 1, 1); cast.px(X1, Y1 - q, IC[4], 1, 2 * q + 1); cast.px(X1, Y1, IC[5])
    return off_her(st, d, f)


# ------------------------------------------------------------------------------------------------ the burst
SPRAY = ((.10, 58, 24, 3.4, 1.0), (.86, 50, 18, 3.0, 1.4), (1.52, 56, 22, 3.2, 1.1), (2.42, 48, 17, 2.8, 1.6), (3.22, 62, 25, 3.5, 1.0), (3.88, 46, 16, 2.8, 1.5), (4.66, 54, 20, 3.0, 1.2), (5.56, 52, 19, 3.0, 1.7))      # the eight icicles of the sheaf: angle on the screen (the game throws its eight fragments the same ways), where they stick, length, width, when they leave
FT = 3.4                                                                # frames an icicle flies
RAYS = ((.30, .42, 70), (-.28, .75, 58), (1.15, .9, 46), (-1.0, .95, 52), (2.2, .35, 40), (-2.0, .30, 42), (-.95, .05, 50), (.55, .02, 54))
CLUSTER = ((-1.30, 4, 62, .08, 1.6), (-2.20, 10, 44, -.34, 2.0), (-.40, 12, 40, .44, 2.2), (2.60, 14, 28, -.60, 2.6), (.90, 12, 26, .54, 2.8), (1.90, 17, 19, -.24, 3.2), (-2.80, 18, 18, -.64, 3.0), (.20, 20, 16, .72, 3.4), (3.50, 9, 23, -.42, 2.6))      # crystals that break up out of the ground: (angle, distance, height, lean, born)
REST = ((40, -14, 8.0, 10.0, 2.2), (26, 26, 7.0, 11.5, 2.0), (18, -32, 7.4, 11.0, 2.4), (-20, 24, 6.0, 9.5, 2.4), (52, 22, 5.2, 9.0, 2.1), (-18, -26, 5.6, 12.0, 2.2))      # pieces of the slate: px along the way, px aside, size, upward speed, length of their crystal
POSE = ((.62, -.70, .35), (-.55, -.72, .42), (.30, -.86, .40), (-.78, -.50, .38), (.80, -.48, .36), (-.25, -.88, .40))


def icicles(st, f, melt=0.0):
    """they fly out on low arcs, nose first, and stick in the ground leaning outward; melt 0..1 = they shrink"""
    I = []
    for i, (a, D, L, w, b) in enumerate(SPRAY):
        k = f - b
        if k < 0: continue
        c, s = math.cos(a), math.sin(a); p = min(1, k / FT); e = .22 + .78 * (1 - (1 - p) ** 1.5)      # they burst out of the slate already apart
        if p < 1:
            x, y = FX + c * D * e, FY + s * D * e; z = ZF * (1 - e) + 14 * 4 * e * (1 - e); x2, y2 = FX + c * D * min(1, e + .1), FY + s * D * min(1, e + .1); z2 = ZF * (1 - min(1, e + .1)) + 14 * 4 * min(1, e + .1) * (1 - min(1, e + .1))
            ang = math.atan2((y2 - z2) - (y - z), x2 - x); st.shade(x, y, L * .25, L * .1)
            I.append((y, lambda x=x, y=y, z=z, ang=ang, L=L, w=w, i=i, k=k: needle3(st.debris, x, y - z, ang, L * 1.1, w * 1.05, roll=k, seed=70 + i, up=1 if k < 1 else 0, tail=.5, tip=.14, sides=5, pitch=0)))
        else:
            g = shoot(k - FT, 1.15) * (1 - clamp((melt - .04 * (i % 4)) / .6)); x, y = FX + c * D, FY + s * D
            if g * L > 2.5: B = Blade(x, y, L * 1.0, w * 1.25, c * .62, tip=.16, seed=600 + i * 5, tilt=.3 + .35 * s, hit=1.1); I.append((y, lambda B=B, g=g, y=y, j=k - FT: (B.foot(st.at(y), g), B.draw(st.at(y), g, 2 if j < 1 else 0))))
    return I


def frost_at_icicles(st, f, gone=0.0):
    for i, (a, D, L, w, b) in enumerate(SPRAY):
        k = f - b - FT
        if k > 0: hoar(st.ground, FX + math.cos(a) * D, FY + math.sin(a) * D + 1, (5 + L * .22) * min(1, .5 + .25 * k), i * 1.7, 1 - gone)



def crown_frost(st, d, f, gone=0.0):
    """hoarfrost on the ground at the feet of the big blades of the crown. The crown stands 3 px toward the way the rock flew, so this lies a little differently in each direction"""
    for b, t0, i in crown(d.name):
        a = f - t0
        k = 1 - clamp((gone - .05 - .035 * (i % 6)) / (.42 + b.ln * .010))                     # it thaws with its blade
        if a > 0 and b.ln > 14 and k > .05: hoar(st.ground, b.x, b.y + 1, (3 + b.ln * .10) * min(1, .5 + .25 * a), 40 + i * 1.3, k)

@lru_cache(None)
def crown(dn):
    d = Dir(dn); B = []
    for i, (a, r_, h, ln, t0) in enumerate(CLUSTER):
        c, s = math.cos(a), math.sin(a); w = 2.4 + h * .12; x, y = FX + c * r_ + 3 * d.dx, FY + s * r_ * K + 3 * d.dy; B.append((Blade(x, y, h, w, ln, tip=.17 if h > 22 else .25, seed=700 + i * 7, tilt=.26 + .26 * s, dim=1 if i == 1 else 0, hit=1.18), t0, i))
        if h > 26: m = 1 if i % 2 else -1; B.append((Blade(x + w * 1.15 * m, y + 2, h * .46, w * .66, ln + .30 * m, tip=.22, seed=730 + i, tilt=.3, hit=1.15), t0 + .6, i + 3))
    return B


def stand(st, d, f, melt=0.0):
    I = []
    for b, t0, i in crown(d.name):
        a = f - t0; g = shoot(a, b.hit) * (1 - clamp((melt - .05 - .035 * (i % 6)) / (.42 + b.ln * .010)) ** 1.15)
        if a >= 0 and g * b.ln > 2.5: I.append((b.y, lambda b=b, g=g, a=a: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, (3, 2, 1)[int(a)] if a < 3 else 0))))
    return I


@lru_cache(None)
def _pieces(dn):
    d = Dir(dn); O = []
    for i, (u, v, s, vz, l) in enumerate(REST):
        D, g = math.hypot(u, v), math.atan2(v, u); x0 = FX + 5 + 3 * d.dx; t = .05 if d.P(u, v)[0] >= x0 else -.05
        for _ in range(24):
            x, y = d.P(u, v)
            if not (FY - 60 < y < FY and abs(x - x0) < 19): break
            g += t; u, v = D * math.cos(g), D * math.sin(g)
        O.append((u, v, s, l, _flight(D, ZF * .8, vz, 2.5), i))
    return O


def pieces(st, d, age, sink=0.0):
    I = []
    for u, v, s, l, (at, t1, V), i in _pieces(d.name):
        D = math.hypot(u, v); w, z = at(max(0, age - .15 * (i % 3))); k = min(1, lerp((20, 24, 18, 22)[i % 4] / D, 1, w / D)); x, y = d.P(u * k, v * k); s *= max(0, 1 - sink * (1.0 + .45 * ((i * 3) % 5) / 5)); roll_ = lambda a: min(a, t1) * min(.75, V / max(s, 1) * .5) + max(0, at(max(0, a))[0] - at(t1)[0]) / max(s, 1) * .6 * (a > t1)
        if s > 1.7: I.append((y, lambda x=x, y=y, z=z, s=s, l=l * (1 - .5 * sink), a=roll_(age) - roll_(60), vx=d.dx * u + d.ax * v, vy=d.dy * u + d.ay * v, i=i: (st.shade(x + s * .4, y + s * .15, s * 1.25 * (1 - min(.5, z / 90)), s * .58 * (1 - min(.5, z / 90))), fused(st.at(y), x, y - z - s * .55, s, l, TURN(vx, vy, a) @ aim(POSE[i]), i))))
    return I


RSH = 50                                                                # radius of the frozen ground


def impact(st, d, f):
    A, B, P = _mist(d.name); w = (1.0, 1.0, .88, .74, .62, .52, .44, .36, .30, .25, .22, .20, .19, .18, .18, .18, .18, .18)[f]; st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY)
    st.pool(FX + d.dx * 8, FY + d.dy * 8, 40 + 48 * w ** .6, GLOW, .60 * w); f < 9 and st.pool(FX, FY, 24 + 34 * w, (130, 214, 255), .30 * w)
    sheet(st, RSH * back(clamp((f + .5) / 5), 1.4)); frost_at_icicles(st, f); crown_frost(st, d, f); A.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    if f < 7: X, Y, gx, gy = where(d, LOOP + 5); tail(st, d, LOOP + 5 + f, 5 + f, (FX - gx, FY - gy), rel=-99, cut=f)
    lay = st.impact; x, y = FX, FY - ZF
    if f < 4:                                                          # needles of white light, long beside short
        for i, (b, e, L) in enumerate(RAYS):
            v = vec(d, b, e); q = math.hypot(v[0], v[1]); L = L * (.62, 1.0, .80, .46)[f]; o = (4, 10, 28, 48)[f]
            if q > .25: needle3(lay, x + v[0] * (o + L), y + v[1] * (o + L), math.atan2(v[1], v[0]), L * q, (2.4, 2.8, 2.1, 1.4)[f], seed=50 + i, up=3, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=IC[3])
    if f == 0: lance(lay, d, x, y, 5.4, 1.04, 1.0, white=True)
    P.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    I = stand(st, d, f) + icicles(st, f)
    if f > 1: I += pieces(st, d, f - 1.2)
    depth(I); B.draw(st.dissipate, f, fire=[], smoke=MISTC, rim=None); breath(st, f - NI, rel=10 - NI); return st


def residue(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); b = math.sin(2 * math.pi * (T % NR) / NR); st.pool(FX, FY, 44, GLOW, (.20 + .03 * b) * (1 - gone)); sheet(st, RSH, gone); frost_at_icicles(st, 99, clamp(gone * 1.4)); crown_frost(st, d, 99, gone)
    depth(stand(st, d, 99, gone) + icicles(st, 99, gone) + pieces(st, d, 60, clamp((gone - .2) / .6))); breath(st, T, stop=None if loop else 0, k=clamp(1.25 - 1.5 * gone))
    if loop:
        S = [b for b, *_ in crown(d.name)]
        for i, age, l, r in cyc(T, NR, 7, 6, 68): B_ = S[int(r.integers(len(S)))]; q = r.uniform(.35, 1); v = B_.R @ np.array([0, -B_.ln * q, 0]); x, y = B_.x + v[0], B_.y + v[1]; k = (0, 1, 2, 2, 1, 0)[int(age)]; L = st.dissipate; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])
    return st


# ------------------------------------------------------------------------------------------------ frames
def draw(anim, d, phase, f):
    if anim == 'area': return area_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'fly_start': return fly(st, d, f - NS, rel=-6)
    if phase == 'fly': return fly(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    if phase == 'residue': return residue(st, d, f)
    return residue(st, d, f, (f + 1) / NE_, False)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    up = {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'impact', 'debris', 'dissipate')}; hit = {'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 26}
    ev = {'launch': [(0, 'anticipation'), (GO, 'release'), (HO, 'handover', {'starts_part': 'fly_start'}), (NL - 1, 'hand_clear')], 'fly_start': [], 'fly': [], 'impact': [(0, 'impact'), (1, 'shards_fly'), (5, 'shards_stick'), (13, 'pieces_at_rest')], 'residue': [], 'residue_end': [(NE_ - 1, 'ground_clear')]}[phase]
    nxt = {'launch': 'fly_start', 'fly_start': 'fly', 'fly': 'impact', 'impact': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': up}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(U0, 1), handover_ms=HO * 50, projectile_starts_ms=DELAY, note='play it at her feet. At handover_ms the game starts fly_start handover_px ahead of her feet and moves it at 210 px/s; launch plays on to its end (only the cold breath on her hand)')
    if phase in ('fly_start', 'fly'): m.update(collision=hit, speed_px_per_s=SPEED, px_per_frame=STEP, range_px=160, flight_height_px=ZF, note='it flies level, nose first. Mist, splinters and hoarfrost stand still in the world: move trail and ground only when the frame changes (10.5 px every 50 ms), or everything together')
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54}, icicles_rest_px=[[round(D * math.cos(a)), round(D * math.sin(a))] for a, D, *_ in SPRAY],
                                                         icicles_note='screen px from the impact, the same for every direction: the eight icicles fly the eight ways the game throws its fragments (up to 66 px); show either these or the game\'s own fragment sprites', pieces_rest_px=[[round(u, 1), round(v, 1)] for u, v, *_ in _pieces(d.name)])
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54})
    return m


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    t0, n = HO * 50, NS + 5; t1 = t0 + n * 50; hit = U0 + STEP * n; at = lambda u: (d.dx * u, d.dy * u); e = t1 + NI * 50 + NR * 50
    return {'len': e + NE_ * 60 + 100, 'moments': [50, 150, 250, 350, 450, 650, 1000, 1150, 1900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'fly_start', 'at': t0, 'until': t0 + NS * 50, 'pos': at(U0), 'vel': SPEED}, {'part': 'fly', 'at': t0 + NS * 50, 'until': t1, 'pos': at(U0 + STEP * NS), 'vel': SPEED}, {'part': 'impact', 'at': t1, 'pos': at(hit)}, {'part': 'residue', 'at': t1 + NI * 50, 'until': e, 'pos': at(hit)}, {'part': 'residue_end', 'at': e, 'pos': at(hit)}]}


# ================================================================================================ AREA: a lance of ice pins a ring of runes round her; at full charge rimed slate heaves up round her, a star of giant icicles bursts out of it and icicle shards fly out to the edge
# The game (mayhem_wave.gd): rings of 26, 52, 78 and 104 px round her feet at .21, .36, .51 and .66 s; IIE leaves nothing on the ground. Nothing lies within AREA_RIN of her feet or on her.
from III import AREA_HOLD, AREA_HERO, AREA_RIN, AREA_HIT, area_hand, area_pt, area_hit, area_polar, area_clear, area_zone, area_start_ms, area_motes, area_palmice, Chips as AreaChips
from IE import CAM as AREA_CAM, _DN as AREA_DN
from FFE import Puffs as AreaPuffs, surge as area_surge
AREA_R = 104
AREA_NS, AREA_NB, AREA_NF, AREA_NX = 12, 16, 16, 12
AREA_PH = {'start': (AREA_NS, AREA_HOLD + [50] * (AREA_NS - 4), False), 'burst': (AREA_NB, 50, False), 'field': (AREA_NF, 100, True), 'field_end': (AREA_NX, 70, False)}      # every part per direction: the longest icicle points where the lance struck
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_PH, 'kind': 'ground_ring_eruption', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))

AREA_STEPS = ((250, 26), (360, 52), (510, 78), (660, 104))               # the ring of runes follows the game's rings (ms, true px); the first waits for the lance
AREA_RS = 10.0                                                          # radius of a slate block at size 1
AREA_BLOCKS = ((-150, 45, 1.0, 11), (-30, 45, .95, 23), (14, 46, .85, 31), (166, 46, .90, 53), (98, 46, .62, 41))      # low slabs of slate round her: (angle, true px out, size, seed)
AREA_STAR = ((-165, 41, 54, 40, 3), (-140, 43, 60, 44, 5), (-112, 42, 40, 46, 7), (-68, 42, 40, 46, 9), (-40, 43, 60, 44, 13), (-15, 41, 54, 40, 15), (10, 42, 48, 38, 17),
             (36, 41, 36, 36, 19), (63, 40, 22, 32, 21), (90, 40, 18, 30, 23), (117, 40, 22, 32, 25), (144, 41, 36, 36, 27), (170, 42, 48, 38, 29))
# the crystal flower: (angle, true px out of its root, length, how steeply it rises (degrees), seed). Long at the back and the sides, short in front of her
AREA_SHARDS = tuple(((j * 45 + (7, -9, 4, -5, 11, -3, 6, -12)[j]) % 360, (98, 92, 102, 90, 100, 94, 104, 92)[j], (18, 15, 20, 15, 19, 16, 20, 15)[j], (3.2, 2.8, 3.4, 2.8, 3.2, 2.9, 3.4, 2.8)[j], 1 + j % 3 * .6) for j in range(8))
# icicle shards that fly out of the flower and stick in the ground near the edge: (angle, true px out, length, width, frame they leave)
AREA_PALE = [IC[2], IC[3], (168, 220, 248), IC[4], (226, 246, 255), (255, 255, 255)]      # the crystals: pale and clear, white where light catches an edge
AREA_FT = 3.0                                                            # frames a shard flies
AREA_RISE = (-1.3, -.6, -.1, .14, .08, -.04, -.12, -.17, -.20, -.22)    # height of a block's lowest point (in its radius) from the frame it breaks out
_AREA_GL = ('###/#../##./#..', '.#./###/.#./.#.', '#.#/#.#/.#./.#.', '##./#.#/##./#.#', '#../##./#.#/#..', '.#./#.#/#.#/.#.', '###/.#./.#./###', '#.#/.#./#.#/.#.')
AREA_GLYPH = [np.array([[c == '#' for c in row] for row in g.split('/')]) for g in _AREA_GL]     # little runes, 3 x 4 px


def area_light(st, g, col):
    """additive light from a map g (0..1)"""
    if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
    st.glow += g[..., None].astype(np.float32) * np.float32(col)


def area_rune_r(ms):
    """true px of the ring of runes at ms after the cast: it jumps out with every ring of the game"""
    r, p = 0.0, 14.0
    for t, q in AREA_STEPS:
        if ms < t - 40: break
        k = clamp((ms - t + 40) / 90); r = p + (q - p) * (1 - (1 - k) ** 2); p = q
    return r


def _area_oval(r, th=1):
    m = np.zeros((H, W), np.uint8); cv2.ellipse(m, (FX, FY), (int(round(r)), int(round(r * K))), 0, 0, 360, 1, th); return m > 0


def area_runes(st, r, k=1.0, spin=0.0, hot=0.0):
    """the ring of runes round her: r = true px, k = how bright (0..1), hot = it flares. A thin line of light with little runes inside it and spokes"""
    if r < 8 or k <= .03: return
    G = st.ground; c = COLD; i = int(clamp(1 + 2.6 * k + 1.4 * hot, 1, 5)); ri = r - 6; Rr, _ = area_polar()
    if hot > .6: G.put(_area_oval(r, 2), c[max(1, i - 2)])
    G.put(_area_oval(r), c[i])
    if ri > AREA_RIN + 3: G.put(_area_oval(ri), c[max(1, i - 2)])
    n = max(6, int(r / 7))
    for j in range(n):
        a = spin + 2 * math.pi * (j + .5) / n; x, y = area_pt(a, r - 3); G.put(AREA_GLYPH[(j * 5 + 3) % len(AREA_GLYPH)], c[max(1, i - 1)], int(round(x)) - 1, int(round(y)) - 2)
    r0 = max(AREA_RIN + 4, r * .38)
    for j in range(8):
        a = -spin * .7 + math.pi / 8 + 2 * math.pi * j / 8
        if ri - r0 > 4: G.line([area_pt(a, r0), area_pt(a, ri - 2)], c[max(1, i - 2)], 1)
    area_light(st, np.exp(-((Rr - r) / 2.6) ** 2) * (.14 * k + .18 * hot) + (Rr < r) * (Rr > AREA_RIN) * (.025 * k + .05 * hot), (60, 150, 255))


@lru_cache(None)
def _area_cracks(dn):
    """jagged cracks of light: from where the lance struck, and in from the rim. [(start frame, [points])]"""
    r = np.random.default_rng(len(dn) * 13 + ord(dn[0])); a0, q0 = AREA_HIT[dn]; out = []
    for j in range(7):
        a = a0 + (j - 3) * .9 + r.uniform(-.25, .25); u, v = math.cos(a0) * q0, math.sin(a0) * q0; P = [(u, v)]
        for s in range(10):
            a += r.uniform(-.45, .45); u += math.cos(a) * 7; v += math.sin(a) * 7
            if math.hypot(u, v) < AREA_RIN + 4 or math.hypot(u, v) > 100: break
            P.append((u, v))
        out.append((5 + .3 * j, P))
    for j in range(9):
        a = a0 + 2 * math.pi * (j + .5) / 9 + r.uniform(-.2, .2); u, v = math.cos(a) * 100, math.sin(a) * 100; P = [(u, v)]
        for s in range(7):
            a += r.uniform(-.35, .35); u -= math.cos(a) * 7; v -= math.sin(a) * 7
            if math.hypot(u, v) < AREA_RIN + 6: break
            P.append((u, v))
        out.append((11 + .4 * (j % 3), P))
    return out


def area_lcracks(st, d, t, k=1.0, lim=200):
    """t = frames since the cast began (start frames; the burst goes on from 12)"""
    if k <= .03: return
    for t0, P in _area_cracks(d.name):
        n = int(min(len(P), 1 + (t - t0) * 2.2))
        if n < 2: continue
        P = [p for p in P[:n] if math.hypot(*p) < lim]
        if len(P) < 2: continue
        Q = [(FX + u, FY + v * K) for u, v in P]; i = int(clamp(1 + 3 * k, 1, 4)); st.ground.line([(x, y + 1) for x, y in Q], COLD[max(0, i - 3)], 1); st.ground.line(Q, COLD[i], 1)
        if k > .5 and len(Q) > 2: st.ground.line(Q[: len(Q) - 2], COLD[min(5, i + 1)], 1)


def area_lance(lay, x, y, ang, L, white=False):
    """the lance of ice, nose at (x, y), pointed toward the screen angle ang"""
    needle3(lay, x, y, ang, L, 3.3, roll=.4, seed=17, up=2 if white else 0, tail=.40, tip=.12, sides=6, pitch=-.12)


def _area_chest(d): return FX + 2 * d.dx, FY - 26


def area_startpart(st, d, f):
    ms = area_start_ms(f); hx_, hy_ = area_hand(d, f) if f < 4 else d.hand; lay = st.cast; tx, ty = area_hit(d); st.mark('release_point', tx, ty)
    if f < 4:
        area_motes(lay, hx_, hy_, f, 7 + len(d.name), cols=(COLD[2], IC[4], WHITE[2])); area_palmice(st, lay, hx_, hy_, f, (.35, .6, .85, 1.0)[f])
        cx, cy = _area_chest(d); u, v = hx_ - cx, hy_ - cy; n = math.hypot(u, v) or 1; u, v = u / n, v / n; L = (0, 8, 14, 20)[f]
        if L: area_lance(lay, hx_ + u * (L * .85 + 2), hy_ + v * (L * .85 + 2), math.atan2(v, u), L, f == 3)
    ang = math.atan2(ty - hy_, tx - hx_)
    if f == 4:
        x, y = lerp(hx_, tx, .62), lerp(hy_, ty, .62); area_lance(st.at(y), x, y, ang, 24, True); area_palmice(st, lay, hx_, hy_, f, .5)
        for w, c in ((2, COLD[2]), (1, COLD[4])): lay.line([(hx_ + math.cos(ang) * 4, hy_ + math.sin(ang) * 4), (x - math.cos(ang) * 22, y - math.sin(ang) * 22)], c, w)
        for q in (.2, .45): st.pool(lerp(hx_, tx, q), lerp(hy_, ty, q), 12, AREA_GLOWC, .3)
    if f >= 5:
        g = f - 5; area_runes(st, area_rune_r(ms), 1.0, ms / 1000 * .6, (.9, .4, .1, .7, .2, 0, .7)[g]); area_lcracks(st, d, f, 1.0, area_rune_r(ms) - 3)
        hoar(st.ground, tx, ty + 1, 5 + min(g, 3), 3, 1.0); area_lance(st.at(ty), tx + math.cos(ang) * 3, ty + math.sin(ang) * 3, ang, 24, False)
        st.pool(tx, ty, 22 + 3 * min(g, 3), AREA_GLOWC, (.55, .40, .32, .36, .30, .28, .34)[g]); g < 2 and st.pool(tx, ty, 12, (200, 240, 255), .4 - .2 * g)
        if g < 2:                                                      # sparks of cold light thrown up where it bit
            for j in range(6): e = -math.pi / 2 + (j - 2.5) * .55 + .2 * math.sin(j * 2.3); l0, l1 = 3 + 4 * g, 7 + 6 * g - j % 2 * 2; st.debris.line([(tx + math.cos(e) * l0, ty + math.sin(e) * l0 * .8), (tx + math.cos(e) * l1, ty + math.sin(e) * l1 * .8)], COLD[5 - g] if j % 2 else COLD[3], 1)
    return area_clear(st, d, ms, area_start_ms(f + 1), hand=(hx_, hy_))


AREA_GLOWC = (40, 130, 255)


# ------------------------------------------------------------------------------------------------ the eruption
def _area_block(lay, x, y, a, s, sd, z, turn=0.0):
    """one low slab of slate on the ground at (x, y), half sunk, rimed. z = its lowest point over the ground"""
    r = AREA_RS * s; e = math.radians(a); F = Fuse(x, y, int(r * 2.6 + max(z, 0) + 8), floor=True); at = -AREA_DN * (r * .36 + z)
    M = rotm(0, turn, 0) @ AREA_CAM @ rotm(0, -e + .4 * math.sin(sd), 0) @ rotm(.2 * math.cos(sd), 0, .3 + .15 * math.sin(sd * 1.7))
    F.rock(r, M, tuple(at), sd, faces=13, long=1.6, flat=.50, rime=.58, vein=.04, roots=[((0, -1.0, 0), .6)]); F.draw(lay)


def _area_crystal(lay, x, y, a, L, el, sd, g, up=0):
    """one big crystal of the flower out of the ground at (x, y), pointing out (angle a) and up (el degrees), with a smaller one beside it. g = how far it is out"""
    Lg = L * g
    if Lg < 3: return
    e = math.radians(a); o = np.array([math.cos(e), 0, math.sin(e)]); u = np.array([0, -1.0, 0]); w = max(2.4, L * .105); q = math.radians(el)
    v = AREA_CAM @ (o * math.cos(q) + u * math.sin(q)); F = Fuse(x, y, int(Lg + w * 3 + 8), floor=True); root = AREA_DN * w * .8
    F.ice(tuple(root), v, Lg + w, w, sd, tip=.20, sides=6, twist=sd * .7, glass=.62)
    sg = 1 if sd % 4 < 2 else -1; c_, s_ = math.cos(.5 * sg), math.sin(.5 * sg); o2 = np.array([o[0] * c_ - o[2] * s_, 0, o[0] * s_ + o[2] * c_]); v2 = AREA_CAM @ (o2 * math.cos(q + .25) + u * math.sin(q + .25))
    if Lg * .42 > 4: F.ice(tuple(root + AREA_CAM @ (o2 * w * 1.2)), v2, Lg * .42 + w, w * .62, sd + 1, tip=.24, sides=5, twist=sd, glass=.62)
    F.draw(lay, ice=AREA_PALE, iline=IC[1], rime=WHITE[:4] if up else RIME, **({'rock': WHITE} if up else {}))


def _area_rest_b(dn, a, q, s, sd): tmp = Lay(); x, y = area_pt(math.radians(a), q); _area_block(tmp, x, y, a, s, sd, 0.0); return tmp.on()
def _area_rest_c(dn, a, q, L, el, sd): tmp = Lay(); x, y = area_pt(math.radians(a), q); _area_crystal(tmp, x, y, a, L, el, sd, 1.0); return tmp.on()


def _area_fit(dn, spec, test, n=6):
    """turn each thing that would come within 6 px of her on round the ring (up to 5 n degrees, away from behind and before her), then out; leave it out if it is still not clear"""
    Z = area_zone(dn); out = []
    for a0, q, *rest in spec:
        sg = 1 if math.cos(math.radians(a0)) >= 0 else -1; sg = -sg if a0 > 0 else sg; best = None
        for dq in (0, 5, 10):
            for k in range(n):
                if not (test(dn, a0 + 5 * k * sg, q + dq, *rest) & Z).any(): best = (a0 + 5 * k * sg, q + dq); break
            if best: break
        if best: out.append(best + tuple(rest))
    return tuple(out)


@lru_cache(None)
def area_layout(dn): return _area_fit(dn, AREA_BLOCKS, _area_rest_b), _area_fit(dn, AREA_STAR, _area_rest_c)


def area_bpos(d, i): a, q, s, sd = area_layout(d.name)[0][i]; return area_pt(math.radians(a), q) + (s,)


def area_blocks(st, d, f, melt=0.0, sink=0.0):
    """the slabs and the crystal flower, f = frames since the burst began (99: at rest); melt 0..1: the crystals shrink, sink: the slabs go back into the ground"""
    I = []; B, C = area_layout(d.name)
    for i, (a, q, s, sd) in enumerate(B):
        k = f - 1
        if k < 0: continue
        x, y = area_pt(math.radians(a), q); r = AREA_RS * s; z = AREA_RISE[min(k, len(AREA_RISE) - 1)] * r * .8 - sink * r * 1.6
        if z < -1.5 * r: continue
        sh = clamp(1 + z / r) * (1 - sink); tn = .3 * (1 - clamp(k / 5)) * (1 if i % 2 else -1)
        I.append((y, lambda x=x, y=y, a=a, s=s, sd=sd, z=z, sh=sh, tn=tn, r=r: (sh > .05 and st.shade(x + 3, y + 1, r * 1.8 * sh, r * .7 * sh, .30), _area_block(st.at(y), x, y, a, s, sd, z, tn))))
    for i, (a, q, L, el, sd) in enumerate(C):
        k = f - 1 - (.5 if math.sin(math.radians(a)) > .3 else 0) - (i % 2) * .5
        if k < 0: continue
        x, y = area_pt(math.radians(a), q); g = (shoot(k, 1.14) if k < 5 else 1.0) * (1 - clamp((melt - .05 * (i % 5)) / .55)) ** 1.2
        if g * L > 3: I.append((y + 1, lambda x=x, y=y, a=a, L=L, el=el, sd=sd, g=g, k=k: _area_crystal(st.at(y), x, y, a, L, el, sd, g, k < 1)))
    return I


def area_shards(st, d, f, melt=0.0):
    """icicle shards fly out of the star on low arcs, nose first, and stick in the ground leaning outward"""
    I = []; h = 0.0
    for i, (rel, D, L, w, b) in enumerate(AREA_SHARDS):
        k = f - b
        if k < 0: continue
        a = h + math.radians(rel); c, s = math.cos(a), math.sin(a); p = min(1, k / AREA_FT); D0 = 48
        if p < 1:
            e = lambda p: D0 + (D - D0) * (1 - (1 - p) ** 1.4); zf = lambda p: 12 + 22 * p * (1 - p) - 12 * p
            q, q2 = e(p), e(min(1, p + .12)); x, y = area_pt(a, q); x2, y2 = area_pt(a, q2); z, z2 = zf(p), zf(min(1, p + .12)); ang = math.atan2((y2 - z2) - (y - z), x2 - x)
            I.append((y, lambda x=x, y=y, z=z, ang=ang, L=L, w=w, i=i, k=k: needle3(st.debris, x, y - z, ang, L * 1.1, w, roll=k, seed=70 + i, up=0, tail=.5, tip=.14, sides=5, pitch=0)))
        else:
            g = shoot(k - AREA_FT, 1.15) * (1 - clamp((melt - .05 * (i % 5)) / .5)); x, y = area_pt(a, D)
            if g * L > 2.5: B = Blade(x, y, L, w * 1.2, c * .62, tip=.16, seed=600 + i * 5, tilt=.3 + .35 * s, hit=1.1); I.append((y, lambda B=B, g=g, y=y, j=k - AREA_FT: (B.foot(st.at(y), g), B.draw(st.at(y), g, 2 if j < 1 else 0))))
    return I


@lru_cache(None)
def _area_snowmap():
    Rr, A = area_polar(); u = Rr / 8; v = (A / (2 * math.pi)) * 7; n1, n2, n3 = wavp(91, u * .3, v, 32, 7), wavp(92, u * .3, v, 32, 7), wavp(93, _gx / 11, _gy / 8, 32, 32); return Rr, n1, n2, n3


def area_snow(st, grow=1.0, gone=0.0):
    """a pale blue icy floor under the flower with soft snow on it (only a picture: IIE leaves nothing on the ground in the game)"""
    if grow <= .02 or gone >= .98: return
    Rr, n1, n2, n3 = _area_snowmap(); ri = lerp(40, 24, grow) + 2.5 * n1 + 26 * gone; ro = lerp(46, 82, grow) + 6 * n2 + 3 * n3 - 26 * gone
    on = (Rr > ri) & (Rr < ro) & (n3 > -9 + 10.4 * gone ** 1.2); on = cv2.medianBlur(on.astype(np.uint8), 5).astype(bool)
    if on.sum() < 8: return
    G = st.ground; up = on & ~np.roll(on, 1, 0); dn = on & ~np.roll(on, -1, 0); dr = on & (Rr > 34 + 3 * n3) & (Rr < 54 + 4 * n1)          # soft drifts of snow where the crystals stand
    rim = on & (Rr > ro - 7 - 3 * n1) & (n2 + n3 > -.4); rim = cv2.medianBlur(rim.astype(np.uint8), 3).astype(bool)                     # a soft lumpy bank of snow along the outer edge
    fl = (Rr >= ro) & (Rr < ro + 4 + 2 * n3) & ((_gx * 3 + _gy * 5) % 7 < 2) & ~on                                                      # loose snow blown past the edge
    G.put(fl, RIME[1]); G.put(fl & (n2 > .3), SNOW[2])
    G.put(np.roll(dn, 1, 0) & ~on, RIME[0]); G.put(on, RIME[2]); G.put(on & (n3 > .5) & (Rr > ri + 4) & (Rr < ro - 3), IC[4]); G.put(on & (n3 > 1.2) & (Rr > ri + 6) & (Rr < ro - 5), WHITE[1]); G.put(on & (n3 < -1.0), RIME[1])
    G.put(dr, SNOW[3]); G.put(dr & ~np.roll(dr, 1, 0), SNOW[4]); G.put(dr & ~np.roll(dr, -1, 0), SNOW[2])
    G.put(rim, SNOW[3]); G.put(rim & ~np.roll(rim, 1, 0), SNOW[4]); G.put(rim & ~np.roll(rim, -1, 0) & on, SNOW[2]); G.put(up & ~rim, WHITE[2]); G.put(dn, RIME[1])


def area_frost(st, d, f, gone=0.0):
    """hoarfrost where the blocks broke out and where the shards stuck"""
    h = 0.0
    for i, (a, q, s, sd) in enumerate(area_layout(d.name)[0]):
        if f >= 1: x, y, s = area_bpos(d, i); hoar(st.ground, x, y + 2, (8 + 3 * s) * min(1, .5 + .25 * f), sd, 1 - gone)
    for i, (rel, D, L, w, b) in enumerate(AREA_SHARDS):
        k = f - b - AREA_FT
        if k > 0: x, y = area_pt(h + math.radians(rel), D); hoar(st.ground, x, y + 1, (4 + L * .2) * min(1, .5 + .25 * k), i * 1.7, 1 - gone)


@lru_cache(None)
def _area_skirt():
    A, B = AreaPuffs(), AreaPuffs(); area_surge(A, B, 1, FX, FY + 1, 48, 6.2, 7.0, n=40, life=9, seed=19, drag=.84); return A, B


@lru_cache(None)
def _area_flying(dn):
    C = AreaChips(931); d = Dir(dn)
    for i, (a, q, s, sd) in enumerate(area_layout(dn)[0]): x, y, s = area_bpos(d, i); C.add(1, 2, x, y, z=(4, 10), ang=(math.radians(a) - .8, math.radians(a) + .8), sp=(2, 4), up=(5, 8), size=(1.2, 2.2), g=1.6, push=(0, 0))
    return C


def area_flash(st, f):
    """a cold flash over the whole ring, brighter in its middle, never to the edge of the canvas"""
    E = ((_gx - FX) / 134) ** 2 + ((_gy - FY) / (134 * K)) ** 2; st.flash.put(E < 1, (170, 220, 255)); st.flash.a[..., 3] = np.select([E < .41, E < .70, E < 1], [(56, 26)[f - 1], (44, 20)[f - 1], (30, 14)[f - 1]], 0)


def area_strikemark(st, d, k=1.0):
    """the frost where the lance bit, left on the ground until late in the thaw (it lies on her side, so it differs per direction)"""
    if k <= .03: return
    tx, ty = area_hit(d); hoar(st.ground, tx, ty + 1, 8, 3, k)


def area_burst(st, d, f):
    st.mark('impact_center', FX, FY); ms = area_start_ms(AREA_NS) + f * 50; tx, ty = area_hit(d)
    area_runes(st, area_rune_r(ms), clamp(1 - (f - 1) / 7) if f else 1.0, ms / 1000 * .6, (1.0, 1.0, .5, .2)[f] if f < 4 else 0); area_lcracks(st, d, 12 + f, clamp(1.1 - f / 8), area_rune_r(ms) - 3); area_snow(st, clamp((f - 1) / 6) ** .7); area_frost(st, d, f); area_strikemark(st, d)
    if f == 0: ang = math.atan2(ty - d.hand[1], tx - d.hand[0]); area_lance(st.at(ty), tx + math.cos(ang) * 3, ty + math.sin(ang) * 3, ang, 24, False); st.pool(tx, ty, 26, AREA_GLOWC, .38); st.pool(tx, ty, 10, (200, 240, 255), .18)
    for a, q, L, el, sd in area_layout(d.name)[1]:
        x, y = area_pt(math.radians(a) , q + L * .3); k = f; w = (.30, .62, .52, .38, .26, .17, .10, .05)[k] if 0 <= k < 8 else 0; w and st.pool(x, y, 14 + L * .35, AREA_GLOWC, w); w > .5 and st.pool(x, y, 10, (200, 240, 255), .25)
    if 1 <= f <= 2: area_flash(st, f)
    depth(area_blocks(st, d, f) + area_shards(st, d, f))
    if 1 <= f <= 12: A, B = _area_skirt(); A.draw(st.back, f, fire=[], smoke=MISTC, rim=None); B.draw(st.front, f, fire=[], smoke=MISTC, rim=None)
    _area_flying(d.name).draw(st.debris, f, melt=3)
    return area_clear(st, d)


def area_field(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); b = math.sin(2 * math.pi * T / AREA_NF); area_snow(st, 1.0, clamp((gone - .2) / .8)); area_frost(st, d, 99, clamp((gone - .3) / .7)); area_strikemark(st, d, 1 - clamp((gone - .6) / .4)); Lo = area_layout(d.name)[1]
    for a, q, L, el, sd in Lo: x, y = area_pt(math.radians(a), q + L * .3); st.pool(x, y, 12 + L * .3, AREA_GLOWC, (.11 + .03 * b) * (1 - gone) ** 2)
    depth(area_blocks(st, d, 99, melt=clamp(gone / .7), sink=clamp((gone - .45) / .55) ** 1.2) + area_shards(st, d, 99, clamp(gone / .6))); area_fieldmist(st, d, T, stop=None if loop else 0, k=1 - gone)
    if loop:
        h = AREA_HIT[d.name][0]
        for i, age, l, r in cyc(T, AREA_NF, 7, 5, 72):
            j = int(r.integers(len(Lo))); a, q, L, el, sd = Lo[j]; e = math.radians(a); u = r.uniform(.3, .9) * L; x, y = area_pt(e, q + u * math.cos(math.radians(el))); y -= u * math.sin(math.radians(el)) * .8
            k = (0, 1, 2, 1, 0)[int(age)]; L = st.dissipate; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])
    return area_clear(st, d)


def area_fieldmist(st, d, T, stop=None, k=1.0):
    """cold mist creeps out from the feet of the blocks"""
    if k <= .02: return
    P = {0: [], 1: []}; Lo = area_layout(d.name)[0]
    for i, age, l, r in cyc(T, AREA_NF, 8, (10, 14), 77, None, stop):
        j = i % len(Lo); x0, y0, s = area_bpos(d, j); u = age / l; a = math.radians(Lo[j][0]) + r.uniform(-.8, .8); sg = 1 if i % 2 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7
        x, y = x0 + math.cos(a) * (8 + 12 * u) * s, y0 + math.sin(a) * (8 + 12 * u) * s * K + 2
        for jj in range(3): P[int(y > FY)].append((x + 7 * u * sg + (jj - 1) * 5 * (.6 + .5 * u), y - 4 * u ** 1.3 - (0, 2, 0)[jj], (3.0, 4.6, 3.2)[jj] * e * k, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.back, P[0], cols=MISTC, w=T / AREA_NF, seed=75); puffs(st.front, P[1], cols=MISTC, w=T / AREA_NF, seed=76)


def area_draw(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AREA_R, FY)
    if phase == 'start': return area_startpart(st, d, f)
    if phase == 'burst': return area_burst(st, d, f)
    if phase == 'field': return area_field(st, d, f)
    return area_field(st, d, f * AREA_NF / AREA_NX, (f + 1) / AREA_NX, False)


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AREA_R, 'radius_y_px': round(AREA_R * K)}
    ev = {'start': [(0, 'anticipation'), (3, 'damage_pulse', {'ring_px': 26}), (4, 'release'), (5, 'first_contact'), (6, 'damage_pulse', {'ring_px': 52}), (9, 'damage_pulse', {'ring_px': 78})],
          'burst': [(0, 'damage_pulse', {'ring_px': 104}), (1, 'impact'), (2, 'icicles_out'), (4, 'shards_land'), (9, 'at_rest')], 'field': [], 'field_end': [(AREA_NX - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'field', 'field': 'field_end', 'field_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AREA_RIN}
    if phase == 'start': m.update(kiana_animation='cast_area', release_point_offset=[round(a - b) for a, b in zip(area_hit(d), (FX, FY))], note='frame 4 is the frame in which her arm comes down (222 ms): the lance strikes the ground at her side on frame 5 and the ring of runes jumps out with every game ring (26, 52, 78 px at 210, 360, 510 ms; damage events sit in the frames that hold those times). Play burst right after this part.')
    if phase != 'start': m.update(blocks=[{'offset_from_feet': [round(x - FX), round(y - FY)], 'radius_px': round(AREA_RS * s)} for x, y, s in (area_bpos(d, i) for i in range(len(area_layout(d.name)[0])))], crystals=[{'root_offset_from_feet': [round(c - o) for c, o in zip(area_pt(math.radians(a), q), (FX, FY))], 'length_px': L} for a, q, L, el, sd in area_layout(d.name)[1]], note='burst frame 0 holds the last game ring (104 px, 660 ms); frame 1 is the eruption. Blocks and shards are drawn in back (behind her) and front (before her). IIE leaves nothing on the ground in the game: this is only the picture')
    return m


def area_timeline(d):
    t0 = area_start_ms(AREA_NS); t1 = t0 + AREA_NB * 50; t2 = t1 + 1200
    return {'len': t2 + AREA_NX * 70 + 250, 'moments': [100, 222, 322, 472, 622, t0 + 50, t0 + 150, t0 + 400, t1 + 800, t2 + 500], 'hero': AREA_HERO,
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'field', 'at': t1, 'until': t2}, {'part': 'field_end', 'at': t2}]}
