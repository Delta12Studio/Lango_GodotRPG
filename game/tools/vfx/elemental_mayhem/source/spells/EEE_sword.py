"""EEE - Boulder on the sword (tier 3). The kit of EE_sword, bigger, in the sand rock and the gold force of the approved EEE.
Boulders pack onto the steel: a huge rock blade with three gold seams that glow and pulse. Every swing tears the widest slab of earth with boulders riding it and a gold leading edge.
mayhem_weapon.gd lets EEE 'discharge': every swing reaches past the blade into a zone in front of her (radius 60 light, 84 heavy, centred at .62 of it).
So a light swing (slash 1, 2) sets off the burst part 37 px in front of her: the ground there bursts into a ring of rock spurs round a gold-lit pit.
The heavy third blow sets off the finisher 52 px in front of her: a wide bowl, a big ring of slabs, earth jets, dust, boulder chunks, all lit gold for a moment."""
from dirs import *
from E_sword import module, P_, CREAM, mine
from EE_sword import Rock
from E import pit, crumbs, scatter
from EEE import PEBS, turn, GRITC, INKY, AMB
from sim import SANDROCK

GOLD = (255, 190, 80)


class Boulder(Rock):
    ID, NAME, TIER = 'EEE', 'Boulder', 3
    COAT = SANDROCK
    EDGE = hx('#f3dca0')
    CW = 4.2
    BAND = P_('#4a3040', '#6f4c48', '#97704f', '#bd955f', '#dcb878', '#f2c35a', '#ffe48e')      # sand rock, the leading edge lit gold
    DUST, DUSTALL = 1.0, True
    UNDER = P_('#2a1b33', '#4a3040')
    RIM = hx('#2a1b33')
    DROP = 4
    RIDE = SANDROCK[:1] + SANDROCK[:5]
    STREAM = (hx('#4a3040'), SANDROCK[3], SANDROCK[4], AMB[3])
    LIGHT = (41, 19.0, 4, (3.0, 4.4), 5)
    HEAVY = (50, 25.0, 6, (3.4, 5.4), 29)
    SPIN = (43, 20.0, 6, (3.0, 4.4))
    LUMPS = ((.34, .60, 1.15), (.56, .52, 1.0), (.77, .44, .88), (.93, .25, .62))

    def coat(s, *a, **k):
        k.setdefault('seams', (.30, .55, .80)); return Rock.coat(s, *a, **k)

    # -------------------------------------------------------------------------------------------- the discharge of a light swing: spurs of rock round a gold pit, 37 px in front of her
    BURST = (37, 60)
    NU = 10
    SPURS = ((-92, 12, 9, 3.8, 71, .50), (-65, 14, 12, 4.6, 72, .44), (-20, 15, 13, 4.8, 73, .40), (25, 14, 11, 4.4, 74, .46), (70, 13, 10, 4.0, 75, .50), (92, 12, 8, 3.6, 76, .54))      # a fan that opens away from her
    BU_CHIPS = scatter(93, 7, (8, 30), (5, 22), (3.0, 5.5), (1.4, 2.6), 2)
    BU_EVENTS = [(0, 'impact'), (2, 'spurs_up'), (5, 'spurs_sink'), (9, 'ground_clear')]
    BU_NOTE = 'EEE discharges: mayhem_weapon.gd swing() puts the zone of every light swing at her feet + direction x 60 x .62 = 37 px; the burst plays there, at slash damage_start'

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D); B, J, C = s.dust(d.name, .5, 131, 1.8); k = clamp((f - 5) / 3.5)
        pit(st, (4.0, 6.0, 7.0)[min(f, 2)], 10, rift=C, crack=(.4, .8, 1)[min(f, 2)], seed=27, fill=.85 * k, fade=1 - k ** 1.5, size=(1.8, 3.6))
        if f <= 3: st.pool(FX, FY, (16, 22, 24, 20)[f], GOLD, (.55, .45, .30, .15)[f])
        if f == 0: s.star(st, .7); st.debris.disc(FX, FY - 1, 2.4, 1.6, AMB[3])
        s._d = d; s.slabs(st, f, s.COAT, ring=s.SPURS, sink_at=4.2, fan=96)
        crumbs(st, st.debris, d, f - .2, s.BU_CHIPS, sink=clamp((f - 6) / 3), z0=6, g=2.4, cols=s.COAT)
        B.draw(st.back, f + .4, y1=FY - 1); J.draw(st.back, f + .3, y1=FY - 1); J.draw(st.dissipate, f + .3, y0=FY - 1); B.draw(st.dissipate, f + .4, y0=FY - 1); return st

    # -------------------------------------------------------------------------------------------- the heavy blow: 52 px in front of her (84 x .62)
    FIN_AT = 52
    FIN_R = 60
    RING = ((-160, 27, 17, 6.4, 81, .40), (-125, 30, 22, 7.6, 82, .34), (-90, 28, 19, 7.0, 83, .38), (-55, 30, 23, 7.8, 84, .34), (-20, 27, 17, 6.4, 85, .42), (15, 29, 21, 7.4, 86, .38),
            (50, 27, 16, 6.2, 87, .44), (85, 30, 20, 7.2, 88, .38), (120, 28, 17, 6.6, 89, .42), (155, 30, 21, 7.4, 90, .36))
    RISE = (0, .1, .2, .3, .4, .5, .6, .7, .8, .9)
    CHIPS = scatter(95, 12, (12, 56), (8, 38), (4.0, 8.0), (1.8, 3.8), 4)
    PIT = (9.0, 13.0, 15.0)
    FIN_EVENTS = [(0, 'impact'), (2, 'slabs_up'), (7, 'slabs_sink'), (11, 'ground_clear')]
    FIN_NOTE = 'EEE discharges: the heavy swing puts its zone at her feet + direction x 84 x .62 = 52 px; the finisher plays there at slash_3 frame 6. mayhem_weapon.gd then plays no second burst on the foe'

    def finisher(s, d, f):
        """frame 0 = the boulder blade's force hits the ground ahead of her: a gold flash, a wide bowl, a big ring of slabs levered up, jets of earth, dust rolling out low, boulder chunks; the slabs sink, the bowl fills"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); B, J, C = s.dust(d.name, 1.3, 141, 1.9); k = clamp((f - 8) / 3.5)
        pit(st, s.PIT[min(f, 2)], 20, rift=C, crack=(.4, .8, 1)[min(f, 2)], seed=37, fill=.85 * k, fade=1 - k ** 1.5, size=(2.6, 5.4))
        if f <= 4: st.pool(FX, FY, (24, 32, 36, 32, 26)[f], GOLD, (.65, .55, .40, .25, .12)[f])
        if f == 0: s.star(st, 1.4); st.debris.disc(FX, FY - 1, 4, 2.6, AMB[3])
        s._d = d; s.slabs(st, f, s.COAT, fan=100)
        crumbs(st, st.debris, d, f - .2, s.CHIPS, sink=clamp((f - 8) / 3.5), z0=9, g=2.4, cols=s.COAT)
        B.draw(st.back, f + .4, y1=FY - 1); J.draw(st.back, f + .3, y1=FY - 1); J.draw(st.dissipate, f + .3, y0=FY - 1); B.draw(st.dissipate, f + .4, y0=FY - 1); return st


if __name__ != '__main__': module(mine(Boulder()), globals())
