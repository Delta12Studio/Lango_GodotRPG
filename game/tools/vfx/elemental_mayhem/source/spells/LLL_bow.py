"""LLL bow - the Storm arrow (tier 3). While she draws, a hard white spark on the arrow head crackles inside three swinging arcs and magenta feelers jump in out of the air.
On the release a real forked burst: a white flash past the bow and eight crooked strokes, the long ones forking again, with a jagged ring round their root (clear of her).
The arrow flies as a heavy bolt with a twisting magenta bolt round it and feelers flicking off. Where it strikes an enemy the storm answers: a white flash and uneven branches burst out of him,
a thin magenta feeler reaches up, and a huge white bolt cracks down out of the sky onto him; the ground flares violet, current runs out as six uneven burnt roots, stones are flung up and bounce,
arcs crawl over him, sparks fly. The burnt roots stay with sparks running along them; the stones lie there; then it fades.
Built on the lb_* kit of L_bow; colours and brush of the accepted LLL (forward)."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_impact, lb_residue, lb_wall, lb_draw
from core import ground
from FFE import Debris, rock
from FE import UMB
from sim import rotm
import L_bow as LB

ID, NAME, TIER = 'LLL', 'Storm', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 12, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}

SPLIT = ((-2.55, 34), (-.55, 26), (.9, 16), (2.3, 12), (-1.45, 10))
ROOTS = ((-.30, 40), (2.70, 34), (1.25, 18), (-2.10, 26), (.45, 14), (-1.15, 11))
SKY = 100                                                              # how high above his feet the bolt out of the sky starts: short enough to stay clear of Kiana when she shoots from the north at bow range
STONES = ((-2.7, 3.2, 4.6, 4.0), (-1.75, 2.2, 5.2, 3.4), (-.6, 3.0, 4.4, 3.8), (.12, 3.6, 4.0, 3.2), (2.65, 3.3, 4.2, 3.6))      # all fly sideways or away, never across his body     # pebbles flung up: way, speed, upward speed, size


@lru_cache(None)
def _stones():
    D = Debris(1.3, .34)
    for i, (a, v, vz, s) in enumerate(STONES): D.add(3, FX + math.cos(a) * 17, FY + math.sin(a) * 8, a, v, vz, s, 120 + i, 2, .6, 0, 1.0, 1.0, 1)
    return D


def stones(st, f, keep=1.0):
    for q in _stones().S:
        if f < q['f']: continue
        x, y, z, ph = q['T'][min(59, f - q['f'])]; s = q['size'] * keep; k = 1 - min(.55, z / 110)
        if s < 1.4: continue
        st.shade(x + 1, y + 1, s * 1.1 * k, s * .5 * k); rock(st.back if y < FY - 2 else st.debris, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], UMB, 0, 1.0, 1.0, 9, 5, 0)


def charge(st, d, f):
    lb_charge(st, d, f, 1.4, 3, 11.0, 7, .22, 1.3, NC, (2.4, 1.5, .7, 0))
    g, t = LB.fb_head(d, 11); lay = cast_layer(st, d)
    for j, age, life, r in cyc(f, NC, 4, (2, 3), 35):
        a = r.uniform(0, 2 * math.pi); l = r.uniform(11, 17); p0 = (t[0] + math.cos(a) * l, t[1] + math.sin(a) * l * .8)
        if d.name == 'S' and p0[1] > t[1] - 2: continue
        volt(lay, fork(int(r.integers(1 << 20)) + int(age), p0, t, int(age), 2, .2, 0), 1.0 * (1 - age / life * .5), MAGV if j % 2 else VOLT, hot=.8, halo=(0, .7, 1.4), end=.8)


def release(st, d, f):
    """a real forked burst: a big white flash, eight crooked strokes, the long ones fork again"""
    lb_release(st, d, f, (24, 42, 48, 38, 22, 8, 0, 0), 5, 1.15, (2.1, 2.0, 1.5, 1.0, .6, .4, 0, 0), 13, (6.0, 9.0), .62, VOLT, MAGV, (3.0, 2.2, 1.0), 30)


def flight(st, d, f, off=(0, 0)): lb_flight(st, d, f, off, 42, 3.0, 23, 1.5, .26, 2, N, VOLT, MAGV, .38, (2.6, 1.6, .7, 0), .12, (.45, 1.0, 1.7))


def impact(st, f):
    lb_impact(st, f, SPLIT, ROOTS, 11, (3.2, 3.0, 2.2, 1.4, .8), (7.0, 5.6, 3.0), (12, 10, 10), 3, 14, .70, 62, 2.1)
    x, y = FX, FY - ZB; top = (FX + 12, FY - SKY)
    if f == 1: volt(st.back, fork(91, (x, y - 4), (top[0] - 4, top[1] + 26), 0, 4, .14, 1, .4, .5, .12), 1.0, MAGV, hot=.8, halo=(0, .7, 1.4), end=.8)      # the feeler reaches up
    if 2 <= f < 7:                                                       # the bolt out of the sky, behind him: his outline stands dark against it
        k = f - 2; T = fork(97, top, (x, y), k // 2, 5, .15, 2, .34, .3, .14, 0, 1, .6)      # few long strokes of uneven length with crackle in them, forks flicking out: never a spring
        volt(st.back, T, (4.2, 3.8, 2.6, 1.5, .8)[k], VOLT, hot=(1, 1, .85, .6, .35)[k], halo=(.7, 1.7, 2.8), end=.85, side=MAGV)
        if k < 2: core(st.back, x, y + 2, (8.0, 6.0)[k], k, grow=(3.4, 2.2, 1.0, 0), sq=.75)
    if 2 <= f < 9: LB.Lf.flood(st, FX, FY, (46, 60, 64, 60, 54, 46, 38)[f - 2], (.48, .52, .40, .30, .20, .12, .06)[f - 2], 120 + f // 2)
    stones(st, f)


def residue(st, f, end=False):
    lb_residue(st, f, ROOTS, 11, end, NF, NE_, 5, 2.1)
    stones(st, 60, clamp(1 - (f - 3) / (NE_ - 4)) ** .7 if end else 1.0)


def wall(st, d, f): lb_wall(st, d, f, ((-2.3, 27), (-.4, 22), (1.7, 12), (2.8, 9), (.75, 16)), 5, (2.6, 2.3, 1.6, 1.0, .5), (5.0, 3.4), 12, NW_, light=.56)
def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (1, 'feeler_up'), (2, 'sky_strike'), (2, 'stones_flung'), (3, 'arcs_on_body')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 50)
    if phase == 'impact': m['tall_px'] = SKY + 6                        # the bolt out of the sky reaches this far above impact_center
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3000, 2600)
