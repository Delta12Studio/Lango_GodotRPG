"""FFF bow - the Inferno arrow (tier 3). While she draws, a small sun is born on the arrow head: a white-hot ball whose skin swirls, ringed by flickering tongues. On the release a fan of fire bursts at the bow
and a crescent of flame sweeps across the way of the arrow. The arrow flies as a fireball: the little sun on its point, two long sheets of flame streaming behind, a rain of sparks.
Where it strikes an enemy: a white blow, a burst of fire, a ring of flame that races out over the ground, a tall eruption of tongues round him (the dark red sheet at the back), sparks thrown wide,
torn see-through smoke rising off the top; a burnt splat with five small fires stays, smoking thinly, and burns out.
The game moves the arrow (260 px/s). Nothing here contains a bow or a character, and nothing knows how far it flies."""
from fire8 import *
import cv2
from FFF_sword import faceless, fine
from flame import sweep, ringfire
from sim import lit, tidyq, blur, blob, _gx, _gy
from F_bow import (TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP, WARM, HOT_, fb_head, fb_core, fb_charge, fb_way, fb_start, fb_burst, fb_crown, fb_spray, fb_rising, fb_wisps, fb_wall, fb_meta,
                   fb_timeline, NEXT, view)
from FF_bow import big, back, ff_flight, ff_release, ff_fires

ID, NAME, TIER = 'FFF', 'Inferno', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 12, 12, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
SMK = (hx('#2e2228'), hx('#463840'), hx('#62525a'), hx('#857674'))   # warm charcoal, lit from the top left


# ------------------------------------------------------------------------------------------------ the small sun
def fff_sun(x, y, R, T, N_, hot=2.0, seed=3, n=7, cl=5.0, lean=-math.pi / 2, lk=.3):
    """a white-hot ball whose skin swirls round once per loop, ringed by n short tongues that flicker out of it and lean toward `lean` by lk"""
    w = (T % N_) / N_; X, Y = _gx - x, _gy - y; r = np.hypot(X, Y); a = np.arctan2(Y, X)
    sw = .55 * np.sin(3 * a + 2 * math.pi * w + r * .9) + .30 * np.sin(5 * a - 4 * math.pi * w + r * .5 + 1.3)
    G = np.where(r < R, np.clip(hot - 1.3 * (r / R) ** 1.5 + .30 * sw * (r / R), 0, 2), 0).astype(np.float32); L = []
    for i in range(n):
        t = i * 2 * math.pi / n + .4; d_ = (lean - t + math.pi) % (2 * math.pi) - math.pi; t = t + lk * d_
        e = 1 + .30 * math.sin(2 * math.pi * (w * 2 + i * .37)) + .12 * math.sin(2 * math.pi * (w * 3 + i * .61)); l = cl * e * (1 + .5 * lk * math.cos(d_ - lk * d_))
        L.append((x + math.cos(t) * R * .7, y + math.sin(t) * R * .7, t, l, max(2.6, R * .75), (.5 if i % 2 else -.5), i * 1.7, 1.35, 0, .12))
    return np.maximum(G, licks8(T % N_, N_, L, seed, .30, .30, .7))


# ------------------------------------------------------------------------------------------------ see-through torn smoke
def fff_smoke(lay, G, fire=None, cut=.16, a_edge=.32, a_body=.60):
    """smoke as torn wisps you can see through: warm charcoal, lit from the top left, its thin edges more see-through than its body; where fire burns below, its underside glows red"""
    G = np.asarray(G, np.float32); b = blur(G, 1.0); on = b > cut
    if not on.any(): return
    t = np.clip((b - cut) / (1 - cut), 0, 1); l = .40 + .62 * lit(G, 2.6) + .30 * (blur(t, 2) - .35); q = np.clip(blur(l.astype(np.float32), 1.2) * len(SMK), 0, len(SMK) - 1).astype(np.uint8) + 1; q[~on] = 0; q = tidyq(q, 16, 12); on = q > 0
    edge = on & (t < .24)
    for i, c in enumerate(SMK):
        m = q == i + 1; lay.alpha = a_edge; lay.put(m & edge, c); lay.alpha = a_body; lay.put(m & ~edge, c)
    if fire is not None:
        near = blur(np.clip(fire, 0, 1).astype(np.float32), 6); m = on & ~edge & (near > .30); lay.alpha = .45; lay.put(m, hx('#6a2024'))
    lay.alpha = 1.0


