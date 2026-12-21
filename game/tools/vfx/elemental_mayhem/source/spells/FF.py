"""FF - Wide Flames. Tier 2 spray, 86 px. From her outstretched hand a fan of fire opens, as wide as it is long: white ribs spread from the palm, three sheets of flame lie over one another, their tongues run out in an S and roll up at the tips.
From the original: the ribs that spread from the hand, the fat S-shaped tongues that leave the fan and curl up, the dark red sheet at the back that towers highest, the black smoke torn off its upper edge, the burnt fan on the ground.
Between F (a claw of single tongues) and FFF (a jet that feeds a wall): here the fire hangs in the air as one wide, rolling fan and starts right at the hand."""
from fire8 import *

ID, NAME, TIER = 'FF', 'Wide Flames', 2
N = 9                                                                 # one loop = .45 s; five frames of the start + one loop = .70 s of spray (the game: .72 s)
GO = 3                                                                # the fire leaves the hand in frame 3 of the start: wind-up 150 ms
PH = {'start': (8, 50, False), 'sustain': (N, 50, True), 'end': (10, 50, False), 'interrupt': (5, 50, False), 'residue': (N, 50, True), 'residue_end': (8, 50, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH, WIDE, REL = 86., .60, -5                                       # px; half angle on the ground (radians); the loop's first picture is five frames old


def state(phase, f):
    """T = loop time, out = how far the fan has opened (0..1), open = how wide, hot = heat, gone = burnt out from the hand up to here (0..1.5)"""
    if phase == 'start':
        g = f - GO
        if g < 0: return dict(T=f - 8, out=0, wide=0, hot=0, gone=0, rel=REL, stop=None, jet=False)
        return dict(T=f - 8, out=(.36, .66, .86, .96, .99)[g], wide=(.62, .80, .92, .98, 1.0)[g], hot=1.0, gone=0, rel=REL, stop=None, jet=True)
    if phase == 'sustain': return dict(T=f, out=1.0, wide=1.0, hot=1.0, gone=0, rel=None, stop=None, jet=True)
    if phase == 'end': return dict(T=f, out=(1, 1.02, 1.05, 1.08, 1.11, 1.13, 1.15, 1.16, 0, 0)[f], wide=1.0 + .012 * f, hot=(1, .97, .93, .86, .76, .62, .45, .26, 0, 0)[f], gone=(0, .16, .32, .48, .64, .80, .95, 1.1, 2, 2)[f], rel=None, stop=0, jet=False, slow=True)
    return dict(T=f, out=(1.0, 1.05, 1.09, 1.12, 0)[f], wide=1.0 + .02 * f, hot=(.95, .78, .54, .28, 0)[f], gone=(.20, .50, .78, 1.02, 2)[f], rel=None, stop=0, jet=False, slow=False)


# one composition per view. RUN = how far the tips run on along the ground while they rise, TIP = how high they roll up (in the middle of the fan, at its sides), SIDE = how far the outer tips curl outward, OPEN = width of the fan
RUN = {'N': .75, 'NE': .75, 'E': .95, 'SE': .85, 'S': .80, 'SW': .85, 'W': .95, 'NW': .75}
TIP = {'N': (.55, .55), 'NE': (.70, .70), 'E': (.55, .62), 'SE': (.30, .75), 'S': (.06, .80), 'SW': (.30, .75), 'W': (.55, .62), 'NW': (.70, .70)}
SIDE = {'N': 4, 'NE': 3, 'E': 0, 'SE': 4, 'S': 12, 'SW': 4, 'W': 0, 'NW': 3}
OPEN = {'N': 1.0, 'NE': 1.0, 'E': 1.0, 'SE': 1.0, 'S': 1.06, 'SW': 1.0, 'W': 1.0, 'NW': 1.0}
LOW = {'N': (22, 19, 18), 'NE': (25, 20, 17), 'E': (24, 12, 2), 'SE': (15, 8, 2), 'S': (8, 5, 2), 'SW': (15, 8, 2), 'W': (24, 12, 2), 'NW': (25, 20, 17)}      # how high the three sheets hang over the ground


FILL = {'S': .78, 'SE': .88, 'SW': .88, 'N': .72, 'NE': .77, 'NW': .77}      # length of the sheets: toward the viewer they end early and feed the standing flames, or the fan would hang there like a cloth
LONG = {'S': .78, 'SE': .94, 'SW': .94, 'N': .78, 'NE': .82, 'NW': .82}      # length of the tongues


def root(d): return d.hand[0] + 2 * d.dx, d.hand[1] + (3 * d.dy if d.near else 0)


def way(d, a, half, R, low, tip, q, grow=1.0):
    """screen point of the fan. a = place across it (-1 left edge .. 1 right edge), half = its half angle, q = 0 palm .. 1 reach .. 1.3 end of the tip.
    The fire leaves the palm as a narrow stream, flares like a trumpet, sinks to the height low and rolls up to the height tip at the end. grow < 1: it is still swelling out of the palm"""
    x0, y0 = root(d); c = np.clip(np.asarray(q, np.float32), 0, 1.5); th = a * half * OPEN[d.name] * (.62 + .38 * smooth(c, .05, .60)); out = np.where(c < .8, np.sin(np.pi / 2 * c / 1.05), .9300 + RUN[d.name] * (c - .8)); e = np.clip(1 - c / .85, 0, 1) ** 1.5; up = np.clip((c - .45) / .70, 0, 1.3) ** 1.6; A = np.minimum(1, np.abs(a)) ** 1.5; t0, t1 = TIP[d.name]
    z = low * (1 - e) + (t0 + (t1 - t0) * A) * tip * up; x, y = d.P(out * R * np.cos(th), out * R * np.sin(th) + SIDE[d.name] * a * up, z); k = np.clip(1 - c / .80, 0, 1) ** 1.4      # k: near the hand the way is tied to the palm
    x, y = x + (x0 - FX) * k, y + (y0 - FY) * k; return (x, y) if grow >= 1 else (x0 + (x - x0) * grow, y0 + (y - y0) * grow)


# the three sheets: reach, width, number (for LOW), height of the tips, heat, tongues, seed. The far one hangs highest
SHEET = {'top': (.94, 1.00, 0, 34, 1.45, 5.6, 11), 'mid': (.90, 1.00, 1, 24, 1.62, 6.0, 5), 'low': (.66, .88, 2, 12, 1.66, 5.4, 33)}
GAPD = {'N': .30, 'NE': .38, 'E': .46, 'SE': .52, 'S': .56, 'SW': .52, 'W': .46, 'NW': .38}
def gap(d, s): return GAPD[d.name] * min(1, s['out'] / .66)
#                                                            # the sheets begin this far out (of the reach): between them and the palm only the thin tongues of link() run, so no flat beam can form
# the tongues of each sheet: place across the fan, reach, height of the tip against the sheet's, width, curl. Three sizes, never two neighbours in a row
TONGUE = {'top': ((-.30, 1.08, 8, 12, 1), (.52, .96, -6, 9, -1), (-.92, .96, 4, 10, 1), (.14, 1.06, 2, 8, 1), (-.62, 1.06, 10, 13, -1), (.84, .92, -8, 8, 1), (-.08, 1.08, 6, 9, -1)),
          'mid': ((.46, 1.08, -2, 12, 1), (-.48, 1.02, 8, 9, -1), (1.0, .94, -4, 10, 1), (.04, 1.12, 4, 12, -1), (-1.0, .90, 4, 8, 1), (.74, 1.06, -2, 9, -1), (-.24, 1.06, 6, 11, 1), (.24, 1.02, 0, 7, 1)),
          'low': ((-.20, 1.20, 4, 10, -1), (.84, 1.12, 0, 8, 1), (.30, 1.26, 2, 12, 1), (-.80, 1.02, 4, 7, -1), (.60, 1.16, 0, 10, -1))}


def sheet(d, s, name):
    """a sheet of fire across the whole fan. Every direction in it has its own living reach, streaks run from the hand to the tips, and waves roll outward through it"""
    reach, wd, low, tip, hot, tongues, seed = SHEET[name]; low = LOW[d.name][low]; w = (s['T'] % N) / N; hot = hot * s['hot']; R = REACH * reach * FILL.get(d.name, 1) * max(1, s['out'])
    q = np.linspace(0, 1.5, int(R * 2.8) + 12, dtype=np.float32)[:, None]; a = np.linspace(-1.2, 1.2, int(R * 2.8) + 20, dtype=np.float32)[None]; ac = a + .16 * wavp(seed + 3, a * 2.2 + 9, q * 2.0 - w * 3, 32, 3) * np.clip(q, 0, 1.2)
    n1 = wavp(seed, a * tongues + 5, q * .5 - w, 32, 1); n2 = wavp(seed + 1, a * tongues * 2, q * 2.1 - w * 4, 32, 4); u = np.abs(a)
    # rr = how far the fire reaches in each direction; its second noise splits broad lobes into pointed tongues
    rr = (.36 + .52 * (1 - np.exp(-.55 * np.exp(1.1 * n1)))) * np.clip(1.18 - .50 * u ** 2, .12, 1.18) * np.clip(1 + .46 * wavp(seed + 12, a * tongues * 2.3 + 2, q * .6 - w * 2, 32, 2) * np.clip(q * 1.6 - .25, 0, 1), .5, 1.5); qq = q / rr; roll = 2 * np.pi * (q * 1.25 - w) + a * 1.5 + seed
    h = hot - (max(hot, 1.5) - .10) * np.clip(qq, 0, 3) - .5 * np.clip(u - .75, 0, 3) - 2.2 * np.clip(u - 1.02, 0, 2) + n2 * .30 * np.clip(qq, 0, 1.2) + .20 * np.cos(roll) * np.clip(q * 1.4, 0, 1) + .40 * wavp(seed + 7, a * 4.5 + 3, q * .8 - w * 2, 32, 2) * np.clip(q * 4 - .3, 0, 1)      # the last one: ribs that spread from the palm
    if s['gone']: h = h - 2.6 * np.clip((s['gone'] - q) / .20 + .30 * n2, 0, 1)
    h = h - 2.6 * np.clip((gap(d, s) + .07 * n2 + .05 * np.sin(a * 7 + w * 6.283) - q) / .10, 0, 1)
    x, y = way(d, ac, WIDE * wd * s['wide'], R, low, tip, q, s['out']); return splat(x, y - 4 * np.clip(q, 0, 1.2) * np.sin(roll) * min(1, s['out']), np.clip(h, 0, 2))


def ribbon(x, y, w, hot, cool, seed, w_, m, tear=.34, torn=0.0):
    """a tongue along the points x, y (root first) -> heat, and how far it lies OVER what is behind it (0 at the root, so roots melt together, 1 at the tip)"""
    n = len(x); a = np.linspace(0, 1, n, dtype=np.float32); dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; nx, ny = -dy / l, dx / l
    P0 = np.where(a < .46, .30 + .70 * np.sin(np.pi / 2 * np.clip(a / .46, 0, 1)), np.clip((1 - a) / .54, 0, 1) ** .78); P1 = .85 * np.sin(np.pi * a ** .75); ww = w * (P0 * (1 - torn) + P1 * torn)
    c = np.linspace(-1, 1, int(max(9, w * 2.2)), dtype=np.float32)[None]; off = c * ww[:, None] / 2; S = a[:, None]; nz = wavp(seed, c * .9 + seed * 3.3, S * 2.1 - w_ * 3, 32, 3)
    h = (hot - (hot - cool) * S ** .85) * (1 - .78 * np.abs(c) ** 2.3) + tear * nz * S; X, Y = x[:, None] + nx[:, None] * off + .0043, y[:, None] + ny[:, None] * off + .0043; return splat(X, Y, h), splat(X, Y, np.where(h > .02, np.broadcast_to(m[:, None], h.shape), 0))


def flames(d, s, name):
    """a sheet with its tongues: they run out along the fan in an S, the tips roll up, they tear off and die as slivers"""
    G = sheet(d, s, name); w = (s['T'] % N) / N; reach, wd, low, tip, hot, _, seed = SHEET[name]; low = LOW[d.name][low]; Q = TONGUE[name]; out = []
    for i, age, life, r in cyc(s['T'], N, len(Q), 8.2, seed, s['rel'], s['stop']):
        a, r1, dz, wt, b = Q[i]; k = age / life; R = REACH * reach * r1 * LONG.get(d.name, 1) * 1; a = a * (1 if d.dx >= 0 or abs(d.dx) < .1 else -1)
        head = 1.18 * min(1, (k + .10) / .46) ** .62 + .08 * max(0, k - .46); tail = head * .16 + head * .74 * max(0, (k - .40) / .60) ** 1.1; tail = max(tail, gap(d, s) - .03)
        if head - tail < .06: continue
        q = np.linspace(tail, head, 64, dtype=np.float32); x, y = way(d, np.full_like(q, a), WIDE * wd * s['wide'], R, low, max(4, tip + dz), q, s['out']); ph = 2 * np.pi * (q * 1.05 - w) + i * 2.4; dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; o = 6.5 * np.clip(q, 0, 1.2) ** 1.2 * np.sin(ph) * b * min(1, s['out'])
        t, m = ribbon(x - dy / l * o, y + dx / l * o - 10 * max(0, k - .5), wt * min(1, .5 + k * 2) * (1 - .30 * clamp((k - .5) * 2)), (hot - .22) * (1 - .46 * clamp((k - .45) / .55)) * (.55 + .45 * s['hot']), .20, 5 + i, w, np.clip((q - .75) / .30, 0, 1), torn=min(1, max(0, k - .4) * 4)); out.append((float(y.max()), t, m))
    for _, t, m in sorted(out, key=lambda g: g[0]): m = np.where(t > .05, m, 0); G = np.maximum(G, t) * (1 - m) + t * m
    return G


STAND = {'S': 34, 'SE': 33, 'SW': 33}                                 # toward the viewer the rolled-up tips are seen from the front: bows of standing flame that run outward and open like a fan (height in px)


def rows(d, s):
    """-> [(ground y, heat)]: the rolled-up ends of the fan, seen from the front. Every row stands on a bow round her; one loop carries it three places (45 px) further out. It grows as it comes, leans outward, breaks into single flames and sinks at the rim"""
    Hm = STAND.get(d.name, 0); w = (s['T'] % N) / N; out = []; m, gap = 3, 15.
    if not Hm: return out
    th = np.linspace(-1, 1, 81, dtype=np.float32) * WIDE * (.98 if d.name == 'S' else .90) * s['wide']
    for j in range(0 if s['stop'] is not None else -m, 2 * m):        # after one loop row j stands where row j + 3 stood; when the spell ends no new ones are born
        u = 30 + gap * j + m * gap * w
        if u < 31 or u > 97 or u > REACH * 1.2 * s['out']: continue
        die = clamp((u - 78) / 19); env = smooth(u, 30, 62) * (1 - .25 * die); hh = Hm * env * (.55 + .45 * s['hot']) * clamp((REACH * 1.2 * s['out'] - u) / 22); i = j % m
        if hh < 9: continue
        bx, by = d.P(u * np.cos(th), u * np.sin(th)); by = by + ((1 - np.cos(th)) * u * .45 if d.name == 'S' else 0); o = np.argsort(bx); bx, by, e = bx[o], by[o], np.abs(th[o]) / WIDE; lean = ((bx - FX) / u)                 # bow on the ground from left to right; how far a flame leans = how far its ray points sideways
        base = lambda x: np.interp(x, bx, by) + 2.6 * wavp(80 + i, x / 7, .5, 32, 4); side = lambda x: np.interp(x, bx, e)
        hi = lambda x: hh * np.clip(1 - side(x) ** 2.6, 0, 1) ** .6 * np.clip(1.04 + .34 * wavp(190 + i, x / 10, .5, 32, 4), .55, 1.45 - .35 * side(x) ** 2) * np.clip(1.15 - die * (1.0 - .8 * wavp(94 + i, x / 6, .5, 32, 4)), 0, 1)
        G = flamerow(s['T'] % N, N, float(bx[0]), float(bx[-1]), base, hi, lambda x: (1.70 - .75 * die) * s['hot'] * np.clip(1.25 - .5 * side(x) ** 2, 0, 1) * (1 if not s['gone'] else clamp((u / REACH - s['gone'] + .12) / .25)), None, 0, 50 + i * 9, 4.6, 0, 1.10, .36, low=.28, longest=1.40, sway=.26, amp=1.1, root=.62 * smooth(die, .15, 1.))
        X = np.arange(W, dtype=np.float32); up = np.clip(np.interp(X, bx, by)[None] - _gy, 0, 60); out.append((u, cv2.remap(G, (_gx - .42 * np.interp(X, bx, lean)[None] * up * np.clip(up / 18, .3, 1)).astype(np.float32), _gy, cv2.INTER_LINEAR)))
    return out


LINK = ((-1.05, 1, 3.8, 0.0, 1.0), (-.40, -1, 4.8, 2.1, .78), (.25, 1, 4.4, 4.2, 1.0), (.90, -1, 3.6, 1.0, .66), (-.05, 1, 3.2, 5.3, .50))      # where across the start of the fan a tongue ends, its curl, width, phase


def link(d, s):
    """heat field: the fire between palm and fan. Four thin tongues leave the palm, bow apart and lick out into the sheets; orange and yellow, white only right at the palm. They are laid as their own curves, so they stay apart even where the fan comes toward us"""
    G = np.zeros((H, W), np.float32); w = (s['T'] % N) / N; sg = 1 if d.dx >= 0 or abs(d.dx) < .1 else -1
    if s['hot'] <= 0 or s['out'] <= 0: return G
    x0, y0 = root(d); u = np.linspace(0, 1, 44, dtype=np.float32); cx, cy = way(d, np.float32([0]), WIDE * s['wide'], REACH, LOW[d.name][1], 24, np.float32([gap(d, s) + .12])); cx, cy = float(cx[0]), float(cy[0]); L = []
    for j, (a, b, wt, ph, rl) in enumerate(LINK):
        reach = rl * (.80 + .20 * math.sin(2 * math.pi * w + ph)) * min(1, s['out'] / .5); burnt = clamp(s['gone'] / max(gap(d, s) + .1, .1)) if s['gone'] else 0; cut = 0
        if burnt > .9: continue
        ex, ey = way(d, np.float32([a * sg]), WIDE * s['wide'], REACH, LOW[d.name][1], 24, np.float32([gap(d, s) + .12])); ex, ey = float(ex[0]), float(ey[0]); vx, vy = ex - x0, ey - y0; l = math.hypot(vx, vy) + 1e-6; nx, ny = -vy / l, vx / l; out_ = (ex - cx) * nx + (ey - cy) * ny; b = b if abs(out_) < 3 else (1 if out_ > 0 else -1); amp = 3 + 4 * min(1, abs(a))
        ang = math.atan2(vy, vx); bend = -.60 * b; c0 = max(cut, 2.5 / l); L.append((x0 + vx * c0, y0 + vy * c0, ang - bend * .50, l * (reach - c0) * 1.10, wt * 1.30, bend, ph + j, 1.30 * (.6 + .4 * s['hot']), burnt, .10))
    if L: G = licks8(s['T'] % N, N, L, 70, .34, .30, .22)
    return G


def palm(d, T, k=1.0):
    """heat field: white fire that licks round the casting hand. It melts into the fan: this is where everything comes from"""
    a = math.atan2(d.dy * K, d.dx); x, y = d.hand; sg = np.sign(d.dx or 1); x, y = x + math.cos(a) * 2, y + math.sin(a) * 2
    return np.maximum(licks8(T % N, N, [(x, y, a + math.pi + b, l * k, w * k, c, p, 1.75, 0, .12) for b, l, w, c, p in ((-1.15 * sg, 10, 4.6, .7 * sg, 0), (1.25 * sg, 8, 4.0, -.6 * sg, 4), (-.35 * sg, 7, 4.0, .5 * sg, 2))], 5), 1.9 * blob(x, y, 3.4 * k, 3.0 * k))


def burst(d, g):
    """heat field of the release: the flame in her hand bursts open along the cast, three fat tongues; two frames, then the fan has taken over"""
    k = (1.0, .9)[g]; dy = d.dy * K + (.16 if d.near else -.10); a = math.atan2(dy, d.dx); x, y = root(d); x0, y0 = d.hand; far = 1.0 if abs(d.dx) > .5 else .86
    return np.maximum(licks8(g * 2, N, [(x0, y0, a + b, l * k * far, w * k, c, p, 1.22, 0, .12) for b, l, w, c, p in ((-.62, 24, 6.5, .7, 0), (.05, 32, 7.5, -.4, 2), (.66, 22, 6, -.7, 4))], 7, .3, .25), 1.6 * blob(x0 + math.cos(a) * 3, y0 + math.sin(a) * 3, 4.5 * k, 4 * k))


def gather(st, d, f):
    """wind-up: embers run into her raised hand, a flame catches on it and is carried forward as the arm stretches out; frame 2: it blazes up on the stretched hand"""
    lay = st.cast_back if d.away else st.cast; x, y = d.hand_at(f); R = np.random.default_rng(12)
    for i in range(9):
        a, r0, o = i * 2.4 + R.uniform(-.3, .3), R.uniform(15, 27), R.uniform(-.8, 1.4); t = (f - o) / 2.4
        if 0 <= t < 1: r = r0 * (1 - t) ** 1.3 + 2; px, py = x + math.cos(a + t) * r, y + math.sin(a + t) * r * .8; lay.line([(px, py), (px + math.cos(a + t) * 4 * (1 - t) + 1, py + math.sin(a + t) * 3 * (1 - t))], FIRE[5 if i % 2 else 4], 1)
    k = (.50, .80, 1.15)[f]; up = -math.pi / 2; b = -.5 * d.dx if f == 1 else 0; burn(lay, np.maximum(licks8(f, N, [(x + dx * k, y + 2, up + a + b, l * k, w * k, c, p, 2.0, 0, .09) for dx, a, l, w, c, p in ((-2.5, -.70, 12, 5.5, .6, 0), (0, .05, 19, 7.5, .2, 2), (2.5, .75, 13, 5.5, -.6, 4))], 3), 1.95 * blob(x, y, 5 * k, 4.4 * k))); st.pool(x, y + 10, 22 + 12 * k, (255, 120, 40), .22 * k)


PUFF = [hx(c) for c in ('#2f2729', '#4e423f', '#77655b', '#a08b7b')]    # warm charcoal, brown-grey, the lit top, the thin rim
GLOW = hx('#6a3a2e')                                                   # the underside, lit by the fire


def smokefield(d, s):
    """smoke, torn off the upper edge of the fan: puffs of four or five billows that rise, swell and thin out. Toward the viewer only at the sides, so that Kiana stays visible.
    -> list of puffs, oldest first; a puff = list of billows (x, y, r, thin), back to front"""
    P = []
    for i, age, life, r in cyc(s['T'], N, 6, (10, 14), 33, s['rel'], s['stop']):
        k = age / life; a = r.uniform(-.95, .10) * (1 if d.dx >= 0 else -1) if abs(d.dx) > .1 else (r.uniform(.55, .95) if i % 3 == 0 else -r.uniform(.45, 1.0)) if d.near else r.uniform(-.85, .55); q = r.uniform(.60, .95); on = clamp((s['out'] - q * .8) / .25) * (clamp((s['T'] + 4) / 3) if s['rel'] is not None else 1)
        if on <= 0: continue
        x, y = way(d, np.float32([a]), WIDE, REACH * (.90 if not d.away else .70), LOW[d.name][0], 30, np.float32([q])); x, y = float(x[0]) + d.dx * 8 * k + 3 * math.sin(age * .45 + i), float(y[0]) - (22 if d.near else 4) - 30 * k ** .85
        rr = r.uniform(4.6, 6.2) * (.70 + .75 * k) * (.5 + .5 * on); thin = clamp((k - .55) / .45) if s['stop'] is None else max(clamp((k - .55) / .45), clamp((s['T'] + 1) / (8.0 if s['slow'] else 4.0))); B = []
        for j in (4, 3, 2, 1, 0):                                  # billows: smaller ones rolling up behind, the big one at the bottom in front
            ang = -math.pi / 2 + (-1.5, 1.3, -.6, .5, 0)[j] * (1 if i % 2 else -1) + age * .18 * (1 if j % 2 else -1); dist = (0, .85, .90, .80, 1.25)[j] * rr; br = rr * (1, .72, .66, .58, .48)[j] * (1 - .25 * thin)
            B.append((x + math.cos(ang) * dist, y + math.sin(ang) * dist * .8, br, thin))
        P.append((age, B))
    return [B for _, B in sorted(P, key=lambda p: -p[0])]


def puffs(lay, d, P, fire):
    """paints the smoke billow by billow in flat tones: each lit from the top left (a light cap), a dark crescent below right, a light rim where the light falls on its edge, so the edge looks thin; a billow in front covers the one behind with its own shape, so the puff rolls. Warm underneath where the fire is near. A thinning puff keeps only its lighter tones and shrinks"""
    if not P: return
    T = np.zeros((H, W), np.uint8)
    for B in P:
        for x, y, r, thin in B:
            if r < 1.5: continue
            x0, x1, y0, y1 = int(max(0, x - r - 2)), int(min(W, x + r + 3)), int(max(0, y - r - 2)), int(min(H, y + r + 3))
            if x1 <= x0 or y1 <= y0: continue
            X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; e = ((X - x) / r) ** 2 + ((Y - y) / (r * .9)) ** 2; on = e < 1
            cap = ((X - x + .32 * r) / (.58 * r)) ** 2 + ((Y - y + .34 * r) / (.50 * r)) ** 2 < 1; dark = ((X - x + .22 * r) / (.98 * r)) ** 2 + ((Y - y + .24 * r) / (.90 * r)) ** 2 > 1
            rim = on & (e > (1 - 2.2 / r) ** 2) & ((X - x) * -.62 + (Y - y) * -.78 > .15 * r)
            t = np.full(on.shape, 2, np.uint8); t[dark] = 1; t[cap] = 3; t[rim] = 4; t = np.minimum(4, t + (thin > .45) + (thin > .80)); T[y0:y1, x0:x1][on] = t[on]
    if fire is not None: near = blur(np.clip(fire, 0, 1).astype(np.float32), 5); T[(T == 1) & (near > .30)] = 5
    for v in range(1, 6):                                          # a few pixels of a tone alone are not drawn as specks: they take the tone around them
        n, lab, st, _ = cv2.connectedComponentsWithStats((T == v).astype(np.uint8), connectivity=4); small = np.isin(lab, np.flatnonzero(st[:, 4] < 4)[1:])
        if small.any(): T[small] = cv2.dilate(np.where(T == v, 0, T).astype(np.uint8), np.ones((3, 3), np.uint8))[small]
    for i, c in enumerate(PUFF + [GLOW]): lay.put(T == i + 1, c)


def sparks(d, s):
    out = []
    for i, age, life, r in cyc(s['T'], N, 11, (7, 11), 41, s['rel'], s['stop']):
        u = r.uniform(.35, 1.0) * REACH; v = r.uniform(-.8, .8) * u * math.tan(WIDE)
        if u > REACH * s['out'] + 4: continue
        vz, vu, ph = r.uniform(2.6, 4.8), r.uniform(.8, 3.0), r.uniform(0, 6.3); D = (1 - .93 ** age) / .07; x, y = d.P(u + vu * D, v, 12 + vz * D); out.append((x + 2 * math.sin(ph + age * .6), y, d.dx * vu, d.dy * vu - vz * .93 ** age, age / life, 2 if i % 3 == 0 else 1))
    return out


# ------------------------------------------------------------------------------------------------ what stays on the ground
SPOTS = ((52, 17, 9), (60, -17, 13), (78, 6, 15), (69, 37, 10))


def scorch(st, d, out=999., fade=0.0):
    """the burnt fan: two flat tones, ragged far end"""
    u, v = d.field(); r = np.hypot(u, v); n = lumpy(171, 24, 3); n2 = lumpy(172, 11, 2); q = np.abs(np.arctan2(v, np.maximum(u, 1e-3))) / WIDE; e = np.where((u > 18) & (r > 33 + 6 * n) & (q < 1.1), np.minimum((1 - q) * .70, (REACH + 1 - r) / 36) + .13 * n, -1); m = r < out - 4 + 6 * n; lay = st.ground
    for lv, a, c in ((.02, .34, '#241018'), (.16, .54, '#1a0b14')):
        a = a * (1 - fade)
        if a < .05: continue
        k = cv2.medianBlur(cv2.morphologyEx((m & (e + .10 * n2 > lv + fade * .25)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 9))), 5).astype(bool); lay.alpha = a; lay.a[k] = 0; lay.put(k, hx(c))
    lay.alpha = 1.0


def coals(st, d, T, size):
    """a few small fires that go on burning: layer residue"""
    for i, (u, v, L) in enumerate(SPOTS):
        k = size(i)
        if k <= .15: continue
        x, y = d.P(u, v * (-1 if d.dx < -.1 else 1)); L = L * k; G = licks8(T % N, N, [(x - L * .30, y, -2.0, L * .75, L * .34, .5, i, 1.5, 0, .10), (x + L * .32, y, -1.15, L * .85, L * .34, -.5, i + 2, 1.5, 0, .10), (x, y + 1, -1.57 + .16 * (-1) ** i, L * 1.55, L * .44, .5 * (-1) ** i, i * 2, 1.8, 0, .12)], i, .3, .2, .6)
        if G is not None: burn(st.residue, G); st.pool(x, y, 14 * k + 4, (255, 118, 40), .20 * k)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *(d.hand_at(f) if phase == 'start' else d.hand)); st.mark('max_reach', *d.P(REACH))
    if phase.startswith('residue'): k = 0 if phase == 'residue' else clamp((f + 1) / 8); scorch(st, d, 999, k); coals(st, d, f, lambda i: max(0, 1 - k * (1.25 + .14 * (i % 4)))); return st
    if phase == 'start' and f < GO: gather(st, d, f); return st
    s = state(phase, f); T = s['T']; lay = st.back if d.away else st.front
    if s['out'] > .5 or s['gone']: scorch(st, d, REACH * s['out'] * .98 if s['gone'] == 0 else 999)
    if phase in ('end', 'interrupt'): coals(st, d, f, lambda i: clamp((s['gone'] * REACH - SPOTS[i][0] + 8) / 26))
    g = s['hot'] * (.94 + .06 * math.sin(2 * math.pi * (T % 3) / 3))
    for u, r, a in ((30, 30, .26), (58, 52, .32), (78, 58, .20)):
        if s['gone'] * REACH < u + 14 and s['out'] * REACH > u - 12 and g > 0: x, y = d.P(u); st.pool(x, y, r * (.55 + .45 * s['out']), (255, 112, 34), a * g)
    P_ = smokefield(d, s); F_ = {n: flames(d, s, n) for n in SHEET} if s['hot'] > 0 else {}; R_ = rows(d, s) if s['hot'] > 0 else []; allf = np.maximum.reduce([*F_.values(), *[g_ for _, g_ in R_]]) if F_ else None
    puffs(lay, d, P_, allf)
    if F_:
        burn(lay, F_['top'], DEEP); burn(lay, F_['mid']); burn(lay, np.maximum.reduce([F_['low'], link(d, s), palm(d, T)] + ([burst(d, f - GO)] if phase == 'start' and f - GO < 2 else [])) if s['jet'] else np.maximum(F_['low'], link(d, s)))
        for u, G in R_: burn(lay, G, speck=60 if u > 80 else 12)
    if s['jet']: st.pool(*d.hand, 16, (255, 150, 60), .30)
    embers(st.debris, sparks(d, s))
    if allf is not None: st.debris.cut(cv2.dilate(allf, np.ones((3, 3), np.uint8)) > .12)      # embers are seen beside the fire, not as dark dots on it
    return st


