"""EEE bow - the Boulder arrow (tier 3). While she draws, sand and grit spiral up out of the ground in a wide gold-lit swirl and pack onto the arrow head as a big boulder point with three gold seams that pulse;
on the release a heavy burst of sand rolls off the bow, stones fly and the ground flashes gold; the arrow flies trailing the widest comet of sand rock (gold at the head, slate at its tail) with boulders
tumbling in it, big dust clouds rolling off its tail, grit and clods falling out, a faint gold glow under it; where it strikes an enemy the ground flashes gold, rock and earth burst high into the air,
four fat fountains of soil and rock burst out round him (the tallest behind him) and break at the top into lumps that fall on arcs, a big ring of slabs is levered up round him (the side toward her stays flat), dust rolls out low,
boulder chunks fall back to one side; the slabs sink and a churned bowl stays, broken plates leaning on its far rim, 5 jagged cracks running out of it.
Bigger than EE in every part (E_bow is the kit: eb_* names), in the sand rock and gold force of the approved EEE (EEE_sword's Boulder kit). The game moves the arrow (260 px/s)."""
from dirs import *
from E_bow import (NC, NR, NL, N, NI, NW_, NF, NE_, PH, EB_FRONT, eb_zone, eb_loop_cut, eb_clear, eb_charge, eb_release, eb_flight, eb_start, eb_residue, eb_wall, eb_shatter, eb_rim, eb_bowl, eb_cracks, eb_heap, eb_clouds, eb_over, EARTHY, fb_meta, fb_timeline, NEXT, view, TIP, GRIP, Fly, FLY, tip)
from EEE_sword import Boulder, GOLD
from E import pit, crumbs, scatter, cloud, bit, CRUST
from EEE import Jets, AMB, Billow

ID, NAME, TIER = 'EEE', 'Boulder', 3
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
KIT = Boulder()
EEEB_DUST = (hx('#4a3040'), hx('#7e5c44'), hx('#b08a58'), hx('#e8cf8e'))    # sand dust: rim, shade, body, light (darker than the floor, so it reads on sand)
EEEB_CHIPS = eb_heap(97, 12, (8, 42), (6, 32), (6.0, 10.5), (1.8, 3.4), 4)  # boulder chunks of the burst point: thrown high from 14 px up, they bounce and lie still
EEEB_PIT = (8.0, 11.5, 12.5)
EEEB_K = 1.05                                                           # the size of the blow against EE_sword's heavy blow
EEEB_RING = .78                                                         # the slab ring against EEE_sword's finisher
EEEB_RIDE = ((.26, .6, 2.9), (.44, -.6, 2.5), (.62, .5, 2.2), (.78, -.4, 1.9), (.92, .3, 1.6))


def eeeb_glow(st, d, x, y, r, k):
    """gold light on the ground; facing the viewer it keeps 6 px off her whole outline"""
    st.pool(x, y, r, GOLD, k)
    if d.name in EB_FRONT and st.glow is not None: st.glow[eb_zone(d.name)[0]] = 0


def eeeb_charge(st, d, f):
    eb_charge(st, d, f, KIT, L=13, w=3.8, n=16, reach=(18, 32), drip=5, grains=(KIT.BAND[4], KIT.BAND[5], KIT.BAND[1]), orbit=7, orad=9.0, front_w=.7)
    t = eb_clear(d); eeeb_glow(st, d, t[0], FY + 3 + max(0, d.dy) * 10, 20, .16 * (1 + .35 * math.sin(2 * math.pi * f / NC)))


def eeeb_release(st, d, f):
    eb_release(st, d, f, KIT, k=1.6, seed=13, nchip=8, npuff=10, star=1.6, cols=EEEB_DUST)
    t = eb_clear(d);
    if f < 4: eeeb_glow(st, d, t[0], max(t[1] + 6, FY + 2) if d.name in EB_FRONT else FY + 2 + d.dy * 14, (22, 26, 24, 18)[f], (.45, .32, .18, .08)[f])


def eeeb_flight(st, d, f, off=(0, 0)):
    eb_flight(st, d, f, off, KIT, L0=46, w0=4.6, cw=4.0, cl=14, seed=23, ngrit=15, nclod=4, cols=EEEB_DUST, ride=EEEB_RIDE, nclouds=8, cloud=(4.0, 6.2), rib=(30.0, 7.6))
    p = Fly(d).at(2); st.pool(FX + off[0] + p[0], FY + off[1] + p[1], 14, GOLD, .12 * (1 + .25 * math.sin(2 * math.pi * f / N)))      # a faint gold glow on the ground under the head


