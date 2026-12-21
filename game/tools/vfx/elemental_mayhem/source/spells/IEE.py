"""IEE - Glacial Boulder. Tier 3 projectile, 210 px/s, up to 160 px. Lumps of granite and splinters of ice are pulled into her one hand and freeze into a boulder that grows ice spikes;
she throws it down in front of her and it ROLLS: right through every enemy, pressing a trail of ice and snow into the ground, small crystals spring up where its spikes went in.
At the end of its way it bursts: blocks of granite with ice in them, flying spikes, a bank of freezing mist, and the ground freezes white with spikes stuck in it.
Parts: launch (from her hand to the ground) > roll_start > roll (loop: one full turn) > hit (it rolls on through) > impact > residue (loop) > residue_end.
Rock, shadow and trail are separate layers; the game moves the boulder and ends the roll."""
from dirs import *
from sim import rotm, cloud as cloud_
from IE import Fuse, icestone, spread, shard, hoar, vec, fused, TURN, cool, IC, RIME, WHITE, COLD, MISTC, _DN
from III import Blade, Chips, needle3, puffs, shoot, TONE, COLD as GLOW
from EEE import Billow, _flight
from E import bit, _C, _speck
from FFE import Puffs, surge
from FEE import her, need, soft, table, escape, hand, off_her, stream

ID, NAME, TIER = 'IEE', 'Glacial Boulder', 3
N, RUN, STEP, SPEED = 12, 6, 10.5, 210.                                 # frames of the loop = one full turn; frames of roll_start; px per 50 ms; px per second
R = STEP * N / (2 * math.pi)                                            # 20.05 px: rolling radius, one turn = 126 px of way
DELAY, HO, GO = 260, 9, 5                                               # the game's projectile starts at her feet after 260 ms; at 450 ms (frame HO) the boulder touches the ground; frame in which it leaves her hand
U0 = SPEED * (HO * 50 - DELAY) / 1000                                   # 39.9 px: where it touches the ground
END, NL, NH, NI, NR, NE_ = 5, 12, 8, 18, 16, 12                         # loop frame after which it bursts in the preview (155.4 px in front of her); frames of launch, hit, impact, residue, residue_end
PER = STEP * N
CLEAR = {'N': 16, 'NE': 10, 'NW': 10}                                  # away from the viewer the touch lies just over her head: the trail and the snow begin this much farther out
PH = {'launch': (NL, 50, False), 'roll_start': (RUN, 50, False), 'roll': (N, 50, True), 'hit': (NH, 50, False), 'impact': (NI, 50, False), 'residue': (NR, 50, True), 'residue_end': (NE_, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'projectile', 'origin': 'projectile_ground', 'body': 'cast_hold'}}
VIEW = {'forward': ((320, 330), lambda dn: (round(160 - DIRS[dn][0] * 100), round(180 - DIRS[dn][1] * (118 if DIRS[dn][1] < 0 else 108))))}

C_ = lambda *c: [hx(i) for i in c]
GRAN = C_('#100f28', '#1e1f44', '#34395f', '#505a80', '#7683a5', '#b4c6da')              # granite of the approved original, dark -> light
SNOW = C_('#5a6ea6', '#88a2d0', '#b8d2ee', '#e2f1fb', '#fbfeff')                          # thrown snow: shade -> sunlit
SHEETC = C_('#35498a', '#5a7cba', '#86aad8', '#a9c9e8', '#d6ecf9')                        # frozen ground: rim -> lit
WHITEB = dict(rock=COLD[1:] + COLD[5:], ice=WHITE, rime=WHITE[:4], line=COLD[1], iline=COLD[2], shade=False)
LUM = (((.45, -.3, .35), .62), ((-.5, .2, .4), .6), ((-.2, -.5, -.35), .62), ((.3, .5, -.3), .6), ((.1, .3, .6), .5))      # the lumps the granite is made of
SPB = [(v, l, w * .82, s) for v, l, w, s in spread(11, 14, .72, 1.12, 1.35)]                                                    # its spikes
RB, GROW = 19.5, .95                                                    # radius of the granite core (with its lumps it reaches the rolling radius); share of the spikes' full length
BASE = rotm(.5, .3, 0)


def angle(T): return 2 * math.pi * T / N
def hop(T):
    """height over the ground: it lands hard after the throw and bounces once; while it rolls the spikes lift it, one hop and a short one per turn: down at T = 0 and T = 7"""
    if T < 0: s = clamp((T + RUN) / RUN); return 6.0 * 4 * s * (1 - s)
    t = T % N; return 3.2 * 4 * (t / 7) * (1 - t / 7) if t < 7 else 1.4 * 4 * ((t - 7) / 5) * (1 - (t - 7) / 5)


def boulder(lay, d, x, y, a, z=0.0, s=1.0, g=1.0, apart=0.0, white=False, floor=True):
    """the boulder. floor: (x, y) = the ground point under it, z = height of its lowest point; else (x, y) = its middle. g = how far the spikes have grown, apart = the lumps have not met yet"""
    r = RB * s; M = d.spin(a) @ BASE; L = [(tuple(np.array(o) * (1 + 1.7 * apart)), q) for o, q in LUM]
    if floor: F = Fuse(x, y, int(R * s + z + r * 2.3 + 8), floor=True); at = tuple(-_DN * (R * s + z))
    else: F = Fuse(x, y, int(r * (2.4 + 1.8 * apart) + 8)); at = (0, 0, 0)
    icestone(F, r, M, at, 5, SPB if g > .04 else (), g * GROW, L, rime=.20, vein=.045, faces=16); F.draw(lay, **(WHITEB if white else dict(rock=GRAN))); return F


def shadow(st, x, y, z=0.0, s=1.0): k = s * (1 - .012 * z); st.shade(x + 2, y + 1, R * 1.30 * k, R * .62 * k, .30); st.shade(x + 1, y + 1, R * .95 * k, R * .44 * k, .48)


# ------------------------------------------------------------------------------------------------ what it leaves while it rolls: everything lies still in the world, so in the boulder's frame it runs back
def alive(ev, T, life, rel, stop=None):
    """ages of an event that comes back every loop: born at ev, ev + N, ... but not before rel and not after stop"""
    return [T - b for b in (ev + k * N for k in range(-3, 4)) if 0 <= T - b < life and b >= rel and (stop is None or b < stop)]


def back_to(T, a, stop): return a if stop is None else a - (T - END)


LEN = 76                                                                # px of trail behind the boulder: farther back it has thawed (when the loop begins the boulder is 103 px out: the trail stays 27 px clear of her feet)
GOUGE = ((6, -6, 4.6), (33, 5, 3.6), (58, -3, 5.0), (80, 7, 3.4), (101, -5, 4.2), (118, 3, 3.2))      # where its spikes stabbed into the ground: px along one turn, px aside, size


