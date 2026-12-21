"""WW bow - the Strong Jet arrow. Tier 2. The arrow flies as a hard cord of deep blue water with two white threads screwed round it under pressure (WW's jet), a glossy head in front.
Where it strikes, it bursts open like WW's jet does: a big torn flower of water with boiling foam on every tongue and a white heart. Then the pressure is gone: the water comes down as one heavy
torn wall, and the surge runs out over the ground as a ring of white foam with streaming water behind it (the fan of the original), and leaves a wide puddle that dries.
On a wall it splats wide and runs down. The water-arrow kit is W_bow's (wb_*)."""
from dirs import *
from WWW import Suds, drop, flat, outline, isl, edge, shift, stain, AQ, FOAM, RIM
from W import rope, pond, spray, CROSS
from III_bow import Fly, tip, TIP, GRIP
from W_bow import (wb_At, wb_head, wb_shed, wb_shadow, wb_arrow_start, wb_charge, wb_release, wb_burst, wb_thin, wb_wall, wb_marks, wb_meta, wb_timeline, wb_clear, wb_crown, wb_burst_at, wb_front_clip, WB_GLOW, WB_LEAN, STEP, SPEED, FLY)

ID, NAME, TIER = 'WW', 'Strong Jet', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 14, 16, 10
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 80, True, 'any'), 'residue_end': (NE_, 70, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
WWB_K = 1.3                                                            # how much bigger than the Water arrow


# ------------------------------------------------------------------------------------------------ the jet arrow
def wwb_paint(lay, M, T, deep=.22):
    """WW's deep blue beam: the cord in darker tones, a dark rim round it"""
    on, s, c, h, up = M; w_ = T / 8; m = cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on; lay.put(m, RIM)
    t = .48 + .15 * h + .36 * up + .10 * wavp(11, c * 1.6, s * 5 - w_ * 4, 32, 4) - deep; t = np.where((h > .55) & (up > 0), np.maximum(t, .70 + .12 * h), t); t = np.where(h < -.72, np.minimum(t, .18), t)
    flat(lay, on, np.clip(t, .03, .999), AQ, .45, 4)


def wwb_cord(lay, x, y, ux, uy, f, n, L=46., w0=3.8, amp=1.6, seed=0):
    """the hard cord behind the head, and the two white threads screwed round it. Its swellings and the screw stand still in the air: here they run back with the speed of the flight"""
    run = STEP * n; s = np.linspace(0, 1, 70); S = L * s; nx, ny = -uy, ux
    o = amp * np.clip(S / 12, 0, 1) * (1 + .6 * s) * np.sin(2 * math.pi * (S / run * 3 - f / n * 3) + seed); sw = .86 + .20 * np.sin(2 * math.pi * (S / run * 6 - f / n * 6) + 1.3 + seed)
    w = np.maximum(.8, (w0 * (1 - s) ** .7 + .6) * sw * np.clip(S / 5 + .6, 0, 1)); X, Y = x - ux * S + nx * o, y - uy * S + ny * o
    M = rope(X, Y, w, 2 * math.pi * (S / run * 4 - f / n * 4) + seed, 2, .30); wwb_paint(lay, M, f * 8 / n)
    for j in range(2):                                                # the threads: only the turns in front of the beam show
        ph = 2 * math.pi * (S / run * 4 - f / n * 4) + j * math.pi + seed; R = w * 1.05 + .4; cx, cy = X + nx * R * np.sin(ph), Y + ny * R * np.sin(ph) - .25 * R * np.cos(ph); fr = np.cos(ph) > -.15
        for i in range(len(S) - 1):
            if fr[i] and fr[i + 1] and S[i] > 2: lay.line([(cx[i], cy[i]), (cx[i + 1], cy[i + 1])], FOAM[3] if np.cos(ph[i]) > .2 else FOAM[2], 1)
    return M[0]


def wwb_arrow(st, d, f, off=(0, 0), k=WWB_K, L=46.):
    x, y = FX + off[0], FY - FLY + off[1]; ux, uy = d.dx, d.dy; tr, pr = st.trail, st.projectile; wb_shadow(st, FX + off[0], FY + off[1], ux, uy, L, k); st.pool(FX, FY, 24 * k, WB_GLOW, .13)
    hx_, hy_ = x + ux * 10 * k, y + uy * 10 * k; wb_shed(tr, x, y, ux, uy, f, N, L, 12, 95, 1.15); wwb_cord(tr, hx_ - ux * 2 * k, hy_ - uy * 2 * k, ux, uy, f, N, L)
    for i, age, life, r in cyc(f, N, 8, (2, 4), 97):                     # foam torn off the jet
        S = r.uniform(8, L * .75) + STEP * age; side = r.uniform(-1, 1) * (3 + age); X, Y = x - ux * S - uy * side, y - uy * S + ux * side - .4 * age; tr.px(X, Y, FOAM[3] if i % 2 else FOAM[2], 1 + (i % 3 == 0), 1)
    wb_head(pr, hx_, hy_, ux, uy, 3.4 * k)


# ------------------------------------------------------------------------------------------------ the hit: WW's flower, its fall and the surge
class wwb_At:
    """a stand-in for a direction, for WW's burst: the jet comes straight down onto the point of the hit, so its flower opens the same all round"""
    name, dx, dy, near, away = 'S', 0.0, 1.0, False, False
    hand = (FX, FY - 90)
    def P(s, u, v=0., z=0.): return FX + v, FY - z


WWB_UP = (.45, .80, 1, 1, 1, 1, .95, .80, .55, .28, .06, 0, 0, 0, 0, 0, 0, 0, 0, 0)     # how much of its height the crown has, impact frame by frame
WWB_FOAM = (.6, .9, 1, 1, 1, 1, 1, .9, .7, .45, .25, .1, 0, 0, 0, 0, 0, 0, 0, 0)
WWB_WET = (.15, .30, .45, .60, .75, .90, 1.0, 1.1, 1.2, 1.3, 1.38, 1.45)
WWB_POND = 1.45
WWB_ARCS = ((-2.55, .62, 1.0), (-1.05, .50, .62), (.35, .70, .92), (1.75, .46, .70), (2.75, .30, .48))     # the surge breaks into arcs: middle angle, half width (radians), strength


def wwb_arc(a):
    """how strong the surge runs at the ground angles a: uneven arcs with gaps between them (0 in a gap)"""
    a = np.asarray(a, np.float32); s = np.zeros_like(a)
    for m, w, k in WWB_ARCS: da = np.abs((a - m + math.pi) % (2 * math.pi) - math.pi); s = np.maximum(s, k * np.clip(1 - (da / w) ** 2, 0, 1) ** .7)
    return s


def wwb_lobe(a):
    """the puddle reaches farther where the surge ran strongest"""
    return .80 + .30 * wwb_arc(a) + .05 * np.sin(np.asarray(a) * 7 + 1.3)


def wwb_pond(st, T, k, dry=0.0):
    """W's puddle, laid out in lobes where the surge ran strongest (it is not a round pool): shallow water on wet sand: a soft dark wet edge, then clear pale water the ground shows through, a slow shimmer, two or three glints"""
    if k <= .05: return
    x, y = FX, FY; r = np.hypot(_gx - x, (_gy - y) / K) / wwb_lobe(np.arctan2((_gy - y) / K, _gx - x)); X, Y = _gx - x + 64, _gy - y + 64; n = .8 * wavp(36, X / 12, Y / 8) + .45 * wavp(37, X / 6, Y / 4); e = 21 * k - r + 4.0 * n; wet = isl(cv2.medianBlur((e > -4).astype(np.uint8), 5).astype(bool), 20)
    if dry < 1: stain(st, wet, .16 * (1 - dry)); stain(st, wet & ~cv2.erode(wet.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), .12 * (1 - dry))      # damp sand, a little darker where it soaks in at the rim
    m = isl(cv2.medianBlur((e + 9 * dry * wavp(35, X / 8, Y / 4.5) > 1.5 + 25 * dry).astype(np.uint8), 5).astype(bool), 14)
    if not m.any(): return
    lay = st.residue; fade = clamp(1 - dry * 1.3); w_ = T / 8; rim = m & ~cv2.erode(m.astype(np.uint8), CROSS, iterations=2).astype(bool)
    lay.alpha = .38 + .10 * fade; lay.put(m, AQ[4])                                                            # the clear water: pale blue, the sand shows through
    core = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8), iterations=2).astype(bool); lay.alpha = .28 * fade; lay.put(isl(core, 12), AQ[3])      # a little deeper and bluer in the middle
    sh = np.sin(r / 2.3 - 2 * math.pi * w_ + 1.6 * wavp(38, X / 7, Y / 5)) + .5 * wavp(39, X / 5, Y / 3.5)       # the shimmer: soft light bands that run out from the middle
    lay.alpha = .30 * fade; lay.put(isl(m & ~rim & (sh > .95), 3), AQ[6])
    lay.alpha = .45; lay.put(rim & ~edge(m, 0, -1), AQ[2]); lay.alpha = .55; lay.put(isl(edge(m, 0, 1), 3), AQ[1])           # the wet edge, darkest on the near side
    lay.alpha = .80 * fade; lay.put(isl(edge(m, 0, -1) & (_gy < y - 1) & (np.cos(np.arctan2(_gy - y, _gx - x) * 2 + .7) > -.2), 3), AQ[6]); lay.alpha = 1.0      # the far lip catches the sky
    a = np.arctan2((_gy - y) / K, _gx - x); R = np.sqrt(np.clip(m.sum() / math.pi / K, 1, None))
    for i, (aa, q, L) in enumerate(((-2.45, .50, 5), (.35, .42, 2), (-1.15, .78, 2))):            # glints, far apart and never level with each other: one long streak on the sunlit side, two small sparks
        L = L * (.75 + .25 * math.sin(2 * math.pi * w_ + i * 2.2)) * fade; gx, gy = x + math.cos(aa) * R * q, y + math.sin(aa) * R * q * K
        if L >= 1 and m[int(gy), int(gx)]: lay.line([(gx - L / 2, gy), (gx + L / 2, gy)], hx('#ffffff') if i == 0 else AQ[7], 1)



