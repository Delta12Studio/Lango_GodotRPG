"""FFL - Blazing Arc. Tier 3: a river of plasma. A sun of fire with violet crescents turning round it blazes up in her hand, a fat burning feeler leaps to the enemy, then the river stands: a crooked white-gold core in a thick amber body with a violet coat, tall flames and violet needles of lightning shoot out of it.
Whatever it touches swells and BLASTS: the husk splits in two blazing halves with a tree of lightning standing in the gap, a ring of fire runs out over the ground (34 px, the game's blast), burning gobs are thrown on arcs. It burns its own branches into the earth; they glow and cool.
From the original: that story and its colours (indigo rim, violet coat, amber, gold, white), the split husk, the lightning tree, the gobs, the scar of branches. Same brush and same joints as FL (read the top of FL.py), but everything thicker, taller and longer alive."""
from dirs import *
from fire8 import wavp, cyc
from arc import PARTS, END, STEP, heading, walk, clips_for, away
from LLL import P_, volt, fork, VOLT, Roots, Zap, closed
from FL import dense, burnbolt, tongue, sparks, kinked, foot, scorch, LIVE, COOL, BURNG, HANDG
from L import swing, free
from poses import load as pose

ID, NAME, TIER = 'FFL', 'Blazing Arc', 3
DIR_NO = {n: i for i, n in enumerate(DIRS)}
REACH, JUMP, ZB, LEAP = 168, 64, 10, 30                                # px: first enemy (96 x 1.75), jump to the next one, height of the point of a body the bolt hits, how high the jump rises over the straight line
BLAST, MISS_R = 34, 58                                                 # px: the game's fire blast at every enemy; the area wave of a miss
TONES = ('trail', 'projectile', 'cast', 'front', 'impact')              # indigo rim, violet coat, amber body, gold, white core
G = (7.4, 5.8, 3.7, 1.7, 0)                                            # how far each tone reaches beyond the core (FL: 6.3, 4.9, 3.0, 1.3)
cool = lambda k: COOL[int(clamp(k, 0, len(COOL) - 1))]
STAYG = (3.0, 2.1, 1.2, .3, -.8)                                       # the tones of the small fires that stay lie close together: orange up to the tip, a thin dark edge
HF = P_('#ffe680', '#ffc83a', '#ff7a1c', '#e8402c', '#a8243c', '#5e1832')      # glowing cracks, hot to cold
EMB = (LIVE, COOL[3], P_('#2a0f36', '#9a2a7a', '#f4522a', '#ffa22c', '#ffe07a'), P_('#2e0e28', '#a8243c', '#e8402c', '#ff7a24', '#ffc23c'), P_('#2a0c1e', '#8e1e34', '#c8302c', '#f05a24', '#ff9c2c'), P_('#240a1a', '#6e1a2c', '#a8243c', '#d83c28', '#ff7a24'))
STAYC = P_('#2e0e28', '#c8302c', '#ff7a1c', '#ffc83a', '#fff0b4')      # the small fires that stay: plain fire with a dark maroon edge, as in the original
ember = lambda k: EMB[int(clamp(k, 0, len(EMB) - 1))]                  # like the original the fire cools to crimson and dark red, not to violet


def env(n): return np.sin(np.pi * np.linspace(0, 1, n)) ** .5      # 0 at both ends of a piece: whatever moves the body leaves the joints alone


# ================================================================================================ THE PIECES OF THE BOLT
JW = .72                                                               # thickness at the joints (the kinks swell to 1.3 and more): a little slimmer where the river leaves her hand
NARROW, OPEN = 17, 24                                                  # px from her hand: the first piece is a narrow hot stream up to NARROW and has opened into the full river by OPEN
LEADG = (1.4, 1.0, .65, .3, -.2)                                       # the stream: 3-4 px wide, gold in the middle
LEADR = (.3, .55, .55, .5, .45, .35, .2, -.2, -.8, -1.6, -3, -9)
LEAD = [p.replace('bolt', 'lead') for p in PARTS]                      # the first piece of the river from her hand, one for every piece
def lead_of(phase): return heading(phase.replace('lead', 'bolt')) if phase in LEAD else None
NB = 12                                                                # 0 the feeler, 1 and 2 the river stands, 3 to 6 it burns, 7 to 11 rags
CORE = (.55, 2.5, 2.3, 1.9, 1.4, .8, .1, -.8, -1.8, -3.0, -4.3, -5.7)    # R along the bolt
RAG = (0, 0, .15, .45, .9, 1.4, 2.0, 2.8, 3.6, 4.4, 5.0, 5.6)            # how far it is torn
RISE = (0, 0, 0, .4, 1.1, 2.2, 3.6, 5.4, 7.6, 10.0, 12.6, 15.4)          # px the burning air has climbed
FLARE = (0, .55, .95, 1.2, 1.35, 1.38, 1.3, 1.15, .98, .8, .62, .45)       # length of the flames on it
FHOT = (0, 1.0, 1.25, 1.2, 1.05, .75, .25, -.4, -1.2, -2.0, -2.9, -3.8)    # and their heat at the root
GROOT = (0, 0, 0, 0, 0, 0, .06, .16, .28, .40, .54, .70)
CI = (0, 0, 0, 1, 2, 3, 3, 4, 5, 6, 7, 7)                                # which colours of COOL
LUM = (0, .22, .21, .18, .14, .10, .06, .03, 0, 0, 0, 0)
THIN = (4.0, 2.9, 1.4, 0, None)                                        # the feeler: tones closer together, no white yet
STEEP = (3, 4, 5, 11, 12, 13)                                          # on these headings the flames lean to the side the piece bends to: the first piece bends away from her body
CALM = (3, 4, 5, 6)                                                    # on these headings (both shapes) a piece can be the second one of a cast toward the viewer and run back beside her boots: small kink, no needle, one short upright flame
FL_ = ((.32, 31, 0), (.70, 20, 1), (.50, 38, 2), (.86, 24, 3), (.40, 18, 4), (.62, 29, 5), (.44, 22, 6))      # flames on the bolt: place, length, phase; never near the start of a piece (the first one starts in her hand)


