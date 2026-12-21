"""FEW bow - the Steam Explosion arrow (tier 3): fire and water sealed in stone. While she draws, a faceted point of black volcanic stone sits on the arrow head (FEW's bomb, small):
its seams glow and pulse, water drips off it, steam boils off it and rises. On the release a puff of steam and hot drops burst off the point.
The arrow flies as that tumbling stone: water drips off it, a torn trail of steam stays behind (peach where it is hot, white and lilac when it cools).
Where it strikes, FEW's explosion, at the height of the arrow: light breaks out through the cracks, the core flashes white-yellow, the shell bursts - its plates are flung out on arcs,
a sphere of ash-steam billows up and out with fire inside, a low ring of steam runs over the ground, hot shards and scalding drops fly. The plates land and lie on a damp, scorched patch
with glowing cracks; wisps of steam rise from them; they cool and the patch dries. On a wall the stone shatters and steam bursts off it. The game moves the arrow (260 px/s)."""
from dirs import *
from contextlib import contextmanager
import FEW
from sim import rotm
from FW_bow import (sb_charge, sb_release, sb_flight, sb_start, sb_spray, sb_flash, sb_wall,
                    TIP, GRIP, Fly, FLY, STEP, fb_meta, fb_timeline, view)
from W_bow import wb_thin
from functools import lru_cache

