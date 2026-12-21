"""II - Ice Fan. Tier 2: three long lances of glass open like a fan on her one hand, she throws all three at once, each flies its own way (the cast, and 0.26 rad to the left and to the right of it);
whoever is hit is locked in a block of thick crystals. It stands, cracks and comes down in heavy slabs.
The game moves every lance on its own (260 px/s, up to 150 px, 10 px above the ground): fly_left, fly and fly_right are solid ice drawn at their own true angle in all eight directions. Built on the flying-ice kit of I.py."""
from dirs import *
from sim import Sparks
from III import TONE, GRAIN_, COLD, Blade, Chips, needle3, puffs
from III_bow import Fly
from I import Way, lance, flight, wake, grains, breath, shadow, Flower, glints, snowburst, blades, HIT_NOTE

ID, NAME, TIER = 'II', 'Ice Fan', 2
NA, NG, N, NI, NF, NE_ = 12, 5, 12, 22, 16, 11                         # frames: launch, fly_start, fly (loop), impact, frost (loop), frost_end
SIDE = (('_left', -.26), ('', 0.0), ('_right', .26))                   # the three lances: part name, angle on the screen in rad
PH = {'launch': (NA, 50, False)}
for _s, _ in SIDE: PH['fly_start' + _s] = (NG, 50, False); PH['fly' + _s] = (N, 50, True)
PH.update({'impact': (NI, 50, False, 'any'), 'impact_b': (NI, 50, False, 'any'), 'frost': (NF, 60, True, 'any'), 'frost_end': (NE_, 60, False, 'any')})
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'caster_feet', 'body': 'cast_hold'}}
SPEED, RANGE, FLY, DELAY = 260., 150, 10, 110                           # px/s, px, px above the ground, ms after the cast at which the game lets them start at her feet
STEP = SPEED * .05
LEN, WID, TL = 46, 5.6, 64                                             # a lance: length, half width; length of its trail
SEED, TURN0 = (17, 47, 57), (4, 0, 8)                                   # every lance is another crystal and turns at its own moment


def go(d): return 7 if d.away else 6                                  # launch frame at which the game takes over. The lances are long and she holds them by the end, so the place where the game has them must be well in front of her hand (up the screen one picture later, see I.py)
def ahead(d): return SPEED * (go(d) * 50 - DELAY) / 1000              # 49.4 (62.4) px in front of her feet
def over(w, u): return FX + w.dx * u, FY + w.dy * u - FLY
def roll(i, T): return .9 + 2 * math.pi * ((T + TURN0[i]) % N) / N      # T = loop time, 0 = first frame of fly


# ================================================================================================ THE CAST
OPEN = (.95, .72, .44)                                                 # how wide the fan stands open in her hand (rad), frame by frame; then it closes to the true angle and flies


def tail(w, x, y): q = Fly(w).at(LEN * .40); return x - q[0], y - q[1]
def hang(lay, x0, y0, x1, y1, f, n, i):
    """the frost that hangs between her hand and the end of the lance; nothing where the two are too close together"""
    if math.hypot(x1 - x0, y1 - y0) > 13: wake(lay, x0, y0, x1, y1, f, 2.2, n, 5 + 9 * i, .92 if i == 1 else .58, 5.0)


def launch(st, d, f):
    """0 three splinters stand out of her raised hand like a fan; 1, 2 they grow to lances, white-cold, the hand goes forward; 3 thrown; then each is on its own line. Afterwards only the frost in the air is left"""
    far = d.away; lay = st.cast_back if far else st.cast; pr = st.back if far else st.projectile; tr = st.back if far else st.trail; G = go(d); u = ahead(d); hx_, hy = d.hand; order = sorted(range(3), key=lambda i: Way(d, SIDE[i][1]).dy)      # far lance first
    if f < 3:
        x, y = d.hand_at(f); L, wd, up = ((17, 2.7, 3), (31, 4.1, 2), (42, 5.2, 1))[f]
        if f < 2: grains(lay, x, y, (.40, .84)[f], 12, 29, (15, 27), math.atan2(y - FY + 26, x - FX))
        for i in order: w = Way(d, OPEN[f] * (i - 1)); q = Fly(w).at(L * .5 + 2); lance(pr, w, x + q[0], y + q[1], L * (1, .94, .97)[i], wd, roll=roll(i, f - G - NG), up=up, seed=SEED[i])
        if f == 2: w = Way(d); shadow(st, w, hx_ + w.dx * 16, FY + d.dy * 22, LEN, WID * 1.6, .8)
        st.pool(x + d.dx * 8, FY + d.dy * 14, (16, 24, 32)[f], COLD, (.18, .30, .40)[f])
    else:
        for i in order:
            w = Way(d, SIDE[i][1]); x1, y1 = over(w, u)
            if f < G:
                q0 = Fly(Way(d, OPEN[2] * (i - 1))).at(42 * .5 + 2); x0, y0 = hx_ + q0[0], hy + q0[1]; q = ((.26, .52, .76), (.16, .36, .58, .80))[far][f - 3]
                x, y = lerp(x0, x1, q ** 2 if far else q), lerp(y0, y1, q); gx, gy = lerp(x0, x1, q), lerp(FY + d.dy * 22, y1 + FLY, q); shadow(st, w, gx, gy, LEN, WID, .9); st.pool(gx, gy, 24, COLD, .16)
                hang(tr, hx_, hy, *tail(w, x, y), f, .7 * (f - 2), i); lance(pr, w, x, y, LEN, WID, roll=roll(i, f - G - NG), seed=SEED[i], glare=(.25, .5, .75, 1.0)[f - 3])
            else: hang(tr, hx_, hy, *tail(w, x1, y1), f, 2.6, i)
    if 3 <= f < 7: breath(lay, hx_, hy, d.ang, f - 3, 1.25); st.pool(hx_, hy, 20, COLD, (.46, .34, .20, .08)[f - 3])


