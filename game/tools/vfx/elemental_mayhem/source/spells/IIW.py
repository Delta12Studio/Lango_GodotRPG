"""IIW - Deep Frost. Tier 3 channelled spray, 138 px, 1.20 s after a wind-up of .33 s ("ice vents" in the game).
From her one hand a twisting gale of driven snow and frost shoots to the ground; where it sweeps over the ground the earth boils white and four vents of water burst up, twist and freeze from the foot up into sapphire spouts with jagged crowns, one after another along the way, the tallest in the middle.
While she holds it the gale streams on, wind streaks race over the frost and the crowns spill snow and ice. At the end the spouts crack and come down in blocks; broken stumps, lying blocks and the frost stay and then melt.
From the original: the periwinkle gale streaks, the twisted water ropes that freeze into sapphire with a crown, the white boiling foam at their feet, the snow they leave. The crowns are open crystal flowers (no faces), the spouts stand in three sizes, off the axis.
The first spout erupts where the gale strikes, 56 px (north 84-92 px) in front of her feet: nothing grows under or beside her."""
from dirs import *
from sim import crystal3, noise as lumpy, tidyq
from III import MIST, COLD, needle3, puffs, dust, Chips, CROSS
from WWW import AQ, isl, shift, drop
from IW import fall
from ILL import glint as spark, line_mask

ID, NAME, TIER = 'IIW', 'Deep Frost', 3
N, GO = 12, 6                                                          # one loop = .60 s; the gale leaves her hand at frame 6 of the start (300 ms), the first damage is at 330 ms
NR = 16
PH = {'start': (12, 50, False), 'sustain': (N, 50, True), 'end': (14, 50, False), 'interrupt': (8, 50, False), 'residue': (NR, 80, True), 'residue_end': (12, 60, False)}
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'directional_spray', 'body': 'cast_hold'}}
REACH, HALF = 138., .50
P_ = lambda *c: [hx(x) for x in c]
HAZE = P_('#6478c8', '#a2b6ea', '#dbe6fd', '#ffffff')                  # the gale: shade, body, light, white
DEEP = P_('#0f1448', '#23368f', '#4468d0', '#8db6f2', '#d6e9ff', '#ffffff')      # the frozen spouts (sapphire)
CRY = P_('#1b2a78', '#2f55b8', '#4f8ae0', '#8db6f2', '#cfe4fd', '#f4faff')       # crown crystals
RIMEG = P_('#4f63b4', '#7d93dc', '#a5baf1', '#cfdcfa', '#f7faff')      # frost on the ground: rim, sheet, lit sheet, ferns, glints
WATR = [AQ[1], AQ[2], AQ[3], AQ[4], AQ[5], AQ[6]]
VINK = hx('#0b0f3a'); WHT = (255, 255, 255)
FROSTW = P_('#6f8fe0', '#a9c2f6', '#d3e2fc', '#eef5ff', '#ffffff')      # crisp frost on the ground: lower rim, rim, veins, film, light
LAND = {'N': 92, 'NE': 84, 'NW': 84}                                   # where the gale strikes the ground, px from her feet: farther when it runs up the screen, else her raised hand hides it
RISE = {'N': 12, 'NE': 10, 'NW': 10, 'E': 7, 'W': 7, 'SE': 3, 'SW': 3, 'S': 0}      # how far the gale bows upward on its way
TALL = {'N': .86, 'NE': .92, 'NW': .92, 'E': 1.0, 'W': 1.0, 'SE': .95, 'SW': .95, 'S': .92}
def land(d): return LAND.get(d.name, 56)
def width(u): return 5 + np.clip(u, 0, 200) * HALF


def strike(d):
    """where the gale meets the ground; north and south it stays on the side of the casting hand, clear of her body"""
    x, y = d.P(land(d), 0, 3); return x + (.6 * (d.hand[0] - FX) if abs(d.dx) < .1 else 0), y


# ================================================================================================ THE GALE
GALE = [hx('#4656a4')] + HAZE                                           # rim (lower right only), shade, body, light, white


def band(lay, G, n, cut, least=6, cols=GALE):
    """driven snow: density G, noise n that moves with it -> torn flat bands, darkest at the lower right rim, white where it is thickest"""
    T = G + .30 * n; m = tidyq(((G > .02) & (T > cut)).astype(np.uint8), least, 5) > 0
    if not m.any(): return m
    q = np.where(T > cut + .62, 4, np.where(T > cut + .40, 3, np.where(T > cut + .17, 2, 1))).astype(np.uint8); q = np.where(m, cv2.medianBlur(q, 3), 0)
    for i in range(1, 5): lay.put(m & (q == i), cols[i])
    lay.put(m & ~np.roll(np.roll(m, -1, 0), -1, 1), cols[0]); return m


def gale(st, d, T, head=1.0, tail=0.0, k=1.0):
    """the cast: a twisting stream of driven snow from her palm to the ground, torn at its edges, white streaks racing inside it, splinters of frost flying along"""
    if head <= tail + .02: return
    lay = st.back if d.away else st.front; w = (T % N) / N; x0, y0 = d.hand; x1, y1 = strike(d); a = math.atan2(y1 - y0, x1 - x0); ca, sa = math.cos(a), math.sin(a); L = math.hypot(x1 - x0, y1 - y0)
    X, Y = _gx - x0, _gy - y0; S = X * ca + Y * sa; q = np.clip(S / L, 0, 1); M = -X * sa + Y * ca + RISE[d.name] * 4 * q * (1 - q) * ca
    wob = (1 + 2.6 * q) * np.sin(2 * math.pi * (q * 1.3 - 2 * w)) * np.minimum(1, q * 4); half = (2.6 + 11.5 * q ** 1.1) * k; m = M - wob
    n1 = wavp(71, (S - 192 * w) / 6, M / 2.4, 32, 32); n2 = wavp(72, (S - 192 * w) / 12, M / 1.6 + 5, 16, 32); n3 = wavp(73, (S - 192 * w) / 3, M / 1.9, 64, 32)
    on = (S > tail * L + 3 * n1 + 2) & (S < head * L + 3 - 1.1 * np.abs(m) + 2 * n1)
    G = np.where(on, np.clip(1.18 - np.abs(m) / half, 0, 1) * (1 - .45 * smooth(q, .80, 1.0) * (np.abs(m) > half * .5)), 0); band(lay, G, 1.0 * n1 + 1.1 * n3, .42)
    core = (G > .30) & (np.abs(m + .45 * half * np.sin(S * .11 - 4 * math.pi * w)) < .62) & (wavp(80, (S - 384 * w) / 8, 2.0, 48, 32) > -.25) & (S > 6)
    lay.put(isl(core, 4), HAZE[3]); lay.put(isl((G > .45) & (np.abs(m - .55 * half * np.sin(S * .09 + 1 - 4 * math.pi * w)) < .55) & (n2 > .15), 4) & ~core, HAZE[2])
    for i, age, life, r in cyc(T, N, 7, (4, 6), 950):                # splinters of frost that race along outside of it
        g = age / life; sd = 1 if i % 2 else -1
        if not (tail + .04 < g < head - .04): continue
        o = sd * ((2.6 + 9.5 * g) * k + 2.5) * r.uniform(.85, 1.2); px_ = x0 + ca * L * g - sa * o; py_ = y0 + sa * L * g + ca * o - RISE[d.name] * 4 * g * (1 - g); needle3(lay, px_, py_, a + o * .02, r.uniform(9, 13) * (.7 + .3 * min(1, g * 3)), 1.9, seed=70 + i, up=1 if g < .3 else 0, tail=.36, tip=.14, sides=4, lines=0)


def palm(st, d, T, k=1.0):
    """frost on the casting hand: a small whirl of snow and a crown of splinters that never point at her"""
    lay = st.cast_back if d.away else st.cast; x, y = d.hand; out = math.atan2(y - FY + 26, x - FX); x1, y1 = strike(d); a = math.atan2(y1 - y, x1 - x); R = np.random.default_rng(40 + T % 4)
    for b in (-1.1, -.35, .45, 1.15):
        l = (5.5 + 1.8 * ((T + int(b * 3)) % 3)) * k * R.uniform(.85, 1.1); z = out + b + R.uniform(-.12, .12)
        if abs((z - a + math.pi) % (2 * math.pi) - math.pi) > .45 and l > 2: needle3(lay, x + math.cos(z) * (l + 2), y + math.sin(z) * (l + 2), z, l, 1.6, seed=60 + int(b * 7), up=1, tail=.6, tip=.2, sides=4, lines=0)
    w = (T % N) / N; puffs(lay, [(x + math.cos(2 * math.pi * w * 2 + j * 2.1) * 2.2, y + math.sin(2 * math.pi * w * 2 + j * 2.1) * 1.6, (3.0, 2.4, 2.0)[j] * k, 1.0) for j in range(3)], HAZE, w=w, seed=13, amp=.8); st.pool(x, y, 16 * k, COLD, .30 * k)


def gather(st, d, f):
    """frames 0-5: the cold is pulled into her hand while she thrusts it forward: lines of frost spiral in, snow whirls on her palm"""
    x0, y0 = d.hand_at(min(f, 2)); lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(19); k = min(1, (f + 1) / 5)
    for i in range(16):
        a, r0, o = math.atan2(y0 - FY + 24, x0 - FX) + R.uniform(-1.6, 1.6), R.uniform(17, 34), R.uniform(-.6, 3.4); t = (f - o) / 2.6
        if 0 <= t < 1: q = lambda t: (x0 + math.cos(a + t * 1.4) * (r0 * (1 - t) ** 1.4 + 3), y0 + math.sin(a + t * 1.4) * (r0 * (1 - t) ** 1.4 + 3) * .85); lay.line([q(max(0, t - .24)), q(t)], HAZE[3 if i % 3 else 1], 1 + (i % 4 == 0))
    if f >= 1:
        n = 3 + (f >= 3); s = (0, .55, .7, .85, 1.0, 1.1)[f]; puffs(lay, [(x0 + math.cos(f * 1.3 + j * 2.4) * (2.6 + j * .8) * s, y0 + math.sin(f * 1.3 + j * 2.4) * 1.9 * s, (3.4, 2.6, 2.2, 1.8)[j] * s, 1.0) for j in range(n)], HAZE, seed=13, amp=.8)
    if f >= 3: needle3(lay, x0 + (2 if d.dx >= 0 else -2), y0 - 3 - f * .6, -math.pi / 2 + .15 * d.dx, 4 + 2.2 * (f - 3), 1.5 + .2 * (f - 3), seed=11, up=2 if f == 5 else 1, tail=.42, tip=.15, sides=4, lines=0)
    st.pool(x0, y0, 12 + 8 * k, COLD, .30 * k)


