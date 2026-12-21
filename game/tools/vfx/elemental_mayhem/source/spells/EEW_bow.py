"""EEW bow - the Mud Boulder arrow (tier 3). While she draws, dark wet earth creeps up out of the ground in front of her and packs onto the arrow head as a heavy glossy point of mud
with a slab of wet slate stuck in it; cream wet light runs over it, fat drops slip off. On the release a spray of dark mud drops flies off the bow and splats; the arrow flies trailing
the widest comet of the earth bows, dark glossy mud with cream wet light along its lit side, slabs of slate riding it, fat drops tearing off and falling.
Where it strikes an enemy the mud slams down: a heavy sheet of mud lifts round him, tall behind him and open in front, its lip lit cream; four thick tongues rise out of it, bend over
outward and droop as they fall, each hanging a fat drop that tears off; round drops fly out over the heavy side and splat, slate slabs are thrown out to one side, a wide glossy
field of dark mud stays with the slate in it; bubbles rise and pop in it; at the end it soaks away. On a wall: a big patch of mud slaps flat on it, drips down and drops fall.
Bigger than EW and EEE in every part. The kits: E_bow (eb_*), EW_bow (ewb_*: the splash, the pool, the drops), EEW_sword's MudBoulder (the dark loam and wet slate of the approved EEW).
The game moves the arrow (260 px/s)."""
from dirs import *
from E_bow import (NC, NR, NL, N, NI, NW_, NF, NE_, PH, EB_FRONT, eb_zone, eb_loop_cut, eb_charge, eb_release, eb_flight, eb_start, eb_heap, fb_meta, fb_timeline, NEXT, view, TIP, GRIP, Fly,
                   FLY, CREAM)
from EEW_sword import MudBoulder
from E_sword import P_
from EW_bow import ewb_spray, ewb_dropper, ewb_splash, ewb_rest, ewb_drop, ewb_splat
from EW_sword import Goo
from E import crumbs, bit

ID, NAME, TIER = 'EEW', 'Mud Boulder', 3
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}


class BoulderBow(MudBoulder):
    """the MudBoulder kit for the arrow: dark loam, every big shape lit cream by the wet. PAL is LOAM a tone darker in the body, so the cream gloss stands out the way it does in the approved EEW"""
    BLV = (.05, .18, .36, .58, .88, .97, 1.01)
    PAL = P_('#100b16', '#20161c', '#2d1e1e', '#3b2721', '#5c3e2b', '#83603d', '#f6e7c4')


KIT = BoulderBow()
EEWB_CHIPS = eb_heap(79, 6, (12, 40), (6, 28), (3.0, 5.5), (2.0, 3.2), 2)   # slabs of slate thrown out of the splash, mostly to one side: they bounce and lie still in the mud
EEWB_RIDE = ((.28, .6, 2.9), (.52, -.6, 2.5), (.76, .5, 2.0))
EEWB_K = 2.6                                                            # the size of the splash: 1.3x EW's in height (the tall tongue about 40 px), the field about 50 px
EEWB_HOLD = 9
EEWB_HEAVY = -1.45                                                      # the middle of the sheet: behind him
EEWB_TONGUES = ((-1.15, .95, -1.0), (2.2, .5))                          # lopsided: the big tongue grows out of the tall end of the sheet and curls over to the side; a short low one on the near side                              # lopsided: one big tongue on the far side that curls over and drops, one short low one on the near side
EEWB_SPLASH = dict(k=EEWB_K, seed=1, kit=KIT, hold=EEWB_HOLD, heavy=EEWB_HEAVY, tongues=EEWB_TONGUES, droop=1.0, shine=1.0, ndrop=22, throw=-.55, sheet=1.45, early=.8, lobe=.4, skew=.85, fold=.5)   # the spray flies out between them
EEWB_SLABS = ((-1.05, 40, 3.4, 4.6, 0), (-.40, 34, 2.6, 3.4, 1), (-1.75, 30, 3.8, 3.0, 2), (.20, 30, 2.2, 3.8, 3), (2.95, 26, 2.4, 2.6, 4))   # angle, how far, up speed, size, which