# ================================================================================================ THE HIT
BREAK = 10
ARMS = {'': ((.30, 1.12), (.92, .84), (1.62, 1.06), (2.30, .92), (3.05, 1.15), (3.72, .88), (4.40, 1.04), (5.02, .80), (5.65, 1.10))}
@lru_cache(None)
def flower(): return Flower(83, 27, ARMS[''], .78)


#         dx, dy, length, half width, lean, tip, how dark, born. The thick clear one and the dark ones stand BEHIND the one who is hit, the low ones close in front of his feet: he stays visible
BLOCK = {0: ((2, -7, 50, 10.5, .06, .50, 0, 0), (-12, -5, 38, 6.2, -.40, .22, 1, 1), (15, -6, 33, 6.0, .50, .22, 1, 1), (9, -10, 61, 5.6, .17, .18, 1, 1), (-18, 2, 21, 5.0, -.58, .28, 0, 2), (18, 3, 17, 4.8, .62, .30, 0, 2), (-8, 8, 13, 4.6, -.22, .40, 0, 2), (7, 9, 10, 4.0, .24, .42, 0, 3)),
         1: ((-4, -7, 42, 9.6, -.10, .52, 0, 0), (12, -5, 47, 6.4, .30, .20, 1, 1), (-17, -5, 29, 5.6, -.56, .22, 1, 1), (-10, -10, 52, 5.0, -.20, .18, 1, 1), (19, 1, 18, 4.8, .70, .28, 0, 2), (-19, 4, 14, 4.6, -.50, .32, 0, 3), (9, 8, 14, 4.8, .12, .40, 0, 2), (-5, 10, 9, 3.8, -.30, .42, 0, 3))}


@lru_cache(None)
def block(v):
    r = np.random.default_rng(19 + v); B = []
    for i, (dx, dy, L, w, lean, tip, dim, t0) in enumerate(BLOCK[v]):
        b = Blade(FX + dx, FY + dy, L, w, lean, tip=tip, seed=40 + 13 * i + 5 * v, t0=t0, t1=BREAK + (0, 1, 2, 1, 2, 1, 2, 3)[i], sides=6 if i == 0 else 5, tilt=.30, dim=dim, hit=1.10)
        if L > 26: b.shards(3 if L > 41 else 2, (9 * math.sin(lean), 0), r, side=1.8, g=3.0, up=(0, 3), spin=.22, floor=(-2 + dy * .3, 8 + dy * .5))
        B.append(b)
    C = Chips(91 + v).add(0, 6, FX, FY, z=(8, 16), up=(3, 8), sp=(4, 9), size=(1.2, 2.2), g=2.2, spread=4).add(BREAK, 7, FX, FY - 3, z=(10, 34), up=(1, 4), sp=(3, 6), size=(1.5, 2.8), g=2.4, spread=10)
    S_ = Sparks(92 + v).add(0, 14, FX, FY - 14, speed=(6, 13), life=(4, 7), g=.5, drag=.86, spread=3).add(BREAK, 10, FX, FY - 26, ang=(-3.1, 0), speed=(3, 8), life=(4, 7), g=.5, drag=.9, spread=10); return B, C, S_


def impact(st, v, f):
    """the lance goes to pieces in the target and the cold shuts round it: thick crystals shoot up behind and in front, snow rolls out. They stand, crack white and calve"""
    B, C, S_ = block(v); flower().draw(st.ground, (7, 14, 21, 28, 34, 60)[min(f, 5)]); items = snowburst(st, f, [(0, 26, 8, 6, 30, (2.4, 5.8), 5, (0, 0)), (BREAK, 30, 9, 8, 34, (1.8, 4.6), 13, (0, 0))], 500 + 70 * v, 14)
    def slide(b, a): tx, ty = b.top(); q = (a - 3 - .35 * (b.x - FX + 20) / 20) / 2.6; return None if b.w < 5.5 or not 0 <= q <= 1 else lerp(min(tx, b.x) - b.w + .6 * ty, max(tx, b.x) + b.w + .6 * b.y, q)
    blades(st, B, f, NI, items, crack=3, melt=4.5, glare=slide); k = clamp(f / 3) * clamp(1 - (f - BREAK - 1) / 5)
    if k > .1:                                                         # the snow that lies against the foot of the block: a ragged bank, hollow in front of the target's feet
        for s_, y in ((-1, FY - 6), (1, FY + 12)):
            P = []
            for j in range(17):
                r = np.random.default_rng(700 + j + 40 * v); a = (j + r.uniform(-.4, .4)) / 17 * 6.283; R_ = r.uniform(14, 26)
                if (math.sin(a) > 0) == (s_ > 0): P.append((FX + math.cos(a) * R_, FY + 3 + math.sin(a) * R_ * K * .80, (1.4 + 3.6 * r.random() ** 1.6) * (.35 + .65 * k), 1.0 if k > .6 else .6 + .6 * k))
            items.append((y, lambda P=P, s_=s_: puffs(st.back if s_ < 0 else st.front, P, w=0, seed=60 + s_)))
    depth(items)
    if f < 4:                                                          # the lance breaks open at the point of contact
        L, up, o, wd = ((17, 3, 3, 3.6), (25, 3, 7, 3.4), (22, 2, 13, 2.8), (13, 1, 19, 2.1))[f]
        for i, (a, l) in enumerate(((-2.85, .80), (-2.2, .62), (-1.25, 1.0), (-.50, .72), (.10, .92), (.72, .5), (2.65, .58))): l = l * (1 if (i + v) % 2 else .86); needle3(st.impact, FX + math.cos(a + .2 * v) * (o + L * l), FY - 14 + math.sin(a + .2 * v) * (o + L * l) * .85, a + .2 * v, L * l, wd * (.7 + .3 * l), seed=50 + i, up=up, tail=.6, tip=.2, sides=4, lines=0, pitch=-.3)
    C.draw(st.debris, f, melt=2.5); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 46, COLD, (.50, .60, .56, .48, .42, .38, .35, .33, .32, .32, .38, .32, .26, .21, .17, .13, .10, .07, .05, .03, 0, 0)[f])


