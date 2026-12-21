"""FFF - Inferno on the sword. The blade catches fire, carries a small living flame, and every swing tears a white-hot crescent through the air with flame hair streaming off its back; the third one ends in an explosion (its own part).
Only fire is painted: no sword, no Kiana. Where the steel is in every frame of her sprites was measured by eye (BLADE) and is handed on as the anchors sword_grip and sword_tip."""
from fire8 import *
from flame import licks, comet, ringfire, wav

ID, NAME, TIER = 'FFF', 'Inferno', 3

# ------------------------------------------------------------------------------------------------ the real blade: (grip, tip) in pixels of the 68 x 68 sprite, feet at (34, 56), measured frame by frame on source/kiana/<animation>/<direction>/
CLIP = {'N': ('north', 0), 'NW': ('north', 0), 'NE': ('north', 1), 'S': ('south', 0), 'SE': ('south', 0), 'SW': ('south', 1), 'E': ('east', 0), 'W': ('west', 0)}      # which sword arm a direction shows (lib/poses.py); 1 = turned over, the blade is at 68 - x (checked on the frames)
BLADE = {
    'attack': {'north': [((51, 27), (60, 9)), ((51, 27), (60, 9)), ((22, 38), (11, 33)), ((22, 38), (11, 35)), ((23, 41), (14, 43)), ((24, 41), (20, 49))],      # north 3 shows the steel twice: the lower one is in her hand
               'east': [((36, 34), (30, 40)), ((27, 29), (11, 26)), ((55, 31), (65, 13)), ((55, 30), (63, 11)), ((49, 33), (52, 17)), ((47, 40), (64, 38))],           # east 0: the blade is hidden behind her
               'south': [((17, 25), (12, 15)), ((16, 23), (11, 12)), ((44, 36), (53, 43)), ((46, 38), (54, 34)), ((43, 39), (46, 50)), ((42, 40), (46, 50))],
               'west': [((43, 17), (57, 12)), ((43, 17), (58, 11)), ((15, 25), (15, 8)), ((13, 31), (1, 21)), ((22, 34), (2, 33)), ((26, 37), (10, 38))]},
    'spin': {'north': [((50, 32), (64, 21)), ((48, 28), (54, 11)), ((38, 32), (8, 28)), ((20, 34), (2, 32)), ((44, 36), (65, 31)), ((49, 28), (51, 13)), ((18, 33), (3, 25)), ((24, 41), (19, 49))],
             'east': [((36, 36), (52, 34)), ((48, 34), (64, 27)), ((24, 29), (3, 27)), ((38, 31), (22, 31)), ((24, 34), (1, 35)), ((42, 35), (57, 34)), ((44, 37), (63, 33)), ((43, 39), (62, 34))],
             'south': [((52, 32), (52, 36)), ((54, 26), (56, 32)), ((46, 31), (46, 14)), ((19, 30), (11, 30)), ((22, 27), (20, 34)), ((54, 27), (57, 32)), ((51, 32), (58, 33)), ((42, 40), (46, 49))],      # south 0, 1, 4, 5: the steel points at the viewer, only the fist is seen
             'west': [((45, 27), (52, 8)), ((24, 26), (4, 18)), ((20, 35), (0, 35)), ((46, 36), (67, 39)), ((46, 28), (58, 23)), ((23, 20), (8, 11)), ((24, 28), (9, 18)), ((25, 39), (10, 49))]},
    'imbue_sword': {'north': [((23, 40), (18, 47)), ((22, 40), (17, 46)), ((22, 40), (17, 46)), ((22, 40), (17, 45)), ((22, 40), (17, 46)), ((22, 40), (22, 46)), ((22, 40), (25, 45)), ((23, 41), (29, 44))],
                    'east': [((40, 40), (44, 48)), ((41, 36), (47, 42)), ((43, 33), (49, 15)), ((43, 32), (49, 16)), ((44, 34), (51, 18)), ((44, 34), (52, 20)), ((42, 38), (56, 31)), ((42, 41), (57, 41))],      # east 0, 1: not drawn in the sprite
                    'south': [((41, 39), (50, 46)), ((44, 35), (34, 36)), ((46, 37), (30, 27)), ((46, 37), (30, 25)), ((45, 37), (28, 26)), ((44, 36), (29, 28)), ((44, 34), (34, 36)), ((42, 39), (50, 46))],
                    'west': [((24, 39), (19, 46)), ((20, 37), (27, 24)), ((18, 32), (38, 20)), ((18, 30), (40, 18)), ((18, 30), (40, 18)), ((19, 31), (40, 18)), ((20, 35), (38, 20)), ((24, 40), (19, 47))]},      # west 1..6: the steel runs up behind her head
    'idle': {'north': [((24, 41), (19, 49))], 'east': [((39, 41), (43, 49))], 'south': [((42, 40), (46, 49))], 'west': [((27, 41), (23, 49))]}}                    # idle east / west: her sprite shows no sword at all; the fire sits at her hand, along the line where the blade hangs
OWN = {('idle', 'N'): [((24, 41), (24, 49))], ('idle', 'S'): [((42, 41), (44, 50))]}                        # the straight standing pictures: north only the point looks out under the cape
BEHIND = {('attack', 'west', 0), ('attack', 'west', 1), ('attack', 'east', 0), ('spin', 'west', 0), ('spin', 'west', 4)} | {('imbue_sword', 'west', i) for i in range(1, 7)}      # frames in which the blade is behind her
FACE = {'S': (35, 21, 8, 8), 'SE': (37, 22, 8, 8), 'SW': (31, 22, 8, 8), 'E': (41, 20, 6, 7), 'W': (27, 20, 5, 7), 'NE': (42, 20, 4, 6), 'NW': (26, 20, 4, 6)}      # never burn over her face