def fff_tear(G, w, pv=6, bite=1.0):
    """warp a smoke field by slow noise and tear it into upright rags and strands (seamless when w runs 0..1 over a loop)"""
    up = _gy / 13 + w * 4; wx = wavp(91, _gx / 11, up, 32, 4) * 6; wy = wavp(92, _gx / 14, up, 32, 4) * 3; G = cv2.remap(np.float32(G), _gx.astype(np.float32) + wx, _gy.astype(np.float32) + wy, cv2.INTER_LINEAR)
    n = .55 * wavp(93, _gx / 4.5, _gy / 11 + w * pv, 32, pv) + .30 * wavp(94, _gx / 2.6, _gy / 6 + w * pv, 32, pv)
    return np.where(G < .10, 0, np.clip(G * (1 - .35 * bite) - bite * (.10 + .32 * n), 0, 1))


def impact_smoke(f):
    """smoke torn off the tops of the tallest tongues from frame 6 to 13: separate strands rise, lean apart, swell, tear into rags and are gone by the end of the part"""
    G = np.zeros((H, W), np.float32)
    for e in np.arange(6, 13.5, .5):
        k = f - e; life = 8.0; j = int(e * 2) % 3
        if not 0 <= k < life: continue
        x0 = (-10, 3, 13)[j]; y0 = (-46, -60, -44)[j]; vx = (-.9, .2, 1.0)[j]
        x = FX + x0 + vx * k + 2 * math.sin(e * 2.1 + k * .5); y = FY + y0 - 2.3 * k ** 1.05; R_ = (4.6 + 1.3 * k) * (.85 + .3 * math.sin(e * 3.3))
        G += blob(x, y, R_ * .9, R_ * 1.45) * .80 * min(1, 1.4 * (1 - k / life)) * min(1, k / 1.5 + .35)
    return fff_tear(np.clip(G, 0, 1.25), f / 22, 6, .72) if G.max() > .05 else G


def fire_smoke(T, stop=None):
    """thin see-through smoke off the two biggest small fires: it loops with the fires (puffs born again and again), with `stop` no new ones are born"""
    G = np.zeros((H, W), np.float32)
    for j, (x0, y0) in enumerate(((-24, -20), (21, -18))):
        for i, age, life, r in cyc(T, NF, 3, (10, 12), 61 + j, None, stop):
            k = age / life; G += blob(FX + x0 + .5 * age + 1.5 * math.sin(age * .6 + i), FY + y0 - 2.0 * age, 2.8 + .4 * age, 4 + .5 * age) * .95 * min(1, 1.5 * (1 - k)) * min(1, age / 1.5 + .3)
    return fff_tear(np.clip(G, 0, 1.1), (T % NF) / NF, 6, .6) if G.max() > .05 else G


# ------------------------------------------------------------------------------------------------ the burnt splat
def fff_splat(st, r, k=1.0, heat=0.0, seed=7, rays=10):
    """the burnt mark of the eruption: a dark splat with ragged rays and a few flung drops; its rim glows while fresh"""
    if r < 1 or k <= .03: return
    X, Y = _gx - FX, (_gy - FY) / K; a = np.arctan2(Y, X); rr = np.hypot(X, Y); rg = np.random.default_rng(seed); R = r * (.70 + .09 * wavp(seed, a * 3 / math.pi, 3.3, 6, 8))
    for i in range(rays):
        ai = rg.uniform(0, 2 * math.pi); li = rg.uniform(.22, .62); wi = rg.uniform(.10, .22); d_ = np.abs((a - ai + math.pi) % (2 * math.pi) - math.pi); R = np.maximum(R, r * (.70 + li * np.clip(1 - d_ / wi, 0, 1) ** 1.3))
    m = rr < R
    for i in range(7):
        ai = rg.uniform(0, 2 * math.pi); q = r * rg.uniform(1.0, 1.35); s = rg.uniform(1.2, 2.4); m |= np.hypot(X - math.cos(ai) * q, Y - math.sin(ai) * q) < s
    g = st.ground; g.alpha = .55 * k; g.put(m, hx('#2a1418')); g.alpha = .75 * k; g.put(m & (rr < R * .58), hx('#1c0e14')); g.alpha = 1.
    if heat > .05: e = m & (rr > R - 1.8); g.alpha = min(1, heat); g.put(e, FIRE[2] if heat > .5 else FIRE[1]); g.alpha = 1.


# ------------------------------------------------------------------------------------------------ the parts
def charge(st, d, f):
    s = 1 - .45 * max(0, d.dy)                                          # facing S the head lies before her chest: keep it small there
    fb_charge(st, d, f, 1.0, 10, 3, 7, .20, 4, big, 9.0 * s)
    g, t = fb_head(d, 10); lay = cast_layer(st, d); w = f / NC
    big(lay, faceless(fff_sun(t[0], t[1] - .5, 4.0 * s, f, NC, 2.0, 3, 7, 5.0 * s), d.name))
    st.pool(t[0], FY + 2 + d.dy * 6, 30, WARM, .14 * (1 + .18 * math.sin(2 * math.pi * w * 2)))