def iceway(st, d, T, start=None, close=0.0):
    """the trail: a pressed band of glassy ice in hoarfrost, swelling into a sheet four times per turn (the game lays an ice field every 27 px), a ridge of thrown snow on either side, holes where the spikes went in"""
    u, v = d.field(); w = u + STEP * T; G = st.ground
    n1 = wavp(31, w / PER * 9, v / 9, 9, 32); n2 = wavp(32, w / PER * 23, v / 4 + 3, 23, 32); n3 = wavp(33, w / PER * 46, v / 2.2, 46, 32)
    pa = (w % (PER / 4)) / (PER / 4); bump = np.exp(-((pa - .5) / .24) ** 2)
    far = np.clip((u + LEN * (1 - close)) / 26, 0, 1); hit = 0
    if start is not None: start += CLR(d.name); far = far * np.clip((w - start + 4) / 5, 0, 1); hit = np.exp(-((w - start - 3) / 9) ** 2)
    open_ = np.clip((3 - u) / 7, 0, 1) * far; hw = (10.5 + 4.0 * bump + 1.8 * n1 + 5.0 * hit) * open_ * (1 - .4 * close); e = np.abs(v + 1.3 * n1)
    lit = np.where(v > 0, 1, -1) * (d.ax * .62 + d.ay * .74) < 0
    ridge = (e < hw + 4.2 + 2.2 * n2) & (hw > 2.4); frost = (e < hw - .4) & (hw > 1.8); glass = (e < hw * (.48 + .18 * bump) + 1.2 * n2 - .6) & (hw > 4.5)
    put = lambda m, c, k=7: G.put(_speck(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), k), c)
    rim = cv2.dilate(ridge.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~ridge
    put(rim & ~lit, SNOW[0], 3); put(ridge & ~lit, SNOW[2]); put(ridge & lit, SNOW[4]); put(frost, SHEETC[3]); put(frost & (n3 > .45), SHEETC[2], 5)
    put(glass, IC[3]); put(glass & ~np.roll(glass, -2, 0), IC[2], 4); put(glass & (np.sin(v * 1.5 + 2.5 * n2 + w * (8 * math.pi / PER)) > .80), IC[4], 4); put(glass & (n3 > .78), IC[5], 3)
    for w0, v0, s in GOUGE:
        for k in range(-2, 2):
            uu = w0 + k * PER - STEP * T
            if not -LEN * (1 - close) + 10 < uu < -3 or (start is not None and uu + STEP * T < start + 6): continue
            x, y = d.P(uu, v0); q = s * .75 * (1 - .5 * close); c, sn = d.dx * q * 1.3, d.dy * q * 1.3; G.line([(x - c, y - sn), (x + c, y + sn)], SHEETC[1], 3); G.line([(x - c * .7, y - sn * .7), (x + c * .7, y + sn * .7)], SHEETC[0], 1); G.px(x + d.ax * 2.5 - .5, y + d.ay * 2.5, SNOW[4], 2, 1)      # a torn slot along the way, not a hole: round dark holes in a row would read as eyes


SPRIG = ((20, -5, 10, -.35, 0), (25, -1, 6, .25, .4), (66, 6, 13, .40, 0), (71, 2, 7, -.2, .5), (106, -3, 9, .1, .2))      # little crystals that spring up where a spike went in: px along one turn, px aside, height, lean, delay


def sprigs(st, d, T, start=None, close=0.0, age=0.0):
    for j, (w0, v0, h, ln, b) in enumerate(SPRIG):
        u = (w0 - STEP * T) % PER - PER; a = -u / STEP + age - 1 - b
        if (start is not None and u + STEP * T < start + 6 + CLR(d.name)) or u < -LEN * (1 - close): continue
        g = shoot(a, 1.18) * (1 - clamp((a - 5.5 + 4 * close) / 3)) if a >= 0 else 0
        if g * h < 2.5: continue
        x, y = d.P(u, v0); lay = st.trail if y < FY else st.front; st.shade(x + 2, y + 1, 4, 2); Blade(x, y, h, 1.7 + h * .10, ln, tip=.26, seed=j * 7 + 3, tilt=.3).draw(lay, g, 2 if a < 1 else 0)


def _snow():
    """one loop of thrown snow: (birth, u, v, speed back, speed aside, size, life, lift, look). Thick where it comes down, thin while it rolls"""
    r = np.random.default_rng(91); out = []
    for i, b in enumerate((0, 0, 0, 0, 0, .5, 1.2, 2, 3, 4, 5, 6, 7, 7, 7, 7, 7.5, 8.4, 9.4, 10.4, 11.2)):
        hard = b < 1 or 7 <= b < 8; sd = 1 if i % 2 else -1
        out.append((b, r.uniform(-14, -3) if hard else r.uniform(-17, -8), sd * (r.uniform(11, 16) if hard else r.uniform(5, 12)), r.uniform(-1.5, 1), sd * (r.uniform(2.0, 3.6) if hard else r.uniform(.6, 1.6)), r.uniform(8.6, 12.0) if hard else r.uniform(6.0, 8.6), r.uniform(4.6, 5.4), r.uniform(.6, 1.6), r.uniform(0, 6.28)))
    return out


SNOWP = _snow()
LANDP = ((.2, 5.0, 9.0, 6.0, 16), (.8, 3.4, 6.0, 5.0, 15), (1.4, 4.6, 8.0, 5.6, 12), (2.4, 4.0, 6.4, 5.2, 15), (2.95, 5.4, 9.4, 6.2, 16), (3.5, 3.6, 6.0, 4.8, 16), (4.2, 4.8, 8.4, 5.8, 14), (5.3, 3.6, 6.4, 5.0, 14), (5.85, 4.8, 7.6, 5.4, 16))      # the blow with which it lands: angle, speed, size, life, place


def snow(d, T, rel=-99, stop=None, near=None):
    B = Billow(1)
    for b, u, v, vu, vv, size, life, up, ph in SNOWP:
        for a in alive(b, T, life, rel, stop):
            q = u - STEP * back_to(T, a, stop)
            if rel > -50 and q + STEP * T < -STEP * RUN + 2 + 1.8 * CLR(d.name): continue      # nothing flies back over her
            x, y = d.P(q, v); B.P.append(dict(f=-a, x=x, y=y, vx=d.dx * vu + d.ax * vv, vy=d.dy * vu + d.ay * vv, r=size, life=life, z=1.0, up=up, d=.80, ph=ph, k=0, w=1.0))
    if rel > -50 and T < 0 and T - land(d.name)[0] + .6 > 0:
        Tl, wl = land(d.name); x, y = d.P(wl - STEP * T); a = T - Tl + .6
        for i, (g, v, r, l, o) in enumerate(LANDP):
            q = max(0, -(d.dx * math.cos(g) + d.dy * math.sin(g)))
            if d.away and q > -.25: continue                         # away from the viewer only what flies on ahead: the rest would burst round her head
            v *= 1 - .8 * q; o *= 1 - .6 * q; B.P.append(dict(f=-a, x=x + math.cos(g) * o, y=y + math.sin(g) * o * K, vx=math.cos(g) * v, vy=math.sin(g) * v * K, r=r, life=l, z=1.0, up=.5, d=.76, ph=i * 1.7, k=0, w=1.0))
    if near is not None: B.P = [p for p in B.P if (B.at(p, 0)[1] >= FY - 1) == near]
    return B


CHIPS = [(b, -np.random.default_rng(93 + i).uniform(0, 10), (1 if i % 2 else -1) * np.random.default_rng(193 + i).uniform(6, 13), np.random.default_rng(293 + i).uniform(-3, 2), (1 if i % 2 else -1) * np.random.default_rng(393 + i).uniform(.8, 2.2), np.random.default_rng(493 + i).uniform(4, 7), np.random.default_rng(593 + i).uniform(1.7, 3.0), i) for i, b in enumerate((0, 0, .5, 2.2, 4.5, 7, 7, 7.6, 9.6))]


def chips(st, d, T, rel=-99, stop=None):
    """splinters of ice and crumbs of granite that the spikes tear out of the ground"""
    for b, u, v, vu, vv, vz, s0, i in CHIPS:
        for a in alive(b, T, 5.6, rel, stop):
            t = min(a, 2 * vz / 1.7); z = max(0, vz * t - .85 * t * t); q = u + vu * t - STEP * back_to(T, a, stop); x, y = d.P(q, v + vv * t); s = s0 * (1 if a < 4 else (5.6 - a) / 1.6)
            if s < 1.1 or (rel > -50 and q + STEP * T < -STEP * RUN + 2 + CLR(d.name)): continue
            lay = st.trail if y < FY else st.front; th = a * 1.4 + i
            if i % 3: shard(lay, x, y - z - 1, s * 2.8, max(1.1, s * .55), (math.cos(th), math.sin(th), .35), i * 5 + 1)
            else: bit(lay, x, y - z, s, i, t * .7, GRAN)


def roll(st, d, T, rel=-99):
    """the boulder rolling. The canvas hangs on the game's projectile; in roll_start the boulder may still be up in the air over it or a little ahead (see lift)"""
    s = size(T); g = spikes(T); z = hop(T); start = None if rel < -50 else -STEP * RUN; o = (0, 0); x, y = FX, FY
    if rel > -50:
        t = HO + RUN + T; gx, gy, h = place(d, t); ax, ay = d.P(U0 + STEP * (t - HO)); o = (FX - ax, FY - ay); x, y = gx + o[0], gy + o[1]; z = h - R * s
    st.mark('projectile_ground', FX, FY); st.mark('shadow_center', x, y); st.mark('projectile_center', x, y - (R * s + z) * _C)
    q = 1 - .65 * clamp(table(lift(d.name), HO + RUN + T) / 14) if rel > -50 and d.away else 1      # high over her head its shadow and its light on the ground are small and faint
    cool(st, x, y, T, 1.2 * q); iceway(st, d, T, start); sprigs(st, d, T, start); chips(st, d, T, rel)
    shadow(st, x, y, z, s * q); boulder(st.projectile, d, x, y, angle(T), z, s=s, g=g)      # the spikes shoot out as it rolls away from her
    snow(d, T, rel, near=False).draw(st.trail, 0, cols=SNOW); snow(d, T, rel, near=True).draw(st.front, 0, cols=SNOW); return st if rel < -50 else off_her(st, d, 4, o)


# ------------------------------------------------------------------------------------------------ the throw: out of her one hand
SIZES = (.30, .42, .54, .64, .72, .76, .78, .79, .80)                   # it grows on her hand and on its way down, and goes on growing while it rolls away (roll_start): it gathers ice
ICE = (0, .04, .14, .26, .36, .42, .46, .50, .54)                       # how far its spikes have grown: short while it is near her, they shoot out on its way (roll_start)
APART = (1.0, .62, .30, .10, 0, 0, 0, 0, 0)                             # the lumps fly together


@lru_cache(None)
def _spot(dn, i):
    """middle of the boulder while it forms (picture i): its own radius and 6 px beyond her palm in the direction of the cast, and moved on until it lies off her"""
    d = Dir(dn); hx, hy = hand(d, i); r = RB * SIZES[i] * 1.2; n = math.hypot(d.dx, d.dy); x, y = hx + d.dx / n * (r + 6), hy + d.dy / n * (r + 6) - (0 if d.away else r * .25)
    tmp = Lay(); boulder(tmp, d, x, y, angle(GO - HO - RUN) - .35 * (GO - i), s=SIZES[i], g=ICE[i], apart=APART[i], floor=False); e = escape(d, True); k = need(tmp.on(), her(dn, min(i, 4), 2), e); return x + e[0] * k, y + e[1] * k


def place0(d, t):
    """ground point under the boulder and the height of its middle, t frames after the start, on the canvas of her feet (before it is kept off her)"""
    if t <= GO:
        i = int(clamp(t, 0, GO)); a, b = _spot(d.name, i), _spot(d.name, min(i + 1, GO)); x, y = lerp(a[0], b[0], t - i), lerp(a[1], b[1], t - i); g = FY + d.dy * 10 + 2; return x, g, (g - y) / _C
    if t < HO:                                                         # thrown: toward the viewer it stays beside her and swings in front only as it comes down
        s = (t - GO) / (HO - GO); x0, y0 = _spot(d.name, GO); g0 = FY + d.dy * 10 + 2; h0 = (g0 - y0) / _C; x1, y1 = d.P(U0)
        arc = 5 if d.near else 14 if d.away else 9; sx = s ** 2.2 if d.near else s; return lerp(x0, x1, sx), lerp(g0, y1, s), lerp(h0, R * SIZES[min(HO - 1, int(t))], s * s) + arc * 4 * s * (1 - s)
    T = t - HO - RUN; x, y = d.P(U0 + STEP * (t - HO)); return x, y, R * size(T) + hop(T)


def size(T): return 1.0 if T >= 0 else lerp(SIZES[-1], 1.0, back(clamp((T + RUN + 1) / RUN), 1.2))
def spikes(T): return 1.0 if T >= 0 else lerp(ICE[-1] + .04, 1.0, back(clamp((T + RUN + 1) / RUN), 1.3))


@lru_cache(None)
def lift(dn):
    """how far it must go up over her head (facing away) or on along its way (else) after the release and in roll_start, frame by frame, so that it never lies on her"""
    d = Dir(dn); e = escape(d); req = {GO: 0}
    for t in range(GO + 1, HO + RUN):
        gx, gy, h = place0(d, t); T = t - HO - RUN; s_ = SIZES[t] if t < HO else size(T); tmp = Lay(); boulder(tmp, d, gx, gy - h * _C, angle(T), s=s_, g=ICE[t] if t < HO else spikes(T), floor=False); req[t] = need(tmp.on(), her(dn, 4, 3), e)
    return soft(req)


def place(d, t):
    gx, gy, h = place0(d, t)
    if GO < t < HO + RUN:
        k = table(lift(d.name), t); e = escape(d)
        if d.away: h += k / _C
        else: gx += e[0] * k; gy += e[1] * k
    return gx, gy, h


@lru_cache(None)
def land(dn):
    """(loop time, place along the way) where it first touches the ground after the throw"""
    d = Dir(dn); K_ = lift(dn)
    if d.away:
        for t in range(HO, HO + RUN):
            if K_.get(t, 0) < 1: return t - HO - RUN, STEP * (t - HO - RUN)
        return 0, 0.0
    return -RUN, -STEP * RUN + K_.get(HO, 0.0)


def CLR(dn): return max(CLEAR.get(dn, 0), land(dn)[1] + STEP * RUN)


def launch(st, d, f):
    sg = 1 if d.hand[0] >= FX else -1; hx_, hy = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); away = d.away; cast = st.cast_back if away else st.cast; proj = st.cast_back if away else st.projectile; r = np.random.default_rng(4)
    k = (.5, .8, 1.0, .95, .85, .70, .45, .28, .15, .06, 0, 0)[f]; k and st.pool(hx_ + sg * 3, hy, 14 + 18 * k, GLOW, .50 * k)
    if f < HO:
        s = SIZES[f]; rr = RB * s * 1.1; a = angle(f - HO - RUN) if f > GO else angle(GO - HO - RUN) - .35 * (GO - f); gx, gy, h = place(d, f); x, y = gx, gy - h * _C
        st.mark('projectile_center', x, y); st.mark('projectile_ground', gx, gy)
        if f >= 2: shadow(st, gx, gy, (gy - y) / _C - R * s, s * (.6 + .4 * clamp((f - 2) / 4)))
        if f > GO: cool(st, gx, gy, f, .3 + .15 * (f - GO))
        if f < 4:                                                      # splinters of ice and crumbs of granite are pulled into her hand
            for i in range(22):
                a0, r0, b = i * 2.4 + r.uniform(-.3, .3), r.uniform(18, 34), -1.6 + 4.6 * i / 22; q = (f - b) / 2.4
                if not 0 <= q < 1 or math.cos(a0) * sg < -.5: continue
                p = lambda q: (x + math.cos(a0 + 1.3 * q) * (r0 * (1 - q) + rr * .7), y + math.sin(a0 + 1.3 * q) * (r0 * (1 - q) + rr * .7) * .85); cast.line([p(max(0, q - z_)) for z_ in (.24, .12, 0)], COLD[2 if q < .35 else 3 if q < .75 else 5], 1); cast.px(*p(q), IC[5] if i % 3 else GRAN[4], 2)
        if f <= GO: stream(cast, d, f, x, y, rr, (IC[3], IC[5]), w=1.5 + .22 * f, seed=2); boulder(proj, d, x, y, a, s=s, g=ICE[f], apart=APART[f], floor=False)      # ice pours out of her palm into it
        else: boulder(proj, d, gx, gy, a, z=max(0, (gy - y) / _C - R * s), s=s, g=ICE[f])
    if f >= GO:                                                        # cold breath sinks from the hand that threw it, and frost sparkles round it
        e = f - GO; h = (.8, 1, .95, .85, .7, .52, .36)[e]; X, Y = d.hand; X += 2 * sg * d.near; P = [(X + ox * sg, Y + oy + .9 * e * (1 + .2 * j), rr_ * h, 1.0 if e < 4 else 1.4 - .1 * (e + 1)) for j, (ox, oy, rr_) in enumerate(((0, 2, 4.4), (4, 5, 3.6), (1, 8, 3.2)))]
        tmp = Lay(); puffs(tmp, P, cols=MISTC, w=e / 7, seed=33); m = tmp.on() & ((_gx - FX) * sg > (7 if d.near else 9)); cast.a[m] = tmp.a[m]
        for j in range(3): a_ = j * 2.1 + f * 1.3; X1, Y1 = X + sg * (3 + 6 * math.cos(a_)), Y + 5 * math.sin(a_) - e; q = (f + j) % 3; cast.px(X1 - q, Y1, IC[4], 2 * q + 1, 1); cast.px(X1, Y1 - q, IC[4], 1, 2 * q + 1); cast.px(X1, Y1, IC[5])
    return off_her(st, d, f)