# ------------------------------------------------------------------------------------------------ the swings, in the game's own time (kiana.gd: startup / active / recovery in 1/60 s = 5 4 12, 5 4 14, 9 5 22, spin 4 10 24)
T1 = [29, 29, 25, 17, 17, 16, 17, 25, 29, 29, 29, 30, 28, 30]                                              # 350 ms, hits from 83 to 150 ms (frames 3..6)
T2 = [42, 41, 17, 17, 16, 17, 25, 29, 29, 29, 30, 29, 30, 32]                                              # 383 ms, hits from 83 to 150 ms (frames 2..5)
T3 = [50, 50, 50, 17, 16, 17, 17, 16, 34, 33, 33, 34, 33, 33, 34, 33, 50, 50]                              # 600 ms, hits from 150 to 233 ms (frames 3..7)
TS = [33, 34, 16, 17, 17, 16, 17, 17, 16, 17, 17, 16, 42, 42, 41, 42, 42, 41, 34, 33, 42, 41]              # 633 ms, hits from 67 to 233 ms (frames 2..11)
TI = [31, 31, 31, 32] * 4                                                                                 # 500 ms = her eight imbue_sword frames at 16 per second
SPRITE = {'infuse': ('imbue_sword', [i // 2 for i in range(16)]), 'slash_1': ('attack', [0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 5, 5]), 'slash_2': ('attack', [5, 4, 3, 2, 2, 1, 1, 1, 1, 0, 0, 0, 5, 5]),
          'slash_3': ('attack', [0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5]), 'spin': ('spin', [0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7])}
HIT = {'slash_1': (3, 7), 'slash_2': (2, 6), 'slash_3': (3, 8), 'spin': (2, 12)}                            # first frame of the hit, first frame after it
BOOM, NB = 6, 16                                                                                           # the finisher starts with frame 6 of slash_3 (200 ms): the blade comes down in front of her
NA = 12
ANIMS = {'sword': {'dirs': tuple(DIRS), 'kind': 'weapon_infusion', 'origin': 'caster_feet', 'body': 'idle', 'phases': {
    'infuse': (16, TI, False), 'aura': (NA, 50, True), 'slash_1': (14, T1, False), 'slash_2': (14, T2, False), 'slash_3': (18, T3, False), 'finisher': (NB, 50, False),
    'spin_charge': (NA, 50, True), 'spin': (22, TS, False), 'expire': (10, 50, False)}}}
IMPACT = 50                                                                                               # px from her feet to the foe she hits: the game sets the blast on the foe, this is only the usual distance (preview)

# arcs of the crescents in degrees (0 = right, 90 = toward the viewer, 180 = left, 270 = away): first -> last, first slash. Centred on the true direction, beginning where the blade is drawn back
ARC1 = {'N': (8, -172), 'NE': (-168, 26), 'E': (122, -80), 'SE': (184, -30), 'S': (208, 8), 'SW': (-4, 210), 'W': (306, 98), 'NW': (-12, -206)}
ARC2 = {'N': (-198, -8), 'NE': (24, -120), 'E': (-98, 82), 'SE': (-40, 135), 'S': (-20, 172), 'SW': (220, 45), 'W': (80, 264), 'NW': (-204, -60)}
ARC3 = {'N': (22, -188), 'NE': (-184, 40), 'E': (138, -95), 'SE': (200, -44), 'S': (222, -8), 'SW': (-20, 224), 'W': (322, 84), 'NW': (4, -220)}
LIFT = {'north': (13, -2), 'east': (9, 5), 'south': (12, 0), 'west': (10, -1)}                             # the plane of the swing is tilted: high where the blade is drawn back, low (or not) where it ends


def steel(anim, dn, i):
    """grip and tip of the blade on the canvas, sprite frame i of one animation in direction dn"""
    c, over = CLIP[dn]; own = OWN.get((anim, dn)); q = own or BLADE[anim][c]; g, t = q[min(i, len(q) - 1)]
    if over: g, t = (68 - g[0], g[1]), (68 - t[0], t[1])
    return (FX + g[0] - 34 + .5, FY + g[1] - 56 + .5), (FX + t[0] - 34 + .5, FY + t[1] - 56 + .5)


def hidden(anim, dn, i): return (anim, CLIP[dn][0], i) in BEHIND


def hero_at(d, phase, f): a, q = SPRITE.get(phase, ('idle', [0] * 99)); return a, q[f]


def mark(st, g, t): st.mark('caster_feet', FX, FY); st.mark('sword_grip', *g); st.mark('sword_tip', *t)


# ------------------------------------------------------------------------------------------------ fire on the blade
def faceless(G, body, k=1.35):
    """takes the fire away from her face"""
    if body not in FACE: return G
    x, y, rx, ry = FACE[body]; return np.clip(G - 2.2 * np.clip(k - np.hypot((_gx - FX - x + 34) / rx, (_gy - FY - y + 56) / ry), 0, 1), 0, 2)


def bladefire(T, N, g, t, k, body, seed=7, rel=None, stop=None, n=7, lo=0.0, hi=1.0, wind=(0., 0.), hug=True):
    """small flames that are born on the steel, climb, curl and tear off. k = size (.45 carried .. 1.5 full of fire). lo..hi = the burning piece of the blade. wind = screen direction the flames are blown to"""
    G = np.zeros((H, W), np.float32)
    if k <= .05 or hi <= lo: return G
    bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by) + 1e-6; side = -1 if (g[0] + t[0]) / 2 < FX else 1; L = []; sz = (5 + 13 * k) * (.55 + .45 * min(1, Lb / 18))
    for i, age, life, r in cyc(T, N, n, (6.5, 9.0), seed, rel, stop):
        q = age / life
        if q > .84: continue                                             # gone before it is only a dot
        s = lo + (hi - lo) * ((i * .618 + r.uniform(0, .12)) % 1) ** .8; x, y = g[0] + bx * s, g[1] + by * s; e = min(1, q * 2.6) ** .7; a = math.atan2(-1 + 1.3 * wind[1], .34 * side + 1.5 * wind[0] + r.uniform(-.16, .16)); ln = sz * (.75 + .5 * s) * r.uniform(.8, 1.15) * e * (1 - .45 * min(1, math.hypot(*wind))); L.append((x, y + 1, a, ln, max(3.4, ln * (.24 + .07 * k)), (.5 if i % 2 else -.5), r.uniform(0, 6.3), (1.45 + .35 * k) * (1 - .40 * q ** 2), clamp((q - .42) * 1.5), .10))
    G = licks8(T, N, L, seed, .28, .20, .55)
    if hug:                                                            # a thin sheet that clings to the steel
        m = int(Lb * (hi - lo) * 2) + 3; s = np.linspace(lo, hi, m, dtype=np.float32)[:, None]; c = np.linspace(-1, 1, 11, dtype=np.float32)[None]; w = (.7 + 1.35 * k) * np.sin(np.pi * np.clip(.16 + .80 * (s - lo) / max(.05, hi - lo), 0, 1)) ** .8; nz = wavp(seed + 3, c * .7, s * Lb / 7 - T / N * 4, 32, 4); G = np.maximum(G, splat(g[0] + bx * s - by / Lb * c * w, g[1] + by * s + bx / Lb * c * w - .6, np.clip((.75 + .62 * k) * (1 - .6 * c ** 2) + .24 * nz, 0, 2)))
    return np.clip(faceless(G, body), 0, 2)


def fine(lay, G): steps(lay, G, (.26, .46, .68, .94, 1.22), (FIRE[2], FIRE[4], FIRE[5], FIRE[6], FIRE[8]), soft=.28, speck=4, hole=5)      # small fire: a thin red edge and sharp tips


def onblade(st, G, back): fine(st.cast_back if back else st.cast, G)


def glint(st, T, N, g, t, n, seed, k=1.0, rel=None, stop=None):
    """embers that leave the blade and rise"""
    P = []
    for i, age, life, r in cyc(T, N, n, (8, 12), seed, rel, stop):
        s = r.uniform(.2, 1); vz, vx, ph = r.uniform(1.4, 2.8), r.uniform(-.5, .5), r.uniform(0, 6.3); D = (1 - .93 ** age) / .07
        if .8 < age < .85 * life: P.append((lerp(g[0], t[0], s) + vx * D + 1.6 * math.sin(ph + age * .6), lerp(g[1], t[1], s) - vz * D * k - 3, vx, -vz * .93 ** age, age / life, 2))
    embers(st.debris, P)


def glowing(st, g, t, k, r=26): x = (g[0] + t[0]) / 2; st.pool(lerp(FX, x, .55), FY + 1, r, (255, 112, 34), k)


# ------------------------------------------------------------------------------------------------ the crescent
def crescent(T, C, R, w, arc, lift, head, tail, hair, L, hot=1.98, cool=0.0, age=0.0, seed=5, sq=.68, out=.36, rise=.10, band=True, span=1.0, root=.72):
    """fire cut into the air by the blade, on a tilted plane round her chest: white-hot near the blade, cooling toward the tail; flame hair streams off the outer back edge and burns on where the steel has been.
    head, tail 0..1 = how far the blade has come, how far it has gone out. root = the swing opens like a spiral: it begins this close, at the steel. -> far half, near half"""
    a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; Ln = abs(a1 - a0) * R; z = lambda u: lerp(lift[0], lift[1], u); open_ = lambda u: root + (1 - root) * np.sin(np.clip(u / .34, 0, 1) * np.pi / 2); Z = np.zeros((H, W), np.float32); far, near = Z, Z
    if band and head - tail > .04:
        u = np.linspace(tail, head, max(12, int(Ln * (head - tail) * 2)), dtype=np.float32)[None]; t = (u - tail) / (head - tail); W_ = w * np.sin(np.minimum(t / .66, 1) * np.pi / 2) ** 1.2 * np.clip((1 - t) / .20, 0, 1) ** .5 * span; v = np.linspace(-1, .30, int(w * 2.8) + 4, dtype=np.float32)[:, None]; Ru = R * open_(u); A = a0 + (a1 - a0) * u; nb = wav(seed + 2, v * 1.2 + 4, u * Ln / 20 + T * .5)
        h = np.where(W_ > .6, np.clip(hot - cool - .98 * np.clip(1 - t, 0, 1) ** 1.25 - .85 * np.clip(-v, 0, 1) ** 2.4 + .22 * nb * (.35 + 1 - t), 0, 2), 0); X, Y = C[0] + np.cos(A) * (Ru + v * W_), C[1] + np.sin(A) * (Ru + v * W_) * sq - z(u); nr = np.sin(A) >= 0; far, near = splat(X, Y, h, ~nr), splat(X, Y, h, nr)
    r = np.random.default_rng(seed); F_, N_ = [], []
    for i in range(hair):
        k = (i + .5 + r.uniform(-.32, .32)) / hair; l, ww, ph = r.uniform(.55, 1.35), r.uniform(.8, 1.2), r.uniform(0, 6.3)
        if k > head - .02: continue
        a = a0 + (a1 - a0) * k; lose = clamp((tail - k) * 1.5 + .16 * r.uniform(.4, 1.4)) if tail > k else 0; fresh = clamp((head - k) / .14); e = min(1, k / .16) ** .6 * (.72 + .46 * math.sin(math.pi * min(1, k * 1.08))) * fresh; c, s = math.cos(a), math.sin(a); bx, by = s * sg, -c * sg * sq; o = out + .05 * age; q = math.atan2(by * (1 - o) + s * sq * o - rise * (1 + .5 * age), bx * (1 - o) + c * o); dr = 1.5 * age
        Rk = R * float(open_(k)); it = (C[0] + c * (Rk - w * .12 + dr), C[1] + s * (Rk - w * .12 + dr) * sq - z(k) - .45 * age * (1 + .1 * age), q, L * l * e * (1 + .05 * age) * (1 - .35 * lose), min(w * .85, L * .34) * ww * (.55 + .45 * e) * (1 - .30 * lose), (-.45 if sg > 0 else .45) * o * 1.6, T * 1.15 + ph, (hot - cool) * (.56 + .34 * k), min(.93, lose), .075)
        (N_ if s >= 0 else F_).append(it)
    return (np.maximum(far, licks(F_, T, seed, .30, .14, .5)) if F_ else far), (np.maximum(near, licks(N_, T, seed + 4, .30, .14, .5)) if N_ else near)


def halves(st, *sheets, speck=9, d=None):
    """sheets = (far, near, colours or None), the lowest first. All are painted together (one rim, no seam), then every pixel goes to the layer behind or in front of her.
    d: beside her body a swing toward the viewer stays whole in front and a swing away stays whole behind, so nothing that is drawn in between (the explosion) can cut it"""
    tmp = Lay(); F_, N_ = (np.maximum.reduce([q[i] for q in sheets]) for i in (0, 1))
    if max(F_.max(), N_.max()) < .1: return
    for far, near, cols in sheets:
        if max(far.max(), near.max()) > .1: burn(tmp, cv2.morphologyEx(np.maximum(far, near), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cols, speck=speck)
    on = tmp.on(); fr = cv2.blur(N_, (5, 5)) >= cv2.blur(F_, (5, 5))
    if d is not None and (d.near or d.away): fr = np.where(np.abs(_gx - FX) > 20, d.near, fr)
    for lay, m in ((st.back, on & ~fr), (st.front, on & fr)):
        if m.any(): lay.a[m] = tmp.a[m]


def chest(d, lead=3): return FX + d.dx * lead, FY - 23 + d.dy * lead * .7


def flying(d, arc, R, t, n, seed, big=False, sq=.68, lift=8):
    """sparks the swing throws off: they leave the arc along its direction and fall"""
    r = np.random.default_rng(seed); C = chest(d); P = []; sg = 1 if arc[1] > arc[0] else -1
    for i in range(n):
        k = r.uniform(.25, 1); born = k * 3; a = math.radians(lerp(arc[0], arc[1], k)); v, vz, life = r.uniform(3.0, 7.0) * (1.25 if big else 1), r.uniform(.5, 4.0), r.uniform(5, 9) * (1.3 if big else 1); q = t - born
        if not 1.6 < q < life * .9: continue                              # first seen when it has left the white band
        D = (1 - .86 ** q) / .14; vx, vy = math.cos(a) * .6 - math.sin(a) * sg * .8, (math.sin(a) * .6 + math.cos(a) * sg * .8) * sq; x, y = C[0] + math.cos(a) * R + vx * v * D, C[1] + math.sin(a) * R * sq + vy * v * D - lift * (1 - k) - vz * q + .33 * q * q; P.append((x, y, vx * v * .86 ** q, vy * v * .86 ** q - vz + .66 * q, q / life, 2))
    return P


# ------------------------------------------------------------------------------------------------ parts
def sliced(d, phase, f):
    """slash_1, slash_2, slash_3"""
    st = Stage(); anim, spr = SPRITE[phase]; i = spr[f]; g, t = steel(anim, d.body, i); mark(st, g, t); ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; big = phase == 'slash_3'; T = sum(ms[:f]) / 50; now = sum(ms[:f]) + ms[f] / 2; on, off = sum(ms[:h0]), sum(ms[:h1])
    arc = {'slash_1': ARC1, 'slash_2': ARC2, 'slash_3': ARC3}[phase][d.name]; lift = LIFT[CLIP[d.body][0]]; lift = lift if phase != 'slash_2' else lift[::-1]; C = chest(d, 5 if big else 3); R, w, L, hair = (44, 16, 33, 15) if big else (35, 11, 23, 11)
    k = (.55 + .75 * clamp((f + 1) / h0)) * (1.15 if big else 1) if f < h1 else max(.45, (1.3 if big else 1.1) - .9 * clamp((now - off) / (sum(ms) - off - 60)))      # the fire on the steel: swells before the blow, sinks to the size of the aura
    if f >= h0:
        n = h1 - h0; j = f - h0; head = ((.36, .66, .88, 1.0) if n == 4 else (.28, .54, .76, .92, 1.0))[j] if f < h1 else 1.0; age = max(0, now - off) / (34 if not big else 42); tail = clamp(.155 * age) if not big else clamp(.135 * age)
        cool = .07 * age ** 1.35 if not big else .055 * age ** 1.35; far, near = crescent(T, C, R + .5 * age, w * max(.12, 1 - .13 * age), arc, lift, head, min(tail, 1), hair, L, cool=cool, age=age, seed={'slash_1': 5, 'slash_2': 17, 'slash_3': 29}[phase], band=tail < .93); S_ = [(far, near, None)]
        if big:                                                        # a second, darker sheet inside makes the heavy blow thick
            a, b = crescent(T + 3, C, R * .66 + age, w * .55, (lerp(*arc, .10), lerp(*arc, .92)), lift, head, min(1, tail * 1.15), 8, L * .55, hot=1.62, cool=cool * 1.2, age=age, seed=41, band=tail < .8); S_.insert(0, (a, b, DEEP))
        halves(st, *S_, d=d); a = math.radians(lerp(*arc, .62 if f >= h1 else head)); z = (1 if f < h1 else max(0, 1 - .16 * age)); st.pool(FX + math.cos(a) * R * .55, FY + math.sin(a) * R * .40, (36 if not big else 50) * (.6 + .4 * z), (255, 104, 30), (.15 if not big else .19) * z); embers(st.debris, flying(d, arc, R, (now - on) / 34, 8 if not big else 16, 3 + h1 + int(big), big))
    mv = (0, 0)
    if f > 0 and spr[f - 1] != i: p_ = steel(anim, d.body, spr[f - 1])[1]; q = math.hypot(p_[0] - t[0], p_[1] - t[1]) + 1e-6; mv = ((p_[0] - t[0]) / q * .55, (p_[1] - t[1]) / q * .55)      # blown back by the swing
    onblade(st, bladefire(T, NA, g, t, k * (.8 if h0 + 1 <= f < h1 else 1), d.body, 7, wind=mv), hidden(anim, d.body, i)); glowing(st, g, t, .10 * min(1, k), 22); return st


def spun(d, f):
    """the charged spin: the crescent runs once round her and closes into a ring, while it fades the blade drags a second, smaller flame behind it"""
    st = Stage(); anim, spr = SPRITE['spin']; i = spr[f]; g, t = steel(anim, d.body, i); mark(st, g, t); now = sum(TS[:f]) + TS[f] / 2; T = sum(TS[:f]) / 50; C = (FX, FY - 20); A = SPINS[CLIP[d.body][0]] if not CLIP[d.body][1] else tuple(180 - a for a in SPINS[CLIP[d.body][0]])
    way = lambda ms: float(np.interp(ms, (67, 108, 167, 250, 317, 400, 483, 560), A)); sg = 1 if A[3] > A[0] else -1; a0, a1 = A[0] - 6 * sg, A[3]; head = clamp((way(now) - a0) / (a1 - a0)) if now > 67 else 0; age = max(0, now - 250) / 44; tail = clamp(.15 * age) if now > 250 else 0; R = 38 + 1.2 * min(6, age)
    if now > 67:
        far, near = crescent(T, C, R, 13 * max(.15, 1 - .13 * age), (a0, a1), (4, 0), head, min(1, tail), 19, 27, cool=.065 * age ** 1.35, age=age, seed=51, sq=.64, band=tail < .9, span=1); halves(st, (far, near, None)); z = clamp(head * 1.6) * max(0, 1 - .15 * age); st.pool(FX, FY, 36 + 26 * z, (255, 108, 32), .25 * z); embers(st.debris, flying(d, (a0, a1), R, (now - 67) / 40, 18, 12, True, .64, 2))
    if 250 < now < 560:                                                  # the second turn: short, close to the steel, cooler
        b = way(now); s = min(95, (b - A[3]) * sg); k = clamp((560 - now) / 170); far, near = crescent(T, C, 31, 7 * (.4 + .6 * k), (b - s * sg, b), (2, 0), 1.0, 0, 5, 15 * (.5 + .5 * k), hot=1.75, cool=.9 * (1 - k), age=.6, seed=77, sq=.60)
        if s > 12: halves(st, (far, near, DEEP))
    k = .75 + .55 * clamp((f + 1) / 3) if now < 250 else lerp(1.25, .45, clamp((now - 250) / 330)); onblade(st, bladefire(T, NA, g, t, k, d.body, 7), hidden(anim, d.body, i)); return st


SPINS = {'north': (-20, -46, -171, -385, -420, -440, -527, -560), 'east': (12, -9, -171, -352, -372, -400, -440, -470), 'south': (52, 14, -55, -255, -300, -340, -358, -380), 'west': (-53, -154, -185, -418, -440, -500, -512, -530)}      # where the head of the fire stands after 67, 108, 167, 250, 317, 400, 483, 560 ms: up to 167 ms exactly at the blade, then it closes the ring


def aura(d, f, phase='aura'):
    st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); k = .42; onblade(st, bladefire(f, NA, g, t, k, d.body, 7, n=6), False); glint(st, f, NA, g, t, 2, 19); glowing(st, g, t, .13 + .015 * math.sin(2 * math.pi * f / NA), 22); return st


def charge(d, f):
    """the blade drinks fire: sparks and small flames run in from all sides and wind round the steel"""
    st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); w = f / NA; mx, my = lerp(g[0], t[0], .6), lerp(g[1], t[1], .6); L, L_ = [], []
    for i, age, life, r in cyc(f, NA, 9, (7, 9), 31):
        q = age / life; a = i * 2.399 + r.uniform(-.2, .2) + 1.5 * q; ro = (1 - q) ** 1.25 * r.uniform(20, 30); x, y = mx + math.cos(a) * ro, my + math.sin(a) * ro * .72; e = math.sin(math.pi * min(1, q * 1.1 + .06)) ** .7; b = math.atan2(math.sin(a) * .72 - .5 * math.cos(a), math.cos(a) + .5 * math.sin(a)); ln = (9 + 8 * q) * e
        if ro > 3: (L if math.sin(a) > -.25 else L_).append((x, y, b, ln, 2.4 + ln * .17, -.7, r.uniform(0, 6.3), 1.15 + .55 * q, 0, .05))
    G = faceless(licks8(f, NA, L, 9, .25, .25, .9), d.body); fine(st.cast_back, licks8(f, NA, L_, 10, .25, .25, .9))      # what comes from beyond her passes behind her
    fine(st.cast, np.maximum(np.clip(G, 0, 2), bladefire(f, NA, g, t, 1.10, d.body, 7, n=10))); glint(st, f, NA, g, t, 4, 23, 1.3); glowing(st, g, t, .15 + .03 * math.sin(4 * math.pi * w), 30); return st


