"""FFF - Inferno. Tier 3 channelled spray, 138 px. From her outstretched hand shoots a stream of white-hot fire; where it meets the ground it rolls outward as a widening sea of flame that towers up into a crest, with black smoke, bursts and embers above it.
From the original: the rows of flowing flame (dark rim, orange tongues, white roots), the crest that grows along the way, the smoke lit red from below, the small fires it leaves behind."""
from fire8 import *

ID, NAME, TIER = 'FFF', 'Inferno', 3
N = 12                                                                # frames in one loop
PH = {'start': (12, 50, False), 'sustain': (N, 50, True), 'end': (13, 50, False), 'interrupt': (7, 50, False), 'residue': (N, 50, True), 'residue_end': (11, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH, HALF, FLOW = 138., .60, 96.                                    # px, half angle on the ground (tan), px the fire travels in one loop
LEAN = .26                                                            # how far the tips lean along the cast: the fire must not look longer than it burns
REL = -8                                                              # the stream leaves her hand 8 frames before the loop begins
TOP = {'N': 60, 'NE': 70, 'E': 82, 'SE': 74, 'S': 66, 'SW': 74, 'W': 82, 'NW': 70}      # how high the crest towers: less when it runs up or down the screen, so it never hides the room


def state(phase, f):
    """T = loop time, out = how far the fire has come, inn = where it has gone out behind, hot = heat, tall = height, root = torn off the ground"""
    if phase == 'start':
        T = f - 12; g = f - 4; out = 0 if g < 0 else (16, 44, 74, 100, 120, 132, 137, 138)[g]; return dict(T=T, out=out, inn=0, hot=1.0 if g >= 0 else 0, tall=(0, .35, .52, .68, .82, .94, 1.0, 1.0)[max(0, g)] if g >= 0 else 0, jet=g >= 0, root=0, rel=REL, stop=None, gather=clamp((f + 1) / 4) if f < 4 else 0)
    if phase == 'sustain': return dict(T=f, out=REACH, inn=0, hot=1.0, tall=1.0, jet=True, root=0, rel=None, stop=None, gather=0)
    if phase == 'end': inn = (14, 30, 47, 64, 80, 96, 111, 125, 137, 147, 160, 160, 160)[f]; return dict(T=f, out=REACH + min(8, f * 1.5), inn=inn, hot=(1, 1, 1, .98, .95, .9, .84, .74, .6, .4, 0, 0, 0)[f], tall=(1, 1, 1, .98, .94, .88, .8, .68, .52, .34, 0, 0, 0)[f], jet=False, root=clamp((f - 3) / 9), rel=None, stop=0, gather=0)
    if phase == 'interrupt': return dict(T=f, out=REACH, inn=(50, 84, 112, 134, 150, 160, 160)[f], hot=(.9, .78, .6, .4, 0, 0, 0)[f], tall=(.86, .66, .46, .28, 0, 0, 0)[f], jet=False, root=(.15, .35, .55, .75, 1, 1, 1)[f], rel=None, stop=0, gather=0)
    return None


def width(u): return 6 + np.clip(u, 0, 200) * HALF


def shape(d, s, x, y, far=1.0, soft=11):
    """height (0..1) and heat (0..1) of the fire over a ground point given in screen px"""
    u, v = d.inv(x, y); r = np.hypot(u, v); q = np.abs(v) / width(u); side = np.clip(1 - q ** 3, 0, 1) * (u > 4); k = np.clip(r / REACH, 0, 1.2)
    h = (.16 + .84 * np.clip((k - .12) / .70, 0, 1) ** 1.25) * np.clip((s['out'] * far - r) / soft + .25, 0, 1) ** .6 * side ** .7 * smooth(r, 28, 52)
    gone = np.clip((r - s['inn']) / 26 + .2, 0, 1) if s['inn'] else 1.0; return h * gone, side * gone, r


RAYS = (-.60, -.45, -.30, -.15, 0., .16, .33, .50)                     # east / west: the curtains fan out from her feet, far ones first


def fire(d, s):
    """-> [(ground y, heat field, number)]. Curtains of flame, far ones first.
    East, west: every curtain runs along its own ray of the cone. All others: curtains across the cone, which travel up or down the screen with the fire"""
    if s['hot'] <= 0: return []
    # every wave below runs a whole number of rounds per loop; % N only removes float rounding (measured: end and start differ by < .01 before it, a normal step is 1.8)
    T = s['T'] % N; w = T / N; out = []; Hm = TOP[d.name] * s['tall']; X = np.linspace(0, W - 1, W, dtype=np.float32); L = []
    if abs(d.dy) < .1: L = [(FY + 100 * t * K, i, lambda x, t=t: FY + np.abs(x - FX) * t * K) for i, t in enumerate(RAYS)]
    else:
        trip = FLOW * abs(d.dy); m = 5 if abs(d.dy) > .9 else 4; gap = trip / m; sg = 1 if d.dy > 0 else -1
        for k in range(-3, 13): y = FY + sg * (k * gap + trip * (w % 1.0)); L.append((y, k % m, lambda x, y=y: np.full(np.shape(x), y, np.float32)))      # after one loop curtain k stands where curtain k + m stood
    for y, i, line in L:
        h, side, r = shape(d, s, X, np.float32(line(X)), *(((.93, .84, 1.0, .88, .97, .86, .95, .82)[i], 26) if abs(d.dy) < .1 else ())); on = h * Hm > 1.5
        if not on.any(): continue
        a, b = np.flatnonzero(on)[[0, -1]]; mid = FX + (d.dx / d.dy * (y - FY) if abs(d.dy) > .1 else 0)
        base = lambda x, line=line, i=i, mid=mid: line(x) + 1.5 * wavp(61 + i * 7, (x - d.dx * FLOW * w) / (abs(d.dx) * FLOW / 8 if d.dx else 12), .5, 8 if d.dx else 32, 32) - (np.clip(d.dy * .0016 * (x - mid) ** 2, -14, 14) if abs(d.dy) > .1 else 0)
        hot = lambda x, side=side, r=r: s['hot'] * (1.95 - .42 * np.clip(np.interp(x, X, r) / REACH, 0, 1)) * np.interp(x, X, np.clip(side * 1.6, 0, 1))
        G = flamerow(T, N, float(a), float(b) + 1, base, lambda x, h=h: np.interp(x, X, h) * Hm, hot, d, LEAN * (1.25 if abs(d.dy) > .1 else 1), 11 + i * 13, 9.0, d.dx * FLOW, .85, .32, root=min(.95, s['root'] * 1.1), bend=.04 * d.dx, longest=1.45); out.append((y, G, i))
    return out


def crest(d, s):
    """big tongues that curl over at the front of the wall, and fireballs that burst out of it"""
    if s['hot'] <= .3: return []
    out = []; Hm = TOP[d.name] * s['tall']
    for i, age, life, r in cyc(s['T'], N, 7, 8, 21, s['rel'], s['stop']):
        k = age / life; th = (-.46, .30, -.14, .48, .02, -.34, .16)[i]; u = min(s['out'] - 6, (.60 + .26 * ((i * 3) % 4) / 3) * REACH + 22 * k); v = u * math.tan(th) * .95
        if u < max(30, s['inn']): continue
        x, y = d.P(u, v); e = math.sin(math.pi * min(1, k * 1.15 + .12)) ** .7; h = Hm * (u / REACH) ** 1.1; z = h * (.35 + .35 * k); L = h * (.62 + .22 * (i % 3) / 2) * e; out.append((y + 1, licks8(s['T'], N, [(x, y - z, -math.pi / 2 + d.dx * (.35 + .3 * k), L, L * .34, d.dx * .9 + (.5 if i % 2 else -.5) * (1 - abs(d.dx)), i * 1.7, 1.75 * s['hot'], clamp((k - .62) * 1.6), .10)], 60 + i, .34, .20, .55), i))
    return out


LAND = {'N': 96, 'NE': 88, 'NW': 88}                                     # where the stream strikes the ground, px from her feet; farther when it runs up the screen, else the raised hand would hide it


def jet(d, s):
    """the cast: out of her hand shoots a twisting stream of fire, white inside, that frays into tongues and widens until it strikes the ground"""
    if not s['jet']: return None
    T = s['T'] % N; w = T / N; land = LAND.get(d.name, 58); k = min(1, s['out'] / (land + 6)); x0, y0 = d.hand; x1, y1 = d.P(land, 0, 4); L = math.hypot(x1 - x0, y1 - y0) * k; a = math.atan2(y1 - y0, x1 - x0); n = int(L * 1.6) + 2
    q = np.linspace(0, 1, n, dtype=np.float32)[:, None]; c = np.linspace(-1, 1, 61, dtype=np.float32)[None]; ca, sa = math.cos(a), math.sin(a); wide = 19 if abs(d.dx) > .9 else 15
    half = 3.0 + wide * q ** 1.2; drop = 5 * np.sin(np.pi * q) * (abs(d.dx) > .5); wob = (1 + 3.2 * q) * np.sin(2 * math.pi * (q * 1.1 - w * 2)) * np.minimum(1, q * 4); edge = 1 + .42 * wavp(8, c * .7 + 9, q * 3 - w * 4, 32, 4) * np.minimum(1, q * 2)
    twist = .50 * np.sin(2 * math.pi * (q * 1.6 - w * 3) + c * 2.6) * np.minimum(1, q * 3); h = (1.72 - .62 * q) * (1 - .93 * np.abs(c) ** 1.5) + twist * (1 - np.abs(c) ** 3) * 1.05 + .75 * np.minimum(1, q * 2) * wavp(9, c * 2.2, q * 2.6 - w * 4, 32, 4) - 1.5 * np.clip((q - .72) / .28 + .6 * wavp(10, c * 1.6, q - w * 2, 32, 2), 0, 1) * (np.abs(c) + .45)
    o = c * half * edge + wob; G = splat(x0 + ca * L * q - sa * o, y0 + sa * L * q + ca * o - drop, np.clip(h, 0, 2)); fray = []
    for i in range(6):                                                   # tongues that peel off the stream on both sides and run along with it
        r = (i * N + 12 * T) % (6 * N) / (6 * N); sd = 1 if i % 2 else -1; e = math.sin(math.pi * r) ** .6; u = L * (.10 + .82 * r); o_ = sd * (2.2 + wide * r ** 1.2) * .80; dr = 5 * math.sin(math.pi * r) * (abs(d.dx) > .5)
        fray.append((x0 + ca * u - sa * o_, y0 + sa * u + ca * o_ - dr, a + sd * .55, (9 + 9 * r) * e * min(1, L / 34), (4.5 + 3.5 * r) * e, -sd * .7, i * 1.1, 1.45, 0, .10))
    return np.maximum(G, licks8(T, N, fray, 70, .30, .20, .6))


def palms(st, d, T, k=1.0):
    """white-hot fire that burns on the casting hand: this is where the spell comes from"""
    lay = st.cast_back if d.away else st.cast; a = math.atan2(d.dy * K, d.dx)
    for j, (x, y) in enumerate(d.hands):
        back = a + math.pi; L = [(x + math.cos(a) * 2, y + math.sin(a) * 2, back + b + (-.35 if abs(d.dx) > .5 and b == 0 else 0) * np.sign(d.dx or 1) * -1, l * k, wd * k, c, p + j * 1.3, 1.95, 0, .1) for b, l, wd, c, p in ((-.95, 9, 5, -.5, 0), (0, 10, 7, 0, 2), (.95, 9, 5, .5, 4))]
        burn(lay, np.maximum(licks8(T, N, L, 5 + j), 2.0 * blob(x + math.cos(a), y + math.sin(a), 4.6 * k, 4.4 * k))); st.pool(x, y, 15 * k + 3, (255, 150, 60), .34 * k)


def smokefield(d, s):
    """black smoke that tears itself off the back of the fire and rises"""
    G = np.zeros((H, W), np.float32); Hm = TOP[d.name]; w = s['T'] / N
    for i, age, life, r in cyc(s['T'], N, 22, (13, 18), 33, s['rel'], s['stop']):
        k = age / life; u = r.uniform(.42, .98) * REACH; v = (r.uniform(-.95, .45) if d.dx >= 0 else r.uniform(-.45, .95)) * width(u) * .85; on = clamp((s['out'] - u - 40 * max(0, 1 - s['out'] / REACH) ** .5) / 18)
        if on <= 0: continue
        x, y = d.P(u + 12 * k, v); z = Hm * (u / REACH) * .74 + 40 * k ** .8; R_ = r.uniform(11, 17) * (.75 + .65 * k) * (.4 + .6 * on); G += blob(x + 5 * math.sin(age * .4 + i), y - z, R_ * 1.35, R_) * .85 * min(1, 1.7 * (1 - k)) * min(1, age / 2 + .2)
    G = np.clip(G, 0, 1.25); up = _gy / 13 + w * 4; wx = wavp(91, _gx / 14, up, 32, 4) * 5; wy = wavp(92, _gx / 14, up, 32, 4) * 4; G = cv2.remap(G, _gx.astype(np.float32) + wx, _gy.astype(np.float32) + wy, cv2.INTER_LINEAR)
    return np.where(G < .12, 0, np.clip(G - .20 - .20 * wavp(93, _gx / 9, _gy / 8 + w * 6, 32, 6) - .10 * wavp(94, _gx / 5, _gy / 5 + w * 10, 32, 10), 0, 1))


def sparks(d, s, seed=41, n=16):
    out = []
    for i, age, life, r in cyc(s['T'], N, n, (8, 13), seed, s['rel'], s['stop']):
        u = r.uniform(.30, 1.0) * REACH; v = r.uniform(-.8, .8) * width(u)
        if u > s['out']: continue
        vz, vu, ph = r.uniform(3.2, 6.0), r.uniform(.5, 3.0), r.uniform(0, 6.3); D = lambda a: (1 - .93 ** a) / .07; x, y = d.P(u + vu * D(age), v, 8 + vz * D(age)); x += 2.4 * math.sin(ph + age * .55); out.append((x, y, d.dx * vu, d.dy * vu - vz * .93 ** age, age / life, 2 if i % 3 == 0 else 1))
    return out


# ------------------------------------------------------------------------------------------------ what stays on the ground
SPOTS = ((58, -14, 9), (74, 22, 11), (92, -34, 12), (100, 8, 14), (116, 44, 10), (124, -18, 13), (128, 20, 10), (84, -4, 8))


def burnt(d):
    u, v = d.field(); r = np.hypot(u, v); n = lumpy(71, 30, 3); q = np.abs(v) / width(u); e = np.minimum((1 - q) * .62, (REACH - 2 - r) / 60) * 1.0 + .16 * n; return np.where((u > 22) & (r > 30 + 8 * n) & (q < 1.12), e, -1), r, lumpy(72, 13, 2)


def scorch(st, d, out=REACH, fade=0.0):
    """the burnt ground: two flat tones, ragged edge, unburnt islands"""
    e, r, n = burnt(d); m = (r < out - 4 + 6 * n); lay = st.ground
    for lv, a, c in ((.02, .34, '#241018'), (.15, .56, '#1a0b14')):
        a = a * (1 - fade)
        if a < .05: continue
        k = cv2.medianBlur((m & (e + .10 * n > lv + fade * .25)).astype(np.uint8), 5).astype(bool); k &= ~lay.on() if lv < .1 else True; lay.alpha = a; lay.a[k] = 0; lay.put(k, hx(c))
    lay.alpha = 1.0


def coals(st, d, T, size, seed=3):
    """small fires and glowing embers that stay: layer residue"""
    for i, (u, v, L) in enumerate(SPOTS):
        k = size(i)
        if k <= .15: continue
        x, y = d.P(u, v); G = tuft(T, N, x, y, L * k, i, 1.65)
        if G is not None: burn(st.residue, G); st.pool(x, y, 17 * k + 4, (255, 118, 40), .20 * k)


def glow(st, d, s):
    k = s['hot'] * (.94 + .06 * math.sin(2 * math.pi * s['T'] / 4))
    if k <= 0: return
    for u, r, a in ((34, 40, .30), (74, 66, .32), (112, 84, .32)):
        if s['inn'] < u + 20 and s['out'] > u - 10: x, y = d.P(u); st.pool(x, y, r * (.5 + .5 * s['tall']), (255, 112, 34), a * k)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); st.mark('max_reach', *d.P(REACH))
    if phase.startswith('residue'):
        k = 0 if phase == 'residue' else clamp((f + 1) / 11); scorch(st, d, 999, k); coals(st, d, f, lambda i: max(0, 1 - k * (1.2 + .12 * (i % 4)))); return st
    s = state(phase, f); T = s['T']
    if s['gather']: gather(st, d, f, s['gather'])
    F_ = fire(d, s); J = jet(d, s); C = crest(d, s); S_ = smokefield(d, s); allf = np.maximum.reduce([g for _, g, _ in F_]) if F_ else None
    if s['out'] > 30: scorch(st, d, s['out'])
    if phase in ('end', 'interrupt'): coals(st, d, f, lambda i: clamp((s['inn'] - SPOTS[i][0] - 6) / 40))
    glow(st, d, s); items = []
    if S_.max() > .2: far = min(F_, key=lambda q: q[0])[0] - 1 if F_ else d.P(110)[1]; far = far if d.near or d.away else FY - 60; items.append((far, lambda: smoke(st.back if not d.near else st.front, S_, allf)))
    order = sorted(F_, key=lambda q: q[0]); n_ = len(order)
    for j, (y, G, i) in enumerate(order): items.append((y, lambda y=y, G=G, j=j: burn(st.at(y), G, (DEEPER if j == 0 and n_ > 4 else DEEP if j <= 1 and n_ > 3 else None))))
    for y, G, i in C: items.append((y, lambda y=y, G=G: burn(st.at(y), G)))
    if J is not None: yj = FY - 1 if d.away else FY + (3 if not d.near else 12); items.append((yj, lambda: burn(st.back if d.away else st.front, J)))
    depth(items)
    if s['jet']: palms(st, d, T)
    embers(st.debris, sparks(d, s)); return st


def gather(st, d, f, k):
    """embers are pulled into her hand as it thrusts forward; fire catches on it (the hand arrives at frame 2)"""
    lay = st.cast_back if d.away else st.cast
    for j, (x0, y0) in enumerate(d.hands):
        R = np.random.default_rng(9 + j)
        for i in range(11 if len(d.hands) == 1 else 7):
            a, r0, o = R.uniform(0, 6.28), R.uniform(18, 32), R.uniform(0, 2); t = (f - o) / 3.2
            if 0 <= t < 1: r = r0 * (1 - t) ** 1.3 + 2; x, y = x0 + math.cos(a + t) * r, y0 + math.sin(a + t) * r * .8; lay.line([(x, y), (x + math.cos(a + t) * 4 * (1 - t) + 1, y + math.sin(a + t) * 3 * (1 - t))], FIRE[5 if i % 2 else 4], 1)
    if f >= 2: palms(st, d, f, (.6, .9)[min(1, f - 2)])
    st.pool(FX, FY, 26 + 16 * k, (255, 120, 40), .22 * k)


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area_draw(d, phase, f)


def meta(anim, d, phase):
    """what the metadata says beyond what the exporter measures itself"""
    if anim == 'area': return area_meta(d, phase)
    ev = {'start': [(4, 'release'), (5, 'first_contact'), (11, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (4, 'damage_pulse'), (8, 'damage_pulse')], 'end': [(0, 'emission_stops'), (10, 'flames_out')], 'interrupt': [(0, 'emission_stops'), (4, 'flames_out')], 'residue': [], 'residue_end': [(10, 'ground_clear')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': round(float(width(REACH * .86))), 'angle_degrees': round(2 * math.degrees(math.atan(HALF)))}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]}


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    return {'len': 3600, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (2000, 'idle')], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 600, 'until': 1800}, {'part': 'end', 'at': 1800}, {'part': 'residue', 'at': 2450, 'until': 3050}, {'part': 'residue_end', 'at': 3050}]}


# ================================================================================================ AREA: the burst and four fire tornadoes
# The game (element_caster.gd cast_area, mayhem_wave.gd): tier 3, radius 104 px, four stages (26, 52, 78, 104 px). Her pose cast_area: the arm goes up (0-3), comes down on frame 4 (222 ms).
# Story, as in the original: embers pour into her raised hand while a sunburst of curved flame blades turns on the ground round her; she slams the fireball down beside her hand;
# a ragged wave of flame bursts out to the edge (tongues of every height and lean, with gaps between); out of it four fire tornadoes rise, wander outward on opening curves,
# spin, throw black smoke off their tops and collapse; they leave winding burnt tracks and small fires.
# Parts: cast and burst are drawn for each direction (they pass close to her); the four tornadoes are separate parts that move (their path is in the metadata), smoke and scorch lie round her ('any').
# All new names start with area_.
from poses import load as area_pose
from flame import wav as area_wav
from sim import SMOKE as area_SMK

area_R = 104
area_THRUST = [50, 50, 50, 72]
area_NB, area_NT, area_NS, area_NC = 9, 20, 26, 40                    # frames: burst, each tornado, smoke, scorch
area_TT, area_TS = 322, 622                                            # ms after the cast: the tornadoes rise (burst frame 2), the smoke begins
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'burst': (area_NB, 50, False), **{f'tornado_{i}': (area_NT, 50, False, 'any') for i in range(4)},
           'smoke': (area_NS, 50, False, 'any'), 'scorch': (area_NC, 50, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'fire_tornadoes', 'body': 'cast_hold'}
area_HANDS = {'N': ((-7, -42), (-8, -45), (-8, -45)), 'NE': ((21, -30), (15, -38), (15, -38)), 'E': ((15, -19), (18, -27), (14, -38)), 'SE': ((18, -33), (14, -42), (14, -42)),
              'S': ((10, -31), (8, -29), (8, -29)), 'SW': ((-16, -33), (-13, -42), (-13, -42)), 'W': ((-14, -40), (-13, -44), (-12, -44)), 'NW': ((-20, -30), (-13, -41), (-13, -41))}
area_WARM = (255, 108, 34)
#             the burst wave: radius, tongue length, heat
area_BR = (18, 34, 52, 70, 86, 98, 106, 110, 112)
area_BL = (10, 15, 19, 21, 20, 17, 13, 9, 5.5)
area_BH = (2.0, 2.0, 1.95, 1.85, 1.7, 1.5, 1.25, 1.0, .75)
#             the tornadoes by age (frames): height, heat, torn off the ground, distance from her feet (ground px)
area_HT = (14, 29, 43, 59, 73, 85, 95, 102, 107, 110, 111, 111, 110, 109, 107, 105, 103, 101, 99, 97)
area_HO = (2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 1.95, 1.95, 1.9, 1.85, 1.75, 1.6, 1.42, 1.2, .95, .68, .40, .2, .05)
area_RO = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .04, .14, .28, .44, .60, .76, .9, 1.0)
area_RT = (50, 57, 64, 70, 76, 81, 86, 90, 94, 97, 100, 102, 104, 106, 107.5, 109, 110, 111, 112, 113)
area_PATH = ((10, 38), (170, 142), (192, 240), (348, 300))             # each tornado: angle on the ground where it rises and where it ends (0 = right, 90 = toward the viewer); never in front of her or behind her
area_FAR = (1.0, 1.0, .76, .76)                                        # the two behind her line are lower, so they never tower over the room


