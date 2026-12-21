"""EE - Big Rock on the sword (tier 2). The kit of E_sword in the warm ochre rock of the approved EE.
Big stones are torn out of the ground and pack onto the steel: a thick, knobbly rock blade with gold seams. Every swing drags a heavy slab of ochre earth with big stones riding it, which fly off and crumble.
The heavy third blow (the only burst of a tier-2 sword in mayhem_weapon.gd) smashes a bowl into the ground: a ring of broken plates is levered up round it, earth jets, dust rolls out, chunks fall back, the plates sink again."""
from dirs import *
from E_sword import Sword, module, P_, CREAM, mine
from E import pit, crumbs, scatter, area_slab
from EEE import Billow, Jets, Rift, PEBS, turn, GRITC, INKY, AMB
from EE import BURNT
from FFF_sword import IMPACT


class Rock(Sword):
    ID, NAME, TIER = 'EE', 'Big Rock', 2
    HALO = 6                                                               # her outline stays clear of the heavy blow in N, NE, NW
    COAT = BURNT
    EDGE = hx('#f4d792')
    CW = 3.5
    BAND = P_('#402838', '#6a4440', '#9c6c46', '#cb9850', '#e3b468', '#f4d792', '#fff1c8')
    UNDER = P_('#231630', '#402838')
    RIM = hx('#231630')
    DROP = 3
    DUST, DUSTALL = .7, False
    RIDE = BURNT[:1] + BURNT[:5]
    STREAM = (hx('#402838'), BURNT[3], BURNT[4], BURNT[5])
    LIGHT = (37, 15.0, 3, (2.6, 3.7), 5)
    HEAVY = (46, 20.0, 5, (3.0, 4.6), 29)
    SPIN = (40, 17.0, 5, (2.6, 3.6))
    LUMPS = ((.40, .55, 1.0), (.66, .45, .85), (.86, .35, .7))              # stones packed on the back of the blade: place along it, how far out, size (x the coat width)

    def dress(s, tmp, g, t, w, T, hi):
        """big stones packed on the coat: knobs on its lit back"""
        bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
        if Lb < 5: return
        ux, uy = bx / Lb, by / Lb; nx, ny = -uy, ux
        if nx * -.6 + ny * -.8 < 0: nx, ny = -nx, -ny
        for k, (q, o, sz) in enumerate(s.LUMPS):
            if q > hi - .04: continue
            x, y = g[0] + ux * Lb * q + nx * w * o, g[1] + uy * Lb * q + ny * w * o; PEBS[(k * 3 + 1) % 8].draw(tmp, x, y, w * sz * 1.05, turn(1, .3, k * 1.7 + .4), cols=s.COAT, outline=INKY)

    # -------------------------------------------------------------------------------------------- the heavy blow
    RING = ((-150, 21, 13, 5.2, 61, .42), (-105, 23, 16, 6.0, 62, .36), (-60, 21, 12, 4.8, 63, .44), (-15, 22, 15, 5.6, 64, .40), (30, 21, 11, 4.6, 65, .48), (75, 23, 14, 5.4, 66, .40), (120, 22, 12, 5.0, 67, .46), (165, 21, 15, 5.6, 68, .38))
    RISE = (0, .1, .25, .4, .5, .6, .7, .8)                                  # the plates come up one after the other
    CHIPS = scatter(91, 10, (10, 44), (6, 30), (3.5, 7.0), (1.6, 3.2), 3)
    PIT = (7.0, 10.0, 11.5)
    FIN_R = 40
    STAR = 1.0

    def _dust(s, dn, seed=101, k=1.0, fan=2.3):
        d = Dir(dn); g = math.atan2(d.dy / K, d.dx); B = Billow(seed); J = Jets(seed + 1)
        B.add(.5, 9, FX, FY + 2, ang=(g - fan, g + fan), speed=(3.5 * k, 6 * k), size=(4.2 * k, 6.5 * k), life=(6, 9), even=True, drag=.76, rad=14 * k)
        B.add(.8, 4, FX, FY, ang=(g - 1.1, g + 1.1), speed=(3, 5), size=(4 * k, 5.5 * k), life=(5, 8), z=(2, 6), up=(.3, .8), even=True, drag=.75, rad=10 * k)
        J.add(0, 7, FX, FY, ang=(-2.7, -.45), speed=(9 * k, 16 * k), w=(2.4 * k, 4.2 * k), rx=8 * k, ry=3 * k, g=1.25, life=(3.8, 5.6), drag=.73, pour=(1.3, 2.2))
        return B, J, Rift(seed + 2, FX, FY + 1, 7, 9 * k, 40 * k, w=2.4, uneven=.55, step=6, fork=.55)

    @lru_cache(None)
    def dust(s, dn, k=1.0, seed=101, fan=2.3): return s._dust(dn, seed, k, fan)

    def slabs(s, st, k, cols, scale=1.0, x0=FX, y0=FY, sink_at=6.5, ring=None, fan=128):
        """the ring of plates levered up round the blow: up in 2 frames with an overshoot, they stand, then sink back from sink_at on"""
        g = math.degrees(math.atan2(s._d.dy / K, s._d.dx))
        for j, (a, r, h, hw, sd, lean) in enumerate(ring or s.RING):
            e = k - s.RISE[j % len(s.RISE)] * .9; a = a + g                    # the angles of the ring are taken from the way of the blow: the side toward her stays flat
            if e < 0 or abs((a - g + 180) % 360 - 180) > fan: continue
            up = float(np.interp(e, (0, 1, 2, 3), (.35, 1.12, .97, 1.0))) * (1 - clamp((k - sink_at - .25 * (j % 3)) / 3.6) ** 1.4)
            if up < .05: continue
            lay = st.back if math.sin(math.radians(a)) < 0 else st.front; area_slab(st, lay, a, r * scale, h * scale, hw * scale, sd, lean * min(1, .5 + e * .5), up, cols=cols, x0=x0, y0=y0)

    def star(s, st, k=1.0):
        for a, l in ((-.3, 13), (.9, 9), (2.2, 12), (3.4, 9), (4.6, 11)): st.debris.line([(FX, FY - 1), (FX + math.cos(a) * l * k, FY - 1 + math.sin(a) * l * k * K)], GRITC[4], 2)
        st.debris.disc(FX, FY - 1, 5 * k, 3 * k, CREAM)

    def finisher(s, d, f):
        """frame 0 = the rock blade hits the ground: a star of sand, the floor breaks into a bowl, a ring of plates is levered up round it, earth jets, dust rolls out low, chunks fall back; the plates sink, the bowl fills"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); B, J, C = s.dust(d.name); k = clamp((f - 8) / 3.5)
        pit(st, s.PIT[min(f, 2)], 16, rift=C, crack=(.4, .8, 1)[min(f, 2)], seed=17, fill=.85 * k, fade=1 - k ** 1.5, size=(2.2, 4.6))
        if f == 0: s.star(st, s.STAR)
        s._d = d; s.slabs(st, f, s.COAT)
        crumbs(st, st.debris, d, f - .2, s.CHIPS, sink=clamp((f - 8) / 3.5), z0=8, g=2.4, cols=s.COAT)
        B.draw(st.back, f + .4, y1=FY - 1); J.draw(st.back, f + .3, y1=FY - 1); J.draw(st.dissipate, f + .3, y0=FY - 1); B.draw(st.dissipate, f + .4, y0=FY - 1); return st

    FIN_EVENTS = [(0, 'impact'), (2, 'plates_up'), (7, 'plates_sink'), (11, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (FX.impact major)'


if __name__ != '__main__': module(mine(Rock()), globals())
