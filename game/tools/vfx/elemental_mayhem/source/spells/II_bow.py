"""II bow - the Ice Fan arrow. Tier 2. While she draws, cold is drawn in onto the arrow head and it opens there into a fan of three points of clear ice; on the release the fan closes
round the arrow, a ring of frost jumps off it and splinters fly on. The arrow flies as a long lance of glass with two thin shards riding beside it like the ribs of a closed fan, I's threads
of frost, powder snow and falling splinters behind it. Where it strikes, II's block of thick crystals shuts round the enemy, snow rolls out; it stands, cracks white and calves in heavy slabs.
The frost on the ground stands up as a broken crust with a raised rim and sand showing through (the Rime of the ice-earth bows), breathes mist and glints, then thaws.
On a wall a flower of ice sticks there and falls off petal by petal. The game moves the arrow (260 px/s). Nothing here contains a bow, an arrow shaft or a character."""
from dirs import *
from sim import Sparks, _gx, _gy
from III import TONE, INK, MIST, GRAIN_, COLD, Chips, needle3, puffs, CROSS as ICROSS
from III_bow import Fly, tip, TIP, GRIP, cast_layer, dust, split, PETAL, spall
from II import block, BREAK
from I import Way, trail, shadow, snowburst, blades
from IE_bow import Rime, ib_mist as ie_mist, ib_glints as ie_glints
from W_bow import wb_clear, wb_arrow_start, wb_marks, wb_meta, wb_burst_at, wb_front_clip, STEP, SPEED, FLY

ID, NAME, TIER = 'II', 'Ice Fan', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 14, 16, 12          # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 60, True, 'any'), 'residue_end': (NE_, 60, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
IIB_L, IIB_W = 38, 4.6                                                 # the lance round the arrow head: length, half width


# ------------------------------------------------------------------------------------------------ drawing the bow
def iib_fan(lay, F, x, y, op, glare=None, up=0, fw=0.0, k=1.0):
    """the fan of ice on the arrow head: three blades of clear ice that spread from one root behind the point, the middle one long, the two others opened to the sides by op (rad).
    fw = how far the side blades have slid forward, k = size"""
    def side(b): ca, sa = math.cos(op), math.sin(op); L = 18 * k; F.needle(lay, x, y, ((-4 + fw) * k + L * ca, b * L * sa, 0), (ca, b * sa, 0), L, 2.2 * k, seed=30 + 7 * b, tail=.5, tip=.15, sides=4, lines=0, up=up)
    S_ = sorted((-1, 1), key=lambda b: F.at(0, b, 0)[2])
    side(S_[0]); F.needle(lay, x, y, (10 * k, 0, 0), (1, 0, 0), 26 * k, 3.0 * k, seed=11, tail=.6, tip=.12, sides=4, lines=0, glare=glare, gw=1.3, up=up); side(S_[1])


IIB_SEED = {'SW': 31, 'SE': 37}                                                        # the cold drawn in: another draw of chance where her outline cuts some of it (an even loop)


def iib_charge(st, d, f):
    """cold is drawn in from the front onto the arrow head, where it stands as a fan of three points; a breath of cold rolls off it; the long point glints once per loop"""
    F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); w = f / NC; gy = FY + d.dy * 12; s_ = d.name == 'S'
    for i, age, life, r in cyc(f, NC, 0 if s_ else 9, 6, IIB_SEED.get(d.name, 23)):           # cold drawn in from the front, never across her face (facing S it would all lie on her)
        a = d.ang + r.uniform(-1.6, 1.6); r0 = r.uniform(16, 28); q = lambda t: (x + math.cos(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 5), y + math.sin(a + t * 1.1) * (r0 * (1 - t) ** 1.5 + 5)); t = age / life; lay.line([q(max(0, t - .13)), q(min(1, t + .06))], TONE[7 if i % 3 else 4], 1)
    if not s_:
        P = []
        for i, age, life, r in cyc(f, NC, 4, (8, 11), 37):            # the breath of the ice: rolls off the point and sinks
            k = age / life; P.append((x - d.dx * 6 + r.uniform(-4, 4) + r.uniform(-4, 4) * k, y - d.dy * 5 + 3 + 8 * k - 3 * math.sin(3 * k), r.uniform(2.4, 3.8) * math.sin(math.pi * (k * .9 + .08)) ** .6, 1.0 if k < .55 else 1.5 - .95 * k))
        puffs(lay, P, w=w, seed=31)
        for i, age, life, r in cyc(f, NC, 3, 5, 41): k = (0, 1, 2, 1, 0)[int(age)]; a = r.uniform(0, 6.28); X, Y = x + math.cos(a) * 10, y + math.sin(a) * 9; lay.px(X - k, Y, TONE[6], 2 * k + 1, 1); lay.px(X, Y - k, TONE[6], 1, 2 * k + 1); lay.px(X, Y, TONE[7])
    st.pool(x, gy, 22, COLD, .20); wb_clear(st, d, ('cast', 'cast_back'))
    v = F.A[:2] * 26; g0 = x + .6 * y - abs(v[0] + .6 * v[1]) - 5; q = (w % 1) / .45
    iib_fan(lay, F, x, y, .34 if s_ else .40 + .05 * math.sin(2 * math.pi * w), glare=g0 + (2 * abs(v[0] + .6 * v[1]) + 9) * q if q < 1 and not s_ else None, k=.72 if s_ else 1.0)      # facing S it lies over her: smaller


