"""F - Fire. Tier 1 spray, 56 px. A small jewel: a claw of S-shaped tongues leaps from her outstretched hand out of one white-hot heart. One hand in every direction.
Every tongue is born in the palm, shoots out along its own way through the room, curls up at the tip, tears off and dies as a sliver. Between the tongues the ground stays visible: that is what tells it from Inferno, which is a wall."""
from fire8 import *

ID, NAME, TIER = 'F', 'Fire', 1
N = 9                                                                 # one loop = .45 s; three frames of the start + one loop = the game's .60 s of spray
PH = {'start': (5, 50, False), 'sustain': (N, 50, True), 'end': (7, [50, 50, 50, 50, 60, 60, 70], False), 'interrupt': (4, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH, REL, GO = 56., -4, 2                                           # px; the loop's first picture is 4 frames old; the fire leaves the hand at frame 2 of the start, when her arm is stretched out (cast_forward)

# the fingers of the claw: sideways at the tip (px on the ground), reach, height of the bow, height of the tip, width, bend
CLAW = ((-28, 44, 18, 36, 8.5, -1), (18, 54, 4, 8, 9.5, 1), (-11, 58, 14, 25, 10.0, 1), (31, 40, 2, 5, 8.0, 1), (4, 60, 8, 14, 11.0, -1), (-20, 52, 20, 42, 8.0, 1), (24, 49, 2, 13, 8.5, -1), (-3, 57, 12, 24, 9.5, 1))
# one composition per view. OPEN = how early the claw opens, RISE = how much of the height is left (toward the viewer it stays low, or it would stand in front of her), LONG = a little more reach where the hand already covers a part of it
OPEN = {'N': .22, 'NE': .50, 'E': .60, 'SE': .46, 'S': .22, 'SW': .46, 'W': .60, 'NW': .50}
RISE = {'N': .92, 'NE': 1.0, 'E': 1.0, 'SE': .62, 'S': .40, 'SW': .62, 'W': 1.0, 'NW': 1.0}
LONG = {'N': 1.16, 'NE': 1.18, 'E': 1.10, 'SE': 1.02, 'S': 1.0, 'SW': 1.02, 'W': 1.10, 'NW': 1.18}


# where her hand is in the two pictures before the thrust (cast_forward 0 and 1, pixels of the 68 x 68 sprite, feet at (34, 56))
LIFTED = {'N': ((26, 14), (26, 14)), 'NE': ((48, 16), (57, 25)), 'E': ((47, 17), (52, 28)), 'SE': ((48, 19), (49, 32)), 'S': ((44, 31), (44, 31)), 'SW': ((20, 19), (19, 32)), 'W': ((21, 17), (16, 28)), 'NW': ((20, 16), (11, 25))}


def root(d): return d.hand[0] + (3 * d.dx if d.near else 0), d.hand[1] + (5 * d.dy if d.near else 0)      # the fire begins at the fingers; toward the viewer a little below, so the open hand stays visible above it


def way(d, v, u, zb, zt, s):
    """points of a tongue's way: out of the palm, toward the ground, the tip curls up. s = 0 palm .. 1 tip"""
    k = RISE[d.name]; x0, y0 = root(d); side = 1 if d.dx >= 0 or abs(d.dx) < .1 else -1; v = v * side; u = u * LONG[d.name]
    if d.name == 'N': v, u, zt = v * .78 + 2, max(u, 54), zt + 7         # straight up the screen: no finger may come out sideways behind her head
    x1, y1 = d.P(u * (.56 if abs(d.dx) < .9 else .62), v * OPEN[d.name], zb * (.5 + .5 * k)); x2, y2 = d.P(u, v * (1.12 if abs(d.dy) > .9 else 1), zt * k); s = np.asarray(s, np.float32); q = np.clip(s, 0, 1.3); return (1 - q) ** 2 * x0 + 2 * q * (1 - q) * x1 + q * q * x2, (1 - q) ** 2 * y0 + 2 * q * (1 - q) * y1 + q * q * y2


def ribbon(T, d, f3, s0, s1, w, hot, i, turns=1, amp=.085, neck=.34, cool=.16, tear=.40):
    """one tongue as a sheet of heat between s0 (torn off here) and s1 (tip), with a wave that runs from root to tip once or twice per loop"""
    if s1 - s0 < .06 or hot <= .1: return None
    n = 64; a = np.linspace(0, 1, n, dtype=np.float32); s = s0 + (s1 - s0) * a; x, y = way(d, *f3, s); L = float(np.hypot(np.diff(x), np.diff(y)).sum()) + 1e-3; full = float(np.hypot(*(np.subtract(way(d, *f3, 1.0), root(d))))) + 1e-3
    dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; nx, ny = -dy / l, dx / l; ph = 2 * np.pi * (s * 1.05 - turns * T / N) + f3[0] * .035 + i * .5; o = amp * full * np.clip(s, 0, 1.2) ** 1.1 * np.sin(ph); x, y = x + nx * o, y + ny * o; dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; nx, ny = -dy / l, dx / l
    torn = min(1, s0 * 5); P0 = np.where(a < .42, neck + (1 - neck) * np.sin(np.pi / 2 * np.clip(a / .42, 0, 1)), np.clip((1 - a) / .58, 0, 1) ** .72); P1 = .78 * np.sin(np.pi * np.clip(a, 0, 1) ** .72); ww = w * (P0 * (1 - torn) + P1 * torn)
    c = np.linspace(-1, 1, int(max(9, w * 2)), dtype=np.float32)[None]; off = c * ww[:, None] / 2; S = s[:, None]; nz = wavp(5 + i % 7, c * .9 + i * 3.3, S * 2.1 - T / N * 3, 32, 3)
    h = (hot - (hot - cool) * np.clip(S, 0, 1.2) ** .85) * (1 - .78 * np.abs(c) ** 2.3) + tear * nz * np.clip(S, 0, 1) ** 1.2; return splat(x[:, None] + nx[:, None] * off + .0043, y[:, None] + ny[:, None] * off + .0043, h)      # the tiny shift keeps points off the exact pixel borders, where a rounding error would open the loop


def claw(d, phase, f):
    """-> heat field of the whole claw (None = out)"""
    T, rel, stop = (f - 5, REL, None) if phase == 'start' else (f, None, None if phase == 'sustain' else 0); quick = phase == 'interrupt'; G = []
    if phase == 'start' and f < GO: return None
    for i, age, life, r in cyc(T, N, 8, 7.6, 4, rel, stop):
        if quick: age = age + f * 1.4 + .8 * (f > 0)
        elif phase == 'end': age = age * (1 + .035 * f) + .12 * f
        k = age / life
        if k >= 1: continue
        v, u, zb, zt, w, b = CLAW[i]; s1 = min(1.0, (k + .10) / .42) ** .62 * (1 + .12 * max(0, k - .45)); s0 = 0 if k < .42 else ((k - .42) / .58) ** 1.15 * .86; hot = 1.72 * (1 - .50 * clamp((k - .5) / .5)) * (1 - .08 * f if stop is not None else 1); G.append(ribbon(T, d, (v, u, zb, zt), s0, s1, w * (1 - .30 * clamp((k - .5) * 2)), hot, i, 1, .10 * b))
    hs = {'start': (0, 0, .34, .46, .50), 'sustain': None, 'end': (.52, .58, .62), 'interrupt': (.54, .60)}[phase]; s1 = .50 if hs is None else hs[f] if f < len(hs) else 0; s0 = {'end': (0, .22, .46), 'interrupt': (.16, .42)}[phase][f] if s1 and phase in ('end', 'interrupt') else 0      # the heart: one white-hot drop that stays on the palm as long as she casts
    if s1: G.append(ribbon(T, d, (1, 58, 8, 14), s0, s1 * (1 if d.name != 'N' else 1.1), 13 if d.name != 'S' else 11, 2.45 - .5 * s0, 9, 1, .035, .34, .55, .16))
    G = [g for g in G if g is not None]; return np.maximum.reduce(G) if G else None


def sparks(d, phase, f):
    T, rel, stop = (f - 5, REL, None) if phase == 'start' else (f, None, None if phase == 'sustain' else 0); out = []
    for i, age, life, r in cyc(T, N, 5, (7, 11), 23, rel, stop):
        v, u = r.uniform(-22, 22), r.uniform(26, 52); vz, vu, ph = r.uniform(2.0, 3.6), r.uniform(.6, 2.0), r.uniform(0, 6.3); D = (1 - .93 ** age) / .07; x, y = d.P(u + vu * D, v, 12 + vz * D); x += 2 * math.sin(ph + age * .7)
        if .6 < age < .9 * life: out.append((x, y, d.dx * vu, d.dy * vu - vz * .93 ** age, age / life, 2))
    return out


def scorch(st, d, size, fade):
    """two small flat burnt patches where the tips licked the ground"""
    u, v = d.field(); n = lumpy(71, 15, 2); e = 1 - np.hypot((u - 45) / 12, (v - 2) / 17) + .34 * n; lay = st.ground
    for lv, a, c in ((.30, .34, '#241018'), (.62, .50, '#1a0b14')):
        a *= 1 - fade
        if a < .05: continue
        k = cv2.medianBlur((e - (1 - size) * .9 - fade * .25 > lv).astype(np.uint8), 5).astype(bool); lay.alpha = a; lay.a[k] = 0; lay.put(k, hx(c))
    lay.alpha = 1.0


def gather(st, d, f):
    """embers run into her raised hand, a flame catches on it (frame 1) and is thrown as the arm shoots forward (frame 2)"""
    lay = st.cast_back if d.name == 'N' else st.cast; hx_, hy = LIFTED[d.name][f]; x, y = FX + hx_ - 34 + .5, FY + hy - 56 + .5
    for i, (b, r) in enumerate(((-.9, 15), (.35, 18), (1.3, 13), (2.5, 14), (-2.1, 16))): q = (f + .35 + .12 * i) / 2; R0, R1 = r * (1 - q) + 3, r * (1 - q) * .55 + 2; a = b + d.ang + q; lay.line([(x + math.cos(a) * R0, y + math.sin(a) * R0 * .8), (x + math.cos(a + .25) * R1, y + math.sin(a + .25) * R1 * .8)], FIRE[(6, 5, 6, 4, 5)[i]], 1)
    k = (.55, 1.0)[f]; G = np.maximum(licks8(f, N, [(x + dx, y + 2, -math.pi / 2 + a, l * k, w * k, b, p, 2.0, 0, .08) for dx, a, l, w, b, p in ((-2, -.75, 11, 4.5, .6, 0), (0, 0, 16, 6, .2, 2), (2, .75, 11, 4.5, -.6, 4))], 3), 1.9 * blob(x, y, 4.2 * k, 3.6 * k)); steps(lay, G, (.26, .46, .68, .94, 1.22), (FIRE[2], FIRE[4], FIRE[5], FIRE[6], FIRE[8]), soft=.28, speck=4, hole=5)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); st.mark('max_reach', *d.P(REACH))
    if phase == 'start' and f < GO: gather(st, d, f); return st
    G = claw(d, phase, f); lit = {'start': (0, 0, .5, .8, 1)[f] if phase == 'start' else 0, 'sustain': 1, 'end': (1, .85, .62, .40, .20, 0, 0)[f] if phase == 'end' else 0, 'interrupt': (.75, .45, .2, 0)[f] if phase == 'interrupt' else 0}[phase]
    if lit: g = lit * (1 + .05 * math.sin(2 * math.pi * f * 2 / N)); x, y = d.P(36); st.pool(x, y, 42 * (.55 + .45 * lit), (255, 108, 34), .27 * g); x, y = d.P(28); st.pool(x, y, 24 * (.55 + .45 * lit), (255, 120, 40), .12 * g)
    if phase == 'end': scorch(st, d, (.55, .85, 1, 1, 1, 1, 1)[f], (0, 0, 0, .18, .42, .66, .84)[f])
    if phase == 'interrupt' and f: scorch(st, d, .7, (0, .1, .45, .75)[f])
    if G is not None: burn(st.back if d.away else st.front, G, speck=7)
    embers(st.debris, sparks(d, phase, f)); return st


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area_draw(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    ev = {'start': [(2, 'release'), (4, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (4, 'damage_pulse')], 'end': [(0, 'emission_stops'), (6, 'ground_clear')], 'interrupt': [(0, 'emission_stops'), (3, 'flames_out')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': 27, 'angle_degrees': round(2 * math.degrees(math.atan(27 / 50)))}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': None, 'interrupt': None}[phase]}


VIEW = {'forward': ((180, 170), lambda dn: (round(90 - DIRS[dn][0] * 30), round(98 - DIRS[dn][1] * (26 if DIRS[dn][1] > 0 else 34))))}


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    return {'len': 1300, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (870, 'idle')], 'moments': [60, 110, 210, 300, 400, 500, 700, 800, 930], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 250, 'until': 700}, {'part': 'end', 'at': 700}]}


