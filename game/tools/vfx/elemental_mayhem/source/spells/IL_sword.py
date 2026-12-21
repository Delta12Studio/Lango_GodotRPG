"""IL - Freezing Arc on the sword (tier 2). The kit is L_sword (Bolt); here the current freezes.
The steel wears a sheath of violet glass with the current still running inside it (a thin white-violet core, small crackles leap out of the ice); it grows up the steel from the grip.
Every swing throws a crescent of violet ice: sharp teeth on its leading edge, flat facets cut by white lines, a crisp indigo outline, the bolt still burning inside.
The heavy third blow is IL's own hit (IL.py, hit_1): a burst of forks, a cluster of violet crystals shoots up round the foe with the current in them, frost spreads on the ground;
the current dies, the crystals go pale and clear, break and come down in chunks, and the frost thaws. Its live arcs crawl along the new cracks (L_sword.Scar), never round her.
At the end the sheath goes pale blue, cracks and falls off in splinters (no current left in it).
Only the ice and the lightning are painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from L_sword import Bolt, module, scar, _her
from E_sword import Sword, P_
from I_sword import Ice, WHITE
from LLL import VOLT, MAGV
from ILL import LIVE, LILAC
from III import TONE
import IL as Lf


@lru_cache(None)
def ilsx_frost(dn, seed=89, R=23, step=1, fill=.78):
    """IL's flower of frost (I.Flower), its arms running out along the blow: a fifth longer ahead of the hit, a fifth shorter on her side, so every direction has its own frost"""
    from I import Flower
    d = Dir(dn); a0 = math.atan2(d.dy / K, d.dx); return Flower(seed, R, tuple((a, l * (1 + .2 * math.cos(a - a0))) for a, l in Lf.ARMS[::step]), fill)


