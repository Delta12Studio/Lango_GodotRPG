"""LL - Chain Lightning. Tier 2: the bolt that will not stop. A crackling ball of plasma grows in her hand, a feeler finds the first enemy, the white bolt bites and throws itself from body to body, up to four. Every bolt it leaves behind keeps burning and lashing about; when the last enemy is struck the WHOLE chain flares white at once, then it tears open and its glowing air curls away.
Same brush and same joints as L (read the top of L.py), but thicker, with long magenta side needles that jump to a new place in every picture.
A piece of the bolt: 0 feeler, 1-2 strike, 3-5 it burns on (the game repeats these three until the last enemy is struck), 6 the flare, 7-11 it tears and dies."""
from dirs import *
from arc import PARTS, END, heading, clips_for
from LLL import VOLT, MAGV, HAZE, WHT
import L as A
from L import bolt, hit, shock, miss, heart, limbs, coil, pull, clear, plasma, foes, chain, free, slimes, fork, ZB, TONES, TONE_NOTE, SIDE_NOTE, BODY

ID, NAME, TIER = 'LL', 'Chain Lightning', 2
REACH, JUMP, JUMPS = 130, 64, 3                                        # px, from the game's code
HAZY = (VOLT[0], VOLT[1], HAZE[4], None); DUSK = (VOLT[0], VOLT[1], HAZE[3], None); NO = (None,) * 4

#        the rows are explained in L.py
LIFE = ((1.4, (1.7, .9, .1, 0), 0, .5, 0, (MAGV[0], MAGV[1], MAGV[2], None), (MAGV[0], MAGV[1], MAGV[2], None), 0, 0, .55, (0, 0)),
        (4.6, (3.1, 2.1, 1.0, 0), 0, .7, 0, VOLT, MAGV, .75, .24, 1.0, (0, 0)),
        (3.9, (3.1, 2.1, .9, 0), 0, 1.2, 0, VOLT, MAGV, .95, .20, 1.0, (0, 0)),
        (2.6, (2.6, 1.7, .7, 0), 0, 1.8, 0, VOLT, MAGV, .80, .12, .9, (0, 0)),
        (3.0, (2.7, 1.8, .8, 0), 0, 1.8, 0, VOLT, MAGV, .85, .14, .9, (0, 0)),
        (2.5, (2.6, 1.7, .7, 0), 0, 1.8, 0, VOLT, MAGV, .80, .12, .9, (0, 0)),
        (5.4, (3.3, 2.3, 1.1, 0), 0, .9, 0, VOLT, MAGV, .90, .30, 1.15, (0, 0)),
        (3.0, (2.8, 1.9, .9, 0), 1, 1.2, .4, VOLT, MAGV, .80, .18, .8, (0, 0)),
        (1.7, (2.1, 1.3, .4, 0), 1, 1.0, 1.0, HAZY, NO, .5, .09, 0, (0, -1)),
        (1.5, (1.7, .9, .1, 0), 2, .8, 2.2, HAZY, NO, 0, 0, 0, (0, -2)),
        (1.5, (1.0, .3, -.3, 0), 3, .6, 4.2, DUSK, NO, 0, 0, 0, (1, -3)),
        (1.2, (.7, 0, 0, 0), 4, .4, 6.4, (VOLT[0], VOLT[1], None, None), NO, 0, 0, 0, (1, -5)))
HOLD = (3, 4, 5); FLARE = 6                                            # these frames repeat; here the whole chain goes on when the last enemy is struck
TWIG = (22, 11, 0, 26, 15, 0, 19); MORE = (0, 13, 0, 0, 17); LUMP = (1, 0, .8, 0, 1.1, 0, .7)


def piece_(h, v, k): return bolt(h, v, k, LIFE, 1.12, TWIG, LUMP, 5, 15, (0, 2, 3, 5), MORE, HOLD)