def infuse(d, f):
    """a spark at the grip runs up the steel, the whole blade flares, then the fire calms down to the carried flame"""
    st = Stage(); i = SPRITE['infuse'][1][f]; low = CLIP[d.body][0] in ('south', 'west') and 1 <= i <= 6; g, t = steel('imbue_sword', d.body, i); mark(st, g, t); hi = clamp((f - 1) / 5) ** .8; k = float(np.interp(f, (0, 2, 6, 8, 11, 15), (.5, .8, 1.45, 1.4, .9, .46))) * (.72 if low else 1); T = f * 31.25 / 50; bk = hidden('imbue_sword', d.body, i)
    top = 1.7 * np.clip((min(g[1], t[1]) - 4 - _gy) / 7, 0, 1) if low else 0      # the blade lies across her or behind her head here: the flames stay low
    if f >= 1: onblade(st, bladefire(T + 12, NA, g, t, k, d.body, 7, n=10, hi=max(.15, hi)) - top, bk)
    if 1 <= f <= 7: x, y = lerp(g[0], t[0], hi), lerp(g[1], t[1], hi); fine(st.cast_back if bk else st.cast, faceless(licks8(T, NA, [(x, y + 2, -math.pi / 2 + a, l * (.6 if low else 1), l * (.28 if low else .34), b, p, 2.1, 0, .08) for a, l, b, p in ((-.8, 9, .5, 0), (0, 14, 0, 2), (.8, 9, -.5, 4))], 3), d.body, 1.7) - top)      # the white point that runs along the edge
    r = np.random.default_rng(6); P = []
    for j in range(14):                                                  # first they run in, then they fly off
        a, o, b = r.uniform(0, 6.28), r.uniform(16, 30), r.uniform(0, 3); q = (f - b) / 5
        if j < 7 and 0 <= q < 1: s = (1 - q) ** 1.3; P.append((g[0] + math.cos(a + q) * o * s, g[1] + math.sin(a + q) * o * s * .8, -math.cos(a + q) * 3, -math.sin(a + q) * 2.4, .2, 2))
        q = f - 6 - b * .8; v = r.uniform(2, 4)
        if j >= 7 and .5 < q < 8: D = (1 - .85 ** q) / .15; s = r.uniform(.2, 1); P.append((lerp(g[0], t[0], s) + math.cos(a) * v * D, lerp(g[1], t[1], s) - abs(math.sin(a)) * v * D * .6 - .9 * q, math.cos(a) * v, -1.5, q / 9, 2))
    embers(st.debris, P); glowing(st, g, t, .08 + .12 * clamp(k / 1.45) * hi, 22 + 14 * hi * clamp(k / 1.2)); return st


