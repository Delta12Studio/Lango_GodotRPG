"""EE - Big Rock. Tier 2: a packed ochre boulder. Its nine lumps fly into her open hand and close to one rock, she throws it on the ground and it ROLLS: 210 px/s, up to 160 px, right through every enemy, tears a trench into the sand and throws dust to both sides; then it breaks into the lumps it was made of.
One solid body in real 3D that rolls exactly as far as it travels (one turn = 105 px), in all eight directions. Weight only: a little gold sand in her hand, no fire, no light in the cracks.
Twice as big as E, two thirds of EEE. Rock, shadow, dust and trench are separate layers; the game moves the rock and ends the roll."""
from E import *
from E import _nz, _flight, _speck, _C
from EEE import AMB

ID, NAME, TIER = 'EE', 'Big Rock', 2
N, RUN, STEP, SPEED = 10, 6, 10.5, 210.                                 # frames of the loop = one full turn; frames of roll_start; px per 50 ms; px per second
R = STEP * N / (2 * math.pi)                                            # 16.7 px
DELAY, OVER, GO = 110, 300, 3.25                                        # the game's projectile starts at her feet after 110 ms; at 300 ms the rock hits the ground and the game takes over; frame in which it leaves her hand
AHEAD = SPEED * (OVER - DELAY) / 1000                                   # 39.9 px
END, SZ, NI = 5, 15.4, 16                                               # loop frame after which it breaks in the preview: 155.4 px in front of her
PH = {'launch': (6, 50, False), 'roll_start': (RUN, 50, False), 'roll': (N, 50, True), 'hit': (8, 50, False), 'impact': (NI, 50, False), 'rubble': (1, 100, True), 'rubble_end': (10, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((304, 312), lambda dn: (round(152 - DIRS[dn][0] * 100), round(172 - DIRS[dn][1] * (98 if DIRS[dn][1] < 0 else 116))))}

BURNT = [hx(c) for c in ('#231630', '#402838', '#6a4440', '#9c6c46', '#cb9850', '#edc878')]                      # warm ochre rock: the approved EE
BOULDER = Massif.lumpy(15, n=8, core=.78, size=(.46, .60), spread=.46, faces=(13, 10), sub=24, tilt=.12, strata=.05, freq=2.6)
BASE = turn(1, .2, .9)


def angle(T): return 2 * math.pi * ((T + RUN) % N) / N
def pose(d, a): return d.spin(a) @ VIEWM.T @ BASE
def hop(T):
    """height over the ground: one heavy hop and a short one per turn; it comes down hard at T = 0 and T = 6"""
    if T < 0: s = clamp((T + RUN) / RUN); return 2.6 * 4 * s * (1 - s)
    t = T % N; return 4.6 * 4 * (t / 6) * (1 - t / 6) if t < 6 else 2.0 * 4 * ((t - 6) / 4) * (1 - (t - 6) / 4)


def rock(st, lay, d, a, x=FX, gx=None, gy=FY, cy=None, z=0.0, squash=0.0, size=SZ, gap=0.0, lift=0.0, which=None, shade=True):
    """the boulder; z = height of its lowest point over the ground point (gx, gy)"""
    gx = x if gx is None else gx; cy = gy - R * _C - z + squash if cy is None else cy; M = pose(d, a); drawrock(lay, BOULDER, x, cy, size, M, BURNT, place=apart(M, BOULDER, gap, size) if gap else None, ground=gy + 5 if z < 3 and cy > gy - R else None, lift=lift, which=which)
    if shade:
        h = max(0, gy - cy - R * _C); rx = size * 1.18 * (1 - .006 * h); st.shade(gx + 3 + h * .05, gy + 1, rx, rx * .54, .24); q = rx - 2.5
        l = st.shadow; l.a[l._ell(gx + 3 + h * .05, gy + 1, q, q * .52)] = (14, 9, 26, 112 if h < 12 else 86)
    st.mark('projectile_center', x, cy); return cy


# ------------------------------------------------------------------------------------------------ what it tears up while it rolls
def _puffs():
    """one loop of dust: (birth frame, u, v, speed back, speed aside, size, life, lift, look). Thick where it comes down, thin while it flies"""
    r = np.random.default_rng(77); out = []
    for i, b in enumerate((0, 0, 0, 0, .4, .8, 1.3, 2, 2.6, 3.3, 4, 4.7, 5.4, 6, 6, 6, 6.4, 7, 7.7, 8.4, 9.2)):
        hard = b < 1 or 6 <= b < 6.5; sd = 1 if i % 2 else -1; out.append((b, r.uniform(-9, 1) if hard else r.uniform(-11, -5), sd * (r.uniform(8.5, 13) if hard else r.uniform(3, 10)), r.uniform(-1, 1.5), sd * (r.uniform(1.6, 3.2) if hard else r.uniform(.5, 1.5)), r.uniform(6.6, 9.4) if hard else r.uniform(5.0, 7.4), r.uniform(4.8, 5.9), r.uniform(.3, 1.2), r.uniform(0, 6.28)))
    return out


def _stones():
    r = np.random.default_rng(78); return [(b, r.uniform(-9, 0), (1 if i % 2 else -1) * r.uniform(5, 12), r.uniform(-3, 2.5), (1 if i % 2 else -1) * r.uniform(.6, 2.0), r.uniform(3.6, 6.4), r.uniform(1.4, 2.8), i) for i, b in enumerate((0, 0, .6, 2, 4, 6, 6, 6.6, 8))]


PUFFS, STONES = _puffs(), _stones()
LAND = ((.2, 4.6, 8.2, 5.8, 14), (.75, 3.0, 5.0, 4.6, 13), (1.35, 4.2, 7.0, 5.4, 10), (2.35, 3.6, 5.4, 5.0, 13), (2.9, 5.0, 8.6, 5.9, 14), (3.5, 3.2, 5.0, 4.4, 14), (4.15, 4.4, 7.4, 5.6, 12), (5.3, 3.2, 5.6, 4.8, 12), (5.85, 4.4, 6.6, 5.2, 14))      # angle, speed, size, life, place: uneven, open in two places


def alive(ev, T, life, rel, stop=None):
    """ages of an event that comes back every loop: born at ev, ev + N, ... but not before rel and not after stop"""
    return [T - b for b in (ev + k * N for k in range(-3, 4)) if 0 <= T - b < life and b >= rel and (stop is None or b < stop)]


def back_to(T, a, stop): return a if stop is None else a - (T - END)           # how many frames the ground has run back under the rock since then (after the hit it stands still)


def dust(d, T, rel=-99, stop=None, near=None):
    """it stays where it was born, so it falls back by STEP px per frame"""
    B = Billow(1)
    for b, u, v, vu, vv, size, life, up, ph in PUFFS:
        for a in alive(b, T, life, rel, stop): x, y = d.P(u - STEP * back_to(T, a, stop), v); B.P.append(dict(f=-a, x=x, y=y, vx=d.dx * vu + d.ax * vv, vy=d.dy * vu + d.ay * vv, r=size, life=life, z=1.0, up=up, d=.80, ph=ph, k=0, w=1.0))
    if rel > -50 and T < 0:                                              # the blow with which it lands
        x, y = d.P(-STEP * (T + RUN)); a = T + RUN + .6
        for i, (g, v, r, l, o) in enumerate(LAND): q = max(0, -(d.dx * math.cos(g) + d.dy * math.sin(g))); v *= 1 - .8 * q; o *= 1 - .6 * q; B.P.append(dict(f=-a, x=x + math.cos(g) * o, y=y + math.sin(g) * o * K, vx=math.cos(g) * v, vy=math.sin(g) * v * K, r=r, life=l, z=1.0, up=.5, d=.76, ph=i * 1.7, k=0, w=1.0))
    if near is not None: B.P = [p for p in B.P if (B.at(p, 0)[1] >= FY - 1) == near]
    return B


def pebbles(st, d, T, rel=-99):
    items = []
    for b, u, v, vu, vv, vz, size, i in STONES:
        for a in alive(b, T, 5.6, rel):
            t = min(a, 2 * vz / 1.7); z = max(0, vz * t - .85 * t * t); x, y = d.P(u + vu * t - STEP * a, v + vv * t); s = size * (1 if a < 4 else (5.6 - a) / 1.6)
            if s > 1.1: items.append((y, x, z, s, i, t))
    for y, x, z, s, i, t in sorted(items):
        if s > 2.2: st.shade(x + 1, y + 1, s * 1.1, s * .5)
        bit(st.trail if y < FY else st.front, x, y - z, s, i, t * .7, BURNT)


def furrow(st, d, T, start=None, close=0.0):          # close 0..1: it falls shut from its far end up to the rock
    """the torn ground: dark earth with a thrown-up edge on either side, widest where the rock came down. It lies still on the ground, so in the rock's frame it runs back"""
    u, v = d.field(); w = u + STEP * T; per = STEP * N; p = (w % per) / STEP                             # p = the loop time at which the rock was over this spot
    hit = np.exp(-(np.minimum(p, N - p) / 1.2) ** 2) + .75 * np.exp(-((p - 6) / 1.1) ** 2); n1 = wavp(21, w / per * 11, v / 7, 11, 32); n2 = wavp(22, w / per * 24, v / 4 + 7, 24, 32)
    if start is not None: hit = np.maximum(hit, np.exp(-((w - start - 5) / 12) ** 2) * 1.1)
    far = np.clip((u + 62 * (1 - close)) / 20, 0, 1) * (1 if start is None else np.clip((w - start + 7) / 6, 0, 1)); open_ = np.clip((2 - u) / 4, 0, 1) * far; half = (4.7 + 3.4 * hit + 1.5 * n1) * open_ * (1 - .5 * close); e = np.abs(v + 1.3 * n1)
    up = np.where(v > 0, 1, -1) * (d.ax * .62 + d.ay * .74); lip = (e < half + 2.2 + 1.2 * n2) & (half > 1.4); cut = (e < half) & (half > 1.1); deep = (e < half * .58 + .4 * n2) & (half > 2.4)
    put = lambda m, c, k=7: st.ground.put(_speck(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), k), c); put(lip & ~cut & (up < 0), EARTHY[5]); put(lip & ~cut & (up >= 0), EARTHY[3]); put(cut, EARTHY[3]); put(deep, EARTHY[2]); put(deep & (np.roll(np.roll(deep, 2, 0), 2, 1) == 0), EARTHY[1])


