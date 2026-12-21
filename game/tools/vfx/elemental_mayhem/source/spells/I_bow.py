"""I bow - the Ice arrow. Tier 1. Grains of frost are drawn into the arrow head while she draws and close round it as one slim clear point with a pair of barbs;
the arrow flies as a dart of ice with I's two threads of frost and a little powder snow hanging behind it; where it strikes, one tall shard of ice is thrown up,
leaning the way the arrow flew, snow rolls off its foot, it snaps into blocks and leaves a flower of frost (I's own hit, so both modes are the same spell).
On a wall a small flower of ice sticks there and falls off petal by petal. The game moves the arrow (260 px/s). Nothing here contains a bow, an arrow shaft or a character."""
from dirs import *
from sim import Sparks, tidyq, _gx, _gy
from III import TONE, INK, MIST, GRAIN_, COLD, SHEET, Chips, needle3, puffs, CROSS as ICROSS
from III_bow import Fly, tip, TIP, GRIP, cast_layer, dust
import I as _I
from I import Way, trail, shadow, snowburst, blades, hero, flower, BREAK
from W_bow import wb_clear, wb_arrow_start, wb_marks, wb_meta, wb_burst_at, wb_front_clip, STEP, SPEED, FLY

ID, NAME, TIER = 'I', 'Ice', 1
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 16, 14, 16, 10         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False), 'impact_wall': (NW_, 50, False), 'residue': (NF, 60, True, 'any'), 'residue_end': (NE_, 60, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
IB_L, IB_W = 32, 4.0                                                   # the dart round the arrow head: length, half width


# ------------------------------------------------------------------------------------------------ drawing the bow
def ib_head(lay, F, x, y, glare=None, up=0):
    """the ice that has closed round the arrow head: one slim clear point, one pair of barbs swept back. x, y = tip of the arrow"""
    for b in (-1, 1): F.needle(lay, x, y, (-12, b * 5.5, 1.6), (-1, b * .60, .15), 9, 1.7, seed=14 + 5 * b, tail=.6, tip=.2, sides=4, lines=0, up=up)
    F.needle(lay, x, y, (9, 0, 0), (1, 0, 0), 20, 2.5, seed=11, tail=.72, tip=.12, sides=4, lines=0, glare=glare, gw=1.2, up=up)


def ib_charge(st, d, f):
    """grains of frost are drawn into the arrow head from the front, a breath of cold rolls off it; the point glints once per loop"""
    F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); w = f / NC; gy = FY + d.dy * 12
    for i, age, life, r in cyc(f, NC, 7 if d.name != 'S' else 0, 6, 23):      # cold drawn in from the front, never across her face (facing S it would all lie on her)
        a = d.ang + r.uniform(-1.5, 1.5); r0 = r.uniform(14, 24); q = lambda t: (x + math.cos(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 4), y + math.sin(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 4)); t = age / life; lay.line([q(max(0, t - .14)), q(min(1, t + .06))], TONE[7 if i % 3 else 4], 1)
    P = []
    for i, age, life, r in cyc(f, NC, 3, (8, 11), 37):                # the breath of the ice: rolls off the point and sinks
        k = age / life; P.append((x - d.dx * 5 + r.uniform(-3, 3) + r.uniform(-3, 3) * k, y - d.dy * 4 + 3 + 7 * k - 2 * math.sin(3 * k), r.uniform(2.2, 3.4) * math.sin(math.pi * (k * .9 + .08)) ** .6, 1.0 if k < .55 else 1.5 - .95 * k))
    if d.name != 'S': puffs(lay, P, w=w, seed=31)
    for i, age, life, r in cyc(f, NC, 2 if d.name != 'S' else 0, 5, 41): k = (0, 1, 2, 1, 0)[int(age)]; a = r.uniform(0, 6.28); X, Y = x + math.cos(a) * 8, y + math.sin(a) * 7; lay.px(X - k, Y, TONE[6], 2 * k + 1, 1); lay.px(X, Y - k, TONE[6], 1, 2 * k + 1); lay.px(X, Y, TONE[7])
    st.pool(x, gy, 18, COLD, .18); wb_clear(st, d, ('cast', 'cast_back'))
    v = F.A[:2] * 22; g0 = x + .6 * y - abs(v[0] + .6 * v[1]) - 4; q = (w % 1) / .45; ib_head(lay, F, x, y, glare=g0 + (2 * abs(v[0] + .6 * v[1]) + 8) * q if q < 1 and d.name != 'S' else None)      # facing S the point is seen end on: no glint running along it


