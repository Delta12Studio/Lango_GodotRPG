"""IW bow - the Frost Spray arrow. Tier 2. Water and cold in one shot. While she draws, water winds round the arrow head into a glossy drop with a point of ice growing out of it;
on the release a ring of water jumps off, drops and splinters of ice fly on. The arrow flies as a cord of water that freezes behind it: blue and alive at the head, then a white band where it
turns, then lilac rime, and frozen drops fall out of it like hail. Where it strikes, W's crown of water bursts up round the enemy and freezes where it stands: white from the tips down,
then teal ice with lilac rime creeping from the tips (IW's colours), glinting; it cracks white and shatters into pieces that fall and melt. The water on the ground freezes into a broken crust
of ice with a raised rim and sand showing through. On a wall the water splats, its runs freeze, and the ice shatters off. The water kit is W_bow's (wb_*), the crust is the ice-earth bows' Rime."""
from dirs import *
from sim import Sparks, _gx, _gy
from WWW import Suds, drop, AQ, FOAM, RIM
from W import pond, spray, CROSS
from III import TONE, GRAIN_, COLD, Chips
from III_bow import Fly, tip, TIP, GRIP, cast_layer
from IW import ICE, RIME, BORN, DK
from IE_bow import Rime, ib_mist as ie_mist, ib_glints as ie_glints
from W_bow import (wb_At, wb_arrow, wb_arrow_start, wb_charge, wb_release, wb_burst, wb_crown, wb_wall, wb_marks, wb_meta, wb_clear, wb_thin, wb_burst_at, wb_front_clip, WB_FOAM, WB_WET, WB_GLOW, WB_LEAN, STEP, SPEED, FLY)

ID, NAME, TIER = 'IW', 'Frost Spray', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 16, 16, 12          # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 60, True, 'any'), 'residue_end': (NE_, 60, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
IWB_K = 1.25                                                           # the water arrow, against W's


# ------------------------------------------------------------------------------------------------ freezing
def iwb_lum(a): return .3 * a[..., 0] + .59 * a[..., 1] + .11 * a[..., 2]


def iwb_freeze(lay, M, pal, cut=(50, 75, 120, 170, 215)):
    """water turns to ice in M: every pixel takes the shade of pal that matches its lightness; the dark outline stays"""
    a = lay.a; L = iwb_lum(a.astype(np.float32)); m = M & (a[..., 3] > 0) & (L >= 30)
    if not m.any(): return
    idx = np.searchsorted(np.array(cut[:len(pal) - 1]), L[m]); idx = np.clip(idx, 0, len(pal) - 1); a[m, :3] = np.array(pal, np.uint8)[idx]
    rm = (a[..., 3] > 0) & (L < 30) & M; a[rm, :3] = DK


RIME_CUT = (90, 140, 190, 235)


# ------------------------------------------------------------------------------------------------ drawing the bow
def iwb_point(lay, F, x, y, k=1.0, up=0):
    """the point of ice that grows out of the front of the drop"""
    F.needle(lay, x, y, (12 * k, 0, 0), (1, 0, 0), 13 * k, 2.0 * k, seed=11, tail=.6, tip=.14, sides=4, lines=0, up=up)


def iwb_charge(st, d, f):
    """water winds round the arrow head into a drop; a point of ice grows out of its front, rime glints on it"""
    s_ = d.name == 'S'; wb_charge(st, d, f, 1.0 if s_ else IWB_K, 12); F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); v = F.at(1); n = math.hypot(v[0], v[1]) or 1
    iwb_point(lay, F, x + v[0] / n * 2, y + v[1] / n * 2, .5 if s_ else 1.0)      # facing S the arrow points at the viewer over her legs: only a short point
    if d.name != 'S':
        for i, age, life, r in cyc(f, NC, 2, 5, 47): q = (0, 1, 2, 1, 0)[int(age)]; p = F.at(r.uniform(4, 16), 0, 0); X, Y = x + p[0] + r.uniform(-1, 1), y + p[1] - 2; lay.px(X - q, Y, RIME[3], 2 * q + 1, 1); lay.px(X, Y - q, RIME[3], 1, 2 * q + 1); lay.px(X, Y, RIME[4])


