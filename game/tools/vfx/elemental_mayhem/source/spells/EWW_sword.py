"""EWW - Swamp Rock on the sword (tier 3). The kit of EW_sword in the olive clay and teal swamp water of the approved EWW.
The steel wears a skin of olive bog clay with bark and stone stuck in it; teal water gleams on it and drips off. Every swing slings the widest slab of clay with a running teal water edge;
fat drops tear off and splat. mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit throws a small crown of clay at the foe (radius 38) that soaks away; the heavy blow throws
a big crown and leaves a wide field of clay with teal water standing in it (the game lays its own mud field there: GROUND 'mud', radius 42), which soaks away as the game's field takes over."""
from dirs import *
from E_sword import module, P_, mine
from E import scatter, crumbs
from EW_sword import Mudder
from EWW import BOG, TEAL, ROOT
from EEW import SLATE


class Swamp(Mudder):
    ID, NAME, TIER = 'EWW', 'Swamp Rock', 3
    PAL = BOG
    STONE = ROOT[1:]
    COAT = BOG[:6]
    EDGE = TEAL[5]
    SEAM = (TEAL[1], TEAL[2], TEAL[4], TEAL[5], TEAL[6])                     # the pulse: swamp water that runs along the skin
    BAND = P_('#1f2715', '#39421a', '#5a6422', '#828a2f', '#b3b24a', '#34c9b2', '#e6fff6')     # olive clay, its leading edge running with teal water
    UNDER = P_('#11150f', '#1f2715')
    RIM = BOG[0]
    DROP = 4
    RIDE = ROOT[:1] + ROOT[:5]
    GRAIN = (BOG[3], TEAL[3], BOG[4], TEAL[4])
    STREAM = (BOG[0], BOG[3], TEAL[3], TEAL[5])
    CW = 4.0
    LIGHT = (41, 19.0, 3, (3.0, 4.2), 5)
    HEAVY = (50, 25.0, 5, (3.6, 5.2), 29)
    SPIN = (43, 20.0, 5, (3.0, 4.2))
    STONES = ((.42, .20, .62, 3), (.70, -.20, .55, 6))
    DRIPS = 3
    NDROPS = (8, 12)
    SPLASH = 2.2
    FIN_AT = 50
    FIN_R = 42
    CHIPS = scatter(103, 8, (10, 40), (6, 28), (3.5, 7.0), (2.0, 3.4), 3)
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy, +12 for WW keys) and lays its own mud field on heavy hits (GROUND mud, radius 42); this splash soaks away as that field takes over'

    BURST = (40, 38)
    NU = 10
    BU_EVENTS = [(0, 'impact'), (2, 'crown_full'), (9, 'soaked_away')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light (+12 for WW keys), no mud field; 40 px in front of her in the previews'
    BU_CHIPS = scatter(102, 4, (8, 26), (5, 18), (3.0, 5.0), (1.6, 2.6), 1)

    def gloss(s, tmp, G, T):
        """wet light on the clay, and the water edge: the brightest steps are teal already"""
        Mudder.gloss(s, tmp, G, T)

    def splash(s, st, d, f, k=1.0, stay=True, seed=0, life=12):
        """the clay splash, and teal water that seeps up in the hollows of the field and stands there"""
        Mudder.splash(s, st, d, f, k, stay, seed, life)
        if f < 2: return
        res = st.residue; on = res.a[..., 3] > 0
        if not on.any(): return
        de = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 3); w = clamp((f - 1.5) / 2.5); r = np.random.default_rng(401 + seed)
        n = np.sin((_gx - FX) * .31 + r.uniform(0, 6)) + np.sin((_gy - FY) * .55 + r.uniform(0, 6)) + .7 * np.sin((_gx + _gy) * .23 + r.uniform(0, 6))
        pool = on & (de > 3.5 * k ** .5) & (n > 1.6 - 1.2 * w); a = res.a[..., 3].copy()
        if pool.sum() < 4: return
        top = pool & ~np.roll(pool, 1, 0); res.put(pool, TEAL[3]); res.put(top, TEAL[1]); res.put(pool & np.roll(top, 1, 0), TEAL[4]); res.put(_lone_(pool & ~np.roll(pool, -1, 0) & np.roll(pool, 1, 1) & np.roll(pool, -1, 1)), TEAL[6]); res.a[..., 3] = np.where(pool, a, res.a[..., 3])

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        if f == 0: st.debris.disc(FX, FY - 1, 3, 2, TEAL[5]); st.debris.disc(FX, FY - 1, 1.6, 1.1, TEAL[6])
        s.splash(st, d, f, 1.1, False, 5, s.NU); crumbs(st, st.debris, d, f - .2, s.BU_CHIPS, sink=clamp((f - 5) / 4), z0=5, g=2.4, cols=s.STONE); return st


def _lone_(m): return m & ~np.roll(m, 1, 1)


if __name__ != '__main__': module(mine(Swamp()), globals())
