"""IEW - Slush Rock on the sword (tier 3). The kit of IE_sword in the wet snow, grit, brown rock and ice of the approved IEW.
The sheath is packed with wet snow, a brown rock, a block of ice and a second rock stuck in it; every swing throws the widest crescent of slush: pale blue grey, clumps of white wet snow,
a lumpy edge, a dark wet underside, brown rocks, blocks of ice and clods of slush riding it that fly off and burst, powder snow tearing off its tail.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) slaps a clod of slush onto the foe; it splashes up in a few uneven plumes, freezes, cracks into chips (radius 38).
The heavy third blow (radius 56; the game lays its own field of mud there, radius 42) is the original's: a mass of slush slams down, splashes up in uneven plumes of wet snow, heavier on the far side,
wet lumps tear off their points, some fold over; it freezes from the bottom up in those shapes into blue ice, glints, cracks and bursts into blocks of ice that fly out and lie round a pool of dirty slush; then all of it sinks and melts.
It has its own look beside IEE and IIE: no grey rock, no crystal cluster; white wet snow that turns to blue ice.
Blows keep 6 px off her whole outline; behind her (N, NE, NW) they are drawn beside her (IE_sword's ier_place)."""
from dirs import *
from E_sword import module
from IE_sword import IceRock, ier_place, WHITE
from III import COLD as GLOW, puffs, CROSS
from ILL import glint
from sim import stone as iews_stone3, rotm, _gx, _gy
from WWW import Suds, View, isl, shift, edge, flat
from IEW import SNOWB, GRITS, ROCKC, ICEC, POW, SLG, INK as IEWS_INK, WHT, area_clods

IEWS_VW = View(Dir('E'), 0)                                               # true px round the point of the blow: U to the right, V toward us, Z up
IEWS_WET = list(SNOWB[2:])                                                # wet snow: white with clean blue shadows
IEWS_ICE = list(ICEC[0:5])                                                # the same snow frozen: deep blue ice
IEWS_GRIT = list(GRITS[1:])
IEWS_TN = [IEWS_INK, SLG[0], SLG[1], SLG[2], SLG[3], SLG[4], hx('#f6faff'), WHT]       # slush, dark -> white

# a splash: plumes used, ring radius from / to, tallest plume, blob radius at the foot / at the point, frames: begins, rises, freezes from, freezing takes, bursts; block size, pool radius, seed, size
IEWS_BIG = ((0, 1, 2, 3, 4, 5, 6, 7, 8), 7.0, 24.0, 50.0, 6.2, 2.2, 1, 4, 7, 3, 13, 5.0, 40.0, 3, 1.0)
IEWS_SMALL = ((0, 1, 2, 4, 6, 7, 8), 4.0, 11.0, 21.0, 3.4, 1.4, 0, 3, 4, 2, 8, 2.6, 17.0, 11, .5)
# the plumes: angle from the way of the blow (deg), height, width, lean outward (rad), how far it folds over (rad at its point). Heavier on the far side, small and few toward her
IEWS_PL = ((0, 1.00, 1.30, .20, .35), (36, .72, 1.05, .40, 1.9), (66, .50, .80, .58, .2), (108, .34, .72, .72, 1.6), (160, .20, .58, .45, 0.0),
           (-146, .27, .66, .62, .3), (-97, .45, .92, .50, 1.7), (-57, .68, 1.18, .30, .1), (-22, .86, .94, .14, 1.3))


def iews_toward(d, a, w=.9):
    """does the screen angle a (from the blow) point back at her?"""
    b = math.atan2(-d.dy, -d.dx); return abs((a - b + math.pi) % (2 * math.pi) - math.pi) < w


@lru_cache(None)
def iews_plumes(P, dn):
    """the plumes of one splash in one direction: world angle, height, width, lean, fold, ring radius, block: speed out, speed up, spin"""
    use, *_, seed, sc = P; d = Dir(dn); af = math.atan2(d.dy / K, d.dx); T = []
    for i in use:
        o, hf, wf, ln, fo = IEWS_PL[i]; r = np.random.default_rng(seed * 100 + i)
        T.append((af + math.radians(o + r.uniform(-7, 7)), hf * r.uniform(.94, 1.06), wf, ln + r.uniform(-.06, .06), fo, r.uniform(.86, 1.14), r.uniform(2.2, 3.8), r.uniform(2.0, 3.6), r.uniform(0, 6.28), i))
    return T