# ------------------------------------------------------------------------------------------------ it rolls through an enemy
@lru_cache(None)
def _through(dn):
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); B = Billow(71)
    for s in (-1, 1): B.add(0, 5, FX, FY, ang=(g + s * .5, g + s * 1.9), speed=(5.5, 10), size=(6, 9.4), life=(5.4, 8.0), even=True, drag=.75, rad=13, z=(0, 9), up=(.2, .9))
    return B, Chips(72).add(0, 7, FX, FY, z=(12, 28), ang=(g - 1.9, g + 1.9), sp=(3, 7), up=(3, 8), size=(1.6, 3.0), g=2.0, spread=12)


RAYH = ((.0, .55, 30), (.95, .3, 22), (-.85, .4, 26), (2.3, .2, 18), (-2.3, .55, 20), (1.6, .95, 16), (-1.55, .85, 18))


def through(st, d, f):
    """the hit: a white blow of cold, splinters and snow jump off, the ground there freezes; the boulder rolls on"""
    st.mark('impact_center', FX, FY); B, C = _through(d.name); hoar(st.ground, FX, FY + 1, 21 * min(1, .55 + .25 * f), 3.0, 1 - clamp((f - 4.5) / 3.5))
    if f < 3:
        w = (1, .7, .35)[f]; st.pool(FX, FY, 40 * w + 10, GLOW, .5 * w); y0 = FY - R * _C
        for i, (b, e, L) in enumerate(RAYH):
            v = vec(d, b, e); q = math.hypot(v[0], v[1]); L = L * (.7, 1.0, .6)[f]; o = (6, 12, 24)[f]
            if q > .25: needle3(st.impact, FX + v[0] * (o + L), y0 + v[1] * (o + L), math.atan2(v[1], v[0]), L * q, (2.0, 2.2, 1.4)[f], seed=60 + i, up=3, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=IC[3])
    B.draw(st.back, f + .6, cols=SNOW, y1=FY + 4); C.draw(st.debris, f, melt=3); B.draw(st.front, f + .6, cols=SNOW, y0=FY + 4); return st