# ================================================================================================ AT HER HAND
def hand(d, phase, f):
    """cast: the ball grows (0-2), the feeler goes out (3), strike (4, 5). hold: the current runs on through her hand, as long as the chain jumps. end: the flare, then the ball dies"""
    f = f % NL if phase == 'hold' else f; st = Stage(); n0 = 2 + f if phase != 'cast' else f; x, y = d.hand_at(n0); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = st.cast_back if d.away else st.cast; air = clear(d)
    if phase == 'cast': R, arcs, k, sp = (2.2, 3.8, 5.0, 5.0, 6.2, 5.6)[f], (2, 3, 3, 3, 3, 3)[f], (.18, .30, .38, .40, .62, .50)[f], f - 4; pull(lay, d, f, 23, 9, (18, 31), (-1.2, 1.7))
    elif phase == 'hold': R, arcs, k, sp = (4.2, 4.8, 4.0, 4.6, 4.1, 4.7)[f], 3, (.30, .34, .28, .33, .29, .34)[f], None
    else: R, arcs, k, sp = (6.6, 5.0, 3.6, 2.4, 1.4)[f], (3, 3, 2, 1, 0)[f], (.62, .46, .28, .16, .07)[f], f
    R *= .80 if d.dy > .9 else .9                                          # where she looks at us the ball stays smaller: head and chest stay free
    o = max(0, R - 2.4) * .95; x += round(math.cos(air) * o); y += round(math.sin(air) * o * .6)      # a big ball floats in front of the palm, so that her arm stays visible and nothing burns next to her face
    q = f if phase == 'cast' else 6 + f if phase == 'hold' else 12 + f
    if arcs: coil(st.cast_back, x, y, R + 5.0, f % 6 if phase == 'hold' else q, 29, arcs, 1.2 if phase == 'end' and f > 1 else 1.5, away=d)
    if sp is not None and 0 <= sp < 3:
        r = np.random.default_rng(31 + (phase == 'end')); T = []
        for i, (b, l) in enumerate(((.5, 24), (.2, 17), (.85, 20), (1.0, 11), (0, 12))): b = free(d, b + r.uniform(-.05, .05)); l = l * (1, 1.1, .8)[sp]; T += fork(217 + i, (x, y), (x + math.cos(b) * l, y + math.sin(b) * l), sp, 3 if l > 15 else 2, .14, 1 if i < 2 else 0, .42, .6, .12, 0 if i == 0 else 1, 0)
        plasma(st, limbs(T, (3.0, 2.6, 1.4)[sp]), 1, VOLT, MAGV, (2.3, 1.5, .7, 0))
    early = phase == 'cast' and f < 3; die = phase == 'end' and f > 2; heart(st, x, y, R, q if phase != 'hold' else f, 37, (('cast_back',) * 4 if d.away else ('cast',) * 4) if early else TONES, HAZY if die else VOLT, (3.2, 2.1, 1.0, 0) if not die else (1.6, .7, -.2, 0))
    st.pool(x, y, 34 * k ** .35, (74, 40, 255), k, .9); return st


# ================================================================================================ AT THE ENEMIES: 1 the first one, 2 and 3 the jumps (weaker light, so that the chain does not flicker), final = the last one struck
#        seed, how far the forks of the burst reach, where the first one points, how many, seed and reach of the roots in the ground, how many
HITS = ((7, 33, -1.9, 7, 31, 42, 6), (12, 29, -1.7, 6, 8, 36, 5), (11, 29, -1.3, 7, 12, 36, 5), (6, 42, -.95, 8, 44, 54, 7))
WHO = {'1': 0, '2': 1, '3': 2, 'final': 3}
LOOK = (dict(w=(2.9, 2.7, 1.7, 1.0, .6), R=(7.0, 6.0, 3.4), r=74, ns=9, rw=1.2, big=.2), dict(w=(2.5, 2.4, 1.5, .9, .5), R=(5.8, 5.0, 2.8), r=54, ns=6, light=.62), dict(w=(2.5, 2.4, 1.5, .9, .5), R=(5.8, 5.0, 2.8), r=54, ns=6, light=.62),
        dict(w=(3.4, 3.2, 2.2, 1.2, .8), R=(8.6, 7.6, 4.6), r=92, ns=14, rw=1.5, big=.35))

