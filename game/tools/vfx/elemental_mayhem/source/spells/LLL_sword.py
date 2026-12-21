"""LLL - Storm on the sword (tier 3). The kit is L_sword (Bolt); here the blade carries the storm.
The sleeve is the widest of the family, four arcs crackle on it at once and three magenta needles jump off it every picture.
Every crescent is wrapped in a storm-dark glow, carries a thick white bolt with long needle forks and two strands inside, and throws a shower of sparks.
Every light blow that lands bites the foe (the game procs three-letter keys on every hit); the heavy third blow calls a strike out of the sky: LLL's pillar, leaning in from the side away from her, wavering with magenta arcs wound round it,
a white-hot crown of forks where it digs in, current that runs out over the ground and burns 4-5 cracks into it (they glow, cool and fade), stones punched out of the earth away from her that crumble back into it. The game then draws the chain to the next foes itself.
Only the lightning is painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from L_sword import Bolt, module, scar
from E_sword import P_
from LLL import VOLT, MAGV, HAZE, WHT, crown, clods, put_stones, sparks, volt, fork, PIL
import LLL as Sky
import LL as Lf2



class Storm(Bolt):
    ID, NAME, TIER = 'LLL', 'Storm', 3
    NB, NU = 16, Lf2.NH
    BAND = P_('#24104e', '#38188a', '#5226c4', '#7c40ee', '#ac74ff', '#dcb4ff', '#f8ecff')
    HALO, HALOC = 3.4, P_('#341870', '#5430a8')
    LIGHT = (41, 19.0, 8, (1, 1), 5)
    HEAVY = (50, 25.0, 11, (1, 1), 29)
    SPIN = (43, 20.0, 12, (1, 1))
    CW = 2.3
    EDGE = (3.2, 4.1, 3.6)
    NEEDLE = 1.9
    JAG = (1.5, 3.6)
    STRANDS = ((-.46, .55, 41, MAGV, False), (0.0, 1.0, 0, None, True))
    ARCS = 4
    WHIPS = 3
    FEEL = 9
    BURST = (37, 30)
    FIN_R = 40
    FIN_CRACK = (30, 2.6)                                                  # the strike: longest crack, width
    CRACK = (18, 1.8)                                                      # the bite of a light blow
    FIN_EVENTS = [(0, 'leader'), (1, 'impact'), (7, 'stones_at_rest'), (12, 'stones_sunk'), (15, 'ground_clear')]
    BU_EVENTS = [(0, 'impact'), (2, 'arcs_crawl'), (Lf2.NH - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: a pillar of LLL (forward) out of the sky. mayhem_weapon.gd plays FX.impact there on every hit of a three-letter key, then draws the chain to up to 5 more foes itself (ElementCaster.draw_arc, 72 px)'
    BU_NOTE = 'at the feet of the foe hit by a light blow (slash_1, slash_2): a small bite of LL (forks, a few small cracks). mayhem_weapon.gd plays FX.impact on every hit of a three-letter key, then draws the chain itself'

    # -------------------------------------------------------------------------------------------- the heavy blow: a strike out of the sky (its own origin: the foot of the bolt stands at FX, FY)
    def column(s, d, g, w):
        """the strokes of the pillar: a wavering trunk and two thinner ones wound round it. It leans in from the side away from her, so it never runs over her"""
        sg = (1 if d.dx > .3 else -1 if d.dx < -.3 else s.SWORD['N'] if d.away else 1); lean = 30 + 34 * max(0.0, d.dy)                          # toward the viewer the foot lies under her: lean further out
        A, B = (FX + sg * lean, FY - s.TOP), (FX, FY - 2); sd = 23
        M = fork(sd, A, B, g + 1, 6, .07, 3, .26, 1.3, .10, 0, 1); S = [fork(sd + 31 + j, (A[0] + q * w * .8, A[1]), (B[0] + q * 2, B[1]), g + 1, 6, .10, 2, .22, 1.2, .12, 0, 0) for j, q in enumerate((-1, 1))]
        return M, S

    def strike(s, st, d, f, at):
        """f = 0 a thin magenta leader feels its way down, f = 1 the white pillar hammers in, then it starves and breaks; the cracks cool and fade"""
        g = f - 1; w = s.PW; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * at, FY - d.dy * at); lay = st.impact
        tw = s.toward(d); Rt = scar(178, s.FIN_CRACK[0], round(tw, 2), s.FIN_CRACK[1], d.away)
        if g >= 0: Rt.burn(st.ground, g, s.NB - 2); Rt.crawl(st.ground, g, .42, 1.9, hold=2)
        L = (.62, .62, .42, .28, .18, .11, .06, 0, 0, 0)[min(g, 9)] if g >= 0 else .10
        st.pool(FX, FY, 62 * (1 if g >= 0 else .4), (84, 42, 255), L); st.pool(FX, FY, 34, (206, 196, 255), L * .8 if g >= 0 else 0)
        S_ = [q for q in clods(320, 6, FX, FY, g, .3, w * .6) if s.free(math.atan2((q[1] - FY) / K, q[0] - FX), tw, d) and not (d.away and abs(d.dx) < .3 and (q[0] - FX) * s.SWORD['N'] < 0)]      # no stone flies toward her (straight behind her: only out to her sword-hand side)
        sz = clamp((s.NB - 3 - g) / 4.0)                                    # once they lie still they crumble into the earth
        if sz > .3: put_stones(st, [q for q in S_ if q[1] < FY and q[2] > 0], st.impact, sz); put_stones(st, [q for q in S_ if not (q[1] < FY and q[2] > 0)], None, sz)
        M, S = s.column(d, g, w)
        if g < 0: volt(lay, M, 1.5, MAGV, hot=.6)
        else:
            k = g if g < 2 else g
            if k <= 5:
                q, c, h = Sky.QW[k], Sky.QC[k], Sky.QH[k]; prof = lambda t: np.clip(t * 3.5, .15, 1) * Sky.TRUNK(t)      # out of the sky it is a needle, it swells where it hammers in
                for j, P in enumerate(S): volt(lay, P, max(1.0, w * .26 * q), MAGV if j else VOLT, cut=c, hot=h, halo=(.6, 1.5, 2.4), end=1, seed=j + 1)
                volt(lay, M, max(1.1, w * q), cut=c, hot=h, halo=(1.0, 2.1, 3.4) if k < 3 else (.7, 1.5, 2.4), prof=prof, end=1, side=VOLT)
        crown(lay, 1, g, scale=w / PIL[1][2]); sparks(st.debris, 901, 14, FX, FY, g, .5); s.clear(st, d, at); return st

    @staticmethod
    def free(a, tw, d):
        """may a stone fly this way? never toward her; seen from behind not straight away either (that is right above her head on screen): only out to the sides"""
        q = abs((a - tw + math.pi) % 6.2832 - math.pi); return q > 1.3 and (d.dy > -.2 or q < 2.3)

    TOP = 118                                                              # px above the foot where the bolt leaves the sky
    PW = 7.0                                                               # white core of the pillar

    def finisher(s, d, f): return s.strike(Stage(), d, f, s.FIN_AT)

    # -------------------------------------------------------------------------------------------- a light blow that lands: a small bite of LL at the foe
    BITE = ((7, 22, -2.1, 6, 31, 24, 5),)

    def burst(s, d, f):
        return s.bitten(d, f, s.BURST[0], s.CRACK, s.NU - 1, Lf2.hit, 0, f, s.BITE, w=(2.4, 2.2, 1.4, .8, .5), R=(5.4, 4.6, 2.6), r=46, ns=6, light=.7)


if __name__ != '__main__': module(Storm(), globals())