def fff_clear(d, margin=6.0, ring=7.0):
    """the point on the way of the arrow, from the bow tip on, where the release can burst without touching her: outside her silhouette (an upright oval round her body) plus margin and the ring"""
    from F_bow import fb_clear, FRONT
    if d.name in FRONT: return fb_clear(d, ring)                         # facing the viewer: clear of her whole outline grown by 6 px
    t = tip(d); v, ax = fb_way(d); n = math.hypot(*v[:2]); ux, uy = v[0] / n, v[1] / n; cx, cy, rx, ry = FX, FY - 23, 10 + margin + ring, 24 + margin + ring
    for s in range(3, 80):
        x, y = t[0] + ux * s, t[1] + uy * s
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1: return x, y, ux, uy, ax
    return x, y, ux, uy, ax


def fff_release(st, d, f, reach=(12, 21, 24, 19, 12, 6, 0, 0), n=6, fan=.42, seed=11, ring=(4.5, 7.0, 9.0), glow=.50, hot=(2.0, 2.0, 1.85, 1.6, 1.35, 1.15, 1, 1), paint=fine, margin=6.0):
    """the string is let go: a bright cone of fire bursts forward from a point past the bow (clear of her silhouette by `margin` px), n tongues fanning along the way, one ring of flame round its root.
    The cone shrinks back into its root; nothing tears off, no loose flecks"""
    x, y, ux, uy, ax = fff_clear(d, margin, ring[1]); R = reach[f] if f < len(reach) else 0; lay = cast_layer(st, d); r = np.random.default_rng(seed)
    if R > 2:
        L = []
        for i in range(n):
            s_ = (i - (n - 1) / 2) / max(1, (n - 1) / 2); L.append((x, y, ax + s_ * fan + r.uniform(-.05, .05), R * (1.1 - .45 * s_ * s_) * r.uniform(.9, 1.05), max(2.6, R * (.30 - .08 * abs(s_))), (.4 if s_ > 0 else -.4), r.uniform(0, 6), hot[min(f, len(hot) - 1)], 0, .06))
        G = licks8(f, 12, L, seed, .18, .20, .9)
        if f < 3: G = np.maximum(G, fb_core(x + ux * 2, y + uy * 2, (3.2, 2.6, 1.6)[f], 2.0))
        paint(lay, faceless(G, d.name))
    if f < len(ring):                                                    # one ring of flame across the way, round the root of the cone
        R_ = ring[f]; F = Fly(d); P_ = [F.at(1.5 * f, R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 73)]
        for i in range(72):
            a0, b0 = P_[i], P_[i + 1]; lay.line([(x + a0[0], y + a0[1]), (x + b0[0], y + b0[1])], ((FIRE[8], FIRE[6]), (FIRE[7], FIRE[5]), (FIRE[6], FIRE[4]))[f][0 if a0[2] >= 0 else 1], 2 if f < 2 else 1)
    py = FY + d.dy * 14 if d.dy <= 0 else max(FY + d.dy * 14, y + 6); pr = 28 if d.dy <= 0 else min(28, max(10, (py - FY - 5) / K))      # facing the viewer the light moves forward with the burst and stays off her feet
    st.pool(x, py, pr, WARM, glow * (1, .9, .65, .4, .22, .1, 0, 0)[min(f, 7)])


def release(st, d, f): fff_release(st, d, f, (14, 24, 28, 22, 14, 7, 0, 0), 7, .56)


def flight(st, d, f, off=(0, 0)):
    """the fireball: two long sheets of flame and sparks (FF's kit, longer and wider) with a little sun on the point"""
    ff_flight(st, d, f, off, 34, 5, 7.6, 8, 21, 16, 0, .32, 2.6, 1.32, 18, .26, None, DEEP, 2, 1.15, .085, .07)
    F = Fly(d); h = F.at(8); A = F.at(-1); x, y = FX + off[0] + h[0], FY - FLY + off[1] + h[1]
    big(st.projectile, fff_sun(x, y, 4.6, f % N, N, 2.0, 3, 7, 4.5, math.atan2(A[1], A[0]), .45))


