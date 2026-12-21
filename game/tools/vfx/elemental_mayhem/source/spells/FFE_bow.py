"""FFE bow - the Lava Rock arrow (tier 3). While she draws, the arrow head becomes a black basalt lump with lava in its seams; a drop of lava swells under it and falls. On the release a bright cone of fire bursts
forward past the bow. The arrow flies as a small meteor: the basalt tumbles, its front side burns white, a long trail of fire streams behind it and drops of lava fall off.
Where it strikes an enemy: a white burst, fire leaps up round him, gobs of liquid lava are thrown out in arcs and splash down, a pool of lava opens under him with a moving black crust,
black basalt fangs break up round its rim, a few uneven cracks glow, torn smoke rises. The pool stays, breathing, with two small fires on its rim, then cools to black and closes.
The game moves the arrow (260 px/s). Nothing here contains a bow or a character, and nothing knows how far it flies."""
from fire8 import *
import cv2
from functools import lru_cache
from FFF_sword import faceless, fine
from sim import rotm, crystal3, blob, _gx, _gy
from core import YY, XX, ground
import FFE as M
import molten_ground as MG
from core import polar
from FFE import LAVA, BAS6, NV, rock, crag, med, grow1, slug
from F_bow import (TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP, WARM, HOT_, fb_head, fb_core, fb_charge, fb_start, fb_burst, fb_crown, fb_spray, fb_rising, fb_wisps, fb_wall, fb_meta, fb_timeline,
                   NEXT, view)
from FF_bow import big, back, ff_flight, ff_fires
from FFF_bow import fff_release, fff_smoke, fff_tear
from FE_bow import FeCracks

ID, NAME, TIER = 'FFE', 'Lava Rock', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 12, 16, 14          # residue loops in 16 frames: the crust of the lava pool turns once in 16 (FFE's lake)
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
LV = [LAVA[i] for i in (0, 1, 2, 3, 4, 5, 6)]


def lava(lay, F, edge=True):
    """a field of liquid lava 0..1: crust-red lip, orange body, yellow-white core"""
    on = med(F > .05)
    if not on.any(): return
    if edge: lay.put(grow1(on) & ~on, LAVA[0])
    for lv, c in ((.05, 1), (.22, 2), (.42, 3), (.62, 4), (.82, 5)): lay.put(med(F > lv) & on, LAVA[c])


# ------------------------------------------------------------------------------------------------ the basalt point
def ffe_point(lay, x, y, size, T, N_, heat=1.15, lead=None, seed=3):
    """a lump of black basalt with lava in its seams; in flight it tumbles once per loop and its leading side burns white-hot"""
    a = 2 * math.pi * (T % N_) / N_; hit = rock(lay, x, y, size, rotm(a, .5, .25), seed, BAS6, heat, 1.0, 1.15, 12, 7, .20)
    if hit is None or lead is None: return
    x0, y0, on = hit; l = math.hypot(*lead) + 1e-6; ux, uy = lead[0] / l, lead[1] / l
    for w_, c in ((size * .40, LAVA[2]), (size * .26, LAVA[4]), (size * .13, LAVA[6])):
        m = med(on & ~np.roll(np.roll(on, -int(round(uy * w_)), 0), -int(round(ux * w_)), 1)); lay.put(m, c, x0, y0)


def drop(T, N_, x, y, s=1.0):
    """a drop of lava swells under the stone, stretches and falls off, once per loop"""
    F = np.zeros((H, W), np.float32); q = (T % N_) / N_
    if q < .7: r = (1.0 + 1.6 * q / .7) * s; F = np.maximum(F, blob(x, y + 1 + r * .6, r, r * 1.25, .45) * 1.2)
    else: t = (q - .7) / .3; F = np.maximum(F, blob(x, y + 4 + 16 * t * t, 1.8 * s, 2.6 * s, .45) * (1.2 - .6 * t)); F = np.maximum(F, blob(x, y + 1, .9 * s, 1.2 * s, .45) * .9)
    return F


def charge(st, d, f):
    s = 1 - .35 * max(0, d.dy)
    g, t = fb_head(d, 10); lay = cast_layer(st, d); w = f / NC
    fb_charge(st, d, f, 1.0, 10, 3, 7, .18, 3, big, 8.5 * s)
    x, y = t[0] - 1.5 * d.dx, t[1] - 1.5 * d.dy; ffe_point(lay, x, y, 4.6, 0, NC, 1.05 + .2 * math.sin(2 * math.pi * w * 2), None, 3)
    if d.name not in ('S',): lava(lay, drop(f, NC, x, y + 4, .9))
    st.pool(t[0], FY + 2 + d.dy * 6, 26, WARM, .12 * (1 + .18 * math.sin(2 * math.pi * w * 2)))


