"""FE bow - the Fire Rock arrow (tier 2). While she draws, the arrow head turns to stone: a small burnt-umber rock with glowing seams, flames licking up off it. On the release a bright cone of fire bursts
forward past the bow. The arrow flies as a tumbling, glowing stone point with a burning trail. Where it strikes an enemy it bursts white-hot: stone slabs break up out of the ground round him with fire
bursting between them, glowing stones are thrown out and bounce, and a long glowing crack runs out over the floor; the slabs sink back, the stones lie glowing, the cracks breathe with running light and cool.
The game moves the arrow (260 px/s). Nothing here contains a bow or a character, and nothing knows how far it flies."""
from fire8 import *
import cv2
from functools import lru_cache
from FFF_sword import faceless, fine
from sim import rotm, crystal3
from core import YY, XX
from dirs import Dir
import FFE as M
from FFE import LAVA, BAS6, NV, rock, crag, Debris, med, grow1
from FE import UMB
from F_bow import (TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP, WARM, HOT_, fb_head, fb_core, fb_charge, fb_start, fb_burst, fb_crown, fb_spray, fb_rising, fb_wisps, fb_wall, fb_meta, fb_timeline,
                   NEXT, view)
from FF_bow import big, back, ff_flight, ff_fires
from FFF_bow import fff_release

ID, NAME, TIER = 'FE', 'Fire Rock', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 18, 10, 12, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}


# ------------------------------------------------------------------------------------------------ the stone point
def fe_point(lay, x, y, size, T, N_, heat=1.0, seed=5, spin=True):
    """the arrow head turned to a small burnt-umber stone with glowing seams; in flight it tumbles once per loop"""
    w = (T % N_) / N_; R = rotm(2 * math.pi * w if spin else .6, .55, .3); rock(lay, x, y, size, R, seed, UMB, heat, 1.0, 1.25, 11, 7, .20)


def charge(st, d, f):
    s = 1 - .35 * max(0, d.dy)                                          # facing S the head lies before her chest: keep it small there
    g, t = fb_head(d, 10); lay = cast_layer(st, d); w = f / NC
    fb_charge(st, d, f, 1.0, 10, 3, 7, .18, 3, big, 8.0 * s)
    fe_point(lay, t[0] - 1.5 * d.dx, t[1] - 1.5 * d.dy, 4.8, f, NC, .85 + .2 * math.sin(2 * math.pi * w * 2), 5, False)
    st.pool(t[0], FY + 2 + d.dy * 6, 24, WARM, .10 * (1 + .18 * math.sin(2 * math.pi * w * 2)))


def release(st, d, f): fff_release(st, d, f, (12, 20, 23, 18, 11, 5, 0, 0), 6, .48)


def flight(st, d, f, off=(0, 0)):
    """the burning stone point: FF's sheets of flame, a little shorter, behind a tumbling glowing stone"""
    ff_flight(st, d, f, off, 25, 3, 6.0, 7, 21, 10, 0, .24, 2.0, 1.25, 16, .30, None, DEEP, 1, 1.1, .16, .16)
    F = Fly(d); h = F.at(6); x, y = FX + off[0] + h[0], FY - FLY + off[1] + h[1]; fe_point(st.projectile, x, y, 5.0, f % N, N, 1.05, 5)


# ------------------------------------------------------------------------------------------------ the hit
SLABS = ((-2.55, 17, 24, 9.0, 1, 11), (-.55, 16, 20, 8.0, 1, 23), (2.95, 19, 15, 7.0, 2, 37), (.75, 16, 13, 6.5, 2, 41), (2.15, 15, 10, 5.5, 3, 43))      # stone slabs that break up out of the ground: angle, distance, length, width, frame born, seed
CROWN = ((-1.57, 4, 38, 9.0, -.05, 1), (-2.3, 12, 26, 7.0, -.45, 2), (-.85, 12, 28, 7.5, .40, 1), (-2.9, 18, 16, 5.5, -.75, 3), (-.2, 18, 15, 5.5, .70, 3), (2.4, 12, 13, 5.0, -.5, 3), (.8, 13, 14, 5.2, .5, 2))
THROW = ((-2.45, 4.6, 3.6, 5.2), (-1.95, 2.9, 3.9, 4.4), (-.45, 4.3, 3.3, 5.0), (.55, 3.1, 3.0, 4.6), (2.75, 3.7, 3.5, 4.8))      # glowing stones thrown out: way, speed, upward speed, size
FIRES = ((-21, -3, 12.0, 0), (19, 0, 10.0, 3))


CRACKS = ((-.30, 40, 2.6, 13, .5), (.75, 22, 2.0, 17, .6), (2.55, 30, 2.2, 19, .45), (-2.55, 16, 1.8, 23, 0), (-1.75, 11, 1.5, 29, 0))      # angle, length, width, seed, where it branches (0 = never)


