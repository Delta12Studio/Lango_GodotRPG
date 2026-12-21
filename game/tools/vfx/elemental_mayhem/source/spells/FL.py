"""FL - Burning Arc. Tier 2: lightning that is on fire. A fire ball with a violet coat blazes up in her hand, a thin burning feeler jumps to the enemy, then the bolt stands: a crooked white-gold core in a thick amber body with a violet coat. Flames run up out of it, it leaps on to a second enemy in a high arc, and where it lands it throws up forks of fire. The way burns out: amber lumps, magenta rags, violet scraps.
From the original: exactly that story and its colours (indigo rim, violet coat, amber, gold, white).
THE BOLT is laid out of the pieces of lib/arc.py. Why nobody sees the joints:
  * the hard kinks of a piece lie in its middle, shape a on one side of the line, shape b on the other: every long stroke runs straight through a joint;
  * the five tones lie on five layers (trail, projectile, cast, front, impact). The game draws one tone of the whole bolt after the other, so all pieces and the bursts melt into one body;
  * while the bolt lives it has the same thickness at both ends of every piece in every picture.
THE BRUSH is one ladder: every stroke is a line of points with a radius R (px of white core, below 0 = cooler than white); where strokes meet they melt together; a tone reaches g px further out than the one above it."""
from dirs import *
from fire8 import wavp, cyc, smooth, lumpy
from arc import PARTS, END, STEP, heading, walk, clips_for, away
from LLL import P_, volt

ID, NAME, TIER = 'FL', 'Burning Arc', 2
DIR_NO = {n: i for i, n in enumerate(DIRS)}
REACH, JUMP, ZB, LEAP = 130, 80, 10, 26                                # px: first enemy, jump to the next one, height of the point of a body that the bolt hits, how high the jump rises over the straight line
TONES = ('trail', 'projectile', 'cast', 'front', 'impact')              # indigo rim, violet coat, amber body, gold, white core
G = (6.3, 4.9, 3.0, 1.3, 0)                                             # how far each tone reaches beyond the core
LIVE = P_('#24104f', '#7c3ae8', '#ff7a1c', '#ffc83a', '#fffbe2')
#        the way a burning bolt cools, picture by picture after the strike
COOL = (LIVE, LIVE, LIVE, P_('#24104f', '#8232d8', '#fa6420', '#ffbe36', '#fff0b4'), P_('#24104f', '#8a2cc0', '#ee4a24', '#ff9c2c', '#ffe07a'), P_('#24104f', '#7a2aa8', '#d8304c', '#ff7a24', '#ffc23c'), P_('#24104f', '#6428a8', '#b02a74', '#ee5230', '#ff9c2c'), P_('#24104f', '#4a22a0', '#8a2a90', '#d03c50', '#ff8a2c'))
cool = lambda k: COOL[int(clamp(k, 0, len(COOL) - 1))]


# ================================================================================================ THE BRUSH
def dense(P, R, step=.8):
    """points and radii -> one array (x, y, R) with a point every .8 px; corners stay"""
    P, R = np.asarray(P, float), np.asarray(R, float); l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(2, int(l[-1] / step) + 1); u = np.linspace(0, l[-1], n); u = np.unique(np.r_[u, l]); return np.stack([np.interp(u, l, P[:, 0]), np.interp(u, l, P[:, 1]), np.interp(u, l, R)], 1)


def field(S, melt=1.3):
    """strokes -> (field, x0, y0): how many px inside the white core a pixel lies (below 0: outside)"""
    A = np.concatenate(S); x0, x1, y0, y1 = int(max(0, A[:, 0].min() - 12)), int(min(W, A[:, 0].max() + 13)), int(max(0, A[:, 1].min() - 12)), int(min(H, A[:, 1].max() + 13)); X, Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32)); V = np.zeros_like(X)
    for s in S:
        m = np.full_like(X, -99.)
        for i in range(0, len(s), 64): q = s[i:i + 64].astype(np.float32); m = np.maximum(m, (q[:, 2] - np.hypot(X[..., None] - q[:, 0], Y[..., None] - q[:, 1])).max(-1))
        V += np.exp(np.clip(m * melt, -40, 20))
    return np.log(V + 1e-18) / melt, x0, y0


def burnbolt(st, S, cols=LIVE, g=G, lays=TONES, rag=0.0, seed=0, lift=0.0, speck=7, hole=9, core=None):
    """paints strokes as burning plasma, one tone per layer. rag = how far 2D noise eats into it (it rises with lift, so the rags climb with the fire). core = strokes of the lightning itself: a crooked white thread with a gold edge inside the burning body"""
    S = [s for s in S if len(s) > 1 and s[:, 2].max() > -g[0]]
    if not S: return
    V, x0, y0 = field(S); h, w = V.shape; C = None
    if core: c_, u0, v0 = field(core, 3.0); C = np.full((h, w), -99., np.float32); a0, a1, b0, b1 = max(y0, v0), min(y0 + h, v0 + c_.shape[0]), max(x0, u0), min(x0 + w, u0 + c_.shape[1]); C[a0 - y0:a1 - y0, b0 - x0:b1 - x0] = c_[a0 - v0:a1 - v0, b0 - u0:b1 - u0]
    if rag > 0: X, Y = np.meshgrid(np.arange(x0, x0 + w, dtype=np.float32), np.arange(y0, y0 + h, dtype=np.float32)); V = V - rag * np.clip(.25 + 1.1 * wavp(seed % 60, X / 5.5, (Y + lift) / 10.5, 64, 64) + .4 * wavp(seed % 60 + 3, X / 3.4, (Y + lift) / 4.6, 64, 64), -.4, 1.6)
    q = np.zeros((h, w), np.uint8)
    for i, (e, c) in enumerate(zip(g, cols)):
        if c is not None and e is not None: q += (V > -e if C is None or i < 3 else (C > (-1.3, 0)[i - 3]) | (V > (1.15, 2.6)[i - 3])).astype(np.uint8)
    q = tidyq(q, speck, hole)
    for i, (l, c) in enumerate(zip(lays, cols)):
        if c is None: continue
        m = q >= i + 1
        if m.any(): M = np.zeros((H, W), bool); M[y0:y0 + h, x0:x0 + w] = m; getattr(st, l).put(M, c)


def tongue(x, y, a, long, r0, k=0, ph=0.0, root=0.0, tip=-6.6, wave=2.4, bend=.5, belly=1.0):
    """a flame as a stroke: it leaves (x, y) at the angle a, swings in an S and cools to its tip. root 0..1 = burnt away from below"""
    if long < 3 or root > .9: return np.zeros((0, 3))
    s = np.linspace(0, 1, max(6, int(long / .8))); q = a + bend * (s - .3) * math.sin(ph * 1.7 + 1) + .55 * s ** .7 * np.sin(4.6 * s - ph - k * 1.05); d = long / (len(s) - 1); X = x + np.r_[0, np.cumsum(np.cos(q[1:]) * d)]; Y = y + np.r_[0, np.cumsum(np.sin(q[1:]) * d)]; R = r0 + (tip - r0) * ((.45 - .25 * belly) * s + (.55 + .25 * belly) * s ** 2.2) - 12 * np.clip((root - s) / .25, 0, 1); return np.stack([X, Y, R], 1)


