"""EEW - Mud Boulder. Tier 3: a huge grey slate boulder in a thick, glossy coat of wet mud. Slate chips and strings of mud run into her open hand and close to a dripping ball; she throws it, it swells
on its way, comes down with a splash and ROLLS: 210 px/s, up to 160 px, on through every enemy (it knocks them away). Its coat squirts mud out to both sides where it presses on the ground, flings drops off its back
and lays a wet, glossy track behind it. At the end it bursts: a crown of mud with eight tall thin jets, each tearing a drop off its tip; the slate core breaks into slabs that drop into a wide mud puddle and stay stuck in it.
One body in real 3D that rolls exactly as far as it travels (one turn = 157.5 px), in all eight directions. Boulder, shadow, flung mud and track are separate layers; the game moves the boulder and ends the roll."""
from E import hold, way, REACHED, gather
from EEE import VIEWM, _C
import EW
from EW import Ink, Relief, MX, MY, PU, GH, CROSS, _poly, _polar, _lone
from dirs import *
from sim import rotm, stone as simstone

ID, NAME, TIER = 'EEW', 'Mud Boulder', 3
N, RUN, STEP, SPEED = 15, 8, 10.5, 210.                                # frames of the loop = one full turn; frames of roll_start; px per 50 ms; px per second
R = STEP * N / (2 * math.pi)                                           # 25.07 px: rolling radius (outside of the mud)
RS = R / 1.15                                                          # the slate core inside the coat
DELAY, OVER, GO = 260, 450, 4.4                                        # the game's projectile starts at her feet after 260 ms; at 450 ms the boulder hits the ground and the game takes over; frame in which it leaves her hand
NL = OVER // 50                                                        # 9 frames of launch
AHEAD = SPEED * (OVER - DELAY) / 1000                                  # 39.9 px
END, NH, NI, NP, NE_ = 3, 9, 18, 24, 12                                # loop frame after which it bursts in the preview (155.4 px in front of her); frames of hit, impact, puddle, puddle_end
LEN, PER, HR, S3 = STEP * RUN, STEP * N, 8.0, 1.28                    # px of wet track behind it (= the way of roll_start, so start and loop fit); px of way per loop; radius on her hand; size of the burst against EW
R0, TD, ZL = 9.5, .6, 9.0                                             # TD: it touches down .6 frame after the handover, ZL px over the ground at the handover (facing N it so clears her head)
                                                              # radius when it comes down (450 ms): it is small near her and swells with the mud it gathers while it rolls away
