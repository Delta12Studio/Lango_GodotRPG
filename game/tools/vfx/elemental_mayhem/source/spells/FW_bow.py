"""FW bow - the Steam arrow (tier 2). While she draws, a small ball of water boils on the arrow head round a white-hot heart (mottled orange inside, a clear blue skin, a white rim of light);
little puffs of steam boil off it and rise, a hot drop falls now and then. On the release a puff of steam bursts forward off the point and hot drops fly. The arrow flies as that ball:
a torn stream of steam stays behind it in the air, orange where it is still hot, salmon, then white and lilac as it cools, and hot drops fall out of it.
Where it strikes, the ball bursts: a white-hot blow, a spiky cloud of steam billows up and out round the enemy (orange inside, then peach, then white), a ring of scalding water
runs over the ground, drops fly; the steam rises, tears and is gone. A dark damp patch stays, little curls of steam rise from it; it dries.
On a wall the steam splashes flat, climbs the wall and drips down. The game moves the arrow (260 px/s).
Also the kit of the steam family's bow arrows (FWW, FFW, FEW import it): sb_* names."""
from dirs import *
from functools import lru_cache
from FW import Cloud, CROSS, HOT, WARM, COOL, CORE, RIMS
from WWW import drop, AQ, RIM, isl
from III_bow import TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP
from F_bow import fb_axis, fb_shaft, fb_start, fb_meta, fb_timeline, view
from E_bow import eb_zone, eb_shift, eb_clear, EB_FRONT
from fire8 import embers
from W_bow import wb_thin

ID, NAME, TIER = 'FW', 'Steam', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 16, 12, 16, 10         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 80, True, 'any'), 'residue_end': (NE_, 70, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
SB_GLOW, SB_HOT = (255, 132, 40), (255, 180, 90)
SB_WET = hx('#2a1a3c')


# ================================================================================================ keeping her clear
@lru_cache(None)
def sb_face(dn):
    """her head in every bow frame, grown by 3 px: nothing of the steam ever lies over it"""
    m = eb_zone(dn, 3)[0].copy(); m[FY - 34:] = False; return m


def sb_clear(st, d, dx=0, dy=0, keep=()):
    """facing S, SE, SW the bow is held in front of her: every release, trail, spray and light pixel is cut 6 px round her whole outline (feet at FX + dx, FY + dy)"""
    if d.name not in EB_FRONT: return
    M = eb_shift(eb_zone(d.name)[0], round(dx), round(dy))
    for n, l in st.L.items():
        if n not in keep: l.cut(M)
    if st.glow is not None: st.glow[M] = 0


def sb_merge(lay, tmp):
    on = tmp.on(); lay.a[on] = tmp.a[on]


# ================================================================================================ the ball on the arrow
def sb_orb(lay, x, y, r, T, u=(1., 0.), n=N, seed=3, skin=AQ, hot=HOT, rim=RIM, white=True):
    """a ball of water boiling round a white-hot heart: mottled orange inside (the mottle churns), a clear blue skin lit top left, a white glint, a dark outline. Pulled back a little along the flight"""
    if r < 1.2: return
    ux, uy = u; x0, x1, y0, y1 = int(x - r * 1.6) - 2, int(x + r * 1.6) + 3, int(y - r * 1.6) - 2, int(y + r * 1.6) + 3
    X, Y = _gx[y0:y1, x0:x1] - x, _gy[y0:y1, x0:x1] - y; a = X * ux + Y * uy; b = -X * uy + Y * ux; a = np.where(a < 0, a / 1.22, a); q = np.hypot(a, b) / r; m = q < 1
    if not m.any(): return
    nx, ny = X / r, Y / r; lt = -(.6 * nx + .8 * ny); sk = m & (q > 1 - 1.05 / r)
    o = cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o, rim, x0, y0)
    lay.put(sk, skin[4], x0, y0); lay.put(sk & (lt > .15), skin[5], x0, y0); lay.put(sk & (lt > .55), skin[6] if not white else skin[7], x0, y0); lay.put(sk & (lt < -.55), skin[3], x0, y0)
    inn = m & ~sk; w = wavp(seed, X / 1.9 + T * 24 / n, Y / 1.7 - T * 24 / n, 24, 24); t = .46 + .36 * w + .20 * lt - .22 * q; idx = np.clip((t * 4).astype(int), 0, 3)
    for i, c in enumerate((hot[1], hot[2], hot[3], hot[4])): lay.put(inn & (idx == i), c, x0, y0)
    lay.put(inn & (q < .34) & (w > -.2), CORE[5], x0, y0); lay.px(x - r * .42 + .5, y - r * .5 + .5, skin[7])


