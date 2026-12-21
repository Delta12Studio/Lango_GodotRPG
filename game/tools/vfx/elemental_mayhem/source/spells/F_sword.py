"""F - Fire on the sword (tier 1), and the kit of every fire sword (FF, FE, FFE, FEE subclass Blaze and change sizes, colours, what the blade wears and the blow).
The blade catches fire and carries small living flames; every swing tears a crescent of fire through the air, white-hot at the blade, with flame hair streaming off its back
(the approved FFF_sword, smaller: tier 1 is as long as FFF's arc, thinner, with less hair). The heavy third blow ends in a small burst of fire at the foe (its own part).
Only fire is painted: no sword, no Kiana. Where the steel is in every frame of her sprites comes from FFF_sword (BLADE) and is handed on as the anchors sword_grip and sword_tip."""
from fire8 import *
from flame import licks, comet, ringfire, wav
from E_sword import Sword, module, P_
from FFF_sword import (CLIP, SPRITE, HIT, T1, T2, T3, TS, TI, BOOM, ARC1, ARC2, ARC3, LIFT, SPINS, IMPACT, steel, hidden, mark, chest,
                       bladefire, fine, glint, glowing, crescent, halves, flying, faceless, boil, guard, shun, her_mask, GUARD)


class Blaze(Sword):
    ID, NAME, TIER = 'F', 'Fire', 1
    NA, NB = 12, 13
    HALO = 6                                                               # her outline stays clear of the heavy blow and the bursts in N, NE, NW (E_sword cuts them)
    KA = .36                                                               # size of the fire the blade carries at rest (FFF .42)
    KS = .86                                                               # the fire on the steel in a swing, against FFF's
    LIGHT = (35, 9.0, 17, 8)                                               # crescent: radius, width, length of the flame hair, how many hairs (FFF 35, 11, 23, 11)
    HEAVY = (41, 12.0, 23, 10)                                             # (FFF 44, 16, 33, 15)
    SPINP = (36, 10.0, 20, 13)                                             # (FFF 38, 13, 27, 19)
    PAL = None                                                             # colours of the crescent, 8 tones cool -> hot (None = the fire of FFF)
    INNER = None                                                           # the heavy blow's second, darker sheet (None = none)
    SPARK = (6, 11)                                                        # sparks a light / heavy swing throws
    HOT = 1.98                                                             # heat at the blade
    FIN = .52                                                              # size of the burst at the foe against FFF's explosion
    FIN_AT = IMPACT
    FIN_R = 26
    FIN_EVENTS = [(0, 'impact'), (1, 'damage_pulse'), (8, 'flames_out'), (12, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow. Note: mayhem_weapon.gd plays no burst for one-letter keys today; this small burst is the heavy blow of the original F imbue and may be left out'

    # -------------------------------------------------------------------------------------------- what the blade wears
    def blade(s, st, T, g, t, k, body, back, **kw):
        """the fire on the steel. k on FFF's scale"""
        onblade = st.cast_back if back else st.cast; fine(onblade, bladefire(T, s.NA, g, t, k * s.KS, body, 7, **kw))

    def glow(s, st, g, t, k, r=22): glowing(st, g, t, k, r)

    def paint(s, st, sheets, d=None): halves(st, *sheets, d=d)

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big): pass      # what a spell adds to a swing: drops, chips

    # -------------------------------------------------------------------------------------------- parts
    def sliced(s, d, phase, f):
        """slash_1, slash_2, slash_3: as FFF_sword, in this spell's sizes and colours"""
        st = Stage(); anim, spr = SPRITE[phase]; i = spr[f]; g, t = steel(anim, d.body, i); mark(st, g, t); ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; big = phase == 'slash_3'; T = sum(ms[:f]) / 50; now = sum(ms[:f]) + ms[f] / 2; on, off = sum(ms[:h0]), sum(ms[:h1])
        arc = {'slash_1': ARC1, 'slash_2': ARC2, 'slash_3': ARC3}[phase][d.name]; lift = LIFT[CLIP[d.body][0]]; lift = lift if phase != 'slash_2' else lift[::-1]; C = chest(d, 5 if big else 3); R, w, L, hair = s.HEAVY if big else s.LIGHT
        k = (.55 + .75 * clamp((f + 1) / h0)) * (1.15 if big else 1) if f < h1 else max(.45, (1.3 if big else 1.1) - .9 * clamp((now - off) / (sum(ms) - off - 60)))
        if f >= h0:
            n = h1 - h0; j = f - h0; head = ((.36, .66, .88, 1.0) if n == 4 else (.28, .54, .76, .92, 1.0))[j] if f < h1 else 1.0; age = max(0, now - off) / (34 if not big else 42); tail = clamp(.155 * age) if not big else clamp(.135 * age)
            cool = .07 * age ** 1.35 if not big else .055 * age ** 1.35; far, near = crescent(T, C, R + .5 * age, w * max(.12, 1 - .13 * age), arc, lift, head, min(tail, 1), hair, L, hot=s.HOT, cool=cool, age=age, seed={'slash_1': 5, 'slash_2': 17, 'slash_3': 29}[phase], band=tail < .93); S_ = [(far, near, s.PAL)]
            if big and s.INNER is not None:
                a, b = crescent(T + 3, C, R * .66 + age, w * .55, (lerp(*arc, .10), lerp(*arc, .92)), lift, head, min(1, tail * 1.15), 7, L * .55, hot=1.62, cool=cool * 1.2, age=age, seed=41, band=tail < .8); S_.insert(0, (a, b, s.INNER))
            s.paint(st, S_, d); a = math.radians(lerp(*arc, .62 if f >= h1 else head)); z = (1 if f < h1 else max(0, 1 - .16 * age)); st.pool(FX + math.cos(a) * R * .55, FY + math.sin(a) * R * .40, (32 if not big else 42) * (.6 + .4 * z), (255, 104, 30), (.14 if not big else .17) * z)
            embers(st.debris, flying(d, arc, R, (now - on) / 34, s.SPARK[big], 3 + h1 + int(big), big)); s.extra(st, d, phase, arc, C, R, lift, head, tail, age, now, big)
        mv = (0, 0)
        if f > 0 and spr[f - 1] != i: p_ = steel(anim, d.body, spr[f - 1])[1]; q = math.hypot(p_[0] - t[0], p_[1] - t[1]) + 1e-6; mv = ((p_[0] - t[0]) / q * .55, (p_[1] - t[1]) / q * .55)      # blown back by the swing
        s.blade(st, T, g, t, k * (.8 if h0 + 1 <= f < h1 else 1), d.body, hidden(anim, d.body, i), wind=mv); s.glow(st, g, t, .10 * min(1, k)); return st

    def spun(s, d, f):
        """the charged spin: the crescent runs once round her and closes into a ring; while it fades the blade drags a second, smaller flame behind it"""
        st = Stage(); anim, spr = SPRITE['spin']; i = spr[f]; g, t = steel(anim, d.body, i); mark(st, g, t); now = sum(TS[:f]) + TS[f] / 2; T = sum(TS[:f]) / 50; C = (FX, FY - 20); A = SPINS[CLIP[d.body][0]] if not CLIP[d.body][1] else tuple(180 - a for a in SPINS[CLIP[d.body][0]])
        way = lambda ms: float(np.interp(ms, (67, 108, 167, 250, 317, 400, 483, 560), A)); sg = 1 if A[3] > A[0] else -1; a0, a1 = A[0] - 6 * sg, A[3]; head = clamp((way(now) - a0) / (a1 - a0)) if now > 67 else 0; age = max(0, now - 250) / 44; tail = clamp(.15 * age) if now > 250 else 0; R0, w, L, hair = s.SPINP; R = R0 + 1.2 * min(6, age)
        if now > 67:
            far, near = crescent(T, C, R, w * max(.15, 1 - .13 * age), (a0, a1), (4, 0), head, min(1, tail), hair, L, hot=s.HOT, cool=.065 * age ** 1.35, age=age, seed=51, sq=.64, band=tail < .9, span=1); s.paint(st, [(far, near, s.PAL)])
            z = clamp(head * 1.6) * max(0, 1 - .15 * age); st.pool(FX, FY, 32 + 22 * z, (255, 108, 32), .22 * z); embers(st.debris, flying(d, (a0, a1), R, (now - 67) / 40, s.SPARK[1], 12, True, .64, 4))
            s.extra(st, d, 'spin', (a0, a1), C, R, (4, 0), head, tail, age, now, True)
        if s.SPIN2 and 250 < now < 560:                                      # the second turn: short, close to the steel, cooler
            b = way(now); s_ = min(95, (b - A[3]) * sg); k = clamp((560 - now) / 170); far, near = crescent(T, C, R0 * .82, w * .55 * (.4 + .6 * k), (b - s_ * sg, b), (2, 0), 1.0, 0, 4, L * .55 * (.5 + .5 * k), hot=1.75, cool=.9 * (1 - k), age=.6, seed=77, sq=.60)
            if s_ > 12: s.paint(st, [(far, near, s.INNER if s.INNER is not None else DEEP)])
        k = .75 + .55 * clamp((f + 1) / 3) if now < 250 else lerp(1.25, .45, clamp((now - 250) / 330)); s.blade(st, T, g, t, k, d.body, hidden(anim, d.body, i)); return st

    def aura(s, d, f):
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); s.blade(st, f, g, t, s.KA / s.KS, d.body, False, n=6); glint(st, f, s.NA, g, t, 2, 19); s.glow(st, g, t, .13 + .015 * math.sin(2 * math.pi * f / s.NA)); return st

    def charge(s, d, f):
        """the blade drinks fire: sparks and small flames run in from all sides and wind round the steel"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); w = f / s.NA; mx, my = lerp(g[0], t[0], .6), lerp(g[1], t[1], .6); L, L_ = [], []; z = .75 + .25 * s.KS
        for i, age, life, r in cyc(f, s.NA, 9, (7, 9), 31):
            q = age / life; a = i * 2.399 + r.uniform(-.2, .2) + 1.5 * q; ro = (1 - q) ** 1.25 * r.uniform(20, 30); x, y = mx + math.cos(a) * ro, my + math.sin(a) * ro * .72; e = math.sin(math.pi * min(1, q * 1.1 + .06)) ** .7; b = math.atan2(math.sin(a) * .72 - .5 * math.cos(a), math.cos(a) + .5 * math.sin(a)); ln = (9 + 8 * q) * e * z
            if ro > 3: (L if math.sin(a) > -.25 else L_).append((x, y, b, ln, 2.4 + ln * .17, -.7, r.uniform(0, 6.3), 1.15 + .55 * q, 0, .05))
        G = faceless(licks8(f, s.NA, L, 9, .25, .25, .9), d.body); fine(st.cast_back, licks8(f, s.NA, L_, 10, .25, .25, .9))      # what comes from beyond her passes behind her
        fine(st.cast, np.clip(G, 0, 2)); s.blade(st, f, g, t, 1.10, d.body, False, n=10)
        glint(st, f, s.NA, g, t, 4, 23, 1.3); s.glow(st, g, t, .15 + .03 * math.sin(4 * math.pi * w), 28); return st

    def infuse(s, d, f):
        """a spark at the grip runs up the steel, the whole blade flares, then the fire calms down to the carried flame"""
        st = Stage(); i = SPRITE['infuse'][1][f]; low = CLIP[d.body][0] in ('south', 'west') and 1 <= i <= 6; g, t = steel('imbue_sword', d.body, i); mark(st, g, t); hi = clamp((f - 1) / 5) ** .8; k = float(np.interp(f, (0, 2, 6, 8, 11, 15), (.5, .8, 1.45, 1.4, .9, s.KA / s.KS))) * (.72 if low else 1); T = f * 31.25 / 50; bk = hidden('imbue_sword', d.body, i)
        top = 1.7 * np.clip((min(g[1], t[1]) - 4 - _gy) / 7, 0, 1) if low else 0      # the blade lies across her or behind her head here: the flames stay low
        if f >= 1: fine(st.cast_back if bk else st.cast, np.clip(bladefire(T + 12, s.NA, g, t, k * s.KS, d.body, 7, n=10, hi=max(.15, hi)) - top, 0, 2)); s.infused(st, d, f, g, t, hi, bk)
        if 1 <= f <= 7: x, y = lerp(g[0], t[0], hi), lerp(g[1], t[1], hi); fine(st.cast_back if bk else st.cast, faceless(licks8(T, s.NA, [(x, y + 2, -math.pi / 2 + a, l * (.6 if low else 1), l * (.28 if low else .34), b, p, 2.1, 0, .08) for a, l, b, p in ((-.8, 9, .5, 0), (0, 14, 0, 2), (.8, 9, -.5, 4))], 3), d.body, 1.7) - top)      # the white point that runs along the edge
        r = np.random.default_rng(6); P = []
        for j in range(14):                                                  # first they run in, then they fly off
            a, o, b = r.uniform(0, 6.28), r.uniform(16, 30), r.uniform(0, 3); q = (f - b) / 5
            if j < 7 and 0 <= q < 1: s_ = (1 - q) ** 1.3; P.append((g[0] + math.cos(a + q) * o * s_, g[1] + math.sin(a + q) * o * s_ * .8, -math.cos(a + q) * 3, -math.sin(a + q) * 2.4, .2, 2))
            q = f - 6 - b * .8; v = r.uniform(2, 4)
            if j >= 7 and .5 < q < 8: D = (1 - .85 ** q) / .15; s_ = r.uniform(.2, 1); P.append((lerp(g[0], t[0], s_) + math.cos(a) * v * D, lerp(g[1], t[1], s_) - abs(math.sin(a)) * v * D * .6 - .9 * q, math.cos(a) * v, -1.5, q / 9, 2))
        embers(st.debris, P); s.glow(st, g, t, .08 + .12 * clamp(k / 1.45) * hi, 22 + 14 * hi * clamp(k / 1.2)); return st

    def infused(s, st, d, f, g, t, hi, bk): pass                           # what a spell adds while the blade takes it on (a coat of stone, melt)

    def expire(s, d, f):
        """no new flames are born, the last ones tear off; a red line cools on the steel, a thread of smoke rises"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); k = (1, 1, .95, .88, .78, .66, 0, 0, 0, 0)[f] * s.KA; G = bladefire(f, s.NA, g, t, k, d.body, 7, n=6, stop=0, hug=False); bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by) + 1e-6
        c = (0, 0, .05, .15, .30, .46, .66, .9, 1, 1)[f]; s_ = np.linspace(0, 1, 40, dtype=np.float32)[:, None]; v = np.linspace(-1, 1, 9, dtype=np.float32)[None]; w = (1.9, 1.9, 1.8, 1.7, 1.5, 1.4, 1.3, 1.1, 0, 0)[f]
        if c < 1: nz = wavp(10, v * .7, s_ * Lb / 7 - f / s.NA * 4, 32, 4); G = np.maximum(G, splat(g[0] + bx * s_ - by / Lb * v * w, g[1] + by * s_ + bx / Lb * v * w - .6, np.clip((1.0 - .75 * c) * (1 - .6 * v ** 2) + .24 * nz - 1.5 * np.clip((s_ - 1.12 + .9 * c) / .3, 0, 1) * (c > 0), 0, 2)))
        if f >= 3:
            q = f - 2; sd = -1 if t[0] < FX else 1; z = np.linspace(0, 1, 60, dtype=np.float32)[:, None]; c_ = np.linspace(-1, 1, 11, dtype=np.float32)[None]; x0, y0 = lerp(g[0], t[0], .7), lerp(g[1], t[1], .7) - 2 - 1.2 * max(0, q - 3); w_ = (1.3 + 1.6 * z) * (1, 1, 1, 1, .95, .85, .7, .5)[q]
            S = splat(x0 + sd * (1 + .5 * q) + 2.4 * np.sin(z * 6 - q * .9) * z ** .6 + c_ * w_ + sd * z * (3 + q), y0 - z * (10 + 3.2 * q), np.clip((1 - np.abs(c_) ** 2) * (1 - z ** 1.4) * (1.1 - .12 * q) - .25 * (z < .1), 0, 2))
            steps(st.dissipate, S, (.30, .72), (hx('#544a58'), hx('#86706a')), soft=.25, speck=4, hole=3)
        fine(st.cast, G); s.expired(st, d, f, g, t); glint(st, f, s.NA, g, t, 2, 19, stop=0); s.glow(st, g, t, .13 * max(0, 1 - f / 6)); return st

    def expired(s, st, d, f, g, t): pass

    # -------------------------------------------------------------------------------------------- the blow at the foe: FFF's explosion, in this spell's size (sc = 1 is FFF's)
    TALLS = {'N': 1.0, 'NE': 1.0, 'E': 1.0, 'SE': .74, 'S': .62, 'SW': .74, 'W': 1.0, 'NW': 1.0}
    TONG = ((-25, 0, -1.02, 36, 12, -.5), (-16, 4, -.60, 70, 17, -.5), (-9, -3, -.30, 42, 12, -.3), (1, 3, -.04, 90, 23, -.25), (10, -2, .34, 48, 12, .3), (14, 5, .50, 76, 18, .35), (25, 1, 1.0, 33, 12, .5))
    LOW = ((-148, 10, 20, 9, .5, 5), (-104, 9, 40, 12, -.5, 7), (-66, 13, 24, 9, .4, 6), (-31, 8, 50, 14, .5, 9), (6, 15, 34, 11, -.45, 7), (33, 9, 60, 16, -.35, 10), (71, 14, 26, 9, .4, 6), (100, 8, 46, 13, .5, 8), (143, 11, 19, 9, -.4, 5))
    BLASTC = None                                                          # colours of the burst (None = fire)

    @staticmethod
    @lru_cache(None)
    def _gobs(sc):
        r = np.random.default_rng(12); return [(i * 2.39996 + r.uniform(-.3, .3), r.uniform(4.5, 9.0) * sc, r.uniform(9, 17) * sc ** .8, (0, 1, 0, 2, 1)[i % 5] * .4, r.uniform(7, 11)) for i in range(11)]

    def gob(s, d, i, t, sc):
        a, v, vz, _, _ = s._gobs(sc)[i]; ca, sa = shun(d, math.cos(a), math.sin(a)); q = (1 - .93 ** max(0, t)) / .07; x, y = ca * v * q + d.dx * 1.6 * sc * q, (sa * v * q) * K * 1.15 + d.dy * 1.4 * sc * q; return FX + x, FY + y, 10 * sc + vz * s.TALLS[d.name] ** .5 * t - 1.25 * t * t

    def gland(s, d, i, sc): return next(t / 4 for t in range(4, 160) if s.gob(d, i, t / 4, sc)[2] <= 0)

    def blast(s, d, f, sc, at, gobs=True, keep=True, smoky=True, lumps=None):
        """frame 0 = the blade strikes. A white-hot burst, tongues that shoot out of it, a ring of fire that rolls over the ground, burning gobs, black smoke, a burnt spot that fades.
        at = px from her feet to the foe; lumps = colours of what is thrown (None = burning gobs)"""
        st = Stage(); st.mark('impact_center', FX, FY); fx, fy = s.fin_at(d) if at == s.FIN_AT else (d.dx * at, d.dy * at); st.mark('caster_feet', FX - fx, FY - fy); tl = s.TALLS[d.name]; st.mark('explosion_top', FX, FY - 74 * tl * sc); n = f; T = f * 1.0; sx, sy = d.dx * 10 * sc, d.dy * 8 * sc; items = []; C_ = s.BLASTC; Dp = s.INNER if s.INNER is not None else DEEP
        rho = np.hypot(_gx - FX - sx * .6, (_gy - FY - sy * .6) / K); nse = lumpy(89, 20, 2); e = 1 - (rho - 7 * sc * nse) / (np.array((1, 20, 32, 38, 40))[min(4, n)] * sc) if n else np.zeros((H, W)) - 1; fade = clamp((n - 9) / 4); lay = st.ground
        for lv, a, c in ((.02, .34, '#241018'), (.36, .54, '#1a0b14')):
            a *= 1 - fade
            if a > .05 and n: lay.alpha = a; m = cv2.medianBlur((e > lv + fade * .2).astype(np.uint8), 5).astype(bool); lay.a[m] = 0; lay.put(m, hx(c))
        lay.alpha = 1.0; z = (.75, 1, 1, .95, .85, .72, .58, .45, .33, .24, .16, .10, .05, 0, 0, 0)[min(n, 15)]
        if z: st.pool(FX + sx, FY + sy, (50, 74, 88, 94, 94, 92, 88, 84, 78, 70, 62, 54, 46, 0, 0, 0)[min(n, 15)] * sc ** .8, (255, 112, 34), .46 * z)
        far = None; kx, ky = FX - d.dx * at, FY - d.dy * at
        if 0 < n < 6: far = ringfire(T, FX + sx * min(1, n / 3), FY + sy * min(1, n / 3), (9, 20, 30, 37, 42, 46, 49, 51)[n] * sc, (12, 20, 21, 19, 16, 13, 10, 7)[n] * sc ** .8, (2.0, 1.8, 1.6, 1.4, 1.2, 1.0, .75, .5)[n], .62, .72 * (.6 + .4 * tl), .5, 72, 3, .36, .95, root=max(0, (n - 3) * .13), low=.2)[0]
        U = D_ = None
        if n < 10:                                                           # the tongues: they shoot up, lean along the blow, tear off the ground and die as long slivers
            j = n; g_ = (.50, .74, .92, 1.0, 1.0, .95, .86, .75, .62, .50, .38, .28)[j]; ro = max(0, (j - 5) * .10); h_ = (2.05, 2.05, 1.95, 1.85, 1.75, 1.6, 1.45, 1.3, 1.1, .9, .7, .5)[j]; T_ = []
            for i, (dx, dy, a, ln, w, b) in enumerate(s.TONG):
                own = clamp(-d.dx * dx / 22)
                T_.append((FX + dx * sc * (.6 + .4 * min(1, j / 2) + .05 * j) * (1 - .35 * own) + sx * .6, FY + dy * sc + sy * .4 - 1.9 * sc * max(0, j - 3), -math.pi / 2 + a * (1 - .5 * own) + .42 * d.dx * (1 - abs(a) / 2), ln * sc * g_ * (1 - .55 * own) * (.35 + .65 * tl), w * sc ** .7 * (.72 if j == 0 else 1.05 if j < 3 else 1.0 - .06 * (j - 2)), b * (1 - own), T * 1.1 + i * 1.7, h_, min(.93, ro + .09 * ((i * 2) % 3) * (j > 4)), .08))
            U = licks(T_, T, 23, .34, .2, .6)
        if 0 < n < 10:                                                       # the low fire: single uneven tongues that lick outward over the ground
            near, away = [], []
            for i, (a, r0, ln, w, b, life) in enumerate(s.LOW):
                q = n / life
                if q >= .95: continue
                a = d.ang + math.radians(a); x, y = math.cos(a), math.sin(a) * K; k = math.hypot(x, y); r1 = (r0 + (2.2 + .8 * (i % 3)) * min(n, 5)) * sc; own = clamp(-(x * d.dx + y * d.dy) * 1.2) if not d.away else 0
                g = (.62, 1.0, 1.06, 1.04, .98, .90, .80, .68, .56, .45)[n]; up = (-1 if x > 0 else 1) * (1 if y > 0 else -.6); X, Y = FX + sx * .7 + x * r1 * (n > 1 or .45), FY + 2 + sy * .7 + y * r1 * (n > 1 or .45); A = math.atan2(y, x); h = (1.95 - .14 * (i % 3)) * (1 - .62 * q); to = near if y > -.12 else away; l = ln * sc * k ** .6 * g * (1 - .5 * own) + (r1 * .55 if n == 1 else 0)
                to.append((X, Y, A, l, w * sc ** .7 * (1.15 - .45 * q), up * abs(b), T * 1.3 + i * 2.1, h, clamp((q - .6) * 1.3), .13))
                if i % 4 != 2: to.append((X + x * l * .22, Y + y * l * .22, A - up * (.55 + .12 * (i % 3)), l * (.50, .62, .42)[i % 3], w * sc ** .7 * .62, up * .9, T * 1.5 + i, h - .15, clamp((q - .45) * 1.4), .16))
            D_, F_ = (cv2.remap(licks(t, T, 41, .50, .15, .22), (_gx + 1.9 * wav(63, _gx / 6, _gy / 5 - T * .5)).astype(np.float32), (_gy + 1.5 * wav(64, _gx / 6, _gy / 5 - T * .5)).astype(np.float32), cv2.INTER_LINEAR) for t in (near, away)); far = F_ if far is None else np.maximum(far, F_)
        B = np.zeros((H, W), np.float32)
        if n < 4:                                                            # the white heart
            m = 1 if d.dx >= 0 else -1
            B = licks([(FX + sx * .9 + m * x * sc * (.75 + .25 * n), FY + sy * .5 + y * sc * (.8 + .2 * n), -math.pi / 2 + m * a + .4 * d.dx, ln * sc * (.62, 1.0, .95, .8)[n] * (.45 + .55 * tl), w * sc ** .7 * (.75, 1.1, .85, .6)[n], m * b, T + i * 2.3, (2.6, 2.5, 2.2, 1.8)[n] - .16 * i, (0, 0, .10, .34)[n], .06) for i, (x, y, a, ln, w, b) in enumerate(((6, 2, .22, 38, 25, .3), (-13, -3, -.62, 24, 17, -.4), (21, -7, .85, 21, 13, .5)))], T, 53, .30, (1.5, 1.2, .8, .5)[n], .7)
            if n == 1: B = np.maximum(B, 1.9 * np.clip(1.5 * blob(FX + sx * .6, FY + 5 * sc + sy * .5, 21 * sc, 13 * sc), 0, 1))
            if n < 2: B = np.maximum(B, boil(T, FX + sx * .6 + m * 3 * sc, FY + sy * .3 - (7, 10)[n] * sc * (.5 + .5 * tl), (10, 18)[n] * sc, (9, 14)[n] * sc * (.6 + .4 * tl), (2.2, 1.9)[n]))
        if n > 1 and U is not None: U = np.clip(U - clamp((n - 1) / 2) * .9 * np.clip(wav(61, _gx / 12, _gy / 10 + T * .4) + .15, 0, 1) * np.clip(1 - np.hypot(_gx - FX - sx, (_gy - FY + 8 * sc) * 1.1) / (34 * sc), 0, 1) ** .6 * 1.6, 0, 2)
        hole = 1 - np.clip(1.5 * blob(kx, ky - 30, 17, 26), 0, 1) if abs(d.dy) < .2 else 1 - np.clip(1.5 * blob(kx, ky - 36, 13, 15), 0, 1) if d.near else 1.0      # never over her head and chest
        if n < 2: G0 = np.maximum.reduce([g for g in (far, D_, B, U) if g is not None]) * hole; items.append((FY, lambda: burn(st.impact, G0, C_)))
        else:
            if far is not None: items.append((FY + sy - (14 + 3 * n) * sc, lambda: burn(st.impact, far * hole, Dp)))
            if U is not None: G1 = np.maximum(U, B) * hole; items.append((FY + 3, lambda: burn(st.impact, G1, C_)))
            if D_ is not None: items.append((FY + sy + (12 + 2 * n) * sc, lambda: burn(st.impact, D_ * hole, C_)))
        if gobs:
            skip = {1, 3, 8} | {i for i in range(11) if s.gland(d, i, sc) + s._gobs(sc)[i][3] > 11} | (set() if d.away else {i for i in range(11) for q in range(0, 40) if (p := s.gob(d, i, min(q / 2, s.gland(d, i, sc)), sc)) and abs(p[0] - kx) < 19 and ky - 52 < p[1] - p[2] < ky + 4}); lands = {i: s.gob(d, i, s.gland(d, i, sc), sc) for i in range(11) if i not in skip}
            skip |= {i for i, p in lands.items() if p[1] > FY + 44 * sc or any(j < i and math.hypot(p[0] - o[0], (p[1] - o[1]) / K) < 24 * sc for j, o in lands.items())}
            if s.GOBN is not None: skip |= set([i for i in range(11) if i not in skip][s.GOBN:])      # a lower tier throws fewer
            for i in range(11):                                              # burning gobs
                _, _, _, dl, life = s._gobs(sc)[i]; t = n + .4 - dl; tl_ = s.gland(d, i, sc)
                if i in skip: continue
                X, Y, z = s.gob(d, i, min(max(t, 0), tl_), sc); clear = math.hypot(X - FX - sx, (Y - z - FY + 14 * tl * sc) * 1.1) > np.array((99, 99, 99, 99, 50, 42, 34, 24, 0, 0, 0, 0, 0, 0, 0, 0))[min(n, 15)] * sc
                if .2 < t < tl_ + .7 and clear:
                    if lumps is None:
                        pts = [(lambda p: (p[0], p[1] - max(0, p[2])))(s.gob(d, i, min(tl_, q), sc)) for q in np.arange(t, max(0, t - 3.0) - .01, -.08)]; X, Y, _ = s.gob(d, i, min(t, tl_), sc); Cm = comet(pts, (6, 8, 5, 7)[i % 4] * sc ** .6, max(.7, 2.0 - .10 * n), T, i * 3 + 1, clamp((t - tl_) / 1.0)); items.append((Y + (6 if n > 2 else 0), lambda Cm=Cm: burn(st.debris, Cm, C_, speck=6)))
                    else: X, Y, z = s.gob(d, i, min(t, tl_), sc); items.append((Y + 3, lambda X=X, Y=Y, z=z, i=i, t=t: s.lump(st, X, Y - max(0, z), i, t, sc)))
                if keep and t >= tl_ and n < 13 and i % 2 == 0 and not (s.gob(d, i, tl_, sc)[0] > FX + 30 * sc and d.dx <= 0):
                    X, Y, _ = s.gob(d, i, tl_, sc); q = t - tl_; ln = (11 + 3 * (i % 3)) * sc ** .7 * min(1, .5 + q / 2) * clamp((6.5 - q) / 4); Z_ = tuft(T, 12, X, Y, ln, i, 1.6) if ln > 4.5 else None
                    if Z_ is not None: items.append((Y + .5, lambda Z_=Z_: burn(st.debris, Z_, C_, speck=6)))
        if keep:
            for i, (a, r, ln, t0, t1) in enumerate(((.45, 30, 33, 4, 12), (-1.15, 33, 19, 4, 10), (1.9, 29, 23, 5, 11))):      # what keeps burning: one big and two small flames on the rim of the burnt patch, never on her side
                if t0 <= n < t1:
                    q = (n - t0 + 1) / (t1 - t0); a += math.atan2(d.dy / K, d.dx); X, Y = FX + sx * .6 + math.cos(a) * r * sc, FY + sy * .6 + math.sin(a) * r * sc * K; own = not d.away and math.hypot(X - kx, (Y - ky) / K) < 26; l = ln * sc ** .8 * (.55 if own else 1) * min(1, .45 + q * 2) * clamp((1.1 - q) * 1.7); sd = 1 if i % 2 else -1
                    Z_ = licks([(X, Y, -math.pi / 2 + .12 * sd, l, l * .30 + 2, .25 * sd, T * 1.2 + i * 2, 1.85 - .7 * q, 0, .13), (X + sd * l * .20, Y + 1, -math.pi / 2 + .5 * sd, l * .52, l * .20 + 2, -.5 * sd, T * 1.4 + i, 1.7 - .7 * q, 0, .13), (X - sd * l * .17, Y, -math.pi / 2 - .35 * sd, l * .36, l * .18 + 2, .4 * sd, T * 1.3 + i * 3, 1.6 - .7 * q, 0, .13)][:3 if l > 13 else 1], T, 71 + i, .4, .2, .45)
                    items.append((Y + .5, lambda Z_=Z_: burn(st.debris, Z_, C_, speck=6)))
        if smoky and 3 <= n:                                                 # black smoke: single torn puffs that roll out of the tips and fall apart
            S = np.zeros((H, W), np.float32); r = np.random.default_rng(4)
            for i in range(10):
                x0, z0, b0, rr, up_, life = (-46, 30, -14, 12, 46, -32, 2, 24, -22, 38)[i] * sc + r.uniform(-3, 3), (46, 60, 80, 66, 42, 64, 88, 78, 58, 70)[i] * sc * (.42 + .58 * tl), (0, .4, .8, .2, 1.4, 1.8, 2.2, 2.6, 3.2, 3.6)[i], (9, 11, 10, 12, 8, 8, 11, 8, 10, 7)[i] * sc ** .8, r.uniform(1.4, 3.0) * sc ** .7, r.uniform(7.5, 10)
                q = n - 3 - b0 + .8
                if 0 < q < life: k = q / life; S = np.maximum(S, blob(FX + sx * (1 + .12 * q) + x0 * (1 + .03 * q) + 3 * math.sin(q * .5 + i), FY - z0 - up_ * q * (1 - .35 * k), rr * (.55 + .75 * k ** .5) * 1.4, rr * (.55 + .6 * k ** .5)) * min(1.1, q * .7) * (1 - k ** 2.2))
            if not d.away: S = np.clip(S - 1.8 * blob(kx, ky - 32, 24, 36), 0, 2) * ~s.her(d, at, 4)      # the smoke never crosses her, legs included
            up = T * .30; S = cv2.remap(np.clip(S, 0, 1.2).astype(np.float32), (_gx + 5 * wav(91, _gx / 12, _gy / 11 + up)).astype(np.float32), (_gy + 4 * wav(92, _gx / 12, _gy / 11 + up)).astype(np.float32), cv2.INTER_LINEAR); S = np.where(S < .12, 0, np.clip(S - .12 - .20 * wav(93, _gx / 8, _gy / 7 + up * 2), 0, 1)); kk = (0, 0, 0, 1.2, 1.1, 1.0, .85, .65, .45, .3, .15, 0, 0, 0, 0, 0)[min(n, 15)]
            fh = blob(FX + d.dx * 8 * sc, FY - 30 * tl * sc, 48 * sc, 34 * sc) * kk if kk else None; items.append((FY - 30 * sc, lambda: smoke(st.dissipate, S, fh)))
        if not smoky and s.WISP: items.append((FY - 30 * sc, lambda: s.wisp(st, d, n, sc, at)))
        depth(items); r = np.random.default_rng(31); P = []
        for i in range(int(30 * sc ** .5)):
            a, v, vz, life, b = r.uniform(-math.pi, 0), r.uniform(4, 11) * sc ** .7, r.uniform(2, 7) * sc ** .7, r.uniform(6, 12), r.uniform(0, 1.5); q = n - b
            if not .6 < q < .88 * life: continue
            D = (1 - .86 ** q) / .14
            if v * D < 30 * sc and n < 6: continue
            ca, sa = shun(d, math.cos(a), math.sin(a)); P.append((FX + (ca * v + d.dx * 2) * D, FY - 8 * sc + (sa * v * .8 * (.5 + .5 * tl) + d.dy * 2) * D - vz * .5 * q + .22 * q * q, (ca * v + d.dx * 2) * .86 ** q, sa * v * .86 ** q - vz * .5 + .44 * q, q / life, 2))
        embers(st.debris, P); return s.guard(st, d, at)

    WISP = False                                                           # tier 2: no black smoke, only a thin grey wisp
    GOBN = None                                                            # at most this many burning gobs (None = all that fly clear of her)
    SPIN2 = True                                                           # the spin's second, darker turn (tier 2 has a single sheet)

    def wisp(s, st, d, n, sc, at):
        """two thin grey wisps that curl up out of the burnt spot, thin out and tear from below"""
        hold = ~s.her(d, at, 4) if not d.away else True
        for i, (ox, oy, b, h, sw) in enumerate(((-7, 1, 4.0, 40, 1), (8, -2, 5.6, 48, -1))):
            t = (n - b) / 7.0
            if not 0 < t < 1: continue
            hi, lo = 1 - (1 - t) ** 1.7, clamp((t - .42) / .58) ** 1.3; m = np.zeros((H, W), bool); m2 = m.copy()
            for j in range(61):
                q = j / 60
                if not lo <= q <= hi: continue
                u = clamp((q - lo) / max(.05, hi - lo)); x = FX + ox * sc + d.dx * 6 * sc + sw * (1 + 5.5 * q ** .8) * math.sin(q * 8.5 - t * 3.4 + i); y = FY + oy - 3 - h * sc ** .5 * q; w = (.7 + 1.4 * math.sin(math.pi * u) ** .9 * (.55 + .45 * math.sin(q * 15 + i * 2))) * (1 - .40 * t)
                m |= np.hypot(_gx - x, (_gy - y) * .8) < w; m2 |= np.hypot(_gx - x + .9, (_gy - y) * .8 + .5) < w - .95
            st.dissipate.put(m & hold, hx('#5a5060') if t > .6 else hx('#6e6268')); st.dissipate.put(m & m2 & hold, hx('#8a7c7c') if t > .6 else hx('#a89890'))

    def lump(s, st, x, y, i, t, sc): pass                                  # a thrown lump of rock or melt (spells that throw lumps)

    SMOKY = False                                                          # black smoke after the burst (tier 2 and up)

    def finisher(s, d, f): return s.blast(d, f, s.FIN, s.FIN_AT, smoky=s.SMOKY)

    # -------------------------------------------------------------------------------------------- where the heavy blow stands
    SHIFT = 0                                                              # px: seen from behind (N, NE, NW) the heavy blow is drawn this far to her sword-hand side of its anchor (meta visual_offset_px), so nothing of it stacks over her head
    HEAD = 10                                                              # px: and nothing of it comes nearer her outline than this

    def bz_side(s, d): return 1 if steel('idle', d.body, 0)[0][0] > FX else -1          # her sword hand: right of her middle or left

    def bz_ox(s, d): return round(s.SHIFT * s.bz_side(d)) if s.SHIFT and d.name in GUARD else 0

    def fin_at(s, d):
        """from her feet to the middle of the heavy blow as drawn (the anchor, impact_center, stays on the foe d * FIN_AT)"""
        return d.dx * s.FIN_AT + s.bz_ox(d), d.dy * s.FIN_AT

    def her(s, d, at, grow=6):
        """her outline in every pose she shows while a blow `at` px ahead burns, grown by `grow` px, on the blow's canvas before it is moved aside"""
        if not s.bz_ox(d) or at != s.FIN_AT: return her_mask(d.name, at, grow)
        x, y = s.fin_at(d); return np.roll(np.roll(her_mask(d.name, 0, grow), int(round(-y)), 0), int(round(-x)), 1)

    def bz_aside(s, st, d):
        """N, NE, NW: the whole blow, its light included, moves ox px to her sword-hand side (impact_center stays on the foe), then everything within HEAD px of her is cut"""
        if st.__dict__.get('bz_moved'): return st
        st.bz_moved = True; o = s.bz_ox(d)
        for lay in st.L.values(): lay.a[:] = np.roll(lay.a, o, axis=1)
        if st.glow is not None: st.glow[:] = np.roll(st.glow, o, axis=1)
        for n, (x, y) in list(st.anchors.items()):
            if n not in ('impact_center', 'caster_feet'): st.mark(n, x + o, y)
        st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); m = her_mask(d.name, s.FIN_AT, s.HEAD)
        for lay in st.L.values(): lay.cut(m)
        if st.glow is not None: st.glow[m] = 0
        return st

    def guard(s, st, d, at):
        """FFF_sword's guard, for a blow that may stand aside: that one is moved and cut when it is whole (halo, after the part has drawn everything)"""
        if s.bz_ox(d) and at == s.FIN_AT: return st
        return guard(st, d, at)

    def halo(s, st, d, dist):
        if s.bz_ox(d) and dist == s.FIN_AT: return s.bz_aside(st, d)
        return Sword.halo(s, st, d, dist)

    # -------------------------------------------------------------------------------------------- what the game has to know
    def meta(s, anim, d, phase):
        m = Sword.meta(s, anim, d, phase)
        if m.pop('carries_blade_coat', None): m['carries_blade_fire'] = True
        if phase == 'infuse': m['events'] = [(1, 'ignite'), (6, 'full_flame')]
        elif phase == 'expire': m['events'] = [(0, 'emission_stops'), (8, 'flames_out')]
        o = s.bz_ox(d)
        if o and phase == 'slash_3': m['events'] = [(e[0], e[1], {**e[2], 'visual_offset_px': [o, 0]}) if len(e) > 2 and e[1] == 'finisher' else e for e in m['events']]
        elif o and phase == 'finisher':
            m['visual_offset_px'] = [o, 0]
            if 'ground_footprint' in m: m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[o, 0])
            m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) the blow is drawn {abs(o)} px to her sword-hand side of the anchor (visual_offset_px), at least {s.HEAD} px clear of her outline, off her head line'
        return m


if __name__ != '__main__': _F = Blaze(); _F.SHIFT = 26; module(_F, globals())      # F: its burst stands 26 px aside in N, NE, NW