CROWN = ((-1.57, 5, 62, 13.0, -.05, 1), (-2.5, 14, 42, 10.0, -.42, 1), (-.65, 15, 46, 10.5, .40, 1), (-2.0, 19, 26, 7.5, -.66, 2), (-1.15, 13, 32, 8.0, .22, 2), (-.15, 21, 22, 7.0, .66, 2),
         (2.6, 18, 20, 7.0, -.60, 2), (1.25, 14, 16, 6.0, .20, 3), (.45, 19, 22, 7.0, .58, 2), (-2.85, 25, 16, 6.0, -.80, 3), (-.3, 26, 15, 5.5, .85, 3), (1.9, 20, 15, 6.0, -.35, 3))
FIRES = ((-24, -3, 16.0, 0), (21, -5, 14.0, 3), (-11, 9, 11.0, 5), (14, 8, 12.0, 2), (32, 3, 9.0, 4))


def impact(st, f):
    """a white blow and a burst of fire; a ring of flame races out over the ground and tears off it; a tall eruption round him; sparks thrown wide; torn smoke rises off the top; a burnt splat with five small fires stays"""
    fff_splat(st, (12, 20, 27, 31, 33, 34)[min(f, 5)], 1, (1, .95, .85, .7, .55, .42, .3, .2, .1, 0)[min(f, 9)], 7)
    if f < 6: big(st.impact, np.maximum(fb_burst(f, FX, FY - 14, (10, 16, 20, 20, 16, 11)[f], (2.0, 2.0, 1.9, 1.7, 1.4, 1.1)[f], 11, 5), fb_core(FX, FY - 14, (5, 4, 2.5, 0, 0, 0)[f] or .1, 2.0)))
    if 2 <= f <= 12:                                                     # the ring of flame on the ground
        q = (f - 2) / 10; R = 13 + 28 * (1 - (1 - q) ** 2); L = 13 * (1 - q) ** .7 + 3; b, fr = ringfire(f, FX, FY, R, L, 1.45, .45, .8, .4, 29, 6, .45, .65, 1.4, 1.0, .9 * clamp((q - .5) / .5))
        big(st.back, b); big(st.front, fr)
    die = (13, 19)
    back(st.back, fb_crown(f + 3, f, [(a, dd + 2, l * 1.15, w * 1.2, le * 1.2, dl) for a, dd, l, w, le, dl in CROWN], 1, 3.4, (die[0] - 1, die[1]), 1.45, 17, front=False, cool=.3))
    for fr_ in (False, True): big(st.front if fr_ else st.back, fb_crown(f, f, CROWN, 1, 3.0, die, 1.85, 9, front=fr_))
    if f >= 12: ff_fires(st, f - NI, NF, FIRES, .5 + .5 * clamp((f - 12) / 7))
    S = impact_smoke(f)
    if S.max() > .2: fff_smoke(st.dissipate, S)
    fb_spray(st, f, 34, 61, (4, 10), (3, 7), 18, (6, 12))
    st.pool(FX, FY, 64, WARM, (.50, .58, .58, .55, .50, .46, .42, .38, .34, .31, .28, .26, .24, .22, .21, .20, .19, .18, .18, .18, .18, .18)[f])
    st.pool(FX, FY - 2, 30, HOT_, (.42, .38, .32, .25, .19, .14, .10, .07, .05, .03, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)[f])


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF
    fff_splat(st, 34, 1 if not end else clamp(k * 1.6), 0, 7); ff_fires(st, T, NF, FIRES, (k ** .8 if end else 1), least=6.5)
    S = fire_smoke(T, NF if end else None)
    if S.max() > .2: fff_smoke(st.dissipate, S, a_edge=.26, a_body=.48)
    fb_rising(st, T, 8, 71, NF, NF if end else None, 24)
    if end and f >= 3: fb_wisps(st.dissipate, (f - 3) / 8.5, ((-24, -8, 0, 1.0), (21, -9, .1, .9), (-11, 3, .2, .6), (14, 2, .25, .7), (32, -2, .3, .5)))
    st.pool(FX, FY, 42, WARM, .20 * k * (1 + .12 * math.sin(2 * math.pi * T / NF * 2)))


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (charge if phase == 'charge' else release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(8); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); fb_wall(st, d, f, 21, 13, 31, 2.0, 26, big, .50, NW_)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    from F_bow import fb_front
    fb_front(st, d, phase, f, 8)
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'ring_of_fire'), (2, 'eruption'), (6, 'smoke'), (12, 'small_fires')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 40)


def timeline(anim, d):
    T = fb_timeline(d, NI, NF, NE_, 3200, 2750); T['moments'] = [250, 550, 750, 850, 1000, 1170, 1320, 1620, 2650]; return T