def spine(h, v, k):
    """the crooked way of piece h, shape v: hard kinks in its middle, straight through the joints -> points, thickness (1 at the joints), angle of the kink's outer side, number of the kink"""
    r = np.random.default_rng(h * 41 + v * 733 + 11); q = np.random.default_rng(h * 41 + v * 733 + k * 5 + 60); e = np.array(END[h], float); n = np.array([-e[1], e[0]]); s = 1 if v == 0 else -1; kind = (h * 5 + v * 3 + h // 4) % 4
    u = r.uniform(.30, .44) if v == 0 else r.uniform(.56, .72); o = r.uniform(.26, .38) * (.3 if h in CALM else 1)
    if kind == 1: K_ = [(u - .02, o * .35, .8), (u + .12, o * 1.1, 1.35)] if v == 0 else [(u - .12, o * 1.1, 1.35), (u + .02, o * .35, .8)]
    elif kind == 3: K_ = [(u, o, 1.3), (u + .26, -.10, .7)] if v == 0 else [(u - .26, -.10, .7), (u, o, 1.3)]
    else: K_ = [(u, o, 1.4)]
    live = 1 if 0 < k < 5 else 0; P = [np.zeros(2)] + [e * a + n * s * b + q.uniform(-.6, .6, 2) * live for a, b, _ in K_] + [e]; R = [JW] + [c for *_, c in K_] + [JW]
    return np.array(P) + [FX, FY], np.array(R), math.atan2(*(n * s)[::-1]), max(range(len(K_)), key=lambda i: abs(K_[i][1])) + 1


def bolt(h, v, k, first=False):
    """0 the feeler, 1 and 2 the river stands, 3 to 6 it burns, 7 it falls apart into embers that rise, cool and go out. first: the piece that leaves her hand, see taper()"""
    st = Stage(); st.mark('bolt_start', FX, FY); st.mark('bolt_end', FX + END[h][0], FY + END[h][1]); no = h * 2 + v
    if k >= 8: ashes(st, h, v, k, first); return st
    P, w, side, j = spine(h, v, k); r = np.random.default_rng(no * 97 + 5); c = CORE[k]; die = clamp((k - 2) / 4)
    R = c * w if c > 0 else c + (w - 1) * .8; A = dense(P, R); t = np.linspace(0, 1, len(A)); e = env(len(A)); a, b = r.uniform(0, 6.28, 2); n = (.6 * np.sin(6.28 * 1.4 * t + a + .35 * k) + .4 * np.sin(6.28 * 2.7 * t + b - .5 * k)) * e; A[:, 2] += n * 1.5 * die
    core = None
    if 0 < k <= 4:
        A[:, 2] += 1.1 * np.sin(np.pi * t) * np.sin(6.28 * 1.7 * t + a + .8 * k)      # the body is lumpy, at the joints always the same
        z = np.random.default_rng(no * 53 + k * 7); Z, Rz = [P[0]], [1.6]
        for i, (p, q_) in enumerate(zip(P, P[1:])):
            d_ = q_ - p; l = math.hypot(*d_)
            if l > 7:
                o = np.array([-d_[1], d_[0]]) / l * z.choice([-1, 1]); f1 = z.uniform(.30, .46); Z.append(p + d_ * f1 + o * z.uniform(1.6, 3.0)); Rz.append(z.uniform(1.0, 1.5))
                if l > 12: Z.append(p + d_ * (f1 + z.uniform(.16, .28)) - o * z.uniform(.6, 2.0)); Rz.append(z.uniform(.95, 1.35))
            Z.append(q_); Rz.append(1.6 if i == len(P) - 2 else z.uniform(1.8, 2.6))
        core = [dense(Z, np.array(Rz) * (1, .9, .8, .62)[k - 1] - (0, 0, .2, .5)[k - 1])]
    A[:, 1] -= RISE[k] * (1 + .35 * n * die); A[:, 0] += 1.8 * die * np.sin(3 * t + b + .4 * k) * e; S = [A]
    if k:
        up = -math.pi / 2; calm = h in CALM; m = 0 if first else 1 if calm else 2 + (no % 3 != 0); flat = abs(END[h][0]) / STEP
        for i in range(m):
            u, l, ph = FL_[(no * 2 + i * 3) % len(FL_)]; u, l = (.36 + .3 * v, 17) if calm else (u, l); p = A[int(u * (len(A) - 1))]; lean = .1 * (1 if v else -1) if calm else (.30 * (1 if (no + i) % 2 else -1)) * flat + (1 - flat) * .85 * ((1 if math.cos(side) > 0 else -1) if h in STEEP else 1 if (no + i) % 2 else -1)
            S.append(tongue(p[0], p[1], up + lean, l * FLARE[k] * (.8 + .2 * flat), FHOT[k] * (1 if i == 0 else .7) - (0 if i == 0 else .3), k, ph * 1.3 + no, GROOT[k]))
        if 1 <= k <= 4 and no % 5 != 1 and not calm and not first:                        # needles of lightning shoot on out of the kink where the bolt turns away
            q = P[j]; e_ = q - P[j - 1]; an = math.atan2(e_[1], e_[0]) * .5 + side * .5 if abs(math.atan2(e_[1], e_[0]) - side) < math.pi else side; l = (24, 18, 29)[no % 3] * (1, 1.12, 1.0, .75)[k - 1]; d_ = np.array([math.cos(an), math.sin(an)]); o = np.array([-d_[1], d_[0]]) * (1 if no % 2 else -1)
            N_ = [q, q + d_ * l * .42 + o * 2.4, q + d_ * l * .55 - o * .6, q + d_ * l]; S.append(dense(N_, [c * .5, -.4, -.6, -5.2])); core.append(dense(N_, [1.2, .4, .2, -1.2]))
            if no % 3 == 0: b_ = an - (.7 if no % 2 else -.7); M_ = N_[1] + np.array([math.cos(b_), math.sin(b_)]) * l * .45; S.append(dense([N_[1], (N_[1] + M_) / 2 + o * 1.4, M_], [-.6, -1.6, -5.4])); core.append(dense([N_[1], M_], [.4, -1.4]))
    g = THIN if k == 0 else G; cols = (LIVE[0], P_('#a338ec')[0], LIVE[2], LIVE[3], None) if k == 0 else cool(CI[k]) if k < 6 else ember(2); burnbolt(st, S, cols, g, TONES, RAG[k], no, RISE[k] * 1.2, 6 if k < 5 else 10, core=core)
    if 2 <= k <= 7 and not first and h not in CALM: m_ = A[len(A) // 2]; sparks(st.debris, 700 + no, 3, m_[0], m_[1] - 4, k - 2, (1.0, 2.2), 1.9, (4, 7), fire=st.trail)
    if first: taper(st, A, cols, k, no)
    if k == 7: ashes(st, h, v, k, first)
    if LUM[k]: z = .8 if first else .5; st.pool(FX + END[h][0] * z, FY + END[h][1] * z + 12, 18 if first else 24, (255, 128, 46), LUM[k] * (.6 if first else 1))
    return st


def taper(st, A, cols, k, no):
    """the first piece, out of her hand: nothing of the river lies wider than a narrow hot stream (3-4 px) up to NARROW px from the hand; between NARROW and OPEN it opens into the full river"""
    y0, y1, x0, x1 = FY - OPEN - 2, FY + OPEN + 3, FX - OPEN - 2, FX + OPEN + 3; gx, gy = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; s = np.hypot(gx - FX, gy - FY); D = np.full(s.shape, 99., np.float32)
    for x, y, _ in A[::2]: np.minimum(D, np.hypot(gx - x, gy - y), out=D)
    cut = (s < OPEN) & (D > np.where(s < NARROW, -1., 1.4 + 9.0 * (s - NARROW) / (OPEN - NARROW)))
    for n, l in st.L.items():
        if LAYERS[n][2] >= 6 and LAYERS[n][0] != 'additive': l.a[y0:y1, x0:x1][cut] = 0
    Q = A[np.hypot(A[:, 0] - FX, A[:, 1] - FY) < NARROW + 1.5]
    if len(Q) > 1 and LEADR[k] > -LEADG[0]: burnbolt(st, [dense(Q[:, :2], [LEADR[k]] * len(Q))], (cols[1], cols[2], cols[3], cols[4] or cols[3], cols[4]), LEADG, TONES, 0, no, 0, 1, 2)      # hot: violet edge, amber, gold, white thread


def ashes(st, h, v, k, first=False):
    """the river falls apart into small embers: they rise and drift, cool from yellow over orange to red and go out"""
    P = spine(h, v, 6)[0]; A = dense(P, [0] * len(P)); no = h * 2 + v; r = np.random.default_rng(no * 31 + 7); n = 16
    for i in range(n):
        t = (i + r.uniform(.1, .9)) / n; p = A[int(t * (len(A) - 1))]; life = r.uniform(2.4, 4.2); age = k - 6.6 + r.uniform(-.4, .4); q = age / life; ox, up_, dr = r.uniform(-3.5, 3.5), r.uniform(2.2, 3.8), r.uniform(-1.2, 1.2)
        if not 0 < q < 1: continue
        x = p[0] + ox + dr * age; y = p[1] - RISE[6] - up_ * age + r.uniform(-2, 2)
        if first and math.hypot(x - FX, y - FY) < NARROW + 2: continue
        j = int(q * 4.4 + r.uniform(0, .5))
        if j > 3: continue                                               # red, then gone: never the dark crimson
        c = HF[j]
        if q < .4 and i % 3 == 0: st.debris.line([(x, y), (x + 1, y)], c, 2)
        else: st.debris.line([(x, y), (x + .5 * dr, y - 1.4)], c, 1)


# ================================================================================================ AT HER HAND
NC = 10
KNOT = (.6, 1.9, 2.7, 3.6, 3.1, 2.5, 1.8, .9, -.4, -2.0)               # R of the sun in her palm: gathers (0, 1), the feeler leaves (2), the river leaves (3), it burns out. With its tones it stays inside 7 px round the hand


def pull(lay, d, f, n=8):
    """embers and violet sparks that rush into her palm from the free side, never across her face"""
    r = np.random.default_rng(18); x, y = d.hand_at(f)
    for i in range(n):
        a = free(d, (i + r.uniform(.1, .9)) / n); far, o, e, b = r.uniform(18, 30), -1.4 + 2.2 * ((i * 5) % n) / n, r.uniform(7, 12), r.uniform(.8, 1.6) * r.choice([-1, 1]); t = (f - o) / 2.4
        if 0 <= t < 1: q = far * (1 - t) ** 1.2 + 6; e = e * (1 - .5 * t); p = lambda z, o_: (x + math.cos(a) * z - math.sin(a) * o_, y + math.sin(a) * z + math.cos(a) * o_); c = (LIVE[2], LIVE[3]) if i % 3 else (LIVE[1], hx('#d0a2ff')); lay.line([p(q + e * .45, b), p(q + e, 0)], c[0], 1); lay.line([p(q, 0), p(q + e * .45, b)], c[1], 1)


def crescents(d, x, y, R, f, k):
    """two blades of white fire with a violet edge that turn round the sun in her palm, swept back like the rim of the sun in the original; only through the free room round her hand"""
    out = []
    for i in range(2):
        l, a = swing(d, i, 1.9 - .3 * i, f * .95 + i * 2.6); Q = R + (8.0, 10.5)[i]; t = np.linspace(0, 1, 16); A = a + l * t; P = np.stack([x + np.cos(A) * Q * (1 + .10 * t), y + np.sin(A) * Q * .82 * (1 + .10 * t)], 1)
        out.append(dense(P, -5.0 + (4.6 - .9 * i) * k * np.sin(np.pi * t ** 1.3) ** .7))
    return out


@lru_cache(None)
def her(dn, f):
    """her silhouette on the canvas in cast picture f: cast_forward 0 and 1, then all pictures of cast_hold together"""
    F = pose('cast_forward', dn)[f:f + 1] if f < 2 else pose('cast_hold', dn); m = np.zeros((H, W), bool)
    for a in F: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = True
    return m


def behind(st, d, f):
    """nothing lies on her but the fire in her palm: facing away her hand reaches out beyond her head and whatever lies on her goes behind her (cast_back, in the order of the tones); in the other directions all that lies on her farther than 9 px from the hand goes behind her too, so it only shows where she does not cover it"""
    M = her(d.name, f)
    if not d.away: x, y = d.hand_at(min(f, 2)); M = M & ((_gx - x) ** 2 + (_gy - y) ** 2 > 81)
    for n in TONES:
        l = st.L.get(n)
        if l is None: continue
        m = M & (l.a[..., 3] > 0)
        if m.any(): st.cast_back.a[m] = l.a[m]; l.a[m] = 0


def cast(d, f):
    """0 and 1: a sun of fire gathers in her hand, two crescents turn round it; 2: the feeler goes out (the bolt pieces start here); 3: the river leaves the hand; then the flames burn out on her palm"""
    st = Stage(); x, y = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = 'cast_back' if d.away else 'cast'; R = KNOT[f] - (1.0 if d.near and f == 3 else 0); up = -math.pi / 2; sg = 1 if d.hand[0] >= FX else -1
    if f < 3: pull(getattr(st, lay), d, f)
    grow = (.6, .85, 1.1, 1.05, 1.2, 1.15, 1.05, .9, .75, .6)[f]; gr = (0, 0, 0, 0, 0, 0, .1, .22, .38, .55)[f]; rise = (0, 0, 0, 0, 0, 1, 2, 4, 6, 8)[f]; S = [np.array([[x, y - rise, R], [x + .5, y - rise - .5, R]])]
    hot = (.2, .9, 1.2, 1.3, 1.2, .9, .4, -.4, -1.4, -2.4)[f]
    S += [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * grow, hot - 1.2, f, p, gr, -5.6, bend=.2) for dx, a, l, p in ((2, .62, 9, 0), (0, .20, 12, 2.2), (-1, -.28, 7, 4))] if not d.near else [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * grow, hot - 1.4, f, p, gr, -5.6, bend=.2) for dx, a, l, p in ((2, .78, 9, 0), (.5, .44, 10, 2.2))]
    if f < 5: S += crescents(d, x, y, max(.5, R) - 3.0, f, (.55, .85, 1.0, .9, .55)[f])
    C = None; K0 = S.pop(0); P0 = LIVE if f < 6 else cool(f - 5)
    burnbolt(st, S, P0, (2.4, 1.8, 1.2, .6, -.1), (lay,) * 5 if f < 2 else TONES, (0, 0, 0, 0, .3, .6, 1.0, 1.6, 2.2, 2.8)[f], 31, rise * 1.2, 6, 9, C)
    burnbolt(st, [K0], P0, (1.2, .8, .3, -.4, -1.4), (lay,) * 5 if f < 2 else TONES, 0, 31, 0, 1, 2)      # the sun in her palm: small, hot, a thin violet edge
    if 3 <= f < 6:                                                       # thin needles of lightning that shoot forward beside the river, out of the free room round her hand
        g = f - 3; r = np.random.default_rng(23 + DIR_NO[d.name]); T = []
        for i, (t_, l) in enumerate(((.20, 17), (.80, 22))): a = free(d, t_ + r.uniform(-.05, .05)); l *= (1, 1.1, .8)[g]; T += fork(40 + i + 7 * DIR_NO[d.name], (x + math.cos(a) * 4, y + math.sin(a) * 4), (x + math.cos(a) * l, y + math.sin(a) * l), g, 2, .16, 0)
        volt(st.impact, T, (1.3, 1.1, .8)[g], VOLT, cut=(0, .2, .5)[g], hot=(1, .8, .5)[g], halo=(0, .5, 1.0), end=.3)
    behind(st, d, f)
    lum = (.14, .22, .30, .44, .34, .24, .16, .10, .05, .02)[f]; st.pool(x, y, (10, 12, 14, 17, 15, 13, 12, 10, 9, 8)[f], (255, 128, 46), lum, .9); return st


