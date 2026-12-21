"""FLL - Fire Storm. Tier 3: she throws a burning bolt out of one hand up into the sky; above the target the sky catches fire: a soot-violet thunderhead with a furnace in its belly boils up, embers drip from it,
and burning bolts (white-gold thread, amber body, violet coat, as in the approved FL) hammer the ground in four beats, every beat further out, the last one three at once. Where they hit the earth is burnt and stays on fire for a while.
From the original (engine/spells/FLL.py): the soot-violet cloud with its dusty-rose crown and glowing seams, the burning violet-coated bolts, the bursts of fire and the burning ground.
Game (element_caster.gd, mayhem_wave.gd): the storm lands on the first enemy within 168 px (cone about 65 degrees either side) and hurts in four rings at 210 / 400 / 590 / 780 ms after the cast, radius 22 / 45 / 67 / 90 px;
nobody there: 68 px ahead, radius 58. The parts below hit on those beats when cloud and strikes start on the release of the cast (100 ms).
Parts: cast (8 directions) / cloud > cloud_loop > cloud_end ('any', at the target) / strikes > blaze > blaze_end and strikes_miss > blaze_miss > blaze_miss_end (8 directions, at the target: the ring of bolts opens away from her)."""
from dirs import *
from fire8 import wavp, cyc
from LLL import fork, piece
from FL import dense, burnbolt, tongue, kinked, foot, sparks as fsparks, LIVE, cool, G, BURNG, HANDG, THIN, pull, CORE, RAG, RISE, FLARE, FHOT, GROOT

ID, NAME, TIER = 'FLL', 'Fire Storm', 3
ZC, BASE = 160, 26                                                    # middle of the cloud above the ground point of the storm; its flat belly lies BASE px lower
BELLY = ZC - BASE                                                     # 118 px: where the bolts leave the cloud
NCL, NS, NB, NE, NCE = 20, 26, 12, 10, 12                             # frames: cloud loop (60 ms), strikes, blaze loop (60 ms), blaze end (60 ms), cloud end
GO = 100                                                              # ms: the bolt leaves her hand (frame 2 of cast); cloud and strikes start here
RH, RM, UM = 90, 58, 68                                               # the game: radius of a storm on an enemy, radius and distance of a storm that found nobody
UPREV = {'N': 120, 'NE': 120, 'NW': 120, 'E': 120, 'W': 120, 'SE': 80, 'SW': 80, 'S': 68}      # preview: how far ahead the enemy stands. Toward the viewer the cloud must stay above her head
PH = {'cast': (8, 50, False), 'cloud': (8, 50, False, 'any'), 'cloud_loop': (NCL, 60, True, 'any'), 'cloud_end': (NCE, 50, False, 'any')}
for _s in ('', '_miss'): PH.update({'strikes' + _s: (NS, 50, False), 'blaze' + _s: (NB, 60, True), 'blaze' + _s + '_end': (NE, 60, False)})
ANIMS = {'forward': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'sky_strike', 'body': 'cast_hold'}}

P_ = lambda *c: [hx(x) for x in c]
FSKY = P_('#160d2c', '#2a1942', '#452553', '#683a5e', '#94586a',      # soot-violet body, lit dusty-rose crown
          '#86203e', '#c3332e', '#ef6420', '#ffa22c', '#ffdc6e')      # the furnace inside: crimson, red, orange, amber, gold
WARM = (255, 120, 44)
GROW = (.40, .55, .66, .75, .82, .88, .93, .97)                         # the cloud boils out fast: wide enough for the first strike by 150 ms
EMB = (LIVE[3], LIVE[2], hx('#d8304c'), hx('#b02a74'), LIVE[1])     # an ember cools: gold, amber, red, magenta, violet


# ================================================================================================ THE CLOUD
#        x, y from its middle, radius, nearness, light on its top
HEAP = ((-70, -6, 19, 0, .08), (-44, -17, 25, 0, .14), (-12, -24, 30, 0, .18), (22, -19, 27, 0, .15), (52, -10, 22, 0, .10), (78, -1, 15, 0, .05),
        (-90, 9, 13, 8, .02), (-62, 7, 19, 12, .05), (-30, 2, 22, 14, .08), (4, 0, 24, 15, .09), (38, 3, 21, 14, .06), (68, 8, 17, 12, .03), (93, 12, 10, 8, .0),
        (-76, 17, 12, 22, -.04), (-48, 18, 15, 25, -.01), (-17, 17, 17, 27, .01), (14, 18, 17, 27, .0), (44, 18, 15, 25, -.02), (72, 17, 12, 22, -.04))


def head(T, g=1.0, k=0.0):
    """the billows at loop time T. g 0..1 = it boils up out of one burning clump and spreads; k 0..1 = it tears into four banks that drift apart and melt"""
    w = T / NCL; L = []; R = np.random.default_rng(9); tau = 2 * math.pi
    def add(i, x, y, r, near, up, gg, kk):
        z = (.30 + .70 * gg) * (1 - kk) ** .70 * min(1, gg * 9)
        if r * z < 3.8 + 7 * kk: return
        bank = -1.5 + (x > -48) + (x > 0) + (x > 48); X = x * (.22 + .78 * gg) + bank * 16 * kk; Y = y * (.6 + .4 * gg) - 22 * kk ** 1.5 * (1.2 - .3 * abs(bank)); r = r * z
        ry = min(r * .80, max(3, BASE + 1 - Y)) if kk < .3 else r * .74 * (1 - .45 * kk); L.append((FX + X, FY - ZC + Y, near, r * (1.18 + .9 * kk), ry, up + .25 * kk, i, w * (1 if i % 2 else -1)))
    for i, (x, y, r, near, up) in enumerate(HEAP):
        q = R.random(4); far = abs(x + 4) / 96; gg = eout(clamp(g * 1.75 - .62 * far - .12 * q[2]), 2); bank = int(x > -48) + (x > 0) + (x > 48); kk = clamp(k * 1.75 - (.34, .62, .72, .42)[bank] - .14 * q[3] + .12 * (near > 20)); a = tau * (w + x / 190 + q[0] * .2)
        add(i, x + 2.6 * math.cos(a), y + 2.4 * math.sin(a), r * (1 + .045 * math.sin(a + 1)), near, up, gg, kk)
    for i, age, life, r in cyc(T, NCL, 5, (17, 24), 8):              # fresh billows well up out of the belly, roll over the top and sink back in
        t = age / life; x = -64 + 32 * i + r.uniform(-7, 7); q = r.random(4); gg = eout(clamp(g * 2.2 - 1.0 - .2 * q[2]), 2); kk = clamp(k * 2.6 - .2 * q[3]); e = math.sin(math.pi * t) ** .7
        add(50 + i, x + 9 * t, 17 - 30 * t, (11 + 5 * q[0]) * e, 8 + 24 * math.sin(math.pi * min(1, t * 1.15)), -.02 + .12 * t, gg, kk)
    return L


def heap(L):
    """half balls with scalloped edges that cut into each other (as LLL) -> light on every pixel (-1 = empty), number of the billow on top"""
    S = np.full((H, W), -1, np.float32); D = np.full((H, W), -1e9, np.float32); O = np.full((H, W), -1, np.int32)
    for k, (x, y, near, rx, ry, up, i, turn) in enumerate(L):
        if rx < 2.5 or ry < 2: continue
        x0, x1, y0, y1 = max(0, int(x - rx * 1.2)), min(W, int(x + rx * 1.2) + 2), max(0, int(y - ry * 1.2)), min(H, int(y + ry * 1.2) + 2)
        if x1 <= x0 or y1 <= y0: continue
        u, v = (_gx[y0:y1, x0:x1] - x) / rx, (_gy[y0:y1, x0:x1] - y) / ry; a = np.arctan2(v, u); p = i * 2.39; n = 2 + (i % 3) * .5 + .5 * (i % 2); Rr = .90 + .15 * np.abs(np.sin(n * a + p + turn * np.pi)) ** .8 + .05 * np.sin(2 * a + 1.7 * p); d = np.hypot(u, v) / Rr; z = np.sqrt(np.clip(1 - d * d, 0, 1)); u, v = u / Rr, v / Rr; q = near + z * min(rx, ry)
        m = (d < 1) & (q > D[y0:y1, x0:x1]); s = .07 + up * 1.35 + .64 * np.clip(-.52 * u - .64 * v + .56 * z, -.2, 1); D[y0:y1, x0:x1][m] = q[m]; S[y0:y1, x0:x1][m] = s[m]; O[y0:y1, x0:x1][m] = k
    return S, O


