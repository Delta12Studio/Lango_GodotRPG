"""FW - Steam. Tier 2 spray, 86 px. Fire and water in one palm: a short white-hot tongue shoots out, and all round it the water boils off into steam under pressure. The steam rolls forward in fat billows, orange where the heat is still inside, salmon farther out, white on top and cool lilac below, swells as it slows down and climbs. Then it tears, rises and is gone; the ground stays damp and smokes a little.
From the original: the white-hot lance in the middle, the peach and salmon belly of the cloud, the white cauliflower heads that tower at the far end, the warm stripe of light on the ground, the dark damp patch that stays.
Every billow is a lump in the room with its own way (out, aside, up), so the cloud is seen from another side in every direction."""
from dirs import *
from WWW import drop, flat, isl, edge, shift, stain, AQ
from W import rope, CROSS

ID, NAME, TIER = 'FW', 'Steam', 2
N, GO, NR = 12, 3, 16                                                  # one loop = .60 s; the steam leaves her hand at frame 3 of the start (150 ms)
PH = {'start': (10, 50, False), 'sustain': (N, 50, True), 'end': (15, 60, False), 'interrupt': (9, 50, False), 'residue': (NR, 80, True), 'residue_end': (9, 80, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH = 86.
P_ = lambda *c: [hx(x) for x in c]
HOT = P_('#b8301c', '#e8562a', '#fb8a3c', '#ffbb63', '#ffe3a0', '#fff8dc')        # the fire is still in it
WARM = P_('#9c4668', '#cf6c6c', '#ee9a80', '#f9c0a0', '#fee2cc', '#fffaf2')       # salmon: hot steam
COOL = P_('#6f6fae', '#9696cc', '#bdbde4', '#dcdbf2', '#f4f3fc', '#ffffff')       # spent steam: white, lilac in the shade
CORE = P_('#c5321a', '#f0632a', '#ff9d3e', '#ffd873', '#fff6c8', '#ffffff')       # the lance
RIMS = (hx('#7d1f24'), hx('#8a4460'), hx('#5d5c98'))
GLOW = (255, 132, 40)
UP = {'N': 30, 'NE': 32, 'NW': 32, 'E': 34, 'W': 34, 'SE': 27, 'SW': 27, 'S': 20}      # how high the billows climb on their way, px; less toward the viewer, where they would hide her
FAR = {'S': 10, 'SE': 5, 'SW': 5}                                      # and there they swell a little farther out


class Cloud:
    """billows: lumps in the picture, the nearest one wins. Every pixel knows which way its surface looks and how hot it is"""
    def __init__(s): s.near = np.full((H, W), -1e4, np.float32); s.nx, s.ny, s.nz, s.h, s.z = (np.zeros((H, W), np.float32) for _ in range(5))
    def add(s, x, y, rx, ry, near, heat, z):
        if rx < 1.1 or ry < .9: return
        x0, x1, y0, y1 = max(0, int(x - rx)), min(W, int(x + rx) + 2), max(0, int(y - ry)), min(H, int(y + ry) + 2)
        if x1 <= x0 or y1 <= y0: return
        dx = (_gx[y0:y1, x0:x1] - x) / rx; dy = (_gy[y0:y1, x0:x1] - y) / ry; dy = np.where(dy > 0, dy * 1.28, dy); q = 1 - dx * dx - dy * dy; c = np.sqrt(np.clip(q, 0, 1)); n = near + c * rx * .8; m = (q > 0) & (n > s.near[y0:y1, x0:x1])
        for a, b in ((s.near, n), (s.nx, dx), (s.ny, dy), (s.nz, c), (s.h, heat), (s.z, z)): a[y0:y1, x0:x1][m] = (b if np.ndim(b) == 0 else b[m])
    def mask(s, isle=10):
        m = s.near > -9e3; m = cv2.medianBlur(m.astype(np.uint8), 3).astype(bool) & m; m = isl(m, isle); return m | (~m & ~isl(~m, 9) & (s.near > -9e3))
    def paint(s, lay, m, T=0., warm=0.):
        if not m.any(): return
        g = lambda a, k: cv2.GaussianBlur(np.where(m, a, 0).astype(np.float32), (0, 0), k) / (cv2.GaussianBlur(m.astype(np.float32), (0, 0), k) + 1e-3)
        nx, ny, nz = g(s.nx, .8), g(s.ny, .8), g(s.nz, .8); nr = np.where(m, s.near, 0); ao = np.clip((nr - g(nr, 3.5)) * .045, -.30, .16); L = -.46 * nx - .74 * ny + .10 * (nz - .6) + 1.2 * ao + .010 * np.clip(g(s.z, 2) - 34, -12, 22); t = np.clip(.56 + .60 * L, .03, .999); h = g(s.h, 2.0) + warm - .36 * L + .10 * wavp(81, _gx / 13, _gy / 11, 64, 64)
        a, b = m & (h > .68), m & (h > .24); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIMS[2]); o = cv2.dilate((m & (h > .24)).astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o & ~cv2.dilate((m & (h <= .24)).astype(np.uint8), CROSS).astype(bool), RIMS[1]); o = cv2.dilate(a.astype(np.uint8), CROSS).astype(bool) & ~m; lay.put(o, RIMS[0])
        flat(lay, m, t, COOL, .6, 9, keep=m & ~b); flat(lay, m, np.clip(t - .02, 0, .999), WARM, .6, 9, keep=b & ~a); flat(lay, m, np.clip(t + .06, 0, .999), HOT, .6, 9, keep=a)


# ================================================================================================ THE BILLOWS
def billows(d, T, rel=None, stop=None, hurry=1., cool=0.):
    """every billow: (x, y, rx, ry, near, heat, height, ground x, ground y, turn, number, how old 0..1)"""
    out = []; w_ = T / N
    for i, age, life, r in cyc(T, N, 22, (13, 17), 47, rel, stop):
        if stop is not None: age = age + (hurry - 1) * max(0, T)
        k = age / life
        if k >= 1: continue
        big = (1.0, .62, .84, .50, 1.18)[i % 5]; s = eout(k, 1.75); u = 17 + (64 + FAR.get(d.name, 0) + 12 * r.uniform(-1, 1)) * s; side = r.uniform(-1, 1); v = side * (2 + 19 * s); z = 26 + (3 + UP[d.name] * (.55 + .75 * r.uniform())) * k ** 1.7 - 9 * s * (1 - k) + side * 0 - 5 * (1 - big) * s; R = (3.6 + 12.5 * big * min(1, k / .55) ** .75); fade = clamp((k - .66) / .34); R *= 1 - .80 * fade ** 1.5; heat = 1.10 - 1.22 * k ** .85 - cool * (1 - .3 * r.uniform()); x, y = d.P(u, v, z); q = (1 - s) ** 2; x0, y0 = d.P(17, 0, 26); x += (d.hand[0] + d.dx * 5 - x0) * q; y += (d.hand[1] + d.dy * 5 * K - y0) * q; gx, gy = d.P(u, v)
        out.append((x, y, R * (1 + .30 * fade), R * (.92 - .30 * fade), .55 * (gy - FY) + .10 * z, heat, z, gx, gy, r.uniform(0, 6.28) + (1 if v > 0 else -1) * 2.2 * k, i, k))
    return out


def steam(st, lay, d, T, rel=None, stop=None, hurry=1., cool=0., warm=0., shade=1.):
    """the whole cloud: every billow carries four or five smaller heads that roll over it"""
    C = Cloud(); B = billows(d, T, rel, stop, hurry, cool)
    for x, y, rx, ry, near, heat, z, gx, gy, a, i, k in B:
        if k > .72 and rx < 7.5: continue                            # torn to nothing
        C.add(x, y, rx, ry, near, heat, z); n = 5 if rx > 8 else 3
        for j in range(n): e = a + j * 2 * math.pi / n + .5 * math.sin(i + j * 2.4); q = (.50, .64, .42, .56, .36)[(i + j) % 5]; C.add(x + math.cos(e) * rx * .72, y + math.sin(e) * ry * .66, rx * q, ry * q * 1.02, near + 1.5 * math.sin(e), heat + .10 * math.sin(e), z - math.sin(e) * ry * .5)
        if shade and rx > 4 and math.hypot(gx - FX, (gy - FY) / K) > 24: st.shade(gx, gy + 1, rx * 1.02, rx * .52)
    m = C.mask(60); C.paint(lay, m, T, warm); return C, m


# ================================================================================================ THE LANCE
def lance(lay, d, T, C, m, s1=1., s0=0., hot=0.):
    """the white-hot tongue inside: two strands of fire wound round each other, ragged, gone in the cloud after half the way"""
    w_ = T / N; L = 50 * s1; n = 70; s = np.linspace(s0, 1, n); u = 14 + L * s; x, y = d.P(u, 2.2 * np.sin(2 * math.pi * (s * 1.1 - w_ * 2)) * s, 26 - 3 * s + 2.0 * np.sin(2 * math.pi * (s * 1.3 - w_ * 2) + 1) * s); x0, y0 = d.P(14, 0, 26); q = (1 - s) ** 1.6; x = x + (d.hand[0] - x0) * q; y = y + (d.hand[1] - y0) * q
    for k, (wd, dk) in enumerate(((6.8, -.30), (4.0, .22))):
        w = wd * np.clip(s * 5 + .42, 0, 1) * np.clip((1 - s) / .62, 0, 1) ** .62 * (1 + .30 * wavp(90 + k, s * 5 - w_ * 5, .5, 5, 32).ravel() * np.minimum(1, s * 3)) * (1 if not s0 else np.clip((s - s0) / .3, .1, 1)); M = rope(x, y, np.maximum(w, .7), 2 * math.pi * (s * 1.3 - w_ * 2), 2, .28); on, q_, c, h, up = M; on = isl(on, 8)
        near = .55 * (d.P(14 + L * q_, 0)[1] - FY) + 24 * (1 - 1.18 * q_) + 4 * k; on &= ~m | (near > C.near); a = wavp(93 + k, c * 1.6, q_ * 6 - w_ * 6, 32, 6); t = .56 + dk + .18 * a + .16 * h + .10 * up - .22 * q_ + hot
        if k == 0: lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on & ~m, RIMS[0])
        flat(lay, on, np.clip(t, .03, .999), CORE, .5, 4)