#       the rows are explained in L.py
G1, G2 = (3.0, 2.0, .9, 0), (2.5, 1.6, .6, 0)
RUN = ((0, .62, 3.9, G1, 1, 5.8, .56, 0), (0, 1, 3.6, G1, 1, 5.0, .52, 0), (0, 1, 2.3, G2, 1, 3.2, .36, 0), (0, 1, 2.7, G2, 1, 3.6, .38, 0), (0, 1, 2.2, G2, 1, 3.2, .34, 0), (0, 1, 4.1, G1, 1, 5.6, .54, 0), (.14, 1, 2.5, G2, 1, 0, .42, 0), (.40, 1, 1.6, (1.7, .9, .1, 0), 0, 0, .30, 0),
       (.68, 1, 1.1, (1.2, .4, -.2, 0), 0, 0, .21, .12), (1, 1, 0, None, 0, 0, .15, .3), (1, 1, 0, None, 0, 0, .10, .48), (1, 1, 0, None, 0, 0, .07, .66), (1, 1, 0, None, 0, 0, .04, .84))
SIDE = ((.10, -1, .85, .42), (.28, 1, 1.0, .46), (.48, -1, .75, .36), (.64, 1, .70, .26), (.80, -1, .5, .18))

# ================================================================================================ ALL PARTS
NC, NL, NE, NH, NS, NX = 6, 6, 5, 8, 8, 6
PH = {'cast': (NC, 50, False), 'cast_hold': (NL, 50, True), 'cast_end': (NE, 50, False), **{p: (len(LIFE), 50, False, 'any') for p in PARTS}, 'miss': (len(RUN), 50, False)}
for _i in WHO: PH.update({f'hit_{_i}': (NH, 50, False, 'any'), f'shock_{_i}': (NS, 50, True, 'any'), f'shock_{_i}_end': (NX, 50, False, 'any')})
VIEW = {'forward': ((330, 330), lambda dn: (round(165 - DIRS[dn][0] * 112), round(180 - DIRS[dn][1] * (108 if DIRS[dn][1] < 0 else 104))))}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'arc', 'body': 'cast_hold'}}


def draw(anim, d, phase, f):
    if anim == 'area':
        if phase == 'cast': return area_cast(d, f)
        if phase == 'ring': return area_ring(f)
        q = heading(phase)
        if q: return bolt(*q, f, area_LIFE, 1.12, TWIG, LUMP, 5, 15, (0, 2, 3, 5), MORE, HOLD)
        i = WHO[phase.split('_')[1]]; return area_hit(i, f) if phase.startswith('hit') else shock(i, phase, f, area_HITS, n=3, w=1.0)
    q = heading(phase)
    if q: return piece_(*q, f)
    if phase.startswith('cast'): return hand(d, {'cast': 'cast', 'cast_hold': 'hold', 'cast_end': 'end'}[phase], f)
    if phase == 'miss': return miss(d, f, RUN, 58, 66, 61, SIDE, 11)
    i = WHO[phase.split('_')[1]]; return hit(i, f, HITS, **LOOK[i]) if phase.startswith('hit') else shock(i, phase, f, HITS, n=4, w=1.5)


# the preview: four enemies. (distance from her feet, sideways), then the jumps in screen px
FOES = {'E': ((98, 0), (44, 34), (54, -14), (-10, -46)), 'N': ((102, 0), (46, -20), (14, -44), (-54, 8)), 'S': ((98, 0), (-46, 20), (32, 42), (56, -14)), 'NE': ((100, 0), (52, 10), (20, -46), (-56, -12)), 'SE': ((98, 0), (52, -12), (10, 46), (-56, 14))}
for _a, _b in (('W', 'E'), ('NW', 'NE'), ('SW', 'SE')): FOES[_a] = (FOES[_b][0], *[(-x, y) for x, y in FOES[_b][1:]])
GO, HOP = 150, 150                                                     # ms: the feeler leaves the hand; from one enemy to the next


