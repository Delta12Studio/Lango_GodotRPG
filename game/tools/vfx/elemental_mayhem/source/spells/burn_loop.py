"""burn_loop - status: the enemy is burning (game: ElementStatus.ignite, 1-7 s, one fire hit a second).
Small tongues of the approved flowing fire (fire8.licks8, FIRE ramp) lick up from one upper side and the back of the body, all leaning the same way as in a light draft, with open body on the other side (never a crown); two small licks low on the lean side; embers drift up off the lean side, a warm light flickers under the feet.
start: the flames catch (4 frames). loop: seamless. end: the flames shrink and go out, thin threads of grey smoke curl up and break."""
from dirs import *
from fire8 import licks8, burn, embers, FIRE, SMOKE
from sim import cloud, blob
from wet_loop import marks, attach, slime, VIEW_S, BODY, CX, CY

ID, NAME, TIER = 'burn_loop', 'Burning', 0
N = 12
PH = {'start': (4, 50, False), 'loop': (N, 60, True), 'end': (7, 60, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/burn_loop', 'origin': 'target_feet', 'kind': 'status_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_S}
FB = [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)]
RX, RY = BODY[0], BODY[1]
TOP = CY - RY                                                          # top of the body
#          angle on the outline, inset px, length, width, lean (radians from straight up), front?, phase
#          all lean together the same way, as in a light draft; the upper left stays open, so it never reads as a crown
TONGUES = ((-1.18, 3.0, 11.5, 6.0, .50, False, 0), (-.76, 2.4, 8.2, 5.0, .60, True, 3), (-1.58, 2.8, 6.2, 4.4, .44, False, 5), (-.30, 1.8, 5.4, 3.6, .70, True, 2), (.32, 2.0, 4.4, 3.4, .62, True, 4))


def root(a, inset): return CX + (RX - inset) * math.cos(a), CY + (RY - inset) * math.sin(a)


def fire(st, T, size=1.0, heat=0.0):
    """the tongues: size 0..1 grows or shrinks them, heat makes them hotter (a fire that catches is yellow, not red)"""
    w = T / N
    for front in (False, True):
        L = []
        for i, (a, ins, ln, wd, lean, fr, ph) in enumerate(TONGUES):
            if fr != front: continue
            k = size * (1 + .16 * math.sin(2 * math.pi * (w * 2 + i * .27))); x, y = root(a, ins)
            L.append((x, y + 1, -math.pi / 2 + lean, ln * k, wd * min(1, .62 + .38 * size), .45 * (-1 if lean > 0 else 1), ph, 1.62 + heat, 0, .12))
        if L: G = licks8(T % N, N, L, 11 + front, .32, .26 + heat * .5, .55); burn(st.front if front else st.back, G, FB, speck=4)


def sparks(st, T, stop=None):
    """embers that leave the flames, rise and drift, cool from yellow to red"""
    E = []
    for i, age, life, r in cyc(T, N, 4, (6, 9), 23, None, stop):
        a = (-1.15, -.75, -1.4, -.45)[i % 4]; x0, y0 = root(a, 1); u = age / life; vx = r.uniform(.5, 1.1) + .35 * math.sin(age * .9 + i); x = x0 + r.uniform(-2, 2) + vx * age * .8; y = y0 - 5 - age * r.uniform(2.0, 2.8)
        if y > TOP - 12: E.append((x, y, vx, -2.4, u, 1))
    embers(st.debris, E, (FIRE[7], FIRE[6], FIRE[5], FIRE[3]))


def wisps(lay, t, seed=3):
    """thin grey threads of smoke that rise where the flames went out, curl and break. t = 0..1"""
    r = np.random.default_rng(seed)
    for j, (a, ins, dl, tall) in enumerate(((-1.18, 3.0, 0, 1.0), (-.76, 2.4, .28, .6))):
        t_ = (t - dl) / (1 - dl)
        if t_ <= 0: continue
        x0, y0 = root(a, ins); h = (5 + 9 * t_) * tall; ph = r.uniform(0, 6.28); lo = 2 + 9 * t_ ** 1.4; t = t_                  # the thread lets go of the body from below
        P = [(x0 + 1.6 * math.sin(ph + q * .55 + t * 3) * min(1, q / 4) + .25 * q, y0 - q) for q in np.arange(lo, lo + h * (1 - .5 * t), 1.0)]
        if len(P) > 1 and t < .92: lay.line(P, hx('#988a8a') if t < .5 else hx('#7d7078'), 1); lay.line(P[:max(2, len(P) // 2)], hx('#c4b8b0'), 1) if t < .45 else None


def draw(anim, d, phase, f):
    st = Stage(); marks(st)
    if phase == 'start': T = f - 4; s = (.42, .60, .78, .92)[f]; fire(st, T, s, (.45, .32, .18, .06)[f]); sparks(st, T + N) if f >= 2 else None; st.pool(FX, FY, 13, (255, 130, 40), .12 + .10 * s)
    if phase == 'loop': T = f % N; fire(st, T); sparks(st, T); st.pool(FX, FY, 13, (255, 130, 40), .20 + .05 * math.sin(2 * math.pi * T / N * 3))
    if phase == 'end':
        T = N + f; u = (f + 1) / PH['end'][0]
        if f < 4: fire(st, T, (.80, .58, .38, .20)[f], -.10 * f)
        sparks(st, T, N)
        if f >= 2: wisps(st.dissipate, (f - 2) / 4.4)
        st.pool(FX, FY, 13, (255, 130, 40), .18 * (1 - u))
    return st


def meta(anim, d, phase):
    m = attach({'events': [], 'next': {'start': 'loop', 'loop': None, 'end': None}[phase]})
    if phase == 'start': m['events'] = [(0, 'ignite')]
    if phase == 'loop': m['note'] = 'play while the enemy burns (ElementStatus.burning > 0). Layer back goes behind the enemy (the tall tongue rises behind its head), front and debris over it, light is additive'
    if phase == 'end': m['events'] = [(1, 'put_out'), (6, 'gone')]
    return m


def timeline(anim, d):
    a = 200; L = a + 60 * N * 2
    return {'len': L + 420 + 200, 'hero': None, 'sprites': slime(0, L + 620), 'moments': [a, a + 50, a + 150, a + 260, a + 380, a + 500, L + 60, L + 180, L + 300], 'clips': [{'part': 'start', 'at': 0}, {'part': 'loop', 'at': a, 'until': L}, {'part': 'end', 'at': L}]}