# ------------------------------------------------------------------------------------------------ it bursts
BURST = ((.0, .35, 70, 6.0), (.75, .55, 54, 5.2), (-.70, .48, 60, 5.4), (.38, 1.15, 50, 5.0), (-1.45, .40, 42, 4.6), (1.70, .30, 46, 4.8), (2.65, .75, 42, 4.8), (-2.40, .52, 38, 4.4), (3.1, .2, 30, 4.0), (-.35, .92, 46, 4.8), (1.15, .1, 40, 4.6), (-1.95, .15, 34, 4.2))      # spikes that shoot out: (way, steepness, length, width)
RAYS = ((.30, .42, 80), (-.28, .75, 66), (1.15, .9, 52), (-1.0, .95, 58), (2.2, .35, 44), (-2.0, .30, 46), (-.95, .05, 56), (.55, .02, 60))      # needles of white light between them
REST = ((54, -16, 10.5, 10.5, 2.3), (32, 34, 8.8, 12.5, 2.0), (26, -44, 9.2, 11.5, 2.4), (76, 18, 7.4, 8.0, 2.1), (-26, 32, 7.0, 9.5, 2.4), (64, 48, 5.8, 11.5, 2.2), (-24, -36, 6.2, 12.0, 2.1), (8, 58, 5.4, 10.0, 2.3))      # blocks of granite with ice in them: px along the way, px aside, size, upward speed, length of the crystal
POSE = ((.62, -.70, .35), (-.55, -.72, .42), (.30, -.86, .40), (.80, -.48, .36), (-.78, -.50, .38), (-.25, -.88, .40), (.50, -.80, .33), (-.40, -.80, -.30))
STUCK = ((-1.25, 6, 40, .12, 5), (-2.0, 12, 26, -.24, 5.6), (-.35, 14, 20, .46, 6), (.25, 44, 16, .80, 6.4), (2.75, 40, 15, -.78, 6.8), (1.20, 38, 13, .30, 7.2), (-2.55, 46, 12, -.60, 7.4), (-.85, 50, 14, .60, 7.0), (1.85, 50, 11, -.20, 7.8), (3.35, 30, 12, -.50, 7.6), (.85, 26, 10, .55, 8.0))      # spikes that come down and stay stuck in the frozen ground, leaning away from the middle: (angle, distance, height, lean, born)
RS_ = 56                                                                # radius of the frozen ground


def _sheetfield():
    X, Y = _gx - FX, (_gy - FY - 1) / K; rho = np.hypot(X, Y); th = np.arctan2(Y, X); n = .15 * np.sin(5 * th + 1.3) + .10 * np.sin(9 * th + 4.1) + .07 * np.sin(14 * th + 2.0) + .08 * wavp(55, X / 14, Y / 14, 32, 32); return rho, n


SHF = _sheetfield()