def roll(st, d, T, rel=-99):
    st.mark('projectile_ground', FX, FY); furrow(st, d, T, None if rel < -50 else -STEP * RUN); rock(st, st.projectile, d, angle(T), z=hop(T), squash=1.0 if T == -RUN or T >= 0 and T % N in (0, 6) else 0, lift=.05 if T == -RUN else 0); pebbles(st, d, T, rel)
    dust(d, T, rel, near=False).draw(st.trail, 0); dust(d, T, rel, near=True).draw(st.front, 0); return st


# ------------------------------------------------------------------------------------------------ the throw
def launch(st, d, f):
    """0 gold sand runs into the raised hand and the first lumps come, 1 - 2 all nine close in, 3 one rock lies on her stretched-out hand, 4 - 5 thrown in a short heavy arc; it hits the ground in the first frame of roll_start"""
    st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); side = st.cast_back if d.away else st.cast; rl = st.cast_back if d.away else st.projectile; tl = st.cast_back if d.away else st.trail; A0 = -2 * math.pi * 2.3 / N; hx_, hy_ = d.hand_at(min(2, f))
    if f < 4:
        g = (.52, .70, .88, 1.0)[f]; cx, cy = hold(d, f, SZ * (.62, .80, .92, 1.0)[f]); gx, gy = cx, FY + d.dy * REACHED[d.name] + 2; M = pose(d, A0 - .25 * (3 - f))
        if f < 3: gather(side, d, hx_ + (cx - hx_) * .6, hy_ + (cy - hy_) * .6, f, 3.0, 27, n=44, gold=AMB, seed=9, chips=6, size=2.2, rock=BURNT)
        if f == 0: [rock(st, rl, d, A0 - .75, x=cx + x, cy=cy + y, gy=gy, size=SZ * .62, which=[i], shade=False) for i, x, y in ((1, -7, 3), (4, 8, -5), (6, 4, 8), (2, -3, -9))]
        else: rock(st, rl, d, A0 - .25 * (3 - f), x=cx, cy=cy, gy=gy, size=SZ * g, gap=(0, 7.5, 3.2, 0)[f], lift=(0, .06, .05, .04)[f])
        k = (2.2, 3.4, 3.0, 0)[f]
        if k: side.disc(hx_, hy_, k + 1, k + 1, AMB[2]); side.disc(hx_, hy_, k, k, AMB[3]); side.disc(hx_, hy_, k * .5, k * .5, AMB[4]); st.pool(hx_, hy_, 13 + 2 * f, (255, 190, 80), .22)
        if f == 3: B = Billow(3); B.add(2.7, 7, cx, cy + 5, ang=(0, 6.283), speed=(2, 4), size=(3.4, 5), life=(2.4, 3.4), even=True, drag=.7, rad=13, sq=.8); B.draw(tl, 3.1)
        return st
    x0, y0 = hold(d, 3, SZ); p = (f - GO) / (OVER / 50 - GO); x, y, gx, gy = way(d, p, x0, y0, R * _C, AHEAD, bow=6.5, drop=1.6); l = math.hypot(x - hx_, y - hy_) + 1e-6; ux, uy = (x - hx_) / l, (y - hy_) / l; e = f - 4
    wake(tl, x - ux * 5, y - uy * 5, ux, uy, f - 6, max(4, l - 3), 14, cols=(GRITC[2], GRITC[3], GRITC[4]), seed=43)
    B = Billow(3); a = math.atan2(uy, ux); B.add(3.5, 8, hx_, hy_ + 3, ang=(a + 1.3, a + 4.98), speed=(1.8, 4), size=(3.2, 5.0), life=(2.2, 3.6), even=True, drag=.7, sq=.8, up=(0, .3)); B.draw(tl if d.away else side, f + .2)
    for i in range(12): b = i * 2.4; q = e + .8; side.px(hx_ + math.cos(b) * (4 + 5 * q) + ux * 4 * q, hy_ + math.sin(b) * (4 + 4 * q) + 1.8 * q * q, (AMB[3], GRITC[4], AMB[2], BURNT[3])[i % 4], 2 if i % 2 and not e else 1)
    rock(st, rl, d, A0 * (1 - p), x=x, cy=y, gx=gx, gy=gy, z=9); st.mark('projectile_ground', gx, gy); return st


