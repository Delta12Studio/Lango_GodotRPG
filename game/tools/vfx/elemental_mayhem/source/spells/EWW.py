"""EWW - Swamp Rock. Tier 3: she wells a ball of olive bog clay with turquoise water running through it in her one hand and dashes it into the ground just ahead; it burrows on under the sand to the enemy,
there the ground heaves and a swamp opens: a whirl of clay and water that widens, drags everything in, and roots that shoot out of its rim and grab. Then the bog throws everything back up in a burst of clay spikes and water jets
that fan out, fling drops and melt back; a slowly turning bog stays for a while, bubbling, and sinks away.
From the original (engine/spells/EWW.py, Bog Whirl): the olive clay and turquoise water, the three-armed whirl, the burst of olive and teal jets and spikes with drops flying.
Game (element_caster.gd, mayhem_wave.gd): lands up to 96 px ahead (nearest enemy in a 30 px lane), blast radius 60; it pulls in at 480 and 670 ms after the cast and throws out at 860 ms; mud radius 36 from 480 ms, bogged 2 s.
Parts: cast (8 directions: the ball leaves her hand in an arc and dives into the ground 46 - 60 px ahead) / burrow (8 directions, moved by the game: a ridge of cracking earth) / open > spout > bog > bog_end ('any', at the spot)."""
from dirs import *
from EW import Relief, Ink, swellups, MX, MY, PU, GH, CROSS, _gn

ID, NAME, TIER = 'EWW', 'Swamp Rock', 3
GO, OPEN, THROW = 250, 430, 860                                       # ms: the ball dives in, the swamp opens (stage 1 at 480), it throws out
DV = {'N': 72, 'NE': 62, 'NW': 62, 'E': 46, 'W': 46, 'SE': 46, 'SW': 46, 'S': 46}           # px ahead where the ball dives in: clear of her body in every direction (N: above her head)
MINRUN = 15                                                           # px: a shorter run under the ground is skipped
LPREV = {'N': 90, 'NE': 90, 'NW': 90, 'E': 90, 'W': 90, 'SE': 86, 'SW': 86, 'S': 86}        # preview: how far ahead the enemy stands
RB, RM, E0 = 60, 36, 54                                               # the game's blast radius and mud radius; radius of the painted swamp (ground px)
NO, NSP, NB, NE_ = 9, 12, 24, 12
PH = {'cast': (8, 50, False), 'burrow': (4, 50, False), 'open': (NO, 50, False, 'any'), 'spout': (NSP, 50, False, 'any'), 'bog': (NB, 70, True, 'any'), 'bog_end': (NE_, 60, False, 'any')}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'ground_trap', 'body': 'cast_hold'}}

P_ = lambda *c: [hx(x) for x in c]
BOG = P_('#11150f', '#1f2715', '#39421a', '#5a6422', '#828a2f', '#b3b24a', '#eef3b4')          # olive clay: ink, deep, dark, body, light, bright, gloss
TEAL = P_('#0a2226', '#0c3a41', '#0f5f62', '#15918a', '#34c9b2', '#86efd6', '#e6fff6')         # the water in it
WETB = P_('#11150f', '#39421a', '#5a6422', '#828a2f', '#b3b24a', '#d6d57c', '#fbffe0')         # the clay in the light of the burst (one frame)
ROOT = P_('#120e0b', '#261b13', '#3e2c1b', '#5d4426', '#7d6232', '#a08a48', '#cfc58a')         # bog roots: dark bark, mossy lit side


# ================================================================================================ PAINTERS
def ink(lay, I, pal, line=True):
    """Ink shapes in any palette, one shared outline"""
    on = I.t >= 0
    if not on.any(): return
    lay.put(on, np.array(pal, np.uint8)[np.maximum(I.t, 0)][on])
    if line: lay.put((cv2.dilate(on.astype(np.uint8), CROSS) > 0) & ~on & ~I.bare, pal[0])


def swamp(lay, z, on, water, pal=BOG, foam=None, glint=.80):
    """wet ground relief (EW's engine); the pixels that come from water take the turquoise palette, foam lines on the water stay light"""
    r = Relief(z, on, pal, bump=1.35, lv=(.28, .52, .78, .93), gloss=.972, cream=glint)
    if not r.ok: return
    g = r.gate; ok = g > -1e5; gr = np.clip(np.round(np.where(ok, g, 0)).astype(int) + PU, 0, GH - 1); cl = np.broadcast_to(np.arange(r.c, r.c + g.shape[1])[None], g.shape); w = ok & water[gr, cl]
    for i in range(1, 7): m = w & np.all(r.img == np.array(pal[i], np.uint8), -1); r.img[m] = TEAL[i]
    if foam is not None: f_ = w & foam[gr, cl] & ~np.all(r.img == np.array(TEAL[0], np.uint8), -1); r.img[f_] = TEAL[5]
    r.paint(lay)


class Tubes:
    """ropes and balls of clay as rows of overlapping spheres with a depth buffer: lit from the upper left, turquoise water runs round them in spiral grooves"""
    def __init__(s, thr=.50): s.D = np.full((H, W), -1e9, np.float32); s.T = np.zeros((H, W), np.int8); s.Wt = np.zeros((H, W), bool); s.thr = thr

    def ball(s, x, y, z, r, f=0.0, j=0, u_=0.0, water=True):
        """x, y = the ground point under it (screen), z = height of its middle"""
        if r < .6: return
        sx, sy = x, y - z; x0, x1, y0, y1 = max(0, int(sx - r) - 1), min(W, int(sx + r) + 2), max(0, int(sy - r) - 1), min(H, int(sy + r) + 2)
        if x1 <= x0 or y1 <= y0: return
        u, v = (XX[y0:y1, x0:x1] - sx) / r, (YY[y0:y1, x0:x1] - sy) / r; d2 = u * u + v * v; m = d2 < 1; w = np.sqrt(np.clip(1 - d2, 0, 1)); dep = y * .78 + z * .62 + w * r
        D = s.D[y0:y1, x0:x1]; k = m & (dep > D)
        if not k.any(): return
        lam = -.52 * u - .62 * v + .58 * w; t = 2 + (lam > -.18) + (lam > .28) + (lam > .64); t = np.where((lam > .93) & (r > 2.2), 6, t)
        wt = (np.sin(np.arctan2(u, w + .2) * 1.0 + u_ * 15 - f * .8 + j * 2.1) > s.thr) if water == 1 else np.ones_like(m) if water == 2 else np.zeros_like(m)
        D[k] = dep[k]; s.T[y0:y1, x0:x1][k] = t[k]; s.Wt[y0:y1, x0:x1][k] = wt[k]

    def rope(s, pts, rad, f=0.0, j=0, water=True):
        """pts = [(x, ground y, z)] along the rope, rad = radius at each point"""
        P = np.asarray(pts, float); L = np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1] - P[:, 2])).sum(); n = max(2, int(L * 1.4)); u = np.linspace(0, 1, n); t = np.linspace(0, 1, len(P))
        X, Y, Z = (np.interp(u, t, P[:, i]) for i in range(3)); R = np.interp(u, t, rad)
        for i in range(n): s.ball(X[i], Y[i], Z[i], R[i], f, j, u[i], water)

    def paint(s, lay, pal=BOG):
        on = s.D > -1e8
        if not on.any(): return
        T = np.where(on, s.T, 0).astype(np.uint8); T = np.where(on, cv2.medianBlur(T, 3), 0); T = np.where(on & (T == 0), s.T, T)
        c = np.where(s.Wt[..., None], np.array(TEAL, np.uint8)[T], np.array(pal, np.uint8)[T]); lay.put(on, c[on])
        D = np.where(on, s.D, -1e9); jump = on & ((np.roll(D, -1, 0) - D > 3.5) | (np.roll(D, 1, 0) - D > 3.5) | (np.roll(D, -1, 1) - D > 3.5) | (np.roll(D, 1, 1) - D > 3.5)); lay.put(jump, pal[1])
        lay.put((cv2.dilate(on.astype(np.uint8), CROSS) > 0) & ~on, pal[0])