def sparks(lay, seed, n, x, y, k, v=(1.6, 3.6), up=1.6, life=(4, 7), fire=None):
    """embers thrown out of a point: gold, then violet; short lines along their flight. fire = the layer of the flames: a spark in front of them would only be a few odd dots, so it is left out"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a, s, l = r.uniform(0, 6.283), r.uniform(*v), r.uniform(*life); o = r.uniform(3, 8)
        if k >= l or k < 0: continue
        D = (1 - .84 ** k) / .16; p = lambda D, k: (x + math.cos(a) * (o + s * D), y + math.sin(a) * (o + s * D) * .8 - up * D + .10 * k * k); D2 = (1 - .84 ** (k + .8)) / .16; A_, B_ = np.array(p(D, k)), np.array(p(D2, k + .8)); e = B_ - A_; A_, t = A_ - e / (np.hypot(*e) + 1e-6) * 2.4, k / l; c = LIVE[3] if t < .4 else LIVE[2] if t < .7 else LIVE[1]; pq = [A_ * (1 - j / 4) + np.array(p(D, k)) * j / 4 for j in range(5)]
        if fire is not None and any(fire.a[int(clamp(round(q_[1]), 0, H - 1)), int(clamp(round(q_[0]), 0, W - 1))].max() > 0 for q_ in pq): continue
        lay.line([tuple(A_), p(D, k)], c, 2 if i % 3 == 0 and t < .5 else 1)


def light(st, x, y, r, k, warm=1.0):
    if k > .02: st.pool(x, y, r, (255, 128, 46) if warm > .5 else (120, 60, 255), k)


# ================================================================================================ THE PIECES OF THE BOLT
NB = 9                                                                 # 0 the feeler, 1 and 2 the bolt stands, 3 to 5 it burns, 6 to 8 rags
CORE = (.35, 1.5, 1.4, .8, .0, -.7, -1.5, -2.3, -3.2)                  # R along the bolt
RAG = (0, 0, .25, .8, 1.5, 2.4, 3.4, 4.4, 5.0)                          # how far it is torn
RISE = (0, 0, 0, .4, 1.4, 3.0, 5.2, 7.8, 10.5)                          # px the burning air has climbed
FLARE = (0, .50, .85, 1.12, 1.25, 1.2, 1.05, .9, .7)                     # length of the flames on it
FHOT = (0, .9, 1.1, 1.0, .7, .1, -.8, -1.8, -3.0)                       # and their heat at the root
GROOT = (0, 0, 0, 0, 0, .08, .20, .32, .45)
THIN = (3.4, 2.4, 1.1, 0, None)                                        # the feeler: tones closer together, no white yet
LUM = (0, .17, .16, .12, .07, .04, 0, 0, 0)


STEEP = (3, 4, 5, 11, 12, 13)                                         # on these headings the flames lean to the side the piece bends to: the first piece bends away from her body, so nothing crosses her
CALM = (3, 4, 5, 6)                                                    # shape a on these headings is the second piece of a cast toward the viewer, it runs back under her boots: small kink, no needle, one short flame on the free side (right)


def spine(h, v, k):
    """the crooked way of piece h, shape v: hard kinks in its middle, straight through the joints -> points, thickness (1 at the joints), angle of the kink's outer side"""
    r = np.random.default_rng(h * 37 + v * 811 + 3); q = np.random.default_rng(h * 37 + v * 811 + k * 5 + 50); e = np.array(END[h], float); n = np.array([-e[1], e[0]]); s = 1 if v == 0 else -1; kind = (h * 3 + v * 2 + h // 5) % 4; u = r.uniform(.28, .42) if v == 0 else r.uniform(.58, .74); o = r.uniform(.24, .36) * (.5 if h in CALM and v == 0 else 1)
    if kind == 1: K_ = [(u - .02, o * .35, .8), (u + .12, o * 1.1, 1.35)] if v == 0 else [(u - .12, o * 1.1, 1.35), (u + .02, o * .35, .8)]
    elif kind == 3: K_ = [(u, o, 1.3), (u + .28, -.09, .7)] if v == 0 else [(u - .28, -.09, .7), (u, o, 1.3)]
    else: K_ = [(u, o, 1.4)]
    live = 1 if 0 < k < 4 else 0; P = [np.zeros(2)] + [e * a + n * s * b + q.uniform(-.6, .6, 2) * live for a, b, _ in K_] + [e]; R = [1] + [c for *_, c in K_] + [1]; return np.array(P) + [FX, FY], np.array(R), math.atan2(*(n * s)[::-1]), max(range(len(K_)), key=lambda i: abs(K_[i][1])) + 1


FL_ = ((.22, 24, 0), (.68, 15, 1), (.45, 29, 2), (.86, 18, 3), (.10, 14, 4), (.58, 22, 5), (.35, 17, 6))      # flames on the bolt: place, length, phase. Every piece takes one, two or three of them, no two pieces the same


def bolt(h, v, k):
    st = Stage(); st.mark('bolt_start', FX, FY); st.mark('bolt_end', FX + END[h][0], FY + END[h][1]); P, w, side, j = spine(h, v, k); no = h * 2 + v; r = np.random.default_rng(no * 91 + 7); c = CORE[k]; die = clamp((k - 2) / 4)
    R = c * w if c > 0 else c + (w - 1) * .8; A = dense(P, R); t = np.linspace(0, 1, len(A)); a, b = r.uniform(0, 6.28, 2); n = .6 * np.sin(6.28 * 1.4 * t + a + .35 * k) + .4 * np.sin(6.28 * 2.7 * t + b - .5 * k); A[:, 2] += n * 1.5 * die
    core = None
    if 0 < k <= 3:
        A[:, 2] += 1.0 * np.sin(np.pi * t) * np.sin(6.28 * 1.7 * t + a + .8 * k)      # the body is lumpy, at the joints always the same
        z = np.random.default_rng(no * 53 + k * 7); Z, Rz = [P[0]], [1.5]
        for i, (p, q_) in enumerate(zip(P, P[1:])):
            e = q_ - p; l = math.hypot(*e)
            if l > 7:
                o = np.array([-e[1], e[0]]) / l * z.choice([-1, 1]); f1 = z.uniform(.30, .46); Z.append(p + e * f1 + o * z.uniform(1.4, 2.6)); Rz.append(z.uniform(1.0, 1.4))
                if l > 12: Z.append(p + e * (f1 + z.uniform(.16, .28)) - o * z.uniform(.6, 1.8)); Rz.append(z.uniform(.95, 1.3))
            Z.append(q_); Rz.append(1.5 if i == len(P) - 2 else z.uniform(1.7, 2.4))
        core = [dense(Z, np.array(Rz) * (1, .85, .75)[k - 1] - (0, 0, .25)[k - 1])]
    A[:, 1] -= RISE[k] * (1 + .35 * n * die); A[:, 0] += 1.5 * die * np.sin(3 * t + b + .4 * k); S = [A]
    if k:
        up = -math.pi / 2; calm = h in CALM and v == 0; m = 1 if calm else 2 + (no % 3 == 1); flat = abs(END[h][0]) / STEP
        for i in range(m):
            u, l, ph = FL_[(no * 2 + i * 3) % len(FL_)]; u, l = (.06, 17) if calm else (u, l); p = A[int(u * (len(A) - 1))]; lean = .75 if calm else (.30 * (1 if (no + i) % 2 else -1)) * flat + (1 - flat) * .85 * ((1 if math.cos(side) > 0 else -1) if h in STEEP else 1 if (no + i) % 2 else -1); S.append(tongue(p[0], p[1], up + lean, l * FLARE[k] * (.8 + .2 * flat), FHOT[k] * (1 if i == 0 else .7) - (0 if i == 0 else .3), k, ph * 1.3 + no, GROOT[k]))
        if 1 <= k <= 3 and no % 5 in (0, 2, 3) and not calm:                        # a needle of lightning shoots on out of the kink where the bolt turns away
            q = P[j]; e = q - P[j - 1]; an = math.atan2(e[1], e[0]) * .5 + side * .5 if abs(math.atan2(e[1], e[0]) - side) < math.pi else side; l = (21, 16, 25)[no % 3] * (1, 1.1, .8)[k - 1]; d = np.array([math.cos(an), math.sin(an)]); o = np.array([-d[1], d[0]]) * (1 if no % 2 else -1); N_ = [q, q + d * l * .45 + o * 2.2, q + d * l * .55 - o * .6, q + d * l]; S.append(dense(N_, [c * .5, -.4, -.6, -5.0])); core.append(dense(N_, [1.1, .3, .2, -1.2]))
    g = THIN if k == 0 else G; burnbolt(st, S, (LIVE[0], P_('#a338ec')[0], LIVE[2], LIVE[3], None) if k == 0 else cool(k - 1), g, TONES, RAG[k], no, RISE[k] * 1.2, 6 if k < 4 else 10, core=core)
    light(st, FX + END[h][0] / 2, FY + END[h][1] / 2 + 16, 30, LUM[k]); return st


# ================================================================================================ AT HER HAND
NC = 9
KNOT = (-1.3, .0, .9, 2.4, 1.6, .9, .1, -1.0, -2.3)                   # R of the ball in her palm: gathers (0, 1), the feeler leaves (2), the bolt leaves (3), it burns out
HANDG = (4.8, 3.7, 2.4, 1.1, 0)


def pull(lay, d, f, n=6):
    """embers and violet sparks that rush into her palm from the free side, never across her face"""
    r = np.random.default_rng(8); s = 1 if d.hand[0] >= FX else -1; x, y = d.hand_at(f)
    for i in range(n):
        a = -1.3 + 2.8 * (i + r.uniform(.1, .9)) / n; far, o, e, b = r.uniform(16, 26), -1.2 + 2.0 * ((i * 5) % n) / n, r.uniform(7, 11), r.uniform(.8, 1.6) * r.choice([-1, 1]); t = (f - o) / 2.4; a = a if s > 0 else math.pi - a
        if 0 <= t < 1: q = far * (1 - t) ** 1.2 + 5; e = e * (1 - .5 * t); p = lambda z, o_: (x + math.cos(a) * z - math.sin(a) * o_, y + math.sin(a) * z + math.cos(a) * o_); c = (LIVE[2], LIVE[3]) if i % 3 else (LIVE[1], hx('#d0a2ff')); lay.line([p(q + e * .45, b), p(q + e, 0)], c[0], 1); lay.line([p(q, 0), p(q + e * .45, b)], c[1], 1)


def cast(d, f):
    """0 and 1: a fire ball with a violet coat gathers in her hand; 2: the feeler goes out (the bolt pieces start here); 3: the bolt leaves the hand; then the last flames burn out on her palm"""
    st = Stage(); x, y = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = 'cast_back' if d.away else 'cast'; R = KNOT[f] - (.9 if d.near and f == 3 else 0); up = -math.pi / 2; sg = 1 if d.hand[0] >= FX else -1
    if f < 3: pull(getattr(st, lay), d, f)
    k = max(0, f - 3); grow = (.6, .85, 1.1, 1.0, 1.15, 1.1, 1.0, .85, .7)[f]; gr = (0, 0, 0, 0, 0, 0, .1, .25, .42)[f]; rise = (0, 0, 0, 0, 0, 1, 2, 4, 6)[f]; S = [np.array([[x, y - rise, R], [x + .5, y - rise - .5, R]])]
    S += [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * grow, (.2, .9, 1.2, 1.3, 1.2, .9, .4, -.4, -1.4)[f], f, p, gr, -5.4, bend=.2) for dx, a, l, p in ((3.5, .62, 18, 0), (0, .20, 23, 2.2), (-2, -.28, 12, 4))] if not d.near else [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * grow, (.1, .8, .9, .7, .6, .5, .2, -.5, -1.4)[f], f, p, gr, -5.4, bend=.2) for dx, a, l, p in ((3.5, .75, 17, 0), (.5, .42, 18, 2.2))]; C = None
    if 3 <= f < 6:                                                       # spikes of lightning that shoot forward beside the bolt
        g = f - 3; r = np.random.default_rng(21 + DIR_NO[d.name]); C = [np.array([[x, y, R - .2], [x + .5, y, R - .2]])]
        for i, (a, l) in enumerate(((.62, 21), (-.34, 30))): a += math.atan2(d.dy, d.dx) + r.uniform(-.12, .12); l *= (1, 1.12, .75)[g]; e = np.array([math.cos(a), math.sin(a)]); o = np.array([-e[1], e[0]]) * (1 if i % 2 else -1); p = np.array([x, y]); N_ = [p, p + e * l * .42 + o * 2.4, p + e * l * .54 - o * 1.0, p + e * l]; S.append(dense(N_, [1.4, -.2, -.5, -4.6])); C.append(dense(N_, [1.5, 1.0, .8, -1.2])) if g < 2 else None
    burnbolt(st, S, cool(f - 3), HANDG if f != 3 or d.near else G, (lay,) * 5 if f < 2 else TONES, (0, 0, 0, 0, .3, .6, 1.0, 1.6, 2.2)[f], 31, rise * 1.2, 6, 9, C)
    lum = (.12, .22, .30, .50, .40, .28, .18, .10, .05)[f]; light(st, x, y, (14, 18, 24, 34, 30, 26, 22, 18, 14)[f], lum); return st


