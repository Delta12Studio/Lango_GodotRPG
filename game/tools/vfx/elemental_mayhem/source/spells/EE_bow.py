"""EE bow - the Big Rock arrow (tier 2). While she draws, ochre grit spirals up out of the ground and packs onto the arrow head as a knobbly point of warm rock with gold seams that pulse;
on the release a heavier puff of sand bursts off the bow and stones fly; the arrow flies trailing a thick comet of ochre earth (cream at the head, slate at its tail) with stones tumbling in it,
soft dust clouds rolling off its tail, grit and clods falling out; where it strikes an enemy the rock point bursts, the floor breaks into a bowl and a ring of rock plates is levered up round him
(the side toward her stays flat), earth jets, dust rolls out low, stones fall back; the plates sink again and a churned bowl stays, broken plates leaning on its far rim, stones to one side, 5 jagged cracks running out.
Bigger than E in every part (E_bow is the kit: eb_* names), in the warm ochre rock of the approved EE (EE_sword's Rock kit). The game moves the arrow (260 px/s)."""
from dirs import *
from E_bow import (NC, NR, NL, N, NI, NW_, NF, NE_, PH, eb_charge, eb_release, eb_flight, eb_start, eb_residue, eb_wall, eb_shatter, eb_bowl, eb_cracks, eb_heap, eb_rim, fb_meta, fb_timeline, NEXT, view, TIP, GRIP, Fly, FLY)
from EE_sword import Rock
from E import pit, crumbs, scatter

ID, NAME, TIER = 'EE', 'Big Rock', 2
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
KIT = Rock()
EEB_DUST = (hx('#4a2c38'), hx('#7e5238'), hx('#ad7648'), hx('#dcac6c'))     # warm ochre dust: rim, shade, body, light (darker than the floor, so it reads on sand)
EEB_CHIPS = eb_heap(93, 10, (8, 34), (5, 26), (2.0, 5.0), (1.7, 3.0), 3)  # the stones of the burst rock point: thrown out from 14 px up, they bounce and lie still
EEB_PIT = (7.0, 10.0, 11.0)
EEB_RIM = (3, 2.9, (-.9, .1, 1.0))                                      # the broken plates on the far rim of the bowl: seed, thickness, angles from the way of the arrow
EEB_K = .85                                                             # the size of the blow against EE_sword's heavy blow
EEB_RIDE = ((.30, .6, 2.4), (.52, -.6, 2.1), (.72, .45, 1.9), (.88, -.35, 1.6))


def eeb_charge(st, d, f): eb_charge(st, d, f, KIT, L=12, w=3.2, n=14, reach=(16, 28), drip=4, grains=(KIT.BAND[4], KIT.BAND[5], KIT.BAND[1]), orbit=6, orad=7.5, front_w=.75)


def eeb_release(st, d, f): eb_release(st, d, f, KIT, k=1.3, seed=12, nchip=6, npuff=8, star=1.3, cols=EEB_DUST)


def eeb_flight(st, d, f, off=(0, 0)):
    eb_flight(st, d, f, off, KIT, L0=38, w0=3.8, cw=3.3, cl=12, seed=22, ngrit=12, nclod=3, cols=EEB_DUST, ride=EEB_RIDE, nclouds=7, cloud=(3.6, 5.4), rib=(26.0, 6.6))


def eeb_impact(st, d, f):
    """the rock point bursts on him: a star of light sand, the floor breaks into a bowl, a ring of rock plates is levered up round it (not on her side), earth jets, dust rolls out low, stones fall back; the plates sink"""
    B, J, C = KIT.dust(d.name, EEB_K)
    eb_bowl(st, d, EEB_PIT[min(f, 2)], 17, cracks=eeb_cracks(d.name), crack=(.4, .8, 1)[min(f, 2)], clods=14, size=(1.8, 3.8))
    eb_shatter(st, f, 1.35, KIT.BAND[2:])
    if f >= 6: eb_rim(st, d, min(3.6, 2.0 + (f - 6) * .35), EEB_PIT[-1], *EEB_RIM)        # the far plates settle as the broken plates that stay on the rim
    KIT._d = d; KIT.slabs(st, f, KIT.COAT, scale=EEB_K, sink_at=6.5)
    crumbs(st, st.debris, d, f - .2, EEB_CHIPS, z0=14, g=2.6, cols=KIT.RIDE)
    B.draw(st.back, f + .4, y1=FY - 1); J.draw(st.back, f + .3, y1=FY - 1); J.draw(st.dissipate, f + .3, y0=FY - 1); B.draw(st.dissipate, f + .4, y0=FY - 1)


def eeb_cracks(dn): return eb_cracks(dn, 9.0, 28, 2.2, 23, 5)


def eeb_residue(st, d, f, end=False): eb_residue(st, d, f, KIT, end, R=EEB_PIT[-1], clods=14, chips=EEB_CHIPS, seed=17, rift=eeb_cracks(d.name), rim=EEB_RIM)


def eeb_wall(st, d, f): eb_wall(st, d, f, KIT, n=13, seed=32, R=2.0, cols=EEB_DUST)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (eeb_charge if phase == 'charge' else eeb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        eeb_flight(st, d, f) if phase == 'arrow' else eb_start(st, d, f, eeb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); eeb_impact(st, d, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); eeb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); eeb_residue(st, d, f, end=phase == 'residue_end')
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'ground_breaks'), (2, 'plates_up'), (7, 'plates_sink')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'dust_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 22)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