PH = {'launch': (NL, 50, False), 'roll_start': (RUN, 50, False), 'roll': (N, 50, True), 'hit': (NH, 50, False), 'impact': (NI, 50, False), 'puddle': (NP, 80, True), 'puddle_end': (NE_, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((350, 340), lambda dn: (round(175 - DIRS[dn][0] * 122), round(184 - DIRS[dn][1] * (112 if DIRS[dn][1] < 0 else 126))))}

P_ = lambda *c: [hx(x) for x in c]
LOAM = P_('#100b16', '#20161c', '#3b2721', '#5c3e2b', '#83603d', '#b48f60', '#f6e7c4')          # ink, deep, dark, body, light, bright, gloss: dark wet earth, the approved original
WETL = P_('#20161c', '#3b2721', '#5c3e2b', '#83603d', '#b48f60', '#e2c896', '#fbf1d8')          # the same mud thrown up fresh
FLASHL = P_('#3b2721', '#5c3e2b', '#83603d', '#b48f60', '#dcbf8c', '#f6e7c4', '#fffaf0')        # in the light of the first contact
FIELD = P_('#1c1016', '#2e1a1a', '#4a2b1f', '#683f27', '#8c5a33', '#c08a4e', '#fbecc8')          # the field when it lies still: the same mud spread thin, a little lighter, its edge wet brown, not ink
SLATE = P_('#131322', '#2b2d40', '#464b5e', '#687084', '#939bab', '#c4cad1')                    # wet slate
for _k, _p in (('loam', LOAM), ('wetl', WETL), ('flashl', FLASHL)): EW.PALS[_k] = np.array(_p + SLATE, np.uint8)      # tone 0 - 6 mud, 7 - 12 slate (only added, nothing of EW changes)
BASE = rotm(.35, .5, .2)


class Mud(Ink):
    """EW's strands and drops in this spell's mud"""
    def paint(s, lay, pal='loam', line=True):
        on = s.t >= 0
        if on.any(): lay.put(on, EW.PALS[pal][np.maximum(s.t, 0)][on])
        if line: lay.put((cv2.dilate(on.astype(np.uint8), CROSS) > 0) & ~on & ~s.bare, LOAM[0])


def pose(d, a): return d.spin(a) @ VIEWM.T @ BASE
def angle(T): return 2 * math.pi * ((T + RUN) % N) / N                # 0 when it lands; one full turn per loop


def hop(T):
    """height over the ground: one heavy bounce after the landing, then a slow wobble of the lumpy coat, down at T = 0 and T = 8"""
    if T < 0: s = clamp((T + RUN - TD) / (RUN - TD)); return 3.6 * 4 * s * (1 - s)
    t = T % N; return 1.6 * 4 * (t / 8) * (1 - t / 8) if t < 8 else 1.1 * 4 * ((t - 8) / 7) * (1 - (t - 8) / 7)


def fall(T): e = T + RUN; return ZL * max(0.0, 1 - (e / TD) ** 2) if T < 0 and e < TD else 0.0      # the last bit of the throw: it comes down onto its way


def rad(T): return R if T >= 0 else lerp(R0, R, clamp((T + RUN) / RUN) ** 1.1)        # radius of the boulder: R0 when it lands, R from the loop on


def squash(T): return 2.0 if T == -RUN else 1.0 if T >= 0 and T % N in (0, 8) else 0.0


def boulder(st, lay, d, a, x=FX, gy=FY, gx=None, cy=None, z=0.0, k=1.0, coat=1.0, sq=0.0, drips=(), under=None, pal='loam', shade=True):
    """the boulder: slate in its coat of mud, z = height of its lowest point over the ground point (gx, gy), k = size"""
    gx = x if gx is None else gx; Rk = R * k; cy = gy - Rk * _C - z + sq if cy is None else cy
    EW.wetstone(lay, x, cy, pose(d, a), RS * k, coat=coat, drips=drips, stretch=(1 + .045 * sq, 0.0), pal=pal, under=under if under is not None else Mud())
    if shade:
        h = max(0., gy - cy - Rk * _C); rx = Rk * 1.12 * (1 - .006 * h); st.shade(gx + 3 + h * .05, gy + 1, rx, rx * .54, .24); q = rx - 3.0
        if q > 2: l = st.shadow; l.a[l._ell(gx + 3 + h * .05, gy + 1, q, q * .52)] = (14, 9, 26, 112 if h < 12 else 86)
    st.mark('projectile_center', x, cy); return cy


# ------------------------------------------------------------------------------------------------ the wet track: a height field on EW's ground grid, lying still on the ground
@lru_cache(8)
def _guv(dn): d = Dir(dn); u, v = d.inv(MX, MY); return u.astype(np.float32), v.astype(np.float32)


def _prof(de, hi, rim=1.0):
    """height of mud de px inside its edge: a fat rounded rim, flat inside"""
    dome = np.sqrt(np.clip(1 - (1 - np.clip(de / 3.0, 0, 1)) ** 2, 0, 1)); return dome * (hi + rim * 2.2 * np.exp(-((de - 2.6) / 1.9) ** 2))


def splat(Z, ON, d, us, vs, r, seed, hi=1.4, dx=0.0):
    """a lobed blob of mud at the ground point (us, vs) of the grid, radius r px"""
    if r < 1.2: return
    x, y = d.P(us, vs); m = int(r * 1.4) + 5; r0, r1 = max(0, int(y) - m + PU), min(GH, int(y) + m + PU + 1); c0, c1 = max(0, int(x) - m), min(W, int(x) + m + 1)
    if r0 >= r1 or c0 >= c1: return
    U, V = _guv(d.name); u_, v_ = U[r0:r1, c0:c1] - us - dx, V[r0:r1, c0:c1] - vs; rho = np.hypot(u_, v_); th = np.arctan2(v_, u_); rr = r * (1 + .16 * np.sin(3 * th + seed) + .10 * np.sin(5 * th + 2 * seed) + .06 * np.sin(9 * th + 3 * seed)); de = rr - rho
    z = np.where(de > 0, _prof(de, hi, min(1, r / 6)), 0.); Z[r0:r1, c0:c1] = np.maximum(Z[r0:r1, c0:c1], z); ON[r0:r1, c0:c1] |= de > 0


def wetmark(st, Z, ON, d, us, vs, r, seed, k=1.0):
    """a flat splash of mud on the ground: a see-through wet film in lobes, a dark wet edge, a few glints, fat lumps of mud only on its rim"""
    if r < 2: return
    x, y = d.P(us, vs); m = int(r * 1.45) + 6; r0, r1 = max(0, int(y) - m + PU), min(GH, int(y) + m + PU + 1); c0, c1 = max(0, int(x) - m), min(W, int(x) + m + 1)
    if r0 >= r1 or c0 >= c1: return
    U, V = _guv(d.name); u_, v_ = U[r0:r1, c0:c1] - us, V[r0:r1, c0:c1] - vs; rho = np.hypot(u_, v_); th = np.arctan2(v_, u_); rr = r * (1 + .22 * np.sin(3 * th + seed) + .14 * np.sin(5 * th + 2 * seed) + .08 * np.sin(9 * th + 3 * seed)); de = rr - rho
    g = st.ground; fm = de > 0; ed = fm & (de < 2.2); g.alpha = .30 * k; g.put(fm & ~ed, LOAM[3], c0, r0 - PU); g.alpha = .52 * k; g.put(ed, LOAM[2], c0, r0 - PU); g.alpha = 1.0
    gl = _lone(fm & (de > 4) & (np.sin(u_ * .9 + seed) + np.sin(v_ * 1.7 - seed) > 1.75), 2); g.put(gl, WETL[6], c0, r0 - PU)
    zr = 2.7 * np.exp(-((de - .3) / 2.1) ** 2) * (.45 + .75 * np.maximum(0, np.sin(7 * th + seed) + .35 * np.sin(13 * th + 2 * seed))) * k; Z[r0:r1, c0:c1] = np.maximum(Z[r0:r1, c0:c1], zr); ON[r0:r1, c0:c1] |= zr > 1.25


def track(st, d, T, start=None, close=0.0, grow=False):
    """the wet track: a shallow, see-through film of mud with a dark wet edge and a few glints, a fat squeezed-out rim of mud along both sides that breaks into lumps further back.
    It lies still on the ground (in the rock's frame it runs back) and ends LEN px behind the rock. start = ground point (w) of the landing. -> rim height field and mask on EW's ground grid"""
    u, v = _guv(d.name); w = u + STEP * T; q = w / PER
    n1 = wavp(41, q * 9, v / 12, 9, 32); n3 = wavp(43, q * 13, v / 3.5 + 4, 13, 32); n4 = wavp(44, q * 31, v / 3, 31, 32)
    L = LEN * (1 - close); far = np.clip((u + L) / 34, 0, 1) * np.clip((u + L + 8 * n4) / 6, 0, 1); near = np.clip((1.5 - u) / 5, 0, 1)
    if start is not None: far = far * np.clip((w - start + 2 + 3 * n4) / 6, 0, 1)
    hw = (13.0 + 2.0 * n1) * np.sqrt(near) * (.55 + .45 * far)
    if grow: hw = hw * (.45 + .55 * (R0 + (R - R0) * np.clip((T + u / STEP + RUN) / RUN, 0, 1) ** 1.1) / R)      # it was smaller there
    de = hw - np.abs(v + 1.4 * n1)
    g = st.ground; fm = ((de > 0) & (far > .02))[PU:PU + H]; ed = fm & (de[PU:PU + H] < 2.0 + 1.2 * far[PU:PU + H])
    g.alpha = .30 * (.5 + .5 * clamp(1 - close)); g.put(fm & ~ed, LOAM[3]); g.alpha = .52 * (.5 + .5 * clamp(1 - close)); g.put(ed, LOAM[2]); g.alpha = 1.0
    gl = fm & (de[PU:PU + H] > 3.5) & (wavp(45, q * 17, v / 2.4, 17, 32)[PU:PU + H] > 1.55) & (far[PU:PU + H] > .3); gl = _lone(gl, 2); g.put(gl & ~np.roll(gl, 1, 1), WETL[5]); g.put(gl & np.roll(gl, 1, 1), WETL[6])
    n5 = wavp(46, q * 23, np.sign(v) * 3 + v / 9, 23, 32); zr = (3.0 + .8 * n3) * np.exp(-((de - .2) / 3.4) ** 2) * (.45 + .55 * far) * np.clip(.62 + .55 * n5 + .6 * far - .3, 0, 1) * near
    on = zr > 1.25; return np.where(on, zr, 0.).astype(np.float32), on


def paintmud(lay, Z, ON, pal=LOAM): Relief(Z, ON, pal, bump=1.45, lv=(.28, .52, .78, .93), gloss=.972, cream=.80).paint(lay)


# ------------------------------------------------------------------------------------------------ what it throws: squirts out of the ground and drops off its back
def spout(I, d, a, ur, vr, vu, vv, vz, w, run=STEP, P=1.6, G=3.0, tip=1.5, gloss=((.12, .5),), gobs=True):
    """a squirt of mud: poured for P frames out of a root that runs back by `run` px per frame, every part on its own arc. While it pours it is one tongue, fat at the root;
    then it tears: with gobs into three fat drops, else its head tears off as a drop and the rest thins out. -> True while something flies"""
    if a <= 0: return False
    def p3(s): t = a - s; return ur - run * s + vu * t, vr + vv * t, vz * t - G / 2 * t * t
    if gobs and a > P + .5:
        out = False
        for k, s in enumerate((0, P * .5, P)):
            u, v, z = p3(s)
            if z <= 0: continue
            x, y = d.P(u, v, z); u2, v2, z2 = p3(s - .5); x2, y2 = d.P(u2, v2, z2); r = w * (.48, .62, .52)[k]; I.drop(x, y, x2 - x, y2 - y, r, 1.0 + 1.6 * r); out = True
        return out
    s1 = min(a, P); pts = []; rad = []; thin = max(.35, 1 - .20 * max(0, a - P))
    for j, s in enumerate(np.linspace(0, s1, 9)):
        u, v, z = p3(s)
        if z < 0 and not (j == 8 and a <= P): continue
        pts.append(d.P(u, v, max(0., z))); rad.append(max(.55, w * ((.50 + .50 * s / P) if gobs else (.38 + .62 * s / P)) * thin))
    u, v, z = p3(0)
    if not gobs and a > 1.7 and z > 0 and len(pts) > 2:                  # the head tears off
        x, y = d.P(u, v, z); u2, v2, z2 = p3(-1); x2, y2 = d.P(u2, v2, z2); I.drop(x, y, x2 - x, y2 - y, tip, 1.4 + tip); pts, rad = pts[2:], rad[2:]
    if len(pts) > 1: I.strand(pts, rad, gloss)
    return len(pts) > 0


_r = np.random.default_rng(57)
FLING = [(i * N / 9 + _r.uniform(0, .5), -R * _r.uniform(.55, .85), _r.choice((-1, 1)) * R * _r.uniform(.10, .55), R * _C * _r.uniform(.95, 1.45), -_r.uniform(1.2, 3.4), _r.uniform(.3, 1.5), _r.uniform(2.4, 5.0), (1.5, 2.3, 1.8, 2.8)[i % 4]) for i in range(9)]      # drops flung off its back: birth, u, v, z, speeds back / aside / up, size
G2 = 3.0


def alive(b, T, life, rel):
    """ages of an event that comes back every loop: born at b, b + N, ... but not before rel"""
    return [T - c for c in (b + k * N for k in range(-3, 4)) if 0 <= T - c < life and c >= rel]


def fling(st, d, T, rel, Z, ON, k=1.0):
    """drops that tear off the back of the coat, fall on true arcs and leave a small splash where they come down"""
    I, J = Mud(), Mud()
    for i, (b, u0, v0, z0, vu, vv, vz, r) in enumerate(FLING):
        u0, v0, z0, r = u0 * k, v0 * k, z0 * k, r * (.5 + .5 * k)
        vv *= 1 if v0 > 0 else -1; tf = (vz + math.sqrt(vz * vz + 2 * G2 * z0)) / G2
        for a in alive(b, T, tf + 1.4, rel):
            if a < tf: z = z0 + vz * a - G2 / 2 * a * a; u, v = u0 + vu * a, v0 + vv * a; x, y = d.P(u, v, z); x2, y2 = d.P(u + vu, v + vv, z + vz - G2 * (a + .5)); (I if d.P(u, v)[1] < FY else J).drop(x, y, x2 - x, y2 - y, r, 1.2 + 1.4 * r); r > 1.1 and st.shade(*d.P(u, v), 1.8, 1.0, .26)
            else: e = a - tf; splat(Z, ON, d, u0 + vu * tf - STEP * e, v0 + vv * tf, (1.2 + 1.3 * r) * (1 + .5 * min(1, e)), i, .9)
    I.paint(st.trail, 'wetl'); J.paint(st.front, 'wetl')


#        contact frame, side, root px aside, speeds forward (on the ground) / aside / up, width
SQUIRT = ((0, -1, 17, 3.4, 5.6, 5.6, 4.2), (0, 1, 18, 2.8, 4.8, 4.8, 3.6), (8, 1, 17, 3.2, 5.4, 5.4, 4.0), (8, -1, 18, 3.0, 4.6, 4.6, 3.4))


def squirts(st, d, T, rel, k=1.0):
    """where the coat presses on the ground, mud squirts out to both sides and is left behind"""
    I, J = Mud(), Mud()
    for c, sd, vr, vf, vv, vz, w in SQUIRT:
        for a in alive(c + .3, T, 9.5, rel):
            ur = -2.0; L = I if d.P(ur - 8, sd * vr)[1] < FY else J; spout(L, d, a, ur, sd * vr * k, vf - STEP, sd * vv * (.4 + .6 * k), vz * (.6 + .4 * k), w * (.5 + .5 * k), run=0.0, P=1.3, G=3.0, tip=(.9 + .4 * w) * (.6 + .4 * k))
    I.paint(st.trail, 'wetl'); J.paint(st.front, 'wetl')


#        angle from the way, root px out, speeds out / up, width: the splash with which it lands
LANDS = ((1.55, 9.5, 3.6, 3.2, 3.0), (-1.62, 9.0, 3.3, 2.8, 3.2), (.55, 10.0, 2.6, 2.4, 2.2))      # it lands heavy and low: two flat tongues slap out to the sides, a small one forward, none back to her


def landing(st, d, T):
    """the blow with which it lands: a ring of short jets all round, left behind on the spot"""
    a = T + RUN - TD + .4
    if not 0 < a < 7.5: return
    I, J = Mud(), Mud(); g = math.atan2(d.dy / K, d.dx); u0 = -STEP * (T + RUN - TD)
    for b, r0, vo, vz, w in LANDS:
        c, s = math.cos(b), math.sin(b); ur, vr = u0 + STEP * a + c * r0, s * r0;      # ur = root when the jet began (it runs back with the ground)
        spout(I if d.P(ur, vr)[1] < FY else J, d, a, ur, vr, c * vo - STEP, s * vo, vz, w, P=1.5)
    I.paint(st.trail, 'wetl' if a > 1 else 'flashl'); J.paint(st.front, 'wetl' if a > 1 else 'flashl')


def roll(st, d, T, rel=-99):
    st.mark('projectile_ground', FX, FY); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX + 3, FY + 1)
    first = rel > -50; k = rad(T) / R; e = T + RUN - TD; Z, ON = track(st, d, T, -STEP * (RUN - TD) if first else None, grow=T < 0)
    if first and e >= 0: wetmark(st, Z, ON, d, -STEP * e + 2, 0, 18 * min(1, .70 + .30 * e), 3, clamp((LEN - STEP * e + 6) / 34) ** .7)      # where it came down
    fling(st, d, T, rel, Z, ON, k); paintmud(st.ground, Z, ON)
    boulder(st, st.projectile, d, angle(T), z=hop(T) * k + fall(T), sq=squash(T) * k, k=k); squirts(st, d, T, rel, k)
    if first: landing(st, d, T)
    return st


# ------------------------------------------------------------------------------------------------ the throw
def form(d):
    """where the ball is made: about 20 px out in front of her open hand, in the cast direction, clear of her body"""
    hx_, hy_ = d.hand_at(2); ox, oy = d.P(22); ox, oy = ox - FX, oy - FY
    if d.name == 'S': ox, oy = 9.0, 31.0                                 # toward the viewer: in front of her boots, not over her legs
    return hx_ + ox, hy_ + oy


ZF = 22.0                                                              # height of its middle over the ground while it is made