# ================================================================================================ THE SWAMP
X_, Y_ = MX - FX, (MY - FY) / K; RHO = np.hypot(X_, Y_); TH = np.arctan2(Y_, X_); NZ = _gn(7, 22, 2)


def gp(a, r, z=0.0): return FX + math.cos(a) * r, FY + math.sin(a) * r * K - z      # a point on the ground round the spot (ground px) at height z


def whirl(E, depth, spin, amp=5.0, rim=3.2, calm=0.0, bulge=0.0, shrink=0.0):
    """the swamp as a height field: three arms of clay wind into the middle, water runs in the channels between them, a fat lip round it. spin turns it (2 pi = a third of a turn)"""
    edge = E * (1 + .07 * np.sin(3 * TH + 1.3) + .05 * np.sin(5 * TH + .4) + .03 * np.sin(9 * TH + 2)) * (1 - shrink); ph = 3 * TH - 6.2 * np.log(RHO + 9) + spin + .45 * NZ; a = np.sin(ph)
    env = np.clip((edge - RHO) / 10, 0, 1) * np.clip(RHO / 10, .3, 1); base = -depth * np.exp(-(RHO / (E * .36 + 1e-3)) ** 1.35) + bulge * np.exp(-(RHO / 11) ** 2)
    z = base + amp * env * (.5 + .5 * a) ** 1.3 * (1 - .5 * calm) + 2.2 + rim * np.exp(-((edge - RHO - 5) / 4) ** 2); on = RHO < edge
    water = on & (a < -.30 - 1.2 * shrink) & (RHO < edge - 7); z = np.where(water, base + 1.6, z); foam = water & (a > -.44 - 1.2 * shrink)
    return z, on, water, foam


#        angle round the spot, distance from it (share of the swamp), length, thickness at the foot, seed: the roots that shoot out of the rim; all lean the way the swamp turns
ROOTS = ((.45, .86, 34, 3.6, 1), (1.85, .80, 25, 3.0, 2), (2.85, .92, 40, 4.0, 3), (4.15, .84, 29, 3.2, 4), (5.30, .78, 21, 2.6, 5))


def roots(st, E, g, curl, whip=0.0, sink=0.0, sway=0.0, only=None):
    """g 0..1 = how much of them is out of the ground, curl = how far they bend in over the swamp and hook down (grab), whip = they fling outwards, sink = they go back down"""
    back, front = Ink(), Ink()
    for n, (a, q, L, w, sd) in enumerate(ROOTS):
        if only is not None and n not in only: continue
        if g <= .04: continue
        m = 14; ds = L * g / m; th = math.radians(97 + 10 * whip); x = 0.0; z = -1.5 * sink * L * .6; X, Z = [x], [z]
        for i in range(m):                                              # the root grows tip first out of the ground: it stands up, then bends in and down
            s_ = (i + .5) / m * g; th -= math.radians((215 * curl - 30 * whip) / m * g * (.4 + 1.2 * s_) + 9 * math.sin(s_ * 7 + sd + sway)); x += math.cos(th) * ds; z += math.sin(th) * ds; X.append(x); Z.append(z)
        r0 = q * E; ss = np.linspace(0, 1, m + 1); an = a + .30 * curl * ss + .04 * np.sin(ss * 6 + sd)
        pts = [gp(an[i], r0 - X[i], max(-2, Z[i])) for i in range(m + 1)]; rad = [max(1.3 if ss[i] < .8 else .8, w * (1 - ss[i] * g) ** .9 * (.62 + .45 * min(1, g * 1.5)) + .35 * math.sin(ss[i] * 11 + sd) ** 2) for i in range(m + 1)]
        if sink > 0: k = [i for i in range(m + 1) if Z[i] > -1]; pts, rad = [pts[i] for i in k], [rad[i] for i in k]
        if len(pts) < 2: continue
        I = front if math.sin(a) > 0 else back; I.strand(pts, rad, ((.10, .40),) if sd % 2 else ((.20, .50),), root=True)
        if g > .45:                                                     # two thin rootlets
            for k_, side in ((4, 1), (8, -1)):
                if k_ < len(pts) - 1: p0 = pts[k_]; o = (math.cos(an[k_] + side * 1.3) * 5, math.sin(an[k_] + side * 1.3) * 5 * K); I.strand([p0, (p0[0] + o[0] * .6, p0[1] + o[1] * .6 - 3), (p0[0] + o[0], p0[1] + o[1] - 2)], (max(1.0, rad[k_] * .5), .9, .6))
    ink(st.back, back, ROOT); ink(st.front, front, ROOT)


def splash(st, t, R, n=8, h=16, seed=1, pal=TEAL):
    """water flung up round a ring: thin jets that lean out, tear into drops at their tips and fall back. t in frames from the burst"""
    back, front = Ink(), Ink(); r = np.random.default_rng(seed)
    for i in range(n):
        a = i / n * 6.283 + r.uniform(-.3, .3); v, vz, w = r.uniform(3.2, 5.0), h * r.uniform(.7, 1.15) / 2.2, r.uniform(.9, 1.5); I = front if math.sin(a) > 0 else back; G = 3.2
        P = lambda q: (R + 1 + v * q * t, vz * q * t - G / 2 * (q * t) ** 2 * .55)
        top = P(1)[1]
        if t < 2.6 and top > 2:
            q = np.linspace(0, 1, 6); pts = [gp(a, *P(x)) for x in q]; I.strand(pts, [w * (1 - x * .6) + .4 for x in q], ((.2, .6),), root=True)
        x, z = R + 1 + v * t * 1.1, vz * t * 1.1 - G / 2 * t * t * .5
        if z > 1 and t > .7: px, py = gp(a, x, z); I.drop(px, py, math.cos(a) * v, math.sin(a) * v * K - (vz - G * t * .5), w * .9 + .4, 2.5)
    ink(st.back, back, pal); ink(st.front, front, pal)


def drops(st, t, seeds, x0=FX, y0=FY, z0=0.0, n=10, v=(1.5, 3.4), vz=(4, 8), g=1.6, land=True, pal2=BOG, lay=None, shade=True, wpal=TEAL):
    """clods of clay and drops of water thrown out of one place; where they come down they stay as small wet spots"""
    back, front, wet, spot = Ink(), Ink(), Ink(), []
    r = np.random.default_rng(seeds)
    for i in range(n):
        a = i * 2.4 + r.uniform(-.4, .4); s, u = r.uniform(*v), r.uniform(*vz); sz = (1.3, 2.0, 1.0, 1.6)[i % 4]; z = z0 + u * t - g / 2 * t * t; R = s * t
        x, y = x0 + math.cos(a) * R, y0 + math.sin(a) * R * K
        if z > 0:
            I = (wet if i % 3 == 0 else (front if math.sin(a) > 0 else back)); I.drop(x, y - z, math.cos(a) * s, math.sin(a) * s * K - (u - g * t), sz, 2 + sz)
            st.shade(x + 1, y, sz * 1.2, sz * .6, .22) if shade else None
        elif land: tl = (u + math.sqrt(u * u + 2 * g * z0)) / g; R = s * tl; spot.append((x0 + math.cos(a) * R, y0 + math.sin(a) * R * K, sz, i % 3 == 0))
    L = lay or st.debris; ink(L, back, pal2); ink(L, front, pal2); ink(L, wet, wpal)
    return spot


def spots(st, S, k=0.0):
    """the wet spots: flat little splats that shrink into the ground"""
    for x, y, s, w in S:
        s = s * (1 - k) * 1.5
        if s < .7: continue
        c = TEAL if w else BOG; st.residue.disc(x, y, s + 1, (s + 1) * .55, c[0]); st.residue.disc(x, y, s, s * .55, c[2]); st.residue.disc(x - s * .3, y - s * .2, s * .45, s * .25, c[4])