@lru_cache(None)
def iib_loose(name):
    """the splinters of the release"""
    d = Dir(name); x, y = wb_burst_at(name); gy = max(FY + d.dy * 14, y + 8); z = gy - y
    return Chips(63).add(0, 3, x, gy, z=(z - 2, z + 3), ang=(d.ang - 1.0, d.ang + 1.0), sp=(3.5, 8), up=(1, 4.5), size=(1.12, 1.5), g=2.3, spread=2), Sparks(64).add(0, 17, x, y, ang=(d.ang - .7, d.ang + .7), speed=(6, 13), life=(3, 6), g=.4, drag=.84, spread=2)


def iib_release(st, d, f):
    """the string is let go: the fan snaps shut round the arrow and goes with it, a white blink, a ring of frost jumps off the head, four thin splinters fly along the way of the arrow"""
    F = Fly(d); x, y = wb_burst_at(d.name); lay = cast_layer(st, d); k = (f + 1) / NR; T = wavp(61, _gx / 4 - d.dx * f, _gy / 3 - d.dy * f, 128, 160) + .8 * wavp(63, _gx / 2.2 - d.dx * f, _gy / 1.8, 224, 256)
    if f:                                                             # cold powder: shot forward, then it sinks
        c = F.at(8 + 20 * (1 - .68 ** f)); q = np.hypot((_gx - x - c[0]) / (8 + 11 * abs(d.dx) * k + 5 * k), (_gy - y - c[1] - 10 * k ** 2) / (6 + 8 * abs(d.dy) * k + 5 * k)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.15 - .95 * k), T, .46)
    R_, th = ((5, 2.4), (10, 2.2), (14, 1.7), (16, 1.2), (0, 0), (0, 0), (0, 0), (0, 0))[f]
    if R_:                                                            # the ring stands across the way of the arrow
        P = [F.at(6 + 2.2 * f + 3 * math.cos(a), R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 73)]; gp = wavp(62, np.arange(72)[None] / 5., np.full((1, 72), 3 + f * .2), 32, 32)[0]; gap = lambda i: f > 1 and gp[i] > 1.6 - .48 * f
        for back_ in (True, False):
            for i in range(72):
                a, b = P[i], P[i + 1]
                if (a[2] < 0) == back_ and not gap(i): up_ = a[0] * -.5 + a[1] * -.8; c_ = TONE[7] if f < 2 else TONE[6 if up_ > R_ * .2 else 5 if up_ > -R_ * .45 else 4] if not back_ else TONE[4 if f < 3 else 3]; lay.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], c_, max(1, int(round(th))))
    L, o, wd, up = ((14, 5, 2.2, 3), (17, 11, 2.4, 2), (17, 18, 2.1, 1), (13, 24, 1.8, 0), (9, 29, 1.5, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        W_ = sorted([(b * q, c * q, l) for b, c, q, l in ((.1, 1, .40, .85), (-1, .1, .40, .9), (1, .1, .36, 1.0), (0, -1, .34, .7))], key=lambda q: F.at(0, q[0], q[1])[2])
        for i, (b, c, l) in enumerate(W_): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(lay, x, y, tuple(v * (o + L * l * .9)), tuple(v), L * l, wd, seed=20 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
    C, S_ = iib_loose(d.name); C.draw(st.debris, f, melt=2); S_.draw(lay if d.name == 'N' else st.debris, f, GRAIN_, streak=.9); st.pool(x + d.dx * 7, FY + d.dy * 21, 27, COLD, (.38, .42, .34, .24, .15, .08, .03, 0)[f])
    if f == 0: lay.put(np.hypot(_gx - x, _gy - y) < 3.6, TONE[7])
    if f < 2: iib_fan(lay, F, x + F.at(18 + 9 * f)[0], y + F.at(18 + 9 * f)[1], (.20, .08)[f], up=2 - f, fw=2)      # the fan shut round the arrow, on its way
    wb_clear(st, d, ('cast', 'cast_back', 'debris'))


# ------------------------------------------------------------------------------------------------ the flight
IIB_COLLAR = [(0, 1.0, 11, 2.1), (-1.0, .25, 14, 2.5), (1.0, .25, 13, 2.5), (0, -1.0, 10, 2.0)]


def iib_arrow(st, d, f, off=(0, 0)):
    """everything here stands still round the arrow: the game moves it. A long lance of glass with a collar of barbs, two thin shards riding beside it like the ribs of a shut fan;
    behind it I's threads of frost, powder snow and splinters, which run back with the flight"""
    F = Fly(d); w = Way(d); x, y = FX + off[0], FY - FLY + off[1]; ph = f / N; pr = st.projectile; tr = st.trail
    shadow(st, w, FX, FY, IIB_L, IIB_W * 1.3); st.pool(FX, FY, 26, COLD, .25)
    trail(tr, w, x, y, f, N, 70, 1.45, 53, 13 * float(np.hypot(*F.A[:2])), 10)
    for b in (-1, 1):                                                 # each rib drags a fine streak of frost
        for j, (a0, a1, c) in enumerate(((-4, -16, TONE[5]), (-16, -27, TONE[4]))):
            p0, p1 = F.at(a0, b * 8.6, -.5), F.at(a1, b * (9.2 + .5 * j), -.5); wob = .6 * math.sin(2 * math.pi * (ph * 2 + j * .5 + b * .25)); tr.line([(x + p0[0], y + p0[1]), (x + p1[0], y + p1[1] + wob)], c, 1)
    z = lambda q: F.at(0, q[0], q[1])[2]
    def spike(i, q): b, c, l, wd = q; n_ = math.hypot(b, c); sp = .52 + .05 * math.sin(2 * math.pi * ph + i * 2); v = (-1, b / n_ * sp, c / n_ * sp); F.needle(pr, x, y, (-3 - l * .86, b * 1.8 + v[1] * l * .86, c * 1.8 + v[2] * l * .86), v, l, wd, seed=24 + i, tail=.5, tip=.2, sides=4, lines=0)
    def rib(b): F.needle(pr, x, y, (8, b * 8.4, -.5), (1, b * .07, 0), 18, 2.3, seed=34 + 5 * b, roll=.6 + .3 * b, tail=.5, tip=.16, sides=4, lines=0)
    ribs = sorted((-1, 1), key=lambda b: F.at(0, b, 0)[2]); rib(ribs[0])
    for i, q in enumerate(IIB_COLLAR):
        if z(q) <= 0: spike(i, q)
    v = F.at(1); reach = abs(v[0] + .6 * v[1]) * 21 + 6; q = (ph * 2 % 1) / .7; c0 = x + .6 * y + (v[0] + .6 * v[1]) * 4; s_ = 1 if v[0] + .6 * v[1] >= 0 else -1
    F.needle(pr, x, y, (23, 0, 0), (1, 0, 0), IIB_L, IIB_W, seed=57, roll=.9 + .22 * math.sin(2 * math.pi * ph), tail=.34, tip=.13, sides=5, lines=0, glare=c0 - s_ * reach + 2 * s_ * reach * q if q < 1 else None, gw=1.5)
    for i, q in enumerate(IIB_COLLAR):
        if z(q) > 0: spike(i, q)
    rib(ribs[1])


# ------------------------------------------------------------------------------------------------ the hit: II's block, on a crust of rime
IIB_LOBES = ((-6, -2, 25, 15), (13, -6, 15, 10), (-23, 6, 11, 8), (17, 7, 10, 7), (0, 10, 13, 7))      # the frost round his feet: heavy behind him and on his left
@lru_cache(None)
def iib_rime(): return Rime(161, IIB_LOBES, n=26)


def iib_impact(st, f):
    """the lance goes to pieces in the target and the cold shuts round it: thick crystals shoot up behind and in front, snow rolls out, the frost runs out and stands up. They stand, crack white and calve"""
    B, C, S_ = block(0); iib_rime().draw(st.ground, (7, 14, 21, 28, 34, 60)[min(f, 5)]); split(st, clamp(f / 4), hot=1 if f < BREAK else 0)
    items = snowburst(st, f, [(0, 26, 8, 6, 30, (2.4, 5.8), 5, (0, 0)), (BREAK, 30, 9, 8, 34, (1.8, 4.6), 13, (0, 0))], 500, 14)
    def slide(b, a): tx, ty = b.top(); q = (a - 3 - .35 * (b.x - FX + 20) / 20) / 2.6; return None if b.w < 5.5 or not 0 <= q <= 1 else lerp(min(tx, b.x) - b.w + .6 * ty, max(tx, b.x) + b.w + .6 * b.y, q)
    blades(st, B, f, NI, items, crack=3, melt=4.5, glare=slide); k = clamp(f / 3) * clamp(1 - (f - BREAK - 1) / 5)
    if k > .1:                                                         # the snow that lies against the foot of the block: a ragged bank, hollow in front of the target's feet
        for s_, y in ((-1, FY - 6), (1, FY + 12)):
            P = []
            for j in range(17):
                r = np.random.default_rng(700 + j); a = (j + r.uniform(-.4, .4)) / 17 * 6.283; R_ = r.uniform(14, 26)
                if (math.sin(a) > 0) == (s_ > 0): P.append((FX + math.cos(a) * R_, FY + 3 + math.sin(a) * R_ * K * .80, (1.4 + 3.6 * r.random() ** 1.6) * (.35 + .65 * k), 1.0 if k > .6 else .6 + .6 * k))
            items.append((y, lambda P=P, s_=s_: puffs(st.back if s_ < 0 else st.front, P, w=0, seed=60 + s_)))
    depth(items)
    if f < 4:                                                          # the lance breaks open at the point of contact
        L, up, o, wd = ((17, 3, 3, 3.6), (25, 3, 7, 3.4), (22, 2, 13, 2.8), (13, 1, 19, 2.1))[f]
        for i, (a, l) in enumerate(((-2.85, .80), (-2.2, .62), (-1.25, 1.0), (-.50, .72), (.10, .92), (.72, .5), (2.65, .58))): l = l * (1 if i % 2 else .86); needle3(st.impact, FX + math.cos(a) * (o + L * l), FY - 14 + math.sin(a) * (o + L * l) * .85, a, L * l, wd * (.7 + .3 * l), seed=50 + i, up=up, tail=.6, tip=.2, sides=4, lines=0, pitch=-.3)
    if f == 0: st.impact.put(np.hypot(_gx - FX, (_gy - FY + 14) * 1.15) < 5, TONE[6]); st.impact.put(np.hypot(_gx - FX, (_gy - FY + 14) * 1.15) < 3, TONE[7])
    C.draw(st.debris, f, melt=2.5); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 46, COLD, (.50, .60, .56, .48, .42, .38, .35, .33, .32, .32, .38, .32, .26, .21, .17, .13, .10, .07, .05, .03, .02, .01)[f])
    ie_mist(st, f - NI, NF, rel=BREAK + 4 - NI)


def iib_residue(st, f, end=False):
    """the crust of rime with its raised rim and sand gaps: a light glides over it, cold mist creeps low, stars twinkle; at the end it thaws from the edges and the cracks heal"""
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = iib_rime().draw(st.ground, 999, .9 * k, sheen=None if end else T / NF); split(st, 1, heal=clamp(k * 1.3))
    ie_mist(st, T, NF, stop=0 if end else None, k=.8 * (1 - k), n=3)
    if not end: ys, xs = np.nonzero(on[::3, ::3]); pts = list(zip(xs * 3, ys * 3)) or [(FX, FY)]; ie_glints(st, T, NF, pts)
    st.pool(FX, FY, 38, COLD, .16 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


# ------------------------------------------------------------------------------------------------ the hit on a wall
IIB_PETAL = [(a, l * .86, t) for a, l, t in PETAL]


def iib_wall(st, d, f):
    """the lance splinters flat on a wall: a flower of ice sticks there for a moment, cracks, and petal after petal falls straight down"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; lay = st.impact; C, S_ = spall(d.name); x, y = FX, FY - FLY; grow = (.55, 1.12, 1.04, 1.0)[min(f, 3)]; up = (3, 2, 1)[f] if f < 3 else 0
    X, Y = (_gx - x) / sx, _gy - y; T = wavp(64, _gx / 4, _gy / 3 - f * .5, 128, 160) + .8 * wavp(65, _gx / 2.2, _gy / 1.8 - f * .5, 224, 256)
    if f < 11:                                                        # frost breath on the wall: spreads, then runs down
        k = f / 11; q = np.hypot(X / (11 + 14 * k ** .5), (Y - 11 * k ** 2) / (9 + 12 * k ** .5)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.0 - .75 * k) * np.clip(q * 3 - .2, .25, 1), T, .50)
    for i in np.argsort([-l for a, l, t in IIB_PETAL]):
        a, L, t0 = IIB_PETAL[i]; L = L * grow; k = f - t0; dy = .9 * k * k + .6 * k if k > 0 else 0; ca, sa = math.cos(a), math.sin(a); u = X * ca + (Y - dy) * sa; v = -X * sa + (Y - dy) * ca; w = 2.9 * np.minimum(1, np.maximum(u, 0) / (L * .34)) ** .8 * np.clip((L - u) / (L * .66), 0, 1) ** .9 * (1 if sx > .6 else 1.35)
        if sa * L * .5 + dy > FLY + 3: continue                       # down on the ground: broken
        m = (np.abs(v) < w) & (u > (3 if k > 0 else 0)) & (u < L); m &= ~((np.abs(u - L * (.45 + .1 * (i % 3)) - v * .5) < .6) & (k >= -2))
        if not m.any(): continue
        n1 = 4.1 + 2.3 * (-.5 * sa + .8 * ca); n2 = 4.1 + 2.3 * (.5 * sa - .8 * ca); lay.put(cv2.dilate(m.astype(np.uint8), ICROSS).astype(bool) & ~m, INK)
        for side, n_ in ((v < 0, n1), (v >= 0, n2)): lay.put(m & side, TONE[int(clamp(round(n_) + up, 1, 7))])
        lay.put(m & (np.abs(v) < .55) & (u > L * .2), TONE[7 if n1 + n2 > 6 else 6])
    if f < 7: q = np.hypot(X, Y); lay.put(q < (4.6, 4.6, 4.2, 3.8, 3.4, 2.8, 2.0)[f], TONE[7 if f < 3 else 6]); lay.put((q < 2.4) & (X + Y > .5) & (f > 3), TONE[4])
    C.draw(st.debris, f, melt=2); S_.draw(st.debris, f, GRAIN_, streak=.9); st.pool(FX, FY, 31, COLD, (.38, .44, .36, .28, .22, .17, .13, .09, .06, .03, 0, 0, 0, 0)[f])


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': iib_charge(st, d, f)
    elif phase == 'release': iib_release(st, d, f)
    elif phase == 'arrow': iib_arrow(st, d, f)
    elif phase == 'arrow_start':
        wb_arrow_start(st, d, f, iib_arrow); b = 8 + STEP * f
        if f < 3: wb_clear(st, d, ('projectile', 'shadow'), -b * d.dx, -b * d.dy)      # facing S the lance shows only once it is past her boots
    elif phase == 'impact': iib_impact(st, f)
    elif phase == 'impact_wall': iib_wall(st, d, f)
    else: iib_residue(st, f, phase == 'residue_end')
    wb_front_clip(st, d, phase, f, 23)                                 # facing S, SE, SW: nothing on her, the trail only past her boots
    return st


def meta(anim, d, phase):
    m = wb_meta(d, phase, {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'damage_pulse'), (3, 'locked_in'), (BREAK, 'crystal_breaks'), (NI - 2, 'crystal_gone')], 'impact_wall': [(0, 'wall_contact'), (12, 'splinters_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}, 30, NE_)
    if phase == 'impact': m['note'] = 'layer back goes behind the one who is hit, layer front before him'
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500                                     # ms in the preview


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY); r0 = HIT + 50 * NI; r1 = 2700
    return {'len': 3500, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + BREAK * 50 + 50}], 'moments': [250, 550, 750, 850, 1000, 1270, 1420, 1770, 2600],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': r0, 'until': r1, 'pos': at}, {'part': 'residue_end', 'at': r1, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
