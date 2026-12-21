"""FFW bow - the Hot Steam arrow (tier 3): more fire than water. While she draws, a red-hot ball burns on the arrow head (a white-hot heart, a skin of glowing red), small flames lick up off it
and the water in it boils off as steam; sparks rise. On the release fire tongues and a burst of steam leap off the point together. The arrow flies as that ball: a streaming flame lies back
off it inside a torn trail of steam (orange near the ball, salmon, then white and lilac); sparks are left behind.
Where it strikes, it blows up: a white-hot blow, tongues of fire leap up round the enemy, and a big spiky cloud of hot steam billows out of the fire (orange much longer than FW's, then peach, white);
the ground cracks and the cracks glow red, sparks and scalding drops fly. The steam rises and tears; a scorched, damp patch stays, its cracks glow and pulse, sparks and curls of steam rise; they cool.
On a wall fire and steam splash flat on it and climb. The game moves the arrow (260 px/s)."""
from dirs import *
import FWW
from FW_bow import (sb_Cloud, sb_orb, sb_charge, sb_release, sb_flight, sb_start, sb_burst, sb_spray, sb_wisps, sb_stain, sb_flash, sb_wall, sb_light, sb_clear,
                    TIP, GRIP, Fly, FLY, STEP, fb_meta, fb_timeline, view, HOT, CORE)
from F_bow import fb_charge, fb_release, fb_trail, fb_burst, fb_crown, fb_scorch, fb_rising, fb_spray, CROWN
from FFF_sword import fine
from fire8 import embers
from W_bow import wb_thin