def churn(st, d, T, rel=None, stop=None, k=1.0):
    """where the gale strikes: snow is thrown up and rolls on along the way"""
    x1, y1 = strike(d); P = []; L0 = land(d)
    for i, age, life, r in cyc(T, N, 10, (6, 9), 900, rel, stop):
        q = age / life; e = 1 - .70 ** (age * 1.3); b = r.uniform(-1, 1); u = L0 + 3 + 22 * e * (1 - .3 * abs(b)); v = b * (5 + 13 * e); x, y = d.P(u, v, (2 + r.uniform(2, 8) * e) * (1 - .4 * q))
        if abs(d.dx) < .1: x += x1 - d.P(L0)[0]
        P.append((x, y, r.uniform(3, 5.6) * (.6 + .5 * e) * clamp(1.6 - 1.2 * q) ** .5 * k, clamp(1.3 - .85 * q)))
    puffs(st.at(y1 + 2), P, HAZE[:1] + MIST[1:], w=(T % N) / N, seed=77)


def drift(st, d, T, out=REACH, k=1.0):
    """driven snow low over the frost: torn streaks that race along the way from where the gale strikes (ground level, under everything that stands)"""
    if out < land(d) + 4 or k <= 0: return
    u, v = d.field(); w = (T % N) / N; L0 = land(d); c = smooth(u, L0 - 10, L0 + 8) * (1 - smooth(u, out - 16, out + 2)) * np.clip(1.15 - np.abs(v) / width(u), 0, 1) * k
    n = wavp(91, (u - 240 * w) / 10, v / 2.4, 24, 32); n2 = wavp(92, (u - 240 * w) / 5, v / 1.6, 48, 32); band(st.residue, c * (.42 + .34 * n), .9 * n2, .60, 10)
    ln = (np.abs(wavp(93, (u - 448 * w) / 14, v / 1.3, 32, 32)) < .10) & (c > .45); st.residue.put(isl(ln, 5), HAZE[2])


def gusts(st, d, T, rel=None, stop=None, out=REACH + 6):
    """the blizzard: wind streaks that race over the ground along the way, low and high, every one for itself"""
    L0 = land(d)
    for i, age, life, r in cyc(T, N, 26, (4, 7), 31, rel, stop):
        q = age / life; u0 = r.uniform(L0 - 10, REACH - 38); sp = r.uniform(9, 13); ln = r.uniform(26, 54); sd = 1 if i % 2 else -1; v0 = sd * r.uniform(.05, .90) * width(u0 + 16); z0 = r.uniform(2, 44) ** 1.0 * (.7 if d.near else 1); ph = r.uniform(0, 6.28)
        hd = min(u0 + sp * (age + 1), out); tl = max(u0 - 4, hd - ln * min(1, (age + 1) / 1.6) * (1 - smooth(q, .55, 1.0)))
        if hd - tl < 4: continue
        us = np.linspace(tl, hd, 9); sl = r.uniform(-.22, .22); pts = [d.P(u, v0 + 3.4 * math.sin(u * .06 + ph) + sd * .08 * (u - u0), max(1, z0 + sl * (u - u0) + 3.8 * math.sin(u * .085 + ph))) for u in us]; gy = d.P(hd, v0)[1]; lay = st.at(gy)
        b_ = 1 + (i % 3 == 0); lay.line(pts, GALE[0], 3 + b_); lay.line(pts, HAZE[0], 2 + b_); lay.line(pts[1:], HAZE[1], 1 + b_); lay.line(pts[2:], HAZE[2], b_); lay.line(pts[-4:], HAZE[3], 1)


# ================================================================================================ THE VENTS
#        q along the way (0 = where the gale strikes, 1 = the far end), side (share of the half width), height, half width, erupts at (frame of the start)
VENT = ((0.0, -.38, 32, 6.6, 7.0), (.40, .56, 44, 8.0, 7.4), (.72, -.22, 60, 10.0, 7.9), (1.0, .62, 36, 7.0, 8.4))


@lru_cache(None)
def vents(name):
    d = Dir(name); L0 = land(d); o = []
    for i, (q, s, h, w, t0) in enumerate(VENT):
        u = L0 + (132 - L0) * q; v = s * width(u) * (.80 if abs(d.dx) < .1 else 1); x, y = d.P(u, v)
        if abs(d.dx) < .1: x += .6 * (d.hand[0] - FX) * (1 - q)
        o.append(dict(i=i, u=u, x=x, y=y, h=h * TALL[name], w=w, t0=t0, seed=300 + 17 * i + list(DIRS).index(name), lean=.05 * d.dx + .04 * s * (abs(d.dx) < .5), tb=(2.6, 3.4, 4.0, 3.0)[i]))
    return o


def grow(a):
    """height, how far it has frozen (share), crown, from the frame of the eruption on"""
    if a < 0: return 0, 0, 0
    return float(np.interp(a, (0, .5, 1.0, 1.5, 2.2), (.25, .82, 1.08, 1.02, 1.0))), float(np.interp(a, (.55, 2.1), (0, 1.06))), float(np.interp(a, (1.35, 1.9, 2.4), (0, 1.12, 1.0)))


SPIKES = ((-.74, .50, .40), (-.32, .84, .52), (.05, 1.0, .60), (.40, .70, .48), (.80, .44, .38))
CROWN = ((1.0, -.12, .70), (.62, .45, .93), (.30, -.95, .40), (.45, .95, .15), (.22, -.55, .58), (.36, .20, .28))      # height, lean, place round the rim (0 = right, .25 = front): one tall, the others ever shorter, leaning every way


def paint(lay, V, g=1.0, fz=2.0, crown=1.0, crack=0.0, spin=0.0, glare=None):
    """one spout: a twisted rope of water that freezes from its foot up (fz = share frozen), with a jagged crown. -> on, height per pixel, axis"""
    x, y, h, w, sd, lean = V['x'], V['y'], V['h'], V['w'], V['seed'], V['lean']; Hg = h * g
    if Hg < 2: return None
    x0, x1, y0, y1 = int(x - 2.4 * w - abs(lean) * h - 6), int(x + 2.4 * w + abs(lean) * h + 7), int(y - Hg - 3), int(y + 2)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); z = y - yy; t = z / Hg; F = fz * Hg
    r = w * np.interp(t, (0, .10, .40, .66, .86, 1.0), (1.32, 1.0, .64, .78, 1.08, 1.40)) * (1 + .09 * np.sin(z * .45 + sd * 2.1 - spin * (z >= F)))
    cx = x + lean * z + .30 * w * np.sin(z / h * 2.4 + sd); a = (xx - cx) / r; on = (np.abs(a) <= 1) & (z >= -1) & (z <= Hg)
    if on.sum() < 6: return None
    th = np.arcsin(np.clip(a, -1, 1)); ice = z < F; born = ~ice & (z < F + 2.6); wat = ~ice & ~born; hel = np.sin(3 * (th + z * .17 - np.where(ice, 0, spin)) + sd)
    tone = .52 - .36 * a + .16 * hel * (1 - .5 * np.abs(a)) + .10 * smooth(t, .80, .96) - .12 * (1 - smooth(t, 0, .16))
    q = np.clip((tone * 6).astype(int), 0, 5); q = np.where(a < -.80, np.maximum(q, 4), q); q = np.where(a > .84, np.maximum(q - 1, 0), q); q = np.where(ice & (a > -.66) & (a < -.42) & (hel > .35), 5, q)
    if glare is not None: gl = ice & (np.abs(z - glare + .7 * (xx - cx)) < 1.3); q = np.where(gl, 5, q); q = np.where(ice & ~gl & (np.abs(z - glare - 2.4 + .7 * (xx - cx)) < .6), np.maximum(q, 4), q)
    q = cv2.medianBlur(q.astype(np.uint8), 3).astype(int); q = np.where(on, q, 0)
    lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, VINK, x0, y0)
    for i in range(6): lay.put(on & ice & (q == i), DEEP[i], x0, y0); lay.put(on & wat & (q == i), WATR[i], x0, y0)
    lay.put(on & born, HAZE[2], x0, y0); lay.put(on & born & (a < .2), WHT, x0, y0); lay.put(on & wat & (hel > .78) & (a < .25), WHT, x0, y0)
    if crack > 0:                                                      # a white split with a deep edge, it runs up from the foot
        c = on & ice & (z < crack * Hg) & (np.abs(xx - cx - .36 * r * np.sin(z * .55 + sd)) < .75); lay.put(c, WHT, x0, y0); lay.put(on & np.roll(c, 1, 1) & ~c, DEEP[0], x0, y0)
    tx = x + lean * Hg + .30 * w * math.sin(Hg / h * 2.4 + sd); ty = y - Hg; rx = w * 1.40 * (1 + .09 * math.sin(Hg * .45 + sd * 2.1)); fr = fz >= 1
    cap(lay, tx, ty, rx, crown if fr else 0, sd, fr, spin)
    return on, x0, y0, z


