"""freeze_loop - status: the enemy is frozen (game: ElementStatus._freeze, 2.0 s, bosses 1.2 s; the effect 'frozen' while it lasts).
It is THE SAME glassy ice shell as crystal_shatter (approved), so the strike reactions (crystal_shatter, thermal_shock, electric_shatter) start exactly from this picture. The enemy shines through it.
start: ice climbs up the enemy from the ground, a white freezing front runs up the facets, the shell sets with one cold glint.
loop: quiet and seamless: a band of light slides slowly over the facets, the crystal tips sparkle one after the other, cold mist creeps out at the foot, a frost mote drifts down now and then.
end: the ice gives way on its own (the game: thaw after 2 s): fine cracks, the pieces slump off, fall, melt into drops."""
from dirs import *
from crystal_shatter import shell, paint, glint, chip, ICE, MIST, NAVY, CX as SX, CY as SY
from WWW import Suds, isl, edge, shift, outline, AQ
from wet_loop import marks, attach, slime, VIEW_R

ID, NAME, TIER = 'freeze_loop', 'Frozen', 0
N = 16
PH = {'start': (6, 50, False), 'loop': (N, 100, True), 'end': (8, 60, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/freeze_loop', 'origin': 'target_feet', 'kind': 'status_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_R}
TIPS = ((2, -45, 0.00), (-14, -34, .36), (16, -33, .62), (7, -40, .84))  # crystal tips (px from the feet) and when in the loop each one sparkles
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def ground(st, k=1.0):
    """the cold shadow under the shell, as crystal_shatter's crack begins"""
    if k <= 0: return
    m = np.hypot((_gx - FX) / (20 * k), (_gy - FY) / (12 * k)) < 1; st.shadow.alpha = .30; st.shadow.put(m, hx('#0e091a')); st.shadow.alpha = 1.


def ice(st, keep=None, alpha=.66, rim=NAVY):
    """the shell, glassy, exactly as crystal_shatter paints it before it cracks"""
    a, m, n, P = shell(); mm = m if keep is None else m & keep; paint(st.front, a, mm, alpha=alpha)
    if rim is not None: outline(st.front, st.front.on(), rim)
    return mm


def creep(st, T, stop=None, k=1.0):
    """cold air that creeps out at the foot of the ice and lifts a little"""
    B = Suds(None)
    for i, age, life, r in cyc(T, N, 4, (9, 12), 13, None, stop):
        u = age / life; s = 1 if i % 2 else -1; x = FX + s * (13 + 9 * u + r.uniform(0, 3)); y = FY + r.uniform(-1, 3) - 4 * u
        for j in range(4): B.scr(x + s * (j - 1.5) * 3.2, y + .7 * math.sin(j * 2 + i) + .4 * abs(j - 1.5), (2.9 - .6 * abs(j - 1.5)) * math.sin(math.pi * u) ** .8 * k)
    m = B.mask(isle=10) & ~st.front.on()
    if m.any(): st.dissipate.alpha = .55; B.draw(st.dissipate, m, MIST[1:], 1.0, 8, 1.2); st.dissipate.alpha = 1.


def motes(st, T, stop=None):
    """a few frost motes leave the sides and sink"""
    for i, age, life, r in cyc(T, N, 3, (7, 10), 29, None, stop):
        s = r.choice((-1, 1)); x = FX + s * r.uniform(15, 19) + .8 * math.sin(age * .8 + i); y = FY - r.uniform(14, 26) + age * 1.1; c = ICE[4] if (age + i) % 3 > .9 else ICE[3]
        st.dissipate.px(x, y, c)


def sheen(st, w, mm):
    """a band of light slides slowly over the facets, once over the whole loop (it enters at the top left as the loop begins and leaves at the lower right as it ends, so nothing switches on at once)"""
    X, Y = _gx - FX, _gy - FY; pos = -44 + 64 * w; b = np.abs(X * .75 + Y * .55 - pos); lay = st.front; lit = mm & (lay.a[..., :3].sum(-1) > 330)
    lay.put(lit & (b < 1.0), ICE[5]); lay.put(lit & (b >= 1.0) & (b < 2.0), ICE[4])


def start(st, f):
    """the ice climbs up from the ground"""
    a, m, n, P = shell(); ys = np.where(m)[0]; top, bot = ys.min(), ys.max(); lv = (.24, .48, .70, .88, 1.08, 1.08)[f]; y = bot - (bot - top + 4) * lv + 2.2 * np.sin(_gx * .9 + f * 1.7) + 1.4 * np.sin(_gx * .37 + 1)
    below = _gy >= y
    if f < 4:
        mm = ice(st, below, .66 if f else .8); frontline = m & below & ~shift(below, 0, 2); st.front.put(frontline, ICE[5]); st.front.put(m & below & shift(below, 0, 2) & ~shift(below, 0, 3), ICE[4])
        for i in range(3 + f):                                                         # splinters spring off the freezing front
            g = np.random.default_rng(70 + i * 3 + f); x = FX + g.uniform(-17, 17); yy = bot - (bot - top + 4) * lv + g.uniform(-2, 1)
            if m[int(clamp(yy, 0, H - 1)), int(x)]: chip(st.debris, x + g.uniform(-3, 3), yy - g.uniform(2, 5), g.uniform(1.0, 1.6), i + f)
    elif f == 4: ice(st, None, .82, ICE[5]); glint(st.debris, FX + TIPS[0][0], FY + TIPS[0][1] + 2, 1.0)    # it sets: one white moment
    else: ice(st); glint(st.debris, FX + TIPS[0][0], FY + TIPS[0][1] + 2, .55)
    ground(st, (.45, .62, .78, .92, 1.0, 1.0)[f]); st.pool(FX, FY, (18, 22, 26, 28, 30, 24)[f], (40, 120, 255), (.10, .16, .22, .26, .30, .16)[f])
    if f >= 2: creep(st, f - 6 + N, None, (.5, .75, .9, 1.0)[f - 2])


def loop(st, f):
    T = f % N; w = T / N; mm = ice(st); sheen(st, w, mm); ground(st)
    for x, y, ph in TIPS:
        q = (w - ph) % 1; s = math.sin(math.pi * q / .16) if q < .16 else 0
        if s > .15: glint(st.debris, FX + x, FY + y + 2, s * (1 if ph == 0 else .8))
    creep(st, T); motes(st, T); st.pool(FX, FY, 24, (40, 120, 255), .10 + .03 * math.sin(2 * math.pi * w))


def end(st, f):
    """it gives way: cracks, the pieces slump off, fall and melt"""
    a, m, n, P = shell(); ground(st, 1 - .12 * f); T = N + f * .6
    line = m & ((n != shift(n, 1, 0)) | (n != shift(n, 0, 1))) & ~edge(m, 1, 0) & ~edge(m, 0, 1) & ~edge(m, -1, 0) & ~edge(m, 0, -1)
    if f < 2:
        ice(st); st.front.put(line & (_gy > FY - 40 + 22 * (1 - f)), ICE[0] if f == 0 else ICE[5])
        if f == 1: st.front.put(shift(line, 1, 1) & m & ~line, ICE[2])
    else:
        t = f - 1.5; lay = st.front; small = []
        for i, (x, y) in sorted(enumerate(P), key=lambda q: q[1][1]):
            q = math.hypot(x - SX, y - SY) + .1; out = .9 + .4 * (i % 3); dx = (x - SX) / q * out * t; pm = (n == i) & m
            if not pm.any(): continue
            ys_ = np.where(pm)[0]; top, bot = ys_.min(), ys_.max(); fall = .8 * t * t * (1.25 if y < SY else .8); land = max(0, FY + 2 + (i % 3) - bot); dy = min(fall, land)
            melt = 3.2 * max(0, (fall - land) / max(.8 * 2 * t, 1)) + 1.5 * t; pm = pm & (_gy >= top + melt)    # once down, a piece melts from the top into the ground
            k = int(pm.sum())
            if k >= 18: sm = shift(pm, int(round(dx)), int(round(dy))); paint(lay, a, sm, alpha=.74); tp = edge(sm, 0, -1); lay.put(tp, ICE[5] if melt < 4 else ICE[4]); lay.put(edge(sm & ~tp, 0, -1), ICE[3]) if melt >= 2 else None      # wet, lit top where it melts
            elif k >= 3: small.append((x + dx, bot + dy - 1, i))
        outline(lay, lay.on(), NAVY)
        for x, y, i in small: chip(st.debris, x, y, 1.2, i + f, 1)
        k = clamp((f - 3) / 2) * clamp((8.6 - f) / 2.2)                                # the melt water under it
        if k > 0:
            pm = np.hypot((_gx - FX) / (17 * (.6 + .4 * k)), (_gy - FY - 2) / (5 * (.6 + .4 * k))) < 1 + .08 * wavp(4, _gx / 5, _gy / 3, 32, 32); st.residue.alpha = .5; st.residue.put(pm, AQ[3]); st.residue.alpha = .7; st.residue.put(pm & ~shift(pm, 0, -2), AQ[5]); st.residue.alpha = 1.
        for j in range(10):                                                            # melt water drips off the falling pieces
            g = np.random.default_rng(300 + j); x0, y0 = FX + g.uniform(-18, 18), FY - g.uniform(4, 34); age = t - g.uniform(0, 2.5)
            if 0 < age < 4.5: y = min(FY + 3, y0 + 1.1 * age * age + 1.5 * age); lay.px(x0, y, AQ[6] if age < 2.5 else AQ[4]); lay.px(x0, y - 1, AQ[4]) if age < 2.5 else None
    creep(st, T, N, max(0, 1 - f / 7)); st.pool(FX, FY, 24, (40, 120, 255), .10 * (1 - f / 8))


def draw(anim, d, phase, f):
    st = Stage(); marks(st, impact_center=(SX, SY))
    {'start': start, 'loop': loop, 'end': end}[phase](st, f)
    return st


def meta(anim, d, phase):
    m = attach({'events': [], 'next': {'start': 'loop', 'loop': None, 'end': None}[phase], 'shell_px': [42, 51], 'shell_from': 'crystal_shatter (the same pixels): when a frozen enemy is struck, cut from loop to crystal_shatter crack, thermal_shock heat or electric_shatter crack',
                'note': 'the shell lies in front of the enemy and is partly see-through (the enemy shines through), shadow and light under it'})
    if phase == 'start': m['events'] = [(0, 'freeze'), (4, 'set')]
    if phase == 'end': m['events'] = [(0, 'thaw'), (2, 'pieces_fall'), (7, 'gone')]
    return m


def timeline(anim, d):
    a = 300; L = a + 100 * N
    return {'len': L + 480 + 300, 'hero': None, 'sprites': slime(0, L + 780), 'moments': [50, 150, 250, 350, 700, 1200, L + 60, L + 180, L + 360], 'clips': [{'part': 'start', 'at': 0}, {'part': 'loop', 'at': a, 'until': L}, {'part': 'end', 'at': L}]}