@lru_cache(64)
def outline(T, g, k=0.0): return heap(head(T, g, k))[0] > -1


def flickers(T, p=1.0):
    """the furnace flares up inside: four short glows per loop, each at another place"""
    out = []
    for t0, x, y, q in ((1, -44, 8, .55), (6, 30, 10, .50), (11, -8, 2, .62), (15, 58, 12, .45)):
        a = (T - t0) % NCL
        if a < 4: out.append((FX + x, FY - ZC + y, q * p * (.55, 1, .7, .35)[int(a)], 26))
    return out


def sky(st, T, g=1.0, k=0.0, young=0.0):
    """the cloud: soot-violet billows lit from the upper left; the belly, the seams between the billows and a few flares glow from the fire inside, always inside the outline"""
    S, O = heap(head(T, g, k)); on = S > -1
    if not on.any(): return
    by = FY - ZC + BASE; tau = 2 * math.pi; heat = (.82 + .12 * math.sin(tau * T / NCL)) * clamp(g * 1.6 - .3) * (1 - k) ** 1.4
    gl = heat * np.clip((_gy - (by - 40)) / 36, 0, 1.15) ** 1.2 * (.85 + .25 * np.sin((_gx - FX) / 15 + tau * T / NCL) + .15 * np.sin((_gx - FX) / 7 - 2 * tau * T / NCL))
    seam = on & ((O != np.roll(O, 1, 0)) | (O != np.roll(O, 1, 1)) | (O != np.roll(O, -1, 0)))
    gl = gl + heat * .9 * blur(seam.astype(np.float32), 1.3) * np.clip((_gy - (by - 60)) / 40, .2, 1)
    for x, y, p, r in flickers(T % NCL, clamp(g * 2 - 1) * (1 - clamp(k * 2))) + ([(FX, by - 12, 1.25 * young, 30 + 20 * g)] if young > 0 else []): a_ = np.arctan2(_gy - y, _gx - x); gl = np.maximum(gl, p * np.exp(-((_gx - x) / r) ** 2 - ((_gy - y) / (r * .62)) ** 2) * (1 + .22 * np.sin(3 * a_ + T) + .14 * np.sin(5 * a_ - 2 * T + 1) + .2 * np.sin((_gx - x) / 4.3 + T) * np.sin((_gy - y) / 3.1 - .7 * T)))
    gl = gl * (.62 + .70 * np.clip(S, 0, 1)); n = np.zeros((H, W), np.uint8)
    for l in (.22, .40, .60, .82, 1.06): n += (blur(gl.astype(np.float32), .7) > l).astype(np.uint8)
    b = (np.clip(blur(np.where(on, S, 0), .7), 0, .999) * 5).astype(np.uint8); q = np.where(n > 0, 5 + n, b + 1).astype(np.uint8); q[~on] = 0; q = tidyq(q, 30, 12)
    for i, c in enumerate(FSKY): st.front.put(q == i + 1, c)


def shadow(st, T, k):
    """the cloud's shadow on the ground: three flat steps, a lumpy edge that moves with it, a little to the lower right (light from the upper left)"""
    if k <= .05: return
    u, v = (_gx - FX - 8) / 62, (_gy - FY - 5) / (62 * K); a = np.arctan2(v, u); w = 2 * math.pi * T / NCL; d = np.hypot(u, v) / (1 + .05 * np.sin(3 * a + w) + .04 * np.sin(5 * a - w + 2) + .03 * np.sin(8 * a + 1))
    for r, al in ((1.0, 44), (.82, 74), (.60, 100)): m = d < r * (.3 + .7 * k); st.shadow.a[m] = (14, 9, 30, int(al * (.35 + .65 * k)))


def embers(lay, T, g=1.0, k=0.0, rel=None, stop=None):
    """embers drip from the edges of the belly, fall, drift and cool from gold to violet. None fall from its middle: when the storm stands right in front of her they must not fall over her face"""
    by = FY - ZC + BASE
    for i, age, life, r in cyc(T, NCL, 30, (7, 11), 5, rel, stop):
        s = r.choice([-1, 1]); x0 = s * r.uniform(24, 84) * (.22 + .78 * g) + 16 * k * s; v0, dr, ph = r.uniform(.5, 1.0), r.uniform(-.4, .5), r.uniform(0, 6)
        p = lambda a: (FX + x0 + dr * a + 1.4 * math.sin(a * .8 + ph), by - 2 + v0 * a + .08 * a * a)
        if g < .5 or age < .3: continue
        t = age / life; c = EMB[min(4, int(t * 3.4))]; c2 = EMB[min(4, int(t * 3.4) + 1)]; (x, y), (x2, y2) = p(age), p(max(0, age - .9))
        lay.line([(x2, y2), (x, y)], c2, 2 if i % 3 == 0 and t < .6 else 1); lay.px(x - (1 if i % 2 == 0 and t < .7 else 0), y, c, 2 if i % 2 == 0 and t < .7 else 1)


def cloud(phase, f):
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('cloud_center', FX, FY - ZC); st.mark('cloud_belly', FX, FY - BELLY)
    if phase == 'cloud': T, g, k, rel, stop = f - 8, GROW[f], 0.0, -5, None
    elif phase == 'cloud_loop': T, g, k, rel, stop = f, 1.0, 0.0, None, None
    else: T, g, k, rel, stop = f, 1.0, (f + .6) / (NCE + .6), None, 0
    sky(st, T, g, k, clamp(1 - g * 1.25) if phase == 'cloud' else 0); shadow(st, T, eout(g, 2) * clamp(1.05 - k * 1.1)); embers(st.debris, T, g, k, rel, stop)
    L = .13 * clamp(g * 1.5 - .3) * (1 - k) * (1 + .15 * math.sin(2 * math.pi * T / NCL)); st.pool(FX, FY, 80, WARM, L) if L > .02 else None; return st


# ================================================================================================ THE STRIKES
#        frame of the strikes part, size, distance from the middle (share of the radius), angle from the cast (degrees), seed: four beats, the last one three at once (one flash).
#        All on the far half of the ring: nothing comes down beside her
BEATS = ((2, 1.00, .00, 0, 11), (6, .80, .55, 62, 23), (10, .74, .70, -58, 37), (14, 1.00, .92, 8, 41), (14, .86, .86, 80, 53), (14, .82, .88, -76, 67))
DMG = {2: 22, 6: 45, 10: 67, 14: 90}                                   # the game's ring radius on each beat (hit); a miss scales them by 58 / 90
CLEAR, FAR = 20, 30                                                    # px: the nearest a strike with its flames may come to her body; the nearest one may land to her feet
FIRE = P_('#24104f', '#7c3ae8', '#ff7a1c', '#ffc83a', '#fffbe2')       # a strike: ink violet, violet coat, amber, gold, white heat
HALF = P_('#24104f', '#8a2f9a', '#f2561e', '#ffa62c', '#ffdc78')       # cooling
EMBR = P_('#2a0f3a', '#8e2050', '#d8402a', '#f57a22', '#ffb83a')       # the ground fire: violet ink, crimson, red, orange, amber


def herbox(d, U):
    """where she stands seen from the middle of the storm (screen px): her body as a box"""
    x, y = FX - d.dx * U, FY - d.dy * U; return x - 8, y - 46, x + 8, y + 1


def gap(P, box):
    """the smallest distance between a path and a box"""
    P = np.asarray(P, float); u = np.linspace(0, 1, 8)[None, :, None]; Q = (P[:-1, None] + (P[1:] - P[:-1])[:, None] * u).reshape(-1, 2); x0, y0, x1, y1 = box
    return float(np.hypot(np.maximum(0, np.maximum(x0 - Q[:, 0], Q[:, 0] - x1)), np.maximum(0, np.maximum(y0 - Q[:, 1], Q[:, 1] - y1))).min())


def apart(M1, M2):
    """the least sideways gap between two pillars at the heights they share (negative = they cross)"""
    y0, y1 = max(M1[:, 1].min(), M2[:, 1].min()), min(M1[:, 1].max(), M2[:, 1].max()); ys = np.linspace(y0, y1, 24)
    x1 = np.interp(ys, *M1[np.argsort(M1[:, 1])].T[::-1]); x2 = np.interp(ys, *M2[np.argsort(M2[:, 1])].T[::-1]); d = x1 - x2
    return float(np.abs(d).min()) if (d > 0).all() or (d < 0).all() else -float(np.abs(d).max())


