"""IIE - Frozen Rock on the sword (tier 3). The kit of IE_sword in the deep glacier ice and the slate of the approved IIE.
The sheath grows icicles all along its back, a wedge of slate is wrapped in ice at its root; every swing throws the widest crescent of deep blue ice with long jagged teeth like a spray of icicles,
icicles and slate chips riding it that fly off nose first and shatter, freezing mist tearing off its tail.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) heaves a wedge of slate out of the ground at the foe and a spray of icicles bursts from it (radius 38).
The heavy third blow is IIE's own hit, made bigger (radius 56; the game lays its own ice field there, radius 42): a great wedge of slate is levered up at a slant, the crystals break up out of the ground
round it, the slate flies apart, the sheaf bursts into icicles that stick in the frozen ground (none toward her), the mist bank rolls out; the wedge cracks and sinks, the frost thaws.
Blows keep 6 px off her whole outline; behind her (N, NE, NW) they are drawn beside her (IE_sword's ier_place)."""
from dirs import *
from E_sword import module, P_
from E import area_slab
from IE_sword import IceRock, ier_patch, ier_split, ier_place, ier_crown, ier_lean, WHITE
from III import COLD as GLOW, needle3, Blade, shoot
from IE import vec, IC, ROCK, MISTC
import IIE as IIEf
import IEE as IEEf

IIES_SKIP = 1.0                                                           # radians round the way back to her in which no icicle of the spray lands


def iies_toward(d, a):
    """is the screen angle a (from the blow) pointing back at her?"""
    b = math.atan2(-d.dy, -d.dx); return abs((a - b + math.pi) % (2 * math.pi) - math.pi) < IIES_SKIP


def iies_icicles(st, d, f, melt=0.0, k_=1.0):
    """IIE's spray of icicles: they fly out on low arcs, nose first, and stick in the ground leaning outward; none lands on her side"""
    I = []
    for i, (a, D, L, w, b) in enumerate(IIEf.SPRAY):
        if iies_toward(d, a): continue
        D, L, w = D * k_, L * k_, w * k_ ** .5; k = f - b
        if k < 0: continue
        c, s = math.cos(a), math.sin(a); p = min(1, k / IIEf.FT); e = .22 + .78 * (1 - (1 - p) ** 1.5); ZF = IIEf.ZF * k_
        if p < 1:
            x, y = FX + c * D * e, FY + s * D * e * .8; z = ZF * (1 - e) + 14 * k_ * 4 * e * (1 - e); e2 = min(1, e + .1); x2, y2 = FX + c * D * e2, FY + s * D * e2 * .8; z2 = ZF * (1 - e2) + 14 * k_ * 4 * e2 * (1 - e2)
            ang = math.atan2((y2 - z2) - (y - z), x2 - x); st.shade(x, y, L * .25, L * .1)
            I.append((y, lambda x=x, y=y, z=z, ang=ang, L=L, w=w, i=i, k=k: needle3(st.debris, x, y - z, ang, L * 1.1, w * 1.05, roll=k, seed=70 + i, up=1 if k < 1 else 0, tail=.5, tip=.14, sides=5, pitch=0)))
        else:
            g = shoot(k - IIEf.FT, 1.15) * (1 - clamp((melt - .04 * (i % 4)) / .6)); x, y = FX + c * D, FY + s * D * .8
            if g * L > 2.5: B = Blade(x, y, L * 1.0, w * 1.25, c * .62, tip=.16, seed=600 + i * 5, tilt=.3 + .35 * s, hit=1.1); I.append((y, lambda B=B, g=g, y=y, j=k - IIEf.FT: (B.foot(st.at(y), g), B.draw(st.at(y), g, 2 if j < 1 else 0))))
    return I


def iies_frost(st, d, f, gone=0.0, k_=1.0):
    for i, (a, D, L, w, b) in enumerate(IIEf.SPRAY):
        k = f - b - IIEf.FT
        if k > 0 and not iies_toward(d, a): IIEf.hoar(st.ground, FX + math.cos(a) * D * k_, FY + math.sin(a) * D * k_ * .8 + 1, (5 + L * k_ * .22) * min(1, .5 + .25 * k), i * 1.7, 1 - gone)