def expire(d, f):
    """no new flames are born, the last ones tear off; a red line cools on the steel, a thread of smoke rises"""
    st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); k = (.42, .42, .40, .37, .33, .28, 0, 0, 0, 0)[f]; G = bladefire(f, NA, g, t, k, d.body, 7, n=6, stop=0, hug=False); bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
    c = (0, 0, .05, .15, .30, .46, .66, .9, 1, 1)[f]; s = np.linspace(0, 1, 40, dtype=np.float32)[:, None]; v = np.linspace(-1, 1, 9, dtype=np.float32)[None]; w = (1.9, 1.9, 1.8, 1.7, 1.5, 1.4, 1.3, 1.1, 0, 0)[f]
    if c < 1: nz = wavp(10, v * .7, s * Lb / 7 - f / NA * 4, 32, 4); G = np.maximum(G, splat(g[0] + bx * s - by / Lb * v * w, g[1] + by * s + bx / Lb * v * w - .6, np.clip((1.0 - .75 * c) * (1 - .6 * v ** 2) + .24 * nz - 1.5 * np.clip((s - 1.12 + .9 * c) / .3, 0, 1) * (c > 0), 0, 2)))
    if f >= 3:
        q = f - 2; sd = -1 if t[0] < FX else 1; z = np.linspace(0, 1, 60, dtype=np.float32)[:, None]; c_ = np.linspace(-1, 1, 11, dtype=np.float32)[None]; x0, y0 = lerp(g[0], t[0], .7), lerp(g[1], t[1], .7) - 2 - 1.2 * max(0, q - 3); w_ = (1.3 + 1.6 * z) * (1, 1, 1, 1, .95, .85, .7, .5)[q]; S = splat(x0 + sd * (1 + .5 * q) + 2.4 * np.sin(z * 6 - q * .9) * z ** .6 + c_ * w_ + sd * z * (3 + q), y0 - z * (6 + 1.4 * min(q, 6)), np.clip(1.1 - .8 * c_ ** 2 - .75 * np.clip(wav(57, z * 5 - q * .5, q * .3) + .16 * q - .45, 0, 2), 0, 1))
        steps(st.dissipate, S, (.30, .72), (hx('#544a58'), hx('#86706a')), soft=.25, speck=4, hole=3)
    onblade(st, G, False); glint(st, f, NA, g, t, 2, 19, stop=0); glowing(st, g, t, .13 * max(0, 1 - f / 6), 22); return st