def draw(anim, d, phase, f): return forward(d, phase, f) if anim == 'forward' else area_draw(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    ev = {'start': [(3, 'release'), (5, 'first_contact'), (7, 'full_reach')], 'sustain': [(0, 'damage_pulse'), (4, 'damage_pulse')], 'end': [(0, 'emission_stops'), (8, 'flames_out')], 'interrupt': [(0, 'emission_stops'), (4, 'flames_out')], 'residue': [], 'residue_end': [(7, 'ground_clear')]}[phase]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': round(REACH * math.sin(WIDE)), 'angle_degrees': round(2 * math.degrees(WIDE))}, 'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]}


VIEW = {'forward': ((232, 214), lambda dn: (round(116 - DIRS[dn][0] * 52), round(122 - DIRS[dn][1] * (52 if DIRS[dn][1] > 0 else 56))))}


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    return {'len': 2600, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1050, 'idle')], 'moments': [60, 110, 160, 260, 400, 600, 900, 1100, 1500], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 400, 'until': 850}, {'part': 'end', 'at': 850}, {'part': 'residue', 'at': 1350, 'until': 1800}, {'part': 'residue_end', 'at': 1800}]}


# ================================================================================================ AREA: two rings of fire round her, the second a tall crown
# The game (element_caster.gd cast_area, mayhem_wave.gd): tier 2, radius 66 px, two stages: a ring to 33 px, 0.15 s later one to 66 px. Her pose cast_area: the arm goes up (0-3), comes down on frame 4 (222 ms).
# Story, as in the original: embers spiral into the hand she raises and a big flame catches on it; she drives it down beside her; it runs round her both ways as a low, quick ring;
# as that ring closes a second one bursts out of it, tall and white-hot, a crown of tongues leaning outward, dark smoke torn off its top at the back; it tears into slivers and leaves burnt strokes that point outward.
# All new names start with area_ (nothing of the spray above is changed). Both rings leave a gap round her silhouette (6 px).
from poses import load as area_pose