def frost(st, f, gone=0.0, loop=True):
    flower().draw(st.ground, 999, gone, sheen=(f % NF) / NF if loop else None)
    if loop: glints(st.residue, f, NF, 7, 27)


# ================================================================================================
def which(phase): s = '_left' if phase.endswith('_left') else '_right' if phase.endswith('_right') else ''; return next(i for i, q in enumerate(SIDE) if q[0] == s)


def draw(anim, d, phase, f):
    if anim == 'area': return iia_area(d, phase, f)
    st = Stage()
    if phase == 'launch':
        st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand_at(min(f, 2)))
        for s, a in SIDE: x, y = over(Way(d, a), ahead(d)); st.mark('handover' + s, x, y + FLY)
        launch(st, d, f)
    elif phase.startswith('fly'):
        i = which(phase); w = Way(d, SIDE[i][1]); st.mark('projectile_ground', FX, FY); st.mark('projectile_center', FX, FY - FLY); p = Fly(w).at(LEN / 2); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('shadow_center', FX, FY)
        if 'start' in phase: flight(st, w, (f - NG + TURN0[i]) % N, N, LEN, WID, seed=SEED[i], TL=TL, reach=21 + STEP * f, crumbs=8)
        else: flight(st, w, (f + TURN0[i]) % N, N, LEN, WID, seed=SEED[i], TL=TL, crumbs=8)
    elif phase.startswith('impact'): st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, int(phase == 'impact_b'), f)
    else: st.mark('impact_center', FX, FY); frost(st, f, 0 if phase == 'frost' else (f + 1) / NE_, phase == 'frost')
    return st


def meta(anim, d, phase):
    if anim == 'area': return iia_meta(d, phase)
    s = SIDE[which(phase)][0]; base = phase[:len(phase) - len(s)] if s else phase
    ev = {'launch': [(0, 'anticipation'), (3, 'release'), (go(d), 'handover', {'starts_part': 'fly_start'})], 'impact': [(0, 'impact'), (0, 'damage_pulse'), (3, 'locked_in'), (BREAK, 'crystal_breaks'), (NI - 2, 'crystal_gone')], 'frost_end': [(NE_ - 1, 'ground_clear')]}; ev['impact_b'] = ev['impact']
    m = {'events': ev.get(phase, []), 'next': {'launch': 'fly_start', 'fly_start': 'fly' + s, 'fly': 'impact', 'impact': 'frost', 'impact_b': 'frost', 'frost': 'frost_end', 'frost_end': None}[base]}
    if phase == 'launch': m.update(start_together_with_next=['fly_start_left', 'fly_start_right'], handover_px=round(ahead(d), 1), handover_ms=go(d) * 50, lance_layers=['back', 'shadow'] if d.away else ['projectile', 'trail', 'shadow'], note='at handover_ms start fly_start_left, fly_start and fly_start_right, each handover_px in front of her feet on its own line (anchors handover_left, handover, handover_right); the later frames only hold the frost that hangs in the air. If a lance hits something before that, hide lance_layers and play impact')
    if base in ('fly', 'fly_start'):
        w = Way(d, SIDE[which(phase)][1]); m.update(origin='projectile_ground', flight_vector=[round(w.dx, 4), round(w.dy, 4)], angle_to_cast_rad=SIDE[which(phase)][1], speed_px_per_s=SPEED, px_per_frame=STEP, range_px=RANGE, height_above_ground_px=FLY, collision={'shape': 'circle', 'center': 'projectile_center', 'radius_px': 6}); m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if base in ('impact', 'impact_b'): m.update(note=HIT_NOTE.replace('dart', 'lance') + '. impact_b is a second shape of the same block: use both in turn when several lances hit at once')
    if base in ('impact', 'impact_b', 'frost', 'frost_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': 30, 'radius_y_px': 19})
    return m


FLIGHT = {'_left': 440, '': 340, '_right': 390}                         # ms each lance flies in the preview after the handover


