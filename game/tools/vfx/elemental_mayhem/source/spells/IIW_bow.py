"""IIW bow - the Deep Frost arrow. Tier 3. While she draws, a twisting gale of periwinkle frost winds in onto the arrow head, where it stands as a crown of five sapphire points.
On the release the crown snaps shut, a ring of frost and a gust of driven snow jump off the head. The arrow flies as a long sapphire lance with swept-back barbs, wrapped in two
streaks of gale that twist round it, and behind it a train of periwinkle powder and frost threads. Where it strikes, the ground boils white round the enemy and four vents of water
burst up round him one after another, twist and freeze from the foot up into sapphire spouts with jagged crowns (IIW's own spouts), the tallest behind him; snow spills over the crowns.
They stand and glint, crack white and come down in blocks; the stumps and a lying block stay on a broken crust of frost with a raised rim and sand showing through, then melt.
On a wall a sapphire flower of ice sticks there and falls off petal by petal. The vents are IIW's (paint, foot, crownspray), the crust is the ice-earth bows' Rime."""
from dirs import *
from sim import Sparks, _gx, _gy
from III import TONE, INK, MIST, GRAIN_, COLD, Chips, needle3, puffs
from III_bow import Fly, tip, TIP, GRIP, cast_layer, dust, impact_wall as iii_wall
from I import Way, trail, shadow, snowburst
from IW import fall
import IIW as _J
from IIW import DEEP, CRY, HAZE, GALE, RIMEG, VINK, paint, foot, crownspray, grow, melt
from IE_bow import Rime, ib_mist as ie_mist, ib_glints as ie_glints
from W_bow import wb_clear, wb_arrow_start, wb_marks, wb_meta, wb_burst_at, wb_front_clip, STEP, SPEED, FLY

