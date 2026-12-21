"""IEE - Glacial Boulder on the sword (tier 3). The kit of IE_sword, bigger, with the spiked granite boulder of the approved IEE.
The sheath of clear ice carries three small spiked boulders of granite; every swing throws the widest crescent of ice, spiked boulders riding it that fly off, drop and break, and powder snow tears off its tail.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) sets a spiked boulder down on the foe that grows its spikes and bursts into crystals and snow (radius 38).
The heavy third blow brings down the glacial boulder itself (radius 56; the game lays its own ice field there, radius 42): white needles, it slams in, the frost and the cracks run out,
it stands a moment with all its spikes, flashes white and bursts as IEE does at the end of its roll: blocks of granite with ice in them, flying spikes, a bank of freezing mist,
spikes stuck in the frozen ground; the blocks sink and the frost thaws as the game's own field takes over. Blows behind her (N, NE, NW) are drawn beside her, clear of her outline (IE_sword's ier_place)."""
from dirs import *
from E_sword import module, P_
from IE_sword import IceRock, IER_SHIFT, ier_patch, ier_split, ier_place, ier_crown, ier_lean, WHITE
from III import COLD as GLOW, needle3
from IE import Fuse, vec, shard, IC
import IEE as IEEf

IEES_E = Dir('E')


def iees_boulder(lay, x, y, s, a=0.0, g=1.0, white=False, floor=False, z=0.0, d=IEES_E):
    """the spiked boulder of IEE at any size: (x, y) its middle (floor=False) or the ground under it"""
    IEEf.boulder(lay, d, x, y, a, z=z, s=s, g=g, white=white, floor=floor)


def iees_burst(st, d, f):
    """IEE's burst at the end of its roll, without the track it rolled (none here: the sword brought it down)"""
    A, B, P = IEEf._mist(d.name); w = (1.0, 1.0, .88, .74, .62, .52, .44, .36, .30, .25, .22, .20, .19, .18, .18, .18, .18, .18)[f]; Z = IEEf.R * IEEf._C
    st.pool(FX + d.dx * 8, FY + d.dy * 8, 44 + 50 * w ** .6, GLOW, .60 * w); f < 9 and st.pool(FX, FY, 26 + 36 * w, (130, 214, 255), .30 * w)
    IEEf.sheet(st, 46 * back(clamp((f + 2.5) / 5), 1.4)); A.draw(st.back, f, fire=[], smoke=IEEf.MISTC, rim=None)
    lay = st.impact; x, y = FX, FY - Z
    if f < 4:
        for i, (b, e, L) in enumerate(IEEf.RAYS):
            v = vec(d, b, e); q = math.hypot(v[0], v[1]); L = L * (.62, 1.0, .80, .46)[f]; o = (6, 12, 34, 58)[f]
            if q > .25: needle3(lay, x + v[0] * (o + L), y + v[1] * (o + L), math.atan2(v[1], v[0]), L * q, (2.6, 3.0, 2.3, 1.5)[f], seed=50 + i, up=3, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=IC[3])
    M = d.spin(IEEf.angle(IEEf.END + .4)) @ IEEf.BASE
    if f == 0: IEEf.boulder(lay, d, FX, FY, IEEf.angle(IEEf.END + .4), white=True)
    elif f < 3:
        r = IEEf.RB * (1.10, 1.22)[f - 1]; F_ = Fuse(x, y, 110); F_.rock(r, M, seed=5, faces=16, rime=.3)
        for o, s in IEEf.LUM: p = M @ np.array(o) * r * (1, 1.3)[f - 1]; F_.rock(r * s, M, tuple(p), seed=57, faces=11, rime=.3)
        for i, (b, e, L, wd) in enumerate(IEEf.BURST): v = vec(d, b, e); F_.ice(v * r * (.6, .84)[f - 1], v, L * (.80, .92)[f - 1], wd * (1, .92)[f - 1], i * 3 + 1, tip=.24, twist=i)
        F_.draw(lay, **(IEEf.WHITEB if f == 1 else dict(rock=IEEf.GRAN)))
    else:
        a = f - 3
        for i, (b, e, L, wd) in enumerate(IEEf.BURST):
            v = vec(d, b, e); q = L * .62 + (12 + (i * 5) % 6) * (1 - .84 ** (a + 1)) / .16; z = Z + math.sin(e) * q * .78 - .55 * a * a; l = L * .70 * (1 - clamp((a - 1 - i % 3) / 3.5)); v2 = v + np.array([0, .10 * a, 0])
            X, Y = d.P(math.cos(e) * math.cos(b) * q, math.cos(e) * math.sin(b) * q)
            if z > 1 and l > 4: st.shade(X, Y, l * .22, l * .12); shard(st.debris, X, Y - z, l, wd * .62 * (.5 + .5 * l / (L * .74)), v2, i * 3 + 1)
    P.draw(st.back, f, fire=[], smoke=IEEf.MISTC, rim=None)
    I = IEEf.stand(st, d, f)
    if f > 2: I += IEEf.blocks(st, d, f - 1.6)
    depth(I); B.draw(st.dissipate, f, fire=[], smoke=IEEf.MISTC, rim=None)


def iees_rest(st, d, T, gone):
    """what the burst leaves, going: the frozen ground, the stuck spikes melting, the blocks sinking, the mist thinning"""
    st.pool(FX, FY, 46, GLOW, .20 * (1 - gone)); IEEf.sheet(st, 46, gone)
    depth(IEEf.stand(st, d, 99, gone) + IEEf.blocks(st, d, 60, clamp((gone - .2) / .6))); IEEf.breath(st, T, stop=0, k=clamp(1.25 - 1.5 * gone))