# ================================================================================================ AREA: a whirl of fire round her
# The game (element_caster.gd cast_area, mayhem_wave.gd): a ring centred on her, radius 40 px, one hit. Her pose cast_area: the arm goes up (0-3), comes down on frame 4 (222 ms), holds (5-6), rests (7).
# Story, as in the original: a flame catches in the hand she raises; when the arm comes down she flings it to the ground beside her hand, it whirls once round her and grows out to the ring,
# blazes up as a ring of tongues that lean outward, tears off the ground and dies as slivers and sparks. The ring passes close behind her, so it is drawn for each direction: it leaves a gap round her silhouette.
from poses import load as area_pose

area_R = 40                                                               # the game's radius (ground px)
area_THRUST = [50, 50, 50, 72]                                             # the pose clock: frame 4 of cast_area begins at 222 ms (18 pictures per second)
area_NR = 15                                                               # frames of the ring: 0-3 it whirls round, 4-7 it blazes, 8-14 it tears off and dies
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'ring': (area_NR, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'fire_ring', 'body': 'cast_hold'}
# her hand in our frames 1, 2, 3 of cast (measured on the sprites of cast_area: frame 1 on its way up, then raised); from frame 4 on it is d.hand
area_HANDS = {'N': ((-7, -42), (-8, -45), (-8, -45)), 'NE': ((21, -30), (15, -38), (15, -38)), 'E': ((15, -19), (18, -27), (14, -38)), 'SE': ((18, -33), (14, -42), (14, -42)),
         'S': ((10, -31), (8, -29), (8, -29)), 'SW': ((-16, -33), (-13, -42), (-13, -42)), 'W': ((-14, -40), (-13, -44), (-12, -44)), 'NW': ((-20, -30), (-13, -41), (-13, -41))}
