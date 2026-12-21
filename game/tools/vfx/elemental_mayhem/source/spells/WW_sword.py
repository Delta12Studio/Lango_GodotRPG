"""WW - Strong Jet on the sword (tier 2). The kit of W_sword, heavier and under pressure: a thicker skin of water runs along the steel, every swing throws a wider crescent with boiling white foam
on its leading edge and long streaks of gloss, more and fatter drops. mayhem_weapon.gd bursts tier-2 swords on heavy hits only: the heavy third blow brings a big crown of water down on the foe
(zone radius 44 with WW's knockback), foam rolls out round its foot, and it leaves a wide shallow pond (the game lays its own water field there: GROUND 'water', radius 33) that dries as the game's field takes over."""
from dirs import *
from E_sword import module, mine
from W_sword import Water


class Jet(Water):
    ID, NAME, TIER = 'WW', 'Strong Jet', 2
    TOPCAP = {('finisher', 'S'): 0.85, ('finisher', 'SE'): 0.78, ('finisher', 'SW'): 0.6}      # in front of her the crown keeps this much of its height: its body stays 6 px off her and below her feet
    CW = 3.4
    LIGHT = (37, 15.0, 0, (2.4, 3.0), 5)
    HEAVY = (46, 20.0, 3, (2.8, 3.4), 29)
    SPIN = (40, 17.0, 3, (2.4, 3.0))
    DROP = 3
    FOAMY = .26
    DRIPS = 3
    NDROPS = (9, 14)
    STREAKS = ((-.48, .075, 0.0, .95), (-.20, .055, 2.1, .80), (.02, .05, 4.0, .95))
    CROWN = (14.5, 33.0, 1.55)
    NB = 16
    FIN_R = 44
    FIN_EVENTS = [(0, 'impact'), (2, 'crown_full'), (7, 'crown_falls'), (15, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32 + 12 for WW keys, knockback 300) and lays its own water field there (GROUND water, radius 33); this pond dries as that field takes over'

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f == 0: st.debris.disc(FX, FY - 2, 6.5, 4, s.PAL[5]); st.debris.disc(FX, FY - 2, 3.4, 2.1, s.PAL[6])
        s.crownsplash(st, d, f * 14 / 16, *s.CROWN, dry_at=6.8); return st


if __name__ != '__main__': module(mine(Jet()), globals())