# ------------------------------------------------------------------------------------------------ the explosion at the end of slash_3 (its own origin: the middle of the blast stands at FX, FY)
TALL = {'N': 1.0, 'NE': 1.0, 'E': 1.0, 'SE': .74, 'S': .62, 'SW': .74, 'W': 1.0, 'NW': 1.0}                  # toward the viewer it stays low, or it would hide her
TONG = ((-25, 0, -1.02, 36, 12, -.5), (-16, 4, -.60, 70, 17, -.5), (-9, -3, -.30, 42, 12, -.3), (1, 3, -.04, 90, 23, -.25), (10, -2, .34, 48, 12, .3), (14, 5, .50, 76, 18, .35), (25, 1, 1.0, 33, 12, .5))      # what shoots up: x, y, lean, length, width, bend. No two neighbours alike
LOW = ((-148, 10, 20, 9, .5, 5), (-104, 9, 40, 12, -.5, 7), (-66, 13, 24, 9, .4, 6), (-31, 8, 50, 14, .5, 9), (6, 15, 34, 11, -.45, 7), (33, 9, 60, 16, -.35, 10), (71, 14, 26, 9, .4, 6), (100, 8, 46, 13, .5, 8), (143, 11, 19, 9, -.4, 5))      # what licks over the ground: angle from the blow, start, length, width, bend, life in frames


@lru_cache(None)
def _gobs():
    r = np.random.default_rng(12); return [(i * 2.39996 + r.uniform(-.3, .3), r.uniform(4.5, 9.0), r.uniform(9, 17), (0, 1, 0, 2, 1)[i % 5] * .4, r.uniform(7, 11)) for i in range(11)]


GUARD = ('N', 'NE', 'NW')                                                  # facing away the blow lands right behind her head: nothing of it may cross her outline there


@lru_cache(None)
def her_mask(dn, at, grow=6):
    """her whole outline in every sprite she shows while a blow at the foe burns (attack, idle), grown by `grow` px, on the canvas of a part centred on the foe `at` px ahead of her"""
    from E_sword import silhouette
    d = Dir(dn); M_ = np.zeros((H, W), bool)
    for anim, n in (('attack', 6), ('idle', 1)):
        for i in range(n): M_ |= silhouette(anim, d.body, i)
    M_ = cv2.dilate(M_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow - 1, 2 * grow - 1))) > 0
    return np.roll(np.roll(M_, int(round(-d.dy * at)), 0), int(round(-d.dx * at)), 1)


def guard(st, d, at):
    """N, NE, NW: every pixel of the blow, its light included, is cut 6 px round her (as E_sword's HALO = 6)"""
    if d.name not in GUARD: return st
    m = her_mask(d.name, at)
    for lay in st.L.values(): lay.cut(m)
    if st.glow is not None: st.glow[m] = 0
    return st


SHIFT, HEAD = 36, 10                                                       # px: seen from behind (N, NE, NW) the blast is drawn this far to her sword-hand side of its anchor (meta visual_offset_px), and nothing of it within HEAD px of her


def ox(d): return (SHIFT if steel('idle', d.body, 0)[0][0] > FX else -SHIFT) if d.name in GUARD else 0


def aside(st, d):
    """N, NE, NW: the whole blast, its light included, moves ox px to her sword-hand side (impact_center stays on the foe), so it never stands over her head like a crown; everything within HEAD px of her is cut"""
    o = ox(d)
    for lay in st.L.values(): lay.a[:] = np.roll(lay.a, o, axis=1)
    if st.glow is not None: st.glow[:] = np.roll(st.glow, o, axis=1)
    for n, (x, y) in list(st.anchors.items()):
        if n not in ('impact_center', 'caster_feet'): st.mark(n, x + o, y)
    m = her_mask(d.name, IMPACT, HEAD)
    for lay in st.L.values(): lay.cut(m)
    if st.glow is not None: st.glow[m] = 0
    return st


