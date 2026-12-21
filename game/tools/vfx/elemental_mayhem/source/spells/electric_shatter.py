"""electric_shatter - reaction: lightning strikes a frozen enemy (game: MayhemField.shatter(foe, electric=true) -> burst 'IL' radius 38, tag ARC; the game draws arcs to every other foe within 38 px).
It starts from the exact picture of freeze_loop (crystal_shatter's shell). crack: the bolt bites the top of the shell, violet current races down through the ice along its seams, the pieces let go and current leaks out between them. shatter: the shell blows apart in a violet-white star, the pieces fly on crystal_shatter's arcs with current jumping between them, sparks fly, the ground is scorched in a star. sparks: the pieces lie on the scorch, a last arc snaps between two of them now and then, they melt away.
Arcs to other foes: use the bolt pieces of conductive_chain ('jump'), they are the same violet current."""
from dirs import *
from crystal_shatter import shell, paint, shards, where, shard, on_ground, chip, glint, star, ICE, NAVY, CX, CY
from LLL import volt, fork, sparks as streaks, VOLT, MAGV, HAZE, WHT
from WWW import isl, edge, shift, outline
from wet_loop import marks, attach, slime, VIEW_R

ID, NAME, TIER = 'electric_shatter', 'Electric Shatter', 0
MS = [40, 40, 50, 50, 50, 60, 60, 60, 60, 70, 70, 80]
TIME = [sum(MS[:i]) / 50 for i in range(12)]
NE_ = 8
PH = {'crack': (4, [60, 50, 50, 50], False), 'shatter': (12, MS, False), 'sparks': (NE_, 70, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/electric_shatter', 'origin': 'target_feet', 'kind': 'reaction_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_R}
HIT = (CX + 2, CY - 23)                                               # the bolt bites the top of the shell
REACH = 38
UV = (84, 42, 255)
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def seams():
    a, m, n, P = shell(); return m & ((n != shift(n, 1, 0)) | (n != shift(n, 0, 1))) & ~edge(m, 1, 0) & ~edge(m, 0, 1) & ~edge(m, -1, 0) & ~edge(m, 0, -1)


@lru_cache(None)
def veins():
    """paths the current takes down through the ice: from the bite to points low in the shell"""
    a, m, n, P = shell(); ends = ((-14, -4), (13, -6), (-4, 2), (6, -14), (-17, -20), (17, -24))
    return [fork(300 + i, HIT, (FX + x, FY + y), 0, 3 if y > -10 else 2, .22, 1, .45, .6, .14) for i, (x, y) in enumerate(ends)]


def bite(st, f):
    """the head of the bolt on the shell: a white knot with short crooked forks"""
    if f > 1: return
    x, y = HIT; s = (1.0, .6)[f]; T = []
    for i, (a, l) in enumerate(((-2.4, 11), (-1.2, 8), (-.3, 10), (-3.0, 7), (-1.8, 13))): T += fork(40 + i, (x, y), (x + math.cos(a) * l * s, y + math.sin(a) * l * s), f, 1, .25, 0)
    volt(st.flash, T, 1.6 * s, VOLT, halo=(.4, 1.1, 1.8)); st.flash.disc(x, y, 3.2 * s, 2.6 * s, VOLT[2]); st.flash.disc(x, y, 2.0 * s, 1.6 * s, WHT)
    T = fork(9, (x - 3, y - 34), (x, y - 1), f, 2, .18, 0); volt(st.flash, T, (2.2, 1.0)[f], VOLT, cut=(0, .45)[f], halo=(.4, 1.1, 1.8))      # the tail of the bolt that struck


def crack(st, f):
    a, m, n, P = shell(); lay = st.front; line = seams(); reach = (10, 26, 44, 60)[f]; r = np.hypot(_gx - HIT[0], _gy - HIT[1])
    if f < 3: paint(lay, a, m, alpha=.66)
    else:
        for i, (x, y) in enumerate(P): q = math.hypot(x - CX, y - CY) + .1; paint(lay, a, (n == i) & ~line, round((x - CX) / q * 1.4), round((y - CY) / q * 1.2), .74)
        hole = cv2.morphologyEx(lay.on().astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & ~lay.on(); lay.put(hole, HAZE[4])
    outline(lay, lay.on(), NAVY); body = cv2.dilate(m.astype(np.uint8), CROSS).astype(bool)
    lit = line & (r < reach)                                          # the seams carry violet light
    if f >= 1: lay.put(cv2.dilate(lit.astype(np.uint8), CROSS).astype(bool) & m & ~lit, HAZE[3] if f < 3 else HAZE[2]); lay.put(lit, HAZE[5] if f < 3 else HAZE[4])
    for i, T in enumerate(veins()):                                   # the current itself, racing down through the ice, it shivers every picture
        if i >= (1, 2, 4, 5)[f]: continue
        L = [(np.array(P_), k) for P_, k in T]; T2 = fork(300 + i, HIT, T[0][0][-1], f, 3, .22, 1, .45, .6, .14); k = clamp(reach / 40)
        volt(st.impact, T2, (1.2, 1.0, .85, .7)[f], VOLT if i % 3 else MAGV, cut=(0, 0, .15, .35)[f], halo=(.2, .9, 1.5), clip=body & (r < reach + 4))
    bite(st, f)
    if f >= 2:                                                        # current leaks out between the pieces
        g = np.random.default_rng(3); n_ = (5, 8)[f - 2]
        for i in range(n_):
            e = 2 * math.pi * (i + g.uniform(-.25, .25)) / n_ - .3; x, y = CX + math.cos(e) * 12, CY + math.sin(e) * 17
            while m[int(round(y)), int(round(x))]: x += math.cos(e); y += math.sin(e)
            l = g.uniform(5, 9) * (1, 1.7)[f - 2]; w = (1.0, 1.6)[f - 2]; px, py = -math.sin(e) * w, math.cos(e) * w; x -= math.cos(e) * 2; y -= math.sin(e) * 2
            st.flash.poly([(x + px, y + py), (x + math.cos(e) * l, y + math.sin(e) * l), (x - px, y - py)], VOLT[2] if i % 3 else MAGV[2]); st.flash.line([(x, y), (x + math.cos(e) * l * .6, y + math.sin(e) * l * .6)], WHT, 1)
        st.flash.cut(lay.on() & ~lit)
    sh = np.hypot((_gx - FX) / 20, (_gy - FY) / 12) < 1; st.shadow.alpha = .30; st.shadow.put(sh, hx('#0e091a')); st.shadow.alpha = 1.
    st.pool(FX, FY, (20, 26, 32, 38)[f], UV, (.26, .30, .34, .42)[f])


# ------------------------------------------------------------------------------------------------ it bursts
def scorch(st, k, fade=0.):
    """a star burnt into the ground by the current, as the bolts of the collection leave it"""
    if k <= 0: return
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); A = np.arctan2(Y, X); n = wavp(61, A * 9 / 6.283 * 9, r / 9, 9, 32)
    arm = np.abs(((A + .2 + .08 * n) * 9 / (2 * math.pi)) % 1 - .5) * 2 * math.pi / 9 * r; w = 1.4 * np.clip(1 - r / (30 * k), 0, 1) + .2
    m = isl(((arm < w) & (r < 30 * k) & (r > 5)) | (r < 7 * k + 1.5 * n), 6); st.ground.alpha = .40 * (1 - fade); st.ground.put(m, hx('#170d24')); st.ground.alpha = 1.


@lru_cache(None)
def pairs():
    """which flying pieces current jumps between: neighbours by angle"""
    S = [i for i, s in enumerate(shards()) if s['big']]; S.sort(key=lambda i: math.atan2(shards()[i]['c'][1], shards()[i]['c'][0])); return [(S[j], S[(j + 1) % len(S)]) for j in range(len(S))]


def arcs(st, t, f, k=1.0):
    """current snaps between the pieces in the air"""
    L = shards()
    for j, (a, b) in enumerate(pairs()):
        if (j + f) % 3: continue
        xa, ya, za, _ = where(L[a], t); xb, yb, zb, _ = where(L[b], t); A = (FX + xa, FY + K * ya - za - L[a]['size'] * .3); B = (FX + xb, FY + K * yb - zb - L[b]['size'] * .3)
        if math.dist(A, B) > 38 or math.dist(A, B) < 6: continue
        T = fork(700 + j * 7 + f, A, B, f, 2, .22, 1, .3); volt(st.impact, T, 1.1 * k, VOLT if j % 2 else MAGV, halo=(.2, .8, 1.4))


def shatter(st, f):
    t = TIME[f]; a, m, n, P = shell(); scorch(st, min(1, .45 + f * .2))
    if f == 0:                                                        # the shell jumps apart around a violet-white heart
        star(st.impact, 14, 42, 14, 4, VOLT[1], .1); star(st.impact, 14, 42, 14, 4, HAZE[4], .1, 0, .9); st.impact.put(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool), WHT)
        for i, (x, y) in enumerate(P): q = math.hypot(x - CX, y - CY) + .1; k = 5.5 + (i % 3) * 1.6; e = cv2.erode((n == i).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool); paint(st.debris, a, e, round((x - CX) / q * k), round((y - CY) / q * k))
        outline(st.debris, st.debris.on(), NAVY)
    if f in (1, 2):
        q = ((16, 46, 0.), (22, 48, .46))[f - 1]
        for i, c in enumerate((VOLT[0], VOLT[2], WHT)): star(st.impact, q[0], q[1], 16, 9, c, .3, q[2], (0, .9, 1.9)[i])
    if f == 1:                                                        # crooked forks shoot out of the heart
        T = []
        for i in range(6): e = i * 1.047 + .5; l = (30, 18, 26, 15, 28, 20)[i]; T += fork(80 + i, (CX, CY), (CX + math.cos(e) * l, CY + math.sin(e) * l * .85), 1, 2, .2, 1)
        volt(st.flash, T, 1.8, VOLT, side=MAGV, halo=(.4, 1.1, 1.8))
    if f:
        S = sorted(((where(s, t), s) for s in shards() if not (s['lost'] and t > s['T1'] + s['T2'] * .8)), key=lambda q: q[0][1])
        for (x, y, z, w), s in S: on_ground(st, s, x, y, z)
        for (x, y, z, w), s in S: shard(st.back if y < 0 else st.debris, s, FX + x, FY + K * y - z, w, ground=FY + K * y if s['up'] else None)
        if f < 9: arcs(st, t, f, (1, 1, 1, .9, .9, .8, .7, .6, .5)[f])
    if f: streaks(st.debris, 21, 14, CX, CY + 6, t * 1.1, .6)
    r = np.random.default_rng(77)                                     # ice dust with violet sparks among it
    for i in range(22):
        e = r.uniform(0, 6.28); v = r.uniform(5, 12); life = r.uniform(5, 10); ph = r.uniform(0, 6.28); q = v * (1 - .80 ** t) / .22; x = CX + math.cos(e) * q; y = CY + math.sin(e) * q * .8 + .10 * t * t - 2
        if f and t < life and y < FY + 22 and abs(x - CX) < 49:
            if i % 3: chip(st.debris, x, y, r.uniform(1.0, 1.8) * (1 - .5 * t / life), ph + t * .9)
            elif (f + i) % 2: st.debris.px(x, y, (WHT, VOLT[2], VOLT[1])[min(2, int(3 * t / life))], 1 + (t < 3))
    w = (1, 1, .85, .7, .55, .42, .32, .24, .18, .13, .09, .06)[f]; st.pool(FX, FY, 34 + 14 * w, UV, .55 * w); st.pool(CX, CY, 16 + 8 * w, (190, 150, 255), .30 * w)