ID, NAME, TIER = 'IIW', 'Deep Frost', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 28, 14, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 60, True, 'any'), 'residue_end': (NE_, 60, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
IIWB_L, IIWB_W = 44, 5.2                                               # the sapphire lance: length, half width
DCUT = (26, 80, 200, 240, 253)                                          # III's ice tones -> sapphire (DEEP), by lightness: the body mid sapphire, only the edge white
LCUT = (26, 80, 215, 252, 254)                                          # the lance and the splinters: deeper still
GCUT = (70, 140, 200, 240)                                              # frost and powder -> the periwinkle gale (GALE)


def iiwb_tint(lay, pal, cut, M=None, ink=VINK):
    """everything drawn on lay (in M) takes the tone of pal that matches its lightness; the darkest line becomes the ink"""
    a = lay.a; L = .3 * a[..., 0] + .59 * a[..., 1] + .11 * a[..., 2]; m = (a[..., 3] > 0) if M is None else (a[..., 3] > 0) & M
    if not m.any(): return
    dk = m & (L < cut[0]); rest = m & ~dk; idx = np.clip(np.searchsorted(np.array(cut[1:]), L[rest]) + (1 if len(pal) > len(cut) else 0), 0, len(pal) - 1); a[rest, :3] = np.array(pal, np.uint8)[idx]; a[dk, :3] = ink


# ------------------------------------------------------------------------------------------------ drawing the bow
def iiwb_crown(lay, F, x, y, op, glare=None, up=0, fw=0.0, k=1.0):
    """the head of ice on the arrow: a long sapphire point with two barbs swept back from its root (a harpoon) and two small ones above and below. op = how far the barbs stand out (rad),
    fw = how far they have slid forward"""
    t = Lay(); ca, sa = math.cos(op), math.sin(op); P = []
    for i, (b, c, L, w) in enumerate(((1, 0, 12, 1.8), (-1, 0, 12, 1.8), (0, 1, 8, 1.4), (0, -1, 8, 1.4))): P.append((F.at(0, b, c)[2], i, b, c, L * k, w * k))
    P.sort(); root = (3 + fw) * k
    def barb(i, b, c, L, w): v = (-ca, b * sa, c * sa); F.needle(t, x, y, (root - ca * L, b * sa * L, c * sa * L), v, L, w, seed=40 + i, tail=.45, tip=.16, sides=4, lines=0, up=up)
    for z, i, b, c, L, w in P:
        if z <= 0: barb(i, b, c, L, w)
    F.needle(t, x, y, (15 * k, 0, 0), (1, 0, 0), 34 * k, 2.9 * k, seed=11, tail=.6, tip=.12, sides=4, lines=0, glare=glare, gw=1.3, up=up)
    for z, i, b, c, L, w in P:
        if z > 0: barb(i, b, c, L, w)
    iiwb_tint(t, DEEP, DCUT); m = t.a[..., 3] > 0; lay.a[m] = t.a[m]


def iiwb_vortex(lay, F, x, y, w, back, k=1.0, n=2, R0=8.0, s0=-2.0, gap=.38):
    """the gale spinning round the arrow head: n rings of driven frost across the arrow, each with a gap that runs round (so it turns). back = the half behind the arrow"""
    for j in range(n):
        R = (R0 + 2.5 * j) * k; s = (s0 + 8 * j) * k; ph0 = 2 * math.pi * (w * (1 if j % 2 == 0 else -1) + .37 * j)
        P = [(a, F.at(s + 1.5 * math.sin(a), R * math.sin(a + ph0), R * math.cos(a + ph0) * .95)) for a in np.linspace(0, 2 * math.pi, 49)]
        for (a, p), (_, q) in zip(P, P[1:]):
            if (p[2] < 0) != back or (a / (2 * math.pi)) % 1 < gap: continue
            lit = (a / (2 * math.pi) - gap) / (1 - gap); c = (GALE[1] if lit < .3 else HAZE[1] if lit < .7 else HAZE[2]) if back else (HAZE[1] if lit < .25 else HAZE[2] if lit < .75 else HAZE[3])
            lay.line([(x + p[0], y + p[1]), (x + q[0], y + q[1])], c, 2 if (not back and lit > .4) else 1)


IIWB_SEED = {'SW': 31, 'SE': 37}


def iiwb_charge(st, d, f):
    """a twisting gale of periwinkle frost winds in onto the arrow head and stands there as a crown of five sapphire points; driven snow rolls off it; the long point glints"""
    F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); w = f / NC; gy = FY + d.dy * 12; s_ = d.name == 'S'
    for i, age, life, r in cyc(f, NC, 0 if s_ else 12, 6, IIWB_SEED.get(d.name, 29)):      # gale streaks spiral in from the front, never across her face
        a = d.ang + r.uniform(-1.7, 1.7); r0 = r.uniform(18, 32); sp = 1.6 * (1 if i % 2 else -1); q = lambda t: (x + math.cos(a + t * sp) * (r0 * (1 - t) ** 1.4 + 5), y + math.sin(a + t * sp) * (r0 * (1 - t) ** 1.4 + 5) * .9); t = age / life
        pts = [q(min(1, max(0, t - .20 + j * .05))) for j in range(6)]; lay.line(pts[:4], HAZE[1] if i % 3 else GALE[0], 1); lay.line(pts[3:], HAZE[3 if i % 2 else 2], 1)
    if not s_:
        P = []
        for i, age, life, r in cyc(f, NC, 5, (8, 11), 37):            # driven snow rolls off the crown and sinks
            k = age / life; P.append((x - d.dx * 6 + r.uniform(-5, 5) + r.uniform(-5, 5) * k, y - d.dy * 5 + 3 + 9 * k - 3 * math.sin(3 * k), r.uniform(2.6, 4.2) * math.sin(math.pi * (k * .9 + .08)) ** .6, 1.0 if k < .55 else 1.5 - .95 * k))
        puffs(lay, P, HAZE, w=w, seed=31)
        for i, age, life, r in cyc(f, NC, 4, 5, 41): k = (0, 1, 2, 1, 0)[int(age)]; a = r.uniform(0, 6.28); X, Y = x + math.cos(a) * 12, y + math.sin(a) * 10; lay.px(X - k, Y, HAZE[2], 2 * k + 1, 1); lay.px(X, Y - k, HAZE[2], 1, 2 * k + 1); lay.px(X, Y, HAZE[3])
    st.pool(x, gy, 26, COLD, .24); kk = .70 if s_ else 1.0
    v = F.A[:2] * 31; g0 = x + .6 * y - abs(v[0] + .6 * v[1]) - 5; q = (w % 1) / .45
    iiwb_vortex(lay, F, x, y, w, True, kk, 1 if s_ else 2); wb_clear(st, d, ('cast', 'cast_back'))
    iiwb_crown(lay, F, x, y, .80 if s_ else .86 + .07 * math.sin(2 * math.pi * w), glare=g0 + (2 * abs(v[0] + .6 * v[1]) + 9) * q if q < 1 and not s_ else None, k=kk)      # facing S it lies over her: smaller
    iiwb_vortex(lay, F, x, y, w, False, kk, 1 if s_ else 2)