def boltpath(sd, top, ft, f):
    T = fork(sd, top, (ft[0], ft[1] - 1), f, 4, .075, 2, .24, .5, .14, 0, 0); return np.array(T[0][0]), [np.array(P) for P, r in T[1:] if r == 1]


@lru_cache(None)
def layout(dn, miss):
    """-> [(frame, size, foot, top, seed)] for one direction. Feet on the far half of the ground ring, tops on the belly of the cloud, pushed aside until every strike keeps CLEAR px off her body
    (at every distance the storm may land); the three of the last beat are picked together so they never cross or touch"""
    d = Dir(dn); R = RM if miss else RH; g = math.atan2(d.dy / K, d.dx); boxes = [herbox(d, u) for u in ((UM,) if miss else sorted({UPREV[dn], UM, 150}))]; cands = []
    for h, s, q, a, sd in BEATS:
        C = []; lim = 64 if h == 2 else 90                                   # the first one falls while the cloud is still young: its top stays inside it
        for qq, aa in ((q, a), (q, a + 14), (q, a - 14), (q, a + 28), (q, a - 28)) if q > .1 else ((.22, 0), (.22, 35), (.22, -35), (.22, 70), (.22, -70)):   # the first one may land anywhere in its small ring (22 px)
            b = g + math.radians(aa); fx, fy = FX + math.cos(b) * R * qq, FY + math.sin(b) * R * qq * K; base = FX + (fx - FX) * .6
            for lean in range(-110, 111, 8):
                top = (base + lean, FY - BELLY + 3)
                if abs(top[0] - FX) > lim: continue
                M, B = boltpath(sd, top, (fx, fy), 0); c = min(gap(M, bx) for bx in boxes) - 12 * s
                C.append((-10 * max(0, CLEAR - c) - .05 * abs(lean) - .03 * abs(aa - (a if q > .1 else 0)) * (3 if q > .1 else 1), M, (h, s, (round(fx, 1), round(fy, 1)), (round(top[0], 1), round(top[1], 1)), sd)))
        C.sort(key=lambda c: -c[0]); cands.append([c for c in C if c[0] > C[0][0] - 30][:160])
    out = [c[0][2] for c in cands[:3]]; T = cands[3:]                         # the last beat: three at once
    S = [np.array([c[0] for c in T[i]]) for i in range(3)]; ys = np.linspace(FY - BELLY, FY + RH, 90)
    def xs(M): o = np.argsort(M[:, 1]); x = np.interp(ys, M[o, 1], M[o, 0]); x[(ys < M[:, 1].min()) | (ys > M[:, 1].max())] = np.nan; return x
    XS = [np.array([xs(c[1]) for c in T[i]]) for i in range(3)]
    def Pn(i, j):
        D = XS[i][:, None, :] - XS[j][None, :, :]; v = ~np.isnan(D); A = np.where(v, np.abs(D), np.inf); one = np.all((D > 0) | ~v, 2) | np.all((D < 0) | ~v, 2)
        ap = np.where(one, A.min(2), -np.where(v, np.abs(D), 0).max(2)); return -2 * np.maximum(0, 24 - ap)
    tot = S[0][:, None, None] + S[1][None, :, None] + S[2][None, None, :] + Pn(0, 1)[:, :, None] + Pn(0, 2)[:, None, :] + Pn(1, 2)[None, :, :]
    i, j, k = np.unravel_index(int(np.argmax(tot)), tot.shape); out += [T[0][i][2], T[1][j][2], T[2][k][2]]
    return tuple(out)


def box_(pts, m):
    P = np.asarray(pts, float); return max(0, int(P[:, 0].min() - m)), max(0, int(P[:, 1].min() - m - 18)), min(W, int(P[:, 0].max() + m) + 1), min(H, int(P[:, 1].max() + m) + 1)


def stroke(P, w0, w1, bx):
    """heat of a jagged stroke in the box bx: half width w0 at its start .. w1 at its end, minus the distance; the core is hotter"""
    x0, y0, x1, y1 = bx; X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; D = np.full(X.shape, 1e9, np.float32); T = np.zeros(X.shape, np.float32)
    for i in range(len(P) - 1):
        a, e = P[i], P[i + 1] - P[i]; l2 = max(1e-6, e @ e); u = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / l2, 0, 1); dd = np.hypot(X - a[0] - u * e[0], Y - a[1] - u * e[1]); k = dd < D; D[k] = dd[k]; T[k] = ((L[i] + u * (L[i + 1] - L[i])) / max(1e-6, L[-1]))[k]
    w = w0 + (w1 - w0) * T ** 1.2; return w - D + 3 * np.clip(1 - D / np.maximum(w, .5), 0, 1)


def licks(X, Y, t, sd):
    """where flames climb high (0..1): tongues a few px wide that sway and grow; periodic in t (ms) with the blaze loop"""
    w = 2 * math.pi * t / (NB * 60)
    return np.clip(.5 + .34 * np.sin(X * .62 + sd + 2.0 * np.sin(X * .17 + sd * 1.7) + w) + .22 * np.sin(X * 1.31 - 2 * w + sd * 2.3 + .25 * Y) + .12 * np.sin(Y * .45 + 3 * w + X * .2), 0, 1)


def tall(X, t, sd):
    """which tongues climb highest: one or two tall ones per fire, the rest short, wandering slowly (periodic in the blaze loop)"""
    w = 2 * math.pi * t / (NB * 60); return .35 + .65 * (.5 + .5 * np.sin(X * .19 + sd * 1.3 + w + .8 * np.sin(X * .07 + sd)))


def lickup(F, n, L, decay, sx=0.0):
    """flames lick out of a heat field, upwards (sx = how far they lean sideways per px of rise): every pixel takes heat from the pixels below it, less the higher it climbs; n = where the tongues climb high"""
    out = F.copy(); h, w = F.shape; n = n ** 2.2
    for k in range(1, int(L) + 1):
        dx = int(round(k * sx)); sh = np.full_like(F, -9); a, b = max(0, dx), min(w, w + dx)
        if b - a < 2 or k >= h: break
        sh[:-k, a:b] = F[k:, a - dx:b - dx]; out = np.maximum(out, sh - k * decay * (1.6 - 1.35 * n))
    return out


def flameup(F, n, L, top=4.2, env=1.0):
    """open tongues licking up out of a fire pool: every column climbs as high as n (0..1) lets it, up to L px; between the tongues the pool stays flat"""
    out = F.copy(); h = max(.5, L) * (.12 + .88 * np.clip((n - .25) / .45, 0, 1) ** 1.4) * env
    for k in range(1, int(L) + 1):
        if k >= F.shape[0]: break
        sh = np.full_like(F, -9); sh[:-k] = F[k:]; out = np.maximum(out, sh - k * top / h)
    return out


def paint_fire(lay, Hf, bx, pal, lv=(0, 1.0, 2.3, 4.2, 6.0)):
    """heat -> five flat tones, clean edges, no specks or pinholes"""
    x0, y0, x1, y1 = bx; q = np.zeros(Hf.shape, np.uint8)
    for l in lv: q += (Hf > l).astype(np.uint8)
    q = cv2.medianBlur(q, 3); on = (q > 0).astype(np.uint8); n, lab, st_, _ = cv2.connectedComponentsWithStats(on, connectivity=4); sm = np.flatnonzero(st_[:, 4] < 9); q[np.isin(lab, sm[sm > 0])] = 0
    for i, c in enumerate(pal): lay.put(q == i + 1, c, x0, y0)


