"""IWW bow - the Frost Flood arrow. Tier 3. While she draws, water winds round the arrow head into a heavy drop with a point of ice, and cold breath rolls off it. The arrow flies as WWW's
jet with its breaking crest, and behind the head it freezes: blue water, a white band, then pale blue ice whose crest turns to lilac rime, and frozen drops fall out of it like hail.
Where it strikes, the water bursts into a fanning sheet, WWW's breaker rears up over the enemy and, instead of crashing, freezes solid from its foot to its lip in one sweep: a glassy
curl with icicles under the lip and frozen spray along the crest (the frozen breaker of IWW, the look the client loved). The ground under it freezes into a broken crust of ice
with a raised rim and sand showing through. The ice wave stands and glints, cracks with white seams and shatters into plates that fall and melt; the crust stays, then thaws.
The water kit is W_bow's and WWW_bow's, the freezing is IWW's own (chill, frosting, icicles, crestspray, plates), the crust is the ice-earth bows' Rime."""
from dirs import *
from sim import crystal3, _gx, _gy
from WWW import Suds, drop, AQ, FOAM, RIM, shift
import WWW as _W
import IWW as _I
from IWW import ICE as IICE, RIMEF, INKI, SWAP, SWAPR, chill, key_
from IW import fall
from III import MIST, COLD, TONE, puffs
from W import CROSS
from III_bow import Fly, tip, TIP, GRIP, cast_layer
from W_bow import (wb_arrow_start, wb_charge, wb_release, wb_wall, wb_marks, wb_clear, wb_shadow, wb_head, wb_shed, wb_burst_at, wb_front_clip, WB_GLOW, WB_LEAN, STEP, SPEED, FLY)
from WW_bow import wwb_cord
from WWW_bow import wwwb_crest, wwwb_spume, wwwb_sheet, wwwb_backfix, RISE, WWWB_K
from IW_bow import iwb_point, iwb_freeze, iwb_put, iwb_cracks, iwb_shatter
from IE_bow import Rime, ib_mist as ie_mist, ib_glints as ie_glints

ID, NAME, TIER = 'IWW', 'Frost Flood', 3
FR, HOLD, SH = 7, 10, 6                                                # impact: the breaker starts to freeze on frame 7, is frozen from 19, stands 6 frames, then breaks (16 frames)
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, FR + HOLD + SH + 16, 16, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False), 'impact_wall': (NW_, 50, False), 'residue': (NF, 60, True), 'residue_end': (NE_, 60, False)}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
WHITE = [(key_(AQ[i]), (IICE[5], IICE[5], IICE[6], IICE[6], IICE[7], IICE[7], IICE[7], IICE[7])[i]) for i in range(8)] + [(key_(FOAM[i]), IICE[7]) for i in range(4)] + [(key_(RIM), INKI)]
ICUT = (47, 72, 100, 132, 172, 213, 243)                               # lightness steps of the 8 ice tones (those of the 8 water tones)
KEEP = [key_(c) for c in IICE + RIMEF + [INKI]]


def iwwb_rest(lay, M, pal=IICE, cut=ICUT):
    """what the colour swap missed in M (colours that are not water's own) turns to ice by its lightness; ice, rime and the ink line stay"""
    a = lay.a; k = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]; iwb_freeze(lay, M & ~np.isin(k, KEEP), pal, cut)


# ------------------------------------------------------------------------------------------------ drawing the bow
def iwwb_charge(st, d, f):
    """WWW's heavy drop winds together on the arrow head; a point of ice grows out of it, rime glints on it and cold breath rolls off it"""
    s_ = d.name == 'S'; wb_charge(st, d, f, 1.15 if s_ else WWWB_K, 16); F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); v = F.at(1); n = math.hypot(v[0], v[1]) or 1
    iwb_point(lay, F, x + v[0] / n * 2, y + v[1] / n * 2, .55 if s_ else 1.3)      # facing S the arrow points at the viewer over her legs: only a short point
    if s_: return
    for i, age, life, r in cyc(f, NC, 3, (8, 11), 57):              # cold breath
        q = age / life; p = F.at(r.uniform(-2, 12), 0, 0); X, Y = x + p[0] + r.uniform(-3, 3), y + p[1] - 3 - 7 * q; rr = 1.6 + 2.4 * math.sin(math.pi * q)
        if rr > 1.8: puffs(lay, [(X, Y, rr, 1.0)], MIST, w=q, seed=i)
    for i, age, life, r in cyc(f, NC, 3, 5, 47): q = (0, 1, 2, 1, 0)[int(age)]; p = F.at(r.uniform(4, 20), 0, 0); X, Y = x + p[0] + r.uniform(-1, 1), y + p[1] - 2; lay.px(X - q, Y, RIMEF[2], 2 * q + 1, 1); lay.px(X, Y - q, RIMEF[2], 1, 2 * q + 1); lay.px(X, Y, IICE[7])