@lru_cache(None)
def iiwb_loose(name):
    d = Dir(name); x, y = wb_burst_at(name); gy = max(FY + d.dy * 14, y + 8); z = gy - y
    return Chips(63).add(0, 4, x, gy, z=(z - 2, z + 3), ang=(d.ang - 1.0, d.ang + 1.0), sp=(3.5, 8), up=(1, 4.5), size=(1.2, 1.7), g=2.3, spread=2), Sparks(64).add(0, 22, x, y, ang=(d.ang - .7, d.ang + .7), speed=(6, 14), life=(3, 6), g=.4, drag=.84, spread=2)


def iiwb_release(st, d, f):
    """the string is let go: the crown snaps shut round the arrow and goes with it, a white blink, a ring of frost and a gust of driven snow jump off the head, five splinters fly on"""
    F = Fly(d); x, y = wb_burst_at(d.name); lay = cast_layer(st, d); k = (f + 1) / NR; T = wavp(61, _gx / 4 - d.dx * f, _gy / 3 - d.dy * f, 128, 160) + .8 * wavp(63, _gx / 2.2 - d.dx * f, _gy / 1.8, 224, 256)
    if f:                                                             # the gust: driven snow shot forward, then it sinks
        c = F.at(8 + 26 * (1 - .68 ** f)); q = np.hypot((_gx - x - c[0]) / (9 + 13 * abs(d.dx) * k + 6 * k), (_gy - y - c[1] - 11 * k ** 2) / (7 + 9 * abs(d.dy) * k + 6 * k)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.2 - .95 * k), T, .44, HAZE)
    if 0 < f < 6:                                                     # the gust itself: a few balls of driven snow thrown along the way, they swell and thin out
        e = 1 - .62 ** f; P = []
        for j, (a_, s_, r_) in enumerate(((0, 1.0, 1.0), (.9, .8, .8), (-.9, .85, .85), (2.2, .55, .7), (-2.2, .6, .7))):
            p = F.at(10 + 30 * e * s_, 9 * e * math.sin(a_) * s_, 7 * e * math.cos(a_) * s_ - 2); P.append((x + p[0], y + p[1] + 2 * f * f / 6, (3.4 + 2.8 * e) * r_ * (1 - f / 7) ** .4, 1.0 if f < 3 else 1.6 - .25 * f))
        puffs(lay, P, HAZE, w=f / NR, seed=67)
    R_, th = ((6, 2.6), (12, 2.3), (16, 1.8), (19, 1.3), (0, 0), (0, 0), (0, 0), (0, 0))[f]
    if R_:
        P = [F.at(6 + 2.2 * f + 3.2 * math.cos(a), R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 73)]; gp = wavp(62, np.arange(72)[None] / 5., np.full((1, 72), 3 + f * .2), 32, 32)[0]; gap = lambda i: f > 1 and gp[i] > 1.6 - .45 * f
        for back_ in (True, False):
            for i in range(72):
                a, b = P[i], P[i + 1]
                if (a[2] < 0) == back_ and not gap(i): up_ = a[0] * -.5 + a[1] * -.8; c_ = HAZE[3] if f < 2 else HAZE[2 if up_ > R_ * .2 else 1] if not back_ else GALE[0]; lay.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], c_, max(1, int(round(th))))
    L, o, wd, up = ((16, 5, 2.4, 3), (19, 12, 2.6, 2), (19, 20, 2.3, 1), (15, 27, 2.0, 0), (10, 32, 1.6, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))[f]
    if L:
        t = Lay(); W_ = sorted([(b * q, c * q, l) for b, c, q, l in ((.1, 1, .40, .85), (-1, .1, .40, .9), (1, .1, .36, 1.0), (0, -1, .34, .7), (.7, .7, .30, .6))], key=lambda q: F.at(0, q[0], q[1])[2])
        for i, (b, c, l) in enumerate(W_): v = np.array([1, b, c]); v = v / np.linalg.norm(v); F.needle(t, x, y, tuple(v * (o + L * l * .9)), tuple(v), L * l, wd, seed=20 + i, up=up, tail=.5, tip=.15, sides=4, lines=0)
        iiwb_tint(t, DEEP, LCUT); m = t.a[..., 3] > 0; lay.a[m] = t.a[m]
    C, S_ = iiwb_loose(d.name); C.draw(st.debris, f, melt=2); S_.draw(lay if d.name == 'N' else st.debris, f, GRAIN_, streak=.9); st.pool(x + d.dx * 7, FY + d.dy * 21, 30, COLD, (.42, .46, .36, .26, .16, .08, .03, 0)[f])
    if f == 0: lay.put(np.hypot(_gx - x, _gy - y) < 4.2, (255, 255, 255))
    if f < 2: p = F.at(18 + 9 * f); iiwb_crown(lay, F, x + p[0], y + p[1], (.30, .16)[f], up=1 - f, fw=2)