def spray(st, lay, d, T, rel, stop):
    """hot drops and sparks that shoot out of the steam"""
    on = lay.on()
    for i, age, life, r in cyc(T, N, 9, (5, 8), 31, rel, stop):
        k = age / life; a = r.uniform(-.62, .62); v0 = r.uniform(7.5, 12); R = 20 + v0 * age * (1 - .28 * k); z = 25 + r.uniform(-1, 4) * age - .35 * age * age
        if z < 0 or R > 98: continue
        x, y = d.P(R * math.cos(a), R * math.sin(a), z); vx, vy = (d.dx * math.cos(a) + d.ax * math.sin(a)) * 5, (d.dy * math.cos(a) + d.ay * math.sin(a)) * 5
        if not (2 < x < W - 3 and 2 < y < H - 3) or on[int(y) - 2:int(y) + 3, int(x) - 2:int(x) + 3].any(): continue
        if i % 3: st.debris.line([(x - vx * .7, y - vy * .7), (x, y)], CORE[2 if k > .5 else 3], 1); st.debris.px(x, y, CORE[4 if k < .6 else 3], 2 if i % 2 else 1)
        else: drop(st.debris, x, y, (1.8, 2.3)[i % 2], vx, vy)


# ================================================================================================ THE GROUND
def damp(st, d, g, dry=0.):
    """the place where the steam has settled: dark, damp, with a darker heart"""
    x, y = d.P(60 + FAR.get(d.name, 0)); X, Y = _gx - x, (_gy - y) / K; a = X * d.dx + Y * d.dy * 1.0; b = np.hypot(X, Y); r = np.sqrt(np.maximum(b * b - .30 * a * a, 0)); n = .8 * wavp(86, (X + 90) / 15, (Y + 90) / 13) + .5 * wavp(87, (X + 90) / 8, (Y + 90) / 8); e = 25 * g - r + 4.5 * n; near = np.hypot(_gx - FX, (_gy - FY) / K) < 25; e = np.where(near, -9, e); m = isl(cv2.medianBlur((e > 16 * dry).astype(np.uint8), 5).astype(bool), 24); h = isl(cv2.medianBlur((e > 9 + 20 * dry).astype(np.uint8), 5).astype(bool), 16) & m; l = st.ground; l.alpha = .20 * (1 - .75 * dry); l.put(m & ~h, hx('#2a1a3c')); l.alpha = .38 * (1 - .7 * dry); l.put(h, hx('#2a1a3c')); l.alpha = 1.


