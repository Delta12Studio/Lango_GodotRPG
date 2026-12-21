"""ILL - Ice Storm on the sword (tier 3). The kit of IE_sword in the clear ice of the approved ILL, with its violet current running in it.
The sheath is clear ice with a thread of violet current crackling along it; every swing throws the widest crescent of clear blue ice with violet lightning streaks flickering through it,
splinters and lilac sparks riding it that fly off and burst.
mayhem_weapon.gd: ILL has two L, so a hit chains (4 links) and returns after FX.impact: no burst radius, no field. What plays at the foe is this:
a light hit (slash 1, 2) locks the foe in a small lopsided clump of ice, the current wakes in it, a thin bolt falls out of the sky, the clump bursts into shards, lilac arcs run over the frost (700 ms).
The heavy third blow is ILL's own strike, as the original: snow is whipped up, a big lopsided clump of crystals shoots up round the foe, wind-swept, leaning away from her (no fan),
the violet current builds in them and jumps between their points, a leader feels its way down, the bolt strikes white-hot, the ice bursts into tumbling shards, powder rolls out, lilac arcs crawl over the frost; the frost thaws.
Blows keep 6 px off her whole outline; behind her (N, NE, NW) they are lower and drawn beside her (IE_sword's ier_place). Facing S the bolt comes in at a slant, never down past her."""
from dirs import *
from E_sword import module
from IE_sword import IceRock, ier_patch, ier_place, ier_side, IER_SHIFT, WHITE
from sim import cloud
from LLL import volt, fork, forked, Roots
import ILL as ILLf

ILLS_LIL, ILLS_RAZ = ILLf.LILAC, ILLf.RAZOR
# the clumps: (x, y from the foe in px, height, width, lean). Lopsided and wind-swept: most lean the same way, two the other, none fanned out from one centre
ILLS_BIG = ((-4, -3, 50, 9.5, .16), (10, -5, 36, 8.0, .44), (19, -1, 24, 6.5, .06), (-15, 1, 30, 7.5, .32), (27, 3, 15, 5.0, .74), (4, 6, 18, 5.5, -.20), (-24, 4, 12, 4.5, -.50), (13, 8, 11, 4.2, .28))
ILLS_SMALL = ((0, -2, 20, 5.0, .12), (7, -1, 14, 4.2, .40), (-8, 1, 11, 3.8, .22), (3, 4, 8, 3.2, -.45))
ILLS_ICE, ILLS_HIT = 9, 2                                                 # heavy: frames of freezing before the strike; frame of the strike in which the bolt lands


def ills_flip(d):
    """the clump leans away from her: mirrored when she stands to its right"""
    if d.dx < -.1: return -1
    if d.dx > .1: return 1
    return ier_side(d) if d.name in IER_SHIFT else 1


@lru_cache(None)
def ills_clump(dn, big):
    d = Dir(dn); m = ills_flip(d); k = (.78 if dn in IER_SHIFT else 1.0) * (1.0 if big else 1.0)
    return tuple((dx * m, dy, L * k, w, le * m) for dx, dy, L, w, le in (ILLS_BIG if big else ILLS_SMALL))


def ills_crystals(st, spec, grow, e, v, f, seed):
    for j, (dx, dy, L, w, le) in sorted(enumerate(spec), key=lambda q: q[1][1]):
        lay = st.back if dy < 0 else st.front; ILLf.gem(lay, FX + dx, FY + dy, L, w, le, seed + j, grow(j), e(j), v if L > 15 else 0, f, sides=6 if j == 0 else 5)


def ills_tops(spec, g=1.0): return [(FX + dx + math.sin(le) * L * g * .86, FY + dy - math.cos(le) * L * g * .86 * math.cos(.3)) for dx, dy, L, w, le in spec]