#        ring radius (ground px), length of the tongues, heat, torn off the ground, share of the round it has run
area_RR = (26, 31, 35, 38, 39.5, 40.5, 41.2, 41.8, 42.3, 42.7, 43.0, 43.3, 43.5, 43.6, 43.7)
area_RL = (7.5, 9.5, 11, 12, 12.4, 12.4, 12, 11.4, 10.4, 9.0, 7.6, 6.2, 5.0, 4.0, 3.2)
area_RH = (1.62, 1.62, 1.60, 1.56, 1.50, 1.45, 1.40, 1.34, 1.28, 1.22, 1.16, 1.10, 1.04, 1.0, .96)
area_RT = (0, 0, 0, 0, 0, 0, 0, .06, .16, .30, .46, .62, .78, .90, .97)
area_RU = (.24, .52, .80, 1.0)
area_WARM = (255, 108, 34)


def area_hand(d, f):
    """her hand in frame f of the part cast"""
    if f >= 4: return d.hand
    p = area_HANDS[d.name][max(0, f - 1)]; return FX + p[0], FY + p[1]


@lru_cache(None)
def area_body(dn, grow=6):
    """her silhouette while the ring burns (cast_area from frame 4, cast_hold, idle), grown by `grow` px: nothing of the ring may lie there"""
    m = np.zeros((H, W), np.uint8)
    for anim, sl in (('cast_area', slice(4, None)), ('cast_hold', slice(None)), ('idle', slice(None))):
        for a in area_pose(anim, dn)[sl]: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = 1
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0


