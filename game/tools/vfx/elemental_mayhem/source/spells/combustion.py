"""combustion - reaction: a burning enemy dies and goes up in flames (game: MayhemField._detonate -> burst 'F', radius 38, effect 'fire-ring').
Where the enemy was, a white-hot heart bursts into a small fire mountain (FFE's plume, small and quick): a white dome, a skirt that rolls over the ground, a cap that climbs and turns to warm charcoal smoke. A ring of flowing fire runs out over the ground as far as the burst hurts (38 px) and tears off it; embers fly on arcs; the ground is scorched.
burst: the blow. embers: two small fires on the scorch die down, smoke threads rise, the last embers go out, the scorch fades."""
from dirs import *
from flame import ringfire, burn, FIRE
from fire8 import tuft, embers
from sim import blob, segm, Fluid, cloud
from FFE import burst as star, flame, LAVA, grow1
from FE import SMK
from WWW import isl, edge, shift, flat
from wet_loop import marks, attach, slime, VIEW_R

ID, NAME, TIER = 'combustion', 'Combustion', 0
NB, NE_ = 14, 12
PH = {'burst': (NB, 50, False), 'embers': (NE_, 80, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/combustion', 'origin': 'target_feet', 'kind': 'reaction_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_R}
REACH = 38
CZ = 10
FB = [FIRE[i] for i in (1, 2, 3, 4, 5, 6, 7, 8)]
FIRES = ((-14, -5, 12.0, 0), (11, 4, 9.5, 2), (3, -9, 7.0, 4))           # small fires left on the scorch: x, y on the ground, size, phase


#        angle, length, root width, bend: the tongues of the blow, every one of another length
TONGUES = ((-3.05, 120, 12, .16), (-2.60, 190, 15, -.10), (-2.20, 110, 14, .25), (-1.80, 230, 18, .10), (-1.40, 150, 15, -.2), (-1.00, 200, 13, .22), (-.55, 120, 13, -.25), (-.10, 140, 11, .2), (.45, 90, 10, -.1), (1.20, 70, 9, .2), (2.10, 80, 9, -.15), (2.70, 100, 10, .1))
S_ = .135


@lru_cache(None)
def blast():
    """the fireball, simulated once: the blow throws tongues of burning gas out, they curl, climb and burn out; smoke is born at its top"""
    F = Fluid(7, rise=.30, cool=.86, burn=.018, curl=.55, drag=.95, turb=1.1, fade=.93, press=.8, weight=-.12); X, Y = FX, FY - CZ + 4; out = []
    dd = np.hypot(_gx - X, (_gy - Y + 4) / .85) + 1; ux, uy = (_gx - X) / dd, (_gy - Y + 4) / dd
    for f in range(NB):
        if f < 4: m = star(X, Y, TONGUES, (.62, .88, 1.02, 1.08)[f], S_); F.emit(m, heat=(2.0, 1.85, 1.55, 1.2)[f], mix=0, rough=0); v = (7, 5, 3, 1.5)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v, uy * v - 2, .8)
        if 3 <= f < 10:                                                # smoke is born where the fire cools, at its top
            ys, xs = np.nonzero(F.heat > .35)
            if len(ys): F.emit(blob(xs.mean(), ys.min() + 3, 6.5 + f * .5, 5 + f * .35), smoke=1.0, mix=0, rough=.25)
        F.cool = .88 if f < 7 else .80 if f < 10 else .70
        F.step(); out.append((F.heat.copy(), F.smoke.copy()))
    return out


def heart(st, f):
    """the white-hot heart, first two pictures"""
    if f > 1: return
    x, y = FX, FY - CZ; R = (5.0, 7.5)[f]; D = np.hypot(_gx - x, (_gy - y) * 1.1); A = np.arctan2(_gy - y, _gx - x); c = D < R * (1 + .3 * np.sin(5 * A + 1) + .14 * np.sin(9 * A))
    flat(st.impact, c, np.clip(1.25 - D / (R * 1.3), 0, .999), [LAVA[i] for i in (3, 4, 5, 6)], .3, 3)
    if f == 0:
        for k in range(6): e = k * 1.047 + .2; l = (12, 7, 10, 6, 11, 8)[k]; st.flash.poly([(x + math.cos(e + 1.57) * 1.5, y + math.sin(e + 1.57) * 1.5), (x + math.cos(e) * l, y + math.sin(e) * l * .85), (x - math.cos(e + 1.57) * 1.5, y - math.sin(e + 1.57) * 1.5)], LAVA[6])


def ring(st, f):
    """flowing fire on a ring that runs out over the ground and tears off it"""
    if f < 1 or f > 11: return
    u = (f - 1) / 6; R = 7 + (REACH - 9) * (1 - (1 - min(1, u)) ** 2.0); L = (6, 9, 10, 10, 9, 8, 7, 6, 5, 4, 3)[f - 1]; root = clamp((f - 5) / 6) * .9
    b, fr = ringfire(f * 1.3, FX, FY, R, L, hot=1.55 - .08 * max(0, f - 5), out=.55, up=.75, twist=.4, seed=21, k=5, clump=.65, root=root, tear=.34)
    burn(st.back, b, FB, speck=6); burn(st.dissipate, fr, FB, speck=6)


