"""IL bow - the Freezing Arc arrow (tier 2): lightning that freezes. While she draws, a white spark sits on the arrow head inside violet and lilac arcs.
On the release a forked violet-lilac spark cone bursts forward past the bow (clear of her). The arrow flies as a violet bolt with a lilac twin and sheds a few small violet ice crumbs behind it.
Where it strikes an enemy: a white flash and crooked branches of very different length; in the same moment frost shoots over the ground and violet crystals shoot up round him, mostly behind him and on his
left, white-hot at first, then violet with the current still running inside; small arcs crawl over him. The current dies, the crystals go pale, crack and come down in chunks. Frost stays on the ground,
glints, a last little lilac arc hops over it now and then; then it thaws.
Built on the lb_* kit of L_bow and the crystal kit of the accepted IL (forward): gem, Chunks, Flower, the same violet / lilac / pale blue."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_split, lb_wall, lb_draw, LbRoots
from LLL import forked
from ILL import gem, dart, EDGE, LILAC, VIOLET, BLUE, pop
from I import Flower, glints, snowburst
from sim import rotm
import IL as ILf

ID, NAME, TIER = 'IL', 'Freezing Arc', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 18, 12, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}

SPLIT = ((-2.5, 26), (-.6, 19), (.95, 12), (2.35, 8))
#       x, y from his feet, length, half width, lean. Tall ones behind him and on his left, one small one in front on the right: he stays visible, the cluster is lopsided
CLU = ((-3, -7, 33, 6.2, -.12), (-14, -4, 25, 5.2, -.50), (-22, 1, 15, 3.8, -.92), (-11, 7, 10, 3.6, -.32), (12, -3, 11, 3.4, .55), (9, 8, 7, 2.8, .36))
BRK = 10                                                                # the crystals break
ARMS = ((.30, 1.18), (1.05, .66), (2.30, 1.02), (3.05, 1.24), (3.80, .78), (4.95, .92), (5.60, .70))      # frost on the ground, uneven, longest to the left
VEINS = ((-.35, 26), (2.75, 30), (1.35, 12), (-2.15, 16))


@lru_cache(None)
def flower(): return Flower(89, 22, ARMS, .78)
@lru_cache(None)
def veins(): return LbRoots(261, FX, FY, VEINS, 1.5)


@lru_cache(None)
def wreck():
    """the crystals snap into chunks that start exactly where they stood (as in IL forward)"""
    S = ILf.Chunks(331); u = S.r.uniform; f = 0
    for j, (dx, dy, L, w, le) in enumerate(CLU):
        n = 2 if L > 20 else 1
        for q in range(n): c = (q + .5) / n; h = L * .92 * c; sd = 1 if dx + 14 * math.sin(le) > 0 else -1; S.piece(f + .25 * (j % 3), FX + dx + math.sin(le) * h, FY + dy, math.cos(le) * h, sd * u(1.2, 3.6) * (.4 + .8 * c), u(-.8, 1.4), u(.8, 3.4) * (1 - .3 * c), L / n * u(.95, 1.1), w * u(.60, .74) * (1 - .18 * c), (0, j * .7 + q, le), (u(-.3, .3), u(-.3, .3), sd * u(.12, .40)), 2.7, u(1.6, 3.0), j * 10 + q, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    S.add(f, 5, FX - 4, FY, (8, 24), (3, 6), (2, 5), (6, 10), (2.0, 4.6), 3.0, 8, 1.2); return S


def charge(st, d, f): lb_charge(st, d, f, 1.2, 2, 10.0, 7, .18, 1.2, NC, (2.1, 1.3, .6, 0), VOLT, LILAC)
def release(st, d, f): lb_release(st, d, f, (18, 30, 33, 24, 13, 0, 0, 0), 6, .78, (1.8, 1.7, 1.3, .9, .6, 0, 0, 0), 11, (5.0, 8.0), .50, VOLT, LILAC)


def flight(st, d, f, off=(0, 0)):
    lb_flight(st, d, f, off, 34, 2.4, 21, 1.3, .20, 1, N, VOLT, LILAC, .40, (2.3, 1.4, .6, 0), .12, (.45, 1.0, 1.7))
    F = Fly(d); u = F.at(1); L0 = 34 * min(1.45, 1 / max(.5, math.hypot(u[0], u[1]))); x0, y0 = FX + off[0], FY - FLY + off[1]; T = f % N
    ax = math.atan2(-u[1], -u[0]); T2 = T // 2
    for j, (s, l, w) in enumerate(((.78, 8.0, 1.7), (.97, 6.0, 1.4))):    # its tail freezes: two violet ice splinters lie along the last of the bolt, the current flickers through them
        m = F.at(7 - L0 * s, (1.5, -1.5)[j]); dart(st.trail, x0 + m[0], y0 + m[1], l, w, rotm(0, .5 + j + .2 * (T2 % 3), ax + math.pi / 2), 40 + j, 2 if (T2 + j) % 3 else 3, sides=4)


def impact(st, f):
    """0 the bite; 1 frost and crystals shoot up, white-hot, then violet with the current in them; 7 it dies, they go clear; 9 pale and cracked; 10 they come down in chunks"""
    x, y = FX, FY - ZB; st.mark('body_center', x, y); flower().draw(st.ground, (8, 15, 21, 27, 60)[min(f, 4)])
    if f < 8: veins().crawl(st.ground, f, .46, hold=2, cols=LILAC)
    if f < BRK:
        e = (3, 3, 2, 2, 2, 2, 2, 1, 0, 4)[f]; cur = (0, 3, 3, 3, 2, 2, 2, 1, 0, 0)[f]; st.shade(FX - 3, FY + 2, 20 * min(1, (f + 1) / 2), 8 * min(1, (f + 1) / 2))
        for j, (dx, dy, L, w, le) in sorted(enumerate(CLU), key=lambda q: q[1][1]):
            gem(st.back if dy < 2 else st.front, FX + dx, FY + dy, L, w, le, 30 + j, pop(f + .55 - .28 * j, 1.14), e if f - .28 * j > .6 or f == 0 else 3, cur if L > 14 else 0, f, sides=6 if j == 0 else 5, tilt=.24, tip=.5 if j == 0 else .30)
        if e == 4:
            for lay in (st.back, st.front): lay.a[(lay.a[..., :3] == EDGE[4]).all(-1), :3] = ILf.PALE
    else: wreck().draw(st, f - BRK + .6, NI - BRK + .4)
    if f < 4:                                                            # the bite: uneven branches, one stroke into the ground
        B, Fr = lb_split(13, SPLIT, f, x, y); hot = (1, 1, .8, .5)[f]; w = (2.8, 2.5, 1.7, 1.0)[f]
        Fr = Fr + fork(63, (x, y), (FX + 2, FY), f, 2, .16, 0, .4, .6, .1)
        if B: volt(st.back, B, w, VOLT, hot=hot, side=LILAC)
        volt(st.front, Fr, w, VOLT, hot=hot, side=LILAC)
        if f < 2: core(st.impact, x, y, (6.0, 4.4)[f], f, grow=(3.0, 2.0, 1.0, 0))
    elif f < 8:                                                          # what is left of it runs over the frozen body
        volt(st.impact, forked(60 + f // 2, x, y, f % 2, 13, f * 1.1, 2, .9), 1.1, LILAC if f // 2 % 2 else VOLT, halo=(0, .6, 1.2), hot=.8, end=.3)
    for _, fn in snowburst(st, f, [(0, 10, 5, 12, 24, (1.3, 3.0), 3, (-3, 0)), (BRK, 16, 8, 6, 22, (1.6, 4.0), 7, (-4, 0))], 571): fn()
    sparks(st.debris, 913, 7, FX, FY - 6, f, 0); k = (.56, .56, .46, .40, .36, .33, .30, .25, .20, .22, .15, .11, .08, .06, .04, .03, .02, .01)[f]
    st.pool(FX, FY, 46 if f < 4 else 40, VIOLET if f < 8 else BLUE, k)


def residue(st, f, end=False):
    """frost on the ground, it glints, a last little arc hops over it now and then; the end: it thaws away"""
    gone = clamp((f + 1) / NE_) if end else 0.0; loop = not end
    flower().draw(st.ground, 999, gone, sheen=(f % NF) / NF if loop else None)
    if not loop: return
    glints(st.residue, f, NF, 4, 22)
    for j, age, life, r in cyc(f % NF, NF, 2, (3, 4.5), 89):
        a = r.uniform(2.2, 4.4); q = r.uniform(9, 15); x0, y0 = FX + math.cos(a) * q, FY + math.sin(a) * q * K; b = a + r.uniform(2.1, 2.9) * r.choice([-1, 1]); s = r.uniform(15, 22)
        volt(st.residue, fork(int(r.integers(9999)), (x0, y0), (x0 + math.cos(b) * s, y0 + math.sin(b) * s * K), int(age), 4, .16, 0), 1.0 * math.sin(math.pi * clamp(age / life * .8 + .15)), LILAC, halo=(0, .6, 1.2), end=.3)


WALLG = ((-12, -6, 14, 3.4, -1.25, 1), (7, -8, 11, 3.0, .55, 2), (-3, 9, 9, 2.6, 2.75, 2))      # small crystals frozen out of the branches on the wall: x, y, length, half width, lean, born


def wall(st, d, f):
    lb_wall(st, d, f, ((-2.2, 18), (-.45, 14), (1.75, 11), (2.85, 8)), 5, (2.4, 2.1, 1.4, .8, .4), (4.5, 3.0), 6, NW_, VOLT, LILAC, .44, VI, None, '#dfe8ff')
    x, y = FX, FY - FLY
    if f < 8:
        e = (3, 3, 2, 2, 2, 1, 0, 4)[f]
        for j, (dx, dy, L, w, le, t0) in enumerate(WALLG): gem(st.impact, x + dx, y + dy, L, w, le, 70 + j, pop(f - t0 + .55, 1.14), e, 2 if f < 5 else 0, f, tilt=.2, tip=.3)
    elif f < NW_:
        for j, (dx, dy, L, w, le, t0) in enumerate(WALLG):                # they let go and drop
            k = f - 7; dart(st.debris, x + dx + math.sin(le) * L * .5, y + dy + 2.2 * k * k, L * (1 - .12 * k), w, rotm(0, j * .7, le + .5 * k * (1 if j % 2 else -1)), 80 + j, 0)


def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (1, 'freeze'), (BRK, 'shatter')], 'impact_wall': [(0, 'wall_contact'), (8, 'ice_drops'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 40)
    if phase == 'impact': m['tall_px'] = 42                             # the tallest crystal behind him
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 2900, 2500)
