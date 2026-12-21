"""FFE - Lava Rock on the sword (tier 3). The kit of F_sword with the lava of the approved FFE: the steel wears a molten sheath with dark bands of crust, flames lick off it and drops of lava fall;
every swing throws a thick crescent of lava (cream at the blade, amber, red at its edges, crusting toward its tail) that sheds gobs of lava, which land and splat into puddles that crust over and go black.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) splashes lava on the foe, a small white pop and a puddle that crusts over (radius 38).
The heavy third blow calls FFE's meteor down on the foe (radius 56; the game lays its own lava field there, radius 42): the ground cracks and glows, the burning rock falls out of the sky, bursts white-hot
and throws up a crown of lava, a mushroom of fire and stones; it leaves a crater of basalt fangs with a moving skin of lava, which cools and closes as the game's own field takes over.
Nothing of a blow ever lies on her: in N, NE, NW it is cut 6 px round her outline (E_sword's HALO), elsewhere what stands above her is cut round her outline."""
from fire8 import *
from flame import wav, comet
from E_sword import Sword, module
from F_sword import Blaze
from FFF_sword import T1, T2, T3, TS, HIT, steel, fine, bladefire, her_mask, GUARD, shun
from E import bit
import FFE as M
from FFE import LAVA, BAS6, NV, Rift, star

LAVAP = [NV, LAVA[0], LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5], LAVA[6]]       # the crescent
DARKL = [NV, BAS6[1], LAVA[0], LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5]]       # the heavy blow's second sheet, the spin's second turn
DROPC = [LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5], LAVA[6], LAVA[6], LAVA[6]]  # a falling gob
SHEATH = (LAVA[0], LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5])                   # the molten coat on the steel
CRUST = (NV, BAS6[1], BAS6[2], LAVA[0], LAVA[1], LAVA[3])                         # the coat cooled, as it breaks off
FIRE8 = [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)]
UP = ('trail', 'projectile', 'cast', 'front', 'impact', 'debris', 'dissipate', 'flash')
_lv_spin = {}


def lv_spin_mask(dn, at, grow):
    """her outline in the spin (which begins while a long heavy blow still cools), grown by `grow`, on the canvas of a part `at` px ahead of her"""
    k = (dn, at, grow)
    if k not in _lv_spin:
        from E_sword import silhouette
        d = Dir(dn); M_ = np.zeros((H, W), bool)
        for i in range(8): M_ |= silhouette('spin', d.body, i)
        M_ = cv2.dilate(M_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow - 1, 2 * grow - 1))) > 0
        _lv_spin[k] = np.roll(np.roll(M_, int(round(-d.dy * at)), 0), int(round(-d.dx * at)), 1)
    return _lv_spin[k]


def lv_bmeta(s, m, d, phase):
    """N, NE, NW: the bursts of the light hits are drawn BSHIFT px to her sword-hand side of the foe (visual_offset_px)"""
    o = s.lv_bx(d)
    if o and phase in ('slash_1', 'slash_2') and 'events' in m:
        m['events'] = [(e[0], e[1], {**e[2], 'visual_offset_px': [o, 0]}) if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') == 'burst' else e for e in m['events']]
    if o and phase == 'burst':
        m['visual_offset_px'] = [o, 0]
        if 'ground_footprint' in m: m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[o, 0])
        m['placement'] = m.get('placement', 'at the foe hit by a light swing') + f'. Seen from behind ({d.name}) it is drawn {abs(o)} px to her sword-hand side of the anchor (visual_offset_px), at least {s.HEAD} px clear of her outline, off her head line'
    return m    # what stands above her
SKY = np.clip((_gy - 4) / 36, 0, 1).astype(np.float32)                            # the meteor comes out of the top of the picture
SIZE = {'N': .50, 'NE': .50, 'NW': .50, 'E': .46, 'W': .46, 'SE': .40, 'SW': .40, 'S': .38}      # the blast against FFE's .56: lower where it stands in front of her
STONES = ((-30, -6, 14, -2.80, 5.6, 9, 7.5, 1), (26, -7, 18, -.45, 5.8, 8.6, 6.0, 2), (34, 5, 3, .55, 5.8, 10, 6.8, 4), (-33, 6, 3, 2.50, 5.2, 9, 5.2, 5), (-6, -8, 22, -1.85, 7.0, 8.4, 4.4, 3), (-21, 12, 4, 1.95, 5.4, 10, 5.0, 9), (30, -10, 8, -.95, 6.8, 9.6, 4.2, 11))