@lru_cache(None)
def ib_loose(name):
    """the splinters of the release"""
    d = Dir(name); x, y = wb_burst_at(name); gy = max(FY + d.dy * 14, y + 8); z = gy - y
    return Chips(63).add(0, 2, x, gy, z=(z - 2, z + 3), ang=(d.ang - .9, d.ang + .9), sp=(3.5, 7), up=(1, 4), size=(1.12, 1.4), g=2.3, spread=2), Sparks(64).add(0, 13, x, y, ang=(d.ang - .65, d.ang + .65), speed=(6, 12), life=(3, 5), g=.4, drag=.84, spread=2)


def ib_release(st, d, f):
    """the string is let go: a white blink at the arrow head, a small ring of frost jumps off it, three thin splinters fly along the way of the arrow"""
    F = Fly(d); x, y = wb_burst_at(d.name); lay = cast_layer(st, d); k = (f + 1) / NR; T = wavp(61, _gx / 4 - d.dx * f, _gy / 3 - d.dy * f, 128, 160) + .8 * wavp(63, _gx / 2.2 - d.dx * f, _gy / 1.8, 224, 256)
    if f:                                                             # cold powder: shot forward, then it sinks
        c = F.at(7 + 17 * (1 - .68 ** f)); q = np.hypot((_gx - x - c[0]) / (7 + 9 * abs(d.dx) * k + 4 * k), (_gy - y - c[1] - 9 * k ** 2) / (5 + 7 * abs(d.dy) * k + 4 * k)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.15 - .95 * k), T, .46)
    R_, th = ((4, 2.2), (8, 2.0), (11, 1.5), (13, 1.1), (0, 0), (0, 0), (0, 0), (0, 0))[f]
    if R_:                                                            # the ring stands across the way of the arrow
        P = [F.at(5 + 2 * f + 2.6 * math.cos(a), R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 61)]; gp = wavp(62, np.arange(60)[None] / 5., np.full((1, 60), 3 + f * .2), 32, 32)[0]; gap = lambda i: f > 1 and gp[i] > 1.6 - .5 * f
        for back_ in (True, False):
            for i in range(60):
                a, b = P[i], P[i + 1]
                if (a[2] < 0) == back_ and not gap(i): up_ = a[0] * -.5 + a[1] * -.8; c_ = TONE[7] if f < 2 else TONE[6 if up_ > R_ * .2 else 5 if up_ > -R_ * .45 else 4] if not back_ else TONE[4 if f < 3 else 3]; lay.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], c_, max(1, int(round(th))))
    L, o, wd, up = ((12, 4, 2.0, 3), (14, 10, 2.1, 2), (14, 16, 1.9, 1), (11, 22, 1.6, 0), (7, 26, 1.3, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        W_ = sorted([(b * q, c * q, l) for b, c, q, l in ((.1, 1, .38, .85), (-1, .1, .40, .95), (1, .1, .36, 1.0))], key=lambda q: F.at(0, q[0], q[1])[2])
        for i, (b, c, l) in enumerate(W_): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(lay, x, y, tuple(v * (o + L * l * .9)), tuple(v), L * l, wd, seed=20 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
    C, S_ = ib_loose(d.name); C.draw(st.debris, f, melt=2); S_.draw(lay if d.name == 'N' else st.debris, f, GRAIN_, streak=.9); st.pool(x + d.dx * 6, FY + d.dy * 20, 24, COLD, (.34, .38, .30, .21, .13, .07, .03, 0)[f])
    if f == 0: lay.put(np.hypot(_gx - x, _gy - y) < 3.2, TONE[7])
    if f < 2: F.needle(lay, x, y, (20 + 7 * f, 0, 0), (1, 0, 0), 28 - 3 * f, 3.0 - .8 * f, seed=11, up=2 - f, tail=.5, tip=.12, sides=4, lines=0)
    wb_clear(st, d, ('cast', 'cast_back', 'debris'))


# ------------------------------------------------------------------------------------------------ the flight
IB_COLLAR = [(0, 1.0, 9, 1.9), (-1.0, .25, 11, 2.2), (1.0, .25, 11, 2.2)]


def ib_arrow(st, d, f, off=(0, 0)):
    """everything here stands still round the arrow: the game moves it. The dart of ice, a little collar of barbs; behind it I's two threads of frost and powder snow, which run back with the flight"""
    F = Fly(d); w = Way(d); x, y = FX + off[0], FY - FLY + off[1]; ph = f / N; pr = st.projectile
    shadow(st, w, FX, FY, IB_L, IB_W * .9); st.pool(FX, FY, 22, COLD, .22)
    trail(st.trail, w, x, y, f, N, 62, 1.25, 51, 11 * float(np.hypot(*F.A[:2])), 8)
    z = lambda q: F.at(0, q[0], q[1])[2]
    def spike(i, q): b, c, l, wd = q; n_ = math.hypot(b, c); sp = .52 + .05 * math.sin(2 * math.pi * ph + i * 2); v = (-1, b / n_ * sp, c / n_ * sp); F.needle(pr, x, y, (-2 - l * .86, b * 1.6 + v[1] * l * .86, c * 1.6 + v[2] * l * .86), v, l, wd, seed=24 + i, tail=.5, tip=.2, sides=4, lines=0)
    for i, q in enumerate(IB_COLLAR):
        if z(q) <= 0: spike(i, q)
    v = F.at(1); reach = abs(v[0] + .6 * v[1]) * 18 + 5; q = (ph * 2 % 1) / .7; c0 = x + .6 * y + (v[0] + .6 * v[1]) * 4; s_ = 1 if v[0] + .6 * v[1] >= 0 else -1
    F.needle(pr, x, y, (20, 0, 0), (1, 0, 0), IB_L, IB_W, seed=47, roll=.9 + .22 * math.sin(2 * math.pi * ph), tail=.36, tip=.13, sides=5, lines=0, glare=c0 - s_ * reach + 2 * s_ * reach * q if q < 1 else None, gw=1.4)
    for i, q in enumerate(IB_COLLAR):
        if z(q) > 0: spike(i, q)


# ------------------------------------------------------------------------------------------------ the hit: I's own
def ib_impact(st, d, f):
    """the arrow bites: it bursts into splinters at the point of contact, one tall shard of ice is thrown up leaning the way it flew, snow rolls off its foot; it snaps into blocks, a flower of frost stays"""
    B, C, S_ = hero(d.name); flower().draw(st.ground, (5, 9, 13, 17, 21, 40)[min(f, 5)]); items = snowburst(st, f, [(0, 16, 7, 4, 19, (2.0, 4.4), 4, (5 * d.dx, 4 * d.dy)), (BREAK, 14, 7, 5, 18, (2.0, 4.6), 9, (4 * d.dx, 3 * d.dy))])
    def slide(b, a): tx, ty = b.top(); q = (a - 3) / 2.2; return None if b.w < 5 or q > 1 else lerp(min(tx, b.x) - 9 + .6 * ty, max(tx, b.x) + 9 + .6 * b.y, q)
    blades(st, B, f, NI, items, glare=slide); depth(items)
    if f < 3:                                                          # the dart of the arrow goes to splinters, and they fly on the way it came, from the height of the flight down
        L, wd, up, o = ((17, 3.4, 3, 4), (17, 2.9, 2, 10), (12, 2.2, 1, 16))[f]; F = Fly(d)
        for i, (b, c, l) in enumerate(((-.62, .30, .85), (.55, .50, 1.0), (-.10, .80, .72), (.95, -.10, .7))): v = np.array([.95, b, c - .35]); v = v / np.linalg.norm(v); F.needle(st.impact, FX, FY - FLY + 4 * f, tuple(v * (o + L * l)), tuple(v), L * l, wd * (.7 + .3 * l), seed=50 + i, up=up, tail=.5, tip=.2, sides=4, lines=0)
    if f == 0: st.impact.put(np.hypot(_gx - FX, (_gy - FY + FLY) * 1.15) < 4.5, TONE[6]); st.impact.put(np.hypot(_gx - FX, (_gy - FY + FLY) * 1.15) < 2.6, TONE[7])
    C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 30, COLD, (.50, .56, .50, .42, .36, .30, .32, .26, .20, .16, .12, .09, .06, .04, .02, 0)[f])


def ib_residue(st, f, gone=0.0, loop=True):
    """I's flower of frost; while it lies there two thin lights glide over it, half a loop apart, and it glints"""
    Fl = flower(); on = Fl.draw(st.ground, 999, gone)
    if not loop or not on.any(): return
    inner = cv2.erode(on.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); g = (_gx - FX) + .9 * (_gy - FY) + 2.5 * Fl.rag
    for c in (f / NF, f / NF + .5): c = -Fl.R * 1.9 + Fl.R * 3.8 * (c % 1); st.ground.put(inner & (np.abs(g - c) < 2.6), SHEET[3]); st.ground.put(inner & (np.abs(g - c) < 1.0) & Fl.lit, SHEET[4])
    _I.glints(st.residue, f, NF, 5, 17)


# ------------------------------------------------------------------------------------------------ the hit on a wall
IB_PETAL = [(.10, 14, 4), (.82, 9, 6), (1.35, 13, 5), (2.20, 10, 7), (2.75, 13, 4), (3.55, 10, 6), (4.15, 14, 5), (5.00, 15, 7), (5.70, 10, 6)]      # direction on the wall, length, when it lets go


@lru_cache(None)
def ib_spall(name):
    d = Dir(name); C = Chips(81); g = FY + 2; a = d.ang + math.pi; C.add(1, 3, FX, g, z=(FLY - 4, FLY + 6), ang=(a - 1.2, a + 1.2), sp=(2, 5), up=(0, 4), size=(1.12, 1.6), g=1.9, spread=3).add(6, 3, FX, g, z=(FLY - 8, FLY + 6), ang=(a - 1.4, a + 1.4), sp=(.4, 2), up=(-1, 1), size=(1.12, 1.5), g=1.9, spread=5)
    return C, Sparks(82).add(0, 11, FX, FY - FLY, ang=(a - 1.3, a + 1.3), speed=(4, 10), life=(3, 5), g=.5, drag=.86, spread=2).add(6, 4, FX, FY - FLY, speed=(1, 3), life=(4, 6), g=.7, drag=.9, spread=6)


def ib_wall(st, d, f):
    """the dart splinters flat on a wall: a small flower of ice sticks there for a moment, cracks, and petal after petal falls straight down"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; lay = st.impact; C, S_ = ib_spall(d.name); x, y = FX, FY - FLY; grow = (.55, 1.12, 1.04, 1.0)[min(f, 3)]; up = (3, 2, 1)[f] if f < 3 else 0
    X, Y = (_gx - x) / sx, _gy - y; T = wavp(64, _gx / 4, _gy / 3 - f * .5, 128, 160) + .8 * wavp(65, _gx / 2.2, _gy / 1.8 - f * .5, 224, 256)
    if f < 11:                                                        # frost breath on the wall: spreads, then runs down
        k = f / 11; q = np.hypot(X / (9 + 12 * k ** .5), (Y - 9 * k ** 2) / (8 + 10 * k ** .5)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.0 - .75 * k) * np.clip(q * 3 - .2, .25, 1), T, .50)
    for i in np.argsort([-l for a, l, t in IB_PETAL]):
        a, L, t0 = IB_PETAL[i]; L = L * grow; k = f - t0; dy = .9 * k * k + .6 * k if k > 0 else 0; ca, sa = math.cos(a), math.sin(a); u = X * ca + (Y - dy) * sa; v = -X * sa + (Y - dy) * ca; w = 2.6 * np.minimum(1, np.maximum(u, 0) / (L * .34)) ** .8 * np.clip((L - u) / (L * .66), 0, 1) ** .9 * (1 if sx > .6 else 1.35)
        if sa * L * .5 + dy > FLY + 3: continue                       # down on the ground: broken
        m = (np.abs(v) < w) & (u > (3 if k > 0 else 0)) & (u < L); m &= ~((np.abs(u - L * (.45 + .1 * (i % 3)) - v * .5) < .6) & (k >= -2))
        if not m.any(): continue
        n1 = 4.1 + 2.3 * (-.5 * sa + .8 * ca); n2 = 4.1 + 2.3 * (.5 * sa - .8 * ca); lay.put(cv2.dilate(m.astype(np.uint8), ICROSS).astype(bool) & ~m, INK)
        for side, n_ in ((v < 0, n1), (v >= 0, n2)): lay.put(m & side, TONE[int(clamp(round(n_) + up, 1, 7))])
        lay.put(m & (np.abs(v) < .55) & (u > L * .2), TONE[7 if n1 + n2 > 6 else 6])
    if f < 7: q = np.hypot(X, Y); lay.put(q < (4.2, 4.2, 3.8, 3.4, 3, 2.5, 1.8)[f], TONE[7 if f < 3 else 6]); lay.put((q < 2.2) & (X + Y > .5) & (f > 3), TONE[4])
    C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 28, COLD, (.36, .42, .34, .27, .21, .16, .12, .08, .05, .02, 0, 0, 0, 0)[f])


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': ib_charge(st, d, f)
    elif phase == 'release': ib_release(st, d, f)
    elif phase == 'arrow': ib_arrow(st, d, f)
    elif phase == 'arrow_start':
        wb_arrow_start(st, d, f, ib_arrow); b = 8 + STEP * f
        if f < 3: wb_clear(st, d, ('projectile', 'shadow'), -b * d.dx, -b * d.dy)      # facing S the dart of ice shows only once it is past her boots
    elif phase == 'impact': ib_impact(st, d, f)
    elif phase == 'impact_wall': ib_wall(st, d, f)
    else: ib_residue(st, f, 0 if phase == 'residue' else (f + 1) / NE_, phase == 'residue')
    wb_front_clip(st, d, phase, f, 20)                                 # facing S, SE, SW: nothing on her, the trail only past her boots
    return st


def meta(anim, d, phase):
    m = wb_meta(d, phase, {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'damage_pulse'), (BREAK, 'crystal_breaks'), (NI - 2, 'crystal_gone')], 'impact_wall': [(0, 'wall_contact'), (11, 'splinters_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}, 19, NE_)
    if phase == 'impact': m['note'] = 'one part per direction: the shard leans the way the arrow flew. Layer back goes behind the one who is hit, layer front before him'
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500                                     # ms in the preview


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY); r0 = HIT + 50 * NI; r1 = 2400
    return {'len': 3000, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 350}], 'moments': [250, 550, 750, 850, 1000, 1270, 1370, 1520, 2200],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': r0, 'until': r1, 'pos': at}, {'part': 'residue_end', 'at': r1, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