def sb_flash(lay, x, y, R, cols=(CORE[3], CORE[4], CORE[5])):
    """a white-hot star where it bursts"""
    an = np.arctan2(_gy - y, _gx - x); d_ = np.hypot(_gx - x, (_gy - y) * 1.08)
    for r_, c in zip((R, R * .68, R * .40), cols): lay.put(d_ < r_ * (1 + .22 * np.cos(5 * an + R) + .10 * np.cos(3 * an + 1)), c)


# ================================================================================================ steam
class sb_Cloud(Cloud):
    """FW's billows in other palettes: PAL = (cool, warm, hot) tones dark -> light (6 each), RIM_ = (hot rim, warm rim, cool rim), DEEP = how much darker the hot part is painted"""
    PAL, RIM_, DEEP = (COOL, WARM, HOT), RIMS, -.06
    def paint(s, lay, m, T=0., warm=0.):
        if not m.any(): return
        from WWW import flat
        g = lambda a, k: cv2.GaussianBlur(np.where(m, a, 0).astype(np.float32), (0, 0), k) / (cv2.GaussianBlur(m.astype(np.float32), (0, 0), k) + 1e-3)
        nx, ny, nz = g(s.nx, .8), g(s.ny, .8), g(s.nz, .8); nr = np.where(m, s.near, 0); ao = np.clip((nr - g(nr, 3.5)) * .045, -.30, .16); L = -.46 * nx - .74 * ny + .10 * (nz - .6) + 1.2 * ao; t = np.clip(.56 + .60 * L, .03, .999); h = g(s.h, 2.0) + warm - .30 * L + .10 * wavp(81, _gx / 13, _gy / 11, 64, 64)
        a, b = m & (h > .68), m & (h > .24); R0, R1, R2 = s.RIM_; lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), R2); o = cv2.dilate(b.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o & ~cv2.dilate((m & ~b).astype(np.uint8), CROSS).astype(bool), R1); o = cv2.dilate(a.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o, R0)
        C_, W_, H_ = s.PAL; flat(lay, m, t, C_, .6, 9, keep=m & ~b); flat(lay, m, np.clip(t - .02, 0, .999), W_, .6, 9, keep=b & ~a); flat(lay, m, np.clip(t - s.DEEP, 0, .999), H_, .6, 9, keep=a)


def sb_lump(C, x, y, R, near, heat, z, a=0., i=0, n=3, sq=.92):
    """one billow with smaller heads rolling over it: lit tops, flat underside"""
    C.add(x, y, R, R * sq, near, heat, z)
    if R < 2.6: return
    for j in range(n): e = a + j * 2 * math.pi / n + .5 * math.sin(i + j * 2.4); q = (.52, .64, .44, .58, .38)[(i + j) % 5]; C.add(x + math.cos(e) * R * .68, y + math.sin(e) * R * .52 - R * .16, R * q, R * q * sq, near + 1.2 * math.sin(e), heat + .08 * math.sin(e), z)


def sb_trail(C, d, hx_, hy_, T, life=4.5, rate=3, k=1.0, seed=40, rise=1.0, cool=.24, hot=1.05, back=2.5):
    """the steam the flying ball leaves behind: puffs are born at its back `rate` times a frame and stand still in the air, so here they run back with the flight; they grow, rise, cool and tear"""
    F = Fly(d); per = N * rate; e0 = T * rate
    for j in range(1, int(life * 1.15 * rate) + 2):
        age = j / rate; e = int((e0 - j) % per); r = np.random.default_rng(seed * 997 + e); lf = life * r.uniform(.82, 1.12)
        if age >= lf: continue
        S = STEP * age * .9 + back * k; side = r.uniform(-1, 1) * (.4 + .9 * age) * k; z = ((.5 + r.uniform(0, .9)) * age + .10 * age * age) * rise * k; p = F.at(-S, side, z)
        R = (1.5 + 1.30 * age ** .8) * k * r.uniform(.82, 1.2); fade = clamp((age / lf - .58) / .42); R *= 1 - .70 * fade ** 1.4
        if R < 1.7: continue
        sb_lump(C, hx_ + p[0], hy_ + p[1], R, p[2] - .3 * age, hot - cool * age - .10 * r.uniform(), 30 + z, r.uniform(0, 6.3), e, 3 if R > 3.5 else 2)