def launch(st, d, f):
    """0 - 3 a rope of mud pours from her palm and slate chips spiral in: a small dripping ball grows out in front of her hand; 4 it hangs there; 5 the rope tears, it drops;
    6 - 8 it comes down on its way (450 ms: 39.9 px, radius 9.5) and the game takes over"""
    st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); rl = st.cast_back if d.away else st.projectile; hx_, hy_ = d.hand_at(min(2, f)); A0 = -2 * math.pi * 2.6 / N
    fx, fy = form(d); gfx, gfy = fx, fy + ZF; ox_, oy_ = fx - FX, fy - FY - 24; out = math.atan2(oy_, ox_)      # out = from her chest to the ball
    if f < 5:
        g = (.36, .58, .76, .90, 1.0)[f]; r_ = HR * g; cx, cy = fx, fy; I = Mud(); rnd = np.random.default_rng(8)
        if f < 4:                                                      # a thin rope of mud pours from her palm, bowed away from her body, with lumps running down it
            bx, by = (hx_ + cx) / 2, (hy_ + cy) / 2; nx, ny = cy - hy_, hx_ - cx; nl = math.hypot(nx, ny) or 1; nx, ny = nx / nl, ny / nl
            if nx * (bx - FX) + ny * (by - FY + 24) < 0: nx, ny = -nx, -ny
            m_ = lambda q: (lerp(hx_, cx, q) + nx * 5 * math.sin(math.pi * q), lerp(hy_, cy, q) + ny * 5 * math.sin(math.pi * q) + 1.5 * math.sin(math.pi * q))
            I.strand([m_(q) for q in (0, .25, .5, .75, .95)], (.8, 1.0, 1.2, 1.5 + .2 * f, 2.0 + .3 * f), ((.4, .8),))
            for j in range(2): q = (.30 + .5 * j + .28 * f) % 1.0; x_, y_ = m_(q); x2, y2 = m_(min(1, q + .12)); I.drop(x_, y_, x2 - x_, y2 - y_, 1.1 + .5 * q, 2.0)
        for i in range(6 if f < 4 else 0):                             # short strings of mud that swing in from the far side and slap onto it
            a = out + (-1.5, .9, -.4, 1.6, .2, -1.0)[i]; r0, o = (15, 13, 17, 12, 14, 16)[i], (-1.0, -.4, .2, .8, 1.4, 2.0)[i]; t = (f + .5 - o) / 1.6
            if not 0 < t < 1.05: continue
            p = lambda q: (cx + math.cos(a + 1.2 * q) * (r_ + r0 * (1 - q)), cy + math.sin(a + 1.2 * q) * (r_ + r0 * (1 - q)) * .85); q1 = min(1, t); q0 = max(0, q1 - .24); w_ = (1.2, 1.6, 1.4)[i % 3]
            I.strand([p(q) for q in np.linspace(q0, q1, 4)], (w_ * .4, w_ * .7, w_, w_ * .9), ((.55, .95),))
        if f < 4: gather(rl, d, cx, cy, f, 3.0, 15, n=0, seed=11, chips=4, size=1.5, rock=SLATE)
        dr = EW.hang(cx, cy, 0.0, 0.0, f * 1.4, (.35, .55, .75, .9, 1.0)[f], RS * r_ / R)[:2]
        if f >= 2: I.drop(cx + r_ * .25, cy + r_ + 3 + 3 * (f - 2), 0, 1, 1.1, 2.5)
        if f: st.shade(gfx + 1, gfy, r_ * 1.1, r_ * .5, .24)
        boulder(st, rl, d, A0 - .25 * (4 - f), x=cx, cy=cy, k=r_ / R, coat=(.40, .62, .82, .94, 1)[f], drips=dr, under=I, shade=False); return st
    p = (f - 4.4) / (NL - 4.4); ex, ey = d.P(AHEAD); gx, gy = lerp(gfx, ex, p), lerp(gfy, ey, p); r_ = lerp(HR, R0, p); z = lerp(ZF, R0 * _C + ZL, p ** 1.4) + 4 * 4 * p * (1 - p); x, y = gx, gy - z
    I = Mud(); e = f - 5
    if e == 0: m_ = lambda q: (lerp(hx_, x, q), lerp(hy_, y, q) + 4 * math.sin(math.pi * q)); I.strand([m_(.5), m_(.72), m_(.92)], (.6, 1.2, 2.6)); I.drop(*m_(.36), 0, 1, 1.0, 2.2)      # the rope tears, its end snaps after it
    dr = ()
    for j in range(2): q = e + .5 + .7 * j; bx_, by_ = lerp(gfx, ex, max(0, p - .18 * q)), lerp(gfy, ey, max(0, p - .18 * q)); I.drop(bx_ + (1.5 - 3 * j), by_ - z + r_ * .6 + 1.6 * q * q, 0, 1.5 * q, (1.0, .8)[j], 2.2)      # it sheds a drop or two as it goes
    boulder(st, rl, d, A0 * (1 - p), x=x, cy=y, gx=gx, gy=gy, k=r_ / R, drips=dr, under=I); st.mark('projectile_ground', gx, gy); return st


# ------------------------------------------------------------------------------------------------ it rolls through an enemy
#        angle from the way, root px out, speeds out / up, width, drop
HITJ = ((-1.25, 9, 3.6, 9.0, 2.4, 1.8), (1.35, 10, 3.2, 8.0, 2.2, 1.6), (-.55, 12, 4.4, 7.0, 1.9, 1.4), (.70, 11, 4.8, 9.6, 2.1, 1.9), (-2.1, 9, 2.4, 6.2, 1.6, 1.2), (2.25, 8, 2.6, 7.0, 1.7, 1.3), (.05, 14, 5.4, 5.4, 1.5, 1.1))


def through(st, d, f):
    """the boulder rolls over somebody: the mud under it is pressed out in tall squirts to both sides, a fresh splash lies there and sinks away"""
    st.mark('impact_center', FX, FY); a = f + .7; Z = np.zeros((GH, W), np.float32); ON = np.zeros((GH, W), bool); k = clamp(1 - (f - 4.5) / 4) ** 1.3
    splat(Z, ON, d, 4, 0, 18 * min(1, (f + 1.5) / 2.5) * k, 7, 1.5 * k + .3); splat(Z, ON, d, -9, 5, 9 * k, 9, 1.0); splat(Z, ON, d, 13, -7, 7 * k, 2, 1.0)
    if ON.any(): paintmud(st.residue, Z, ON, LOAM if f > 1 else WETL)
    I, J = Mud(), Mud()
    for b, r0, vo, vz, w, tp in HITJ:
        c, s = math.cos(b), math.sin(b); ur, vr = c * r0 + 3, s * r0; L = I if d.P(ur, vr)[1] < FY else J; spout(L, d, a, ur, vr, c * vo + 1.2, s * vo, vz, w, run=0.0, P=1.4, tip=tp, gobs=False)
    I.paint(st.back, 'wetl' if f > 0 else 'flashl'); J.paint(st.front, 'wetl' if f > 0 else 'flashl'); return st


# ------------------------------------------------------------------------------------------------ the burst: a heavy surge of mud heaves up and forward, throws fat sheets that tear into big globs, and falls back into a wide, flat, glossy field
G3 = 3.0
#        what the slate core breaks into: angle, speed, lift, size, seed, how far it looks out of the mud in the end (low: the rocks sit in it)
BITS3 = [(.10, 1.4, 4.0, 12.0, 5, .30), (-.85, 4.4, 6.0, 8.0, 11, .26), (2.30, 3.2, 7.0, 6.2, 21, .24), (1.05, 4.8, 5.4, 5.4, 33, .28), (-2.30, 3.4, 6.2, 4.2, 41, .22)]
#        big globs the crest of the surge throws: angle from the way, start (t), speed out, speed up, radius (three sizes)
GLOBS3 = ((-.10, 2.0, 3.6, 5.4, 4.4), (.55, 2.3, 3.0, 4.6, 3.4), (-.62, 2.6, 3.3, 4.2, 3.8), (1.05, 3.0, 2.4, 3.6, 2.8), (-1.10, 3.2, 2.2, 3.8, 3.0), (.20, 3.5, 2.0, 6.0, 2.6), (-.36, 4.2, 1.6, 3.0, 2.2))
_s = np.random.default_rng(37); DROPS3 = [(_s.uniform(-1.5, 1.5), _s.uniform(1.8, 3.4), _s.uniform(2.5, 4.5), _s.uniform(4, 7), (.8, 1.2, 1.0, 1.4)[i % 4]) for i in range(6)]      # a few small drops: angle, start, out, up, size


def at3(d, a, r, z=0.0): return EW.at(d, a, r, z)


#        the surge: heavy heaps of mud that bulge out of the hit, mostly forward, rise, and slump into the field: angle, from, to (px), radius, height, peak (t)
HEAPS = ((.00, 8, 28, 19.0, 15.0, 2.6), (-.80, 6, 23, 15.0, 11.0, 2.4), (.86, 6, 22, 14.0, 10.0, 2.9), (-1.65, 4, 17, 10.0, 6.0, 2.2), (1.72, 4, 16, 9.0, 5.5, 2.4), (2.75, 2, 11, 8.0, 4.0, 2.0))


def heap(k, t):
    """where heap k is at the time t: distance, radius, height"""
    a, d0, d1, r, h, tp = HEAPS[k]; e = 1 - math.exp(-t / 2.0); return d0 + (d1 - d0) * e, r * (.75 + .25 * e) * (1 + .03 * t), h * (t / tp) * math.exp(1 - t / tp) * clamp((12 - t) / 3) * clamp((t - .5) / 1.5) ** .8


def heave(d, t):
    """height of the surge on the ground grid: rounded heaps, each a little lopsided, that merge"""
    q, mot, sats, U, V = _shape(d.name); z = np.zeros_like(U)
    for k, (a, *_) in enumerate(HEAPS):
        dd, r, h = heap(k, t)
        if h < .3: continue
        cu, cv = 4 + math.cos(a) * dd, math.sin(a) * dd; e = ((U - cu) / (r * 1.15)) ** 2 + ((V - cv) / r) ** 2; z = z + h * np.clip(1 - e, 0, 1) ** .45 * (1 + .12 * mot)
    return (z * np.clip((1.04 - q) / .2, 0, 1)).astype(np.float32)


def crestpt(d, a, t):
    """the top of the heap nearest the angle a: (u, v, z)"""
    k = min(range(len(HEAPS)), key=lambda k: abs(HEAPS[k][0] - a)); dd, r, h = heap(k, t); return 4 + math.cos(a) * (dd + r * .3), math.sin(a) * (dd + r * .3), h * .9


@lru_cache(8)
def _shape(dn):
    """the field's own outline in this direction: long ahead (the surge throws forward), short behind, scalloped, with a few splats beyond its edge"""
    U, V = _polar(dn); sd = sum(map(ord, dn)) * 7 + 3; r = np.random.default_rng(sd); ph = r.uniform(0, 2 * math.pi, 6); Uc = U - 14; th = np.arctan2(V, Uc)
    ell = np.hypot(Uc / np.where(Uc > 0, 56.0, 46.0), V / 50.0); edge = 1 + .12 * np.sin(3 * th + ph[0]) + .08 * np.sin(5 * th + ph[1]) + .06 * np.sin(8 * th + ph[2]) + .035 * np.sin(13 * th + ph[3])
    sats = []
    for i in range(5):
        a = r.uniform(-1.9, 1.9); k = r.uniform(1.06, 1.24); rx = 56.0 if math.cos(a) > 0 else 46.0; sats.append((14 + math.cos(a) * rx * k, math.sin(a) * 50 * k, r.uniform(3.2, 6.2), r.uniform(3, 7)))
    return (ell / edge).astype(np.float32), EW._gn(sd + 4, 15, 2), tuple(sats), U, V


def gobs(d):
    """where the big globs come down: [(time, u, v, radius)]"""
    out = []
    for a, t0, vo, vz, r in GLOBS3:
        u, v, z0 = crestpt(d, a, t0); tl = (vz + math.sqrt(vz * vz + 2 * G3 * z0)) / G3; out.append((t0 + tl, u + math.cos(a) * vo * tl, v + math.sin(a) * vo * tl, r))
    return out


def lies3(d, t, shrink=0.0):
    """how much mud lies on the ground at the time t: the field runs out from the hit, the globs come down on it and beyond"""
    q, mot, sats, U, V = _shape(d.name); g = (.30 + .70 * (1 - math.exp(-t / 3.0))) * (1 - .30 * shrink); M = 3 * np.clip(1 - (q / g) ** 2, 0, 1) * (1 + .25 * mot)
    for u, v, r, t0 in sats:
        if t > t0: e = min(1, (t - t0) / 2); M = np.maximum(M, 2.2 * np.clip(1 - ((U - u) ** 2 + (V - v) ** 2) / (r * (.5 + .5 * e) * (1 - .4 * shrink)) ** 2, 0, 1))
    for tl, u, v, r in gobs(d):
        if t > tl: e = min(1, (t - tl) / 1.5); M = np.maximum(M, 2.4 * np.clip(1 - ((U - u) ** 2 + (V - v) ** 2) / (r * (1.2 + 1.0 * e) * (1 - .4 * shrink)) ** 2, 0, 1))
    return M