# ================================================================================================ THE SPOUT
#        angle round the spot, steepness (degrees), length, thickness at the foot, 0 = clay spike (water in its grooves) / 1 = water jet, lag (frames): a burst of jets and spikes that fan out
JETS = ((-1.95, 76, 72, 6.4, 0, .0), (-.75, 62, 60, 5.0, 1, .3), (.45, 68, 64, 5.8, 0, .15), (1.50, 55, 50, 4.6, 1, .45), (2.55, 70, 62, 5.6, 0, .2),
        (3.45, 58, 54, 4.6, 1, .1), (-2.95, 50, 42, 4.2, 0, .5), (.95, 82, 46, 4.0, 1, .25))
SP_EXT = (.42, .82, 1.0, 1.0, .90, .72, .50, .30, .12, 0, 0, 0)      # how far they reach out of the swamp, frame by frame (they melt back from 4 on)
G_ = 1.9                                                              # px / frame^2: drops fall


def jetpath(j, f):
    """-> points (x, ground y, z), radii and the tip of jet j at frame f (fractions allowed), or None"""
    a, el, L, r0, kind, lag = JETS[j]; t = f - 2 * lag; e = float(np.interp(t, np.arange(len(SP_EXT)), SP_EXT, left=0, right=0)) if t >= 0 else 0.0
    if e < .06: return None
    bend = min(.95, .25 + .13 * max(0, t)); Lh, Lz = L * e * math.cos(math.radians(el)), L * e * math.sin(math.radians(el)); s = np.linspace(0, 1, 14); b0 = 3.0 + 2.0 * (j % 3)
    R = b0 + Lh * s + bend * Lh * .55 * s * s; Z = Lz * s - bend * Lz * .42 * s * s; sink = clamp((t - 4) / 5) * 6; Z = Z - sink * (1 - s)
    w = a + .10 * math.sin(j * 1.7 + .6 * t) * s                         # a little sway
    pts = [(FX + math.cos(w[i]) * R[i], FY + math.sin(w[i]) * R[i] * K, max(-2.0, Z[i])) for i in range(len(s))]
    rad = r0 * (.55 + .45 * min(1, e * 1.4)) * (1 - s) ** .85 * (1 + .08 * np.sin(s * 17 - t * 1.4 + j)) + .55
    return pts, rad, (R[-1], Z[-1], a, Lh * (1 + bend * 1.1) / max(.3, e), Lz * (1 - bend * .84) / max(.3, e))


def spout(st, f):
    """the burst: olive clay spikes and turquoise water jets fan out of the swamp, taper to points and fling drops from their tips; then they melt back into the bog. -> spots where the drops land"""
    T = Tubes(.70); I_w, I_c = Ink(), Ink(); spots_ = []; reach = 0.0
    for j in range(len(JETS)):
        a, el, L, r0, kind, lag = JETS[j]; J = jetpath(j, f)
        if J is not None:
            pts, rad, _ = J; T.rope(pts, rad, f, j, 2 if kind else 1); reach = max(reach, pts[-1][2])
        for k in range(2):                                              # drops torn off the tip: launched on the way out, fly on outwards and fall
            tl = 1.2 + 1.1 * k + 2 * lag + .2 * (j % 2); t = f - tl; J0 = jetpath(j, tl)
            if t < 0 or J0 is None: continue
            R0, Z0, a0, vh, vz = J0[2]; vh, vz = .13 * vh + .6 + .4 * k, .10 * vz + 1.2 - .5 * k; aa = a0 + (k - .5) * .3
            tt = (vz + math.sqrt(vz * vz + 2 * G_ * max(0, Z0))) / G_; vh = max(0.0, min(vh, (46 - R0) / tt))      # nothing lands farther than 46 px from the middle (blast radius 60)
            z = Z0 + vz * t - G_ / 2 * t * t; R = R0 + vh * t
            if z > 0:
                x, y = FX + math.cos(aa) * R, FY + math.sin(aa) * R * K - z; (I_w if kind or k == 1 else I_c).drop(x, y, math.cos(aa) * vh, math.sin(aa) * vh * K - (vz - G_ * t), (2.0, 1.5)[k], 2.5 + vh * .4)
            else:
                R = R0 + vh * tt; spots_.append((FX + math.cos(aa) * R, FY + math.sin(aa) * R * K, (1.8, 1.4)[k], bool(kind or k == 1)))
    T.paint(st.projectile); ink(st.debris, I_c, BOG); ink(st.debris, I_w, TEAL)
    if reach > 0: st.shade(FX + 3, FY + 2, 16 + .4 * reach, 8 + .15 * reach, .12 + .004 * reach)
    return spots_


# ================================================================================================ THE PARTS
def opening(f):
    """open: 0 the ground heaves and cracks; 1 the swamp bursts open (first pull, 480 ms); 2 - 4 it widens and turns, roots shoot out of its rim; 5 they grab hard (second pull, 680 ms); 6 - 8 it churns and the middle bulges"""
    st = Stage(); st.mark('impact_center', FX, FY)
    if f == 0:
        d = RHO / (24 * (1 + .1 * np.sin(4 * TH + 1) + .06 * np.sin(7 * TH))); z = 5.5 * np.clip(1 - d * d, 0, 1) ** .8 + 1.2 * NZ * (d < 1); on = d < 1
        crack = on & (np.abs(np.sin(2.5 * TH + 1.4 * NZ + .4)) < .16) & (RHO > 3); z = np.where(crack, z - 1.2, z); swamp(st.residue, z, on, crack); st.shade(FX + 2, FY + 2, 26, 15, .25); return st
    E = (36, 44, 50, 53, 54, 54, 54, 54)[f - 1]; dep = (4, 8, 11, 13, 17, 17, 15, 9)[f - 1]; spin = .55 * f + (.5 if f >= 5 else 0) + (.4 if f == 1 else 0)
    z, on, water, foam = whirl(E, dep, spin, bulge=(0, 0, 0, 0, 0, 0, 3, 7)[f - 1]); swamp(st.residue, z, on, water, WETB if f == 1 else BOG, foam, .55 if f == 1 else .80)
    if f <= 3: drops(st, f - .3, 41, FX, FY, 3, 14, (2.2, 4.2), (4, 7), 2.2, False)
    if f >= 5: drops(st, f - 4.3, 53, FX, FY, 2, 8, (1.0, 2.2), (3, 5.5), 2.2, False)
    g = (.0, .30, .62, .86, 1.0, 1.0, 1.0, 1.0)[f - 1]; c = (0, .05, .20, .42, .58, 1.0, 1.08, 1.0)[f - 1]; roots(st, E, g, c, sway=f * .9)
    st.shade(FX + 3, FY + 3, E * .95, E * K * .9, .16); return st


