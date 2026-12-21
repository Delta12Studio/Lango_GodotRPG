"""steam_explosion - reaction: fire + water on one enemy (game: a wet enemy struck by fire, or a burning one struck by water -> FIELD.steam, burst 'FW' radius 38, tag STEAM).
The water on the enemy boils off in one blow: a small white-hot heart, then fat billows of steam burst out to all sides, orange where the heat is still inside, salmon farther out, white on top and lilac below (FW's billows and palettes). A low ring of steam rolls out over the ground as far as the burst hurts (38 px), hot drops and sparks fly; the column behind the enemy climbs and tears into wisps; the ground stays damp for a moment.
burst: the blow and the swell. drift: the billows rise, cool, tear and are gone; the damp patch dries."""
from dirs import *
from FW import Cloud, HOT, WARM, COOL, CORE, RIMS, GLOW
from WWW import drop, isl, edge, shift, flat, AQ
from wet_loop import marks, attach, slime, VIEW_R

ID, NAME, TIER = 'steam_explosion', 'Steam Explosion', 0
MS = [40, 40, 50, 50, 50, 50, 60, 60, 60, 60, 70, 70]
ND = 12
PH = {'burst': (12, MS, False), 'drift': (ND, 70, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/steam_explosion', 'origin': 'target_feet', 'kind': 'reaction_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_R}
REACH = 38                                                             # the game's burst radius, px
CZ = 11                                                                # the blow happens in the middle of the body


@lru_cache(None)
def puffs():
    """every billow: (angle round the feet, how far it goes on the ground, height at start, how far it climbs, size, delay, life, heat at start, kind)"""
    r = np.random.default_rng(41); L = []
    for i in range(10):                                                # the burst: out and up to every side, unevenly, the biggest ones climb. Toward the viewer they go wide round the enemy, so it is not hidden for long
        a = 2 * math.pi * (i + r.uniform(-.35, .35)) / 10 + .3; big = (1, .62, .86, .55, .95)[i % 5]; near = math.sin(a) > .2
        if near and abs(math.cos(a)) < .55: a += math.copysign(.6, math.cos(a))
        L.append((a, r.uniform(9, 22) * (1.6 if near else .9), CZ + r.uniform(-2, 5), r.uniform(14, 30) * (.6 + .5 * big), r.uniform(8.0, 11.5) * big * (.72 if near else 1), r.uniform(0, 1.0), r.uniform(21, 28) * (.8 if near else 1), 1.15, 0))
    for i, (dx, z0, up, R, t0, life) in enumerate(((-3, 16, 30, 11.0, .2, 30), (5, 22, 26, 9.0, .6, 28), (0, 28, 34, 8.0, 1.2, 31))):      # the column that climbs behind the enemy
        L.append((-math.pi / 2 + dx * .05, abs(dx) + 2, z0, up, R, t0, life, 1.2, 2))
    return L


def billows(t):
    """-> [(x, y, rx, ry, near, heat, z, ground x, ground y, how old 0..1, kind, number)]"""
    out = []
    for i, (a, D, z0, up, R, t0, life, h0, kind) in enumerate(puffs()):
        age = t - t0
        if age < 0: continue
        k = age / life
        if k >= 1: continue
        s = 1 - (1 - min(1, age / (5.5 if kind != 2 else 9))) ** 2.3; d = D * s; z = z0 + up * k ** 1.15 + (2.5 * math.sin(math.pi * min(1, age / 4)) if kind == 0 else 0)
        size = R * min(1, (age + .8) / 3.2) ** .7; fade = clamp((k - .62) / .38); size *= 1 - .85 * fade ** 1.2; heat = h0 - 1.25 * min(1, age / (7.5 if kind != 1 else 4.5)) ** .85
        gx, gy = FX + d * math.cos(a), FY + d * math.sin(a) * K; x, y = gx, gy - z
        out.append((x, y, size * (1 + .3 * fade), size * (.92 - .28 * fade) * (.66 if kind == 1 else 1), .55 * (gy - FY) + .10 * z, heat, z, gx, gy, k, kind, i))
    return out


def steam(st, t, warm=0.):
    """the billows, each with smaller heads that roll over it; far ones and the column behind the enemy, near ones in front"""
    for far in (True, False):
        C = Cloud(); n = 0
        for x, y, rx, ry, near, heat, z, gx, gy, k, kind, i in billows(t):
            if (gy < FY + 1 or kind == 2) != far: continue
            if k > .74 and rx < 3.2: continue                         # torn to nothing
            C.add(x, y, rx, ry, near, heat, z); n += 1; m_ = 5 if rx > 6 else 3; e0 = i * 1.7 + k * 2.4 * (1 if i % 2 else -1)
            for j in range(m_): e = e0 + j * 2 * math.pi / m_; q = (.50, .64, .42, .56, .36)[(i + j) % 5]; C.add(x + math.cos(e) * rx * .72, y + math.sin(e) * ry * .62, rx * q, ry * q, near + 1.5 * math.sin(e), heat + .10 * math.sin(e), z - math.sin(e) * ry * .5)
            if rx > 6 and kind != 1 and z < 30: st.shade(gx, gy + 1, rx * .7, rx * .32)
        if n: m = C.mask(30); C.paint(st.back if far else st.front, m, 0, warm)


def heart(st, f):
    """the white-hot heart where water meets fire, first two pictures"""
    if f > 1: return
    x, y = FX, FY - CZ; R = (5.5, 8.0)[f]; D = np.hypot(_gx - x, (_gy - y) * 1.1); A = np.arctan2(_gy - y, _gx - x); c = D < R * (1 + .28 * np.sin(5 * A + f * 2) + .12 * np.sin(9 * A))
    flat(st.impact, c, np.clip(1.15 - D / (R * 1.4), 0, .999), CORE, .3, 3)
    if f == 0:
        for k in range(5): e = k * 1.257 + .3; l = (11, 7, 9, 6, 10)[k]; st.flash.poly([(x + math.cos(e + 1.57) * 1.6, y + math.sin(e + 1.57) * 1.6), (x + math.cos(e) * l, y + math.sin(e) * l * .8), (x - math.cos(e + 1.57) * 1.6, y - math.sin(e + 1.57) * 1.6)], CORE[4])


def spray(st, t):
    """hot drops and sparks thrown out of the blow"""
    r = np.random.default_rng(17); on = st.front.on() | st.back.on()
    for i in range(16):
        a = r.uniform(0, 6.28); v = r.uniform(4.5, 8); vz = r.uniform(2, 6); age = t - r.uniform(0, .8)
        if age <= 0 or age > 7: continue
        d = v * age * (1 - .05 * age); z = CZ + vz * age - .55 * age * age
        if z < 0: continue
        x, y = FX + math.cos(a) * d, FY + math.sin(a) * d * K - z; vx, vy = math.cos(a) * v * .6, math.sin(a) * v * K * .6 - (vz - 1.1 * age) * .6
        if on[int(round(y)), int(round(x))]: continue
        if i % 3: st.debris.line([(x - vx * .6, y - vy * .6), (x, y)], CORE[2 if age > 3 else 3], 1); st.debris.px(x, y, CORE[4 if age < 3.5 else 3], 2 if i % 2 else 1)
        else: drop(st.debris, x, y, 1.7, vx, vy)


def damp(st, k, dry=0.):
    """where the steam settles: dark, damp, with a darker heart"""
    if k <= 0: return
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); n = .8 * wavp(86, X / 15, Y / 13) + .5 * wavp(87, X / 8, Y / 8); e = 30 * k - r + 4.5 * n
    m = isl(cv2.medianBlur((e > 6 + 22 * dry).astype(np.uint8), 5).astype(bool), 24); h = isl(cv2.medianBlur((e > 14 + 18 * dry).astype(np.uint8), 5).astype(bool), 16) & m
    l = st.ground; l.alpha = .20 * (1 - .7 * dry); l.put(m & ~h, hx('#2a1a3c')); l.alpha = .36 * (1 - .7 * dry); l.put(h, hx('#2a1a3c')); l.alpha = 1.