# ================================================================================================ AT THE ENEMY
BODY = (14, 13, 11)                                                    # half width, half height and middle of the body that burns (px)
NH, NS, NE = 10, 9, 8
#        seed, size, forks of fire thrown out of the body: (angle, length)
HITS = ((5, 1.0, ((-2.80, 36), (-2.12, 45), (-1.42, 32), (-.70, 47), (.06, 33), (2.80, 25))), (12, 1.16, ((-3.00, 41), (-2.40, 33), (-1.80, 47), (-1.05, 35), (-.42, 46), (.34, 28))))
BLAZE = ((-8, 4, 42, .12, 0), (-16, 0, 33, -.02, 2.6), (2, 6, 27, -.14, 4.4), (15, 2, 38, .0, 1.2), (9, 5, 29, .20, 5.2), (20, -2, 27, .26, 3.5), (-20, 0, 22, -.16, 2.2), (8, -12, 24, .12, .7))      # flames that stay standing on the body: x, y, length, lean, phase. The first STAY burn on
STAY = 6


def foot(A, n=1.8):
    """a flame on its own narrow foot, so a row of them does not stand in one bowl"""
    if len(A): A[:, 2] -= n * np.clip(1 - np.linspace(0, 1, len(A)) / .20, 0, 1)
    return A


def scorch(st, seed, R, u=1.0, fade=0.0):
    """burnt earth: two flat tones, its edge runs out in crooked fingers"""
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X) / 6.28318; e = R * u * (.66 + .30 * wavp(seed, a * 7, 1.5, 7, 8) + .20 * wavp(seed + 1, a * 17, 3.5, 17, 8)) - r
    for lv, al, c in ((0, .34, '#241018'), (R * .26, .54, '#1a0b14')):
        al *= 1 - fade
        if al > .05: st.ground.alpha = al; m = cv2.medianBlur((e > lv + fade * R * .3).astype(np.uint8), 5).astype(bool); st.ground.a[m] = 0; st.ground.put(m, hx(c))
    st.ground.alpha = 1.0