def eewb_slabs(st, f, sink=0.0, lay=None):
    """slabs of slate thrown out of the splash behind him and to the sides, never over him: each leaves the rim of the splash, flies out on a low arc, lands, rocks and lies
    still in the mud. The ones behind him fly behind him (back layer)"""
    R0 = 9 * EEWB_K * .5; g = 2.4; z0 = 7
    for th, D, vz, sz, i in EEWB_SLABS:
        t = f - .5 - .45 * i
        if t < 0: continue
        tl = (vz + math.sqrt(vz * vz + 2 * g * z0)) / g; q = min(t, tl); V = (D - R0) / tl; rr = R0 + V * q; z = max(0, z0 + vz * q - g / 2 * q * q)
        x, y = FX + math.cos(th) * rr, FY + 1 + math.sin(th) * rr * K; s_ = sz * (1 - sink)
        if s_ < 1.2: continue
        L = lay or (st.residue if t >= tl else st.back if math.sin(th) < -.2 else st.debris)
        if t >= tl and s_ >= 2.3: st.shade(x + s_ * .4, y + s_ * .2, s_ * 1.1, s_ * .5)
        bit(L, x, y - z, s_, i, min(t, tl) * .9, KIT.RIDE)


def eewb_charge(st, d, f): eb_charge(st, d, f, KIT, L=13, w=3.8, n=16, reach=(18, 32), drip=5, grains=(KIT.PAL[4], KIT.PAL[5], KIT.PAL[2]), orbit=7, orad=9.0, front_w=.7)


def eewb_release(st, d, f):
    eb_release(st, d, f, KIT, k=1.25, seed=13, nchip=4, npuff=0, star=0.0, cols=(KIT.PAL[1], KIT.PAL[3], KIT.PAL[4], KIT.PAL[5]), fan=False)
    ewb_spray(st, d, f, n=10, seed=43, k=1.2, kit=KIT)
    if d.name in EB_FRONT and 'ground' in st.L: st.ground.cut(eb_zone(d.name)[0])         # the splats too stay clear of her


eewb_drops = ewb_dropper(KIT, n=5, size=(1.3, 1.9), cl=14, L0=46)


def eewb_flight(st, d, f, off=(0, 0)):
    eb_flight(st, d, f, off, KIT, L0=46, w0=4.6, cw=4.0, cl=14, seed=23, ngrit=10, nclod=3, cols=None, ride=EEWB_RIDE, extra=eewb_drops, nclouds=0, rib=(30.0, 7.6), edge=.45)


def eewb_impact(st, d, f):
    """the mud slams down round him: a cream gleam, the heavy sheet lifts with its drooping tongues, drops fly and splat, slate slabs are thrown out to one side, the field of mud stays"""
    if f == 0: st.impact.disc(FX, FY - 12, 3.8, 3.2, CREAM); st.impact.disc(FX, FY - 12, 2.0, 1.7, KIT.PAL[6])
    ewb_splash(st, d, f, **EEWB_SPLASH)
    eewb_slabs(st, f)


def eewb_residue(st, d, f, end=False):
    sp = dict(EEWB_SPLASH); sp.pop('k'); sp.pop('kit'); sp.pop('hold'); ewb_rest(st, d, f, end, KIT, EEWB_K, lambda st, sink: eewb_slabs(st, 99, sink, st.residue), EEWB_HOLD, bubbles=3, **sp)


