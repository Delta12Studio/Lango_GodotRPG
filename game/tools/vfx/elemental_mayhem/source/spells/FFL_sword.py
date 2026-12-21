"""FFL - Blazing Arc on the sword (tier 3). The kit is FL_sword (Arc), itself on L_sword (Bolt): a river of plasma on the steel.
The steel burns in a fat sleeve of white-gold fire with an amber body and a violet coat; four burning arcs crackle on it, three violet needles jump off it.
Every swing throws a huge crescent of plasma: white-gold through most of its body, an amber band, a violet coat and an indigo rim, wrapped in a dark ember glow,
a thick white-gold bolt with long needle forks along its edge and a violet strand inside.
Every light blow that lands sets off a small bite of FFL at the foe (FFL.py hit): a white-hot knot throws forks of fire, never toward her; they turn to flames and tear off.
The heavy third blow BLASTS the foe (FFL.py blast): the husk swells and splits in two blazing halves with a tree of lightning in the gap, tall tongues stand on the spot,
then the small fires that stay burn down (FFL.py burning, its end). The burnt earth is drawn as the cracks of every lightning sword, hot amber in the middle; no dark patch.
Where the blow lands behind her head (N, NE, NW) nothing of it comes within ROOM px of her outline and the fires burn out twice as fast.
Only the fire and the lightning are painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from L_sword import module, scar
from FL_sword import Arc
from E_sword import P_
from LLL import MAGV
import FFL as Fb


class Blaze(Arc):
    ID, NAME, TIER = 'FFL', 'Blazing Arc', 3
    NB, NU = Fb.NX + Fb.NE, Fb.NH                                          # the blast, then its fires burn out; the bite of a light blow
    BAND = P_('#24104f', '#7c3ae8', '#ff7a1c', '#ffa62e', '#ffc83a', '#fff0b4', '#fffbe2')      # indigo rim, violet coat, amber, orange, gold, pale gold, white-gold
    BLV = (.04, .10, .17, .25, .35, .48, .64)                             # hotter than FL: white-gold takes most of the body
    HALO, HALOC = 3.4, P_('#5a2470', '#c4562c')                            # an ember glow round the crescent: violet outside, amber inside
    ROOM = 6                                                               # px of air round her outline where the blow lands behind her
    SIDE = 1                                                               # elsewhere nothing of it lies over her
    BIG = .88                                                              # size of the blast
    LIGHT = (41, 27.0, 8, (1, 1), 5)
    HEAVY = (50, 33.0, 11, (1, 1), 29)
    SPIN = (43, 29.0, 12, (1, 1))
    CW = 2.3
    EDGE = (3.2, 4.1, 3.6)
    NEEDLE = 1.9
    JAG = (1.5, 3.6)
    STRANDS = ((-.46, .55, 41, MAGV, False), (0.0, 1.0, 0, None, True))
    ARCS = 4
    WHIPS = 3
    FEEL = 9
    BURST = (37, 26)
    FIN_R = 44
    CRACK = (30, 2.6)                                                      # the blast: longest crack, width
    BIGU = .62                                                             # size of the bite of a light blow
    FIN_EVENTS = [(0, 'impact'), (2, 'husk_splits'), (4, 'flames_stand'), (Fb.NX, 'burn_out'), (Fb.NX + Fb.NE - 1, 'ground_clear')]
    BU_EVENTS = [(0, 'impact'), (3, 'flames_tear'), (Fb.NH - 1, 'clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow: the blast of FFL (forward), then its small fires burn out (FFL burning, end). '
                'mayhem_weapon.gd plays FX.impact there on every hit of a three-letter key, draws the chain to 1 more foe itself (ElementCaster.draw_arc, 72 px) and lays its own zone (ElementCaster.zone)')
    BU_NOTE = ('at the feet of the foe hit by a light blow (slash_1, slash_2): a small bite of FFL (hit 0, its forks never fly toward her). '
               'mayhem_weapon.gd plays FX.impact on every hit of a three-letter key')

    # -------------------------------------------------------------------------------------------- the heavy blow: FFL's blast at the foe
    def blaze(s, d, f):
        """FFL's blast, its fires burn out after it. The half of the husk that is taller leans away from her. Its burnt branches become the new cracks, its burnt patch is left out"""
        R, w = s.CRACK; Rt = scar(58, R, round(s.toward(d), 2), w, d.away); i = 1 if d.dx > .3 else 0
        old = Fb.scar, Fb.char
        Fb.scar = lambda st, rt, u, heat, fade=0.0: Rt.burn(st.ground, f, s.NB - 2, s.HOT)
        Fb.char = lambda *a, **k: None
        try:
            if f < Fb.NX: st = s.blast(d, i, f)
            else: st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - Fb.ZB); Rt.burn(st.ground, f, s.NB - 2, s.HOT)
        finally: Fb.scar, Fb.char = old
        if f >= 7: s.after(d, st, f, Fb.BL[i]['seed'])
        return st

    SWORD = {'N': -1, 'NE': 1, 'NW': -1, 'S': 1}                           # the side of her sword hand, on screen, where she cannot be told apart by left and right of the foe

    TONGUES = ((4, 58, 1.6, .16, 0.0), (16, 43, 1.3, .27, 4.4), (-12, 29, 1.1, .08, 2.6), (29, 21, 1.0, .36, 5.2))      # x, height, heat, lean (x h): the tongues standing in the blast

    def side(s, d): return s.SWORD.get(d.name) if d.away or abs(d.dx) < .3 else (1 if d.dx > 0 else -1)

    def clumps(s, d):
        """the fires that stay after the blast: 2-3 uneven clumps on the ground round the foe, lopsided, all leaning with one breeze; x, y, height, lean, phase.
        Seen from behind they stand off to her sword-hand side, never in the column above her head; elsewhere they lean away from her"""
        h = s.side(d)
        if d.away and s.ox(d) and not s._own(): return ((h * 2, -3, 38, .22 * h, 0.0), (h * 18, -10, 23, .30 * h, 2.6), (h * 27, 1, 14, .18 * h, 4.4))      # the blast itself stands aside (aside): the clumps round it, on its far side
        if d.away: return ((h * 20, -3, 38, .22 * h, 0.0), (h * 37, -10, 23, .30 * h, 2.6), (h * 47, 1, 14, .18 * h, 4.4))
        return ((h * 9, 1, 38, .20 * h, 0.0), (-h * 16, -8, 23, .27 * h, 2.6), (h * 28, 7, 14, .16 * h, 4.4))

    def after(s, d, st, f, sd):
        """the big tongues of the blast die down into the clumps (7-13), then each clump burns out at its own pace, the small ones first, embers rise, the glow cools.
        A clump is 1-3 thick tongues grown together at the foot, of different heights, all leaning with the breeze, each flickering on its own"""
        up = -math.pi / 2; A = f < Fb.NX
        k = clamp((f - Fb.NX + 1) / (s.NB - Fb.NX))
        for j, (cx, cy, l, ln, ph) in enumerate(s.clumps(d)):
            g = 1.4 - .4 * (f - 7) / 6 if A else 1 - clamp(k * (1.0, 1.4, 1.9)[j]) ** 1.3
            if g < .12: continue
            sg = 1 if ln >= 0 else -1; S = []
            for q, (dl, da, dx) in enumerate(((1.0, 0, 0), (.64, .24, 5.0), (.44, -.20, -4.6))[:3 - j]):
                z = l * dl * g * (1 + .12 * math.sin(f * 1.5 + ph * 2 + q * 1.9))
                if z < 11: continue                                         # no round red blobs at the end: a tongue too small to be a flame goes out
                S.append(Fb.foot(Fb.tongue(FX + cx + dx * sg, FY + cy + .6 * q, up + ln + da * sg + .06 * math.sin(f * .9 + ph + q), z, (1.15, .8, .5)[j] * (.55 + .45 * g) - .25 * q, f, ph + q * 1.3, 0, -6.2, bend=.24, belly=1.2), 1.5))
            if S: Fb.burnbolt(st, S, Fb.ember(2 + (f - 7) / 6 if A else 3 + 1.6 * (1 - g)), tuple(v * (.62, .52, .44)[j] * (.45 + .55 * min(1, g)) for v in Fb.G), Fb.TONES, .3, sd + j, 0, 5, 3)
        k = clamp((f - Fb.NX + 1) / (s.NB - Fb.NX)); c0 = s.clumps(d)[0]
        Fb.FX = FX + round(c0[0] * .9)                                      # the embers rise off the big clump
        try: Fb.embers(st, f - Fb.NX, sd, 0 if f >= Fb.NX else None)
        finally: Fb.FX = FX
        lum = .16 * (1 - k) * (1 + .10 * math.sin(2 * math.pi * (f - Fb.NX) / Fb.NS * 3))
        if f >= Fb.NX and lum > .02: Fb.flood(st, FX, FY, 34, lum, sd + 5)

    def blast(s, d, i, f):
        """FFL.blast at BIG; where she stands beside the foe, the half of the husk on her side stands up straighter, away from her"""
        D = Fb.BL[i]; old = D['halves']; up = -math.pi / 2; sg = 1 if d.dx > .3 else -1 if d.dx < -.3 else 0
        if sg: D['halves'] = tuple((up + (a - up) * .45 if math.cos(a) * sg < 0 else a, L, w, b) for a, L, w, b in old)
        try:
            st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - Fb.ZB); Fb.scar(st, None, 1, 1)
            oT = Fb.TNG; fl = D['flip']; h = s.side(d)
            Fb.TNG = () if f >= 7 else tuple((x * h * fl, l, ht, ln * h * fl, p) for x, l, ht, ln, p in s.TONGUES)      # the tongues of the blast: uneven, all leaning with the breeze; after it no row of licks, its fires become the clumps (after)
            try: Fb.blast_into(st, i, f, FX, FY - Fb.ZB, big=s.BIG, keep=False)
            finally: Fb.TNG = oT
            return st
        finally: D['halves'] = old

    def finisher(s, d, f): return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, s.blaze, d, f)

    # -------------------------------------------------------------------------------------------- a light blow that lands: a small bite of FFL at the foe
    def bite(s, d, f):
        """FFL's hit, smaller; of its forks of fire only those that do not fly toward her"""
        tx, ty = -d.dx, -d.dy; n = math.hypot(tx, ty) or 1; tx, ty = tx / n, ty / n
        seed, big, forks = Fb.HITS[0]; sd = s.side(d) if d.away and abs(d.dx) < .3 else 1 if d.dx >= -.3 else -1                                     # seen from behind: all of it out to one side, lopsided, never a crown over her head
        keep = tuple((a, l) for a, l in forks if math.cos(a) * tx + math.sin(a) * ty < .3 and (not d.away or (math.cos(a) * sd > .2 and math.sin(a) < .3)))
        old = Fb.HITS; Fb.HITS = ((seed, s.BIGU, keep),) + old[1:]
        try: return Fb.hit(0, f)
        finally: Fb.HITS = old

    def burst(s, d, f):
        st = s.bitten(d, f, s.BURST[0], s.CRACK, s.NU - 1, s.bite, d, f); s.unsoot(st, f - (s.NU - 3))
        return st

    @staticmethod
    def unsoot(st, k):
        """the last rags of a fire go out instead of lying there as dark specks: k = 1, 2 .. the darkest tones first"""
        if k < 1: return
        for n, lay in st.L.items():
            if n in ('ground', 'shadow', 'light', 'residue'): continue
            lay.a[(lay.a[..., 3] > 0) & (lay.a[..., :3].max(-1) < (70, 120, 170, 255)[min(k, 4) - 1])] = 0


if __name__ != '__main__': module(Blaze(), globals())