def spouting(f):
    """spout (throw out, 860 ms): 0 the middle of the swamp bursts and the first jets shoot out; 1 - 3 clay spikes and water jets fan out and fling drops; 4 - 8 they bend over, sink and melt back into the bog;
    9 - 11 the last drops land, the swamp settles"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('spout_top', FX, FY - 56)
    z, on, water, foam = whirl(E0, max(0, 7 - 1.2 * f), 6.0 + .5 * f, amp=5 - .1 * f, bulge=(7, 4, 1.5, 0)[min(f, 3)]); swamp(st.residue, z, on, water, BOG, foam)
    S = spout(st, f) + drops(st, f + .6, 17, FX, FY, 4, 8, (2.0, 4.4), (3.5, 7.5), G_)
    spots(st, S, clamp((f - 8) / 3.5))
    w = (.6, 1.0, .7, .2, 0, 0, 0, 0, 0, 0, 0, 0)[f]; g = (.85, .58, .38, .22, .1, 0, 0, 0, 0, 0, 0, 0)[f]; roots(st, E0, g, max(.25, .9 - .8 * w), whip=w, sink=1 - g, sway=f)
    return st


SPIN0 = 6.0 + .5 * NSP                                                 # where the spout leaves the swamp's turn


def bog(f, k=None):
    """the swamp that stays: it turns a third round per loop and bubbles; stubs of roots stick out. With k it sinks away: the water drains, the clay sinks and the stain fades"""
    st = Stage(); st.mark('impact_center', FX, FY); T = f % NB; calm = 1.0
    if k is None: spin = SPIN0 + 2 * math.pi * T / NB; z, on, water, foam = whirl(E0, 0, spin, amp=3.6, calm=calm)
    else: spin = SPIN0 + 2 * math.pi * f / NB * .5; z, on, water, foam = whirl(E0, 0, spin, amp=3.6 * (1 - k), calm=calm, shrink=.22 * k ** 1.5); z = z * (1 - .6 * k)
    if k is None: z = swellups(z, on, T, BUBS)
    swamp(st.residue, z, on, water, BOG, foam)
    if k is None: roots(st, E0, .30, .25, sway=2 * math.pi * T / NB, only=(0, 2, 3))
    elif k < .7: roots(st, E0, .30 * (1 - k / .7), .25, sink=k / .7, sway=0, only=(0, 2, 3))
    if k is not None and k > .55: st.residue.a[..., 3] = (st.residue.a[..., 3] * max(0, (1 - k) / .45)).astype(np.uint8)
    return st


BUBS = tuple((*gp(a, q), r, t0, n) for a, q, r, t0, n in ((2.6, 22, 4.0, 18.2, 12), (-.7, 28, 3.4, 3.0, 9), (.9, 18, 4.6, 12.2, 12), (.2, 40, 3.0, 6.7, 9), (-2.0, 20, 3.0, 9.7, 8)))


# ================================================================================================ AT HER HAND
def dive(d):
    """where the ball goes into the ground: 46 - 60 px ahead (screen), a little to her hand side; facing N above her head, never on or beside her body"""
    x, y = d.P(DV[d.name], 0, 0); sg = 1 if d.hand[0] >= FX else -1; return (x + sg * 6, y) if (d.near or d.name == 'N') else (x, y)


def arc(d):
    """the flight of the ball, q 0..1 from her palm to the dive point: it rises a little and, toward the viewer, swings out to her hand side so it never passes over her legs"""
    hx_, hy_ = d.hand_at(2); gx, gy = dive(d); sg = 1 if d.hand[0] >= FX else -1; side = 16 if d.near else 8 if d.away else 0
    return lambda q: (lerp(hx_, gx, q) + sg * side * math.sin(math.pi * q), lerp(hy_, gy, q) - 11 * math.sin(math.pi * q))


def cast(d, f):
    """0 - 2 clay and water run in on spirals into her open palm and well up into a ball; 3 she flings it, it leaves the hand with a string still on her fingers; 4 it flies in an arc, the string tears;
    5 it dives into the ground (250 ms) in a little splash; 6 - 7 the splash falls back and the hole closes, her hand drips"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); hx_, hy_ = d.hand_at(min(f, 2)); sg = 1 if d.hand[0] >= FX else -1; gx, gy = dive(d); st.mark('dive', gx, gy)
    P = arc(d); gr = lambda q: (lerp(d.hand[0], gx, q) + (P(q)[0] - lerp(d.hand[0], gx, q)), lerp(FY + 2 * d.dy, gy, q))      # the ground under the ball
    if f < 3:
        R = (3.0, 4.2, 5.4)[f]; cx, cy = hx_ + sg * 1.5, hy_ - R * .55; I, Wt = Ink(), Ink(); r = np.random.default_rng(8)
        for i in range(18):                                             # strings of clay and water run in on spirals
            a, r0, o = i * 2.4 + r.uniform(-.3, .3), r.uniform(16, 26), -1.4 + 3.4 * i / 18; t = (f + .5 - o) / 1.9
            if not 0 < t < 1.05 or math.sin(a) > .85: continue
            p = lambda q: (cx + math.cos(a + 1.6 * q) * r0 * (1 - q) ** 1.1, cy + math.sin(a + 1.6 * q) * r0 * (1 - q) ** 1.1 * .8); q = min(1, t); (x1, y1), (x2, y2) = p(max(0, q - .1)), p(q); (Wt if i % 2 else I).drop(x2, y2, x2 - x1 + 1e-3, y2 - y1, (.9, 1.3, 1.1)[i % 3] * (1 - .3 * q), 1.5 + 2 * (1 - q))
        ink(lay, I, BOG); ink(lay, Wt, TEAL); T = Tubes(); T.ball(cx, cy + R, R, R, f * 2, 0, .1); T.paint(lay); st.shade(cx + 1, FY + d.dy * 4 + 1, R, R * .5, .25) if not d.away else None; return st
    if f <= 4:                                                          # in flight: a ball stretched a little along its way, the clay string behind it
        q = (.36, .76)[f - 3]; x, y = P(q); x2, y2 = P(q - .13); T = Tubes(); T.rope([(x2, y2, 0), (x, y, 0)], (2.8, 4.8), 6 + f, 0, False); T.paint(lay); I = Ink()
        if f == 3: I.strand([(hx_ + sg, hy_), P(.10), P(.18), (x2, y2)], (1.3, .9, .8, 1.5))
        else: I.strand([(hx_ + sg, hy_ + 1), (hx_ + sg * 2, hy_ + 4), (hx_ + sg * 2, hy_ + 6)], (1.2, .8, 1.0)); I.strand([P(.48), P(.56), (x2, y2)], (.7, .9, 1.4))
        ink(lay, I, BOG); gx_, gy_ = gr(q); st.shade(gx_ + 1, gy_, 4, 2, .25) if not d.away else None; return st
    e = f - 5; R = 6.5 + 2 * e; d_ = np.hypot(MX - gx, (MY - gy) / K) / (R * (1 + .12 * np.sin(np.arctan2(MY - gy, MX - gx) * 3 + 1))); on = d_ < (1, .85, .6)[e]
    an = np.arctan2((MY - gy) / K, MX - gx); crack = on & (np.abs(np.sin(2.5 * an + 1.3 + 2 * NZ)) < .13) & (d_ > .2) & (d_ < .8) & (e == 0)
    z = (.4, .3, .15)[e] + (1.5, .7, .0)[e] * np.exp(-((d_ - .68) / .2) ** 2) - (1.3, .6, .0)[e] * np.exp(-(d_ / .34) ** 2); z = np.where(crack, z - 1.3, z); swamp(st.residue, z, on, np.zeros_like(on), BOG)
    fl = st.cast_back if d.away else st.debris; drops(st, e + .8, 61, gx, gy, 1.0, 6, (1.8, 3.4), (2.8, 4.0), 3.6, False, lay=fl, shade=False, wpal=BOG); I = Ink()
    if e == 0: I.strand([(hx_ + sg, hy_ + 1), (hx_ + sg * 2, hy_ + 5), (hx_ + sg * 2, hy_ + 7)], (1.1, .8, 1.0))      # what is left of the string hangs from her fingers
    if e >= 1: I.drop(hx_ + sg * 2, hy_ + 6 + 5 * (e - 1) ** 1.3, 0, 1, 1.0, 2)
    ink(lay, I, BOG); return st