def timeline(anim, d):
    if anim == 'area': return iia_timeline(d)
    t0 = go(d) * 50; u0 = ahead(d); C = [{'part': 'launch', 'at': 0}]; E = []; pos = lambda w, u: (round(w.dx * u, 1), round(w.dy * u, 1))
    for s, a in SIDE:
        w = Way(d, a); T = FLIGHT[s]; v = SPEED * math.cos(a); t1 = t0 + T; hit = pos(w, u0 + SPEED * T / 1000); hit = (round(hit[0]), round(hit[1]))
        for k in range(0, T, 25):                                       # 'vel' only knows the cast, so a side lance is played in short steps on its own line
            u = u0 + SPEED * k / 1000; st_ = k < NG * 50; C.append({'part': ('fly_start' if st_ else 'fly') + s, 'at': t0 + k, 'until': min(t1, t0 + k + 25), 'skip': k if st_ else k - NG * 50, 'pos': pos(w, u), 'vel': v})
        C += [{'part': 'impact' if not s else 'impact_b' if s == '_left' else 'impact', 'at': t1, 'pos': hit, 'any': True}, {'part': 'frost', 'at': t1 + NI * 50, 'until': t1 + NI * 50 + NF * 60, 'pos': hit, 'any': True}, {'part': 'frost_end', 'at': t1 + NI * 50 + NF * 60, 'pos': hit, 'any': True}]; E.append({'png': 'enemies/slime/frame_000.png', 'pos': hit, 'at': 0, 'until': t1 + BREAK * 50 + 50})
    return {'len': 3700, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (650, 'idle')], 'sprites': E, 'moments': [0, 50, 100, 200, 300, 450, 750, 950, 1300], 'clips': C}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 88), round(168 - dy * (92 if dy < 0 else 88))
VIEW = {'forward': ((300, 300), view)}




# ================================================================================================ AREA
# Ice Fan round her: three lances of glass open in her one hand and plunge into the ground beside her; frost races out over the ground (the game's rings:
# 33 px at 100 ms, 66 px at 250 ms). From its rim the ribs of a glass dome climb, course by course, and the panes freeze in between them, each one flashing pale as it sets.
# In front of her the dome has a tall arched opening (as the clear pane in the original), so nothing covers her. It stands while light slides over it;
# cracks run down from the top, it bursts, its panes fly outward as shards that fall and melt, and the frost fades.
import WWW as _W
from IW import fall as iia_fall
from WWW import shift
from III import CROSS
from ILL import line_mask as iia_line, glint as iia_glint
IIA_R, IIA_IN, IIA_H = 66, 18, 80                                      # the game's radius for tier 2, her clear island, the height of the dome
IIA_P = {'cast': (7, [50, 50, 50, 72, 50, 50, 50], False), 'dome': (14, 50, False, 'any'), 'stand': (8, 80, True, 'any'), 'shatter': (14, 50, False, 'any'), 'fade': (10, 70, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': IIA_P, 'kind': 'glass_dome', 'body': 'cast_hold'}
VIEW['area'] = ((230, 184), lambda dn: (115, 118))
IIA_FROST = (30, 44, 56, 66, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68)     # the frost's front (true px) on the dome frames from 100 ms
IIA_WHT = (255, 255, 255)
IIA_DRIFT = ((.35, 5, 5.0), (1.05, 3, 3.6), (1.95, 6, 5.6), (2.75, 4, 4.2), (3.55, 3, 3.4), (4.35, 4, 4.4), (5.30, 3, 3.6), (5.85, 2, 3.0))   # snow drifts at the foot of the dome: angle, puffs, size
IIA_VIEW = np.array([0, 1, K]) / math.hypot(1, K)                   # the way we look at the ground (a pane is seen from outside when its normal points this way)
IIA_UP0, IIA_UP1 = 2.0, 7.6                                            # dome frames in which the ribs climb from the ground to the top


def iia_keep():
    w = np.where(_gy < FY - 46, 14, 18); return (np.abs(_gx - FX) <= w) & (_gy >= FY - 60) & (_gy <= FY + 7)


@lru_cache(None)
def iia_arch():
    """the opening in the dome round her silhouette: a tall round-topped arch (it holds her silhouette and 6 px round it)"""
    dx = np.abs(_gx - FX); hw = np.where(_gy >= FY - 52, 21., 21. * np.sqrt(np.clip((_gy - (FY - 78)) / 26., 0, 1))); return (dx <= hw) & (_gy >= FY - 78) & (_gy <= FY + 9)


@lru_cache(None)
def iia_mesh():
    """the dome as glass panes: three courses of triangles and a cap. -> vertices (x, y = toward the viewer, z = up), faces [(a, b, c, course)]"""
    rings = ((0., 16, 0.), (.44, 16, .5), (.88, 11, 0.), (1.24, 6, .5)); r = np.random.default_rng(5); V, idx, ang = [], [], []
    for k, (ph, n, o) in enumerate(rings):
        row, an = [], []
        for j in range(n): a = (2 * math.pi * (j + o) / n + .11 + (r.uniform(-.05, .05) if k else 0)) % (2 * math.pi); row.append(len(V)); an.append(a); V.append((IIA_R * math.cos(ph) * math.cos(a), IIA_R * math.cos(ph) * math.sin(a), IIA_H * math.sin(ph)))
        idx.append(row); ang.append(an)
    V.append((0., 0., float(IIA_H))); apex = len(V) - 1; F = []
    for k in range(3):
        A, B = idx[k], idx[k + 1]; ev = sorted([(ang[k][i], 0, i) for i in range(len(A))] + [(ang[k + 1][j], 1, j) for j in range(len(B))]); ca = max(range(len(A)), key=lambda i: ang[k][i]); cb = max(range(len(B)), key=lambda j: ang[k + 1][j])
        for a, w, i in ev:
            if w == 0: F.append((A[ca], A[i], B[cb], k)); ca = i
            else: F.append((A[ca], B[i], B[cb], k)); cb = i
    for j in range(len(idx[3])): F.append((idx[3][j], idx[3][(j + 1) % len(idx[3])], apex, 3))
    return np.array(V, np.float32), F


def iia_scr(p): return FX + p[0], FY + p[1] * K - p[2]


def iia_zl(f, A):
    """how high the ice has climbed on dome frame f, at the angle A round her (a wavy line, not a level)"""
    return (IIA_H + 16) * clamp((f - IIA_UP0) / (IIA_UP1 - IIA_UP0)) ** (1 / 1.15) - 8 + 4.5 * np.sin(3 * A + 1.1) + 2.5 * np.sin(7 * A + .3) + 1.0 * np.sin(13 * A + 2.0)


@lru_cache(None)
def iia_faces():
    """every pane: screen points, behind her or in front, tone, mask, centre, when it freezes"""
    V, F = iia_mesh(); L = np.array([-.55, .40, .74]); L /= np.linalg.norm(L); r = np.random.default_rng(9); out = []; arch = iia_arch()
    for j, (a, b, c, k) in enumerate(F):
        P = V[[a, b, c]]; C = P.mean(0); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n) + 1e-9; n = n if n @ C > 0 else -n; back = bool(C[1] < -2)
        outer = bool(n @ IIA_VIEW > .02); d = float((n if outer else -n) @ L); tone = d + r.uniform(-.10, .10)
        S = np.array([iia_scr(p) for p in P], np.float32); m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(S).astype(np.int32)], 1); m = m.astype(bool) & ~arch
        out.append(dict(j=j, k=k, back=back, outer=outer, tone=tone, S=S, m=m, C=C, sc=iia_scr(C), zt=float(P[:, 2].max()), ph=float(math.atan2(C[1], C[0])), vid=(a, b, c)))
    return out