def lying(st, f, size=1.0):
    """the pieces lie on the scorch; now and then a last arc snaps between two of them"""
    S = sorted(((where(s, 99), s) for s in shards() if not s['lost']), key=lambda q: q[0][1])
    for (x, y, z, t), s in S:
        if s['size'] * size > 2: on_ground(st, dict(s, size=s['size'] * size), x, y, 0)
    for (x, y, z, t), s in S: shard(st.back if y < 0 else st.debris, s, FX + x, FY + K * y - z * size, t, s['size'] * size, FY + K * y if s['up'] else None)


def end(st, f):
    k = (f + 1) / NE_; scorch(st, 1, k ** 1.3); lying(st, f, max(0, 1 - k ** 1.4 * 1.05))
    L = shards()
    if f in (0, 2, 5):                                                # a last arc snaps between two lying pieces
        j = (0, 3, 5)[(0, 2, 5).index(f)]; a, b = pairs()[j % len(pairs())]; xa, ya, za, _ = where(L[a], 99); xb, yb, zb, _ = where(L[b], 99)
        A = (FX + xa, FY + K * ya - za * .6); B = (FX + xb, FY + K * yb - zb * .6)
        if math.dist(A, B) < 40: volt(st.impact, fork(900 + f, A, B, f, 2, .25, 0), (1.0, .8, .6)[(0, 2, 5).index(f)], VOLT, halo=(.2, .8, 1.3))
    st.pool(FX, FY, 30, UV, .12 * (1 - k))