def wisps(st, d, T, n_, stop=None, g=1.):
    """little curls of steam that rise from the damp ground"""
    C = Cloud(); lay = st.back if d.away else st.front
    for i, age, life, r in cyc(T, n_, 5, (12, 15.5), 55, None, stop):
        k = age / life; u, v = (44 + FAR.get(d.name, 0) + (i * .618 % 1) * 32, ((i * .382 + .25) % 1 - .5) * 42); x, y = d.P(u, v); sg = 1 if i % 2 else -1; b = (1.0, .74, 1.2)[i % 3] * g * math.sin(math.pi * min(1, (k + .04) ** .8)) ** .75; x += sg * (6 * k + 1.5 * math.sin(k * 6)); y0 = y - 2 - 21 * k ** 1.25
        for j, (ax, ay, q) in enumerate(((-.95, .10, .62), (0, -.22, 1.), (.92, .04, .70), (.45, -.50, .60), (-.40, -.48, .52), (1.6, .22, .38))): w = q * (5.4 + 2.0 * k) * b; C.add(x + sg * ax * (6.2 + 3 * k) * b + .8 * math.sin(k * 7 + j * 2), y0 + ay * 6.0 * b - 2.5 * k * (j % 3), w, w * (.80 - .22 * k), .5 * (y - FY) + j * .3, -.1, 34 + 14 * k)
    m = C.mask(8)
    if m.any(): C.paint(lay, m, 0, -.6)