def flat(M, calm, hi=2.1):
    """the mud field is shallow: a thin wet lip at its edge, soft wide mottles, thicker only a little inside"""
    on = cv2.medianBlur((M > .16).astype(np.uint8), 5) > 0
    if not on.any(): return np.zeros_like(M), on
    dd = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); e = np.clip(dd / 5.0, 0, 1) ** .6; mot = EW._gn(7, 19, 2)
    lip = 1.2 * np.exp(-((dd - 2.6) / 1.5) ** 2)
    return (e * (hi * (.65 + .35 * np.clip(M / 3, 0, 1)) + (1.0 - .45 * calm) * mot * np.clip(dd / 7, 0, 1)) + lip).astype(np.float32), on


def field(st, d, t, calm, f=None, shrink=0.0, pal=FIELD, zr=None, gloss=.962):
    """paint the field (and the surge on it): flat glossy mud on the residue, its thin edge see-through, a soft dark wet edge in the ground round it"""
    M = lies3(d, t, shrink); z, on = flat(M, calm, 2.1 * (1 - .6 * shrink))
    z0 = z                                                                   # the still field: its water stays put while the bubbles come and go
    if f is not None: z = swellups(z, on, f, _bub(d.name))
    if zr is not None: on = on | (zr > .4); z = z + zr
    if not on.any(): return None
    R_ = Relief(z, on, pal, bump=1.45, lv=(.28, .52, .78, .93), gloss=min(gloss, .962), cream=.72); R_.paint(st.residue)
    shine(st.residue, z, on, pal, max(calm, .5))
    if calm > .4: water(st.residue, z0 if zr is None else z, on, calm * (1 - shrink))
    a = st.residue.a[..., 3]; m = a > 0
    if m.any(): dd = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); st.residue.a[..., 3] = np.where(m, a * (.80 + .20 * np.clip((dd - 1) / 3, 0, 1)), 0).astype(np.uint8)
    o = on[PU:PU + H].astype(np.uint8); r1 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 5))) > 0) & ~on[PU:PU + H]; r2 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 9))) > 0) & ~on[PU:PU + H] & ~r1
    g = st.ground; g.alpha = .34 * (1 - shrink); g.put(r1, LOAM[1]); g.alpha = .16 * (1 - shrink); g.put(r2, LOAM[1]); g.alpha = 1.0
    return R_


XG = np.arange(W)[None, :].astype(np.float32)


def shine(lay, z, on, pal, calm):
    """the still field is wet: where its low swells face the light it shines, in broad bright patches with a cream line along their top"""
    gx = np.gradient(z, axis=1); gy = np.gradient(z, axis=0); lit = .6 * gx + .8 * gy; o = on & (cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 3) > 3.5)
    if o.sum() < 50: return
    zs = np.round(z).astype(int); rows = np.clip(np.arange(GH)[:, None] - zs, 0, GH - 1)
    def scr(m): out = np.zeros((GH, W), bool); ys, xs = np.nonzero(m); out[rows[ys, xs], xs] = True; return out[PU:PU + H]
    p1, p2 = np.percentile(lit[o], (72, 90)); b = _lone(o & (lit > p1), 4); hi_ = o & (lit > p2); c = hi_ & ~np.roll(hi_, 1, 0) & ~np.roll(hi_, 1, 1); c = _lone(c, 2)      # a cream line along the top-left curve of every bright swell
    gl = o & (np.sin(XG * .9 + np.arange(GH)[:, None] * 2.7) > .96) & (np.sin(XG * .13 - np.arange(GH)[:, None] * .31) > .55) & (lit > p1)      # sky in it: short glints
    lay.alpha = .55; lay.put(scr(b) & (lay.a[..., 3] > 0), pal[4]); lay.alpha = .70; lay.put(scr(hi_ & ~c) & (lay.a[..., 3] > 0), pal[5]); lay.alpha = 1.0; lay.put(scr(c | (gl & np.roll(gl, 1, 1))) & (lay.a[..., 3] > 0), pal[6])


SKYW = P_('#2e1a1a', '#8e9aa6', '#c3cdd3', '#f4f8f7')                               # water standing in the mud: its dark lip, the sky in it, a glint


def water(lay, z, on, k):
    """a little water stands in the lowest hollows of the still field and mirrors the sky: a dark wet lip below, pale sky, a white glint along the top"""
    o = on & (cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 3) > 9)
    if o.sum() < 80 or k <= .05: return
    lo = o & (z < np.percentile(z[o], 9)); n, lab, stt, _ = cv2.connectedComponentsWithStats(lo.astype(np.uint8), 8)
    keep = [i for i in np.argsort(-stt[:, 4]) if i and stt[i, 4] >= 14][:4]
    if not keep: return
    m = cv2.GaussianBlur(np.isin(lab, keep).astype(np.float32), (0, 0), 1.6) > .45; m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0; zs = np.round(z).astype(int); rows = np.clip(np.arange(GH)[:, None] - zs, 0, GH - 1)
    sm = np.zeros((GH, W), bool); ys, xs = np.nonzero(m); sm[rows[ys, xs], xs] = True; sm = cv2.morphologyEx(sm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))[PU:PU + H] > 0; sm &= lay.a[..., 3] > 0
    if sm.sum() < 6: return
    top = sm & ~np.roll(sm, 1, 0); bot = sm & ~np.roll(sm, -1, 0); body = sm & ~top & ~bot
    lay.alpha = .9 * k; lay.put(top, SKYW[0]); lay.put(body | bot, SKYW[2]); lay.put(body & np.roll(top, 1, 0), SKYW[1])                      # the far bank darkens its top, the sky lies in it
    gl = body & ~np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1); lay.alpha = k; lay.put(gl | (bot & np.roll(bot, 1, 1) & np.roll(bot, -1, 1)), SKYW[3]); lay.alpha = 1.0


def swellups(z, on, f, B):
    """EW's bubbles, but each ring has faded to nothing on the last whole frame of its life (EW's could still show a quarter of it there and vanish in the next frame: a pop in the loop)"""
    for x, y, r, t0, n in B:
        u = ((f - t0) % NP) / n; e = 1 - 1 / n
        if not 0 <= u < 1: continue
        d = np.hypot(MX - x, (MY - y) / K); sm = lambda a, b: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, (u - a) / (b - a))))
        q = r * (.15 + .85 * min(1.0, u / .5) ** .7 + .10 * min(1.0, max(0.0, (u - .5) / .3))); a = sm(0, .25) * (1 - sm(.48, .78))
        if a > 0: z = np.where((d < q) & on, z + a * .92 * np.sqrt(np.maximum(0, q * q - d * d)), z)
        b = sm(.46, .66) * (1 - sm(.66, e)); qr = r * (.9 + .8 * min(1.0, max(0.0, (u - .46) / (e - .46))))
        if b > 0: z = z + on * b * (2.1 * np.exp(-((d - qr) / 1.8) ** 2) - 1.8 * np.exp(-(d / (qr * .6)) ** 2))
    return z


@lru_cache(8)
def _bub(dn):
    """three slow bubbles in the field, in other places in every direction: (x, y, radius, start, life)"""
    d = Dir(dn); r = np.random.default_rng(sum(map(ord, dn)) + 77); out = []
    for t0, n in ((1.0, 11), (9.0, 10), (16.5, 12)): x, y = at3(d, r.uniform(-1.1, 1.1), r.uniform(14, 36)); out.append((x, y, r.uniform(3.0, 4.0), t0, n))
    return tuple(out)


def globs3(d, t):
    """the globs and drops the crest throws: they fly out and up on true arcs and fall back -> [(in front?, 'drop', x, y, vx, vy, r, length)]"""
    out = []
    for a, t0, vo, vz, r in GLOBS3 + tuple((a, t0, vo, vz, r * .7) for a, t0, vo, vz, r in DROPS3):
        e = t - t0
        if e <= 0: continue
        u0, v0, z0 = crestpt(d, a, t0); z = z0 + vz * e - G3 / 2 * e * e
        if z <= 0: continue
        u, v = u0 + math.cos(a) * vo * e, v0 + math.sin(a) * vo * e; x, y = d.P(u, v, z); x2, y2 = d.P(u + math.cos(a) * vo * .5, v + math.sin(a) * vo * .5, z + (vz - G3 * e) * .5)
        out.append((d.P(u, v)[1] >= FY + 1, 'drop', x, y, x2 - x, y2 - y, r, 1.0 + 1.2 * r + .4 * abs(vz - G3 * e)))
    return out


def at3_uv(a, r): return 4 + math.cos(a) * r, math.sin(a) * r


def slab(lay, x, y, size, M, seed, cover=.40, clip=None):
    """a lump of the slate core with mud running off its lower half"""
    o = simstone(lay, x, y, size, M, seed=seed, cols=SLATE, flat=.62, long=1.05, outline=LOAM[0], clip=clip, grain=0, edge=SLATE[5])
    if o is None or cover <= -1: return
    x0, y0, on = o; h, w = on.shape; yy, xx = np.mgrid[0:h, 0:w]; v = (yy - h / 2) / size; u = (xx - w / 2) / size; e = 1 - 2 * cover + .30 * np.sin(u * 5 + seed * 1.3) + .16 * np.sin(u * 11 + seed); k = cv2.medianBlur((on & (v > e)).astype(np.uint8), 3) > 0
    for c, q in ((LOAM[3], k), (LOAM[2], k & (u * .8 + v > .55)), (LOAM[5], k & ~np.roll(k, 1, 0) & on & (u < .5))): lay.put(q & on, c, x0, y0)


def sunk(lay, x, y, size, M, seed, out=.4):
    """a lump half sunk in the mud: the mud closes round it in a wet lip"""
    if out <= -.9: return
    e = y + .10 * size * np.sin((XX - x) / size * 2.2 + seed) + 1.3 * np.sin((XX - x) * .9 + seed * 2); b = lay.a.copy(); slab(lay, x, y - out * size, size, M, seed, cover=.10, clip=YY < e); k = (lay.a != b).any(-1) & (YY > e - 1.5) & (YY <= e + .6)
    if k.sum() > 3: lay.put(k, LOAM[1]); lay.put(np.roll(k, 1, 0) & (XX < x + size * .4), LOAM[5])
    st_ = (lay.a != b).any(-1) & (YY < e - 1.5)                                   # the stone above the mud is wet: a dark band at the mud, a white glint up left
    if st_.sum() > 6:
        lay.alpha = .55; lay.put(st_ & (YY >= e - 3.5), SLATE[1]); lay.alpha = 1.0
        ys, xs = np.nonzero(st_); t0 = ys.min(); gl_ = st_ & (YY <= t0 + max(1, size * .16)) & (XX <= xs.min() + (xs.max() - xs.min()) * .55) & ~np.roll(st_, 1, 0) | (st_ & (YY == t0 + 1) & (XX == xs.min() + int((xs.max() - xs.min()) * .3)))
        lay.put(gl_ & (XX > xs.min() + 1), hx('#f2f5f6'))