def shun(d, c, s):
    """a direction (c, s) that would run at her is turned away from her (N, NE, NW only)"""
    if d.name not in GUARD: return c, s
    k = -(c * d.dx + s * d.dy); l2 = d.dx * d.dx + d.dy * d.dy or 1.0
    return (c + 2 * k * d.dx / l2, s + 2 * k * d.dy / l2) if k > 0 else (c, s)


def gob(d, i, t):
    """burning lump i, t frames after the blast: screen x, ground y, height"""
    a, v, vz, _, _ = _gobs()[i]; ca, sa = shun(d, math.cos(a), math.sin(a)); s = (1 - .93 ** max(0, t)) / .07; x, y = ca * v * s + d.dx * 1.6 * s, (sa * v * s) * K * 1.15 + d.dy * 1.4 * s; return FX + x, FY + y, 10 + vz * TALL[d.name] ** .5 * t - 1.25 * t * t


def gland(d, i): return next(t / 4 for t in range(4, 160) if gob(d, i, t / 4)[2] <= 0)


def boil(T, x, y, rx, ry, hot, seed=3):
    """a rolling ball of fire: bright cells, dark cracks, its skin climbs"""
    dx, dy = (_gx - x) / rx, (_gy - y) / ry; r2 = dx * dx + dy * dy; nz = np.sqrt(np.clip(1 - r2, 0, 1)); c = wav(seed, dx * 1.5 + .4 * dx * nz, dy * 1.7 + T * .32); e = wav(seed + 1, dx * 3 + .3 * c, dy * 3.2 + T * .55); return np.clip(hot * (.35 + .95 * nz ** .8) + (.34 * c + .22 * e) * (1 - .3 * hot / 2) - 1.9 * np.clip(r2 - .72 - .16 * c, 0, 2), 0, 2) * (r2 < 1.5)