@lru_cache(None)
def iia_edges():
    """the ribs: [(lower point, upper point, lower z, upper z, in front of her?, seen from outside?)]"""
    V, F = iia_mesh(); E = {}; O = {tuple(sorted(Q['vid'])): Q['outer'] for Q in iia_faces()}
    for a, b, c, k in F:
        for p, q in ((a, b), (b, c), (c, a)): E[(min(p, q), max(p, q))] = E.get((min(p, q), max(p, q)), False) or O[tuple(sorted((a, b, c)))]
    out = []
    for (p, q), o in E.items():
        if V[p][2] > V[q][2]: p, q = q, p
        out.append((iia_scr(V[p]), iia_scr(V[q]), float(V[p][2]), float(V[q][2]), bool((V[p][1] + V[q][1]) / 2 >= -2), o))
    return out


def iia_tone(t, back):
    if back: return TONE[1] if t < .1 else TONE[2]
    return TONE[2] if t < .12 else TONE[3] if t < .58 else TONE[4]


@lru_cache(None)
def iia_shine():
    """a long glare on the glass from the upper left, as in the original: a broad streak and a thin one"""
    u = (_gx - FX + 46) - .38 * (_gy - (FY - 60)); return (np.abs(u) < 2.6) | (np.abs(u - 7) < .9)