def turned(d, a):
    """a ground angle that would run at her is mirrored away from her"""
    c, s = math.cos(a), math.sin(a); u, v = math.cos(d.ang), math.sin(d.ang); k = c * u + s * v
    return math.atan2(s - 2 * k * v, c - 2 * k * u) if k < -.15 else a


@lru_cache(None)
def mblast(dn):
    """FFE's explosion (FFE._blast) at the size of this facing, its stones thrown away from her"""
    d = Dir(dn); S_ = SIZE[dn]; F = M.Fluid(3, rise=.26, cool=.86, burn=.016, curl=.5, drag=.955, turb=1.0, fade=.90, press=.8, weight=-.08); P = M.Puffs(); D = M.Debris(g=2.7, bounce=.27); DB, DF = M.Puffs(), M.Puffs(); out = []; X, Y = FX, FY
    M.plume(P, 0, X, Y, S_, fast=.92)
    for dx, dy, z, a, v, vz, s, sd in STONES:
        b = turned(d, a); r_ = math.hypot(dx, dy / K); e = turned(d, math.atan2(dy / K, dx)); D.add(1, X + math.cos(e) * r_ * .85, Y + math.sin(e) * r_ * K * .85, b, v * .85, vz, s * .85, seed=sd, z=z)
    q = D.S[0]
    for j in range(7): x, y, z, _ = q['T'][j + 1]; x0, y0, z0, _ = q['T'][j]; P.add(2 + j, x, y - z - 3, (x - x0) * .12, ((y - z) - (y0 - z0)) * .12, 5 - .3 * j, 4.4 - .4 * j, 2, 5, 1.1 - .05 * j, .22, .8, .10, z=-30, seed=j, tear=.25)
    M.surge(DB, DF, 1, X, Y + 1, M.RC, 6.5, 8, 28, 10)       # the dust ring stops short of her
    dd = np.hypot(XX - X, (YY - Y + 6) / .80) + 1; ux, uy = (XX - X) / dd, (YY - Y + 6) / dd
    for f in range(M.NI):
        if f < 3: m = M.burst(X, Y - 5, M.TONGUES, (.70, .95, 1.08)[f], S_ * .98); F.emit(m, heat=(2.0, 1.8, 1.45)[f], mix=0, rough=0); v = (15, 10, 5)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v, uy * v - 3, .8)
        if f >= 3: F.cool = .74 if f < 6 else .62
        F.heat[M.AHEAD] = 0; F.step(); out.append(F.heat.copy())
    return out, P, D, DB, DF


@lru_cache(None)
def lava_rift(dn):
    """the crack star of the crater, none toward her"""
    d = Dir(dn); return Rift(star(4, FX, FY, [(d.ang + math.radians(a), l) for a, l in ((-150, 30), (-108, 42), (-64, 56), (-18, 46), (28, 60), (72, 44), (114, 40), (154, 30))], 4.2))


def puddle(G, x, y, s, e, i):
    """a splash of lava on the ground. e = age 0..1: white-hot, it crusts over from the rim and goes black"""
    s *= 1 - clamp((e - .6) / .4) ** 1.5                                  # the black crust breaks down into the ground
    if s < 1.2: return
    x0, x1, y0, y1 = max(0, int(x - s - 4)), min(W, int(x + s + 5)), max(0, int(y - s - 4)), min(H, int(y + s + 5))
    if x1 <= x0 or y1 <= y0: return
    gx, gy = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; rho = np.hypot(gx - x, (gy - y) / K); th = np.arctan2((gy - y) / K, gx - x); q = rho / (s * (1 + .24 * np.sin(3 * th + i) + .16 * np.sin(5 * th + 2 * i)))
    m = np.zeros((H, W), bool); put = lambda k, c: (m.fill(False), m[y0:y1, x0:x1].__ior__(k), G.put(m, c))
    put((q < 1.3) & (rho < s + 2.5), LAVA[0] if e < .6 else BAS6[0]); put(q < 1, LAVA[2] if e < .25 else LAVA[1] if e < .55 else BAS6[1])
    if e < .5: put(q < .55, LAVA[4] if e < .2 else LAVA[3])
    if e > .2: put((q < 1) & (wav(70 + i, gx / 2.2, gy / 1.8) > 1.1 - 1.5 * e), BAS6[1] if e < .7 else BAS6[2])