def sheet(st, r, gone=0.0):
    """the frozen ground round the burst: glassy ice in the middle, hoarfrost round it, a ragged rim of snow. gone: it thaws from the edge and breaks into islands"""
    if r < 3 or gone > .97: return
    rho, n = SHF; e = r * (1 + n) - rho
    if gone > 0: e = e - gone * (r * 1.3) + 7 * gone * wavp(56, (_gx - FX) / 9, (_gy - FY) / 7, 32, 32)
    G = st.ground; on = e > 0
    if not on.any(): return
    put = lambda m, c, k=9: G.put(_speck(cv2.medianBlur(m.astype(np.uint8), 3).astype(bool), k), c)
    put(on, SNOW[2]); put(on & (_gy > FY + 2 + (rho * K * .35)), SNOW[1], 12); put(e > 3.2, SHEETC[3]); put((e > 3.2) & (n > .08), SHEETC[2], 6); put(e > r * .40, IC[3]); put((e > r * .40) & (e < r * .40 + 2.2) & (_gy > FY), IC[2], 5); put((e > r * .55) & (np.sin((_gx - FX) * .32 + n * 9) > .86), IC[4], 4)
    G.put(cv2.dilate(on.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~on & (_gy > FY - 2), SHEETC[0])


@lru_cache(None)
def _blocks(dn):
    """-> every block with its flight. None comes to rest right behind the tall spike: together they would look like a figure"""
    d = Dir(dn); O = []
    for i, (u, v, s, vz, l) in enumerate(REST):
        D, g = math.hypot(u, v), math.atan2(v, u); x0 = FX + 5 + 3 * d.dx; x, y = d.P(u, v); t = .05 if x >= x0 else -.05
        for _ in range(24):
            x, y = d.P(u, v)
            if not (FY - 56 < y < FY and abs(x - x0) < 21): break
            g += t; u, v = D * math.cos(g), D * math.sin(g)
        O.append((u, v, s, l, _flight(D, 14, vz, 2.5), i))
    return O


def blocks(st, d, age, sink=0.0):
    I = []
    for u, v, s, l, (at, t1, V), i in _blocks(d.name):
        D = math.hypot(u, v); w, z = at(max(0, age - .15 * (i % 3))); k = min(1, lerp((26, 30, 24, 32)[i % 4] / D, 1, w / D)); x, y = d.P(u * k, v * k); s *= max(0, 1 - sink * (1.0 + .45 * ((i * 3) % 5) / 5)); roll_ = lambda a: min(a, t1) * min(.75, V / max(s, 1) * .5) + max(0, at(max(0, a))[0] - at(t1)[0]) / max(s, 1) * .6 * (a > t1)
        if s > 1.7: I.append((y, lambda x=x, y=y, z=z, s=s, l=l * (1 - .5 * sink), a=roll_(age) - roll_(60), vx=d.dx * u + d.ax * v, vy=d.dy * u + d.ay * v, i=i: (st.shade(x + s * .4, y + s * .15, s * 1.25 * (1 - min(.5, z / 90)), s * .58 * (1 - min(.5, z / 90))), fused(st.at(y), x, y - z - s * .55, s, l, TURN(vx, vy, a) @ aim_(POSE[i]), i))))
    return I


def aim_(p):
    from IE import aim
    return aim(p)


@lru_cache(None)
def crown(dn):
    d = Dir(dn); B = []
    for i, (a, r_, h, ln, t0) in enumerate(STUCK):
        c, s = math.cos(a), math.sin(a); w = 2.0 + h * .115; x, y = FX + c * r_ + 3 * d.dx, FY + s * r_ * K + 3 * d.dy; B.append((Blade(x, y, h, w, ln, tip=.17 if h > 22 else .25, seed=500 + i * 7, tilt=.26 + .26 * s, dim=1 if i == 1 else 0, hit=1.15), t0, i))
        if h > 22: m = 1 if i % 2 else -1; B.append((Blade(x + w * 1.15 * m, y + 2, h * .46, w * .66, ln + .30 * m, tip=.22, seed=530 + i, tilt=.3, hit=1.15), t0 + 1, i + 3))
    return B


def stand(st, d, f, melt=0.0):
    I = []
    for b, t0, i in crown(d.name):
        a = f - t0; g = shoot(a, b.hit) * (1 - clamp((melt - .05 - .035 * (i % 6)) / (.42 + b.ln * .010)) ** 1.15)
        if a >= 0 and g * b.ln > 2.5: I.append((b.y, lambda b=b, g=g, a=a: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, (3, 2, 1)[int(a)] if a < 3 else 0))))
    return I


@lru_cache(None)
def _mist(dn):
    """the bank of freezing mist and snow that the burst throws out along the ground"""
    d = Dir(dn); A, B, P = Puffs(), Puffs(), Puffs(); surge(A, B, 1, FX, FY + 1, 17, 9.0, 10.5, 30, 12, seed=3); sq = 1 if abs(d.dy) < .1 else .78 if abs(d.dy) < .9 else .62
    for i, (u, v, z, r1, vz, b0, life) in enumerate(((2, 2, 10, 22, 1.0, 1.4, 9), (22, -15, 10, 18, .8, 2, 9.5), (18, 19, 11, 16, 1.2, 2, 9), (-16, -10, 9, 15, .8, 2, 8.4), (38, 4, 9, 15, .6, 2.6, 10), (5, -5, 25, 14, 1.4, 2.6, 8), (30, 22, 8, 13, .6, 3, 8.5), (-9, 18, 8, 13, .5, 2.4, 8))):
        u *= sq; x, y = d.P(u, v, z); q = d.P(u * .12, v * .12); P.add(b0, x, y, q[0] - FX, q[1] - FY - vz, r1 * .45, r1, 2.2, life, -1, 0, .86, .06, z=z * .4 + d.dy * u * .3, seed=i * 7 + 2 + ord(dn[0]), tear=.34)
    return A, B, P


def impact(st, d, f):
    A, B, P = _mist(d.name); w = (1.0, 1.0, .88, .74, .62, .52, .44, .36, .30, .25, .22, .20, .19, .18, .18, .18, .18, .18)[f]; st.mark('impact_center', FX, FY); st.mark('projectile_ground', FX, FY); Z = R * _C
    st.pool(FX + d.dx * 8, FY + d.dy * 8, 44 + 50 * w ** .6, GLOW, .60 * w); f < 9 and st.pool(FX, FY, 26 + 36 * w, (130, 214, 255), .30 * w)
    iceway(st, d, END, close=clamp((f - 2) / 13)); sprigs(st, d, END, close=clamp(f / 6), age=f); sheet(st, RS_ * back(clamp((f + .5) / 5), 1.4)); A.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    if f < 6: snow(d, END + f, stop=END + .01, near=False).draw(st.back, 0, cols=SNOW); chips(st, d, END + f, stop=END + .01)
    lay = st.impact; x, y = FX, FY - Z
    if f < 4:                                                          # needles of white light, long beside short
        for i, (b, e, L) in enumerate(RAYS):
            v = vec(d, b, e); q = math.hypot(v[0], v[1]); L = L * (.62, 1.0, .80, .46)[f]; o = (6, 12, 34, 58)[f]
            if q > .25: needle3(lay, x + v[0] * (o + L), y + v[1] * (o + L), math.atan2(v[1], v[0]), L * q, (2.6, 3.0, 2.3, 1.5)[f], seed=50 + i, up=3, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=IC[3])
    M = d.spin(angle(END + .4)) @ BASE
    if f == 0: boulder(lay, d, FX, FY, angle(END + .4), white=True)
    elif f < 3:                                                        # its spikes shoot out, farthest in the direction of the roll
        r = RB * (1.10, 1.22)[f - 1]; F_ = Fuse(x, y, 110); F_.rock(r, M, seed=5, faces=16, rime=.3)
        for o, s in LUM: p = M @ np.array(o) * r * (1, 1.3)[f - 1]; F_.rock(r * s, M, tuple(p), seed=57, faces=11, rime=.3)
        for i, (b, e, L, wd) in enumerate(BURST): v = vec(d, b, e); F_.ice(v * r * (.6, .84)[f - 1], v, L * (.80, .92)[f - 1], wd * (1, .92)[f - 1], i * 3 + 1, tip=.24, twist=i)
        F_.draw(lay, **(WHITEB if f == 1 else dict(rock=GRAN)))
    else:                                                              # they tear loose and fly on
        a = f - 3
        for i, (b, e, L, wd) in enumerate(BURST):
            v = vec(d, b, e); q = L * .62 + (12 + (i * 5) % 6) * (1 - .84 ** (a + 1)) / .16; z = Z + math.sin(e) * q * .78 - .55 * a * a; l = L * .70 * (1 - clamp((a - 1 - i % 3) / 3.5)); v2 = v + np.array([0, .10 * a, 0]); X, Y = d.P(math.cos(e) * math.cos(b) * q, math.cos(e) * math.sin(b) * q)
            if z > 1 and l > 4: st.shade(X, Y, l * .22, l * .12); shard(st.debris, X, Y - z, l, wd * .62 * (.5 + .5 * l / (L * .74)), v2, i * 3 + 1)
    P.draw(st.back, f, fire=[], smoke=MISTC, rim=None)
    I = stand(st, d, f)
    if f > 2: I += blocks(st, d, f - 1.6)
    depth(I); B.draw(st.dissipate, f, fire=[], smoke=MISTC, rim=None); breath(st, f - NI, rel=10 - NI); return st