@lru_cache(None)
def iia_built():
    """the finished dome, painted once: for the panes behind her and in front of her -> colours, glass or solid, height of each pixel above the ground, angle round her, pane number"""
    arch = iia_arch(); out = {}
    for back in (True, False):
        A = np.zeros((H, W, 3), np.uint8); G = np.zeros((H, W), bool); S = np.zeros((H, W), bool); Z = np.full((H, W), -1., np.float32); lab = np.full((H, W), -1, int)
        for F in sorted(iia_faces(), key=lambda F: F['outer']):        # behind her: the inside of the far wall first, then the top of the dome that tilts away from us
            if F['back'] != back: continue
            m = F['m']
            if not m.any(): continue
            V = iia_mesh()[0][list(F['vid'])]; P = F['S']; T = np.array([[P[0][0], P[1][0], P[2][0]], [P[0][1], P[1][1], P[2][1]], [1, 1, 1]], np.float64)
            try: wts = np.linalg.solve(T, np.stack([_gx[m], _gy[m], np.ones(m.sum())]).astype(np.float64))
            except np.linalg.LinAlgError: continue
            z = (wts * V[:, 2:3]).sum(0); A[m] = iia_tone(F['tone'], back and not F['outer']); G |= m; Z[m] = z; lab[m] = F['j']
        for p0, p1, z0, z1, front, outer in sorted(iia_edges(), key=lambda e: e[5]):
            if front == back: continue
            m = iia_line([p0, p1], 2 if outer else 1) & ~arch; A[m] = TONE[5] if outer else TONE[3]; S |= m
        U = G | S; Zd = cv2.dilate(np.where(Z >= 0, Z, -1).astype(np.float32), np.ones((5, 5), np.uint8)); Z = np.where((Z < 0) & U, Zd, Z)
        g = G & iia_shine() & (_gy < FY + 30) & (Z >= 0)
        if back: g &= np.isin(lab, [F['j'] for F in iia_faces() if F['outer']])
        A[g] = TONE[6]; S |= g
        if not back:
            fr = cv2.dilate(arch.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~arch & U; A[fr] = TONE[5]; S |= fr
            fi = cv2.dilate(arch.astype(np.uint8), CROSS).astype(bool) & ~arch & U; A[fi] = IIA_WHT
        u = (_gx - FX).astype(np.float32); v = ((_gy - FY + np.maximum(Z, 0)) / K).astype(np.float32); out[back] = (A, G & ~S, S, Z, np.arctan2(v, u), lab, U)
    return out


def iia_glass(st, f=None, sweep=None, crack=None, glide=None):
    """the dome. f = dome frame (the ice is still climbing its ribs) or None (whole). sweep = where the band of light crosses, crack = ((mask, how far down), share)"""
    arch, keep = iia_arch(), iia_keep(); B = iia_built(); vis = {}
    for back in (True, False):
        A, G, S, Z, ANG, lab, U = B[back]; lay = st.back if back else st.front
        if f is None: v = U.copy(); zl = None
        else: zl = iia_zl(f, ANG); v = U & (Z <= zl)
        vis[back] = v
        if not v.any(): continue
        lay.alpha = 1.0 if back else .92; lay.put(v & G, A[v & G]); lay.alpha = 1.0; lay.put(v & S, A[v & S])
        if zl is not None and f < IIA_UP1 + 1.2:                       # fresh ice just under the climbing edge is pale; the edge itself is white
            lay.alpha = .6; lay.put(v & (Z > zl - 13), TONE[5]); lay.alpha = 1.0; e = v & (Z > zl - 3.5); lay.put(e, IIA_WHT if not back else TONE[6])
            if not back:
                ys, xs = np.nonzero(e & ~keep); r = np.random.default_rng(int(f * 10) + 3)
                for i in r.choice(len(ys), min(4, len(ys)), replace=False) if len(ys) else []: iia_glint(lay, xs[i], ys[i] - 1, 2, IIA_WHT)
    FR, BK = vis[False], vis[True]
    if glide is not None:                                              # a bright spot slides down the long glare
        g = FR & iia_shine() & (np.abs(_gy - glide) < 7) & (_gy < FY + 30); st.front.put(g, TONE[7]); st.front.alpha = .5; st.front.put(cv2.dilate(g.astype(np.uint8), CROSS).astype(bool) & FR & ~g, TONE[7]); st.front.alpha = 1.
    if sweep is not None:
        u = (_gx - FX) * .8 + (_gy - (FY - IIA_H)); b = FR & (np.abs(u - sweep) < 3.2); st.front.alpha = .55; st.front.put(b, TONE[7]); st.front.alpha = 1.
    if crack is not None:
        M, Z_ = crack[0]; c = M & (Z_ < crack[1]) & (FR | BK) & ~arch; st.front.put(c & FR, IIA_WHT); st.back.put(c & ~FR, IIA_WHT); st.front.put(shift(c, 1, 1) & FR & ~c, TONE[1])
    U = FR | BK
    if U.any():                                                        # the dark outline of the whole dome
        e = cv2.dilate(U.astype(np.uint8), CROSS).astype(bool) & ~U & ~arch; ef = e & cv2.dilate(FR.astype(np.uint8), CROSS).astype(bool); st.front.put(ef, TONE[1]); st.back.put(e & ~ef, TONE[1])
    return FR, BK


def iia_base(st, k=1.0, roll=None):
    """snow heaped where the dome stands on the ground; roll = frames since it burst (the snow is thrown outward)"""
    B, Fr = [], []; r = np.random.default_rng(23)
    for j, (a0, n, s0) in enumerate(IIA_DRIFT):                       # a few drifts of different size, not a row
        for i in range(n):
            a = a0 + (i - (n - 1) / 2) * .075 + r.uniform(-.03, .03); rr = s0 * (1 - .35 * abs(i - (n - 1) / 2) / max(1, n / 2)) * r.uniform(.8, 1.1) * k; u = 66 + r.uniform(0, 2.5); z = 0
            if roll is not None: e = 1 - .7 ** roll; u += 12 * e; rr *= 1 + .5 * e - .9 * clamp((roll - 4) / 6); z = 5 * e * clamp(1 - roll / 6)
            x, y = _W.ground_pt(a, u, z); (B if math.sin(a) < 0 else Fr).append((x, y + 1, rr, 1.0))
    puffs(st.back, B, MIST_, w=0, seed=41); puffs(st.front, Fr, MIST_, w=0, seed=42)


from III import MIST as MIST_


@lru_cache(None)
def iia_floormap():
    u = (_gx - FX).astype(np.float32); v = ((_gy - FY) / K).astype(np.float32); R = np.hypot(u, v); from sim import noise as lumpy_; n = lumpy_(58, 20, 3); n2 = lumpy_(61, 8, 2)
    r = np.random.default_rng(77); S = np.float32([(FX + math.cos(a) * q, FY + math.sin(a) * q * K) for a, q in ((r.uniform(0, 6.283), math.sqrt(r.uniform(0, 1)) * 72) for _ in range(46))])
    d = np.sqrt((_gx[..., None] - S[:, 0]) ** 2 + ((_gy[..., None] - S[:, 1]) / .8) ** 2); o = np.sort(d, -1); vein = (o[..., 1] - o[..., 0]) < .9
    G = np.zeros((H, W), bool)
    for i in range(16):                                               # small snowflakes etched into the frost
        a, q = r.uniform(0, 6.283), r.uniform(28, 60); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K; s_ = r.uniform(2.2, 3.4)
        for t in range(3): e = t * math.pi / 3 + .3; G |= iia_line([(x - math.cos(e) * s_, y - math.sin(e) * s_ * .8), (x + math.cos(e) * s_, y + math.sin(e) * s_ * .8)], 1)
    return R, n, n2, vein, G


def iia_floor(st, out, T=0.0, dry=0.0, n_=None):
    """the frost the dome stands on: pale ice with a fine net of veins and small snowflakes, white at its front; dry = it fades in patches"""
    R, n, n2, vein, G = iia_floormap(); s = np.minimum(out - R + 4 * n, R - IIA_IN + 2 * n)
    if dry: s = np.where(n * .5 + .18 * n2 + .55 > dry * 1.5 - .4, s - 14 * dry, -9)
    on = cv2.morphologyEx((s > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    if not on.any(): return
    lay = st.ground; hi = on & (n2 * .6 + .5 * n + (0 if n_ is None else .5 * np.sin(R / 34 * 2 * math.pi - 2 * math.pi * T / n_ + .8 * n)) > .45); lay.alpha = .86 * (1 - .4 * dry); lay.put(on, MIST_[1]); lay.put(hi, MIST_[2]); lay.put(on & vein & (s > 2), MIST_[0])
    lay.put(on & G & (s > 2), IIA_WHT); rim = on & ~cv2.erode(on.astype(np.uint8), CROSS).astype(bool); lay.put(rim, MIST_[0]); lay.put(on & (R > out - 5 + 3 * n) & ~rim, MIST_[3]); lay.alpha = 1.


def iia_hit(d): return _W.ground_pt(-2.45, 38) if d.name == 'N' else _W.ground_pt(_W.HIT[d.name], _W.HITR)      # where the lances strike the ground (facing N: beside her, on the side of her hand, not behind her)


def iia_cast(st, d, f):
    """three lances of glass open in her raised hand; on frame 2 (100 ms) she flings them down beside her, on the side of that hand, and they burst into the frost"""
    hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; x1, y1 = iia_hit(d); st.mark('release_point', x1, y1); R = np.random.default_rng(19)
    if f < 2:
        for i in range(8):
            a, r0, o = R.uniform(0, 6.283), R.uniform(12, 22), R.uniform(-1.4, 1.0); t = (f - o) / 2.0
            if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 4; e = a + .8 * t; lay.line([(hx_ + math.cos(e - .3) * (q + 3), hy_ + math.sin(e - .3) * (q + 3) * .85), (hx_ + math.cos(e) * q, hy_ + math.sin(e) * q * .85)], TONE[6], 1)
        for i, o in enumerate((-.5, 0, .5)): a = -math.pi / 2 + o * (.7 + .5 * f); L = (7, 15)[f] * (1.1 if i == 1 else .9); needle3(lay, hx_ + math.cos(a) * (L + 2), hy_ - 2 + math.sin(a) * (L + 2), a, L, 2.0 + .3 * f, seed=50 + i, up=1, tail=.45, tip=.18, sides=4, lines=0)
        if f == 1: iia_glint(lay, hx_, hy_ - 18, 2, IIA_WHT)
        st.pool(hx_, hy_, 12 + 6 * f, COLD, .16 + .06 * f); return
    if f > 5: return
    g = f - 2; side = 1 if x1 >= FX else -1
    if g == 0:                                                        # in flight, side by side
        for i, o in enumerate((-1, 0, 1)):
            q = .55; bx, by = lerp(hx_, x1, q) + o * 4, lerp(hy_, y1, q) - 6 + o * 1.5; a = math.atan2(y1 + o * 3 - by, x1 + o * 4 - bx); L = 15; needle3(lay, bx + math.cos(a) * L / 2, by + math.sin(a) * L / 2, a, L, 2.2, seed=50 + i, up=1, tail=.45, tip=.18, sides=4, lines=0)
            lay.line([(bx - math.cos(a) * 12, by - math.sin(a) * 12), (bx - math.cos(a) * L / 2, by - math.sin(a) * L / 2)], TONE[5], 1)
        return
    L2 = st.at(y1)
    if g == 1:                                                        # they stick in the ground and burst
        for i, o in enumerate((-1, 0, 1)): a = math.pi / 2 + o * .35 + .15 * side; needle3(L2, x1 + o * 5 + math.cos(a) * 3, y1 + 1, a, 12, 2.2, seed=50 + i, up=1, tail=.45, tip=.18, sides=4, lines=0)
    e = g - 1; puffs(L2, [(x1 + math.cos(2 * math.pi * j / 6 + .4) * (5 + 5 * e), y1 + math.sin(2 * math.pi * j / 6 + .4) * (5 + 5 * e) * K - 2 - e, 3.4 - .7 * e, 1.0) for j in range(6)], MIST_, seed=23)
    for j in range(6): a = -math.pi / 2 + (j - 2.5) * .5; needle3(L2, x1 + math.cos(a) * (5 + 7 * e), y1 - 2 + math.sin(a) * (4 + 6 * e) + 2 * e * e, a, 6 - 1.4 * e, 1.5, seed=60 + j, up=1, tail=.4, tip=.16, sides=4, lines=0)
    L2.cut(iia_keep()); st.pool(x1, y1, 24, COLD, .30 - .08 * e)




def iia_domepart(st, f):
    iia_floor(st, IIA_FROST[f]); st.pool(FX, FY, IIA_FROST[f] + 6, COLD, .14 + .05 * clamp(f / 3))
    if f >= 2: iia_base(st, clamp((f - 1.5) / 2.5))
    iia_glass(st, f, sweep=(f - 9.5) / 3.5 * 150 - 20 if f >= 9.5 else None)


def iia_stand(st, T):
    n_ = IIA_P['stand'][0]; iia_floor(st, 68, T, 0, n_); st.pool(FX, FY, 74, COLD, .16); iia_base(st); FR, BK = iia_glass(st, glide=FY - 80 + T / n_ * 120); keep = iia_keep()
    for j, age, life, r in cyc(T, n_, 5, (2, 3), 171):
        F = iia_faces()[int(r.uniform(0, len(iia_faces())))]; s_ = math.sin(math.pi * age / life); x, y = F['S'][int(r.uniform(0, 3))]
        if not iia_arch()[int(y), int(x)]: iia_glint(st.back if F['back'] else st.front, x, y, 1 + (s_ > .8), IIA_WHT if s_ > .5 else TONE[5])


@lru_cache(None)
def iia_painted(back):
    """one half of the finished dome as shards, every pane its own: picture, pane number per pixel, [(pane, x, y, height, angle round her, course)]"""
    A_, G, S, Z, ANG, lab, U = iia_built()[back]; A = np.zeros((H, W, 4), np.uint8); A[U, :3] = A_[U]; A[U, 3] = 255; P = []
    for F in iia_faces():
        if F['back'] == back and (lab == F['j']).sum() >= 6: P.append((F['j'], float(F['sc'][0]), float(F['sc'][1]), max(1.0, float(F['C'][2])), F['ph'], F['k']))
    return A, lab, P


@lru_cache(None)
def iia_cracks():
    """cracks that run down the dome from its top: jagged lines"""
    r = np.random.default_rng(31); M = np.zeros((H, W), bool); Z = np.zeros((H, W), np.float32)
    for i in range(9):
        a = 2 * math.pi * i / 9 + r.uniform(-.2, .2); pts = []
        for q in np.linspace(.02, 1.0, 12): ph = q * math.pi / 2; aa = a + .15 * math.sin(q * 9 + i); p = (IIA_R * math.sin(ph) * math.cos(aa), IIA_R * math.sin(ph) * math.sin(aa), IIA_H * math.cos(ph)); pts.append((iia_scr(p), q))
        for (p0, q0), (p1, q1) in zip(pts, pts[1:]): m = iia_line([p0, p1], 1); M |= m; Z[m] = np.maximum(Z[m], q0)
    return M, Z


def iia_shatter(st, f):
    """cracks run down from the top (frames 0-2), the dome bursts on frame 3: its panes fly outward as shards, fall and melt; snow is thrown out from its foot"""
    iia_floor(st, 68, f); st.pool(FX, FY, 74, COLD, .16 * clamp(1 - f / 8)); keep = iia_keep()
    if f < 3: iia_base(st); iia_glass(st, crack=(iia_cracks(), (f + 1) / 3 * 1.05)); return
    t = f - 3; iia_base(st, 1.0, t); r = np.random.default_rng(55)
    for back in (True, False):
        Q = []; A, lab, P = iia_painted(back)
        for j, x, y, h, a, k in P:
            s_ = r.uniform(2.2, 4.4); Q.append((j, x, y, h, t - .12 * (3 - k) - r.uniform(0, .4), math.cos(a) * s_, math.sin(a) * s_ * K, r.uniform(.6, 2.2)))
        iia_fall(st, st.back if back else st.front, A, lab, Q, clamp((13.6 - f) / 3), .5, 2.6)
    st.back.cut(keep); st.front.cut(keep)
    if t == 0: st.pool(FX, FY, 80, COLD, .22)


def iia_fade(st, f):
    """the frost fades in patches"""
    iia_floor(st, 68, 0, .08 + f / (IIA_P['fade'][0] - 1))


def iia_area(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + IIA_R, FY)
    if phase == 'cast': iia_cast(st, d, f)
    elif phase == 'dome': iia_domepart(st, f)
    elif phase == 'stand': iia_stand(st, f)
    elif phase == 'shatter': iia_shatter(st, f)
    else: iia_fade(st, f)
    return st


def iia_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': IIA_R, 'radius_y_px': round(IIA_R * K)}
    ev = {'cast': [(0, 'anticipation'), (2, 'release')], 'dome': [(0, 'first_contact'), (0, 'damage_pulse'), (3, 'damage_pulse'), (3, 'full_reach'), (8, 'dome_closed')], 'stand': [], 'shatter': [(0, 'cracks'), (3, 'dome_bursts')], 'fade': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'dome': 'stand', 'stand': 'shatter', 'shatter': 'fade', 'fade': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': IIA_IN}
    if phase == 'cast': m.update(kiana_animation='cast_area', start_together_with_next=['dome at frame 2 (100 ms)'], release_point_offset=[round(a - b) for a, b in zip(iia_hit(d), (FX, FY))])
    if phase == 'dome': m.update(note='starts on cast frame 2 (100 ms); the frost runs out to 30/44/56/66 px (the game rings at 100 and 250 ms), then the ribs of the dome (66 px wide, 80 px high) climb from its rim and it is closed on frame 8', frost_radius_px_per_frame=list(IIA_FROST), dome_height_px=IIA_H)
    return m


def iia_timeline(d):
    t0 = 100; t1 = t0 + 14 * 50; t2 = t1 + IIA_P['stand'][0] * 80; t3 = t2 + 14 * 50
    return {'len': t3 + IIA_P['fade'][0] * 70 + 160, 'moments': [50, 100, 200, 300, 450, 650, t1 + 300, t2 + 300, t3 + 100], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'dome', 'at': t0}, {'part': 'stand', 'at': t1, 'until': t2}, {'part': 'shatter', 'at': t2}, {'part': 'fade', 'at': t3}]}
