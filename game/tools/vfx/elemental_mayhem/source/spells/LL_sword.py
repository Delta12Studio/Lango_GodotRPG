"""LL - Chain Lightning on the sword (tier 2). The kit is L_sword (Bolt); here it is thicker and wilder.
The sleeve on the steel is wider and crackles with three arcs at a time, and long magenta needles jump off the blade to a new place in every picture, as in LL's own bolt.
Every crescent carries two bolts: the white one with needle forks along its leading edge and a thin magenta strand inside the glowing air; more sparks fly off.
The heavy third blow is LL's own bite (LL.py, hit_1): thicker forks, deeper roots, a wider flood of light. The game then draws the chain to the next foes itself.
Only the lightning is painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from L_sword import Bolt, module
from E_sword import P_
from LLL import MAGV
import LL as Lf2


class Chain(Bolt):
    ID, NAME, TIER = 'LL', 'Chain Lightning', 2
    NB = Lf2.NH
    BAND = P_('#2a1262', '#4019a0', '#5e2cd4', '#8848f4', '#b880ff', '#e2bcff', '#f8ecff')
    LIGHT = (37, 15.0, 6, (1, 1), 5)
    HEAVY = (46, 20.0, 8, (1, 1), 29)
    SPIN = (40, 17.0, 9, (1, 1))
    CW = 1.9
    EDGE = (2.6, 3.3, 2.9)
    NEEDLE = 1.5
    JAG = (1.3, 3.3)
    STRANDS = ((-.48, .5, 41, MAGV, False), (0.0, 1.0, 0, None, True))
    ARCS = 3
    CRACK = (24, 2.0)                                                      # longest crack of the bite, width
    WHIPS = 2
    FEEL = 7
    FIN_R = 30
    LOOK = dict(Lf2.LOOK[0], r=56, light=.85)
    FIN_EVENTS = [(0, 'impact'), (2, 'arcs_crawl'), (Lf2.NH - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: the bite of LL (forward, hit_1). mayhem_weapon.gd plays FX.impact there on a heavy hit, then draws the chain to up to 2 more foes itself (ElementCaster.draw_arc, 72 px)'

    def finisher(s, d, f):
        return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, Lf2.hit, 0, f, Lf2.HITS, **s.LOOK)


if __name__ != '__main__': module(Chain(), globals())