def iies_hit(st, d, f):
    """IIE's hit without the flight that brought it (the sword brought it): white needles, the crystals break up out of the ground, the slate flies apart, the icicles burst out, the mist bank rolls"""
    A, B, P = IEEf._mist(d.name); w = (1.0, 1.0, .88, .74, .62, .52, .44, .36, .30, .25, .22, .20, .19, .18, .18, .18, .18, .18)[f]
    st.pool(FX + d.dx * 8, FY + d.dy * 8, 40 + 48 * w ** .6, GLOW, .60 * w); f < 9 and st.pool(FX, FY, 24 + 34 * w, (130, 214, 255), .30 * w)
    IEEf.sheet(st, 44 * back(clamp((f + .5) / 5), 1.4)); iies_frost(st, d, f); IIEf.crown_frost(st, d, f); A.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    lay = st.impact; x, y = FX, FY - IIEf.ZF
    if f < 4:
        for i, (b, e, L) in enumerate(IIEf.RAYS):
            v = vec(d, b, e); q = math.hypot(v[0], v[1]); L = L * (.62, 1.0, .80, .46)[f]; o = (4, 10, 28, 48)[f]
            if q > .25: needle3(lay, x + v[0] * (o + L), y + v[1] * (o + L), math.atan2(v[1], v[0]), L * q, (2.4, 2.8, 2.1, 1.4)[f], seed=50 + i, up=3, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=IC[3])
    P.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    I = IIEf.stand(st, d, f) + iies_icicles(st, d, f)
    if f > 1: I += IIEf.pieces(st, d, f - 1.2)
    return I, B