def wwb_surge(st, f, t0=6, life=13, R0=14., R1=54.):
    """the water that falls back runs out over the ground in every direction: a racing sheet of water with streaks that point outward, a thick curl of white foam on its rim;
    far half behind the enemy, near half in front. It slows, thins, tears into patches and sinks into the puddle"""
    t = (f - t0) / life
    if not 0 <= t < 1: return
    e = 1 - (1 - t) ** 1.7; R = R0 + (R1 - R0) * e; X, Y = _gx - FX, (_gy - FY) / K; D = np.hypot(X, Y); a = np.arctan2(Y, X); sa = wwb_arc(a); open_ = clamp((t - .12) / .3)
    n = wavp(71, np.cos(a) * 5 + 30, np.sin(a) * 5 + 30, 64, 64); Rr = R * (1 - .22 * open_ * (1 - sa)) + 2.4 * n; Ri = Rr * (.30 + .55 * t ** .8) + 3 * wavp(72, np.cos(a) * 7 + 20, np.sin(a) * 7 + 20 + t, 64, 64)
    brk = wavp(76, a * 9 + 40, D / 7 + t * 2, 64, 64); on = (D < Rr) & (D > Ri) & (brk > -1.6 + 2.2 * t ** 1.6 - 1.2 * sa); on = isl(cv2.medianBlur(on.astype(np.uint8), 3).astype(bool), 12)
    lay = st.residue
    if on.any():                                                     # the racing sheet: dark inside, light toward the rim, streaks that point outward
        u = np.clip((D - Ri) / np.maximum(Rr - Ri, 1), 0, 1); sk = wavp(73, a * 13 + 50, D / 10 - t * 5, 64, 32); tt = .26 + .34 * u + .20 * sk; tt = np.where(sk > .75, np.maximum(tt, .78), tt)
        flat(lay, on, np.clip(tt, .03, .999), AQ, .5, 5); lay.put(edge(on, 0, -1) & (u < .5), AQ[1])
    B, F = Suds(None), Suds(None); lift = 5.0 * (1 - t) ** 1.2
    bb = 2 * math.pi * (np.arange(80) + .5) / 80; qq = wavp(75, (np.cos(bb) * 4 + 9)[None], (np.sin(bb) * 4 + 9)[None], 64, 64)[0]; kk = wavp(77, (np.cos(bb) * 6 + 3)[None], (np.sin(bb) * 6 + 3 + t * 3)[None], 64, 64)[0]
    for i in range(80):                                              # the curl of foam on the rim, in clumps; late it tears into pieces
        b, q, k_ = float(bb[i]), float(qq[i]), float(kk[i])
        st_ = float(wwb_arc(b))
        if st_ < .12 * open_ + .5 * t ** 1.5 or k_ < -1.6 + 2.0 * t ** 1.3 - st_: continue      # the rim tears into arcs, the weak ends first
        g = (1.1 + 1.6 * st_ * open_ + 1.6 * (1 - open_) + .8 * max(0, q + .4)) * (1 - .5 * t); rr = R * (1 - .22 * open_ * (1 - st_)) + 2.4 * q
        x, y = FX + math.cos(b) * rr, FY + math.sin(b) * rr * K - lift * (.6 + .4 * q); (F if math.sin(b) > -.05 else B).scr(x, y, g, 0)
        if t < .6 and i % 3 == 0: (F if math.sin(b) > -.05 else B).scr(x - math.cos(b) * 2.5, y - math.sin(b) * 2 * K - 1.5, g * .7, 0)
    for S_, L_ in ((B, st.back), (F, st.front)):
        m = S_.mask(isle=4)
        if m.any(): L_.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, RIM); S_.draw(L_, m, up=.06)
    r = np.random.default_rng(78)
    for i in range(22):                                              # spray flung off the curl, outward
        b = r.uniform(0, 2 * math.pi); t1 = r.uniform(0, .5); age = (t - t1) * life
        if not 0 < age < 4.5: continue
        rr = R0 + (R1 - R0) * (1 - (1 - t1) ** 1.7) + 3 * age; z = 4 + 3.2 * age - .9 * age * age
        if z > 0: drop(st.debris if math.sin(b) > 0 else st.back, FX + math.cos(b) * rr, FY + math.sin(b) * rr * K - z, (1.0, 1.4, 1.8)[i % 3], math.cos(b) * 3, math.sin(b) * 3 * K + 1.8 * age - 3)