def way(a, b, side, t0, flare):
    """one bolt of the chain the way the game plays it: 0-5 once, then 3-5 again and again until the last enemy is struck, then on from the flare"""
    C = []
    for c in clips_for(a, b, side=side):
        if flare is None: C.append({**c, 'at': t0}); continue                                        # the last bolt of the chain strikes itself, so it skips the fires that wait: 0-2, then 7
        t = t0; s = 0
        while t < flare: n = min(flare - t, (6 - s) * 50); C.append({**c, 'at': t, 'skip': s * 50, 'until': t + n}); t += n; s = HOLD[0]
        C.append({**c, 'at': flare, 'skip': FLARE * 50})
    return C


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    P = foes(d, FOES); h = (d.hand[0] - FX, d.hand[1] - FY); T = [GO + 50 + HOP * i for i in range(len(P))]; last = T[-1]; C = [{'part': 'cast', 'at': 0, 'until': 300}, {'part': 'cast_hold', 'at': 300, 'until': last}, {'part': 'cast_end', 'at': last}]
    for i, ((a, b, g), t) in enumerate(zip(chain(h, P), T)):
        if i < len(P) - 1: C += way(a, b, g, t - 50, last)
        else:
            for c in clips_for(a, b, side=g): C += [{**c, 'at': t - 50, 'until': t + 100}, {**c, 'at': t + 100, 'skip': (FLARE + 1) * 50}]
    for i, (p, t) in enumerate(zip(P, T)): k = 'final' if i == len(P) - 1 else str(i + 1); a = t + NH * 50; b = max(a, last + 200) + NS * 50; C += [{'part': f'hit_{k}', 'at': t, 'pos': p, 'any': True}, {'part': f'shock_{k}', 'at': a, 'until': b, 'pos': p, 'any': True}, {'part': f'shock_{k}_end', 'at': b, 'pos': p, 'any': True}]
    return {'len': 2200, 'moments': [100, 150, 200, 350, 500, 600, 650, 750, 1000], 'hero': [(0, 'cast_forward'), (250, 'cast_hold'), (1000, 'idle')], 'sprites': slimes(P, T, 17), 'clips': C}


