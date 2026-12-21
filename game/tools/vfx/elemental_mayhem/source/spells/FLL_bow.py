"""FLL bow - the Fire Storm arrow (tier 3). While she draws, a white-gold spark in an amber coat burns on the arrow head inside amber and violet arcs; flames lick up off it and embers rise.
On the release a burning forked burst past the bow (clear of her), and one thin burning bolt shoots up out of it into the sky: it calls the storm. The arrow flies as a heavy amber bolt with a dark violet
outline, flames running off it and embers dripping from it. Where it strikes an enemy the storm answers in beats: a flash and uneven branches; then a burning bolt cracks down out of the sky onto him and the
ground bursts into fire round him (mostly on one side); then a second one strikes further out behind him on the right; then two at once, on his left and in front on his right. Every strike throws up fire, leaves a fire burning and
burns its roots into the earth. Embers fly. The burn under him is lobed and lopsided; the fires burn on, the roots cool, embers rise; then it goes out.
Built on the lb_* kit of L_bow (with the dark outline of the warm bolts), the fire kit of F_bow / FF_bow; colours of the accepted FLL / FL (forward): white-gold thread, amber body, violet coat, soot-violet."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_impact, lb_residue, lb_wall, lb_draw, lb_flood, LbRoots, iv
from F_bow import WARM, fb_crown, fb_spray, fb_core, fb_rising, fb_burst
from FF_bow import big
from FFF_sword import fine
from fire8 import licks8, tuft, embers
from core import ground
from FL_bow import FLV, FLS, FLC, FLD, HOTR, flames
import L_bow as LB

ID, NAME, TIER = 'FLL', 'Fire Storm', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 12, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
INK = '#24104f'

SPLIT = ((-2.55, 30), (-.6, 22), (.95, 14), (2.35, 10))
ROOTS = ((-.30, 34), (2.70, 28), (1.25, 15), (-2.10, 22), (.50, 11))
SKY = 100                                                                # how high above the ground the bolts start: clear of Kiana when she shoots from the north at bow range
#         frame, way on the ground, distance, width, seed. Beat 1 on him, beat 2 behind him on the right, beat 3 two at once, on his left and in front on his right
STRIKES = ((2, 0.0, 0, 4.0, 97), (7, -.55, 44, 2.8, 111), (11, 2.80, 46, 2.6, 123), (11, .55, 40, 2.2, 131))
SROOT = (((-.9, 13), (1.9, 9), (.4, 8)), ((2.2, 12), (-1.0, 9), (.9, 6)), ((-.4, 11), (2.5, 8)))
CROWN = ((3.0, 12, 24, 8.0, -.40, 0), (2.45, 15, 16, 6.0, -.60, .6), (-2.7, 13, 18, 6.5, -.35, .4), (.2, 12, 14, 5.0, .45, .9))      # fire round him on the first strike: left heavy
LOBES = ((-8, 0, 15, 11), (6, 2, 11, 8), (-19, 2, 8, 6), (10, -5, 7, 5), (-3, 7, 9, 6))


def spot(i):
    fr, a, q, w, s = STRIKES[i]; return (FX, FY) if q == 0 else ground(FX, FY, q, a)


@lru_cache(None)
def sroots(i): x, y = spot(i); R_ = LbRoots(85 + i, x, y, SROOT[i - 1], 1.4); R_.hc = HOTR; return R_


@lru_cache(None)
def _burn():
    from sim import noise as lumpy, _gx, _gy
    X, Y = _gx - FX, (_gy - FY) / K; F = np.full((H, W), -9, np.float32)
    for cx, cy, rx, ry in LOBES: F = np.maximum(F, 1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2)
    F = F + .38 * lumpy(211, 7, 3); m = F > 0; deep = m & (F > .62 + .2 * lumpy(212, 5, 2)); gap = m & (lumpy(213, 4, 2) > .42) & ~deep
    e = m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); glow = e & (lumpy(214, 9, 2) > .18)
    return m, deep, gap, glow


def burn(st, k=1.0, grow=1.0, heat=0.0):
    """the burnt ground under him: lobed, lopsided, sand showing through, its edge glowing in parts"""
    if k <= .03: return
    from sim import _gx, _gy
    m, deep, gap, glow = _burn()
    if grow < 1: R = np.hypot(_gx - FX, (_gy - FY) / K); lim = R < 4 + 28 * grow; m, deep, gap, glow = m & lim, deep & lim, gap & lim, glow & lim & (R > 28 * grow - 2)
    g = st.ground; g.alpha = .50 * k; g.put(m & ~gap, hx('#2a1418')); g.alpha = .22 * k; g.put(gap, hx('#2a1418')); g.alpha = .70 * k; g.put(deep, hx('#1c0e14')); g.alpha = 1.
    if heat > .05: g.alpha = min(1, heat); g.put(glow, FIRE[2] if heat > .5 else FIRE[1]); g.alpha = 1.


def charge(st, d, f):
    lb_charge(st, d, f, 1.4, 3, 11.0, 7, .22, 1.3, NC, (2.4, 1.5, .7, 0), FLV, FLS, WARM, FLC)
    if d.name == 'S': return
    g, t = LB.fb_head(d, 11); T = f % NC; lay = cast_layer(st, d)
    flames(lay, T, [(t[0] - 2, t[1] - 2, 7.0, 2.8, -.3), (t[0] + 2, t[1] - 2, 8.5, 3.0, .25)], 22, 1.6)
    P = [(t[0] + r.uniform(-4, 4) + math.sin(age + j), t[1] - 3 - age * 2.2, 0, -2, age / life, 1) for j, age, life, r in cyc(T, NC, 4, (5, 7), 24)]      # embers rise off it
    embers(lay, P)


def release(st, d, f):
    lb_release(st, d, f, (22, 38, 44, 34, 20, 8, 0, 0), 5, 1.10, (2.0, 1.9, 1.4, .9, .6, .4, 0, 0), 13, (6.0, 9.0), .60, FLV, FLS, (2.8, 2.0, 1.0), 30, WARM, FLC, INK)
    if d.dy <= 0 and f < 6:                                              # one thin burning bolt shoots up out of the burst into the sky: it calls the storm. Never facing the viewer: it would cross her
        x, y, ux, uy, ax = LB.fff_clear(d, 6.0, 9.0); top = y - 18 - 70 * min(1, (f + 1) / 2); s = 1 if d.dx >= 0 else -1
        T_ = fork(41 + f // 2, (x, y - 4), (x + 8 * s, top), f, 5, .12, 1, .35, .5, .12)
        iv(INK, cast_layer(st, d), T_, (1.6, 1.8, 1.5, 1.0, .6, .3)[f], FLV, hot=(1, 1, .9, .6, .4, .3)[f], halo=(.4, 1.0, 1.7), end=.2, side=FLS, cut=(0, 0, 0, .2, .45, .7)[f])


def flight(st, d, f, off=(0, 0)):
    lb_flight(st, d, f, off, 42, 3.0, 23, 1.5, .26, 2, N, FLV, FLS, .38, (2.6, 1.6, .7, 0), .12, (.45, 1.0, 1.7), WARM, FLC, INK)
    F = Fly(d); u = F.at(1); L0 = 42 * min(1.45, 1 / max(.5, math.hypot(u[0], u[1]))); x0, y0 = FX + off[0], FY - FLY + off[1]; T = f % N; P = []
    for j, (s, l) in enumerate(((.25, 9.0), (.5, 7.0), (.75, 5.0))):
        m = F.at(7 - L0 * s); P.append((x0 + m[0], y0 + m[1] - 1, l * (.8 + .2 * math.sin(2 * math.pi * (T / N + j / 3))), 3.0 - .4 * j, -.35 * d.dx))
    flames(st.trail, T, P, 40, 1.5)
    E = []
    for j, age, life, r in cyc(T, N, 5, (4, 6), 44):                    # embers drip from the bolt and fall behind it
        m = F.at(7 - L0 * r.uniform(.2, .9)); E.append((x0 + m[0] - d.dx * age * 1.5, y0 + m[1] + 1 + age * 1.4 + .25 * age * age, 0, 1.5, age / life, 1 + (j % 3 == 0)))
    embers(st.trail, E)


def strike(st, f, i):
    """one burning bolt out of the sky; it throws up fire where it lands, leaves a fire and burns roots into the earth"""
    fr, a, q, w, s = STRIKES[i]; g = f - fr; x, y = spot(i); main = i == 0; yb = y - (ZB if main else 2); top = (x + (12 if main or x >= FX else -14), FY - SKY)      # the side bolts lean outward, away from him
    if g == -1: iv(None, st.back, fork(s + 7, (x, yb - 4), (top[0] - 4, top[1] + 28), 0, 4, .14, 1, .4, .5, .12), .9, FLS, hot=.8, halo=(0, .7, 1.4), end=.8)      # a feeler reaches up first
    if 0 <= g < 5:
        T_ = fork(s, top, (x, yb), g // 2, 5, .15, 2 if main else 1, .34, .3, .14, 0, 1, .6)
        iv(INK, st.back if (main or y < FY) else st.front, T_, w * (1, .92, .7, .45, .25)[g], FLV, hot=(1, 1, .85, .6, .35)[g], halo=(.6, 1.6, 2.6), end=.85, side=FLS)
        if g < 2: core(st.impact if main else st.front, x, yb, (w * 2.0, w * 1.5)[g], g, cols=FLC, grow=(3.0, 2.0, .9, 0), sq=.75)
    if g >= 0 and not main:
        R_ = sroots(i); R_.crack(st.ground, min(1, .4 + .25 * g), heat=clamp(1 - (g - 2) / 5), fade=.3, thin=.65); R_.crawl(st.ground, g, .5, 1.5, hold=2, cols=FLV)
        sp = [(-2.0, 1.0, 13, 4.2, -.12, 0), (3.0, 0.0, 8, 3.2, .18, .5), (6.5, 1.5, 5, 2.4, .30, 1.0)]      # fire thrown up where it lands: upright, uneven
        L = []
        for j, (dx, dy, l, ww, ln_, dl) in enumerate(sp):
            q_ = g - dl
            if q_ < 0: continue
            up = 1 - (1 - min(1, q_ / 2.5)) ** 2; sink = clamp((g - 5 - dl * .5) / 4)
            if sink < 1: L.append((x + dx, y + dy, -math.pi / 2 + ln_, l * up * (1 - .45 * sink), ww * (.7 + .3 * up), (.5 if j % 2 else -.5), j * 1.3 + i, 1.8 - .35 * sink, .55 * sink ** 1.3, .12))
        if L: big(st.front if y > FY else st.back, licks8(f, 12, L, 17 + i, .34, .45, .6))
        G = tuft(f, 12, x, y, 7.0 * clamp((g - 3) / 3), i, 1.7)          # the fire it leaves
        if G is not None: fine(st.front if y > FY else st.back, G)
        lb_flood(st, x, y, 26 * (1, .95, .85, .7, .55, .4)[min(g, 5)], (.42, .36, .26, .16, .08, .04, 0)[min(g, 6)], 70 + i, *FLD)


def impact(st, f):
    if f >= 2: burn(st, 1.0, 1 - .5 ** (f - 1.5), max(.3, clamp(1 - (f - 3) / 7)))
    lb_impact(st, f, SPLIT, ROOTS, 19, (3.0, 2.8, 2.0, 1.2, .7), (6.5, 5.2, 2.8), (12, 10, 10), 3, 0, .72, 54, 2.0, FLV, FLS, FLD, FLC, HOTR, INK)
    for fr, lay in ((False, st.back), (True, st.front)): big(lay, fb_crown(f, f, CROWN, 2, 2.5, (8, 12), 1.85, 23, fr, .4))
    G = tuft(f, 12, FX - 12, FY - 1, 9.0 * clamp((f - 8) / 3), 7, 1.7)  # the fire that stays on his left
    if G is not None: fine(st.back, G)
    for i in range(len(STRIKES)): strike(st, f, i)
    fb_spray(st, f - 2, 14, 41, (3, 6.5), (2, 5), 10, (5, 9))
    if 2 <= f < 9: lb_flood(st, FX, FY, (56, 70, 72, 66, 56, 46, 38)[f - 2], (.48, .52, .40, .30, .20, .12, .06)[f - 2], 190 + f // 2, *FLD)


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    burn(st, 1 - k, 1.0, .3 * (1 - k) * (.8 + .2 * math.sin(2 * math.pi * T / NF)))
    lb_residue(st, f, ROOTS, 19, end, NF, NE_, 4, 2.0, FLV, FLS, .09, WARM, HOTR)
    for i in range(1, len(STRIKES)):
        sroots(i).crack(st.ground, 1, 0, .3 + .7 * k, thin=.65); x, y = spot(i)
        G = tuft(T, NF, x, y, 7.0 * (1 - k) ** .8, i, 1.6)
        if G is not None: fine(st.front if y > FY else st.back, G)
    G = tuft(T, NF, FX - 12, FY - 1, 9.0 * (1 - k) ** .8, 7, 1.7)
    if G is not None: fine(st.back, G)
    fb_rising(st, T, 4, 63, NF, NF if end else None, 14)


def wall(st, d, f):
    lb_wall(st, d, f, ((-2.3, 24), (-.4, 20), (1.7, 13), (2.8, 9), (.75, 15)), 5, (2.8, 2.5, 1.7, 1.0, .5), (5.5, 3.6), 0, NW_, FLV, FLS, .56, WARM, FLC, '#2a1418', INK)
    x, y = FX, FY - FLY
    if f < 10: flames(st.impact, f, [(x - 6, y + 3, 14 * (1 - f / 10), 4.6, -.25), (x + 5, y + 6, 10 * (1 - f / 10), 3.6, .25)], 52, 1.8)
    fb_spray(st, f, 10, 43, (2, 5), (1, 3.5), FLY - 4, (5, 9))
    P = [(x + r.uniform(-8, 8), y + 4 + age * 2.0 + .3 * age * age, 0, 2, age / life, 1) for j, age, life, r in cyc(f, NW_, 5, (4, 6), 46, None, NW_ - 4)]      # embers drip down the wall
    embers(st.debris, P)


def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release'), (1, 'storm_called')], 'impact': [(0, 'impact'), (0, 'flash')] + [(fr, 'sky_strike') for fr, *_ in STRIKES[:3]], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 58)
    if phase == 'impact': m['tall_px'] = SKY + 6; m['strike_points_px'] = [[round(ground(0, 0, q, a)[0]), round(ground(0, 0, q, a)[1])] for fr, a, q, w, s in STRIKES]
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3100, 2700)