ID, NAME, TIER = 'FFW', 'Hot Steam', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 12, 16, 12         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 80, True, 'any'), 'residue_end': (NE_, 70, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
KS = 1.3
SKIN = [hx(c) for c in ('#2a1418', '#4a1228', '#8c1c30', '#b8301c', '#e2402c', '#ff7a3c', '#ffb070', '#fff0c0')]     # the glowing skin of the ball: dark -> light
INK = hx('#2a1418')
POOL = (0, 0, 1.15, 0, 0, 0, 0)
_P = lambda *c: [hx(x) for x in c]


class Fiery(sb_Cloud):
    """steam with the fire still in it: the hot part red and orange, the warm part salmon"""
    PAL = (sb_Cloud.PAL[0], _P('#8c3a4e', '#c2585a', '#e88470', '#f7b493', '#fddcc4', '#fff6ec'), _P('#7c1530', '#c71c1c', '#ee641f', '#ffa33a', '#ffd873', '#fff4c8'))
    RIM_, DEEP = (hx('#4a0f1e'), hx('#6e2438'), hx('#5d5c98')), .10                                        # FWW's cracks round the point of the hit


def ffw_orb(lay, x, y, r, T, u=(1., 0.), n=N, **kw):
    """a red-hot ball: a white-hot churning heart in a skin of glowing red"""
    sb_orb(lay, x, y, r, T, u, n, seed=9, skin=SKIN, rim=INK, white=True)


def flames(d, k=1.0, tall=8.):
    """small flames that lick up off the ball on the arrow head (F_bow's, never over her face; facing the viewer they are cut round her like the steam)"""
    def f_(tmp, t, f):
        s2 = Stage(); fb_charge(s2, d, f, k=k, L=6, n=3, seed=17, glow=0, sparks=2, tall=tall)
        for n_, l in s2.L.items():
            on = l.on(); tmp.a[on & ~tmp.on()] = l.a[on & ~tmp.on()]
    return f_


def fire_trail(st, d, hx_, hy_, T, F):
    """the flame streaming back off the flying ball, over the steam; sparks left behind in the air"""
    fine(st.trail, fb_trail(d, hx_, hy_, T, 19 * KS, 3, 5.0 * KS, 1.85, .30, 21, .22)); P = []
    n = math.hypot(F.A[0], F.A[1]); bx, by = -F.A[0] / n, -F.A[1] / n
    for i, age, life, r in cyc(T, N, 8, (3.0, 5.5), 71):
        S = 14 + STEP * age * .85; b = F.at(0, r.uniform(-1, 1) * (1.5 + 1.2 * age), r.uniform(-.6, 1.4) * age - .25 * age * age); P.append((hx_ + bx * S + b[0], hy_ + by * S + b[1], bx * 1.5, by * 1.5 + .5, age / life, 2 if i % 3 == 0 else 1))
    embers(st.trail, P)


def flight(st, d, f, off=(0, 0), **kw): sb_flight(st, d, f, off, k=KS, R=4.2, life=4.8, ndrops=2, orb=ffw_orb, glow=.24, extra=fire_trail, cool=.20, **kw)


BIGCROWN = tuple((a, dist * 1.25, ln * 1.35, wd * 1.25, lean, dl) for a, dist, ln, wd, lean, dl in CROWN)


def impact(st, f):
    """0 a white-hot blow; 1 - 9 tongues of fire leap up round him, the spiky cloud of hot steam billows out of the fire, the ground cracks and glows, sparks and drops fly;
    9 - 19 the fire sinks, the steam rises, whitens, tears and is gone; the scorched damp patch stays with its glowing cracks, sparks and curls of steam rise"""
    sb_stain(st, clamp(.3 + f / 5), R=32); fb_scorch(st, (9, 13, 16, 18)[min(f, 3)], 1, (1, .8, .55, .3, .15, 0)[min(f, 5)], seed=5)
    FWW.cracks(st, POOL, 3, clamp(f / 5), 1.0 - .02 * f)
    sb_light(st, f, KS * 1.1, NI); st.pool(FX, FY - 6, 22, (255, 110, 40), .30 * clamp(1 - f / 12))
    if f < 5: fine(st.impact, fb_burst(f, FX, FY - 14, (8, 13, 15, 12, 8)[f], (2.0, 1.9, 1.7, 1.4, 1.1)[f], 8, 5))
    sb_burst(st, f - 1.2, KS, hot=1.95, cool=.12, fade0=8.5, fade1=8.0, cloud=Fiery)
    fine(st.back, fb_crown(f, f, BIGCROWN, 1, 2.5, (7, 13), 1.8, front=False))      # the fire leaps out of the steam
    fine(st.front, fb_crown(f, f, BIGCROWN, 1, 2.5, (7, 13), 1.8, front=True))
    if f < 2: sb_flash(st.impact, FX, FY - 15, (11, 7.5)[f])
    fb_spray(st, f, 16, 61, (2.5, 6.5), (2, 5), 14, (5, 9)); sb_spray(st, f - 1, 6, 67, KS, 16)
    if f >= 11: sb_wisps(st, f - NI, n=6, g=clamp((f - 10) / 6), k=KS); fb_rising(st, f - NI, 3, 71, NF, R=14)


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF; pulse = 1 + .25 * math.sin(2 * math.pi * T / NF * 2)
    sb_stain(st, 1, 0 if not end else (1 - k) ** 1.2, R=32); fb_scorch(st, 18, 1 if not end else clamp(k * 1.6), seed=5)
    FWW.cracks(st, POOL, 3, 1, .62 * pulse * (k if end else 1), 1 if not end else min(1, k * 1.8))
    st.pool(FX, FY, 26, (255, 100, 40), .10 * pulse * k)
    fb_rising(st, T, 3, 71, NF, stop=NF if end else None, R=14); sb_wisps(st, T, n=5, stop=NF if end else None, g=1 if not end else k ** .5, k=KS)
    if end: wb_thin(st)


def wall(st, d, f):
    """fire and steam splash flat on the wall and climb it"""
    from F_bow import fb_wall
    sb_wall(st, d, f, KS, n=10, seed=39, frames=NW_, ndrops=3, hot=1.5); fb_wall(st, d, f, R=12, n=8, seed=33, hot=1.9, nsp=12, glow=.30, frames=NW_)      # the fire in front of its steam


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        if phase == 'charge': sb_charge(st, d, f, k=KS, puffs=6, orb=ffw_orb, R=3.4, rise=15., glow=.16, drip=0, extra=flames(d, 1.0))
        else:
            fb_release(st, d, f, k=1.15, glow=0, nsp=14); sb_release(st, d, f, k=KS, n=11, reach=30., drops=6, glow=.40)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(6); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else sb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    return st


NEXT = {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'flames_up'), (2, 'steam_burst'), (11, 'cracks_glow')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 32)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
