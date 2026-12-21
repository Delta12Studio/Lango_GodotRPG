"""FL bow - the Burning Arc arrow (tier 2): lightning that is on fire. While she draws, a white-gold spark in an amber coat with a violet rim sits on the arrow head, amber and violet arcs swing round it.
On the release a forked cone of burning sparks bursts forward past the bow (clear of her). The arrow flies as a thick amber bolt with a violet coat and a white-gold core; small flames run up off it.
Where it strikes an enemy: a white-gold flash, the current splits into crooked branches of very different length, fire leaps up round him (mostly on one side), the ground is scorched and the current
runs out as glowing burnt roots. Then the bolt LEAPS on in a high arc to a place on the ground further off and throws up forks of fire where it lands. Embers fly.
The roots cool from gold to red to dark; a few small fires keep burning on one side and where the arc landed; then it all goes out.
Built on the lb_* kit of L_bow and the fire kit of F_bow; colours of the accepted FL (forward): indigo-violet rim, amber body, gold, white."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_impact, lb_residue, lb_wall, lb_draw, lb_flood, LbRoots
from LLL import P_
from core import ground
from F_bow import WARM, fb_crown, fb_spray, fb_scorch
from FFF_sword import fine
from fire8 import licks8, tuft
import L_bow as LB

ID, NAME, TIER = 'FL', 'Burning Arc', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 16, 10, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}

FLV = P_('#5a22c0', '#ff7a1c', '#ffc83a', '#fffbe2')                 # violet coat, amber body, gold, white-gold core
FLS = P_('#6a1a9e', '#ee4a24', '#ff9c2c', '#ffe07a')                 # the side branches: magenta rim, red-orange, orange, pale gold
FLC = (FLV[0], FLV[1], FLV[2], FLV[3])                                  # the heart
FLD = ((255, 110, 34), (0, 110, 150))                                   # warm light on the ground, white-gold in the middle
HOTR = ('#ffe9c4', '#2a1418', '#140a0e', '#7a2020', '#c8382a', '#ff8a2c', '#ffe07a')     # burnt roots: lip, groove, deep, glow cooling .. hot

SPLIT = ((-2.5, 26), (-.65, 18), (1.0, 12), (2.4, 8))
ROOTS = ((-.30, 30), (2.70, 24), (1.30, 13), (-2.10, 16), (.55, 9))
JUMP, LEAP, JS = (-.32, 52), 24, 61                                     # the leap: way on the ground and distance, how high it arcs over the straight line, seed
JROOT = ((-.9, 12), (1.9, 9), (.4, 7))
CROWN = ((3.0, 15, 22, 7.5, -.30, 1.0), (2.4, 13, 14, 5.6, -.12, 2.0), (-2.75, 15, 17, 6.2, -.22, 1.5), (-2.2, 12, 11, 4.6, -.05, 2.5), (.55, 13, 8, 3.6, .18, 2.6))      # fire round him: mostly on his left, one small one front right
TUFTS_ = ((-13, -2, 10.0, 0), (-6, 4, 6.0, 3))                            # the little fires that stay, both on his left


def jland(): return ground(FX, FY, JUMP[1], JUMP[0])


@lru_cache(None)
def jroots(): x, y = jland(); R_ = LbRoots(81, x, y, JROOT, 1.3); R_.hc = HOTR; return R_


def flames(lay, f, pts, seed, hot=1.5, k=1.0):
    """small flames that run up off the bolt or the ground: pts = [(x, y, length, width, lean)]"""
    L = [(x, y, -math.pi / 2 + ln_, l * k, w * k, (.5 if i % 2 else -.5), i * 1.7 + seed, hot, 0, .12) for i, (x, y, l, w, ln_) in enumerate(pts)]
    fine(lay, licks8(f, 12, L, seed, .34, .26, .6))


def charge(st, d, f): lb_charge(st, d, f, 1.2, 2, 10.0, 7, .18, 1.2, NC, (2.1, 1.3, .6, 0), FLV, FLS, WARM, FLC)
def release(st, d, f): lb_release(st, d, f, (18, 30, 33, 24, 13, 0, 0, 0), 6, .78, (1.8, 1.7, 1.3, .9, .6, 0, 0, 0), 11, (5.0, 8.0), .50, FLV, FLS, (1.6, .9), 99, WARM, FLC)


def flight(st, d, f, off=(0, 0)):
    lb_flight(st, d, f, off, 34, 2.5, 21, 1.3, .22, 1, N, FLV, FLS, .40, (2.3, 1.4, .6, 0), .12, (.45, 1.0, 1.7), WARM, FLC)
    F = Fly(d); u = F.at(1); L0 = 34 * min(1.45, 1 / max(.5, math.hypot(u[0], u[1]))); x0, y0 = FX + off[0], FY - FLY + off[1]; T = f % N; P = []
    for j, (s, l) in enumerate(((.30, 7.5), (.55, 6.0), (.80, 4.5))):     # small flames run up off the bolt and lag behind it
        m = F.at(7 - L0 * s); P.append((x0 + m[0], y0 + m[1] - 1, l * (.8 + .2 * math.sin(2 * math.pi * (T / N + j / 3))), 2.6 - .4 * j, -.35 * d.dx))
    flames(st.trail, T, P, 40, 1.35)


def leap(f):
    """the arc over to the landing place: the straight jagged bolt bent up into a high arc"""
    x, y = FX, FY - ZB; x2, y2 = jland(); y2 -= 2; L = math.hypot(x2 - x, y2 - y); ux, uy = (x2 - x) / L, (y2 - y) / L; out = []
    for P, k in fork(JS, (x, y), (x2, y2), f, 9, .045, 1, .35, .5, .12):
        Q = []
        for px, py in P: s = clamp(((px - x) * ux + (py - y) * uy) / L); Q.append((px, py - 4 * LEAP * s * (1 - s)))
        out.append((Q, k))
    return out


def impact(st, f):
    if 2 <= f: fb_scorch(st, 11, clamp(1 - (f - 12) / 6), clamp(1 - (f - 3) / 6), 4)
    lb_impact(st, f, SPLIT, ROOTS, 13, (2.8, 2.6, 1.8, 1.1, .6), (6.0, 4.8, 2.6), (12, 10, 10), 2, 0, .72, 46, 1.8, FLV, FLS, FLD, FLC, HOTR)
    for fr, lay in ((False, st.back), (True, st.front)): fine(lay, fb_crown(f, f, CROWN, 1, 3.0, (8, 12), 1.8, 9, fr))
    fb_spray(st, f, 12, 31, (3, 6.5), (2, 4.5), 10, (5, 9))
    g = f - 3; x2, y2 = jland(); J = jroots()                           # the leap: a thin feeler, then the burning bolt in a high arc
    if 0 <= g < 1: volt(st.back, leap(0), .9, FLS, hot=.8, halo=(0, .7, 1.4), end=.8)
    elif 1 <= g < 5: k = int(g) - 1; volt(st.back, leap(k), (2.4, 2.1, 1.3, .6)[k], FLV, hot=(1, 1, .7, .4)[k], side=FLS)
    if g >= 1:
        J.crack(st.ground, min(1, .4 + .25 * (g - 1)), heat=clamp(1 - (g - 2) / 5), fade=.3, thin=.65); J.crawl(st.ground, int(g - 1), .5, 1.5, hold=2, cols=FLV)
        if g < 3: core(st.impact, x2, y2 - 2, (3.2, 2.0)[int(g - 1)], int(g), cols=FLC, grow=(2.2, 1.3, .6, 0))
        sp = [(-3.0, 1.0, 11, 4.0, -.25, 0), (2.6, -.5, 8, 3.4, .2, .6), (6.0, 1.5, 5, 2.6, .35, 1.2)]       # forks of fire thrown up where it lands, uneven
        L = []
        for i, (dx, dy, l, w, ln_, dl) in enumerate(sp):
            q = g - 1 - dl
            if q < 0: continue
            up = 1 - (1 - min(1, q / 2.5)) ** 2; sink = clamp((g - 6 - dl * .5) / 4)
            if sink < 1: L.append((x2 + dx, y2 + dy, -math.pi / 2 + ln_, l * up * (1 - .35 * sink), w * (.7 + .3 * up), (.5 if i % 2 else -.5), i * 1.3, 1.7 - .35 * sink, .55 * sink ** 1.3, .12))
        if L: fine(st.front if y2 > FY else st.back, licks8(f, 12, L, 17, .34, .45, .6))
        lb_flood(st, x2, y2, 24 * (1, .95, .85, .7, .55, .4)[min(int(g - 1), 5)], (.40, .34, .24, .15, .08, .04, 0)[min(int(g - 1), 6)], 70, *FLD)


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    fb_scorch(st, 11, .55 * (1 - k), 0, 4)
    lb_residue(st, f, ROOTS, 13, end, NF, NE_, 3, 1.8, FLV, FLS, .08, WARM, HOTR)
    jroots().crack(st.ground, 1, 0, .3 + .7 * k, thin=.65)
    x2, y2 = jland()
    for x, y, s, i in TUFTS_ + ((x2 - FX + 1, y2 - FY, 6.5, 5),):          # little fires on his left and where the arc landed; they shrink and go out at the end
        G = tuft(T, NF, FX + x, FY + y, s * (1 - k) ** .8, i, 1.6)
        if G is not None: fine(st.back if y < 0 else st.front, G)


def wall(st, d, f):
    lb_wall(st, d, f, ((-2.2, 18), (-.45, 14), (1.75, 11), (2.85, 8)), 5, (2.4, 2.1, 1.4, .8, .4), (4.5, 3.0), 0, NW_, FLV, FLS, .44, WARM, FLC, '#2a1418')
    x, y = FX, FY - FLY
    if 1 <= f < 8: flames(st.impact, f, [(x - 5, y + 3, 11 * (1 - (f - 1) / 8), 4.2, -.2), (x + 5, y + 6, 7 * (1 - (f - 1) / 8), 3.2, .2)], 50, 1.75)
    if f < 9: fb_spray(st, f, 7, 33, (2, 4.5), (1, 3), FLY - 4, (5, 8))


def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (1, 'fire_up'), (3, 'arc_feeler'), (4, 'arc_strikes')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 54)
    if phase == 'impact': x, y = ground(0, 0, JUMP[1], JUMP[0]); m['chain_targets_px'] = [[round(x), round(y)]]       # where the arc lands, from impact_center; the game may aim it at a real enemy
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 2800, 2400)