# ================================================================================================ AT THE ENEMY: the bite
NH = 7
#        seed, size, forks of fire thrown out of the body: (angle, length)
HITS = ((5, 1.0, ((-2.86, 40), (-2.18, 52), (-1.46, 34), (-.74, 55), (.04, 36), (2.74, 26))), (12, 1.1, ((-3.02, 46), (-2.42, 34), (-1.84, 55), (-1.06, 38), (-.40, 50), (.36, 28))))


def hit(i, f):
    """the river bites: f = 0 in the same picture in which it stands. A white-hot knot in the body throws crooked forks of fire up and out (they also close the last gap to the river), the forks turn into flames and tear off"""
    st = Stage(); seed, big, forks = HITS[i]; x, y = FX, FY - ZB; st.mark('impact_center', FX, FY); st.mark('body_center', x, y); up = -math.pi / 2
    R = (7.4, 6.4, 3.8, 1.0, None, None, None)[f]; S, C = [], []; rise = (0, 0, 0, 1, 2.5, 4.5, 7)[f]
    if R is not None: w = 6 * big; S.append(dense([(x - w, y + 1), (x + w, y - 1)], [R - 1.2, R - 1.2])); S.append(dense([(x, y), (x + 1.5, y - 4)], [R, R])); C.append(dense([(x - w * .6, y + 1), (x + w * .6, y)], [R * .62, R * .62])) if f < 3 else None
    if f < 2: P, q = kinked(x, y, math.pi / 2 - .1 + .25 * i, ZB + 1, seed + 70, f, 2.4, .6); S.append(dense(P, q)); C.append(dense(P, [1.7, 1.5, 1.2, 1.3, .8]))      # the last stroke goes through the body into the ground
    for j, (a, l) in enumerate(forks):
        l *= big * (.90, 1.0, 1.05, .84, .70, .55, .38)[f]; gone = (0, 0, 0, .10, .30, .52, .76)[f]; r = np.random.default_rng(seed * 11 + j)
        if f < 3:
            P, q = kinked(x, y, a, l, seed * 13 + j, f, (2.6, 2.2, 1.3)[f], -5.6); S.append(dense(P, q)); C.append(dense(P, [1.9, 1.6, 1.3, .8, -1.2])) if f < 2 else C.append(dense(P[:4], [1.3, 1.1, .8, -1.2]))
            if l > 26 * big: b = a + (.75 if j % 2 else -.75); Q, z = kinked(P[2][0], P[2][1], b, l * .44, seed * 17 + j, f, .6, -5.4); S.append(dense(Q, z)); C.append(dense(Q, [1.1, .9, .7, .2, -1.2])) if f < 2 else None
        else: a2 = up + ((a - up + math.pi) % 6.2832 - math.pi) * (1 - .15 * (f - 2)); S.append(tongue(x + math.cos(a) * 7 * big, y + math.sin(a) * 6 - rise * .7, a2, l, (1.0, .3, -.6, -1.6)[f - 3], f, r.uniform(0, 6), gone, bend=.25))
    burnbolt(st, S, cool((0, 0, 1, 2, 3, 5, 6)[f]), G, TONES, (0, 0, .3, .8, 1.3, 1.8, 2.4)[f], seed, rise, 8, 10, C or None)
    sparks(st.debris, 300 + seed, 12, x, y, f, (2.4, 5.0), 1.4, fire=st.trail); return st


# ================================================================================================ AT THE ENEMY: the blast
NX = 14                                                                # frames of the blast
NS, NE = 12, 10                                                        # what stays: loop, end
#        seed, the two halves of the husk (angle, length, root width, bend), the tree of lightning in the gap (angle, length), how tall
BL = (dict(seed=51, halves=((-2.06, 60, 1.6, -.85), (-1.16, 50, 1.4, -.55)), tree=((-1.62, 54), (-1.14, 36), (-2.06, 30)), tall=1.0, flip=1),
      dict(seed=77, halves=((-2.10, 52, 1.4, -.70), (-1.08, 64, 1.7, -.75)), tree=((-1.52, 60), (-1.98, 38), (-1.02, 32)), tall=1.08, flip=-1))
BILL = ((-14, 0, 6.5), (-6, -9, 8.0), (6, -7, 7.5), (14, 1, 6.0), (-1, 5, 7.0), (-22, -3, 4.5), (22, -2, 4.2), (-3, -19, 6.0), (9, -17, 5.0), (-12, -15, 4.6), (8, 4, 5.2))      # the billows of the burst, lopsided: x, y, R
TNG = ((-1, 62, 1.6, .04, 0), (-15, 41, 1.2, -.10, 2.6), (14, 46, 1.3, .12, 4.4), (-28, 22, .9, -.22, 1.2), (27, 26, 1.0, .24, 5.2))      # the tongues that stand on the spot: x, height, heat, lean, phase
STAY = ((-8, 4, 40, .04, 0), (-20, 0, 22, -.08, 2.6), (5, 6, 30, -.06, 4.4), (16, 2, 15, .10, 1.2), (26, -2, 26, .16, 3.5), (-29, -1, 14, -.16, 2.2))      # the small fires that stay: x, y, height, lean, phase
RING = ((-.20, 13), (.55, 17), (1.20, 11), (1.85, 15), (2.50, 12), (3.25, 16), (3.95, 10), (4.60, 14), (5.30, 12))      # the fire that runs out over the ground: angle, height


@lru_cache(None)
def roots(seed, R): return Roots(seed + 900, FX, FY, R, 12, 1.4, r0=4, forks=3, jag=.26, low=.38)      # many thin branches, flat on the ground, as in the original's aftermath


def scar(st, rt, u, heat, fade=0.0):
    """branches of the bolt burnt into the earth: dark grooves, glowing inside from the middle out, cooling from the tips inward. u = how far they have run out"""
    if fade >= .97: return
    Z = Zap(); L = []
    for (P, k), q in zip(rt.T, rt.k):
        Q = [(p, c) for p, c in zip(P, q) if c <= u]
        if len(Q) < 2: continue
        n_ = len(Q); Z.rib([p for p, _ in Q], [max(.5, 1.5 * (1.2, .75, .5)[min(k, 2)] * (1 - .75 * i / n_)) for i in range(n_)]); L.append((Q, k))
    if not L: return
    m = closed(Z.mask()); lay = st.ground; lay.alpha = .56 * (1 - fade); lay.put(m, hx(CHAR[1])); lay.alpha = 1.0
    if heat <= 0: return
    for lv, c in ((.05, HF[5]), (.22, HF[4]), (.42, HF[3]), (.62, HF[2]), (.85, HF[1]), (1.1, HF[0])):
        Y = Zap(); n = 0
        for Q, k in L:
            P = [p for p, c_ in Q if heat - c_ * .62 - .25 * k > lv]
            if len(P) > 1: Y.rib(P, [1.0 if k == 0 and lv < .5 else .7] * len(P)); n += 1
        if n: lay.put(closed(Y.mask()) & m, c)


CHAR = ('#33261e', '#241b16')                                          # burnt earth: brown, charcoal