def strike(st, lay, top, ft, s, a, f, sd, t):
    """one strike a frames after it hits: -1 a thin feeler reaches down; 0 - 1 a pillar of fire stands, white-hot core, flames licking out of its sides, a wide burst of fire where it bites;
    2 - 4 the pillar drains into the ground from the top, the burst settles into a fire pool; then the pool burns on with tongues of different heights (the blaze)"""
    fx, fy = ft; M, B = boltpath(sd, top, ft, f if a < 2 else 2)
    pool = (None, 10, 15, 20, 20, 19, 18, 17, 16)[min(a + 1, 8)]; hot = (0, 1, .8, .45, .2, 0, 0, 0, 0)[min(a + 1, 8)]; Lk = (0, 8, 13, 18, 24, 29, 33, 38, 38)[min(a + 1, 8)]
    if a >= 7: pool, Lk = 16, 38
    pts = [tuple(p) for p in M] + [(fx - 26 * s, fy - 30), (fx + 26 * s, fy + 12 * s)]; bx = box_(pts, 14 * s); x0, y0, x1, y1 = bx; X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]; Hf = np.full(X.shape, -9, np.float32)
    if a == -1: Hf = np.maximum(Hf, stroke(piece(M, 0, .55), 1.6, 2.8, bx) - 1.0)
    elif a <= 3:
        c0 = (0, 0, .30, .66)[a]; w = ((4.6, 8.6), (4.2, 8.0), (3.4, 6.8), (2.8, 5.6))[a]; Hf = np.maximum(Hf, stroke(piece(M, c0, 1), w[0] * s * (.5 if c0 else 1), w[1] * s, bx))
    if 0 <= a <= 1:                                                     # the bite: a bulb of fire bursts up and out where it hits, wider than the pillar
        bb = (13, 15)[a] * s; ub = np.hypot((X - fx) / bb, (Y - fy + .45 * bb) / (bb * .78)); an = np.arctan2(Y - fy, X - fx)
        Hf = np.maximum(Hf, (1 - ub) * (8.5, 6.5)[a] * (1 + .16 * np.sin(5 * an + sd + a)) - .4)
    if pool:
        rr = np.hypot(X - fx, (Y - fy) / K); an = np.arctan2((Y - fy) / K, X - fx); e = pool * s * (1 + .10 * np.sin(3 * an + sd) + .07 * np.sin(7 * an + 2 * sd + 2 * math.pi * t / (NB * 60)))
        Hf = np.maximum(Hf, np.minimum((e - rr) * (.55 + .45 * hot), 3.9 + 3.2 * hot))
    Hf = Hf + 1.1 * (licks(X * 1.7, Y * 1.3, t, sd + 5) - .5)
    if Lk:
        H0 = Hf; Hf = flameup(H0, licks(X * .85, Y * .6, t, sd), Lk * s, env=tall(X, t, sd))
        if 0 <= a <= 3: Hf = np.maximum(Hf, np.maximum(lickup(H0, licks(X * 1.2, Y, t, sd + 3), 12 * s, .52, .8), lickup(H0, licks(X * 1.2, Y, t, sd + 7), 12 * s, .52, -.8)))
    pal = FIRE if a <= 1 else HALF if a == 2 else EMBR; lv = (0, 1.0, 2.3, 4.2, 6.0) if a <= 1 else (0, .9, 2.0, 3.3, 4.6) if a == 2 else (0, .9, 1.9, 2.9, 3.7)
    paint_fire(getattr(st, lay), Hf, bx, pal, lv)


def blaze(st, lay, x, y, s, t, sd, k=0.0):
    """the ground keeps burning where a strike hit: a fire pool with open tongues of different heights licking out of it. t = ms of the loop, k 0..1 = it burns down: the pool shrinks, the tongues get short and tear"""
    pts = [(x - 24 * s, y - 50 * s), (x + 24 * s, y + 12 * s)]; bx = box_(pts, 6); x0, y0, x1, y1 = bx; X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]
    rr = np.hypot(X - x, (Y - y) / K); an = np.arctan2((Y - y) / K, X - x); e = 16 * s * (1 - .55 * k) * (1 + .10 * np.sin(3 * an + sd) + .07 * np.sin(7 * an + 2 * sd + 2 * math.pi * t / (NB * 60)))
    Hf = np.minimum((e - rr) * .55, 3.9 - 1.8 * k) + 1.1 * (licks(X * 1.7, Y * 1.3, t, sd + 5) - .5); n = licks(X * .85, Y * .6, t, sd)
    Hf = flameup(Hf, n, 38 * s * (1 - .6 * k), env=tall(X, t, sd))
    if k > .3: Hf = Hf - 2.2 * (k - .3) * (licks(X * 2.3, Y * 2.1, t + 300, sd + 9) > .55)          # the tongues tear
    paint_fire(getattr(st, lay), Hf, bx, EMBR if k < .5 else HALF[:1] + EMBR[1:4], (0, .9, 1.9, 2.9, 3.7))


def scorch(st, x, y, R, sd, u=1.0, fade=0.0):
    """burnt earth: two flat tones, its edge runs out in crooked fingers"""
    X, Y = _gx - x, (_gy - y) / K; r = np.hypot(X, Y); a = np.arctan2(Y, X) / 6.28318; e = R * u * (.66 + .30 * wavp(sd, a * 7, 1.5, 7, 8) + .20 * wavp(sd + 1, a * 17, 3.5, 17, 8)) - r
    for lv, al, c in ((0, .34, '#241018'), (R * .26, .54, '#1a0b14')):
        al *= 1 - fade
        if al > .05: st.ground.alpha = al; m = cv2.medianBlur((e > lv + fade * R * .3).astype(np.uint8), 5).astype(bool); st.ground.a[m] = 0; st.ground.put(m, hx(c))
    st.ground.alpha = 1.0


def lantern(st, x, p, M):
    """the cloud lit from inside where a strike leaves it: additive, never outside its outline M"""
    if p <= .02: return
    y = FY - BELLY - 8; q = p * np.exp(-((_gx - x) / 30) ** 2 - ((_gy - y) / 19) ** 2) * M
    for lv, c in ((.14, (60, 18, 10)), (.30, (120, 46, 16)), (.50, (190, 96, 34)), (.74, (240, 170, 80))): st.flash.put(cv2.medianBlur((q > lv).astype(np.uint8), 5).astype(bool) & M, c)


