"""IWW - Frozen Tide on the sword (tier 3). The kit of IW_sword, bigger and in the periwinkle ice of the approved IWW: a heavy sheath of water with ice barbs; every swing throws a wide crescent
of water with a white leading edge that freezes behind the blade into clear periwinkle ice with lilac rime; the drops freeze into spikes where they land.
mayhem_weapon.gd bursts tier-3 swords on every hit (keys with WW: radius 50 light, 68 heavy): a light hit slaps a small crown of water on the foe that freezes and shatters at once;
the heavy blow throws up a tall crown of water that freezes in one flash into plates of periwinkle ice, cracks across, stands and bursts into splinters on a frozen pool
(the game lays its own ice field there: GROUND 'ice', radius 51)."""
from dirs import *
from E_sword import module, mine
from W_sword import WHITE
from WWW import AQ, FOAM, RIM
from IW_sword import Freeze
import IWW as IWWf

PERI = IWWf.ICE                                                             # 8 tones, like the water's
TABLE = list(zip(AQ, PERI)) + list(zip(FOAM, IWWf.RIMEF)) + [(RIM, IWWf.INKI)]
BORNT = [(a, (PERI[5], PERI[5], PERI[6], PERI[6], WHITE, WHITE, WHITE, WHITE)[i]) for i, a in enumerate(AQ)] + [(f, WHITE) for f in FOAM]


class Tide(Freeze):
    ID, NAME, TIER = 'IWW', 'Frozen Tide', 3
    TOPCAP = {('finisher', 'S'): 0.6, ('finisher', 'SE'): 0.6, ('finisher', 'SW'): 0.5, ('burst', 'S'): 0.72, ('burst', 'SE'): 0.66, ('burst', 'SW'): 0.6}      # in front of her the crown keeps this much of its height: its body stays 6 px off her and below her feet
    ICET = [PERI[0], PERI[2], PERI[3], PERI[4], PERI[5], PERI[6]]
    TABLE = TABLE
    BORNT = BORNT
    CHIPT = PERI
    POOLT = [PERI[2], PERI[3], PERI[4], PERI[5], PERI[6]]
    FZ = (1.6, 1.2, .88)
    CW = 4.0
    LIGHT = (41, 19.0, 2, (2.6, 3.2), 5)
    HEAVY = (50, 25.0, 4, (3.0, 3.8), 29)
    SPIN = (43, 20.0, 4, (2.6, 3.2))
    DROP = 4
    NDROPS = (11, 16)
    BARBS = ((.32, 3.2), (.54, 4.2), (.76, 3.4))
    STREAKS = ((-.40, .075, 0, .95), (-.10, .05, 2.1, .80), (-.62, .05, 1.1, .85))
    CROWN = (18, 40, 1.52)
    NB = 18
    FIN_AT = 50
    FIN_R = 68
    FIN_EVENTS = [(0, 'impact'), (4, 'freeze'), (11, 'ice_breaks'), (17, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 + 12 for WW = 68 heavy) and lays its own ice field on heavy hits (GROUND ice, radius 51); the frozen pool melts here as that field takes over'
    BURST = (40, 50)
    NU = 12
    BU_CROWN = (12, 28, .80)
    BU_EVENTS = [(0, 'impact'), (3, 'freeze'), (7, 'ice_breaks'), (11, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 + 12 for WW = 50 light, no ice field; 40 px in front of her in the previews'

    def cracks(s, st, f, R, froze):
        """white-edged cracks run across the frozen crown from its foot"""
        k = clamp((f - froze - 1) / 3.0)
        if k <= 0: return
        r = np.random.default_rng(77)
        for lay in (st.back, st.front):
            on = lay.on() & ~(lay.a[..., :3] == np.uint8(IWWf.INKI)).all(-1)
            for j in range(7):
                a = -math.pi / 2 + r.uniform(-1.2, 1.2); x, y = FX + r.uniform(-R * .5, R * .5), FY - r.uniform(2, 8); L = r.uniform(.5, 1.0) * R * 1.6 * k
                for i in range(int(L)):
                    a += r.normal(0, .25); x += math.cos(a); y += math.sin(a) * .9; xi, yi = int(round(x)), int(round(y))
                    if 0 <= xi < W - 1 and 0 <= yi < H and on[yi, xi]: lay.a[yi, xi, :3] = PERI[1]; lay.a[yi, xi, 3] = 255; (on[yi, xi + 1] and lay.a.__setitem__((yi, xi + 1), (*PERI[7], 255)))

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f == 0: st.debris.disc(FX, FY - 2, 8, 5, s.PAL[5]); st.debris.disc(FX, FY - 2, 4.2, 2.6, s.PAL[6])
        s.frozencrown(st, d, f, *s.CROWN, s.NB, 4, 11, chips=20); return st

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        if f == 0: st.debris.disc(FX, FY - 2, 5, 3, s.PAL[5]); st.debris.disc(FX, FY - 2, 2.6, 1.6, s.PAL[6])
        s.frozencrown(st, d, f, *s.BU_CROWN, s.NU, 3, 7, quick=1.3, chips=11); return st


if __name__ != '__main__': module(mine(Tide()), globals())