class FeCracks:
    """a few jagged cracks of clearly different lengths that thin to nothing at their tips (no dark tip blobs), with a gap on one side; each long one branches once"""
    def __init__(s, spec):
        r_ = np.full((H, W), 9.0, np.float32); wd = np.zeros((H, W), np.float32); sl = np.zeros((H, W), np.float32); paths = []
        for a, l, w, seed, br in spec:
            P = M.jagged(seed, FX, FY, a, l, 7, .45); paths.append((P, w, 0.0))
            if br:
                j = max(1, int(len(P) * br)); s0 = sum(math.hypot(q[0] - o[0], (q[1] - o[1]) / K) for o, q in zip(P[:j], P[1:j + 1])); g = 1 if seed % 2 else -1
                paths.append((M.jagged(seed + 100, *P[j], a + g * .75, l * .38, 6, .4), w * (1 - s0 / l) * .8, s0))
        for P, w, s0 in paths:
            L = [0.0]
            for o, q in zip(P, P[1:]): L.append(L[-1] + math.hypot(q[0] - o[0], (q[1] - o[1]) / K))
            tot = L[-1] + 1e-6
            for i, (o, q) in enumerate(zip(P, P[1:])):
                dx, dy = q[0] - o[0], (q[1] - o[1]) / K; t = np.clip(((XX - o[0]) * dx + (YY - o[1]) / K * dy) / (dx * dx + dy * dy + 1e-6), 0, 1); d = np.hypot(XX - o[0] - t * dx, (YY - o[1]) / K - t * dy)
                u = (L[i] + t * (L[i + 1] - L[i])) / tot; ww = w * (1 - u) ** 1.15 * (.85 + .15 * np.sin(u * 9 + i)); rr = d / np.maximum(ww, 1e-3); k = rr < r_; r_[k] = rr[k]; wd[k] = ww[k]; sl[k] = (s0 + u * tot)[k]
        s.r, s.w, s.sl = r_, wd, sl; s.rho = np.hypot(XX - FX, (YY - FY) / K)

    def draw(s, cv, reach, heat=1.0, glow=20.0, pulse=0.0):
        """reach = px of crack open from the middle; heat 0..1.4 burns only near the middle (inside `glow` px); pulse = light running outward"""
        on = med((s.r < 1) & (s.sl < reach) & (s.w > .42)) | ((s.r < 1) & (s.sl < reach) & (s.w > .7))
        if not on.any(): return on
        cv.put(grow1(on) & ~on & (s.w > 1.15) & (s.sl < reach - 2), BAS6[0]); cv.put(on, BAS6[1]); cv.put(on & (s.r < .45) & (s.w > 1.4), BAS6[0])
        h = heat * np.clip(1 - s.rho / glow, 0, 1) ** .8 * (1.1 - .45 * s.r) + pulse * np.clip(1 - s.rho / (glow * 1.6), 0, 1) * (.5 + .5 * np.cos(s.sl / 5))
        for lv, c in ((.12, 0), (.26, 1), (.44, 2), (.64, 3), (.86, 4), (1.12, 5)): cv.put(on & (h > lv), LAVA[c])
        return on


@lru_cache(None)
def _rift(): return FeCracks(CRACKS)


@lru_cache(None)
def _throw():
    D = Debris(1.25, .36)
    for i, (a, v, vz, s) in enumerate(THROW): D.add(1, FX + math.cos(a) * 6, FY + math.sin(a) * 4, a, v, vz, s, 50 + i, 7, .5, 1.0, 1.0, 1.0, 18)
    return D


def stones(st, f, heat=1.0, keep=1.0):
    """the thrown stones: real arcs, a bounce, they roll out and lie glowing; the light of their seams fades with time and `heat`"""
    D = _throw()
    for q in D.S:
        if f < q['f']: continue
        x, y, z, ph = q['T'][min(59, f - q['f'])]; s = q['size'] * keep; k = 1 - min(.55, z / 110)
        if s < 1.6: continue
        st.shade(x + 1, y + 1, s * 1.1 * k, s * .5 * k)
        lay = st.back if y < FY - 2 else st.debris; h = heat * clamp(1.15 - (f - q['f']) / q['burn']) + .25 * heat
        rock(lay, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], UMB, min(1.1, h), 1.0, 1.0, 11, 6, .18)


def slabs(st, f, up_t):
    """stone slabs pushed up out of the ground round him, leaning outward: their broken edges glow; they rise, stand with fire bursting between them, then sink back. up_t(i) = how far slab i is out (0..1)"""
    for i, (a, r, l, w, b, seed) in sorted(enumerate(SLABS), key=lambda q: math.sin(q[1][0])):
        u = up_t(i)
        if u <= .05: continue
        x, y = FX + math.cos(a) * r, FY + math.sin(a) * r * K + 1; lay = st.back if math.sin(a) < .1 else st.front
        crystal3(lay, x, y, l, w, math.cos(a) * .55 + .08 * math.sin(i * 3.1), i * 1.3 + .4, .42, seed, UMB, u, NV, 4, 0, LAVA[4], .30 - .5 * max(0, math.sin(a)), YY < y + 1.5, .07)
        st.shade(x + 1, y + 1, w * .9 * u, w * .4 * u)


