"""WWW - Tidal Wave on the sword (tier 3). The kit of W_sword at its biggest: a thick skin of deep water on the steel, every swing throws the widest crescent with a crest of boiling foam
and long streaks of gloss, drops tear off in sheets. mayhem_weapon.gd discharges WWW on every swing (like EEE): the water leaves the blade and comes down ahead of her in a cone,
the middle at 62 % of the radius (60 px light: 37 px; 84 px heavy: 52 px), with a knockback of 340. A light swing brings a crown of water down there that drains away; the heavy blow a towering crown,
foam that rolls out in a ring and a wide pond (the game lays its own water field there: GROUND 'water', radius 32) that dries as the game's field takes over."""
from dirs import *
from E_sword import module, mine
from W_sword import Water


class Tide(Water):
    ID, NAME, TIER = 'WWW', 'Tidal Wave', 3
    TOPCAP = {('finisher', 'S'): 0.72, ('finisher', 'SE'): 0.66, ('finisher', 'SW'): 0.5, ('burst', 'S'): 0.55, ('burst', 'SE'): 0.45, ('burst', 'SW'): 0.5}      # in front of her the crown keeps this much of its height: its body stays 6 px off her and below her feet
    CW = 4.0
    LIGHT = (41, 19.0, 0, (2.6, 3.2), 5)
    HEAVY = (50, 25.0, 4, (3.0, 3.8), 29)
    SPIN = (43, 20.0, 4, (2.6, 3.2))
    DROP = 4
    FOAMY = .42
    DRIPS = 3
    NDROPS = (12, 18)
    STREAKS = ((-.52, .08, 0.0, .95), (-.26, .06, 2.1, .80), (-.02, .05, 4.0, .95))
    CROWN = (18.0, 40.0, 1.52)
    NB = 16
    FIN_AT = 52
    FIN_R = 84
    FIN_EVENTS = [(0, 'impact'), (2, 'crown_full'), (7, 'crown_falls'), (15, 'ground_clear')]
    FIN_NOTE = 'mayhem_weapon.gd discharges WWW: the heavy swing strikes a cone of radius 84 in front of her (dot >= .62) and sets FX.impact at 52 px along the swing; it lays its own water field there (GROUND water, radius 32); this pond dries as that field takes over'
    BURST = (37, 60)
    NU = 9
    BU_CROWN = (13.0, 30.0, .80)
    BU_EVENTS = [(0, 'impact'), (2, 'crown_full'), (8, 'drained')]
    BU_NOTE = 'mayhem_weapon.gd discharges WWW on every light swing too: a cone of radius 60 in front of her (dot >= .62), FX.impact at 37 px along the swing (offset_px); no water field on light swings, so this crown drains away'

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f == 0: st.debris.disc(FX, FY - 2, 8, 5, s.PAL[5]); st.debris.disc(FX, FY - 2, 4.2, 2.6, s.PAL[6])
        s.crownsplash(st, d, f * 14 / 16, *s.CROWN, dry_at=6.8); return st


if __name__ != '__main__': module(mine(Tide()), globals())
