"""IEE bow - the Glacial Boulder arrow (tier 3). While she draws, cold and grains of granite are drawn in onto the arrow head and freeze into a small boulder of granite bristling with ice spikes.
On the release a full ring of frost jumps off it (clear of her), splinters and chips of granite fly on to one side. The arrow flies as that spiked boulder, turning over once a loop, with a long train of
driven frost, powder snow and splinters. Where it strikes an enemy it bursts like the boulder of the forward spell: a white blow, the ground caves in and a broken ring of granite blocks heaves up round
him (most of them behind him and on his left, the front right stays open), a cluster of tall ice spikes shoots up behind him, granite lumps with ice in them are thrown to two sides and roll to a stop;
the frost runs out under it all and stands up in a broken crust with rime. The spikes crack and fall, the blocks settle into a ring round the frozen ground; it glints, breathes mist, then thaws.
The game moves the arrow (260 px/s). Built on the ib_* kit of IE_bow (III_bow's arrow) and the boulder of the accepted IEE (forward)."""
from IE_bow import *
from IE_bow import ib_charge, ib_release, ib_flight, ib_slabs, ib_blades, ib_blade_items, ib_throw, ib_pieces, ib_blow, ib_snow, ib_mist, ib_glints, ib_wall, ib_draw, Rime, STREAM2
from III_bow import STREAM
import IEE as BIG
from IEE import GRAN

ID, NAME, TIER = 'IEE', 'Glacial Boulder', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 14, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
RP = 5.6                                                                # radius of the boulder on the arrow (the forward spell's is 19.5)


def boulder(lay, d, x, y, R, roll=0.0, g=1.0, lp=0, white=False, **k):
    """the forward spell's spiked granite boulder, small, round its middle (x, y); roll = how far it has turned over"""
    return BIG.boulder(lay, d, x, y, roll, s=R / BIG.RB, g=g * 1.38, white=white, floor=False)      # its spikes stand out far: on the small arrow head they must read


def gfused(lay, x, y, s, l, M, i):
    """a lump of the granite with ice through it (IE's fused piece, in the boulder's granite)"""
    v = M @ np.array([0, -1.0, 0]); L = s * l; F = Fuse(x, y, L + s * 1.4 + 4); c = -v * s * .25; F.rock(s, M @ rotm(0, 0, 1.57), tuple(c), seed=i * 5 + 2, faces=13, long=1.15, rime=.18, roots=[((0, -1.0, 0), .5)]); F.ice(c + v * s * .45, v, L, s * .50, i + 3, tip=.30)
    w = M @ np.array([.75, -.62, .25]); F.ice(c + w * s * .4, w, L * .6, s * .36, i + 4, tip=.34); F.draw(lay, rock=GRAN)


#         angle, distance, length, width, born, seed. The broken ring of the crater: most blocks behind him and on his left, the front right stays open
SLABS = ((-2.95, 23, 19, 9.0, 1, 11), (-2.35, 25, 14, 7.6, 1, 13), (-1.80, 24, 12, 7.0, 2, 17), (-.92, 25, 16, 7.8, 1, 19), (-.30, 26, 10, 6.2, 2, 23), (2.95, 24, 12, 7.0, 2, 29), (2.45, 25, 8, 5.6, 3, 31))
#         angle, distance, height, lean outward, born. The tall spikes stand behind him; the ones before him stay low
CROWN = ((-1.62, 11, 46, .12, 1), (-2.30, 13, 33, .36, 1), (-.95, 13, 27, .44, 2), (2.70, 15, 17, .58, 2), (.42, 16, 13, .60, 3), (-2.85, 19, 16, .52, 3))
BRK = 12
#         way, speed, up, size, ice length, born. Lumps of granite with ice: to his left and behind him on the right
THROW = ((-2.90, 4.2, 3.8, 4.6, 1.9, 1), (2.75, 3.3, 4.4, 3.9, 2.3, 1), (-2.45, 2.6, 4.8, 3.3, 2.6, 2), (-.48, 4.0, 3.4, 4.1, 1.9, 1), (-.95, 2.5, 4.2, 3.0, 2.4, 2), (3.05, 4.9, 3.0, 2.8, 2.2, 2))
LOBES = ((-10, -1, 27, 17), (10, -6, 19, 12), (-28, 6, 12, 9), (18, 6, 11, 8), (-2, 11, 15, 9))


