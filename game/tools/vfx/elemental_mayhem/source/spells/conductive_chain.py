"""conductive_chain - reaction: lightning strikes a wet enemy and the current runs on through the water to other wet enemies (game: MayhemField.conduct -> burst 'L', radius 64, arcs to up to 3 other wet foes).
The current in water is lightning of another colour: a white core in electric cyan with a violet rim, violet side branches (the lightning of L, the water of WWW).
surge: on the wet enemy that was struck: a white knot bursts in its middle, forks run out over its wet skin, the water it carries is flung off as sparking drops, a ring of current runs over the wet ground round its feet, small arcs crawl over it.
bolt_00a .. bolt_15b: the pieces of the jump, made with L's bolt kit (arc.py): lay them with arc.walk from the middle of one enemy to the middle of the next.
hit: the same bite, smaller, on every enemy the current jumps to. Afterwards the enemies show shock_loop."""
from dirs import *
from arc import PARTS, END, heading, clips_for, walk
from L import bolt, LIFE, plasma, heart, crawl, claws, limbs, flood, TONES
from LLL import volt, fork, VOLT, MAGV, HAZE, WHT
from WWW import drop, AQ
from wet_loop import marks, attach, slime

ID, NAME, TIER = 'conductive_chain', 'Conductive Chain', 0
CUR = (VOLT[0], AQ[4], AQ[6], WHT)                                    # current in water: violet rim, cyan body, pale cyan, white core
SIDE = (VOLT[0], VOLT[1], VOLT[2], None)                              # its side branches: violet
SIDE4 = (VOLT[0], VOLT[1], VOLT[2], WHT)
FADE = ((VOLT[0], AQ[3], AQ[5], None), (VOLT[0], AQ[3], AQ[4], None), (VOLT[0], AQ[2], None, None))
CLIFE = tuple((w * .8, g, cut, wob, up, (VOLT[0], AQ[4], AQ[5], None) if k == 0 else CUR if k < 4 else FADE[k - 4], (VOLT[0], AQ[4], AQ[5], None) if k == 0 else SIDE if k < 4 else (None,) * 4, big * .8, lum * .8, tw, sh)
              for k, (w, g, cut, wob, up, cols, side, big, lum, tw, sh) in enumerate(LIFE))
NSU, NH = 10, 8
PH = {'surge': (NSU, 50, False), 'hit': (NH, 50, False), **{p: (len(CLIFE), 50, False) for p in PARTS}}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/conductive_chain', 'origin': 'target_feet', 'kind': 'reaction_chain', 'phases': PH}}
VIEW = {'reaction': ((200, 150), lambda dn: (60, 86))}
JUMP = 64                                                             # the game: wet foes within this reach get an arc, up to 3
MID = 11                                                              # the middle of the body, px above the feet
UV = (84, 42, 255)
HL = (.62, .58, .46, .34, .25, .17, .11, .06, .03, .01)


def ground_ring(st, f, R0, R1, seed, w=.9):
    """current runs over the wet ground round the feet in three crooked arcs"""
    if not 1 <= f <= 5: return
    k = (f - 1) / 4; R = R0 + (R1 - R0) * (1 - (1 - k) ** 1.6); r = np.random.default_rng(seed)
    for j in range(3):
        a0 = j * 2.094 + r.uniform(-.3, .3) + .4 * k; span = r.uniform(1.1, 1.6); q = np.random.default_rng(seed * 7 + j + f * 13)
        P = [(FX + (R + q.uniform(-1.2, 1.2)) * math.cos(a), FY + (R + q.uniform(-1.2, 1.2)) * math.sin(a) * K) for a in np.linspace(a0, a0 + span, 9)]
        volt(st.residue, [(P, 0)], w * (1.1 - .6 * k), CUR, cut=clamp((k - .45) * 1.6), hot=1 if k < .6 else .4, halo=(.2, .8, 1.3), end=.4)


def flung(st, f, n, seed, v0=5.0):
    """the water on the body is flung off as drops; each carries a spark for a moment"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.uniform(-2.9, -.25) if i % 3 else r.uniform(.3, 2.8); v = r.uniform(.6, 1.0) * v0; vz = r.uniform(2.5, 5); t = f + .6 - r.uniform(0, 1.2)
        if t <= 0: continue
        z = MID + vz * t - .9 * t * t
        if z < 0: continue
        d = 9 + v * t; x, y = FX + math.cos(a) * d, FY + math.sin(a) * d * K - z; vx, vy = math.cos(a) * v * .6, math.sin(a) * v * K * .6 - (vz - 1.8 * t) * .6
        drop(st.debris, x, y, 1.5, vx, vy)
        if t < 2.2: st.debris.px(x, y, WHT if t < 1.2 else AQ[6], 1)


def streaks(st, f, n, seed, big=1.0):
    """short sparks of current flung out of the body"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a, v, l = r.uniform(-2.95, -.2), r.uniform(5, 9) * big, r.uniform(3, 5.5)
        if not 0 <= f < l: continue
        p = lambda t: (FX + math.cos(a) * v * (1 - .84 ** t) / .16, FY - MID - 2 + math.sin(a) * v * (1 - .84 ** t) / .16 + .55 * t * t); st.debris.line([p(f + .2), p(f + 1.1)], (WHT, AQ[6], AQ[4])[min(2, int(3 * f / l))], 1 + (f < 2 and i % 2))