def cloudmask(f):
    """the outline of the cloud part in the frame f of strikes (both start at the release)"""
    t = f * 50; return outline(f - 8, GROW[f]) if t < 400 else outline(int((t - 400) // 60) % NCL, 1.0)


def strikes(d, f, miss=False, end=None, lf=None):
    """the four beats. f = frame of strikes; lf = frame of the blaze loop; end = frame of blaze_end (the same ground burns out)"""
    st = Stage(); st.mark('impact_center', FX, FY); st.mark('cloud_belly', FX, FY - BELLY); L = layout(d.name, miss); loop = f is None
    t = lf * 60 if lf is not None else end * 60 if end is not None else (f - NS) * 50          # ms of the flames: 0 = first frame of the blaze loop
    if loop: f = 999
    sc = .72 if miss else 1.0; k = (end + 1) / NE if end is not None else 0.0
    if not loop: lead = clamp(f / 2) * (f < 3); st.pool(FX, FY, 50, WARM, .10 * lead) if lead else None
    items = []
    for n, (h, s, (x, y), top, sd) in enumerate(L):
        a = f - h; s = s * sc; lay = 'back' if y < FY - 4 else 'impact'
        if a < -1: continue
        scorch(st, x, y, 17 * s, 130 + sd, min(1, .45 + .2 * max(0, a)) if not loop else 1, clamp((k - .2) / .8))
        if not loop:
            items.append((y, lambda top=top, x=x, y=y, s=s, a=a, sd=sd, lay=lay: strike(st, lay, top, (x, y), s, a, f, sd, t)))
            if 0 <= a <= 6: fsparks(st.debris, 300 + sd, 7 if s > .9 else 5, x, y - 4, a, (2.0, 4.2), 1.4)
            weak = .62 if h in (6, 10) else 1.0
            if a >= 0: st.pool(x, y, 64 * s * (.86, 1, 1, .94, .86, .78, .70, .62, .56, .52)[min(a, 9)] * weak, WARM, (.46, .48, .40, .32, .26, .21, .18, .16, .14, .13)[min(a, 9)] * weak)
            if -1 <= a <= 2: lantern(st, top[0], (.5, 1.0, .75, .4)[a + 1] * weak, cloudmask(f))
        else:
            if k < .97: items.append((y, lambda x=x, y=y, s=s, sd=sd, lay=lay: blaze(st, lay, x, y, s, t, sd, k)))
            if k < .6: st.pool(x, y, 40 * s, WARM, .13 * (1 - k / .6) * (1 + .12 * math.sin(2 * math.pi * t / (NB * 60) * 2 + sd)))
            if end is None:
                for i, age, life, r in cyc(lf, NB, 3, (4, 6), sd):
                    q = age / life; px_, py_ = x + r.uniform(-8, 8) * s + 2 * math.sin(age), y - 14 * s - age * 3.2
                    st.debris.line([(px_, py_), (px_ - .6, py_ + 2)], EMB[min(3, int(q * 4))], 1)
    depth(items); return st


# ================================================================================================ AT HER HAND
def skyway(d):
    """hand -> a point beside it -> a point above it -> high in the sky, up and along the cast, always swung away from her face"""
    x, y = d.hand; sg = 1 if x >= FX else -1; n = d.near; return [(x, y), (x + sg * (10 if n else 6), y - 6), (x + sg * (22 if n else 14) + d.dx * 18, y - 44), (x + sg * 22 + d.dx * 58, FY - 236)]


def cast(d, f):
    """0-1 embers and violet sparks rush into her palm, a fire ball with a violet coat burns there; 2 the burning bolt leaves the hand up into the sky (cloud and strikes start now); 3 it stands; 4-5 it drains up out of her hand into the sky; then it is gone, no rags"""
    st = Stage(); lay = 'cast_back' if d.away else 'cast'; x, y = d.hand_at(f); st.mark('caster_feet', FX, FY); st.mark('emission', *d.hand); sg = 1 if d.hand[0] >= FX else -1; up = -math.pi / 2; W_ = skyway(d); st.mark('sky', *W_[-1])
    if f < 2: pull(getattr(st, lay), d, f)
    if 2 <= f <= 5:                                                       # the bolt: a jagged stroke of fire, white core, licking flames, drawn as heat like the strikes
        T = fork(71 + DIRS_N[d.name], W_[2], W_[3], min(f, 3), 6, .085, 2, .28, .6, .11, 0, 0); M = np.array(W_[:2] + [p for p in T[0][0]])
        a0, a1 = ((0, .62), (0, 1), (.34, 1), (.70, 1))[f - 2]; P = piece(M, a0, a1); bx = box_(P, 10); x0, y0, x1, y1 = bx; X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]
        w = ((3.0, 2.2), (3.2, 2.0), (2.6, 1.8), (1.9, 1.3))[f - 2]; Hf = stroke(P, w[0], w[1], bx) + .9 * (licks(X * 1.7, Y * 1.3, f * 50, 7) - .5)
        Hf = np.maximum(Hf, np.maximum(lickup(Hf, licks(X * 1.2, Y, f * 50, 3), 6, .7, .7), lickup(Hf, licks(X * 1.2, Y, f * 50, 9), 6, .7, -.7)))
        paint_fire(getattr(st, lay), Hf, bx, FIRE if f <= 3 else HALF)
    R = (-1.2, .1, 2.6, 1.8, 1.0, .2, -.9, -2.2)[f]; gr = (.6, .85, 1.15, 1.0, .9, .8, .6, .4)[f]; rise = (0, 0, 0, 0, 1, 2, 4, 6)[f]
    S = [np.array([[x, y - rise, R], [x + .5, y - rise - .5, R]])] + [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * gr, (.2, .9, 1.2, 1.2, 1.0, .7, .2, -.6)[f], f, p, (0, 0, 0, 0, 0, .1, .25, .42)[f], -5.4, bend=.2) for dx, a, l, p in (((3.5, .62, 15, 0), (0, .20, 19, 2.2), (-2, -.28, 10, 4)) if not d.near else ((3.5, .75, 14, 0), (.5, .42, 15, 2.2)))]
    if f <= 5: burnbolt(st, S, cool(min(1, max(0, f - 3))), HANDG if f != 2 else G, (lay,) * 5, (0, 0, 0, 0, .1, .2, 0, 0)[f], 31, rise * 1.2, 6, 9)
    st.pool(x, y, (14, 18, 26, 34, 28, 22, 16, 12)[f], WARM, (.12, .22, .34, .50, .36, .24, .14, .06)[f]); return st


DIRS_N = {n: i for i, n in enumerate(DIRS)}


# ================================================================================================ ALL PARTS
def draw(anim, d, phase, f):
    if anim == 'area': return area(d, phase, f)
    if phase == 'cast': return cast(d, f)
    if phase.startswith('cloud'): return cloud(phase, f)
    miss = '_miss' in phase
    if phase.startswith('strikes'): return strikes(d, f, miss)
    if phase.endswith('_end'): return strikes(d, None, miss, end=f)
    return strikes(d, None, miss, lf=f % NB)


VIEW = {'forward': ((300, 360), lambda dn: (round(150 - DIRS[dn][0] * 110), {'N': 340, 'NE': 330, 'NW': 330, 'E': 250, 'W': 250, 'SE': 190, 'SW': 190, 'S': 180}[dn]))}


def timeline(anim, d):
    if anim == 'area': return atimeline(d)
    U = UPREV[d.name]; p = (round(d.dx * U, 1), round(d.dy * U, 1)); b = GO + NS * 50; c1 = GO + 400 + NCL * 60; e1 = b + 2 * NB * 60
    C = [{'part': 'cast', 'at': 0}, {'part': 'cloud', 'at': GO, 'pos': p}, {'part': 'cloud_loop', 'at': GO + 400, 'until': c1, 'pos': p}, {'part': 'cloud_end', 'at': c1, 'pos': p},
         {'part': 'strikes', 'at': GO, 'pos': p}, {'part': 'blaze', 'at': b, 'until': e1, 'pos': p}, {'part': 'blaze_end', 'at': e1, 'pos': p}]
    h, s, (x, y), top, sd = layout(d.name, False)[1]; E = [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': pp, 'at': q * 130, 'until': q * 130 + 130} for q in range(30) for pp in (p, (round(p[0] + x - FX, 1), round(p[1] + y - FY, 1)))]
    return {'len': e1 + NE * 60 + 300, 'moments': [50, 100, 150, 250, 300, 500, 700, 850, 1300, 2600], 'hero': [(0, 'cast_forward'), (200, 'cast_hold'), (1100, 'idle')], 'sprites': E, 'clips': C}


def meta(anim, d, phase):
    """what the metadata says beyond what the exporter measures itself"""
    if anim == 'area': return ameta(d, phase)
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'events': [(0, 'anticipation'), (2, 'release', {'starts_part': 'cloud and strikes (or strikes_miss) at the target, at the same moment'}), (3, 'bolt_full')],
                                'note': 'the bolt leaves her hand on frame 2 (100 ms) and flies up out of the picture (anchor sky). On that frame start cloud and strikes at the target: then the strikes hit on the game beats (210 / 400 / 590 / 780 ms after the cast).'}
    if phase.startswith('cloud'):
        m = {'origin': 'impact_center', 'next': {'cloud': 'cloud_loop', 'cloud_loop': 'cloud_end'}.get(phase), 'events': {'cloud': [(7, 'cloud_ready')], 'cloud_loop': [], 'cloud_end': [(NCE - 1, 'air_clear')]}[phase], 'height_above_ground_px': ZC, 'belly_above_ground_px': BELLY, 'depth': {}}
        m['note'] = 'stands upright over the storm, never tilt it. The layer front belongs above the characters. Toward the viewer (S, SE, SW) it covers her head when the storm lands more than about 70 px from her'; return m
    miss = '_miss' in phase; R = RM if miss else RH; base = phase.replace('_miss', ''); foot_ = {'shape': 'circle', 'center': 'impact_center', 'radius_px': R, 'painted_as_ellipse_px': [R, round(R * K)]}
    bolts = [{'frame': h, 'foot_offset': [round(x - FX), round(y - FY)], 'top_offset': [round(tx - FX), round(ty - FY)]} for h, s, (x, y), (tx, ty), sd in layout(d.name, miss)]
    m = {'origin': 'impact_center', 'ground_footprint': foot_, 'depth': {k: 'y_sorted' for k in ('back', 'impact', 'front', 'debris')}}
    if base == 'strikes':
        ev = [e for h, r in DMG.items() for e in ((h, 'impact', {'ring_radius_px': round(r * R / RH)}), (h, 'damage_pulse', {'ring_radius_px': round(r * R / RH)}))]; ev.insert(0, (2, 'first_contact'))
        m.update(next=phase.replace('strikes', 'blaze'), events=ev, bolts=bolts, collision={'shape': 'circle', 'center': 'impact_center', 'radius_px': R, 'grows_px': [round(r * R / RH) for r in DMG.values()], 'active_frames': list(DMG)},
                 note=('nobody in reach: the game puts the storm 68 px ahead, radius 58. ' if miss else '') + 'start it together with cloud, on the release of the cast. All strikes land on the half of the ring away from her and lean so that no strike comes within 20 px of her body, checked for a storm 68 to 150 px ahead (hit) or 68 px (miss). If the enemy stands closer than 68 px, place the storm at 68 px ahead in the cast direction anyway (or skip the near strikes): drawn closer, strikes would pass over her. The bolts start at the belly of the cloud (the flash layer lights the cloud from inside and only fits the cloud part started at the same moment)')
    elif base == 'blaze': m.update(next=phase + '_end', events=[], note='the burnt earth and the fires where the bolts hit: a fire pool with open licking tongues at each strike, loops seamlessly (12 x 60 ms)')
    else: m.update(next=None, events=[(NE - 1, 'ground_clear')])
    return m