def sb_paint(C, lay, isle=3, warm=0.):
    m = C.mask(isle)
    if m.any(): C.paint(lay, m, 0, warm)
    return m


def sb_drops(lay, d, hx_, hy_, T, n=4, seed=60, k=1.0, life=(3.0, 4.6)):
    """hot drops that fall out of the ball: once loose they stand still in the air and fall, so here they run back with the flight"""
    F = Fly(d)
    for i, age, lf, r in cyc(T, N, n, life, seed):
        S = STEP * age + r.uniform(2, 7) * k; side = r.uniform(-1, 1) * (1.5 + age) * k; p = F.at(-S, side, 0); fall = .55 * age * age + .8 * age
        drop(lay, hx_ + p[0], hy_ + p[1] + fall, (1.0, 1.3)[i % 2] * k * (1 if age / lf < .75 else .8), -F.A[0] * 2, 1.1 * age + 1)


# ================================================================================================ the parts: charge, release, flight
def sb_charge(st, d, f, k=1.0, puffs=5, seed=7, orb=sb_orb, R=3.7, rise=14., glow=.09, drip=2, extra=None):
    """the ball boils on the arrow head; little puffs of steam boil off it and rise, a hot drop falls now and then. Nothing crosses her face; facing the viewer nothing but the ball lies over her"""
    t = tip(d); lay = cast_layer(st, d); u = fb_axis(d); tmp = Lay(); C = Cloud()
    for i, age, lf, r in cyc(f, NC, puffs, (6.0, 8.5), seed):
        q = age / lf; sg = 1 if i % 2 else -1; x = t[0] + r.uniform(-2, 2) * k + sg * (1 + 3 * q) * k + 1.2 * math.sin(q * 5 + i); y = t[1] - 2 - rise * k * q ** .9
        Rr = (1.2 + 2.4 * k * min(1, q / .35) ** .8) * (1 - .82 * clamp((q - .6) / .4) ** 1.4)
        if Rr > 1.0: sb_lump(C, x, y, Rr, -q, .62 - .75 * q, 34, r.uniform(0, 6.3), i, 2)
    sb_paint(C, tmp, 2, -.1)
    for i, age, lf, r in cyc(f, NC, drip, (4.0, 5.5), seed + 5):     # a hot drop falls off the ball to the ground and hisses there
        x = t[0] + r.uniform(-1.5, 1.5); y = t[1] + 2 + .9 * age * age + 1.5 * age; g = FY + 2 + d.dy * 4
        if y < g: drop(tmp, x, y, 1.0 * k, 0, 1.5 * age + 1)
        elif age < lf: C2 = Cloud(); sb_lump(C2, x, g - 2 - (age - 2) * 1.2, 1.6 * k, 0, .1, 34, i, i, 2); sb_paint(C2, tmp, 2, -.3)
    if extra: extra(tmp, t, f)
    tmp.cut(sb_face(d.name))
    if d.name in EB_FRONT: tmp.cut(eb_zone(d.name)[0])
    sb_merge(lay, tmp); orb(lay, t[0], t[1], R * k + .25 * math.sin(2 * math.pi * f / NC * 2), f, u, NC)
    st.pool(t[0], t[1] + 3, 10 + 5 * k, SB_HOT, glow * .8); st.pool(lerp(FX, t[0], .6), FY + 2 + d.dy * 6, 12 + 7 * k, SB_GLOW, glow * (1 + .15 * math.sin(2 * math.pi * f / NC * 2)))
    if d.name in EB_FRONT: st.glow[eb_zone(d.name)[0]] = 0


