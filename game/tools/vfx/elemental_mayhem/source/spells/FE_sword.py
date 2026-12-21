"""FE - Fire Rock on the sword (tier 2). The kit of F_sword with the magma of the approved FE: the steel wears a crust of black basalt with glowing seams, and small flames lick off it;
every swing tears a crescent of molten rock (yellow-hot at the blade, orange, cooling to a dark crust toward its tail) that throws glowing chips of basalt, which drop and crumble.
mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32): the heavy third blow cracks the ground at the foe in a glowing star, slabs of basalt heave up round the foe (one big, the rest smaller, lopsided, never on her side)
while a burst of fire and molten lumps comes out between them; the slabs sink back, the cracks cool and close. FE lays no ground field."""
from fire8 import *
from flame import wav
from E_sword import Sword, module
from F_sword import Blaze
from FFF_sword import T1, T2, T3, TS, HIT, steel, mark, fine, bladefire
from E import bit
import FE as FEf
from FFE import LAVA, BAS6, NV, Rift, star
from FE import Cinder
from sim import rotm

MAG = [NV, BAS6[1], LAVA[0], LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5]]           # the molten crescent: crust -> yellow heat
DARKM = [NV, NV, BAS6[1], LAVA[0], LAVA[1], LAVA[2], LAVA[3], LAVA[4]]             # the heavy blow's second sheet, the far fire of the burst
BLAST = [LAVA[0], LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5], LAVA[6], LAVA[6]]    # the burst


@lru_cache(None)
def rock_rift(dn):
    """the crack star at the foe: arms run out everywhere but toward her"""
    d = Dir(dn); arms = [(d.ang + math.radians(a), l) for a, l in ((-120, 24), (-62, 30), (-8, 34), (44, 28), (98, 31), (150, 20), (-160, 18))]
    return Rift(star(61, FX, FY, arms, 3.0, .9))


JAG = (Cinder(101, (((0, 0, 0), .80, 11), ((.14, -.60, .05), .58, 9), ((-.32, -.28, .16), .50, 9), ((.40, .12, -.10), .48, 8), ((.02, -1.02, -.05), .34, 7)), 11),      # a tall broken block, its top jagged
       Cinder(113, (((0, 0, 0), .80, 10), ((.32, -.42, .10), .52, 8), ((-.30, -.16, -.12), .48, 8)), 8),                                          # a squat lump
       Cinder(127, (((0, 0, 0), .86, 9), ((.26, -.36, .10), .44, 7)), 6))                                                                     # a small one


def chunks(st, d, spec, g, heat):
    """broken chunks of basalt heave out of the ground round the foe; molten cracks branch over them, following the stone.
    spec: (angle from the blow, px from the foe, size, kind, tilt); g(i) = how far chunk i stands out of the ground (0..1.1)"""
    ga = math.atan2(d.dy / K, d.dx); items = []
    for i, (a, R, sz, kind, tl) in enumerate(spec):
        e = g(i) if callable(g) else g
        if e > .03: b = ga + math.radians(a); items.append((FY + math.sin(b) * R * K, i, FX + math.cos(b) * R, sz, kind, tl, e))
    for y, i, x, sz, kind, tl, e in sorted(items):
        st.shade(x + sz * .35, y + 1, sz * 1.3 * min(1, e), sz * .58 * min(1, e), .30)
        JAG[kind].draw(st.back if y < FY - 1 else st.debris, x, y - sz * (1.05 * e - .55), sz, rotm(*tl), heat * (1 - .05 * (i % 3)), cols=BAS6, ground=y + 1.5)