def area_hand(d, f):
    if f >= 4: return d.hand
    p = area_HANDS[d.name][max(0, f - 1)]; return FX + p[0], FY + p[1]


@lru_cache(None)
def area_body(dn, grow=6, frames=None):
    """her silhouette (cast_area from frame 4, cast_hold, idle; frames='rise': cast_area 0-3; dn='all': every direction), grown by `grow` px"""
    if dn == 'all': return np.logical_or.reduce([area_body(q, grow, frames) for q in DIRS])
    m = np.zeros((H, W), np.uint8)
    for anim, sl in ((('cast_area', slice(0, 4)),) if frames == 'rise' else (('cast_area', slice(4, None)), ('cast_hold', slice(None)), ('idle', slice(None)))):
        for a in area_pose(anim, dn)[sl]: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = 1
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0 if grow else m > 0


def area_oval(a, r): return FX + math.cos(a) * r, FY + math.sin(a) * r * K


def area_path(i, age):
    """foot of tornado i at its age (frames, may be fractional) -> x, y, angle"""
    g = min(max(age, 0), area_NT - 1); k = int(min(g, area_NT - 2)); u = g - k; r = area_RT[k] + (area_RT[k + 1] - area_RT[k]) * u
    a0, a1 = area_PATH[i]; a = math.radians(a0 + (a1 - a0) * (min(1, g / 16) ** 1.2 if i < 2 else min(1, g / 10) ** .8)); x, y = area_oval(a, r); return x, y, a      # the two in front swing slowly, the two behind quickly round to the back


