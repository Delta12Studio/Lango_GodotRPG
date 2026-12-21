"""thermal_shock - reaction: fire strikes a frozen enemy (game: MayhemField.shatter(foe, thermal=true) -> burst 'FW' radius 38, tag MELT; the enemy thaws and catches fire).
It starts from the exact picture of freeze_loop (crystal_shatter's shell). heat: the fire lands on one side, the ice glows salmon then orange from there, its seams glow white-hot, it hisses steam and sweats drops. burst: the shell blows apart into a fat puff of steam; the pieces fly on crystal_shatter's arcs but melt in the air into drops, which splash where they land; melt water spreads under the enemy. steam: the puff rises and tears, the puddle steams away.
The enemy itself is set burning by the game: play burn_loop 'start' on it at frame 3 of burst."""
from dirs import *
from crystal_shatter import shell, shards, where, shard, chip, star, ICE, NAVY, CX, CY
from FW import Cloud, HOT, WARM, COOL, CORE, RIMS, GLOW
from WWW import drop, flat, isl, edge, shift, outline, AQ
from wet_loop import marks, attach, slime, VIEW_R

ID, NAME, TIER = 'thermal_shock', 'Thermal Shock', 0
MS = [40, 40, 50, 50, 50, 60, 60, 60, 60, 70, 70, 80]
TIME = [sum(MS[:i]) / 50 for i in range(12)]
NH, NS = 4, 10
PH = {'heat': (NH, [60, 60, 50, 50], False), 'burst': (12, MS, False), 'steam': (NS, 70, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/thermal_shock', 'origin': 'target_feet', 'kind': 'reaction_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_R}
HIT = (CX - 9, CY - 6)                                                # where the fire lands on the shell
REACH = 38
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


@lru_cache(None)
def tones():
    """every colour of the shell -> its step on the ice ramp (0 dark .. 5 white)"""
    a, m, n, P = shell(); C = np.array(ICE, float); out = {}
    for c in np.unique(a[m][:, :3], axis=0): out[tuple(int(v) for v in c)] = int(np.argmin(((C - c) ** 2).sum(1)))
    return out


def hot_paint(lay, m, heat, dx=0, dy=0, alpha=.66):
    """the shell painted with heat: 0 = ice, 1 = salmon (warming), 2 = orange (hot)"""
    a = shell()[0]
    for c, i in tones().items():
        k = m & (a[..., :3] == c).all(-1)
        for z, col in enumerate((c, ICE[min(5, i + 1)], HOT[int(np.clip(i - 1, 1, 4))])):
            q = k & (heat == z)
            if q.any(): lay.alpha = alpha if i < 5 else 1.; lay.put(shift(q, dx, dy), col)
    lay.alpha = 1.


def heatmap(reach):
    r = np.hypot(_gx - HIT[0], (_gy - HIT[1]) * .9) * (1 + .16 * np.sin(np.arctan2(_gy - HIT[1], _gx - HIT[0]) * 5 + 2)); return np.where(r < reach * .45, 2, np.where(r < reach, 1, 0))


def seams():
    a, m, n, P = shell(); return m & ((n != shift(n, 1, 0)) | (n != shift(n, 0, 1))) & ~edge(m, 1, 0) & ~edge(m, 0, 1) & ~edge(m, -1, 0) & ~edge(m, 0, -1)


def hiss(st, t, k=1.0):
    """thin threads of steam hiss off the hot side of the shell and curl up"""
    for i, (e, t0, h) in enumerate(((-2.35, .4, 12), (-1.85, 1.2, 9), (-2.85, 1.8, 8))):
        age = t - t0
        if age <= 0: continue
        x0, y0 = CX + math.cos(e) * 14, CY + math.sin(e) * 19; L_ = min(h, 3 + 4 * age) * k; P = [(x0 + 1.6 * math.sin(q * .45 + age * 1.3 + i) * min(1, q / 4) - q * .15, y0 - q) for q in np.arange(0, L_, 1.0)]
        if len(P) > 1: st.dissipate.line(P, COOL[3], 1); st.dissipate.line(P[:max(2, len(P) // 2)], COOL[5], 1)


def sweat(st, t, reach):
    """melt water runs down the hot side of the shell"""
    a, m, n, P = shell(); r = np.random.default_rng(9)
    for i in range(7):
        x = HIT[0] + r.uniform(-10, 9); y0 = HIT[1] + r.uniform(-6, 8); age = t - r.uniform(0, 1.6)
        if age <= 0 or math.hypot(x - HIT[0], y0 - HIT[1]) > reach: continue
        y = y0 + 1.6 * age + .5 * age * age
        if not m[int(min(H - 1, y)), int(x)]: continue
        st.front.px(x, y, AQ[6]); st.front.px(x, y - 1, AQ[5]); st.front.px(x, y - 2, AQ[4]) if age > 1 else None


def heat(st, f):
    a, m, n, P = shell(); reach = (8, 14, 20, 26)[f]; hm = heatmap(reach); line = seams(); lay = st.front
    r = np.hypot(_gx - HIT[0], _gy - HIT[1]); hotline = line & (r < reach * .9)
    if f < 3:
        hot_paint(lay, m, hm)
        o = cv2.dilate(lay.on().astype(np.uint8), CROSS).astype(bool) & ~lay.on(); lay.put(o & (hm[...] == 0), NAVY); lay.put(o & (hm > 0), RIMS[0])
    else:                                                             # the pieces let go of each other, the gaps glow
        for i, (x, y) in enumerate(P): q = math.hypot(x - CX, y - CY) + .1; hot_paint(lay, (n == i) & ~line, hm, round((x - CX) / q * 1.5), round((y - CY) / q * 1.3), .74)
        hole = cv2.morphologyEx(lay.on().astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & ~lay.on(); hm2 = heatmap(reach + 4); lay.put(hole & (hm2 > 0), CORE[4]); lay.put(hole & (hm2 == 0), ICE[5])
        o = cv2.dilate(lay.on().astype(np.uint8), CROSS).astype(bool) & ~lay.on(); lay.put(o & (hm2 > 0), RIMS[0]); lay.put(o & (hm2 == 0), NAVY)
    if 1 <= f < 3: lay.put(cv2.dilate(hotline.astype(np.uint8), CROSS).astype(bool) & m, CORE[2] if f == 1 else CORE[3]); lay.put(hotline, CORE[4] if f == 1 else CORE[5])
    if f < 2:                                                         # the fire lands: a short star of flame on the shell
        s = (6, 3.5)[f]
        for k in range(5): e = k * 1.257 + .4; l = s * (2.0, 1.2, 1.6, 1.1, 1.8)[k]; st.flash.poly([(HIT[0] + math.cos(e + 1.57) * 1.5, HIT[1] + math.sin(e + 1.57) * 1.5), (HIT[0] + math.cos(e) * l, HIT[1] + math.sin(e) * l), (HIT[0] - math.cos(e + 1.57) * 1.5, HIT[1] - math.sin(e + 1.57) * 1.5)], CORE[4] if f == 0 else CORE[3])
        st.flash.px(*HIT, CORE[5], 3)
    if f >= 2:                                                        # heat leaks out between the pieces
        g = np.random.default_rng(3); n_ = (6, 11)[f - 2]
        for i in range(n_):
            e = 2 * math.pi * (i + g.uniform(-.25, .25)) / n_ - .3; x, y = CX + math.cos(e) * 12, CY + math.sin(e) * 17
            while m[int(round(y)), int(round(x))]: x += math.cos(e); y += math.sin(e)
            l = g.uniform(4, 8) * (1, 1.6)[f - 2]; w = (1.0, 1.6)[f - 2]; px, py = -math.sin(e) * w, math.cos(e) * w; x -= math.cos(e) * 2; y -= math.sin(e) * 2
            st.flash.poly([(x + px, y + py), (x + math.cos(e) * l, y + math.sin(e) * l), (x - px, y - py)], CORE[3]); st.flash.line([(x, y), (x + math.cos(e) * l * .6, y + math.sin(e) * l * .6)], CORE[5], 1)
        st.flash.cut(lay.on())
    sweat(st, f * 1.2, reach); hiss(st, f * 1.2)
    sh = np.hypot((_gx - FX) / 20, (_gy - FY) / 12) < 1; st.shadow.alpha = .30; st.shadow.put(sh, hx('#0e091a')); st.shadow.alpha = 1.
    st.pool(HIT[0], FY, (16, 22, 28, 34)[f], GLOW, (.18, .24, .30, .38)[f])


# ------------------------------------------------------------------------------------------------ it bursts
@lru_cache(None)
def puffs():
    """the steam that the shell turns into: (angle, how far out, how far up, size, delay, life)"""
    r = np.random.default_rng(23); L = []
    for i in range(9):
        a = -math.pi / 2 + (i - 4) * .40 + r.uniform(-.12, .12); L.append((a, r.uniform(9, 17), r.uniform(10, 24) * (1.3 if abs(i - 4) < 2 else .9), r.uniform(6.5, 9.5) * (.75 if abs(i - 4) > 2 else 1), r.uniform(0, .8), r.uniform(15, 22)))
    for i in range(4): a = (.12, 3.02, .45, 2.7)[i]; L.append((a, r.uniform(17, 22), r.uniform(2, 5), r.uniform(3.0, 3.8), r.uniform(.3, 1.0), r.uniform(6, 7.5)))      # low ones that roll out at the foot
    return L


def steam(st, t, warm=0.):
    for far in (True, False):
        C = Cloud(); k_ = 0
        for i, (a, D, up, R, t0, life) in enumerate(puffs()):
            age = t - t0
            if age <= 0 or age >= life: continue
            u = age / life; s = 1 - (1 - min(1, age / 5)) ** 2.2; gx = CX + D * s * math.cos(a) * 1.2; gy = FY + D * s * math.sin(a) * K * .6 + (0 if math.sin(a) < 0 else 3)
            z = (FY - CY) * (1 - min(1, age / 4) * (math.sin(a) > 0)) + up * u ** 1.1; size = R * min(1, (age + .7) / 2.6) ** .7 * (1 - .85 * clamp((u - .6) / .4) ** 1.3)
            if size < 2.2: continue
            near = math.sin(a) > 0
            if near == far: continue
            heat_ = (1.05 if i < 9 else .35) - 1.3 * min(1, age / 6.5) ** .8; C.add(gx, gy - z, size * 1.08, size * .9, .5 * (gy - FY), heat_, z); k_ += 1
            for j in range(4): e = i * 1.3 + j * 1.571 + u * 2; q = (.52, .62, .44, .58)[j]; C.add(gx + math.cos(e) * size * .7, gy - z + math.sin(e) * size * .55, size * q, size * q * .9, .5 * (gy - FY) + math.sin(e), heat_ + .1 * math.sin(e), z - math.sin(e) * size * .4)
        if k_: m = C.mask(24); C.paint(st.back if far else st.front, m, 0, warm)


def flying(st, t):
    """crystal_shatter's pieces on their own arcs, but melting as they go: smaller every step, then a drop, then a splash where they land"""
    for s in shards():
        x, y, z, w = where(s, t * .9); x *= .82; y *= .82; T1 = s['T1'] / .9; melt = clamp(t / (T1 * (1.05 if s['big'] else .8)))
        size = s['size'] * .78 * (1 - melt ** 1.3)
        if t < T1:
            if size >= 2.6: shard(st.back if y < 0 else st.debris, s, FX + x, FY + K * y - z, w, size)
            else: vx, vy = x - where(s, t * .9 - .6)[0] * .82, (K * y - z) - (K * where(s, t * .9 - .6)[1] * .82 - where(s, t * .9 - .6)[2]); drop(st.debris, FX + x, FY + K * y - z, 1.5, vx * .7, vy * .7)
        else:
            k = (t - T1) / 2.2
            if k < 1:                                                 # the splash where it lands
                gx, gy = FX + x, FY + K * y; w_ = 2.5 + 3 * k; st.residue.alpha = .8; st.residue.line([(gx - w_, gy), (gx + w_, gy)], AQ[5] if k < .5 else AQ[4], 1); st.residue.alpha = 1.
                if k < .6: [st.debris.px(gx + c * (2 + 4 * k), gy - 4 * k * (1 - k) * 4 - 1, AQ[6]) for c in (-1, 1)]
            if k < 3.5: st.ground.alpha = .30 * (1 - k / 3.5); st.ground.put(np.hypot((_gx - FX - x) / 3.5, (_gy - FY - K * y) / 1.6) < 1, hx('#1b1633')); st.ground.alpha = 1.


def spray(st, t):
    """hot drops thrown out of the burst"""
    r = np.random.default_rng(14)
    for i in range(14):
        a = r.uniform(-3.0, -.1) if i % 3 else r.uniform(.2, 2.9); v = r.uniform(3.5, 7); vz = r.uniform(2, 5.5); age = t - r.uniform(0, .6)
        if age <= 0: continue
        d = v * age * .9; z = (FY - CY) + vz * age - .6 * age * age
        if z < 0: continue
        x, y = CX + math.cos(a) * d, FY + math.sin(a) * d * K - z; drop(st.debris, x, y, 1.6, math.cos(a) * v * .5, math.sin(a) * v * K * .5 - (vz - 1.2 * age) * .5)


def puddle(st, k, dry=0.):
    """melt water under the enemy"""
    if k <= 0: return
    R = (9 + 12 * k) * (1 - .75 * dry); pm = np.hypot((_gx - FX) / R, (_gy - FY - 1) / (R * .34)) < 1 + .10 * wavp(4, _gx / 5, _gy / 3, 32, 32)
    if not pm.any(): return
    st.ground.alpha = .30; st.ground.put(cv2.dilate(pm.astype(np.uint8), np.ones((3, 5), np.uint8)).astype(bool), hx('#1b1633')); st.ground.alpha = .55; st.ground.put(pm, AQ[3]); st.ground.alpha = .75; st.ground.put(pm & ~shift(pm, 0, -2), AQ[5]); st.ground.alpha = 1.
    st.ground.put(pm & ~shift(pm, 0, -1) & (_gx < FX), AQ[6])


def wisps(st, t, k):
    """small curls of steam lift off the warm puddle"""
    C = Cloud(); n = 0
    for i in range(5):
        ph = (t * .16 + i * .2) % 1; x = FX + (-15, 13, -11, 16, -17)[i] * (1 - .3 * k) + 2 * math.sin(t * .4 + i); y = FY - 1 - 16 * ph; R = (2.4 + 1.2 * ph) * math.sin(math.pi * ph) * (1 - .6 * k)
        if R > 1.4: C.add(x, y, R, R * .8, 0, -.2, 16 * ph); n += 1
    if n: m = C.mask(4); C.paint(st.back, m, 0, -.3)


def burst(st, f):
    t = TIME[f]; a, m, n, P = shell()
    puddle(st, clamp((t - 1) / 7)); flying(st, t); steam(st, t, .2 * clamp(1 - t / 5)); spray(st, t)
    if f == 0:                                                        # the shell jumps apart around a white-hot heart
        star(st.impact, 12, 36, 14, 4, CORE[2], .1); star(st.impact, 12, 36, 14, 4, CORE[4], .1, 0, .9); st.impact.put(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool), CORE[5])
        hm = heatmap(30)
        for i, (x, y) in enumerate(P): q = math.hypot(x - CX, y - CY) + .1; k = 5.5 + (i % 3) * 1.6; e = cv2.erode((n == i).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool); hot_paint(st.debris, e, hm, round((x - CX) / q * k), round((y - CY) / q * k), 1.)
        outline(st.debris, st.debris.on(), NAVY)
    if f in (1, 2):
        q = ((14, 40, 0.), (19, 42, .46))[f - 1]
        for i, c in enumerate((CORE[1], CORE[3], CORE[5])): star(st.impact, q[0], q[1], 16, 9, c, .3, q[2], (0, .9, 1.9)[i])
    if f == 1: st.flash.poly([(CX + math.cos(i * .785 + .2) * (12 if i % 2 else 7), CY + math.sin(i * .785 + .2) * (12 if i % 2 else 7)) for i in range(8)], CORE[5])
    if f >= 6: wisps(st, t, 0)
    w = (1, .9, .75, .6, .48, .38, .3, .24, .18, .14, .1, .07)[f]; st.pool(FX, FY, 26 + 18 * w, GLOW, .50 * w)


def after(st, f):
    t = TIME[11] + MS[11] / 50 + f * 1.4; k = (f + 1) / NS
    puddle(st, 1, k ** 1.2); flying(st, t); steam(st, t, -.2 * k); wisps(st, t, k)


def draw(anim, d, phase, f):
    st = Stage(); marks(st, impact_center=(CX, CY))
    {'heat': heat, 'burst': burst, 'steam': after}[phase](st, f)
    return st


def meta(anim, d, phase):
    if phase == 'heat': return attach({'events': [(0, 'fire_hits_ice'), (3, 'cracks_glow')], 'next': 'burst', 'starts_from': 'freeze_loop (the same shell pixels): cut from any loop frame to heat 0', 'ground_footprint': {'shape': 'ellipse', 'radius_px': 20}})
    if phase == 'burst': return attach({'events': [(0, 'impact', {'shake': 'medium', 'hit_stop_ms': 50}), (0, 'damage_pulse', {'radius_px': REACH}), (3, 'ignite_target', {'play': 'burn_loop/start'})], 'next': 'steam', 'ground_footprint': {'shape': 'ellipse', 'radius_px': REACH},
                                        'note': 'the enemy is visible again from frame 1 (the shell is gone); the game sets it burning: start burn_loop on it at frame 3. Far steam lies in back, near steam in front'})
    return attach({'events': [(NS - 1, 'ground_clear')], 'next': None})


def timeline(anim, d):
    a = 200; b = a + 230; c = b + sum(MS)
    return {'len': c + 70 * NS + 200, 'hero': None, 'sprites': slime(0, c + 70 * NS + 200), 'moments': [a + 10, a + 70, a + 130, a + 190, b + 20, b + 60, b + 150, b + 300, b + 500, c + 200, c + 550], 'clips': [{'part': 'heat', 'at': a}, {'part': 'burst', 'at': b}, {'part': 'steam', 'at': c}]}
