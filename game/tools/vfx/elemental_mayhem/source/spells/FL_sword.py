"""FL - Burning Arc on the sword (tier 2). The kit is L_sword (Bolt), in the colours of FL: lightning that is on fire.
The current that runs up the steel burns: a white-gold thread in an amber sleeve with a violet coat, small burning arcs crackle on it, magenta whips jump off.
Every swing tears a crescent of burning air: white-gold at the leading edge, amber and ember in its body, a violet coat and an indigo rim where it trails; along its edge the bolt cracks white-gold with an amber body and a violet coat.
It tears into amber lumps, magenta rags and violet scraps.
The heavy third blow is FL's own bite (FL.py hit): a white-hot burst throws crooked forks of fire up and out, they turn into flames standing on the foe, those burn out (FL.py burning, its end).
The burnt earth is drawn as the cracks of every lightning sword, hot amber in the middle. The game draws the chain to the next foe itself.
Only the fire and the lightning are painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from L_sword import Bolt, module, scar
from E_sword import P_
from LLL import MAGV
import FL as Ff

FIREV = P_('#7c3ae8', '#ff7a1c', '#ffc83a', '#fffbe2')                  # violet coat, amber body, gold, white core
EMBER = P_('#41189c', '#7c3ae8', '#ee4a24', '#ffc83a', '#fff0b4', '#ffffff')      # the burning air as it tears and cools: dark violet, violet, ember, gold, pale gold, white


class Arc(Bolt):
    ID, NAME, TIER = 'FL', 'Burning Arc', 2
    NB = Ff.NH + Ff.NE                                                    # the bite, then the flames on the foe burn out
    BAND = P_('#24104f', '#7c3ae8', '#ee4a24', '#ff7a1c', '#ffa62e', '#ffc83a', '#fff4c8')      # indigo rim, violet coat, ember, amber, orange, gold, white-gold at the leading edge
    BLV = (.04, .10, .18, .30, .46, .66, .86)                             # the warm tones take the body of the crescent, the violet coat is a thin outer skin
    CLEAR = .90
    RIMA = 1.0                                                             # a crisp indigo outline, as in the original
    RIM = hx('#24104f')
    V, M, HZ, W_, DV = FIREV, MAGV, EMBER, hx('#fffbe2'), hx('#24104f')
    SLV, CRK = FIREV, (FIREV, MAGV)
    POOL = (255, 128, 46)
    HOT = (hx('#ee4a24'), hx('#ff7a1c'), hx('#ffc83a'), hx('#fff0b4'))   # the cracks: ember at their glowing edge -> pale gold in the middle
    LIGHT = (37, 23.0, 6, (1, 1), 5)                                       # a thick burning crescent, as in the original
    HEAVY = (46, 28.0, 8, (1, 1), 29)
    SPIN = (40, 25.0, 9, (1, 1))
    CW = 1.9
    EDGE = (2.6, 3.3, 2.9)
    NEEDLE = 1.4
    JAG = (1.3, 3.2)
    STRANDS = ((-.48, .5, 41, MAGV, False), (0.0, 1.0, 0, None, True))
    ARCS = 3
    WHIPS = 2
    FEEL = 7
    CRACK = (24, 2.0)
    FIN_R = 30
    FIN_EVENTS = [(0, 'impact'), (3, 'flames_stand'), (Ff.NH, 'burn_out'), (Ff.NH + Ff.NE - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: the bite of FL (forward, hit 0), then its flames burn out (FL burning, end). mayhem_weapon.gd plays FX.impact there on a heavy hit (two-letter key), then draws the chain to 1 more foe itself (ElementCaster.draw_arc, 72 px)'

    def finisher(s, d, f):
        """seen from behind, the foe stands right over her head on screen: there its flames burn out twice as fast, so they never linger round her head like a crown"""
        e = (f - Ff.NH) * (2 if d.away else 1)
        if f >= Ff.NH and e >= Ff.NE: return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, s.ashes, d, f)
        return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, *((Ff.hit, 0, f) if f < Ff.NH else (Ff.burning, 0, 'burning_end', e)))

    def ashes(s, d, f):
        """after the flames: only the cooling cracks of the bite (the same ones FL's scorch was turned into)"""
        st = Stage(); st.mark('impact_center', FX, FY); scar(130 + Ff.HITS[0][0], s.CRACK[0], round(s.toward(d), 2), s.CRACK[1], d.away).burn(st.ground, f, s.NB - 1, s.HOT); return st


if __name__ != '__main__': module(Arc(), globals())
