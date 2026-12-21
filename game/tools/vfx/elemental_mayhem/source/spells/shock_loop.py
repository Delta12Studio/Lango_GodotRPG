"""shock_loop - status: the enemy is electrified (game: ElementStatus.shock, 0.4 s stun, the effect 'electrified' while it lasts).
Small crooked arcs race round the whole outline of the body (the approved arcs of L.py, made to travel, so none sits still on the head), a static spark snaps off now and then, a faint violet light flickers on the ground.
loop: 8 x 50 ms = exactly the game's 0.4 s, seamless. end: the arcs that live finish, nothing new starts."""
from dirs import *
from LLL import volt, VOLT, MAGV, HAZE, WHT
from wet_loop import marks, attach, slime, VIEW_S, BODY, CX, CY

ID, NAME, TIER = 'shock_loop', 'Electrified', 0
N = 8
PH = {'loop': (N, 50, True), 'end': (5, 50, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/shock_loop', 'origin': 'target_feet', 'kind': 'status_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_S}
SIZE = (BODY[0] + .5, BODY[1] + .5, BODY[2])                           # the outline the arcs crawl along


def travel(lay, T, size, w=1.0):
    """small crooked arcs that race round the whole outline (L's arcs, made to travel): each one covers half the body or more in its short life, so none ever sits still on the head. T = [(number, age, life, rng)] from cyc()"""
    rx, ry, zc = size
    for i, age, life, r in T:
        t = age / life; a = r.uniform(0, 6.28); sp = (1 if i % 2 else -1) * r.uniform(.62, .85); l = r.uniform(1.0, 1.7) * (1, .7, .85)[i % 3]; env = math.sin(math.pi * clamp(t * .84 + .12)) ** .6
        if env < .3: continue
        l = l * (.55 + .45 * env); m = max(4, int(l * (rx + ry) / 2 / 4.2) + 1); q = np.random.default_rng(int(r.integers(1 << 30)) + int(age * 2))
        J = (np.linspace(-.5, .5, m) + np.r_[0, q.uniform(-.28, .28, m - 2) / m, 0]) * l + a + sp * age
        P = [(FX + math.cos(b) * (rx + (1.5 if j % 2 else -1.1) + q.uniform(-.6, .9)), FY - zc + math.sin(b) * (ry + (1.5 if j % 2 else -1.1) + q.uniform(-.6, .9))) for j, b in enumerate(J)]
        volt(lay, [(P, 0)], w * (.4 + .6 * env), VOLT if i % 3 != 2 else MAGV, hot=1 if env > .6 else .4, halo=(.1, .8, 1.5), end=.25)


def snaps(st, T, stop=None):
    """static: a short zigzag that snaps off the outline, white at the body, violet at its end, gone after two pictures"""
    for i, age, life, r in cyc(T, N, 3, (2, 2.6), 17, None, stop):
        a = r.uniform(-2.9, -.2) if i % 3 else r.uniform(-.1, .5) * r.choice((-1, 1)) + (0 if r.uniform() < .5 else math.pi); x0, y0 = CX + math.cos(a) * (SIZE[0] + .5), CY + math.sin(a) * (SIZE[1] + .5); l = r.uniform(3.6, 5.4) * (1 - .2 * (age > 1)); s = r.choice((-1, 1))
        n = np.array([-math.sin(a), math.cos(a)]) * s; e = np.array([math.cos(a), math.sin(a)]); P = [(x0, y0), tuple(np.array([x0, y0]) + e * l * .38 + n * 1.6), tuple(np.array([x0, y0]) + e * l * .62 - n * 1.2), tuple(np.array([x0, y0]) + e * l)]
        if age < 1: st.front.line(P, VOLT[1], 1); st.front.line(P[:3], VOLT[2], 1); st.front.px(*P[0], WHT)
        else: st.front.line(P[1:], VOLT[0], 1); st.front.px(*P[-1], VOLT[1])


def draw(anim, d, phase, f):
    st = Stage(); marks(st); end = phase == 'end'; T = N + f if end else f % N; stop = N if end else None
    travel(st.front, cyc(T, N, 3, (4.5, 6.0), 61, None, stop), SIZE, 1.0)
    snaps(st, T, stop)
    k = (1 - (f + 1) / PH['end'][0]) if end else 1.0; q = .075 * k * (1 + .45 * math.sin(2 * math.pi * T / 4))
    st.pool(FX, FY, 15, (84, 42, 255), q) if q > .02 else None
    return st


def meta(anim, d, phase):
    m = attach({'events': [], 'next': None})
    if phase == 'loop': m.update({'next': None, 'note': 'play while the enemy is electrified (ElementStatus.shocked > 0, 0.4 s = one loop), then end. The arcs lie in front of the enemy; light is an additive ground glow'})
    else: m['events'] = [(4, 'gone')]
    return m


def timeline(anim, d):
    L = 50 * N * 3
    return {'len': L + 450, 'hero': None, 'sprites': slime(0, L + 450), 'moments': [0, 50, 100, 150, 200, 250, 300, L + 50, L + 150], 'clips': [{'part': 'loop', 'at': 0, 'until': L}, {'part': 'end', 'at': L}]}
