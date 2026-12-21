"""E - Earth on the sword (tier 1), and the kit of every earth sword (EE, EEE, EW, EEW, EWW subclass Sword and change looks, sizes and the finisher).
Sand runs up into the steel and slate locks onto it: the blade wears a thick coat of stone with a lit cream edge and amber seams that pulse. Every swing tears a heavy crescent of earth through the air:
cream at the leading edge where the blade is, sand in its body, dark slate where it trails; chips ride on it, fly off and crumble. The heavy third blow cracks the ground where it lands (its own part).
The spin closes the earth into a ring. At the end the coat cracks and falls off.
Only the earth is painted: no sword, no Kiana. Where the steel is in every frame of her sprites comes from FFF_sword (BLADE) and is handed on as the anchors sword_grip and sword_tip."""
from dirs import *
from flame import splat, wav
from E import SLATE1, facets, plates, pit, crumbs, scatter, bit
from EEE import Billow, Jets, Rift, PEBS, turn, GRITC, EARTHY, INKY, AMB
from FFF_sword import CLIP, FACE, T1, T2, T3, TS, TI, SPRITE, HIT, BOOM, ARC1, ARC2, ARC3, LIFT, SPINS, IMPACT, NOTE, steel, hidden, hero_at, mark, chest, runs, VIEW

SAND = GRITC                                                                # shade -> sunlit
CREAM = hx('#fff6dc')
P_ = lambda *c: [hx(x) for x in c]


def _up(ux, uy):
    nx, ny = -uy, ux
    return (nx, ny) if nx * -.6 + ny * -.8 >= 0 else (-nx, -ny)            # the side of the blade that faces the light