def sb_release(st, d, f, k=1.0, seed=11, n=11, reach=30., drops=9, glow=.30, frames=NR, extra=None):
    """the string is let go: the ball's skin tears and a puff of steam bursts forward off the point, fanning out, rising, cooling; hot drops fly with it. Facing the viewer it bursts clear of her"""
    t = eb_clear(d, 5 * k) if d.name in EB_FRONT else tip(d); F = Fly(d); lay = cast_layer(st, d); tmp = Lay(); C = Cloud(); r = np.random.default_rng(seed)
    for i in range(n):
        s = (i - (n - 1) / 2) / ((n - 1) / 2); dl = abs(s) * .5 + r.uniform(0, .5); q = f - dl
        if q < 0: continue
        e = 1 - math.exp(-q / 1.5); a_ = (4 + reach * e * (1 - .45 * abs(s)) * r.uniform(.55, 1.0)) * k; b_ = s * (2.5 + 13 * e) * k; c_ = (1 + 2.4 * q) * k * r.uniform(.5, 1.2); p = F.at(a_, b_, c_)
        R = (1.8 + 3.4 * e * (1 - .35 * abs(s))) * k * r.uniform(.8, 1.15) * (1 - .85 * clamp((q - frames * .42) / (frames * .5)) ** 1.3)
        if R > 1.1: sb_lump(C, t[0] + p[0], t[1] + p[1], R, p[2], 1.1 - .26 * q - .2 * abs(s), 30, r.uniform(0, 6.3), i)
    sb_paint(C, tmp, 3)
    if f < 2: sb_flash(tmp, t[0] + F.at(3)[0], t[1] + F.at(3)[1], (7.5, 5.0)[f] * k)
    rr = np.random.default_rng(seed + 1)
    for i in range(drops):                                            # hot drops fly forward with it
        a = rr.uniform(-.6, .6); v = rr.uniform(4, 7.5) * k; q = f - rr.uniform(0, 1)
        if 0 < q < rr.uniform(3.5, 5.5): D = (1 - .8 ** q) / .2; p = F.at(math.cos(a) * v * D, math.sin(a) * v * D, 2 * q - .5 * q * q); drop(tmp, t[0] + p[0], t[1] + p[1], (.8, 1.2, 1.5)[i % 3] * k, F.A[0] * v * .8 ** q, F.A[1] * v * .8 ** q + q)
    if extra: extra(tmp, t, f, F)
    tmp.cut(sb_face(d.name)); sb_merge(lay, tmp)
    st.pool(t[0] + d.dx * 8, max(FY + d.dy * 22, t[1] + 8) if d.dy > 0 else FY + d.dy * 18, 22, SB_GLOW, glow * (1, .85, .6, .38, .2, .08, 0, 0, 0, 0)[min(f, 9)])
    sb_clear(st, d)


def sb_shadow(st, F, x, y, L, k=1.0):
    p = F.at(-5 * k); st.shade(x + p[0] * .5, y + p[1] * .5 + 1, 4.4 * k + 3 * abs(F.A[0]), 2.0 * k + 1.5 * abs(F.A[1]), .26)


def sb_flight(st, d, f, off=(0, 0), k=1.0, lead=6, life=4.5, rate=3, seed=21, R=4.0, ndrops=4, shaft=12, orb=sb_orb, glow=.14, extra=None, cool=.24):
    """everything here stands still round the arrow: the game moves it. The steam it leaves stays behind in the air, so in this picture it runs back with the speed of the flight"""
    F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; T = f % N; hd = F.at(lead); hx_, hy_ = x + hd[0], y + hd[1]; nu = math.hypot(F.A[0], F.A[1]) + 1e-6; u = (F.A[0] / nu, F.A[1] / nu)
    sb_shadow(st, F, FX + off[0] + hd[0], FY + off[1] + hd[1], STEP * life * .5, k); st.pool(FX + off[0] + hd[0], FY + off[1] + hd[1], 10 + 5 * k, SB_GLOW, glow * .6 * (1 + .10 * math.sin(2 * math.pi * T / N * 2)))
    C = Cloud(); sb_trail(C, d, hx_, hy_, T, life, rate, k, seed, cool=cool); sb_paint(C, st.trail, 3)
    sb_drops(st.trail, d, hx_, hy_, T, ndrops, seed + 30, k)
    if extra: extra(st, d, hx_, hy_, T, F)
    fb_shaft(st.projectile, x, y, F, lead - R * k, shaft); orb(st.projectile, hx_, hy_, R * k, T, u, N)