def burrow(d, f):
    """it runs on under the ground to the enemy: the earth over it splits in a zigzag crack, the broken plates either side tip up (the lit ones catch the light), clods jump off the front; behind it the crack closes.
    The pattern stands still on the ground while the part moves about 10 px a frame. The game moves it"""
    st = Stage(); st.mark('burrow_ground', FX, FY); T = f % 4; w = 2 * math.pi * T / 4; x0, y0 = d.P(0, 0, 0); r_ = st.residue; tl_ = (3, 9, 16, 24)[T]           # how far it has come: the crack behind it grows
    X, Y = XX - x0, YY - y0; U = (X * d.ay - Y * d.ax) / d.det; V = (Y * d.dx - X * d.dy) / d.det; Uw = U + 10 * T                 # along the run (0 = the front) and across it; Uw stays put on the ground
    zig = 1.5 * (2 * np.abs(2 * ((Uw / 8 + .25) % 1) - 1) - 1); q = np.abs(V - zig); side = np.where(V >= zig, 1, -1)
    hd = np.clip((U + 9) / 4, 0, 1) * np.where(U > 0, np.sqrt(np.clip(1 - (U / 3.2) ** 2, 0, 1)), 1)                                  # the broken plates heave only round the front
    Wd = 4.6 * hd * (1 + .12 * np.sin(Uw * 1.3 + side)); wc = np.where(U > -6, 1.5, np.clip(.55 + (U + tl_) / max(1, tl_ - 6) * .7, 0, 1.25))
    tail = (U > -tl_) & (U <= -6); band = (q < Wd) & (U < 3.2) & (U > -min(9, tl_ + 3)); crack = ((band | tail) & (q < wc)); plate = band & ~crack
    pid = np.floor((Uw + side * 2) / 4); hsh = (np.sin(pid * 12.9898 + side * 78.233) * 43758.5) % 1; joint = plate & (((Uw + side * 2) / 4) % 1 < .26) & (q > wc + .8)
    sx, sy = d.ax, d.ay; n_ = math.hypot(sx, sy); lit = side * (-.6 * sx - .8 * sy) / n_ > 0                                          # the side whose plates tilt toward the light
    tone = np.where(lit, 4, 3) + (hsh > .78) - (hsh < .2); lip = (plate | tail) & ~crack & (q < wc + 1.1) & (U > -tl_ + 4 + 3 * np.sin(Uw * .7) ** 2)
    for t in range(1, 7): r_.put(plate & (tone == t) & ~joint & ~lip, BOG[t])
    r_.put(joint, BOG[2]); r_.put(lip & lit, BOG[5]); r_.put(lip & ~lit, BOG[2]); r_.put(crack, BOG[0]); r_.put(crack & (q < wc - .6) & (U > -8), BOG[2])
    edge = (cv2.dilate(band.astype(np.uint8), CROSS) > 0) & ~band; r_.put(edge & (YY > y0 - 2 + 0 * XX) & (np.roll(band, 1, 0)), BOG[1])   # a dark line under the lifted plates
    I = Ink(); r = np.random.default_rng(4)
    for i in range(4):                                                  # clods flung up off the front: every one lives 3 frames
        t = T - i + (1.5 if i == 3 else 0)
        if not 0 <= t <= 2.6: continue
        sd = 1 if i % 2 else -1; s_, vz = r.uniform(1.2, 2.0), r.uniform(3, 4.2); zz = vz * (t + .3) - 1.6 * (t + .3) ** 2
        if zz > 0: px, py = d.P(-1 - 2.5 * t, sd * (3 + s_ * (t + .3) * 1.5), zz); I.drop(px, py, 0, -(vz - 3.2 * t), (1.0, 1.4)[i % 2], 2)
    ink(st.debris, I, BOG); st.shade(x0 + 1, y0 + 1, 6, 3, .18); return st


# ================================================================================================ ALL PARTS
def draw(anim, d, phase, f):
    if anim == 'area': return area_eww_draw(d, phase, f)
    if phase == 'cast': return cast(d, f)
    if phase == 'burrow': return burrow(d, f)
    if phase == 'open': return opening(f)
    if phase == 'spout': return spouting(f)
    if phase == 'bog': return bog(f % NB)
    return bog(f, (f + 1) / NE_)


VIEW = {'forward': ((300, 300), lambda dn: (round(150 - DIRS[dn][0] * 70), {'N': 280, 'NE': 270, 'NW': 270, 'E': 190, 'W': 190, 'SE': 120, 'SW': 120, 'S': 110}[dn]))}