# ------------------------------------------------------------------------------------------------ it rolls through an enemy, it breaks
@lru_cache(None)
def _through(dn):
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); B = Billow(71); X, Y = FX, FY
    for s in (-1, 1): B.add(0, 5, X, Y, ang=(g + s * .5, g + s * 1.9), speed=(5.5, 10), size=(5.4, 8.4), life=(5.4, 8.4), even=True, drag=.75, rad=12, z=(0, 9), up=(.2, .9))
    return B


HITS = scatter(52, 8, (14, 50), (10, 30), (4.5, 8), (1.6, 3.4), 2)
def through(st, d, f):
    """dust and chips that jump off when the rock hits somebody and rolls on"""
    st.mark('impact_center', FX, FY); B = _through(d.name); crumbs(st, st.debris, d, f + 1.7, HITS, sink=clamp((f - 4.5) / 3), cols=BURNT, z0=12, g=2.4); B.draw(st.back, f + .6, y1=FY + 4); B.draw(st.front, f + .6, y0=FY + 4); return st


ENDS = ((10, 2), (52, -8), (32, -28), (42, 25), (-3, -36), (19, 40), (68, 16), (-21, 19), (-24, -14))          # no two of them hide each other in any of the eight directions
CHIPS = scatter(53, 12, (8, 66), (6, 42), (5, 9), (1.4, 3.0), 3)