# ------------------------------------------------------------------------------------------------ cast
def area_sigil(lay, f, k, ph=0.0):
    """a sunburst lying on the sand round her: curved blades of flame, long and short, turning; it leaves her feet clear (from 18 px). ph = how far it is turned: set by where she will slam the fire down"""
    if k <= .02: return
    X, Y = _gx - FX, (_gy - FY) / K; rho = np.hypot(X, Y); th = np.arctan2(Y, X); R = 42; q = rho / R; a = th - f * .16 + 1.25 * q + ph; G = np.zeros((H, W), np.float32)
    for n, r0, r1, w, o in ((9, .50, 1.18, .40, 0.0), (9, .50, .88, .26, .5)):
        p = np.abs(((a * n / (2 * np.pi) + o) % 1) - .5); s_ = np.clip((q - r0) / (r1 - r0), 0, 1); e = w * (1 - s_) ** .8 * np.clip(s_ / .06, 0, 1) ** .5 - p; G = np.maximum(G, np.where((q > r0) & (q < r1), np.clip(e * 4.2 + .15 - .30 * s_, 0, 1.3), 0))
    G = np.maximum(G, np.clip(1 - np.abs(q - .47) / .05, 0, 1) * .9); burn(lay, G * min(1, .35 + .75 * k) * (1.12 if k >= 1 else 1), soft=.5)


