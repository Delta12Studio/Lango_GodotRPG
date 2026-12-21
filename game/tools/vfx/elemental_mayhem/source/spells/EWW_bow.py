"""EWW bow - the Swamp Rock arrow (tier 3). While she draws, olive bog clay creeps up out of the ground in front of her and packs onto the arrow head as a heavy point of clay with
a chunk of bog root stuck in it; teal swamp water runs over it and drips off. On the release a spray of clay and water drops flies off the bow and splats; the arrow flies trailing
a wide comet of olive clay, teal water running along its leading edge, bark chunks riding it, clay and water drops tearing off and falling.
Where it strikes an enemy the swamp slams down: a heavy sheet of clay lifts round him, tall behind him and open in front, its lip lit; thick tongues of teal water rise out of it,
bend over outward and droop as they fall, each hanging a fat drop that tears off; clay and water drops fly out over the heavy side and splat, chunks of bog root are thrown out to
one side, a wide field of olive clay stays with teal water swirling in it; bubbles rise and pop; at the end the water soaks away, then the clay. On a wall: a big patch of clay
slaps flat on it with teal water in it, drips down and drops fall.
Same size as EEW (both tier 3). The kits: E_bow (eb_*), EW_bow (ewb_*), EEW_bow (the wall), EWW_sword's Swamp (the olive clay, teal water and bog roots of the approved EWW).
The game moves the arrow (260 px/s)."""
from dirs import *
from E_bow import (NC, NR, NL, N, NI, NW_, NF, NE_, PH, EB_FRONT, eb_zone, eb_loop_cut, eb_charge, eb_release, eb_flight, eb_start, eb_heap, fb_meta, fb_timeline, NEXT, view, TIP, GRIP, Fly,
                   FLY, CREAM)
from EWW_sword import Swamp
from E_sword import P_
from EWW import BOG, TEAL, ROOT
from EW_bow import ewb_spray, ewb_dropper, ewb_splash, ewb_rest, _ewb_pool, EW_guv, PU
from EEW_bow import eewb_wall
from E import bit, _nz

ID, NAME, TIER = 'EWW', 'Swamp Rock', 3
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}


WETCLAY = P_('#11150f', '#1f2715', '#39421a', '#5a6422', '#828a2f', '#34c9b2', '#e6fff6')   # olive clay running with teal water on its lit face: the tongues


class SwampBow(Swamp):
    """the Swamp kit for the arrow: an olive clay comet, teal water on its leading edge"""
    BLV = (.05, .18, .36, .58, .88, .97, 1.01)


class Water:
    PAL = TEAL




KIT = SwampBow()


class WetKit(SwampBow):
    PAL = WETCLAY


class WaterKit(SwampBow):
    PAL = TEAL


WET, WATER = WetKit(), WaterKit()
EWWB_RIDE = ((.28, .6, 2.9), (.52, -.6, 2.5), (.76, .5, 2.0))
EWWB_K = 2.6                                                            # tier 3: the same size as EEW (the tall tongue about 40 px, the field about 50 px)
EWWB_HOLD = 9
EWWB_HEAVY = -1.7                                                       # the middle of the clay sheet: behind him
EWWB_TONGUES = ((1.15, .95, 1.0), (4.1, .5))                            # lopsided, the other way round from EEW: a big tongue of water out of the tall right end of the sheet curls over to the right; a short low one on the near left
EWWB_SPLASH = dict(k=EWWB_K, seed=2, kit=KIT, hold=EWWB_HOLD, heavy=EWWB_HEAVY, tongues=EWWB_TONGUES, droop=1.0, shine=1.0, ndrop=22, water=TEAL, throw=-2.3, sheet=1.45, early=.8,
                   lobe=.4, skew=-.85, fold=.5, tongue_pal=WETCLAY)
EWWB_ROOTS = ((-2.15, 46, 3.4, 4.2, 0), (-2.80, 40, 2.6, 3.2, 1), (-1.50, 36, 3.8, 2.8, 2), (3.05, 38, 2.2, 3.4, 3), (-.30, 30, 2.4, 2.6, 4))   # angle, how far, up speed, size, which


def ewwb_roots(st, f, sink=0.0, lay=None):
    """chunks of bog root thrown out of the splash behind him and to the sides, never over him: each leaves the rim, flies on a low arc, lands, rocks and lies still in the clay.
    The ones behind him fly behind him (back layer)"""
    R0 = 9 * EWWB_K * .5; g = 3.0; z0 = 6
    for th, D, vz, sz, i in EWWB_ROOTS:
        t = f - .4 - .3 * i
        if t < 0: continue
        tl = (vz + math.sqrt(vz * vz + 2 * g * z0)) / g; q = min(t, tl); V = (D - R0) / tl; rr = R0 + V * q; z = max(0, z0 + vz * q - g / 2 * q * q)
        x, y = FX + math.cos(th) * rr, FY + 1 + math.sin(th) * rr * K; s_ = sz * (1 - sink)
        if s_ < 1.2: continue
        L = lay or (st.residue if t >= tl else st.back if math.sin(th) < -.2 else st.debris)
        if t >= tl and s_ >= 2.3: st.shade(x + s_ * .4, y + s_ * .2, s_ * 1.1, s_ * .5)
        bit(L, x, y - z, s_, i + 3, min(t, tl) * .9, KIT.RIDE)


def ewwb_charge(st, d, f): eb_charge(st, d, f, KIT, L=13, w=3.8, n=16, reach=(18, 32), drip=5, grains=(BOG[4], TEAL[4], BOG[2]), orbit=7, orad=9.0, front_w=.7)