def area_oval(a, r): return FX + math.cos(a) * r, FY + math.sin(a) * r * K


@lru_cache(None)
def area_rise(dn):
    """her silhouette while the arm goes up (cast_area 0-3), grown by 6 px"""
    m = np.zeros((H, W), np.uint8)
    for a in area_pose('cast_area', dn)[:4]: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = 1
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0


@lru_cache(None)
def area_launch(dn):
    """-> (a0, way): where on the ground the flung flame lands (angle on the ground, 0 = right, + = toward the viewer) and which way it whirls. The landing point lies on the side of her hand, its throw stays off her body"""
    d = Dir(dn); D = cv2.distanceTransform((~area_body(dn, 0)).astype(np.uint8), cv2.DIST_L2, 5); hx_, hy = d.hand; best = None
    for deg, bow in ((g, b) for g in range(0, 360, 5) for b in (9, 13, 17)):   # the thrown tongue is ~8 px wide: its middle should keep 10 px off her (near the hand it may touch)
        a = math.radians(deg); x, y = area_oval(a, area_RR[0]); P = area_throw(d, a, bow); far = [p for p in P if math.hypot(p[0] - hx_, p[1] - hy) > 9]
        hit = sum(max(0, 10.5 - D[int(round(q)), int(round(p))]) for p, q in far); c = math.hypot(x - hx_, y - hy) + 6 * hit + .3 * (bow - 9)
        if best is None or c < best[0]: best = (c, a, bow)
    a = best[1]; return a, (1 if math.cos(a) > 0 else -1) if abs(math.sin(a)) < .9 else 1, best[2]


