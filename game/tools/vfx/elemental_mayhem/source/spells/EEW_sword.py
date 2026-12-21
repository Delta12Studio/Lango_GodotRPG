"""EEW - Mud Boulder on the sword (tier 3). The kit of EW_sword in the dark wet earth and wet slate of the approved EEW, heavier.
A thick skin of dark mud with slabs of slate stuck in it coats the steel, glossy, dripping. Every swing slings the widest slab of mud with slate riding it; many fat drops tear off and splat.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit throws a small crown of mud at the foe (radius 38), which soaks away; the heavy blow throws a big crown and leaves a wide
field of glossy mud (the game lays its own mud field there: GROUND 'mud', radius 42), with slate chunks stuck in it, that soaks away as the game's field takes over."""
from dirs import *
from E_sword import module, P_, mine
from E import scatter, crumbs
from EW_sword import Mudder
from EEW import LOAM, WETL, SLATE


class MudBoulder(Mudder):
    ID, NAME, TIER = 'EEW', 'Mud Boulder', 3
    PAL = LOAM
    STONE = SLATE
    COAT = LOAM[:6]
    EDGE = WETL[6]
    SEAM = (LOAM[1], LOAM[3], LOAM[5], WETL[6], hx('#fffdf0'))
    BAND = P_('#20161c', '#3b2721', '#5c3e2b', '#83603d', '#b48f60', '#e2c896', '#fbf1d8')
    UNDER = P_('#100b16', '#20161c')
    RIM = LOAM[0]
    DROP = 4
    RIDE = SLATE[:1] + SLATE[:5]
    GRAIN = (LOAM[2], LOAM[3], LOAM[4], LOAM[3])
    STREAM = (LOAM[0], LOAM[3], LOAM[4], LOAM[6])
    CW = 4.0
    LIGHT = (41, 19.0, 3, (3.0, 4.2), 5)
    HEAVY = (50, 25.0, 5, (3.6, 5.2), 29)
    SPIN = (43, 20.0, 5, (3.0, 4.2))
    STONES = ((.42, .20, .70, 1), (.68, -.20, .62, 4), (.88, .15, .45, 6))
    DRIPS = 3
    NDROPS = (8, 12)
    DUST, DUSTALL = 0.0, True
    SPLASH = 2.2
    FIN_AT = 50
    FIN_R = 42
    CHIPS = scatter(99, 8, (10, 40), (6, 28), (3.5, 7.0), (2.2, 3.8), 3)
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own mud field on heavy hits (GROUND mud, radius 42); this splash soaks away as that field takes over'

    BURST = (40, 38)
    NU = 10
    BU_EVENTS = [(0, 'impact'), (2, 'crown_full'), (9, 'soaked_away')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no mud field; 40 px in front of her in the previews'
    BU_CHIPS = scatter(98, 4, (8, 26), (5, 18), (3.0, 5.0), (1.6, 2.6), 1)

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        if f == 0: st.debris.disc(FX, FY - 1, 3, 2, s.PAL[5]); st.debris.disc(FX, FY - 1, 1.6, 1.1, s.PAL[6])
        s.splash(st, d, f, 1.1, False, 5, s.NU); crumbs(st, st.debris, d, f - .2, s.BU_CHIPS, sink=clamp((f - 5) / 4), z0=5, g=2.4, cols=s.STONE); return st


if __name__ != '__main__': module(mine(MudBoulder()), globals())