def area_palm(lay, d, x, y, k, f, cut=None):
    """the fireball on her palm: five tongues round a white-hot heart"""
    if k <= .05: return
    lean = (.30 if x > FX + 2 else -.30 if x < FX - 2 else 0) * (1.6 if d.near else 1); k2 = k * (.70 if d.name == 'S' else 1)
    G = np.maximum(licks8(f, N, [(x + dx, y + 2, -math.pi / 2 + a + lean, l * k2, w * k, b, p, 2.0, 0, .08) for dx, a, l, w, b, p in
                                 ((-3, -1.05, 10, 4.5, .7, 0), (-1.5, -.5, 14, 5.5, .5, 1), (0, .05, 19, 7, .2, 2), (1.5, .6, 14, 5.5, -.5, 3), (3, 1.1, 10, 4.5, -.7, 4))], 3), 2.1 * blob(x, y, 5.4 * k, 4.8 * k))
    if cut is not None: G[cut & ((_gx - x) ** 2 + (_gy - y) ** 2 > 81)] = 0
    steps(lay, G, (.26, .46, .68, .94, 1.22), (FIRE[2], FIRE[4], FIRE[5], FIRE[6], FIRE[8]), soft=.28, speck=4, hole=5)


def area_drive(d, a, bow=9, n=24):
    hx_, hy = d.hand; x1, y1 = area_oval(a, area_BR[0] + 4); mx, my = (hx_ + x1) / 2, (hy + y1) / 2; ox, oy = mx - FX, my - (FY - 22); l = math.hypot(ox, oy) + 1e-6; cx, cy = mx + ox / l * bow, my + oy / l * bow
    s_ = np.linspace(0, 1, n); return [((1 - t) ** 2 * hx_ + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * hy + 2 * t * (1 - t) * cy + t * t * y1) for t in s_]


