"""rapid_freeze - reaction: water + ice. A wet enemy is chilled and freezes at once (game: ElementStatus.chill on a wet foe -> _freeze).
The water on it jumps: a crown of thin jets with drops on their tips shoots up round the feet, frost runs out over the wet ground. In one beat the jets freeze where they stand, from the root to the tip, into lilac rime spikes (the colour of IW's fresh rime), a cold snap of light. Then the spikes lock together into the glassy shell (crystal_shatter's, the same as freeze_loop), ice dust glitters down, the frost on the ground sublimes. Its last frames are freeze_loop's, so the loop follows without a jump."""
from dirs import *
from sim import crystal3
from crystal_shatter import shell, paint, glint, chip, ICE, MIST, NAVY, FROST, CX as SX, CY as SY
from WWW import drop, isl, edge, shift, outline, AQ, RIM
import freeze_loop as FZ
from wet_loop import marks, attach, slime, VIEW_R

ID, NAME, TIER = 'rapid_freeze', 'Rapid Freeze', 0
MS = [40, 40, 50, 50, 50, 50, 60, 60, 60, 70, 70, 80]
PH = {'freeze': (12, MS, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/rapid_freeze', 'origin': 'target_feet', 'kind': 'reaction_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_R}
P_ = lambda *c: [hx(x) for x in c]
RIME = P_('#5a74cc', '#98a8ea', '#c9cbf8', '#e9e6fd', '#ffffff')         # water that has just turned to rime (IW)
#        angle round the feet (-pi/2 = far side), ground radius, height, half width, lean
JETS = ((-2.58, 16, 14, 2.0, -.44), (-2.16, 15, 22, 2.4, -.20), (-1.80, 17, 8, 1.5, -.04), (.34, 17, 12, 1.9, .42), (.82, 15, 6, 1.5, .64))      # two uneven clusters: three behind on the left (tall, middle, short), two in front on the right; open on the far right and the near left
RISE = (.30, .62, .86, 1.0, 1.0)                                       # how far the jets have shot up, frames 0-4
FROZE = (0, 0, .15, .55, 1.0)                                          # how much of each jet is ice, from the root


def jet(lay, x, y, h, w, lean, rise, froze, i):
    """one jet of water thrown up off the wet enemy: thin, wobbly, light, with a torn tip and a drop leaving it. Below the freezing line it is already rime"""
    hh = h * rise
    if hh < 2: return
    n = 9; T = np.linspace(0, 1, n); P = [(x + math.sin(lean) * hh * t + .9 * math.sin(t * 6 + i * 1.7) * t, y - math.cos(lean) * hh * t) for t in T]; ws = [w * (1 - .70 * t) + .25 for t in T]
    L = [(p[0] - q, p[1]) for p, q in zip(P, ws)] + [(p[0] + q, p[1]) for p, q in zip(P[::-1], ws[::-1])]
    tmp = Stage().front; tmp.poly(L, AQ[5]); m = tmp.on(); fz = m & (_gy > y - hh * froze - .5); wt = m & ~fz; mx = np.array([p[0] for p in P]).mean()
    lay.put(cv2.dilate(wt.astype(np.uint8), CR3).astype(bool) & ~m, AQ[2]); lay.put(cv2.dilate(fz.astype(np.uint8), CR3).astype(bool) & ~m, NAVY)
    lay.put(wt, AQ[5]); lay.put(wt & (_gx < mx - .3), AQ[6]); lay.put(edge(wt, 1, 0), AQ[3])
    lay.put(fz, RIME[2]); lay.put(fz & edge(m, -1, 0), RIME[4]); lay.put(fz & edge(m, 1, 0), RIME[0])
    if froze < .99: lay.put(fz & ~shift(fz, 0, -1), RIME[4])           # the freezing line itself: white
    tx, ty = P[-1]
    if froze < .6:                                                      # the torn tip: a drop leaves it, two droplets beside it
        drop(lay, tx + math.sin(lean) * 2, ty - 3 - 1.5 * rise, 1.6 + .3 * (i % 2), math.sin(lean) * 3, -4)
        for k in (-1, 1): lay.px(tx + k * (1.6 + i % 2), ty - 1 - (i + k) % 2, AQ[6])


CR3 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def spike(lay, x, y, h, w, lean, k, i):
    """the same jet as a rime spike; k = 1 standing, falls to 0 as it melts into the shell"""
    if k <= .05: return
    crystal3(lay, x, y, h, w * 1.5, lean, .4 * i, .6, 7 + i, cols=RIME, outline=NAVY, glass=.2, edge=(255, 255, 255), grow=k)


def frost(st, g, fade=0.):
    """frost that runs out over the wet ground: feathers in the ice (crystal_shatter's frost, smaller)"""
    if g <= 0: return
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X); e = 0
    for n_, s, w in ((7, .4, .15), (11, 1.9, .10), (17, .8, .07)): e = e + w * (1 - 2 * np.abs(((a + s) * n_ / (2 * math.pi)) % 1 - .5) * 2)
    P = 1 - r / (25 * (1 + e)) + .10 * wavp(3, X / 9, Y / 9, 32, 32); m = (P > 1.02 - g) & (P < 1.02 - g + 1.0 - fade * 1.1); m = isl(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), 16)
    if not m.any(): return
    d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); arm = np.abs(((a + .4) * 7 / (2 * math.pi)) % 1 - .5) * 2 * math.pi / 7 * r; lay = st.residue
    flat_ = np.clip(.30 + .08 * np.minimum(d, 5) + .14 * wavp(5, X / 13, Y / 9, 32, 32), .02, .98); q = np.clip((flat_ * len(FROST)).astype(int), 0, len(FROST) - 1)
    for j, c in enumerate(FROST): lay.put(m & (q == j), c)
    lay.put(m & (arm < .8) & (r > 4) & (d > 1.5), FROST[3]); lay.put(isl(edge(m, 0, 1), 2), hx('#3f78bd')); lay.put(isl(edge(m, 0, -1), 2), FROST[3])