@lru_cache(None)
def _burst(dn):
    d = Dir(dn); D, J = Billow(311), Jets(312); g = math.atan2(d.dy / K, d.dx); X, G = FX, FY
    D.add(0, 11, X + d.dx * 3, G + d.dy * 3, ang=(g - 1.5, g + 1.5), speed=(6, 10), size=(5.6, 8.8), life=(7, 11), even=True, drag=.78, rad=13); D.add(0, 7, X, G, ang=(g + 1.7, g + 4.58), speed=(3, 5.5), size=(5, 7.4), life=(6, 9), even=True, drag=.76, rad=13)
    D.add(1, 6, X + d.dx * 8, G + d.dy * 8, ang=(g - 1.2, g + 1.2), speed=(4, 8), size=(5.4, 8), life=(6, 9.5), even=True, drag=.82, rad=6, z=(5, 16), up=(.4, 1.3))
    for i, o in enumerate((2, 3.5)): D.add(o, 3, X + d.dx * 18 * (i + 1), G + d.dy * 18 * (i + 1), ang=(g - 2, g + 2), speed=(2, 4.5), size=(4.4, 6.4), life=(5, 7.5), even=True, drag=.80, rad=7)
    c = -math.pi / 2 + .62 * d.dx; J.add(0, 7, X + d.dx * 7, G + d.dy * 5, ang=(c - .95, c + .95), speed=(8, 18), w=(2.4, 4.2), rx=10, g=1.3, life=(4.2, 6.6), drag=.76, pour=(1.4, 2.4)); return D, J, Break(d, BOULDER, SZ, pose(d, angle(END)), R * _C, ENDS, vz=(4.5, 9.0), g=2.5, seed=15, cols=BURNT, slim=.98), Rift(19, X, G + 1, 6, 11, 38, w=2.4, uneven=.5, step=5, fork=.5)