# ------------------------------------------------------------------------------------------------ the flight
IIWB_COLLAR = [(0, 1.0, 12, 2.2), (-1.0, .25, 15, 2.6), (1.0, .25, 14, 2.6), (0, -1.0, 11, 2.1), (-.7, -.7, 9, 1.8), (.7, .7, 9, 1.8)]


def iiwb_gale(lay, F, x, y, f, back):
    """two streaks of the gale twist round the lance and stream out behind it: they stand in the air, so the twist runs back with the flight. back = only the part behind the lance"""
    run = STEP * N / 3; seg = []
    for j in range(2):
        P = []
        for s in np.linspace(-6, 66, 55):
            ph = 2 * math.pi * ((s - STEP * (f % N)) / run) + j * math.pi; R = (3.5 + 6.5 * min(1, max(0, s) / 30)) * (1 - max(0, s - 46) / 40); P.append((F.at(-s, R * math.sin(ph), R * math.cos(ph)), s, math.cos(ph)))
        for (p, s, c), (q, _, _) in zip(P, P[1:]):
            if (p[2] < 0) != back or (s > 54 and int(s) % 3 == 0): continue
            th = 2 if s < 26 else 1; seg.append(((x + p[0], y + p[1]), (x + q[0], y + q[1]), th, (HAZE[3] if c > .3 else HAZE[2]) if not back else (HAZE[1] if s < 30 else GALE[1])))
    if not back:                                                       # a shade under the front strands, so they read on bright ground
        for a, b, th, c in seg:
            if th > 1: lay.line([(a[0], a[1] + 1), (b[0], b[1] + 1)], GALE[1], th)
    for a, b, th, c in seg: lay.line([a, b], c, th)


def iiwb_arrow(st, d, f, off=(0, 0)):
    """everything here stands still round the arrow: the game moves it. A long sapphire lance with a collar of swept-back barbs, wrapped in the twisting gale; behind it a train
    of periwinkle powder, frost threads and splinters (I's train, in IIW's colours), which runs back with the flight"""
    F = Fly(d); w = Way(d); x, y = FX + off[0], FY - FLY + off[1]; ph = f / N; pr = st.projectile; tr = st.trail
    shadow(st, w, FX + off[0], FY + off[1], IIWB_L, IIWB_W * 1.4); st.pool(FX, FY, 30, COLD, .28)
    trail(tr, w, x, y, f, N, 78, 1.7, 53, 13 * float(np.hypot(*F.A[:2])), 12); iiwb_tint(tr, GALE, GCUT, ink=GALE[0])
    iiwb_gale(tr, F, x, y, f, True)
    S = -((_gx - x) * d.dx + (_gy - y) * d.dy); tr.cut(S > 84)          # nothing reaches further back than 84 px: it never comes near her
    t = Lay(); z = lambda q: F.at(0, q[0], q[1])[2]
    def spike(i, q): b, c, l, wd = q; n_ = math.hypot(b, c); sp = .52 + .05 * math.sin(2 * math.pi * ph + i * 2); v = (-1, b / n_ * sp, c / n_ * sp); F.needle(t, x, y, (-3 - l * .86, b * 2.0 + v[1] * l * .86, c * 2.0 + v[2] * l * .86), v, l, wd, seed=24 + i, tail=.5, tip=.2, sides=4, lines=0)
    for i, q in enumerate(IIWB_COLLAR):
        if z(q) <= 0: spike(i, q)
    v = F.at(1); reach = abs(v[0] + .6 * v[1]) * 24 + 6; q = (ph * 2 % 1) / .7; c0 = x + .6 * y + (v[0] + .6 * v[1]) * 5; s_ = 1 if v[0] + .6 * v[1] >= 0 else -1
    F.needle(t, x, y, (26, 0, 0), (1, 0, 0), IIWB_L, IIWB_W, seed=57, roll=.9 + .22 * math.sin(2 * math.pi * ph), tail=.34, tip=.13, sides=5, lines=0, glare=c0 - s_ * reach + 2 * s_ * reach * q if q < 1 else None, gw=1.5)
    for i, q in enumerate(IIWB_COLLAR):
        if z(q) > 0: spike(i, q)
    iiwb_tint(t, DEEP, LCUT); m = t.a[..., 3] > 0; pr.a[m] = t.a[m]
    iiwb_gale(pr, F, x, y, f, False)