# the moment of height: 4 fat fountains of soil and rock burst out of the hole round him (the tallest behind him), break at the top into lumps that fall on arcs
EEEB_FOUNT = ((-8, -6, -.40, 46, 0.0, 1, 56), (9, -5, .40, 38, .55, 2, 46), (-18, 4, -.70, 30, .95, 3, 34), (17, 5, .62, 28, 1.25, 4, 32))   # x, y off the centre, lean (px out per px up), height, delay (one after another), seed, clods
EEEB_RIM = (5, 3.2, (-1.0, -.1, .95))                                     # the broken plates on the far rim of the bowl: seed, thickness, angles from the way of the arrow
EEEB_CLOD = [hx(c) for c in ('#1e1424', '#3e2836', '#5e3e3e', '#7e5844', '#a77c50', '#d6b47a')]   # clods of dark wet soil with cream light on them
EEEB_SPRAY = [hx(c) for c in ('#6e4a44', '#946a50', '#be9262', '#e8cf8e')]   # the body of earth and dust round them
EEEB_UP = 2.4                                                             # frames a clod takes to the top


@lru_cache(None)
def _eeeb_fparts(seed, n, Hm, lean):
    """real flight: n clods poured out of the ground for 2.2 frames (the later ones weaker), each up to the top of the fountain (a little lower at the edges of the cone), out along the lean, a few wide; g pulls them down on arcs"""
    r = np.random.default_rng(seed); g = 2 * Hm / EEEB_UP ** 2; O = []
    for i in range(n):
        c = r.uniform(-1, 1); b = r.uniform(0, 1) ** 1.3 * 2.2; hh = Hm * (1 - .30 * c * c) * r.uniform(.84, 1.0) * (1 - .30 * b); vy = -math.sqrt(2 * g * hh); w = (5.5 + 1.2 * r.random()) / EEEB_UP   # it keeps pouring out, weaker and weaker, so the foot stays filled; w: half the width of the cone at its top / time to the top
        sp = i % 4 == 0; vy *= 1.07 if sp else 1.0; w *= 1.9 if sp else 1.0                    # one in four is spray: thrown wider and higher, so the top breaks up ragged
        O.append((b, r.uniform(-1.4, 1.4), vy, lean * hh / EEEB_UP + c * w, r.uniform(1.3, 2.2) * (1.55 if i % 7 == 0 else 1), r.uniform(-1.5, 5.0), i))   # born, x at the foot, up, out, size, ground, id
    return g, O


def _eeeb_blob(F, x, y, rx, ry, soft=.9):
    """a 0..1 ellipse added into the field F, computed only round it"""
    x0, x1, y0, y1 = max(0, int(x - rx - 2)), min(W, int(x + rx + 3)), max(0, int(y - ry - 2)), min(H, int(y + ry + 3))
    if x0 >= x1 or y0 >= y1 or rx < .4: return
    gx = np.arange(x0, x1, dtype=np.float32)[None, :]; gy = np.arange(y0, y1, dtype=np.float32)[:, None]; v = np.clip((1 - np.sqrt(((gx - x) / rx) ** 2 + ((gy - y) / ry) ** 2)) / soft, 0, 1)
    np.maximum(F[y0:y1, x0:x1], v, out=F[y0:y1, x0:x1])