def wwb_impact(st, f):
    T = f - 2; up = WWB_UP[f]; wb_burst(st, f, 1.35, 16, 81)
    wwb_pond(st, T, WWB_WET[min(f, 11)], 0)
    wb_crown(st, T, -2, 4, up, WWB_FOAM[f], f >= 6, 16.5, 40.)
    if up > 0: spray(st, wb_At(), T, -2, 4, 16.5, 0)
    wwb_surge(st, f)
    if up > .1: st.shade(FX, FY + 1, 22 * up, 11 * up)
    st.pool(FX, FY - 6, 46, WB_GLOW, max(.24 * up, (.36, .26, .14, 0)[min(f, 3)]))


def wwb_residue(st, f, n, gone=0.0):
    wwb_pond(st, f * 8 / n, WWB_POND, gone * 1.2); wb_thin(st)


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': wb_charge(st, d, f, WWB_K, 14)
    elif phase == 'release': wb_release(st, d, f, WWB_K)
    elif phase == 'arrow': wwb_arrow(st, d, f)
    elif phase == 'arrow_start': wb_arrow_start(st, d, f, wwb_arrow)
    elif phase == 'impact': wwb_impact(st, f)
    elif phase == 'impact_wall': wb_wall(st, d, f, WWB_K, 11, 9, WB_LEAN)
    else: wwb_residue(st, f, NF, 0 if phase == 'residue' else (f + 1) / NE_)
    wb_front_clip(st, d, phase, f, 10 * WWB_K)                         # facing S, SE, SW: nothing on her, the trail only past her boots
    return st


def meta(anim, d, phase):
    return wb_meta(d, phase, {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'splash_rises'), (6, 'surge_runs_out'), (9, 'splash_down'), (NI - 2, 'surge_gone')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}, 46)


def timeline(anim, d):
    T = wb_timeline(d, NI, NF); T['moments'] = [250, 750, 850, 1000, 1170, 1300, 1450, 1750, 2300]; return T


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