# ------------------------------------------------------------------------------------------------ the hit: four vents burst up round him and freeze into sapphire spouts
IIWB_VENT = ((-13, -7, 60, 9.5, 1.0, 17.0, -.07), (15, -5, 47, 8.0, 2.0, 15.5, .08), (-10, 8, 34, 6.6, 3.0, 16.5, -.05), (12, 9, 27, 6.0, 4.0, 18.0, .06))      # x, y round his feet, height, width, erupts, breaks, lean


@lru_cache(None)
def iiwb_vents():
    return [dict(i=i, u=0, x=FX + x, y=FY + y, h=h, w=w_, t0=t0, tb=tb, seed=300 + 17 * i, lean=le) for i, (x, y, h, w_, t0, tb, le) in enumerate(IIWB_VENT)]


@lru_cache(None)
def iiwb_frozen(i):
    """the grown spout, painted once and cut into blocks along its height (IIW's frozen, round his feet)"""
    V = iiwb_vents()[i]; lay = Lay(); paint(lay, V, 1.0, 2.0, 1.0, 1.0); on = lay.on(); ys, xs = np.nonzero(on); h = V['h']; R = np.random.default_rng(V['seed'] + 9)
    zz = V['y'] - ys + (xs - V['x']) * R.uniform(-.45, .45); cut = np.array([0, h * R.uniform(.26, .34), h * R.uniform(.52, .62), h * R.uniform(.78, .84), 999]); k = np.searchsorted(cut, zz, side='right') - 1
    lab = np.full((H, W), -1, int); lab[ys, xs] = i * 10 + np.clip(k, 0, 3); P = []
    for b in range(4):
        m = k == b
        if m.sum() > 5: P.append((i * 10 + b, float(xs[m].mean()), float(ys[m].mean()), max(1.0, V['y'] - float(ys[m].mean()))))
    return lay.a.copy(), lab, P


def iiwb_blocks(i, t, stay):
    """the blocks of spout i, t frames after it broke; they fall outward, away from him. stay = only the stump and the block that lies on, or only those that melt"""
    A, lab, P = iiwb_frozen(i); V = iiwb_vents()[i]; o = []; sx = 1 if V['x'] >= FX else -1; sy = 1 if V['y'] >= FY else -1
    for j, x, y, h in P:
        b = j % 10; r = np.random.default_rng(800 + j); keep = b <= 1
        if keep != stay: continue
        if b == 0: o.append((j, x, y, h, -1, 0, 0, 0)); continue
        o.append((j, x, y, h, t - (3 - b) * .35, sx * r.uniform(.6, 2.2) + r.uniform(-1.0, 1.0) + (1.4 if b == 1 else 0) * sx, (sy * r.uniform(.4, 1.6) + r.uniform(-.6, .6)) * K, r.uniform(0, 1.4)))
    return A, lab, o


IIWB_LOBES = ((-4, -2, 42, 22), (26, -9, 20, 13), (-38, 8, 17, 11), (30, 10, 15, 10), (2, 15, 22, 10), (-24, -16, 17, 10))
MIST_ = dict(k=.6, n=7)                                                 # the cold mist over the crust (impact and residue alike, so they join)
RCOLS = (RIMEG[0], RIMEG[1], RIMEG[2], RIMEG[3], RIMEG[4])
@lru_cache(None)
def iiwb_rime(): return Rime(191, IIWB_LOBES, n=32, inner=3, grain=10)


@lru_cache(None)
def iiwb_chips():
    C = Chips(57)
    for V in iiwb_vents(): C.add(V['tb'], 3 + (V['h'] > 40), V['x'], V['y'] - V['h'] * .6, z=(0, 6), size=(1.6, 3.0), up=(1, 4), sp=(1.5, 4), g=1.9, spread=4)
    return C