def area_throw(d, a, bow=9, n=24):
    """the way of the flung flame: from her hand down to the ground point at angle a, bowing out away from her"""
    hx_, hy = d.hand; x1, y1 = area_oval(a, area_RR[0]); mx, my = (hx_ + x1) / 2, (hy + y1) / 2; ox, oy = mx - FX, my - (FY - 22); l = math.hypot(ox, oy) + 1e-6; cx, cy = mx + ox / l * bow, my + oy / l * bow
    s = np.linspace(0, 1, n); return [((1 - t) ** 2 * hx_ + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * hy + 2 * t * (1 - t) * cy + t * t * y1) for t in s]


def area_palm(lay, d, x, y, k, f):
    """the flame on her palm: three tongues that lean away from her head, a white-hot drop in the middle. k = size"""
    if k <= .05: return
    lean = (.30 if x > FX + 2 else -.30 if x < FX - 2 else 0) * (1.6 if d.near else 1); k2 = k * (.72 if d.name == 'S' else 1)
    G = np.maximum(licks8(f, N, [(x + dx, y + 2, -math.pi / 2 + a + lean, l * k2, w * k, b, p, 2.0, 0, .08) for dx, a, l, w, b, p in ((-2, -.75, 11, 4.5, .6, 0), (0, 0, 16, 6, .2, 2), (2, .75, 11, 4.5, -.6, 4))], 3), 1.9 * blob(x, y, 4.2 * k, 3.6 * k))
    steps(lay, G, (.26, .46, .68, .94, 1.22), (FIRE[2], FIRE[4], FIRE[5], FIRE[6], FIRE[8]), soft=.28, speck=4, hole=5)