def meta(anim, d, phase):
    """what the metadata says beyond what the exporter measures itself"""
    if anim == 'area': return area_meta(d, phase)
    q = heading(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'feeler'), (1, 'strike'), (FLARE, 'flare')], 'hold_from': HOLD[0], 'hold_to': HOLD[-1], 'continue_at': FLARE,
                  'note': 'play 0-5 once, then repeat 3-5 until the last enemy of the chain is struck, then go on at 6: the whole chain flares at once. The bolt to the last enemy plays 0-2 and then goes on at 7. With only one enemy, or with nobody in reach, the pieces simply play through from 0 to 11. ' + TONE_NOTE}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': 'cast_hold', 'events': [(3, 'release', {'starts_part': 'bolt pieces from the anchor emission to the first enemy, or to the end of the reach if nobody is there'}), (4, 'strike')], 'max_range_px': REACH, 'max_jump_px': JUMP, 'jumps': JUMPS, 'jump_delay_ms': HOP, 'first_bolt_side': 'away_from_body', 'note': SIDE_NOTE + 'every jump starts where the last piece of the bolt before it ends, not at the middle of the enemy. ' + TONE_NOTE}
    if phase == 'cast_hold': return {'origin': 'caster_feet', 'next': 'cast_end', 'events': [], 'note': 'repeat as long as the first bolt of the chain burns, that is until its pieces go on at frame 6'}
    if phase == 'cast_end': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'flare')], 'note': 'start it in the same moment in which the pieces of the first bolt go on at frame 6 (the flare)'}
    if phase == 'miss': return {'origin': 'impact_center', 'next': None, 'events': [(0, 'ground_contact'), (len(RUN) - 1, 'ground_clear')], 'note': 'nobody in reach: lay the bolt (with the same side rule as in cast) from the hand to the end of the reach (or to a wall), put this part exactly on the end of its last piece and start it one frame (50 ms) after the pieces, which then simply play through'}
    i = phase.split('_')[1]; end = phase.endswith('_end'); h = HITS[WHO[i]]
    if phase.startswith('hit'): return {'origin': 'impact_center', 'next': f'shock_{i}', 'events': [(0, 'first_contact'), (0, 'impact'), (0, 'damage_pulse')], 'ground_footprint': {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': h[5], 'radius_y_px': round(h[5] * K)}, 'collision': None, 'aim_at': 'body_center',
                                        'used_for': {'1': 'the first enemy, if the chain jumps on', '2': 'the second enemy, if the chain jumps on', '3': 'the third enemy, if the chain jumps on', 'final': 'the LAST enemy of the chain, also when there is only one'}[i], 'note': 'start it one frame (50 ms) after the pieces of the bolt that ends here. ' + TONE_NOTE}
    return {'origin': 'impact_center', 'next': None if end else f'shock_{i}_end', 'events': [(NX - 1, 'ground_clear')] if end else [], 'made_for_body_px': [BODY[0] * 2, BODY[1] * 2]}


# ================================================================================================ AREA: TWO RINGS OF CURRENT, AND THE CHAIN RUNS ROUND HER
# The game (cast_area, mayhem_wave.gd): two pulses centred on her, 190 ms apart, radius 33 then 66. Her pose cast_area: the arm goes up (0-3) and comes down on frame 4 (222 ms).
# Story (as in the original): a ball of plasma grows in the hand she raises; when the arm comes down the bolt leaves her palm for the nearest enemy and throws itself on round her from body to body,
# while a crooked ring of current bursts out of the ground round her (33), and 190 ms later a second, wider one (66); they tear into threads and leave burnt cracks.
from LLL import ringbolt as area_ringbolt, volt as area_volt, Roots as area_Roots, P_
from arc import walk as area_walk, away as area_away
area_R, area_NRG = 66, 20
area_PH = {'cast': (9, A.area_THRUST + [50] * 5, False), 'ring': (area_NRG, 50, False, 'any')}
area_COLS = P_('#4a1fb4', '#8b3df2', '#c03cf0', '#ffffff')             # the area bolt: ultraviolet edge, violet, magenta, a white core of 1 px: the enemies inside the ring stay readable
#        the forward LIFE with the white core thinned to 1 px, the body narrower, violet - magenta instead of lilac, no violet lumps, half the light on the ground: an enemy the bolt ends in stays readable
area_LIFE = tuple((max(.45, min(1.0, w * .28)) if w else w, tuple(round(x * .6, 2) for x in g), cut, wob, up, area_COLS if cols is VOLT else cols, side, 0, lum * .5, tw, sh) for w, g, cut, wob, up, cols, side, big, lum, tw, sh in LIFE)
area_PH.update({p: (len(LIFE), 50, False, 'any') for p in PARTS})
area_PH.update({f'{p}_{j}{e}': (n, 50, lp, 'any') for j in WHO for p, e, n, lp in (('hit', '', NH, False), ('shock', '', NS, True), ('shock', '_end', NX, False))})
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'arc_ring', 'body': 'cast_hold'}
VIEW['area'] = ((320, 250), lambda dn: (160, 142))
#        the hits of the forward version, smaller: the enemies stand only 45 - 60 px from her, so the light and the burnt tracks stay short and her feet clear
area_HITS = ((7, 26, -1.9, 7, 31, 20, 5), (12, 24, -1.7, 6, 8, 18, 5), (11, 24, -1.3, 7, 12, 18, 5), (6, 30, -.95, 8, 44, 24, 6))
area_LOOK = (dict(w=(1.3, 1.2, .9, .6, .4), R=(2.6, 2.2, 1.4), r=30, ns=7, light=.24), dict(w=(1.2, 1.1, .8, .5, .4), R=(2.2, 1.9, 1.2), r=24, ns=5, light=.19), dict(w=(1.2, 1.1, .8, .5, .4), R=(2.2, 1.9, 1.2), r=24, ns=5, light=.19),
             dict(w=(1.5, 1.4, 1.0, .7, .5), R=(3.0, 2.6, 1.6), r=34, ns=10, light=.27, big=.2))      # thin white cores: the enemy's outline stays readable