# ================================================================================================ AREA: THE STORM OVER HER OWN HEAD
# The game (element_caster.gd cast_area, mayhem_wave.gd): a ring centred on her, radius 104 px, that hurts four times at 210 / 400 / 590 / 780 ms after the cast (FLL repeats: every pulse covers the whole ring);
# at the last pulse it sets four patches of ground on fire. Her pose cast_area: the arm goes up (0-3), comes down on frame 4 (222 ms), holds (5-6), rests (7).
# Story: on the way up a burning bolt leaves her raised hand into the sky and the cloud boils out right above her (high above her head); when the arm comes down it commands the strikes:
# the first one lands where she points, two more left and right of her, the last three at once all round. Where they hit the ground burns on.
RA = 104
THRUST = [50, 50, 50, 72]                                              # the pose clock (as in LLL area): frame 4 begins at 222 ms
NSA = 27
RAISE1 = {'N': (-7, -45), 'NE': (20, -30), 'E': (15, -18), 'SE': (18, -35), 'S': (10, -30), 'SW': (-17, -35), 'W': (-14, -41), 'NW': (-19, -38)}      # the hand on its way up (frame 1)
RAISE = {'N': (-8, -45), 'NE': (15, -38), 'E': (14, -38), 'SE': (14, -42), 'S': (8, -29), 'SW': (-13, -42), 'W': (-9, -44), 'NW': (-13, -41)}      # her raised hand in frames 2 - 3 of cast_area (measured on the sprites)
APH = {'cast': (9, THRUST + [50] * 5, False), 'cloud': (8, 50, False, 'any'), 'cloud_loop': (NCL, 60, True, 'any'), 'cloud_end': (NCE, 50, False, 'any'),
       'strikes': (NSA, THRUST + [50] * (NSA - 4), False), 'blaze': (NB, 60, True), 'blaze_end': (NE, 60, False), 'ring': (16, 50, False), 'ring_loop': (NB, 60, True), 'ring_end': (NE, 60, False)}
ANIMS['area'] = {'dirs': tuple(DIRS), 'phases': APH, 'kind': 'sky_strike_ring', 'body': 'cast_hold'}
AGO = 100                                                             # ms: the bolt from the raised hand reaches the sky, the cloud starts
#        frame of strikes, size, distance from her feet (ground px), angle from where she faces (degrees), seed. Frames 4 / 8 / 11 / 15 begin at 222 / 422 / 572 / 772 ms = the game's pulses
ACLEAR = 30                                                           # px: a strike column with its flames stays this far off her silhouette (her hand included)
ABEATS = ((4, 1.00, 70, 0, 11), (8, .82, 82, 100, 23), (11, .80, 84, -104, 37), (15, 1.00, 92, 180, 41), (15, .86, 90, 52, 53), (15, .84, 90, -132, 67))
APULSE = (4, 8, 11, 15)


def ams(f): return sum((THRUST + [50] * 99)[:f])


def ablazebox(x, y, s): return x - 24 * s, y - 46 * s, x + 24 * s, y + 10 * s


def boxgap(a, b): return math.hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))


@lru_cache(None)
def alayout(dn):
    """-> [(frame, size, foot, top, seed)]: feet round her, tops on the belly of the cloud above her, pushed aside until no strike, no burst and no fire pool comes near her body; the three of the last beat never cross"""
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); b0 = herbox(d, 0); box = (min(b0[0], d.hand[0] - 4), b0[1], max(b0[2], d.hand[0] + 4), b0[3]); cands = []
    for h, s, r, a, sd in ABEATS:
        C = []; lim = 60 if h == 4 else 92
        for aa in (a, a + 14, a - 14, a + 28, a - 28, a + 42, a - 42, a + 56, a - 56):
            for rr in (r, r + 10, r + 20, r + 30):
                b = g + math.radians(aa); fx, fy = FX + math.cos(b) * rr, FY + math.sin(b) * rr * K; base = FX + (fx - FX) * .6
                if rr * K < 40 and abs(math.sin(b)) > .97: continue
                pen = -6 * max(0, 8 - boxgap(ablazebox(fx, fy, s), box))
                for lean in range(-110, 111, 8):
                    top = (base + lean, FY - BELLY + 3)
                    if abs(top[0] - FX) > lim: continue
                    M, B = boltpath(sd, top, (fx, fy), 0); c = gap(M, box) - 12 * s
                    C.append((pen - 10 * max(0, ACLEAR - c) - .05 * abs(lean) - .04 * abs(aa - a) - .08 * (rr - r), M, (h, s, (round(fx, 1), round(fy, 1)), (round(top[0], 1), round(top[1], 1)), sd)))
        C.sort(key=lambda c: -c[0]); cands.append([c for c in C if c[0] > C[0][0] - 30][:160])
    out = [c[0][2] for c in cands[:3]]; T = cands[3:]
    S = [np.array([c[0] for c in T[i]]) for i in range(3)]; ys = np.linspace(FY - BELLY, FY + RA, 90)
    def xs(M): o = np.argsort(M[:, 1]); x = np.interp(ys, M[o, 1], M[o, 0]); x[(ys < M[:, 1].min()) | (ys > M[:, 1].max())] = np.nan; return x
    XS = [np.array([xs(c[1]) for c in T[i]]) for i in range(3)]
    def Pn(i, j):
        D = XS[i][:, None, :] - XS[j][None, :, :]; v = ~np.isnan(D); A = np.where(v, np.abs(D), np.inf); one = np.all((D > 0) | ~v, 2) | np.all((D < 0) | ~v, 2)
        ap = np.where(one, A.min(2), -np.where(v, np.abs(D), 0).max(2)); return -2 * np.maximum(0, 24 - ap)
    tot = S[0][:, None, None] + S[1][None, :, None] + S[2][None, None, :] + Pn(0, 1)[:, :, None] + Pn(0, 2)[:, None, :] + Pn(1, 2)[None, :, :]
    i, j, k = np.unravel_index(int(np.argmax(tot)), tot.shape); out += [T[0][i][2], T[1][j][2], T[2][k][2]]
    return tuple(out)