def iews_line(R, L, th0, kap, n):
    """the middle line of a plume: from its foot on the ring, bending outward by kap over its length: [(share, radius, height)]"""
    out, rad, z = [], R, 0.0
    for j in range(n + 1):
        u = j / n; out.append((u, rad, z)); th = th0 + kap * (u + .5 / n) ** 2; rad += math.sin(th) * L / n; z += math.cos(th) * L / n
    return out


def iews_shape(P, pl, f):
    """the plume at frame f, held still once it has frozen: its middle line and its length"""
    use, r0, r1, H, rb, rt, t0, rise, fr, fl, br, bs, Rp, seed, sc = P; a, hf, wf, ln, fo, rr, *_ = pl
    fm = min(f, fr + fl * .6); p = clamp((fm - t0) / rise); L = H * hf * (back(p, 1.3) if p > 0 else 0.0); R = (r0 + (r1 - r0) * (1 - (1 - p) ** 2)) * rr
    kap = .2 + fo * smooth(fm, t0 + rise * .6, t0 + rise * .6 + 4)
    n = max(3, int(math.ceil(L / (rb * wf * .42 + 1))))
    return iews_line(R, L, ln, kap, n), L, R


@lru_cache(None)
def iews_poolmap(Rp, seed):
    """the pool of dirty slush the splash leaves: blue grey, a brown splat of grit in its middle, pockmarks, a lit lip and a dark wet side at its edge"""
    dx, dy = _gx - FX, (_gy - FY) / K; Rr = np.hypot(dx, dy); A = np.arctan2(dy, dx); v = A / (2 * math.pi) * 10
    body = Rr < Rp + 3.5 * wavp(seed, v, Rr / 9, 10, 32) + 1.5 * wavp(seed + 1, _gx / 6, _gy / 4, 32, 32); body = isl(body, 20)
    lay = Lay(); T = .55 + .14 * wavp(seed + 2, _gx / 10, _gy / 7, 32, 32) + .06 * wavp(seed + 3, _gx / 4, _gy / 3, 32, 32) + .18 * smooth(Rr, Rp - 9, Rp)
    flat(lay, body, np.clip(T, .02, .98), SLG[0:5], .5, 10)
    grit = body & ((wavp(seed + 4, _gx / 9, _gy / 6, 32, 32) > .55) | (Rr < Rp * .30 + 2 * wavp(seed + 5, v * 2, Rr / 5, 20, 32)))
    flat(lay, grit, np.clip(T - .1 + .1 * (Rr / Rp), .02, .98), GRITS[1:5], .6, 6)
    r = np.random.default_rng(seed + 6)
    for i in range(int(Rp / 3)):                                          # pockmarks where clods fell
        e, q = r.uniform(0, 6.283), r.uniform(Rp * .35, Rp - 5); x, y = FX + math.cos(e) * q, FY + math.sin(e) * q * K; s = r.uniform(1.2, 2.4) * (.6 + .4 * Rp / 40)
        if body[int(y), int(x)]: lay.disc(x, y + 1, s + .7, s * .6 + .5, SLG[4]); lay.disc(x, y, s, s * .55, SLG[0])
    lay.put(edge(body, 0, -1), SLG[5]); side = shift(body, 0, 1) & ~body; lay.put(side, SLG[0]); lay.put(shift(body, 0, 2) & ~body & ~side, IEWS_INK)
    return lay.a.copy(), Rr


def iews_pool(st, P, reach, gone=0.0):
    A, Rr = iews_poolmap(P[12], P[13]); on = (A[..., 3] > 0) & (Rr < reach)
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 5 * wavp(P[13] + 9, _gx / 11, _gy / 8, 32, 32); on &= e > -5 + (e.max() + 5) * gone ** .8; on = isl(on, 12)
    st.ground.a[on] = A[on]