area_R = 66                                                            # the game's radius (ground px)
area_THRUST = [50, 50, 50, 72]                                         # the pose clock: frame 4 of cast_area begins at 222 ms
area_NR = 22                                                           # frames of the rings: 0-3 the inner ring runs round, 3-7 the crown bursts out to 66 px, 8-12 it blazes and smokes, 12-21 it tears and dies
area_PH = {'cast': (9, area_THRUST + [50] * 5, False), 'ring': (area_NR, 50, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': area_PH, 'kind': 'fire_rings', 'body': 'cast_hold'}
area_HANDS = {'N': ((-7, -42), (-8, -45), (-8, -45)), 'NE': ((21, -30), (15, -38), (15, -38)), 'E': ((15, -19), (18, -27), (14, -38)), 'SE': ((18, -33), (14, -42), (14, -42)),
              'S': ((10, -31), (8, -29), (8, -29)), 'SW': ((-16, -33), (-13, -42), (-13, -42)), 'W': ((-14, -40), (-13, -44), (-12, -44)), 'NW': ((-20, -30), (-13, -41), (-13, -41))}
area_WARM = (255, 108, 34)
#                inner ring: radius, tongue length, heat (frames 0-9)
area_IR = (20, 25, 29, 32, 34, 35.5, 36.5, 37.2, 37.8, 38.2)
area_IL = (6.5, 8.5, 9.5, 10, 9.6, 8.6, 7.2, 5.8, 4.4, 3.2)
area_IH = (1.70, 1.70, 1.66, 1.60, 1.50, 1.38, 1.26, 1.14, 1.02, .9)
area_IU = (.20, .48, .78, 1.0)                                         # share of the round it has run (both ways from where it lands)
#                the crown, from frame 3: radius, tongue length, heat
area_OR = (0, 0, 0, 0, 47, 56, 62, 65, 67, 68, 68.8, 69.4, 69.9, 70.3, 70.6, 70.9, 71.1, 71.3, 71.5, 71.6, 71.7, 71.8)
area_OL = (0, 0, 0, 0, 13, 17.5, 19, 19.6, 19.8, 19.6, 19.2, 18.6, 17.6, 16.4, 15, 13.4, 11.8, 10.2, 8.8, 7.4, 6.2, 5.0)
area_OH = (0, 0, 0, 0, 2.0, 2.0, 1.95, 1.85, 1.74, 1.62, 1.52, 1.44, 1.36, 1.28, 1.22, 1.16, 1.10, 1.05, 1.0, .96, .92, .88)


def area_hand(d, f):
    """her hand in frame f of the part cast"""
    if f >= 4: return d.hand
    p = area_HANDS[d.name][max(0, f - 1)]; return FX + p[0], FY + p[1]


@lru_cache(None)
def area_body(dn, grow=6, frames=None):
    """her silhouette (cast_area from frame 4, cast_hold, idle; or cast_area 0-3 with frames='rise'), grown by `grow` px"""
    m = np.zeros((H, W), np.uint8)
    for anim, sl in ((('cast_area', slice(0, 4)),) if frames == 'rise' else (('cast_area', slice(4, None)), ('cast_hold', slice(None)), ('idle', slice(None)))):
        for a in area_pose(anim, dn)[sl]: ys, xs = np.where(a[..., 3] > 0); m[ys + FY - 56, xs + FX - 34] = 1
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0 if grow else m > 0


def area_oval(a, r): return FX + math.cos(a) * r, FY + math.sin(a) * r * K


def area_drive(d, a, bow=9, n=24):
    """the way of the flame she drives down: from her hand to the ground point at angle a on the inner ring, bowing out away from her"""
    hx_, hy = d.hand; x1, y1 = area_oval(a, area_IR[0]); mx, my = (hx_ + x1) / 2, (hy + y1) / 2; ox, oy = mx - FX, my - (FY - 22); l = math.hypot(ox, oy) + 1e-6; cx, cy = mx + ox / l * bow, my + oy / l * bow
    s_ = np.linspace(0, 1, n); return [((1 - t) ** 2 * hx_ + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * hy + 2 * t * (1 - t) * cy + t * t * y1) for t in s_]


@lru_cache(None)
def area_land(dn):
    """-> (angle on the ground where the driven flame lands, bow of its way): beside her hand, its way keeps ~10 px off her body"""
    d = Dir(dn); D = cv2.distanceTransform((~area_body(dn, 0)).astype(np.uint8), cv2.DIST_L2, 5); hx_, hy = d.hand; best = None
    for deg, bow in ((g, b) for g in range(0, 360, 5) for b in (9, 13, 17, 21)):
        a = math.radians(deg); x, y = area_oval(a, area_IR[0]); P = area_drive(d, a, bow); far = [p for p in P if math.hypot(p[0] - hx_, p[1] - hy) > 9]
        c = math.hypot(x - hx_, y - hy) + 6 * sum(max(0, 12.5 - D[int(round(q)), int(round(p))]) for p, q in far) + .3 * (bow - 9)
        if best is None or c < best[0]: best = (c, a, bow)
    return best[1], best[2]


def area_palm(lay, d, x, y, k, f, cut=None):
    """the flame on her palm: five tongues that lean away from her head round a white-hot heart (bigger than Fire's three)"""
    if k <= .05: return
    lean = (.30 if x > FX + 2 else -.30 if x < FX - 2 else 0) * (1.6 if d.near else 1); k2 = k * (.70 if d.name == 'S' else 1)
    G = np.maximum(licks8(f, N, [(x + dx, y + 2, -math.pi / 2 + a + lean, l * k2, w * k, b, p, 2.0, 0, .08) for dx, a, l, w, b, p in
                                 ((-3, -1.05, 10, 4.5, .7, 0), (-1.5, -.5, 14, 5.5, .5, 1), (0, .05, 19, 7, .2, 2), (1.5, .6, 14, 5.5, -.5, 3), (3, 1.1, 10, 4.5, -.7, 4))], 3), 2.0 * blob(x, y, 5 * k, 4.3 * k))
    if cut is not None: G[cut & ((_gx - x) ** 2 + (_gy - y) ** 2 > 81)] = 0         # not on her head: only by the hand may it touch her
    steps(lay, G, (.26, .46, .68, .94, 1.22), (FIRE[2], FIRE[4], FIRE[5], FIRE[6], FIRE[8]), soft=.28, speck=4, hole=5)


def area_cast(d, f):
    """0-2 embers spiral into the hand she raises, a flame catches and swells; 4 the arm comes down: she drives it into the ground beside her hand (the inner ring starts there); 5-8 it burns out on her palm"""
    st = Stage(); lay = st.cast_back if d.away else st.cast; st.mark('caster_feet', FX, FY); x, y = area_hand(d, f); st.mark('emission', x, y)
    if f <= 3:
        tx, ty = area_hand(d, 3); U = area_body(d.name, 6, 'rise'); R_ = np.random.default_rng(21)
        for i in range(9):
            b, r, o = R_.uniform(0, 2 * math.pi), R_.uniform(17, 26), R_.uniform(-.8, 1.0); q = (f - o) / 2.6
            if not 0 <= q < 1: continue
            if (math.cos(b) * (FX - tx) + math.sin(b) * (FY - 24 - ty)) > 0: b += math.pi                      # they come from the open air, never out of her body
            P = []
            for v in (q, max(0, q - .16)): rr = r * (1 - v ** 1.4) + 2; P.append((tx + math.cos(b + 1.3 * v) * rr, ty + math.sin(b + 1.3 * v) * rr * .8))
            if any(U[int(round(v)), int(round(u))] and math.hypot(u - x, v - y) > 9 for u, v in P): continue
            lay.line([P[1], P[0]], FIRE[6] if q > .55 else FIRE[5] if q > .25 else FIRE[4], 1)
    area_palm(lay, d, x, y, (0, .40, .80, 1.12, .66, .48, .32, .18, 0)[f], f, area_body(d.name, 6, 'rise') if f < 4 else area_body(d.name))
    if f == 4:                                                         # driven down: a fat tongue along the way from the hand to the ground, wide where it lands
        a0, bow = area_land(d.name); P = area_drive(d, a0, bow); (x1, y1), (xp, yp) = P[-1], P[-6]; ang = math.atan2(yp - y1, xp - x1); ln = sum(math.dist(p, q) for p, q in zip(P, P[1:]))
        bend = math.atan2(P[0][1] - P[12][1], P[0][0] - P[12][0]) - math.atan2(P[12][1] - y1, P[12][0] - x1); bend = (bend + math.pi) % (2 * math.pi) - math.pi
        G = licks8(1, N, [(x1, y1, ang, ln * .96, 9, bend * .9, 1, 2.0, 0, .04)], 9, .3, .3, .9); burn(st.front if y1 > FY else st.back, G, speck=4); st.mark('ring_start', x1, y1)
    if f <= 7: st.pool(x, y, (11, 13, 16, 20, 24, 18, 13, 9, 6)[f], area_WARM, (.12, .18, .26, .34, .32, .20, .12, .07, .03)[f])
    return st


@lru_cache(None)
def area_tongues(n, seed):
    """tongues standing on a ring: [(angle on the ground, size, phase, bend, width)]. Three sizes, staggered, never evenly spaced"""
    r = np.random.default_rng(seed)
    return [((i + r.uniform(-.38, .38)) / n * 2 * math.pi, (1.2, .62, .9, .5, 1.05, .74)[i % 6] * r.uniform(.85, 1.15), r.uniform(0, 6.3), r.uniform(-.45, .45), r.uniform(.85, 1.15)) for i in range(n)]


def area_wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi


def area_crown(f, R, L0, hot0, tongues, born, die, low, wide, seed, sink=.55, fade=2.6):
    """tongues on the ring of radius R at frame f: each is born at born(i, angle), grows, sways, leans outward, and from die(i, angle) on sinks into the ground and shrinks to nothing.
    low: how much lower they stay right in front of her feet. -> list of tongues behind her feet line, list in front"""
    T = ([], [])
    for i, (ph_, sz, ph, bend, wd) in enumerate(tongues):
        age = f - born(i, ph_)
        if age < 0: continue
        grow = clamp(age / 1.4) ** .8; near = max(0, math.sin(ph_)); x, y = area_oval(ph_, R); td = die(i, ph_); lift = clamp((f - td + .6) / 2.8) * sink
        L = 2.2 * L0 * sz * grow * (1 - low * near * math.exp(-(math.cos(ph_) * R / 26) ** 2)) * (1.22 if age < 1.2 else 1) * (1 - clamp((f - td) / fade) ** 1.1) * (1.12 if near == 0 else 1)
        if L * (1 - lift) < 6.5: continue                                # too small to be a flame: it is gone, not a dot
        T[near > 0].append((x, y + 1 - 9 * lift, -math.pi / 2 + .46 * math.cos(ph_) + .10 * bend, L, min(wide(sz) * wd * (.8 + .2 * grow), .5 * L + 1), bend * .7, ph + f * .9, hot0 + .18 + .5 * lift + (.22 if age < 1 else 0), lift, .06))
    return T


def area_band(f, R, hot, share, a0, w=2.3):
    """the burning line on the ground under a ring (only the part it has run, both ways from a0) -> heat behind, heat in front"""
    X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X); n = wavp(31, a * 48 / (2 * math.pi), f * .3, 48, 32)
    dl = np.abs((a - a0 + np.pi) % (2 * np.pi) - np.pi); hd = np.exp(-(dl - share * np.pi) ** 2 / .4) if share < 1 else 0
    band = (1.35 + .5 * hd) - np.abs(r - R) / np.maximum(.9, w + .8 * n + 2.2 * hd) + .30 * n; band = np.where(dl <= share * np.pi + 1e-3, band, 0); band = np.clip(band, 0, 2) * (hot / 1.5); band = np.where(band > .3, band, 0)
    return np.where(Y < 0, band, 0), np.where(Y < 0, 0, band)


def area_heat(f, a0):
    """both rings at frame f -> (heat behind, heat in front, crown tongues (behind, in front))"""
    B = np.zeros((H, W), np.float32); Fr = B.copy(); TI, TO = ([], []), ([], [])
    if f < len(area_IR):                                               # the inner ring: low and quick, it runs round both ways from where her flame landed
        u = area_IU[f] if f < len(area_IU) else 1.0
        TI = area_crown(f, area_IR[f], area_IL[f], area_IH[f], area_tongues(23, 71), lambda i, a: abs(area_wrap(a - a0)) / math.pi * 2.6 - .4, lambda i, a: 3.3 + 1.0 * ((i * 5) % 7) / 7, .30, lambda sz: 4.4 + 2.8 * sz, 0, 0, 1.4)
        if f < 5: b, fr = area_band(f, area_IR[f], area_IH[f] * (1 - .22 * max(0, f - 3)), u, a0, 1.8); B = np.maximum(B, b); Fr = np.maximum(Fr, fr)
    if f >= 4:                                                         # the crown: it bursts out of the inner ring as that closes, tall and white-hot
        TO = area_crown(f, area_OR[f], area_OL[f], area_OH[f], area_tongues(41, 83), lambda i, a: 3.6 + .5 * abs(area_wrap(a - a0)) / math.pi,
                        lambda i, a: 11.2 + 4.6 * (.5 + .5 * math.sin(a * 2 + 1.3 + a0)) + .8 * ((i * 7) % 5) / 5, .46, lambda sz: 5.4 + 3.8 * sz, 1)
        if f < 12: b, fr = area_band(f, area_OR[f], area_OH[f] * (1 - .12 * max(0, f - 8)), 1.0, a0, 2.4); B = np.maximum(B, b); Fr = np.maximum(Fr, fr)
    for k, G in ((0, B), (1, Fr)):
        T = TI[k] + TO[k]
        if T: G[:] = np.maximum(G, licks8(f, N, T, 105 + k, .38, .22, .55))
    return B, Fr, TO


def area_soot(f, a0):
    """dark smoke torn off the tops of the tall tongues at the back (frames 8-15): ragged dark tongues that leave the tips, rise and lean outward, then thin out. -> its field"""
    T = []
    for i, (ph_, sz, ph, bend, wd) in enumerate(area_tongues(41, 83)):
        if math.sin(ph_) > -.2 or sz < .85: continue
        t0 = 7.4 + 1.6 * ((i * 3) % 5) / 5; age = f - t0; life = 6.0
        if not 0 <= age < life: continue
        k = age / life; x, y = area_oval(ph_, area_OR[f]); L = 2.2 * area_OL[min(int(t0), area_NR - 1)] * sz * (1.12 if math.sin(ph_) < 0 else 1) * .84
        x += math.cos(ph_) * (2 + 8 * k); y -= L * .62 + 12 * k ** .8; n = (17 + 10 * k) * min(1, age / 1.2)
        T.append((x, y + n * .3, -math.pi / 2 + .55 * math.cos(ph_) + .25 * bend, n, (11 + 4 * k) * wd, bend * 1.3, ph + f * .7, 1.5 * (1 - k ** 1.3), 0, .16))
    return licks8(f, N, T, 131, .45, .3, .6) if T else None


def area_sparks(f, a0):
    """sparks: a burst when the crown blazes up (frame 7), then a few that leave it as it tears; they rise, drift outward and cool"""
    out = []; r = np.random.default_rng(57)
    for i in range(30):
        b = r.uniform(0, 2 * math.pi); t0 = 7 + r.uniform(0, 1.2) if i < 18 else r.uniform(9, 16); life = r.uniform(4, 7); v = r.uniform(1.0, 2.2); up = r.uniform(1.8, 3.4); age = f - t0
        if not 0 < age < life: continue
        x, y = area_oval(b, area_OR[min(int(t0), area_NR - 1)] + 2 + v * age * 2.4); y -= 10 + up * age * (1 - .06 * age); out.append((x, y, math.cos(b) * v, -up * .9, age / life, 2 if i % 3 == 0 else 1))
    return out


def area_strokes(st, f, M, a0):
    """burnt strokes under the crown, short and ragged, all pointing outward (from frame 5); they fade at the end"""
    if f < 5: return
    k = 1 if f < 16 else (.8, .62, .46, .30, .16, .06)[f - 16]; lay = st.ground; r = np.random.default_rng(41); u = min(1, (f - 4) / 3)
    for i in range(26):
        b = (i + r.uniform(-.35, .35)) / 26 * 2 * math.pi; r0 = 58 + r.uniform(-3, 4); ln = r.uniform(7, 13) * u * k; wd = r.uniform(2.2, 3.6) * (.6 + .4 * k)
        if ln < 2.5 or abs(area_wrap(b - a0)) / math.pi * 1.0 > u + .02: continue
        x0, y0 = area_oval(b, r0); x1, y1 = area_oval(b, r0 + ln); m = np.zeros((H, W), np.uint8); cv2.line(m, (round(x0), round(y0)), (round(x1), round(y1)), 1, max(1, round(wd * (.75 + .25 * abs(math.cos(b)))))); m = m.astype(bool) & ~M
        lay.alpha = .34 if i % 3 else .44; lay.a[m] = 0; lay.put(m, hx('#2a1414'))
    lay.alpha = 1.0


def area_ring(d, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + area_R, FY); M = area_body(d.name); a0, _ = area_land(d.name)
    if f == 0: st.mark('ring_start', *area_oval(a0, area_IR[0]))
    B, Fr, TO = area_heat(f, a0); M8 = area_body(d.name, 8); B[M8] = 0; Fr[M8] = 0
    area_strokes(st, f, M, a0)
    S_ = area_soot(f, a0)                                              # smoke first: the crown burns in front of it
    if S_ is not None: S_[M8] = 0; steps(st.back, S_, (.20, .50, .90), (PUFF[2], PUFF[1], PUFF[0]), soft=.45, speck=8, hole=6)
    burn(st.back, B, speck=7); burn(st.front, Fr, speck=7); st.back.cut(M); st.front.cut(M)
    for i in range(12):                                                # the light the rings throw on the ground, under their flames only
        b = a0 + (i + .5) / 12 * 2 * math.pi
        if f < len(area_IR) and abs(area_wrap(b - a0)) <= (area_IU[f] if f < 4 else 1) * math.pi: x, y = area_oval(b, area_IR[f]); st.pool(x, y, 15, area_WARM, (.26, .28, .30, .28, .22, .16, .10, .06, .03, 0)[f])
        if f >= 3: x, y = area_oval(b, area_OR[f]); st.pool(x, y, 24, area_WARM, max(0, (0, 0, 0, .26, .36, .38, .36, .33, .30, .27, .24, .20, .16, .12, .09, .06, .04, .02)[min(f, 17)]))
    if f in (4, 5):                                                    # one flash as the crown bursts out (layer flash, may be left out)
        X, Y = _gx - FX, (_gy - FY) / K; r = np.hypot(X, Y); q = np.clip(1 - np.abs(r - area_OR[f] + 4) / 16, 0, 1) * (1.0 if f == 4 else .45) * (Y < 26) * ~M
        for lv, c in ((.15, (60, 22, 8)), (.40, (120, 52, 16)), (.70, (190, 100, 36))): st.flash.put(cv2.medianBlur((q > lv).astype(np.uint8), 5).astype(bool), c)
    P = [p for p in area_sparks(f, a0) if not M[int(round(p[1])), int(round(p[0]))]]; embers(st.debris, P, (FIRE[7], FIRE[6], FIRE[5], FIRE[4])); return st


def area_draw(d, phase, f): return area_cast(d, f) if phase == 'cast' else area_ring(d, f)


def area_timeline(d):
    E = []
    for j, (da, r) in enumerate(((10, 84), (172, 84), (-40, 86), (-140, 84), (60, 82))):   # preview only: slimes just outside the crown
        b = math.radians(da); x, y = area_oval(b, r); E += [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX, 1), round(y - FY + 3, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(16)]
    return {'len': 222 + area_NR * 50 + 300, 'moments': [100, 222, 272, 322, 372, 422, 522, 672, 822, 1022, 1222], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1100, 'idle')], 'sprites': E,
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'ring', 'at': 222}]}