def release(st, d, f): fff_release(st, d, f, (14, 24, 27, 21, 13, 6, 0, 0), 7, .52)


def flight(st, d, f, off=(0, 0)):
    """the small meteor: a long trail of fire (FF's sheets, longer), drops of lava falling off, a tumbling basalt lump whose front burns"""
    T = f % N; F = Fly(d); x0, y0 = FX + off[0], FY - FLY + off[1]; h = F.at(7); x, y = x0 + h[0], y0 + h[1]
    ff_flight(st, d, f, off, 32, 4, 7.0, 7, 21, 12, 0, .30, 2.2, 1.35, 18, .28, None, DEEP, 2, 1.15, .09, .08)
    A = F.at(-1); nb = math.hypot(A[0], A[1]); bx, by = A[0] / nb, A[1] / nb
    D = []
    for i, age, life, r in cyc(T, N, 3, (4, 6), 41): px, py = x + bx * 6 - d.dx * STEP * age * .8, y + by * 6 - d.dy * STEP * age * .8 + .6 * age * age; D.append((px, py, 0, 1, age / life, 2))
    embers(st.trail, D, (LAVA[5], LAVA[4], LAVA[3], LAVA[1]))
    ffe_point(st.projectile, x, y, 5.2, T, N, 1.2, (d.dx, d.dy), 3)


# ------------------------------------------------------------------------------------------------ the hit
CROWN = ((-1.57, 5, 48, 11.0, -.05, 1), (-2.45, 14, 32, 8.5, -.45, 1), (-.7, 15, 36, 9.0, .42, 1), (-2.05, 19, 20, 6.5, -.7, 2), (-1.1, 12, 26, 7.0, .2, 2), (2.55, 16, 16, 6.0, -.6, 2), (.55, 17, 18, 6.0, .6, 2))
GOBS = ((-2.85, 34, 26, 3.6, 1, 5.5), (-2.2, 27, 34, 3.2, 1.4, 6.0), (-1.15, 31, 38, 3.4, 1, 6.5), (-.35, 38, 28, 3.8, 1.2, 6.0), (.5, 29, 22, 3.0, 1.6, 5.0), (1.95, 24, 20, 3.2, 1.3, 5.0), (2.6, 33, 24, 3.4, 1.1, 5.5))   # lava thrown out: angle, distance, height, width, start, frames of flight
FANGS = ((-2.6, 15, 6.2), (-1.9, 10, 5.0), (-.75, 13, 5.8), (-.15, 8, 4.4), (.95, 7, 4.6), (2.3, 10, 5.2), (2.95, 12, 5.6))      # basalt fangs on the rim: angle, length, width (no two alike, a gap at the front)
CRACKS = ((-.55, 38, 2.4, 51, .5), (.35, 20, 1.8, 53, 0), (2.7, 28, 2.1, 57, .55), (-2.2, 14, 1.6, 61, 0))
FIRES = ((-25, -5, 13.0, 0), (22, -7, 11.0, 3))
PG = .66                                                               # size of the pool: FFE's lake at two thirds (about 20 px radius)


def ffe_pool(G, T, heat, g=1.0):
    """FFE's pool of lava in a burst basalt rim, but with molten_ground's uneven crust (plates of clearly different sizes, merged pairs, long cracks): no honeycomb"""
    d, a = polar(FX, FY, K); rr = np.random.default_rng(40); n = sum(rr.uniform(.4, 1) / (i ** .6) * np.sin(i * a + rr.uniform(0, 6.28)) for i in (2, 3, 5, 8)) * .5; R_ = M.RC * g * (1 + .13 * n); inn = d < R_
    out = d < R_ + 4.4 * min(1, g * 1.3) * (1 + .45 * np.sin(7 * a) * np.sin(3 * a + 1)); rim = out & ~inn
    G.put(grow1(out), BAS6[0]); G.put(rim, BAS6[2]); G.put(med(rim & (YY < FY - 1 + (XX - FX) * .5)), BAS6[3]); G.put(rim & ~np.roll(np.roll(rim, 1, 0), 1, 1) & (YY < FY + M.RC * .2), BAS6[4]); G.put(rim & (YY > FY + M.RC * K * .35) & np.roll(inn, 2, 0), BAS6[3])
    MG.crust(G, inn, T, heat); wall = inn & ~np.roll(inn, 3, 0); G.put(wall, LAVA[0] if heat > .3 else BAS6[0]); e = wall & ~np.roll(wall, -1, 0) & np.roll(inn, -1, 0); G.put(e, LAVA[3] if heat > .6 else LAVA[1] if heat > .2 else BAS6[2]); return inn