def sb_start(st, d, f, flight, **kw):
    """the first 78 px of the flight (F_bow's fb_start): it comes out of the bow, nothing lies across her. Facing the viewer: nothing within 6 px of her whole outline, and no trail before the head is past her boot line"""
    fb_start(st, d, f, flight, **kw)
    if d.name in EB_FRONT:
        m, boot = eb_zone(d.name); q = 8 + STEP * f; sx, sy = -q * d.dx, -q * d.dy; n0 = st.projectile.on().sum(); sb_clear(st, d, sx, sy)
        if st.projectile.on().sum() < .85 * n0: st.projectile.cut(np.ones((H, W), bool))      # never a broken sliver of the ball: while it is still behind her outline it is not drawn at all
        tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; kk = (1, .84, .60, .36, .16, .04)[f]; hy = FY - FLY + round((ty - along * d.dy) * kk) + Fly(d).at(kw.get('lead', 6))[1]
        if hy <= boot + round(sy):
            for n in ('trail', 'shadow'): st.L[n].cut(np.ones((H, W), bool)) if n in st.L else None


# ================================================================================================ the hit
def sb_stain(st, g=1.0, dry=0.0, R=24., seed=86):
    """the dark damp patch the steam leaves, a darker heart"""
    if g <= .02 or dry >= 1: return
    X, Y = _gx - FX, (_gy - FY) / K; b = np.hypot(X, Y); n = .8 * wavp(seed, (X + 90) / 13, (Y + 90) / 11) + .5 * wavp(seed + 1, (X + 90) / 7, (Y + 90) / 7); e = R * g - b + 4.0 * n
    m = isl(cv2.medianBlur((e > 0).astype(np.uint8), 5).astype(bool), 20); h = m & isl(cv2.medianBlur((e > 8 + 6 * dry).astype(np.uint8), 5).astype(bool), 12); l = st.ground
    l.alpha = .22 * (1 - dry); l.put(m & ~h, SB_WET); l.alpha = .40 * (1 - dry); l.put(h, SB_WET); l.alpha = 1.


def sb_ring(st, f, k=1.0, t0=1, life=6, seed=88):
    """a ring of scalding water runs out over the ground from the foot of the burst, breaks into arcs and drops"""
    t = f - t0
    if t < 0 or t >= life: return
    R = (7 + 22 * (1 - math.exp(-t / 1.7))) * k; w = 1.6 + .5 * (1 - t / life); X, Y = _gx - FX, (_gy - FY) / K; rho = np.hypot(X, Y); th = np.arctan2(Y, X)
    gap = wavp(seed, th * 7 / math.pi, t * .6, 14, 16) < (-.55 + .22 * t); m = (np.abs(rho - R) < w) & ~gap; m &= ~(np.abs(rho - R) < w * .3) | (t < 1)
    if not m.any(): return
    lit = (np.sin(th) < -.1) | (rho < R - w * .2)
    for lay, side in ((st.back, Y < 0), (st.front, Y >= 0)):
        mm = m & side; o = cv2.dilate(mm.astype(np.uint8), CROSS).astype(bool) & ~mm; lay.put(o, RIM); lay.put(mm, AQ[4]); lay.put(mm & lit, AQ[6]); lay.put(mm & (rho < R - w * .45) & (np.sin(th) < 0), AQ[7])


SB_RAYS = tuple((-math.pi / 2 + (i - 5) * .52 + .13 * math.sin(i * 2.7), (1.0, .72, .95, .62, 1.18, .80, 1.05, .70, .92, .66, .86)[i], (1.0, .80, .92, .76, 1.08, .85, 1.0, .78, .9, .74, .88)[i], (.0, .3, .1, .45, .0, .2, .05, .35, .15, .4, .25)[i]) for i in range(11))     # screen angle (up the middle), length, size, delay