def acloudmask(f):
    """the outline of the cloud part at frame f of the area strikes (the cloud starts AGO ms after them)"""
    t = ams(f) - AGO
    if t < 0: return np.zeros((H, W), bool)
    return outline(int(t // 50) - 8, GROW[min(7, int(t // 50))]) if t < 400 else outline(int((t - 400) // 60) % NCL, 1.0)


def astrikes(d, f, end=None, lf=None):
    """the four beats round her. f = frame of strikes; lf = frame of the blaze loop; end = frame of blaze_end"""
    st = Stage(); st.mark('caster_feet', FX, FY); st.mark('cloud_belly', FX, FY - BELLY); L = alayout(d.name); loop = f is None
    t = lf * 60 if lf is not None else end * 60 if end is not None else (f - NSA) * 50
    if loop: f = 999
    k = (end + 1) / NE if end is not None else 0.0; items = []
    for n, (h, s, (x, y), top, sd) in enumerate(L):
        a = f - h; lay = 'back' if y < FY - 4 else 'impact'
        if a < -1: continue
        scorch(st, x, y, 17 * s, 130 + sd, min(1, .45 + .2 * max(0, a)) if not loop else 1, clamp((k - .2) / .8))
        if not loop:
            items.append((y, lambda top=top, x=x, y=y, s=s, a=a, sd=sd, lay=lay: strike(st, lay, top, (x, y), s, a, f, sd, t)))
            if 0 <= a <= 6: fsparks(st.debris, 300 + sd, 7 if s > .9 else 5, x, y - 4, a, (2.0, 4.2), 1.4)
            weak = .62 if h in (8, 11) else 1.0
            if a >= 0: st.pool(x, y, 64 * s * (.86, 1, 1, .94, .86, .78, .70, .62, .56, .52)[min(a, 9)] * weak, WARM, (.46, .48, .40, .32, .26, .21, .18, .16, .14, .13)[min(a, 9)] * weak)
            if -1 <= a <= 2: lantern(st, top[0], (.5, 1.0, .75, .4)[a + 1] * weak, acloudmask(f))
        else:
            if k < .97: items.append((y, lambda x=x, y=y, s=s, sd=sd, lay=lay: blaze(st, lay, x, y, s, t, sd, k)))
            if k < .6: st.pool(x, y, 40 * s, WARM, .13 * (1 - k / .6) * (1 + .12 * math.sin(2 * math.pi * t / (NB * 60) * 2 + sd)))
            if end is None:
                for i, age, life, r in cyc(lf, NB, 3, (4, 6), sd):
                    q = age / life; px_, py_ = x + r.uniform(-8, 8) * s + 2 * math.sin(age), y - 14 * s - age * 3.2
                    st.debris.line([(px_, py_), (px_ - .6, py_ + 2)], EMB[min(3, int(q * 4))], 1)
    depth(items); return st


def acloud(phase, f):
    """the cloud of the forward version, standing over her: its shadow keeps off her feet"""
    st = cloud(phase, f); st.mark('caster_feet', FX, FY); st.shadow.a[:] = 0; return st                # no shadow: it would lie on her


def raised(d): return FX + RAISE[d.name][0], FY + RAISE[d.name][1]


def askyway(d):
    """raised hand -> beside it -> up and out -> the young cloud right above her, always swung away from her face"""
    x, y = raised(d); sg = 1 if x >= FX else -1; o = 9 if d.near else 6; return [(x, y), (x + sg * o, y - 7), (x + sg * (o + 12), y - 38), (FX + sg * 22, FY - BELLY - 16)]


class _At:
    def __init__(s, p): s.hand = p
    def hand_at(s, i): return s.hand


def handfire(st, lay, x, y, i, sg, near):
    """the fire ball with its tongues in her palm, i = stage as in the forward cast (0 small ... 2 blazing ... 7 gone)"""
    up = -math.pi / 2; R = (-1.2, .1, 2.6, 1.8, 1.0, .2, -.9, -2.2)[i]; gr = (.6, .85, 1.15, 1.0, .9, .8, .6, .4)[i]; rise = (0, 0, 0, 0, 1, 2, 4, 6)[i]
    S = [np.array([[x, y - rise, R], [x + .5, y - rise - .5, R]])] + [tongue(x + dx * sg, y - rise + 1, up + a * sg, l * gr, (.2, .9, 1.2, 1.2, 1.0, .7, .2, -.6)[i], i, p, (0, 0, 0, 0, 0, .1, .25, .42)[i], -5.4, bend=.2) for dx, a, l, p in (((3.5, .62, 15, 0), (0, .20, 19, 2.2), (-2, -.28, 10, 4)) if not near else ((3.5, .75, 14, 0), (.5, .42, 15, 2.2)))]
    if i <= 5: burnbolt(st, S, cool(min(1, max(0, i - 3))), HANDG if i != 2 else G, (lay,) * 5, (0, 0, 0, 0, .1, .2, 0, 0)[i], 31, rise * 1.2, 6, 9)


def acast(d, f):
    """0-1 embers rush into the hand she raises; 2 the burning bolt leaves it up into the sky (the cloud starts), 3 it stands; 4 her arm comes down: the fire in her palm blazes up (the first strike lands where she points); 5-8 it burns down"""
    st = Stage(); lay = 'cast_back' if d.away else 'cast'; st.mark('caster_feet', FX, FY); sg = 1 if d.hand[0] >= FX else -1; W_ = askyway(d); st.mark('sky', *W_[-1])
    rx, ry = raised(d); st.mark('emission', *(d.hand if f >= 4 else (rx, ry)))
    r1 = (FX + RAISE1[d.name][0], FY + RAISE1[d.name][1])
    if f < 3: pull(getattr(st, lay), _At(r1 if f < 2 else (rx, ry)), f + .6)
    if 2 <= f <= 5:
        T = fork(171 + DIRS_N[d.name], W_[2], W_[3], min(f, 3), 4, .085, 2, .28, .6, .11, 0, 0); M = np.array(W_[:2] + [p for p in T[0][0]])
        a0, a1 = ((0, .62), (0, 1), (.40, 1), (.74, 1))[f - 2]; P = piece(M, a0, a1); bx = box_(P, 10); x0, y0, x1, y1 = bx; X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]
        w = ((3.0, 2.2), (3.2, 2.0), (2.6, 1.8), (1.9, 1.3))[f - 2]; Hf = stroke(P, w[0], w[1], bx) + .9 * (licks(X * 1.7, Y * 1.3, f * 50, 7) - .5)
        Hf = np.maximum(Hf, np.maximum(lickup(Hf, licks(X * 1.2, Y, f * 50, 3), 6, .7, .7), lickup(Hf, licks(X * 1.2, Y, f * 50, 9), 6, .7, -.7)))
        paint_fire(getattr(st, lay), Hf, bx, FIRE if f <= 3 else HALF)
    if f == 1: handfire(st, lay, *r1, 0, 1 if r1[0] >= FX else -1, d.near); st.pool(*r1, 14, WARM, .14)
    elif 2 <= f <= 3: handfire(st, lay, rx, ry, (1, 2)[f - 2], 1 if rx >= FX else -1, d.near); st.pool(rx, ry, (24, 30)[f - 2], WARM, (.30, .40)[f - 2])
    else:
        i = (2, 3, 4, 5, 7)[f - 4]; x, y = d.hand; handfire(st, lay, x, y, i, sg, d.near); st.pool(x, y, (40, 30, 22, 16, 10)[f - 4], WARM, (.62, .40, .24, .12, .05)[f - 4])
    return st


RR = 100                                                              # the ring of fire on the ground (ground px), just inside the game's 104: it runs through the feet of the strikes
NRS = 16                                                              # frames of ring (50 ms, from 222 ms): it runs round, then flares up at every strike as it lands
RUN = (.10, .34, .60, .84) + (1.0,) * (NRS - 4)                         # how far round the fire has run (share of half the ring)


@lru_cache(None)
def ringway(dn):
    """the line of the ring round her: through the feet of all six strikes, smooth between them. -> (angles, radii) of the feet, sorted"""
    A = sorted((math.atan2((y - FY) / K, x - FX), math.hypot(x - FX, (y - FY) / K), h) for h, s, (x, y), top, sd in alayout(dn)); return A


def ringr(A, a):
    """radius of the ring at ground angle a (periodic interpolation through the feet)"""
    xa = np.array([q[0] for q in A]); xr = np.array([q[1] for q in A]); xa = np.r_[xa[-1] - 2 * math.pi, xa, xa[0] + 2 * math.pi]; xr = np.r_[xr[-1], xr, xr[0]]
    return np.interp(a, xa, xr)


def aring(st, dn, t, k=0.0, f=None):
    """the ring of fire: burning clusters of open tongues of very different heights, tall and thick where a strike has landed, thin, broken and low elsewhere; between them scorched earth and embers.
    f = frame of ring (it runs round from the first strike and flares up at each strike as it lands); k 0..1 = it burns down and tears"""
    A = ringway(dn); L = alayout(dn); sd = 3 + DIRS_N[dn]
    x0, y0, x1, y1 = FX - 132, int(FY - 128 * K - 44), FX + 133, int(FY + 128 * K + 14); X, Y = _gx[y0:y1, x0:x1], _gy[y0:y1, x0:x1]
    u, v = X - FX, (Y - FY) / K; a = np.arctan2(v, u); w = 2 * math.pi * t / (NB * 60); R = ringr(A, a); dr = np.hypot(u, v) - R
    S = .42 + .18 * np.sin(5 * a + 1.3 + sd) + .17 * np.sin(9 * a + .4 + 2 * sd) + .10 * np.sin(17 * a + sd)          # where the ring burns on its own: uneven, broken
    for h, s_, (x, y), top, sd_ in L:
        ga = math.atan2((y - FY) / K, x - FX); da = np.abs((a - ga + math.pi) % (2 * math.pi) - math.pi); land = 1.0 if f is None else clamp((f - (h - 4) + 1) / 3)
        S = np.maximum(S, (.95 * s_ + .1) * land * np.exp(-(da / .30) ** 2))
    if f is not None:
        h, s_, (x, y), top, sd_ = L[0]; a0 = math.atan2((y - FY) / K, x - FX); dl = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi) / math.pi; run = RUN[f]
        S = np.where(dl <= run, S + .35 * np.clip(1 - (run - dl) / .18, 0, 1), -1)
    S = S * (1 - k) - .25 * k; on = S > .42
    wid = (2.4 + 4.0 * np.clip(S - .42, 0, 1)) * (1 + .25 * np.sin(11 * a + 2 + w))
    Hf = np.where(on, np.minimum((wid - np.abs(dr)) * 1.1, 3.0 + 2.4 * np.clip((S - .42) / .5, 0, 1)), -9) + 1.0 * (licks(X * 1.7, Y * 1.3, t, sd + 5) - .5)
    if k > .3: Hf = Hf - 2.4 * (k - .3) * (licks(X * 2.3, Y * 2.1, t + 300, sd + 9) > .5)
    env = (.30 + np.clip((S - .42) / .45, 0, 1.25)) * (.22 + .78 * tall(X, t, sd) ** 2)
    Hf = flameup(Hf, licks(X * .85, Y * .6, t, sd), 34 * (1 - .5 * k), env=np.maximum(env, .08))
    hot = cv2.dilate((Hf > .9).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); Hf = np.where(hot, Hf, -9); far = (Y < FY)
    for lay, m in ((st.back, far), (st.front, ~far)): paint_fire(lay, np.where(m, Hf, -9), (x0, y0, x1, y1), EMBR, (0, .9, 1.9, 2.9, 3.7))
    ran = (S > -.5) if f is None else (S > -.5)
    burnt_ = (np.abs(dr + 1.5 * np.sin(9 * a + sd)) < 1.2 + 2.8 * np.clip(np.sin(4 * a + sd) + .7 * np.sin(11 * a + 2 * sd) - .2, 0, 1.4)) & ran & (Hf < 0) & (np.sin(6 * a + sd) + .7 * np.sin(15 * a + 2 * sd) > .1)          # scorched earth in the gaps
    st.ground.alpha = .42 * (1 - .7 * k); st.ground.put(cv2.medianBlur(burnt_.astype(np.uint8), 3).astype(bool), hx('#2a1220'), x0, y0); st.ground.alpha = 1.0
    if k < .9:                                                          # embers that glow and wink in the gaps
        r = np.random.default_rng(sd * 7)
        for i in range(26):
            b = r.uniform(-math.pi, math.pi); ph = r.uniform(0, 1); g = (math.sin(2 * math.pi * (t / (NB * 60) * (1 + i % 3) + ph)) + 1) / 2
            if f is not None and abs((b - math.atan2((L[0][2][1] - FY) / K, L[0][2][0] - FX) + math.pi) % (2 * math.pi) - math.pi) / math.pi > RUN[f]: continue
            rr = float(ringr(A, b)) + r.uniform(-3, 3); ex, ey = FX + math.cos(b) * rr, FY + math.sin(b) * rr * K
            if g > .35: st.residue.px(ex, ey, EMB[0] if g > .8 else EMB[1] if g > .6 else EMB[2], 1)
    for h, s_, (x, y), top, sd_ in L:
        land = 1.0 if f is None else clamp((f - (h - 4) + 1) / 3)
        if land > 0 and k < .8: st.pool(x, y, 30 * s_, WARM, .08 * land * (1 - k / .8))