def timeline(anim, d):
    if anim == 'area': return area_eww_timeline(d)
    L = LPREV[d.name]; p = (round(d.dx * L, 1), round(d.dy * L, 1)); g = dive(d); g0 = (round(g[0] - FX, 1), round(g[1] - FY, 1)); t1 = THROW + NSP * 50; t2 = OPEN + 480 + 2000
    run = L - DV[d.name]; C = [{'part': 'cast', 'at': 0}] + ([{'part': 'burrow', 'at': GO, 'until': OPEN, 'pos': g0, 'vel': round(run / ((OPEN - GO) / 1000), 1)}] if run >= MINRUN else []) + [{'part': 'open', 'at': OPEN, 'until': THROW, 'pos': p},
         {'part': 'spout', 'at': THROW, 'pos': p}, {'part': 'bog', 'at': t1, 'until': t2, 'pos': p}, {'part': 'bog_end', 'at': t2, 'pos': p}]
    n = (-d.dy, d.dx); E = [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': pp, 'at': q * 130, 'until': q * 130 + 130} for q in range(26) for pp in (p, (round(p[0] + n[0] * 26 + d.dx * 10, 1), round(p[1] + n[1] * 26 * K + d.dy * 10, 1)))]
    return {'len': t2 + NE_ * 60 + 300, 'moments': [50, 150, 200, 300, 450, 480, 680, 900, 1000, 1300, 2000, 2900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')], 'sprites': E, 'clips': C}


def meta(anim, d, phase):
    if anim == 'area': return area_eww_meta(d, phase)
    foot_ = {'shape': 'circle', 'center': 'impact_center', 'radius_px': RB, 'painted_radius_px': E0, 'painted_as_ellipse_px': [E0, round(E0 * K)]}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'anticipation'), (3, 'release'), (5, 'dive', {'starts_part': 'burrow at the anchor dive'})], 'dive_px_ahead': DV[d.name],
                                'note': f'the ball leaves her hand on frame 3, flies in an arc and dives into the ground on frame 5 (250 ms) at the anchor dive ({DV[d.name]} px ahead, screen px along the cast). Start burrow there and move it to the landing point until 430 ms, then start open at the landing point. If the landing point is less than {MINRUN} px beyond the dive point, skip burrow; if it is closer to her than the dive point, still let the ball dive at the anchor (never nearer to her) and start open at the landing point at 430 ms.'}
    if phase == 'burrow': return {'origin': 'burrow_ground', 'next': None, 'events': [], 'depth': {'residue': 'y_sorted', 'debris': 'y_sorted'}, 'note': f'a ridge of cracking earth with its front at the origin. Move it from the dive point to the landing point between 250 and 430 ms (speed = (distance - dive_px_ahead) / 0.18 px per s), turned along the cast direction. The layer residue is the ridge: move it with the part'}
    m = {'origin': 'impact_center', 'ground_footprint': foot_, 'depth': {k: 'y_sorted' for k in ('residue', 'back', 'front', 'projectile', 'debris')}}
    if phase == 'open': m.update(next='spout', events=[(0, 'ground_heaves'), (1, 'impact', {'pull': True, 'radius_px': RB, 'mud_radius_px': RM}), (1, 'first_contact'), (5, 'damage_pulse', {'pull': True, 'radius_px': RB})],
                                 collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': RB, 'active_frames': [1, 5]}, note='start it at the landing point 430 ms after the cast: frame 1 = 480 ms (first pull, mud radius 36), frame 5 = 680 ms (second pull). Roots on back and front; the swamp on residue lies under the characters')
    elif phase == 'spout': m.update(next='bog', events=[(0, 'impact', {'throw_out': True, 'radius_px': RB}), (0, 'damage_pulse', {'throw_out': True, 'radius_px': RB})], collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': RB, 'active_frames': [0]}, height_px=74, note='start it at 860 ms (the throw out). The spout is on projectile, above the characters standing in the swamp')
    elif phase == 'bog': m.update(next='bog_end', events=[], note='the bog the enemies are stuck in (bogged 2 s from 480 ms): loop it until about 2480 ms')
    else: m.update(next=None, events=[(NE_ - 1, 'ground_clear')])
    return m


# ================================================================================================ AREA (tier 3): clay and water braid into the hand she raises; on her down stroke they hit the ground beside her and the ground round her
# opens into a swamp vortex (radius 100) that turns inward. She stands on a dry eye in its middle. Every pull of the game rolls a surge in to the eye; on the second pull roots rise out of the rim, on the third
# they grab and drag; on the last stage the swamp throws a ring of clay spikes and water jets outward. A slowly turning bog stays (the game's mud) and sinks away.
AREA_EWW_NB, AREA_EWW_NBOG, AREA_EWW_NEND = 26, 24, 12
AREA_EWW_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'burst': (AREA_EWW_NB, [50, 50, 50, 72] + [50] * (AREA_EWW_NB - 4), False), 'bog': (AREA_EWW_NBOG, 70, True, 'any'), 'end': (AREA_EWW_NEND, 60, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_EWW_PH, 'kind': 'ground_ring', 'body': 'cast_hold'}
VIEW['area'] = ((300, 236), lambda dn: (150, 144))
AREA_EWW_E, AREA_EWW_EB, AREA_EWW_EYE = 100, 94, 30                     # swamp radius in the burst / in the bog (ground px; the game hits 104), the dry eye she stands on
AREA_EWW_ST = (0.0, 3.2, 7.0, 11.0)                                      # the game's four stages (210, 400, 590, 780 ms) in frames after the hit (burst frame 4 = 222 ms)
#        angle round her (rad), distance (share of the swamp), length, thickness, seed: roots that rise out of the rim on the second pull and grab on the third (fitted shorter where they would come near her)
AREA_EWW_ROOTS = ((-2.45, .88, 52, 6.6, 1), (-1.57, .90, 58, 7.0, 2), (-.62, .86, 50, 6.4, 3), (.42, .86, 40, 6.0, 4), (1.30, .90, 34, 5.6, 5), (2.20, .86, 40, 6.0, 6), (3.05, .88, 46, 6.2, 7))
#        angle (rad), ground radius of the foot, steepness (deg), length, thickness, 0 clay spike / 1 water jet, lag (frames): the throw out
AREA_EWW_JETS = ((-2.35, 84, 72, 62, 6.0, 0, 0.0), (-2.02, 92, 78, 64, 6.2, 1, .20), (-1.12, 92, 78, 60, 6.0, 0, .32), (-.35, 58, 62, 56, 5.4, 0, .10), (.55, 60, 56, 50, 5.2, 1, .30), (1.45, 66, 52, 44, 5.0, 0, .15), (2.35, 60, 58, 50, 5.2, 1, .25),
                 (3.00, 56, 64, 56, 5.6, 0, .05), (-2.75, 76, 60, 48, 4.6, 1, .35), (-.80, 78, 58, 46, 4.4, 0, .40), (.95, 78, 48, 40, 4.4, 1, .45), (1.95, 80, 50, 42, 4.4, 0, .20))
AREA_EWW_BUBS = tuple((*gp(a, q), r, t0, n) for a, q, r, t0, n in ((2.4, 62, 4.6, 18.2, 12), (-.9, 70, 4.0, 3.0, 9), (.8, 52, 5.0, 12.2, 12), (.1, 84, 3.6, 6.7, 9), (-2.2, 56, 3.6, 9.7, 8),
                                                                     (1.9, 80, 4.0, 1.0, 10), (-1.6, 48, 3.4, 15.0, 9), (2.9, 76, 3.8, 21.0, 10)))


def area_eww_kit():
    import E as _E
    return _E


def area_eww_whirl(E, depth, spin, amp=5.5, rim=3.4, calm=0.0, surge=(), shrink=0.0, lop=None, bulge=0.0):
    """the swamp round her as a height field (like whirl): three arms of clay wind in toward her, water runs in the channels between them, a fat lip outside, a low bank round the dry eye she stands on.
    surge = [(radius, height)]: a wave of clay and water that rolls in to the eye. spin turns it; going down it runs inward. lop = ground angle (radians) of the side her clay hit: the waves roll in higher there, and the swamp reaches bulge (share of its radius) farther out on that side"""
    edge = E * (1 + .06 * np.sin(3 * TH + 1.3) + .05 * np.sin(5 * TH + .4) + .03 * np.sin(9 * TH + 2) + (0 if lop is None else bulge * np.cos(TH - lop))) * (1 - shrink); ey = AREA_EWW_EYE * (1 + .07 * np.sin(4 * TH + .7) + .05 * np.sin(7 * TH + 2))
    a = np.sin(3 * TH - 8.0 * np.log(RHO + 9) + spin + .45 * NZ); dd = np.maximum(RHO - ey, 0); env = np.clip((edge - RHO) / 12, 0, 1) * np.clip(dd / 9, .25, 1)
    base = -depth * np.exp(-(dd / (E * .30 + 1e-3)) ** 1.3) * np.clip(dd / 6, 0, 1) ** .7; S = np.zeros_like(RHO)
    for rs, hs in surge: S = S + hs * np.exp(-((RHO - rs) / 5.5) ** 2) * (1 if lop is None else 1 + .55 * np.cos(TH - lop))
    z = base + amp * env * (.5 + .5 * a) ** 1.3 * (1 - .5 * calm) + 2.2
    on = (RHO < edge) & (RHO > ey); water = on & (a < -.30 - 1.2 * shrink) & (RHO < edge - 7) & (dd > 5); z = np.where(water, base + 1.6, z) + S * on; foam = water & ((a > -.44 - 1.2 * shrink) | (S > 1.8))
    z = z * np.clip((edge - RHO - .5) / 7, 0, 1) ** .9 * np.clip((dd - .5) / 5, 0, 1) ** .9                 # both edges run out to nothing: it lies in the ground like EW's pools, no raised lip
    return z, on, water, foam


def area_eww_swamp(st, z, on, water, pal=BOG, foam=None, glint=.80):
    """swamp() on the residue, finished like EW's flat pools: a thin dark wet rim all round (darkest along the near edge) and a dark wet ring in the ground round it"""
    from WWW import shift
    A = Lay(); swamp(A, z, on, water, pal, foam, glint); mud = A.a[..., 3] > 0
    if not mud.any(): return
    low = mud & ~shift(mud, 0, -1); A.put(low, BOG[1]); A.put(mud & ~shift(mud, 0, 1) & ~low, BOG[2]); st.residue.put(mud, A.a[..., :3][mud])
    o = on[PU:PU + H].astype(np.uint8); r1 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))) > 0) & ~on[PU:PU + H]; r2 = (cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 7))) > 0) & ~on[PU:PU + H] & ~r1
    ft = area_eww_kit().area_feetzone(); G = st.ground; G.alpha = .30; G.put(r2 & ~ft, BOG[1]); G.alpha = .55; G.put(r1 & ~ft, BOG[1]); G.alpha = 1.0


def _area_eww_rate(u):
    u = np.asarray(u, float); r = .30 + .35 * np.exp(-((u - .6) / 1.0) ** 2) + .25 * np.exp(-((u - AREA_EWW_ST[3] - .5) / .8) ** 2)
    for s in AREA_EWW_ST[1:3]: r = r + .55 * np.exp(-((u - s - .8) / 1.0) ** 2)
    return r


def area_eww_spin(u):
    """the turn of the swamp u frames after the hit: it runs inward (the turn goes down), faster on every pull, and ends where the bog loop starts"""
    q = np.linspace(u, AREA_EWW_NB - 4, 240); r = _area_eww_rate(q); return float(np.sum((r[1:] + r[:-1]) / 2 * np.diff(q)))


def area_eww_surge(u, E):
    """waves that roll in from the rim to the eye: after the swamp opens, and on the second and third pull"""
    out = []
    for s, h in ((1.0, 3.0), (AREA_EWW_ST[1], 4.6), (AREA_EWW_ST[2], 4.6)):
        k = (u - s) / 2.6
        if 0 <= k < 1.15: q = min(1.0, k); out.append((E - (E - AREA_EWW_EYE - 4) * q ** .85, h * (1 - .45 * q) * min(1.0, k * 5) * (1 - clamp((k - 1) / .15))))
    return out