def iwb_release(st, d, f):
    """the string is let go: W's ring of water and flung drops, and with them thin splinters of ice shot along the way of the arrow"""
    F = Fly(d); x, y = wb_burst_at(d.name); lay = cast_layer(st, d)
    L, o, wd, up = ((11, 6, 1.9, 3), (13, 13, 2.0, 2), (12, 20, 1.8, 1), (9, 26, 1.5, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        for i, (b, c, l) in enumerate(((-.36, .3, .9), (.38, .15, 1.0), (0, -.32, .75))): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(lay, x, y, tuple(v * (o + L * l)), tuple(v), L * l, wd, seed=20 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
    wb_release(st, d, f, IWB_K)
    if f < 2: hx_, hy_ = x + d.dx * (7 + 9 * f) * IWB_K, y + d.dy * (7 + 9 * f) * IWB_K; iwb_point(lay, F, hx_, hy_, .9, 2 - f)
    if f < 2: wb_clear(st, d, ('cast', 'cast_back'))


# ------------------------------------------------------------------------------------------------ the flight
def iwb_arrow(st, d, f, off=(0, 0)):
    """W's water arrow, bigger, its cord freezing behind the head: blue, a white band where it turns, then lilac rime; frozen drops fall out of it. A point of ice leads the drop"""
    wb_arrow(st, d, f, off, IWB_K, 40., 0); F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; ux, uy = d.dx, d.dy; tr = st.trail
    S = -((_gx - x) * ux + (_gy - y) * uy); M = (_gx - x) * -uy + (_gy - y) * ux; j = 2.5 * wavp(71, (S + STEP * f) / 4, M / 3, int(STEP * N / 4), 16)
    iwb_freeze(tr, (S + j > 36), RIME, RIME_CUT); iwb_freeze(tr, (S + j > 22) & (S + j <= 36), ICE); iwb_freeze(tr, (S + j > 16) & (S + j <= 22), BORN)
    for i, age, life, r in cyc(f, N, 9, (4.0, 6.0), 93):             # frozen drops fall out of the rime like hail
        s0 = r.uniform(22, 44) + STEP * age; side = r.uniform(-1, 1) * (2 + age); z = r.uniform(.2, 1.2) * age - .6 * age * age; X, Y = x - ux * s0 - uy * side, y - uy * s0 + ux * side - z
        if Y < FY + off[1] + 2: c = (RIME[3], ICE[4], RIME[2])[i % 3]; tr.px(X, Y, c, 2 if i % 3 == 0 else 1, 2 if i % 3 == 0 else 1); tr.px(X, Y + (2 if i % 3 == 0 else 1), DK)
    tr.cut(S > 84)                                                    # hail that falls further behind is gone: it never reaches back to her
    iwb_point(st.projectile, F, x + ux * 9 * IWB_K, y + uy * 9 * IWB_K, 1.0)


# ------------------------------------------------------------------------------------------------ the hit
FZ, BRK = 6, 15                                                        # impact frame on which the crown starts to freeze, and on which the ice breaks
IWB_UP = (.45, .80, 1.0, 1.0, 1.0, 1.0)
IWB_R, IWB_TOP = 14.5, 36.


@lru_cache(None)
def iwb_crown():
    """the crown of water as it stands at the moment it freezes (W_bow's crown, T = 4: all five arms up): its back and front layers"""
    s = Stage(); wb_crown(s, FZ - 2, -2, 4, 1.0, 1.0, False, IWB_R, IWB_TOP); return s.back.a.copy(), s.front.a.copy()


@lru_cache(None)
def iwb_cells(n=13, seed=17):
    """the pieces the ice crown will break into: cells round random points, a little taller than wide"""
    B, F_ = iwb_crown(); M = (B[..., 3] > 0) | (F_[..., 3] > 0); ys, xs = np.nonzero(M); r = np.random.default_rng(seed); idx = r.choice(len(ys), n, replace=False); P = np.stack([xs[idx], ys[idx]], 1).astype(np.float32)
    lab = np.full((H, W), -1, np.int32); d2 = (xs[:, None] - P[None, :, 0]) ** 2 + ((ys[:, None] - P[None, :, 1]) * .75) ** 2; lab[ys, xs] = d2.argmin(1)
    V = [((cx - FX) * .16 + r.uniform(-.7, .7), r.uniform(.4, 2.4), r.uniform(3.5, 6.5)) for cx, cy in P]; return lab, P, V


def iwb_frozen(f):
    """the frozen crown on impact frame f (from FZ on): (back, front) RGBA. It freezes from the tips down in a white band; then lilac rime creeps down from the tips and a light glides over it"""
    B, F_ = [a.copy() for a in iwb_crown()]; M = (B[..., 3] > 0) | (F_[..., 3] > 0); ys = np.nonzero(M.any(1))[0]; top, bot = ys[0], ys[-1]; hh = bot - top; g = f - FZ
    line = top + hh * (.38, .78, 1.2)[g] if g < 3 else 999; jag = 2 * wavp(73, _gx / 3, _gy * 0, 64, 16); rime = top + (3 + 2.2 * g if g >= 2 else 0) + 1.5 * jag
    for a in (B, F_):
        L_ = type('L', (), {})(); L_.a = a; fr = _gy + jag < line
        iwb_freeze(L_, fr & (_gy + jag >= line - 4), BORN); iwb_freeze(L_, fr & (_gy + jag < line - 4), ICE); iwb_freeze(L_, fr & (_gy < rime), RIME, RIME_CUT)
        if 3 <= g < 8: c = -40 + 22 * (g - 3); bd = (np.abs((_gx - FX) + .6 * (_gy - FY + 20) - c) < 1.6) & (a[..., 3] > 0) & (iwb_lum(a.astype(np.float32)) > 90); a[bd, :3] = ICE[5]
    return B, F_


def iwb_put(lay, A):
    m = A[..., 3] > 0; lay.a[m] = A[m]


def iwb_cracks(A, lab):
    """the cell borders show as white cracks just before it breaks"""
    e = ((lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1))) & (lab >= 0) & (A[..., 3] > 0) & (np.roll(lab, 1, 0) >= 0) & (np.roll(lab, 1, 1) >= 0); A[e, :3] = BORN[3]


def iwb_shatter(lay, A, lab, P, V, k, floor):
    """the pieces of A, k frames after the break: thrown a little outward, they fall, lie a moment and melt"""
    for i, (cx, cy) in enumerate(P):
        m = (lab == i) & (A[..., 3] > 0)
        if not m.any(): continue
        vx, vy, life = V[i]; Y, X = np.nonzero(m); dy = -vy * k + .85 * k * k; dy = min(dy, floor - Y.max()); dx = vx * k * (1 if dy < floor - Y.max() else .6)
        if k > life:                                                  # it melts: shrinks from its edges
            m = cv2.erode(m.astype(np.uint8), CROSS, iterations=int(k - life + 1)).astype(bool)
            if not m.any(): continue
            Y, X = np.nonzero(m)
        Y2, X2 = np.round(Y + dy).astype(int), np.round(X + dx).astype(int); ok = (Y2 >= 0) & (Y2 < H) & (X2 >= 0) & (X2 < W); lay.a[Y2[ok], X2[ok]] = A[Y[ok], X[ok]]


IWB_LOBES = ((-4, -1, 24, 15), (14, -5, 14, 10), (-21, 6, 11, 8), (16, 7, 10, 7), (1, 10, 13, 7))
ICECOLS = (ICE[0], ICE[1], ICE[2], ICE[3], ICE[4])
@lru_cache(None)
def iwb_rime(): return Rime(171, IWB_LOBES, n=18)


@lru_cache(None)
def iwb_break_fx():
    return Chips(75).add(BRK, 8, FX, FY - 4, z=(8, 30), up=(1, 4), sp=(2, 5), size=(1.4, 2.6), g=2.3, spread=11), Sparks(76).add(BRK, 14, FX, FY - 24, ang=(-3.1, 0), speed=(3, 8), life=(3, 6), g=.5, drag=.9, spread=12)


def iwb_impact(st, f):
    """the water arrow bursts; W's crown of water leaps up round the enemy and freezes where it stands, white from the tips down, then teal ice with lilac rime; it glints,
    cracks white and shatters into pieces that fall and melt. The water on the ground freezes into a broken crust"""
    D = wb_At()
    if f < FZ + 3: pond(st, D, min(f, FZ) - 2, WB_WET[min(f, 5)] * 1.15, clamp((f - FZ) / 3))
    if f >= FZ: iwb_rime().draw(st.ground, (8, 15, 22, 30, 60)[min(f - FZ, 4)], cols=ICECOLS)
    if f < 4: wb_burst(st, f, 1.3, 16)
    if f < FZ: wb_crown(st, f - 2, -2, 4, IWB_UP[f], WB_FOAM[f], False, IWB_R, IWB_TOP); spray(st, D, f - 2, -2, 4, IWB_R, 0)
    elif f < BRK:
        B, F_ = iwb_frozen(f)
        if f == BRK - 1: lab = iwb_cells()[0]; iwb_cracks(B, lab); iwb_cracks(F_, lab)
        iwb_put(st.back, B); iwb_put(st.front, F_)
    else:
        lab, P, V = iwb_cells(); B, F_ = iwb_frozen(BRK - 1); k = f - BRK + 1; iwb_shatter(st.back, B, lab, P, V, k, FY - 1); iwb_shatter(st.front, F_, lab, P, V, k, FY + 6)
    C, S_ = iwb_break_fx(); C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9)
    if f < FZ + 2: st.pool(FX, FY - 4, 36, WB_GLOW, (.30, .30, .26, .24, .22, .20, .12, .06)[f])
    st.pool(FX, FY, 40, COLD, (0, 0, 0, 0, 0, 0, .30, .40, .34, .28, .24, .22, .22, .24, .28, .30, .24, .18, .13, .09, .05, .02)[f])
    if f >= FZ: ie_mist(st, f - NI, NF, rel=FZ + 4 - NI, k=.7, n=3)


def iwb_residue(st, f, end=False):
    """the crust of ice with its raised rim and sand gaps: a light glides over it, cold mist creeps low, stars twinkle; at the end it thaws from the edges"""
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = iwb_rime().draw(st.ground, 999, .9 * k, sheen=None if end else T / NF, cols=ICECOLS)
    ie_mist(st, T, NF, stop=0 if end else None, k=.7 * (1 - k), n=3)
    if not end: ys, xs = np.nonzero(on[::3, ::3]); pts = list(zip(xs * 3, ys * 3)) or [(FX, FY)]; ie_glints(st, T, NF, pts)
    st.pool(FX, FY, 36, COLD, .15 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


# ------------------------------------------------------------------------------------------------ the hit on a wall
@lru_cache(None)
def iwb_wallice(name):
    """W_bow's splat on the wall at the moment it freezes, and its pieces"""
    d = Dir(name); s = Stage(); wb_wall(s, d, 5, IWB_K, lean=WB_LEAN); A = s.impact.a.copy(); G = s.ground.a.copy(); M = A[..., 3] > 0; ys, xs = np.nonzero(M); r = np.random.default_rng(23)
    n = min(9, len(ys)); idx = r.choice(len(ys), n, replace=False); P = np.stack([xs[idx], ys[idx]], 1).astype(np.float32); lab = np.full((H, W), -1, np.int32); d2 = (xs[:, None] - P[None, :, 0]) ** 2 + (ys[:, None] - P[None, :, 1]) ** 2; lab[ys, xs] = d2.argmin(1)
    V = [(-d.dx * r.uniform(.3, 1.2), r.uniform(-.2, .8), r.uniform(2.0, 4.0)) for _ in range(n)]; return A, G, lab, P, V


def iwb_wall(st, d, f):
    """the water arrow splats flat on a wall and its runs freeze where they are: white, then teal ice; it glints, cracks and the pieces drop off"""
    if f < 5: wb_wall(st, d, f, IWB_K, lean=WB_LEAN); return
    A, G, lab, P, V = iwb_wallice(d.name); A = A.copy(); G = G.copy(); L_ = type('L', (), {})()
    L_.a = A; iwb_freeze(L_, np.ones((H, W), bool), BORN if f == 5 else ICE); L_.a = G; iwb_freeze(L_, np.ones((H, W), bool), BORN if f == 5 else ICE)
    if f > 5: L_.a = A; iwb_freeze(L_, (np.hypot(_gx - FX, _gy - FY + FLY) > 9 - (f - 6) * .8) & (_gy < FY - FLY + 4), RIME, RIME_CUT)      # rime creeps in from the tips of the star; the runs below stay as clear icicles
    iwb_put(st.ground, G)
    if f < 10:
        if f == 9: iwb_cracks(A, lab)
        iwb_put(st.impact, A)
    else: iwb_shatter(st.impact, A, lab, P, V, f - 9, FY)
    st.pool(FX, FY, 26, COLD, (0, 0, 0, 0, 0, .34, .26, .20, .16, .13, .10, .08, .06, .04, .02, 0)[f])


def iwb_shadecut(st, d, f):
    """the shadow of the cord only lies where the cord has been: never behind the bow"""
    tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; S = -((_gx - FX) * d.dx + (_gy - FY) * d.dy)
    if 'shadow' in st.L: st.L['shadow'].cut(S > 8 + STEP * f - along + 2)


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': iwb_charge(st, d, f)
    elif phase == 'release': iwb_release(st, d, f)
    elif phase == 'arrow': iwb_arrow(st, d, f)
    elif phase == 'arrow_start':
        wb_arrow_start(st, d, f, iwb_arrow); b = 8 + STEP * f; iwb_shadecut(st, d, f)
        if f < 3: wb_clear(st, d, ('projectile', 'shadow'), -b * d.dx, -b * d.dy)      # facing S the arrow shows only once it is past her boots
    elif phase == 'impact': iwb_impact(st, f)
    elif phase == 'impact_wall': iwb_wall(st, d, f)
    else: iwb_residue(st, f, phase == 'residue_end')
    wb_front_clip(st, d, phase, f, 12 * IWB_K)                         # facing S, SE, SW: nothing on her, the trail only past her boots
    return st


def meta(anim, d, phase):
    m = wb_meta(d, phase, {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'splash_rises'), (FZ, 'freezes'), (BRK, 'ice_breaks'), (NI - 2, 'ice_gone')], 'impact_wall': [(0, 'wall_contact'), (5, 'freezes'), (10, 'ice_breaks')], 'residue_end': [(NE_ - 1, 'ground_clear')]}, 28, NE_)
    if phase == 'impact': m['note'] = 'layer back goes behind the one who is hit, layer front before him'
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500                                     # ms in the preview


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY); r0 = HIT + 50 * NI; r1 = 2700
    return {'len': 3500, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + BRK * 50 + 50}], 'moments': [250, 550, 750, 850, 1000, 1320, 1520, 1870, 2600],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': r0, 'until': r1, 'pos': at}, {'part': 'residue_end', 'at': r1, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
