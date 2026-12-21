"""IIE bow - the Frozen Rock arrow (tier 3). While she draws, cold and grains of slate lock onto the arrow head as a pointed wedge of rimed slate, and the ice grows back out of it into a sheaf.
On the release a full ring of frost jumps off it (clear of her), splinters and slate chips fly on. The arrow flies as the forward spell's frozen rock, small: slate nose first, the sheaf behind,
turning once round its axis a loop, with a long train of frost. Where it strikes an enemy there is NO crown of crystals: the slate wedge drives on into the ground beside him and stands there slanted,
the sheaf bursts into long icicles that fly out on low arcs, nose first, and stick in the ground leaning outward (most of them to his left and behind him on the right), chips of slate are thrown,
and the frost runs out under it in a long uneven streak that stands up in a broken crust. The icicles and the wedge stay in the frost, glint, and melt away.
The game moves the arrow (260 px/s). Built on the ib_* kit of IE_bow (III_bow's arrow) and the frozen rock of the accepted IIE (forward)."""
from IE_bow import *
from IE_bow import ib_charge, ib_release, ib_flight, ib_throw, ib_pieces, ib_blow, ib_snow, ib_mist, ib_glints, ib_wall, ib_draw, Rime
from III_bow import STREAM
from IE import hoar
from sim import _gx, _gy
import IIE as LN

ID, NAME, TIER = 'IIE', 'Frozen Rock', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 14, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
S_ = .36                                                                # the forward spell's rock at this size: a slate wedge of 5 px, a sheaf of 16 px


def lance(lay, d, x, y, R, roll=0.0, g=1.0, lp=0, white=False, **k):
    """the forward spell's frozen rock round the middle of its slate (x, y); roll in turns of the loop"""
    return LN.lance(lay, d, x, y, roll / (2 * math.pi) * N, R / LN.RS, g, white)


def charge(st, d, f): ib_charge(st, d, f, LN.RS * S_ * .9, 12, 3, 29, 0, point=lambda lay, d, x, y, R, roll, g, lp, **k: lance(lay, d, x + Fly(d).at(4)[0], y + Fly(d).at(4)[1], R, roll * .25, .8), pool=.26)
def release(st, d, f): ib_release(st, d, f, 1.0, 4, 71)
def flight(st, d, f, off=(0, 0)): ib_flight(st, d, f, off, LN.RS * S_, 66, STREAM, 80, 11, 0, 0, 97, lance, .28, 1.0)


# ------------------------------------------------------------------------------------------------ the hit
WEDGE = (-2.55, 9, 34, 7.6, -.52)                                       # the slate driven into the ground: angle, distance (behind him, on his left), length out of the ground, width, lean
#         angle on the ground, distance, length, half width, when it leaves. The sheaf's icicles: most to his left and behind him on the right, one short one in front
SPRAY = ((2.95, 34, 21, 2.6, 1.0), (2.45, 27, 16, 2.3, 1.4), (-2.80, 40, 18, 2.4, 1.2), (-2.25, 30, 13, 2.1, 1.7), (-.62, 38, 20, 2.5, 1.1), (-.18, 30, 14, 2.2, 1.5), (.70, 24, 10, 1.9, 1.9))
FT, ZH = 3.4, 14.0                                                      # frames an icicle flies; height it bursts at
THROW = ((-2.95, 3.6, 3.6, 3.6, 1.6, 1), (-.40, 3.2, 4.0, 3.2, 1.8, 1), (2.55, 2.4, 4.4, 2.8, 2.0, 2))      # chips of the slate
LOBES = ((-12, 0, 30, 10), (14, -3, 22, 8), (-34, 4, 10, 6), (30, 2, 9, 6), (-3, 7, 14, 6))      # a long uneven streak of frost


@lru_cache(None)
def rime(): return Rime(161, LOBES, n=26)


def wedge(st, f, g=1.0, settle=0.0):
    """the slate wedge stands slanted in the ground where it drove in: it arrives at once, shudders, and stays"""
    a, r_, L, w, ln = WEDGE; x, y = FX + math.cos(a) * r_, FY + math.sin(a) * r_ * K; sh = (2, -1.5, 1, 0)[f] if 0 <= f < 4 else 0
    crystal3(st.back, x + sh, y, L * g * (1 - .1 * settle), w, ln, .35, .26, 77, ROCK, 1.0, NVY, 4, 0, RIME[3], .18, _gy < y + 1.5, .07)
    crystal3(st.back, x + sh + w * .9, y - L * .12 * g, L * .42 * g, w * .45, ln + .35, .9, .22, 79, IC, 1.0, (18, 28, 78), 5, .42, (255, 255, 255), .25, _gy < y + 1.5)      # ice still clings to its back
    st.shade(x + 2, y + 1, w * 1.3, w * .5)