def eeeb_fount(st, d, f):
    """f = frames since the blow. Each fountain is a cone of clods in a body of dust: poured out of the hole for 2.2 frames they rise in 2-3 frames to a crown,
    spread, fall out on arcs, land, crumble; the dust of the cone hangs and drifts out, thinning"""
    for bx, by, lean, Hm, t0, sd, n in EEEB_FOUNT:
        x0, y0 = FX + bx, FY + by; lay = st.back if by < 0 else st.front; g, O = _eeeb_fparts(sd + 300, n, Hm, lean); P, D = [], []
        for t_, x_, vy, vx, s, gy, i in O:
            t = f - t0 - t_ + .5
            if t <= 0: continue
            x, y = x0 + x_ + vx * t, y0 + vy * t + .5 * g * t * t; yg = y0 + gy
            if y < yg or t < 1:
                P.append((y, x, s, i, t)); th = min(t, EEEB_UP + .5); D.append((x0 + x_ + vx * th, y0 + vy * th + .5 * g * th * th, t, i))   # its dust hangs at the crown while it falls out
            else:                                                           # landed: it lies and crumbles away
                tl = (-vy + math.sqrt(vy * vy + 2 * g * (yg - y0))) / g; q = s * (1 - clamp((t - tl) / 3.0))
                if q > .7: P.append((yg, x0 + x_ + vx * tl, q, i, t))
        F_ = np.zeros((H, W), np.float32)                                   # the dust of the cone: one body round the clods, it trails them, swells, hangs and thins
        top = min([y for x, y, t, i in D] or [y0]); hz = max(4.0, y0 - top)
        for x, y, t, i in D:
            e = t / 7.0; hf = clamp((y0 - y) / Hm); hr = (y0 - y) / hz; k = t - EEEB_UP - .5
            if e >= 1 or hr > .72 or i % 4 == 0 or f - t0 > 3.3: continue                    # the head of a fountain and its spray are loose clods: no round tip, no lone balls
            if k > .6 * (i % 3): continue                                   # the crown tears up: its dust thins out as the lumps fall
            r_ = (1.3 + 3.4 * hf ** .9 + .3 * min(t, 4)) * (1 - .25 * e); _eeeb_blob(F_, x, y + .5 * min(t, 3) + 1, r_ * 1.1, r_, .7)   # narrow at the foot, wide up high
        if F_.any(): Cl = Lay(); cloud(Cl, F_, EEEB_SPRAY, cut=.25, rim=EEEB_CLOD[1], speck=8, soft=.8); eb_over(lay, Cl, .80 * (1 - .5 * clamp((f - t0 - 2.3) / 1.0)))
        for y, x, s, i, t in sorted(P): bit(lay, x, y + s * .6, s, i, t * .9, EEEB_CLOD)


@lru_cache(None)
def _eeeb_roll(dn, k=EEEB_K, fan=1.9):
    """the dust that rolls out low over the ground (no puffs rise: the fountains are the height)"""
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); return Billow(141).add(.5, 9, FX, FY + 2, ang=(g - fan, g + fan), speed=(3.5 * k, 6 * k), size=(4.2 * k, 6.5 * k), life=(6, 9), up=(0, .15), even=True, drag=.76, rad=14 * k)


def eeeb_impact(st, d, f):
    """the boulder point bursts on him: a gold flash, rock and earth burst high, the floor breaks into a wide bowl, a big ring of slabs is levered up round it (not on her side), dust rolls out low,
    boulder chunks fall back and bounce; the slabs sink"""
    B = _eeeb_roll(d.name)
    eb_bowl(st, d, EEEB_PIT[min(f, 2)], 37, cracks=eeeb_cracks(d.name), crack=(.4, .8, 1)[min(f, 2)], clods=16, size=(2.0, 4.2), lumps=4)
    if f <= 4: st.pool(FX, FY, (24, 30, 34, 30, 24)[f], GOLD, (.60, .50, .36, .22, .10)[f])
    if f == 0: st.debris.disc(FX, FY - 1, 3.4, 2.2, AMB[3])
    eb_shatter(st, f, 1.7, KIT.BAND[2:])
    if f >= 7: eb_rim(st, d, min(3.6, 2.0 + (f - 7) * .4), EEEB_PIT[-1], *EEEB_RIM)     # the far slabs settle as the broken plates that stay on the rim
    KIT._d = d; KIT.slabs(st, f, KIT.COAT, scale=EEEB_RING, sink_at=7.0, fan=100)
    crumbs(st, st.debris, d, f - .2, EEEB_CHIPS, z0=14, g=2.4, cols=KIT.RIDE)
    B.draw(st.back, f + .4, y1=FY - 1); B.draw(st.dissipate, f + .4, y0=FY - 1); eeeb_fount(st, d, f)


def eeeb_cracks(dn): return eb_cracks(dn, 10.5, 34, 2.6, 41, 5)


def eeeb_residue(st, d, f, end=False): eb_residue(st, d, f, KIT, end, R=EEEB_PIT[-1], clods=16, chips=EEEB_CHIPS, seed=37, rift=eeeb_cracks(d.name), rim=EEEB_RIM)


def eeeb_wall(st, d, f): eb_wall(st, d, f, KIT, n=16, seed=33, R=2.5, cols=EEEB_DUST)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (eeeb_charge if phase == 'charge' else eeeb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        if phase == 'arrow': eeeb_flight(st, d, f); eb_loop_cut(st, d)
        else: eb_start(st, d, f, eeeb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); eeeb_impact(st, d, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); eeeb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); eeeb_residue(st, d, f, end=phase == 'residue_end')
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (1, 'rock_bursts_up'), (2, 'slabs_up'), (8, 'slabs_sink')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'dust_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 28)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