class Rock(Blaze):
    ID, NAME, TIER = 'FE', 'Fire Rock', 2
    NB = 16
    KA = .30
    KS = .62                                                               # the rock carries smaller flames than FF's
    COAT = BAS6                                                            # the crust on the steel
    EDGE = LAVA[3]                                                         # its upper edge, lit by the heat
    SEAM = LAVA                                                            # glowing seams
    CW = 2.5
    RIDE = tuple(FEf.UMB)                                                  # chips of burnt stone, lit tops (FE's rock)
    GRAIN = (LAVA[1], LAVA[2], LAVA[3], LAVA[4])
    LIGHT = (35, 10.0, 7, 5)
    HEAVY = (42, 13.5, 10, 6)
    SPINP = (37, 11.0, 8, 8)
    SPIN2 = False                                                          # the spin ring is a single sheet
    PAL = MAG
    INNER = DARKM
    HOT = 1.55                                                             # yellow only at the blade, the body orange, red at the edges
    SPARK = (7, 12)
    FIN = .60                                                              # 0.6 of FFF's explosion
    SMOKY = False                                                          # only a thin grey wisp
    WISP = True
    GOBN = 3
    FIN_R = 32
    BLASTC = BLAST
    FIN_EVENTS = [(0, 'impact'), (1, 'damage_pulse'), (3, 'chunks_up'), (9, 'flames_out'), (15, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32); FE lays no ground field, the cracks close by the last frame'
    CHUNKS = ((-34, 25, 15.0, 0, (.10, .9, .22)), (30, 26, 7.6, 1, (-.15, 2.1, -.30)), (82, 22, 6.2, 2, (.20, 4.0, .38)), (-100, 23, 7.0, 1, (.05, 5.2, -.42)), (130, 20, 5.0, 2, (-.10, 1.3, .15)))      # (angle from the blow, px from the foe, size, kind, tilt): one big, the rest smaller, none on her side
    SHIFT = 30                                                             # N, NE, NW: the blow stands aside to her sword hand

    # -------------------------------------------------------------------------------------------- what the blade wears
    def blade(s, st, T, g, t, k, body, back, **kw):
        lay = st.cast_back if back else st.cast; s.coat(lay, g, t, s.CW, body=body, T=T * 8 / 6, seed=3, seams=(.34, .58, .82)); kw.setdefault('n', 6)
        fine(lay, bladefire(T, s.NA, g, t, k * s.KS, body, 7, hug=False, **kw))

    def infused(s, st, d, f, g, t, hi, bk):
        """the melt crusts over the steel from the grip to the point, then the flames calm down to small licks on the crust"""
        if f < 3: return
        lay = st.cast_back if bk else st.cast; c = clamp((f - 3) / 5) ** .8; w = float(np.interp(f, (3, 7, 10, 15), (1.6, s.CW * 1.2, s.CW * 1.08, s.CW)))
        s.coat(lay, g, t, w, hi=max(.18, c), body=d.body, T=f * 1.5, seed=3, seams=(.34, .58, .82), glint=None)
        if f >= 9: fine(lay, bladefire(f * 31.25 / 50, s.NA, g, t, s.KA * clamp((f - 8) / 4), d.body, 7, n=6, hug=False))

    def expire(s, d, f):
        """the flames die (F_sword), the crust cracks and breaks off in chips that fall and sink (E_sword); under it the steel is still red and cools"""
        st = Blaze.expire(s, d, f); st2 = Sword.expire(s, d, f)
        for n, L2 in st2.L.items():
            m = L2.on(); L = getattr(st, n); L.a[m] = L2.a[m]
        return st

    def paint(s, st, sheets, d=None):
        """the cooler melt crusts over: dark flecks of basalt where the heat has dropped (fixed in the air, as the cut crescent is)"""
        nz = wav(83, _gx / 3.2, _gy / 2.4) + .45 * wav(84, _gx / 1.6, _gy / 1.3)
        crust = lambda h: np.where((h > .1) & (h < 1.2) & (nz > .15 + .75 * h), np.minimum(h, .26), h)
        Blaze.paint(s, st, [(crust(a), crust(b), c) for a, b, c in sheets], d)

    # -------------------------------------------------------------------------------------------- the swing: chips of glowing basalt ride the crescent and fly off
    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        if phase == 'spin': on, off, end = 67, 250, sum(TS)
        else: ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; on, off, end = sum(ms[:h0]), sum(ms[:h1]), sum(ms)
        n, size = (3, (2.2, 2.8)) if phase == 'spin' else (3, (2.4, 3.2)) if big else (2, (2.0, 2.6))      # a few, small: stones, not studs on the band
        s.riders(st, d, arc, C, R, lift, .64 if phase == 'spin' else .68, lambda u: on + (off - on) * u, now, end, n, size, {'slash_1': 5, 'slash_2': 17, 'slash_3': 29, 'spin': 51}[phase] + 3, inset=-2.0)

    # -------------------------------------------------------------------------------------------- the heavy blow
    def lump(s, st, x, y, i, t, sc):
        """a molten lump of basalt the burst throws"""
        sz = (3.4, 2.6, 3.9, 2.9, 3.2)[i % 5] * sc ** .5 * 1.25; bit(st.debris, x, y + sz * .5, sz, i, t * .9 + i, s.RIDE)

    def finisher(s, d, f):
        st = s.blast(d, f, s.FIN, s.FIN_AT, smoky=s.SMOKY, keep=False, lumps=True)
        o = clamp((f + 1) / 3); heat = (1.0, 1.0, 1.0, .95, .9, .85, .78, .7, .62, .54, .45, .36, .27, .18, .1, .04)[f]; close = clamp((f - 10) / 5.5)
        rock_rift(d.name).draw(st.ground, 34 + 14 * f, o * (1 - close), heat)
        g = lambda i: (0, .55, .95, 1.10, 1.06, 1.0, 1.0, 1.0, 1.0, .96, .86, .70, .52, .34, .16, 0)[f] * (1 - .08 * (i % 2)) if f < 16 else 0
        chunks(st, d, s.CHUNKS, g, lerp(1.38, .70, clamp((f - 3) / 10)))
        if 1 <= f <= 3: st.pool(FX, FY, 40, (255, 120, 40), .25)
        return st


if __name__ != '__main__': module(Rock(), globals())