def icicles(st, f, melt=0.0):
    """IIE's icicles: they fly out on low arcs, nose first, and stick in the ground leaning outward; melt 0..1 = they shrink"""
    I = []
    for i, (a, D, L, w, b) in enumerate(SPRAY):
        k = f - b
        if k < 0: continue
        c, s = math.cos(a), math.sin(a); p = min(1, k / FT); e = .22 + .78 * (1 - (1 - p) ** 1.5)
        if p < 1:
            e2 = min(1, e + .1); x, y = FX + c * D * e, FY + s * D * e * K; z = ZH * (1 - e) + 12 * 4 * e * (1 - e); x2, y2 = FX + c * D * e2, FY + s * D * e2 * K; z2 = ZH * (1 - e2) + 12 * 4 * e2 * (1 - e2)
            ang = math.atan2((y2 - z2) - (y - z), x2 - x); st.shade(x, y, L * .25, L * .1)
            I.append((y, lambda x=x, y=y, z=z, ang=ang, L=L, w=w, i=i, k=k: needle3(st.debris, x, y - z, ang, L * 1.1, w * 1.05, roll=k, seed=70 + i, up=1 if k < 1 else 0, tail=.5, tip=.14, sides=5, pitch=0)))
        else:
            g = shoot(k - FT, 1.15) * (1 - clamp((melt - .04 * (i % 4)) / .6)); x, y = FX + c * D, FY + s * D * K
            if g * L > 2.5: B = Blade(x, y, L, w * 1.2, c * .70, tip=.14, seed=600 + i * 5, tilt=.3 + .35 * s, hit=1.1); I.append((y, lambda B=B, g=g, y=y, j=k - FT: (B.foot(st.at(y), g), B.draw(st.at(y), g, 2 if j < 1 else 0))))
    return I


def frost_at(st, f, gone=0.0):
    """a flake of hoarfrost round the foot of every icicle that has stuck"""
    for i, (a, D, L, w, b) in enumerate(SPRAY):
        k = f - b - FT
        if k > 0: hoar(st.ground, FX + math.cos(a) * D, FY + math.sin(a) * D * K + 1, (4 + L * .2) * min(1, .5 + .25 * k), i * 1.7, 1 - gone)


def impact(st, f):
    """the ragged blow; the slate wedge drives on into the ground beside him; the sheaf bursts into long icicles that stick in the ground; slate chips fly; the frost runs out in a long streak and stands up"""
    R_ = rime(); R_.draw(st.ground, (8, 16, 26, 36, 46, 80)[min(f, 5)]); frost_at(st, f); split(st, clamp(f / 4), hot=1 if f < 10 else 0)
    if f >= 1: wedge(st, f)
    depth(icicles(st, f) + (ib_pieces(st, f, ib_throw(THROW, 64), THROW) if f >= 1 else []))
    if f == 0: lance(st.impact, Dir('E'), FX - 2, FY - 14, LN.RS * S_ * 1.1, 0, 1.0, white=True)
    ib_blow(st, f, 1.0)
    ib_snow(st, f, ((0, 24, 8, 6, 34, (2.0, 5.2), 4), (3, 12, 8, 10, 30, (1.8, 4.4), 6)))
    Chips(75).add(1, 6, FX, FY, z=(6, 14), up=(3, 7), sp=(4, 8), size=(1.15, 2.0), g=2.2, spread=4).draw(st.debris, f, melt=2)
    st.pool(FX, FY, 50, COLD, (.52, .6, .54, .46, .40, .34, .29, .25, .22, .20, .18, .17, .16, .15, .14, .13, .12, .11, .1, .09, .08, .07)[f])
    ib_mist(st, f - NI, NF, rel=10 - NI, R=(12, 30))


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = rime().draw(st.ground, 999, k, sheen=None if end else T / NF); frost_at(st, 99, k); split(st, 1, heal=clamp(k * 1.3))
    if k < .9: wedge(st, 99, 1 - .9 * clamp(k * 1.3), k)
    depth(icicles(st, 99, k) + ib_pieces(st, 60, ib_throw(THROW, 64), THROW, clamp((k - .2) / .6)))
    ib_mist(st, T, NF, stop=0 if end else None, k=.85 * (1 - k), n=4, R=(12, 30))
    if not end:
        P = [(FX + math.cos(a) * D + math.cos(a) * .7 * L * .5, FY + math.sin(a) * D * K - L * .5) for a, D, L, w, b in SPRAY]; ys, xs = np.nonzero(on[::4, ::4]); ib_glints(st, T, NF, P + list(zip(xs * 4, ys * 4))[:8], 6)
    st.pool(FX, FY, 46, COLD, .20 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


def wall(st, d, f): ib_wall(st, d, f, 4, 85)
def draw(anim, d, phase, f): return ib_draw(__import__(__name__), anim, d, phase, f, 2 + LN.RS * S_ * 1.9)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'wedge_driven_in'), (1, 'icicles_burst'), (5, 'icicles_stuck')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 44)
    if phase == 'impact': m['tall_px'] = 32; m['blast_radius_px'] = 40
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3000, 2600)