def char(st, seed, R, u=1.0, fade=0.0):
    """burnt earth: two flat tones of brown and charcoal, its edge runs out in crooked fingers"""
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X) / 6.28318; e = R * u * (.66 + .30 * wavp(seed, a * 7, 1.5, 7, 8) + .20 * wavp(seed + 1, a * 17, 3.5, 17, 8)) - r
    for lv, al, c in ((0, .30, CHAR[0]), (R * .26, .46, CHAR[1])):
        al *= 1 - fade
        if al > .05: st.ground.alpha = al; m = cv2.medianBlur((e > lv + fade * R * .3).astype(np.uint8), 5).astype(bool); st.ground.a[m] = 0; st.ground.put(m, hx(c))
    st.ground.alpha = 1.0


def flood(st, x, y, r, k, seed, edge=.08, hot=(255, 104, 34)):
    """the light of a blast on the ground: five flat steps with a ragged edge, gold in the middle"""
    if k <= .02: return
    if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
    u, v = (_gx - x) / r, (_gy - y) / (r * K); a = np.arctan2(v, u) / 6.28318; d0 = np.hypot(u, v); d = d0 * (1 + edge * (.6 * wavp(seed, a * 11, 3.3, 11, 8) + .6 * wavp(seed + 1, a * 31, d0 * 3, 31, 8))); q = np.zeros((H, W), np.float32)
    for lv, p in ((1.0, .22), (.78, .42), (.56, .66), (.36, .84), (.20, 1.0)): q[d < lv] = p
    c = np.float32(hot) + np.float32((0, 96, 60)) * np.clip((q - .5) / .5, 0, 1)[..., None]; st.glow += (q * k)[..., None] * c


def gobs(S, B, x, y, k, seed, n=5, v=(6.5, 10), z0=16):
    """splashes of burning plasma thrown out of the blast on real arcs; each drags its own flame and burns on a moment where it lands. -> strokes into S (in front) or B (behind)"""
    r = np.random.default_rng(seed + 400)
    for i in range(n):
        a = lerp(-2.80, -.34, (i + r.uniform(.15, .85)) / n); s = r.uniform(*v); w = r.uniform(.8, 1.25); fl = FY + r.uniform(-9, 9); pos = lambda t: (x + math.cos(a) * s * 5.2 * (1 - .84 ** t), y - z0 + math.sin(a) * s * 5.2 * (1 - .84 ** t) + .75 * t * t)
        if k < 1: continue
        land = next((t for t in np.arange(1, 14, .25) if pos(t)[1] >= fl), 14); out = S if fl > FY - 2 else B
        if k <= land: p, q = pos(k - 1.1), pos(min(k, land)); R = 1.5 * w * max(.35, 1 - k / 11); out.append(dense([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q], [R - 2.6, R - 1.2, R]))
        elif k - land < 4.5: g_ = k - land; px, py = pos(land); out.append(foot(tongue(px, py, -math.pi / 2 + (.3 if math.cos(a) > 0 else -.3), (11 - 2.2 * g_) * w, .8 - .55 * g_, k, i * 1.7, clamp((g_ - 2) / 2.5), -5.6, bend=.2), 1.2))


LICKG = (2.0, 1.4, .8, .1, -.8)                                        # tones of the small fires: a thin dark edge, red, orange, gold, white at the root


def lick(x, y, a, L, r0, t, ph, sway=.30):
    """one open tongue of flame: a narrow foot, widest just above it, a long pointed tip that sways from side to side (t = time, 2 pi a loop)"""
    s_ = np.linspace(0, 1, max(6, int(L / .8))); q = a + sway * s_ ** .8 * np.sin(5.0 * s_ - ph - t); d = L / (len(s_) - 1)
    X = x + np.r_[0, np.cumsum(np.cos(q[1:]) * d)]; Y = y + np.r_[0, np.cumsum(np.sin(q[1:]) * d)]; R = (r0 + 2.1) * (1 - s_ ** 1.9) - 2.1 - 1.6 * np.clip(1 - s_ / .12, 0, 1); return np.stack([X, Y, R], 1)


def stay(S, T, s, big=1.0):
    """the small fires that go on burning on the scar (T = time in the loop, s = size): each is a few open, pointed tongues of different heights side by side, every one licks and flickers on its own"""
    up = -math.pi / 2; w = 2 * math.pi * T / NS
    for j, (px, py, l, ln, p) in enumerate(STAY):
        sg = 1 if ln >= 0 else -1; x0, y0 = FX + px * big, FY + py
        for q, (dl, da, dx) in enumerate(((1.0, 0, 0), (.58, .18, 4.4), (.38, -.20, -4.0))):
            if q == 2 and l < 24 or q and l * s < 18: continue
            z = l * dl * big * s * (.78 + .24 * math.sin(w * (1 + q) + p * 2 + q * 1.9))
            if z > 12: S.append(lick(x0 + dx * sg, y0 + .5 * q, up + ln + da * sg, z, .4 + z / 28, w * (2 + q), p + q * 1.3))


def embers(st, T, seed, stop=None):
    """embers that rise off the scar, the same ones in the blast and in the loop"""
    for j, age, life, r in cyc(T, NS, 5, (6, 9), 40 + seed, None, stop):
        q = age / life; px = FX + r.uniform(-22, 22) + 3 * math.sin(age * .7 + j); py = FY + r.uniform(-6, 6) - 3 - q * r.uniform(18, 28)
        st.debris.line([(px, py), (px + r.choice([-1, 1]) * .6, py - 1.6)], (HF[1], HF[2], HF[3])[min(2, int(q * 3))], 1)


def husk(S, C, x, y, k, big):
    """0 and 1: the body swells to a lopsided husk of white fire, about to burst (never a round ball)"""
    R = (5.6, 8.2)[k] * big; S += [dense([(x - 11 * big, y + 3), (x - 2, y - 2), (x + 12 * big, y - 5)], [R - 1.5, R, R - 2.2]), dense([(x - 3, y + 2), (x + 1, y - 9 * big), (x - 4, y - 17 * big)], [R - .6, R - 1.4, R - 3.4]), dense([(x + 6 * big, y - 2), (x + 9 * big, y - 12 * big)], [R - 2.4, R - 3.8])]
    C += [dense([(x - 7, y + 1), (x + 1, y - 3), (x + 8, y - 4)], [R * .55, R * .62, R * .4]), dense([(x, y), (x - 2, y - 11 * big)], [R * .5, R * .32])]


def blast_into(st, i, k, x, y, big=1.0, ring=BLAST, keep=True, life=8):
    """the blast, k = frames since contact. 0-1 the swelling husk. 2-4 it splits in two blazing halves with the tree of lightning between them, fire runs out over the ground to `ring` px. 4-11 big tongues stand on the spot, shrink and tear; gobs fly. keep: from 9 on the small fires that stay grow out of it"""
    D = BL[i]; sd = D['seed']; up = -math.pi / 2; S, B, C = [], [], []; tall = D['tall'] * big; rise = max(0, k - 5) * 1.8
    if k < 2: husk(S, C, x, y, k, big)
    if 2 <= k < 6:                                                     # it bursts: lopsided billows of white fire, out of them the two halves lean apart, the tree stands in the gap
        g_ = k - 2; sc = (.82, 1.0, 1.10, 1.16)[g_]; dr = (1.2, .7, -.6, -2.4)[g_]; fl = D['flip']
        for j, (bx, by, br) in enumerate(BILL):
            px, py = x + bx * fl * sc * big, y + by * sc * tall - 2.2 * g_ - (abs(bx) < 10) * 1.5 * g_; R = br * big + dr - (j % 3) * .25 * g_
            S.append(dense([(px, py + 1), (px + .8 * fl, py - 1.4 - g_ * .8)], [R, R - .6]))
            if g_ < 2 and br > 5.5: C.append(dense([(px, py), (px, py - 1)], [R * (.62, .48)[g_]] * 2))
        for j, (a, L, w, b) in enumerate(D['halves']):
            sg = 1 if math.cos(a) > 0 else -1; u = (.62, .92, 1.0, .9)[g_]; hot = (2.2, 1.9, 1.3, .6)[g_]
            for dx, da, l, wk, bb, ph in ((0, 0, 1.0, 1.0, b, 0), (9, .42, .52, .8, -.5 * sg, 1.4), (-4, -.30, .44, .6, .45 * sg, 4.1)):
                S.append(tongue(x + (dx + 7) * sg * big, y - 4 + abs(dx) * .3, a + da * sg, L * l * u * tall, hot * wk + w - 1.6, k, ph + j * 3 + sd, 0 if k < 5 else .25, -5.8, wave=2.0, bend=bb * .6, belly=1.3))
    S2 = []                                                            # from 7 on the tongues thin out: their tones move closer together, they burn away from below
    if 4 <= k < 4 + life:                                              # the tongues that stand
        g = 1.08 - ((k - 4) / life) ** 1.6
        for j, (dx, h_, ht, ln, p) in enumerate(TNG):
            gj = clamp(g * 1.1 - .22 * (j > 2) * (k - 4) / 4) * (1 + .08 * math.sin(k * 1.4 + j * 2.2))
            if gj > .12 and h_ * tall * gj > 15:
                X_, Y_, A_, L_ = x + dx * big * D['flip'], y + 2 - abs(dx) * .12, up + ln * D['flip'] + .05 * math.sin(k * .8 + p), h_ * tall * gj * (.78 if k == 4 else 1)
                if k < 7: S.append(foot(tongue(X_, Y_, A_, L_, ht + .4 - 2.2 * (1 - gj) - .3 * (k - 4) / life, k, p + sd, 0, -6.2, bend=.22, belly=1.2), 1.6))
                else: S2.append(lick(X_, Y_, A_, L_, -.2 + L_ / 20, k * 1.4, p + sd))      # they sink and thin down into open licking tongues, nothing tears off and flies
    cols = ember((0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3)[k])
    if B: burnbolt(st, B, cols, G, ('back',) * 5, (0, 0, .2, .6, 1.0, 1.3, 1.5, 1.6, 1.6, 1.4, 1.0, .8, .6, .5)[k], sd + 3, rise, 8, 10)
    if S: burnbolt(st, S, cols, G, TONES, (0, 0, .15, .4, .7, 1.0, 1.3, 1.5, 1.6, 1.4, 1.0, .7, .4, .2)[k], sd, rise, 8, 10, C or None)
    if S2: burnbolt(st, S2, STAYC, LICKG, TONES, 0, sd, 0, 4, 2)
    if keep and k >= 8: Q = []; stay(Q, k - NX, clamp((k - 7) / 5), big); burnbolt(st, Q, STAYC, LICKG, TONES, 0, sd, 0, 4, 2) if Q else None; embers(st, k - NX, sd)
    if 2 <= k < 7:                                                     # the tree of lightning standing in the gap
        T = []
        for j, (a, L) in enumerate(D['tree']): q = (.82, 1, 1.04, 1.0, .9)[k - 2]; T += fork(sd * 7 + j, (x, y - 6), (x + math.cos(a) * L * q * tall, y - 6 + math.sin(a) * L * q * tall), k, 3 if L > 40 else 2, .16, 2 if j == 0 else 1, .40, .6, .13, 0 if j == 0 else 1, 1)
        volt(st.impact, T, (3.8, 3.4, 2.6, 1.7, 1.1)[k - 2] * tall ** .7, VOLT, cut=(0, 0, .1, .35, .6)[k - 2], hot=(1, 1, 1, .8, .45)[k - 2], halo=(.6, 1.5, 2.4), end=.35)
    sparks(st.debris, 360 + sd, 24 if big <= 1 else 30, x, y - 10, k - 1, (2.6, 6.4), 1.8, (5, 10), fire=st.trail)
    flood(st, x, FY, (54, 66, 74, 76, 74, 70, 64, 58, 52, 46, 42, 38, 36, 34)[k] * big, (.50, .62, .66, .60, .52, .44, .37, .31, .26, .22, .19, .17, .16, .15)[k], sd + k // 2)


def blast(i, f):
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB); sd = BL[i]['seed']; rt = roots(sd, 40)
    char(st, 130 + sd, 27, min(1, .4 + .22 * f)); scar(st, rt, min(1, (f + .5) / 3.2), 1.3 - f / 6)
    blast_into(st, i, f, FX, FY - ZB); return st