def cap(lay, tx, ty, rx, cr, sd, frozen_, spin=0.0):
    """the top of a spout: a bowl of ice and round its rim a crown of splinters that splay outward, the back ones taller, all of different length (a frozen splash, never fingers)"""
    ry = rx * K * .82; R = np.random.default_rng(sd + 1); sp = []; flip = 1 if sd % 2 else -1; n = 5 + (sd % 2)
    for j, (h, le, at_) in enumerate(CROWN[:n]):
        ph = 2 * math.pi * (at_ + .11 * sd) + R.uniform(-.2, .2); s_, c_ = math.sin(ph), math.cos(ph); L = rx * 2.8 * h * R.uniform(.9, 1.1)
        sp.append((s_, tx + rx * c_ * .70, ty + ry * s_ * .70 + 1, L, flip * le + .22 * c_ + R.uniform(-.08, .08), j))
    if cr > .05:
        for s_, bx, by, L, le, j in sorted(sp):
            if s_ < 0: crystal3(lay, bx, by, L, max(2.4, rx * .26 + L * .07), le, sd * .3 + j * 1.3, .42, sd + j, CRY, cr, VINK, 5 + (j % 2), .42, WHT, .30)
    if not frozen_:                                                   # still water: it gushes out of the top in a torn plume of spray
        R2 = np.random.default_rng(sd + 2); P = [(tx + math.sin(spin * 2 + j * 2.2) * rx * .30 + (j - 2) * rx * .16, ty - rx * (.10 + .40 * j) - 2 * math.sin(spin + j), rx * (.72, .62, .52, .42, .32)[j], 1.0) for j in range(5)]
        puffs(lay, P, [AQ[4], AQ[6], hx('#dcf6ff'), WHT], w=spin / (2 * math.pi), seed=sd + 3, amp=.9)
        for j in range(6): a_ = -math.pi / 2 + (j - 2.5) * .5 + R2.uniform(-.2, .2); e = ((spin / (2 * math.pi) * 3 + j * .37) % 1); drop(lay, tx + math.cos(a_) * rx * (1 + 1.6 * e), ty - rx * .6 + math.sin(a_) * rx * (1 + 1.4 * e) + 6 * e * e, (1.2, .6, 1.9)[j % 3], math.cos(a_) * 3, math.sin(a_) * 3 + 4 * e)
        return
    m = lay._ell(tx, ty, rx, ry); lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, VINK); cols = DEEP
    lay.put(m, cols[4]); lay.put(m & lay._ell(tx + rx * .16, ty + ry * .20, rx * .72, ry * .64), cols[3]); lay.put(m & lay._ell(tx + rx * .26, ty + ry * .30, rx * .42, ry * .36), cols[2]); lay.put(m & ~lay._ell(tx + 1, ty + 1, rx, ry), cols[5])
    if cr > .05:
        for s_, bx, by, L, le, j in sorted(sp):
            if s_ >= 0: crystal3(lay, bx, by, L, max(2.4, rx * .26 + L * .07), le, sd * .3 + j * 1.3, .42, sd + j, CRY, cr, VINK, 5 + (j % 2), .42, WHT, .30)




def foot(V, T, k=1.0, hop=0.0):
    """the white boiling foam at its foot -> (behind, in front) as lists for puffs()"""
    x, y, w, sd = V['x'], V['y'], V['w'], V['seed']; m = 7 if w > 5 else 6; R = np.random.default_rng(sd + 5); back, front = [], []; ww = (T % N) / N
    for j in range(m):
        an = (j + .5) / m * 2 * math.pi + R.uniform(-.25, .25) + sd; s_ = (1.0, .62, .84, .55, .95, .70, .80)[(j * 3 + sd) % 7]; r = (w * .74 + 2.6) * s_ * k * (1 + .10 * math.sin(2 * math.pi * (ww * 2 + j * .37)))
        p = (x + math.cos(an) * w * 1.65, y + 1 + math.sin(an) * w * 1.65 * K * .8 - hop * (.5 + .5 * s_), r, min(1, k * 1.4)); (back if math.sin(an) < 0 else front).append(p)
    return back, front


def crownspray(V, T, rel=None, stop=None, g=1.0):
    """snow and white water that spill over the crown and fall"""
    x, y, h, w = V['x'], V['y'], V['h'] * g, V['w']; tx = x + V['lean'] * h; P = []; D = []
    for i, age, life, r in cyc(T, N, 4, (6, 9), V['seed'] + 3, rel, stop):
        q = age / life; sd = 1 if i % 2 else -1; vx = sd * r.uniform(.8, 2.0); vz = r.uniform(1.6, 2.8); zz = h + 4 + vz * age - .34 * age * age; P.append((tx + vx * age, y - zz, r.uniform(2.2, 3.6) * math.sin(math.pi * min(1, .2 + .8 * q)) ** .6, clamp(1.3 - .9 * q)))
        if i % 2 == 0: D.append((tx + vx * age * 1.3, y - (h + 6 + vz * 1.2 * age - .42 * age * age), vx * 1.3, -(vz * 1.2 - .84 * age), i))
    return P, D


@lru_cache(None)
def frozen(name, i):
    """the grown spout, painted once and cut into blocks along its height: (picture, block per pixel, [(block, x, y, height)])"""
    V = vents(name)[i]; lay = Lay(); r = paint(lay, V, 1.0, 2.0, 1.0, 1.0); on = lay.on(); ys, xs = np.nonzero(on); h = V['h']; R = np.random.default_rng(V['seed'] + 9)
    zz = V['y'] - ys + (xs - V['x']) * R.uniform(-.45, .45); cut = np.array([0, h * R.uniform(.26, .34), h * R.uniform(.52, .62), h * R.uniform(.78, .84), 999]); k = np.searchsorted(cut, zz, side='right') - 1
    lab = np.full((H, W), -1, int); lab[ys, xs] = i * 10 + np.clip(k, 0, 3); P = []
    for b in range(4):
        m = k == b
        if m.sum() > 5: P.append((i * 10 + b, float(xs[m].mean()), float(ys[m].mean()), max(1.0, V['y'] - float(ys[m].mean()))))
    return lay.a.copy(), lab, P


def blocks(name, i, t, stay):
    """the blocks of spout i, t frames after it broke. stay = only the stump and the blocks that lie on, or only those that melt"""
    A, lab, P = frozen(name, i); d = Dir(name); V = vents(name)[i]; o = []
    for n, (j, x, y, h) in enumerate(P):
        b = j % 10; r = np.random.default_rng(800 + j); keep = b <= 1
        if keep != stay: continue
        if b == 0: o.append((j, x, y, h, -1, 0, 0, 0)); continue
        o.append((j, x, y, h, t - (3 - b) * .35, d.dx * r.uniform(.6, 2.2) + r.uniform(-1.3, 1.3) + (1.4 if b == 1 else 0) * (1 if V['i'] % 2 else -1), (d.dy * r.uniform(.4, 1.8) + r.uniform(-.8, .8)) * K, r.uniform(0, 1.4)))
    return A, lab, o


def chips(name, phase):
    C = Chips(57 if phase == 'end' else 58); d = Dir(name); sp = 1.0 if phase == 'end' else 1.6
    for V in vents(name): C.add(V['tb'] / sp, 3 + (V['h'] > 40), V['x'], V['y'] - V['h'] * .6, z=(0, 6), size=(1.6, 3.0), up=(1, 4), sp=(1.5, 4), g=1.9, spread=4, push=(1.2 * d.dx, 1.2 * d.dy))
    return C


# ================================================================================================ FROST ON THE GROUND
@lru_cache(None)
def frostmap(name):
    """the frozen ground as a map: s = how deep inside the frost every pixel lies (px), e = where along the way it comes from, ferns F, F2"""
    d = Dir(name); U, V = d.field(); n = lumpy(58, 20, 3); n2 = lumpy(61, 8, 2); q = np.abs(V) / width(U); spike = 1.8 * np.abs(wavp(63, U / 3.2, V / 2.0, 32, 32)); s = np.minimum.reduce([(1 - q) * 22 + 6 * n + 2.4 * n2 - spike, (U - land(d) + 12) * .9 + 3 * n - spike, (REACH + 8 - U) * .9 + 6 * n - spike])
    F = np.zeros((H, W), bool); F2 = F.copy(); r = np.random.default_rng(17)
    for i in range(34):
        u = r.uniform(land(d) - 4, 134); v = r.uniform(-.8, .8) * float(width(u)); a = math.atan2(v, 70) * .6 + r.uniform(-.45, .45); L = r.uniform(9, 18); c, z = math.cos(a), math.sin(a); g = lambda t, w_: d.P(u + c * t - z * w_, v + z * t + c * w_); M = line_mask([g(0, 0), g(L, 0)], 1)
        for t in np.arange(3, L - 1, 3.6): b = (L - t) * .42; M |= line_mask([g(t, 0), g(t + b * .8, b)], 1) | line_mask([g(t, 0), g(t + b * .8, -b)], 1)
        (F if i % 3 else F2)[M] = True
    return s, n, n2, F, F2, (np.abs(U - land(d)) + .45 * np.abs(V) + 6 * n).astype(np.float32), U


