"""FF bow - the Wide Flames arrow (tier 2). The arrow head drinks fire while she draws: a full flame with a dark red rim climbs it; on the release a fan of tongues is flung off the point;
the arrow flies wrapped in two sheets of flame, the dark red one at the back streaming longest, with sparks; where it strikes an enemy a wide fan of fire bursts up round him and flames run out over the ground,
and a burnt fan with three small fires stays and burns out.
The game moves the arrow (260 px/s). Nothing here contains a bow or a character, and nothing knows how far it flies.
Also: ff_* helpers the tier 3 fire arrows import (the double sheet, wide ground flames, small standing fires, a smoke column)."""
from fire8 import *
from FFF_sword import faceless
from F_bow import (TIP, GRIP, Fly, tip, cast_layer, fb_way, fb_root, fb_glint, SPEED, FLY, STEP, WARM, HOT_, fb_head, fb_core, fb_charge, fb_release, fb_flight, fb_trail, fb_start, fb_scorch, fb_burst, fb_crown, fb_spray, fb_tufts,
                   fb_rising, fb_wisps, fb_wall, fb_meta, fb_timeline, NEXT, view)

ID, NAME, TIER = 'FF', 'Wide Flames', 2
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 16, 10, 12, 10
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
SOOT = (hx('#43363d'), hx('#5d5057'), hx('#796b6d'), hx('#9d918c'))


def big(lay, G): burn(lay, np.clip(G, 0, 2), speck=6)                  # a full flame: dark red rim, white root
def back(lay, G): burn(lay, np.clip(G, 0, 2), DEEP, speck=6)           # the cooler sheet at the back


# ------------------------------------------------------------------------------------------------ kit for the bigger arrows
def ff_flight(st, d, f, off=(0, 0), L0=27, n=3, w0=6.6, lead=7, seed=21, nsp=10, smoke=0, glow=.24, core=2.4, deep=1.3, shaft=16, lift=.32, paint=None, deepc=DEEP, dn=1, dw=1.1, spread=.20, dspread=.16):
    """two sheets: the long dark red one at the back streams furthest, the full flame over it, the white-hot point in front; the dark shaft is seen through them"""
    F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; T = f % N; hd = F.at(lead - 2)
    G = fb_trail(d, x + hd[0], y + hd[1], (T + 3) % N, L0 * deep, dn, w0 * dw, 1.3, lift - .04, seed + 7, dspread); burn(st.trail, np.clip(G, 0, 2), deepc, speck=6)
    fb_flight(st, d, f, off, L0, n, w0, 1.9, lead, seed, paint or big, nsp, smoke, glow, core, shaft, lift, spread)


def ff_release(st, d, f, reach=(13, 19, 21, 17, 11, 6, 0, 0), n=5, fan=.95, wide=.26, seed=11, paint=None, nsp=18, glow=.42, ring=1.3, hot=(2.0, 1.9, 1.7, 1.45, 1.2, 1.0, .9, .9)):
    """the string is let go: a muzzle flash of fire at the bow. A fan of thin tongues bursts out round the way of the arrow, stays rooted at the bow, tears off at the root and dies there,
    a ring of flame stands across the way for two frames, sparks fly on with the arrow. Nothing flies away as a ball: the arrow itself carries the fire on"""
    F = Fly(d); t = fb_root(d, 7.5 * ring, exact=True); lay = cast_layer(st, d); v, ax = fb_way(d); R = (reach[f] if f < len(reach) else 0) * (1 - .3 * max(0, d.dy)); r = np.random.default_rng(seed); L = []
    if R > 2:
        for i in range(n):
            s_ = (i - (n - 1) / 2) / max(1, (n - 1) / 2); a = ax + s_ * fan * (1 + .08 * f) + r.uniform(-.08, .08); c = F.at(2 + .8 * f, 0, 0)
            L.append((t[0] + c[0], t[1] + c[1] - .6 * f, a - .12 * f * math.cos(ax) * 0, R * (1.15 - .45 * abs(s_)) * r.uniform(.85, 1.1), max(2.6, R * wide * (1.1 - .35 * abs(s_))), (.6 if s_ > 0 else -.6), r.uniform(0, 6), hot[min(f, len(hot) - 1)], min(.9, .18 * f), .10))
        G = licks8(f, 12, L, seed, .32, .30, .7)
        if f < 2: G = np.maximum(G, fb_core(t[0], t[1], 2.8 - f * .8, 2.0))
        (paint or big)(lay, faceless(G, d.name))
    if f < 2:
        R_ = (5.0, 8.5)[f] * ring; P_ = [F.at(3 + 3 * f, R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 61)]
        for i in range(60):
            a0, b0 = P_[i], P_[i + 1]
            if f == 1 and i % 15 in (6, 7): continue
            lay.line([(t[0] + a0[0], t[1] + a0[1]), (t[0] + b0[0], t[1] + b0[1])], (FIRE[7], FIRE[5])[f] if a0[2] >= 0 else (FIRE[5], FIRE[3])[f], 2 if f == 0 else 1)
    r = np.random.default_rng(seed + 1); P = []
    for i in range(nsp):
        a = ax + r.uniform(-.6, .6); sp = r.uniform(4.0, 8.5); q = f - r.uniform(0, 1.2)
        if 0 < q < r.uniform(3.5, 6.0): D = (1 - .8 ** q) / .2; P.append((t[0] + math.cos(a) * sp * D, t[1] + math.sin(a) * sp * D * .9 + .35 * q * q, math.cos(a) * sp * .8 ** q, math.sin(a) * sp * .8 ** q, q / 6, 2 if i % 3 == 0 else 1))
    embers(st.debris if d.name != 'N' else lay, P); st.pool(t[0] + d.dx * 8, max(FY + d.dy * 24, t[1] + 8) if d.dy > 0 else FY + d.dy * 18, 26, WARM, glow * (1, .85, .6, .38, .2, .08, 0, 0, 0, 0)[min(f, 9)])