def burning(i, phase, f):
    """the scar of branches glows on, small fires stand on it, embers rise. The end: the fires burn down, the glow cools, the burnt earth fades"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB); end = phase.endswith('_end'); T = f if end else f % NS; k = clamp((f + 1) / NE) if end else 0; sd = BL[i]['seed']; rt = roots(sd, 40)
    char(st, 130 + sd, 27, 1, clamp((k - .2) / .8)); scar(st, rt, 1, 0, clamp((k - .3) / .7))
    S = []; stay(S, T, 1 - k ** 1.2 * .95) if k < .9 else None
    if S: burnbolt(st, S, STAYC, LICKG, TONES, 0, sd, 0, 4, 2)
    embers(st, T, sd, 0 if end else None)
    lum = .16 * (1 - k) * (1 + .10 * math.sin(2 * math.pi * T / NS * 3)); flood(st, FX, FY, 34, lum, sd + 5) if lum > .02 else None; return st


# ================================================================================================ NOBODY THERE
NM = 18
MR = (.10, .25, .38, .50, .62, .73, .82, .89, .94, .97, 1, 1, 1, 1, 1, 1, 1, 1)      # the game's area wave: four rings 150 ms apart, the last one 58 px


def miss(d, f):
    """no enemy in reach: the river drives into the ground at the end of its way and blows up there, bigger than at an enemy (the game's area wave, 58 px): the husk bursts low, a ring of fire runs out over the ground to 58 px, a burning crack runs on along the cast. All of it burns out"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - 4); r = np.random.default_rng(60 + DIR_NO[d.name]); sw = 1 if DIR_NO[d.name] % 2 else -1; far = 66; up = -math.pi / 2
    V = [(0, 0), (14, 7 * sw), (22, -3 * sw), (38, 6 * sw), (47, -4 * sw), (far, 1 * sw)]; V = [(u + (r.uniform(-1.5, 1.5) if 0 < u < far else 0), v) for u, v in V]; ARMS = [[V[1], (24, 18 * sw), (29, 15 * sw), (42, 29 * sw)], [V[4], (55, -14 * sw), (58, -11 * sw), (70, -20 * sw)]]
    u1 = (.40, .70, .92, 1.0)[min(f, 3)] * far; fade = clamp((f - 13) / 4.5)
    char(st, 191 + DIR_NO[d.name], MISS_R * .62, min(1, .3 + .1 * f), fade); rt = roots(91 + DIR_NO[d.name], 50); scar(st, rt, min(1, (f + .5) / 4), 1.3 - f / 6, fade)
    Z = np.zeros((H, W), np.uint8)
    for L, w in [(V, 3)] + [(a, 2) for a in ARMS]: q = np.int32([np.round(d.P(*p)) for p in L if p[0] <= u1]); cv2.polylines(Z, [q], False, 1, w) if len(q) > 1 else None
    st.ground.alpha = .55 * (1 - fade); st.ground.put(cv2.medianBlur(Z, 3).astype(bool), hx(CHAR[1])) if fade < .95 else None; st.ground.alpha = 1.0
    S, C = [], []; w = (1.3, 1.1, .7, 0, -.8, -1.8)[f] if f < 6 else None; u0 = (0, 0, 0, .10, .30, .55, 1)[min(f, 6)] * far
    if w is not None:                                                   # the crack burns along the cast
        for j, L in enumerate([V] + ARMS):
            P = [d.P(*p) for p in L if u0 <= p[0] <= u1]
            if len(P) > 1: t = np.linspace(0, 1, len(P)); m = w - (.6 if j else 0); S.append(dense(P, m + (-5 - m) * t ** 2.4)); C.append(dense(P, (1.6 if not j else 1.2) * (1, .9, .7, .5)[min(f, 3)] * (1 - t ** 3) - 1.2 * t ** 3)) if f < 4 else None
    for j, (u, v, l, ph) in enumerate(((16, 6 * sw, 20, 2), (33, 18 * sw, 23, 3.4), (37, 5 * sw, 32, 5), (51, -2 * sw, 18, 1.2), (63, -14 * sw, 21, 4.2))):      # flames that stand up along the crack, one after another
        a = f - 1.2 - u / 30
        if a <= 0 or u > u1 + 4: continue
        px, py = d.P(u, v); S.append(foot(tongue(px, py, up + (.22 if j % 2 else -.20), l * min(1, .45 + .35 * a) * max(0, 1 - .15 * max(0, a - 4)), 1.1 - .3 * max(0, a - 2.5) ** 1.3, f, ph, 0, -6.0, bend=.2), 1.4))
    rr = MISS_R * MR[f]; fd = clamp((f - 6) / 5)                       # the wave of fire that rolls out over the ground, as wide as the game's area wave: a flat ragged band, the back half behind her enemies' feet, thin licks stand on it
    if f >= 1 and fd < 1:
        A_ = np.linspace(-math.pi, math.pi, 121); n_ = .55 * np.sin(A_ * 5 + f * .9 + 1) + .45 * np.sin(A_ * 9 - f * 1.3); Rb = .4 - 3.2 * fd + .9 * n_ - .6 * (f < 3); P = np.stack([FX + np.cos(A_) * rr, FY + np.sin(A_) * rr * K], 1); bk = np.sin(A_) < -.05
        SB, SF = [], []
        for m_, out in ((bk, SB), (~bk, SF)):
            idx = np.where(m_)[0]
            for run in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
                if len(run) > 1: out.append(dense(P[run], Rb[run]))
        for j in range(11):
            a = -math.pi + (j + .5) / 11 * 2 * math.pi + .15 * math.sin(j * 2.3); l = (15, 11, 18, 12, 14, 10, 17, 13, 11, 16, 12)[j] * (1 - fd) * (.8 + .2 * math.sin(f * 1.1 + j)) * min(1, .4 + .2 * f); px, py = FX + math.cos(a) * rr, FY + math.sin(a) * rr * K
            if l > 6: (SB if math.sin(a) < -.05 else SF).append(foot(tongue(px, py, up + .45 * math.cos(a), l, .9 + l / 22 - 1.6 * fd, f, j * 1.9, 0, -4.4, wave=2.4, bend=.22, belly=.4), 1.2))
        wc = STAYC if f < 6 else ember(min(3, 2 + (f - 6) // 2))
        if SB: burnbolt(st, SB, wc, STAYG, ('back',) * 5, .4 + 1.0 * fd, 47, 0, 12 if fd > .3 else 6, 9)
        if SF: burnbolt(st, SF, wc, STAYG, TONES, .4 + 1.0 * fd, 48, 0, 12 if fd > .3 else 6, 9)
    if S: burnbolt(st, S, ember(min(3, (f - 1) // 2)) if f < 7 else STAYC, G if f < 7 else STAYG, TONES, (0, 0, .2, .4, .6, .8, .8, .6, .5, .4)[min(f, 9)], 44, 0, 7, 9, C or None)
    if f < 14: blast_into(st, 0, f, FX, FY - 4, 1.0, 0, False, 10)
    return st


# ================================================================================================ ALL PARTS
PH = {'cast': (NC, 50, False), **{p: (NB, 50, False, 'any') for p in PARTS + LEAD}, 'miss': (NM, 50, False)}
for _i in range(2): PH.update({f'hit_{_i + 1}': (NH, 50, False, 'any'), f'blast_{_i + 1}': (NX, 50, False, 'any'), f'burn_{_i + 1}': (NS, 50, True, 'any'), f'burn_{_i + 1}_end': (NE, 50, False, 'any')})
VIEW = {'forward': ((340, 300), lambda dn: (round(170 - DIRS[dn][0] * 124), round(160 - DIRS[dn][1] * (118 if DIRS[dn][1] < 0 else 104))))}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'arc', 'body': 'cast_hold'}}


def draw(anim, d, phase, f):
    if anim == 'area':
        if phase == 'cast': return area_cast(d, f)
        if phase == 'ring': return area_ring(f)
        if phase == 'mark': return area_mark(f)
        if phase == 'scorch': return area_scorch(f)
        if phase.startswith('erupt'): return area_erupt(int(phase[-1]) - 1, f)
    q = heading(phase)
    if q: return bolt(*q, f)
    q = lead_of(phase)
    if q: return bolt(*q, f, True)
    if phase == 'cast': return cast(d, f)
    if phase == 'miss': return miss(d, f)
    i = int(phase.split('_')[1]) - 1
    if phase.startswith('hit'): return hit(i, f)
    if phase.startswith('blast'): return blast(i, f)
    return burning(i, phase, f)


# the preview: first enemy along the cast (distance, sideways), the second one at another angle (screen px from the first)
FOES = {'E': ((120, 0), (46, 38)), 'W': ((120, 0), (-46, 38)), 'N': ((112, 0), (60, 8)), 'S': ((104, 6), (-58, 16)), 'NE': ((118, 0), (56, 30)), 'NW': ((118, 0), (-56, 30)), 'SE': ((112, 0), (60, -22)), 'SW': ((112, 0), (-60, -22))}
GO, HOP = 100, 150                                                     # ms: the feeler leaves the hand; from one enemy to the next


def foes(d): (u, v), (a, b) = FOES[d.name]; x, y = d.P(u, v); p = (round(x - FX), round(y - FY)); return [p, (p[0] + a, p[1] + b)]
def ends(a, b, side=0):
    """where the last piece of a bolt from a to b really ends"""
    q = walk(*a, *b, side); return (q[-1][1] + END[q[-1][0]][0], q[-1][2] + END[q[-1][0]][1]) if q else a


def way(d, P):
    """-> [(from, to, ms, side)]: the river to the first enemy (it swings away from her body), then the leap in two legs over a point LEAP px above the middle; every leg starts where the last piece before it ended"""
    a = (d.hand[0] - FX, d.hand[1] - FY); b = (P[0][0], P[0][1] - ZB); s = away(a, b); L = [(a, b, GO, s)]; e = ends(a, b, s); c = (P[1][0], P[1][1] - ZB); top = (round((e[0] + c[0]) / 2), round((e[1] + c[1]) / 2 - LEAP)); return L + [(e, top, GO + HOP, 0), (ends(e, top), c, GO + HOP, 0)]


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    P = foes(d); t = (GO + 50, GO + HOP + 50); C = [{'part': 'cast', 'at': 0}] + [dict(c, part=c['part'].replace('bolt', 'lead')) if n == 0 and i == 0 else c for n, (a, b, ms, s) in enumerate(way(d, P)) for i, c in enumerate(clips_for(a, b, at=ms, side=s))]; E = []
    for i, (p, z) in enumerate(zip(P, t)): a = z + NX * 50; b = a + NS * 50 * 2; C += [{'part': f'hit_{i + 1}', 'at': z, 'pos': p, 'any': True}, {'part': f'blast_{i + 1}', 'at': z, 'pos': p, 'any': True}, {'part': f'burn_{i + 1}', 'at': a, 'until': b, 'pos': p, 'any': True}, {'part': f'burn_{i + 1}_end', 'at': b, 'pos': p, 'any': True}]
    for j, p in enumerate(P): E += [{'png': f'enemies/slime/frame_{(j * 2 + q) % 6:03d}.png', 'pos': p, 'at': q * 130, 'until': q * 130 + 130} for q in range(24)]
    return {'len': 2600, 'moments': [50, 100, 150, 200, 300, 400, 550, 800, 1500], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (800, 'idle')], 'sprites': E, 'clips': C}


TONE_NOTE = 'the five tones of the burning river lie on five layers (trail, projectile, cast, front, impact). Draw the same layer of ALL pieces, of the hand, of the hits and of the blasts before the next layer, as the order numbers say: then no joint can be seen'


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    q = heading(phase) or lead_of(phase)
    if q: return {'origin': 'bolt_start', 'end_px': list(END[q[0]]), 'heading': q[0], 'next': None, 'events': [(0, 'feeler'), (1, 'strike')], 'note': (f'the FIRST piece of the river from her hand, used instead of bolt_{phase[5:]}: a narrow hot stream up to {NARROW} px from the hand that opens into the full river by {OPEN} px, so nothing wide lies on her. ' if phase in LEAD else '') + TONE_NOTE}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(2, 'release', {'starts_part': 'bolt pieces from the anchor emission to the enemy, or to the end of the reach if nobody is there'}), (3, 'strike')], 'max_range_px': REACH, 'max_jump_px': JUMP, 'jumps': 1, 'jump_delay_ms': HOP, 'jump_rises_px': LEAP, 'blast_radius_px': BLAST,
                                'note': f'the river from her hand is laid with walk(..., side=away(hand, target)) (arc.py), so it swings away from her body and starts with shape b when the side is -1; its FIRST piece is lead_XXy instead of bolt_XXy (same heading and shape): it is narrow at the hand. The leap keeps side 0 and uses only bolt_ pieces. The leap to the second enemy is laid in two legs: from the end of the last piece of the first bolt to a point {LEAP} px above the middle of the way, and from there to the enemy. The game strikes all enemies of the chain in the same moment; the preview lets the leap follow {HOP} ms later. ' + TONE_NOTE}
    if phase == 'miss': return {'origin': 'impact_center', 'next': None, 'events': [(0, 'ground_contact'), (1, 'damage_pulse'), (4, 'damage_pulse'), (7, 'damage_pulse'), (10, 'damage_pulse'), (NM - 1, 'ground_clear')], 'ground_footprint': {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': MISS_R, 'radius_y_px': round(MISS_R * K)},
                                'note': 'nobody in reach: lay the river from the hand to the end of the reach (or to a wall), first piece lead_, put this part exactly on the end of its last piece and start it one frame (50 ms) after the pieces. Its ring of fire grows with the game\'s area wave (radius 58, four rings 150 ms apart, the first 210 ms after the cast)'}
    i = phase.split('_')[1]; foot_ = {'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': BLAST, 'radius_y_px': round(BLAST * K)}
    if phase.startswith('hit'): return {'origin': 'impact_center', 'next': None, 'events': [(0, 'first_contact'), (0, 'impact'), (0, 'damage_pulse')], 'collision': None, 'aim_at': 'body_center', 'plays_together_with': [f'blast_{i}'],
                                        'note': f'the bite of the river in the body. Start it, together with blast_{i}, one frame (50 ms) after the pieces of the bolt that ends here. ' + TONE_NOTE}
    if phase.startswith('blast'): return {'origin': 'impact_center', 'next': f'burn_{i}', 'events': [(0, 'impact'), (0, 'damage_pulse'), (2, 'blast_opens'), (4, 'full_reach')], 'ground_footprint': foot_, 'collision': dict(foot_, active_frames=[0]), 'aim_at': 'body_center',
                                          'note': f'the game\'s fire blast (radius {BLAST}) at the feet of the enemy struck; start it in the same moment as hit_{i}. Layer back goes behind the enemy. ' + TONE_NOTE}
    end = phase.endswith('_end')
    return {'origin': 'impact_center', 'next': None if end else f'burn_{i}_end', 'events': [(NE - 1, 'ground_clear')] if end else [], 'ground_footprint': foot_, 'note': 'what stays where the blast went off: the burnt scar of branches and small fires. Repeat as long as wanted'}


# ================================================================================================ AREA: THE BLAZING ARC LEAPS ROUND HER FROM BODY TO BODY
# The game (cast_area, mayhem_wave.gd): four pulses centred on her, 150 ms apart, radius 26, 52, 78, 104. Her pose cast_area: the arm goes up (0-3) and comes down on frame 4 (222 ms).
# Story (as in the original): a small sun with violet crescents gathers in the hand she raises, and small violet-cored fires mark every enemy in reach; when the arm comes down the burning
# river leaves her palm (lead pieces) for the nearest enemy and leaps on from body to body (bolt pieces), 150 ms apart, in time with the game's pulses. Every enemy it strikes erupts in a tall
# pillar of fire with violet lightning in it, over a bright pool of light; the pillar tears up into embers and smoke and leaves a dark splat of burnt earth. The pulses themselves only
# show as a faint ring of heat on the ground.
import FL as area_FL
from LLL import MAGV as area_MAGV
from L import slimes as area_slimes
area_THRUST, area_RAISE, area_RAISE1 = area_FL.area_THRUST, area_FL.area_RAISE, area_FL.area_RAISE1
area_R, area_NE, area_NM, area_NS, area_NRG, area_HOP = 104, 16, 6, 20, 12, 150      # radius; pictures of an eruption, of the mark (a loop), of the scorch, of the pulse rings; ms from one enemy to the next
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'ring': (area_NRG, 50, False, 'any'), 'mark': (area_NM, 50, True, 'any'), 'scorch': (area_NS, 50, False, 'any'),
           **{p: (NB, 50, False, 'any') for p in PARTS + LEAD}, **{f'erupt_{j}': (area_NE, 50, False, 'any') for j in range(1, 5)}}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'arc_chain', 'body': 'cast_hold'}