@lru_cache(None)
def _area_eww_flung(seed, n, r0, r1, v0, v1, z0):
    """drops flung outward and up from a ring (r0..r1 ground px): (angle, start radius, speed out, speed up, size, i) - only those whose whole flight stays clear of her"""
    Z = area_eww_kit().area_zone(); q = np.random.default_rng(seed); out = []
    for i in range(n):
        a = q.uniform(-math.pi, math.pi); r = q.uniform(r0, r1); v, vz, s = q.uniform(v0, v1), q.uniform(3, 6), q.uniform(1.0, 2.1); ok = True
        for k in np.arange(0, 6, .4):
            z = z0 + vz * k - 1.1 * k * k
            if z < 0: break
            x, y = gp(a, r + v * k, z)
            if Z[max(0, int(y) - 3):int(y) + 4, max(0, int(x) - 3):int(x) + 4].any(): ok = False; break
        if ok: out.append((a, r, v, vz, s, i))
    return tuple(out)


def area_eww_fling(st, L, k, z0=1.0):
    if k < 0: return
    Ib, If, Iw = Ink(), Ink(), Ink()
    for a, r, v, vz, s, i in L:
        z = z0 + vz * k - 1.1 * k * k
        if z < 0: continue
        x, y = gp(a, r + v * k, z); g = gp(a, r + v * k)[1]; (Iw if i % 3 == 0 else Ib if g < FY else If).drop(x, y, math.cos(a) * v, math.sin(a) * v * K - (vz - 2.2 * k), s, 1.5 + s)
    ink(st.back, Ib, BOG); ink(st.front, If, BOG); ink(st.debris, Iw, TEAL)


def area_eww_rootpts(R, g, curl, whip=0.0, sink=0.0, sway=0.0):
    """roots' points like roots(): one root out of the rim of the area swamp, grown to g, bent in over the swamp by curl, flung out by whip, sunk back by sink"""
    a, q, L, w, sd = R; m = 14; ds = L * g / m; th = math.radians(97 + 10 * whip); x = 0.0; z = -1.5 * sink * L * .6; X, Z = [x], [z]
    for i in range(m):
        s_ = (i + .5) / m * g; th -= math.radians((215 * curl - 30 * whip) / m * g * (.4 + 1.2 * s_) + 9 * math.sin(s_ * 7 + sd + sway)); x += math.cos(th) * ds; z += math.sin(th) * ds; X.append(x); Z.append(z)
    r0 = q * AREA_EWW_E; ss = np.linspace(0, 1, m + 1); an = a + .30 * curl * ss + .04 * np.sin(ss * 6 + sd)
    pts = [gp(an[i], r0 - X[i], max(-2, Z[i])) for i in range(m + 1)]; rad = [max(1.3 if ss[i] < .8 else .8, w * (1 - ss[i] * g) ** .9 * (.62 + .45 * min(1, g * 1.5)) + .35 * math.sin(ss[i] * 11 + sd) ** 2) for i in range(m + 1)]
    k = [i for i in range(m + 1) if sink <= 0 or Z[i] > -1]; return [pts[i] for i in k], [rad[i] for i in k], [an[i] for i in k]


@lru_cache(None)
def area_eww_roots_fit():
    """the roots, each cut shorter until it stays clear of her (silhouette + 6 px) through its whole life"""
    Z = area_eww_kit().area_zone(); out = []
    for a, q, L, w, sd in AREA_EWW_ROOTS:
        while L >= 18:
            bad = False
            for g, c, wh in ((1, .25, 0), (1, .7, 0), (1, 1.05, 0), (.9, .6, 1.0), (.55, .1, 0)):
                for sw in (0, 1.6, 3.2, 4.8):
                    for (x, y), r in zip(*area_eww_rootpts((a, q, L, w, sd), g, c, wh, 0, sw)[:2]):
                        m = int(r) + 6
                        if Z[max(0, int(y) - m):int(y) + m + 1, max(0, int(x) - m):int(x) + m + 1].any(): bad = True; break
                    if bad: break
                if bad: break
            if not bad: break
            L -= 4
        if L >= 18: out.append((a, q, L, w, sd))
    return tuple(out)


def area_eww_roots(st, u):
    g = float(np.interp(u, (2.6, 3.6, 4.6, 11.0, 12.2, 14.3, 16.3), (0, .55, 1, 1, .9, .4, 0)))
    if g <= .04: return
    curl = float(np.interp(u, (2.6, 4.6, 7.0, 7.8, 11.0, 11.8), (0, .25, .35, 1.05, 1.0, .5))); whip = float(np.interp(u, (11.0, 11.6, 12.8, 14.8), (0, 1, .6, 0))); sink = float(np.interp(u, (12.2, 16.3), (0, 1)))
    back, front = Ink(), Ink()
    for R in area_eww_roots_fit():
        a, q, L, w, sd = R; pts, rad, an = area_eww_rootpts(R, g, curl, whip, sink, u * .9)
        if len(pts) < 2: continue
        I = front if math.sin(a) > 0 else back; I.strand(pts, rad, ((.10, .40),) if sd % 2 else ((.20, .50),), root=True)
        if g > .45:                                                     # two thin rootlets
            for k_, side in ((4, 1), (8, -1)):
                if k_ < len(pts) - 1: p0 = pts[k_]; o = (math.cos(an[k_] + side * 1.3) * 5, math.sin(an[k_] + side * 1.3) * 5 * K); I.strand([p0, (p0[0] + o[0] * .6, p0[1] + o[1] * .6 - 3), (p0[0] + o[0], p0[1] + o[1] - 2)], (max(1.0, rad[k_] * .5), .9, .6))
    ink(st.back, back, ROOT); ink(st.front, front, ROOT)


def area_eww_jetpath(j, t, L):
    """like jetpath: jet j of the throw out t frames after it, with length L: it rises out of the swamp at its foot and leans away from her"""
    a, r0, el, L0, w0, kind, lag = AREA_EWW_JETS[j]; t = t - 2 * lag; e = float(np.interp(t, np.arange(len(SP_EXT)), SP_EXT, left=0, right=0)) if t >= 0 else 0.0
    if e < .06: return None
    bend = min(.95, .25 + .13 * max(0, t)); Lh, Lz = L * e * math.cos(math.radians(el)), L * e * math.sin(math.radians(el)); s = np.linspace(0, 1, 14)
    R = r0 + Lh * s + bend * Lh * .55 * s * s; Z = Lz * s - bend * Lz * .42 * s * s - clamp((t - 4) / 5) * 6 * (1 - s); w = a + .10 * math.sin(j * 1.7 + .6 * t) * s
    pts = [(FX + math.cos(w[i]) * R[i], FY + math.sin(w[i]) * R[i] * K, max(-2.0, Z[i])) for i in range(len(s))]
    rad = w0 * (.55 + .45 * min(1, e * 1.4)) * (1 - s) ** .85 * (1 + .08 * np.sin(s * 17 - t * 1.4 + j)) + .55
    return pts, rad, (R[-1], Z[-1], a, Lh * (1 + bend * 1.1) / max(.3, e), Lz * (1 - bend * .84) / max(.3, e))


@lru_cache(None)
def area_eww_jets_fit():
    """the length of every jet, cut until it stays clear of her through its whole life (0 = left out)"""
    Z = area_eww_kit().area_zone(); out = []
    for j, J in enumerate(AREA_EWW_JETS):
        L = J[3]
        while L >= 16:
            bad = False
            for t in np.arange(0, 9, .5):
                P = area_eww_jetpath(j, t, L)
                if P is None: continue
                for (x, y, z), r in zip(P[0], P[1]):
                    m = int(r) + 2; yy = int(y - z)
                    if Z[max(0, yy - m):yy + m + 1, max(0, int(x) - m):int(x) + m + 1].any(): bad = True; break
                if bad: break
            if not bad: break
            L -= 4
        out.append(L if L >= 16 else 0)
    return tuple(out)