@lru_cache(None)
def area_land(dn):
    d = Dir(dn); D = cv2.distanceTransform((~area_body(dn, 0)).astype(np.uint8), cv2.DIST_L2, 5); hx_, hy = d.hand; best = None
    for deg, bow in ((g, b) for g in range(0, 360, 5) for b in (9, 13, 17, 21)):
        a = math.radians(deg); x, y = area_oval(a, area_BR[0] + 4); P = area_drive(d, a, bow); far = [p for p in P if math.hypot(p[0] - hx_, p[1] - hy) > 9]
        c = math.hypot(x - hx_, y - hy) + 6 * sum(max(0, 12.5 - D[int(round(q)), int(round(p))]) for p, q in far) + .3 * (bow - 9)
        if best is None or c < best[0]: best = (c, a, bow)
    return best[1], best[2]


def area_cast(d, f):
    """0-3 embers pour into the hand she raises, a fireball swells on it, a sunburst of flame blades turns on the ground; 4 she slams it down beside her hand (the burst starts); 5-8 the last of it burns out"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); x, y = area_hand(d, f); st.mark('emission', x, y)
    if f <= 3:
        tx, ty = area_hand(d, 3); U = area_body(d.name, 6, 'rise'); R_ = np.random.default_rng(23)
        for i in range(14):
            b, r, o = R_.uniform(0, 2 * math.pi), R_.uniform(18, 30), R_.uniform(-1.2, 1.4); q = (f - o) / 2.6
            if not 0 <= q < 1: continue
            if (math.cos(b) * (FX - tx) + math.sin(b) * (FY - 24 - ty)) > 0: b += math.pi
            P = []
            for v in (q, max(0, q - .16)): rr = r * (1 - v ** 1.4) + 2; P.append((tx + math.cos(b + 1.3 * v) * rr, ty + math.sin(b + 1.3 * v) * rr * .8))
            if any(U[int(round(v)), int(round(u))] and math.hypot(u - x, v - y) > 9 for u, v in P): continue
            lay.line([P[1], P[0]], FIRE[6] if q > .55 else FIRE[5] if q > .25 else FIRE[4], 2 if i % 4 == 0 else 1)
    area_palm(lay, d, x, y, (0, .50, .95, 1.35, .70, .50, .34, .18, 0)[f], f, area_body(d.name, 6, 'rise') if f < 4 else area_body(d.name))
    area_sigil(st.ground, f, (.25, .55, .85, 1.0, 1.0, 0, 0, 0, 0)[f], area_land(d.name)[0] - area_land('E')[0])
    if f == 4:                                                         # slammed down: a fat tongue from her hand into the ground beside it
        a0, bow = area_land(d.name); P = area_drive(d, a0, bow); (x1, y1), (xp, yp) = P[-1], P[-6]; ang = math.atan2(yp - y1, xp - x1); ln = sum(math.dist(p, q) for p, q in zip(P, P[1:]))
        bend = math.atan2(P[0][1] - P[12][1], P[0][0] - P[12][0]) - math.atan2(P[12][1] - y1, P[12][0] - x1); bend = (bend + math.pi) % (2 * math.pi) - math.pi
        G = licks8(1, N, [(x1, y1, ang, ln * .96, 10, bend * .9, 1, 2.0, 0, .04)], 9, .3, .3, .9); G[area_body(d.name, 6) & ((_gx - d.hand[0]) ** 2 + (_gy - d.hand[1]) ** 2 > 81)] = 0
        burn(st.front if y1 > FY else st.back, G, speck=4); st.mark('burst_start', x1, y1)
    st.pool(FX, FY, 30 + 30 * min(1, f / 3), area_WARM, (.10, .16, .22, .28, .24, .12, .06, .02, 0)[f])
    if f <= 7: st.pool(x, y, (12, 15, 19, 24, 28, 20, 14, 9, 6)[f], area_WARM, (.14, .22, .30, .38, .34, .22, .12, .07, .03)[f])
    return st


# ------------------------------------------------------------------------------------------------ the burst
@lru_cache(None)
def area_btongues():
    """the tongues of the burst wave: (angle, size, phase, bend, width, lean). Sizes from a stub to a giant, in clumps, with gaps"""
    r = np.random.default_rng(311); out = []
    for i in range(46):
        a = (i + r.uniform(-.42, .42)) / 46 * 2 * math.pi; clump = .55 + .45 * math.sin(a * 3 + 1.1) * math.sin(a * 2 - .4) + .25 * math.sin(a * 5 + 2.0)
        if r.uniform() < .2 or clump < .25: continue                    # gaps: open floor between the clumps
        sz = (1.45, .40, 1.0, .28, 1.25, .55, .80, .34)[i % 8] * r.uniform(.8, 1.2) * max(.35, clump)
        out.append((a, sz, r.uniform(0, 6.3), r.uniform(-.5, .5), r.uniform(.8, 1.2), r.uniform(-.55, .55)))
    return out


def area_burst(d, f):
    """the wave of flame from the slam: ragged tongues of every height and lean race out to the edge, open floor between the clumps; frames 5-8 they sink and die"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); R = area_BR[f]; T = ([], [])
    for i, (a, sz, ph, bend, wd, lean) in enumerate(area_btongues()):
        near = max(0, math.sin(a)); x, y = area_oval(a, R); td = 4.6 + 2.6 * ((i * 7) % 9) / 9; lift = clamp((f - td + .5) / 2.4) * .6
        L = 2.2 * area_BL[f] * sz * (1 - .62 * near * math.exp(-(math.cos(a) * R / 30) ** 2)) * (1 - clamp((f - td) / 2.2) ** 1.1) * (1.1 if near == 0 else 1)
        if L * (1 - lift) < 9 or (f <= 2 and sz < .6): continue           # near her, only the big ones: open floor between them
        T[near > 0].append((x, y + 1 - 8 * lift, -math.pi / 2 + .55 * math.cos(a) + lean, L, min((5 + 4 * sz) * wd, .55 * L + 1) * min(1, .45 + R / 90), bend, ph + f * .9, area_BH[f] + .1 + .5 * lift, lift, .06))
    M = area_body(d.name); M8 = area_body(d.name, 8)
    for k, lay in ((0, st.back), (1, st.front)):
        if T[k]: G = licks8(f, N, T[k], 121 + k, .42, .24, .5); G[M8] = 0; burn(lay, G, speck=7)
    if f >= 1:                                                         # the floor it has swept glows and scorches a little, in patches
        X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); n = lumpy(331, 26, 2); m = (r > 22 + 6 * n) & (r < R - 6 + 8 * n) & (n > -.25) & ~M; lay = st.ground; lay.alpha = .22 * (1 - clamp((f - 5) / 4)); lay.put(m, hx('#3a1a16')); lay.alpha = 1.0
    for a, sz, *_ in area_btongues():                                 # light only under the big tongues: patches, never a ring of light
        if sz > .95: x, y = area_oval(a, R); st.pool(x, y, 12 + 10 * sz, area_WARM, (.20, .26, .28, .26, .24, .20, .14, .09, .04)[f] * min(1.3, sz))
    if f in (1, 2):                                                    # one flash as the wave tears out, in patches with the clumps (layer flash, may be left out)
        X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); th = np.arctan2(Y, X); cl = .55 + .45 * np.sin(th * 3 + 1.1) * np.sin(th * 2 - .4) + .25 * np.sin(th * 5 + 2.0)
        q = np.clip(1 - np.abs(r - R + 4) / 18, 0, 1) * np.clip(cl * 1.3 - .2, 0, 1) * (1.0 if f == 1 else .5) * ~M
        for lv, c in ((.15, (70, 26, 8)), (.40, (140, 60, 18)), (.70, (210, 120, 44))): st.flash.put(cv2.medianBlur((q > lv).astype(np.uint8), 5).astype(bool), c)
    P = []; r_ = np.random.default_rng(57)
    for i in range(26):
        b = r_.uniform(0, 2 * math.pi); t0 = r_.uniform(0, 4); life = r_.uniform(3, 5); v = r_.uniform(1.5, 3); up = r_.uniform(2.5, 4.5); age = f - t0
        if not 0 < age < life: continue
        x, y = area_oval(b, area_BR[int(t0)] + v * age * 4); y -= 8 + up * age * (1 - .08 * age)
        if not M[int(round(y)), int(round(x))]: P.append((x, y, math.cos(b) * v * 1.5, -up, age / life, 2 if i % 3 == 0 else 1))
    embers(st.debris, P, (FIRE[7], FIRE[6], FIRE[5], FIRE[4])); return st