def bits3(st, d, k, sink=0.0, Rm=0.0):
    """the slate core breaks: its lumps fly up out of the surge, drop into the mud and sit in it"""
    for a, v, vz, s, sd, out in sorted(BITS3, key=lambda b: at3(d, b[0], 9)[1]):
        g = 2.0; tl = (vz + math.sqrt(vz * vz + 2 * g * 8)) / g; q = min(k, tl); z = 8 + vz * q - g / 2 * q * q; x, y = at3(d, a, 3 + v * q); w = v * q / 7; M = rotm(sd + w * 1.5, w * 1.2, w * .6)
        if k < tl: L = st.back if Rm and 3 + v * q < Rm else st.at(y); slab(L, x, y - z - s * .3, s, M, sd, cover=.34); st.shade(x + 1, y + 1, s, s * .5, .30)
        else: sunk(st.debris, x, y, s, M, sd, out * (1 + .5 * max(0, 1 - (k - tl) / 2)) - sink * 1.5)


def impact(st, d, f):
    """0 the boulder slams down, the mud under it bursts out; 1 - 4 a thick surge of mud heaves up, mostly forward, the slate core breaks and its lumps fly; 2 - 7 the surge throws fat sheets
    that tear into big globs; 5 - 11 the surge slumps, the globs come down on the field and beyond; 12 - 17 the field lies wide, flat and glossy"""
    st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY); t = f + 1.0
    Z, ON = track(st, d, END, close=clamp((f - 2) / 14) ** .8); ON.any() and paintmud(st.ground, Z, ON)
    pal, key = (WETL, 'flashl') if f == 0 else (WETL, 'wetl') if f < 2 else (LOAM, 'loam') if f < 9 else (FIELD, 'loam'); zr = heave(d, t); R_ = field(st, d, t, clamp((f - 2) / 10), pal=pal, zr=zr, gloss=.962)
    if R_ is not None: tall = np.maximum(zr - 2.0, 0); R_.paint(st.back, y1=FY + 1, tall=tall); R_.paint(st.front, y0=FY + 1, tall=tall)
    J = globs3(d, t); r0 = heap(0, t)[0]
    for lay, front in ((st.back, False), (st.front, True)):
        I = Mud()
        for j in J:
            if j[0] != front: continue
            if j[1] == 'strand': I.strand(j[2], j[3], j[4])
            else: I.drop(*j[2:])
        if not front:
            if f == 0: boulder(st, st.back, d, angle(END), sq=6.0, coat=.9, shade=False)
            else: bits3(st, d, f - .2, Rm=r0)
        I.paint(lay, key)
    return st


def puddle(st, d, f=0, k=None):
    """the field lies there: flat, glossy, a few slow bubbles; at the end it soaks away from the edge and fades, the lumps sink"""
    st.mark('impact_center', FX, FY); T = float(NI + 6)
    if k is None: field(st, d, T, 1.0, f=f % NP); bits3(st, d, 60); return st
    field(st, d, T, 1.0, shrink=clamp(k * 1.1)); bits3(st, d, 60, sink=clamp(k * 1.15))
    if k > .45:
        for L in (st.residue, st.ground): L.a[..., 3] = (L.a[..., 3] * max(0, (1 - k) / .55)).astype(np.uint8)
    return st


# ------------------------------------------------------------------------------------------------ frames
def draw(anim, d, phase, f):
    if anim == 'area': return area_eew_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'roll_start': return behind(roll(st, d, f - RUN, -RUN), d, AHEAD + STEP * f)
    if phase == 'roll': return roll(st, d, f % N)
    if phase == 'hit': return through(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    return puddle(st, d, f, (f + 1) / NE_ if phase == 'puddle_end' else None)


#      where Kiana stands, from her feet (cast_hold): x from, x to, top
BODY = {'N': (-15, 16, -47), 'NE': (-10, 26, -45), 'E': (-18, 21, -43), 'SE': (-22, 16, -45), 'S': (-14, 13, -48), 'SW': (-16, 22, -45), 'W': (-21, 18, -43), 'NW': (-26, 10, -45)}


def behind(st, d, back):
    """facing away from us everything it throws in roll_start lies further off than Kiana: where it crosses her it goes behind her (into back), so she is never covered"""
    if not d.away: return st
    fx, fy = d.P(-back); x0, x1, y0 = BODY[d.name]; box = (XX >= fx + x0) & (XX <= fx + x1) & (YY >= fy + y0) & (YY <= fy + 2)
    for L in (st.trail, st.front):
        m = box & (L.a[..., 3] > 0)
        if m.any(): b = st.back.a; k = m & (b[..., 3] == 0); b[k] = L.a[k]; L.a[m] = 0
    return st


@lru_cache(None)
def _reach(dn): m = lies3(Dir(dn), float(NI)) > .16; ys, xs = np.nonzero(m); d = Dir(dn); u, v = d.inv(xs.astype(float), ys.astype(float) - PU); return [round(float(q)) for q in (np.percentile(u, 2), np.percentile(u, 98), np.percentile(np.abs(v), 98))]


def meta(anim, d, phase):
    if anim == 'area': return area_eew_meta(d, phase)
    ev = {'launch': [(0, 'anticipation'), (5, 'release')], 'roll_start': [(0, 'first_contact')], 'roll': [(0, 'ground_hit'), (8, 'ground_hit')], 'hit': [(0, 'damage_pulse')], 'impact': [(0, 'impact'), (12, 'mud_at_rest')], 'puddle': [], 'puddle_end': [(NE_ - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'launch': 'roll_start', 'roll_start': 'roll', 'roll': 'impact', 'hit': None, 'impact': 'puddle', 'puddle': 'puddle_end', 'puddle_end': None}[phase], 'depth': {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'debris')}}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(AHEAD, 1), handover_ms=OVER, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 260 ms; at 450 ms it is 39.9 px ahead and the boulder hits the ground: hide launch, show roll_start there')
    if phase.startswith('roll'): m.update(collision={'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 26}, rolling_radius_px=round(R, 2), speed_px_per_s=SPEED, range_px=160, px_per_frame=STEP, px_per_full_turn=PER, track_px=LEN, height_px_per_frame=[round(hop(f - RUN if phase == 'roll_start' else f), 1) for f in range(PH[phase][0])], note='it rolls on through enemies (and knocks them away): play the part hit at each of them. Track, squirts and drops lie still on the ground: move the layers ground, trail and front only when the frame changes (10.5 px every 50 ms), boulder and shadow on every tick. The game\'s own mud patches (every 27 px) may lie under the track', range_note='after roll_start and 3 frames of roll it is 155.4 px in front of her and shows the pose in which the part impact begins')
    if phase in ('impact', 'puddle', 'puddle_end'): a, b, c = _reach(d.name); m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'center': 'impact_center', 'from_px': a, 'to_px': b, 'half_width_px': c}, slabs_rest_px=[[round(3 + v * ((vz + math.sqrt(vz * vz + 32)) / 2) * math.cos(g), 1), round(3 + v * ((vz + math.sqrt(vz * vz + 32)) / 2) * math.sin(g), 1)] for g, v, vz, *_ in BITS3])
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54}, note='the game\'s blast of 54 px starts with frame 0; the old track behind it shrinks away in this part')
    if phase == 'hit': m.update(origin='impact_center', depth={'back': 'y_sorted', 'front': 'y_sorted'}, note='one enemy that the boulder rolls over (it knocks it back); it does not stop the boulder. The splash stays where the enemy was')
    return m


def timeline(anim, d):
    if anim == 'area': return area_eew_timeline(d)
    at = lambda u: (d.dx * u, d.dy * u); t1 = OVER + RUN * 50; t2 = t1 + END * 50; e = at(AHEAD + (RUN + END) * STEP); h = 96.; th = OVER + round((h - AHEAD) / SPEED * 1000); t3 = t2 + NI * 50 + NP * 80
    return {'len': t3 + NE_ * 60 + 200, 'moments': [50, 150, 250, 400, 500, 700, 900, 1100, 1400, 2400], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (950, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'roll_start', 'at': OVER, 'until': t1, 'pos': at(AHEAD), 'vel': SPEED}, {'part': 'roll', 'at': t1, 'until': t2, 'pos': at(AHEAD + RUN * STEP), 'vel': SPEED}, {'part': 'hit', 'at': th, 'pos': at(h)},
                      {'part': 'impact', 'at': t2, 'pos': e}, {'part': 'puddle', 'at': t2 + NI * 50, 'until': t3, 'pos': e}, {'part': 'puddle_end', 'at': t3, 'pos': e}]}


# ================================================================================================ AREA (tier 3): slate chips and strings of mud run into the hand she raises; on her down stroke they slam into the ground beside her
# and a crown of thick dark mud erupts round her and rolls outward in the game's four surges (radius 26 - 104): tall behind her, low in front of her; thin jets tear drops off its crest, the slate core
# breaks and its slabs fly out and stick in the mud. Behind the crown a wide, flat, glossy field stays (the game's mud) and soaks away.
AREA_EEW_NB, AREA_EEW_NP, AREA_EEW_NEND = 24, 24, 12
AREA_EEW_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'burst': (AREA_EEW_NB, [50, 50, 50, 72] + [50] * (AREA_EEW_NB - 4), False), 'puddle': (AREA_EEW_NP, 80, True, 'any'), 'end': (AREA_EEW_NEND, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_EEW_PH, 'kind': 'ground_ring', 'body': 'cast_hold'}
VIEW['area'] = ((320, 236), lambda dn: (160, 150))
AREA_EEW_BEATS = (0.0, 2.76, 5.76, 8.76)                                    # the game's four surges (210, 360, 510, 660 ms; radius 26, 52, 78, 104) in frames after the hit (burst frame 4 = 222 ms)
#        angle (deg), surge, size, seed, how far out it flies: slabs of the broken slate core
AREA_EEW_SLABS = ((-30, 0, 6.5, 31, 22), (-140, 0, 5.5, 32, 24), (70, 1, 7.0, 33, 18), (165, 1, 6.0, 34, 22), (-100, 1, 6.5, 35, 20), (15, 2, 7.5, 36, 16), (115, 2, 6.0, 37, 18), (-65, 2, 5.5, 38, 20),
                  (-165, 3, 6.0, 39, 8), (40, 3, 5.0, 40, 8), (-120, 2, 6.0, 41, 14), (150, 3, 5.5, 42, 8), (-45, 3, 6.5, 43, 8))
AREA_EEW_BUBS = tuple((FX + math.cos(math.radians(a)) * r, FY + math.sin(math.radians(a)) * r * K, s, t0, n) for a, r, s, t0, n in ((40, 70, 4.0, 1.0, 11), (150, 62, 3.6, 9.0, 10), (-60, 82, 3.4, 16.5, 12),
                                                                                                                                   (95, 88, 4.2, 5.0, 10), (-140, 74, 3.6, 12.5, 9)))


def area_eew_kit():
    import E as _E
    return _E


def area_eew_R(t):
    """the crown's radius t frames after the hit: it jumps out on every surge (26, 52, 78, 104) and slows between"""
    return float(np.interp(t, (0, .9, 2.76, 3.7, 5.76, 6.7, 8.76, 10, 13), (26, 40, 52, 66, 78, 92, 100, 104, 105)))


@lru_cache(None)
def _area_eew_noise(): return EW._gn(41, 10, 2), EW._gn(42, 5, 1)


@lru_cache(None)
def _area_eew_swell(): return EW._gn(43, 14, 1)


