"""LL bow - the Chain Lightning arrow (tier 2). While she draws, the spark on the arrow head is fed by thin magenta feelers that jump in out of the air; violet arcs swing round it.
On the release a bigger forked spark cone bursts forward past the bow (clear of her). The arrow flies as a thicker bolt with a second magenta bolt twisting round it.
Where it strikes an enemy: a white flash, the current splits into four crooked branches of very different length, then it CHAINS: a thin magenta feeler leaps from him to two places on the
ground further off, the white bolt cracks along each, and where they land a small burst and its own burnt roots. Arcs crawl over him, sparks fly. The burnt roots stay with sparks running along them, then fade.
Built on the lb_* kit of L_bow; colours and brush of the accepted LL (forward)."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_impact, lb_residue, lb_wall, lb_draw, LbRoots
from core import ground
import L_bow as LB

ID, NAME, TIER = 'LL', 'Chain Lightning', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 16, 10, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}

SPLIT = ((-2.5, 28), (-.6, 20), (.95, 13), (2.35, 9))                 # branches of the bite: uneven, a wide gap
ROOTS = ((-.30, 32), (2.70, 26), (1.30, 14), (-2.10, 18), (.45, 10))
JUMPS = ((-.20, 44, 61), (2.62, 36, 67))                               # the chain: way on the ground, distance, seed. It leaps to where the next enemies would stand
JROOT = (((-.9, 12), (1.9, 9), (.4, 7)), ((2.2, 11), (-1.0, 8), (.9, 6)))      # small burnt roots where each jump lands


@lru_cache(None)
def jroots(i): x, y = ground(FX, FY, JUMPS[i][1], JUMPS[i][0]); return LbRoots(80 + i, x, y, JROOT[i], 1.3)


def charge(st, d, f):
    lb_charge(st, d, f, 1.2, 2, 10.0, 7, .18, 1.2, NC, (2.1, 1.3, .6, 0))
    g, t = LB.fb_head(d, 10); lay = cast_layer(st, d)
    for j, age, life, r in cyc(f, NC, 3, (2, 3), 33):                   # magenta feelers jump in out of the air to the point
        a = r.uniform(0, 2 * math.pi); l = r.uniform(9, 14); p0 = (t[0] + math.cos(a) * l, t[1] + math.sin(a) * l * .8)
        if d.name == 'S' and p0[1] > t[1] - 2: continue                  # never across her body
        volt(lay, fork(int(r.integers(1 << 20)) + int(age), p0, t, int(age), 2, .2, 0), .9 * (1 - age / life * .5), MAGV, hot=.8, halo=(0, .7, 1.4), end=.8)


def release(st, d, f): lb_release(st, d, f, (18, 30, 33, 24, 13, 0, 0, 0), 6, .78, (1.8, 1.7, 1.3, .9, .6, 0, 0, 0), 11, (5.0, 8.0), .50)
def flight(st, d, f, off=(0, 0)): lb_flight(st, d, f, off, 34, 2.4, 21, 1.3, .20, 1, N, VOLT, MAGV, .40, (2.3, 1.4, .6, 0), .12, (.45, 1.0, 1.7))


def impact(st, f):
    lb_impact(st, f, SPLIT, ROOTS, 9, (2.8, 2.6, 1.8, 1.1, .6), (6.0, 4.8, 2.6), (12, 10, 10), 3, 10, .62, 46, 1.8)
    x, y = FX, FY - ZB
    for i, (a, D, s) in enumerate(JUMPS):                                # the chain leaps on
        x2, y2 = ground(FX, FY, D, a); g = f - 1 - i * .5; lay = st.front if y2 > FY else st.back; J = jroots(i)
        if 0 <= g < 1: volt(lay, fork(s, (x, y), (x2, y2 - 2), 0, 4, .16, 1, .4, .5, .12), .9, MAGV, hot=.8, halo=(0, .7, 1.4), end=.8)      # the thin feeler first
        elif 1 <= g < 5: k = int(g) - 1; volt(lay, fork(s, (x, y), (x2, y2 - 2), k, 4, .16, 1, .4, .5, .12), (2.2, 1.9, 1.2, .6)[k], VOLT, hot=(1, 1, .7, .4)[k], side=MAGV)
        if g >= 1:
            J.crack(st.ground, min(1, .4 + .25 * (g - 1)), heat=clamp(1 - (g - 2) / 4), fade=.3, thin=.65); J.crawl(st.ground, int(g - 1), .5, 1.5, hold=2)
            if g < 3: core(st.impact, x2, y2 - 2, (3.0, 1.8)[int(g - 1)], int(g), grow=(2.2, 1.3, .6, 0))
            sparks(st.debris, 950 + i, 5, x2, y2 + 2, g - 1)
            LB.Lf.flood(st, x2, y2, 22 * (1, .95, .85, .7, .55)[min(int(g - 1), 4)], (.36, .32, .22, .14, .08, .04, 0)[min(int(g - 1), 6)], 70 + i)


def residue(st, f, end=False):
    lb_residue(st, f, ROOTS, 9, end, NF, NE_, 4, 1.8)
    k = clamp((f + 1) / NE_) if end else 0.0
    for i in range(len(JUMPS)): jroots(i).crack(st.ground, 1, 0, .3 + .7 * k, thin=.65)


def wall(st, d, f): lb_wall(st, d, f, ((-2.2, 20), (-.45, 16), (1.75, 13), (2.85, 10), (.6, 8)), 5, (2.6, 2.2, 1.5, .9, .5), (5.0, 3.2), 9, NW_, light=.48)
def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (1, 'chain_feelers'), (2, 'chain_strikes'), (2, 'arcs_on_body')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 46)
    if phase == 'impact': m['chain_targets_px'] = [[round(ground(0, 0, D, a)[0]), round(ground(0, 0, D, a)[1])] for a, D, _ in JUMPS]       # where the jumps land, from impact_center; the game may aim them at real enemies
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 2800, 2400)