VIEW['area'] = ((460, 330), lambda dn: (230, 200))
area_PILLAR = ((-9, .66, .60, -.26, 2.4), (10, .74, .64, .22, 4.1), (-17, .40, .46, -.50, 1.2), (17, .46, .48, .46, 5.0))      # the side flames of a pillar: x, height (of the pillar's), width, lean, phase      # the tongues of a pillar, behind the body: x, height, width, lean, phase
area_FRONT = ((-11, 16, 1.0, -.22, 1.7), (11, 14, .9, .24, 3.3))       # short tongues before the body, at its sides: the enemy stays readable in front of its pillar
area_PG = (4.6, 3.6, 2.3, 1.0, 0)                                      # the tones of a pillar: indigo rim, violet coat, amber, gold, white core
area_MARKC = P_('#3a1260', '#ff7a1c', '#ffc23c', '#8a4cff', '#e8d6ff')  # the mark: a dark edge, orange, gold, a violet core with a pale heart


def area_cast(d, f):
    """0-3 embers and violet sparks rush into the hand she raises, a small sun of fire grows in it (short flames, nothing over her head); 4 her arm comes down, two violet crescents flash round
    the hand and the stream leaves it (part bolt); 5-8 it burns out on her palm"""
    up = -math.pi / 2; q = (area_RAISE1 if f < 2 else area_RAISE)[d.name] if f < 4 else (d.hand[0] - FX, d.hand[1] - FY); x, y = FX + q[0], FY + q[1]; sg = 1 if q[0] >= 0 else -1
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); lay = 'cast_back' if d.away else 'cast'; lays = (lay,) * 5
    if f < 3: pull(getattr(st, lay), area_FL.area_Up(d, (x, y)), f)
    R = (.6, 1.5, 2.1, 2.6, 2.0, 1.0, .1, -1.0, -2.2)[f]; grow = (.5, .7, .85, .95, .9, .7, .5, .32, .18)[f] * (.6 if d.dy < -.3 else .85); gr = (0, 0, 0, 0, 0, .1, .25, .42, .6)[f]; rise = (0, 0, 0, 0, 0, 1, 2, 4, 6)[f]; pal = LIVE if f < 6 else cool(f - 5)
    S = [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * grow, (.2, .9, 1.2, 1.3, 1.1, .8, .3, -.4, -1.3)[f] - 1.2, f, ph, gr, -5.6, bend=.2) for dx, a, l, ph in ((2, .62, 13, 0), (0, .20, 16, 2.2), (-1, -.28, 9, 4))]
    if 4 <= f < 6: S += crescents(d, x, y, max(.5, R) - 3.0, f - 2, (.9, .5)[f - 4])
    burnbolt(st, S, pal, (2.4, 1.8, 1.2, .6, -.1), lays, (0, 0, 0, 0, .3, .6, 1.0, 1.6, 2.2)[f], 31, rise * 1.2, 6, 9)
    burnbolt(st, [np.array([[x, y - rise, R], [x + .5, y - rise - .5, R]])], pal, (1.2, .8, .3, -.4, -1.4), lays, 0, 31, 0, 1, 2)
    if f >= 4: behind(st, d, 2)
    st.pool(x, y, (12, 14, 16, 18, 20, 16, 12, 10, 8)[f], (255, 128, 46), (.10, .16, .20, .24, .26, .16, .08, .03, 0)[f], .9); return st