def eewb_wall(st, d, f, kit=None, water=None):
    """the mud slams flat on the wall: a broad lobed splat of glossy dark mud in the wall plane, domed, lit cream on its upper left; round drops thrown out round it; it slides,
    drips run down from its lower edge with a drop swelling at their ends, drops fall to the ground and splat; it fades"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; x, y = FX, FY - FLY; r = np.random.default_rng(37); kit = kit or KIT; P = kit.PAL
    grow = float(np.interp(f, (0, 1, 2), (.5, .88, 1.0))); slide = .45 * max(0, f - 2); fade = 1 - clamp((f - (NW_ - 3)) / 3); yy = y + slide; R = 7.5 * grow; q = r.uniform(0, 6.28, 3)
    X, Y = (_gx - x) / sx, _gy - yy; rho = np.hypot(X, Y); th = np.arctan2(Y, X)
    Rt = R * (1 + .22 * np.sin(3 * th + q[0]) + .14 * np.sin(5 * th + q[1]) + .08 * np.sin(8 * th + q[2])) * (1 + .18 * np.clip(Y / R, 0, 1))     # lobed, a little heavier below (it sags)
    on = rho < Rt; tmp = Lay()
    if on.any():
        u = rho / Rt; lam = -(X * .7 + Y * .72) / Rt * .8 + (1 - u * u) * .5
        t = np.where(lam > .55, 5, np.where(lam > .22, 4, np.where(lam > -.15, 3, 2))); tmp.put(on, np.array(P, np.uint8)[t][on])
        sp = (((X + .38 * R) / (.30 * R)) ** 2 + ((Y + .36 * R) / (.20 * R)) ** 2 < 1) & on; tmp.put(sp, P[5]); tmp.put(sp & ((((X + .42 * R) / (.17 * R)) ** 2 + ((Y + .38 * R) / (.11 * R)) ** 2) < 1), P[6])
        if water is not None:                                               # water runs on it: its wet light is teal (no pool in it: that would read as an eye)
            tmp.put(sp, P[5]); cr = on & (lam > .5) & (u > .58) & (u < .86); tmp.put(cr, water[4]); tmp.put(cr & (u > .66) & (u < .78) & (lam > .62), water[6])   # a crescent of wet light along its lit rim
    G = Goo()
    for j in range(5):                                                      # round drops thrown out round it
        a = j * 2 * math.pi / 5 + r.uniform(-.4, .4); l = R * r.uniform(1.35, 1.75); c, s_ = math.cos(a), math.sin(a); dr = r.uniform(1.3, 2.0) * (.7 + .3 * grow)
        G.strand([(x + c * (l - .6) * sx, yy + s_ * (l - .6)), (x + c * l * sx, yy + s_ * l)], (dr * .7, dr), gloss=((.3, 1.0),))
    Gd = Goo() if water is not None else G                                  # with water: the drips are of water
    for j in range(3):                                                      # drips running down from the lower edge, a drop swelling at the end
        e = f - 1 - j * .6
        if e > 0: dx_ = (j - 1) * 3.6 * sx; ly = yy + R * .8 + 2.4 * e; Gd.strand([(x + dx_, yy + R * .6), (x + dx_, ly)], (2.2, 1.5, 1.1), gloss=((.1, .5),)); Gd.strand([(x + dx_, ly - .3), (x + dx_, ly + .9)], (1.3, 1.9), gloss=((0, .6),))
    G.paint(tmp, P)
    if water is not None: Gd.paint(tmp, water)
    body = on.copy(); tmp.put((cv2.dilate(body.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~body & ~tmp.on(), P[0])
    tmp.a[..., 3] = (tmp.a[..., 3] * fade).astype(np.uint8); m = tmp.on(); st.impact.a[m] = tmp.a[m]
    if f == 0: st.flash.disc(x, y, 5 * sx + 1, 5, (90, 70, 40))
    D = Goo()
    for i in range(5):                                                      # drops fall off it to the ground
        e = f - .6 - .75 * i
        if e <= 0: continue
        dx_ = r.uniform(-6, 6) * sx; zz = y + R * .8 + .75 * e * e; gy = FY + r.uniform(-2, 4)
        if zz < gy: ewb_drop(D, x + dx_, zz, 0, 1.5 * e, r.uniform(1.3, 1.8), tear=1.0)
        elif fade > .2: ewb_splat(st, x + dx_, gy, 1.7, r.uniform(0, 6.28), i, kit, 1.0)
    tmp = Lay(); D.paint(tmp, P if water is None else water); m = tmp.on(); st.debris.a[m] = tmp.a[m]
    if fade < 1 and 'ground' in st.L: st.ground.a[..., 3] = (st.ground.a[..., 3] * fade).astype(np.uint8)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (eewb_charge if phase == 'charge' else eewb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        if phase == 'arrow': eewb_flight(st, d, f); eb_loop_cut(st, d)
        else: eb_start(st, d, f, eewb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 12); eewb_impact(st, d, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); eewb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); eewb_residue(st, d, f, end=phase == 'residue_end')
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'mud_splash'), (1, 'crown_up'), (4, 'drops_land')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mud_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 24)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
