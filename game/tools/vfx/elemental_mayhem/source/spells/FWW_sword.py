"""FWW - Scalding Steam on the sword (tier 3). The kit of the steam swords (FW_sword) with the water on top: a thick skin of boiling water clings to the hot steel, steam boils off it all the time,
hot drops fall. Every swing throws a wide crescent of scalding water: white foam boils along its crest, blue water in its body, the heat glows red and orange along its lower edge;
where it tears it turns into billows of steam that swell, rise and cool, and drops of boiling water fly off it in sheets.
mayhem_weapon.gd bursts tier-3 swords on every hit, and keys with WW hit wider (+12 px) and harder (knockback 300): a light hit (slash 1, 2) brings a crown of boiling water down on the foe
that flashes into a cloud of steam; the heavy third blow brings down a towering crown of it, which bursts into a big cloud of torn, rolling grey-white steam (peach underneath while it is hot),
foam rolls out in a ring and a hot pond is left, curls of steam rising from it while it dries as the game's own steam field takes over.
Only the water and the steam are painted: no sword, no Kiana. The crowns are WWW_sword's (W_sword.crownsplash), the steam is FW_sword's (torn, rolling grey-white billows)."""
from fire8 import *
from E_sword import P_ as fwws_P, module as fwws_module
from FW_sword import (fwsw_Steam as fwws_Steam, fwsw_halves as fwws_halves, fwsw_B as fwws_B, fwsw_HOT as fwws_HOT, fwsw_RIMS as fwws_RIMS,
                      fwsw_blast as fwws_blast, fwsw_curls as fwws_curls)
from WWW import AQ as fwws_AQ, FOAM as fwws_FOAM, RIM as fwws_RIM
import WWW_sword as fwws_WS

fwws_TIDE = fwws_WS.Tide()                                                  # draws the crowns of water
fwws_RED = hx('#8c1c30')


class fwws_Scald(fwws_Steam):
    ID, NAME, TIER = 'FWW', 'Scalding Steam', 3
    NA = 12
    KA = .46
    COAT = [fwws_AQ[1], fwws_AQ[2], fwws_AQ[3], fwws_AQ[4], fwws_AQ[5], fwws_AQ[6]]            # the skin of boiling water: deep -> light
    COLD = fwws_P('#2b2a3a', '#3d3d52', '#55576e', '#71758c', '#9096aa', '#b4b9c8')                # the water has run off: bare steel
    EDGE = hx('#ffffff')
    OUTL = hx('#6e1a2c')                                                     # the heat glows round the water
    UPT = 4
    CW = 2.4
    LIGHT = (39, 13.0, 12, 5)
    HEAVY = (47, 17.0, 15, 6)
    SPINP = (41, 14.0, 13, 8)
    PAL = [fwws_RED, fwws_AQ[1], fwws_AQ[2], fwws_AQ[3], fwws_AQ[4], fwws_AQ[5], fwws_AQ[6], fwws_AQ[7]]      # rim glowing red, deep water, then lighter toward the blade
    LIPC = [fwws_RIMS[0], fwws_HOT[0], fwws_HOT[1], fwws_HOT[2], fwws_HOT[2], fwws_HOT[3], fwws_HOT[3], fwws_HOT[4]]   # the heat under it
    FOAMC = [fwws_FOAM[0], fwws_FOAM[1], fwws_FOAM[2], fwws_FOAM[2], fwws_FOAM[3], fwws_FOAM[3], fwws_FOAM[3], fwws_FOAM[3]]   # foam boiling on its crest
    LIPDROP = (2, 3)
    FOAMUP = (2, 3)
    HOT = 1.38
    PUFFS = (16, 21, 26)
    PUFF = 1.0
    NDROPS = (6, 9, 10)
    VENT = 1.35
    WARMTH = .80                                                             # one fire, two waters: the steam's underside glows a little less
    # a light hit: a crown of boiling water comes down on the foe and flashes into steam
    BURST = (40, 50)
    NU = 12
    BU_CROWN = (10.5, 23.0, .70)
    BU_EVENTS = [(0, 'impact'), (2, 'steam_bursts'), (11, 'ground_clear')]
    BU_NOTE = ('at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 + 12 for WW = 50 light, no steam field; '
               '40 px in front of her in the previews')
    # the heavy blow: a towering crown of boiling water, a big cloud of steam
    NB = 18
    FIN_AT = 50
    FIN_R = 68
    CROWN = (15.5, 34.0, 1.30)
    FIN_K = {'N': 1.20, 'NE': 1.20, 'NW': 1.20, 'E': 1.16, 'W': 1.16, 'SE': 1.02, 'SW': 1.02, 'S': .94}
    FIN_EVENTS = [(0, 'impact'), (1, 'damage_pulse'), (3, 'steam_bursts'), (9, 'crown_falls'), (17, 'ground_clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow, 50 px ahead in the previews: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 + 12 for WW = 68 heavy) and lays its own steam field '
                'on heavy hits (GROUND steam, radius 51); the hot pond here dries as that field takes over')

    def paint(s, st, sheets, d=None):
        """the water, a crest of foam that shows along its upper edge and the heat that shows along its lower edge"""
        far, near, _ = sheets[-1]; b = 1 if s._big else 0; dr, du = s.LIPDROP[b], s.FOAMUP[b]
        fwws_halves(st, (np.roll(far, dr, 0) * .9, np.roll(near, dr, 0) * .9, s.LIPC), (np.roll(far, -du, 0) * .88, np.roll(near, -du, 0) * .88, s.FOAMC),
                    *[(a, c, s.PAL) for a, c, _c in sheets], d=d)

    def steam(s, st, d, b, k, n):
        """b = frames since the water came down: the boiling water flashes into torn, rolling grey-white steam (FW_sword's blast) that leans away from her, rises and tears;
        curls of steam rise from the pond late"""
        if b >= 0: fwws_B.sb_light(st, int(b), k * .8)
        fwws_blast(st, b - .4, k, n, s.WARMTH, away=(d.dx, d.dy))
        if b >= 6: fwws_curls(st, b - n - 2, g=clamp((b - 5) / 4) * (1 - clamp((b - (n - 4)) / 4)), k=k)

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        if f == 0: st.debris.disc(FX, FY - 2, 4.6, 2.8, fwws_AQ[6]); st.debris.disc(FX, FY - 2, 2.2, 1.3, fwws_AQ[7])
        fwws_TIDE.crownsplash(st, d, f, *s.BU_CROWN, quick=1.4, dry_at=5.6); s.steam(st, d, f - 1, .62, s.NU - 1)
        fwws_B.sb_spray(st, f, 8, 47, .7, 8); return st                       # E_sword.draw hands it to halo: aside seen from behind, cut round her

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); k = s.FIN_K[d.name]
        if f == 0: st.debris.disc(FX, FY - 2, 8, 5, fwws_AQ[5]); st.debris.disc(FX, FY - 2, 4.2, 2.6, fwws_AQ[7])
        fwws_TIDE.crownsplash(st, d, f * 14 / 18, *s.CROWN, dry_at=7.4); s.steam(st, d, f - 1.5, k, s.NB)
        fwws_B.sb_spray(st, f, 10, 61, k * .95, 12); return st

    def meta(s, anim, d, phase):
        m = fwws_Steam.meta(s, anim, d, phase)
        if phase == 'infuse': m['events'] = [(1, 'water_climbs'), (6, 'steam_bursts')]
        return m


if __name__ != '__main__': fwws_module(fwws_Scald(), globals())