def ff_ground(T, f, R, n, L, seed=13, born=1, life=7, hot=1.6, front=None):
    """flames that run out over the ground from the blow: each is born near the middle, runs outward, leans out and burns down"""
    r = np.random.default_rng(seed); out = []
    for i in range(n):
        a = i * 2 * math.pi / n + r.uniform(-.25, .25); dl = r.uniform(0, 1.6); q = (f - born - dl) / life
        if q <= 0 or q >= .86 or (front is not None and (math.sin(a) > 0) != front): continue
        rr = R * (.35 + .65 * (1 - (1 - q) ** 2)) * r.uniform(.8, 1.1); x, y = FX + math.cos(a) * rr, FY + math.sin(a) * rr * K; l = L * r.uniform(.8, 1.2) * min(1, q * 5) * (1 - .35 * q)
        out.append((x, y, -math.pi / 2 + .55 * math.cos(a), l, max(3, l * .42), (.5 if i % 2 else -.5), i * 1.7, hot - .5 * q, .8 * clamp((q - .5) / .36), .12))
    return licks8(T, 12, out, seed, .34, .35, .6) if out else np.zeros((H, W), np.float32)


def ff_fires(st, T, N_, spec, k=1.0, hot=1.55, paint=None, seed=41, least=3):
    """small fires left on the ground: each is a little group of 2-3 standing tongues that lean, flicker and loop in N_ frames (never a round ball). spec = [(x, y, size, phase)] from the feet"""
    w = (T % N_) / N_
    for j, (x, y, sz, ph) in enumerate(spec):
        h = sz * k
        if h < least: continue
        L = []
        for i, (da, dl, dw, dx) in enumerate(((-.08, 1.0, .34, 0), (-.46, .64, .30, -.30), (.40, .54, .28, .32))[:3 if sz > 9 else 2]):
            e = 1 + .16 * math.sin(2 * math.pi * (w * 2 + ph * .13 + i * .29)) + .07 * math.sin(2 * math.pi * (w * 3 + i * .41))
            L.append((FX + x + dx * h * .45, FY + y, -math.pi / 2 + da + .10 * math.sin(2 * math.pi * (w + ph * .1 + i * .3)), h * dl * e, max(2.6, h * dw), (.4 if (i + j) % 2 else -.4), ph + i * 1.9, hot, 0, .12))
        G = licks8(T % N_, N_, L, seed + j, .30, .38, .7); (paint or big)(st.back if y < 0 else st.front, G)


def ff_plume(lay, f, src, born=(5, 12), life=8, rise=1.7, drift=.35, r0=2.2, r1=6.5, cols=SOOT, warm=hx('#7a4434'), seed=5, every=1):
    """a column of smoke torn off the flames: a puff leaves each source every frame, rises, drifts, swells and rolls; touching puffs melt into one rolling column (rims first, then bodies, then the light).
    src = [(x, y)] from the feet; the youngest puffs still glow from below"""
    r = np.random.default_rng(seed); P = []
    for si, (x0, y0) in enumerate(src):
        for b in range(born[0], born[1] + 1, every):
            q = f - b - .5 * si; j = r.uniform(-1, 1)
            if q < 0 or q >= life: continue
            k = q / life; rr = (r0 + (r1 - r0) * k ** .7) * (1 - .55 * max(0, k - .7) / .3) * (.85 + .15 * abs(j))
            P.append((FX + x0 + drift * q + 1.5 * j + .9 * math.sin(q * .8 + si), FY + y0 - rise * q - .04 * q * q, rr, k))
    for x, y, rr, k in P: lay.disc(x, y, rr + 1, rr * .9 + 1, cols[0])
    for x, y, rr, k in P: lay.disc(x, y, rr, rr * .9, cols[1])
    for x, y, rr, k in P:
        if k < .3: lay.disc(x + rr * .1, y + rr * .4, rr * .62, rr * .42, warm)
    for x, y, rr, k in P: lay.disc(x - rr * .24, y - rr * .28, rr * .64, rr * .56, cols[2])
    for x, y, rr, k in P:
        if rr > 2.6 and k < .75: lay.disc(x - rr * .42, y - rr * .46, rr * .3, rr * .26, cols[3])