def area_eww_spout(st, u):
    """the last stage throws everything out: clay spikes and water jets lean out of the swamp all round, fling drops from their tips and melt back. -> spots where the drops land"""
    t0 = u - AREA_EWW_ST[3]; Ls = area_eww_jets_fit(); Tb, Tf = Tubes(.70), Tubes(.70); Iw, Ic = Ink(), Ink(); S = []
    for j, (a, r0, el, L0, w0, kind, lag) in enumerate(AREA_EWW_JETS):
        if not Ls[j]: continue
        P = area_eww_jetpath(j, t0, Ls[j])
        if P is not None: (Tf if math.sin(a) > 0 else Tb).rope(P[0], P[1], u, j, 2 if kind else 1)
        for k in range(2):                                              # drops torn off the tip fly on outward and fall
            tl = 1.2 + 1.1 * k + 2 * lag + .2 * (j % 2); t = t0 - tl; J0 = area_eww_jetpath(j, tl, Ls[j])
            if t < 0 or J0 is None: continue
            R0, Z0, a0, vh, vz = J0[2]; vh, vz = .13 * vh + .6 + .4 * k, .10 * vz + 1.2 - .5 * k; aa = a0 + (k - .5) * .3
            tt = (vz + math.sqrt(vz * vz + 2 * G_ * max(0, Z0))) / G_; vh = max(0.0, min(vh, (118 - R0) / tt)); z = Z0 + vz * t - G_ / 2 * t * t; R = R0 + vh * t
            if z > 0: (Iw if kind or k == 1 else Ic).drop(FX + math.cos(aa) * R, FY + math.sin(aa) * R * K - z, math.cos(aa) * vh, math.sin(aa) * vh * K - (vz - G_ * t), (2.0, 1.5)[k], 2.5 + vh * .4)
            else: R = R0 + vh * tt; S.append((FX + math.cos(aa) * R, FY + math.sin(aa) * R * K, (1.8, 1.4)[k], bool(kind or k == 1)))
    Tb.paint(st.back); Tf.paint(st.front); ink(st.debris, Ic, BOG); ink(st.debris, Iw, TEAL); return S


def area_eww_burst(d, f):
    E = area_eww_kit(); st = Stage(); st.mark('caster_feet', FX, FY); st.mark('release_point', *E.area_gpt(E.AREA_HIT[d.name], 33))
    if f < 4: return st
    u = f - 4.0; Er = float(np.interp(u, (0, 1, 2, 12, 20), (44, 80, AREA_EWW_E, AREA_EWW_E, AREA_EWW_EB)))
    dep = float(np.interp(u, (0, 1, 2, 3.2, 4.2, 7.0, 8.0, 11.0, 12, 16, 21), (2, 7, 9, 9, 13, 10, 14, 12, 5, 1.5, 0))); amp = float(np.interp(u, (0, 2, 11, 12, 18, 21), (4, 6, 6, 7, 4.2, 3.6)))
    z, on, water, foam = area_eww_whirl(Er, dep, area_eww_spin(u), amp, calm=float(np.interp(u, (0, 12, 21), (0, .2, 1))), surge=area_eww_surge(u, Er), lop=math.radians(E.AREA_HIT[d.name]), bulge=.07 * (.5 + .5 * math.cos(math.pi * min(1.0, u / 21))))
    if u >= 13: z = swellups(z, on, f - AREA_EWW_NB, AREA_EWW_BUBS)
    area_eww_swamp(st, z, on, water, WETB if u < .5 else BOG, foam, .55 if u < .5 else .80)
    area_eww_fling(st, _area_eww_flung(41, 26, 36, 60, 2.0, 4.0, 1.0), u + .3)
    for i, s in enumerate(AREA_EWW_ST[1:3]): area_eww_fling(st, _area_eww_flung(53 + i, 16, 32, 38, .8, 2.0, 1.0), u - s - 2.4)
    area_eww_roots(st, u)
    if u >= AREA_EWW_ST[3] - .5: spots(st, area_eww_spout(st, u), clamp((u - AREA_EWW_ST[3] - 6) / 3))
    Z = E.area_zone()
    for L in (st.back, st.front, st.debris, st.projectile): L.a[Z] = 0              # the last stray pixel of a drop never touches her
    ft = E.area_feetzone(); st.residue.a[ft] = 0; st.shadow.a[ft] = 0; st.ground.a[ft] = 0; return st


def area_eww_bog(f, k=None):
    """the bog that stays: it turns a third round per loop and bubbles (seamless); with k it sinks away: the water drains, the clay sinks and the stain fades"""
    st = Stage(); st.mark('caster_feet', FX, FY); T = f % AREA_EWW_NBOG
    if k is None: z, on, water, foam = area_eww_whirl(AREA_EWW_EB, 0, -2 * math.pi * T / AREA_EWW_NBOG, 3.6, calm=1.0); z = swellups(z, on, T, AREA_EWW_BUBS)
    else: z, on, water, foam = area_eww_whirl(AREA_EWW_EB, 0, -.16 * f, 3.6 * (1 - k), calm=1.0, shrink=.22 * k ** 1.5); z = z * (1 - .6 * k)
    area_eww_swamp(st, z, on, water, BOG, foam)
    if k is not None and k > .55:
        for L in (st.residue, st.ground): L.a[..., 3] = (L.a[..., 3] * max(0, (1 - k) / .45)).astype(np.uint8)
    st.residue.a[area_eww_kit().area_feetzone()] = 0; return st


def area_eww_draw(d, phase, f):
    E = area_eww_kit()
    if phase == 'cast': return E.area_cast(d, f, cols=(BOG[0], BOG[3], TEAL[3], TEAL[4], TEAL[5]), chips=BOG, w=7.0, e=E.area_gpt(E.AREA_HIT[d.name], 33))
    if phase == 'burst': return area_eww_burst(d, f)
    if phase == 'bog': return area_eww_bog(f % AREA_EWW_NBOG)
    return area_eww_bog(f, (f + 1) / AREA_EWW_NEND)


def area_eww_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': 104, 'radius_y_px': round(104 * K)}
    ev = {'cast': [(1, 'anticipation'), (4, 'release')], 'burst': [(4, 'impact', {'pull': True}), (4, 'first_contact'), (4, 'damage_pulse', {'pull': True}), (7, 'damage_pulse', {'pull': True}), (11, 'damage_pulse', {'pull': True}),
          (15, 'damage_pulse', {'throw_out': True}), (AREA_EWW_NB - 1, 'bog_settled')], 'bog': [], 'end': [(AREA_EWW_NEND - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'bog', 'bog': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval}
    if phase in ('cast', 'burst'): m.update(kiana_animation='cast_area', start_together_with=['burst' if phase == 'cast' else 'cast'], note='cast and burst share one clock with her area animation: frame 4 (222 ms) is the frame in which her arm comes down and the clay hits the ground; the game\'s area delay of 0.21 s meets it. The game then hits every 190 ms (frames 4, 7.6, 11.4, 15.2), always at radius 104 (EWW repeats): stages 1 - 3 pull foes in (a surge rolls in to her each time; roots rise on the second pull and grab on the third), stage 4 throws them out (the ring of clay spikes and water jets). She stands on a dry eye (ground radius 30) in the middle')
    if phase != 'cast': m.update(damage_radius_px=104, stage_frames_of_burst=[4, 7.6, 11.4, 15.2], painted_radius_px=AREA_EWW_E, bog_radius_px=AREA_EWW_EB, dry_eye_radius_px=AREA_EWW_EYE, depth={k: 'y_sorted' for k in ('back', 'front', 'debris')},
                                 mud_note='the game lays mud of radius 62 at stage 1 and four patches (radius 34, 60 px out) at stage 4; the bog painted here (radius 94 with the dry eye round her) covers both')
    return m


def area_eww_timeline(d):
    t0 = sum(AREA_EWW_PH['burst'][1]); t1 = t0 + 2 * AREA_EWW_NBOG * 70
    return {'len': t1 + AREA_EWW_NEND * 60 + 300, 'moments': [100, 180, 230, 300, 420, 520, 620, 800, 900, 1000, 1200, t0 + 500, t1 + 300], 'hero': [(0, 'cast_area'), (1000, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 0}, {'part': 'bog', 'at': t0, 'until': t1}, {'part': 'end', 'at': t1}]}