# ------------------------------------------------------------------------------------------------ the tornadoes
def area_twister(f, x, y, Hh, r0, r1, hot=1.9, seed=5, spin=.95, root=0.0, sway=9.0, arms=2, turns=2.1, lead=0.0):
    """a fire tornado (from the original collection): burning ribbons wind up a funnel (r0 at the foot, r1 at the top); flames stand on every ribbon and lean outward and along the spin, so each turn overlaps the next like a tier. -> far side, near side"""
    A = np.zeros((H, W), np.float32); B = A.copy(); pitch = Hh / (turns * arms)
    for i in range(arms):
        m = int((r0 + r1) * 3.4 * turns) + 60; t = np.linspace(0, 1, m, dtype=np.float32)[None]; q = np.linspace(-.10, 1.5, int(pitch * 2.4) + 8, dtype=np.float32)[:, None]; th = i * 2 * np.pi / arms + 2 * np.pi * turns * t ** .85 - spin * f; tt = t
        R_ = r0 + (r1 - r0) * tt ** 1.5; L = pitch * (.55 + .95 * tt) * np.clip(t / .06, 0, 1) ** .5 * np.clip((1 - t) / .16, 0, 1) ** .6; n1 = area_wav(seed + i, th * 32 / 6.2832 * .75 + t * 9, q * .35 - f * .12); n2 = area_wav(seed + i + 7, th * 32 / 6.2832 * 1.5, q * 1.1 - f * .42)
        rr = np.clip(.62 + .40 * np.exp(.8 * n1) - .25, .35, 1.5); qq = np.maximum(q, 0) / rr
        h = (hot - .42 * tt) * np.clip(1 + q * 9, 0, 1) - (max(hot, 1.0) - .12) * np.clip(qq, 0, 3) ** .85 + .26 * n2 * np.clip(qq, .1, 1.2) - .22 * np.abs(np.cos(th)) ** 4
        if root > 0: h = h - 2.6 * np.clip((root * 1.25 - t) / .2 + .3 * n1, 0, 1)
        ax = sway * np.sin(tt * 3.4 - f * .40 + seed) * tt ** .9 + lead * tt ** 1.5; out = R_ + (.50 * q + .28 * q * q) * L; tw_ = th - .34 * q * L / np.maximum(R_, 8)
        X = x + ax + out * np.cos(tw_); Y = y - Hh * .90 * tt + out * np.sin(tw_) * .34 - .80 * L * q; near = np.broadcast_to(np.sin(tw_) > -.12, h.shape); X, Y = np.broadcast_arrays(X, Y)
        A = np.maximum(A, splat(X, Y, np.clip(h - .50, 0, 2), ~near)); B = np.maximum(B, splat(X, Y, np.clip(h, 0, 2), near))
    return A, B