def area_mark(f):
    """a loop: a teardrop of fire with a violet heart floats beside a marked enemy (never over its body), a smaller one on its other side, a faint warm light under it"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB); w = 2 * math.pi * f / area_NM; S = []
    for dx, y0, h, R, ph in ((14, -2, 19, 3.3, 0), (-13, 0, 14, 2.6, 2.4)):
        b = 1.6 * math.sin(w + ph); hh = h * (.9 + .1 * math.sin(w * 2 + ph)); u = np.linspace(0, 1, 14)
        P = [(FX + dx + b * q * q + .7 * math.sin(w + ph + 5 * q) * q, FY + y0 - 1.2 * math.sin(w + ph) - hh * q) for q in u]; S.append(dense(P, np.interp(u, (0, .18, .45, .8, 1), (R * .9, R * 1.05, R * .55, -.9, -3.0))))
    burnbolt(st, S, area_MARKC, (1.9, 1.1, .1, -1.4, -2.5), ('front',) * 5, 0, 7, 0, 2, 4)
    st.pool(FX, FY, 15, (255, 128, 46), .18 + .04 * math.sin(w), .9); return st


def area_column(x, y, Hh, t, sd, f, lean=0.0, w=1.0, die=.7):
    """the body of a pillar (or one of its side flames): a thick stroke from the ground up, wide at the foot, a little belly, swaying, a sharp tip that bends outwards with lean"""
    u = np.linspace(0, 1, 18); r = np.random.default_rng(sd); a, b = r.uniform(0, 6.28, 2)
    P = np.stack([x + (2.0 * np.sin(3.0 * u + t + a) + 1.2 * np.sin(6.5 * u - 1.4 * t + b)) * u + lean * Hh * u ** 1.6, y + 1 - Hh * u], 1)
    R = np.interp(u, (0, .16, .42, .70, .88, 1), (6.4 * w, 7.2 * w, 5.6 * w, 3.2 * w, 0, -4.6)) - max(0, f - 8) * die; return dense(P, R)


def area_erupt(i, f):
    """0 the river strikes: a splash of fire bursts out on the ground round the enemy; 1-2 a pillar of fire shoots up behind it, 50 - 70 px, white-hot inside with a crooked white thread, violet
    lightning licks up through it, short tongues at its sides before the body, a bright pool of light under it; 3-8 it burns and sways; 9-10 it cools to crimson and tears; 11-15 only embers and threads of smoke rise from where it stood"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - ZB); up = -math.pi / 2; big = (1.0, .92, 1.06, .96)[i]; sd = 300 + 31 * i; t = f * 2 * math.pi / 6
    rise = (.42, .80, 1.0, 1.04, 1.0, .97, .94, .90, .84, .72, .52, 0, 0, 0, 0, 0)[f]; rag = (0, 0, 0, .1, .2, .3, .4, .55, .8, 1.1, 1.5, 2.0, 2.6, 3.2, 4.0, 5.0)[f]
    lift = max(0, f - 5) * 3.0; pal = LIVE if f < 7 else ember((f - 6) * .7); Hh = 70 * big * rise
    if rise > 0:
        B = [area_column(FX, FY, Hh, t, sd, f, die=1.5)]
        B += [area_column(FX + dx, FY, Hh * h, t * 1.2 + ph, sd + 5 + k, f, ln + .06 * math.sin(t + ph), wd, 1.2) for k, (dx, h, wd, ln, ph) in enumerate(area_PILLAR)]
        C = None
        if f < 9:                                                      # the white thread of the lightning inside the fire
            q = np.random.default_rng(sd * 7 + f); n = 7; P = [(FX + q.uniform(-2.5, 2.5) * (k > 0), FY - 2 - Hh * .82 * k / (n - 1)) for k in range(n)]; C = [dense(P, [1.3] * n)]
            k2 = q.integers(2, 4); C.append(dense([P[k2], (P[k2][0] + q.choice([-1, 1]) * q.uniform(5, 8), P[k2][1] - q.uniform(6, 10))], [1.0, .6]))
        burnbolt(st, B, pal, area_PG, ('back',) * 5, rag, sd, lift, 6, 9, C)
        if f < 10:                                                     # violet lightning licks up round and through the pillar
            T = []
            for j in range(2): T += fork(sd + 7 * j + f, (FX + (-6, 7)[j], FY - 4), (FX + (-9, 10)[j] + 4 * math.sin(t + j), FY - 4 - Hh * (.95, .75)[j]), f, 3, .22, 1)
            volt(st.back, T, (1.1, 1.0, 1.0, .9, .9, .8, .7, .6, .5, .4)[f], VOLT if f % 2 else area_MAGV, cut=(0, 0, 0, 0, .1, .2, .3, .45, .6, .75)[f], hot=1 if f < 5 else .6, halo=(0, .5, 1.0), end=.3)
        F = [foot(tongue(FX + dx, FY + 2, up + ln + .12 * math.sin(t * 1.3 + ph), h * min(1, rise * 1.2) * big, r0 - max(0, f - 6) * .7, f, ph + t * .6, clamp((f - 6) / 3), -5.0, bend=.3), 1.2) for dx, h, r0, ln, ph in area_FRONT]
        if f < 2: F += [foot(tongue(FX + dx, FY + 3, up + ln, (12, 16)[f] * abs(math.cos(ln)) + 4, 1.0 - .6 * f, f, ph, 0, -4.8, bend=.2), 1.0) for dx, ln, ph in ((-14, -1.0, 0), (-7, -.5, 1.3), (8, .5, 2.2), (15, 1.0, 3.1))]
        burnbolt(st, F, pal, (3.0, 2.3, 1.4, .5, -.3), ('front',) * 5, rag * .8, sd + 1, lift * .5, 4, 9)
    r = np.random.default_rng(sd)
    for j in range(22):                                                 # embers that tear off the pillar and rise, then threads of smoke
        age = f - 6 - r.uniform(0, 6); x = FX + r.uniform(-14, 14); y0 = FY - r.uniform(12, 56) * big; vx = r.uniform(-.7, .7)
        if not 0 <= age < 7: continue
        x1, y1 = x + vx * age * 2, y0 - 2.6 * age; c = HF[1] if age < 2 else HF[2] if age < 4 else HF[3] if age < 6 else HF[4]; st.debris.line([(x1, y1), (x1 + vx * 1.5, y1 - 1.8)], c, 1)
    for j in range(7):
        age = f - 9 - r.uniform(0, 3); x = FX + r.uniform(-11, 11); y0 = FY - r.uniform(24, 52) * big
        if not 0 <= age < 7: continue
        ph = r.uniform(0, 6); P = [(x + 1.7 * math.sin(ph + q * 1.2 + age * .5), y0 - 2.6 * age - q * 2.8) for q in range(4)]; st.debris.alpha = .55 * (1 - age / 7); st.debris.line(P, hx('#6a5372'), 1); st.debris.alpha = 1.0
    flood(st, FX, FY, 36 * big, (1.0, 1.0, .96, .90, .84, .76, .68, .58, .48, .38, .28, .20, .12, .06, .02, 0)[f], sd); return st