@lru_cache(None)
def _crust():
    """plates of crust of many sizes (3 to 7 px across their middle, up to 13): irregular seeds, each moved on its own small circle"""
    r = np.random.default_rng(17); P, S = [(0.0, 0.0)], [9.0]
    for _ in range(2400):
        a, q, sp = r.uniform(0, 6.28), M.RC * 1.3 * math.sqrt(r.random()), r.uniform(5.5, 13.5)
        p = (math.cos(a) * q, math.sin(a) * q)
        if all(math.hypot(p[0] - o[0], p[1] - o[1]) > (sp + so) / 2 for o, so in zip(P, S)): P.append(p); S.append(sp)
    n = len(P); return np.array(P), r.uniform(.5, 1.2, n), r.uniform(0, 6.28, n), r.choice((-1, 1), n), r.random(n)


def crust_pool(G, T, heat, g=1.0):
    """the lake of lava as it cools: mostly dark plates of crust of many sizes, thin glowing cracks between them, brightest in the middle and thinning out toward a ragged, lopsided edge.
    heat 1.3 = still mostly melt, .6 = dark plates with thin cracks, 0 = black. It cools by the plates darkening and the cracks narrowing"""
    d, a = polar(FX, FY, K); rr = np.random.default_rng(44)
    n = sum(rr.uniform(.5, 1) / (i ** .7) * np.sin(i * a + rr.uniform(0, 6.28)) for i in (1, 2, 3, 5, 8, 13)) * .42 + .05 * M._TX[3][(_gy * 2.1).astype(int) & 255, (_gx * 2.1).astype(int) & 255]
    R_ = M.RC * g * (1 + .16 * n); inn = d < R_; out = d < R_ + 4.0 * min(1, g * 1.3) * (1 + .5 * np.sin(7 * a + 1) * np.sin(3 * a))
    rim = out & ~inn; G.put(M.grow1(out), BAS6[0]); G.put(rim, BAS6[2]); G.put(M.med(rim & (YY < FY - 1 + (XX - FX) * .5)), BAS6[3]); G.put(rim & ~np.roll(np.roll(rim, 1, 0), 1, 1) & (YY < FY + M.RC * .2), BAS6[4])
    if not inn.any(): return inn
    P, am, ph, sg, val = _crust(); q = 2 * math.pi * T / M.NL; X, Y = XX - FX, (YY - FY) / K; w1 = M._TX[1][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]; X, Y = X + 2.2 * w1, Y + 2.2 * M._TX[2][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]
    P = P * g; D = np.stack([np.hypot(X - x - a_ * math.cos(q * s_ + p_), Y - y - a_ * math.sin(q * s_ + p_)) for (x, y), a_, p_, s_ in zip(P, am, ph, sg)])
    o = np.partition(D, 1, 0); i = D.argmin(0); v = o[1] - o[0]; rn = np.clip(d / np.maximum(R_, 1), 0, 1); h = max(0.0, heat)
    w = np.maximum((.50 + .95 * h ** 1.6 + 7.0 * clamp((h - 1.0) / .35) ** 1.2) * (1 - .55 * rn ** 1.6) * (.85 + .3 * w1), .72 if h > .08 else 0)      # width of a crack: wide while it is all melt, thin as it cools, thinner toward the edge, never broken into dots
    crack = inn & (v < w); core = inn & (v < w * .45); pl = M.med(inn & ~crack)
    tone = np.where(val[i] < .3, 0, np.where(val[i] < .75, 1, 2)); cool = clamp((.5 - h) / .5)                                         # plates of three tones, all a step darker when cold
    skin = h > .92                                                         # still hot: the plates are a dark red skin on the melt
    for k_ in (0, 1, 2): G.put(pl & (tone == k_), (LAVA[0], LAVA[1], LAVA[1])[k_] if skin else BAS6[max(0, k_ - (cool > .5))] if k_ else BAS6[0])
    G.put(pl & ~np.roll(np.roll(pl, 1, 0), 1, 1) & (tone > 0), LAVA[2] if skin else BAS6[2 if cool < .5 else 1])                    # the lit upper edge of a plate
    hot = lambda r0, r1: (rn >= r0) & (rn < r1)
    if h > .05:
        lip = pl & M.grow1(crack); G.put(lip & (rn < .75), LAVA[1] if skin else LAVA[0] if h > .25 else BAS6[1])
        for (r0, r1), cs in (((0, .38), (2, 4, 5, 6)), ((.38, .70), (1, 3, 4, 5)), ((.70, 1.01), (0, 2, 3, 4))):
            c_ = cs[0 if h < .25 else 1 if h < .5 else 2 if h < 1.0 else 3]; G.put(crack & hot(r0, r1), LAVA[c_]); G.put(core & hot(r0, r1), LAVA[min(6, c_ + 1)] if h > .3 and r0 < .7 else LAVA[c_])
    else: G.put(crack, BAS6[0])
    wall = inn & ~np.roll(inn, 3, 0); G.put(wall & ~crack, BAS6[0]); e = wall & ~np.roll(wall, -1, 0) & np.roll(inn, -1, 0); G.put(e, LAVA[1] if h > .4 else BAS6[2]); return inn