def zap(st, f, big, seed, nf):
    """the bite of the current in a wet body: knot, forks over the skin, crawling arcs, drops, ring on the ground, light"""
    x, y = FX, FY - MID; st.mark('chain_from', x, y)
    W_ = tuple(w * big for w in (1.7, 1.5, 1.0, .6, .4))
    if f < len(W_):
        T = limbs(claws(seed, x, y, f, 22 * big, .3, 6 if big > .9 else 5, .8)[::1 if f < 3 else 2], W_[f])
        plasma(st, T, 1, CUR if f < 3 else FADE[0], SIDE if f < 3 else (VOLT[0], VOLT[1], None, None), ((2.0, 1.2, .5, 0), (2.0, 1.3, .5, 0), (1.5, .9, .3, 0), (1.0, .4, -.2, 0), (.7, 0, -.3, 0))[f])
        if f < 3: heart(st, x, y, (3.8, 3.0, 1.8)[f] * big, f, seed + 40, TONES, CUR if f < 2 else FADE[0], (2.8, 1.9, .9, 0) if f < 2 else (1.8, 1.1, .4, 0))
    if f >= 2:
        C = [(j, f - 2 - j * .8 + .3, 5.0, np.random.default_rng(seed * 9 + j)) for j in range(3 if big > .9 else 2) if 0 <= f - 2 - j * .8 + .3 < 5.0]
        crawl(st.front, f, seed, C, (12.5, 11, MID), 1.2 * big, 1.0, (CUR, CUR))
    ground_ring(st, f, 8, 22 * big, seed + 5, .9 * big); flung(st, f, (9 if big > .9 else 5), seed + 11, 5 * big); streaks(st, f, 8 if big > .9 else 5, seed + 21, big)
    flood(st, FX, FY, 34 * big * (.9, 1, .98, .92, .84, .74, .62, .5, .4, .3)[min(f, 9)], HL[min(f, 9)] * (.8 if big > .9 else .55), seed + f // 2)


def draw(anim, d, phase, f):
    q = heading(phase)
    if q: return bolt(*q, f, life=CLIFE)
    st = Stage(); marks(st)
    if phase == 'surge': zap(st, f, 1.0, 7, NSU)
    else: zap(st, f, .72, 12, NH)
    return st


TONE_NOTE = 'the four tones of the current lie on four layers (trail, projectile, front, impact). Draw the same layer of ALL pieces of a jump before the next layer: then no joint can be seen'


def meta(anim, d, phase):
    q = heading(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'feeler'), (1, 'strike')], 'note': 'one piece of a jump (arc.py): lay the pieces with arc.walk(from, to, side=0) from the chain_from point of one enemy to the target_center of the next wet enemy, shapes a and b in turn. ' + TONE_NOTE}
    if phase == 'surge': return attach({'events': [(0, 'impact'), (0, 'damage_pulse'), (1, 'start_jumps', {'radius_px': JUMP, 'max_targets': 3, 'from_anchor': 'chain_from', 'jump_delay_ms': 100})], 'next': None, 'ground_footprint': {'shape': 'ellipse', 'radius_px': 22},
                                       'chain_from': [0, -MID], 'note': 'on the wet enemy that was struck. The game hurts wet foes within 64 px: from frame 1 lay a jump of bolt pieces to each (one after the other, 100 ms apart) and play hit on each one frame after its pieces; afterwards shock_loop on every enemy that was hit. ' + TONE_NOTE})
    return attach({'events': [(0, 'impact'), (0, 'damage_pulse')], 'next': None, 'ground_footprint': {'shape': 'ellipse', 'radius_px': 16}, 'chain_from': [0, -MID], 'note': 'on every enemy the current jumps to; the next jump starts from its chain_from point. Then shock_loop. ' + TONE_NOTE})


FOES = ((0, 0), (56, -16), (30, 40))                                  # preview: the struck enemy and two wet ones in reach


def timeline(anim, d):
    a = 100; C = [{'part': 'surge', 'at': a}]; src = (0, -MID); t = a + 50; S = slime(0, 1500, FOES[0])
    for i, p in enumerate(FOES[1:]):
        b = (p[0], p[1] - MID); C += clips_for(src, b, at=t, side=0); C.append({'part': 'hit', 'at': t + 50, 'pos': p}); S += slime(0, 1500, p)
        h, x, y = walk(*src, *b)[-1]; src = (x + END[h][0], y + END[h][1]); t += 100
    return {'len': 1300, 'hero': None, 'sprites': S, 'moments': [a, a + 50, a + 100, a + 150, a + 200, a + 250, a + 350, a + 500, a + 700], 'clips': C}