def area_scorch(f):
    """the dark splat of burnt earth under an enemy that burnt: crooked fingers, a few glowing cracks and embers at first; it fades"""
    st = Stage(); st.mark('impact_center', FX, FY); fade = clamp((f - 9) / 10.5); X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X) / 6.28318
    e = 19 * (.62 + .30 * wavp(41, a * 7, 1.5, 7, 8) + .22 * wavp(42, a * 17, 3.5, 17, 8)) - r
    for lv, al, c in ((0, .42, CHAR[0]), (6, .58, CHAR[1])):
        al *= 1 - fade
        if al > .05: st.ground.alpha = al; m = cv2.medianBlur((e > lv + fade * 6).astype(np.uint8), 3).astype(bool); st.ground.put(m, hx(c))
    st.ground.alpha = 1.0
    if f < 8: scar(st, area_sroots(), 1.0, .9 - .12 * f, fade)
    r_ = np.random.default_rng(77)
    for j in range(8):
        age = f - r_.uniform(0, 6); x = FX + r_.uniform(-12, 12); y = FY + r_.uniform(-4, 4)
        if 0 <= age < 6: c = HF[1] if age < 2 else HF[2] if age < 4 else HF[3]; st.debris.line([(x, y - 2 * age), (x + .5, y - 2 * age - 1.6)], c, 1)
    return st


@lru_cache(None)
def area_sroots(): return Roots(1777, FX, FY, 20, 6, 1.1, r0=3, forks=1, jag=.26, low=.5)


def area_ring(f):
    """the game's four pulses (26, 52, 78, 104 px, 150 ms apart): only a faint, broken ring of heat on the ground, never a hoop, never under her feet"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); q = None
    u, v = _gx - FX, (_gy - FY) / K; a = np.arctan2(v, u) / 6.28318; Rg = np.hypot(u, v)
    for k in range(4):
        g = f - 3 * k
        if not 0 <= g < 4: continue
        Rk = 26 * (k + 1) + 3 * g; L = (.11, .09, .05, .02)[g] * (1 + .25 * (k == 3)); band = L * np.exp(-((Rg - Rk) / (5 + 1.5 * g)) ** 2) * np.clip(.35 + .9 * wavp(60 + k, a * (7 + 3 * k), 1.5 + g * .3, 7 + 3 * k, 8), 0, 1) * (Rg > 22)
        q = band if q is None else np.maximum(q, band)
    if q is not None:
        if st.glow is None: st.glow = np.zeros((H, W, 3), np.float32)
        st.glow += (np.digitize(q, (.02, .045, .07, .095)) / 4.0 * .12)[..., None] * np.float32((255, 140, 60))
    return st


def area_chain(hand, P):
    """-> [(from, to, side, enemy)]: the river from the hand to the first enemy (side = away: it swings away from her body), then from the END of each bolt it LEAPS on to the next enemy in two legs
    over a point LEAP px above the middle, as in forward (side 0)"""
    b = (P[0][0], P[0][1] - ZB); s_ = away(hand, b); out = [(hand, b, s_, 0)]; e = ends(hand, b, s_)
    for i, p in enumerate(P[1:], 1):
        c = (p[0], p[1] - ZB); top = (round((e[0] + c[0]) / 2), round((e[1] + c[1]) / 2 - LEAP)); e2 = ends(e, top)
        if area_near(area_path(e, top, 0)) or area_near(area_path(e2, c, 0)): out += [(e, c, 0, i)]; e = ends(e, c)      # a leap that would arch over her: the river races over the ground in front of her instead
        else: out += [(e, top, 0, i), (e2, c, 0, i)]; e = ends(e2, c)
    return out


def area_path(a, b, side): J = walk(*a, *b, side); return [a] + [(x, y) for h, x, y in J] + ([(J[-1][1] + END[J[-1][0]][0], J[-1][2] + END[J[-1][0]][1])] if J else [])
def area_near(P, hand=None):
    """does a river along these points come near her? the box round her body: 26 px to each side, from 112 px above her feet (no leap arches over her head) to 46 px below them (the tall flames
    of a river in front of her stay below her boots). hand: the river from her hand may near her for its first 20 px"""
    Q = [(lerp(a[0], b[0], t), lerp(a[1], b[1], t)) for a, b in zip(P, P[1:]) for t in np.linspace(0, 1, 9)]
    return any(abs(x) < 26 and -112 < y < 46 and not (hand and math.dist((x, y), hand) < 20) for x, y in Q)


@lru_cache(None)
def area_foes(dn):
    """preview: four enemies round her, none just in front of or behind her (a pillar there would stand on her). The first near where she points, on the side of her hand; the river runs
    down that side, races over the ground far in front of her (a leap there would arch over her) to the other side and leaps up it. No leg comes near her (area_near)"""
    d = Dir(dn); hand = (d.hand[0] - FX, d.hand[1] - FY); g = math.atan2(d.dy / K, d.dx); sg = 1 if hand[0] > 0 else -1
    def pt(a, r): return (round(math.cos(g + math.radians(a)) * r), round(math.sin(g + math.radians(a)) * r * K))
    def good(P): return all(math.dist(p, q) > 42 for i, p in enumerate(P) for q in P[i + 1:]) and not any(area_near(area_path(a, b, s), hand if k == 0 else None) for k, (a, b, s, _) in enumerate(area_chain(hand, P)))
    first = [q for a in (0, 20, -20, 40, -40, 60, -60, 80, -80) for r in (66, 74, 82) for q in [pt(a, r)] if q[0] * sg >= 56]      # a pillar is up to 34 px wide on each side: it must not lick at her hand
    for e1 in first:
        for e2 in ((72, 58), (88, 30), (92, -8), (66, 56)):
            for e3 in ((-44, 61), (-52, 58), (-36, 62)):
                for e4 in ((-92, 4), (-84, -30), (-94, 22)):
                    P = (e1, (e2[0] * sg, e2[1]), (e3[0] * sg, e3[1]), (e4[0] * sg, e4[1]))
                    if good(P): return P
    for e1 in first:
        for e2 in ((72, 58), (88, 30), (92, -8), (66, 56), (84, -36)):
            P = (e1, (e2[0] * sg, e2[1]))
            if good(P): return P
    return (first[0],)


def area_timeline(d):
    P = area_foes(d.name); h = (d.hand[0] - FX, d.hand[1] - FY); T = [272 + area_HOP * i for i in range(len(P))]; C = [{'part': 'cast', 'at': 0}, {'part': 'ring', 'at': 222, 'any': True}]
    for k, (a, b, g, i) in enumerate(area_chain(h, P)): C += [dict(c, part=c['part'].replace('bolt', 'lead')) if k == 0 and j == 0 else c for j, c in enumerate(clips_for(a, b, at=T[i] - 50, side=g))]
    for i, (p, t) in enumerate(zip(P, T)):
        C += [{'part': 'mark', 'at': 100 + 40 * i, 'until': t, 'pos': p, 'any': True}, {'part': f'erupt_{i + 1}', 'at': t, 'pos': p, 'any': True}, {'part': 'scorch', 'at': t + (area_NE - 5) * 50, 'pos': p, 'any': True}]
    return {'len': 2400, 'moments': [50, 150, 222, 272, 372, 422, 572, 722, 900, 1100, 1400, 1800], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1000, 'idle')], 'sprites': area_slimes(list(P), T, 19), 'clips': C}


def area_meta(d, phase):
    if heading(phase) or lead_of(phase): return meta('forward', d, phase)      # the pieces of the burning river are the forward ones: same anchors, events and rules
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (4, 'release', {'starts_part': 'the river: lead piece from the anchor emission to the first enemy, then bolt pieces from body to body'}), (5, 'strike')],
                                'note': f'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 lay the river from the anchor emission to the nearest enemy (walk/clips_for with side = away(hand, target), its FIRST piece lead_XXy instead of bolt_XXy), '
                                        f'then let it leap on from the END of each bolt to the next enemy (side 0), {area_HOP} ms apart, up to four enemies; the pieces of each leg start 50 ms before its erupt. ' + TONE_NOTE}
    if phase == 'ring': return {'origin': 'caster_feet', 'next': None, 'events': [(3 * k, 'damage_pulse', {'ring_radius_px': 26 * (k + 1)}) for k in range(4)] + [(area_NRG - 1, 'ground_clear')], 'ground_footprint': {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)},
                                'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [0, 3, 6, 9]}, 'note': 'start it at 222 ms (frame 4 of cast). Only light (glow): a faint broken ring of heat on each of the game\'s pulses, 150 ms apart; the game hurts first at 210 ms'}
    if phase == 'mark': return {'origin': 'impact_center', 'next': None, 'events': [], 'note': 'on every enemy in reach, from about 100 ms (a little later for each one) until its erupt starts. Small fires at its sides, never over the body'}
    if phase == 'scorch': return {'origin': 'impact_center', 'next': None, 'events': [(area_NS - 1, 'ground_clear')], 'note': 'under an enemy that erupted, start it 550 ms after its erupt (the pillar has burnt down by then); ground layer and a few embers'}
    return {'origin': 'impact_center', 'next': 'scorch', 'events': [(0, 'impact'), (0, 'damage_pulse'), (2, 'pillar_full'), (area_NE - 1, 'gone')], 'aim_at': 'body_center', 'collision': None,
            'note': 'at the enemy the river strikes, in the same moment its last piece arrives (50 ms after the pieces of its leg start). Layer back (the pillar) goes behind the enemy, front (two short tongues at its sides) and impact before it: the enemy stays readable in its fire'}