def ills_jumps(st, spec, f, seed, w=1.2, n=2):
    """the current jumps from point to point of the clump"""
    T = ills_tops(spec)
    for k in range(n):
        a, b = T[(f + k * 3) % len(T)], T[(f * 2 + k * 5 + 1) % len(T)]
        if a != b and math.hypot(a[0] - b[0], a[1] - b[1]) > 6: volt(st.impact, fork(seed + f * 7 + k, a, b, f, 3, .22, 1, .3, .4, .1, 0, 0), w, ILLS_LIL, hot=.8, halo=(.3, .8, 1.4), end=.5)


@lru_cache(None)
def ills_wreck(dn, big, f0, seed):
    """the clump flies to pieces (ILL's wreck, for these clumps): every crystal snaps into chunks that start where it stood, the upper ones fly furthest"""
    spec = ills_clump(dn, big); S = ILLf.Shards(seed); u = S.r.uniform; sc = 1.0 if big else .6
    for j, (dx, dy, L, w, le) in enumerate(spec):
        n = 2 if L > 27 else 1
        for q in range(n):
            c = (q + .5) / n; h = L * .92 * c; sd = 1 if dx + 14 * math.sin(le) + u(-5, 5) > 0 else -1; vv = u(3.5, 8.0) * (.45 + .8 * c) * sc
            S.piece(f0, FX + dx + math.sin(le) * h, FY + dy, math.cos(le) * h, sd * vv, u(-1.6, 2.4) * sc, u(3.5, 9.5) * (1.0 - .35 * c) * sc, L / n * u(.9, 1.15), w * u(.40, .62) * (1 - .15 * c), (0, j * .7 + q, le), (u(-.35, .35), u(-.3, .3), sd * u(.22, .60)), 3.5, u(1.2, 2.6), j * 10 + q + seed, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    S.add(f0, int(8 * sc), FX, FY, (8, 36 * sc), (4, 9), (3, 9), (7 * sc, 13 * sc), (0, 6.28), 3.5, 8 * sc, 1.2); return S


def ills_end(d, big):
    """where the bolt lands: on top of the clump; facing S on its far side, away from her"""
    if d.name == 'S': return (FX + (22 if big else 10), FY - (24 if big else 14))
    return (FX, FY - (38 if big else 20))


def ills_bolt(d, f, big, stop=1.0, seed=11):
    """the path of the bolt out of the sky, cut off at stop (0..1 of the way down) while the leader feels its way. Beside her or behind her it comes straight down, on the side away from her;
    facing S (she stands right above the foe) it comes in from far to the right and bends in under her hand, never down past her"""
    top = 255 if big else 130; e = ills_end(d, big)
    if d.name == 'S':
        a, k = (FX + (150 if big else 80), FY - top), (FX + (60 if big else 40), FY - (80 if big else 60))
        T1 = fork(seed, a, k, f, 6, .03, 3, .15, .5, .045, 0, 0); T2 = fork(seed + 1, k, e, f, 2, .05, 1, .2, .5, .045, 0, 0); T = [(T1[0][0] + T2[0][0][1:], 0)] + T1[1:] + T2[1:]
    else:
        sg = -1 if d.dx < -.1 else 1; T = fork(seed, (e[0] + 9 * sg, FY - top), e, f, 7, .026, 4, .15, .5, .045, 0, 0)
    if stop >= 1: return T
    yc = FY - top + stop * (e[1] - FY + top); out = []
    for P, r_ in T:
        if P[0][1] > yc: continue
        Q = [P[0]]
        for p, q in zip(P, P[1:]):
            if q[1] <= yc: Q.append(q); continue
            t = (yc - p[1]) / max(1e-6, q[1] - p[1]); Q.append((p[0] + (q[0] - p[0]) * t, yc)); break
        if len(Q) > 1: out.append((Q, r_))
    return out


def ills_bite(lay, x, y, g, k=1.0, seed=0):
    """where it bites: a jagged star"""
    A = np.linspace(0, 6.283, 15)[:-1] + .2 * g; q = np.where(np.arange(14) % 2, 1.0, .36) * np.random.default_rng(seed + g).uniform(.75, 1.25, 14) * (18, 13)[g] * k
    for kk, c in ((1.0, ILLS_RAZ[1]), (.78, ILLS_RAZ[2]), (.56, ILLf.WHT)): lay.poly([(x + math.cos(a) * r_ * kk, y + math.sin(a) * r_ * kk * .9) for a, r_ in zip(A, q)], c)


@lru_cache(None)
def ills_veins(R, seed, flip=False):
    """the live arcs over the frost; flip: mirrored about the foe, for a blow toward the left of the screen"""
    V = Roots(seed, FX, FY, R, 6, 1.6 if R > 30 else 1.2, r0=6, forks=2, jag=.15, low=.6)
    if flip: V.T = [([(2 * FX - p[0], p[1]) for p in P], k) for P, k in V.T]
    return V


def ills_storm(st, d, f, big, gone):
    """the whole of it. Heavy: 0-8 the clump freezes and the current builds, 9.. ILL's strike (bolt in its frame 2), then the frost thaws. Light: the same, quick and small"""
    spec = ills_clump(d.name, big); sc = 1.0 if big else .55; ice_n = ILLS_ICE if big else 3; sf = f - ice_n; gg = sf - ILLS_HIT; seed = 20 if big else 60
    ier_patch(st, (5, 12, 20, 28, 999)[min(f, 4)] * sc if f < 4 else 999, gone, R_=30. * sc, cols=ILLf.HOAR)
    if sf < 0:                                                            # the target freezes, the current wakes
        t = lambda j: f - .2 - j * (.42 if big else .6); B, F = ILLf.drift(0 if big else 1); bank = clamp((f + 1) / 6) * sc
        if bank > .25: cloud(st.back, B * bank, ILLf.MIST, cut=.40, speck=20, soft=.8)
        ills_crystals(st, spec, lambda j: ILLf.pop(t(j) + .35), lambda j: 4 if t(j) < 1 else (1 if f < ice_n * .6 else 2), 0 if f < ice_n * .5 else 1 + (f >= ice_n - 2), f, seed)
        if bank > .25: cloud(st.front, F * bank, ILLf.MIST, cut=.40, speck=20, soft=.8)
        st.pool(FX, FY, 38 * sc, ILLf.BLUE, (.22, .40, .48, .42, .34, .28, .24, .20, .18)[min(f, 8)]); f >= ice_n * .55 and st.pool(FX, FY, 30 * sc, ILLf.VIOLET, .10 + .05 * f / ice_n)
        if big and f < 6:                                                 # snow whipped up round it
            for j in range(5):
                h = f * .95 + j * 1.2566; R = 16 + 3.0 * f + 3 * (j % 2); tt = np.linspace(0, 1, 14); b = h - 1.25 * (1 - tt); y = FY - (3, 10, 18, 6, 14)[j] - 1.6 * f
                ILLf.ribbon(st.front if math.sin(h - .5) > 0 else st.back, np.stack([FX + np.cos(b) * R, y + np.sin(b) * R * .5], 1), (2.6, 3.2, 2.8, 2.2, 1.5, .9)[f])
        if f >= ice_n * .55: ills_jumps(st, spec, f, seed + 300, 1.0 if big else .8, 2 if big else 1)
    else:                                                                 # ILL's strike
        lay = st.impact; L = .20 + .12 * sf if gg < 0 else (.58, .50, .36, .25, .16, .10, .05, .02, 0, 0, 0, 0, 0)[min(gg, 12)]
        st.pool(FX, FY, (34 if gg < 0 else 78) * sc, ILLf.VIOLET, L); st.pool(FX, FY, 40 * sc, (190, 214, 255), L * .9 if gg >= 0 else 0)
        if gg < 1: ills_crystals(st, spec, lambda j: 1.0 if gg < 0 else 1.04, lambda j: (2, 2, 3)[min(sf, 2)], (1, 2, 3)[min(sf, 2)], sf, seed)
        if gg < 0: ills_jumps(st, spec, f, seed + 300, 1.2 if big else .9, 2 if big else 1)
        if gg >= 1:
            if big: cloud(st.residue, ILLf.powder(0)[min(gg - 1, 11)], ILLf.MIST, cut=.26, speck=40)
            ills_wreck(d.name, big, ILLS_HIT + .55, seed).draw(st, sf)
        if gg >= 0: ills_veins(48 * sc if big else 26, 250 + seed, big and d.dx < -.1).crawl(st.ground, gg, .46, hold=2, cols=ILLS_LIL)
        tip = ills_end(d, big)
        if sf == 0: volt(lay, ills_bolt(d, 0, big, .52), 1.5 * sc + .3, ILLS_LIL, hot=.5, halo=(.3, .9, 1.7), end=.3)
        if sf == 1: volt(lay, ills_bolt(d, 1, big, .93), 1.7 * sc + .3, ILLS_LIL, hot=1, halo=(.4, 1.0, 1.9), end=.6)
        if 0 <= gg < 4: volt(lay, ills_bolt(d, sf, big), (4.8, 3.6, 2.0, 1.4)[gg] * (sc ** .6), ILLS_RAZ, cut=(0, 0, .34, .62)[gg], hot=(1, 1, 1, .4)[gg], halo=(.9, 1.9, 3.1) if gg < 2 else (.5, 1.2, 2.1), prof=ILLf.SLIM, end=1)
        if 0 <= gg < 2: ills_bite(lay, *tip, gg, sc, seed)
        if 1 <= gg < 5: volt(lay, forked(seed * 7 + 3 + gg // 2, tip[0], tip[1] + 14 * sc, gg, (34 + 4 * gg) * sc, -2.8, 4 if big else 3, .62), (2.4, 2.0, 1.6, 1.2)[gg - 1] * (sc ** .5), ILLS_LIL, cut=(0, .10, .36, .60)[gg - 1], hot=(1, 1, 1, .4)[gg - 1], halo=(.4, 1.1, 1.9), end=.4)


class IceStorm(IceRock):
    ID, NAME, TIER = 'ILL', 'Ice Storm', 3
    CW = 4.2
    LIGHT = (42, 19.0, 4, (3.0, 4.2), 5)
    HEAVY = (51, 25.0, 6, (3.4, 4.8), 29)
    SPIN = (44, 20.0, 5, (3.0, 4.2))
    DROP = 4
    TEETH = .48
    DEEP = 1.18
    BARBS = ((.42, 3.2), (.74, 2.8))
    LUMPS = ()
    DUST, DUSTALL = .6, True

    def dress(s, tmp, g, t, w, T, hi):
        """the ice sheath of the kit, and a thread of violet current crackling along it"""
        IceRock.dress(s, tmp, g, t, w, T, hi); bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
        if Lb < 9 or hi < .3: return
        r = np.random.default_rng(int(round(T)) % 3 * 13 + 5); nx, ny = -by / Lb, bx / Lb; P = []                # three crackles in turn: every step of a loop is alike
        for j, q in enumerate(np.arange(.12, hi - .04, .11)): o = (1 if j % 2 else -1) * w * r.uniform(.15, .45); P.append((g[0] + bx * q + nx * o, g[1] + by * q + ny * o))
        if len(P) < 2: return
        B = Lay(); B.line(P, ILLS_LIL[1], 1); [B.px(x, y, ILLS_LIL[2] if k % 2 else ILLf.WHT) for k, (x, y) in enumerate(P[1:-1:2])]; m = B.on() & tmp.on(); tmp.a[m] = B.a[m]

    def extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd):
        """violet lightning flickering through the crescent: jagged streaks along it, a few needles off them"""
        IceRock.extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd)
        lo, hi = max(.10, tail + .06), head - .03
        if hi - lo < .12 or age > 2.6: return
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); r = np.random.default_rng(sd * 31 + f * 7); sq = .68; dr = .8 * age * age
        for n_, (off, span) in enumerate(((-.10, 1.0), (-.22, .6))):
            u0 = lo + (hi - lo) * r.uniform(0, 1 - span); u1 = u0 + (hi - lo) * span; m = max(4, int((u1 - u0) * abs(a1 - a0) * R / 5)); P = []
            for j in range(m + 1):
                u = u0 + (u1 - u0) * j / m; A = a0 + (a1 - a0) * u; Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) * (1 + off) + (1 if j % 2 else -1) * r.uniform(1, 3.2); z = lerp(lift[0], lift[1], u)
                P.append((C[0] + math.cos(A) * Ru, C[1] + math.sin(A) * Ru * sq - z + dr, math.sin(A) >= 0))
            if age > 1.4 and n_: continue
            for j in range(len(P) - 1):
                (x0, y0, f0), (x1, y1, _) = P[j], P[j + 1]; L = st.front if f0 else st.back; L.line([(x0, y0), (x1, y1)], ILLS_RAZ[1] if age > 1.0 else ILLS_LIL[1], 3 if n_ == 0 and age < .7 else 2 if n_ == 0 and age < 1.0 else 1)
                if n_ == 0 and age < .7: L.line([(x0, y0), (x1, y1)], ILLS_LIL[2] if age > .35 else ILLf.WHT, 1)
            for j in range(1, len(P) - 1):
                x, y, f0 = P[j]; L = st.front if f0 else st.back; L.px(x, y, ILLf.WHT if j % 3 == 1 else ILLS_LIL[2])
                if j % 4 == 2 and age < 1.2: e = r.uniform(0, 6.28); L.line([(x, y), (x + math.cos(e) * 4, y + math.sin(e) * 3)], ILLS_LIL[1], 1)

    def ride(s, lay, x, y, sz, k, th):
        """splinters of ice; every third one carries a lilac spark"""
        s.shard(lay, x, y - sz * .4, sz * 1.3, th * 1.3 + k * .9, k)
        if k % 3 == 1: ILLf.glint(lay, x + sz * .2, y - sz * .9, 2 + (int(th * 3) % 2), ILLS_LIL[2])

    def piece(s, L, x, y, sz, j, th): s.shard(L, x, y - sz * .3, sz * 1.1, th * 1.3 + j, j)

    def crumble(s, L, x, gy, zz, e, i):
        if e > 2.6: return
        for j in range(4):
            b = j * 1.57 + i * .7; hz = max(0, (1.5 + .5 * (j % 2)) * e - .8 * e * e); L.px(x + math.cos(b) * (1.0 + 1.8 * e), gy - 1 - hz + math.sin(b) * .7 * e, (WHITE, s.TN[5], ILLS_LIL[2], s.TN[4])[j], 1, 1)

    # -------------------------------------------------------------------------------------------- the heavy blow: ILL's strike
    NB = 28
    FIN_AT = 50
    FIN_R = 40
    FIN_EVENTS = [(0, 'impact'), (1, 'crystals_rise'), (5, 'current_builds'), (ILLS_ICE, 'leader'), (ILLS_ICE + ILLS_HIT, 'bolt_strikes'), (ILLS_ICE + ILLS_HIT + 1, 'ice_bursts'), (21, 'thawing'), (27, 'ground_clear')]
    FIN_NOTE = ('at the foe hit by the heavy blow: mayhem_weapon.gd plays FX.impact there, then ILL chains (4 links) and returns: no burst radius, no field. '
                'The bolt comes in from 255 px above the foe (at a slant facing S)')

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        ills_storm(st, d, f, True, clamp((f - 20) / 7)); ier_place(st, d, s.FIN_AT, every=True); return st

    # -------------------------------------------------------------------------------------------- a light hit: the same, quick and small
    BURST = (40, 30)
    NU = 14
    BU_EVENTS = [(0, 'impact'), (3, 'leader'), (5, 'bolt_strikes'), (6, 'ice_bursts'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): FX.impact there, then the chain (4 links); no radius, no field. 40 px in front of her in the previews; the bolt comes in from 130 px above'

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        ills_storm(st, d, f, False, clamp((f - 8) / 5)); ier_place(st, d, D, every=True); return st


if __name__ != '__main__': module(IceStorm(), globals())
