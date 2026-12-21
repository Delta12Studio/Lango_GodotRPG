"""II - Ice Fan on the sword (tier 2). The kit of I_sword, bigger and sharper: a thicker sheath of clear ice with longer barbs, and every swing throws a fan of separate plates of ice
along the arc (II's fan of lances), see-through, white-edged, with big splinters riding it that break off, tumble and shatter. mayhem_weapon.gd bursts tier-2 swords on heavy hits only:
the heavy third blow is II's own hit (II.py): thick crystals shoot up round the foe and lock him in a block, it stands, cracks white and calves in heavy slabs, snow rolls out;
the frost it leaves thaws here as the game lays its own ice field there (GROUND 'ice', radius 24)."""
from dirs import *
from E_sword import module, mine
from I_sword import Ice
import II as IIf


class Fan(Ice):
    ID, NAME, TIER = 'II', 'Ice Fan', 2
    CW = 3.4
    LIGHT = (37, 15.0, 3, (2.4, 3.2), 5)
    HEAVY = (46, 20.0, 6, (2.8, 3.8), 29)
    SPIN = (40, 17.0, 5, (2.4, 3.2))
    DROP = 3
    TEETH = .46
    FACET = 11.0
    GAP = .16
    BARBS = ((.30, 3.0), (.52, 4.2), (.74, 3.4))
    NB = IIf.NI
    FIN_R = 32
    FIN_EVENTS = [(0, 'impact'), (IIf.BREAK, 'block_breaks'), (IIf.NI - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: the hit of II (forward). mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32) and lays its own ice field there (GROUND ice, radius 24); the frost thaws here as that field takes over'

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        with s.capped(IIf, 0, d, s.FIN_AT): IIf.impact(st, 0, f)
        s.thawed(st, f, IIf.flower(), s.NB, 27); s.rime(st, d, f, s.NB, 30, 3.4); return st


if __name__ != '__main__': module(mine(Fan()), globals())