def area_core(f, x, y, Hh, r0, r1, hot, seed, root, sway, lead):
    """the solid burning body inside the ribbons: a funnel, widest at the top, yellow-orange on the lit left, deep red on the shaded right, licking upward"""
    t = np.clip((y - _gy) / max(Hh * .90, 1), -1, 2); tt = np.clip(t, 0, 1); ax = sway * np.sin(tt * 3.4 - f * .40 + seed) * tt ** .9 + lead * tt ** 1.5
    R_ = (r0 + (r1 - r0) * tt ** 1.5) * .86 * (1 + .14 * wavp(seed + 40, _gx / 5, _gy / 4 + f * 1.4, 32, 6)); u = (_gx - x - ax) / np.maximum(R_, 2)
    n = wavp(seed + 41, _gx / 6, _gy / 7 + f * 1.1, 32, 6); h = (hot / 2) * (1.30 - .80 * u + .22 * n) * np.clip((1 - np.abs(u)) * 3, 0, 1) * np.clip(t / .05, 0, 1) * np.clip((1.0 - t) / .08 + .4 * n, 0, 1)
    if root > 0: h = h * (1 - np.clip((root * 1.25 - t) / .2 + .3 * n, 0, 1))
    return np.where(np.abs(u) < 1, np.maximum(h, 0), 0).astype(np.float32)


def area_tornado(i, g):
    """tornado i at its age g: it rises out of the burst, grows to ~110 px, spins and wanders outward; from age 12 it is torn off the ground and collapses. Drawn on the spot of its foot (anchor tornado_foot)"""
    st = Stage(); x, y, a = area_path(i, g); st.mark('tornado_foot', x, y); st.mark('caster_feet', FX, FY); Hh = area_HT[g] * area_FAR[i]
    T = g + i * 3 + area_TT // 50; r0, r1, sw, ld = 3.5 + Hh * .035, (7 + Hh * .24) * (1 if g < 13 else 1 + .03 * (g - 13)), 2 + Hh * .05, 7 * (1 if math.cos(a) > 0 else -1)
    A, B = area_twister(T, x, y, Hh, r0, r1, area_HO[g], 5 + 9 * i, .95, area_RO[g], sw, 2, 2.8, ld)
    lay = st.front if y > FY else st.back; burn(lay, A, DEEP); burn(lay, area_core(T, x, y, Hh, r0, r1, area_HO[g], 5 + 9 * i, area_RO[g], sw, ld), speck=5); burn(lay, B)
    st.pool(x, y, 14 + Hh * .3, area_WARM, (.42 if g < 14 else .42 * (1 - (g - 13) / 7)))
    P = []; r_ = np.random.default_rng(71 + i)
    for j in range(40):
        t0 = r_.uniform(2, 17); life = r_.uniform(4, 7); age = g - t0
        if not 0 < age < life: continue
        h0 = r_.uniform(.3, .9) * area_HT[int(t0)] * area_FAR[i]; b = r_.uniform(0, 2 * math.pi); v = r_.uniform(1.5, 3); P.append((x + math.cos(b) * (8 + v * age * 2.4), y - h0 - age * 2.6, math.cos(b) * v, -1.5, age / life, 2 if j % 3 == 0 else 1))
    embers(st.debris, P, (FIRE[7], FIRE[6], FIRE[5], FIRE[4])); return st


# ------------------------------------------------------------------------------------------------ smoke and scorch (round her, 'any')
def area_smokefield(s):
    """black smoke thrown off the tops of the tornadoes (from their age 6 to 14): it spreads in a broad sheet, drifts outward and up, tears into rags and is gone soon after they collapse.
    s = frame of the part smoke (age 6 + s) -> smoke field, glow below and inside it (for the red patches)"""
    G = np.zeros((H, W), np.float32); Fb = G.copy(); t = s + 6
    for i in range(4):
        if t < area_NT - 4: x, y, a = area_path(i, t); Hh = area_HT[int(t)] * area_FAR[i]; Fb = np.maximum(Fb, blob(x + 7 * np.sign(math.cos(a)), y - Hh * .82, 18, 12) * area_HO[int(t)] / 2)
        for e in np.arange(6, 14.5, .5):
            k = t - e; life = 8.0
            if not 0 <= k < life: continue
            x, y, a = area_path(i, e); Hh = area_HT[int(e)] * area_FAR[i]; x += (7 * (1 if math.cos(a) > 0 else -1)) + math.cos(a) * 4.0 * k + 3 * math.sin(e * 2.1 + i + k * .4); y += -Hh * .88 - 1.8 * k ** 1.05
            R_ = (10 + 2.3 * k) * (.85 + .3 * math.sin(e * 3.3 + i)); G += blob(x, y, R_ * 1.5, R_ * .9) * .44 * min(1, 1.3 * (1 - k / life)) * min(1, k / 1.5 + .35)
    w = t / 6; G = np.clip(G, 0, 1.3) * clamp((area_NS + 2 - t) / 9) * (.74 + .34 * wavp(95, _gx / 8, _gy / 7 + w * 3, 32, 4)) * .95
    up = _gy / 13 + w * 4; wx = wavp(91, _gx / 14, up, 32, 4) * 7; wy = wavp(92, _gx / 14, up, 32, 4) * 5; G = cv2.remap(G, _gx.astype(np.float32) + wx, _gy.astype(np.float32) + wy, cv2.INTER_LINEAR)
    G = np.where(G < .10, 0, np.clip(G - .12 - .20 * wavp(93, _gx / 8, _gy / 7 + w * 6, 32, 6) - .08 * wavp(94, _gx / 3.5, _gy / 3.5 + w * 10, 32, 10), 0, 1))
    Fb = np.maximum(Fb, 1.0 * (wavp(96, _gx / 9, _gy / 8 + w * 2, 32, 4) > .30) * (G > .35) * clamp((17 - t) / 6)); G[area_body('all', 8)] = 0; return G, Fb


