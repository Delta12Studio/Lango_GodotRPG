"""IIW - Deep Frost on the sword (tier 3). The kit of I_sword in the sapphire ice and periwinkle gale of the approved IIW: a thick sheath of deep blue ice with white edges and barbs;
every swing throws the widest crescent of sapphire ice cut by slanting white lines like the barbs of frost feathers, see-through, white teeth on its leading edge, splinters riding it,
and a gale of driven snow tears off its tail. mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit throws up I's shard of ice at the foe (radius 38) in sapphire;
the heavy blow locks the foe in II's block of thick crystals in sapphire with a heavier bank of snow and a fan of great faceted ice blades behind it (radius 56; the game lays its own ice field there: GROUND 'ice', radius 42), it calves and thaws."""
from dirs import *
import cv2
from E_sword import module, P_, mine
from I_sword import Ice, recolor, WHITE
from III import TONE, MIST, SHEET, Blade
from I import blades
import I as If
import II as IIf

DEEP8 = P_('#0f1448', '#1b2a78', '#2f55b8', '#4468d0', '#8db6f2', '#cfe4fd', '#f4faff', '#ffffff')
HAZE = P_('#6478c8', '#a2b6ea', '#dbe6fd', '#ffffff')
RIMEG = P_('#4f63b4', '#7d93dc', '#a5baf1', '#cfdcfa', '#f7faff')
SWAP = list(zip(TONE, DEEP8)) + list(zip(MIST, HAZE)) + list(zip(SHEET, RIMEG))


class DeepFrost(Ice):
    ID, NAME, TIER = 'IIW', 'Deep Frost', 3
    TN = DEEP8
    COAT = [DEEP8[1], DEEP8[2], DEEP8[3], DEEP8[4], DEEP8[5], DEEP8[6]]
    SEAM = (DEEP8[3], DEEP8[4], DEEP8[5], DEEP8[6], WHITE)
    BAND = [DEEP8[1], DEEP8[2], DEEP8[3], DEEP8[4], DEEP8[5], DEEP8[6], WHITE]
    UNDER = [DEEP8[0], DEEP8[1]]
    RIM = hx('#0b0f3a')
    OUTL = hx('#0b0f3a')
    GRAIN = (DEEP8[5], DEEP8[6], WHITE, HAZE[1])
    STREAM = (DEEP8[1], DEEP8[4], DEEP8[5], WHITE)
    CW = 4.0
    LIGHT = (41, 19.0, 3, (2.6, 3.4), 5)
    HEAVY = (50, 25.0, 6, (3.0, 4.0), 29)
    SPIN = (43, 20.0, 5, (2.6, 3.4))
    DROP = 4
    TEETH = .46
    FACET = 7.0
    SLANT = 2.6
    BARBS = ((.28, 3.4), (.50, 4.6), (.72, 3.8))
    DUST, DUSTALL = .9, True
    DUSTC = tuple(HAZE)
    NB = IIf.NI
    FIN_AT = 50
    FIN_R = 56
    FIN_EVENTS = [(0, 'impact'), (IIf.BREAK, 'block_breaks'), (IIf.NI - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own ice field on heavy hits (GROUND ice, radius 42); the frost thaws here as that field takes over'
    BURST = (40, 38)
    NU = If.NI
    BU_EVENTS = [(0, 'impact'), (If.BREAK, 'shard_breaks'), (If.NI - 1, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no ice field; 40 px in front of her in the previews'

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); 
        s.fan(st, d, f)
        with s.capped(IIf, 1, d, s.FIN_AT): IIf.impact(st, 1, f)
        s.thawed(st, f, IIf.flower(), s.NB, 27); s.gale(st, f, 1.0); recolor(st, SWAP); s.rime(st, d, f, s.NB, 36, 4.2); return st

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D); If.impact(st, d, f); s.thawed(st, f, If.flower(), s.NU, 17)
        s.gale(st, f, .6); recolor(st, SWAP); s.rime(st, d, f, s.NU, 22, 2.4); return st

    # the fan of great ice blades behind the block: dx, dy, length, half width, lean, tip, dark, born. Uneven: no two alike, the tallest off the middle
    FAN = ((-21, -11, 40, 4.6, -.90, .13, 1, 1), (-12, -14, 58, 5.8, -.50, .11, 0, 1), (-1, -16, 50, 5.0, -.16, .15, 1, 2), (10, -15, 66, 6.2, .26, .10, 0, 1), (21, -11, 34, 4.2, .70, .17, 1, 2))

    def fanblades(s, d):
        """faceted blades of clear and dark sapphire ice, a light face and a dark face, sharp tips; they lean away from her a little and calve with the block"""
        k = (d.name, s.ASIDE)
        if k not in s._fans:
            r = np.random.default_rng(57); B = []
            for i, row in enumerate(s.capblades(s.FAN, d, s.FIN_AT)):
                dx, dy, L, w, lean, tip, dim, t0 = row; b = Blade(FX + dx, FY + dy, L, w, lean + .22 * d.dx, tip=tip, seed=140 + 17 * i, t0=t0, t1=IIf.BREAK + (1, 0, 2, 1, 2)[i], sides=5 + i % 2, tilt=.30, dim=dim, hit=1.12)
                if L > 20: b.shards(3 if L > 44 else 2, (8 * math.sin(lean), 0), r, side=1.8, g=3.0, up=(0, 3), spin=.22, floor=(-2 + dy * .3, 6 + dy * .4))
                B.append(b)
            s._fans[k] = B
        return s._fans[k]

    _fans = {}

    def fan(s, st, d, f):
        """the blades shoot up behind the block (drawn first: the block stands in front of them), stand, crack and calve when it breaks"""
        items = []; blades(st, s.fanblades(d), f, s.NB, items, crack=3, melt=4.5); depth(items)

    def gale(st_, st, f, k):
        """driven snow that blows out low round the hit and thins"""
        from I import snowburst
        items = snowburst(st, f, [(0, int(18 * k), 8, 8, 30 * k + 6, (2.4, 5.6 * k + 1), 7, (0, 0)), (3, int(12 * k), 8, 10, 34 * k + 6, (2.0, 4.6 * k + 1), 10, (0, 0))], 900, 14); depth(items)


if __name__ != '__main__': module(mine(DeepFrost()), globals())