def kinked(x, y, a, l, seed, f, R0, R1, jag=.13):
    """a fork of fire: hard-angled strokes, thick at the root. -> points, radii"""
    r = np.random.default_rng(seed); q = np.random.default_rng(seed * 9 + f); e = np.array([math.cos(a), math.sin(a)]); o = np.array([-e[1], e[0]]) * r.choice([-1, 1]); T_ = (0, .24 + r.uniform(-.04, .04), .42, .68 + r.uniform(-.05, .05), 1); V = (0, 1, -.35, .75, .1); P = [np.array([x, y]) + e * l * t + o * l * jag * v + q.uniform(-.7, .7, 2) * (0 < t < 1) for t, v in zip(T_, V)]; return P, [R0 + (R1 - R0) * t ** 1.7 for t in T_]


def hit(i, f):
    """the bolt bites: f = 0 in the same picture in which the bolt stands. A white-hot burst throws crooked forks of fire up and out (they also close the last gap to the bolt), the forks turn into flames, those tear off as magenta and violet rags"""
    st = Stage(); seed, big, forks = HITS[i]; x, y = FX, FY - ZB; st.mark('impact_center', FX, FY); st.mark('body_center', x, y); scorch(st, 130 + seed, 25 * big, min(1, .45 + .2 * f)); up = -math.pi / 2
    R = (6.2, 5.4, 3.0, .4, None, None, None, None, None, None)[f]; S, C = [], []; rise = (0, 0, 0, 1, 2, 4, 6.5, 9, 12, 15)[f]
    if R is not None: w = 5 * big; S.append(dense([(x - w, y + 1), (x + w, y - 1)], [R - 1.2, R - 1.2])); S.append(dense([(x, y), (x + 1.5, y - 3)], [R, R])); C.append(dense([(x - w * .6, y + 1), (x + w * .6, y)], [R * .62, R * .62])) if f < 3 else None
    if f < 2: P, q = kinked(x, y, math.pi / 2 - .1 + .25 * i, ZB + 1, seed + 70, f, 2.2, .6); S.append(dense(P, q)); C.append(dense(P, [1.6, 1.4, 1.1, 1.3, .8]))      # the last stroke goes through the body into the ground
    for j, (a, l) in enumerate(forks):
        l *= big * (.92, 1.0, 1.04, .84, .80, .72, .60, .45, 0, 0)[f]; gone = (0, 0, 0, .06, .22, .38, .54, .70, 1, 1)[f]; r = np.random.default_rng(seed * 11 + j)
        if l < 4: continue
        if f < 3:
            P, q = kinked(x, y, a, l, seed * 13 + j, f, (2.4, 2.0, 1.2)[f], -5.4); S.append(dense(P, q)); C.append(dense(P, [1.8, 1.5, 1.2, .8, -1.2])) if f < 2 else C.append(dense(P[:4], [1.3, 1.1, .8, -1.2]))
            if l > 24 * big: b = a + (.75 if j % 2 else -.75); Q, z = kinked(P[2][0], P[2][1], b, l * .42, seed * 17 + j, f, .6, -5.2); S.append(dense(Q, z)); C.append(dense(Q, [1.1, .9, .7, .2, -1.2])) if f < 2 else None
        else: e = .55; a2 = up + ((a - up + math.pi) % 6.2832 - math.pi) * (1 - .13 * (f - 2)); S.append(tongue(x + math.cos(a) * 6 * big, y + math.sin(a) * 6 - rise * .7, a2, l, (1.1, .5, -.1, -1.0, -2.2, 0, 0)[f - 3], f, r.uniform(0, 6), gone, bend=.25))
    if 1 <= f: S += [foot(tongue(FX + px * big, FY + py - (rise - 4) * .5 * (f > 6), up + ln, l * big * (0, .45, .8, 1.0, 1.0, .98, .94, .9, .87, .86)[f], (0, .8, .9, .8, .8, .8, .8, .9, 1.0, 1.6 if l > 30 else 1.1)[f], f * 4 * math.pi / NS / 1.05 - NH * 4 * math.pi / NS / 1.05, p, 0, -5.6, bend=.15), (0, .4, .7, 1.1, 1.5, 1.8)[min(f, 5)]) for px, py, l, ln, p in (BLAZE if f < 5 else BLAZE[:STAY])]
    rest = f >= 8; burnbolt(st, S, cool((0, 0, 1, 2, 3, 4, 5, 5, 2, 2)[f]) if not rest else LIVE, G if f < 6 else tuple(a_ + (b_ - a_) * min(1, (f - 5) / 3) for a_, b_ in zip(G, BURNG)), TONES, (0, 0, .3, .8, 1.2, 1.5, 1.5, 1.1, .5, .2)[f], seed, rise, 8, 10, C or None)
    sparks(st.debris, 300 + seed, 9, x, y, f, (2.2, 4.6), 1.4, fire=st.trail); L = (.58, .60, .50, .40, .32, .26, .22, .19, .17, .16)[f]; st.pool(FX, FY, 60 * big * (.86, 1, 1, .94, .86, .78, .70, .62, .56, .52)[f], (255, 128, 46), L)
    return st


BURNG = (3.9, 3.0, 1.9, .9, -.2)                                       # the tones of a small flame lie closer together


def burning(i, phase, f):
    """the enemy stands in fire and shock: flames with a violet edge lick round it, a thin violet arc jumps over the body now and then. The end: they burn out, the burnt earth fades"""
    st = Stage(); seed, big, _ = HITS[i]; st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB); end = phase.endswith('_end'); T = f if end else f % NS; k = clamp((f + 1) / NE) if end else 0; scorch(st, 130 + seed, 25 * big, 1, clamp((k - .25) / .75)); S = []; up = -math.pi / 2
    for px, py, l, ln, p in BLAZE[:STAY]:
        z = l * big * (.86 + .15 * math.sin(2 * math.pi * T / NS + p * 2)) * (1 - .45 * k); S.append(foot(tongue(FX + px * big, FY + py - 5 * k, up + ln, z, (1.7 if l > 30 else 1.1) - 2.6 * k, T * 2 * math.pi * 2 / NS / 1.05, p, 1.0 * clamp((k - .35 - .06 * (p % 2)) / .75), -5.6, bend=.15)))
    burnbolt(st, S, LIVE if k < .3 else cool(2 + 4 * k), BURNG, ('front',) * 5, 1.6 * k, seed, 8 * k, 18 if k > .4 else 7, 9)
    if (T % 9) % 4 < 2 and T % 9 < 8 and k < .4:
        n_, k_ = divmod(T % 9, 4); w, h_, zc = BODY; A_, B_ = (np.array(q, float) for q in (((-w, -3), (w * .8, -h_ - zc + 4)), ((w, -8), (-w * .7, -h_ - zc + 1)))[(n_ + i) % 2]); e = B_ - A_; o = np.array([-e[1], e[0]]) / np.hypot(*e) * (1 if (n_ + i) % 2 else -1); r = np.random.default_rng(seed * 5 + n_ * 3 + k_)
        Q = [np.array([FX, FY]) + A_ + e * t + o * (v + (r.uniform(-.8, .8) if 0 < t < 1 else 0)) for t, v in ((0, 0), (.20, 4.6), (.34, -1.8), (.58, 4.0), (.70, -3.4), (1, 0))]; fork = [Q[3], Q[3] + o * 4 + e * .10, Q[3] + o * 5 + e * .26]
        volt(st.front, [([tuple(p_) for p_ in Q], 0)] + ([([tuple(p_) for p_ in fork], 1)] if k_ == 0 else []), .9 if k_ == 0 else .6, P_('#24104f', '#7c3ae8', '#d0a2ff', '#ffffff'), halo=(.3, 1.2, 2.1), end=.4, seed=seed)
    lum = .16 * (1 - k) * (1 + .10 * math.sin(2 * math.pi * T / NS * 3)); st.pool(FX, FY, 31 * big, (255, 128, 46), lum) if lum > .02 else None; return st