area_HOP = 100                                                         # ms from one enemy to the next


def area_hit(i, f):
    """the bite at an enemy inside the ring, drawn ROUND the body, never over it: crooked forks spring from its outline and fly outwards, thin and violet with a white core of 1 px; the burnt roots run off under it; a dim light on the ground"""
    st = Stage(); h = area_HITS[i]; s, l, a0, n, rs, RR, rn = h; lk = area_LOOK[i]; x, y = FX, FY - ZB; st.mark('impact_center', FX, FY); st.mark('body_center', x, y)
    A.burnt(st, h, min(1, .5 + .22 * f), clamp(1 - (f - 2) / 4.5)); A.root(rs, RR, rn).crawl(st.ground, f, .46, 1.3, hold=2)
    if f < 4:
        T = []
        for P, q in A.claws(s, x, y, f, l * 1.15, a0, n):
            Q = [p for p in P if ((p[0] - x) / 13) ** 2 + ((p[1] - y) / 12) ** 2 > 1]
            if len(Q) > 1: T.append((Q, q))
        plasma(st, limbs(T, (1.0, .9, .7, .5)[f]), 1, area_COLS if f < 2 else (area_COLS[0], area_COLS[1], area_COLS[2], None), MAGV, ((1.8, 1.1, .4, 0), (1.8, 1.1, .4, 0), (1.4, .8, .2, 0), (1.0, .4, -.2, 0))[f])
    A.flying(st, 900 + s, lk['ns'], f, ZB, lk.get('big', 0.0)); A.flood(st, FX, FY, lk['r'] * (.90, 1, .98, .92, .84, .74, .62, .5)[min(f, 7)], A.HL[min(f, 7)] * lk['light'], s + f // 2); return st


def area_cast(d, f):
    """0-3 sparks rush into the hand she raises and a ball of plasma grows in it; 4 her arm comes down: the bolt leaves the palm (the ring and the chain start here), 5 strike, 6-8 the ball dies (= the forward hand)"""
    if f >= 4: return hand(d, 'cast', f) if f < 6 else hand(d, 'end', f - 4)
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); p = (FX + (A.area_RAISE1 if f < 2 else A.area_RAISE)[d.name][0], FY + (A.area_RAISE1 if f < 2 else A.area_RAISE)[d.name][1]); st.mark('emission', *p)
    pull(lay, A.area_At(p), f + .5, 23, 9, (18, 31), (-1.2, 1.7))
    if f >= 1:
        R = (2.0, 3.0, 4.0)[f - 1]; coil(st.cast_back, *p, R + 4.5, f, 29, 2 + (f > 1), 1.3, away=d); heart(st, *p, R, f, 37, ('cast_back',) * 4 if d.away else ('cast',) * 4)
    st.pool(*p, (12, 17, 22, 26)[f], (74, 40, 255), (.10, .18, .27, .36)[f], .9); return st


@lru_cache(None)
def area_roots(): return area_Roots(433, FX, FY, 74, 7, 1.6, r0=21, forks=2, jag=.15, low=.55)