def area_cast(d, f):
    """0 embers rush to the hand she raises, 1-3 a flame catches on it and grows; 4 the arm comes down: the flame is flung to the ground beside her hand (the ring starts there); 5-8 the last of it burns out on her palm"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); x, y = area_hand(d, f); st.mark('emission', x, y)
    if f <= 2:
        tx, ty = area_hand(d, 3); U = area_rise(d.name)
        for i, (b, r) in enumerate(((-.9, 16), (.35, 19), (1.3, 14), (2.5, 15), (-2.1, 17))):
            q = (f + .35 + .12 * i) / 3; R0, R1 = r * (1 - q) + 3, r * (1 - q) * .55 + 2; a = b + d.ang + q
            if (math.cos(a) * (FX - tx) + math.sin(a) * (FY - 24 - ty)) > 0: a += math.pi                  # they come from the open air, never out of her body
            P = [(tx + math.cos(a) * R0, ty + math.sin(a) * R0 * .8), (tx + math.cos(a + .25) * R1, ty + math.sin(a + .25) * R1 * .8)]
            if any(U[int(round(v)), int(round(u))] and math.hypot(u - x, v - y) > 9 for u, v in P): continue
            lay.line([(tx + math.cos(a) * R0, ty + math.sin(a) * R0 * .8), (tx + math.cos(a + .25) * R1, ty + math.sin(a + .25) * R1 * .8)], FIRE[(6, 5, 6, 4, 5)[i]], 1)
    area_palm(lay, d, x, y, (0, .35, .70, 1.0, .62, .46, .30, .16, 0)[f], f)
    if f == 4:                                                         # the throw: a tongue that lies along the way from the hand to the ground, wide where it lands
        a0, way, bow = area_launch(d.name); P = area_throw(d, a0, bow); (x1, y1), (xp, yp) = P[-1], P[-6]; ang = math.atan2(yp - y1, xp - x1); ln = sum(math.dist(p, q) for p, q in zip(P, P[1:]))
        bend = math.atan2(P[0][1] - P[12][1], P[0][0] - P[12][0]) - math.atan2(P[12][1] - y1, P[12][0] - x1); bend = (bend + math.pi) % (2 * math.pi) - math.pi
        G = licks8(1, N, [(x1, y1, ang, ln * .96, 7.5, bend * .9, 1, 1.9, 0, .04)], 9, .3, .3, .9); burn(st.at(y1) if False else (st.front if y1 > FY else st.back), G, speck=4)
        st.mark('ring_start', x1, y1)
    if f <= 7: st.pool(x, y, (10, 12, 15, 18, 22, 16, 12, 9, 6)[f], area_WARM, (.10, .16, .24, .32, .30, .18, .10, .06, .03)[f])
    return st


@lru_cache(None)
def area_tongues():
    """the tongues that stand on the ring: [(angle on the ground, size, phase, bend, width)]. Three sizes, staggered, never evenly spaced"""
    r = np.random.default_rng(77); out = []
    for i in range(29): out.append(((i + r.uniform(-.38, .38)) / 29 * 2 * math.pi, (1.2, .62, .9, .5, 1.05, .74)[i % 6] * r.uniform(.85, 1.15), r.uniform(0, 6.3), r.uniform(-.45, .45), r.uniform(.85, 1.15)))
    return out


def area_flames(f, a0, way):
    """the ring at frame f: a thin burning line on the ground and open tongues on it that lick upward and lean a little outward. Each catches when the whirl passes it, grows, sways, tears off the ground (8-14) and dies as a sliver.
    -> heat behind her feet line, heat in front of it"""
    R = area_RR[f]; u = area_RU[f] if f < len(area_RU) else 1.0; B = np.zeros((H, W), np.float32); Fr = B.copy(); T = ([], [])
    for i, (ph_, sz, ph, bend, wd) in enumerate(area_tongues()):
        dl = ((ph_ - a0) * way) % (2 * math.pi); tb = dl / (2 * math.pi) * 3.3 - .4; age = f - tb
        if age < 0: continue
        grow = clamp(age / 1.6) ** .8; near = max(0, math.sin(ph_)); low_ = 1 - .25 * near * math.exp(-(math.cos(ph_) * R / 22) ** 2); x, y = area_oval(ph_, R); L = 2.2 * area_RL[f] * sz * grow * low_ * (1.25 if age < 1.2 and f < 4 else 1)
        td = 6.6 + 4.2 * (.5 + .5 * math.sin(ph_ * 2 + 1.3 + a0)) + .7 * ((i * 7) % 5) / 5; root = clamp((f - td + .6) / 2.8) * .55; L *= 1 - clamp((f - td) / 2.6) ** 1.1; hot = area_RH[f] + (.25 if age < 1 and f < 4 else 0)      # whole arcs die together, the ring breaks into pieces hot = RH[f] + (.25 if age < 1 and f < 4 else 0)
        if L * (1 - root) < 6.5: continue                                # too small to be a flame: it is gone, not a dot
        T[near > 0].append((x, y + 1 - 9 * root, -math.pi / 2 + .42 * math.cos(ph_) + .10 * bend, L, min((4.6 + 3.0 * sz) * wd * (.8 + .2 * grow), .5 * L + 1), bend * .7, ph + f * .9, hot + .18 + .5 * root, root, .06))
    for k in (0, 1):
        if T[k]: (B, Fr)[k][:] = licks8(f, N, T[k], 105 + k, .38, .22, .55)
    if area_RT[f] < .2:                                                     # the burning line on the ground under the tongues
        X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X); n = wavp(31, a * 48 / (2 * math.pi), f * .3, 48, 32); hd = np.exp(-(((a - a0) * way) % (2 * math.pi) - u * 2 * math.pi) ** 2 / .5) if f < 4 else 0; band = (1.35 - 2.2 * area_RT[f] + .5 * hd) - np.abs(r - R) / np.maximum(.9, 2.3 + .8 * n + 2.2 * hd) + .30 * n
        band = np.where(((a - a0) * way) % (2 * math.pi) <= u * 2 * math.pi, band, 0); band = np.clip(band, 0, 2) * (area_RH[f] / 1.5); band = np.where(band > .3, band, 0); far = Y < 0
        B = np.maximum(B, np.where(far, band, 0)); Fr = np.maximum(Fr, np.where(far, 0, band))
    return B, Fr


def area_ring(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); M = area_body(d.name); a0, way, bow = area_launch(d.name); R = area_RR[f]
    run = (a0, way, area_RU[f]) if f < len(area_RU) else None
    if f == 0: st.mark('ring_start', *area_oval(a0, R))
    B, Fr = area_flames(f, a0, way)
    M7 = area_body(d.name, 8); B[M7] = 0; Fr[M7] = 0; burn(st.back, B, speck=7); burn(st.front, Fr, speck=7)          # its dark rim then ends 6 px off her
    area_scar(st, f, M, a0, way)
    for i in range(10):                                                # the light the ring throws on the ground, under its flames only
        b = a0 + way * (i + .5) / 10 * 2 * math.pi
        if run is None or (i + .5) / 10 <= area_RU[f] + .05: x, y = area_oval(b, R); st.pool(x, y, 18, area_WARM, (.30, .32, .32, .30, .28, .26, .23, .20, .15, .09, 0, 0, 0, 0, 0)[f])
    P = [p for p in area_sparks(f, a0, way) if not M[int(round(p[1])), int(round(p[0]))]]; embers(st.debris, P, (FIRE[7], FIRE[6], FIRE[5], FIRE[4])); return st


def area_sparks(f, a0, way):
    """sparks that leave the ring as it blazes and tears: they rise, drift outward and cool"""
    out = []; r = np.random.default_rng(57)
    for i in range(16):
        b = a0 + way * r.uniform(0, 2 * math.pi); t0 = r.uniform(1, 9); life = r.uniform(4, 7); v = r.uniform(.8, 1.6); up = r.uniform(1.6, 2.8); age = f - t0
        if not 0 < age < life or (t0 < 4 and ((b - a0) * way) % (2 * math.pi) > area_RU[int(t0)] * 2 * math.pi): continue
        x, y = area_oval(b, area_RR[int(t0)] + 2 + v * age * 2.2); y -= 6 + up * age * (1 - .06 * age); out.append((x, y, math.cos(b) * v, -up * .9, age / life, 2 if i % 3 == 0 else 1))
    return out


def area_scar(st, f, M, a0, way):
    """burnt patches where the big tongues stood: separate, ragged, of different size, never a ring; they shrink away at the end"""
    if f < 2: return
    lay = st.ground; u = area_RU[f] if f < len(area_RU) else 1.0; k = (1, 1, 1, 1, 1, 1, 1, 1, .92, .82, .70, .56, .42, .28, .14)[f]
    for i, (ph_, sz, ph, bend, wd) in enumerate(area_tongues()):
        if sz < .8 or ((ph_ - a0) * way) % (2 * math.pi) > u * 2 * math.pi - .3: continue
        x, y = area_oval(ph_, area_RR[min(f, 6)] + .5); rx = (3.2 + 3.4 * sz) * k * min(1, (f - 1) / 3); m = (np.hypot((_gx - x) / max(.5, rx), (_gy - y) / max(.5, rx * .55)) + .35 * wavp(63 + i, _gx / 4, _gy / 4, 32, 32) < 1) & ~M
        lay.alpha = .30; lay.a[m] = 0; lay.put(m, hx('#2a1414'))
    lay.alpha = 1.0


def area_draw(d, phase, f): return area_cast(d, f) if phase == 'cast' else area_ring(d, f)


def area_timeline(d):
    E = []
    for j, (da, r) in enumerate(((12, 62), (168, 62), (-50, 66))):             # preview only: three slimes at the edge of the ring, off her
        b = math.radians(da); x, y = area_oval(b, r); E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(12)]
    return {'len': 222 + area_NR * 50 + 350, 'moments': [50, 150, 222, 272, 322, 372, 472, 622, 822], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E, 'clips': [{'part': 'cast', 'at': 0}, {'part': 'ring', 'at': 222}]}


def area_meta(d, phase):
    oval_ = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast':
        a0, way, bow = area_launch(d.name); x, y = area_oval(a0, area_RR[0])
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release', {'starts_part': 'ring'})], 'ring_start_offset_from_feet': [round(x - FX), round(y - FY)],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 the flame is flung from her hand to the ground: start the part ring then (222 ms after the cast).'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval_, 'events': [(0, 'release'), (3, 'full_reach'), (3, 'first_contact'), (3, 'damage_pulse'), (11, 'flames_out'), (14, 'ground_clear')],
            'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [3, 4]},
            'note': 'drawn for each direction: it starts where her flame lands (beside her hand) and whirls round her once (frames 0-3), so it closes on frame 3 (372 ms after the cast). The game hits after 60 ms; to match the picture let the hit come with full_reach. The ring leaves a gap round her silhouette (6 px), so it never lies on her.'}


VIEW['area'] = ((180, 128), lambda dn: (90, 84))