def wetground(st, k):
    """the water that ran off the enemy, dark on the ground, before it freezes"""
    if k <= 0: return
    m = np.hypot((_gx - FX) / (22 * k), (_gy - FY - 1) / (22 * K * k)) < 1 + .07 * wavp(8, _gx / 6, _gy / 4, 32, 32); st.ground.alpha = .30; st.ground.put(m, hx('#16204a')); st.ground.alpha = 1.


def form(st, k, glow):
    """the shell sets from the outside in: the low side crystals first, the tall middle grows up last; a white front runs along the edge of what has set. glow 0..1 = its fresh outline is still white"""
    a, m, n, P = shell(); X = np.abs(_gx - FX); top = FY + 6 - 56 * k ** .8; side = 22 - 30 * k
    on = m & ((_gy > top + 1.5 * np.sin(_gx * .8)) | (X > side)); paint(st.front, a, on, alpha=.66); rest = m & ~on
    if glow > .5: outline(st.front, st.front.on(), ICE[5])
    elif glow > 0: outline(st.front, st.front.on(), ICE[2])
    outline(st.front, st.front.on(), NAVY)
    if rest.any(): g = cv2.dilate(rest.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & on; st.front.put(g, ICE[5]); st.front.put(cv2.dilate(g.astype(np.uint8), CR3).astype(bool) & on & ~g, ICE[4])
    return on


def dust(st, t, n=22):
    """ice dust: splinters fly off, glitter hangs and sinks"""
    r = np.random.default_rng(91)
    for i in range(n):
        e = r.uniform(-3.0, -.15); v = r.uniform(3, 7); q = v * (1 - .78 ** t) / .25; x = FX + math.cos(e) * (16 + q); y = FY - 10 + math.sin(e) * (q * .8 + 6) + .12 * t * t; life = r.uniform(5, 9); ph = r.uniform(0, 6.28)
        if t < life and y < FY + 3:
            if i % 3: chip(st.debris, x, y, r.uniform(1.0, 1.6) * (1 - .5 * t / life), ph + t)
            else: glint(st.debris, x, y, abs(math.sin(ph + t * .9)) * (1 - .5 * t / life))


def freeze(st, f):
    t = sum(MS[:f]) / 50                                                # time in steps of 50 ms
    if f >= 10: FZ.loop(st, FZ.N - (12 - f)); dust(st, t - 4.6, 10); return       # the last two pictures are freeze_loop's: the loop follows on
    wetground(st, (.75, .9, 1.0, 1.0, .9, .6, .3, 0, 0, 0)[f]); frost(st, (0, .22, .42, .62, .78, .86, .90, .92, .92, .92)[f], (0, 0, 0, 0, 0, 0, .15, .40, .62, .82)[f])
    FZ.ground(st, (.5, .6, .7, .8, .9, 1, 1, 1, 1, 1)[f])
    items = []
    for i, (an, R, h, w, lean) in enumerate(JETS):
        x, y = FX + math.cos(an) * R, FY + math.sin(an) * R * K; lay = st.back if math.sin(an) < 0 else st.front; lean = lean + math.cos(an) * .15
        if f < 5: items.append((y, lambda lay=lay, x=x, y=y, h=h, w=w, lean=lean, i=i: jet(lay, x, y, h, w, lean, RISE[f], FROZE[f], i) if FROZE[f] < 1 else spike(lay, x, y + 1, h * 1.05, w, lean, 1, i)))
        else: items.append((y, lambda lay=lay, x=x, y=y, h=h, w=w, lean=lean, i=i: spike(lay, x, y + 1, h * 1.05, w, lean, (.8, .4, 0, 0, 0)[f - 5], i)))
    depth(items)
    if f >= 5: on = form(st, (.30, .55, .80, 1.0, 1.05)[f - 5], (1, 1, .6, .3, 0)[f - 5]); st.back.cut(on) if f >= 7 else None
    if f >= 3:
        if f in (3, 4) or f >= 7: FZ.creep(st, 4 + f, None, (.5, .8, 1, 1, 1, 1, 1)[min(6, f - 3)])
    if f == 0:                                                          # the cold snap: a small hard star of cold light on the body
        for k in range(4): e = k * math.pi / 2 + .4; l = (6, 3.5)[k % 2]; st.flash.poly([(SX + math.cos(e + 1.57) * 1.2, SY + 8 + math.sin(e + 1.57) * 1.2), (SX + math.cos(e) * l, SY + 8 + math.sin(e) * l), (SX - math.cos(e + 1.57) * 1.2, SY + 8 - math.sin(e + 1.57) * 1.2)], ICE[5])
    if f == 4:                                                          # it freezes: a ring of white light on the ground
        m = np.hypot((_gx - FX) / 24, (_gy - FY) / (24 * K)); st.flash.alpha = .8; st.flash.put((m < 1) & (m > .78) & (wavp(2, _gx / 3, _gy / 2, 32, 32) > -.6), ICE[4]); st.flash.alpha = 1.
    if f >= 4: dust(st, t - 4.6)
    st.pool(FX, FY, (20, 24, 28, 32, 40, 36, 32, 28, 26, 24)[f], (40, 120, 255), (.14, .18, .22, .28, .46, .32, .22, .16, .12, .10)[f])


def draw(anim, d, phase, f):
    st = Stage(); marks(st, impact_center=(SX, SY)); freeze(st, f); return st


def meta(anim, d, phase):
    return attach({'events': [(0, 'chill'), (4, 'frozen', {'shake': 'light'}), (9, 'shell_set')], 'next': None, 'start_together_with_next': [], 'continue_with': 'freeze_loop loop (its frames 10 and 11 are freeze_loop loop frames 14 and 15)',
                   'ground_footprint': {'shape': 'ellipse', 'radius_px': 25}, 'note': 'layer back holds the jets on the far side (behind the enemy), front the near jets and the shell (see-through, the enemy shines through)'})


def timeline(anim, d):
    a = 200
    return {'len': a + sum(MS), 'hero': None, 'sprites': slime(0, a + sum(MS)), 'moments': [a + 20, a + 60, a + 110, a + 160, a + 210, a + 260, a + 330, a + 450, a + 640], 'clips': [{'part': 'freeze', 'at': a}]}