def ring(st, t):
    """a flat ring of steam that runs out over the ground as far as the burst hurts, then lifts and frays"""
    if t < .5 or t > 11: return
    u = min(1, (t - .5) / 5.5); R = 9 + (REACH - 9) * (1 - (1 - u) ** 2.2); w = 2.6 + 2.2 * u; k = clamp((11 - t) / 5)
    X, Y = _gx - FX, (_gy - FY + .8 * t) / K; r = np.hypot(X, Y); A = np.arctan2(Y, X); n = wavp(12, A * 7 / 6.283 * 6, t * .3, 6, 32); m = (np.abs(r - R - 1.5 * n) < w * (.55 + .45 * k) * (1 + .5 * wavp(13, A * 5 / 6.283 * 5, 1.3, 5, 32))) & (n > -1.3 + 1.6 * (1 - k))
    m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 8)
    if not m.any(): return
    T = np.clip(.62 - .35 * np.sin(A) * .5 + .25 * (r - R) / w * -.3, .05, .95)
    for lay, part in ((st.back, Y < 0), (st.dissipate, Y >= 0)): lay.alpha = .62; flat(lay, m & part, T, COOL[1:5], .5, 4); lay.alpha = 1.


def draw(anim, d, phase, f):
    st = Stage(); marks(st, impact_center=(FX, FY - CZ))
    if phase == 'burst':
        t = sum(MS[:f]) / 50; damp(st, min(1, .35 + t / 5)); ring(st, t); steam(st, t, .25 * clamp(1 - t / 6)); heart(st, f); spray(st, t)
        st.pool(FX, FY, (30, 38, 42, 44, 42, 40, 38, 36, 34, 32, 30, 28)[f], GLOW, (.50, .58, .46, .38, .30, .24, .18, .14, .11, .08, .06, .04)[f])
    else:
        t = sum(MS) / 50 + f * 1.4; damp(st, 1, ((f + .5) / ND) ** 1.1); ring(st, t); steam(st, t, -.2 * f / ND)
    return st


def meta(anim, d, phase):
    if phase == 'burst': return attach({'events': [(0, 'impact', {'shake': 'light'}), (0, 'damage_pulse', {'radius_px': REACH})], 'next': 'drift', 'ground_footprint': {'shape': 'ellipse', 'radius_px': REACH}, 'note': 'the column and far billows lie in back (behind the enemy), near billows in front; light is additive. The game hurts every other foe within 38 px at frame 0'})
    return attach({'events': [(ND - 1, 'ground_clear')], 'next': None})


def timeline(anim, d):
    a = 200; b = a + sum(MS)
    return {'len': b + 70 * ND + 200, 'hero': None, 'sprites': slime(0, b + 70 * ND + 200), 'moments': [a + 10, a + 50, a + 110, a + 180, a + 270, a + 400, b + 70, b + 350, b + 700], 'clips': [{'part': 'burst', 'at': a}, {'part': 'drift', 'at': b}]}