def frost(st, d, spread=999., gone=0.0, T=0.0, n_=N):
    """the frost under the blizzard: it spreads out from where the gale strikes; gone 0..1 = it dries up in patches from its rim"""
    s, n, n2, F, F2, e, U = frostmap(d.name); s = np.minimum(s, spread - e)
    if gone: s = s - 22 * gone ** 1.3; s = np.where(n * .5 + .18 * n2 + .55 > gone * 1.55 - .42, s, -9)
    on = isl(cv2.morphologyEx((s > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool), 14)
    if not on.any(): return
    lay = st.ground; rim = on & ~cv2.erode(on.astype(np.uint8), CROSS).astype(bool); _, V_ = d.field(); sheen = np.sin((U * .9 + V_ * .35) / 70 * 2 * math.pi - 2 * math.pi * T / n_ + .8 * n); hi = on & (s > 4) & (n2 * .55 + n * .5 + .62 * sheen > .45)
    g = 1 - .4 * gone; lay.alpha = .26 * g; lay.put(on, FROSTW[3]); lay.alpha = .40 * g; lay.put(hi, FROSTW[2]); lay.alpha = .95 * g; lay.put(F & on & (s > 1), FROSTW[2]); lay.put((F2 | (F & hi)) & on & (s > 1), FROSTW[4])
    lay.put(rim, FROSTW[1]); top = rim & np.roll(on, -1, 0) & ~np.roll(on, 1, 0); lay.put(np.roll(top, 1, 0) & on, FROSTW[4]); lay.put(rim & ~np.roll(on, -1, 0), FROSTW[0]); r = np.random.default_rng(int(T) % n_ + 3); ys, xs = np.nonzero(on & (s > 3))
    for _ in range(5 if len(ys) and not gone else 0): i = r.integers(len(ys)); spark(lay, xs[i], ys[i], int(r.choice((1, 1, 2))), WHT)
    lay.alpha = 1.


def twinkle(st, d, T, n_=NR, n=8):
    for i, age, life, r in cyc(T, n_, n, 5, 88):
        u = r.uniform(30, 132); v = r.uniform(-.75, .75) * float(width(u)); x, y = d.P(u, v); k = (0, 1, 2, 1, 0)[int(age)]
        if k: spark(st.residue, x, y, k, RIMEG[4])


def glow(st, d, k, f=99):
    if k <= 0: return
    if f >= GO + 1: st.pool(*strike(d), 26, COLD, .26 * k)
    for V in vents(d.name):
        if f >= V['t0']: st.pool(V['x'], V['y'], 14 + V['w'] * 2.4, COLD, .20 * k * min(1, (f - V['t0'] + 1) / 2))


# ================================================================================================ THE PARTS
def spouts(st, d, phase, f, T, items):
    """every vent as (ground y, function): erupting, standing, cracking or broken"""
    for V in vents(d.name):
        i, x, y = V['i'], V['x'], V['y']; lay = st.at(y)
        if phase == 'start': a = f - V['t0']
        elif phase in ('end', 'interrupt'): a = 99; sp = 1.0 if phase == 'end' else 1.6; tb = V['tb'] / sp; t = f - tb
        else: a = 99
        if phase in ('start', 'sustain'):
            g, fz, cr = grow(a)
            if g <= 0:
                if a > -1: items.append((y, lambda V=V, lay=lay, a=a: puffs(lay, [(V['x'] + j * 2.5 - 2.5, V['y'] - 1, 2.4 + 1.6 * (a + 1), 1.0) for j in range(3)], MIST, seed=V['seed'])))
                continue
            hop = (5, 4, 2.5, 1, 0)[min(4, int(a * 2))] if a < 2.5 else 0; B, Fr = foot(V, T, min(1, .45 + a * .6), hop * (.5 + V['w'] / 12)); ph_ = ((T / N - (V['u'] / 190 + .21 * i)) % 1) / .45; gl = V['h'] * g * (1.05 - 1.2 * ph_) if ph_ < 1 and fz > 1 else None
            def one(V=V, lay=lay, g=g, fz=fz, cr=cr, B=B, Fr=Fr, gl=gl, a=a):
                st.shade(V['x'] + V['w'] * .8, V['y'] + 1, V['w'] * 1.9, V['w'] * .8); puffs(lay, B, MIST, w=(T % N) / N, seed=V['seed']); paint(lay, V, g, fz, cr, 0, 2 * math.pi * (T % N) / N, gl); puffs(lay, Fr, MIST, w=(T % N) / N, seed=V['seed'] + 1)
                P, D = crownspray(V, T, (V['t0'] + 2 - 12) if phase == 'start' else None, None, g)
                if fz > .6: puffs(lay, P, MIST, w=(T % N) / N, seed=V['seed'] + 2)
                for px_, py_, vx, vy, j in D:
                    if py_ < V['y'] - 2: needle3(st.debris if d.near else lay, px_, py_, math.atan2(vy, vx), 6.5, 1.5, seed=90 + j, tail=.4, tip=.16, sides=4, lines=0)
            items.append((y, one))
        else:
            cr_ = clamp((t + 2.2) / 2.0) if t < 0 else 1.0; B, Fr = foot(V, 0, 1.0)
            def one(V=V, lay=lay, t=t, cr_=cr_, B=B, Fr=Fr):
                puffs(lay, B, MIST, seed=V['seed'])
                if t < 0: st.shade(V['x'] + V['w'] * .8, V['y'] + 1, V['w'] * 1.9, V['w'] * .8); paint(lay, V, 1.0, 2.0, 1.0, cr_)
                else:
                    A, lab, P = blocks(d.name, V['i'], t, True); fall(st, lay, A, lab, P, 1.0, 99, 2.6 if phase == 'end' else 3.4)
                    A, lab, P = blocks(d.name, V['i'], t, False); fall(st, lay, A, lab, P, 1.0, .8, 2.6 if phase == 'end' else 3.4)
                    if t < 9: puffs(lay, [(V['x'] + math.cos(j * 1.26 + V['i']) * V['w'] * (1 + 1.4 * (1 - .74 ** t)), V['y'] - 2 - V['h'] * (.25 + .12 * (j % 3)) * (1 - .74 ** t) - .6 * t, (V['w'] * .7 + 2.6) * (.6 + .6 * (1 - .74 ** t)) * clamp((11 - t) / 7) ** .5, clamp(1.15 - t / 10)) for j in range(5)], MIST, seed=V['seed'] + 4)
                puffs(lay, Fr, MIST, seed=V['seed'] + 1)
            items.append((y, one))


def lying(st, d, gone=0.0):
    """what stays: the stump of every spout, the blocks that came down whole, the snow at their feet"""
    items = []
    for V in vents(d.name):
        lay = st.at(V['y']); B, Fr = foot(V, 0, 1.0 - .8 * gone); A, lab, P = blocks(d.name, V['i'], 40, True)
        def one(V=V, lay=lay, A=A, lab=lab, P=P, B=B, Fr=Fr):
            puffs(lay, B, MIST, seed=V['seed'])
            if gone <= 0: fall(st, lay, A, lab, P, 1.0, 99)
            else: melt(st, lay, A, lab, P, V, gone)
            puffs(lay, Fr, MIST, seed=V['seed'] + 1)
        items.append((V['y'], one))
    depth(items)


def melt(st, lay, A, lab, P, V, k):
    """the stump sinks into the ground and the lying blocks shrink away"""
    st2 = [p for p in P if p[0] % 10 == 0]; rest = [p for p in P if p[0] % 10 != 0]
    for j, x, y, h, *_ in st2:
        m = lab == j; ys, xs = np.nonzero(m)
        if not len(ys): continue
        top = ys.min(); down = int(round((V['y'] - top) * min(1, k * 1.15))); keep = m & (np.arange(H)[:, None] < V['y'] + 1 - down); sh = np.zeros((H, W), bool); sh[down:] = keep[:H - down] if down else keep; sh &= np.arange(H)[:, None] <= V['y'] + 1
        if sh.sum() < 4: continue
        C = np.zeros((H, W, 3), np.uint8); C[down:] = A[:H - down, :, :3] if down else A[..., :3]; lay.put(cv2.dilate(sh.astype(np.uint8), CROSS).astype(bool) & ~sh & (np.arange(H)[:, None] <= V['y'] + 1), VINK); lay.put(sh, C[sh])
    if rest: fall(st, lay, A, lab, rest, clamp(1 - k * 1.3), 99)


def forward(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('emission', *(d.hand_at(min(f, 2)) if phase == 'start' and f < GO else d.hand)); st.mark('strike', *strike(d)); st.mark('max_reach', *d.P(REACH))
    if phase == 'residue': frost(st, d, 999, 0, f, NR); lying(st, d); twinkle(st, d, f); glow(st, d, .35); return st
    if phase == 'residue_end': k = (f + 1) / PH['residue_end'][0]; frost(st, d, 999, k, 0, NR); lying(st, d, k); glow(st, d, .35 * (1 - k)); return st
    if phase == 'start' and f < GO: gather(st, d, f); return st
    items = []
    if phase in ('start', 'sustain'):
        T = f - 12 if phase == 'start' else f; rel = GO - 12 if phase == 'start' else None; e = f - GO if phase == 'start' else 99
        frost(st, d, (0, 22, 52, 84, 112, 140)[e] if phase == 'start' else 999, 0, T, N); glow(st, d, min(1, (e + 1) / 3) if phase == 'start' else 1, f if phase == 'start' else 99)
        head = (.42, .92)[e] if phase == 'start' and e < 2 else 1.0; gale(st, d, T, head) if e >= 0 else None
        if phase == 'sustain' or e >= 1: churn(st, d, T, rel + 1 if rel is not None else None); drift(st, d, T, REACH if phase == 'sustain' else (0, 0, 84, 108, 128, 138)[e])
        gusts(st, d, T, rel + 1 if rel is not None else None, None, (REACH + 6) if phase == 'sustain' else land(d) + 12 + 24 * max(0, e - 1)); spouts(st, d, phase, f, T, items); depth(items); palm(st, d, T, (.7, 1.0)[min(1, e)] if phase == 'start' else 1.0); return st
    sp = 1.0 if phase == 'end' else 1.6; T = f; tail = (.30, .62, .90, 1.2)[min(3, int(f * sp))] if f * sp < 4 else 2
    frost(st, d, 999, 0, f, N); glow(st, d, clamp(1 - f / 12)); gale(st, d, T, 1.0, tail, 1 - .25 * min(1, f * sp / 3)); churn(st, d, T, None, 0, 1 - .3 * clamp(f / 8)); drift(st, d, T, REACH, 1 - clamp(f * sp / 5)); gusts(st, d, T, None, 0); spouts(st, d, phase, f, T, items); depth(items)
    C = chips(d.name, phase); C.draw(st.back if d.away else st.debris, f)
    if f * sp < 2: palm(st, d, T, 1 - .45 * f * sp)
    return st


def draw(anim, d, phase, f): return area(d, phase, f) if anim == 'area' else forward(d, phase, f)


def meta(anim, d, phase):
    if anim == 'area': return areameta(d, phase)
    ev = {'start': [(0, 'anticipation'), (GO, 'release'), (GO + 1, 'first_contact'), (GO + 1, 'vent_erupts', {'vent': 1}), (GO + 2, 'vent_erupts', {'vent': 2}), (GO + 2, 'vent_erupts', {'vent': 3}), (GO + 3, 'vent_erupts', {'vent': 4}), (11, 'full_reach')],
          'sustain': [(0, 'damage_pulse'), (4, 'damage_pulse'), (8, 'damage_pulse')], 'end': [(0, 'emission_stops'), (3, 'vents_break'), (13, 'settled')], 'interrupt': [(0, 'emission_stops'), (2, 'vents_break'), (7, 'settled')], 'residue': [], 'residue_end': [(11, 'ground_clear')]}[phase]
    V = [{'along_px': round(v['u']), 'height_px': round(v['h'])} for v in vents(d.name)]
    return {'events': ev, 'ground_footprint': {'shape': 'cone', 'origin': 'caster_feet', 'length_px': int(REACH), 'half_width_at_end_px': round(float(width(REACH * .9))), 'angle_degrees': round(2 * math.degrees(math.atan(HALF)))}, 'vents': V, 'gale_strikes_ground_at_px': land(d),
            'next': {'start': 'sustain', 'sustain': 'end', 'end': 'residue', 'interrupt': 'residue', 'residue': 'residue_end', 'residue_end': None}[phase]}


def timeline(anim, d):
    if anim == 'area': return areatimeline(d)
    return {'len': 3600, 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1600, 'idle')], 'moments': [150, 300, 350, 400, 500, 900, 1650, 1900, 2900], 'clips': [{'part': 'start', 'at': 0}, {'part': 'sustain', 'at': 600, 'until': 1500}, {'part': 'end', 'at': 1500}, {'part': 'residue', 'at': 2200, 'until': 2840}, {'part': 'residue_end', 'at': 2840}]}