def finisher(d, f):
    """frame 0 = the blade strikes. A white-hot burst, tongues that shoot out of it, a ring of fire that rolls over the ground, burning gobs, black smoke, a burnt spot that fades"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * IMPACT, FY - d.dy * IMPACT); st.mark('explosion_top', FX, FY - 74 * TALL[d.name]); tl = TALL[d.name]; n = f; T = f * 1.0; sx, sy = d.dx * 10, d.dy * 8; items = []
    rho = np.hypot(_gx - FX - sx * .6, (_gy - FY - sy * .6) / K); nse = lumpy(89, 20, 2); e = 1 - (rho - 7 * nse) / (1, 20, 32, 38, 40)[min(4, n)] if n else np.zeros((H, W)) - 1; fade = clamp((n - 10) / 6); lay = st.ground      # burnt ground
    for lv, a, c in ((.02, .34, '#241018'), (.36, .54, '#1a0b14')):
        a *= 1 - fade
        if a > .05 and n: lay.alpha = a; m = cv2.medianBlur((e > lv + fade * .2).astype(np.uint8), 5).astype(bool); lay.a[m] = 0; lay.put(m, hx(c))
    lay.alpha = 1.0; z = (.75, 1, 1, .95, .85, .72, .58, .45, .33, .24, .16, .10, .05, 0, 0, 0)[n]
    if z: st.pool(FX + sx, FY + sy, (50, 74, 88, 94, 94, 92, 88, 84, 78, 70, 62, 54, 46, 0, 0, 0)[n], (255, 112, 34), .46 * z)
    far = None; kx, ky = FX - d.dx * IMPACT, FY - d.dy * IMPACT          # where Kiana stands
    if 0 < n < 6: far = ringfire(T, FX + sx * min(1, n / 3), FY + sy * min(1, n / 3), (9, 20, 30, 37, 42, 46, 49, 51)[n], (12, 20, 21, 19, 16, 13, 10, 7)[n], (2.0, 1.8, 1.6, 1.4, 1.2, 1.0, .75, .5)[n], .62, .72 * (.6 + .4 * tl), .5, 72, 3, .36, .95, root=max(0, (n - 3) * .13), low=.2)[0]      # only its far half: in front the fire has no closed edge
    U = D_ = None
    if n < 10:                                                           # the tongues: they shoot up, lean along the blow, tear off the ground and die as long slivers
        j = n; g_ = (.50, .74, .92, 1.0, 1.0, .95, .86, .75, .62, .50, .38, .28)[j]; ro = max(0, (j - 5) * .10); h_ = (2.05, 2.05, 1.95, 1.85, 1.75, 1.6, 1.45, 1.3, 1.1, .9, .7, .5)[j]; T_ = []
        for i, (dx, dy, a, ln, w, b) in enumerate(TONG):
            own = clamp(-d.dx * dx / 22)                                  # the side on which she stands stays low and open
            T_.append((FX + dx * (.6 + .4 * min(1, j / 2) + .05 * j) * (1 - .35 * own) + sx * .6, FY + dy + sy * .4 - 1.9 * max(0, j - 3), -math.pi / 2 + a * (1 - .5 * own) + .42 * d.dx * (1 - abs(a) / 2), ln * g_ * (1 - .55 * own) * (.35 + .65 * tl), w * (.72 if j == 0 else 1.05 if j < 3 else 1.0 - .06 * (j - 2)), b * (1 - own), T * 1.1 + i * 1.7, h_, min(.93, ro + .09 * ((i * 2) % 3) * (j > 4)), .08))
        U = licks(T_, T, 23, .34, .2, .6)
    if 0 < n < 10:                                                       # the low fire: single uneven tongues that lick outward over the ground, bare burnt earth between them
        near, away = [], []
        for i, (a, r0, ln, w, b, life) in enumerate(LOW):
            q = n / life
            if q >= .95: continue
            a = d.ang + math.radians(a); x, y = math.cos(a), math.sin(a) * K; k = math.hypot(x, y); r1 = (r0 + (2.2 + .8 * (i % 3)) * min(n, 5)) ; own = clamp(-(x * d.dx + y * d.dy) * 1.2) if not d.away else 0
            g = (.62, 1.0, 1.06, 1.04, .98, .90, .80, .68, .56, .45)[n]; up = (-1 if x > 0 else 1) * (1 if y > 0 else -.6); X, Y = FX + sx * .7 + x * r1 * (n > 1 or .45), FY + 2 + sy * .7 + y * r1 * (n > 1 or .45); A = math.atan2(y, x); h = (1.95 - .14 * (i % 3)) * (1 - .62 * q); to = near if y > -.12 else away; l = ln * k ** .6 * g * (1 - .5 * own) + (r1 * .55 if n == 1 else 0)
            to.append((X, Y, A, l, w * (1.15 - .45 * q), up * abs(b), T * 1.3 + i * 2.1, h, clamp((q - .6) * 1.3), .13))
            if i % 4 != 2: to.append((X + x * l * .22, Y + y * l * .22, A - up * (.55 + .12 * (i % 3)), l * (.50, .62, .42)[i % 3], w * .62, up * .9, T * 1.5 + i, h - .15, clamp((q - .45) * 1.4), .16))      # a second, shorter tip forks off
        D_, F_ = (cv2.remap(licks(t, T, 41, .50, .15, .22), (_gx + 1.9 * wav(63, _gx / 6, _gy / 5 - T * .5)).astype(np.float32), (_gy + 1.5 * wav(64, _gx / 6, _gy / 5 - T * .5)).astype(np.float32), cv2.INTER_LINEAR) for t in (near, away)); far = F_ if far is None else np.maximum(far, F_)
    B = np.zeros((H, W), np.float32)                                     # the white heart: off the middle, along the blow, pointed spurts of unequal size; from frame 2 on they tear apart and cool
    if n < 4:
        m = 1 if d.dx >= 0 else -1
        B = licks([(FX + sx * .9 + m * x * (.75 + .25 * n), FY + sy * .5 + y * (.8 + .2 * n), -math.pi / 2 + m * a + .4 * d.dx, ln * (.62, 1.0, .95, .8)[n] * (.45 + .55 * tl), w * (.75, 1.1, .85, .6)[n], m * b, T + i * 2.3, (2.6, 2.5, 2.2, 1.8)[n] - .16 * i, (0, 0, .10, .34)[n], .06) for i, (x, y, a, ln, w, b) in enumerate(((6, 2, .22, 38, 25, .3), (-13, -3, -.62, 24, 17, -.4), (21, -7, .85, 21, 13, .5)))], T, 53, .30, (1.5, 1.2, .8, .5)[n], .7)
        if n == 1: B = np.maximum(B, 1.9 * np.clip(1.5 * blob(FX + sx * .6, FY + 5 + sy * .5, 21, 13), 0, 1))
        if n < 2: B = np.maximum(B, boil(T, FX + sx * .6 + m * 3, FY + sy * .3 - (7, 10)[n] * (.5 + .5 * tl), (10, 18)[n], (9, 14)[n] * (.6 + .4 * tl), (2.2, 1.9)[n]))
    if n > 1 and U is not None: U = np.clip(U - clamp((n - 1) / 2) * .9 * np.clip(wav(61, _gx / 12, _gy / 10 + T * .4) + .15, 0, 1) * np.clip(1 - np.hypot(_gx - FX - sx, (_gy - FY + 8) * 1.1) / 34, 0, 1) ** .6 * 1.6, 0, 2)      # and the roots burn through
    hole = 1 - np.clip(1.5 * blob(kx, ky - 30, 17, 26), 0, 1) if abs(d.dy) < .2 else 1 - np.clip(1.5 * blob(kx, ky - 36, 13, 15), 0, 1) if d.near else 1.0      # never over her head and chest
    if n < 2: G0 = np.maximum.reduce([g for g in (far, D_, B, U) if g is not None]) * hole; items.append((FY, lambda: burn(st.impact, G0)))      # the strike: one single body of fire
    else:
        if far is not None: items.append((FY + sy - (14 + 3 * n), lambda: burn(st.impact, far * hole, DEEP)))
        if U is not None: G1 = np.maximum(U, B) * hole; items.append((FY + 3, lambda: burn(st.impact, G1)))
        if D_ is not None: items.append((FY + sy + 12 + 2 * n, lambda: burn(st.impact, D_ * hole)))
    skip = {1, 3, 8} | {i for i in range(11) if gland(d, i) + _gobs()[i][3] > 11} | (set() if d.away else {i for i in range(11) for q in range(0, 40) if (p := gob(d, i, min(q / 2, gland(d, i)))) and abs(p[0] - kx) < 19 and ky - 52 < p[1] - p[2] < ky + 4}); lands = {i: gob(d, i, gland(d, i)) for i in range(11) if i not in skip}
    skip |= {i for i, p in lands.items() if p[1] > FY + 44 or any(j < i and math.hypot(p[0] - o[0], (p[1] - o[1]) / K) < 24 for j, o in lands.items())}      # none straight at the viewer, no two on one spot
    for i in range(11):                                                  # burning gobs
        _, _, _, dl, life = _gobs()[i]; t = n + .4 - dl; tl_ = gland(d, i)
        if i in skip: continue
        X, Y, z = gob(d, i, min(max(t, 0), tl_)); clear = math.hypot(X - FX - sx, (Y - z - FY + 14 * tl) * 1.1) > (99, 99, 99, 99, 50, 42, 34, 24, 0, 0, 0, 0, 0, 0, 0, 0)[n]      # a gob is drawn once it has left the body of the fire
        if .2 < t < tl_ + .7 and clear:      # first seen when the white of the burst has opened
            pts = [(lambda p: (p[0], p[1] - max(0, p[2])))(gob(d, i, min(tl_, q))) for q in np.arange(t, max(0, t - 3.0) - .01, -.08)]; X, Y, _ = gob(d, i, min(t, tl_)); C_ = comet(pts, (6, 8, 5, 7)[i % 4], max(.7, 2.0 - .10 * n), T, i * 3 + 1, clamp((t - tl_) / 1.0)); items.append((Y + (6 if n > 2 else 0), lambda C_=C_: burn(st.debris, C_, speck=6)))
        if t >= tl_ and n < 15 and i % 2 == 0 and not (gob(d, i, tl_)[0] > FX + 30 and d.dx <= 0):
            X, Y, _ = gob(d, i, tl_); q = t - tl_; ln = (11 + 3 * (i % 3)) * min(1, .5 + q / 2) * clamp((6.5 - q) / 4); Z_ = tuft(T, 12, X, Y, ln, i, 1.6) if ln > 5.5 else None
            if Z_ is not None: items.append((Y + .5, lambda Z_=Z_: burn(st.debris, Z_, speck=6)))
    for i, (a, r, ln, t0, t1) in enumerate(((.45, 30, 33, 4, 14), (-1.15, 33, 19, 4, 11), (1.9, 29, 23, 5, 13))):      # what keeps burning: one big and two small flames on the rim of the burnt patch, never on her side
        if t0 <= n < t1:
            q = (n - t0 + 1) / (t1 - t0); a += math.atan2(d.dy / K, d.dx); X, Y = FX + sx * .6 + math.cos(a) * r, FY + sy * .6 + math.sin(a) * r * K; own = not d.away and math.hypot(X - kx, (Y - ky) / K) < 26; l = ln * (.55 if own else 1) * min(1, .45 + q * 2) * clamp((1.1 - q) * 1.7); sd = 1 if i % 2 else -1
            Z_ = licks([(X, Y, -math.pi / 2 + .12 * sd, l, l * .30 + 2, .25 * sd, T * 1.2 + i * 2, 1.85 - .7 * q, 0, .13), (X + sd * l * .20, Y + 1, -math.pi / 2 + .5 * sd, l * .52, l * .20 + 2, -.5 * sd, T * 1.4 + i, 1.7 - .7 * q, 0, .13), (X - sd * l * .17, Y, -math.pi / 2 - .35 * sd, l * .36, l * .18 + 2, .4 * sd, T * 1.3 + i * 3, 1.6 - .7 * q, 0, .13)][:3 if l > 13 else 1], T, 71 + i, .4, .2, .45); items.append((Y + .5, lambda Z_=Z_: burn(st.debris, Z_, speck=6)))
    if 3 <= n:                                                           # black smoke: single torn puffs that roll out of the tips, rise at their own pace and fall apart
        S = np.zeros((H, W), np.float32); r = np.random.default_rng(4)
        for i in range(10):
            x0, z0, b0, rr, up_, life = (-46, 30, -14, 12, 46, -32, 2, 24, -22, 38)[i] + r.uniform(-3, 3), (46, 60, 80, 66, 42, 64, 88, 78, 58, 70)[i] * (.42 + .58 * tl), (0, .4, .8, .2, 1.4, 1.8, 2.2, 2.6, 3.2, 3.6)[i], (9, 11, 10, 12, 8, 8, 11, 8, 10, 7)[i], r.uniform(1.4, 3.0), r.uniform(8.5, 11.5); q = n - 3 - b0 + .8
            if 0 < q < life: k = q / life; S = np.maximum(S, blob(FX + sx * (1 + .12 * q) + x0 * (1 + .03 * q) + 3 * math.sin(q * .5 + i), FY - z0 - up_ * q * (1 - .35 * k), rr * (.55 + .75 * k ** .5) * 1.4, rr * (.55 + .6 * k ** .5)) * min(1.1, q * .7) * (1 - k ** 2.2))
        if not d.away: S = np.clip(S - 1.8 * blob(kx, ky - 32, 24, 36), 0, 2)      # she stands behind it here: the smoke parts round her
        up = T * .30; S = cv2.remap(np.clip(S, 0, 1.2).astype(np.float32), (_gx + 5 * wav(91, _gx / 12, _gy / 11 + up)).astype(np.float32), (_gy + 4 * wav(92, _gx / 12, _gy / 11 + up)).astype(np.float32), cv2.INTER_LINEAR); S = np.where(S < .12, 0, np.clip(S - .12 - .20 * wav(93, _gx / 8, _gy / 7 + up * 2), 0, 1)); items.append((FY - 30, lambda: smoke(st.dissipate, S, fireheat(d, n))))
    depth(items); r = np.random.default_rng(31); P = []
    for i in range(30):
        a, v, vz, life, b = r.uniform(-math.pi, 0), r.uniform(4, 11), r.uniform(2, 7), r.uniform(6, 13), r.uniform(0, 1.5); q = n - b
        if not .6 < q < .88 * life: continue
        D = (1 - .86 ** q) / .14
        if v * D < 30 and n < 6: continue                                # not on top of the white
        ca, sa = shun(d, math.cos(a), math.sin(a)); P.append((FX + (ca * v + d.dx * 2) * D, FY - 8 + (sa * v * .8 * (.5 + .5 * tl) + d.dy * 2) * D - vz * .5 * q + .22 * q * q, (ca * v + d.dx * 2) * .86 ** q, sa * v * .86 ** q - vz * .5 + .44 * q, q / life, 2))
    embers(st.debris, P); return aside(st, d) if ox(d) else guard(st, d, IMPACT)


def fireheat(d, n):
    """how much the smoke is lit from below"""
    k = (0, 0, 0, 1.2, 1.1, 1.0, .85, .65, .45, .3, .15, 0, 0, 0, 0, 0)[n]; return blob(FX + d.dx * 8, FY - 30 * TALL[d.name], 48, 34) * k if k else None


def draw(anim, d, phase, f):
    if phase.startswith('slash'): return sliced(d, phase, f)
    return {'infuse': infuse, 'aura': aura, 'spin_charge': charge, 'spin': spun, 'expire': expire, 'finisher': finisher}[phase](d, f)


# ------------------------------------------------------------------------------------------------ what the game has to know
NOTE = {True: 'the sprite frames in the order and at the speed kiana.gd already plays them', False: 'the fire swings back, so the attack sprite must be played backwards in this order; kiana.gd now plays it forward for all three hits'}


def meta(anim, d, phase):
    nxt = {'infuse': 'aura', 'aura': 'expire', 'slash_1': 'aura', 'slash_2': 'aura', 'slash_3': 'aura', 'finisher': None, 'spin_charge': 'spin', 'spin': 'aura', 'expire': None}[phase]; m = {'next': nxt}
    if phase in SPRITE:
        a, q = SPRITE[phase]; ms = ANIMS['sword']['phases'][phase][1]; fr, du = runs(q, ms); m['kiana_sprite'] = {'animation': a, 'body': d.body, 'frames': fr, 'durations_ms': du, 'matches_game_timing': phase != 'slash_2', 'note': NOTE[phase != 'slash_2']}
    else: m['kiana_sprite'] = {'animation': 'idle', 'body': d.body} if phase != 'finisher' else None
    if phase in HIT:
        a, b = HIT[phase]; arc = {'slash_1': ARC1, 'slash_2': ARC2, 'slash_3': ARC3}[phase][d.name] if phase != 'spin' else None; m['events'] = [(0, 'windup'), (a, 'damage_start'), (b, 'damage_end')] + ([(BOOM, 'finisher', {'starts_part': 'finisher', 'offset_px': [round(d.dx * IMPACT, 1), round(d.dy * IMPACT, 1)]})] if phase == 'slash_3' else [])
        m['collision'] = {'shape': 'sector' if arc else 'circle', 'center': 'chest', 'center_px_above_feet': 24, 'reach_px': 34, 'centred_on': 'direction_vector' if arc else None}; m['visible_arc_degrees'] = {'from': arc[0], 'to': arc[1], 'zero': 'right', 'positive': 'toward the viewer'} if arc else {'full_turn': True}
        m['carries_blade_fire'] = True
    elif phase == 'finisher': m.update(origin='impact_center', depth={'impact': 'y_sorted', 'debris': 'y_sorted', 'dissipate': 'y_sorted'}, events=[(0, 'impact'), (1, 'damage_pulse'), (10, 'flames_out'), (15, 'ground_clear')], ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': 56, 'radius_y_px': round(56 * K)}, distance_from_caster_px=IMPACT, placement='at the feet of the foe that was hit, as mayhem_weapon.gd does; the distance is only the one used in the preview')
    o = ox(d)
    if o and phase == 'slash_3': m['events'] = [(e[0], e[1], {**e[2], 'visual_offset_px': [o, 0]}) if len(e) > 2 and e[1] == 'finisher' else e for e in m['events']]
    if o and phase == 'finisher':
        m['visual_offset_px'] = [o, 0]; m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[o, 0])
        m['placement'] = m.get('placement', 'at the feet of the foe') + f'. Seen from behind ({d.name}) the blast is drawn {abs(o)} px to her sword-hand side of the anchor (visual_offset_px), at least {HEAD} px clear of her outline, off her head line'
    if phase == 'infuse': m['events'] = [(1, 'ignite'), (6, 'full_flame')]
    elif phase == 'expire': m['events'] = [(0, 'emission_stops'), (8, 'flames_out')]
    return m


def runs(q, ms):
    """sprite number per fire frame -> sprite frames and how long each is shown"""
    fr, du = [], []
    for i, m in zip(q, ms):
        if fr and fr[-1] == i: du[-1] += m
        else: fr.append(i); du.append(m)
    return fr, du


VIEW = {'sword': ((230, 220), lambda dn: (round(115 - DIRS[dn][0] * 24), round(136 - DIRS[dn][1] * (30 if DIRS[dn][1] > 0 else 34))))}


def timeline(anim, d):
    hit = lambda ph: (SPRITE[ph][0], *runs(SPRITE[ph][1], ANIMS['sword']['phases'][ph][1])); at = (d.dx * IMPACT, d.dy * IMPACT)
    return {'len': 5050, 'hero': [(0, 'imbue_sword'), (500, 'idle'), (1000, *hit('slash_1')), (1350, *hit('slash_2')), (1750, *hit('slash_3')), (2350, 'idle'), (3300, *hit('spin')), (3933, 'idle')], 'moments': [260, 750, 1145, 1490, 1975, 2075, 3000, 3530, 4650],
            'clips': [{'part': 'infuse', 'at': 0}, {'part': 'aura', 'at': 500, 'until': 1000}, {'part': 'slash_1', 'at': 1000}, {'part': 'slash_2', 'at': 1350}, {'part': 'slash_3', 'at': 1750}, {'part': 'finisher', 'at': 1950, 'pos': at}, {'part': 'aura', 'at': 2350, 'until': 2700},
                      {'part': 'spin_charge', 'at': 2700, 'until': 3300}, {'part': 'spin', 'at': 3300}, {'part': 'aura', 'at': 3933, 'until': 4350}, {'part': 'expire', 'at': 4350}]}