def impact(st, d, f):
    st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY); D, J, Q, C = _burst(d.name); C.draw(st.ground, (.4, .8, 1)[min(f, 2)], 1 - clamp((f - 9) / 8)); furrow(st, d, END, close=clamp((f - 4) / 10))
    if f < 6: dust(d, END + f, stop=END + .01, near=False).draw(st.back, 0)
    D.draw(st.back, f + .5, y1=FY - 1); J.draw(st.back, f + .3, y1=FY - 1)
    if f == 0: rock(st, st.debris, d, angle(END), gap=2.4, lift=.08)
    else: crumbs(st, st.debris, d, f - .5, CHIPS, cols=BURNT, z0=12, g=2.2); Q.draw(st, st.debris, f - .5)
    if f < 6: dust(d, END + f, stop=END + .01, near=True).draw(st.dissipate, 0)
    J.draw(st.dissipate, f + .3, y0=FY - 1); D.draw(st.dissipate, f + .5, y0=FY - 1); return st


def rubble(st, d, k=None):
    st.mark('impact_center', FX, FY); D, J, Q, C = _burst(d.name); q = 0 if k is None else k; C.draw(st.ground, 1, (1 - clamp((NI - 10) / 8)) * max(0, 1 - 1.4 * q)); crumbs(st, st.debris, d, 60, CHIPS, clamp(q * 1.3), cols=BURNT, z0=12, g=2.2); items = Q.draw(st, st.debris, 60, k)
    if k:                                                              # they sink back into the ground in a collar of dust
        B = Billow(7)
        for n, (y, x, z, b, th) in enumerate(items): B.add(.8 + (n % 4) * 1.0, 3, x, y + 2, ang=(0, 6.283), speed=(1, 2.2), size=(3.2, 4.8), life=(3.2, 4.8), even=True, drag=.8, rad=b['sz'] * .7, up=(.2, .6))
        B.draw(st.dissipate, k * PH['rubble_end'][0])
    return st