def iews_blobs(lay, B, kinds=(IEWS_WET, IEWS_ICE, IEWS_GRIT)):
    """B = [(U, V, Z, r, kind)]: one body of round lumps, each lump wet snow, ice or grit; the nearest lump shows"""
    S = [Suds(IEWS_VW) for _ in kinds]
    for U, V, Z, r, k in B: S[k].add(U, V, Z, r)
    M = [s_.mask(isle=3) for s_ in S]; N = np.stack([np.where(m, s_.near, -1e5) for m, s_ in zip(M, S)]); w = N.argmax(0); allm = np.zeros_like(M[0])
    for k, (m, s_) in enumerate(zip(M, S)):
        m = m & (w == k); allm |= m
        if m.any(): s_.draw(lay, m, kinds[k], .5, 3)
    lay.put(cv2.dilate(allm.astype(np.uint8), CROSS).astype(bool) & ~allm & ~lay.on(), IEWS_INK)
    return allm


def iews_splash(st, d, f, P, gone=0.0):
    """the slush comes down and splashes up in uneven plumes, heavier on the far side; wet clumps tear off their points, some fold over as they fall;
    it freezes from the foot up in the shapes it had, glints, cracks and bursts into blocks of ice round a pool of slush; gone 0..1: it sinks and melts"""
    use, r0, r1, H, rb, rt, t0, rise, fr, fl, br, bs, Rp, seed, sc = P; T = iews_plumes(P, d.name); q = clamp((f - fr) / fl) if f >= fr else 0.0
    iews_pool(st, P, Rp * clamp((f - t0 + 1.5) / (rise * .8)), gone)
    if q > 0 and f < br + 2: st.pool(FX, FY, r1 + 6 * sc, GLOW, .22 * q * (1 - clamp((f - br) / 2)))
    if f < t0 + 1:                                                        # the slush comes down: a ball of wet snow and grit, then it flattens
        B = []
        if f < t0: z = 8 * sc; B += [(0, 0, z + 6 * sc, 9 * sc, 0), (-3 * sc, 2 * sc, z + 3 * sc, 6 * sc, 2), (4 * sc, -1, z + 8 * sc, 5 * sc, 0)]
        else: B += [(math.cos(pl[0]) * r0 * .7, math.sin(pl[0]) * r0 * .7, 1, rb * pl[2], 2 if j % 3 == 0 else 0) for j, pl in enumerate(T)] + [(0, 0, 3 * sc, rb * 1.4, 0)]
        st.shade(FX, FY + 1, 12 * sc, 5 * sc, .35); iews_blobs(st.front, B)
    if t0 <= f < br:                                                      # the plumes
        Bb, Bf = [], []
        for pl in T:
            a, hf, wf, ln, fo, rr, vo, vz, sp, i = pl; line, L, R = iews_shape(P, pl, f); ca, sa = math.cos(a), math.sin(a); tg = (-sa, ca)
            for j, (u, rad, z) in enumerate(line):                        # a sheet of wet snow, wide at its foot, narrowing, ragged at its edges
                r = max(rt * .8, rb * wf * (1 - .55 * u) * (1 + .2 * math.sin(u * 7.3 + i * 1.9))); W = rb * wf * max(0.0, 1.05 - 1.1 * u) * (1 + .3 * math.sin(u * 4.7 + i)); k = 1 if u < q * 1.35 - .2 else 0
                for m_, (o, rk) in enumerate(((-1, .78), (0, 1.0), (1, .74))):
                    if o and W < r * .45: continue
                    w_ = o * W * (1 + .15 * math.sin(j * 2.1 + i + m_)); kk = 2 if (u == 0 and (i + m_) % 3 == 0) else k
                    (Bb if sa < 0 else Bf).append((ca * rad + tg[0] * w_, sa * rad + tg[1] * w_, z, r * rk, kk))
                if j % 2 == 1 and u < .9:                                 # spray standing off its edge
                    o = 1 if (j // 2 + i) % 2 else -1; w_ = o * (W + r * .75); (Bb if sa < 0 else Bf).append((ca * rad + tg[0] * w_, sa * rad + tg[1] * w_, z + r * .35, r * .38, k))
            if L > 3 and f < fr + fl * .6:                                # its point breaks up into wet lumps of different sizes
                u, rad, z = line[-1]; k = 1 if q > .8 else 0; rr_ = rt * (1.5 + .35 * (i % 3)) * (1.25 if sc > .8 else 1.0)
                for o, dr, dz, rk in ((-1.0, .3, .5, .55), (.8, .7, 1.5, .70), (.25, 1.6, -.3, .45), (1.5, -.2, -.9, .38), (-1.6, 1.1, 1.9, .30))[:3 + i % 3]:
                    (Bb if sa < 0 else Bf).append((ca * (rad + dr * rr_) + tg[0] * o * rr_, sa * (rad + dr * rr_) + tg[1] * o * rr_, z + dz * rr_, rr_ * rk, k))
        for j, pl in enumerate(T):                                        # a low ragged wall joins plumes that stand close; elsewhere the ring is open
            pn = T[(j + 1) % len(T)]; da = (pn[0] - pl[0] + math.pi) % (2 * math.pi) - math.pi
            if abs(da) < math.radians(52):
                for m_ in (1, 2):
                    a2 = pl[0] + da * m_ / 3; c2, s2 = math.cos(a2), math.sin(a2); _, _, R = iews_shape(P, pl, f); h2 = H * min(pl[1], pn[1]) * .28 * clamp((f - t0) / rise)
                    for u in (0, .5, 1): (Bb if s2 < 0 else Bf).append((c2 * (R + .3 * h2 * u), s2 * (R + .3 * h2 * u), h2 * u, rb * (1 - .35 * u) * (.8 + .15 * m_), 1 if u < q * 1.35 - .2 else 0))
        st.shade(FX, FY + 1, r1 + 8 * sc, (r1 + 8 * sc) * K * .8, .30)
        iews_blobs(st.back, Bb); iews_blobs(st.front, Bf)
        if q >= 1 or f >= br - 2:                                         # frozen: glints on the uneven points, white cracks before it bursts
            for pl in T:
                a, *_, i = pl; line, L, R = iews_shape(P, pl, f); lay = st.back if math.sin(a) < 0 else st.front
                if L < 4: continue
                u, rad, z = line[max(1, int(len(line) * .8))]; x, y, _ = IEWS_VW(math.cos(a) * rad, math.sin(a) * rad, z)
                if (i + int(f)) % 3 == 0: glint(lay, x, y, 2 if f >= br - 1 else 1, WHT)
                if f >= br - 1 and i % 2 == 0:
                    _, rad2, z2 = line[max(0, int(len(line) * .3))]; x2, y2, _ = IEWS_VW(math.cos(a) * rad2, math.sin(a) * rad2, z2); lay.line([(x, y), ((x + x2) / 2 + 1.5, (y + y2) / 2), (x2, y2)], WHT, 1)
    if f < fr + 2:                                                        # wet clumps torn off the points: lumps of two or three, turning as they fly, gone where they land
        C = []
        for pl in T:
            a, hf, wf, ln, fo, rr, vo, vz, sp, i = pl
            for j in range(2 if hf > .4 else 1):
                tl = t0 + rise * .65 + .7 * j + .35 * (i % 3); e = f - tl
                if e <= 0: continue
                line, L, R = iews_shape(P, pl, tl); u, rad, z = line[-1]; th = ln + .25 + fo * .4; ks = .5 + .5 * sc
                rad += (math.sin(th) * 1.6 + .5 * j) * e * ks * 2; z += (math.cos(th) * 2.4 - .7 * e) * e * ks * 2 - j * 2
                if z <= 0: continue
                for m_, (dx_, dz_, rk) in enumerate(((0, 0, 1.0), (1.5, .6, .62), (-1.1, 1.0, .45), (.6, -1.3, .35))[:2 + (i + j) % 3]):
                    c, s_ = math.cos(sp + 1.4 * e + m_), math.sin(sp + 1.4 * e + m_); C.append((math.cos(a) * (rad + dx_ * c * ks * 1.6), math.sin(a) * (rad + dx_ * c * ks * 1.6) + dx_ * s_, z + dz_ * s_ * ks * 1.6, rt * rk * (1.25 + .35 * j) * (1.0 if sc > .8 else 1.2), 0 if (i + j) % 4 else 2))
        if C: iews_blobs(st.debris, C)
    if f >= br:                                                           # it bursts: blocks of ice fly out from the plumes and lie round the pool
        e = f - br; sink = smooth(gone, .2, 1.0)
        for pl in T:
            a, hf, wf, ln, fo, rr, vo, vz, sp, i = pl; line, L, R = iews_shape(P, pl, br - 1)
            for n_, uq in enumerate((.3, .72)):
                if n_ == 1 and (L < 18 or sc < .8): continue
                _, rad0, z0 = line[min(len(line) - 1, int(round(uq * (len(line) - 1))))]
                vo_ = vo * (1 + .25 * n_) * (.3 if iews_toward(d, a) else 1) * (.55 + .45 * sc); g = 1.1; vz_ = vz * (.55 + .45 * sc)
                tl = (vz_ + math.sqrt(vz_ * vz_ + 2 * g * z0)) / g; t = min(e, tl); z = max(0.0, z0 + vz_ * t - .5 * g * t * t)
                rad = rad0 + vo_ * t + (min(e - tl, 1.5) * vo_ * .3 if e > tl else 0); ca, sa = math.cos(a + .1 * n_), math.sin(a + .1 * n_)
                s = bs * (.55 + .45 * wf) * (.75 if n_ else 1) * (1 - .55 * sink); x, y, _ = IEWS_VW(ca * rad, sa * rad, z - sink * s * .8); gx, gy, _ = IEWS_VW(ca * rad, sa * rad, 0)
                if s < 1.0: continue
                st.shade(gx, gy + 1, s * 1.2, s * .45, .32 * (1 - gone)); lay = st.debris if z > 1 else st.at(gy)
                iews_stone3(lay, x, y - s * .5, s, rotm(sp + 1.1 * t, .5 + .3 * i, .2 * i + n_), seed=90 + i + 20 * n_, cols=ICEC, flat=.8, long=1.3, faces=7, outline=IEWS_INK)
                if e > tl + 1 and gone < .8 and (i + int(f) + n_) % 5 == 0: glint(lay, x - s * .3, y - s * 1.1, 1, WHT)
        if e < 3:                                                         # the powder of the burst
            k = 1 - e / 3; P_ = [(FX + math.cos(pl[0]) * r1 * 1.1, FY + math.sin(pl[0]) * r1 * K * 1.1 - H * .3 * pl[1] - 3 * e, (5 + 2 * e) * (.5 + .5 * sc) * (.6 + .5 * pl[1]), k) for pl in T if pl[1] > .4]
            puffs(st.debris, P_, POW, w=e * .2, seed=seed + 40, amp=1.2)
    area_clods(st, FX, FY, f - t0, 60 + seed, int(14 * sc) + 2, 1.3 * (.5 + .5 * sc))


class SlushRock(IceRock):
    ID, NAME, TIER = 'IEW', 'Slush Rock', 3
    TN = IEWS_TN
    COAT = IEWS_TN[1:7]
    SEAM = (IEWS_TN[3], IEWS_TN[4], IEWS_TN[5], IEWS_TN[6], WHITE)
    BAND = IEWS_TN[1:7] + [WHITE]
    UNDER = [IEWS_TN[0], IEWS_TN[1]]
    GRAIN = (SNOWB[3], SNOWB[4], WHITE, SLG[3])
    STREAM = (SLG[1], SLG[3], SNOWB[4], WHITE)
    CLEAR = .86
    DEEP = 1.0
    CW = 4.2
    LIGHT = (41, 19.0, 4, (3.4, 4.6), 5)
    HEAVY = (50, 25.0, 6, (3.8, 5.2), 29)
    SPIN = (43, 20.0, 5, (3.4, 4.6))
    DROP = 4
    TEETH = .50
    BARBS = ()
    LUMPS = ((.30, .70, .95), (.60, .66, .85), (.86, .55, .65))
    DUST, DUSTALL = .9, True
    DUSTC = tuple(POW)

    def outer(s, seed, u, Ln, teeth):
        """a lumpy edge: round clumps of wet snow, uneven"""
        z = u * Ln / 6.0 + seed * .37; fr = z - np.floor(z); bump = np.sqrt(np.clip(1 - (2 * fr - 1) ** 2, 0, 1)); jit = .65 + .35 * np.abs(np.sin(np.floor(z) * 7.31 + seed))
        return .22 + teeth * (.15 + .85 * bump * jit)

    def retone(s, h, keep, u, v, t, Ln, seed, T, age, e):
        """no facets: clumps of white wet snow and darker wet hollows in it"""
        h = np.where(keep, np.clip(h + .06 * age ** 1.35, .07, 1.1) ** s.DEEP, 0)
        x = u * Ln; z = np.sin(x / 5.3 + seed * 1.3 + 1.6 * v + 1.4 * np.sin(x / 11.7 + seed)) * np.cos(x / 8.9 - 2.3 * v + seed) + .45 * np.sin(x / 2.9 + 4.1 * v + seed * 2.1)
        near = (v > e - .62) & (v < e - .08)                              # the wet snow piles up toward the leading edge, in uneven clumps
        h = np.where(keep & near & (z > .30), np.maximum(h, .86), h); h = np.where(keep & ~near & (z > .95), np.maximum(h, .80), h)
        return np.where(keep & (z < -.75) & (v < e - .25), h * .80, h)

    def stone(s, lay, x, y, sz, th, k, ice=True):
        """a brown rock (k even) or a block of ice (k odd), a cap of wet snow on it"""
        iews_stone3(lay, x, y, sz, rotm(th, .5 + .3 * k, .2 * k), seed=80 + k, cols=ICEC if k % 2 else ROCKC, flat=.85, long=1.1, faces=9, outline=IEWS_INK)
        if sz >= 2.2 and k % 2 == 0: lay.disc(x - sz * .15, y - sz * .62, sz * .55, sz * .26, SNOWB[4]); lay.px(x - sz * .3, y - sz * .75, WHT, 1, 1)

    def clod(s, lay, x, y, sz):
        """a clod of slush"""
        lay.disc(x, y, sz * .9 + .8, sz * .75 + .8, IEWS_INK); lay.disc(x, y, sz * .9, sz * .75, SNOWB[2]); lay.disc(x - .25 * sz, y - .2 * sz, sz * .62, sz * .48, SNOWB[4]); lay.px(x + .3 * sz, y + .1 * sz, GRITS[3]); lay.px(x - .4 * sz, y - .4 * sz, WHT)

    def ride(s, lay, x, y, sz, k, th):
        j = k % 3
        if j == 2: s.clod(lay, x, y - sz * .3, sz * 1.0)
        else: s.stone(lay, x, y, sz * (1.1 if j == 0 else .95), th, 0 if j == 0 else 1)

    def piece(s, L, x, y, sz, j, th): s.ride(L, x, y, sz, j, th)

    def crumble(s, L, x, gy, zz, e, i):
        """it hits the ground: slush, grit and glints spring apart"""
        if e > 2.8: return
        for j in range(5):
            b = j * 1.26 + i * .7; hz = max(0, (1.5 + .5 * (j % 2)) * e - .8 * e * e); L.px(x + math.cos(b) * (1.0 + 1.8 * e), gy - 1 - hz + math.sin(b) * .7 * e, (SNOWB[4], GRITS[3], WHT, SLG[2], GRITS[2])[j], 1 + (j == 0 and e < 1.2), 1)

    # -------------------------------------------------------------------------------------------- the heavy blow: the slush splash of the original
    NB = 32
    FIN_AT = 50
    FIN_R = 56
    FIN_EVENTS = [(0, 'impact'), (1, 'splash'), (7, 'freezes'), (13, 'splash_bursts'), (21, 'melting'), (31, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own field of mud on heavy hits (GROUND mud, radius 42); the slush pool melts here as that field takes over'

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        iews_splash(st, d, f, IEWS_BIG, clamp((f - 21) / 10)); s.flash(st, f, y0=4, k=.9)
        ier_place(st, d, s.FIN_AT, every=True); return st

    # -------------------------------------------------------------------------------------------- a light hit: a clod of slush splashes on the foe, freezes, cracks
    BURST = (40, 38)
    NU = 14
    BU_EVENTS = [(0, 'impact'), (4, 'freezes'), (8, 'cracks'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no field; 40 px in front of her in the previews'

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        iews_splash(st, d, f, IEWS_SMALL, clamp((f - 8) / 5)); s.flash(st, f, y0=3, k=.6)
        ier_place(st, d, D, every=True); return st


if __name__ != '__main__': module(SlushRock(), globals())