def sb_burst(st, f, k=1.0, cy=12., rays=SB_RAYS, hot=1.55, cool=.13, rise=1.3, grow=1.5, fade0=7.0, fade1=7.0, back=None, front=None, cloud=Cloud, core=1.0):
    """the spiky cloud of steam: a round mass in the middle, and every ray a tapering chain of overlapping billows that shoots out of the blow; all of it grows, rises and cools
    (orange, peach, white and lilac), then tears from the tips inward. The far half and the middle stand behind the enemy, the low near billows before him"""
    Cb, Cf = cloud(), cloud(); cx, cy_ = FX, FY - cy * k
    if f >= 0:                                                         # the mass in the middle
        e = 1 - math.exp(-f / grow); fd = clamp((f - fade0 + 1) / fade1)
        for j, (ox, oy, s_) in enumerate(((0, 0, 1.0), (-.55, .25, .78), (.55, .2, .80), (-.3, -.45, .74), (.35, -.4, .72), (0, .45, .70))):
            R = 9.5 * s_ * k * core * (.4 + .6 * e) * (1 - .9 * fd ** 1.2)
            if R > 1.2: sb_lump(Cb, cx + ox * 11 * k * e, cy_ + oy * 9 * k * e - rise * max(0, f - 3) * .8, R, -2 + 2 * oy, hot + .1 - cool * f, 36, j * 1.7, 50 + j, 4)
    for i, (a, L, s, dl) in enumerate(rays):
        t = f - dl
        if t < 0: continue
        e = 1 - math.exp(-t / grow); up = -math.sin(a); L_ = (17 + 19 * max(0, up)) * L * k; n_ = 6; curl = (1, -1)[i % 2] * (.6 + .4 * math.sin(i * 1.9)); pa, pb = -math.sin(a), math.cos(a)
        for j in range(n_):
            q = j / (n_ - 1); fd = clamp((t - fade0 + 2.4 * q) / fade1); R = (7.4 - 3.8 * q) * s * k * (1 + .24 * math.sin(j * 2.1 + i * 1.3)) * (.45 + .55 * e) * (1 - .88 * fd ** 1.3) * (1 + .05 * max(0, t - 3))
            if R < (1.2 if fd < .4 else 2.2): continue                  # torn off: no lone specks
            dist = 4 * k + L_ * q * e; bend = curl * math.sin(q * math.pi * .9) * L_ * .16 * e * (1 + .08 * t); x = cx + math.cos(a) * dist * (1.15 if up < .3 else 1) + pa * bend; y = cy_ + math.sin(a) * dist * (.75 if math.sin(a) > 0 else 1) + pb * bend - rise * max(0, t - 3) * (1 + .4 * q)
            y = min(y, FY + 4 + 10 * K * k * abs(math.cos(a)))           # the low ones roll over the ground
            near = (y - cy_) * .6 + 4 * math.cos(a * 2) - 2 * q; ht = hot - cool * t - .30 * q
            fr = math.sin(a) > .45 and q > .35
            sb_lump(Cf if fr else Cb, x, y, R * (.78 if fr else 1), near, ht - (.15 if fr else 0), 30 + up * 10, a * 3 + i, i * 7 + j, 3 if R > 4 else 2)
    if back is not None: back(Cb)
    if front is not None: front(Cf)
    sb_paint(Cb, st.back, 4); sb_paint(Cf, st.front, 4)


def sb_spray(st, f, n=14, seed=61, k=1.0, z0=12., v=(3.0, 6.5), vz=(1.5, 5.0), life=(5, 8), lay=None):
    """scalding drops thrown out of the burst: they fly on arcs, fall and splash"""
    r = np.random.default_rng(seed); lay = lay or st.debris
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); s = r.uniform(*v) * k; u = r.uniform(*vz); lf = r.uniform(*life); q = f - r.uniform(0, 1.5)
        if 0 < q < lf:
            D = (1 - .85 ** q) / .15; z = z0 * k + u * q - .45 * q * q
            if z > -1: x, y = FX + math.cos(a) * s * D, FY + math.sin(a) * s * D * K - max(0, z); drop(lay, x, y, (1.0, 1.4, 1.7)[i % 3] * k, math.cos(a) * s * .85 ** q, math.sin(a) * s * K * .85 ** q - u + .9 * q)


def sb_wisps(st, T, n=5, stop=None, g=1.0, period=NF, spots=((-9, -2), (8, 3), (-1, -6), (13, -4), (-14, 4)), seed=55, k=1.0, tall=20.):
    """little curls of steam rise from the damp ground: a thin column that sways, leans, thins from below and is gone"""
    Cb, Cf = Cloud(), Cloud()
    for i, age, life, r in cyc(T, period, n, (12, 15.5), seed, None, stop):
        q = age / life; x, y = FX + spots[i % len(spots)][0] * k, FY + spots[i % len(spots)][1] * k * K; sg = 1 if i % 2 else -1; b = (1.0, .8, 1.1)[i % 3] * g * k * math.sin(math.pi * min(1, (q + .04) ** .8)) ** .7
        if b < .3: continue
        C = Cb if y < FY else Cf; lo = 1 + tall * .45 * q ** 1.3 * k
        for j in range(3):
            h = lo + j * (4.0 + 2.4 * q) * b; R = (3.3 - .45 * j + .8 * q) * b
            if R < 1.5: continue
            C.add(x + sg * (2.2 * math.sin(j * .95 + q * 5 + i) + 3.5 * q * j / 4), y - h, R, R * .86, .5 * (y - FY) + j * .2, -.1, 34 + h)
    for C, lay in ((Cb, st.back), (Cf, st.front)): sb_paint(C, lay, 4, -.6)