@lru_cache(None)
def rime(): return Rime(151, LOBES, n=30)


def charge(st, d, f): ib_charge(st, d, f, 4.8, 13, 3, 23, 0, point=boulder, gcols=GRAN, pool=.26)
def release(st, d, f): ib_release(st, d, f, 1.0, 5, 67, GRAN)
def flight(st, d, f, off=(0, 0)): ib_flight(st, d, f, off, RP, 70, STREAM, 84, 12, 0, 0, 95, boulder, .28, 1.0)


def slab_up(f): return lambda i: clamp((f - SLABS[i][4]) / 2.2) ** .7 * (1 - .2 * clamp((f - BRK) / 4))


def impact(st, f):
    """a white blow; the ground caves in and a broken ring of granite heaves up round him, ice spikes shoot up behind him, lumps of granite with ice are thrown to two sides; the frost runs out and stands up.
    The spikes crack and fall, the blocks settle"""
    R_ = rime(); R_.draw(st.ground, (7, 14, 22, 30, 38, 70)[min(f, 5)]); split(st, clamp(f / 4), hot=1 if f < BRK else 0)
    if f < 8: st.shade(FX - 2, FY + 1, 22 * min(1, (f + 1) / 2), 9 * min(1, (f + 1) / 2), .30 * clamp(1 - (f - 4) / 4))      # the ground caves in under him
    ib_slabs(st, f, SLABS, slab_up(f), GRAN)
    items = ib_blade_items(st, f, ib_blades(CROWN, BRK), NI) + (ib_pieces(st, f, ib_throw(THROW, 60), THROW, piece=gfused) if f >= 1 else [])
    depth(items)
    if f == 0: boulder(st.impact, Dir('E'), FX, FY - 14, 6.0, .4, white=True)
    ib_blow(st, f, 1.0)
    ib_snow(st, f, ((0, 26, 8, 6, 32, (2.2, 5.6), 5), (BRK, 22, 9, 9, 30, (2.4, 6.2), 12)))
    Chips(73).add(1, 7, FX, FY, z=(6, 16), up=(3, 8), sp=(4, 8), size=(1.15, 2.1), g=2.2, spread=4).draw(st.debris, f, melt=2)
    st.pool(FX, FY, 50, COLD, (.52, .6, .56, .48, .42, .36, .30, .26, .23, .21, .19, .17, .22, .18, .14, .11, .08, .06, .04, .03, .02, .01)[f])
    ib_mist(st, f - NI, NF, rel=BRK + 3 - NI)


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    on = rime().draw(st.ground, 999, k, sheen=None if end else T / NF); split(st, 1, heal=clamp(k * 1.3))
    ib_slabs(st, 99, SLABS, lambda i: .80 * (1 - clamp(k * 1.4 - .08 * i)), GRAN)
    depth(ib_pieces(st, 60, ib_throw(THROW, 60), THROW, clamp((k - .2) / .6), gfused))
    ib_mist(st, T, NF, stop=0 if end else None, k=.85 * (1 - k), n=4, R=(12, 28))
    if not end: ys, xs = np.nonzero(on[::3, ::3]); ib_glints(st, T, NF, list(zip(xs * 3, ys * 3)) or [(FX, FY)], 6)
    st.pool(FX, FY, 44, COLD, .20 * (1 - k) * (1 + .1 * math.sin(2 * math.pi * T / NF)))


def wall(st, d, f): ib_wall(st, d, f, 4, 83, GRAN)
def draw(anim, d, phase, f): return ib_draw(__import__(__name__), anim, d, phase, f, 2 + RP * 2.1)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'ground_heaves'), (1, 'spikes_burst'), (1, 'stones_thrown'), (BRK, 'spikes_break')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 40)
    if phase == 'impact': m['tall_px'] = 50; m['blast_radius_px'] = 36
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3000, 2600)