def iwwb_release(st, d, f):
    """the string is let go: W's ring of water and flung drops, big, and five splinters of ice shot along the way of the arrow"""
    F = Fly(d); x, y = wb_burst_at(d.name); lay = cast_layer(st, d)
    L, o, wd, up = ((14, 6, 2.3, 3), (17, 14, 2.4, 2), (15, 23, 2.1, 1), (11, 30, 1.7, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        for i, (b, c, l) in enumerate(((-.40, .3, .9), (.42, .15, 1.0), (0, -.34, .75), (-.18, -.1, .6), (.2, .38, .65))): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(lay, x, y, tuple(v * (o + L * l)), tuple(v), L * l, wd, seed=30 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
    wb_release(st, d, f, WWWB_K)
    if f < 2: hx_, hy_ = x + d.dx * (7 + 9 * f) * WWWB_K, y + d.dy * (7 + 9 * f) * WWWB_K; iwb_point(lay, F, hx_, hy_, 1.1, 2 - f)
    if f < 2: wb_clear(st, d, ('cast', 'cast_back'))


# ------------------------------------------------------------------------------------------------ the flight
IWWB_L = 56.


def iwwb_arrow(st, d, f, off=(0, 0)):
    """WWW's jet with its breaking crest, freezing behind the head: blue water, a white band where it turns, pale blue ice, then lilac rime; frozen drops fall out of it like hail"""
    k = WWWB_K; L = IWWB_L; x, y = FX + off[0], FY - FLY + off[1]; ux, uy = d.dx, d.dy; tr, pr = st.trail, st.projectile
    wb_shadow(st, FX + off[0], FY + off[1], ux, uy, L, k); st.pool(FX, FY, 30 * k, WB_GLOW, .14); st.pool(FX - ux * 30, FY - uy * 30, 30, COLD, .10)
    hx_, hy_ = x + ux * 10 * k, y + uy * 10 * k; wb_shed(tr, x, y, ux, uy, f, N, L, 14, 95, 1.25); wwwb_spume(tr, x, y, ux, uy, f, L)
    wwb_cord(tr, hx_ - ux * 2 * k, hy_ - uy * 2 * k, ux, uy, f, N, L, 4.4, 1.6); wwwb_crest(tr, hx_ - ux * 2 * k, hy_ - uy * 2 * k, ux, uy, f, N, L)
    S = -((_gx - x) * ux + (_gy - y) * uy); M = (_gx - x) * -uy + (_gy - y) * ux; s_ = S + 2.5 * wavp(71, (S + STEP * f) / 4, M / 3, int(STEP * N / 4), 16)
    chill(st, s_ > 52, SWAPR, ('trail',)); chill(st, (s_ > 26) & (s_ <= 52), SWAP, ('trail',)); chill(st, (s_ > 19) & (s_ <= 26), WHITE, ('trail',))
    iwwb_rest(tr, s_ > 19)
    for i, age, life, r in cyc(f, N, 10, (4.0, 6.0), 93):            # frozen drops fall out of the ice like hail
        s0 = r.uniform(28, 54) + STEP * age; side = r.uniform(-1, 1) * (2 + age); z = r.uniform(.2, 1.2) * age - .6 * age * age; X, Y = x - ux * s0 - uy * side, y - uy * s0 + ux * side - z
        if Y < FY + off[1] + 2: c = (RIMEF[2], IICE[5], RIMEF[1])[i % 3]; b = 2 if i % 3 == 0 else 1; tr.px(X, Y, c, b, b); tr.px(X, Y + b, INKI)
    tr.cut(S > 84)                                                    # what falls further behind is gone: it never reaches back to her
    wb_head(pr, hx_, hy_, ux, uy, 3.4 * 1.35); iwb_point(pr, Fly(d), hx_, hy_, 1.25)


def iwwb_shadecut(st, d, f):
    """the shadow of the jet only lies where the jet has been: never behind the bow"""
    tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; S = -((_gx - FX) * d.dx + (_gy - FY) * d.dy)
    if 'shadow' in st.L: st.L['shadow'].cut(S > 8 + STEP * f - along + 2)


# ------------------------------------------------------------------------------------------------ the hit: WWW's breaker rears up and freezes solid
def iwwb_pose(g):
    """the breaker as it freezes: it goes on rearing a little, from where WWW_bow's left it (frame 6)"""
    q = smooth(g, 0, 5); hw, k, c, tl = _W.GROW[5]; return hw + 3 * q, k + .07 * q, c + .08 * q, tl


def iwwb_breaker(st, d, g):
    """IWW's freezing breaker, on WWW_bow's wave: the water slows and stops, the ice climbs from the foot to the lip, the hollow turns to pale glass, icicles grow under the lip
    and the spray over the crest freezes in mid-air"""
    hw, size, curl, tl = iwwb_pose(g); F, S, on = _W.wave(st, d, _I.FT[g] - 1, hw, size, curl, rel=_W.REL, tail=tl, stop=0)
    if d.away: wwwb_backfix(st, d, 6, 1.0)                           # seen from behind: WWW_bow's hump, so it goes on from frame 6 without a jump
    lit = min(2, max(0, g - 1))
    if lit and not d.away: chill(st, S['kind'] == 0, [(key_(AQ[i]), AQ[min(i + lit, 5)]) for i in range(5)], ('back', 'front'))      # the hollow lights up as it freezes, never a dark cave mouth
    fr = _I.frosting(st, d, S, _I.CUT[g], _I.FT[g], 6) if _I.CUT[g] < 90 else np.ones((H, W), bool)
    if _I.CUT[g] >= 90: chill(st, fr)
    for n in ('back', 'front', 'debris', 'impact'):
        if n in st.L and _I.CUT[g] >= 90: iwwb_rest(st.L[n], np.ones((H, W), bool))
    lift = [(key_(IICE[i]), IICE[(3, 3, 4, 4, 5)[i]]) for i in range(0, 5)]; chill(st, fr & (S['kind'] == 0), lift, ('back', 'front'))
    _I.icicles(st, d, S, smooth(g, 5, 9)); _I.crestspray(st, d, smooth(g, 4, 8)); return F, S, on


@lru_cache(8)
def iwwb_still(name):
    """the frozen breaker, painted once: {layer: rgba}, its surface"""
    d = Dir(name); st = Stage(); F, S, on = iwwb_breaker(st, d, HOLD - 1); return {k: l.a.copy() for k, l in st.L.items() if k not in ('ground', 'residue', 'shadow')}, S['z'], None


def iwwb_restore(st, name):
    A, _, _ = iwwb_still(name)
    for k, a in A.items(): getattr(st, k).a[:] = a


@lru_cache(8)
def iwwb_pieces(name):
    """the frozen breaker cut into plates (IWW's pieces, on this breaker)"""
    A_, Z, _ = iwwb_still(name); A = np.zeros((H, W, 4), np.uint8)
    for k in ('back', 'front', 'debris'):
        if k in A_: m = A_[k][..., 3] > 0; A[m] = A_[k][m]
    on = A[..., 3] > 0; r = np.random.default_rng(9); img = np.ones((H, W), np.uint8); ys, xs = np.nonzero(on)
    for i in r.choice(len(ys), max(8, len(ys) // 150), replace=False): img[ys[i], xs[i]] = 0
    for i in r.choice(len(ys), max(8, len(ys) // 260), replace=False): img[max(0, ys[i] - 3):ys[i] + 4, max(0, xs[i] - 3):xs[i] + 4] &= ~on[max(0, ys[i] - 3):ys[i] + 4, max(0, xs[i] - 3):xs[i] + 4]
    _, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP); lab = np.where(on, lab, -1); P = []
    for j in np.unique(lab[on]):
        m = lab == j
        if m.sum() < 4: lab[m] = -1; continue
        yy, xx = np.nonzero(m); h = float(np.median(Z[m])) if Z[m].any() else 0.; P.append((int(j), float(xx.mean()), float(yy.mean()), max(1.0, h)))
    return A, lab, P


def iwwb_shatter(st, d, f):
    """IWW's break: white seams run through the ice, chips spring off; then the plates fall, strike the ground, lie and melt; powder hangs where it broke"""
    A, lab, P = iwwb_pieces(d.name)
    if f < 4:
        iwwb_restore(st, d.name); c = (lab != shift(lab, 1, 0)) | (lab != shift(lab, 0, 1)); on = A[..., 3] > 0; e = np.hypot(_gx - FX + 10 * d.dx, (_gy - FY + 40) * 1.4)
        c &= on & (e < 14 + f * 22) & ((lab * 7) % 3 != 0); lay = st.front; lay.put(c, IICE[7]); lay.put(shift(c, 1, 1) & on & ~c, IICE[1])
        R = np.random.default_rng(f)
        for i in range(2 + f): x, y = FX + R.uniform(-30, 30) * (1 if not d.near else .6), FY - R.uniform(10, 40); drop(st.debris, x, y, (1.2, .6, 1.8)[i % 3], R.uniform(-3, 3), -2)
        chill(st, np.ones((H, W), bool), SWAP, ('debris',)); st.pool(FX, FY - 6, 56, COLD, .24 + .05 * f); return
    t = f - 4; o = []
    for j, x, y, h in P:
        r = np.random.default_rng(700 + j); dx_, dy_ = x - FX, y - FY + h
        o.append((j, x, y, h, t - r.uniform(0, 1.2), dx_ * .07 + r.uniform(-1.4, 1.4), (dy_ * .05 + r.uniform(-.8, .8)) * K, r.uniform(0, 2.2)))
    fall(st, st.front, A, lab, o, 1 - smooth(f, 11, 15), 2.0, 2.6)
    if t < 6:
        for i in range(11):
            r = np.random.default_rng(80 + i); a, s = r.uniform(0, 6.28), r.uniform(.5, 1); x, y = FX + math.cos(a) * 34 * s * (t + 1) / 6, FY - 22 - math.sin(a) * 20 * s * (t + 1) / 6 + t * t * .6; rr = (5.5 - .7 * t) * s
            if rr > 1.4: puffs(st.debris, [(x, y, rr, 1.0)], MIST, w=t / 6, seed=i)
    st.pool(FX, FY - 6, 56, COLD, .30 * (1 - t / 12))


@lru_cache(None)
def iwwb_rime(name):
    """the crust of ice under the frozen breaker: wider than IW's, stretched along the way of the shot, heaviest under the wave"""
    d = Dir(name); gx, gy = d.dx, d.dy / K; n = math.hypot(gx, gy); ux, uy = gx / n, gy / n; vx, vy = -uy, ux
    L = ((-36, 0, 54, 30), (-88, -6, 20, 18), (16, 10, 18, 14), (6, -16, 16, 12), (-64, 22, 16, 12), (-20, -24, 16, 11))      # under the whole frozen wave, a ragged fringe round its foot
    lobes = tuple((u * ux + v * vx, u * uy + v * vy, math.hypot(ru * ux, rv * vx), math.hypot(ru * uy, rv * vy)) for u, v, ru, rv in L)
    return Rime(181 + len(name), lobes, n=30, inner=3, grain=10)


RCOLS = (IICE[1], IICE[2], IICE[3], IICE[4], IICE[5])


def iwwb_impact(st, d, f):
    """the burst, the breaker rearing up out of it, its freezing, the frozen wave standing and glinting, its break; under it the crust of ice spreads"""
    if f < 3: st.pool(FX, FY - 8, 46, WB_GLOW, (.40, .30, .18)[f]); wwwb_sheet(st, d, f)
    if f == 0: st.impact.put(np.hypot(_gx - FX, (_gy - FY + FLY) * 1.2) < 5, AQ[7]); st.impact.put(np.hypot(_gx - FX, (_gy - FY + FLY) * 1.2) < 2.5, hx('#ffffff'))
    if 3 <= f < FR:
        hw, k, c, tl_ = _W.GROW[RISE[f]]; _W.wave(st, d, RISE[f] - 6, hw, k, c, rel=_W.REL, tail=tl_)
        if f == 3: wwwb_sheet(st, d, 3, .55)
        if d.away: wwwb_backfix(st, d, f, 1.0)
        if f >= 5: st.pool(FX, FY - 6, 56, COLD, .08 * (f - 4))
    elif FR <= f < FR + HOLD:
        g = f - FR; iwwb_breaker(st, d, g); st.pool(FX, FY - 6, 56, COLD, .12 + .16 * smooth(g, 3, 6))
        if 4 <= g <= 6: _I.glare(st, FX - 70 + (g - 4) * 70, 9)
        if g >= 6: _I.mist(st, d, g - 6, .9 * smooth(g, 5, 8))
    elif FR + HOLD <= f < FR + HOLD + SH:
        g = f - FR - HOLD; iwwb_restore(st, d.name); st.pool(FX, FY - 6, 56, COLD, .28 + .03 * math.sin(g)); _I.glare(st, FX - 80 + g * 32, 6); _I.mist(st, d, g + HOLD - 6, .9)
    elif f >= FR + HOLD + SH: iwwb_shatter(st, d, f - FR - HOLD - SH)
    if f >= FR - 1: iwwb_rime(d.name).draw(st.ground, (14, 22, 30, 38, 46, 56, 70, 999)[min(f - FR + 1, 7)], cols=RCOLS)      # the ground freezes with the wave
    if f >= FR + 2: ie_mist(st, f - NI, NF, rel=FR + 4 - NI, k=.75, n=3)


def iwwb_residue(st, d, f, end=False):
    """the crust of ice with its raised rim and sand gaps: a light glides over it, cold mist creeps low, stars twinkle; at the end it thaws from the edges"""
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = iwwb_rime(d.name).draw(st.ground, 999, .9 * k, cols=RCOLS)
    ie_mist(st, T, NF, stop=0 if end else None, k=.75 * (1 - k), n=3)
    if not end: ys, xs = np.nonzero(on[::3, ::3]); pts = list(zip(xs * 3, ys * 3)) or [(FX, FY)]; ie_glints(st, T, NF, pts, n=6)
    st.pool(FX, FY, 50, COLD, .18 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


# ------------------------------------------------------------------------------------------------ the hit on a wall
@lru_cache(None)
def iwwb_wallice(name):
    """WWW_bow's wide splat on the wall at the moment it freezes, and its pieces"""
    d = Dir(name); s = Stage(); wb_wall(s, d, 5, WWWB_K, 13, 11, WB_LEAN); A = s.impact.a.copy(); G = s.ground.a.copy(); M = A[..., 3] > 0; ys, xs = np.nonzero(M); r = np.random.default_rng(29)
    n = min(12, len(ys)); idx = r.choice(len(ys), n, replace=False); P = np.stack([xs[idx], ys[idx]], 1).astype(np.float32); lab = np.full((H, W), -1, np.int32); d2 = (xs[:, None] - P[None, :, 0]) ** 2 + (ys[:, None] - P[None, :, 1]) ** 2; lab[ys, xs] = d2.argmin(1)
    V = [(-d.dx * r.uniform(.3, 1.2), r.uniform(-.2, .8), r.uniform(2.5, 4.5)) for _ in range(n)]; return A, G, lab, P, V


IWWB_WSPIKE = ((-.5, 13), (.9, 10), (2.3, 11), (3.6, 9), (-1.7, 8))     # crystals that burst out of the frozen splat: angle on the wall, length


def iwwb_wall(st, d, f):
    """the water arrow splats wide on the wall and freezes where it is: white, then pale blue ice with icicle runs; crystals burst out of it; it cracks and the pieces drop off"""
    if f < 5: wb_wall(st, d, f, WWWB_K, 13, 11, WB_LEAN); return
    A, G, lab, P, V = iwwb_wallice(d.name); A = A.copy(); G = G.copy(); L_ = type('L', (), {})()
    for a in (A, G): L_.a = a; iwb_freeze(L_, np.ones((H, W), bool), [IICE[5], IICE[6], IICE[7], IICE[7], IICE[7]] if f == 5 else IICE, (60, 120, 180, 230) if f == 5 else ICUT)
    if f > 5: L_.a = A; m = (np.hypot(_gx - FX, _gy - FY + FLY) > 11 - (f - 6) * .9) & (_gy < FY - FLY + 5); iwb_freeze(L_, m, RIMEF, (100, 180, 235))      # rime creeps in from the tips; the runs below stay clear icicles
    iwb_put(st.ground, G)
    if f < 11:
        if f == 10: iwb_cracks(A, lab)
        iwb_put(st.impact, A); g = smooth(f, 5, 8)
        for i, (a, Lc) in enumerate(IWWB_WSPIKE):
            if g > 0: crystal3(st.impact, FX + math.cos(a) * 5, FY - FLY - math.sin(a) * 5, Lc * g, 2.4 + Lc * .08, math.pi / 2 - a, i, .35, 40 + i, [IICE[1], IICE[2], IICE[3], IICE[4], IICE[5], IICE[6]], 1.0, INKI, 5, .45, (255, 255, 255), .30)
    else: iwb_shatter(st.impact, A, lab, P, V, f - 10, FY)
    st.pool(FX, FY, 32, COLD, (0, 0, 0, 0, 0, .40, .32, .26, .22, .18, .15, .11, .08, .05, .02, 0)[f])


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': iwwb_charge(st, d, f)
    elif phase == 'release': iwwb_release(st, d, f)
    elif phase == 'arrow': iwwb_arrow(st, d, f)
    elif phase == 'arrow_start':
        wb_arrow_start(st, d, f, iwwb_arrow); b = 8 + STEP * f; iwwb_shadecut(st, d, f)
        if f < 3: wb_clear(st, d, ('projectile', 'shadow'), -b * d.dx, -b * d.dy)      # facing S the arrow shows only once it is past her boots
    elif phase == 'impact': iwwb_impact(st, d, f); st.mark('wave_front_ground', FX, FY)
    elif phase == 'impact_wall': iwwb_wall(st, d, f)
    else: iwwb_residue(st, d, f, phase == 'residue_end')
    wb_front_clip(st, d, phase, f, 10 * WWWB_K)
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'wave_rises'), (FR, 'freezes'), (FR + HOLD, 'frozen'), (FR + HOLD + SH, 'ice_cracks'), (FR + HOLD + SH + 4, 'ice_breaks'), (NI - 2, 'ice_gone')],
          'impact_wall': [(0, 'wall_contact'), (5, 'freezes'), (11, 'ice_breaks')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = {'events': ev.get(phase, []), 'next': {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}[phase]}
    if phase == 'release': m['starts_together_with'] = 'arrow_start'
    if phase in ('arrow', 'arrow_start'): m.update(origin='projectile_center', projectile={'made_for_speed_px_per_s': SPEED, 'height_above_ground_px': FLY, 'moved_by': 'game'}, collision={'shape': 'circle', 'radius_px': 4, 'center': 'projectile_center'})
    if phase in ('arrow', 'arrow_start') and d.away: m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if phase == 'impact_wall': m.update(origin='projectile_center')
    sc = 1 / math.hypot(d.dx, d.dy / K)
    if phase == 'impact': m.update(origin='impact_center', depth_relative_to='target', faces='the way the arrow flew: the breaker rises over the enemy and freezes solid round him', swallow='the enemy is drawn between the layers back and front', ground_footprint={'shape': 'band', 'origin': 'impact_center', 'along_px': [round(-106 * sc), round(44 * sc)], 'half_width_px': 46})
    if phase in ('residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'center_along_px': round(-33 * sc), 'along_px': round(75 * sc), 'half_width_px': 42})
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY); r0 = HIT + 50 * NI; r1 = r0 + 700
    return {'len': r1 + 60 * NE_ + 400, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 50 * (FR + HOLD + SH + 6)}],
            'moments': [250, 750, 850, 1000, 1320, 1520, 1820, 2120, 2570, 2770, 3700],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': r0, 'until': r1, 'pos': at}, {'part': 'residue_end', 'at': r1, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