class Glacial(IceRock):
    ID, NAME, TIER = 'IEE', 'Glacial Boulder', 3
    STONE = IEEf.GRAN
    CW = 4.2
    LIGHT = (41, 19.0, 4, (3.6, 4.8), 5)
    HEAVY = (50, 25.0, 6, (4.0, 5.4), 29)
    SPIN = (43, 20.0, 6, (3.6, 4.8))
    DROP = 4
    TEETH = .46
    BARBS = ((.48, 4.0), (.88, 3.0))
    LUMPS = ((.30, .78, 1.0), (.58, .74, .95), (.80, .62, .8))
    ROCKY = (1, 1, 0, 1, 1, 0, 1, 1)
    DUST, DUSTALL = .9, True
    DUSTC = tuple(IEEf.SNOW[1:])

    def stone(s, lay, x, y, sz, th, k, ice=True):
        """a small spiked boulder of granite"""
        iees_boulder(lay, x, y, max(.16, sz * .066), a=th * .8 + k, g=1.0 if ice else .8)

    # -------------------------------------------------------------------------------------------- the heavy blow: the glacial boulder comes down, stands, bursts
    SLAM = 6
    NB = SLAM + IEEf.NI + 8
    FIN_AT = 50
    FIN_R = 56
    FIN_EVENTS = [(0, 'impact'), (1, 'boulder_lands'), (SLAM, 'boulder_bursts'), (SLAM + IEEf.NI, 'pieces_at_rest'), (SLAM + IEEf.NI + 7, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own ice field on heavy hits (GROUND ice, radius 42); the frost thaws here as that field takes over'

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f < s.SLAM:
            ier_patch(st, (0, 14, 26, 36, 44, 999)[min(f, 5)], 0.0, R_=34.); ier_split(st, clamp(f / 3.0), hot=1, sc=1.6); st.pool(FX, FY, 50, GLOW, (.35, .6, .5, .42, .38, .36)[f])
            z = (16, 0, 0, 0, 0, 0)[f]; sz = (.86, 1.0, .97, 1.0, 1.0, 1.0)[f]; g = (.2, .55, 1.05, 1.0, 1.0, 1.0)[f]
            st.shade(FX + 2, FY + 1, 22 * sz * (1 - z / 60), 10 * sz * (1 - z / 60), .42); iees_boulder(st.at(FY), FX, FY, sz, a=.4 + .05 * f, g=g, floor=True, z=z - (0, 3, 2, 2.5, 2.5, 2.5)[f], white=f == 0, d=d)
            items = []; s.snow(st, f - 1, items, k=1.5, seed=520, d=d) if f >= 1 else None; depth(items)
            if f == 1: s.flash(st, 0, y0=4, k=1.6)
            elif f == 2: s.flash(st, 1, y0=4, k=1.6)
        elif f < s.SLAM + IEEf.NI:
            a = f - s.SLAM; ier_patch(st, 999, 0.0, R_=34.); ier_split(st, 1, hot=1 if a < 6 else 0, sc=1.6); iees_burst(st, d, a)
        else:
            T = f - s.SLAM - IEEf.NI; gone = (T + 1) / 8; ier_patch(st, 999, clamp(gone * 1.2), R_=34.); ier_split(st, 1, heal=clamp(gone * 1.4), sc=1.6); iees_rest(st, d, T, gone)
        ier_place(st, d, s.FIN_AT, every=True); return st

    # -------------------------------------------------------------------------------------------- a light hit: a spiked boulder set down on the foe, it bursts
    BURST = (40, 38)
    NU = 14
    BU_CROWN = ((-1.57, 1, 26, .0, 4), (-2.5, 6, 15, -.42, 4), (-.6, 6, 14, .44, 4), (2.4, 6, 10, -.3, 5), (.8, 6, 9, .34, 5))
    BU_EVENTS = [(0, 'impact'), (4, 'boulder_bursts'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no ice field; 40 px in front of her in the previews'

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D); gone = clamp((f - 9) / 4.5); t, p = ier_lean(d)
        ier_patch(st, (4, 9, 14, 19, 24, 999)[min(f, 5)], gone, R_=22.); ier_split(st, clamp((f + 1) / 3), heal=gone, hot=1 if f < 6 else 0, sc=.8)
        st.pool(FX, FY, 34, GLOW, (.45, .5, .45, .4, .55, .4, .3, .22, .15, .1, .06, .03, 0, 0)[f])
        items = []
        if f < 4:
            sz = (.34, .42, .44, .45)[f]; g = (.2, .7, 1.05, 1.0)[f]; items.append((FY, lambda: iees_boulder(st.at(FY), FX, FY, sz, a=.9 + .1 * f, g=g, floor=True, z=(14, 0, -1, -1)[f], white=f == 3, d=d)))
            st.shade(FX + 1, FY + 1, 10, 4.5, .4)
        B, C = ier_crown(s.BU_CROWN, 23, 9, t, p); s.spires(st, f, items, B, s.NU) if f >= 4 else None
        s.snow(st, f - 3, items, k=.8, seed=540, d=d) if f >= 3 else None; depth(items)
        if f >= 4: C.draw(st.debris, f, melt=2)
        if 3 <= f < 6: s.flash(st, f - 3, y0=7, k=.9)
        ier_place(st, d, D, every=True); return st


if __name__ != '__main__': module(Glacial(), globals())