def draw(anim, d, phase, f):
    if anim == 'area': return area_ee_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'roll_start': return roll(st, d, f - RUN, -RUN)
    if phase == 'roll': return roll(st, d, f)
    if phase == 'hit': return through(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    return rubble(st, d, (f + 1) / PH['rubble_end'][0] if phase == 'rubble_end' else None)


def meta(anim, d, phase):
    if anim == 'area': return area_ee_meta(d, phase)
    ev = {'launch': [(0, 'anticipation'), (4, 'release')], 'roll_start': [(0, 'first_contact')], 'roll': [(0, 'ground_hit'), (6, 'ground_hit')], 'hit': [(0, 'damage_pulse')], 'impact': [(0, 'impact'), (12, 'blocks_at_rest')], 'rubble': [], 'rubble_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'launch': 'roll_start', 'roll_start': 'roll', 'roll': 'impact', 'hit': None, 'impact': 'rubble', 'rubble': 'rubble_end', 'rubble_end': None}[phase], 'depth': {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'debris', 'dissipate')}}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(AHEAD, 1), handover_ms=OVER, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 110 ms; at 300 ms it is 39.9 px ahead and the rock hits the ground: hide launch, show roll_start there')
    if phase.startswith('roll'): m.update(collision={'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 17}, rolling_radius_px=round(R, 2), speed_px_per_s=SPEED, range_px=160, px_per_frame=STEP, px_per_full_turn=STEP * N, height_px_per_frame=[round(hop(f - RUN if phase == 'roll_start' else f), 1) for f in range(PH[phase][0])], note='it rolls on through enemies: play the part hit at each of them. Dust, crumbs and trench lie still on the ground: move the layers trail, front and ground only when the frame changes (10.5 px every 50 ms), rock and shadow on every tick', range_note='after roll_start and 5 frames of roll it is 155.4 px in front of her and shows the pose in which the part impact begins; at another moment the dust covers the change')
    if phase in ('impact', 'rubble', 'rubble_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 44}, blocks_rest_px=[list(e) for e in ENDS])
    if phase == 'hit': m.update(origin='impact_center', depth={'front': 'y_sorted', 'debris': 'y_sorted'}, note='one enemy that the rock rolls over; it does not stop the rock')
    return m


def timeline(anim, d):
    if anim == 'area': return area_ee_timeline(d)
    at = lambda u: (d.dx * u, d.dy * u); t1 = OVER + RUN * 50; t2 = t1 + END * 50; e = at(AHEAD + (RUN + END) * STEP); h = 85.; th = OVER + round((h - 12 - AHEAD) / SPEED * 1000)
    return {'len': 2700, 'moments': [20, 120, 180, 260, 310, 540, 780, 1000, 1600], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (850, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'roll_start', 'at': OVER, 'until': t1, 'pos': at(AHEAD), 'vel': SPEED}, {'part': 'roll', 'at': t1, 'until': t2, 'pos': at(AHEAD + RUN * STEP), 'vel': SPEED}, {'part': 'hit', 'at': th, 'pos': at(h)},
                      {'part': 'impact', 'at': t2, 'pos': e}, {'part': 'rubble', 'at': t2 + NI * 50, 'until': 2150, 'pos': e}, {'part': 'rubble_end', 'at': 2150, 'pos': e}]}


# ================================================================================================ AREA (tier 2): the ground answers her twice. A burst of sand and gold leaves her hand and hits the ground; a crack runs round her and short spikes of
# sandstone shoot out of it; 150 ms later the ground splits outward in radial cracks and a ring of tall striped spires breaks out with a wall of dust. They stand, then sink back and leave the cracks.
AREA_EE_R1, AREA_EE_R2 = 34.0, 64.0                                     # the game's two stages: radius 33 at 100 ms, 66 at 250 ms (in the picture: 222 and 372 ms)
AREA_EE_NB, AREA_EE_NEND, AREA_EE_T2 = 22, 12, 7.0                      # frames of burst, of end; frame of burst in which the outer ring breaks out (3 frames = 150 ms after the first, like the game)
AREA_EE_PH = {'cast': (9, AREA_THRUST + [50] * 5, False), 'burst': (AREA_EE_NB, AREA_THRUST + [50] * (AREA_EE_NB - 4), False), 'rubble': (1, 100, True, 'any'), 'end': (AREA_EE_NEND, 50, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_EE_PH, 'kind': 'ground_ring', 'body': 'cast_hold'}
VIEW['area'] = ((300, 204), lambda dn: (150, 132))
AREA_EE_IN = ((-18, 39, 14, 4.6, 31, .28), (6, 35, 16, 5.0, 32, .22), (38, 36, 13, 4.6, 33, .25), (72, 35, 11, 4.6, 34, .20), (106, 35, 12, 4.6, 35, .22), (140, 36, 13, 4.6, 36, .26), (172, 35, 16, 5.0, 37, .24), (-162, 39, 14, 4.6, 38, .28))
AREA_EE_OUT = ((-160, 64, 34, 7.5, 41, .22), (-136, 68, 42, 9.0, 42, .26), (-52, 68, 44, 9.0, 43, .26), (-30, 62, 30, 7.0, 44, .20), (-8, 67, 40, 8.5, 45, .24), (16, 61, 26, 6.5, 46, .18), (38, 66, 36, 8.0, 47, .22),
               (60, 62, 28, 7.0, 48, .20), (82, 65, 26, 7.5, 49, .16), (104, 62, 28, 7.0, 50, .20), (126, 66, 34, 8.0, 51, .22), (148, 62, 28, 7.0, 52, .20), (170, 67, 42, 9.0, 53, .26),
               (-146, 56, 18, 5.0, 54, .30), (-42, 58, 20, 5.2, 55, .30), (178, 58, 20, 5.2, 56, .28), (28, 73, 18, 5.0, 57, .30), (115, 72, 16, 4.8, 58, .30), (-18, 75, 16, 4.8, 59, .32))      # the last six: small ones beside the big ones


def area_ee_spires(): return area_fit(AREA_EE_IN), area_fit(AREA_EE_OUT)
def area_ee_t1(d, a): return area_passed(d, a, 2.0)                                                     # the frame in which the inner crack reaches angle a
def area_ee_t2(d, a, j=0): return AREA_EE_T2 + 1.2 * area_gap(a, AREA_HIT[d.name]) / 180 + (.4 if j >= 13 else 0)      # ... in which the outer ring breaks out at a


@lru_cache(None)
def area_ee_rifts():
    """the radial cracks: from the edge of her clear zone out past the outer ring; none straight behind her"""
    return Rift(61, FX, FY + 1, 9, 24, 84, w=2.8, kink=.30, arc=(math.radians(-62), math.radians(242)), fork=.65, step=6, uneven=.30)


@lru_cache(None)
def _area_ee_dust(dn):
    """dust and earth thrown up by every spire, a wall of dust along the outer ring, light puffs along the inner crack"""
    d = Dir(dn); B, J = Billow(410), Jets(411); I, O = area_ee_spires()
    for ring, S_ in ((1, I), (2, O)):
        for j, (a, r, h, hw, sd, lean) in enumerate(S_):
            if not h: continue
            t = area_ee_t1(d, a) if ring == 1 else area_ee_t2(d, a, j); x, y = area_gpt(a, r); ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); k = min(1.9, h / 16)
            B.add(t + .2, 3 + ring, x, y + 1, ang=(ao - 1.3, ao + 1.3), speed=(2.0 * k, 4.2 * k), size=(3.2 * k + 1, 4.8 * k + 1), life=(5, 8) if ring == 1 else (6, 10), even=True, drag=.76, rad=hw * .8, up=(.1, .6))
            v = np.array([math.cos(math.radians(a)) * .75, -1.0 + .25 * math.sin(math.radians(a))]); c = math.atan2(v[1], v[0]); J.add(t, 2 + ring, x, y + 1, ang=(c - .45, c + .45), speed=(6 * k, 11 * k), w=(1.6 * k + .4, 2.6 * k + .4), rx=hw * .7, ry=1.5, g=1.4, life=(3.4, 5.0), drag=.75, pour=(.9, 1.5))
    for a in range(-180, 180, 14):                                     # the wall of dust along the outer ring
        x, y = area_gpt(a + 5, AREA_EE_R2 + 3); ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a)))
        B.add(area_ee_t2(d, a + 5) + .1, 2, x, y, ang=(ao - 1.1, ao + 1.1), speed=(2.0, 4.6), size=(4.6, 7.0), life=(6, 9), even=True, drag=.78, rad=3, up=(.2, .8))
    for a in range(-180, 180, 26):                                     # light puffs along the inner crack, never at her back
        x, y = area_gpt(a + 7, AREA_EE_R1 + 1)
        if abs(x - FX) < 37 and y < FY + 6: continue
        ao = math.atan2(math.sin(math.radians(a)) * K, math.cos(math.radians(a))); B.add(area_ee_t1(d, a + 7) + .1, 2, x, y, ang=(ao - 1.0, ao + 1.0), speed=(1.5, 3.2), size=(2.8, 4.0), life=(4, 6), even=True, drag=.78, rad=2, up=(0, .4))
    return area_clearof(B, J)