def scorch(st, k, fade=0.):
    """the burnt ground: dark, ragged, with a darker heart and a few glowing cracks while it is hot"""
    if k <= 0: return
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); n = .8 * wavp(31, X / 11, Y / 9) + .5 * wavp(32, X / 5, Y / 5); e = 26 * k - r + 4 * n
    m = isl(cv2.medianBlur((e > 4 + 20 * fade).astype(np.uint8), 5).astype(bool), 20); h = isl(cv2.medianBlur((e > 11 + 16 * fade).astype(np.uint8), 5).astype(bool), 12) & m
    l = st.ground; l.alpha = .34 * (1 - .8 * fade); l.put(m & ~h, hx('#1d0f1a')); l.alpha = .55 * (1 - .8 * fade); l.put(h, hx('#1d0f1a')); l.alpha = 1.


def sparks(st, t, n=20, seed=6):
    """embers on arcs: they leave the blow, fall, cool from yellow to dark red"""
    r = np.random.default_rng(seed); E = []
    for i in range(n):
        a = r.uniform(-3.1, .05); v = r.uniform(3.5, 8); b = r.uniform(0, 1.6); l = r.uniform(7, 13); s = t - b
        if 0 <= s < l: q = (1 - .86 ** s) / .14; vx, vy = math.cos(a) * v * .86 ** s, math.sin(a) * v * .86 ** s + .5 * s; E.append((FX + math.cos(a) * (6 + v * q), FY - CZ + math.sin(a) * (5 + v * q * .8) + .25 * s * s, vx, vy, s / l, 2 if i % 3 == 0 else 1))
    embers(st.debris, E, (FIRE[8], FIRE[7], FIRE[5], FIRE[3]))


def threads(st, t, k):
    """thin threads of warm smoke rising from the small fires"""
    for j, (x, y, s, ph) in enumerate(FIRES[:2]):
        x0, y0 = FX + x, FY + y * K - s * .9; h = (6 + 10 * k) * (1 - .3 * j); P = [(x0 + 1.8 * math.sin(ph + q * .5 + t * .5) * min(1, q / 5), y0 - q) for q in np.arange(1 + 3 * k, h + 1 + 3 * k, 1.0)]
        if len(P) > 1: st.dissipate.line(P, SMK[3], 1); st.dissipate.line(P[:len(P) // 2], SMK[4], 1)


def draw(anim, d, phase, f):
    st = Stage(); marks(st, impact_center=(FX, FY - CZ))
    if phase == 'burst':
        scorch(st, min(1, .3 + f / 6)); ring(st, f); heart(st, f)
        if f >= 1:
            h, sm = blast()[f - 1]; st.impact.alpha = clamp(1.25 - f / 13); cloud(st.impact, np.clip(sm * 1.4, 0, 1) * (h < .30), SMK[2:], cut=.20 + .045 * max(0, f - 7), soft=1.3); st.impact.alpha = 1.; flame(st.impact, h, f)
        sparks(st, f)
        if f >= 8:                                                    # the small fires catch on the scorch
            for i, (x, y, s, ph) in enumerate(FIRES):
                G = tuft(f, 8, FX + x, FY + y * K, s * clamp((f - 7) / 4), ph)
                if G is not None: burn(st.back if y < 0 else st.debris, G, FB, speck=5)
        w = (1, .95, .85, .72, .6, .5, .42, .34, .28, .24, .2, .18, .16, .14)[f]; st.pool(FX, FY, 22 + 18 * w ** .6, (255, 120, 36), .50 * w); st.pool(FX, FY, 12 + 10 * w, (255, 176, 80), .36 * w)
    else:
        k = (f + 1) / NE_; scorch(st, 1, k ** 1.4)
        for i, (x, y, s, ph) in enumerate(FIRES):
            q = clamp(1 - k * (1.3 + .3 * i))
            if q > .1: G = tuft(NB + f * 1.6, 8, FX + x, FY + y * K, s * q, ph); burn(st.back if y < 0 else st.debris, G, FB, speck=5) if G is not None else None
        threads(st, f, k) if .15 < k < .95 else None; sparks(st, NB + f * 1.6, 20)
        st.pool(FX, FY, 18, (255, 120, 36), .12 * (1 - k) ** 1.5)
    return st


def meta(anim, d, phase):
    if phase == 'burst': return attach({'events': [(0, 'impact', {'shake': 'medium'}), (0, 'damage_pulse', {'radius_px': REACH})], 'next': 'embers', 'ground_footprint': {'shape': 'ellipse', 'radius_px': REACH}, 'note': 'plays where the burning enemy died (its feet), the enemy itself is gone. The far half of the fire ring is in back, the near half in dissipate'})
    return attach({'events': [(NE_ - 1, 'ground_clear')], 'next': None})


def timeline(anim, d):
    a = 250; b = a + 50 * NB
    return {'len': b + 80 * NE_ + 150, 'hero': None, 'sprites': slime(0, a + 50), 'moments': [a, a + 50, a + 100, a + 150, a + 250, a + 400, a + 600, b + 240, b + 640], 'clips': [{'part': 'burst', 'at': a}, {'part': 'embers', 'at': b}]}