def impact(st, f):
    """a white burst; slabs of stone break up out of the ground round him with fire bursting between them; glowing stones are thrown and bounce; a long glowing crack runs out over the floor"""
    R_ = _rift(); g = st.ground
    M.stain(st, 30 * min(1, (f + 1) / 4), .46)
    R_.draw(g, 44 * min(1, (f + .5) / 5) ** .8, (1.4, 1.35, 1.3, 1.2, 1.1, 1.05, 1.0, .96, .92, .88, .85, .82, .8, .78, .76, .75, .74, .73)[f], 16 + 10 * clamp(1 - f / 8), .3 * clamp(1 - f / 10))
    if f < 5: big(st.impact, np.maximum(fb_burst(f, FX, FY - 14, (9, 15, 18, 15, 10)[f], (2.0, 1.95, 1.8, 1.5, 1.2)[f], 9, 5), fb_core(FX, FY - 14, (4.5, 3.2, 1.8, .1, .1)[f], 2.0)))
    up = lambda i: clamp((f - SLABS[i][4]) / 2.5) ** .7 * (1 - clamp((f - 11 - i * .5) / 5))
    slabs(st, f, up)
    die = (9, 15)
    back(st.back, fb_crown(f + 3, f, [(a, dd + 1, l * 1.12, w * 1.15, le * 1.2, dl) for a, dd, l, w, le, dl in CROWN], 1, 3.0, (die[0] - 1, die[1]), 1.45, 17, front=False, cool=.3))
    for fr_ in (False, True): big(st.front if fr_ else st.back, fb_crown(f, f, CROWN, 1, 2.6, die, 1.8, 9, front=fr_))
    stones(st, f)
    if f >= 10: ff_fires(st, f - NI, NF, FIRES, .5 + .5 * clamp((f - 10) / 6), least=5)
    fb_spray(st, f, 18, 61, (3, 8), (2.5, 6), 16, (6, 10))
    st.pool(FX, FY, 54, WARM, (.48, .54, .52, .48, .44, .40, .36, .33, .30, .28, .26, .24, .23, .22, .21, .20, .20, .20)[f]); st.pool(FX, FY - 2, 24, HOT_, (.36, .32, .25, .18, .12, .08, .05, .03, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0)[f])
    M.hush(st, .45)


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF; w = (T % NF) / NF; R_ = _rift()
    M.stain(st, 30, .46 * (clamp(k * 1.5) if end else 1))
    if k > .02: R_.draw(st.ground, 44 * (min(1, k * 1.4) if end else 1), (.73 * k ** 1.2 if end else .73) + .10 * k * math.sin(2 * math.pi * w * 2), 16)
    stones(st, 60, .55 * k, clamp(k * 1.25) ** .7 if end else 1)
    ff_fires(st, T, NF, FIRES, k ** .8 if end else 1, least=5)
    fb_rising(st, T, 6, 71, NF, NF if end else None, 22)
    if end and f >= 3: fb_wisps(st.dissipate, (f - 3) / 8.5, ((-21, -8, 0, 1.0), (19, -6, .15, .8)))
    st.pool(FX, FY, 40, WARM, .18 * k * (1 + .12 * math.sin(2 * math.pi * w * 2))); M.hush(st, .45)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (charge if phase == 'charge' else release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(6); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    from F_bow import fb_front
    fb_front(st, d, phase, f, 6)
    return st


@lru_cache(None)
def _chips(dn):
    d = Dir(dn); D = Debris(1.1, .3); a0 = math.atan2(-d.dy, -d.dx)
    for i in range(4): D.add(1, FX, FY, a0 + (-.9, -.3, .4, 1.0)[i], (2.2, 2.8, 2.5, 2.0)[i], (3.0, 2.2, 2.6, 3.4)[i], (2.6, 3.2, 2.4, 2.8)[i], 70 + i, FLY, .6, 1.0, 1.0, 1.0, 12)
    return D


def wall(st, d, f):
    """on a wall: the splash of fire, and the stone point breaks into a few glowing chips that drop"""
    fb_wall(st, d, f, 15, 10, 31, 1.95, 14, big, .34, NW_)
    for q in _chips(d.name).S:
        x, y, z, ph = q['T'][min(59, f)]; s = q['size']
        s = s * (1 - clamp((f - 6) / 4))
        if s > 1.3: rock(st.debris, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], UMB, .9 * clamp(1 - f / 12), 1.0, 1.0, 11, 6, .18)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'stone_slabs_rise'), (2, 'stones_thrown'), (10, 'small_fires'), (11, 'slabs_sink')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 34)


def timeline(anim, d):
    T = fb_timeline(d, NI, NF, NE_, 3000, 2500); T['moments'] = [250, 550, 750, 850, 1000, 1170, 1320, 1600, 2400]; return T