def ewwb_release(st, d, f):
    eb_release(st, d, f, KIT, k=1.25, seed=14, nchip=4, npuff=0, star=0.0, cols=(BOG[1], BOG[3], TEAL[3], TEAL[5]), fan=False)
    ewb_spray(st, d, f, n=6, seed=47, k=1.25, kit=WET); ewb_spray(st, d, f, n=6, seed=53, k=1.05, kit=WATER)     # clay drops and drops of water
    if d.name in EB_FRONT and 'ground' in st.L: st.ground.cut(eb_zone(d.name)[0])         # the splats too stay clear of her


_ewwb_clay = ewb_dropper(KIT, n=3, size=(1.3, 1.9), cl=14, L0=46); _ewwb_water = ewb_dropper(Water, n=3, size=(1.1, 1.6), cl=14, L0=40)


def ewwb_drops(*a): _ewwb_clay(*a); _ewwb_water(*a)


def ewwb_flight(st, d, f, off=(0, 0)):
    eb_flight(st, d, f, off, KIT, L0=46, w0=4.6, cw=4.0, cl=14, seed=24, ngrit=10, nclod=3, cols=None, ride=EWWB_RIDE, extra=ewwb_drops, nclouds=0, rib=(30.0, 7.6), edge=.45)


def ewwb_water(st, d, f, k=0.0):
    """teal swamp water standing in the clay: two arms of water swirl round a pool in the middle (the approved EWW), lit on their upper-left lip, glinting; it comes in as the splash
    settles and soaks away first at the end (k = how far it has soaked away)"""
    f = min(f, EWWB_HOLD); R0 = 9 * EWWB_K; grow = float(np.interp(f, (0, 1, 2, 3), (.55, .85, 1.0, 1.04))); fill = float(np.interp(f, (0, 1.5, 4), (0, .55, 1.0))) * (1 - k)
    if fill <= .05: return
    M = _ewb_pool(d.name, round(R0 * grow, 2), 2, .4)[PU:PU + H] > .3; M = cv2.medianBlur(M.astype(np.uint8), 3) > 0
    if not M.any(): return
    D = cv2.distanceTransform(M.astype(np.uint8), cv2.DIST_L2, 3); U, V = EW_guv(d.name); U, V = U[PU:PU + H], V[PU:PU + H]; rho = np.hypot(U, V) / (R0 * grow); th = np.arctan2(V, U)
    nz = _nz(91, 4, 2); nz2 = _nz(97, 3, 2); sw = np.sin(3 * th + 6.0 * rho + .9 * nz)
    w = M & (D > 3.5) & (((sw > .62 - .8 * fill) & (rho < .8) & (rho > .2) & (nz2 > -.45)) | (rho < .22 * fill + .04))   # three broken arms of water swirl round a pool in the middle
    w = cv2.medianBlur(w.astype(np.uint8), 3) > 0
    if not w.any(): return
    sh = lambda a, dy, dx: np.roll(np.roll(a, dy, 0), dx, 1); P = TEAL; L = st.residue
    L.put((cv2.dilate(w.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & M, BOG[5])                     # the wet clay rim round the water
    L.put(w, P[3]); L.put(w & (nz < -.3), P[2]); L.put(w & ~sh(w, -1, -1), P[1]); L.put(w & ~sh(w, 1, 1), P[4]); L.put(w & ~sh(w, 2, 2) & (nz > .1), P[5])
    if fill > .6:                                                           # glints of light on the water
        ys, xs = np.nonzero(w & sh(w, -1, 0) & sh(w, 1, 0) & sh(w, 0, 3)); r = np.random.default_rng(17)
        for j in r.choice(len(ys), min(4, len(ys)), replace=False) if len(ys) else (): L.px(xs[j], ys[j], P[5], 3, 1); L.px(xs[j] + 1, ys[j], P[6], 1, 1)


def ewwb_impact(st, d, f):
    """the swamp slams down round him: a gleam, the clay sheet lifts, lopsided, its big tongue of water curling over, clay and water drops fly and splat, bog roots are thrown out, the field stays"""
    if f == 0: st.impact.disc(FX, FY - 12, 3.8, 3.2, TEAL[6]); st.impact.disc(FX, FY - 12, 2.0, 1.7, CREAM)
    ewb_splash(st, d, f, **EWWB_SPLASH); ewwb_water(st, d, f)
    ewwb_roots(st, f)


def ewwb_residue(st, d, f, end=False):
    sp = dict(EWWB_SPLASH); sp.pop('k'); sp.pop('kit'); sp.pop('hold')
    ewb_rest(st, d, f, end, KIT, EWWB_K, lambda st, sink: ewwb_roots(st, 99, sink, st.residue), EWWB_HOLD, after=lambda st, d, k: ewwb_water(st, d, EWWB_HOLD, min(1, k * 1.8)), bubbles=3, **sp)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (ewwb_charge if phase == 'charge' else ewwb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        if phase == 'arrow': ewwb_flight(st, d, f); eb_loop_cut(st, d)
        else: eb_start(st, d, f, ewwb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 12); ewwb_impact(st, d, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); eewb_wall(st, d, f, kit=KIT, water=TEAL)
    else: st.mark('impact_center', FX, FY); ewwb_residue(st, d, f, end=phase == 'residue_end')
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'mud_splash'), (1, 'crown_up'), (4, 'drops_land')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mud_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 24)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