# ================================================================================================ NOBODY THERE
NM = 10


def miss(d, f):
    """no enemy in reach: the bolt drives into the ground at the end of its way and runs on over it along the cast, a crooked burning crack with two side arms; small flames stand up on it and burn out"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - 2); r = np.random.default_rng(60 + DIR_NO[d.name]); sw = 1 if DIR_NO[d.name] % 2 else -1; far = 62; V = [(0, 0), (13, 7 * sw), (20, -3 * sw), (36, 6 * sw), (44, -4 * sw), (far, 1 * sw)]; V = [(u + (r.uniform(-1.5, 1.5) if 0 < u < far else 0), v) for u, v in V]
    ARMS = [[V[1], (22, 17 * sw), (27, 14 * sw), (40, 27 * sw)], [V[4], (52, -13 * sw), (55, -10 * sw), (66, -19 * sw)]]; u1 = (.62, 1)[min(f, 1)] * far; k = max(0, f - 1); fade = clamp((f - 4) / 5.5); up = -math.pi / 2
    def cut(L, m): return [p for p in L if p[0] <= m] or [L[0]]
    g = Stage().ground; Z = np.zeros((H, W), np.uint8)
    for L, w in [(V, 3)] + [(a, 2) for a in ARMS]: q = np.int32([np.round(d.P(*p)) for p in cut(L, (.30, .72, .94, 1.1)[min(f, 3)] * far)]); cv2.polylines(Z, [q], False, 1, w) if len(q) > 1 else None
    cv2.ellipse(Z, (FX, FY), (9, 6), 0, 0, 360, 1, -1); st.ground.alpha = .50 * (1 - fade)
    if fade < .95: st.ground.put(cv2.medianBlur(Z, 3).astype(bool), hx('#1a0b14'))
    st.ground.alpha = 1.0; S, C = [], []; w = (1.1, .9, .4, -.4, -1.4)[f] if f < 5 else None; u0 = (0, 0, .06, .24, .50, 1)[min(f, 5)] * far
    if w is not None:
        for j, L in enumerate([V] + ARMS):
            P = [d.P(*p) for p in L if u0 <= p[0] <= u1]
            if len(P) > 1: t = np.linspace(0, 1, len(P)); m = w - (.6 if j else 0); S.append(dense(P, m + (-5 - m) * t ** 2.4)); C.append(dense(P, (1.6 if not j else 1.2) * (1, .9, .7)[f] * (1 - t ** 3) - 1.2 * t ** 3)) if f < 3 else None
        if f < 3: S.append(dense([(FX - 4, FY - 2), (FX + 4, FY - 2)], [(2.4, 1.8, .4)[f]] * 2)); C.append(dense([(FX - 2, FY - 2), (FX + 2, FY - 2)], [(2.4, 1.8, .6)[f]] * 2))
    for j, (u, v, l, ph) in enumerate(((1, 0, 27, 0), (14, 6 * sw, 18, 2), (31, 18 * sw, 21, 3.4), (35, 5 * sw, 30, 5), (48, -2 * sw, 16, 1.2), (60, -14 * sw, 20, 4.2))):
        a = f - .4 - u / 46
        if a <= 0 or u > u1 + 4: continue
        px, py = d.P(u, v); S.append(tongue(px, py, up + (.22 if j % 3 else -.20), l * min(1, .45 + .35 * a) * (1 - .06 * max(0, a - 4)), 1.0 - .28 * max(0, a - 2) ** 1.3, f, ph, clamp((a - 3.4 - .4 * (j % 3)) / 5), -5.6, bend=.2))
    burnbolt(st, S, cool(f - 1), HANDG if f < 4 else BURNG, TONES, (0, 0, .2, .4, .6, .8, 1.0, 1.3, 1.6, 2.0)[f], 44, max(0, f - 3) * 2.0, 7, 9, C or None); sparks(st.debris, 340, 7, FX, FY - 2, f, (1.8, 3.8), 1.4, fire=st.trail)
    L = (.46, .50, .42, .34, .28, .22, .16, .10, .05, 0)[f]; x, y = d.P(14); st.pool(x, y, 46, (255, 128, 46), L) if L else None; return st


# ================================================================================================ ALL PARTS
PH = {'cast': (NC, 50, False), **{p: (NB, 50, False, 'any') for p in PARTS}, 'miss': (NM, 50, False)}
for _i in range(2): PH.update({f'hit_{_i + 1}': (NH, 50, False, 'any'), f'burn_{_i + 1}': (NS, 50, True, 'any'), f'burn_{_i + 1}_end': (NE, 50, False, 'any')})
VIEW = {'forward': ((292, 250), lambda dn: (round(146 - DIRS[dn][0] * 100), round(138 - DIRS[dn][1] * 74)))}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'arc', 'body': 'cast_hold'}}


def draw(anim, d, phase, f):
    if anim == 'area':
        if phase == 'cast': return area_cast(d, f)
        if phase == 'ring': return area_ring(d, f)
        if phase == 'bolt': return area_bolt(d, f)
    q = heading(phase)
    if q: return bolt(*q, f)
    if phase == 'cast': return cast(d, f)
    if phase == 'miss': return miss(d, f)
    i = int(phase.split('_')[1]) - 1; return hit(i, f) if phase.startswith('hit') else burning(i, phase, f)


# the preview: first enemy along the cast (distance, sideways), the second one at another angle (screen px from the first)
FOES = {'E': ((100, 0), (46, 46)), 'W': ((100, 0), (-46, 46)), 'N': ((96, 0), (66, 4)), 'S': ((92, 6), (-64, -14)), 'NE': ((104, 0), (54, 34)), 'NW': ((104, 0), (-54, 34)), 'SE': ((98, 0), (62, -26)), 'SW': ((98, 0), (-62, -26))}
GO, HOP = 100, 150                                                     # ms: the feeler leaves the hand; from one enemy to the next


def foes(d): (u, v), (a, b) = FOES[d.name]; x, y = d.P(u, v); p = (round(x - FX), round(y - FY)); return [p, (p[0] + a, p[1] + b)]
def ends(a, b, side=0):
    """where the last piece of a bolt from a to b really ends"""
    q = walk(*a, *b, side); return (q[-1][1] + END[q[-1][0]][0], q[-1][2] + END[q[-1][0]][1]) if q else a


def way(d, P):
    """-> [(from, to, ms, side)]: the bolt to the first enemy (it swings away from her body), then the leap in two legs over a point LEAP px above the middle; every leg starts where the last piece before it ended"""
    a = (d.hand[0] - FX, d.hand[1] - FY); b = (P[0][0], P[0][1] - ZB); s = away(a, b); L = [(a, b, GO, s)]; e = ends(a, b, s); c = (P[1][0], P[1][1] - ZB); top = (round((e[0] + c[0]) / 2), round((e[1] + c[1]) / 2 - LEAP)); return L + [(e, top, GO + HOP, 0), (ends(e, top), c, GO + HOP, 0)]


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    P = foes(d); t = (GO + 50, GO + HOP + 50); C = [{'part': 'cast', 'at': 0}] + [c for a, b, ms, s in way(d, P) for c in clips_for(a, b, at=ms, side=s)]; E = []
    for i, (p, z) in enumerate(zip(P, t)): a = z + NH * 50; b = a + NS * 50; C += [{'part': f'hit_{i + 1}', 'at': z, 'pos': p, 'any': True}, {'part': f'burn_{i + 1}', 'at': a, 'until': b, 'pos': p, 'any': True}, {'part': f'burn_{i + 1}_end', 'at': b, 'pos': p, 'any': True}]
    for j, p in enumerate(P): E += [{'png': f'enemies/slime/frame_{(j * 2 + q) % 6:03d}.png', 'pos': p, 'at': q * 130, 'until': q * 130 + 130} for q in range(16)]
    return {'len': 1900, 'moments': [50, 100, 150, 200, 250, 300, 400, 550, 900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (750, 'idle')], 'sprites': E, 'clips': C}


TONE_NOTE = 'the five tones of the burning bolt lie on five layers (trail, projectile, cast, front, impact). Draw the same layer of ALL pieces, of the hand and of the burst before the next layer, as the order numbers say: then no joint can be seen'


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    q = heading(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'feeler'), (1, 'strike')], 'note': TONE_NOTE}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(2, 'release', {'starts_part': 'bolt pieces from the anchor emission to the enemy, or to the end of the reach if nobody is there'}), (3, 'strike')], 'max_range_px': REACH, 'max_jump_px': JUMP, 'jumps': 1, 'jump_delay_ms': HOP, 'jump_rises_px': LEAP, 'note': f'the bolt from her hand is laid with walk(..., side=away(hand, target)) (arc.py), so it swings away from her body and starts with shape b when the side is -1; the leap keeps side 0. The leap to the second enemy is laid in two legs: from the end of the last piece of the first bolt to a point {LEAP} px above the middle of the way, and from there to the enemy. ' + TONE_NOTE}
    if phase == 'miss': return {'origin': 'impact_center', 'next': None, 'events': [(0, 'ground_contact'), (9, 'ground_clear')], 'note': 'nobody in reach: lay the bolt from the hand to the end of the reach (or to a wall), put this part exactly on the end of its last piece and start it one frame (50 ms) after the pieces'}
    i = phase.split('_')[1]; end = phase.endswith('_end'); big = HITS[int(i) - 1][1]; foot = {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': round(25 * big), 'radius_y_px': round(25 * big * K)}
    if phase.startswith('hit'): return {'origin': 'impact_center', 'next': f'burn_{i}', 'events': [(0, 'first_contact'), (0, 'impact'), (0, 'damage_pulse')], 'ground_footprint': foot, 'collision': None, 'aim_at': 'body_center', 'note': 'single target. Start it one frame (50 ms) after the pieces of the bolt that ends here. ' + TONE_NOTE}
    return {'origin': 'impact_center', 'next': None if end else f'burn_{i}_end', 'events': [(NE - 1, 'ground_clear')] if end else [], 'ground_footprint': foot, 'made_for_body_px': [BODY[0] * 2, BODY[1] * 2], 'note': 'only a picture on the burning and shocked enemy: it follows the enemy'}


# ================================================================================================ AREA: A RING OF BURNING LIGHTNING ROUND HER
# The game (cast_area, mayhem_wave.gd): two pulses centred on her, 150 ms apart, radius 33 then 66. Her pose cast_area: the arm goes up (0-3) and comes down on frame 4 (222 ms).
# Story (as in the original): a fire ball with a violet coat grows in the hand she raises; when the arm comes down a thin burning thread leaves her palm to her open side and
# becomes a burning bolt that strikes the ground beside her; from there the fire runs round her as a ring of burning lightning (33), then bursts out to the edge of the area (66):
# uneven burning stretches, thick where the bolt struck, thin and broken elsewhere, flames standing out of them; between them burnt earth. It burns down to torn embers and threads of smoke.
import L as area_L
area_THRUST, area_RAISE, area_RAISE1 = area_L.area_THRUST, area_L.area_RAISE, area_L.area_RAISE1
area_R, area_NR, area_NBO = 66, 24, 8
area_RR = (33, 33, 34, 47, 58, 65, 68, 69) + (70,) * 16                 # ground px: the ring runs round at 33 (0-2), bursts out to the edge on the game's second pulse (3-6)
area_RUN = (.36, .72, 1.0) + (1.0,) * 21                                # how far round it has run, as a share of each half
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'bolt': (area_NBO, 50, False), 'ring': (area_NR, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'fire_ring', 'body': 'cast_hold'}
VIEW['area'] = ((330, 260), lambda dn: (165, 150))
area_THREAD = (1.3, .9, .4, -.2, None)                                  # the tones of the thread that leaves her palm: 3 - 4 px wide
area_BAND = (4.4, 3.4, 2.1, .9, 0)                                      # the tones of the ring: narrower than the forward bolt
area_BOLT = (3.2, 2.5, 1.5, .6, -.1)                                    # the tones of the bolt beside her: narrower still


class area_Up:
    """her direction, but with the hand raised (frames 0 - 3 of cast_area)"""
    def __init__(s, d, p): s._d = d; s.hand = p
    def __getattr__(s, k): return getattr(s._d, k)
    def hand_at(s, i): return s.hand


def area_cast(d, f):
    """0-3 embers rush into the hand she raises, a small fire ball with a violet coat grows in it; 4 her arm comes down and the thread leaves the palm (part bolt), the ball flares; 5-8 it burns out.
    Its flames are short and lean away from her, so nothing stands over her head"""
    up = -math.pi / 2; q = (area_RAISE1 if f < 2 else area_RAISE)[d.name] if f < 4 else (d.hand[0] - FX, d.hand[1] - FY); x, y = FX + q[0], FY + q[1]; sg = 1 if q[0] >= 0 else -1
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = 'cast_back' if d.away else 'cast'
    if f < 3: pull(getattr(st, lay), area_Up(d, (x, y)), f)
    R = (-1.3, .0, .9, 1.3, .6, -.6, -1.6, -2.6, -3.6)[f]; grow = (.6, .8, .95, 1.0, .7, .5, .35, .2, .1)[f] * (.55 if d.dy < -.3 else .8); gr = (0, 0, 0, 0, 0, .1, .25, .42, .6)[f]; rise = (0, 0, 0, 0, 0, 1, 2, 4, 6)[f]
    S = [np.array([[x, y - rise, R], [x + .5, y - rise - .5, R]])] + [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * grow, (.2, .9, 1.2, 1.3, 1.3, 1.0, .5, -.3, -1.3)[f], f, ph, gr, -5.4, bend=.2) for dx, a, l, ph in ((3, .70, 16, 0), (0, .35, 20, 2.2), (-2, -.1, 10, 4))]
    burnbolt(st, S, cool(max(0, f - 4)), HANDG, (lay,) * 5, (0, 0, 0, 0, .3, .6, 1.0, 1.6, 2.2)[f], 31, rise * 1.2, 6, 9)
    light(st, x, y, (12, 15, 18, 20, 20, 16, 12, 10, 8)[f], (.10, .16, .20, .24, .24, .14, .07, .03, 0)[f]); return st


@lru_cache(None)
def area_route(dn):
    """-> (angle of the spot where the bolt strikes the ground, the way of its band [lead, kink, kink, spot], her palm), all relative to her feet.
    The thread runs 17 px from her palm out to her OPEN side and down; the band starts there and strikes the ground at radius 33 on that side, as near to where she points as it can while every part of it stays 13 px off her body (its glow 6 px)"""
    d = Dir(dn); h = np.array([d.hand[0] - FX, d.hand[1] - FY], float); s = 1 if h[0] >= 0 else -1; lead = h + np.array([s * 15.0, 8.0]); g = math.atan2(d.dy / K, d.dx); box = (-10, -48, 10, 3); best = None
    for da in sorted(range(-180, 181, 10), key=abs):
        a = g + math.radians(da); L = np.array([math.cos(a) * 33, math.sin(a) * 33 * K])
        if L[0] * s < 6: continue
        e = L - lead; n = np.array([-e[1], e[0]]) / (np.hypot(*e) + 1e-6) * s; P = [lead, lead + e * .38 + n * 3.5, lead + e * .70 - n * 3.0, L]
        Q = [(lerp(p[0], q[0], t), lerp(p[1], q[1], t)) for p, q in zip(P, P[1:]) for t in np.linspace(0, 1, 9)]; c = min(max(box[0] - x, x - box[2], box[1] - y, y - box[3]) for x, y in Q)
        if c >= 13: return a, tuple(map(tuple, P)), tuple(h)
        if best is None or c > best[0]: best = (c, a, tuple(map(tuple, P)), tuple(h))
    return best[1:]


def area_bolt(d, f):
    """0 a thin feeler runs from her palm along the whole way; 1-2 the band of the bolt stands (the first 17 px from the palm stay a thread of 3 - 4 px); 3-7 it cools and tears off"""
    a0, P, h = area_route(d.name); st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); hand = (FX + h[0], FY + h[1]); Q = [(FX + x, FY + y) for x, y in P]; tl = 'cast_back' if d.away else 'cast'
    thr = (.5, .6, .4, 0, -.5, -1.0, None, None)[f]; core = (None, .6, .5, 0, -.7, -1.5, -2.4, -3.3)[f]; pal = cool(max(0, f - 2) * 1.5); sd = 13 + DIR_NO[d.name]
    if thr is not None: burnbolt(st, [dense([hand, Q[0]], [thr, thr])], pal, area_THREAD, (tl,) * 5, 0, sd, 0, 3, 9)
    if core is None: burnbolt(st, [dense(Q, [.4] * 4)], LIVE, area_THREAD, ('front',) * 5, 0, sd, 0, 3, 9)
    else: burnbolt(st, [dense(Q, [core - 1.0, core, core + .2, core - .2])], pal, area_BOLT, ('front',) * 5, (0, 0, 0, .3, .8, 1.5, 2.3, 3.2)[f], sd, f * 1.5, 7, 9)
    light(st, *Q[-1], 24, (.22, .32, .28, .22, .16, .10, .05, .02)[f]); return st


def area_loop(a0, R, seed=5):
    """the crooked ring at radius R, starting at the angle a0: -> two halves (points, angle from a0 of each point), one running each way round. Hard corners, as a bolt"""
    out = []
    for sg in (1, -1):
        P, T = [], []
        for i in range(26 // 2 + 1):
            for half in ((0, .5) if i < 13 else (0,)):
                t = (i + half) / 26 * 2 * math.pi; j = int(i * 2 + half * 2) * (1 if sg > 0 else 7) + 3; q = np.random.default_rng(seed * 31 + j)
                rr = R * (1 + (.07 * q.uniform(-1, 1) if half == 0 else .15 * q.choice([-1, 1]) * q.uniform(.5, 1))) if 0 < t < math.pi else R; a = a0 + sg * t
                P.append((FX + math.cos(a) * rr, FY + math.sin(a) * rr * K)); T.append(t)
        out.append((P, np.array(T), sg))
    return out


def area_runs(m):
    """-> [(start, end)] of the runs of True in m"""
    d = np.diff(np.r_[0, m.astype(np.int8), 0]); return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def area_heat(T, sg, sd):
    """how strongly the ring burns at the angle T from where the bolt struck (each half sg its own): thick there, elsewhere uneven stretches with gaps"""
    T = np.asarray(T, float); return np.maximum(1.15 * np.exp(-(T / .55) ** 2), .40 + .26 * np.sin(4.3 * T + sd + 2 * sg) + .20 * np.sin(9.1 * T + 2 * sd - sg) + .08 * np.sin(17 * T + sd))


def area_her(x, y): return (np.abs(x - FX) < 19) & (y > FY - 58) & (y < FY + 6)


def area_ringdraw(st, dn, f):
    """frame f of the ring: uneven stretches of burning lightning (thin core, amber body, violet coat) with flames standing out of them, gaps of burnt earth between; at the end torn embers and threads of smoke"""
    a0 = area_route(dn)[0]; R = area_RR[f]; run = area_RUN[f] * math.pi; sd = 7 + DIR_NO[dn]; up = -math.pi / 2
    core = (1.0, 1.1, .9, 1.2, 1.0, .7, .4, .1, -.2, -.6, -1.1, -1.6, -2.2, -2.9) + (None,) * 10
    rag = (.2, .2, .25, .3, .35, .4, .45, .5, .6, .7, .8, .9, 1.1, 1.4, 1.8, 2.4, 3.0) + (0,) * 7; lift = max(0, f - 6) * 1.6; pal = cool(max(0, f - 6) * .7)
    S = []                                                              # (stroke, base y): far strokes go to the layer behind her, near ones before her
    if core[f] is not None:
        for P, T, sg in area_loop(a0, R):
            P = np.array(P); h = area_heat(T, sg, sd); keep = (T <= run + 1e-6) & (h > .36 + .02 * max(0, f - 8))
            for far in (True, False):
                for i0, i1 in area_runs(keep & ((P[:, 1] < FY) == far)):
                    if i1 - i0 < 2: continue
                    Rr = core[f] + 3.2 * (h[i0:i1] - .72) + (1.2 * np.clip(1 - (T[i1 - 1] - T[i0:i1]) / .5, 0, 1) if f < 3 else 0); Rr[[0, -1]] -= 1.4      # every stretch tapers off at its ends
                    S.append((dense(P[i0:i1], Rr), far))
        fl = (0, .30, .55, .55, .75, .95, 1.0, 1.0, 1.0, .96, .9, .82, .7, .55, .38, .2, .05)[f]; r = np.random.default_rng(sd)
        for i in range(34):                                             # flames out of the stretches, every one of another height; none rises onto her
            t = (i + r.uniform(-.3, .3)) / 34 * 2 * math.pi; rel = min(t, 2 * math.pi - t); hh = float(area_heat(rel, 1 if t < math.pi else -1, sd)); a = a0 + t
            if rel > run or hh < .50 or fl <= 0: continue
            x, y = FX + math.cos(a) * R, FY + math.sin(a) * R * K; l = (21 + 26 * (hh - .50)) * (1, .58, .86, .46, .95, .7)[i % 6] * fl * (1 + .18 * math.sin(f * .9 + i * 1.7)); near = y >= FY
            if near and abs(x - FX) < 26: l = min(l, y - FY - 10)
            if not near and abs(x - FX) < 30: continue
            if l >= 4: S.append((foot(tongue(x, y, up + .38 * math.cos(a) + r.uniform(-.15, .15), l, (-.1, -.6, -1.0, -.4, -1.3)[i % 5] + (.3 if f < 8 else 0) - .15 * max(0, f - 10), f, r.uniform(0, 6), clamp((f - 11) / 5), -4.9, bend=.35), .8), not near))
    if S:
        her = area_her(_gx, _gy)
        def hole(A): return (np.abs(A[:, 0] - FX) < 25) & (A[:, 1] > FY - 66) & (A[:, 1] < FY)      # behind her the ring is broken off, so its coat ends round and 6 px off her
        Sb = [A[i0:i1] for A, far in S if far for i0, i1 in area_runs(~hole(A)) if i1 - i0 > 1]; Sf = [A for A, far in S if not far]
        for lay, keep, SS in (('back', ~her, Sb), ('front', np.ones_like(her), Sf)):
            if not SS: continue
            st2 = Stage(); thin = max(.45, 1 - .11 * max(0, f - 8)); burnbolt(st2, SS, pal, tuple(e * thin for e in area_BAND), (lay,) * 5, rag[f], sd, lift, 4, 9); L_ = getattr(st2, lay); L_.a[~keep] = 0; m = L_.a[..., 3] > 0      # late on the coat thins: torn embers, no dark lumps
            if m.any(): getattr(st, lay).put(m, L_.a[..., :3][m])
    if f >= 9:                                                          # torn embers that drift up, and short threads of smoke
        r = np.random.default_rng(sd * 3)
        for i in range(40):
            t = r.uniform(0, 2 * math.pi); rel = min(t, 2 * math.pi - t); hh = float(area_heat(rel, 1 if t < math.pi else -1, sd)); age = f - 9 - r.uniform(0, 4)
            if hh < .5 or not 0 <= age < 8: continue
            a = a0 + t; x, y = FX + math.cos(a) * R + r.uniform(-3, 3), FY + math.sin(a) * R * K - 2; vx = r.uniform(-.5, .5); x1, y1 = x + vx * age, y - 1.7 * age - r.uniform(0, 4)
            if area_her(x1, y1): continue
            lay = st.front if y >= FY else st.back; c = LIVE[3] if age < 2 else LIVE[2] if age < 4 else hx('#d03c50') if age < 6 else hx('#8a2a90')
            if age < 7: lay.line([(x1, y1), (x1 + vx * 1.5, y1 - 1.6)], c, 1)
        for i in range(16):
            t = r.uniform(0, 2 * math.pi); rel = min(t, 2 * math.pi - t); hh = float(area_heat(rel, 1 if t < math.pi else -1, sd)); age = f - 11 - r.uniform(0, 3)
            if hh < .6 or not 0 <= age < 9: continue
            a = a0 + t; x, y = FX + math.cos(a) * R, FY + math.sin(a) * R * K - 3 - 2.0 * age; ph = r.uniform(0, 6); Pq = [(x + 1.6 * math.sin(ph + j * 1.2 + age * .5), y - j * 2.4) for j in range(4)]
            if any(area_her(px, py) for px, py in Pq): continue
            lay = st.front if y + 3 + 2 * age >= FY else st.back; lay.alpha = .55 * (1 - age / 9); lay.line(Pq, hx('#6a5372'), 1); lay.alpha = 1.0
    fade = clamp((f - 14) / 9.5)
    if f >= 1 and fade < .95:                                           # the burnt ring on the ground, it shows in the gaps
        X, Y = _gx - FX, (_gy - FY) / K; rr = np.hypot(X, Y); a = np.arctan2(Y, X); rel = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi); e = 3.2 + 2.2 * wavp(sd, a / 6.283 * 9, 1.5, 9, 8) - np.abs(rr - R * (1 + .04 * np.sin(5 * a)))
        hh = area_heat(rel, 1, sd); m = (e - 6.0 * (hh < .34) - 2.0 * wavp(sd + 3, a / 6.283 * 23, 1, 9, 8) > 0) & (rel <= run) & (rr > 22); st.ground.alpha = .34 * (1 - fade); st.ground.put(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), hx('#241018')); st.ground.alpha = 1.0
    k = (.20, .30, .30, .40, .36, .30, .26, .22, .20, .18, .16, .14, .12, .10, .08, .06, .04, .02) + (0,) * 6
    if k[f] > 0:
        for i in range(12):
            t = i / 12 * 2 * math.pi; a = a0 + t; rel = min(t, 2 * math.pi - t)
            if rel <= run and area_heat(rel, 1 if t < math.pi else -1, sd) > .55: st.pool(FX + math.cos(a) * R, FY + math.sin(a) * R * K, 18 + 8 * min(1, R / 70), (255, 128, 46), k[f])


def area_ring(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); area_ringdraw(st, d.name, f); return st


def area_foes(d):
    """preview: four enemies round her, 46 - 58 px out, none behind her on screen"""
    a0 = area_route(d.name)[0]; out = []
    for da, r in ((40, 50), (130, 56), (-60, 48), (-150, 58), (85, 46), (-105, 52), (180, 54), (0, 50)):
        a = a0 + math.radians(da); p = (round(math.cos(a) * r), round(math.sin(a) * r * K))
        if not (abs(p[0]) < 32 and -62 < p[1] < 14) and all(math.dist(p, q) > 26 for q in out): out.append(p)
        if len(out) == 4: break
    return out


def area_timeline(d):
    P = area_foes(d); T = []
    for p in P: rg = math.hypot(p[0], p[1] / K); T.append(272 + 50 * next((i for i, R in enumerate(area_RR) if R >= rg - 4), 5))
    return {'len': 2200, 'moments': [50, 150, 222, 272, 322, 372, 422, 522, 750, 1000, 1300], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1000, 'idle')], 'sprites': area_L.slimes(P, T, 17),
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'bolt', 'at': 222}, {'part': 'ring', 'at': 272}]}


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (4, 'release', {'starts_part': 'bolt (same direction) at her feet'}), (5, 'strike')],
                                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 start bolt, one frame later (272 ms) ring, both at her feet. ' + TONE_NOTE}
    if phase == 'bolt': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'feeler'), (1, 'strike'), (area_NBO - 1, 'gone')], 'strikes_ground_px': [round(v) for v in area_route(d.name)[1][-1]],
                                'note': 'start it with frame 4 of cast (222 ms). A thread of 3 - 4 px runs from her palm 17 px out to her open side, then the band strikes the ground at radius 33 on that side, 13 px off her body; the ring starts there'}
    return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'ground_contact'), (0, 'damage_pulse', {'ring_radius_px': 33}), (3, 'damage_pulse', {'ring_radius_px': area_R}), (6, 'full_reach'), (area_NR - 1, 'ground_clear')], 'ground_footprint': oval,
            'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': list(range(0, 12))},
            'note': 'start it at 272 ms (one frame after bolt); it starts where the bolt strikes, so it is drawn for each direction. Frame 0 = the first pulse (33 px), frame 3 = the second (66 px), as in the game 150 ms apart; the game hurts first at 100 ms. Burning enemies: play the game\'s own burn_loop reaction, this set draws nothing on them. Nothing is drawn within 22 px of her feet, nothing on her: the far half is broken off round her silhouette'}
