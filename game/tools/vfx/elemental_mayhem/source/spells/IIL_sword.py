"""IIL - Frost Arc on the sword (tier 3). The kit is IL_sword (Frozen), itself on L_sword (Bolt): a lance of frozen lightning.
The steel wears a thick sheath of violet glass with the current still running inside it, four crackles leap out of the ice at a time, three lilac needles jump off it.
Every swing throws a huge crescent of violet ice wrapped in a violet glow: sharp teeth, flat facets cut by white lines, a crisp indigo outline, a thick white bolt with long needle forks inside.
Every light blow that lands sets off a small freezing bite at the foe (IL.py hit, small and quick): forks, a little clump of violet crystals that goes pale, breaks and falls.
The heavy third blow is IIL's FREEZING BLAST (IIL.py hit): a cluster of tall crystals shoots up round the foe with the current in them, a ring of crystals bursts out of the ground round it (the game's 34 px),
frost runs out over the earth; the current dies, everything goes clear and pale, cracks and comes down in chunks, and the frost thaws. Its live arcs crawl along the new cracks (L_sword.Scar).
Where the blow lands behind her head (N, NE, NW) there are no crystals between the foe and her, straight behind her the clump is lopsided, and nothing comes within ROOM px of her outline.
Only the ice and the lightning are painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from L_sword import module, scar, _her
from IL_sword import Frozen, ilsx_frost
from E_sword import P_
from LLL import MAGV
from ILL import LILAC
import IL as Lf
import IIL as Lb


class Lance(Frozen):
    ID, NAME, TIER = 'IIL', 'Frost Arc', 3
    NB, NU = Lb.NI, 13                                                     # the freezing blast; the bite of a light blow (IL's hit, played quicker)
    HALO, HALOC = 3.4, P_('#2c1870', '#4e34b4')                            # a violet glow round the crescent
    ROOM = 6                                                               # px of air round her outline where the blow lands behind her
    SIDE = 1                                                               # elsewhere nothing of it lies over her
    LIGHT = (41, 19.0, 8, (1, 1), 5)
    HEAVY = (50, 25.0, 11, (1, 1), 29)
    SPIN = (43, 20.0, 12, (1, 1))
    CW = 2.3
    EDGE = (3.2, 4.1, 3.6)
    NEEDLE = 1.9
    JAG = (1.5, 3.6)
    STRANDS = ((-.46, .55, 41, LILAC, False), (0.0, 1.0, 0, None, True))
    ARCS = 4
    WHIPS = 3
    FEEL = 9
    BURST = (37, 22)
    FIN_R = 46
    CRACK = (30, 2.4)                                                      # the blast: longest crack, width
    BCRACK = (16, 1.6)                                                     # the bite of a light blow
    LOW = tuple((x, y, L * .85, w * .92, le) for x, y, L, w, le in Lb.CLU[0] if y < 8)      # seen from behind: no crystals in front of the foe
    LOWN = ((10, -8, 52, 8.2, .34), (-5, -6, 34, 6.2, .10), (23, -5, 28, 5.2, .72), (-16, 0, 15, 4.2, -.20))      # straight behind her: a lopsided clump that leans one way
    SWORD = {'N': -1, 'NE': 1, 'NW': -1}                                   # the side of her sword hand on screen, seen from behind
    SHIFT = 30                                                             # px: seen from behind the whole blast stands this far to her sword-hand side (meta: visual_offset_px)
    BSHIFT = 26                                                            # px: the same for the bite of a light blow
    HEAD = 10                                                              # px: seen from behind, open ground between her head and the nearest crystal
    NARROW = ((2, -8, 50, 7.8, .30), (-5, -5, 31, 5.6, .10), (11, -4, 27, 5.0, .62), (18, 2, 14, 3.8, .84))      # seen from behind: x toward her sword hand, narrow, every crystal leaning off to that side
    SLOP = ((14, -6, 50, 8.0, .42), (-6, -3, 30, 6.0, -.30), (27, 1, 31, 5.6, .80), (-21, 3, 16, 4.4, -.72), (4, 8, 18, 5.0, .14), (-11, 10, 11, 3.8, -.38))      # in front of her (S, SE, SW): lopsided, the tall ones lean off to one side, never a crown of equal spikes
    SMALL = ((3, -7, 24, 4.6, .12), (-8, -5, 17, 3.6, -.46), (10, -5, 14, 3.4, .56), (-3, 6, 8, 2.8, -.30))       # the bite: a little clump
    SMALLN = ((2, -7, 24, 4.6, .30), (-4, -5, 15, 3.6, .06), (9, -4, 12, 3.2, .70))                             # the bite straight behind her: lopsided
    FIN_EVENTS = [(0, 'impact'), (1, 'crystals_rise'), (Lb.BRK, 'crystals_break'), (Lb.NI - 1, 'ground_clear')]
    BU_EVENTS = [(0, 'impact'), (1, 'crystals_rise'), (6, 'crystals_break'), (12, 'ground_clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow: the freezing blast of IIL (forward, hit_1, with its ring of 34 px), its frost thaws in the last frames. '
                'mayhem_weapon.gd plays FX.impact there on every hit of a three-letter key, then draws the chain to more foes itself (ElementCaster.draw_arc, 72 px)')
    BU_NOTE = ('at the feet of the foe hit by a light blow (slash_1, slash_2): a small freezing bite (IL.py hit with a little clump, quicker). '
               'mayhem_weapon.gd plays FX.impact on every hit of a three-letter key')

    # -------------------------------------------------------------------------------------------- the heavy blow: IIL's freezing blast
    def frozen(s, d, f):
        R, w = s.CRACK; gap = round(s.toward(d), 2)
        old = Lb.veins, Lb.CLU, Lb.RING
        Lb.veins = lambda v: scar(260 + 7 * v, R, gap, w, d.away)          # its live arcs run along the new cracks
        h = (1 if d.dx > -.3 else -1); ox = s.ox(d)
        if d.away: clu = tuple((u * s.SWORD[d.name], y, L, w, le * s.SWORD[d.name]) for u, y, L, w, le in s.NARROW)      # seen from behind: narrow, leaning off to her sword hand
        else: clu = tuple((x * h, y, L, w, le * h) for x, y, L, w, le in s.SLOP) if d.dy > .3 else old[1][0]
        Lb.CLU = (s.fit(d, s.FIN_AT, clu, ox),) + old[1][1:]               # no crystal grows into her or within ROOM px of her (HEAD px of her head, seen from behind)
        Lb.RING = s.ring_fit(d, old[2], ox)                                # no ring crystals on her side
        Lb.wreck.cache_clear()
        try: st = Lb.hit(0, f)
        finally: Lb.veins, Lb.CLU, Lb.RING = old; Lb.wreck.cache_clear()
        gone = clamp((f - (s.NB - 6)) / 5.0)                               # the frost thaws in the last frames
        if gone > 0: st.ground.a[:] = 0; Lb.flower().draw(st.ground, 999, gone)
        s.aside(st, d, ox, s.FIN_AT); return st

    def aside(s, st, d, ox, at):
        """seen from behind: the whole hit moves ox px to her sword-hand side (its anchor, impact_center, stays on the foe), and nothing of it comes within HEAD px of her outline"""
        if not ox: return
        for lay in st.L.values(): lay.a[:] = np.roll(lay.a, ox, axis=1)
        if st.glow is not None: st.glow[:] = np.roll(st.glow, ox, axis=1)
        m = _her(d.body, -round(d.dx * at), -round(d.dy * at), s.HEAD)       # no frost, no crystal, no chunk within HEAD px of her
        for n, lay in st.L.items():
            if n not in ('light', 'shadow'): lay.cut(m)

    def ox(s, d, burst=False): return round((s.BSHIFT if burst else s.SHIFT) * s.SWORD[d.name]) if d.away else 0

    def meta(s, anim, d, phase):
        m = super().meta(anim, d, phase); ox = s.ox(d)
        if ox and phase == 'finisher':
            m['visual_offset_px'] = [ox, 0]; m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[ox, 0])
            m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) the blast is drawn {abs(ox)} px to her sword-hand side of the anchor (visual_offset_px), off her head line'
        bx = s.ox(d, True)
        if bx and phase == 'burst': m['visual_offset_px'] = [bx, 0]; m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) the bite is drawn {abs(bx)} px to her sword-hand side of the anchor (visual_offset_px)'
        if ox and phase in ('slash_1', 'slash_2', 'slash_3'):
            for e in m.get('events', []):
                if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') in ('finisher', 'burst'): e[2]['visual_offset_px'] = [ox if e[2]['starts_part'] == 'finisher' else bx, 0]
        return m

    def finisher(s, d, f): return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, s.frozen, d, f)

    def _into(s, d, at, x, y, L, w, le, ox=0):
        """does a crystal standing at (x, y) from the foe, L long and leaning le, come within ROOM px of her body (seen from behind: HEAD px, round, the blast drawn ox px aside)?"""
        if d.away:
            hx, hy = -d.dx * at - ox, -d.dy * at
            for t in np.linspace(0, 1, 12):
                px, py = x + math.sin(le) * L * t, y - math.cos(le) * L * t + 2
                if math.hypot(max(0, abs(px - hx) - 11 - w), max(0, (hy - 46) - py, py - (hy + 3))) < s.HEAD: return True
            return False
        hx, hy = -d.dx * at, -d.dy * at; r = s.ROOM + 2
        for t in np.linspace(0, 1, 12):
            px, py = x + math.sin(le) * L * t, y - math.cos(le) * L * t
            if abs(px - hx) < 11 + r + w and hy - 46 - r < py < hy + 3 + r: return True
        return False

    def fit(s, d, at, clu, ox=0):
        """cut the crystals that would grow into her down to size; drop the ones that would be stubs"""
        out = []
        for x, y, L, w, le in clu:
            L2 = L
            while L2 >= 8 and s._into(d, at, x, y, L2, w, le, ox): L2 -= 2
            if L2 >= 8: out.append((x, y, L2, w, le))
        return tuple(out)

    def ring_fit(s, d, ring, ox=0):
        tw = s.toward(d); a0 = math.atan2(math.sin(tw), math.cos(tw)); out = []; cone = 1.4 if d.away else 1.0
        for part in ring:
            keep = []
            for a, q, L, w in part:
                x, y = math.cos(a) * Lb.BLAST * q, math.sin(a) * Lb.BLAST * q * K
                if abs((a - a0 + math.pi) % 6.2832 - math.pi) > cone and not s._into(d, s.FIN_AT, x, y, L * 1.06, w, .62 * math.cos(a) + .08, ox): keep.append((a, q, L, w))
            out.append(tuple(keep))
        return tuple(out)

    # -------------------------------------------------------------------------------------------- a light blow that lands: a small freezing bite
    def nip(s, d, f):
        """IL's hit with a little clump, 21 pictures played in 13; its frost is small and thaws at once"""
        g = min(Lf.NI - 1, round(f * (Lf.NI - 1) / (s.NU - 1))); R, w = s.BCRACK; gap = round(s.toward(d), 2)
        old = Lf.veins, Lf.CLU, Lf.flower
        Lf.veins = lambda v: scar(300 + 7 * v, R, gap, w, d.away)
        ox = s.ox(d, True); clu = tuple((u * s.SWORD[d.name], y, L, w, le * s.SWORD[d.name]) for u, y, L, w, le in s.SMALLN) if d.away else s.SMALL
        Lf.CLU = (s.fit(d, s.BURST[0], clu, ox),) + old[1][1:]; Lf.wreck.cache_clear()
        Lf.flower = lambda v=0: ilsx_frost(d.name, 71, 13, 2, .76)                # the small frost, running out along the blow
        try: st = Lf.hit(0, g)
        finally: Lf.veins, Lf.CLU, Lf.flower = old; Lf.wreck.cache_clear()
        gone = clamp((f - (s.NU - 5)) / 4.0)
        if gone > 0: st.ground.a[:] = 0; ilsx_frost(d.name, 71, 13, 2, .76).draw(st.ground, 999, gone)
        s.aside(st, d, ox, s.BURST[0]); return st

    _rime = None

    def rime(s):
        if Lance._rime is None:
            from I import Flower
            Lance._rime = Flower(71, 13, Lf.ARMS[::2], .76)
        return Lance._rime

    def burst(s, d, f): return s.bitten(d, f, s.BURST[0], s.BCRACK, s.NU - 1, s.nip, d, f)


if __name__ != '__main__': module(Lance(), globals())