def iiwb_spouts(st, f, items):
    """every vent: boiling, erupting and freezing, standing and glinting, cracking, broken"""
    T = f
    for V in iiwb_vents():
        i, x, y = V['i'], V['x'], V['y']; lay = st.at(y); a = f - V['t0']; t = f - V['tb']
        if t < -2.2:
            g, fz, cr = grow(a)
            if g <= 0:
                if a > -1.5: items.append((y, lambda V=V, lay=lay, a=a: puffs(lay, [(V['x'] + j * 2.5 - 2.5, V['y'] - 1, 2.4 + 1.6 * (a + 1.5), 1.0) for j in range(3)], MIST, seed=V['seed'])))
                continue
            hop = (5, 4, 2.5, 1, 0)[min(4, int(a * 2))] if a < 2.5 else 0; B, Fr = foot(V, T, min(1, .45 + a * .6), hop * (.5 + V['w'] / 12)); ph_ = (f - 7 - 1.6 * i) / 5.0; gl = V['h'] * g * (1.05 - 1.2 * ph_) if 0 <= ph_ < 1 and fz > 1 else None
            def one(V=V, lay=lay, g=g, fz=fz, cr=cr, B=B, Fr=Fr, gl=gl, a=a):
                st.shade(V['x'] + V['w'] * .8, V['y'] + 1, V['w'] * 1.9, V['w'] * .8); puffs(lay, B, MIST, w=(T % N) / N, seed=V['seed']); paint(lay, V, g, fz, cr, 0, 2 * math.pi * (T % N) / N, gl); puffs(lay, Fr, MIST, w=(T % N) / N, seed=V['seed'] + 1)
                P, D = crownspray(V, T, V['t0'] + 2, None, g)
                if fz > .6: puffs(lay, P, MIST, w=(T % N) / N, seed=V['seed'] + 2)
                for px_, py_, vx, vy, j in D:
                    if py_ < V['y'] - 2: needle3(lay, px_, py_, math.atan2(vy, vx), 6.5, 1.5, seed=90 + j, tail=.4, tip=.16, sides=4, lines=0)
            items.append((y, one))
        else:
            cr_ = clamp((t + 2.2) / 2.0) if t < 0 else 1.0; B, Fr = foot(V, 0, 1.0 - .3 * clamp(t / 8))
            def one(V=V, lay=lay, t=t, cr_=cr_, B=B, Fr=Fr):
                puffs(lay, B, MIST, seed=V['seed'])
                if t < 0: st.shade(V['x'] + V['w'] * .8, V['y'] + 1, V['w'] * 1.9, V['w'] * .8); paint(lay, V, 1.0, 2.0, 1.0, cr_)
                else:
                    A, lab, P = iiwb_blocks(V['i'], t, True); fall(st, lay, A, lab, P, 1.0, 99, 2.6)
                    A, lab, P = iiwb_blocks(V['i'], t, False); fall(st, lay, A, lab, P, 1.0, .8, 2.6)
                    if t < 9: puffs(lay, [(V['x'] + math.cos(j * 1.26 + V['i']) * V['w'] * (1 + 1.4 * (1 - .74 ** t)), V['y'] - 2 - V['h'] * (.25 + .12 * (j % 3)) * (1 - .74 ** t) - .6 * t, (V['w'] * .7 + 2.6) * (.6 + .6 * (1 - .74 ** t)) * clamp((11 - t) / 7) ** .5, clamp(1.15 - t / 10)) for j in range(5)], MIST, seed=V['seed'] + 4)
                puffs(lay, Fr, MIST, seed=V['seed'] + 1)
            items.append((y, one))