# ================================================================================================ AREA
# A blizzard round her: from her one hand a burst of driven snow strikes the ground beside her; out of it three long torn crescents of snow sweep round her
# clockwise like a vortex, ever wider (26, 52, 78, 104 px on the game's rings) and out past the rim; the ground freezes behind them and a six-armed snowflake etches itself into the frost.
# Where the blizzard passes, broad clusters of ice crystals shoot out of the ground where enemies would stand, snow heaped at their feet.
# At the rim the blizzard breaks into a soft bank of snow with a few shards in it. The clusters stand while snow falls, then crack and come down in pieces;
# the frost thaws from her outward, four patches stay (the game's ice terrain), the stumps sink.
import WWW as _W
AHOLD_I = [50, 50, 50, 72]                                              # cast_area: her arm comes down on frame 4, 222 ms in
IAP = {'cast': (7, AHOLD_I + [50] * 3, False), 'blizzard': (16, 50, False, 'any'), 'hold': (12, 100, True, 'any'), 'shatter': (16, 50, False, 'any'), 'patches': (16, 100, True, 'any'), 'patches_end': (10, 80, False, 'any')}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': IAP, 'kind': 'blizzard_ice_clusters_ring', 'body': 'cast_hold'}
VIEW = {'area': ((404, 330), lambda dn: (202, 196))}
IA_R, IA_IN, IA_Z = 104, 22, 12                                         # reach, her clear island, how high the blizzard flies
IAFRONT = (24, 31, 40, 50, 59, 68, 77, 86, 95, 103, 107, 109, 110, 110, 110, 110)        # the front of the blizzard (true px): 26, 52, 78, 104 on frames 0, 3, 6, 9 = the game's rings
IAFADE = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .22, .48, .80, 9, 9, 9)        # the crescents tear apart after the burst
ICLU = ((-.52, 84, 34, 36), (-2.62, 82, 30, 33), (.52, 88, 30, 32), (2.62, 90, 32, 34), (1.57, 70, 22, 28), (.33, 101, 20, 24), (2.81, 101, 21, 25))      # clusters: angle (- = behind her), distance, height, width; between the arms of the snowflake, never behind her head
ICLF = ((0, -2, 1.0, .17, .03), (-.22, -1, .72, .14, -.30), (.24, -1, .64, .14, .34), (-.34, 0, .46, .115, -.56), (.34, .5, .40, .11, .60), (-.11, 3, .36, .11, -.20), (.14, 3.5, .30, .10, .26), (.02, 4.5, .22, .09, .06))      # one cluster: place across, depth, length, half width, lean; the tall one in the middle, the others fan out, small ones in front
ISHARD = ((-.20, 110, 15), (.88, 108, 11), (1.20, 111, 17), (1.27, 107, 9), (2.02, 109, 12), (2.38, 110, 15), (-2.96, 108, 13), (-1.12, 107, 9), (-2.10, 108, 11))      # the few shards in the snow bank at the rim: angle, distance, length
ICL = P_('#14246e', '#2a4fb0', '#4680d8', '#7fb2ef', '#c2defb', '#f4faff')      # the crystals: clear light blue
IAPATCH = ((0., 60.), (1.5708, 60.), (3.1416, 60.), (-1.5708, 60.))


def iakeep():
    """her silhouette and 6 px round it: nothing is drawn there"""
    w = np.where(_gy < FY - 46, 14, 18); return (np.abs(_gx - FX) <= w) & (_gy >= FY - 60) & (_gy <= FY + 7)


@lru_cache(None)
def iakeepd(): return cv2.distanceTransform((~iakeep()).astype(np.uint8), cv2.DIST_L2, 5)      # how far from her clear zone


@lru_cache(None)
def iapolar(z):
    u = (_gx - FX).astype(np.float32); v = ((_gy + z - FY) / K).astype(np.float32); return np.hypot(u, v), np.arctan2(v, u), v


def iapop(t, over=1.14, dur=1.6):
    """growth of a crystal that shoots out: 0 -> over -> 1"""
    if t <= 0: return 0.
    u = t / dur; return over * (1 - (1 - u) ** 2.2) if u <= 1 else max(1.0, over - (over - 1) * (u - 1) * 1.6)


@lru_cache(None)
def iavents():
    """the clusters: where they stand, when the blizzard passes them, their crystals (x, y, length, half width, lean, seed, number)"""
    o = []
    for i, (a, r, h, w) in enumerate(ICLU):
        x, y = _W.ground_pt(a, r); t0 = next(f for f in range(16) if IAFRONT[f] >= r - 2) + .5; R = np.random.default_rng(500 + 23 * i); n = 8 if w >= 30 else 7 if w >= 26 else 6; C = []
        for j, (fx, dy, fl, fw, le) in enumerate(ICLF[:n]):
            C.append((x + fx * w + R.uniform(-1.2, 1.2), y + dy * (.6 + .4 * h / 34), fl * h * 1.12 * R.uniform(.9, 1.08), max(2.2, fw * w * R.uniform(.92, 1.08)), le + R.uniform(-.1, .1) + .12 * math.cos(a), 600 + 31 * i + 7 * j, j))
        o.append(dict(i=i, a=a, u=r, x=x, y=y, h=h, w=w / 2, W=w, t0=t0, seed=500 + 23 * i, tb=(0, 1.2, .5, 1.6, .9, .3, 1.4)[i], C=C))
    return o


# ------------------------------------------------------------------------------------------------ the blizzard
def iacrescents(st, T, Rf, fade=0.0):
    """three long torn crescents of driven snow (and two thin ones further in) sweep round her clockwise like a vortex: thick in the middle, torn at both tips, the tails curling inward; the heads run out ahead of the frost"""
    if fade > 1.5: return
    R, A, v = iapolar(IA_Z); G = np.zeros((H, W), np.float32); S = np.zeros((H, W), np.float32); TP = np.zeros((H, W), np.float32); big = min(1, .42 + Rf / 75)
    for L, dr, hw, a0, sp, out in ((3.3, 0, 20.0, 0., .34, 1.), (3.3, 0, 20.0, 2.094, .34, 1.), (3.3, 0, 20.0, 4.189, .34, 1.), (2.0, -.42, 8.0, 1.0, .46, 0.), (2.0, -.42, 8.0, 4.1, .46, 0.)):
        d_ = np.mod(a0 + sp * T - A, 2 * math.pi); t = d_ / L; rc = np.maximum(IA_IN + 10, Rf * (1 + dr) + out * (4 + 12 * clamp(Rf / 70)) - (56 if out else 24) * big * t ** 1.25)
        half = hw * big * smooth(t, 0, .2) ** .5 * np.clip(1 - t, 0, 1) ** .6 + 1.0; g = np.where(t < 1, np.clip(1.16 - np.abs(R - rc) / half, 0, 1), 0)
        tp = np.maximum(1 - smooth(t, 0, .14), smooth(t, .70, 1.0)); up = g > G; S = np.where(up, d_ * Rf, S); TP = np.where(up, tp, TP); G = np.maximum(G, g)
    G *= (R > IA_IN + 2) * np.clip(iakeepd() / 12, 0, 1) ** .7 * (1 - .5 * TP); n = wavp(71, (S - 26 * T) / 6, R / 2.4, 64, 64) + 1.1 * wavp(73, (S - 26 * T) / 3, R / 1.9, 64, 64)
    t_ = Lay(); m = band(t_, G, (.40 + 1.3 * TP) * n, .30 + .60 * fade)
    if not m.any(): return
    keep = iakeep(); m &= ~keep; core = (G > .55) & m & (np.abs(wavp(80, (S - 52 * T) / 8, R / 1.4, 64, 64)) < .14); t_.put(isl(core, 5), HAZE[3])
    t_.put(isl(m & (G > .45) & ~core & (np.abs(wavp(84, (S - 60 * T) / 18, R / 1.3, 64, 64)) < .07), 4), HAZE[1])      # streaks of wind inside
    for nm, w_ in (('back', v < 0), ('front', v >= 0)): k = m & w_; getattr(st, nm).a[k] = t_.a[k]
    sh = np.roll(m, IA_Z, 0) & ~keep; sl = st.shadow.a; sl[sh & (sl[..., 3] < 60)] = (14, 9, 26, 60)      # its shadow on the frost