def area_ee_wave(lay, g, r0=AREA_EE_R1, r1=AREA_EE_R2 + 4, t0=2.2, t1=3.4, band=5.0):
    """the shock that runs out from the inner ring to the outer one: a pale band of churned sand, flat on the ground. g = frames since the burst hit"""
    if not t0 <= g <= t1 + 1.2: return
    from dirs import _gx, _gy
    u = clamp((g - t0) / (t1 - t0)); R_ = lerp(r0, r1, u ** .8); rho, th = polar(FX, FY + 1, K); n = wavp(43, _gx / 6, _gy / 4, 32, 32); e = np.abs(rho - R_ + 1.8 * n) - band * (1 - clamp((g - t1) / 1.2)) * (.6 + .4 * u)
    m = (e < 0) & ~area_feetzone()
    if m.any(): al = lay.alpha; lay.alpha = .5; lay.put(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), GRITC[3]); lay.alpha = .45; lay.put(cv2.medianBlur((m & (e < -band * .5)).astype(np.uint8), 3).astype(bool), GRITC[4]); lay.alpha = al


def area_ee_ring(st, d, f, sink=0.0, cold=False):
    """burst from frame 4 on (cold = the rubble that stays). sink 0..1: the spires go back into the ground"""
    g = f - 4; I, O = area_ee_spires(); fade = 1 - clamp((sink - .35) / .65)
    area_crackline(st.ground, d, 99 if cold else g, 1 - .6 * sink, fade, 2.0, area_ringcrack(6, AREA_EE_R1 - 1, 96))
    al = st.ground.alpha; st.ground.alpha = fade; area_ee_rifts().draw(st.ground, 1.0 if cold else clamp((f - 5.6) / 2.6) ** .8, 1 - .5 * sink); st.ground.alpha = al
    if not cold: area_shock(st.ground, d, g, 2.0, AREA_EE_R1, 6.5); area_ee_wave(st.ground, g); area_shock(st.ground, d, f - AREA_EE_T2, 1.2, AREA_EE_R2 + 1, 8.5)
    items = []; ages = []
    for ring, S_ in ((1, I), (2, O)):
        for j, (a, r, h, hw, sd, lean) in enumerate(S_):
            ag = 99 if cold else f - (area_ee_t1(d, a) if ring == 1 else area_ee_t2(d, a, j)); ages.append(ag)
            if ag < 0 or not h: continue
            gx, gy = area_gpt(a, r); pk = min(1, ag / .8)
            items.append((gy, lambda a=a, r=r, h=h, hw=hw, sd=sd, lean=lean, ag=ag, gx=gx, gy=gy, pk=pk: (pit(st, hw * (.8 + .3 * pk), 9, fill=sink * .8, fade=1 - clamp((sink - .78) / .22), seed=sd, size=(1.2, 2.2 + hw * .14), x=gx, y=gy + 1),
                                                                                                    area_spire(st, st.at(gy), a, r, h, hw, sd, lean, area_rise(ag) * (1 - sink), BURNT))))
    depth(items); n1 = len(I)
    area_chipsfly(st, I, lambda j: ages[j], BURNT, sink, 43, 1); area_chipsfly(st, O, lambda j: ages[n1 + j], BURNT, sink, 44, 2)
    if not cold:
        B, J = _area_ee_dust(d.name); B.draw(st.back, f, y1=FY); J.draw(st.back, f, y1=FY); J.draw(st.dissipate, f, y0=FY); B.draw(st.dissipate, f, y0=FY)
    st.shadow.a[area_feetzone()] = 0                                   # no shadow of a spire reaches into the ground round her boots