def draw(anim, d, phase, f):
    st = Stage(); marks(st, impact_center=(CX, CY))
    {'crack': crack, 'shatter': shatter, 'sparks': end}[phase](st, f)
    return st


def meta(anim, d, phase):
    if phase == 'crack': return attach({'events': [(0, 'bolt_hits_ice'), (2, 'current_leaks')], 'next': 'shatter', 'starts_from': 'freeze_loop (the same shell pixels): cut from any loop frame to crack 0', 'ground_footprint': {'shape': 'ellipse', 'radius_px': 20}})
    if phase == 'shatter': return attach({'events': [(0, 'impact', {'shake': 'strong', 'hit_stop_ms': 60}), (0, 'damage_pulse', {'radius_px': REACH}), (0, 'arc_to_foes', {'radius_px': REACH, 'use': 'conductive_chain/jump'}), (5, 'shards_land')], 'next': 'sparks', 'ground_footprint': {'shape': 'ellipse', 'radius_px': 36},
                                          'note': 'pieces of the far half lie in back, the near half in debris; arcs to other foes within 38 px are not in these pictures (the game draws them; use conductive_chain jump pieces)'})
    return attach({'events': [(NE_ - 1, 'ground_clear')], 'next': None})


def timeline(anim, d):
    a = 200; b = a + 210; c = b + sum(MS)
    return {'len': c + 70 * NE_ + 250, 'hero': None, 'sprites': slime(0, c + 70 * NE_ + 250), 'moments': [a + 10, a + 70, a + 120, a + 170, b + 20, b + 60, b + 130, b + 260, b + 450, c + 100, c + 400], 'clips': [{'part': 'crack', 'at': a}, {'part': 'shatter', 'at': b}, {'part': 'sparks', 'at': c}]}