def _area_eew_heaps():
    """the heaps every surge throws up round the ring: surge, angle (deg), length along the ring, height, half width across it"""
    q = np.random.default_rng(57); out = []
    for b, n in enumerate((5, 7, 9, 11)):
        o = q.uniform(0, 360)
        for j in range(n): out.append((b, o + (j + q.uniform(-.2, .2)) * 360 / n, q.uniform(16, 28) * (1 + .12 * b), q.uniform(.7, 1.0) * (7 + 2.0 * b), 10 + 1.3 * b))
    return tuple(out)


AREA_EEW_HEAPS = _area_eew_heaps()
AREA_EEW_SATS = tuple((a, r, s, t0) for a, r, s, t0 in ((-160, 116, 5.5, 10.2), (-115, 113, 4.0, 10.8), (-62, 118, 6.0, 10.4), (-18, 115, 4.5, 11.2), (24, 117, 5.0, 10.6), (70, 112, 4.0, 11.4),
                                                    (118, 116, 6.5, 10.3), (162, 114, 4.5, 11.0)))      # globs that come down beyond the edge after the last surge (angle, radius, size, frame)


def area_eew_field(d, t):
    """the mud t frames after the hit: the flat field lying behind the wave (M), and the surge standing up on its front (up, px): a low broken wave with rounded heaps
    riding on it, new heaps on every surge while the old ones slump; thick where the ball came down. The field has no holes, only a few notches at its edge"""
    rho, th, room, feet = EW._area_ew_grid(); tr = np.radians(th); hole, lump = _area_eew_noise(); a0 = area_eew_kit().AREA_HIT[d.name] if d is not None else 0
    near = np.exp(-(np.abs((th - a0 + 180) % 360 - 180) / 90) ** 2); Rt = area_eew_R(t)
    Rc = Rt * (1 + .07 * np.sin(3 * tr + 1) + .05 * np.sin(5 * tr + 2) + .04 * np.sin(8 * tr + .5) + .025 * np.sin(13 * tr) + .06 * lump)
    Rin = 28 + 2 * np.sin(5 * tr + 1) + 2 * lump
    M = 3 * np.clip((rho - Rin) / 5, 0, 1) * np.clip((Rc + 1 - rho) / 5, 0, 1) ** .7 * (1 + .25 * lump)
    M = np.where((hole > .74) & (rho > Rc - 12 - 8 * clamp((t - 9) / 4)), 0, M)
    X, Y = rho * np.cos(tr), rho * np.sin(tr)
    for a, r, s, t0 in AREA_EEW_SATS:
        if t > t0: e = min(1, (t - t0) / 1.5); cx, cy = r * math.cos(math.radians(a)), r * math.sin(math.radians(a)); M = np.maximum(M, 2.2 * np.clip(1 - ((X - cx) ** 2 + (Y - cy) ** 2) / (s * (.5 + .5 * e)) ** 2, 0, 1))
    hk = float(np.interp(t, (0, .5, 9, 11, 12.5), (1.5, 3, 3, 1.5, 0))); crest = np.clip(.8 + .35 * np.sin(3 * tr + 2) + .25 * np.sin(5 * tr + 4) + .2 * lump, .2, None)
    up = hk * crest * np.exp(-((rho - Rc + 3) / (4.5 + .3 * min(t, 10))) ** 2); rc = np.maximum(Rc - 6, 34)
    for b, a, L, h, wr in AREA_EEW_HEAPS:
        k = t - AREA_EEW_BEATS[b]
        if k < -.2 or k > 4.6: continue
        env = max(k + .2, 0) / 1.3 * math.exp(1 - max(k + .2, 0) / 1.3) * clamp((4.6 - k) / 1.6)
        if env < .03: continue
        dth = np.radians((th - a + 180) % 360 - 180); e = (dth * rc / L) ** 2 + ((rho - rc) / wr) ** 2; up = np.maximum(up, h * env * (1 + .35 * near) * np.clip(1 - e, 0, 1))
    for b in AREA_EEW_ERUPT:                                                    # the wall the tongues tear out of: tall behind and to the sides, low in front; it slumps outward
        k = t - AREA_EEW_BEATS[b]
        if -.2 < k < 6.4:
            sl = clamp((k - 2.6) / 3.2); rw = area_eew_R(AREA_EEW_BEATS[b] + .5) - 4 + 8 * sl; ww = 4.5 + 3 * sl
            up = np.maximum(up, area_eew_wallh(b, k, np.sin(tr)) * (.9 + .2 * np.clip(crest, 0, 1)) * np.exp(-((rho - rw) / ww) ** 2))
    for G in area_eew_globs():                                                  # where the heavy globs came down: a splat
        if t > G[7]: e_ = t - G[7]; cx, cy = G[2] + G[8] * (G[7] - G[1]) * math.cos(G[5]), G[3] + G[8] * (G[7] - G[1]) * math.sin(G[5]); rr = G[6] * 1.5 * min(1, .6 + e_ / 2); M = np.maximum(M, 2.4 * np.clip(1 - ((X - cx) ** 2 + (Y - cy) ** 2) / rr ** 2, 0, 1))
    spread = np.clip((40 + 180 * min(t / 1.5, 1) - np.abs((th - a0 + 180) % 360 - 180)) / 30, 0, 1)                # it bursts out where the ball came down and runs round her in a frame and a half
    up = np.minimum(up * spread, room); up = np.where(feet | (rho < 24), 0, up).astype(np.float32); M = M * spread
    M = np.where(feet | (rho < 22), 0, M).astype(np.float32)
    return M, (up if up.max() > .5 else None)


def area_eew_lie(M, calm, hi):
    """flat(): the field, its edge run out to nothing (no raised wall, no lit lower lip)"""
    z, on = flat(M, calm, hi)
    if not on.any(): return z, on
    dd = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); return (z * np.clip((dd - .5) / 6, 0, 1) ** .9).astype(np.float32), on


@lru_cache(None)
def _area_eew_blobs():
    """broad smooth lumps for the field (about -2..2): swells and hollows 20-30 px across, no fine mottling"""
    r = np.random.default_rng(77); b = cv2.GaussianBlur(r.standard_normal((GH, W)).astype(np.float32), (0, 0), 9); b = b - b.mean(); return (b / (b.std() + 1e-6)).astype(np.float32)


AREA_EEW_POOL = P_('#1c1016', '#2f4560', '#46698c', '#6d93b3', '#fbfdff')                 # the pools: dark wet edge, deep sky, sky, light sky, white glint


def area_eew_tones(A, z, lie, pal, pools, ripple=None):
    """the lying field in broad smooth tones: dark wet hollows, the body, lighter swells; a few broad cream streaks along the lit flank of the biggest swells; sky water in 3-5 of the deepest hollows"""
    if lie.sum() < 30: return
    Sb = _area_eew_blobs(); zs = np.round(z).astype(int); rows = np.clip(np.arange(GH)[:, None] - zs, 0, GH - 1); body = A.a[..., 3] > 0
    def scr(m): out = np.zeros((GH, W), bool); ys, xs = np.nonzero(m); out[rows[ys, xs], xs] = True; return out[PU:PU + H] & body
    def big(m, n, least):
        c, lab, stt, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8); ks = [i for i in np.argsort(-stt[:, 4]) if i and stt[i, 4] >= least][:n]; return np.isin(lab, ks) if ks else np.zeros_like(m)
    base = scr(lie); base = cv2.morphologyEx(base.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0; base &= body
    A.put(base, pal[3]); A.put(scr(lie & (Sb < -.55)), pal[2]); A.put(scr(lie & (Sb > .55)), pal[4])
    R = lie & (Sb > 1.0); band = R & ~np.roll(np.roll(R, 2, 0), 1, 1); band = big(band, 6, 7)
    if band.any(): bs = scr(band); A.put(bs, pal[5]); A.put(bs & ~np.roll(bs, 1, 0), pal[6])
    if pools <= .05: return
    dd = cv2.distanceTransform(lie.astype(np.uint8), cv2.DIST_L2, 3)
    for th in (-1.15, -.95, -.75):
        P_ = big(lie & (Sb < th) & (dd > 7), 5, 12)
        if cv2.connectedComponents(P_.astype(np.uint8))[0] - 1 >= 3: break
    if not P_.any(): return
    P_ = cv2.morphologyEx(P_.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0; sm = scr(P_)
    if sm.sum() < 6: return
    ring = (cv2.dilate(sm.astype(np.uint8), CROSS) > 0) & ~sm & body; top = sm & ~np.roll(sm, 1, 0); top2 = sm & ~np.roll(sm, 2, 0) & ~top; bot = sm & ~np.roll(sm, -1, 0)
    A.alpha = pools; A.put(ring, AREA_EEW_POOL[0]); A.put(sm, AREA_EEW_POOL[2]); A.put(top, AREA_EEW_POOL[0]); A.put(top2, AREA_EEW_POOL[1]); A.put(bot & ~top & ~top2, AREA_EEW_POOL[3])
    n_, lab, stt, cen = cv2.connectedComponentsWithStats(sm.astype(np.uint8), 8)
    for i in range(1, n_):
        x0, y0, w_, h_ = stt[i, :4]
        if stt[i, 4] < 6: continue
        gx0 = int(x0 + max(1, w_ * .22)); gy0 = int(y0 + min(2, h_ - 1)); L = max(2, min(4, w_ // 3))                       # one short white glint line up left on the water
        for j in range(L):
            if 0 <= gy0 < H and 0 <= gx0 + j < W and lab[gy0, gx0 + j] == i: A.a[gy0, gx0 + j] = (*AREA_EEW_POOL[4], int(255 * pools))
        if ripple is not None:                                                                                              # a faint ring runs out over it once per loop
            e = ripple % 1.0; cx, cy = cen[i]; rr = .5 + e * max(w_, h_ * 1.6) * .45; dd_ = np.hypot(XX - cx, (YY - cy) / .62)
            rg = (lab == i) & (np.abs(dd_ - rr) < .6) & ~top & ~top2; A.alpha = .45 * pools * math.sin(math.pi * e); A.put(rg, AREA_EEW_POOL[3]); A.alpha = pools
    A.alpha = 1.0


def area_eew_paint(st, M, up, calm, pal=FIELD, f=None, wet=1.0, ring=1.0, gloss=.962, cream=.72):
    """the field (broad smooth wet tones, a thin dark wet rim, sky water in the hollows, a dark wet ring in the ground round it) with the crown raised out of it; painted once, then cut:
    what stands up goes to back / front, the rest lies on residue"""
    from WWW import shift
    E = area_eew_kit(); z, on = area_eew_lie(M, 1.0, 2.0); dd = np.zeros(on.shape, np.float32)
    if on.any(): dd = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 3); z = np.where(on, np.clip(dd / 5, 0, 1) ** .6 * np.maximum(1.3 + .45 * _area_eew_blobs(), .2), 0).astype(np.float32)
    z0 = z
    if f is not None: z = EW.swellups(z, on, f, AREA_EEW_BUBS)
    lie = on & (np.abs(z - z0) < .25) & (dd > 1.2)
    if up is not None: lie &= up < .3; on = on | (up > .4); z = z + up
    if not on.any(): return
    Rl = Relief(z, on, pal, bump=1.45, lv=(.34, .60, .84, .95), gloss=gloss, cream=cream)
    if not Rl.ok: return
    A = Lay(); Rl.paint(A); area_eew_tones(A, z, lie, pal, calm * wet if calm > .4 else 0.0, None if f is None else f / AREA_EEW_NP)
    mud = A.a[..., 3] > 0; low = mud & ~shift(mud, 0, -1); A.put(low, LOAM[1]); A.put(mud & ~shift(mud, 0, 1) & ~low, LOAM[2])
    h, w = Rl.img.shape[:2]; Rl.img = A.a[Rl.r:Rl.r + h, Rl.c:Rl.c + w, :3].copy()
    o = on[PU:PU + H].astype(np.uint8); r1 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0) & ~on[PU:PU + H]; r2 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 7))) > 0) & ~on[PU:PU + H] & ~r1
    G = st.ground; ft = E.area_feetzone(); G.alpha = .30 * ring; G.put(r2 & ~ft, LOAM[1]); G.alpha = .55 * ring; G.put(r1 & ~ft, LOAM[1]); G.alpha = 1.0
    b0, f0 = st.back.a[..., 3] > 0, st.front.a[..., 3] > 0; Rl.paint(st.residue)
    a_ = st.residue.a[..., 3]; m_ = a_ > 0
    if m_.any(): dd = cv2.distanceTransform(m_.astype(np.uint8), cv2.DIST_L2, 3); st.residue.a[..., 3] = np.where(m_, a_ * (.80 + .20 * np.clip((dd - 1) / 3, 0, 1)), 0).astype(np.uint8)      # its thin edge is see-through, like the forward field
    if up is not None:
        tall = np.maximum(up - 2.0, 0); Rl.paint(st.back, y1=FY, tall=tall); Rl.paint(st.front, y0=FY, tall=tall); nb, nf = (st.back.a[..., 3] > 0) & ~b0, (st.front.a[..., 3] > 0) & ~f0; st.residue.a[nb | nf] = 0
        if pal is not FIELD:                                                     # the wet crest catches the light along its top: broken cream glints, like the forward boulder
            gate = np.sin(XX * .45 + np.sin(XX * .13) * 3) > .15
            for L, n in ((st.back, nb), (st.front, nf)):
                top = n & ~np.roll(n, 1, 0) & gate; L.put(np.roll(top, 1, 0) & n, WETL[5]); L.put(top, WETL[6])