def sb_light(st, f, k=1.0, NI_=NI):
    st.pool(FX, FY, 34 * k, SB_GLOW, (.40, .44, .38, .32, .26, .20, .15, .11, .08, .06, .04, .03, .02, .01, 0, 0, 0, 0, 0, 0)[min(f, 19)]); st.pool(FX, FY - 4, 16 * k, SB_HOT, (.34, .26, .16, .10, .05, .02, 0, 0)[min(f, 7)])


def impact(st, f):
    """0 the ball bursts: a white-hot blow; 1 - 6 the spiky cloud billows up and out (orange, then peach), the ring of hot water runs over the ground, drops fly; 7 - 15 it rises, whitens, tears and is gone; the damp patch stays, curls of steam begin"""
    sb_stain(st, clamp(.3 + f / 5)); sb_light(st, f)
    if f < 2: sb_flash(st.impact, FX, FY - 14, (9, 6)[f])
    sb_burst(st, f - .6); sb_ring(st, f); sb_spray(st, f, 14, 61, 1.0, 14)
    if f >= 9: sb_wisps(st, f - NI, g=clamp((f - 8) / 6))


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF
    sb_stain(st, 1, 0 if not end else (1 - k) ** 1.2); sb_wisps(st, T, stop=NF if end else None, g=1 if not end else k ** .5)
    if end: wb_thin(st)


def sb_wall(st, d, f, k=1.0, n=9, seed=31, frames=NW_, ndrops=8, hot=1.15):
    """the ball bursts flat on the wall: steam spreads in the wall's plane and climbs it, cools and is gone; hot water runs down the wall and drips"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; x, y = FX, FY - FLY; r = np.random.default_rng(seed + sum(map(ord, d.name)) * 7); C = Cloud()
    for i in range(n):
        a = i * 2 * math.pi / n + r.uniform(-.25, .25); dl = r.uniform(0, .5); t = f - dl
        if t < 0: continue
        e = 1 - math.exp(-t / 1.4); L = (10 + 10 * r.uniform()) * k * e; fd = clamp((t - frames * .45) / (frames * .5)); R = (6.8 - 1.5 * r.uniform()) * k * (.5 + .5 * e) * (1 - .8 * fd ** 1.2)
        if R < 2.2 + 1.2 * (fd > .7): continue
        px_, py_ = x + math.cos(a) * L * sx - d.dx * 4 * e, y + math.sin(a) * L * .8 - d.dy * 3 * e - 1.6 * max(0, t - 2) * (1 + .5 * (math.sin(a) < 0))     # it billows back off the wall, toward the shot
        sb_lump(C, px_, py_, R, -math.sin(a) * 2, hot - .14 * t, 30, a + i, i, 3 if R > 4 else 2)
    sb_paint(C, st.impact, 3)
    if f < 2: sb_flash(st.impact, x, y, (8, 5.5)[f] * k)
    for i in range(ndrops):                                            # hot water runs down the wall and drips off
        a = r.uniform(.4, math.pi - .4); s = r.uniform(4, 9) * k; q = f - r.uniform(.5, 2.5)
        if 0 < q < 9: drop(st.debris, x + math.cos(a) * s * sx, y + math.sin(a) * s * .5 + .6 * q * q + q, (1.0, 1.4)[i % 2] * k, 0, 1.2 * q + 1)
    st.pool(FX, FY, 26 * k, SB_GLOW, .26 * max(0, 1 - f / (frames * .6)))


# ================================================================================================ FW itself
def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (sb_charge if phase == 'charge' else sb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(6); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        sb_flight(st, d, f) if phase == 'arrow' else sb_start(st, d, f, sb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); sb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    return st


NEXT = {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'steam_burst'), (9, 'steam_settles')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 26)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