def iiwb_impact(st, f):
    """the lance bursts on him in a white blink and a gust of snow; the ground boils white and the frost spreads; four vents erupt round him and freeze into spouts; they stand, crack and come down"""
    iiwb_rime().draw(st.ground, (8, 16, 24, 32, 42, 54, 999)[min(f, 6)], cols=RCOLS)
    items = snowburst(st, f, [(0, 22, 8, 6, 32, (2.4, 5.6), 5, (0, 0)), (2, 16, 8, 8, 36, (2.0, 4.6), 7, (0, 0))], 520, 16)
    if f < 3:
        r = (5, 9, 6)[f]; st.impact.put(np.hypot(_gx - FX, (_gy - FY + 14) * 1.2) < r, HAZE[3] if f else (255, 255, 255)); st.impact.put(np.hypot(_gx - FX, (_gy - FY + 14) * 1.2) < r * .55, (255, 255, 255))
    iiwb_spouts(st, f, items); depth(items)
    iiwb_chips().draw(st.debris, f, melt=2)
    st.pool(FX, FY - 6, 44, COLD, (.40, .44, .40, .36, .34, .32, .30, .30, .30, .30, .30, .30, .30, .30, .32, .34, .34, .30, .26, .22, .19, .17, .16, .16, .16, .16, .16, .16)[f])
    if f >= 6: ie_mist(st, f - NI, NF, rel=10 - NI, **MIST_)


def iiwb_lying(st, gone=0.0):
    """what stays: the stump of every spout, the block that came down whole, the snow at their feet"""
    items = []
    for V in iiwb_vents():
        lay = st.at(V['y']); B, Fr = foot(V, 0, .5 - .45 * gone); A, lab, P = iiwb_blocks(V['i'], 40, True)
        def one(V=V, lay=lay, A=A, lab=lab, P=P, B=B, Fr=Fr):
            puffs(lay, B, MIST, seed=V['seed'])
            if gone <= 0: fall(st, lay, A, lab, P, 1.0, 99)
            else: melt(st, lay, A, lab, P, V, gone)
            puffs(lay, Fr, MIST, seed=V['seed'] + 1)
        items.append((V['y'], one))
    depth(items)


def iiwb_residue(st, f, end=False):
    """the stumps and blocks on the crust of frost with its raised rim and sand gaps: cold mist creeps low, stars twinkle; at the end the ice sinks away and the frost thaws from the edges"""
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = iiwb_rime().draw(st.ground, 999, .9 * k, cols=RCOLS); iiwb_lying(st, k)
    ie_mist(st, T, NF, stop=0 if end else None, **dict(MIST_, k=MIST_['k'] * (1 - k)))
    if not end: ys, xs = np.nonzero(on[::3, ::3]); pts = list(zip(xs * 3, ys * 3)) + [(V['x'], V['y'] - 6) for V in iiwb_vents()]; ie_glints(st, T, NF, pts, n=6)
    st.pool(FX, FY, 44, COLD, .18 * (1 - k))


# ------------------------------------------------------------------------------------------------ the hit on a wall
def iiwb_wall(st, d, f):
    """III_bow's flower of ice on the wall, in sapphire, with a gust of driven snow"""
    iii_wall(st, d, f)
    for n in ('impact', 'debris'):
        if n in st.L: iiwb_tint(st.L[n], CRY, DCUT)
    if f < 6:
        P = [(FX - d.dx * (4 + 3 * f) + math.cos(j * 1.7) * (5 + 2.4 * f), FY - FLY + math.sin(j * 1.7) * (4 + 2 * f) + .8 * f, 3.4 - .4 * f, 1.0 if f < 3 else 1.6 - .2 * f) for j in range(5)]
        puffs(st.debris, P, HAZE, w=f / 6, seed=71)


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': iiwb_charge(st, d, f)
    elif phase == 'release': iiwb_release(st, d, f)
    elif phase == 'arrow': iiwb_arrow(st, d, f)
    elif phase == 'arrow_start': wb_arrow_start(st, d, f, iiwb_arrow)
    elif phase == 'impact': iiwb_impact(st, f)
    elif phase == 'impact_wall': iiwb_wall(st, d, f)
    else: iiwb_residue(st, f, phase == 'residue_end')
    wb_front_clip(st, d, phase, f, 26)
    return st


def meta(anim, d, phase):
    m = wb_meta(d, phase, {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'vents_erupt'), (5, 'spouts_frozen'), (15, 'spouts_break'), (NI - 4, 'blocks_down')], 'impact_wall': [(0, 'wall_contact'), (12, 'petals_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}, 40, NE_)
    if phase == 'impact': m['note'] = 'layer back goes behind the one who is hit, layer front before him'
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY); r0 = HIT + 50 * NI; r1 = r0 + 700
    return {'len': r1 + 60 * NE_ + 400, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 50 * 19}],
            'moments': [250, 750, 850, 1000, 1270, 1420, 1720, 2070, 2320, 2900],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': r0, 'until': r1, 'pos': at}, {'part': 'residue_end', 'at': r1, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