@lru_cache(None)
def _area_eew_drops(b):
    """the globs and drops the crest throws on surge b, like the forward impact's: (angle, speed out, speed up, size) - only those whose whole flight stays clear of her"""
    E = area_eew_kit(); Z = E.area_zone(); q = np.random.default_rng(70 + b); out = []; r0 = area_eew_R(AREA_EEW_BEATS[b] + .4); want = (2, 5, 7, 8)[b]; small = (0, 2, 3, 3)[b]
    for i in range(60):
        big = len([o for o in out if o[3] > 2]) < want; a = q.uniform(-180, 180); v, vz = q.uniform(3.0, 4.6), q.uniform(4.2, 6.2); s = q.uniform(2.4, 4.0) if big else q.uniform(1.0, 1.6); ok = True
        if not big and len(out) >= want + small: break
        for k in np.arange(0, 6, .3):
            z = 10 + vz * k - 1.5 * k * k
            if z < 0: break
            x, y = E.area_gpt(a, r0 + v * k, z); m = int(s) + 4
            if Z[max(0, int(y) - m):int(y) + m + 1, max(0, int(x) - m):int(x) + m + 1].any(): ok = False; break
        if ok: out.append((a, v, vz, s))
    return tuple(out)


def area_eew_spray(st, d, t):
    """the globs and drops thrown off the crest on every surge: stretched along their flight, gone when they fall back into the mud (back / front of her by their ground point)"""
    E = area_eew_kit(); Ib, If = Mud(), Mud()
    for b, t0 in enumerate(AREA_EEW_BEATS):
        r0 = area_eew_R(t0 + .4)
        for a, v, vz, s in _area_eew_drops(b):
            k = t - t0 - .4; z = 10 + vz * k - 1.5 * k * k
            if k <= 0 or z <= 2.5: continue
            x, y = E.area_gpt(a, r0 + v * k, z); x2, y2 = E.area_gpt(a, r0 + v * (k + .5), z + (vz - 3 * k) * .5); g = E.area_gpt(a, r0 + v * k)[1]
            (Ib if g < FY else If).drop(x, y, x2 - x, y2 - y, s, 1.0 + 1.2 * s + .4 * abs(vz - 3 * k))
    Ib.paint(st.back, 'loam'); If.paint(st.front, 'loam')


@lru_cache(None)
def area_eew_slabs_fit():
    """the slabs whose whole flight stays clear of her"""
    E = area_eew_kit(); Z = E.area_zone(); out = []
    for S in AREA_EEW_SLABS:
        ok = True
        for k in np.arange(0, 8, .3):
            x, y, z, landed = area_eew_slabpos(S, k)
            if landed: break
            m = int(S[2]) + 3; yy = int(y - z - S[2] * .3)
            if Z[max(0, yy - m):yy + m + 1, max(0, int(x) - m):int(x) + m + 1].any(): ok = False; break
        if ok: out.append(S)
    return tuple(out)


def area_eew_slabpos(S, k):
    a, b, s, sd, dist = S; g = 2.0; z0 = 10 if b < 2 else 26; vz = 6.5 if b < 2 else 4.5; tl = (vz + math.sqrt(vz * vz + 2 * g * z0)) / g; q = min(max(k, 0), tl); z = z0 + vz * q - g / 2 * q * q; r = area_eew_R(AREA_EEW_BEATS[b] + .4) + dist * q / tl
    x, y = area_eew_kit().area_gpt(a, r); return x, y, z, k >= tl


def area_eew_slabs(st, t, sink=0.0, cold=False):
    """the slate core breaks: its slabs fly out of the crest, drop into the mud and stay half sunk in it"""
    for S in area_eew_slabs_fit():
        a, b, s, sd, dist = S; k = 99 if cold else t - AREA_EEW_BEATS[b] - .4
        if k < 0: continue
        x, y, z, landed = area_eew_slabpos(S, k); w = min(k, 4) / 4; M = rotm(sd + w * 2.5, w * 1.6, w * .7)
        if not landed: slab(st.at(y), x, y - z - s * .3, s, M, sd, cover=.34); st.shade(x + 1, y + 1, s, s * .5, .30)
        else: sunk(st.debris, x, y, s, M, sd, .15 + .3 * max(0, 1 - (k - 3) / 2) - sink * 1.2)


# ------------------------------------------------------------------------------------------------ the eruption on the 3rd and 4th surge: a wall of mud bursts up all round her (tall behind and to the sides,
# low in front), its top tears into thick curved tongues that sag under their weight and end in blobs; half of them shed a heavy glob that splats down; then it all slumps outward into the field
AREA_EEW_ERUPT = (2, 3)
EW.PALS['area_eew_deep'] = np.array([LOAM[0], LOAM[0], LOAM[1], LOAM[2], LOAM[3], LOAM[4], LOAM[6]] + SLATE, np.uint8)      # the tongues: dark wet mud, its light side only at the top


def area_eew_wallh(b, k, sa):
    """height of the wall of surge b, k frames after it, at an angle whose sine is sa: it shoots up, stands, then slumps (tall behind and to the sides, low in front)"""
    sl = clamp((k - 2.6) / 3.2); aw = 1 - .75 * np.clip((sa - .15) / .6, 0, 1)
    return (32 if b == 3 else 26) * (1 - (1 - clamp(k / .9)) ** 2) * (1 - sl) * aw * (k > -.2) * (k < 6.4)


# surge, angle on the ground (deg), width at the foot (px), height over the wall (px), delay (frames), lean out at the foot (rad), how far its top folds over outward (rad), seed.
# Broad curtains with gaps between them: tallest behind on the left and on the right, low in front
AREA_EEW_CURTAINS = ((2, -142, 34, 30, .00, .10, 1.3, 1), (2, -96, 22, 17, .30, .04, .5, 2), (2, -48, 30, 24, .15, .12, 1.0, 3), (2, 4, 36, 28, .25, .10, 1.9, 4), (2, 74, 22, 7, .40, .22, .6, 5), (2, 158, 28, 15, .20, .10, 1.5, 6),
                     (3, -166, 28, 22, .10, .08, 1.1, 11), (3, -124, 40, 34, .00, .06, 2.0, 12), (3, -80, 24, 19, .35, .10, .6, 13), (3, -34, 32, 25, .20, .14, 1.6, 14), (3, 10, 38, 30, .10, .08, 2.1, 15), (3, 60, 26, 8, .30, .22, .7, 16),
                     (3, 126, 22, 7, .25, .20, .9, 17))
AREA_EEW_CAM = np.array([0, .785, .62]); AREA_EEW_LT = np.array([-.55, -.45, .70]) / np.linalg.norm([-.55, -.45, .70])
AREA_EEW_HALF = (AREA_EEW_LT + AREA_EEW_CAM) / np.linalg.norm(AREA_EEW_LT + AREA_EEW_CAM)


@lru_cache(None)
def _area_eew_cshape(sd, nu=15):
    """a curtain's own ragged top (height across it, 0..1), the two places where it tears, and the holes it gets near its thin top"""
    r = np.random.default_rng(300 + sd); u = np.linspace(-1, 1, nu)
    top = (1 - .34 * u ** 2 + .14 * u * r.uniform(-1, 1)) * (1 + .16 * np.sin(u * r.uniform(2.5, 4.5) + r.uniform(0, 6)) + .10 * np.sin(u * r.uniform(7, 10) + r.uniform(0, 6)))
    return top.astype(np.float32), tuple(r.uniform(-.75, .75, 2)), r.random((nu, 16))


def area_eew_curtain(C, t, scale=1.0, nu=15, nv=12):
    """curtain C at the time t: a sheet of mud that shoots up out of the wall, fans out as it rises, tears at its thin top, folds over outward and slumps into the field.
    -> (screen points (nu, nv, 2), world points (nu, nv, 3), quads kept (nu-1, nv-1), ground y of its foot, frames since it rose) or None"""
    b, a, W0, H_, dl, lean, fold, sd = C; kb = t - AREA_EEW_BEATS[b]; k = kb - dl
    if k < 0 or k > 6.0: return None
    g = 1 - (1 - clamp(k / 1.0)) ** 2; sl = clamp((k - 2.4) / 3.0); h = 1.3 * H_ * scale * g * (1 + .12 * math.sin(math.pi * clamp(k / 2.2))) * (1 - sl) ** 1.4
    if h < 2.5: return None
    top, notch, hole = _area_eew_cshape(sd, nu); tear = clamp((k - .9) / 1.4)
    u = np.linspace(-1, 1, nu, dtype=np.float32); v = np.linspace(0, 1, nv, dtype=np.float32)
    L = h * top * (1 - .45 * tear * sum(np.exp(-((u - c) / .16) ** 2) for c in notch))
    fo = fold * clamp((k - 1.5) / 2.2) ** 1.2 + .5 * sl; ph = lean + .45 * sl + fo * v ** 1.6; ds = 1 / (nv - 1)
    o_ = np.concatenate([[0], np.cumsum(np.sin(ph[:-1]) * ds)]); z_ = np.concatenate([[0], np.cumsum(np.cos(ph[:-1]) * ds)])
    rb = area_eew_R(AREA_EEW_BEATS[b] + .5) - 4 + 8 * clamp((kb - 2.6) / 3.2); zw = float(area_eew_wallh(b, kb, math.sin(math.radians(a)))) * .8
    hw = W0 / 2 * scale ** .5 * (1 + .9 * v) * (1 + .25 * sl); U, V = np.meshgrid(u, v, indexing='ij'); Lc = L[:, None]
    R = rb + Lc * o_[None] + .55 * hw[None] * U ** 2 * V ** .8; A = math.radians(a) + U * hw[None] / rb; Zs = zw + Lc * z_[None]
    Pw = np.stack([R * np.cos(A), R * np.sin(A), Zs / .785], -1); S = np.stack([FX + Pw[..., 0], FY + Pw[..., 1] * K - Zs], -1)
    vq = (v[1:] + v[:-1]) / 2; keep = ~((vq[None] > .70) & (hole[:nu - 1, :nv - 1] < .32 * tear))
    return S, Pw, keep, FY + rb * math.sin(math.radians(a)) * K, k, (ph[1:] + ph[:-1]) / 2 > 1.35


