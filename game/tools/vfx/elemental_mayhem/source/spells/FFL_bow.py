"""FFL bow - the Blazing Arc arrow (tier 3): a river of plasma. While she draws, a small sun of white-gold fire burns on the arrow head, violet and amber arcs swing round it and flames lick up off it.
On the release a burning forked burst: a white-gold flash past the bow, long crooked strokes in amber with a violet coat (the long ones fork twice), flames and embers at their root (clear of her).
The arrow flies as a heavy amber bolt with a dark violet outline, a magenta-orange twin and tall flames running off it. Where it strikes an enemy it BLASTS: a white-gold flash and uneven branches,
fire bursts out to both sides of him (one side bigger), a tree of lightning stands up behind him in the gap, the ground is scorched and its glowing edge runs out (34 px, the game's blast),
burning gobs are thrown on arcs, mostly to his left and back right, and keep burning where they land. The branches burn into the earth, glow and cool. Embers rise; then the fires go out.
Built on the lb_* kit of L_bow (with the dark outline the warm bolts need on sand), the fire kit of F_bow and FFE's debris; colours of the accepted FFL / FL (forward)."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_impact, lb_residue, lb_wall, lb_draw, lb_flood, LbRoots, iv
from F_bow import WARM, fb_crown, fb_spray, fb_scorch, fb_core, fb_rising, fb_burst
from FF_bow import big
from FFF_sword import fine
from fire8 import licks8, tuft
from FFE import Debris
from FL_bow import FLV, FLS, FLC, FLD, HOTR, flames
import L_bow as LB

ID, NAME, TIER = 'FFL', 'Blazing Arc', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 12, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
INK = '#24104f'                                                         # the dark violet outline of the warm bolts

SPLIT = ((-2.55, 32), (-.6, 24), (.95, 15), (2.35, 11), (-1.5, 9))
ROOTS = ((-.30, 38), (2.70, 32), (1.25, 17), (-2.10, 24), (.50, 12), (-1.2, 10))
#        the blast: angle on the ground, distance, length, width, lean, delay. A big half on his left, a smaller one on his right, the tall ones lean outward
BLAST = ((3.05, 8, 40, 12.0, -.50, 0), (2.5, 12, 28, 9.0, -.70, .5), (-2.7, 10, 32, 10.0, -.45, .3), (-2.15, 6, 20, 7.0, -.25, 1.0),
         (.10, 9, 28, 9.0, .48, .3), (-.5, 8, 20, 7.0, .32, .9), (.7, 12, 14, 5.5, .60, 1.3))
GOBS = ((-2.95, 3.3, 5.2, 3.6), (-2.45, 2.5, 6.2, 3.0), (2.75, 3.0, 5.0, 3.2), (-.42, 3.7, 4.8, 3.4), (-.75, 2.3, 6.4, 2.8))      # burning gobs: way, speed, upward speed, size. Left and back right
TREE = 62                                                                # how high the tree of lightning stands


@lru_cache(None)
def _gobs():
    D = Debris(1.25, .30)
    for i, (a, v, vz, s) in enumerate(GOBS): D.add(2, FX + math.cos(a) * 8, FY + math.sin(a) * 4, a, v, vz, s, 140 + i, 6, .4, 1.0, 1.0, 1.0, 1)
    out = []
    for q in D.S:
        T = q['T']; land = next((i for i in range(1, 60) if T[i][2] <= 0), 59); out.append((q, land, T[59]))
    return out


def gobs(st, f):
    """the gobs fly on arcs, a short flame streaming behind each; where they land they keep burning"""
    for i, (q, land, rest) in enumerate(_gobs()):
        k = f - q['f']
        if k < 0: continue
        if k <= land:
            x, y, z, _ = q['T'][k]; x1, y1, z1, _ = q['T'][min(59, k + 1)]; a = math.atan2((y - z) - (y1 - z1), x - x1); s = q['size']
            st.shade(x + 1, y + 1, s * .9, s * .4); lay = st.debris if y > FY - 3 else st.back
            big(lay, np.maximum(fb_core(x, y - z, s * .62, 1.5), licks8(f, 12, [(x, y - z, a, s * 3.4, s * 1.5, (.4 if i % 2 else -.4), i * 1.7, 1.35, 0, .08)], 150 + i, .3, .25, .7)))
        else:
            x, y = rest[0], rest[1]; G = tuft(f, 12, x, y, 6.5 * min(1, (k - land) / 2) * (1 - clamp((f - 15) / 6) * .35), i, 1.7)
            if G is not None: fine(st.front if y > FY else st.back, G)


LOBES = ((-11, -1, 17, 12), (3, 1, 12, 10), (-23, 3, 9, 7), (13, -5, 8, 6), (-5, 8, 11, 7), (-16, -8, 8, 5))      # the burn: lobes in ground px (x, y, rx, ry), heavy on his left where the bigger half of the blast went


@lru_cache(None)
def _burn():
    """-> (burnt, deep, gaps, edge parts that can glow): uneven, lobed, lopsided, with sand showing through"""
    from sim import noise as lumpy, _gx, _gy
    X, Y = _gx - FX, (_gy - FY) / K; F = np.full((H, W), -9, np.float32)
    for cx, cy, rx, ry in LOBES: F = np.maximum(F, 1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2)
    F = F + .38 * lumpy(201, 7, 3); m = F > 0; deep = m & (F > .62 + .2 * lumpy(202, 5, 2)); gap = m & (lumpy(203, 4, 2) > .42) & ~deep
    e = m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); glow = e & (lumpy(204, 9, 2) > .18)
    return m, deep, gap, glow


def burn(st, k=1.0, grow=1.0, heat=0.0):
    """the burnt ground; grow 0..1 = how far it has run out; heat = its edge still glowing in parts"""
    if k <= .03: return
    m, deep, gap, glow = _burn()
    from sim import _gx, _gy
    if grow < 1: R = np.hypot(_gx - FX, (_gy - FY) / K); lim = R < 6 + 34 * grow; m, deep, gap, glow = m & lim, deep & lim, gap & lim, glow & lim & (R > 2 + 34 * grow - 6)
    g = st.ground; g.alpha = .50 * k; g.put(m & ~gap, hx('#2a1418')); g.alpha = .22 * k; g.put(gap, hx('#2a1418')); g.alpha = .70 * k; g.put(deep, hx('#1c0e14')); g.alpha = 1.
    if heat > .05: g.alpha = min(1, heat); g.put(glow, FIRE[2] if heat > .5 else FIRE[1]); g.alpha = 1.


def charge(st, d, f):
    lb_charge(st, d, f, 1.4, 3, 11.0, 7, .22, 1.3, NC, (2.4, 1.5, .7, 0), FLV, FLS, WARM, FLC)
    if d.name == 'S': return                                             # facing the viewer the point sits on her body: no flames there
    g, t = LB.fb_head(d, 11); T = f % NC
    flames(cast_layer(st, d), T, [(t[0] - 2, t[1] - 2, 7.5, 3.0, -.3), (t[0] + 2, t[1] - 1, 6.0, 2.6, .3), (t[0], t[1] - 3, 9.0, 3.2, 0)], 20, 1.6)


def release(st, d, f):
    lb_release(st, d, f, (24, 40, 46, 36, 22, 8, 0, 0), 5, 1.15, (2.1, 2.0, 1.5, 1.0, .6, .4, 0, 0), 13, (6.0, 9.0), .62, FLV, FLS, (3.0, 2.2, 1.0), 30, WARM, FLC, INK)
    if f < 5:                                                            # flames at the root of the burst
        x, y, ux, uy, ax = LB.fff_clear(d, 6.0, 9.0); k = (1, 1, .8, .55, .3)[f]
        flames(cast_layer(st, d), f, [(x - 3, y + 2, 10 * k, 4.0 * k, -.5), (x + 3, y + 2, 8 * k, 3.4 * k, .5), (x, y + 3, 12 * k, 4.6 * k, 0)], 26, 1.7)


def flight(st, d, f, off=(0, 0)):
    lb_flight(st, d, f, off, 42, 3.0, 23, 1.5, .26, 2, N, FLV, FLS, .38, (2.6, 1.6, .7, 0), .12, (.45, 1.0, 1.7), WARM, FLC, INK)
    F = Fly(d); u = F.at(1); L0 = 42 * min(1.45, 1 / max(.5, math.hypot(u[0], u[1]))); x0, y0 = FX + off[0], FY - FLY + off[1]; T = f % N; P = []
    for j, (s, l) in enumerate(((.22, 10.5), (.42, 9.0), (.62, 7.0), (.82, 5.0))):
        m = F.at(7 - L0 * s); P.append((x0 + m[0], y0 + m[1] - 1, l * (.8 + .2 * math.sin(2 * math.pi * (T / N + j / 4))), 3.2 - .4 * j, -.35 * d.dx))
    flames(st.trail, T, P, 40, 1.5)


def impact(st, f):
    if f >= 1: burn(st, 1.0, 1 - .55 ** (f - .5), max(.3, clamp(1 - (f - 2) / 7)))      # the blast: the burn and its glowing edge run out to 34 px; parts of the edge keep a low glow
    lb_impact(st, f, SPLIT, ROOTS, 17, (3.2, 3.0, 2.2, 1.4, .8), (7.0, 5.6, 3.0), (12, 10, 10), 3, 0, .80, 60, 2.1, FLV, FLS, FLD, FLC, HOTR, INK)
    if f < 5: big(st.impact, np.maximum(fb_burst(f, FX, FY - 12, (12, 18, 20, 16, 10)[f], (2.0, 2.0, 1.85, 1.6, 1.3)[f], 9, 5), fb_core(FX, FY - 12, (6, 4.5, 2.5, .1, .1)[f], 2.0)))      # the white blow
    for fr, lay in ((False, st.back), (True, st.front)): big(lay, fb_crown(f, f, BLAST, 0, 2.5, (7, 12), 1.9, 19, fr, .4))
    x, y = FX, FY - ZB
    if 1 <= f < 7:                                                       # the tree of lightning stands up behind him, in the gap between the two halves of the blast
        k = f - 1; T_ = fork(171, (x + 1, y), (x + 5, y - TREE), k // 2, 4, .14, 3, .42, .4, .14, 0, 1, .7)
        iv(INK, st.back, T_, (3.4, 3.2, 2.6, 1.8, 1.1, .6)[k], FLV, hot=(1, 1, .9, .7, .5, .3)[k], halo=(.6, 1.5, 2.4), end=.15, side=FLS)
    gobs(st, f)
    fb_spray(st, f, 16, 37, (3, 7), (2, 5), 12, (5, 9))
    if 2 <= f < 9: lb_flood(st, FX, FY, (50, 64, 66, 60, 52, 44, 36)[f - 2], (.40, .44, .34, .25, .17, .10, .05)[f - 2], 180 + f // 2, *FLD)


def residue(st, f, end=False):
    k = clamp((f + 1) / NE_) if end else 0.0; T = (NF + f) if end else f % NF
    burn(st, 1 - k, 1.0, .3 * (1 - k) * (.8 + .2 * math.sin(2 * math.pi * T / NF)))
    lb_residue(st, f, ROOTS, 17, end, NF, NE_, 4, 2.1, FLV, FLS, .09, WARM, HOTR)
    for i, (q, land, rest) in enumerate(_gobs()):                         # the gobs burn on where they lie, then go out
        G = tuft(T, NF, rest[0], rest[1], 6.5 * .65 * (1 - k) ** .8, i, 1.6)
        if G is not None: fine(st.front if rest[1] > FY else st.back, G)
    G = tuft(T, NF, FX - 12, FY - 1, 9.0 * (1 - k) ** .8, 7, 1.7)
    if G is not None: fine(st.back, G)
    fb_rising(st, T, 4, 61, NF, NF if end else None, 14)


def wall(st, d, f):
    lb_wall(st, d, f, ((-2.3, 24), (-.4, 20), (1.7, 13), (2.8, 9), (.75, 15)), 5, (2.8, 2.5, 1.7, 1.0, .5), (5.5, 3.6), 0, NW_, FLV, FLS, .56, WARM, FLC, '#2a1418', INK)
    x, y = FX, FY - FLY
    if f < 10: flames(st.impact, f, [(x - 6, y + 3, 15 * (1 - f / 10), 5.0, -.25), (x + 5, y + 6, 10 * (1 - f / 10), 3.8, .25), (x - 1, y - 4, 8 * (1 - f / 10), 3.0, 0)], 50, 1.8)
    fb_spray(st, f, 10, 39, (2, 5), (1, 3.5), FLY - 4, (5, 9))


def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (0, 'blast'), (1, 'lightning_tree'), (2, 'gobs_thrown')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 56)
    if phase == 'impact': m['tall_px'] = TREE + ZB + 4; m['blast_radius_px'] = 34
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3000, 2600)