@lru_cache(None)
def silhouette(anim, dn, i):
    """her sprite in this frame on the canvas, grown by 1 px"""
    from PIL import Image as _I
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kiana', anim, dn, 'frame_%03d.png' % i); M_ = np.zeros((H, W), bool)
    if os.path.exists(p): a = np.array(_I.open(p).convert('RGBA'))[..., 3] > 0; M_[FY - 56:FY + 12, FX - 34:FX + 34] = cv2.dilate(a.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    return M_


def behind(st, tmp, sil):
    """what would lie over her body goes behind her, the rest in front"""
    on = tmp.on()
    for lay, m in ((st.cast_back, on & sil), (st.cast, on & ~sil)):
        if m.any(): lay.a[m] = tmp.a[m]


def faceless(lay, body, k=1.25):
    """takes everything away from her face"""
    if body not in FACE: return
    x, y, rx, ry = FACE[body]; lay.cut(np.hypot((_gx - FX - x + 34) / rx, (_gy - FY - y + 56) / ry) < k)


class Sword:
    ID, NAME, TIER = 'E', 'Earth', 1
    NA, NB = 12, 12
    COAT = SLATE1                                                          # the stone on the steel: 6 tones dark -> light
    EDGE = hx('#f1e2b8')                                                   # its lit upper edge
    SEAM = AMB                                                             # gold seams that pulse
    CW = 2.9                                                               # half width of the coat at rest
    UPT = 4                                                                # tone of its upper plane (the lower one is 2 darker)
    OUTL = INKY
    BAND = P_('#3a334b', '#615b6c', '#946a50', '#be9262', '#e0bd84', '#f6e2b0', '#fff6dc')      # the crescent: dark slate where it trails -> cream at the leading edge
    BLV = (.05, .17, .30, .45, .60, .76, .90)
    RIM = hx('#3a2636')
    UNDER = P_('#442c38', '#654640')                                      # the underside of the slab of earth, seen below it
    DROP = 2                                                               # how thick the slab is: px of underside below it (the heavy blow one more)
    TEETH = .42
    RIDE = SLATE1[:1] + SLATE1[:5]                                         # chips on the crescent
    GRAIN = (SAND[1], SAND[2], SAND[3], SAND[4])
    STREAM = (hx('#5a3c44'), SAND[2], SAND[3], SAND[4])                   # infuse: shadow line, body, light, head
    LIGHT = (35, 13.0, 2, (2.0, 2.8), 5)                                   # radius, width, chips, their sizes, seed of slash_1 (slash_2 the same, seed + 12)
    HEAVY = (44, 18.0, 4, (2.2, 3.3), 29)
    SPIN = (38, 15.0, 4, (2.0, 3.0))

    # -------------------------------------------------------------------------------------------- the coat
    def coat(s, lay, g, t, w, lo=0.0, hi=1.0, seed=1, glint=None, body=None, crack=0.0, T=0.0, seams=(.42, .72), over=2.5, cols=None, pulse=None):
        """the steel in a coat of stone: a lit upper plane with a cream edge, a dark lower plane, a chipped edge, an ink outline, amber seams that pulse. lo..hi = the coated piece of the steel"""
        cols = cols or s.COAT; bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by); tmp = Lay()
        if hi <= lo or w < .6: return
        if Lb < 5:                                                          # the steel points at the viewer: only a lump of stone shows over the fist
            if hi > .5: PEBS[seed % 8].draw(tmp, t[0], t[1] - 1, w * 1.7, turn(1, .3, seed * .7), cols=cols, outline=s.OUTL)
        else:
            ux, uy = bx / Lb, by / Lb; nx, ny = _up(ux, uy); J = np.random.default_rng(seed).uniform(-1, 1, 32); s0 = max(lo, 3.0 / Lb); L0, L1 = Lb * s0, Lb * hi + (over if hi > .97 else 1.0)
            if L1 - L0 < 2.5: return
            at = lambda D, o: (g[0] + ux * D + nx * o, g[1] + uy * D + ny * o); n = max(3, int((L1 - L0) / 4.0)); D = np.linspace(L0, L1, n + 1); q = (D - L0) / (L1 - L0)
            pr = np.minimum(1, .70 + 1.4 * q) * np.clip((1.03 - q) / .30, .10, 1) ** .7
            up = [at(D[i], w * pr[i] * (1 + .22 * J[i])) for i in range(n + 1)]; dn = [at(D[i], -w * .9 * pr[i] * (1 + .22 * J[i + 16])) for i in range(n + 1)]; r0, r1 = at(L0, w * .12), at(L1, 0)
            facets(tmp, [(up + [r1, r0], cols, s.UPT), ([r0, r1] + dn[::-1], cols, s.UPT - 2)], outline=s.OUTL); body_ = tmp.on() & ~(tmp.a[..., :3] == np.uint8(s.OUTL)).all(-1)
            side = ((_gx - g[0]) * nx + (_gy - g[1]) * ny) > .3; sx, sy = int(round(nx * 1.4)), int(round(ny * 1.4))
            tmp.put(body_ & side & ~np.roll(body_, (-sy, -sx), (0, 1)), s.EDGE)                  # the lit edge: the last row of the upper plane toward the light
            S = Lay()
            for k_, sv in enumerate(seams):
                if L0 + 2 < Lb * sv < L1 - 3:
                    S.line([at(Lb * sv + 1, w * 1.4), at(Lb * sv - .5, -w * 1.4)], (1, 1, 1), 1); m = S.on() & body_; S.a[:] = 0; p = .5 + .5 * math.sin(2 * math.pi * T / 8 + k_ * 2.4); lv = (2 if p < .35 else 3 if p < .8 else 4) if pulse is None else (2, 3, 4, 4, 3, 2)[(pulse + k_) % 6]      # pulse: a loop frame -> one small step every frame
                    tmp.put(m, s.SEAM[lv]); tmp.put(np.roll(m, 1, 0) & body_ & ~m, s.SEAM[lv - 1])
            if crack > 0:                                                   # the coat breaks: dark cracks run over it
                r = np.random.default_rng(seed + 5)
                for k_ in range(3):
                    c = L0 + (L1 - L0) * (.2 + .3 * k_ + r.uniform(-.05, .05)); pts = [at(c, w * 1.3)]
                    for j in range(1, 4): pts.append(at(c + r.uniform(-2.5, 2.5) * j / 2, w * 1.3 - 2.6 * w * j / 3 * min(1, crack * 1.3)))
                    S.line(pts, (1, 1, 1), 1)
                m = S.on() & body_; tmp.put(m, cols[0]); tmp.put(np.roll(m, 1, 1) & body_ & ~m, cols[5])
            if glint is not None and 0 <= glint <= 1: G_ = L0 + glint * (L1 - L0 - 4); S = Lay(); S.line([at(G_, w * .45), at(G_ + 3.5, w * .45)], (1, 1, 1), 1); tmp.put(S.on() & body_, CREAM)
        s.dress(tmp, g, t, w, T if pulse is None else pulse, hi)
        faceless(tmp, body); m = tmp.on(); lay.a[m] = tmp.a[m]

    def dress(s, tmp, g, t, w, T, hi): pass                                  # what a coat of mud adds: drops, gloss

    def onblade(s, st, g, t, w, back, body, **k): s.coat(st.cast_back if back else st.cast, g, t, w, body=body, **k)

    def drip(s, lay, f, g, t):
        """the loop of the aura: exactly one grain slips off the coat at a time, a new one every 4 frames, so every step of the loop is alike"""
        for i in range(s.NA // 4):
            age = (f - 4 * i) % s.NA
            if age < 4: q = (.45, .72, .30)[i % 3]; lay.px(lerp(g[0], t[0], q) + (i % 2) * .6 - .3, lerp(g[1], t[1], q) + 1.5 + .8 * age + .35 * age * age, s.GRAIN[i % len(s.GRAIN)], 1, 1)

    def trickle(s, lay, T, N, g, t, n, seed, rel=None, stop=None, fall=1.0, life=(5, 7), gh=2):
        """grains that slip off the coat and fall"""
        for i, age, life, r in cyc(T, N, n, life, seed, rel, stop):
            q = r.uniform(.25, .95); x0, y0 = lerp(g[0], t[0], q), lerp(g[1], t[1], q) + 1.5; vx = r.uniform(-.25, .25); y = y0 + (.6 * age + .32 * age * age) * fall
            if y < FY + 3: lay.px(x0 + vx * age, y, s.GRAIN[i % len(s.GRAIN)], 1, gh)

    # -------------------------------------------------------------------------------------------- the crescent
    def band(s, T, C, R, w, arc, lift, head, tail, cool=0.0, age=0.0, seed=5, sq=.68, root=.72, drop=0.0, span=1.0, hot=1.0, teeth=None):
        """the earth the edge tears through the air, on the tilted plane of the swing round her chest: cream at the leading edge where the blade is, sand in its body, dark slate where it trails.
        Rugged outer edge, the tail breaks into clods. head, tail 0..1 = how far the blade has come, how far it has gone out. cool = it darkens as it falls, drop = px it has sunk. -> far half, near half"""
        Z = np.zeros((H, W), np.float32)
        if head - tail < .03: return Z, Z
        teeth = s.TEETH if teeth is None else teeth; a0, a1 = math.radians(arc[0]), math.radians(arc[1]); Ln = abs(a1 - a0) * R; z = lambda u: lerp(lift[0], lift[1], u); op = lambda u: root + (1 - root) * np.sin(np.clip(u / .34, 0, 1) * np.pi / 2)
        u = np.linspace(tail, head, max(16, int(Ln * (head - tail) * 2.4)), dtype=np.float32)[None]; t = (u - tail) / (head - tail); Wd = w * np.sin(np.minimum(t / .58, 1) * np.pi / 2) ** 1.2 * np.clip((1 - t) / .24, 0, 1) ** .75 * span
        v = np.linspace(-1, .30 + teeth, int(w * 3.2) + 8, dtype=np.float32)[:, None]; e = s.outer(seed, u, Ln, teeth); ein = -1 + .30 * np.clip(.5 + .5 * wav(seed + 4, u * Ln / 5, 9.0), 0, 1)
        nb = wav(seed + 2, v * 1.4 + 4, u * Ln / 9 + T * .3); cl = wav(seed + 5, v * 2.2, u * Ln / 3.4)
        A_ = np.clip(t, 0, 1) ** 1.35; B_ = np.clip((v + 1) / 1.25, 0, 1); rim = np.clip(1 - (e - v) / .17, 0, 1) * np.clip((t - .14) / .22, 0, 1); sk = wav(seed + 7, v * 6.0, u * Ln / 16); A0 = a0 + (a1 - a0) * u; lt = -(np.cos(A0) * .6 + np.sin(A0) * .8)        # the side of the arc that faces the light (upper left) is lit
        h = hot - 1 + .10 + .45 * A_ + .30 * B_ * (.5 + .5 * A_) + .52 * rim * (.86 + .14 * lt) + .05 * lt - cool + .035 * nb * (.3 + np.clip(1 - t, 0, 1)) + .03 * sk * (1 - rim)      # along: slate tail -> sand -> cream head; across: dark inner (trailing) side -> cream outer (leading) edge; streaks along the swing
        keep = (v <= e) & (v >= ein) & (Wd > .7) & (.55 + .40 * cl + 2.4 * t - 1.4 * clamp(cool) > .5)
        h = np.where(keep, np.clip(h, .07, 1.1), 0); h = s.retone(h, keep, u, v, t, Ln, seed, T, age, e); Ru = R * op(u); A = a0 + (a1 - a0) * u; X, Y = C[0] + np.cos(A) * (Ru + v * Wd), C[1] + np.sin(A) * (Ru + v * Wd) * sq - z(u) + drop * (.5 + .5 * t)
        nr = np.broadcast_to(np.sin(A) >= 0, h.shape); return s.split(X, Y, h, nr, u, head, age)

    def split(s, X, Y, h, nr, u, head, age): return splat(X, Y, h, ~nr), splat(X, Y, h, nr)      # the sample points -> far half, near half (a spell may keep more from them)

    def outer(s, seed, u, Ln, teeth): return .24 + teeth * np.clip(.5 + .5 * wav(seed, u * Ln / 6, 3.0), 0, 1)      # the outer (leading) edge of the crescent, across it

    def retone(s, h, keep, u, v, t, Ln, seed, T, age, e): return h                 # what a spell paints into the crescent's tones: streaks of gloss, facets

    def gloss(s, tmp, G, T): pass

    def slab(s, far, near, k):
        """the crescent as a slab of earth: its dark underside k px below it, then the lit top"""
        dn = lambda F: np.roll(np.where(F > .1, .5, 0).astype(np.float32), k, 0)
        return [(dn(far), dn(near), (.05, .40), s.UNDER), (far, near, s.BLV, s.BAND)]                                           # what a wet crescent adds: shine

    def halves(s, st, *sheets, d=None, speck=6, T=0.0):
        """sheets = (far, near, levels, colours). Painted together, then every pixel goes to the layer behind or in front of her. Beside her body a swing toward the viewer stays whole in front, one away whole behind"""
        F_, N_ = (np.maximum.reduce([q[i] for q in sheets]) for i in (0, 1))
        if max(F_.max(), N_.max()) < .1: return
        tmp = Lay()
        for k, (far, near, lv, cols) in enumerate(sheets):
            G = np.maximum(far, near)
            if G.max() > .1:
                steps(tmp, G, lv, cols, rim=s.RIM, soft=.40, speck=speck, hole=6); body = tmp.on() & ~(tmp.a[..., :3] == np.uint8(s.RIM)).all(-1)
                for j in (len(lv) - 2, len(lv) - 1): tmp.put(body & (G > lv[j]), cols[j])          # the thin lit edge the smoothing of the steps would eat
        s.gloss(tmp, np.maximum(F_, N_), T)
        on = tmp.on(); fr = cv2.blur(N_, (5, 5)) >= cv2.blur(F_, (5, 5))
        if d is not None and (d.near or d.away): fr = np.where(np.abs(_gx - FX) > 20, d.near, fr)
        for lay, m in ((st.back, on & ~fr), (st.front, on & fr)):
            if m.any(): lay.a[m] = tmp.a[m]

    def ride(s, lay, x, y, sz, k, th): bit(lay, x, y, sz, k, th, s.RIDE)        # one chip on the crescent

    def crumble(s, L, x, gy, zz, e, i):
        """a chip breaks into grains that spring apart and fall"""
        for j in range(5):
            b = j * 1.26 + i; gx_, gz = x + math.cos(b) * (1.4 + 1.6 * e), gy + math.sin(b) * .8 * e; hz = max(0, zz + (1.2 + .4 * (j % 2)) * e - .9 * e * e) if zz > 0 else max(0, 1.4 * e - .9 * e * e)
            L.px(gx_, gz - hz - 1, (s.RIDE[3], s.GRAIN[2], s.RIDE[2], s.GRAIN[1], s.RIDE[4])[j], 1 if e > 1.6 else 2, 1)

    def riders(s, st, d, arc, C, R, lift, sq, head_at, now, end, n, size, seed, root=.72, g=2.0, inset=4.0):
        """chips packed on the crescent: each leaves it when the head has passed, flies on along the swing and outward, drops, and crumbles before the part ends"""
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(seed); h0 = FY - C[1]
        for i in range(n):
            u = (.52, .80, .93, .66, .88, .73, .59, .97)[i % 8] + r.uniform(-.03, .03); sz = lerp(size[0], size[1], (.55, 1.0, .25, .75, .1, .45, .85, .3)[i % 8]) * r.uniform(.92, 1.08); V, vz, k = r.uniform(1.3, 2.2), r.uniform(.4, 1.6), int(r.integers(8)); tb = head_at(u)
            if tb is None or now < tb: continue
            q = (now - tb) / 40; A = a0 + (a1 - a0) * u; Ru = R * (root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2)); ca, sa = math.cos(A), math.sin(A)
            vx, vy = (-sa * sg * .75 + ca * .55) * V, (ca * sg * .75 + sa * .55) * V * sq; z0 = h0 + lerp(*lift, u); tl = (vz + math.sqrt(vz * vz + 2 * g * z0)) / g; tc = min(tl + 1.0, (end - 110 - tb) / 40)
            Ru = Ru - inset; pos = lambda q: (C[0] + ca * Ru + vx * (1 - .86 ** q) / .14, C[1] + h0 + sa * Ru * sq + vy * (1 - .86 ** q) / .14, max(0.0, z0 + vz * q - g / 2 * q * q))
            if q < tc:
                x, gy, zz = pos(q); L = st.at(gy)
                if zz < 9: st.shade(x, gy + 1, sz * .8, sz * .4)
                s.ride(L, x, gy - zz + sz * .5, sz, k, q * .7 + i)
            else:
                x, gy, zz = pos(tc); e = q - tc
                if e <= 3.2: s.crumble(st.at(gy), x, gy, zz, e, i)

    def shower(s, st, arc, C, R, lift, sq, head, age, n, seed, root=.72):
        """grains that fall out of the crescent once it breaks up"""
        if age <= 0: return
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); r = np.random.default_rng(seed); h0 = FY - C[1]
        for i in range(n):
            u = r.uniform(.05, head); A = a0 + (a1 - a0) * u; Ru = R * (root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2)) + r.uniform(-3, 2); b = r.uniform(0, 1.2); e = age - b
            if not 0 < e < 4.5: continue
            x, gy = C[0] + math.cos(A) * Ru + r.uniform(-1, 1) * e, C[1] + h0 + math.sin(A) * Ru * sq; zz = h0 + lerp(*lift, u) - (.9 * e + .55 * e * e) * 2.2
            if zz > 0: st.at(gy).px(x, gy - zz, s.GRAIN[i % 4], 1, 2 if e < 2.5 else 1)

    # -------------------------------------------------------------------------------------------- parts
    def size(s, phase): return s.HEAVY if phase == 'slash_3' else s.LIGHT[:4] + (s.LIGHT[4] + (12 if phase == 'slash_2' else 0),)

    def sliced(s, d, phase, f):
        """slash_1, slash_2, slash_3"""
        st = Stage(); anim, spr = SPRITE[phase]; i = spr[f]; g, t = steel(anim, d.body, i); mark(st, g, t); ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; big = phase == 'slash_3'; T = sum(ms[:f]) / 50; now = sum(ms[:f]) + ms[f] / 2; on, off = sum(ms[:h0]), sum(ms[:h1])
        arc = {'slash_1': ARC1, 'slash_2': ARC2, 'slash_3': ARC3}[phase][d.name]; lift = LIFT[CLIP[d.body][0]]; lift = lift if phase != 'slash_2' else lift[::-1]; lift = (lift[0] * .6, lift[1] * .6); C0 = chest(d, 5 if big else 3); C = (C0[0], C0[1] + 3); R, w, ns, sz, sd = s.size(phase)
        heads = (.36, .66, .88, 1.0) if h1 - h0 == 4 else (.28, .54, .76, .92, 1.0); mids = [sum(ms[:h0 + j]) + ms[h0 + j] / 2 for j in range(h1 - h0)]
        head_at = lambda u: next((mids[j] for j in range(len(heads)) if heads[j] >= u), None)
        if f >= h0:
            j = f - h0; head = heads[j] if f < h1 else 1.0; age = max(0, now - off) / (34 if not big else 42); tail = clamp((.155 if not big else .135) * age); cool = (.07 if not big else .055) * age ** 1.35
            far, near = s.band(T, C, R + .5 * age, w * max(.12, 1 - .12 * age), arc, lift, head, min(tail, 1), cool=cool, age=age, seed=sd, drop=.8 * age * age)
            s.halves(st, *s.slab(far, near, s.DROP + big), d=d, T=T); s.shower(st, arc, C, R, lift, .68, head, age - .6, 16 if big else 10, sd + 3); s.extra(st, d, arc, C, R, lift, head, tail, age, f, sd)
        s.riders(st, d, arc, C, R, lift, .68, head_at, now, sum(ms), ns, sz, sd + 7)
        s.onblade(st, g, t, s.CW * (1.1 if h0 <= f < h1 else 1), hidden(anim, d.body, i), d.body, seed=3, T=T); s.trickle(st.debris, now / 50, 60, g, t, 6, 41); return st

    def extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd):
        """what a spell adds to its crescents: here the dust the torn tail leaves in the air (DUST = how much, 0 = none)"""
        if s.DUST and (s.DUSTALL or R >= s.HEAVY[0]): s.dust_trail(st, arc, C, R, lift, head, tail, age, sd, s.DUST * (1.25 if R >= s.HEAVY[0] else 1))

    DUST = 0.0
    DUSTALL = True                                                         # False: only the heavy blow leaves dust
    DUSTC = (GRITC[1], GRITC[2], GRITC[3], GRITC[4])

    def dust_trail(s, st, arc, C, R, lift, head, tail, age, sd, k, sq=.68, root=.72):
        """puffs of dust where the slab of earth tears: they open, drift down and thin out"""
        if age <= 0 or tail <= 0: return
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); r = np.random.default_rng(sd + 9); h0 = FY - C[1]; F = {False: np.zeros((H, W), np.float32), True: np.zeros((H, W), np.float32)}
        for i in range(int(6 * k) + 2):
            u = (i + r.uniform(.1, .9)) / (int(6 * k) + 2) * head; e = age - (u / max(tail, .05)) * age * .6           # the tail tears first: its dust is the oldest
            if u > tail + .12 or e <= 0 or e > 5.5: continue
            A = a0 + (a1 - a0) * u; Ru = R * (root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2)) - 3; x = C[0] + math.cos(A) * Ru + r.uniform(-2, 2); gy = C[1] + h0 + math.sin(A) * Ru * sq
            y = C[1] + math.sin(A) * Ru * sq - lerp(*lift, u) + 1.2 * e; rr = (3.4 + 2.0 * e) * k ** .5 * r.uniform(.85, 1.15); a = max(0, 1 - e / 5.5) ** .8
            F[gy >= FY][...] = np.maximum(F[gy >= FY], a * np.clip(1 - ((_gx - x) ** 2 + ((_gy - y) / .8) ** 2) / (rr * rr), 0, 1) ** .6)
        for fr, G in F.items():
            if G.max() > .2: L = st.front if fr else st.back; L.alpha = .72; cloud(L, G, s.DUSTC, cut=.24, rim=None, speck=14, soft=1.4); L.alpha = 1.0

    def spun(s, d, f):
        """the charged spin: the earth runs once round her and closes into a ring, then sinks and falls apart"""
        st = Stage(); anim, spr = SPRITE['spin']; i = spr[f]; g, t = steel(anim, d.body, i); mark(st, g, t); now = sum(TS[:f]) + TS[f] / 2; T = sum(TS[:f]) / 50; C = (FX, FY - 17); A = SPINS[CLIP[d.body][0]] if not CLIP[d.body][1] else tuple(180 - a for a in SPINS[CLIP[d.body][0]])
        way = lambda ms: float(np.interp(ms, (67, 108, 167, 250, 317, 400, 483, 560), A)); sg = 1 if A[3] > A[0] else -1; a0, a1 = A[0] - 6 * sg, A[3]; head = clamp((way(now) - a0) / (a1 - a0)) if now > 67 else 0; age = max(0, now - 250) / 44; tail = clamp(.15 * age) if now > 250 else 0; R, w, ns, sz = s.SPIN
        if now > 67:
            far, near = s.band(T, C, R + 1.2 * min(6, age), w * max(.15, 1 - .13 * age), (a0, a1), (3, 0), head, min(1, tail), cool=.065 * age ** 1.35, age=age, seed=51, sq=.64, drop=.6 * age * age); s.halves(st, *s.slab(far, near, s.DROP), T=T)
            s.shower(st, (a0, a1), C, R, (3, 0), .64, head, age - .4, 18, 53); s.extra(st, d, (a0, a1), C, R, (3, 0), head, tail, age, f, 51)
        ts = lambda u: float(np.interp(a0 + (a1 - a0) * u, A[:4] if sg > 0 else A[:4][::-1], (67, 108, 167, 250) if sg > 0 else (250, 167, 108, 67))) if 0 <= u <= 1 else None
        s.riders(st, d, (a0, a1), C, R, (3, 0), .64, ts, now, sum(TS), ns, sz, 57)
        s.onblade(st, g, t, s.CW, hidden(anim, d.body, i), d.body, seed=3, T=T); s.trickle(st.debris, now / 50, 60, g, t, 6, 43); return st

    def aura(s, d, f):
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); s.onblade(st, g, t, s.CW, False, d.body, seed=3, pulse=f); s.drip(st.debris, f, g, t); return st

    def charge(s, d, f):
        """the blade drinks earth: thick streams and chips run in from all sides, wind round the steel and lock on; the coat swells a little"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); mx, my = lerp(g[0], t[0], .6), lerp(g[1], t[1], .6)
        sil = silhouette('idle', d.body, 0); fr = Lay(); vw = math.atan2(d.dy, d.dx)                          # the streams come from the world round her: seen from where she faces
        for i, age, life, r in cyc(f, s.NA, 10, (6, 8), 31):
            q = age / life; a = i * 2.399 + r.uniform(-.2, .2) + 1.7 * q + vw; ro = (1 - q) ** 1.2 * r.uniform(17, 26) + 1.5; L = st.cast_back if math.sin(a) < -.25 else fr
            p = lambda e: (mx + math.cos(a - 1.7 * e) * ro * (1 + 1.3 * e), my + math.sin(a - 1.7 * e) * ro * (1 + 1.3 * e) * .72)
            if ro > 3 and q < .92: s.stream(L, [p(.30 - .06 * k) for k in range(6)])
        behind(st, fr, sil)
        for i, age, life, r in cyc(f, s.NA, 4, (6, 7), 37):
            q = age / life; a = i * 1.57 + 2.2 * q + r.uniform(0, 1) + vw; ro = (1 - q) ** 1.1 * 15 + 3; x, y = mx + math.cos(a) * ro, my + math.sin(a) * ro * .72; L = st.cast_back if math.sin(a) < -.25 else st.cast
            if q < .9: s.ride(L, x, y + 1.5, 2.1 + .5 * (i % 2), i, q * 3 + i)
        w = s.CW + .45 + .2 * math.sin(2 * math.pi * f / s.NA); s.onblade(st, g, t, w, False, d.body, seed=3, T=f * 2, glint=(f % 6) / 5); s.trickle(st.debris, f, s.NA, g, t, 3, 23); faceless(st.cast, d.body); return st

    def stream(s, L, P, head=True):
        """a thick ribbon of earth along the points P (tail first): it thickens from 1 px at the tail to 3 px at the head, dark underside, lit head"""
        n = len(P) - 1
        for k in range(n):
            w = 1 if k < n * .34 else 2 if k < n * .75 else 3; a, b = P[k], P[k + 1]
            L.line([(a[0] + .4, a[1] + 1.3), (b[0] + .4, b[1] + 1.3)], s.STREAM[0], w)
        for k in range(n):
            w = 1 if k < n * .34 else 2 if k < n * .75 else 3; L.line([P[k], P[k + 1]], s.STREAM[1] if k < n * .5 else s.STREAM[2], w)
        if head: L.px(P[-1][0] - .5, P[-1][1] - 1, s.STREAM[3], 2, 1)

    def infuse(s, d, f):
        """earth rises from the ground round her in thick streams and winds up the steel; stone locks on from the grip to the point, a glint runs along, the coat settles"""
        st = Stage(); i = SPRITE['infuse'][1][f]; g, t = steel('imbue_sword', d.body, i); mark(st, g, t); hi = clamp((f - 1) / 5) ** .8; bk = hidden('imbue_sword', d.body, i)
        low = CLIP[d.body][0] in ('south', 'west') and 1 <= i <= 6; w = float(np.interp(f, (0, 2, 6, 7, 10, 15), (1.6, 2.2, s.CW * 1.2, s.CW * 1.15, s.CW * 1.05, s.CW))) * (.75 if low else 1)      # across her body or behind her head: a thinner coat
        if f >= 1: s.onblade(st, g, t, w, bk, d.body, seed=3, hi=max(.18, hi), T=f * 1.5, glint=hi if f <= 7 else (f - 10) / 3 if 10 <= f <= 13 else None)
        r = np.random.default_rng(6); sil = silhouette('imbue_sword', d.body, i); fr, bk_ = Lay(), Lay()
        for j in range(7):                                                  # streams: they leave the ground round her feet and wind up into the steel
            a = j * 2.4 + r.uniform(-.3, .3); b = j * .36 + r.uniform(0, .3); q = (f - b) / 3.6; r0 = r.uniform(17, 24); s_ = .3 + .6 * ((j * .618) % 1)
            if not 0 <= q < 1.06: continue
            x0, y0 = FX + math.cos(a) * r0, FY + 1 + math.sin(a) * r0 * K; tx, ty = lerp(g[0], t[0], s_ * max(.3, hi)), lerp(g[1], t[1], s_ * max(.3, hi))
            p = lambda e: (lerp(FX, tx, clamp(e) ** 1.3) + math.cos(a + 1.5 * clamp(e)) * r0 * (1 - clamp(e)) ** 1.1, lerp(FY + 1, ty, clamp(e) ** .85) + math.sin(a + 1.5 * clamp(e)) * r0 * K * (1 - clamp(e)) ** 1.1)
            if q < 1: s.stream(bk_ if math.sin(a + 1.5 * q) < -.2 else fr, [p(q - .48 + .06 * k) for k in range(9)])
            if q < .35: s.kick(st, x0, y0, q, j)
        behind(st, fr, sil); m = bk_.on(); st.cast_back.a[m] = bk_.a[m]
        for j in range(5):                                                  # chips come in close round the steel and lock on
            a = j * 1.26 + .4; b = .8 + j * .85; q = (f - b) / 2.2
            if not 0 <= q < 1: continue
            s_ = .25 + .7 * min(1, (j + .5) / 5); ex, ey = lerp(g[0], t[0], s_ * max(.3, hi)), lerp(g[1], t[1], s_ * max(.3, hi)); ro = (1 - q) ** 1.4 * 13 + 1; x, y = ex + math.cos(a + 1.2 * q) * ro, ey + math.sin(a + 1.2 * q) * ro * .75 - 3 * (1 - q)
            s.ride(st.cast_back if (math.sin(a + 1.2 * q) < -.3 or bk) else st.cast, x, y + 1.5, 2.4 + .5 * (j % 2), j, q * 4)
        if 6 <= f <= 9:                                                     # the coat is closed: a few grains spring off
            for j in range(6):
                e = f - 5.5; q = .2 + .14 * j; st.debris.px(lerp(g[0], t[0], q) + (j - 2.5) * .9 * e, lerp(g[1], t[1], q) - (1.6 - .5 * e) * e * (1 + j % 2), s.GRAIN[2 + j % 2], 1, 1)
        if f >= 8: s.trickle(st.debris, f, 16, g, t, 3, 29)
        faceless(st.cast, d.body); faceless(st.debris, d.body); return st

    def kick(s, st, x0, y0, q, j):
        """where a stream leaves the ground: a little spurt of sand"""
        st.ground.px(x0 - 1, y0, s.GRAIN[1], 3, 1); st.ground.px(x0 + (1 if j % 2 else -2), y0 - 1, s.GRAIN[2], 1, 1)

    def expire(s, d, f):
        """no more earth comes; cracks run over the coat, it breaks from the point to the grip into chips that fall, bounce and sink"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); gone = lambda j: 2.6 + .32 * (6 - j); left = [j for j in range(7) if f < gone(j)]
        if left: s.onblade(st, g, t, s.CW, False, d.body, seed=3, T=f * 2, crack=(.45, .85, 1.0)[min(f, 2)], hi=1.0 if len(left) == 7 else .18 + .12 * max(left) + .06)
        r = np.random.default_rng(8)
        for j in range(7):
            q = .18 + .12 * j; x0, y0 = lerp(g[0], t[0], q), lerp(g[1], t[1], q); vx = (1 if j % 2 else -1) * r.uniform(.9, 2.0); gy = FY + 1 + r.uniform(-2, 4); z0 = max(1.0, gy - y0); vz = r.uniform(.8, 2.2); gg = 2.0
            tl = (vz + math.sqrt(vz * vz + 2 * gg * z0)) / gg; e = f - gone(j); sz = (2.5, 1.9, 2.7, 1.8, 2.3, 2.0, 2.6)[j]
            if e < 0: continue
            b_ = e - tl; x = x0 + vx * min(e, tl) + (vx * .5 * min(b_, 1.4) if b_ > 0 else 0); zz = max(0, z0 + vz * e - gg / 2 * e * e) if b_ < 0 else (1.5 * 4 * (b_ / 1.4) * (1 - b_ / 1.4) if b_ < 1.4 else 0); sink = clamp((b_ - 1.8) / 2.8)
            if sink >= 1: continue
            if zz < 4: st.shade(x, gy + 1, sz * .9 * (1 - sink), sz * .45 * (1 - sink))
            L = st.at(gy); s.piece(L, x, gy - zz + sink * sz * 1.3, sz * (1 - .3 * sink), j, e * .8 + j)
            if 0 <= b_ < 2.2:
                for k in range(3): L.px(x + (k - 1) * (1.5 + 1.2 * b_), gy - 1 - (1.8 - .8 * b_) * b_ * (1 + k % 2), s.GRAIN[2 + k % 2], 1, 1)
        s.trickle(st.debris, f, s.NA, g, t, 6 if f < 3 else 3, 19, stop=0 if f >= 3 else None); return st

    def piece(s, L, x, y, sz, j, th): bit(L, x, y, sz, j, th, s.COAT)

    # -------------------------------------------------------------------------------------------- the heavy blow (its own origin: the middle of the blow stands at FX, FY)
    CHIPS = scatter(71, 7, (6, 30), (4, 22), (3.0, 5.5), (1.4, 2.4), 1)

    @staticmethod
    @lru_cache(None)
    def _fin(dn):
        d = Dir(dn); g = math.atan2(d.dy / K, d.dx); B = Billow(81); J = Jets(82)
        B.add(.3, 8, FX, FY + 1, ang=(g - 2.2, g + 2.2), speed=(3.5, 6.5), size=(4.4, 6.8), life=(6.5, 10), even=True, drag=.74, rad=7); B.add(.4, 4, FX, FY + 1, ang=(g + 2.4, g + 3.9), speed=(2, 3.5), size=(3.8, 5.2), life=(5, 7.5), even=True, drag=.74, rad=6)
        c = -math.pi / 2 + .5 * d.dx; J.add(0, 4, FX + d.dx * 3, FY + d.dy * 2, ang=(c - .9, c + .9), speed=(6, 11), w=(1.8, 3.0), rx=5, ry=2, g=1.3, life=(3.4, 5.0), drag=.74, pour=(1.1, 1.8))
        return B, J, Rift(23, FX, FY + 1, 5, 6, 22, w=1.6, uneven=.5, step=5, fork=.4), (g - 2.4, g - 1.1, g + .2, g + 1.4, g + 2.6)

    def finisher(s, d, f):
        """frame 0 = the stone point strikes: a short star of light sand, the floor breaks open in a few plates, cracks run out, sand jets and rolls away low, chips are thrown and sink back"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); B, J, C, A = s._fin(d.name); k = clamp((f - 7) / 4.5)
        pit(st, (4.5, 6.5, 7.5)[min(f, 2)], 11, rift=C, crack=(.35, .75, 1)[min(f, 2)], seed=7, fill=.9 * k, fade=1 - k ** 1.5)
        if f == 0:
            for a, l in ((-.3, 9), (.9, 6), (2.2, 8), (3.4, 6), (4.6, 7)): st.debris.line([(FX, FY - 1), (FX + math.cos(a) * l, FY - 1 + math.sin(a) * l * K)], SAND[4], 2)
            st.debris.disc(FX, FY - 1, 3.5, 2.2, CREAM)
        plates(st, f - .2, 6, 9, 7, A, seed=3, th=2.6); crumbs(st, st.debris, d, f - .2, s.CHIPS, sink=clamp((f - 7) / 4), z0=6, g=2.6)
        B.draw(st.back, f + .5, y1=FY - 1); J.draw(st.back, f + .4, y1=FY - 1); J.draw(st.dissipate, f + .4, y0=FY - 1); B.draw(st.dissipate, f + .5, y0=FY - 1); return st

    FIN_EVENTS = [(0, 'impact'), (6, 'chips_at_rest'), (11, 'ground_clear')]
    FIN_AT = IMPACT                                                        # px from her feet to the middle of the heavy blow in the previews
    BURST = None                                                           # tier 3: (px from her feet, radius) of the burst a light hit sets off
    NU = 10
    BU_EVENTS = [(0, 'impact')]
    BU_NOTE = ''

    def burst(s, d, f): return Stage()
    FIN_R = 30
    FIN_NOTE = 'at the feet of the foe that was hit. Note: mayhem_weapon.gd plays no burst for one-letter keys today; this small crack is the heavy blow of the original E imbue and may be left out'

    # -------------------------------------------------------------------------------------------- what the game has to know
    def anims(s):
        return {'sword': {'dirs': tuple(DIRS), 'kind': 'weapon_infusion', 'origin': 'caster_feet', 'body': 'idle', 'phases': {
            'infuse': (16, TI, False), 'aura': (s.NA, 50, True), 'slash_1': (14, T1, False), 'slash_2': (14, T2, False), 'slash_3': (18, T3, False), 'finisher': (s.NB, 50, False),
            'spin_charge': (s.NA, 50, True), 'spin': (22, TS, False), 'expire': (10, 50, False), **({'burst': (s.NU, 50, False)} if s.BURST else {})}}}

    def draw(s, anim, d, phase, f):
        s._ph = phase
        if phase.startswith('slash'): return s.sliced(d, phase, f)
        st = {'infuse': s.infuse, 'aura': s.aura, 'spin_charge': s.charge, 'spin': s.spun, 'expire': s.expire, 'finisher': s.finisher, 'burst': s.burst}[phase](d, f)
        if phase in ('finisher', 'burst'):
            dist = s.FIN_AT if phase == 'finisher' else s.BURST[0]
            if s.ASIDE: s.aside(st, d, phase, dist)
            else: s.halo(st, d, dist)
        return st

    # my swords only (mine() turns it on, so the swords of others that build on this kit stay as they are):
    # seen from behind (N, NE, NW) the heavy blow and the bursts are drawn SHIFT / BSHIFT px to her sword-hand side of the anchor (which stays on the foe; meta: visual_offset_px),
    # and nothing of them comes within HEAD px of her outline in any pose she has while they play; seen from the front (S, SE, SW) nothing comes within FOOT px of her
    ASIDE = False
    SHIFT, BSHIFT, HEAD, FOOT = {'N': 42, 'NE': 28, 'NW': 28}, {'N': 34, 'NE': 22, 'NW': 22}, 10, 6      # straight behind her the blow must go further aside than half behind her
    SWORD = {'N': -1, 'NE': 1, 'NW': -1}                                   # the side of her sword hand on screen, seen from behind
    CRUMB = 90                                                             # px: a loose piece no bigger than this is left out whole rather than cut
    _keep = {}

    POSES = (2, 3, 4, 5)                                                   # her poses while the heavy blow plays: from the frame of the blow on, then at rest

    @staticmethod
    def inkof(lay):
        """the colour of a layer's outline: the darkest colour that runs round most of its edge, or None (a layer without an outline, water, steam)"""
        a = lay.a; on = a[..., 3] > 200
        if on.sum() < 30: return None
        e = on & ~(cv2.erode(on.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0); c = a[e]
        if len(c) < 12: return None
        u, k = np.unique(c, axis=0, return_counts=True); i = int(np.argmax(k)); lum = .3 * u[i][0] + .59 * u[i][1] + .11 * u[i][2]
        return u[i].copy() if k[i] >= .35 * len(c) and lum < 90 else None

    def ox(s, d, burst=False): return round((s.BSHIFT if burst else s.SHIFT)[d.name] * s.SWORD[d.name]) if s.ASIDE and d.name in s.SWORD else 0

    @staticmethod
    def herd(dn, dist, poses=(0, 1, 2, 3, 4, 5)):
        """how far every pixel is from her outline in the given poses of the swing and at rest, seen from the blow dist px in front of her"""
        D = Sword._keep.get((dn, round(dist, 1), poses))
        if D is None:
            d = Dir(dn); U = silhouette('idle', dn, 0)
            for i in poses: U = U | silhouette('attack', dn, i)
            ox, oy = int(round(-d.dx * dist)), int(round(-d.dy * dist)); V = np.zeros_like(U)
            V[max(0, oy):H + min(0, oy), max(0, ox):W + min(0, ox)] = U[max(0, -oy):H - max(0, oy), max(0, -ox):W - max(0, ox)]
            D = cv2.distanceTransform((~V).astype(np.uint8), cv2.DIST_L2, 5); Sword._keep[(dn, round(dist, 1), poses)] = D
        return D

    @staticmethod
    def her(dn, dist, r, poses=(0, 1, 2, 3, 4, 5)): return Sword.herd(dn, dist, poses) < r + .3      # her outline and everything closer to it than r px

    def place(s):
        """the part being drawn: (px from her feet, her poses while it plays, ox)"""
        ph = getattr(s, '_ph', 'finisher'); b = ph == 'burst' and s.BURST
        return (s.BURST[0] if b else s.FIN_AT), (s.POSES if not b else (0, 1, 2, 3, 4, 5)), b

    def lead(s, d, sq):
        """the way from her to the blow on the screen (a unit vector), for tracks that lead in from her side: seen from behind it runs to where the blow is drawn"""
        dist, _, b = s.place(); ox = s.ox(d, b) if getattr(s, '_ph', '') in ('finisher', 'burst') else 0
        ux, uy = d.dx * dist + ox, d.dy * dist * sq; m = math.hypot(ux, uy) or 1; return ux / m, uy / m

    TOPCAP = {}                                                            # (part, direction): how much of its height a crown keeps where it stands in front of her (S, SE, SW)

    def capt(s, d): return s.TOPCAP.get((getattr(s, '_ph', 'finisher'), d.name), 1.0) if s.ASIDE else 1.0

    def aside(s, st, d, phase, dist):
        ox = s.ox(d, phase == 'burst')
        if ox:
            for lay in st.L.values(): lay.a[:] = np.roll(lay.a, ox, axis=1)
            if st.glow is not None: st.glow[:] = np.roll(st.glow, ox, axis=1)
        if d.name in s.SWORD or d.name in ('S', 'SE', 'SW'):
            M = s.her(d.name, dist, s.HEAD if d.name in s.SWORD else s.FOOT, s.place()[1])
            for lay in st.L.values():
                on = lay.a[..., 3] > 0
                if not (on & M).any(): continue
                n, lab, sts, _ = cv2.connectedComponentsWithStats(on.astype(np.uint8), 8); hit = np.unique(lab[on & M])
                small = [i for i in hit if i and sts[i, cv2.CC_STAT_AREA] <= s.CRUMB]      # a chip, a drop, a clod that would be cut goes whole
                if small: lay.a[np.isin(lab, small)] = 0
                ink = s.inkof(lay); lay.cut(M)
                if ink is not None:                                        # the cut edge gets the outline the rest of it has, so it reads as an edge, not a slice
                    on = lay.a[..., 3] > 0; e = on & (cv2.dilate(M.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0); lay.a[e] = ink
            if st.glow is not None: st.glow[M] = 0

    HALO = 0                                                               # px kept clear round her whole outline by the heavy blow and the bursts where they stand behind her (0 = off)
    HALO_DIRS = ('N', 'NE', 'NW')
    _halos = {}

    def halo(s, st, d, dist):
        """in the directions where the blow lands behind her head, nothing of it may lie over her or within HALO px of her outline, in any pose she can have while it plays"""
        if not s.HALO or d.name not in s.HALO_DIRS: return
        M = Sword._halos.get((d.name, round(dist, 1), s.HALO))
        if M is None:
            U = np.zeros((H, W), bool)
            for a, n in (('attack', 6), ('idle', 1)):
                for i in range(n): U |= silhouette(a, d.name, i)
            ox, oy = int(round(-d.dx * dist)), int(round(-d.dy * dist)); V = np.zeros_like(U)
            V[max(0, oy):H + min(0, oy), max(0, ox):W + min(0, ox)] = U[max(0, -oy):H - max(0, oy), max(0, -ox):W - max(0, ox)]
            r = s.HALO - 1; M = cv2.dilate(V.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0; Sword._halos[(d.name, round(dist, 1), s.HALO)] = M
        for lay in st.L.values(): lay.cut(M)
        if st.glow is not None: st.glow[M] = 0

    def away(s, d, k=2.0):
        """a push for what the blow throws: away from her where it lands behind her head, none elsewhere"""
        return (d.dx * k, d.dy * k * .4) if (s.HALO and d.name in s.HALO_DIRS) or (s.ASIDE and d.name in ('S', 'SE', 'SW')) else (0.0, 0.0)

    def meta(s, anim, d, phase):
        nxt = {'infuse': 'aura', 'aura': 'expire', 'slash_1': 'aura', 'slash_2': 'aura', 'slash_3': 'aura', 'finisher': None, 'spin_charge': 'spin', 'spin': 'aura', 'expire': None, 'burst': None}[phase]; m = {'next': nxt}
        if phase in SPRITE:
            a, q = SPRITE[phase]; ms = s.anims()['sword']['phases'][phase][1]; fr, du = runs(q, ms); m['kiana_sprite'] = {'animation': a, 'body': d.body, 'frames': fr, 'durations_ms': du, 'matches_game_timing': phase != 'slash_2', 'note': NOTE[phase != 'slash_2']}
        else: m['kiana_sprite'] = {'animation': 'idle', 'body': d.body} if phase not in ('finisher', 'burst') else None
        if phase in HIT:
            a, b = HIT[phase]; arc = {'slash_1': ARC1, 'slash_2': ARC2, 'slash_3': ARC3}[phase][d.name] if phase != 'spin' else None; m['events'] = [(0, 'windup'), (a, 'damage_start'), (b, 'damage_end')] + ([(BOOM, 'finisher', {'starts_part': 'finisher', 'offset_px': [round(d.dx * s.FIN_AT, 1), round(d.dy * s.FIN_AT, 1)]})] if phase == 'slash_3' else []) + ([(a, 'burst', {'starts_part': 'burst', 'offset_px': [round(d.dx * s.BURST[0], 1), round(d.dy * s.BURST[0], 1)]})] if s.BURST and phase in ('slash_1', 'slash_2') else [])
            m['collision'] = {'shape': 'sector' if arc else 'circle', 'center': 'chest', 'center_px_above_feet': 24, 'reach_px': 34, 'centred_on': 'direction_vector' if arc else None}; m['visible_arc_degrees'] = {'from': arc[0], 'to': arc[1], 'zero': 'right', 'positive': 'toward the viewer'} if arc else {'full_turn': True}
            m['carries_blade_coat'] = True
        elif phase == 'finisher': m.update(origin='impact_center', depth={'debris': 'y_sorted', 'dissipate': 'y_sorted', 'back': 'y_sorted', 'front': 'y_sorted', 'impact': 'y_sorted'}, events=s.FIN_EVENTS, ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': s.FIN_R, 'radius_y_px': round(s.FIN_R * K)}, distance_from_caster_px=s.FIN_AT, placement=s.FIN_NOTE)
        elif phase == 'burst': m.update(origin='impact_center', depth={'debris': 'y_sorted', 'dissipate': 'y_sorted', 'back': 'y_sorted', 'front': 'y_sorted'}, events=s.BU_EVENTS, ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_x_px': s.BURST[1], 'radius_y_px': round(s.BURST[1] * K)}, distance_from_caster_px=s.BURST[0], placement=s.BU_NOTE)
        if s.ASIDE and phase in ('finisher', 'burst', 'slash_1', 'slash_2', 'slash_3'):
            v, bv = s.ox(d), s.ox(d, True)
            if v and phase == 'finisher': m['visual_offset_px'] = [v, 0]; m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[v, 0]); m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) it is drawn {abs(v)} px to her sword-hand side of the anchor (visual_offset_px), off her head line; nothing of it comes within {s.HEAD} px of her'
            if bv and phase == 'burst': m['visual_offset_px'] = [bv, 0]; m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[bv, 0]); m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) it is drawn {abs(bv)} px to her sword-hand side of the anchor (visual_offset_px); nothing of it comes within {s.HEAD} px of her'
            if v and phase.startswith('slash'):
                for e in m.get('events', []):
                    if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') in ('finisher', 'burst'): e[2]['visual_offset_px'] = [v if e[2]['starts_part'] == 'finisher' else bv, 0]
        elif phase == 'infuse': m['events'] = [(1, 'first_stone'), (6, 'coat_closed')]
        elif phase == 'expire': m['events'] = [(0, 'cracks'), (3, 'coat_breaks'), (9, 'clear')]
        return m

    def timeline(s, anim, d):
        hit = lambda ph: (SPRITE[ph][0], *runs(SPRITE[ph][1], s.anims()['sword']['phases'][ph][1])); at = (d.dx * s.FIN_AT, d.dy * s.FIN_AT)
        bu = [{'part': 'burst', 'at': t0 + sum(ms[:HIT[ph][0]]), 'pos': (d.dx * s.BURST[0], d.dy * s.BURST[0])} for ph, t0, ms in (('slash_1', 1000, T1), ('slash_2', 1350, T2))] if s.BURST else []
        return {'len': 5050, 'hero': [(0, 'imbue_sword'), (500, 'idle'), (1000, *hit('slash_1')), (1350, *hit('slash_2')), (1750, *hit('slash_3')), (2350, 'idle'), (3300, *hit('spin')), (3933, 'idle')], 'moments': [260, 750, 1145, 1490, 1975, 2075, 3000, 3530, 4650],
                'clips': [{'part': 'infuse', 'at': 0}, {'part': 'aura', 'at': 500, 'until': 1000}, {'part': 'slash_1', 'at': 1000}, {'part': 'slash_2', 'at': 1350}, {'part': 'slash_3', 'at': 1750}, {'part': 'finisher', 'at': 1950, 'pos': at}, *bu, {'part': 'aura', 'at': 2350, 'until': 2700},
                          {'part': 'spin_charge', 'at': 2700, 'until': 3300}, {'part': 'spin', 'at': 3300}, {'part': 'aura', 'at': 3933, 'until': 4350}, {'part': 'expire', 'at': 4350}]}


def mine(kit):
    """my swords (E, EE, EEE, EW, EEW, EWW, W, WW, WWW, I, II, IW, IWW, IIW): the heavy blow stands aside, seen from behind"""
    kit.ASIDE = True; return kit


def module(kit, g):
    """hands the module-level names the export, the scene and look.py read"""
    g.update(ID=kit.ID, NAME=kit.NAME, TIER=kit.TIER, ANIMS=kit.anims(), draw=kit.draw, meta=kit.meta, timeline=kit.timeline, VIEW=VIEW, hero_at=hero_at, IMPACT=kit.FIN_AT, KIT=kit)


if __name__ != '__main__': _E = Sword(); _E.HALO = 6; module(mine(_E), globals())