@lru_cache(None)
def _area_eew_rag(): r = np.random.default_rng(88); b = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 1.6); return (b / (b.std() + 1e-6)).astype(np.float32)


def area_eew_curtain_paint(lay, P, pal):
    """one curtain as thick wet mud: its sheet, then the part that has folded over outward on top of it, each a rounded slab of mud with a ragged edge, lit from the upper left (EW's Relief), with its own outline"""
    S, Pw, keep, gy, k, over = P; nu, nv = S.shape[:2]; dep = Pw @ np.array([0, .785, .62]); parts = [np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)]; Q = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            if keep[i, j]: Q.append(((dep[i, j] + dep[i + 1, j + 1]) / 2, int(over[j]), np.array([S[i, j], S[i + 1, j], S[i + 1, j + 1], S[i, j + 1]])))
    for _, o, q in sorted(Q, key=lambda e: e[0]): cv2.fillPoly(parts[o], [np.round(q * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    rag = _area_eew_rag(); blobs = _area_eew_blobs()[PU:PU + H]
    for o, m in enumerate(parts):
        if m.sum() < 12: continue
        m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2) + .16 * rag) > .5
        if m.sum() < 12: continue
        dd = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); z = (np.clip(dd / 3.0, 0, 1) ** .7 * 2.8 + 1.1 * np.clip(dd / 3, 0, 1) * np.sin(blobs * 2.2 + o)).astype(np.float32)
        on_g = np.zeros((GH, W), bool); z_g = np.zeros((GH, W), np.float32); on_g[PU:PU + H] = m; z_g[PU:PU + H] = np.where(m, z, 0)
        Rl = Relief(z_g, on_g, pal, bump=1.45, lv=(.30, .56, .82, .94), gloss=.955, cream=.78)
        if not Rl.ok: continue
        tmp = Lay(); Rl.paint(tmp); n = tmp.on(); lay.a[n] = tmp.a[n]


@lru_cache(None)
def area_eew_curtains_fit():
    """how big every curtain may be (1 = as drawn, 0 = left out) so that it stays clear of her (silhouette + 6 px) and inside the picture all its life"""
    Z = area_eew_kit().area_zone(); out = []
    for C in AREA_EEW_CURTAINS:
        sc = 1.0
        while sc >= .4:
            bad = False
            for tt in np.arange(0, 6.0, .4):
                P = area_eew_curtain(C, AREA_EEW_BEATS[C[0]] + C[4] + tt, sc)
                if P is None: continue
                for x, y in P[0].reshape(-1, 2):
                    if y < 4 or Z[max(0, int(y) - 2):max(0, int(y) + 3), max(0, int(x) - 2):max(0, int(x) + 3)].any(): bad = True; break
                if bad: break
            if not bad: break
            sc -= .1
        out.append(round(sc, 2) if sc >= .4 else 0.0)
    return tuple(out)


@lru_cache(None)
def area_eew_globs():
    """the heavy globs torn off the curtains' tops: (curtain, frame it tears off, ground x, y, height, direction, size, frame it lands, speed, up speed) - only those whose flight stays clear of her"""
    Z = area_eew_kit().area_zone(); out = []
    for i, (C, sc) in enumerate(zip(AREA_EEW_CURTAINS, area_eew_curtains_fit())):
        if not sc: continue
        r = np.random.default_rng(500 + C[7])
        for j in range(2 + int(C[2] > 30) + int(C[3] > 24)):
            t0 = AREA_EEW_BEATS[C[0]] + C[4] + r.uniform(1.4, 2.3); P = area_eew_curtain(C, t0, sc); iu = int(r.integers(1, 14)); ap_ = r.uniform(-.3, .3); sp = r.uniform(1.8, 3.0); vz = r.uniform(.8, 2.0); s_ = r.uniform(2.4, 3.8)
            if P is None: continue
            u0, v0, z0 = float(P[1][iu, -1, 0]), float(P[1][iu, -1, 1]), float(P[1][iu, -1, 2]) * .785; ap = math.atan2(v0, u0) + ap_; e = 0.0; ok = True
            while True:
                z = z0 + vz * e - 1.5 * e * e
                if z <= 0: break
                x, y = FX + u0 + sp * e * math.cos(ap), FY + (v0 + sp * e * math.sin(ap)) * K - z; m = int(s_) + 3
                if y < 2 or Z[max(0, int(y) - m):max(0, int(y) + m + 1), max(0, int(x) - m):max(0, int(x) + m + 1)].any(): ok = False; break
                e += .2
            if ok: out.append((i, t0, u0, v0, z0, ap, s_, t0 + e, sp, vz))
    return tuple(out)


def area_eew_glob_at(G, t):
    """screen point, velocity and size of glob G at the time t, and the ground y under it; None when it is not in the air"""
    i, t0, u0, v0, z0, ap, s_, tl, sp, vz = G; e = t - t0
    if e <= 0 or t >= tl: return None
    z = z0 + vz * e - 1.5 * e * e; u, v = u0 + sp * e * math.cos(ap), v0 + sp * e * math.sin(ap)
    return FX + u, FY + v * K - z, sp * math.cos(ap), sp * math.sin(ap) * K - (vz - 3 * e), s_, FY + v * K


def area_eew_erupt(st, t):
    """the curtains of the eruption, back to front, each with its own outline, and the globs they tear off"""
    items = []
    for C, sc in zip(AREA_EEW_CURTAINS, area_eew_curtains_fit()):
        if not sc: continue
        P = area_eew_curtain(C, t, sc)
        if P is not None: items.append((P[3], 0, P))
    for G in area_eew_globs():
        q = area_eew_glob_at(G, t)
        if q is not None: items.append((q[5], 1, q))
    for lay, back in ((st.back, True), (st.front, False)):
        S = sorted([it for it in items if (it[0] < FY) == back], key=lambda it: it[0]); I = Mud()
        for gy, kind, P in S:
            if kind == 0: area_eew_curtain_paint(lay, P, WETL if P[4] < .9 else LOAM)
        for gy, kind, P in S:
            if kind == 1: x, y, vx, vy, s_, _ = P; I.drop(x, y, vx, vy, s_, 1.0 + .8 * s_ + .3 * abs(vy))
        I.paint(lay, 'loam')


def area_eew_draw(d, phase, f):
    E = area_eew_kit()
    if phase == 'cast': return E.area_cast(d, f, cols=(LOAM[1], LOAM[2], LOAM[3], LOAM[4], LOAM[5]), chips=SLATE, w=7.5, e=E.area_gpt(E.AREA_HIT[d.name], 30))
    st = Stage(); st.mark('caster_feet', FX, FY); ft = E.area_feetzone(); TP = AREA_EEW_NB - 4.0
    if phase == 'burst':
        st.mark('release_point', *E.area_gpt(E.AREA_HIT[d.name], 30))
        if f < 4: return st
        t = f - 4.0; M, up = area_eew_field(d, t); pal = WETL if t < 1 else LOAM if t < 10 else FIELD; g = float(np.interp(t, (0, 9, 13), (.960, .960, .955))); c = float(np.interp(t, (0, 9, 13), (.80, .80, .72)))
        area_eew_paint(st, M, up, clamp((t - 6) / 8), pal=pal, ring=clamp(t / 2), gloss=g, cream=c); area_eew_erupt(st, t); area_eew_spray(st, d, t); area_eew_slabs(st, t); Z = E.area_zone()
        for L in (st.back, st.front, st.debris): L.a[Z] = 0                    # the last stray pixel of a drop never touches her
        st.residue.a[ft] = 0; st.ground.a[ft] = 0; return st
    if phase == 'puddle': area_eew_paint(st, area_eew_field(None, TP)[0], None, 1.0, f=f % AREA_EEW_NP); area_eew_slabs(st, 99, cold=True); st.residue.a[ft] = 0; return st
    k = (f + 1) / AREA_EEW_NEND; area_eew_paint(st, area_eew_field(None, TP)[0] * (1 - .8 * k ** 1.3), None, 1.0, wet=1 - k, ring=1 - k); area_eew_slabs(st, 99, sink=clamp(k * 1.15), cold=True)
    if k > .5:
        for L in (st.residue, st.ground): L.a[..., 3] = (L.a[..., 3] * max(0, (1 - k) / .5)).astype(np.uint8)
    st.residue.a[ft] = 0; return st


def area_eew_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': 104, 'radius_y_px': round(104 * K)}
    ev = {'cast': [(1, 'anticipation'), (4, 'release')], 'burst': [(4, 'impact'), (4, 'first_contact'), (4, 'damage_pulse'), (6, 'damage_pulse'), (9, 'damage_pulse'), (12, 'damage_pulse'), (10, 'eruption'), (12, 'full_reach'), (13, 'eruption'),
          (AREA_EEW_NB - 1, 'mud_field_settled')], 'puddle': [], 'end': [(AREA_EEW_NEND - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'puddle', 'puddle': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval}
    if phase in ('cast', 'burst'): m.update(kiana_animation='cast_area', start_together_with=['burst' if phase == 'cast' else 'cast'], note='cast and burst share one clock with her area animation: frame 4 (222 ms) is the frame in which her arm comes down and the mud hits the ground; the game\'s area delay of 0.21 s meets it. The crown then rolls out in the game\'s four surges (radius 26, 52, 78, 104 at 210, 360, 510, 660 ms = burst frames 4, 6.8, 9.8, 12.8)')
    if phase != 'cast': m.update(damage_radius_px=104, stage_radius_px=[26, 52, 78, 104], stage_frames_of_burst=[4, 6.76, 9.76, 12.76], depth={k: 'y_sorted' for k in ('back', 'front', 'debris')},
                                 mud_note='the game lays four mud patches (radius 34, 60 px out) on the last surge; the field painted here (out to about radius 108, round a dry spot at her feet) covers them')
    return m


def area_eew_timeline(d):
    t0 = sum(AREA_EEW_PH['burst'][1]); t1 = t0 + AREA_EEW_NP * 80
    return {'len': t1 + AREA_EEW_NEND * 60 + 300, 'moments': [180, 280, 430, 580, 680, 730, 880, t0 + 400, t1 + 300], 'hero': [(0, 'cast_area'), (1000, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 0}, {'part': 'puddle', 'at': t0, 'until': t1}, {'part': 'end', 'at': t1}]}