@lru_cache(None)
def _cracks(): return FeCracks(CRACKS)


def gobs(st, f, cool=0.0):
    """gobs of lava fly out in arcs, stretched along their way, and splash down; the splashes cool and stay as dark spots"""
    for i, (a, D, Hh, w, t0, tf) in enumerate(GOBS):
        p = (f - t0) / tf; x2, y2 = ground(FX, FY, D, a); P0, P1, P2 = (FX + math.cos(a) * 5, FY - 8 + math.sin(a) * 3), ((FX + x2) / 2, min(FY, y2) - Hh * 2), (x2, y2)
        if 0 < p < 1:
            F = np.zeros((H, W), np.float32); slug(F, P0, P1, P2, max(0, p - .22), p, w, 10, i); lava(st.debris if math.sin(a) > 0 else st.back, F)
        if p >= 1:
            k = clamp((f - t0 - tf) / 5) + cool; s = w * (1.15 - .3 * clamp(k)) * (1 - .1 * (i % 3)) * (1 - clamp((f - t0 - tf - 5) / 4)); g = st.ground
            if s < .9: continue
            g.disc(x2, y2, s * 1.3 + 1, s * .62 + 1, BAS6[0] if k > .5 else LAVA[0]); g.disc(x2, y2, s * 1.3, s * .62, LAVA[3] if k < .3 else LAVA[1] if k < .7 else BAS6[2])
            if k < .5: g.disc(x2 - s * .2, y2 - s * .1, s * .6, s * .3, LAVA[5] if k < .2 else LAVA[3])


def basin(st, T, heat, g, teeth, open_=1.0, fire=1.0, rel=None, stop=None):
    """the pool of lava with its moving crust (FFE's lake at two thirds), basalt fangs on its rim, uneven glowing cracks, two small fires"""
    M.stain(st, 34 * min(1, g / PG), .5 * min(1, open_ * 1.4)); C = _cracks()
    if open_ > .02: C.draw(st.ground, 40 * open_, heat * .95, 18 + 8 * g / PG, .18 * heat * (.5 + .5 * math.sin(2 * math.pi * T / NF)))
    M.fangs(st.back, FX, FY, 22 * g / PG + 2, FANGS, False, teeth)
    if g > .05: ffe_pool(st.ground, T, heat, g)
    if fire > .08: ff_fires(st, T, NF, FIRES, fire, least=5)
    M.fangs(st.front, FX, FY, 22 * g / PG + 2, FANGS, True, teeth)
    if heat > .1: b = .5 + .5 * math.sin(2 * math.pi * T / NF); st.pool(FX, FY, 48, (255, 92, 24), (.22 + .05 * b) * min(1, heat * 1.5)); st.pool(FX, FY - 2, 26, (255, 140, 46), (.09 + .04 * b) * min(1, heat * 1.5))
    M.hush(st, .4)


THREADS = ((5.0, -9, -44, -.10, 0.0), (6.5, 5, -52, .06, 2.1), (8.0, 14, -41, .16, 4.0))   # smoke threads: birth frame, x, y off the fire tops, lean, phase


def impact_smoke(f):
    """two or three thin wavy threads of smoke rise off the fire tops: each one stretches, sways, thins from below and is gone by the end of the part"""
    G = np.zeros((H, W), np.float32); life = 11.0
    for t0, x0, y0, lean, ph in THREADS:
        a = f - t0
        if not 0 <= a < life: continue
        k = a / life; L = 14 + 36 * k ** .6; s = min(1, a / 1.5 + .35) * (1 - k) ** .5; u0 = clamp(k * 1.25 - .25)
        for u in np.linspace(u0, 1, int(L * 1.3) + 2):
            yb = FY + y0 - 1.3 * a; y = yb - u * L; x = FX + x0 + lean * u * L + (1.5 + 3.0 * k) * u ** .9 * math.sin(2 * math.pi * (u * L / 32 - a * .09) + ph)
            w = (1.2 + 1.3 * math.sin(math.pi * min(1, u * 1.15)) ** .6) * (1 - .40 * k); G = np.maximum(G, np.clip(1.25 - np.hypot(_gx - x, _gy - y) / w, 0, 1) * s)
    return G