class Frozen(Bolt):
    ID, NAME, TIER = 'IL', 'Freezing Arc', 2
    NB = Lf.NI
    # the crescent: violet ice
    BAND = P_('#1f1268', '#4e39c9', '#7364ea', '#a59cfb', '#cbb8ff', '#e9e4ff', '#ffffff')
    BLV = (.05, .17, .30, .45, .60, .76, .90)
    CLEAR = .86
    RIM = hx('#140c40')
    RIMA = 1.0
    TEETH = .30
    outer = Ice.outer                                                      # sharp teeth on the leading edge
    retone = Ice.retone                                                    # flat facets, white lines between them
    FACET, SLANT, DEEP, GAP = 11.0, 1.0, 1.05, 0.0
    LIGHT = (37, 15.0, 6, (1, 1), 5)
    HEAVY = (46, 20.0, 8, (1, 1), 29)
    SPIN = (40, 17.0, 9, (1, 1))
    EDGE = (2.2, 2.8, 2.5)
    STRANDS = ((0.0, 1.0, 0, None, True),)
    NEEDLE = 1.2
    JAG = (1.2, 3.0)
    POOL = (84, 42, 255)
    # the sheath of violet glass on the steel
    CW = 1.9
    CRUST, CORE = 1.45, .55                                                # sheath and current core, times the width the kit asks for
    COAT = list(LIVE)                                                      # 6 tones: deep -> pale
    COLD = [TONE[1], TONE[2], TONE[3], TONE[4], TONE[5], TONE[6]]          # the sheath once the current has died: clear blue ice
    UPT = 3
    OUTL = hx('#140c40')
    LIT = WHITE                                                            # the lit edge of the sheath
    SEAM = P_('#4e39c9', '#7364ea', '#a59cfb', '#e9e4ff', '#ffffff')       # its facet lines that flash
    BARBS = Ice.BARBS
    GRAIN = (TONE[5], TONE[6], WHITE, TONE[4])
    TN = TONE
    dress = Ice.dress
    shard = Ice.shard
    piece = Ice.piece
    ARCS = 2
    CRK = (VOLT, VOLT)                                                     # violet crackles, no magenta: the ice is violet and lilac
    VEIN = LILAC[2]                                                        # the current inside the glass: one pale lilac vein
    M = LILAC                                                              # side arcs, needles and feelers in IL's own lilac
    WHIPS = 1
    FEEL = 6
    CRACK = (22, 1.9)
    FIN_R = 30
    FIN_EVENTS = [(0, 'impact'), (1, 'crystals_rise'), (Lf.BRK, 'crystals_break'), (Lf.NI - 1, 'ground_clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow: the hit of IL (forward, hit_1), its frost thaws in the last frames. '
                'mayhem_weapon.gd plays FX.impact there on a heavy hit, then draws the chain to 1 more foe itself (ElementCaster.draw_arc, 72 px)')

    # -------------------------------------------------------------------------------------------- the sheath with the current inside
    def crust(s, lay, g, t, w, lo, hi, seed, body, T, crack, cols, pulse=None):
        """Sword.coat in violet glass (its lit-edge colour is LIT here: EDGE is the kit's bolt width). pulse: in a loop the seams flash in steps of 6 frames"""
        s.__dict__['EDGE'] = s.LIT
        try: Sword.coat(s, lay, g, t, w, lo, hi, seed=seed, body=body, crack=crack, T=T, cols=cols, pulse=pulse)
        finally: del s.__dict__['EDGE']

    def sleeve(s, lay, g, t, w, lo=0.0, hi=1.0, T=0.0, body=None, hot=1.0, arcs=None, seed=3, N=None, rel=None, stop=None, life=(1.6, 2.8), cols=None, crack=0.0, ice=None):
        """the glass first; then the current: inside the glass only its white-violet core shows, outside it the crackles that leap out"""
        C = Lay(); s.crust(C, g, t, w * s.CRUST, lo, hi, seed, body, T, crack, ice or s.COAT, int(round(T)) % 6 if N else None); B = Lay()
        if not crack: Bolt.sleeve(s, B, g, t, w * s.CORE, lo, hi, T, body, hot, arcs, seed, N, rel, stop, life, cols)
        inside = C.on(); hot = B.on() & np.isin(keys(B.a[..., :3]), [key_(c) for c in (VOLT[2], VOLT[3], WHITE)])
        m = C.on(); lay.a[m] = C.a[m]; m = B.on() & ~inside; lay.a[m] = B.a[m]
        m = hot & inside; lay.a[..., :3][m] = s.VEIN; lay.a[..., 3][m] = 255  # inside the glass the current is one violet vein

    def onblade(s, st, g, t, w, back, body, **k):
        s.sleeve(st.cast_back if back else st.cast, g, t, w, body=body, T=k.get('T', 0.0), seed=k.get('seed', 3), hi=k.get('hi', 1.0), crack=k.get('crack', 0.0), ice=k.get('cols'))

    def expire(s, d, f):
        """no more current comes: the glass goes clear and blue, cracks run over it, it breaks from the point to the grip into splinters that fall and shatter"""
        s.__dict__['COAT'] = s.COLD
        try: return Sword.expire(s, d, f)
        finally: del s.__dict__['COAT']

    # -------------------------------------------------------------------------------------------- the heavy blow: IL's own hit at the foe
    def frozen(s, d, f):
        R, w = s.CRACK; gap = round(s.toward(d), 2); old = Lf.veins
        Lf.veins = lambda v: scar(260 + 7 * v, R, gap, w, d.away)          # its live arcs run along the new cracks
        clu, fl = Lf.CLU, Lf.flower; Lf.flower = lambda v=0: ilsx_frost(d.name)        # its frost runs out along the blow
        h = s.SWORD.get(d.name, 1) if s.ox(d) else 1
        if d.away: Lf.CLU = (tuple((x * h, y, L, w, le * h) for x, y, L, w, le in s.LOWN) if abs(d.dx) < .3 else s.LOW,) + clu[1:]; Lf.wreck.cache_clear()     # seen from behind: no low crystals in front of the foe, they would sit round her head; the clump leans off to her sword hand
        try: st = Lf.hit(0, f)
        finally:
            Lf.veins, Lf.CLU, Lf.flower = old, clu, fl
            if d.away: Lf.wreck.cache_clear()
        if d.away and not s.ox(d):                                         # and the ice keeps a little air round her outline (a hit drawn aside: see aside)
            m = _her(d.body, -round(d.dx * s.FIN_AT), -round(d.dy * s.FIN_AT), s.AIR)
            for n in ('back', 'front', 'impact', 'trail', 'projectile', 'cast', 'debris', 'dissipate'):
                if n in st.L: st.L[n].cut(m)
        gone = clamp((f - (s.NB - 6)) / 5.0)                               # the frost thaws in the last frames
        if gone > 0: st.ground.a[:] = 0; ilsx_frost(d.name).draw(st.ground, 999, gone)
        return st

    LOW = tuple((x, y, L * .85, w * .92, le) for x, y, L, w, le in Lf.CLU[0] if y < 8)
    LOWN = ((9, -7, 42, 7.0, .34), (-5, -5, 29, 5.6, .10), (21, -4, 24, 4.8, .70), (-15, 0, 13, 3.8, -.20))      # straight behind her: a lopsided clump that leans one way, never a fan round her head
    AIR = 3

    def finisher(s, d, f): return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, s.frozen, d, f)

    def halves(s, st, *sheets, d=None, speck=6, T=0.0):
        """a swing toward the left of the screen gets its own bolt in the crescent, not the mirror image of the one toward the right (IL only)"""
        g = getattr(s, '_geo', None)
        if type(s) is Frozen and d is not None and d.dx < -.1 and g is not None: s._geo = g[:10] + (g[10] + 101,) + g[11:]
        return super().halves(st, *sheets, d=d, speck=speck, T=T)


def key_(c): return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])
def keys(a): a = a.astype(np.int32); return (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]


if __name__ != '__main__': module(Frozen(), globals())