def area_ring(f):
    """0-3 the first ring bursts out of the ground just outside her clear zone and races out to 38 px, then tears; 4 (190 ms later, the game's second pulse) the second ring races from 40 to 70 px,
    throws forks outwards and tears into threads; the current they drove into the ground runs on along the cracks it burns, then they cool"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); far = _gy < FY - 1; behind = far & (np.abs(_gx - FX) < 21) & (_gy > FY - 58)      # the far half stays off her silhouette (6 px)
    rings = []
    if f < 8: rings.append((441, (22, 30, 36, 38, 39, 39, 39, 39)[f], 7, (.8, 1.0, 1.0, .9, .7, .5, .4, .3)[f], (0, 0, 0, .20, .50, .76, .92, 1)[f], 3))
    g = f - 4
    if 0 <= g < 11:
        R2 = (40, 52, 61, 67, 69, 70, 71, 71, 71, 71, 71)[g]; rings.append((443, R2, 11, (.8, 1.0, 1.0, 1.0, .8, .7, .6, .5, .4, .35, .3)[g], (0, 0, 0, 0, .12, .30, .48, .64, .78, .88, .95)[g], (1, 3, 5, 5, 4, 3, 2, 2, 1, 1, 0)[g]))
    for seed, R, n, w, cut, forks in rings:
        if cut >= 1 or w <= 0: continue
        T = area_ringbolt(seed, FX, FY, R, f, n, 2, .12, .14, forks, .40)
        for lay, clip in ((st.back, far & ~behind), (st.front, ~far)): area_volt(lay, T, w, area_COLS, cut=cut, hot=.8 if cut < .3 else .45, halo=(.4, 1.1, 1.8) if cut < .2 else (.3, .9, 1.5), end=1, clip=clip, side=MAGV)
    if f >= 1: area_roots().crack(st.ground, min(1, .30 + .14 * (f - 1)), heat=clamp(1 - (f - 6) / 5), fade=clamp((f - 11) / 8.5), pit=2.5)
    if 1 <= f <= 9: area_roots().crawl(st.ground, f - 1, .36, 1.0, hold=2)
    L1 = (.20, .24, .20, .15, .10, .06, .03, 0)[f] if f < 8 else 0; L2 = (.24, .30, .27, .22, .16, .11, .07, .04, .02)[g] if 0 <= g < 9 else 0
    if L1 + L2 > .02:                                                   # the light on the ground: a crooked violet band under each ring, a faint glow between them, never under her feet
        if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
        u, v = _gx - FX, (_gy - FY) / K; a = np.arctan2(v, u) / 6.28318; Rg = np.hypot(u, v) * (1 + .06 * A.wavp(97, a * 13, 2.1, 13, 8)); q = np.zeros_like(Rg)
        for Lk, Rk in ((L1, (22, 30, 36, 38, 39, 39, 39, 39)[min(f, 7)]), (L2, (40, 52, 61, 67, 69, 70, 71, 71, 71)[min(max(g, 0), 8)])):
            if Lk > 0: dd = Rg - Rk; q = np.maximum(q, Lk * np.where(dd < 0, .35 + .65 * np.exp(-(dd / 12) ** 2), np.exp(-(dd / 7) ** 2)) * (Rg > 16))
        q = np.digitize(q, (.04, .09, .15, .22)) / 4.0 * .21; st.glow += q[..., None] * np.float32((96, 52, 255))
    return st


def area_foes(d):
    """preview: up to four enemies round her, 46 - 60 px out: the first near where she points, the others one after the other round her, so that no bolt of the chain crosses her"""
    hand = (d.hand[0] - FX, d.hand[1] - FY); g = math.atan2(d.dy / K, d.dx); box = (-10, -48, 10, 6)
    def pt(a, r): return (round(math.cos(g + math.radians(a)) * r), round(math.sin(g + math.radians(a)) * r * K))
    def ok(p): return not (abs(p[0]) < 32 and -62 < p[1] < 14)
    def path(a, b, side): J = area_walk(*a, *b, side); return [(x, y) for h, x, y in J] + ([(J[-1][1] + END[J[-1][0]][0], J[-1][2] + END[J[-1][0]][1])] if J else [])
    def clear_(P, hx_=None):
        Q = [(lerp(a[0], b[0], t), lerp(a[1], b[1], t)) for a, b in zip(P, P[1:]) for t in np.linspace(0, 1, 9)]
        return all(max(box[0] - x, x - box[2], box[1] - y, y - box[3]) > 7 for x, y in Q if hx_ is None or math.dist((x, y), hx_) > 12)      # the bolt leaves her palm: its first 12 px may lie near her
    def good(P): return all(clear_(([a] if i == 0 else []) + path(a, b, s), hand if i == 0 else None) for i, (a, b, s) in enumerate(chain(hand, P)))
    for n in (4, 3, 2):
        for a0 in (0, 25, -25, 50, -50, 75, -75):
            for sg in (1, -1):
                for step in (80, 70, 92):
                    P = [pt(a0 + sg * k * step, (46, 60, 52, 58)[k]) for k in range(n)]
                    if all(map(ok, P)) and good(P): return P
    return [pt(0, 46)]


def area_timeline(d):
    P = area_foes(d); h = (d.hand[0] - FX, d.hand[1] - FY); T = [272 + area_HOP * i for i in range(len(P))]; last = T[-1]; C = [{'part': 'cast', 'at': 0}, {'part': 'ring', 'at': 222, 'any': True}]
    for i, ((a, b, g), t) in enumerate(zip(chain(h, P), T)):
        if i < len(P) - 1: C += way(a, b, g, t - 50, last)
        else:
            for c in clips_for(a, b, side=g): C += [{**c, 'at': t - 50, 'until': t + 100}, {**c, 'at': t + 100, 'skip': (FLARE + 1) * 50}]
    for i, (p, t) in enumerate(zip(P, T)): k = 'final' if i == len(P) - 1 else str(i + 1); a = t + NH * 50; b = max(a, last + 200) + NS * 50; C += [{'part': f'hit_{k}', 'at': t, 'pos': p, 'any': True}, {'part': f'shock_{k}', 'at': a, 'until': b, 'pos': p, 'any': True}, {'part': f'shock_{k}_end', 'at': b, 'pos': p, 'any': True}]
    return {'len': 2000, 'moments': [50, 150, 222, 272, 372, 422, 472, 572, 750, 1100], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1000, 'idle')], 'sprites': slimes(P, T, 17), 'clips': C}


def area_meta(d, phase):
    if phase.startswith(('hit', 'shock')) or heading(phase): return meta('forward', d, phase)      # the bolt pieces and the hits of the forward version, thinner (area_LIFE, area_HITS, area_LOOK): same anchors, events and rules
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (4, 'release', {'starts_part': 'ring, and the forward bolt pieces from the anchor emission to the first enemy'}), (5, 'strike')],
                                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 start ring at her feet and lay the first bolt (area parts bolt_XXa/b, side = away(hand, target)) from the anchor emission to the nearest enemy, then let it jump on round her from body to body, %d ms apart, exactly as in forward (hold 3-5, flare at the last strike), but with the bolt pieces, hit_N and shock_N of THIS area set (thin white cores, so the enemies stay readable). Never lay a jump across her body: go round her. ' % area_HOP + TONE_NOTE}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'release'), (1, 'damage_pulse', {'ring_radius_px': 33}), (4, 'damage_pulse', {'ring_radius_px': area_R}), (7, 'full_reach'), (area_NRG - 1, 'ground_clear')], 'ground_footprint': oval,
            'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': list(range(1, 8))},
            'note': 'start it on frame 4 of cast (222 ms). Two rings, as the game hurts twice: frame 1 (r 33) and frame 4 (r 66), 190 ms apart. The game hurts first at 100 ms after the cast: the picture leads with the arm coming down, so start the pulses at 222 ms if you can. Nothing is drawn within 21 px of her feet'}