# ================================================================================================ THE PARTS
def gather(st, d, f):
    """frames 0-2: sparks and drops are pulled into her palm; where they meet it begins to hiss: a glowing heart in a collar of steam"""
    lay = st.cast_back if d.name == 'N' else st.cast; x, y = d.hand_at(f); R = np.random.default_rng(23); out = math.atan2(y - FY + 24, x - FX)
    for i in range(12):
        a, r0, o = out + R.uniform(-1.7, 1.4), R.uniform(16, 30), R.uniform(-1.6, 1.4); t = (f - o) / 2.6
        if 0 <= t < 1: q = r0 * (1 - t) ** 1.2 + 5; e = a + (.9 if i % 2 else -.7) * t; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85; vx, vy = -math.cos(e) * 4, -math.sin(e) * 4; (drop(lay, X, Y, (1.3, 1.8)[i % 4 // 2], vx, vy) if i % 2 else (lay.line([(X - vx, Y - vy), (X, Y)], CORE[2], 1), lay.px(X, Y, CORE[4], 2)))
    C = Cloud(); g = (.55, .9, 1.15)[f]
    for j in range(6): e = j * 1.047 + f * .7 + .4 * math.sin(j * 2.2); q = (4.0 + 1.3 * (j % 3)) * g; C.add(x + math.cos(e) * q, y + math.sin(e) * q * .8 - 1, (3.2 + .8 * (j * 2 % 3)) * g, (3.0 + .8 * (j * 2 % 3)) * g, math.sin(e) * 2, .55 + .25 * math.sin(e), 30)
    m = C.mask(5); C.paint(lay, m); D = np.hypot(_gx - x, (_gy - y) * 1.1); A = np.arctan2(_gy - y, _gx - x); c = D < (2.4, 3.6, 4.6)[f] * (1 + .25 * np.sin(3 * A + f * 2)); flat(lay, c, np.clip(1.10 - D / 7, 0, .999), CORE, .3, 3); st.pool(FX + d.dx * 14, FY + d.dy * 14, 20 + 5 * f, GLOW, .16 + .07 * f)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand_at(f) if phase == 'start' else d.hand); st.mark('impact_center', *d.P(64)); st.mark('max_reach', *d.P(REACH))
    if phase == 'residue': damp(st, d, 1); wisps(st, d, f, NR); return st
    if phase == 'residue_end': damp(st, d, 1, ((f + .6) / 9) ** 1.2); wisps(st, d, f * 1.4, NR, 0, 1 - .06 * f); return st
    if phase == 'start' and f < GO: gather(st, d, f); return st
    lay = st.back if d.away else st.front
    if phase in ('start', 'sustain'):
        T = f - 10 if phase == 'start' else f; rel = -7.6 if phase == 'start' else None; h = max(0, 1 - (f - 3) / 4.5) if phase == 'start' else 0; op = (.30, .58, .86, 1, 1, 1, 1)[f - 3] if phase == 'start' else 1; damp(st, d, clamp((f - 5) / 5)) if phase == 'start' and f > 5 else damp(st, d, 1) if phase == 'sustain' else None
        C, m = steam(st, lay, d, T, rel, None, 1, 0, .55 * h); lance(lay, d, T, C, m, op, 0, .12 * h); spray(st, lay, d, T, rel, None)
        for q, r, k in ((30, 30, .40), (54, 36, .30)):
            if 14 + 50 * op > q - 8: st.pool(*d.P(q), r, GLOW, k + .10 * h)
        return st
    damp(st, d, 1); v = {'end': 1.12, 'interrupt': 2.1}[phase]; c = {'end': .085, 'interrupt': .14}[phase] * f; C, m = steam(st, lay, d, f, None, 0, v, c, 0); k = {'end': (.80, .45), 'interrupt': (.45,)}[phase]
    if f < len(k): lance(lay, d, f, C, m, 1, 1 - k[f])
    for q, r, a in ((34, 30, .40), (56, 34, .30)): st.pool(*d.P(q), r, GLOW, a * max(0, 1 - f / (4.5 if phase == 'end' else 2.5)))
    spray(st, lay, d, f, None, 0) if f < (5 if phase == 'end' else 2) else None
    if phase == 'end' and f > 8 or phase == 'interrupt' and f > 5: wisps(st, d, f - (15 if phase == 'end' else 9), NR, None, clamp((f - (8 if phase == 'end' else 5)) / (6 if phase == 'end' else 3.5)))
    return st


def draw(anim, d, phase, f): return fwa_draw(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return fwa_meta(d, phase)
    ev = {'start': [(3, 'release'), (5, 'first_contact'), (8, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (6, 'damage_pulse')], 'end': [(0, 'emission_stops'), (2, 'lance_gone'), (14, 'cloud_gone')], 'interrupt': [(0, 'emission_stops'), (8, 'cloud_gone')], 'residue': [], 'residue_end': [(8, 'ground_clear')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': 30, 'angle_degrees': 40}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]}


VIEW = {'forward': ((230, 230), lambda dn: (round(115 - DIRS[dn][0] * 54), round(138 - DIRS[dn][1] * (50 if DIRS[dn][1] > 0 else 50))))}


def timeline(anim, d):
    if anim == 'area': return fwa_timeline(d)
    return {'len': 3400, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1050, 'idle')], 'moments': [110, 160, 210, 310, 450, 800, 1200, 1450, 1750, 2300], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 500, 'until': 1100}, {'part': 'end', 'at': 1100}, {'part': 'residue', 'at': 2000, 'until': 2640}, {'part': 'residue_end', 'at': 2640}]}


# ================================================================================================ AREA: the ground round her boils, then bursts into a ring of hot steam
# The game (element_caster.gd cast_area, mayhem_wave.gd): a ring centred on her, tier 2 = two steps: 0.10 s (radius 33) and 0.25 s (radius 66). No ground patch is left.
# Her pose cast_area (18 pictures a second): the arm goes up (1-3), is thrust out on frame 4 (222 ms), holds (5-6), rests (7).
# Story, as in the original: a hissing heart of fire and water catches on the palm she raises, and the ground round her answers: a ring of water wells up and boils (100 ms, the first step).
# On the thrust she flings the heart into it; the ring bursts into hot orange steam that races out to the edge (250 ms, the second step), rolls up into fat billows, cools to white and lilac,
# tears and rises away; the damp ring dries. All of it passes close round her, so both parts are drawn for each direction: 6 px stay free round her silhouette, 14 px round her feet.
# Every new name here starts with fwa_ (other spells import this file).
from poses import load as fwa_pose
from WWW import FOAM as fwa_FOAM, RIM as fwa_RIM

fwa_R = 66                                                            # the game's radius (ground px)
fwa_RW = 28                                                           # the ring of water that wells up (ground px): its inner edge stays 20 px off her feet
fwa_AT = 100                                                          # the part burst starts 100 ms after the cast (the game's first step)
fwa_MS = [50] * 18 + [80] * 6                                         # ground: 0-2 the water wells up and boils, 3 it heaves, 4-10 it soaks away, the damp ring stays and dries (17-23)
fwa_NS = 21                                                           # steam: 0-2 little jets, 3 it bursts, 4-7 towers race out and climb, 8-13 the heads tear off, 13-20 long veils rise and thin out
fwa_PH = {'cast': (9, [50, 50, 50, 72] + [50] * 5, False), 'ground': (len(fwa_MS), fwa_MS, False, 'any'), 'steam': (fwa_NS, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': fwa_PH, 'kind': 'steam_ring', 'body': 'cast_hold'}
VIEW['area'] = ((200, 176), lambda dn: (100, 122))
fwa_CT = (0, 50, 100, 150, 222, 272, 322, 372, 422, 472)              # when each frame of cast begins (ms)
# her hand in frames 1, 2, 3 of cast_area (the arm going up); from frame 4 on it is d.hand
fwa_HANDS = {'N': ((-7, -42), (-8, -45), (-8, -45)), 'NE': ((21, -30), (15, -38), (15, -38)), 'E': ((15, -19), (18, -27), (14, -38)), 'SE': ((18, -33), (14, -42), (14, -42)),
             'S': ((10, -31), (8, -29), (8, -29)), 'SW': ((-16, -33), (-13, -42), (-13, -42)), 'W': ((-14, -40), (-13, -44), (-12, -44)), 'NW': ((-20, -30), (-13, -41), (-13, -41))}


def fwa_hand(d, f):
    if f >= 4: return d.hand
    p = fwa_HANDS[d.name][max(0, f - 1)]; return FX + p[0], FY + p[1]


@lru_cache(None)
def fwa_sprites(anim, dn):
    out = []
    for a in fwa_pose(anim, dn): m = np.zeros((H, W), bool); ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = True; out.append(m)
    return out


@lru_cache(None)
def fwa_keep(dn, t0, t1, grow):
    """her silhouette in every picture that can be on screen between t0 and t1 ms after the cast, grown by `grow` px: nothing of the spell lies there.
    After the cast pose both cast_hold and idle count (the game may show either)"""
    m = np.zeros((H, W), bool); S = fwa_sprites('cast_area', dn)
    if t0 < 444:
        for k in range(int(t0 * 18 / 1000), min(len(S) - 1, int((min(t1, 444) - 1) * 18 / 1000)) + 1): m |= S[k]
    if t1 > 389:
        for q in fwa_sprites('cast_hold', dn) + fwa_sprites('idle', dn): m |= q
    if grow: m = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0
    return m


@lru_cache(None)
def fwa_room(dn, t0, t1):
    """distance of every pixel from her silhouette"""
    return cv2.distanceTransform((~fwa_keep(dn, t0, t1, 0)).astype(np.uint8), cv2.DIST_L2, 5)


def fwa_oval(a, r, z=0.): return FX + math.cos(a) * r, FY + math.sin(a) * r * K - z


def fwa_way(d, a, bow, n=20):
    """the way of the flung heart: from her palm, bowing out away from her, down to the water ring at angle a"""
    hx_, hy = d.hand; x1, y1 = fwa_oval(a, fwa_RW); mx, my = (hx_ + x1) / 2, (hy + y1) / 2; ox, oy = mx - FX, my - (FY - 24); l = math.hypot(ox, oy) + 1e-6; cx, cy = mx + ox / l * bow, my + oy / l * bow
    return [((1 - t) ** 2 * hx_ + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * hy + 2 * t * (1 - t) * cy + t * t * y1) for t in np.linspace(0, 1, n)]


@lru_cache(None)
def fwa_launch(dn):
    """-> (angle on the ground, bow): where the heart lands. Close to the hand, in the way she thrusts, and its way keeps 9 px off her"""
    d = Dir(dn); D = fwa_room(dn, 222, 372); hx_, hy = d.hand; face = math.atan2(d.dy / K, d.dx); best = None
    for deg in range(0, 360, 4):
        for bow in (3, 6, 9, 12, 15):
            a = math.radians(deg); P = fwa_way(d, a, bow); x1, y1 = P[-1]
            hit = sum(max(0, 9.5 - D[int(round(q)), int(round(p))]) for p, q in P if math.hypot(p - hx_, q - hy) > 7) + 3 * max(0, 13 - D[int(round(y1)), int(round(x1))])
            c = .5 * sum(math.dist(p, q) for p, q in zip(P, P[1:])) + 7 * hit + .3 * bow + 9 * (1 - math.cos(a - face))
            if best is None or c < best[0]: best = (c, a, bow)
    return best[1], best[2]


# ------------------------------------------------------------------------------------------------ cast: the heart on her palm, flung into the ground
def fwa_cast(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); x, y = fwa_hand(d, f); st.mark('emission', x, y); lay = st.cast_back if d.name == 'N' else st.cast; t0, t1 = fwa_CT[f], fwa_CT[f + 1]
    M6 = fwa_keep(d.name, t0, t1, 6); a0, bow = fwa_launch(d.name); P = fwa_way(d, a0, bow); lx, ly = P[-1]
    if f >= 4: st.mark('heart_lands', lx, ly)
    if f <= 3:                                                         # sparks and drops are pulled into the palm from the open air; the heart hisses in a collar of steam
        tx, ty = fwa_hand(d, 3); out = math.atan2(ty - (FY - 26), tx - FX); R = np.random.default_rng(23)
        for i in range(11):
            a, r0, o = out + R.uniform(-1.5, 1.5), R.uniform(15, 27), R.uniform(-1.8, 1.6); t = (f - o) / 2.8
            if not 0 <= t < 1: continue
            q = r0 * (1 - t) ** 1.2 + 4; e = a + (.8 if i % 2 else -.7) * t; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .85; vx, vy = -math.cos(e) * 4, -math.sin(e) * 4
            if M6[int(round(Y)), int(round(X))] and math.hypot(X - x, Y - y) > 8: continue
            if i % 2: drop(lay, X, Y, (1.2, 1.7)[i % 4 // 2], vx, vy)
            else: lay.line([(X - vx, Y - vy), (X, Y)], CORE[2], 1); lay.px(X, Y, CORE[4], 2)
        g = (.45, .70, .92, 1.10)[f]; C = Cloud()
        for j in range(6): e = j * 1.047 + f * .7 + .4 * math.sin(j * 2.2); q = (3.0 + 1.0 * (j % 3)) * g; C.add(x + math.cos(e) * q, y + math.sin(e) * q * .8 - 1, (2.6 + .6 * (j * 2 % 3)) * g, (2.4 + .6 * (j * 2 % 3)) * g, math.sin(e) * 2, .55 + .25 * math.sin(e), 30)
        m = C.mask(4); C.paint(lay, m); D = np.hypot(_gx - x, (_gy - y) * 1.1); A = np.arctan2(_gy - y, _gx - x); c = D < (1.8, 2.8, 3.6, 4.4)[f] * (1 + .25 * np.sin(3 * A + f * 2)); flat(lay, c, np.clip(1.10 - D / 7, 0, .999), CORE, .3, 3)
        st.pool(x, y, (8, 9, 10, 11)[f], GLOW, (.12, .18, .24, .30)[f], 1)
    else:                                                              # 4: the thrust flings the heart along its way into the ring; 5-8 the trail breaks into puffs that rise and cool
        k = f - 4; C = Cloud(); n = len(P)
        for i, (px_, py_) in enumerate(P):
            if i < 2 or (k >= 1 and i % 2) or (k >= 2 and i % 4) or k >= 4: continue
            s = i / (n - 1); r = (1.5 + 2.6 * s) * (1, 1.2, 1.3, 1.25)[k]; C.add(px_ + .6 * k * math.sin(i), py_ - 2.2 * k * (1 - .4 * s), r, r * .9, py_ * .55, (1.10, .62, .30, .05)[k] + .1 * s, 30)
        if k <= 2:                                                     # where it lands: a puff that swells and lifts
            r = (4.5, 6.0, 6.2)[k]; C.add(lx, ly - 2 - 3 * k, r, r * .85, ly * .55 + 3, (1.15, .70, .35)[k], 20); C.add(lx + 3.5, ly - 4 - 3.5 * k, r * .62, r * .55, ly * .55 + 4, (1.0, .5, .2)[k], 22); C.add(lx - 3.2, ly - 3 - 3 * k, r * .55, r * .5, ly * .55 + 2, (1.0, .6, .3)[k], 21)
        if k <= 2:                                                     # a wisp leaves the palm
            r = (2.2, 2.8, 2.4)[k]; C.add(x + .8 * k, y - 3 - 3 * k, r, r * .9, 99, (.6, .2, -.2)[k], 40)
        m = C.mask(3) & ~(M6 & (np.hypot(_gx - x, _gy - y) > 8)); C.paint(lay, m, 0, (.45, .2, 0, 0, 0)[k])
        if k == 0:                                                     # the white-hot core of the throw, and drops that splash where it lands
            Q = [p for i, p in enumerate(P) if i >= 1]; lay.line(Q, CORE[4], 1)
            for j in range(5): b = a0 + (j - 2) * .7; v = 4 + j % 2 * 2; drop(st.debris, lx + math.cos(b) * (5 + v * .5), ly + math.sin(b) * (5 + v * .5) * K - 3 - j % 3, 1.3 + .3 * (j % 2), math.cos(b) * v, -2.5)
        st.pool(lx, ly, (16, 14, 11, 8, 5)[k], GLOW, (.34, .22, .12, .06, .02)[k]); st.pool(x, y, (10, 8, 6, 4, 3)[k], GLOW, (.16, .08, .04, .02, 0)[k], 1)
    for l in st.L.values(): l.cut(M6 & (np.hypot(_gx - x, _gy - y) > 9))
    return st


# ------------------------------------------------------------------------------------------------ the steam (shared with the other area spells of the steam family)
# Steam is a thickness field, never a heap of balls: towers of clearly different height that lean outward and up, low rolls that boil at their feet, tops that tear off,
# and at the end a few long veils that stretch, rise and thin out. Three tones each (soft lilac shade low right, body, light top left), no outline; the thin edge is dithered see-through.
fwa_COOL3 = P_('#b3b0d9', '#e4e2f5', '#fdfcff')                         # spent steam
fwa_WARM3 = P_('#dc9a8b', '#f8caaf', '#fff2e3')                         # hot steam: salmon, peach
fwa_HOT3 = P_('#ec6c33', '#ffa858', '#ffdd98')                          # the fire still inside it
fwa_BY = np.tile((np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + .5) / 16, (H // 4 + 1, W // 4 + 1))[:H, :W]


def fwa_add(D, Hm, x, y, sx, sy, k, heat, ang=0., Tm=None, thin=0.):
    """one soft lump of steam: thickness k, sx px along the angle ang, sy across. Hm gathers heat x thickness, Tm how thin it has grown (0..1) x thickness"""
    if k <= .01 or sx < .5 or sy < .5: return
    r = 3 * max(sx, sy); x0, x1, y0, y1 = max(0, int(x - r)), min(W, int(x + r) + 1), max(0, int(y - r)), min(H, int(y + r) + 1)
    if x1 <= x0 or y1 <= y0: return
    X, Y = _gx[y0:y1, x0:x1] - x, _gy[y0:y1, x0:x1] - y; c, s_ = math.cos(ang), math.sin(ang); u, v = X * c + Y * s_, -X * s_ + Y * c; g = k * np.exp(-.5 * ((u / sx) ** 2 + (v / sy) ** 2))
    D[y0:y1, x0:x1] += g; Hm[y0:y1, x0:x1] += g * heat
    if Tm is not None and thin: Tm[y0:y1, x0:x1] += g * thin


def fwa_tear(D, e, k=1.0, holes=0.0):
    """the field is pushed about by noise that rises with it, and holes open in it as it thins"""
    u, v = _gx / 11, _gy / 11 + e * .35; wx = wavp(61, u, v, 40, 40); wy = wavp(62, u, v, 40, 40); n3 = wavp(63, _gx / 7, _gy / 6 + e * .5, 64, 64)
    D = cv2.remap(D.astype(np.float32), np.float32(_gx + 4.0 * k * wx), np.float32(_gy + 3.0 * k * wy), cv2.INTER_LINEAR); return D * np.clip(1 - .15 * k + .28 * min(1, k) * n3 - holes, 0, 1.4)


def fwa_vapour(lay, D, Hm, cut=.24, fringe=.32, keep=None, Tm=None):
    """paint a steam field: cool, warm or hot by the heat it carries, three tones each, no outline, the thin edge dithered see-through; where it has thinned out (Tm) the whole veil is dithered"""
    b = blur(D, .9); on = b > cut
    if keep is not None: on &= keep
    if not on.any(): return
    t = np.clip((b - cut) / (1 - cut), 0, 1); l = .40 + .62 * lit(D, 2.6) + .30 * (blur(t, 2) - .35); q = np.clip(blur(l.astype(np.float32), 1.2) * 3, 0, 2).astype(np.uint8) + 1; q[~on] = 0; q = tidyq(q, 8, 12); on = q > 0
    h = blur(Hm, 1.6) / np.maximum(blur(D, 1.6), 1e-3) + .10 * wavp(71, _gx / 6, _gy / 5, 64, 64); w_ = isl(on & (h > .40), 6); o = isl(w_ & (h > .86), 5)
    see = on & ((t > fringe) | (fwa_BY < t / fringe))
    th = np.clip(blur(Tm, 1.6) / np.maximum(blur(D, 1.6), 1e-3), 0, 1) if Tm is not None else np.zeros_like(D); lv = np.digitize(th, (.35, .70))      # 0 solid, 1 thinning, 2 a thin veil
    a0 = lay.alpha
    for k, al in enumerate((1.0, .74, .50)):
        lay.alpha = a0 * al
        for pal, m in ((fwa_COOL3, see & ~w_), (fwa_WARM3, see & w_ & ~o), (fwa_HOT3, see & o)):
            for i, c in enumerate(pal): lay.put(m & (q == i + 1) & (lv == k), c)
    lay.alpha = a0


@lru_cache(None)
def fwa_towers(n, seed):
    """the towers of a ring: (angle, height share, width share, lean, when it tears, lasts into the end). Tallest at the back and the sides, low in front of her, never two alike"""
    r = np.random.default_rng(seed); hs = (1.0, .42, .80, .30, .94, .56, .36, .86, .48, 1.08, .40, .70, .60, .90, .33, .76); out = []
    for i in range(n):
        a = (i + r.uniform(-.34, .34)) / n * 2 * math.pi; sn, cs = math.sin(a), math.cos(a); g = (1 - .66 * max(0, sn) ** 1.1) * (.80 + .26 * abs(cs)); hf = hs[i % 16] * r.uniform(.9, 1.1)
        out.append((a, hf * g, r.uniform(.8, 1.2), r.uniform(.22, .55), r.uniform(.8, 1.2) * (.75 + .45 * hf), hf * g > .62))
    return out


def fwa_rsteam(e, rad, top=34., wid=6.5, n=14, seed=5, cool=.15, late=7., rolls=22, life=1.0, end=99.):
    """a ring of steam towers e frames after it bursts. rad(e) = ground radius, top = the tallest tower (px), wid = how wide a tower is, late = when the tops tear off, life stretches the end, end = when the last veil is gone.
    -> (thickness behind her feet line, its heat, thickness in front, its heat, [(ground x, ground y, size)] for shadows, thinness behind, thinness in front)"""
    Db, Hb, Df, Hf, Tb, Tf = (np.zeros((H, W), np.float32) for _ in range(6)); sh = []
    if e < 0: return Db, Hb, Df, Hf, sh, Tb, Tf
    for i, (a, hf, wf, lean, tear, stays) in enumerate(fwa_towers(n, seed)):
        e_ = e - .12 * (i % 3); grow = eout(clamp(e_ / 3.4), 2)
        if e_ < 0: continue
        t0 = late * tear * (1 if stays else .55 + .45 * hf / .62); q = clamp((e_ - t0) / (3.0 * life)); v = clamp((e_ - t0 + 1) / (8.5 * life)) if stays else 0.; v = max(v, 1 - (end - e) / 4.5) if v > 0 else v      # q: the tower breaks up; v: what stays of a tall one is a veil
        if q >= 1 and (not stays or v >= 1): continue
        R = rad(e_); h = top * hf * (.25 + .75 * grow); w = wid * wf * (.45 + .55 * grow); gx, gy = FX + math.cos(a) * R, FY + math.sin(a) * R * K
        D, Hm, Tm = (Db, Hb, Tb) if gy < FY else (Df, Hf, Tf); heat0 = 1.12 - cool * e_; sg = 1 if i % 2 else -1; lift = 7 * q * top / 34
        if q < .5: sh.append((gx, gy, w * 1.3))
        if q < 1:
            for j, (f_, ox, sz, kk) in enumerate(((.10, -.55, 1.30, .9), (.12, .60, 1.15, .9), (.38, .22, 1.05, 1.0), (.64, -.25, .95, 1.0))):      # a stack of billows: wide boiling foot, narrower neck
                z = h * f_ * (1 + .9 * q) + lift; o = lean * z; tx, ty = -math.sin(a), math.cos(a) * K
                x = gx + math.cos(a) * o + tx * ox * w + 1.1 * math.sin(e * .9 + i + j); y = gy + math.sin(a) * o * K + ty * ox * w - z
                sx = w * sz * (1 + .14 * math.sin(e * 1.3 + i * 2 + j)) * (1 - .4 * q); fwa_add(D, Hm, x, y, sx, sx * (.95 + .9 * q), kk * (1 - .45 * q), heat0 - .45 * f_, 0., Tm, q)      # it breaks up by thinning (dithered), not into crumbs
            tq = clamp((e_ - (t0 - 2.5)) / 4)                          # the head: a cauliflower that rolls over, then tears off and rises away, stretched
            for j, (ox, oz, sz) in enumerate(((0, 0, 1.30), (-.72, -.35, .80), (.70, -.42, .74))):
                if hf < .35 and j: continue
                z = h * .9 + oz * w + 11 * tq ** 1.3 * top / 34 + lift; o = lean * z * 1.12; x = gx + math.cos(a) * o - math.sin(a) * ox * w * (1 + .5 * tq) + sg * 5 * tq * tq; y = gy + math.sin(a) * o * K + math.cos(a) * K * ox * w - z
                rl = (i % 2 == 0) and j == 0; ang = math.atan2(math.sin(a) * K - 1.3, math.cos(a)) if rl else 0.
            fwa_add(D, Hm, x, y, w * sz * (1.55 if rl else 1) * (1 - .30 * tq), w * sz * (.62 if rl else 1) * (.95 + .8 * tq), (1 - .45 * tq) * (1 - .5 * q), heat0 - .70, ang, Tm, max(q, .55 * tq))
        if v > 0:                                                      # the veil: a long ribbon that climbs from where the tower stood, sways, stretches and thins out
            L = min(h * (1.0 + .8 * v) + 6, 92 - h * .1); b0 = 4 * v * top / 34; m = 7
            for j in range(m):
                f_ = (j + .5) / m; z = b0 + L * f_; o = lean * z * .8; x = gx + math.cos(a) * o + sg * (3 + 9 * v) * f_ * f_ + 2.2 * math.sin(3.2 * f_ + e * .45 + i); y = gy + math.sin(a) * o * K - z
                sx = w * (.80 - .35 * f_) * (1 - .35 * v); fwa_add(D, Hm, x, y, sx, L / m * 1.05, .95 * min(1, (e_ - t0 + 1) / 1.5) * (1 - .25 * f_) * (1 - .55 * v * v), -.2, .12 * sg * f_, Tm, .25 + .75 * v)
    for j in range(rolls):                                            # the boiling foot: long low rolls along the ring, with gaps
        if j % 3 == 2 or j % 7 == 4: continue
        a = (j + .5 + .3 * math.sin(j * 2.3)) / rolls * 2 * math.pi; e_ = e - .2 * (j % 2); grow = eout(clamp(e_ / 2.2), 2); fade = 1 - clamp((e_ - 5.5 * life) / (3.0 * life))
        if e_ < 0 or fade <= 0: continue
        R = rad(e_) * (.97 + .05 * math.sin(j * 1.7)); gx, gy = FX + math.cos(a) * R, FY + math.sin(a) * R * K; L = wid * (.85 + .5 * (j % 3) / 2) * (.5 + .5 * grow); D, Hm = (Db, Hb) if gy < FY else (Df, Hf)
        fwa_add(D, Hm, gx + .8 * math.sin(e * 1.7 + j), gy - 2.5 - 1.5 * grow - .6 * math.sin(e * 2.1 + j * 1.3), L, L * .42, .75 * fade, 1.20 - (cool + .06) * e_, math.atan2(math.cos(a) * K, -math.sin(a)))
    k = .22 + .06 * e; ho = 0.
    return fwa_tear(Db, e, k, ho), Hb, fwa_tear(Df, e, k, ho), Hf, sh, Tb, Tf


def fwa_ring(tt):
    """how far the steam has raced out (ground px) at time tt (50 ms steps from the start of burst)"""
    return 27 + 31 * eout(clamp((tt - 2.7) / 4.2), 2)


def fwa_ground(st, tt):
    """the damp band the steam leaves, and the ring of boiling water on it"""
    X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); aa = np.arctan2(Y, X); u = (aa / (2 * math.pi) + .5) * 40
    if tt >= 2.6:                                                      # the damp ground: dark, ragged, with a darker heart; it dries from its edges at the end
        dry = clamp((tt - 16.5) / 9.5); rd = fwa_ring(tt) + 8; n = .9 * wavp(86, u, rr / 9, 40, 32) + .5 * wavp(87, u * 2, rr / 5, 80, 32); e = np.minimum(rr - 23, rd - rr) + 3.5 * n
        m = isl(cv2.medianBlur((e > 13 * dry ** .8).astype(np.uint8), 5).astype(bool), 20) & (rr > 19); h = isl(cv2.medianBlur((e > 6 + 16 * dry).astype(np.uint8), 5).astype(bool), 14) & m
        l = st.ground; l.alpha = .22 * (1 - .7 * dry); l.put(m & ~h, hx('#2a1a3c')); l.alpha = .38 * (1 - .6 * dry); l.put(h, hx('#2a1a3c')); l.alpha = 1.
    if tt >= 11: return
    w = (3.0, 7.5, 9.5, 12.5, 11.5, 10.5, 9.5, 8.5, 7.0, 5.0, 3.0)[int(tt)]; rw = fwa_RW + .8 * clamp(tt - 3, 0, 5)
    n = wavp(41, u, tt * .35, 40, 32); n2 = wavp(43, u * 1.5, rr / 4, 60, 32); band = w / 2 * (1 + .28 * n) - np.abs(rr - rw)
    m = band > 0
    if tt < 1: m &= n2 > .5 - 1.4 * tt                                 # it wells up in pieces first
    m = isl(m & (rr > 19.5), 6)
    if not m.any(): return
    hot = clamp(1 - abs(tt - 3.2) / 1.3); T = .48 + .17 * n2 + .16 * np.clip(band / 3, -1, 1) - .06 * max(0, tt - 5) + .22 * hot
    flat(st.ground, m, np.clip(T, .02, .98), AQ[1:6], .6, 5)
    o = edge(m, 0, 1) | edge(m, 0, -1); st.ground.put(o & (wavp(47, u * 3, tt * .5, 120, 32) > -.2 + .9 * clamp((tt - 6) / 6)), fwa_FOAM[1 + (tt < 6)])     # foam on its lips
    st.ground.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & (rr > rw), fwa_RIM)
    for i, age, life, R in cyc(tt, 12, 26, (1.6, 2.6), 13):           # bubbles that swell and burst
        if not .6 < tt < 10: break
        a = R.uniform(0, 2 * math.pi); r = rw + R.uniform(-.3, .3) * w; bx, by = fwa_oval(a, r); k = age / life
        if not m[int(round(by)), int(round(bx))]: continue
        if k < .72: rad = .8 + 1.6 * k * (1.3 if hot > .3 else 1); st.ground.put((np.abs(np.hypot(_gx - bx, (_gy - by) * 1.25) - rad) < .6) & m, fwa_FOAM[2]); st.ground.px(bx, by - .5, AQ[6])
        else: [st.ground.px(bx + p, by + q, fwa_FOAM[3]) for p, q in ((-2, 0), (2, -1), (0, -2))]


def fwa_light(st, d, tt, t0, t1):
    if tt < 3:
        for j in range(12): st.pool(*fwa_oval(j / 12 * 2 * math.pi + .3, fwa_RW), 13, GLOW, .05 + .05 * tt)
    elif tt < 10:
        r = fwa_ring(tt); k = .44 * (1 - (tt - 3) / 7) ** 1.4
        for j in range(12): st.pool(*fwa_oval(j / 12 * 2 * math.pi + .3, r), 18 + 2 * (tt - 3), GLOW, k)
        if tt < 4: st.pool(FX, FY, 50, GLOW, .16)
    if st.glow is not None:                                            # the light keeps off her feet and her silhouette
        X, Y = _gx - FX, (_gy - FY) / K; f_ = np.clip((np.hypot(X, Y) - 16) / 10, 0, 1) * np.clip((fwa_room(d.name, t0, t1) - 4) / 6, 0, 1); st.glow *= f_[..., None]


def fwa_spray(st, tt, M6):
    """hot drops and sparks the burst throws out"""
    if not 2.8 <= tt < 9: return
    r = np.random.default_rng(29)
    for i in range(14):
        a = (i + r.uniform(-.4, .4)) / 14 * 2 * math.pi; t = tt - 2.8 - r.uniform(0, .7); v = r.uniform(9, 13); vz = r.uniform(6, 9)
        if t < 0: continue
        R = fwa_RW + 2 + v * t; z = vz * t - .95 * t * t
        if z < 0: continue
        x, y = fwa_oval(a, R, z); vx, vy = math.cos(a) * v * .5, (math.sin(a) * v * K - (vz - 1.9 * t)) * .5; gy = fwa_oval(a, R)[1]
        if not (3 < x < W - 4 and 3 < y < H - 4) or M6[int(y) - 2:int(y) + 3, int(x) - 2:int(x) + 3].any(): continue
        lay = st.at(gy)
        if i % 4 == 0: lay.line([(x - vx, y - vy), (x, y)], CORE[2 if t > 2 else 3], 1); lay.px(x, y, CORE[4], 2)
        else: drop(lay, x, y, (1.3, 1.8, 2.2)[i % 3], vx, vy)


def fwa_jets(e):
    """little jets of steam that hiss up out of the boiling water before it bursts -> (behind, heat, in front, heat)"""
    Db, Hb, Df, Hf = (np.zeros((H, W), np.float32) for _ in range(4))
    for i in range(11):
        a = (i + .4 * math.sin(i * 2.7)) / 11 * 2 * math.pi + .2; q = e - .45 * (i % 3) / 3
        if q < 0 or q > 2.6: continue
        x, y = fwa_oval(a, fwa_RW + 1); D, Hm = (Db, Hb) if y < FY else (Df, Hf); hgt = (3 + 5 * q) * (.6 + .4 * (i % 4) / 3) * (1 - .4 * max(0, math.sin(a)))
        for j in range(3): f_ = (j + .5) / 3; fwa_add(D, Hm, x + .7 * math.sin(e * 2 + i + j), y - hgt * f_, 1.3 + .5 * q, 1.6 + .9 * q, .9 * (1 - .25 * f_), .75 - .3 * f_)
    return Db, Hb, Df, Hf


def fwa_steam(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + fwa_R, FY); t0 = fwa_AT + 50 * f; t1 = t0 + 50; tt = float(f)
    M6, M7 = fwa_keep(d.name, t0, t1, 6), fwa_keep(d.name, t0, t1, 7)
    Db, Hb, Df, Hf, sh, Tb, Tf = fwa_rsteam(tt - 3, lambda e: fwa_ring(e + 3), 42, 5.0, 12, 5, .14, 6.5, 14, 1.0, fwa_NS - 3.6)
    if tt < 4: Jb, Jh, Jf, Jg = fwa_jets(tt - 1.0); Db += Jb; Hb += Jh; Df += Jf; Hf += Jg
    for gx, gy, w in sh:
        if math.hypot(gx - FX, (gy - FY) / K) > 26: st.shade(gx, gy + 1, w, w * .42, .24)
    fwa_vapour(st.back, Db, Hb, keep=~M7, Tm=Tb); fwa_vapour(st.front, Df, Hf, keep=~M7, Tm=Tf); st.back.cut(M6); st.front.cut(M6)
    fwa_spray(st, tt, M6); fwa_light(st, d, tt, t0, t1)
    return st


def fwa_draw(d, phase, f): return fwa_cast(d, f) if phase == 'cast' else fwa_steam(d, f) if phase == 'steam' else fwa_ground_part(f)


def fwa_ground_part(f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + fwa_R, FY); fwa_ground(st, (sum(fwa_MS[:f])) / 50); return st


def fwa_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': fwa_R, 'radius_y_px': round(fwa_R * K)}
    if phase == 'cast':
        a0, bow = fwa_launch(d.name); x, y = fwa_oval(a0, fwa_RW)
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release')], 'heart_lands_offset_from_feet': [round(x - FX), round(y - FY)],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, the thrust). Start the part burst 100 ms after the cast, while this part still runs: the ground boils before she throws.'}
    if phase == 'ground':
        return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': fwa_AT, 'events': [(0, 'ring_wells_up'), (0, 'damage_pulse', {'radius_px': 33}), (3, 'burst'), (3, 'damage_pulse', {'radius_px': fwa_R}), (23, 'ground_clear')],
                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': fwa_R, 'active_frames': [0, 3]},
                'note': 'the same for every direction: the ring of boiling water and the damp ground it leaves (keeps 20 px off her feet). Start it 100 ms after the cast, together with steam. Frame 0 = the game\'s first step (radius 33), frame 3 = the second (radius 66).'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': oval, 'starts_ms_after_cast': fwa_AT, 'events': [(3, 'burst'), (6, 'full_reach'), (9, 'heads_tear'), (20, 'steam_gone')],
            'note': 'drawn for each direction: the steam passes behind her and leaves 6 px round her silhouette (the light keeps off her too). Start it 100 ms after the cast, together with ground.'}


def fwa_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 70), (160, 70), (-60, 74), (70, 74))):    # preview only: four slimes at the edge of the ring
        x, y = fwa_oval(math.radians(da), r); E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(14)]
    return {'len': fwa_AT + sum(fwa_MS) + 220, 'moments': [50, 150, 225, 272, 322, 422, 572, 822, 1200], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (900, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'ground', 'at': fwa_AT}, {'part': 'steam', 'at': fwa_AT}]}