def area_meta(d, phase):
    if phase == 'cast':
        a0, _ = area_land(d.name); x, y = area_oval(a0, area_IR[0])
        return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(1, 'hand_charged'), (4, 'release', {'starts_part': 'ring'})], 'ring_start_offset_from_feet': [round(x - FX), round(y - FY)],
                'note': 'cast and her pose cast_area share one clock (frame 4 = 222 ms, then 50 ms). On frame 4 she drives the flame into the ground beside her hand: start the part ring then (222 ms after the cast).'}
    return {'origin': 'caster_feet', 'next': None, 'ground_footprint': {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': area_R, 'radius_y_px': round(area_R * K)},
            'events': [(0, 'release'), (3, 'first_contact'), (3, 'damage_pulse', {'stage': 1, 'radius_px': 33}), (4, 'flash'), (7, 'full_reach'), (7, 'damage_pulse', {'stage': 2, 'radius_px': 66}), (12, 'flames_out'), (21, 'ground_clear')],
            'collision': {'shape': 'circle', 'center': 'caster_feet', 'radius_px': area_R, 'active_frames': [3, 7]},
            'note': 'drawn for each direction: the inner ring starts where her flame lands (beside her hand) and runs round both ways; it closes on frame 3 (372 ms after the cast), the crown reaches 66 px on frame 7 (572 ms). '
                    'The game hits the two stages 0.10 s and 0.25 s after it starts; to match the picture let them come with frames 3 and 7. The layer flash (frames 4-5) may be left out. The rings leave a gap round her silhouette (6 px).'}


VIEW['area'] = ((244, 200), lambda dn: (122, 134))