def iagusts(st, T, rel=None, stop=None, n=22, out=112):
    """wind streaks race round her over the frost, low and high, every one for itself"""
    for i, age, life, r in cyc(T, N, n, (4, 7), 131, rel, stop):
        q = age / life; R0 = r.uniform(IA_IN + 16, 112) * min(1, out / 112); a0 = r.uniform(0, 6.283); sp = r.uniform(9, 13) / R0; ln = r.uniform(26, 50) / R0; z0 = r.uniform(3, 30); ph = r.uniform(0, 6.28)
        hd = a0 + sp * (age + 1); tl = hd - ln * min(1, (age + 1) / 1.6) * (1 - smooth(q, .55, 1.0)); keep = iakeep()
        if hd - tl < .05: continue
        pts = [_W.ground_pt(a, R0 + 3 * math.sin(a * 3 + ph), z0 + 3 * math.sin(a * 4 + ph)) for a in np.linspace(tl, hd, 9)]
        if any(keep[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))] for x, y in pts): continue
        lay = st.at(_W.ground_pt(hd, R0)[1]); b_ = i % 3 == 0; lay.line(pts, HAZE[0], 2 + b_); lay.line(pts[2:], HAZE[2], 1 + b_); lay.line(pts[-4:], HAZE[3], 1)


def iasnow(st, T, rel=None, n=18):
    """snowflakes drift down over the frost"""
    keep = iakeep()
    for i, age, life, r in cyc(T, N, n, (9, 12), 141, rel):
        q = age / life; a = r.uniform(0, 6.283); d_ = math.sqrt(r.uniform(.05, 1)) * 118; x, y = _W.ground_pt(a, d_, 56 * (1 - q) + 2); x += 5 * math.sin(q * 6 + i)
        if keep[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))] or q > .92: continue
        xi, yi = int(round(x)), int(round(y)); lay = st.debris; big = i % 3 == 0
        for dx_, dy_ in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): lay.put(np.array([[True]]), WHT if (dx_, dy_) == (0, 0) else HAZE[2], xi + dx_, yi + dy_)
        if big:
            for dx_, dy_ in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)): lay.put(np.array([[True]]), HAZE[1] if abs(dx_) + abs(dy_) == 2 and dx_ * dy_ else HAZE[2], xi + dx_, yi + dy_)
# ------------------------------------------------------------------------------------------------ the frost and its snowflake
@lru_cache(None)
def iafrostmap():
    u, v = (_gx - FX).astype(np.float32), ((_gy - FY) / K).astype(np.float32); R = np.hypot(u, v); A = np.arctan2(v, u); n = lumpy(58, 20, 3); n2 = lumpy(61, 8, 2)
    spike = 1.8 * np.abs(wavp(63, _W.round_(A, 40), R / 2.0, 40, 32)); F = np.zeros((H, W), bool); F2 = F.copy(); r = np.random.default_rng(17)
    for i in range(46):                                                # ferns of frost that grow outward
        a = r.uniform(0, 6.283); d0 = r.uniform(IA_IN + 10, 104); b = a + r.uniform(-.5, .5); L = r.uniform(9, 18); c, z = math.cos(b), math.sin(b)
        g = lambda t, w_: (FX + math.cos(a) * d0 + c * t - z * w_, FY + (math.sin(a) * d0 + z * t + c * w_) * K); M = line_mask([g(0, 0), g(L, 0)], 1)
        for t in np.arange(3, L - 1, 3.6): bb = (L - t) * .42; M |= line_mask([g(t, 0), g(t + bb * .8, bb)], 1) | line_mask([g(t, 0), g(t + bb * .8, -bb)], 1)
        (F if i % 3 else F2)[M] = True
    return R, A, n, n2, spike, F, F2


@lru_cache(None)
def iapatchmap():
    u, v = (_gx - FX).astype(np.float32), ((_gy - FY) / K).astype(np.float32); D = np.full((H, W), -99., np.float32)
    for k, (a, r) in enumerate(IAPATCH):
        cx, cy = math.cos(a) * r, math.sin(a) * r; D = np.maximum(D, 30 - np.hypot(u - cx, (v - cy) * 1.15) + 3.5 * wavp(541 + k, u / 8, v / 6, 32, 32) + 1.2 * wavp(551 + k, u / 4, v / 3, 32, 32))
    return np.where(np.hypot(u, v) < IA_IN + 8, -99, D)