def breath(st, T, rel=None, stop=None, k=1.0):
    """cold mist creeps through the stuck spikes"""
    P = {0: [], 1: []}
    for i, age, l, r in cyc(T, NR, 6, (11, 15), 66, rel, stop):
        u = age / l; a = i * 2.1 + r.uniform(-.5, .5); q = r.uniform(14, 34); x, y = FX + math.cos(a) * q, FY + math.sin(a) * q * K + 2; sg = 1 if i % 2 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7
        for j in range(3): P[int(y > FY)].append((x + 8 * u * sg + (j - 1) * 5 * (.6 + .5 * u), y - 5 * u ** 1.3 - (0, 2.2, 0)[j] - j * u * sg, (3.0, 5.0, 3.4)[j] * r.uniform(.9, 1.15) * e * k, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.back, P[0], cols=MISTC, w=T / NR, seed=45); puffs(st.front, P[1], cols=MISTC, w=T / NR, seed=46)


def residue(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); b = math.sin(2 * math.pi * (T % NR) / NR); st.pool(FX, FY, 46, GLOW, (.20 + .03 * b) * (1 - gone)); sheet(st, RS_, gone)
    depth(stand(st, d, 99, gone) + blocks(st, d, 60, clamp((gone - .2) / .6))); breath(st, T, stop=None if loop else 0, k=clamp(1.25 - 1.5 * gone))
    if loop:
        S = [b for b, *_ in crown(d.name)]
        for i, age, l, r in cyc(T, NR, 7, 6, 68): B_ = S[int(r.integers(len(S)))]; q = r.uniform(.35, 1); v = B_.R @ np.array([0, -B_.ln * q, 0]); x, y = B_.x + v[0], B_.y + v[1]; k = (0, 1, 2, 2, 1, 0)[int(age)]; L = st.dissipate; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])
    return st


# ------------------------------------------------------------------------------------------------ frames
def draw(anim, d, phase, f):
    if anim == 'area': return area_draw(d, phase, f)
    st = Stage()
    if phase == 'launch': return launch(st, d, f)
    if phase == 'roll_start': return roll(st, d, f - RUN, -RUN)
    if phase == 'roll': return roll(st, d, f)
    if phase == 'hit': return through(st, d, f)
    if phase == 'impact': return impact(st, d, f)
    if phase == 'residue': return residue(st, d, f)
    return residue(st, d, f, (f + 1) / NE_, False)


def meta(anim, d, phase):
    if anim == 'area': return area_meta(d, phase)
    up = {k: 'y_sorted' for k in ('projectile', 'trail', 'back', 'front', 'impact', 'debris', 'dissipate')}
    ev = {'launch': [(0, 'anticipation'), (GO, 'release'), (HO, 'handover', {'starts_part': 'roll_start'}), (NL - 1, 'hand_clear')], 'roll_start': [(0, 'first_contact')], 'roll': [(0, 'ground_hit'), (7, 'ground_hit')], 'hit': [(0, 'damage_pulse')],
          'impact': [(0, 'impact'), (3, 'boulder_breaks'), (14, 'blocks_at_rest')], 'residue': [], 'residue_end': [(NE_ - 1, 'ground_clear')]}[phase]
    nxt = {'launch': 'roll_start', 'roll_start': 'roll', 'roll': 'impact', 'hit': None, 'impact': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]; m = {'events': ev, 'next': nxt, 'depth': up}
    if phase == 'launch': m.update(origin='caster_feet', depth={}, handover_px=round(U0, 1), handover_ms=HO * 50, projectile_starts_ms=DELAY, note='play it at her feet. The game starts its projectile invisibly at her feet after 260 ms; at 450 ms it is 39.9 px ahead and the boulder touches the ground: show roll_start there; launch plays on to its end (only the cold breath on her hand)')
    if phase.startswith('roll'): m.update(collision={'shape': 'circle', 'center': 'projectile_ground', 'radius_px': 26}, rolling_radius_px=round(R, 2), speed_px_per_s=SPEED, range_px=160, px_per_frame=STEP, px_per_full_turn=PER, height_px_per_frame=[round(hop(f - RUN if phase == 'roll_start' else f), 1) for f in range(PH[phase][0])],
                                         note='it rolls on through enemies: play the part hit at each of them. Trail, snow, splinters and small crystals lie still in the world: move the layers ground, trail and front only when the frame changes (10.5 px every 50 ms), boulder and shadow on every tick. The game lays its ice fields (every 27 px) under the drawn trail')
    if phase == 'hit': m.update(origin='impact_center', depth={'back': 'y_sorted', 'front': 'y_sorted', 'debris': 'y_sorted'}, note='one enemy that the boulder rolls over; it does not stop the boulder')
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54}, blocks_rest_px=[[round(u, 1), round(v, 1)] for u, v, *_ in _blocks(d.name)])
    if phase == 'impact': m.update(collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': 54})
    return m


def timeline(anim, d):
    if anim == 'area': return area_timeline(d)
    at = lambda u: (d.dx * u, d.dy * u); t0 = HO * 50; t1 = t0 + RUN * 50; t2 = t1 + END * 50; e = at(U0 + (RUN + END) * STEP); h = 95.; th = t0 + round((h - 12 - U0) / SPEED * 1000); t3 = t2 + NI * 50 + NR * 50
    return {'len': t3 + NE_ * 60 + 100, 'moments': [50, 150, 250, 350, 450, 650, 1000, 1150, 1900], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (900, 'idle')],
            'clips': [{'part': 'launch', 'at': 0}, {'part': 'roll_start', 'at': t0, 'until': t1, 'pos': at(U0), 'vel': SPEED}, {'part': 'roll', 'at': t1, 'until': t2, 'pos': at(U0 + RUN * STEP), 'vel': SPEED}, {'part': 'hit', 'at': th, 'pos': at(h)},
                      {'part': 'impact', 'at': t2, 'pos': e}, {'part': 'residue', 'at': t2 + NI * 50, 'until': t3, 'pos': e}, {'part': 'residue_end', 'at': t3, 'pos': e}]}


# ================================================================================================ AREA: frozen ground runs round her from where her hand struck, then glacial boulders burst out of it all round her
# The game (mayhem_wave.gd): rings of 26, 52, 78 and 104 px round her feet at .21, .36, .51 and .66 s, then four fields of ice. Nothing lies within AREA_RIN of her feet or on her.
from III import AREA_HOLD, AREA_HERO, AREA_RIN, area_hand, area_pt, area_hit, area_polar, area_round, area_clear, area_zone, area_start_ms, AREA_HIT, Chips as AreaChips
from III import area_cracks, area_shift, area_ground, area_comein, area_motes, area_palmice, area_jet, area_splinters, area_splash
AREA_R = 104
AREA_NS, AREA_NB, AREA_NF, AREA_NX = 12, 16, 16, 12
AREA_PH = {'start': (AREA_NS, AREA_HOLD + [50] * (AREA_NS - 4), False), 'burst': (AREA_NB, 50, False), 'field': (AREA_NF, 100, True), 'field_end': (AREA_NX, 70, False)}      # every part per direction: the biggest boulder stands where her hand struck
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': AREA_PH, 'kind': 'ground_ring_eruption', 'body': 'cast_hold'}
VIEW['area'] = ((404, 330), lambda dn: (202, 196))
AREA_REACH = (0, 0, 0, 0, 0, 30, 41, 52, 61, 70, 78, 86)                 # start: how far out the frozen ground has run (true px). The game's rings: 26, 52, 78 on frames 4, 7, 10
AREA_SWEEP = (0, 0, 0, 0, 0, .12, .30, .50, .70, .90, 1.08, 1.25)          # start: how far round her it has run both ways from where her hand struck (1 = closed)
#        angle (deg: 0 = east, + = toward the viewer), true px from her feet, size, frame of the burst in which it breaks out, own turn
AREA_LAY = ((0, 88, 1.30, 'ball', 1, .3, 16, 11), (33, 95, .66, 'ball', 2, 1.9, 7, 23), (75, 90, .74, 'slab', 2, 3.1, 5, 31), (113, 86, 1.0, 'ball', 1, 4.4, 11, 41),
            (160, 94, .60, 'slab', 3, 5.2, 4, 53), (198, 88, .92, 'ball', 1, .8, 9, 67), (245, 96, .58, 'ball', 2, 2.6, 6, 71), (290, 90, .80, 'slab', 2, 3.7, 6, 83))