def nobubbles(cyc_):
    """the crater's bubbles (round orange discs) are left out: they read as dots on the crust"""
    return lambda T, N, n, life, seed=0, *a, **k: [] if (n, life, seed) == (5, (5, 8), 5) else cyc_(T, N, n, life, seed, *a, **k)


class Lava(Blaze):
    ID, NAME, TIER = 'FFE', 'Lava Rock', 3
    KA = .40
    KS = .90
    COAT = SHEATH                                                          # the molten sheath
    EDGE = LAVA[6]
    SEAM = (NV, BAS6[0], BAS6[1], BAS6[2], BAS6[3])                       # bands of crust that come and go
    OUTL = NV
    CW = 2.7
    GRAIN = (LAVA[2], LAVA[3], LAVA[4], LAVA[5])                           # drops of lava that fall off the steel
    LIGHT = (36, 12.0, 18, 8)
    HEAVY = (45, 17.0, 26, 11)
    SPINP = (39, 14.0, 22, 14)
    PAL = LAVAP
    INNER = DARKL
    HOT = 1.55                                                             # amber lava with red edges, cream only at the blade
    SPARK = (8, 14)
    DROPS = {'slash_1': (.40, .74), 'slash_2': (.36, .70), 'slash_3': (.26, .46, .66, .86), 'spin': (.25, .50, .75)}      # where along the arc the gobs of lava fall off

    # -------------------------------------------------------------------------------------------- what the blade wears
    def blade(s, st, T, g, t, k, body, back, **kw):
        lay = st.cast_back if back else st.cast; s.coat(lay, g, t, s.CW, body=body, T=T * 8 / 6, seed=3, seams=(.30, .55, .80)); kw.setdefault('n', 7)
        fine(lay, bladefire(T, s.NA, g, t, k * s.KS, body, 7, hug=False, **kw))

    def aura(s, d, f):
        st = Blaze.aura(s, d, f); g, t = steel('idle', d.body, 0); s.trickle(st.debris, f, s.NA, g, t, 2, 23); return st

    def infused(s, st, d, f, g, t, hi, bk):
        """the fire turns to melt that runs over the steel from the grip to the point, then the flames calm down on the sheath"""
        if f < 3: return
        lay = st.cast_back if bk else st.cast; c = clamp((f - 3) / 5) ** .8; w = float(np.interp(f, (3, 7, 10, 15), (1.6, s.CW * 1.2, s.CW * 1.08, s.CW)))
        s.coat(lay, g, t, w, hi=max(.18, c), body=d.body, T=f * 1.5, seed=3, seams=(.30, .55, .80))
        if f >= 9: fine(lay, bladefire(f * 31.25 / 50, s.NA, g, t, s.KA * clamp((f - 8) / 4), d.body, 7, n=7, hug=False))
        if f >= 8: s.trickle(st.debris, f, 16, g, t, 2, 29)

    def expire(s, d, f):
        """the flames die (F_sword), the sheath cools to crust, cracks and breaks off in pieces that fall and sink (E_sword); under it the steel is still red and cools"""
        st = Blaze.expire(s, d, f); s.COAT = CRUST if f >= 2 else SHEATH
        try: st2 = Sword.expire(s, d, f)
        finally: del s.COAT
        for n, L2 in st2.L.items():
            m = L2.on(); L = getattr(st, n); L.a[m] = L2.a[m]
        return st

    def piece(s, L, x, y, sz, j, th): bit(L, x, y, sz, j, th, CRUST)

    # -------------------------------------------------------------------------------------------- the swing
    def paint(s, st, sheets, d=None):
        """the cooler melt crusts over: a few dark flecks where the heat has dropped"""
        nz = wav(83, _gx / 3.2, _gy / 2.4) + .45 * wav(84, _gx / 1.6, _gy / 1.3)
        crust = lambda h: np.where((h > .1) & (h < 1.0) & (nz > .40 + .80 * h), np.minimum(h, .26), h)
        Blaze.paint(s, st, [(crust(a), crust(b), c) for a, b, c in sheets], d)

    _dseed = 0

    def spun(s, d, f):
        """the spin of Blaze; NW is its own drawing, not NE turned round: its gobs fall elsewhere, and the light of the lava flickers where it lies (fixed to the ground, not to her)"""
        s._dseed = 5 if d.name == 'NW' else 0
        try: st = Blaze.spun(s, d, f)
        finally: s._dseed = 0
        if st.glow is not None: st.glow *= (1 + .16 * wav(131, _gx / 9, _gy / 7 + f * .8)).astype(np.float32)[..., None]
        return st

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        """gobs of lava leave the crescent where the head has passed, fall, splat on the ground and crust over before the part ends"""
        if phase == 'spin': on, off, end = 67, 250, sum(TS)
        else: ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; on, off, end = sum(ms[:h0]), sum(ms[:h1]), sum(ms)
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); r = np.random.default_rng(len(phase) * 7 + int(big) + 3 + getattr(s, "_dseed", 0)); h = FY - C[1]; sq = .64 if phase == 'spin' else .68
        for i, u in enumerate(s.DROPS[phase]):
            u += r.uniform(-.03, .03); A = a0 + (a1 - a0) * u; tb = on + (off - on) * u; q = (now - tb) / 50; Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) - 2; vo = r.uniform(.6, 1.2)
            if q < 0: continue
            x0, gy0 = C[0] + math.cos(A) * Ru, FY + math.sin(A) * Ru * sq; z0 = h + lerp(*lift, u); g, vz = 9.0, 3.0; tl = (-vz + math.sqrt(vz * vz + 2 * g * z0)) / g
            pos = lambda t: (x0 + math.cos(A) * vo * t, gy0 + math.sin(A) * vo * t * K, max(0.0, z0 - vz * t - g / 2 * t * t))
            if abs(pos(tl)[0] - FX) < 16 and abs(pos(tl)[1] - FY) < 10: continue      # never on her feet
            left = (end - 8 - tb) / 50 - tl
            if q < tl:
                pts = [(lambda p: (p[0], p[1] - p[2]))(pos(t)) for t in np.arange(q, max(0, q - .9) - .01, -.06)]; x, gy, z = pos(q)
                if not (abs(x - FX) < 13 and gy - z > FY - 44 and gy < FY + 4): burn(st.at(gy), comet(pts, 4.2 if big else 3.5, 1.9, now / 50, i * 5 + 3), DROPC, speck=4)
            elif left > .5:
                x, gy, _ = pos(tl); e = (q - tl) / left
                if e < 1:
                    sz = (5.6 if big else 4.4) * min(1, .55 + 2.5 * e) * (1 - clamp((e - .78) / .22)); puddle(st.ground, x, gy, sz, e, i); st.pool(x, gy, 15, (255, 110, 34), .16 * (1 - e))
                    if e < .18: [st.debris.px(x + c * (3 + 10 * e / .18), gy - 1 - 5 * math.sin(math.pi * e / .18), LAVA[4], 1, 1) for c in (-1, 1)]

    # -------------------------------------------------------------------------------------------- a light hit: lava splashes on the foe
    BURST = (40, 38)
    NU = 14
    BU_EVENTS = [(0, 'impact'), (2, 'lava_spread'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no lava field; 40 px in front of her in the previews'
    SPLASH = ((-100, 26, 11, 3.2, 1.4, 4.0), (-46, 30, 15, 3.6, 1.8, 4.4), (2, 28, 12, 3.0, 1.5, 4.2), (52, 31, 14, 3.4, 2.1, 4.6), (104, 25, 10, 3.0, 1.7, 4.0))     # (angle from the blow, way, apex, width, birth, flight)

    def shield(s, st, d, at):
        """outside N, NE, NW: what stands above her is cut round her outline, so she always reads in front"""
        if d.name in GUARD: return
        m = her_mask(d.name, at, 3)
        for n in UP:
            if n in st.L: st.L[n].cut(m)

    BSHIFT = 24                                                            # N, NE, NW: a light hit's splash is drawn 24 px to her sword-hand side (visual_offset_px), 10 px clear of her

    def lv_bx(s, d): return (s.BSHIFT if steel('idle', d.body, 0)[0][0] > FX else -s.BSHIFT) if d.name in GUARD else 0

    def lv_bu_aside(s, st, d):
        """N, NE, NW: the burst, its light included, moves BSHIFT px to her sword-hand side (impact_center stays on the foe) and keeps HEAD px clear of her: never a crown over her head"""
        o = s.lv_bx(d)
        if not o: return st
        for lay in st.L.values(): lay.a[:] = np.roll(lay.a, o, axis=1)
        if st.glow is not None: st.glow[:] = np.roll(st.glow, o, axis=1)
        for n, (x, y) in list(st.anchors.items()):
            if n not in ('impact_center', 'caster_feet'): st.mark(n, x + o, y)
        m = her_mask(d.name, s.BURST[0], s.HEAD)
        for lay in st.L.values(): lay.cut(m)
        if st.glow is not None: st.glow[m] = 0
        return st

    def bz_aside(s, st, d):
        """the heavy blow stands aside (Blaze); it cools on into her spin, so it also keeps HEAD px clear of her spin poses (the ground under her excepted)"""
        Blaze.bz_aside(s, st, d); m = lv_spin_mask(d.name, s.FIN_AT, s.HEAD + 2)
        for n, lay in st.L.items():
            if n != 'ground': lay.cut(m)
        return st

    def meta(s, anim, d, phase): return lv_bmeta(s, Blaze.meta(s, anim, d, phase), d, phase)

    def burst(s, d, f):
        st = s.blast(d, f, .40, s.BURST[0], gobs=False, keep=False, smoky=False); g = (.45, .75, .92, 1.0)[min(f, 3)]; gone = clamp((f - 9.5) / 3.5)
        M.pool(st.ground, f, lerp(1.3, 0.0, clamp((f - 1) / 10)), .42 * g)
        F_, B_ = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
        for i, (a, w_, hi, w, b, dur) in enumerate(s.SPLASH):
            a = d.ang + math.radians(a); x0, y0 = M.ground(FX, FY, 8, a); x1, y1 = M.ground(FX, FY, w_, a); t = (f - b) / dur
            if t <= .12: continue                                         # out of the pop once its white has passed
            if t < 1.2: M.slug(F_ if math.sin(a) > .1 else B_, (x0, y0 - 4), ((x0 + x1) / 2, (y0 + y1) / 2 - 2 * hi), (x1, y1), clamp(t * 1.1 - .36 + .14 * t), clamp(t), w * (1 - .25 * t), n=8, ph=i * 1.9)
            if t >= 1: puddle(st.ground, x1, y1, w * 1.3, clamp((f - b - dur) / (s.NU - 2 - b - dur)), i)
        for F, lay in ((B_, st.back), (F_, st.debris)):
            if F.any(): M.steps_(lay, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2], LAVA[3], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=8)
        if gone: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - gone)).astype(np.uint8)
        M.hush(st); s.shield(st, d, s.BURST[0]); return s.lv_bu_aside(st, d)

    # -------------------------------------------------------------------------------------------- the heavy blow: FFE's meteor comes down on the foe
    CALL = 4                                                               # frames the meteor falls
    COOL = 10                                                              # frames the crater cools
    NB = CALL + M.NI + COOL
    SHIFT = 36                                                             # N, NE, NW: the blow stands aside to her sword hand
    FIN_R = 56
    FIN_EVENTS = [(0, 'impact'), (CALL, 'meteor_lands'), (CALL + 1, 'damage_pulse'), (CALL + M.NI, 'crater_cools'), (CALL + M.NI + COOL - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow, 50 px ahead in the previews: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own lava field on heavy hits (GROUND lava, radius 42); the crater here cools and closes as that field takes over'

    def meteor(s, st, z, T, sc=.80):
        """the burning rock in its fall, its contact point z px above the foe"""
        x = FX; ms = M.MS * sc ** .8; ym = FY - ms * 1.02 - z; a = 2 * math.pi * T / M.NM; ax = np.array([.86, .30, .41]); ax /= np.linalg.norm(ax)
        X_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + math.sin(a) * X_ + (1 - math.cos(a)) * X_ @ X_
        h = np.maximum.reduce([M.tail(T, M.NM, x, ym + 8 * sc, 122 * sc, 46 * sc, 1.95, 5), M.tail(T, M.NM, x - 11 * sc, ym + 4 * sc, 78 * sc, 22 * sc, 1.65, 12, 4, 4 * sc), M.tail(T, M.NM, x + 12 * sc, ym + 3 * sc, 92 * sc, 22 * sc, 1.65, 17, 5, 4 * sc)])
        burn(st.trail, h * SKY, FIRE8)
        qd = np.hypot(_gx - x, (_gy - ym) * .96); n = wavp(41, np.arctan2(_gy - ym, _gx - x) * 12 / 2 / math.pi * 2, np.float32(T / M.NM * 3), 24, 3)
        head = np.clip(1.55 - np.abs(qd - ms * 1.08) / np.clip(4.2 + 1.6 * n, 2.6, 8) * (1.4 - .4 * sc) - .9 * np.clip((ym + 2 - _gy) / 12, 0, 2), 0, 2) * (qd > ms * .6)
        burn(st.projectile, head, FIRE8, speck=4); M.crag(st.projectile, x, ym, ms, R, seed=3, heat=1.15, vein=.13, seam=LAVA[4], lead=(0, 1))

    def crown(s, st, d, f, front):
        """FFE's crown of liquid lava, without the gulps that would fly at her"""
        F = np.zeros((H, W), np.float32); her = d.ang + math.pi
        for a, w_, hi, w, b, dur, i in M.CROWN:
            if (math.sin(a) > .1) != front or math.cos(a - her) > .35: continue
            w_ *= .8; x0, y0 = M.ground(FX, FY, 15, a); x1, y1 = M.ground(FX, FY, w_, a); t = (f - b) / dur
            if t <= 0: continue
            if t < 1.22: M.slug(F, (x0, y0 - 4), ((x0 + x1) / 2, (y0 + y1) / 2 - 2 * hi * .85), (x1, y1), clamp(t * 1.10 - .36 + .14 * t), clamp(t), w * (1 - .25 * t), ph=i * 1.9)
            if t >= 1 and f < 16.5: puddle(st.ground, x1, y1, w * 1.25, clamp((f - b - dur) / min(1.1 * dur, 16.5 - b - dur)), i)
        if F.any(): M.steps_(st.front if front else st.back, np.clip(F, 0, 1), (.04, .30, .56, .80), (LAVA[2], LAVA[3], LAVA[5], LAVA[6]), rim=LAVA[0], soft=.6, speck=10)

    def struck(s, st, d, k):
        """FFE's impact (FFE.impact), at this facing's size"""
        heat, P, D, DB, DF = mblast(d.name); w = (1.0, 1.0, .92, .82, .74, .66, .58, .50, .42, .35, .28, .22, .16, .12, .08, .05, .02, 0)[k]; sz = SIZE[d.name] / .56
        if w: st.pool(FX, FY, (60 + 76 * w ** .6) * sz, (255, 120, 36), .62 * w); st.pool(FX, FY, (34 + 50 * w) * sz, (255, 176, 80), .50 * w)
        grow = lambda i: back(clamp((k - 1 - (i % 3) * .5) / 2.4), 2.2) if k > 1 else 0
        M.crater(st, k - M.NI, lerp(1.35, .62, clamp((k - 2) / 12)), clamp((k - 8) / 8), back(clamp((k + 1) / 3), 1.4), grow, rel=-11); DB.draw(st.back, k, fire=[], smoke=M.DUSTY, rim=None)
        D.draw(st, st.back if k < 10 else st.debris, k, hi=FY - 4); s.crown(st, d, k, False); M.flame(st.impact, heat[k], k); P.draw(st.impact, k, where=~M.AHEAD); s.crown(st, d, k, True); D.draw(st, st.debris, k, lo=FY - 4); DF.draw(st.dissipate, k, fire=[], smoke=M.DUSTY, rim=None)
        r = np.random.default_rng(6); E = []
        for i in range(30):                                                # sparks on even rays, away from her
            a = -3.1 + 3.06 * (i + r.uniform(.1, .9)) / 30; v, b, l = r.uniform(9, 19) * sz, r.uniform(1, 2.4), r.uniform(6, 13); t = k - b
            if 0 <= t < l: c, s_ = shun(d, math.cos(a), math.sin(a)); q = (1 - .88 ** t) / .12; E.append((FX + c * (26 * sz + v * q), FY - 14 * sz + s_ * (22 * sz + v * q) + .225 * t * t, c * v * .88 ** t, s_ * v * .88 ** t + .45 * t, t / l, 2 if i % 3 else 1))
        embers(st.debris, E); M.hush(st)

    def cooled(s, st, d, k):
        """FFE's crater_end, shorter: it cools from the rim to the middle, goes black, the fangs break down, the ground closes"""
        q = (k + 1) / s.COOL; D = mblast(d.name)[2]
        M.crater(st, k, max(0, .62 - .95 * q), clamp(1 - q * 2.2), 1 - .10 * clamp((q - .5) * 2), lambda i: clamp(1.25 - 1.25 * clamp((q - .30 - .05 * (i % 4)) / .50)), stop=2, open_=1 - .75 * clamp((q - .25) / .7))
        D.draw(st, st.debris, 99, sink=clamp((q - .35) / .5)); g = clamp((q - .55) / .45)
        if g > 0: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - g)).astype(np.uint8)

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); x, y = s.fin_at(d); st.mark('caster_feet', FX - x, FY - y); old = M._rift, M.pool, M.cyc; M._rift = lambda: lava_rift(d.name); M.pool = crust_pool; M.cyc = nobubbles(old[2])
        try:
            if f < s.CALL:                                                 # the ground at the foe cracks and glows, the meteor falls out of the sky
                u = (f + 1) / s.CALL; M.cracks(st, f, 14 + 22 * f, clamp(u * 1.2), .55 + .35 * u, M.NL); M.stain(st, 30 + 6 * f, .25 * u)
                st.shade(FX, FY, (6 + 22 * u * u), (6 + 22 * u * u) * .56, .30); st.pool(FX, FY, 14 + 46 * u * u, (255, 104, 30), .34 * u)
                s.meteor(st, 175 * (1 - f / s.CALL) ** 1.1, f); sg = (1 if s.fin_at(d)[0] > 0 else -1) if s.SHIFT and d.name in GUARD else 1 if d.dx > -.1 else -1; R_ = cv2.getRotationMatrix2D((float(FX), float(FY)), -32.0 * sg, 1.0)
                for L in (st.trail, st.projectile): L.a[:] = cv2.warpAffine(L.a, R_, (W, H), flags=cv2.INTER_NEAREST)      # it comes in slanting from the side away from her, never down through her
            elif f < s.CALL + M.NI: s.struck(st, d, f - s.CALL)
            else: s.cooled(st, d, f - s.CALL - M.NI)
        finally: M._rift, M.pool, M.cyc = old
        s.shield(st, d, s.FIN_AT); return st


if __name__ != '__main__': module(Lava(), globals())