def iafrost(st, s, T=0.0, gone=0.0, n_=N):
    """frost on the ground, s = how deep inside it each pixel lies (px): a pale film, a sheen running outward, ferns, a crisp rim, glints"""
    R, A, n, n2, spike, F, F2 = iafrostmap()
    if gone: s = np.where(n * .5 + .18 * n2 + .55 > gone * 1.55 - .42, s - 22 * gone ** 1.3, -9)
    on = isl(cv2.morphologyEx((s > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool), 14)
    if not on.any(): return on
    lay = st.ground; rim = on & ~cv2.erode(on.astype(np.uint8), CROSS).astype(bool); sheen = np.sin(R / 46 * 2 * math.pi - 2 * math.pi * T / n_ + .8 * n); hi = on & (s > 4) & (n2 * .55 + n * .5 + .62 * sheen > .45)
    g = 1 - .4 * gone; lay.alpha = .74 * g; lay.put(on, FROSTW[1]); lay.alpha = .60 * g; lay.put(hi, FROSTW[3]); lay.alpha = .95 * g; lay.put(F & on & (s > 1), FROSTW[2]); lay.put((F2 | (F & hi)) & on & (s > 1), FROSTW[4])
    lay.put(rim, FROSTW[1]); top = rim & np.roll(on, -1, 0) & ~np.roll(on, 1, 0); lay.put(np.roll(top, 1, 0) & on, FROSTW[4]); lay.put(rim & ~np.roll(on, -1, 0), FROSTW[0]); lay.alpha = 1.
    return on


def iadisc(out):
    R, A, n, n2, spike, F, F2 = iafrostmap(); return np.minimum.reduce([out - R + 5 * n - spike, R - IA_IN - 2 + 3 * n, np.full_like(R, 40)])


@lru_cache(None)
def iaflakemap():
    """a six-armed snowflake for the frost: arms with pairs of branches and a diamond tip, a ring round her island; none points straight behind her"""
    M = np.zeros((H, W), bool); P = lambda r, a: (FX + math.cos(a) * r, FY + math.sin(a) * r * K)
    for k in range(6):
        a = k * math.pi / 3; M |= line_mask([P(IA_IN + 9, a), P(97, a)], 2)
        for r0, L in ((44, 13), (62, 16), (80, 11)):
            for sd in (-1, 1): e = a + sd * .75; M |= line_mask([P(r0, a), (P(r0, a)[0] + math.cos(e) * L, P(r0, a)[1] + math.sin(e) * L * K)], 2)
        tip = [P(97, a), P(103, a + .05), P(109, a), P(103, a - .05), P(97, a)]; M |= line_mask(tip, 1)
    M |= line_mask([P(IA_IN + 9, t) for t in np.linspace(0, 2 * math.pi, 64)], 1)
    R = iafrostmap()[0]; return M & ~iakeep(), R


def iaflake(st, out, T=0.0, k=1.0, pulse=None):
    """the snowflake etched into the frost: a white groove with a deep edge below it; a white glow runs out along the arms"""
    M, R = iaflakemap(); m = M & (R < out - 6)
    if not m.any() or k <= 0: return
    lay = st.ground; lay.alpha = k; lay.put(shift(m, 0, 1) & ~m, FROSTW[0]); lay.put(m, WHT if pulse is None else FROSTW[4])
    if pulse is not None: lay.put(m & (np.abs(R - pulse) < 7), WHT)
    lay.put(m & (R > out - 16) & (R < out - 6), WHT); lay.alpha = 1.




# ------------------------------------------------------------------------------------------------ the rim: a soft bank of snow with a few shards
def iarim(st, part, t=None, gone=0.0):
    """the half of the rim behind her (part 'back') or in front: where the blizzard breaks, snow rolls out and settles into a soft bank, a few shards shoot up in it.
    t = frames since the blizzard reached the rim (None = it lies settled), gone = it thaws away"""
    back = part == 'back'; lay = st.back if back else st.front; R = np.random.default_rng(97); P = []
    for j in range(56):
        a = 2 * math.pi * (j + R.uniform(-.35, .35)) / 56; rr0 = 4.4 + 1.8 * math.sin(j * 2.3) + R.uniform(0, 1.6) - 1.2 * (j % 2); u = 106 + 3 * (j % 2) + R.uniform(-1.5, 2); dt = R.uniform(0, .7); dg = R.uniform(0, .6)
        if (math.sin(a) < 0) != back: continue
        e, s, z = 1., 1., 0.
        if t is not None:
            tt = t - dt
            if tt < -.4: continue
            e = clamp(tt / 4); w0 = min(1, (tt + .8) / 1.4); s = (1 + .8 * (1 - e)) * w0; z = 7 * (1 - e) * w0
        rr = rr0 * s * (1 - clamp(gone * 1.6 - dg)); x, y = _W.ground_pt(a, u - 4 * (1 - e), z + rr * .3); P.append((x, y, rr, 1.0))
    puffs(lay, P, MIST, w=0, seed=7 if back else 8)
    for j, (a, u, L) in enumerate(ISHARD):
        if (math.sin(a) < 0) != back: continue
        g = (1.0 if t is None else iapop(t + .6 - .3 * (j % 4))) * (1 - clamp(gone * 1.5 - .08 * j)); x, y = _W.ground_pt(a, u)
        if g > .08: crystal3(lay, x, y, L, 2.0 + L * .08, .55 * math.cos(a) + (.2 if j % 2 else -.2), j * 1.3, .42, 700 + j, ICL, g, VINK, 5, .42, WHT, .32)
        if g > .3: puffs(lay, [(x - 2, y + 1, 2.6 * min(1, g), 1.0), (x + 2.5, y + 1.5, 2.1 * min(1, g), 1.0)], MIST, seed=720 + j)


# ------------------------------------------------------------------------------------------------ the clusters
def iafoot(V, k=1.0):
    """the snow heaped at the foot of a cluster -> (behind, in front) for puffs()"""
    x, y, W_ = V['x'], V['y'], V['W']; R = np.random.default_rng(V['seed'] + 5); back, front = [], []
    for j in range(7):
        u = (j + .5) / 7 * 2 - 1; px = x + u * W_ * .58 + R.uniform(-1.5, 1.5); sd = -1 if j % 2 else 1; py = y + 1 + sd * R.uniform(1.0, 2.6); r = (3.4 + 2.8 * (1 - abs(u)) + R.uniform(0, 1.4)) * k
        (back if sd < 0 else front).append((px, py, r, min(1, k * 1.4)))
    return back, front


def iapaint(lay, V, gs):
    """the crystals of one cluster, the back row first; gs = how far each is out of the ground"""
    for x, y, L, w, le, sd, j in sorted(V['C'], key=lambda c: c[1]):
        if gs[j] > .08: crystal3(lay, x, y, L, w, le, sd * .37, .42, sd, ICL, gs[j], VINK, 6 if j == 0 else 5, .42, WHT, .32)


@lru_cache(None)
def iafrozen(i):
    """a grown cluster, painted once; every crystal cut across into pieces: the foot stays (and the middle of the tall one, which comes down whole), the rest falls"""
    V = iavents()[i]; A = np.zeros((H, W, 4), np.uint8); lab = np.full((H, W), -1, int); base = {}
    for x, y, L, w, le, sd, j in sorted(V['C'], key=lambda c: c[1]):
        t_ = Lay(); crystal3(t_, x, y, L, w, le, sd * .37, .42, sd, ICL, 1.0, VINK, 6 if j == 0 else 5, .42, WHT, .32); m = t_.on(); A[m] = t_.a[m]; base[j] = y
        ys, xs = np.nonzero(m); R = np.random.default_rng(sd + 9); z = (xs - x) * math.sin(le) + (y - ys) * math.cos(le) + (xs - x) * R.uniform(-.35, .35)
        b = np.zeros(len(ys), int) if L < 10 else np.where(z < L * R.uniform(.30, .40), 0, np.where(z < L * .66, 1 if j == 0 else 2, 3 if L > 18 else 2)); lab[ys, xs] = i * 100 + j * 10 + b
    P = []
    for code in np.unique(lab[lab >= 0]):
        ys, xs = np.nonzero(lab == code)
        if len(ys) > 5: P.append((int(code), float(xs.mean()), float(ys.mean()), max(1.0, base[(code % 100) // 10] - float(ys.mean()))))
    on = lab >= 0; inner = on & ~(A[..., :3] == np.array(VINK, np.uint8)).all(-1); s = (_gx - V['x']) * .8 + (V['y'] - _gy); sv = s[inner]
    return A, lab, P, inner, s, float(sv.min()), float(sv.max())


def iacluster(st, V, a, T=0.0, crack=0.0, shine=False):
    """one cluster, a = frames since the blizzard passed it: snow smokes where it is about to break out, then its crystals shoot out, the tall one first, and the snow settles at their feet.
    Grown: light runs over the facets (shine), cracks run up from the foot (crack)"""
    lay = st.at(V['y'])
    if a < 0:
        if a > -1: puffs(lay, [(V['x'] + j * 4 - 4, V['y'] - 1, 2.4 + 2.2 * (a + 1), 1.0) for j in range(3)], MIST, seed=V['seed'])
        return
    gs = [iapop(a - .25 * j) for j in range(len(V['C']))]; B, Fr = iafoot(V, min(1, .45 + .5 * a) + .5 * clamp(1 - a / 2.5))
    st.shade(V['x'] + V['W'] * .15, V['y'] + 1, V['W'] * .62 * min(1, gs[0] + .3), V['W'] * .22); puffs(lay, B, MIST, seed=V['seed'])
    if any(g != 1.0 for g in gs): iapaint(lay, V, gs)
    else:
        A, lab, P, inner, s, s0, s1 = iafrozen(V['i']); on = lab >= 0; lay.put(on, A[..., :3][on])
        if shine:
            ph = ((T / N - .17 * V['i']) % 1) / .5
            if ph < 1: g_ = s0 - 3 + ph * (s1 - s0 + 6); lay.put(inner & (np.abs(s - g_) < 1.2), WHT); lay.put(inner & (np.abs(s - g_ - 2.6) < .6), ICL[4])
        if crack > 0:
            c = np.zeros((H, W), bool)
            for x, y, L, w, le, sd, j in V['C']:
                if L < 9: continue
                q = np.linspace(0, crack * .9, 7); c |= line_mask([(x + math.sin(le) * L * e + (.9 if k % 2 else -.9), y - math.cos(le) * L * e * .95) for k, e in enumerate(q)], 1)
            c &= inner; lay.put(c, WHT); lay.put(shift(c, 1, 0) & inner & ~c, ICL[0])
    puffs(lay, Fr, MIST, seed=V['seed'] + 1)


def iaglints(st, T):
    """light catches on the crystals, now here, now there"""
    Vs = iavents()
    for i, age, life, r in cyc(T, N, 9, (3, 5), 151):
        V = Vs[i % len(Vs)]; x, y, L, w, le, sd, j = V['C'][int(r.uniform(0, 3))]; h_ = L * r.uniform(.45, .85); s_ = math.sin(math.pi * age / life)
        spark(st.at(V['y']), x + math.sin(le) * h_ + r.uniform(-1.5, 1.5), y - math.cos(le) * h_ * .95, 1 + (s_ > .75), WHT if s_ > .5 else ICL[4])


def iablocks(i, t, stay):
    """the pieces of cluster i, t frames after it broke; they fall outward. stay = only the feet and the piece that lies on, or only those that melt"""
    A, lab, P = iafrozen(i)[:3]; V = iavents()[i]; ca, sa = math.cos(V['a']), math.sin(V['a']); o = []
    for j, x, y, h in P:
        b = j % 10; r = np.random.default_rng(900 + j); keep = b <= 1
        if keep != stay: continue
        if b == 0: o.append((j, x, y, h, -1, 0, 0, 0)); continue
        o.append((j, x, y, h, t - (3 - b) * .35, ca * r.uniform(.8, 2.4) + r.uniform(-1.0, 1.0), (sa * r.uniform(.6, 2.0) + r.uniform(-.6, .6)) * K, r.uniform(0, 1.4)))
    return A, lab, o


def iastumps(st, k=0.0):
    """what stays of the clusters: the feet of the crystals and one piece lying beside them; k = they sink away"""
    for V in sorted(iavents(), key=lambda V: V['y']):
        lay = st.at(V['y']); A, lab, P = iablocks(V['i'], 40, True); B, Fr = iafoot(V, .8 * (1 - .8 * k)); puffs(lay, B, MIST, seed=V['seed'])
        if k <= 0: fall(st, lay, A, lab, P, 1.0, 99)
        else: melt(st, lay, A, lab, P, V, k)
        puffs(lay, Fr, MIST, seed=V['seed'] + 1)


# ------------------------------------------------------------------------------------------------ the parts
def iablizzard(st, f):
    T = f - 16; Rf = IAFRONT[f]; t = f - 9; iafrost(st, iadisc(Rf), T); iaflake(st, Rf, T, min(1, (f + 1) / 4)); st.pool(FX, FY, Rf + 8, COLD, .16 + .06 * clamp(f / 6))
    iacrescents(st, T, Rf, IAFADE[f]); iarim(st, 'back', t)
    for V in sorted(iavents(), key=lambda V: V['y']): iacluster(st, V, f - V['t0'], T)
    iarim(st, 'front', t); iagusts(st, T, -15, None, 10 + int(min(f, 10)), Rf + 2); iasnow(st, T, -8) if f >= 8 else None
    if 0 <= t <= 1: st.pool(FX, FY, 118, COLD, .30 - .12 * t)
    for V in iavents():
        if 0 <= f - V['t0'] < 2: st.pool(V['x'], V['y'], 14 + V['W'], COLD, .28)


def iahold(st, T):
    iafrost(st, iadisc(110), T); iaflake(st, 110, T, 1.0, IA_IN + 4 + (T % N) / N * 108); st.pool(FX, FY, 118, COLD, .22); iarim(st, 'back')
    for V in sorted(iavents(), key=lambda V: V['y']): iacluster(st, V, 99, T, shine=True)
    iarim(st, 'front'); iaglints(st, T); iagusts(st, T, None, None, 20); iasnow(st, T)


def iashatter(st, f):
    """the clusters crack from the foot up, then break into pieces that fall outward; the frost and the snow bank thaw from her outward, the patches stay"""
    t = f - 3; R = iafrostmap()[0]; PM = iapatchmap(); s = iadisc(110); g = clamp((f - 5) / 7)
    if t > 0: s = np.where(PM > 0, np.maximum(s, np.minimum(PM, 40)), np.minimum(s, R - IA_IN - 4 - 120 * clamp(t / 11) ** .9))
    iafrost(st, s, f); iaflake(st, 110, f, clamp(1 - f / 7)); st.pool(FX, FY, 118, COLD, .22 * clamp(1 - f / 10)); iarim(st, 'back', None, g)
    for V in sorted(iavents(), key=lambda V: V['y']):
        lay = st.at(V['y']); tt = f - 3 - V['tb'] * .6
        if tt < 0: iacluster(st, V, 99, f, clamp((f + 1) / (3 + V['tb'] * .6))); continue
        B, Fr = iafoot(V); puffs(lay, B, MIST, seed=V['seed'])
        A, lab, P = iablocks(V['i'], tt, True); fall(st, lay, A, lab, P, 1.0, 99, 2.6); A, lab, P = iablocks(V['i'], tt, False); fall(st, lay, A, lab, P, 1.0, .8, 2.6)
        if tt < 9: e = 1 - .74 ** tt; puffs(lay, [(V['x'] + math.cos(j * 1.26 + V['i']) * V['w'] * (.6 + .9 * e), V['y'] - 2 - V['h'] * (.22 + .10 * (j % 3)) * e - .6 * tt, (V['w'] * .40 + 2.4) * (.6 + .6 * e) * clamp((11 - tt) / 7) ** .5, clamp(1.15 - tt / 10)) for j in range(5)], MIST, seed=V['seed'] + 4)
        puffs(lay, Fr, MIST, seed=V['seed'] + 1)
    iarim(st, 'front', None, g)
    if f < 8: iasnow(st, f, None, 18 - 2 * f)


def iapatches(st, T, k=0.0):
    PM = iapatchmap(); on = iafrost(st, np.minimum(PM, 40), T, k, 16); iastumps(st, k)
    if k == 0 and on is not None and on.any():
        for i, age, life, r in cyc(T, 16, 8, (3, 5), 37):
            p = IAPATCH[i % 4]; x, y = _W.ground_pt(p[0], p[1]); x += r.uniform(-18, 18); y += r.uniform(-8, 8); s_ = math.sin(math.pi * age / life)
            if s_ > .3 and on[int(y), int(x)]: spark(st.residue, x, y, 1 + (s_ > .8 and i % 3 == 0), WHT if s_ > .7 else RIMEG[4])


def iacast(st, d, f):
    """the cold runs into her raised hand; on frame 4 she thrusts it down and a burst of driven snow strikes the ground beside her, on the side of that hand"""
    hx_, hy_ = d.hand; st.mark('emission', hx_, hy_); lay = st.cast_back if d.away else st.cast; R = np.random.default_rng(19); x1, y1 = _W.ground_pt(_W.HIT[d.name], _W.HITR); st.mark('release_point', x1, y1)
    if f < 4:
        k = (f + 1) / 4
        for i in range(16):
            a, r0, o = R.uniform(0, 6.283), R.uniform(16, 32), R.uniform(-.8, 2.6); t = (f - o) / 2.4
            if 0 <= t < 1: q = lambda t: (hx_ + math.cos(a + t * 1.4) * (r0 * (1 - t) ** 1.4 + 3), hy_ + math.sin(a + t * 1.4) * (r0 * (1 - t) ** 1.4 + 3) * .85); lay.line([q(max(0, t - .24)), q(t)], HAZE[3 if i % 3 else 1], 1 + (i % 4 == 0))
        if f >= 1: s_ = (0, .7, .9, 1.1)[f]; puffs(lay, [(hx_ + math.cos(f * 1.3 + j * 2.4) * (2.6 + j * .8) * s_, hy_ + math.sin(f * 1.3 + j * 2.4) * 1.9 * s_, (3.4, 2.6, 2.2, 1.8)[j] * s_, 1.0) for j in range(3 + (f >= 2))], HAZE, seed=13, amp=.8)
        if f >= 2: needle3(lay, hx_ + (2 if d.dx >= 0 else -2), hy_ - 4 - f, -math.pi / 2 + .15 * d.dx, 4 + 2.4 * (f - 2), 1.6, seed=11, up=1, tail=.42, tip=.15, sides=4, lines=0)
        if f == 3: spark(lay, hx_ + 1, hy_ - 2, 2, WHT)
        st.pool(hx_, hy_, 12 + 8 * k, COLD, .30 * k); return
    if f > 6: return
    g = f - 4; side = 1 if x1 >= FX else -1; rise = 4 if d.near else 9 if not d.away else 12; bow = 7 if d.near else 3
    path = lambda q: (lerp(hx_, x1, q) + side * bow * 4 * q * (1 - q), lerp(hy_, y1, q) - rise * 4 * q * (1 - q)); q0, q1 = (0, .15, .62)[g], (.75, 1.0, 1.0)[g]
    B = _W.Suds(None); l = math.hypot(x1 - hx_, y1 - hy_) + rise                  # a torn rope of driven snow, twisting
    for q in np.linspace(q0, q1, 40):
        x, y = path(q); w_ = (1.6 + 2.6 * q) * (1 + .20 * math.sin(q * l * .45 - f * 2.4)) * (1 - .5 * smooth(q, q1 - .08, q1) * (g == 0))
        for hh in range(2): e = q * l * .20 - f * 2 + hh * 3.14; B.scr(x + math.sin(e) * 1.1, y + math.cos(e) * .6, w_ * (.9 + .12 * math.cos(e)), 2 * math.cos(e))
    m = B.mask(isle=6); B.draw(lay, m, HAZE); _W.outline(lay, m, GALE[0]); core = m & (np.abs(wavp(81, _gx / 3 + _gy / 5, f * 1.0, 64, 32)) < .12); lay.put(isl(core, 3), WHT)
    for j, o in enumerate((-.45, .4)):                                 # the wind runs along it
        t_ = Lay(); qs = np.linspace(q0 + .1 + .1 * j, q1 - .05, 12); t_.line([(path(q)[0] + o * (1.6 + 2.6 * q), path(q)[1] - o * 1.2) for q in qs], HAZE[1] if j else HAZE[0], 1); lay.put(t_.on() & m, HAZE[1] if j else HAZE[0])
    if g >= 1:                                                         # where it strikes: snow is thrown up in a ring, splinters splay
        e = g - 1; puffs(st.at(y1), [(x1 + math.cos(2 * math.pi * j / 7 + .4) * (6 + 5 * e), y1 + math.sin(2 * math.pi * j / 7 + .4) * (6 + 5 * e) * K - 2 - 2 * e, 3.6 - .8 * e, 1.0) for j in range(7)], MIST, seed=23)
        for j in range(5): a = -math.pi / 2 + (j - 2) * .55; needle3(st.at(y1), x1 + math.cos(a) * (5 + 6 * e), y1 - 2 + math.sin(a) * (4 + 6 * e), a, 7 - 2 * e, 1.6, seed=60 + j, up=1, tail=.4, tip=.16, sides=4, lines=0)
        st.pool(x1, y1, 24, COLD, .30 - .1 * e)


def area(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('max_reach', FX + IA_R, FY)
    if phase == 'cast': iacast(st, d, f)
    elif phase == 'blizzard': iablizzard(st, f)
    elif phase == 'hold': iahold(st, f)
    elif phase == 'shatter': iashatter(st, f)
    elif phase == 'patches': iapatches(st, f)
    else: iapatches(st, 0, (f + 1) / IAP['patches_end'][0])
    return st


def areameta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': IA_R, 'radius_y_px': round(IA_R * K)}; cl = iavents()
    ev = {'cast': [(0, 'anticipation'), (4, 'release')], 'blizzard': [(0, 'first_contact'), (0, 'damage_pulse'), (3, 'damage_pulse'), (6, 'damage_pulse'), (9, 'damage_pulse'), (9, 'full_reach'), (9, 'burst')] + [(int(V['t0']) + 1, 'crystals_grow', {'cluster': V['i'] + 1}) for V in cl] + [(14, 'frozen_solid')],
          'hold': [], 'shatter': [(0, 'cracks'), (3, 'clusters_break')], 'patches': [], 'patches_end': [(9, 'ground_clear')]}[phase]
    m = {'events': ev, 'next': {'cast': None, 'blizzard': 'hold', 'hold': 'shatter', 'shatter': 'patches', 'patches': 'patches_end', 'patches_end': None}[phase], 'origin': 'caster_feet', 'ground_footprint': oval, 'clear_zone_px': IA_IN}
    if phase == 'cast': m.update(kiana_animation='cast_area', start_together_with_next=['blizzard at frame 4 (222 ms)'], release_point_offset=[round(a - b) for a, b in zip(_W.ground_pt(_W.HIT[d.name], _W.HITR), (FX, FY))])
    if phase == 'blizzard': m.update(note='starts on cast frame 4 (222 ms); the front of the blizzard runs 24-110 px, 26/52/78/104 px on frames 0/3/6/9 (the game rings at 210/360/510/660 ms); the crystal clusters grow where it has passed', front_radius_px_per_frame=list(IAFRONT))
    if phase in ('blizzard', 'hold', 'shatter'): m.update(clusters=[{'offset_from_feet': [round(V['x'] - FX), round(V['y'] - FY)], 'height_px': V['h'], 'width_px': V['W']} for V in cl])
    if phase in ('shatter', 'patches', 'patches_end'): m.update(patches=[{'offset_from_feet': [round(math.cos(a) * r), round(math.sin(a) * r * K)], 'radius_x_px': 30, 'radius_y_px': round(26 * K)} for a, r in IAPATCH], note='four patches of frost where the game puts ice terrain')
    return m


def areatimeline(d):
    t0 = 222; t1 = t0 + IAP['blizzard'][0] * 50; t2 = t1 + 1200; t3 = t2 + IAP['shatter'][0] * 50; t4 = t3 + 1200
    return {'len': t4 + 1000, 'moments': [100, 222, 322, 422, 522, 672, 822, t1 + 100, t2 + 100, t2 + 400, t3 + 300, t4 + 400], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1100, 'idle')],
            'clips': [{'part': 'cast', 'at': 0}, {'part': 'blizzard', 'at': t0}, {'part': 'hold', 'at': t1, 'until': t2}, {'part': 'shatter', 'at': t2}, {'part': 'patches', 'at': t3, 'until': t4}, {'part': 'patches_end', 'at': t4}]}
