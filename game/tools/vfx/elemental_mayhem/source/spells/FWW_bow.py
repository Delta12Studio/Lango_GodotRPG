"""FWW bow - the Scalding Steam arrow (tier 3). While she draws, a ball of boiling water spins on the arrow head (FWW's ball: clear blue tones, a turning spiral of light, bubbles; a hot heart);
steam boils off it and rises, hot drops fall. On the release a burst of steam and scalding spray leaps off the point. The arrow flies as that ball: a twisting cord of water streams
behind it inside a torn trail of steam (orange near the ball, salmon, then white and lilac), drops fall out of it.
Where it strikes, the water erupts: a white blink, W's crown of water leaps up round the enemy, and out of it a big spiky cloud of scalding steam billows up and out (orange inside, peach, white);
a ring of hot water runs over the ground, drops rain down; the crown falls back into a boiling pool (FWW's pool: ripples, bubbles that swell and burst) on damp sand, curls of steam rise.
At last the pool sinks into the sand. On a wall the water splats flat and runs down, steam billows off it. The game moves the arrow (260 px/s)."""
from dirs import *
import FWW
from FW_bow import (sb_charge, sb_release, sb_flight, sb_start, sb_burst, sb_ring, sb_spray, sb_wisps, sb_stain, sb_flash, sb_wall, sb_light, SB_RAYS,
                    TIP, GRIP, Fly, FLY, STEP, fb_meta, fb_timeline, view, HOT, CORE)
from W_bow import wb_cord, wb_crown, wb_wall, wb_thin, wb_burst, WB_UP, WB_FOAM

ID, NAME, TIER = 'FWW', 'Scalding Steam', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 14, 16, 12         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 80, True, 'any'), 'residue_end': (NE_, 70, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
KS = 1.3                                                               # tier 3: everything a size up from FW
POOL = (0, 0, 1.05, 0, 0, 0, 0)                                        # FWW's pool right under the hit


def fww_orb(lay, x, y, r, T, u=(1., 0.), n=N, **kw):
    """FWW's ball of boiling water, spinning; a hot heart glows inside it"""
    spin = 2 * math.pi * T / n * 2; vx, vy = u[0] * 10, u[1] * 10; v = math.hypot(vx, vy); ux, uy = (vx / v, vy / v) if v > .5 else (1., 0.); sk = 1 + min(.9, v / 30); R = r      # FWW.orb, its bubbles turning once a loop
    px, py = _gx - x, _gy - y; a = px * ux + py * uy; c = -px * uy + py * ux; a = np.where(a < 0, a / sk, a); D = np.hypot(a, c); th = np.arctan2(py, px)
    sh = -(px * .55 + py * .85) / R; sp = np.sin(2 * th - spin + 2.6 * D / R) * np.clip(D / R, 0, 1)
    FWW.water(lay, np.where(D < R, np.clip(.62 + .34 * sh + .34 * sp + .25 * (D < R * .45) * (sh > 0), 0, 2), 0).astype(np.float32))
    for j in range(2): e = spin * .5 + j * 3.1; lay.px(x + math.cos(e) * R * .45, y + math.sin(e) * R * .35, FWW.SCALD[4])
    lay.disc(x + u[0] * .5, y + u[1] * .5, r * .42, r * .38, HOT[2]); lay.disc(x + u[0] * .5 - .3, y + u[1] * .5 - .3, r * .24, r * .22, HOT[4]); lay.px(x - r * .4, y - r * .55, FWW.SCALD[4])


def cord(st, d, hx_, hy_, T, F):
    """the twisting cord of water inside the steam"""
    n = math.hypot(F.A[0], F.A[1]); ux, uy = F.A[0] / n, F.A[1] / n; wb_cord(st.trail, hx_ - ux * 3.5, hy_ - uy * 3.5, ux, uy, T, N, L=30., w0=3.0, amp=2.0, seed=1.3)


def flight(st, d, f, off=(0, 0), **kw): sb_flight(st, d, f, off, k=KS, R=4.4, life=5.2, ndrops=6, orb=fww_orb, glow=.16, extra=cord, **kw)


def impact(st, f):
    """0 a white blink; 0 - 10 W's crown of water leaps up round him and falls back, the spiky cloud of scalding steam billows out of it, the hot ring runs over the ground, drops rain;
    10 - 19 the steam rises, whitens, tears and is gone; the boiling pool stays, curls of steam begin"""
    sb_stain(st, clamp(.3 + f / 6), R=34); sb_light(st, max(0, f - 1), KS, NI)
    if f >= 3: FWW.pool(st, POOL, 0, clamp((f - 3) / 6), f, boil=1.0)
    if f >= 8: FWW.bubbles(st, POOL, 0, f - NI, NF, clamp((f - 7) / 5))
    sb_burst(st, f - 1.6, KS, hot=1.5, fade0=8.5, fade1=8.0)
    w = min(15, f); wb_crown(st, w - 2, -2, 4, WB_UP[w] if f < 16 else 0, WB_FOAM[w] if f < 16 else 0, f >= 6, R=15.5, top=36.)
    if f < 8: wb_burst(st, f, KS)
    if f < 2: sb_flash(st.impact, FX, FY - 15, (10, 7)[f])
    sb_ring(st, f, KS * 1.1, 2, 7); sb_spray(st, f - 1, 18, 63, KS, 16)
    if f >= 12: sb_wisps(st, f - NI, n=6, g=clamp((f - 11) / 6), k=KS)


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF
    sb_stain(st, 1, 0 if not end else (1 - k) ** 1.2, R=34); FWW.pool(st, POOL, 0, (k ** .6) if end else 1, T, boil=1.0, a=1 if not end else min(1, k * 1.6))
    if not end or k > .3: FWW.bubbles(st, POOL, 0, T, NF, k if end else 1, NF if end else None)
    sb_wisps(st, T, n=6, stop=NF if end else None, g=1 if not end else k ** .5, k=KS)
    if end: wb_thin(st)


def wall(st, d, f):
    wb_wall(st, d, f, KS); sb_wall(st, d, f, KS, n=10, seed=37, frames=NW_, ndrops=4)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        if phase == 'charge': sb_charge(st, d, f, k=KS, puffs=7, orb=fww_orb, R=3.6, rise=15., glow=.11, drip=3)
        else: sb_release(st, d, f, k=KS, n=13, reach=32., drops=16, glow=.34)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(6); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else sb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    return st


NEXT = {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'water_crown'), (2, 'steam_burst'), (10, 'pool_boils')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 34)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