# the boulders, turned round her so that the first (the biggest) stands where her hand struck: (angle from there in degrees, true px out, size, kind, burst frame, turn, spikes or crystals, seed).
# three sizes; two kinds: 'ball' = a whole spiked boulder, 'slab' = a slab that heaves half out of the ground with crystals breaking through it. The wide step after the last one is the one gap
AREA_RISE = (-1.25, -.55, -.05, .16, .10, -.04, -.14, -.20, -.23, -.25)       # height of a boulder's lowest point (in its radius) from the frame it breaks out: it bursts up, hops and settles half sunk


def area_startpart(st, d, f):
    hx_, hy_ = area_hand(d, f); st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast
    if f < 4: area_motes(lay, hx_, hy_, f, 5 + len(d.name)); area_palmice(st, lay, hx_, hy_, f, (.35, .6, .85, 1.0)[f])
    if 4 <= f <= 6: area_jet(st, d, f); area_palmice(st, lay, hx_, hy_, f, (.7, .4, .15)[f - 4])
    if f >= 5:
        c = area_comein(d, f, AREA_SWEEP[f]); on = area_ground(st, AREA_REACH[f], c); area_cracks(st, AREA_REACH[f], c & on, glow=1.0 - .08 * (f - 5)); area_splash(st, d, f)
        st.pool(*area_hit(d), 26 + 4 * (f - 5), GLOW, .22)
        for a in np.linspace(0, 6.28, 9)[:-1]:
            x, y = area_pt(a, AREA_REACH[f] * .8)
            if c[int(y), int(x)]: st.pool(x, y, 26, GLOW, .10)
    st.mark('release_point', *area_hit(d)); return area_clear(st, d, area_start_ms(f), area_start_ms(f + 1), hand=(hx_, hy_))


from IE import CAM as _CAM


@lru_cache(None)
def _area_spikes(n, seed): return [(v, l, w * .82, sd) for v, l, w, sd in spread(seed, n, .66, 1.14, 1.35)]


def _area_rest(dn, a, q, s, kind, tw, n, sd):
    """the boulder at rest, drawn alone: to test it against her"""
    tmp = Lay(); x, y = area_pt(math.radians(a), q); _area_one(tmp, x, y, a, s, kind, tw, n, sd, 0.0, 1.0, False, 0.0, 0.0); return tmp.on()


@lru_cache(None)
def area_layout(dn):
    """the boulders for one direction: the template turned to where her hand struck; one that would come within 6 px of her turns on round the ring, away from behind her, until it is clear"""
    h = math.degrees(AREA_HIT[dn][0]); Z = area_zone(dn); out = []
    for rel, q, s, kind, t0, tw, n, sd in AREA_LAY:
        a = (h + rel + 180) % 360 - 180; sg = 1 if math.cos(math.radians(a)) >= 0 else -1; sg = -sg if a > 0 else sg
        for k in range(10):
            if not (_area_rest(dn, a, q, s, kind, tw, n, sd) & Z).any(): break
            a += 5 * sg
        out.append((a, q, s, kind, t0, tw, n, sd))
    return tuple(out)