def area_smoke(s):
    st = Stage(); st.mark('caster_feet', FX, FY); G, Fb = area_smokefield(s)
    smoke(st.back, G, Fb if Fb.max() > .05 else None, area_SMK[:4], cut=.14, soft=.9); return st


@lru_cache(None)
def area_trackfield():
    """distance (ground px) from the tornado paths and the age at which each spot was reached"""
    d, w = np.full((H, W), 999.0, np.float32), np.zeros((H, W), np.float32)
    for i in range(4):
        for q in range(0, (area_NT - 1) * 4 + 1):
            g = q / 4; x, y, _ = area_path(i, g); e = np.hypot(_gx - x, (_gy - y) / K) - 4 - min(8, g * .7); m = e < d; d[m] = e[m]; w[m] = g
    return d, w


def area_scorch(f):
    """the winding burnt tracks the tornadoes leave, and small fires on them; they fade at the end (frames 30-39). f = frames since the tornadoes rose"""
    st = Stage(); st.mark('caster_feet', FX, FY); d, w = area_trackfield(); n = lumpy(93, 22, 2); n2 = lumpy(94, 11, 2); k = 1 - clamp((f - 29) / 10); lay = st.ground
    for lv, al, c in ((3 + 9 * n, .40, '#2a1414'), (-1 + 5 * n, .55, '#1a0b14')):
        m = cv2.medianBlur(((d < lv) & (w < f) & (n2 > -.7)).astype(np.uint8), 5).astype(bool)
        if al * k > .04: lay.alpha = al * k; lay.a[m] = 0; lay.put(m, hx(c))
    lay.alpha = 1.0
    for j, (i, g0) in enumerate(((0, 5), (0, 12), (1, 6), (1, 13), (2, 5), (2, 11), (3, 6), (3, 13))):   # small fires where the tornadoes passed
        age = f - g0 - 1; size = clamp(age / 2) * (1 - clamp((f - 24 - j % 3 * 2) / 8)) * (.85 + .3 * ((j * 5) % 3) / 2)
        if size <= .12: continue
        x, y, a = area_path(i, g0); x += 9 * math.cos(a + 1.7 * (-1) ** j); y += 4 * math.sin(a + 1.7 * (-1) ** j); G = tuft(f, N, x, y, 11 * size, j, 1.65)
        if G is not None: burn(st.residue, G); st.pool(x, y, 16 * size + 4, area_WARM, .22 * size)
    return st


def area_draw(d, phase, f):
    if phase == 'cast': return area_cast(d, f)
    if phase == 'burst': return area_burst(d, f)
    if phase.startswith('tornado_'): return area_tornado(int(phase[-1]), f)
    if phase == 'smoke': return area_smoke(f)
    return area_scorch(f)


def area_timeline(d):
    E = []
    for j, (da, r) in enumerate(((0, 128), (180, 128), (70, 124), (112, 124), (268, 126))):          # preview only: slimes beyond the edge
        b = math.radians(da); x, y = area_oval(b, r); E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(20)]
    C = [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 222}, {'part': 'smoke', 'at': area_TS, 'any': True}, {'part': 'scorch', 'at': area_TT, 'any': True}]
    for i in range(4):                                                 # the tornadoes move: one clip per frame at the place of their foot
        for g in range(area_NT): x, y, _ = area_path(i, g); C.append({'part': f'tornado_{i}', 'at': area_TT + 50 * g, 'until': area_TT + 50 * g + 50, 'skip': 50 * g, 'pos': (round(x - FX, 1), round(y - FY, 1)), 'any': True})
    return {'len': area_TT + area_NC * 50 + 200, 'moments': [100, 222, 272, 372, 472, 622, 822, 1022, 1222, 1522, 1922], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1500, 'idle')], 'sprites': E, 'clips': C}


def area_meta(d, phase):
    foot = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast':
        a0, _ = area_land(d.name); x, y = area_oval(a0, area_BR[0] + 4)
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release', {'starts_part': 'burst'})], 'slam_point_offset_from_feet': [round(x - FX), round(y - FY)],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). The sunburst on the ground is in layer ground. On frame 4 she slams the fireball down: start burst then (222 ms), the four tornado parts 100 ms later, smoke at 622 ms, scorch at 322 ms.'}
    if phase == 'burst':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': foot, 'events': [(0, 'release'), (1, 'damage_pulse', {'stage': 1, 'radius_px': 26}), (1, 'flash'), (2, 'damage_pulse', {'stage': 2, 'radius_px': 52}), (2, 'starts_tornadoes'),
                (4, 'damage_pulse', {'stage': 3, 'radius_px': 78}), (6, 'full_reach'), (6, 'damage_pulse', {'stage': 4, 'radius_px': 104}), (8, 'flames_out')], 'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [1, 6]},
                'note': 'drawn for each direction (it leaves a gap round her silhouette). Wave radius by frame: ' + str(list(area_BR)) + '. The game hits its stages 0.21 / 0.36 / 0.51 / 0.66 s after it starts; to match the picture use frames 1 / 2 / 4 / 6 (272 / 322 / 422 / 522 ms after the cast). The layer flash (frames 1-2) may be left out.'}
    if phase.startswith('tornado_'):
        i = int(phase[-1]); P = [[round(area_path(i, g)[0] - FX, 1), round(area_path(i, g)[1] - FY, 1)] for g in range(area_NT)]
        return {'origin': 'tornado_foot', 'next': None, 'events': [(0, 'rises'), (12, 'collapses'), (area_NT - 1, 'gone')], 'path_from_caster_feet_px': P, 'path_ms_per_point': 50,
                'note': f'a moving part: place its anchor tornado_foot on caster_feet + path[frame] in every frame (start it 100 ms after burst). Sort it by the y of its foot. Purely a picture: damage comes from the rings. The tornadoes never come within 6 px of Kiana in any facing.'}
    if phase == 'smoke':
        return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'rises'), (area_NS - 1, 'gone')], 'note': 'black smoke from the tops of the tornadoes; start 400 ms after burst (622 ms after the cast). Draw it above the tornadoes behind her line and behind Kiana.'}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'tracks_begin'), (30, 'fading'), (area_NC - 1, 'ground_clear')], 'note': 'the burnt tracks of the tornadoes (layer ground) and small fires left on them (layer residue); start 100 ms after burst (322 ms after the cast).'}


VIEW = {'area': ((320, 270), lambda dn: (160, 200))}                    # only the area preview has its own view (forward keeps the default)