class FrozenRock(IceRock):
    ID, NAME, TIER = 'IIE', 'Frozen Rock', 3
    STONE = ROCK
    CW = 4.0
    LIGHT = (41, 19.0, 4, (3.0, 4.2), 5)
    HEAVY = (50, 25.0, 6, (3.4, 4.8), 29)
    SPIN = (43, 20.0, 5, (3.0, 4.2))
    DROP = 4
    TEETH = .64
    DEEP = 1.28
    SLANT = 2.2
    FACET = 9.0
    BARBS = ((.36, 3.8), (.52, 5.2), (.68, 4.6), (.84, 3.4))
    LUMPS = ((.22, .55, 1.05),)
    ROCKY = (0, 1, 0, 0, 1, 0, 0, 0)
    DUST, DUSTALL = .7, True
    DUSTC = tuple(MISTC[1:])

    def outer(s, seed, u, Ln, teeth):
        """the leading edge: long jagged teeth, uneven like a row of icicles"""
        z = u * Ln / 6.5 + seed * .37; fr = z - np.floor(z); saw = fr ** 1.7; jit = .6 + .4 * np.abs(np.sin(np.floor(z) * 12.99 + seed))
        return .22 + teeth * (.18 + .82 * saw * jit)

    def icicle(s, lay, x, y, L, a, k):
        """a long thin icicle: two planes, a white lit edge, an ink outline"""
        ca, sa = math.cos(a), math.sin(a); w = L * (.20 + .05 * (k % 2)); P = [(x + ca * L, y + sa * L), (x - sa * w, y + ca * w), (x - ca * L * .45, y - sa * L * .45), (x + sa * w, y - ca * w)]
        up_, dn_ = (P[0], P[3], P[2]), (P[0], P[1], P[2])
        if P[1][1] < P[3][1]: up_, dn_ = dn_, up_
        from E import facets
        B = Lay(); facets(B, [(list(up_), s.COAT, 4), (list(dn_), s.COAT, 2)], outline=s.OUTL); m = B.on(); lay.a[m] = B.a[m]

    def ride(s, lay, x, y, sz, k, th):
        if s.ROCKY[k % 8]: s.stone(lay, x, y, sz * 1.1, th, k)
        else: s.icicle(lay, x, y - sz * .3, sz * 2.0, th * .9 + k * .7, k)

    # -------------------------------------------------------------------------------------------- the heavy blow: a great wedge of slate and IIE's hit
    NB = IIEf.NI + 8
    FIN_AT = 50
    FIN_R = 56
    WEDGE = (46, 19.0, 9.0, 71, .36)                                       # px high, ground radius from the middle, half width, seed, lean outward
    FIN_EVENTS = [(0, 'impact'), (2, 'slate_flies_apart'), (10, 'wedge_cracks'), (IIEf.NI, 'pieces_at_rest'), (IIEf.NI + 7, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own ice field on heavy hits (GROUND ice, radius 42); the frost thaws here as that field takes over'

    def wedge(s, st, d, f, items, spec, sink_at, sc=1.0):
        """the wedge of slate levered up at a slant beside the crystals, on the far side of the blow, its top leaning outward; it darkens, cracks and sinks"""
        h, r, hw, sd, lean = spec; g = math.degrees(math.atan2(d.dy / K, d.dx)) + 58; e = f + .6
        up = float(np.interp(e, (0, 1, 2, 3, 4), (.25, .85, 1.10, .97, 1.0))) * (1 - clamp((f - sink_at) / 5.0) ** 1.3)
        if up > .05:
            col = s.STONE if f < sink_at - 2 else [s.STONE[0]] + list(s.STONE[:5])
            items.append((FY + math.sin(math.radians(g)) * r * sc * K - 1, lambda: area_slab(st, st.at(FY + math.sin(math.radians(g)) * r * sc * K), g, r * sc, h * sc, hw * sc, sd, lean, up, cols=col, long=1.9)))

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f < IIEf.NI:
            ier_patch(st, (6, 14, 22, 30, 36, 999)[min(f, 5)], 0.0, R_=33.); ier_split(st, clamp((f + 1) / 3.5), hot=1 if f < 8 else 0, sc=1.5)
            I, B = iies_hit(st, d, f); s.wedge(st, d, f, I, s.WEDGE, 11); depth(I); B.draw(st.dissipate, f, fire=[], smoke=MISTC, rim=None); IEEf.breath(st, f - IIEf.NI, rel=10 - IIEf.NI)
        else:
            T = f - IIEf.NI; gone = (T + 1) / 8; ier_patch(st, 999, clamp(gone * 1.2), R_=33.); ier_split(st, 1, heal=clamp(gone * 1.4), sc=1.5)
            st.pool(FX, FY, 44, GLOW, .20 * (1 - gone)); IEEf.sheet(st, 44, gone); iies_frost(st, d, 99, clamp(gone * 1.4)); IIEf.crown_frost(st, d, 99, gone)
            depth(IIEf.stand(st, d, 99, gone) + iies_icicles(st, d, 99, gone) + IIEf.pieces(st, d, 60, clamp((gone - .2) / .6))); IEEf.breath(st, T, stop=0, k=clamp(1.25 - 1.5 * gone))
        ier_place(st, d, s.FIN_AT, every=True); return st

    # -------------------------------------------------------------------------------------------- a light hit: a wedge of slate heaves up, a spray of icicles bursts out of it
    BURST = (40, 38)
    NU = 14
    BU_WEDGE = (20, 6.0, 4.4, 73, .30)
    BU_CROWN = ((-1.4, 2, 24, .1, 1), (-2.3, 6, 14, -.4, 2), (-.5, 7, 13, .46, 2), (2.5, 6, 9, -.3, 2), (.7, 6, 9, .36, 3))
    BU_EVENTS = [(0, 'impact'), (2, 'icicles_out'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no ice field; 40 px in front of her in the previews'

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D); gone = clamp((f - 9) / 4.5); t, p = ier_lean(d)
        ier_patch(st, (4, 9, 14, 19, 24, 999)[min(f, 5)], gone, R_=22.); ier_split(st, clamp((f + 1) / 3), heal=gone, hot=1 if f < 6 else 0, sc=.8)
        st.pool(FX, FY, 34, GLOW, (.5, .55, .45, .38, .3, .24, .18, .13, .09, .06, .04, .02, 0, 0)[f])
        items = iies_icicles(st, d, f + .6, clamp((f - 8) / 5), k_=.55); s.wedge(st, d, f, items, s.BU_WEDGE, 8)
        B, C = ier_crown(s.BU_CROWN, 31, 8, t, p); s.spires(st, f, items, B, s.NU); s.snow(st, f, items, k=.75, seed=560, d=d); depth(items); C.draw(st.debris, f, melt=2)
        s.flash(st, f, y0=6, k=.9); ier_place(st, d, D, every=True); return st


if __name__ != '__main__': module(FrozenRock(), globals())