# ------------------------------------------------------------------------------------------------ FF itself
CROWN = ((-1.6, 6, 44, 9.5, -.08, 1), (-2.55, 14, 30, 7.5, -.42, 1), (-.6, 15, 34, 8.0, .40, 1), (-2.05, 17, 18, 5.6, -.66, 2), (-1.1, 13, 22, 6.0, .22, 3), (-.1, 18, 15, 5.0, .62, 2),
         (2.55, 15, 14, 5.4, -.58, 2), (1.2, 12, 11, 4.8, .18, 3), (.45, 16, 16, 5.4, .55, 2))
TUFTS = ((-19, -2, 15.0, 0), (17, 0, 12.5, 3), (3, 7, 10.0, 5))


def impact(st, f):
    """a white blow; a wide fan of fire bursts up round him (the tall dark red sheet at the back), flames run out over the ground, sparks fly; a burnt fan with three little fires stays"""
    fb_scorch(st, (10, 16, 20, 22)[min(f, 3)], 1, (1, .9, .7, .5, .3, .15, 0)[min(f, 6)], 5)
    if f < 5: big(st.impact, fb_burst(f, FX, FY - 14, (8, 13, 15, 13, 9)[f], (2.0, 1.9, 1.7, 1.4, 1.1)[f], 9, 5))
    die = (8, 14)
    back(st.back, fb_crown(f + 3, f, [(a, dd + 2, l * 1.15, w * 1.2, le * 1.2, dl) for a, dd, l, w, le, dl in CROWN], 1, 3.0, (die[0] - 1, die[1]), 1.45, 17, front=False, cool=.3))
    big(st.back, fb_crown(f, f, CROWN, 1, 2.6, die, 1.8, 9, front=False)); big(st.back, ff_ground(f, f, 24, 8, 12, 13, 1, 8, front=False))
    big(st.front, fb_crown(f, f, CROWN, 1, 2.6, die, 1.8, 9, front=True)); big(st.front, ff_ground(f, f, 24, 8, 12, 13, 1, 8, front=True))
    if f >= 9: ff_fires(st, f - NI, NF, TUFTS, .55 + .45 * clamp((f - 9) / 5))
    fb_spray(st, f, 20, 61, (3, 8), (2.5, 6), 16, (6, 10))
    st.pool(FX, FY, 50, WARM, (.48, .54, .50, .45, .40, .35, .31, .27, .24, .21, .19, .17, .16, .15, .14, .14)[f]); st.pool(FX, FY - 2, 24, HOT_, (.34, .30, .24, .18, .13, .09, .06, .04, .02, 0, 0, 0, 0, 0, 0, 0)[f])


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF
    fb_scorch(st, 22, 1 if not end else clamp(k * 1.6), 0, 5); ff_fires(st, T, NF, TUFTS, k ** .8 if end else 1)
    fb_rising(st, T, 5, 71, NF, NF if end else None, 16)
    if end and f >= 2: fb_wisps(st.dissipate, (f - 2) / 7.5, ((-14, -8, 0, 1.0), (12, -6, .15, .8), (2, 2, .3, .6)))
    st.pool(FX, FY, 30, WARM, .16 * k * (1 + .12 * math.sin(2 * math.pi * T / NF * 2)))


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        if phase == 'charge': fb_charge(st, d, f, 1.0, 10, 4, 7, .18, 3, big, 13.0 * (1 - .3 * max(0, d.dy)))
        else: ff_release(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        ff_flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, ff_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); fb_wall(st, d, f, 15, 10, 31, 1.95, 16, big, .34, NW_)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    from F_bow import fb_front
    fb_front(st, d, phase, f, 7)
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'flames_up'), (9, 'small_fires')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 24)


def timeline(anim, d):
    T = fb_timeline(d, NI, NF, NE_, 2800, 2350); T['moments'] = [250, 550, 750, 850, 1000, 1170, 1300, 1550, 2250]; return T