def impact(st, f):
    T = f - NI; g = PG * (1 - (1 - clamp((f - 1) / 5)) ** 2); heat = (1.35, 1.35, 1.3, 1.25, 1.2, 1.12, 1.05, 1.0, .95, .9, .86, .82, .78, .75, .72, .7, .68, .66, .64, .63)[f]
    basin(st, T, heat, g, lambda i: clamp((f - 2 - .5 * (i % 3)) / 3) ** .7, min(1, (f + 1) / 5), clamp((f - 10) / 6))
    if f < 6: big(st.impact, np.maximum(fb_burst(f, FX, FY - 14, (10, 17, 21, 20, 15, 10)[f], (2.0, 2.0, 1.9, 1.7, 1.4, 1.1)[f], 11, 5), fb_core(FX, FY - 14, (5, 4, 2.5, .1, .1, .1)[f], 2.0)))
    die = (10, 16)
    back(st.back, fb_crown(f + 3, f, [(a, dd + 2, l * 1.15, w * 1.2, le * 1.2, dl) for a, dd, l, w, le, dl in CROWN], 1, 3.2, (die[0] - 1, die[1]), 1.45, 17, front=False, cool=.3))
    for fr_ in (False, True): big(st.front if fr_ else st.back, fb_crown(f, f, CROWN, 1, 2.8, die, 1.85, 9, front=fr_))
    gobs(st, f)
    S = impact_smoke(f)
    if S.max() > .2: fff_smoke(st.dissipate, S, None, .16, .22, .38)
    fb_spray(st, f, 26, 61, (4, 9), (3, 6), 16, (6, 11))
    st.pool(FX, FY, 60, WARM, (.50, .56, .55, .52, .48, .44, .40, .36, .33, .30, .28, .26, .24, .22, .2, .18, .16, .15, .14, .14)[f]); st.pool(FX, FY - 2, 28, HOT_, (.40, .36, .30, .23, .17, .12, .08, .05, .03, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)[f])


def residue(st, f, end=False):
    if not end: basin(st, f % NF, .62, PG, lambda i: 1.0); fb_rising(st, f % NF, 6, 71, NF, None, 20); return
    k = 1 - (f + 1) / NE_; T = NF + f; c = clamp(f / 8)                 # it cools to black, then closes and the fangs sink
    basin(st, T, .62 * (1 - c) ** 1.3, PG * clamp(k * 1.8) ** .6, lambda i: clamp(k * 1.6 - .1 * (i % 3)), clamp(k * 1.5), clamp(1 - f / 6) ** .8, None, NF)
    fb_rising(st, T, 6, 71, NF, NF, 20)
    if f >= 3: fb_wisps(st.dissipate, (f - 3) / 10.5, ((-25, -10, 0, 1.0), (22, -12, .1, .9), (4, -4, .2, .7)))


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (charge if phase == 'charge' else release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    from F_bow import fb_front
    fb_front(st, d, phase, f, 7)
    return st


def wall(st, d, f):
    """on a wall: a splash of fire, and lava runs down from the hit"""
    fb_wall(st, d, f, 18, 12, 31, 2.0, 18, big, .44, NW_)
    F = np.zeros((H, W), np.float32)
    for i, (dx, w, sp) in enumerate(((-3, 2.2, 1.6), (2, 2.6, 2.1), (5, 1.8, 1.3))):
        q = clamp((f - 1 - i * .7) / 9); L = sp * 9 * q ** .8
        if L > 1: F = np.maximum(F, M.segm(FX + dx, FY - FLY, FX + dx + .3 * i, FY - FLY + L, w * (1 - .4 * q), w * .7 * (1 - .5 * q)) * (1.1 - .6 * q))
    lava(st.debris, F)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'lava_thrown'), (2, 'fangs_rise'), (5, 'smoke'), (10, 'small_fires')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 36)


def timeline(anim, d):
    T = fb_timeline(d, NI, NF, NE_, 3200, 2750); T['moments'] = [250, 550, 750, 850, 1000, 1170, 1320, 1650, 2650]; return T