def area_ee_sinkdust(st, k):
    """the collar of dust in which the spires go back into the ground"""
    B = Billow(17)
    for n, (a, r, h, hw, sd, lean) in enumerate(area_ee_spires()[0] + area_ee_spires()[1]):
        if not h: continue
        x, y = area_gpt(a, r)
        for w0 in (.3 + (n % 3) * .5, 3.4 + (n % 2) * .6): B.add(w0, 3, x, y + 1, ang=(0, 6.283), speed=(.7, 1.9), size=(2.6 + hw * .14, 3.0 + hw * .32), life=(3.6, 5.0), even=True, drag=.8, rad=hw * .85, up=(.1, .45))
    area_clearof(B); f = k * AREA_EE_NEND; B.draw(st.back, f, y1=FY); B.draw(st.dissipate, f, y0=FY)


def area_ee_draw(d, phase, f):
    if phase == 'cast': return area_cast(d, f, chips=BURNT, w=6.0, e=area_gpt(AREA_HIT[d.name], AREA_EE_R1 - 3), gold=AMB)
    st = Stage(); st.mark('caster_feet', FX, FY)
    if phase == 'burst': st.mark('release_point', *area_gpt(AREA_HIT[d.name], AREA_EE_R1 - 3)); area_ee_ring(st, d, f) if f >= 4 else None; return st
    if phase == 'rubble': area_ee_ring(st, None, 99, cold=True); return st
    k = (f + 1) / AREA_EE_NEND; area_ee_ring(st, None, 99, sink=clamp(k * 1.12) ** 1.3, cold=True); area_ee_sinkdust(st, k); return st


def area_ee_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': 66, 'radius_y_px': round(66 * K)}
    ev = {'cast': [(1, 'anticipation'), (4, 'release')], 'burst': [(4, 'impact'), (4, 'first_contact'), (5, 'damage_pulse'), (7, 'damage_pulse'), (8, 'full_reach')], 'rubble': [], 'end': [(AREA_EE_NEND - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'burst': 'rubble', 'rubble': 'end', 'end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': None if phase == 'cast' else oval}
    if phase in ('cast', 'burst'): m.update(kiana_animation='cast_area', start_together_with=['burst' if phase == 'cast' else 'cast'], note='cast and burst share one clock with her area animation: frame 4 (222 ms) is the frame in which her arm comes down and the burst hits the ground; the inner ring (radius 33) breaks out there, the outer ring (radius 66) 150 ms later on frame 7. The game hits after 100 and 250 ms (mayhem_wave delay 0.10 s, interval 0.15 s); a delay of 0.22 s would meet the picture')
    if phase != 'cast':
        I, O = area_ee_spires(); m.update(damage_radius_px=66, stage_radius_px=[33, 66], stage_frames_of_burst=[4, 7], spires_offset_from_feet=[[round(c - o) for c, o in zip(area_gpt(a, r), (FX, FY))] for a, r, h, *_ in I + O if h])
    return m


def area_ee_timeline(d):
    t0 = sum(AREA_EE_PH['burst'][1]); t1 = t0 + 500
    return {'len': t1 + AREA_EE_NEND * 50 + 250, 'moments': [100, 170, 230, 280, 340, 390, 450, 550, 800, t0 + 250, t1 + 300], 'hero': [(0, 'cast_area'), (950, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'burst', 'at': 0}, {'part': 'rubble', 'at': t0, 'until': t1}, {'part': 'end', 'at': t1}]}