ID, NAME, TIER = 'FEW', 'Steam Explosion', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 18, 12, 16, 12         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 80, True, 'any'), 'residue_end': (NE_, 60, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
KS, HIT, PK = 1.3, 14.0, .75                                           # size step of tier 3; the arrow strikes 14 px up; size of the plates against FEW's bomb


@contextmanager
def low():
    """FEW's explosion, set at the height where the arrow strikes"""
    z = FEW.Z0; FEW.Z0 = HIT
    try: yield
    finally: FEW.Z0 = z


def stone(lay, x, y, r, T, u=(1., 0.), n=N, heat=None, **kw):
    """the point of black volcanic stone: FEW's bomb, small, tumbling once a loop; its seams pulse"""
    a = 2 * math.pi * T / n; h = (.80 + .10 * math.sin(2 * math.pi * T / n * 2)) if heat is None else heat
    res = FEW.BOMB.draw(lay, x, y, r, rotm(.4 + a, .35 + .25 * math.sin(a), .25) @ FEW.BASE, h, apart=0.0, cols=FEW.ROCKC); FEW.sheen(lay, res)


def flight(st, d, f, off=(0, 0), **kw): sb_flight(st, d, f, off, k=KS, R=4.6, life=4.8, ndrops=3, orb=stone, glow=.18, **kw)


# ------------------------------------------------------------------------------------------------ the hit: FEW's area at bow size
# A vent blows under the foe: fire inside billowing steam, a hot, low bank of steam rolls out round it, and a small cluster of three basalt columns bursts up through the steam
# (FEW's area columns: faceted warm grey-brown, lit orange from below, glowing seams). They stand and cool while the steam climbs away torn, then crack at the foot and topple
# outward into five lit boulders with thin glowing lava cracks between them. The boulders lie (residue), the cracks cool to dark red, and the boulders sink back into the ground (residue_end).
A = FEW
TS, SB = 1.45, 1.0                                                     # the vent's steam runs 1.45 times as fast as in the area, and as big as the area's biggest vent
# each column: ground offset from the hit, width, height, lean, which way it leans and falls (deg; 90 = toward the viewer), frames after the burst it comes up, seed, its boulders (how far along, size), frame it topples
COLS = ((-13.0, -5.0, 10.0, 24., .14, -168, .50, 31, ((.36, .60), (.80, .50)), 7.6),
        (-2.0, -12.0, 11.0, 30., .09, -22, 1.10, 38, ((.30, .58), (.74, .50)), 8.6),
        (13.0, -4.0, 9.0, 20., .18, 52, 1.70, 45, ((.64, .70),), 7.0))
R0 = .30                                                               # the heat the boulders and the cracks keep while they lie (residue)
NONE = np.zeros((H, W), bool)


def cfoot(k): c = COLS[k]; return FX + c[0], FY + c[1], math.radians(c[5])


@lru_cache(None)
def rocks():
    """the boulders the columns break into: (column, ground x, ground y, size, seed, frame it lands)"""
    out = []
    for k, c in enumerate(COLS):
        bx, by, ps = cfoot(k); w, h = c[2], c[3]
        for j, (dd, sz) in enumerate(c[8]):
            e = .18 * math.sin(k * 2.1 + j * 1.7); D = h * dd; out.append((k, bx + math.cos(ps + e) * D, by + math.sin(ps + e) * D * K, clamp(w * sz, 5.2, 7.2), 600 + k * 5 + j, c[9] + 3 + .6 * j))
    return tuple(out)


def column(st, k, b, lay, foot):
    """column k: it bursts up through the steam with its seams glowing, stands lit from below and cools; then it cracks at its foot and topples outward (3 frames)"""
    gx, gy, w, h, lean, _, dl, sd, _, tt = COLS[k]; bx, by, ps = cfoot(k); bc = b - dl
    if bc < 0 or b >= tt + 3: return
    up = A.eout(clamp(bc / 1.4), 2); z = -h * (1 - up) + h * .06 * math.sin(math.pi * clamp(bc / 2.4)); heat = max(.32, 1.4 * math.exp(-bc / 6))
    q = clamp((b - tt) / 3)
    if b > tt - 1.2: heat = max(heat, .75 * clamp((b - tt + 1.2) / 1.2))      # it cracks at the foot before it falls
    phi = lean * (.4 + .6 * up) + 1.30 * q * q
    A.fewa_prism(lay, bx, by - z, w, h, phi, ps, heat, clamp(.62 + .45 * min(1, heat)) * (1 - .5 * q), sd, by + w / 2 * K * .8)
    if z > -h * .6: st.shade(bx + 2, by + 1, w * .8, w * .3, .30)
    st.pool(bx, by - 4, w * 1.4, A.fewa_GL, .15 * min(1, heat))
    if bc < 9:                                                         # steam boils round its foot as it comes up
        e = clamp(1 - bc / 9)
        for j in range(3): A.fewa_FW.fwa_add(foot[0], foot[1], bx + (j - 1) * w * .42, by + 1 + (j % 2), w * (.30 + .03 * bc), w * .22, .9 * e, .9 - .06 * bc)
    if bc < 6 and k != 2:                                              # a few hot chips fly when it bursts up
        r_ = np.random.default_rng(200 + k)
        for j in range(2):
            e_ = r_.uniform(-1.3, 1.3); V = r_.uniform(2.2, 3.4); vz = r_.uniform(3, 5); tq = bc + .4; zz = vz * tq - .9 * tq * tq
            if zz < 0: continue
            gx_, gy_ = bx + math.cos(ps + e_) * V * tq, by + math.sin(ps + e_) * V * tq * K
            A.simstone(st.at(gy_), gx_, gy_ - zz - h * .5, 1.7 + .3 * j, rotm(tq + j, tq * .7, j), 500 + k * 3 + j, cols=A.fewa_STONE, flat=.6, long=1.2, crack=A.HOTS[1], edge=A.fewa_STONE[5])


def bheat(b, tb): return R0 + (.95 - R0) * math.exp(-(b - tb) / 1.5)


def boulders(st, b, heat=None, sink=None):
    """the fallen columns lie as boulders lit like the columns, their cracks hot at first; sink(k) = how far each has sunk back into the ground"""
    for k, x, y, sz, sd, tb in sorted(rocks(), key=lambda q: q[2]):
        if b < tb: continue
        q = b - tb; zz = max(0., 4 * math.sin(math.pi * clamp(q / 2.2)) * (1 - clamp(q / 2.2))); sk = sink(k) if sink else 0.
        if sk >= 1: continue
        ht = bheat(b, tb) if heat is None else heat(k); M = rotm(.5 + k * .9 + sd * .3, .4 * math.sin(sd), 1.1 + sd * .7)
        A.simstone(st.at(y), x, y - zz - sz * .45 + sz * 1.5 * sk, sz, M, sd, cols=A.fewa_STONE, flat=.66, long=1.15, crack=A.fewa_hc(ht + .15), edge=A.fewa_STONE[5], clip=_gy <= y + sz * .35)
        if sk < .3: st.shade(x + 1.5, y + 1, sz * 1.1, sz * .45, .30 * (1 - sk / .3))
        if ht > .2: st.pool(x, y - 2, sz * 2.4, A.fewa_GL, .10 * ht * (1 - sk))


def ground(st, b, heat=None, sink=None, dry=0.):
    """damp, lightly scorched ground; while the vent blows, short pressure cracks run out of it to the columns; where a column fell, the ground splits along it in glowing lava cracks"""
    G = st.ground; dd = np.hypot(_gx - FX, (_gy - FY + 2) / K); n = A.wavp(97, _gx / 6, _gy / 5, 75, 90); g = clamp(b / 3)
    G.alpha = .18 * (1 - dry); G.put(A.isl((dd < (30 * (.5 + .5 * g) + 3 * n)) & (b >= 0), 10), A.WET); G.alpha = .26 * (1 - dry); G.put(A.isl(dd < (9 + 2.2 * n) * g, 8), A.ROCKC[1])
    pf = clamp(1 - (b - 6) / 5); G.alpha = pf; G.put(dd < 3.2 * clamp(1 - b / 12), A.ROCKC[0]); G.put(dd < 2.0 * clamp(1 - b / 7), A.HOTS[1]); G.alpha = 1.
    if 0 <= b < 11:                                                    # the pressure cracks to the columns
        r_ = np.random.default_rng(71); hv = 1.25 * math.exp(-b / 3) if b < 9 else 0
        for k in range(len(COLS)):
            bx, by, _ = cfoot(k); P = A.jag(r_, (FX, FY), (bx, by), 4, .9); A.fewa_hot(G, P, hv, 2, clamp(1 - (b - 8) / 3))
    for k, c in enumerate(COLS):
        tb = c[9] + 3; sk = sink(k) if sink else 0.
        if b < tb - 1.6 or sk >= 1: continue
        bx, by, ps = cfoot(k); r_ = np.random.default_rng(700 + k); gg = clamp((b - tb + 1.6) / 2.6); ht = (R0 + (1.2 - R0) * math.exp(-(b - tb) / 2.0)) if heat is None else heat(k)
        for e, L, wd in ((.95 + .1 * math.sin(k), c[3] * .62, 2), (-.90, c[3] * .50, 2), (.45, c[3] * .40, 1)):
            a_ = ps + e; L *= gg; x0, y0 = (bx, by) if wd > 1 else (bx + math.cos(ps) * c[3] * .52, by + math.sin(ps) * c[3] * .52 * K)
            P = A.jag(r_, (x0, y0), (x0 + math.cos(a_) * L, y0 + math.sin(a_) * L * K), max(3, int(L / 3.5)), .9)
            A.fewa_lava(G, P, ht if wd > 1 else ht * .85, wd, 1 - sk)
        if ht > .2: st.pool(bx + math.cos(ps) * c[3] * .4, by + math.sin(ps) * c[3] * .4 * K, 14, A.fewa_GL, .12 * ht * (1 - sk))


def vent(Bk, Fr, b, x0=FX, y0=FY, s=SB):
    """FEW's area vent at bow size: fire inside a ball of steam bursts up and out, a column climbs from it, then it lets go and climbs away as a torn veil;
    a hot, low bank of steam rolls out round it over the ground, lit orange from under. Bk, Fr = (D, Hm, Tm, Fh, Sc) behind / in front of the foe"""
    tb = b * TS
    if tb < 0: return
    hot = clamp(1 - tb / 3.0); e = 1 - math.exp(-tb / 1.7); fade = 1 - clamp((tb - 4) / 6); add = A.fewa_FW.fwa_add
    if fade > 0:
        for j, (so, su) in enumerate(A.fewa_BILL):
            a = j * 2.39996 + .9; r = (2 + 9 * e) * so * s; z = (4 + 17 * e * su) * s + 1.2 * tb; R = (2.0 + 4.0 * e) * s * (.75 + .3 * so)
            fr = math.sin(a) > .2; D, Hm, Tm, Fh, Sc = Fr if fr else Bk; X, Y = x0 + math.cos(a) * r, y0 + math.sin(a) * r * K - z; R *= .85 if fr else 1.
            add(D, Hm, X, Y, R, R * .92, (.75 if fr else .95) * fade, 1.30 - .20 * tb - .28 * su, 0., Tm, clamp((tb - 3) / 6))      # the high lobes cool first: grey-white over an orange-lit foot
            if hot > 0: add(Fh, Sc, X, Y + R * .1, R * .74, R * .68, hot * (1.15 - .3 * su), 0.)
    D, Hm, Tm = Bk[:3]
    if 2 <= tb < 13:                                                   # the column
        g = A.eout(clamp((tb - 2) / 5), 2); tq = clamp((tb - 8) / 5); zt = 44 * s * (.35 + .65 * g)
        for j in range(6):
            q = (j + .5) / 6; z = 6 * s + zt * q * (1 + .5 * tq); w = (2.4 + 2.8 * q) * s * (1.0, .8, 1.15, .9, 1.05, .85)[(j + 1) % 6]
            add(D, Hm, x0 + 2.0 * math.sin(z / 8 + tb * .6 + 1), y0 - z, w, w * (1 + .8 * tq), .85 * (1 - .65 * tq) * clamp((tb - 2) / 1.5), 1.15 - .7 * q - .05 * tb, 0., Tm, tq)
    if 9 <= tb < 24:                                                   # the veil, gone when the residue begins
        v = clamp((tb - 9) / 15); b0 = 12 * s + 40 * s * v; L = min(30 * s * (1 + .8 * v) + 8, 100 - b0); vf = 1 - clamp((tb - 18) / 5.5)
        for j in range(6):
            f_ = (j + .5) / 6; z = b0 + L * f_
            add(D, Hm, x0 + (2 + 8 * v) * f_ * f_ + 2 * math.sin(3 * f_ + tb * .4 + 1), y0 - z, 3.6 * s * (1 - .3 * f_) * (1 - .3 * v), L / 6 * 1.05, .85 * min(1, (tb - 9) / 2) * (1 - .25 * f_) * (1 - .7 * v * v) * vf, -.2, 0., Tm, .35 + .65 * v)
    if tb < 5:                                                         # the collar it throws out along the ground
        for j in range(5):
            a = j * 2 * math.pi / 5 + 1; r = (4 + 3.4 * tb ** .8) * s; R = (3.0 + 1.0 * tb) * s * (1 - clamp((tb - 2.5) / 2.5)); D, Hm = (Fr if math.sin(a) > 0 else Bk)[:2]
            if R > 1.2: add(D, Hm, x0 + math.cos(a) * r, y0 + math.sin(a) * r * K - R * .5 - .6 * tb, R * 1.5, R * .85, .85, 1.1 - .15 * tb, math.atan2(math.cos(a) * K, -math.sin(a)))
    lv = A.eout(clamp((b - .6) / 2.2), 2); bf = clamp((b - 7) / 6); cool = clamp((b - 4) / 6); roll = clamp(b / 12)      # the low bank: hot at its foot, it rolls outward and thins
    if lv > 0 and bf < 1:
        for j in range(18):
            a = (j + .5) / 18 * 2 * math.pi + .1 * math.sin(j * 1.3); sn, cs = math.sin(a), math.cos(a); pr = clamp(.30 + .75 * (.5 + .5 * math.sin(2 * a + 1.3)) * (.6 + .4 * math.sin(5 * a + .7)))
            D, Hm, Tm = (Fr if sn > .25 else Bk)[:3]; r = 15 + 9 * roll + 2.5 * math.sin(3 * a + j); hg = (3 + 6 * lv) * (1 + .6 * max(0., -sn)) * (1 - .45 * max(0., sn))
            s_ = (3.6 + 1.6 * lv) * (.85 + .3 * ((j * 7) % 5) / 4); k_ = (.55 + .4 * lv) * (1 - bf) * pr; X, Y = FX + cs * r, FY + sn * r * K
            if k_ < .05: continue
            add(D, Hm, X, Y - 2, s_ * 1.35, s_ * .55, k_ * .9, 1.45 - .6 * cool, math.atan2(cs * K, -sn), Tm, .8 * bf)                    # its hot foot
            add(D, Hm, X + 2 * roll * cs, Y - hg - 1 + 1.5 * math.sin(b * .9 + j), s_ * 1.05, s_ * .8, k_ * .8, .55 - .3 * cool, 0., Tm, .3 + .7 * bf)      # its top


def wisps(st, T, stop=None, g=1.0):
    """thin, open ribbons of steam rise off the hot boulders, lean, thin out and are gone: grey-white, peach at the foot where the hot stone lights them (one loop = NF frames)"""
    spots = [(x, y - sz * 1.1) for _, x, y, sz, _, _ in rocks()]; F = [np.zeros((H, W), np.float32) for _ in range(6)]
    for i, age, life, r in cyc(T, NF, 4, (11, 14), 55, None, stop):
        k = age / life; x, y = spots[(i * 3) % len(spots)]; sg = 1 if i % 2 else -1; a = g * math.sin(math.pi * min(1, (k + .05) ** .8)) ** .9; z0, L = 2 + 12 * k, 9 + 18 * k
        D, Hm, Tm = F[:3] if y < FY - 4 else F[3:]
        for j in range(7):
            f_ = (j + .5) / 7; z = z0 + L * f_
            A.fewa_FW.fwa_add(D, Hm, x + sg * (1 + 6 * k) * f_ * f_ + 1.2 * math.sin(3 * f_ + 5 * k + i), y - z, 2.3 * (1 - .30 * f_) * (1 - .2 * k), L / 7 * 1.15, .95 * a * (1 - .3 * f_), .62 * (1 - f_) * (1 - .5 * k), 0., Tm, .40 + .55 * k)
    if F[0].max() < .2 and F[3].max() < .2: return
    u, v = _gx / 9, _gy / 9 + T / NF * 8; mx, my = np.float32(_gx + 2.0 * A.wavp(66, u, v, 40, 8)), np.float32(_gy + 1.5 * A.wavp(67, u, v, 40, 8))
    F = [cv2.remap(q, mx, my, cv2.INTER_LINEAR) for q in F]
    for lay, (D, Hm, Tm) in ((st.back, F[:3]), (st.front, F[3:])):
        if D.max() > .2: A.fewa_FW.fwa_vapour(lay, D, Hm, Tm=Tm)


def impact(st, f):
    """0 light breaks out of the cracks of the stone, the core flashes; 1 the stone bursts: a white-hot flash, fire inside steam bursts up and out of a vent under the foe, a hot bank of steam
    rolls out round it, hot shards and scalding drops fly; 1 - 3 three basalt columns burst up through the steam, lit orange from below; 3 - 7 they stand and cool, the steam climbs away
    in a torn column; 7 - 11 they crack at the foot and topple outward into five boulders with glowing lava cracks between them; 12 - 17 the cracks cool, the veil thins away, wisps rise"""
    b = f - 1
    if b < 0:
        with low(): A.rays(st, 0); stone(st.projectile, FX, FY - HIT, 4.6 * KS, 0, heat=1.9); A.core(st, 0)
        st.pool(FX, FY, 34, A.fewa_GL, .36); st.pool(FX, FY, 20, A.fewa_GW, .20); return
    ground(st, b)
    if b < 8: st.pool(FX, FY, 40 * (.7 + .1 * min(b, 3)), A.fewa_GL, (.40, .52, .44, .34, .26, .18, .12, .08)[b])
    if b < 3: st.pool(FX, FY - 8, 26, A.fewa_GW, (.24, .15, .08)[b])
    if b < 2: A.fewa_star(st, FX, FY - HIT, (12, 15)[b], b)
    A.fewa_scald(st, FX, FY - 6, 1.0, b, 1, NONE, 12)
    Bk, Fr = [tuple(np.zeros((H, W), np.float32) for _ in range(5)) for _ in range(2)]; vent(Bk, Fr, b); tb = b * TS
    if b < 9: st.shade(FX, FY + 2, 22 + 2 * b, 8 + b, .20 * (1 - b / 9))
    for lay, (D, Hm, Tm, Fh, _), back in ((st.back, Bk, True), (st.front, Fr, False)):
        if D.max() > .2:
            Dt = A.fewa_FW.fwa_tear(D, tb, .30 + .05 * min(tb, 20), .14 * clamp((tb - 2) / 4)); A.fewa_FW.fwa_vapour(lay, Dt, Hm, Tm=Tm); A.fewa_fire(lay, Fh, tb, A.blur(Dt, .9) > .24)
        foot = (np.zeros((H, W), np.float32), np.zeros((H, W), np.float32))
        for k in sorted(range(len(COLS)), key=lambda k: COLS[k][1]):
            if (COLS[k][1] < 0) == back: column(st, k, b, lay, foot)
        if foot[0].max() > .2: A.fewa_FW.fwa_vapour(lay, A.fewa_FW.fwa_tear(foot[0], tb, .2), foot[1])
    boulders(st, b)
    if b >= 9: wisps(st, NF + (b - (NI - 2)) * 50 / 80, None, clamp((b - 9) / 5))


def residue(st, f, end=False):
    """the boulders lie in the damp, scorched patch, their cracks and the lava cracks between them glow and slowly pulse, wisps of steam rise (loop);
    residue_end: the cracks cool to dark red and go out, the boulders sink back into the ground, the patch dries"""
    e = (f + 1) / NE_ if end else 0.0; B = NI - 2 + 99
    pulse = lambda k: R0 * (1 + .14 * math.sin(2 * math.pi * f / NF + k * 2.1)) if not end else R0 * clamp(1 - e / .55) ** 1.3
    sink = (lambda k: clamp((e - .32 - .07 * k) / .52) ** 1.2) if end else None
    ground(st, B, pulse, sink, dry=e ** 1.2 if end else 0.); boulders(st, B, pulse, sink)
    if not end: st.pool(FX, FY, 28, A.fewa_GL, .06 * (1 + .3 * math.sin(2 * math.pi * f / NF)))
    wisps(st, f if not end else NF + f * 60 / 80, None if not end else NF, 1. if not end else 1 - .08 * f)
    if end: wb_thin(st)


def wall(st, d, f):
    """the stone shatters on the wall: steam bursts off it, hot chips drop down the wall"""
    sb_wall(st, d, f, KS, n=10, seed=41, frames=NW_, ndrops=5, hot=1.3)
    if f < 2: sb_flash(st.impact, FX, FY - FLY, (9, 6)[f], (FEW.HOTS[2], FEW.HOTS[3], FEW.HOTS[4]))
    r = np.random.default_rng(43); sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0
    for i in range(7):                                                 # chips of the stone: off the wall, back toward the shot, then down
        a = r.uniform(0, 2 * math.pi); v = r.uniform(1.5, 3.5); t = f + r.uniform(0, .5); x = FX + math.cos(a) * v * t * sx - d.dx * 1.5 * t; y = FY - FLY + math.sin(a) * v * t * .6 - d.dy * t + .45 * t * t
        if y < FY + 2 and t < 9: s = (2.6, 2.0, 1.6)[i % 3]; FEW.simstone(st.debris, x, y, s, rotm(a, t * .7, .3), 50 + i, cols=FEW.ROCKC, flat=.55, long=1.2, crack=FEW.HOTS[1] if t < 5 else FEW.ROCKC[0], edge=FEW.SHEEN)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        if phase == 'charge': sb_charge(st, d, f, k=KS, puffs=6, orb=stone, R=3.6, rise=13., glow=.12, drip=3)
        else: sb_release(st, d, f, k=KS, n=11, reach=28., drops=12, glow=.34)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(6); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else sb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - HIT); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    return st


NEXT = {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'vent_blows'), (2, 'columns_rise'), (8, 'columns_topple'), (12, 'boulders_land')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 46)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