def _area_one(lay, x, y, a, s, kind, tw, n, sd, z, g, white, sink, turn):
    """one boulder on (x, y): its lowest point z px over the ground (below zero it is buried); g = how far its ice is out"""
    s = s * (1 - .35 * sink); r = RB * s; pal = WHITEB if white else dict(rock=GRAN)
    if kind == 'ball':
        M = rotm(0, turn, 0) @ rotm(.35 * math.sin(tw * 1.7), tw, .25 * math.cos(tw)) @ BASE
        F = Fuse(x, y, int(R * s + max(z, 0) + r * 2.3 + 8), floor=True); icestone(F, r, M, tuple(-_DN * (R * s + z)), sd, _area_spikes(n, sd) if g > .04 else (), g * GROW, LUM[: 3 + sd % 3], rime=.24, vein=.045, faces=16); F.draw(lay, **pal); return
    e = math.radians(a); o = np.array([math.cos(e), 0, math.sin(e)]); sd_ = np.array([-math.sin(e), 0, math.cos(e)])      # outward and along the ring, on the floor
    M = rotm(0, turn, 0) @ _CAM @ rotm(0, -e, 0) @ rotm(0, 0, .45 + .1 * math.sin(tw)) @ rotm(.2 * math.cos(tw * 2), 0, 0)      # a flat slab along the ring, its outer edge heaved up
    F = Fuse(x, y, int(r * 3.2 + max(z, 0) + 10), floor=True); at = -_DN * (r * .34 + z)
    F.rock(r * 1.05, M, tuple(at), sd, faces=14, flat=.5, long=1.65, rime=.30, vein=.04)
    if g > .04:
        rr = np.random.default_rng(sd)
        for j in range(n):
            u = (j - (n - 1) / 2) / max(1, n - 1); v = _CAM @ (np.array([0, -1.0, 0]) + o * rr.uniform(.25, .75) + sd_ * (u * .9 + rr.uniform(-.15, .15))); v /= np.linalg.norm(v)
            L = r * (2.3 - 1.4 * abs(u) + rr.uniform(-.25, .25)) * (1 if j != n // 2 else 1.2) * g; w = r * (.30 - .08 * abs(u))
            root = at + _CAM @ (sd_ * u * r * 1.3 + o * rr.uniform(-.3, .3) * r) - _DN * r * .15
            if L > 3: F.ice(tuple(root), v, L, max(1.6, w), sd * 3 + j, tip=.26, twist=j * 1.3)
    F.draw(lay, **pal)


def area_bpos(d, i): a, q, s, *_ = area_layout(d.name)[i]; return area_pt(math.radians(a), q) + (s,)


def area_boulders(st, d, f, sink=0.0):
    """the boulders, f = frames since the burst began (99: at rest)"""
    I = []
    for i, (a, q, s, kind, t0, tw, n, sd) in enumerate(area_layout(d.name)):
        k = f - t0
        if k < 0: continue
        x, y, _ = area_bpos(d, i); r = R * s; z = AREA_RISE[min(k, len(AREA_RISE) - 1)] * r - sink * r * 2.1; g = shoot(k - .3, 1.18) if k < 5 else 1.0; tn = .35 * (1 - clamp(k / 6)) * (1 if i % 2 else -1)
        if z < -1.9 * r: continue
        lay = st.at(y); sh = clamp(1 + z / r) * (1 - sink); wd = 1.25 if kind == 'ball' else 1.6
        I.append((y, lambda z=z, g=g, k=k, lay=lay, x=x, y=y, s=s, sh=sh, tn=tn, a=a, kind=kind, tw=tw, n=n, sd=sd, wd=wd: (sh > .05 and st.shade(x + 3, y + 1, R * wd * s * sh, R * .55 * s * sh, .34), _area_one(lay, x, y, a, s, kind, tw, n, sd, z, g, k < 1, sink, tn))))
    return I


@lru_cache(None)
def _area_skirt():
    A, B = Puffs(), Puffs(); surge(A, B, 1, FX, FY + 1, 86, 4.2, 9.5, n=34, life=12, seed=9, drag=.80); return A, B


def area_burstsnow(st, d, f):
    """the snow the boulders throw out: a rolling skirt outward round the ring and lumps that rain down"""
    if f < 1 or f > 13: return
    g = f - 1; P = {0: [], 1: []}; r = np.random.default_rng(81)
    for i, (a, q, s, *_) in enumerate(area_layout(d.name)):
        x0, y0, s = area_bpos(d, i); a = math.radians(a)
        for j in range(5):
            e = a + (j - 2) * .42 + r.uniform(-.1, .1); out = 8 + 13 * (1 - .78 ** (g + 1)) / .22 * .55; x = x0 + math.cos(e) * out * s; y = y0 + math.sin(e) * out * s * K - 3 - 2 * math.sin(math.pi * min(1, g / 8)) * j % 3
            rr = (6 + 3 * (j % 2)) * s * (1 - .06 * g) * (.9 if g > 1 else .7); P[int(y > FY)].append((x, y, rr, 1.0 if g < 6 else 1.0 + .06 * (g - 5)))
    puffs(st.back, P[0], cols=MISTC + [SNOW[4]], w=g / 12, seed=91); puffs(st.front, P[1], cols=MISTC + [SNOW[4]], w=g / 12, seed=92)
    A, B = _area_skirt(); A.draw(st.back, f, fire=[], smoke=MISTC, rim=None); B.draw(st.front, f, fire=[], smoke=MISTC, rim=None)


@lru_cache(None)
def _area_flying(dn):
    C = AreaChips(931); d = Dir(dn)
    for i, (a, q, s, kind, t0, *_) in enumerate(area_layout(dn)): x, y, s = area_bpos(d, i); C.add(t0, 2 + round(2 * s), x, y, z=(4, 14), ang=(math.radians(a) - .8, math.radians(a) + .8), sp=(2, 4), up=(5, 9), size=(1.4, 2.6), g=1.6, push=(0, 0))
    return C


def area_burst(st, d, f):
    st.mark('impact_center', FX, FY); R_ = 96 + 8 * clamp(f / 1.5); area_ground(st, R_); area_cracks(st, R_, glow=clamp(1.1 - .12 * f))
    for i, (a, q, s, kind, t0, *_) in enumerate(area_layout(d.name)):
        x, y, s = area_bpos(d, i); k = f - t0 + 1; L = (.30, .70, .60, .42, .28, .18, .10, .05)[k] if 0 <= k < 8 else 0; L and st.pool(x, y, 34 * s, GLOW, L); L > .5 and st.pool(x, y, 18 * s, (200, 240, 255), .3)
    if 1 <= f <= 2:                                                    # a cold flash over the whole ring, brighter in its middle, never to the edge of the canvas
        E = ((_gx - FX) / 134) ** 2 + ((_gy - FY) / (134 * K)) ** 2; st.flash.put(E < 1, (170, 220, 255)); st.flash.a[..., 3] = np.select([E < .41, E < .70, E < 1], [(56, 26)[f - 1], (44, 20)[f - 1], (30, 14)[f - 1]], 0)
    depth(area_boulders(st, d, f)); area_burstsnow(st, d, f); C = _area_flying(d.name); C.draw(st.debris, f, melt=3)
    return area_clear(st, d)


def area_field(st, d, T, gone=0.0, loop=True):
    st.mark('impact_center', FX, FY); b = math.sin(2 * math.pi * T / AREA_NF); g2 = clamp((gone - .25) / .75) ** 1.2; on = area_ground(st, AREA_R, gone=g2); area_cracks(st, AREA_R, on, glow=0, gone=g2); Lo = area_layout(d.name)
    for i in range(len(Lo)): x, y, s = area_bpos(d, i); st.pool(x, y, 30 * s, GLOW, (.12 + .02 * b) * (1 - gone) ** 2)
    depth(area_boulders(st, d, 99, sink=clamp(gone / .75) ** 1.25)); area_fieldmist(st, d, T, stop=None if loop else 0, k=1 - gone)
    if loop:
        for i, age, l, r in cyc(T, AREA_NF, 6, 5, 72):
            j = int(r.integers(len(Lo))); x, y, s = area_bpos(d, j); x += r.uniform(-10, 10) * s; y -= R * s * r.uniform(.6, 1.6); k = (0, 1, 2, 1, 0)[int(age)]; L = st.dissipate; L.px(x - k, y, TONE[6], 2 * k + 1, 1); L.px(x, y - k, TONE[6], 1, 2 * k + 1); L.px(x, y, TONE[7])
    return area_clear(st, d)


def area_fieldmist(st, d, T, stop=None, k=1.0):
    """cold mist creeps out from the feet of the boulders"""
    if k <= .02: return
    P = {0: [], 1: []}; Lo = area_layout(d.name)
    for i, age, l, r in cyc(T, AREA_NF, 9, (10, 14), 77, None, stop):
        j = i % len(Lo); x0, y0, s = area_bpos(d, j); u = age / l; a = math.radians(Lo[j][0]) + r.uniform(-.8, .8); sg = 1 if i % 2 else -1; e = math.sin(math.pi * (u * .92 + .06)) ** .7
        x, y = x0 + math.cos(a) * (8 + 10 * u) * s, y0 + math.sin(a) * (8 + 10 * u) * s * K + 2
        for jj in range(3): P[int(y > FY)].append((x + 7 * u * sg + (jj - 1) * 5 * (.6 + .5 * u), y - 4 * u ** 1.3 - (0, 2, 0)[jj], (3.0, 4.6, 3.2)[jj] * e * k, 1.0 if u < .55 else 1.5 - .9 * u))
    puffs(st.back, P[0], cols=MISTC, w=T / AREA_NF, seed=75); puffs(st.front, P[1], cols=MISTC, w=T / AREA_NF, seed=76)


def area_draw(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + AREA_R, FY)
    if phase == 'start': return area_startpart(st, d, f)
    if phase == 'burst': return area_burst(st, d, f)
    if phase == 'field': return area_field(st, d, f)
    return area_field(st, d, f * AREA_NF / AREA_NX, (f + 1) / AREA_NX, False)


def area_meta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': AREA_R, 'radius_y_px': round(AREA_R * K)}
    ev = {'start': [(0, 'anticipation'), (4, 'release'), (4, 'damage_pulse', {'ring_px': 26}), (5, 'first_contact'), (7, 'damage_pulse', {'ring_px': 52}), (10, 'damage_pulse', {'ring_px': 78})], 'burst': [(1, 'impact'), (1, 'damage_pulse', {'ring_px': 104}), (2, 'boulders_out'), (9, 'boulders_at_rest')], 'field': [], 'field_end': [(AREA_NX - 1, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'start': 'burst', 'burst': 'field', 'field': 'field_end', 'field_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': AREA_RIN}
    if phase == 'start': m.update(kiana_animation='cast_area', release_point_offset=[round(a - b) for a, b in zip(area_hit(d), (FX, FY))], note='frame 4 is the frame in which her arm comes down (222 ms): the ice strikes the ground at her side on frame 5 and the frozen ground runs round her, 30 / 52 / 78 px out on frames 5, 7, 10 (the game rings 26, 52, 78 at 210, 360, 510 ms). Play burst right after it (622 ms)')
    if phase != 'start': m.update(boulders=[{'offset_from_feet': [round(x - FX), round(y - FY)], 'radius_px': round(R * s)} for x, y, s in (area_bpos(d, i) for i in range(len(AREA_LAY)))], note='burst frame 1 (672 ms) = the last game ring (104 px, 660 ms); the boulders are drawn in back (behind her) and front (before her)')
    return m


def area_timeline(d):
    t0 = area_start_ms(AREA_NS); t1 = t0 + AREA_NB * 50; t2 = t1 + 1200
    return {'len': t2 + AREA_NX * 70 + 250, 'moments': [100, 222, 322, 472, 622, t0 + 50, t0 + 150, t0 + 400, t1 + 800, t2 + 500], 'hero': AREA_HERO,
            'clips': [{'part': 'start', 'at': 0}, {'part': 'burst', 'at': t0}, {'part': 'field', 'at': t1, 'until': t2}, {'part': 'field_end', 'at': t2}]}