def aringpart(d, phase, f):
    st = Stage(); st.mark('caster_feet', FX, FY)
    if phase == 'ring': aring(st, d.name, (f - NRS) * 50, 0.0, f)
    elif phase == 'ring_loop': aring(st, d.name, (f % NB) * 60)
    else: aring(st, d.name, f * 60, (f + 1) / NE)
    return st


def area(d, phase, f):
    if phase.startswith('ring'): return aringpart(d, phase, f)
    if phase == 'cast': return acast(d, f)
    if phase.startswith('cloud'): return acloud(phase, f)
    if phase == 'strikes': return astrikes(d, f)
    if phase == 'blaze_end': return astrikes(d, None, end=f)
    return astrikes(d, None, lf=f % NB)


SLIMES = ((0, 74), (128, 88), (-150, 86))                              # preview only: enemies round her (angle from the cast, ground px)


def atimeline(d):
    b = ams(NSA); c1 = AGO + 400 + NCL * 60; e1 = b + 2 * NB * 60; g = math.atan2(d.dy / K, d.dx)
    C = [{'part': 'cast', 'at': 0}, {'part': 'cloud', 'at': AGO, 'any': True}, {'part': 'cloud_loop', 'at': AGO + 400, 'until': c1, 'any': True}, {'part': 'cloud_end', 'at': c1, 'any': True},
         {'part': 'strikes', 'at': 0}, {'part': 'blaze', 'at': b, 'until': e1}, {'part': 'blaze_end', 'at': e1}, {'part': 'ring', 'at': 222}, {'part': 'ring_loop', 'at': 222 + NRS * 50, 'until': e1}, {'part': 'ring_end', 'at': e1}]
    E = [{'png': f'enemies/slime/frame_{q % 6:03d}.png', 'pos': (round(x - FX + 6, 1), round(y - FY - 2, 1)), 'at': q * 130, 'until': q * 130 + 130} for q in range(40) for h, s, (x, y), top, sd in alayout(d.name)[:3]]
    return {'len': e1 + NE * 60 + 300, 'moments': [100, 150, 222, 272, 422, 572, 772, 1000, 1700, 2900], 'hero': [(0, 'cast_area'), (389, 'cast_hold'), (1100, 'idle')], 'sprites': E, 'clips': C}


def ameta(d, phase):
    oval = {'shape': 'ellipse', 'origin': 'caster_feet', 'radius_x_px': RA, 'radius_y_px': round(RA * K)}
    if phase == 'cast': return {'origin': 'caster_feet', 'next': None, 'kiana_animation': 'cast_area', 'events': [(0, 'anticipation'), (2, 'release', {'starts_part': 'cloud (over her feet)'}), (4, 'thrust', {'note': 'her arm comes down: the first strike lands'})],
                                'note': 'cast, strikes and her pose cast_area share one clock (frame 4 = 222 ms). Start strikes with cast; start cloud on frame 2 (100 ms) with its impact_center on her feet.'}
    if phase.startswith('cloud'):
        m = {'origin': 'caster_feet', 'next': {'cloud': 'cloud_loop', 'cloud_loop': 'cloud_end'}.get(phase), 'events': {'cloud': [(7, 'cloud_ready')], 'cloud_loop': [], 'cloud_end': [(NCE - 1, 'air_clear')]}[phase], 'height_above_ground_px': ZC, 'belly_above_ground_px': BELLY, 'depth': {}}
        m['note'] = 'the cloud of the forward version, standing over her own feet (its belly 118 px up, far above her head). The layer front belongs above the characters. Its shadow leaves a clear patch round her feet'; return m
    bolts = [{'frame': h, 'foot_offset': [round(x - FX), round(y - FY)], 'top_offset': [round(tx - FX), round(ty - FY)]} for h, s, (x, y), (tx, ty), sd in alayout(d.name)]
    m = {'origin': 'caster_feet', 'ground_footprint': oval, 'depth': {k: 'y_sorted' for k in ('back', 'impact', 'debris')}}
    if phase == 'strikes':
        ev = [e for h in APULSE for e in ((h, 'impact'), (h, 'damage_pulse', {'ring_radius_px': RA}))]; ev.insert(0, (4, 'first_contact'))
        m.update(next='blaze', events=ev, bolts=bolts, kiana_animation='cast_area', collision={'shape': 'circle', 'center': 'caster_feet', 'radius_px': RA, 'active_frames': list(APULSE)},
                 note='start it together with cast (same clock: frame 4 = 222 ms, then 50 ms). The pulses fall on frames 4 / 8 / 11 / 15 = 222 / 422 / 572 / 772 ms (game: 210 / 400 / 590 / 780). The first strike lands where she points; none comes within 20 px of her body. The flash layer lights the cloud from inside and fits only the cloud part started at 100 ms')
    elif phase == 'blaze': m.update(next='blaze_end', events=[], note='the fires where the strikes hit: a fire pool with open licking tongues at each, loops seamlessly (12 x 60 ms)')
    else: m.update(next=None, events=[(NE - 1, 'ground_clear')])
    return m
VIEW['area'] = ((404, 344), lambda dn: (202, 224))
