"""FFW - Scalding Steam on the sword (tier 3; the game: steam), and the kit of the fire-steam swords (FEW subclasses Scald).
The steel glows orange-hot, small fire tongues lick off it and the water on it boils away in torn wisps of steam, grey-white, lit orange from below by the heat.
Every swing tears a crescent of fire (FFW's white fire) through the air with a crest of steam boiling off its top; where the crescent tears from its tail it turns into
torn sheets of steam that roll up, cool from orange-lit to grey-white and break into wisps.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) cracks the ground under the foe, a jet of scalding steam and one tongue of fire hiss out of it;
the heavy third blow splits the ground in a star of glowing cracks, a vent bursts open: a column of fire shoots up through a rolling mass of steam lit orange from below,
a low ring of steam runs over the ground, then the steam climbs, whitens and tears, the cracks smoulder and breathe curls of steam while the damp ground dries
(the game lays its own steam field there on heavy hits).
Seen from behind (N, NE, NW) the blows are drawn to her sword-hand side of their anchor (visual_offset_px) and keep 10 px clear of her; all steam keeps 6 px clear of her outline.
Only the fire and the steam are painted: no sword, no Kiana. Where the steel is in every frame of her sprites comes from FFF_sword (BLADE) and is handed on as the anchors sword_grip and sword_tip.
The steam is its own (ffws_steam: thickness -> lobes lit from the top left, undersides lit by the fire), not FW's billows."""
from fire8 import *
from sim import tidyq
from flame import wav
from E_sword import Sword, module, P_, silhouette
from F_sword import Blaze
from FFF_sword import T1, T2, T3, TS, HIT, SPRITE, GUARD, steel, hidden, mark, her_mask, bladefire, fine, halves

ffws_GREY = P_('#4b3f58', '#786b84', '#a599ab', '#cfc6cc', '#eee8e3', '#fffcf5')      # torn steam: deep shade (lilac) -> lit (white)
ffws_UNDER = P_('#6b2733', '#a4413a', '#d8663f', '#f79654', '#ffc384', '#ffe7c0')     # the same steam where the fire lights it from below
ffws_IDX = {3: (2, 4, 5), 4: (1, 3, 4, 5), 5: (1, 2, 3, 4, 5)}
ffws_CREST = P_('#6f6178', '#998da1', '#c4bbc4', '#e3dddc', '#f6f1eb', '#ffe8c9', '#ffcc96', '#ffab68')      # the steam boiling off the crescent: cool -> lit by the fire
ffws_UP = ('trail', 'projectile', 'cast', 'front', 'impact', 'debris', 'dissipate', 'flash')


def ffws_sprite(phase, now):
    """her sprite at `now` ms into a swing"""
    anim, spr = SPRITE[phase]; ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3, 'spin': TS}[phase]; acc = 0
    for f, m in enumerate(ms):
        if now < acc + m: return anim, spr[f]
        acc += m
    return anim, spr[-1]


_ffws_halos = {}


def ffws_her(anim, body, i, grow=6):
    """her outline in this sprite, grown by `grow` px: no steam comes nearer"""
    k = (anim, body, i, grow)
    if k not in _ffws_halos: _ffws_halos[k] = cv2.dilate(silhouette(anim, body, i).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0
    return _ffws_halos[k]


# ------------------------------------------------------------------------------------------------ steam
class ffws_Fog:
    """a body of steam: thickness D, height Z (every lobe a rounded billow, the one standing out most wins) and heat H"""
    def __init__(s, D=None, Z=None, H_=None):
        s.D = np.zeros((H, W), np.float32) if D is None else D; s.Z = np.zeros((H, W), np.float32) if Z is None else Z; s.H = np.zeros((H, W), np.float32) if H_ is None else H_
    def max(s): return float(s.D.max())
    def __mul__(s, k): return ffws_Fog(s.D * np.float32(k), s.Z, s.H * np.float32(k))
    def under(s, *o):
        """how hot the steam is where it stands (0..1): its undersides glow that much"""
        D = s.D + sum(f.D for f in o) + .05; return np.clip((s.H + sum(f.H for f in o)) / D, 0, 1)
    def ring(s, Dr, h=0.0, z=4.0):
        """a low band of steam over the ground"""
        s.D += Dr; s.H += Dr * h; np.maximum(s.Z, np.clip(Dr, 0, 1) * z, out=s.Z)


def ffws_lobe(F, x, y, rx, ry, a=0.0, k=1.0, h=0.0, z=0.0, firm=False):
    """adds one lobe of steam to F: a tilted oval (a = screen angle of its long axis) that stands out like a rounded billow; h = how hot it is, z = how far in front it stands"""
    if k <= 0 or rx < .3 or ry < .3: return
    r = 3.0 * max(rx, ry); x0, x1 = max(0, int(x - r)), min(W, int(x + r) + 2); y0, y1 = max(0, int(y - r)), min(H, int(y + r) + 2)
    if x0 >= x1 or y0 >= y1: return
    X = _gx[y0:y1, x0:x1] - x; Y = _gy[y0:y1, x0:x1] - y; c, s = math.cos(a), math.sin(a); u = (X * c + Y * s) / rx; v = (-X * s + Y * c) / ry; q = u * u + v * v; G = k * (1.15 * np.clip(1 - q / 4.4, 0, 1) ** .7 if firm else np.exp(-q / 2))      # firm: a billow with a clear round edge
    F.D[y0:y1, x0:x1] += G
    if h: F.H[y0:y1, x0:x1] += G * h
    hz = (z + .55 * (rx + ry)) * np.sqrt(np.clip(1 - q / 5.3, 0, 1)) * min(1.0, k * 1.6); np.maximum(F.Z[y0:y1, x0:x1], hz, out=F.Z[y0:y1, x0:x1])


def ffws_billow(F, x, y, rx, ry, a=0.0, k=1.0, h=0.0, seed=0, m=5, roll=0.0):
    """one billow: a core and m smaller billows that roll over its top and sides (their creases catch the shade), never one smooth ball"""
    r = np.random.default_rng(seed); ffws_lobe(F, x, y, rx * .72, ry * .72, a, k, h, firm=True)
    for i in range(m):
        e = -math.pi / 2 + (i - (m - 1) / 2) * (2.6 / max(1, m - 1)) + r.uniform(-.3, .3) + roll; o = r.uniform(.38, .62); s_ = r.uniform(.40, .62)
        ffws_lobe(F, x + math.cos(e) * rx * o, y + math.sin(e) * ry * o, rx * s_, ry * s_ * r.uniform(.85, 1.1), a + r.uniform(-.4, .4), k * r.uniform(.75, 1.0), h * (.7 + .3 * math.sin(e) ** 2), firm=True)


def ffws_tear(F, T, amt=1.0, holes=0.0, seed=61, rise=.35, sc=1.0):
    """steam is torn, never a ball: it is pushed about by noise that climbs with it, and holes open in it as it thins"""
    u, v = _gx / (11 * sc), _gy / (11 * sc) + T * rise; wx = wavp(seed, u, v, 40, 40); wy = wavp(seed + 1, u, v, 40, 40); n3 = wavp(seed + 2, _gx / (6 * sc), _gy / (5 * sc) + T * .5, 64, 64)
    mx, my = np.float32(_gx + 3.6 * amt * sc * wx), np.float32(_gy + 2.8 * amt * sc * wy); w = lambda A: cv2.remap(A, mx, my, cv2.INTER_LINEAR)
    return ffws_Fog(w(F.D) * np.clip(1 - .16 * amt + .30 * min(1, amt) * n3 - holes, 0, 1.3).astype(np.float32), w(F.Z), w(F.H))


def ffws_steam(lay, F, under=None, cut=.24, n=5, soft=.8, speck=8, keep=None, tone=0.0, warm=.42, nb=.8, rim=True, self_sh=.30, rag=0.0):
    """torn rolling steam in flat clusters: every billow lit from the top left (lilac shade -> white), a crease of shade where billows meet,
    the undersides orange where `under` (0..1, number or field; None = the steam's own heat) says fire lights them"""
    D = F.D
    if D.max() <= cut: return None
    b = blur(D, soft) if soft else D
    if rag: b = b * (1 + rag * (.65 * wav(141, _gx / 2.6, _gy / 2.2) + .35 * wav(142, _gx / 1.4, _gy / 1.3)))      # ragged, wispy edges: fine noise moves the edge
    on = b > cut
    if keep is not None: on &= keep
    if not on.any(): return None
    Z = blur(F.Z, nb); zx = cv2.Sobel(Z, cv2.CV_32F, 1, 0, ksize=3) / 5; zy = cv2.Sobel(Z, cv2.CV_32F, 0, 1, ksize=3) / 5; nl = 1 / np.sqrt(zx * zx + zy * zy + 1); ny = -zy * nl
    L = (.48 * zx + .62 * zy) * nl + .62 * nl; ao = np.clip((Z - blur(Z, 2.5)) * .22, -.38, .10); t = np.clip((b - cut) / (1 - cut), 0, 1)
    sh = np.roll(blur(D, 2.5), (4, 3), (0, 1)); Lq = np.clip(.02 + .86 * L + ao + .10 * t + tone - self_sh * np.clip(sh - .25, 0, 1), 0, .999); q = (Lq * n).astype(np.uint8) + 1; q[~on] = 0; q = tidyq(q, speck, 12); on = q > 0
    if not on.any(): return None
    under = F.under() if under is None else under; W_ = (.35 + 1.2 * np.clip(ny, 0, 1)) * under + .08 * wav(7, _gx / 3.0, _gy / 2.5)
    hot = on & (cv2.medianBlur((W_ > warm).astype(np.uint8), 3) > 0); cols, wcols = [ffws_GREY[i] for i in ffws_IDX[n]], [ffws_UNDER[i] for i in ffws_IDX[n]]
    if rim:                                                                 # a dark edge on the shaded lower right side only, so it stands off the ground
        e = (np.roll(on, 1, 0) | np.roll(on, 1, 1)) & ~on & ~lay.on(); wr = cv2.dilate(hot.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        lay.put(e & ~wr, ffws_GREY[0]); lay.put(e & wr, ffws_UNDER[0])
    for i in range(n):
        m = q == i + 1
        if m.any(): lay.put(m & ~hot, cols[i]); lay.put(m & hot, wcols[i])
    return on


def ffws_merge(lay, tmp, cut=None):
    on = tmp.on()
    if cut is not None:                                                     # what is left beside her after the cut: no 1-2 px slivers
        on &= ~cut; on = cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))).astype(bool)
    lay.a[on] = tmp.a[on]


def ffws_crack(G, x, y, a, L, w0, seed, cols, heat):
    """one jagged crack in the ground from (x, y) along the ground angle a, L px long: a dark gash, a glowing core where it is hot, one short branch"""
    r = np.random.default_rng(seed); e = a; q = 0.0; P = [(x, y)]
    for i in range(7): e += r.uniform(-.45, .45); q += L / 7; P.append((x + math.cos(e) * q, y + math.sin(e) * q * K))
    m = P[3]; b = e + r.choice((-1, 1)) * r.uniform(.7, 1.1); B = [m] + [(m[0] + math.cos(b + r.uniform(-.3, .3)) * L * .13 * i, m[1] + math.sin(b) * L * .13 * i * K) for i in (1, 2, 3)]
    G.line(P, cols[0], 1); G.line(B, cols[0], 1); G.line(P[:5], cols[0], 2 if w0 > 1 and heat > .5 else 1)
    if heat > .08: G.line(P[:6] if heat > .5 else P[:4], ffws_HEATC[0] if heat < .45 else ffws_HEATC[1], 1)
    if heat > .55: G.line(P[:3], ffws_HEATC[2] if heat < 1.0 else ffws_HEATC[3], 1)
    if heat > .9: G.line(B[:2], ffws_HEATC[1], 1)


ffws_HEATC = P_('#8a2420', '#e0541e', '#ffa53a', '#fff0b0')                    # a crack cooling: red -> orange -> yellow -> white
ffws_GROUNDC = P_('#3e2129', '#4a2c30')
ffws_WET = hx('#3a2236')


class Scald(Blaze):
    ID, NAME, TIER = 'FFW', 'Scalding Steam', 3
    NA = 12
    KA = .36
    KS = .82
    COAT = P_('#7d1f24', '#b8301c', '#e8562a', '#fb8a3c', '#ffbb63', '#ffe3a0')      # the steel glows orange-hot: dark -> light
    COLD = P_('#3a1a2a', '#5a2230', '#7d1f24', '#9a2a22', '#b8301c', '#d04a26')      # the same steel cooling
    EDGE = hx('#fff8dc')
    OUTL = hx('#4a1420')
    UPT = 4
    CW = 2.2
    LIGHT = (37, 12.5, 19, 9)                                                # tier 3 over FW (35, 10) and F (35, 9)
    HEAVY = (46, 17.5, 27, 12)
    SPINP = (40, 14.5, 23, 15)
    PAL = None                                                               # FFF's fire
    INNER = DEEP
    CRESTC = ffws_CREST
    CREST = (2, 3)                                                           # px the steam shows above the fire (light, heavy and spin)
    HOT = 1.80
    SPARK = (7, 12)
    SHEETS = (14, 18, 24)                                                    # torn sheets of steam the crescent breaks into: light swing, heavy one, spin
    PUFF = 1.0
    VENT = 1.0                                                               # how much steam the blade gives off
    FLAME = .78                                                              # how big the fire tongues on the steel are
    _big = False
    _her = None

    # -------------------------------------------------------------------------------------------- what the blade wears
    def herm(s, anim, body, i): s._her = ffws_her(anim, body, i); return s._her

    def vent(s, lay, T, N, g, t, k, body, n=None, seed=11, rel=None, stop=None, wind=(0., 0.), lo=0.0, hi=1.0, rise=1.0):
        """wisps of steam boil off the hot steel, climb, lean, swell a little and tear; their undersides glow from the steel"""
        if k <= .05 or hi <= lo: return
        n = n if n is not None else int(round((3 + 2 * min(1.5, k)) * s.VENT)); D = ffws_Fog(); bx, by = t[0] - g[0], t[1] - g[1]; side = -1 if (g[0] + t[0]) / 2 < FX else 1; sz = .75 + .25 * min(1.4, k)
        for i, age, life, r in cyc(T, N, n, (5.0, 7.0), seed, rel, stop):
            q = age / life
            if q >= .97: continue
            sp = lo + (hi - lo) * ((i * .618 + r.uniform(0, .15)) % 1) ** .8; x0, y0 = g[0] + bx * sp, g[1] + by * sp; up = (1.5 + 13.0 * q ** .85) * sz * rise
            x = x0 + side * (.5 + 3.0 * q) + r.uniform(-1, 1) + 2.0 * math.sin(q * 4 + i) * q + wind[0] * 6 * q; y = y0 - up + wind[1] * 4 * q
            rx = (1.5 + 1.9 * q ** .6) * sz * s.PUFF; a = math.pi / 2 + side * .45 * q; amp = (1 - q ** 1.6) * min(1, q / .08 + .3)
            ffws_lobe(D, x, y, rx, rx * (1.7 - .4 * q), a, amp); ffws_lobe(D, x - side * .8 * q, y + rx * 1.9, rx * .55, rx * 1.4, a, amp * .65 * (1 - q))
        T0 = T % N; p = T0 / N; A_, B_ = ffws_tear(D, T0 * 31.25 / 50, .45, sc=.6), ffws_tear(D, (T0 - N) * 31.25 / 50, .45, sc=.6)      # the tearing loops with the steam: two phases cross-faded
        D = ffws_Fog(A_.D * (1 - p) + B_.D * p, A_.Z * (1 - p) + B_.Z * p, A_.H * (1 - p) + B_.H * p); mx, my = (g[0] + t[0]) / 2, (g[1] + t[1]) / 2
        under = np.clip(1.15 - np.hypot(_gx - mx, (_gy - my) * 1.4) / (8 + .5 * math.hypot(bx, by)), 0, 1)
        tmp = Lay(); ffws_steam(tmp, D, under, cut=.30, n=3, soft=.5, speck=3, warm=.26); ffws_merge(lay, tmp, s._her)

    def blade(s, st, T, g, t, k, body, back, wind=(0., 0.), n=None, **kw):
        lay = st.cast_back if back else st.cast; s.coat(lay, g, t, s.CW * (.92 + .08 * min(1.5, k)), body=body, T=T, seed=3, seams=())
        if s.FLAME: fine(lay, bladefire(T, s.NA, g, t, k * s.KS * s.FLAME, body, 7, n=n or 5, hug=False, wind=wind))
        s.vent(lay, T, s.NA, g, t, k, body, wind=wind)

    def aura(s, d, f):
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); s.herm('idle', d.body, 0); s.blade(st, f, g, t, s.KA / s.KS, d.body, False)
        s.glow(st, g, t, .13 + .015 * math.sin(2 * math.pi * f / s.NA)); return st

    def charge(s, d, f):
        s.herm('idle', d.body, 0); return Blaze.charge(s, d, f)

    def infuse(s, d, f):
        """the steel heats from the grip to the point and flames lick up it; where the heat reaches the water on it, it flashes into steam; then it calms down to the carried steam"""
        st = Stage(); i = SPRITE['infuse'][1][f]; g, t = steel('imbue_sword', d.body, i); mark(st, g, t); bk = hidden('imbue_sword', d.body, i); lay = st.cast_back if bk else st.cast; s.herm('imbue_sword', d.body, i)
        hi = clamp((f - 1) / 5) ** .8; w = float(np.interp(f, (0, 2, 6, 8, 11, 15), (1.2, 1.6, s.CW * 1.25, s.CW * 1.2, s.CW * 1.05, s.CW))); k = float(np.interp(f, (0, 2, 6, 8, 11, 15), (.5, .8, 1.3, 1.25, .9, s.KA / s.KS)))
        if f >= 1: s.coat(lay, g, t, w, hi=max(.18, hi), body=d.body, T=f, seed=3, seams=(), glint=hi if f <= 7 else None)
        if f >= 1 and s.FLAME: fine(lay, bladefire(f * 31.25 / 50 + 12, s.NA, g, t, k * s.KS * s.FLAME, d.body, 7, n=8, hi=max(.15, hi), hug=False))
        s.infused(st, d, f, g, t, hi, bk)
        if 3 <= f <= 12:                                                   # the water on the steel flashes into steam behind the heat, then the whole film boils off
            e = clamp((f - 3) / 9); D = ffws_Fog(); r = np.random.default_rng(16); bx, by = t[0] - g[0], t[1] - g[1]
            for j in range(9):
                sp = .10 + .10 * j
                if sp > hi + .05: continue
                b0 = (f - 3 - j * .45); q = clamp(b0 / 7)
                if b0 < 0 or q >= 1: continue
                x0, y0 = g[0] + bx * sp, g[1] + by * sp; R = (2.3 + 2.6 * q ** .6) * (1 - .4 * q); a = math.pi / 2 + (.5 if j % 2 else -.5) * q
                x_, y_ = x0 + r.uniform(-1, 1) + (1 + 2.5 * q) * (1 if j % 2 else -1), y0 - 1 - 8 * q ** .8; ffws_lobe(D, x_, y_, R, R * 1.15, a, 1.15 * (1 - q ** 1.5)); ffws_lobe(D, x_ + .4 * R * (1 if j % 2 else -1), y_ - R * .9, R * .62, R * .7, a, .8 * (1 - q ** 1.5))      # a puff, a smaller one rolling on top
            D = ffws_tear(D, f * .6, .35, sc=.6); tmp = Lay(); ffws_steam(tmp, D, np.clip(1.2 - e, 0, 1), cut=.26, n=3, soft=.5, speck=3); ffws_merge(lay, tmp, s._her)
        if f >= 9: s.vent(lay, f * 31.25 / 50, s.NA, g, t, s.KA * clamp((f - 8) / 4), d.body)
        s.glow(st, g, t, .06 + .12 * hi * clamp(1.2 - abs(f - 7) / 8), 22 + 10 * hi); return st

    def expire(s, d, f):
        """no more water comes: the last steam rises off the steel and tears, the flames die, the glow cools from orange to dark red and goes out, a last thread of steam curls up"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); s.herm('idle', d.body, 0); k = (1, .95, .85, .72, .58, .44, .30, .16, 0, 0)[f]
        if k > 0:
            j = min(6, f); cols = (s.COLD[6 - j:] + s.COAT[:6 - j]) if j else s.COAT
            s.coat(st.cast, g, t, s.CW * (.75 + .25 * k), body=d.body, seed=3, seams=(), cols=cols, hi=1.0 if f < 5 else 1.0 - .12 * (f - 4))
        if s.FLAME: fine(st.cast, bladefire(f, s.NA, g, t, s.KA * s.FLAME * (1 - f / 8), d.body, 7, n=5, stop=0, hug=False))
        s.vent(st.cast, s.NA + f, s.NA, g, t, s.KA, d.body, stop=s.NA); s.expired(st, d, f, g, t)
        if f >= 2:                                                         # a last thread of steam curls up off the point
            q = (f - 2) / 7; D = ffws_Fog(); x0, y0 = lerp(g[0], t[0], .78), lerp(g[1], t[1], .78) - 2
            for j in range(5):
                h = 2 + j * (3.2 + 2.0 * q) + 7 * q; R = (1.7 - .15 * j + .5 * q) * (1 - .7 * clamp((q - .55) / .45))
                if j >= int(q * 3.5): ffws_lobe(D, x0 + 2.2 * math.sin(j * .9 + q * 4), y0 - h, R, R * 1.5, math.pi / 2 + .3 * math.sin(j + q * 3), 1.0)
            D = ffws_tear(D, f * .5, .4, sc=.6); tmp = Lay(); ffws_steam(tmp, D, .3 * (1 - q), cut=.30, n=3, soft=.5, speck=3); ffws_merge(st.dissipate, tmp, s._her)
        s.glow(st, g, t, .13 * max(0, 1 - f / 6)); return st

    # -------------------------------------------------------------------------------------------- the swing
    def paint(s, st, sheets, d=None):
        """the fire, and above it a crest of steam boiling off its top edge, lit by the fire under it"""
        far, near, _ = sheets[-1]; du = s.CREST[1 if s._big else 0]
        halves(st, (np.roll(far, -du, 0) * .9, np.roll(near, -du, 0) * .9, s.CRESTC), *sheets, d=d)

    def sliced(s, d, phase, f):
        s._big = phase == 'slash_3'; anim, spr = SPRITE[phase]; s.herm(anim, d.body, spr[f])
        try: return Blaze.sliced(s, d, phase, f)
        finally: s._big = False

    def spun(s, d, f):
        s._big = True; anim, spr = SPRITE['spin']; s.herm(anim, d.body, spr[f])
        try: return Blaze.spun(s, d, f)
        finally: s._big = False

    def sheets(s, d, phase, arc, C, R, lift, now, big):
        """where the crescent tears from its tail it turns into torn sheets of steam that roll up, cool and break apart -> (far thickness, near thickness, heat)"""
        if phase == 'spin': on, off, end = 67, 250, sum(TS); sq = .64; n = s.SHEETS[2]; w = s.SPINP[1]; rate, den = .15, 44
        else:
            ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; on, off, end = sum(ms[:h0]), sum(ms[:h1]), sum(ms); sq = .68; n = s.SHEETS[int(big)]
            w = (s.HEAVY if big else s.LIGHT)[1]; rate, den = (.135, 42) if big else (.155, 34)
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(len(phase) * 5 + int(big)); Db, Df = ffws_Fog(), ffws_Fog()
        for i in range(n):
            u = (i + .5 + r.uniform(-.35, .35)) / n; ag = u / rate; tb = off + ag * den - 75 + r.uniform(-15, 15); e = (now - tb) / 50; life = max(2.0, (end - 10 - tb) / 50); q = e / life
            if e < 0 or q >= 1: continue
            A = a0 + (a1 - a0) * u; ca, sa = math.cos(A), math.sin(A); Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) + w * (-.15 + .40 * q) + r.uniform(-1.5, 1.5)
            x = C[0] + ca * Ru; y = C[1] + sa * Ru * sq - lerp(*lift, u) - (2 + 11 * q ** .8) * s.PUFF; tx, ty = -sa * sg, ca * sg * sq; tl = math.hypot(tx, ty) + 1e-6; tx, ty = tx / tl, ty / tl; ang = math.atan2(ty, tx)
            rx = w * (.50 + .55 * q) * s.PUFF * r.uniform(.85, 1.15); ry = w * (.26 + .20 * q) * s.PUFF; amp = (1 - q ** 1.4) * min(1, e / .7); hot = clamp(1.15 - 1.5 * q)
            fr = sa >= 0
            if d.near or d.away: fr = d.near if abs(x - FX) > 20 else fr
            D_ = Df if fr else Db
            ffws_lobe(D_, x, y, rx, ry, ang, amp, hot); ffws_lobe(D_, x - tx * rx * 1.2, y - ty * rx * 1.2 + 1.5, rx * .85, ry * .42, ang, amp * .55, hot * .5)      # a torn streak trails behind it
            ffws_lobe(D_, x + tx * rx * .3, y - ry * .9, rx * .45, ry * .55, ang, amp * .45 * min(1, q * 3), hot * .3)                                            # it rolls up on top
        return Db, Df, now / 50

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        Db, Df, T = s.sheets(d, phase, arc, C, R, lift, now, big); under = Db.under(Df)
        for D_, lay, sd in ((Db, st.back, 61), (Df, st.front, 71)):
            if D_.max() > .2: tmp = Lay(); ffws_steam(tmp, ffws_tear(D_, T, .85, seed=sd), under, cut=.26, n=4, speck=6, tone=-.05, self_sh=.35, rag=.25); ffws_merge(lay, tmp, s._her)

    # -------------------------------------------------------------------------------------------- the blows at the foe
    SHIFT = 34                                                               # N, NE, NW: the heavy blow is drawn 34 px aside to her sword hand (visual_offset_px), 10 px clear of her
    BSHIFT = 24                                                              # the same for the bursts of the light hits
    GAP = 6                                                                  # px every blow keeps clear of her outline in the other directions
    FIN_AT = 50
    FIN_R = 56
    NB = 20
    FIN_K = {'N': 1.0, 'NE': 1.0, 'NW': 1.0, 'E': .96, 'W': .96, 'SE': .88, 'SW': .88, 'S': .84}      # smaller where it stands in front of her
    TALL = {'N': 1.0, 'NE': 1.0, 'NW': 1.0, 'E': .92, 'W': .92, 'SE': .66, 'SW': .66, 'S': .56}      # and lower: it never climbs past her knees there
    FIN_EVENTS = [(0, 'impact'), (1, 'vent_bursts'), (2, 'damage_pulse'), (9, 'fire_out'), (19, 'ground_clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow, 50 px ahead in the previews: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own steam field on heavy hits '
                '(GROUND steam, radius 42); the cracks here cool and the damp ground dries as that field takes over')
    BURST = (40, 38)
    NU = 12
    BU_EVENTS = [(0, 'impact'), (1, 'steam_jet'), (11, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no steam field; 40 px in front of her in the previews'
    VCR = ((-150, 30, 4), (-112, 40, 5), (-64, 34, 6), (-20, 46, 7), (24, 38, 8), (66, 44, 9), (108, 32, 10), (150, 40, 11))      # the vent's cracks: angle from the blow, length, seed
    BILL = ((-1.9, .70, .95, 1.00, 0.0), (-.6, .85, 1.10, .95, .3), (.5, .75, 1.20, 1.05, .1), (1.7, .90, .90, .90, .5), (2.7, .60, .80, .85, .8), (-2.8, .65, .75, .80, .9),
            (-1.2, .35, 1.45, .90, .6), (.9, .40, 1.55, .85, 1.0), (.1, .15, 1.85, .80, 1.4), (-.3, .95, .55, .75, .2), (2.2, 1.0, .50, .70, .4), (3.0, .30, 1.30, .70, 1.6))      # (angle, out, up, size, delay)

    def keep_off(s, st, d, at, grow=None):
        """outside N, NE, NW: nothing of a blow comes within GAP px of her outline (any pose she can have while it plays), its light included"""
        if d.name in GUARD: return st
        m = her_mask(d.name, at, grow or s.GAP)
        for lay in st.L.values(): lay.cut(m)
        if st.glow is not None: st.glow[m] = 0
        return st

    def bx(s, d): return (s.BSHIFT if steel('idle', d.body, 0)[0][0] > FX else -s.BSHIFT) if d.name in GUARD else 0

    def bu_aside(s, st, d):
        """N, NE, NW: a light hit's burst is drawn BSHIFT px to her sword-hand side of its anchor and keeps HEAD px clear of her"""
        o = s.bx(d)
        if not o: return st
        for lay in st.L.values(): lay.a[:] = np.roll(lay.a, o, axis=1)
        if st.glow is not None: st.glow[:] = np.roll(st.glow, o, axis=1)
        m = her_mask(d.name, s.BURST[0], s.HEAD)
        for lay in st.L.values(): lay.cut(m)
        if st.glow is not None: st.glow[m] = 0
        return st

    def ground(s, st, d, f, k, R=1.0, cracks=None, end=None):
        """the ground splits in a star of cracks round the vent; they glow white-yellow, then orange, red, and go dark; a dark damp patch spreads under the steam and dries"""
        end = end or s.NB; o = clamp((f + 1) / 2.5); heat = float(np.interp(f, (0, 1, 3, 7, 12, end - 3, end - 1), (1.25, 1.3, 1.15, .85, .5, .12, 0))); dry = clamp((f - (end - 10)) / 8)
        rho, th = polar(FX, FY, K); nz = .6 * wav(91, (_gx - FX + 99) / 11, (_gy - FY + 99) / 9) + .4 * wav(92, (_gx - FX + 99) / 5, (_gy - FY + 99) / 5); G = st.ground
        wet = clamp((f - .5) / 4) * R
        if wet > 0:
            dm = cv2.medianBlur((rho < (44 + 8 * nz) * k * wet).astype(np.uint8), 5).astype(bool); sc = cv2.medianBlur((rho < (15 + 4 * nz) * k * min(1, wet * 1.5)).astype(np.uint8), 5).astype(bool)
            G.alpha = .24 * (1 - dry); G.put(dm & ~sc, ffws_WET); G.alpha = .48 * (1 - dry); G.put(sc, ffws_GROUNDC[0]); G.alpha = 1.0
        ga = math.atan2(d.dy / K, d.dx); G.alpha = 1 - .85 * dry
        for a, L, sd in (cracks or s.VCR):
            ffws_crack(G, FX, FY, ga + math.radians(a), L * k * R * o, 2, sd, ffws_GROUNDC, heat * (1.0 if L > 36 else .85))
        G.alpha = 1.0
        if heat > .1: st.pool(FX, FY, 34 * k * R, (255, 110, 36), .20 * heat)

    def fire(s, st, d, b, k, n=5, tall=1.0):
        """b frames after the vent opened: tongues of fire shoot up out of it, lean away from her, tear off the ground and die"""
        g_ = float(np.interp(b, (0, .6, 1.5, 3, 4.5, 6, 8), (.45, .90, 1.0, .90, .62, .30, 0))) * tall
        if g_ <= .03: return
        L = []; ga = d.dx * .22
        for i, (dx, ln, wd, bend) in enumerate(((-2, 1.0, 13, .15), (-10, .58, 10, .55), (8, .70, 11, -.45), (-5, .80, 9, -.3), (13, .42, 8, -.6))[:n]):
            L.append((FX + dx * k, FY - 1 + (i % 2), -math.pi / 2 + ga + (dx / 26), 74 * k * ln * g_, wd * k * (.75 + .25 * g_), bend * .6, i * 1.7 + b * .4, 1.98 - .3 * max(0, b - 3) / 3, max(0, (b - 4) * .16), .10))
        G = licks8(b, 12, L, 23, .34, .18, .55); burn(st.impact, G, speck=6)

    CLUMPS = ((-2.1, .62, .95, 1.00, 0.0, 3), (-.35, .80, 1.30, .92, .25, 17), (1.25, .70, .85, .86, .15, 29), (2.75, .55, .55, .74, .45, 41))   # the cloud's billows: (angle, out, up, size, delay, seed)
    CAP = 60                                                                 # px the cloud climbs at most

    def column(s, d, b, k, n=None):
        """the steam of the vent b frames after it opened: three or four separate billows jet up out of the cracks, roll up and out with gaps between them,
        their edges break into small puffs; they climb (never past CAP px), tear and thin -> (thickness behind the fire, in front)"""
        Db, Df = ffws_Fog(), ffws_Fog(); sx, sy = d.dx * 1.2, d.dy * K * (1.1 if d.near else .5); tall = s.TALL[d.name]; cl = s.CLUMPS[:n] if n else s.CLUMPS
        for j, (a, so, su, sz, dl, sd) in enumerate(cl):
            t = b - dl
            if t <= 0: continue
            own = clamp(-(math.cos(a) * d.dx + math.sin(a) * d.dy) * 1.3) if d.name not in GUARD else 0      # what would roll at her stays short
            e = 1 - math.exp(-t / 1.8); up = min(s.CAP * k * tall, (4 + 36 * e * su + 1.4 * max(0, t - 4) * su) * k * tall); out = (3 + 20 * e * so + .6 * max(0, t - 4)) * k * (1 - .65 * own) * (1.2 - .2 * tall)
            x = FX + math.cos(a) * out + sx * t; y = FY + math.sin(a) * out * K * .6 - up + sy * t; sz_ = (3.4 + 6.8 * e) * sz * k * (1 + .03 * max(0, t - 4))
            jet = clamp(1 - t / 2.0); rx, ry = sz_ * (1.15 - .55 * jet), sz_ * (.85 + .55 * jet); thin = clamp((t - 4.5) / 7); amp = (1.05 - .75 * thin) * min(1, t / .5) * (1 - clamp((b - 12) / 4))
            hot = clamp(1.5 - t / 5.5) * clamp(1.35 - up / (70 * k)); front = math.sin(a) > -.2; D_ = Df if front else Db
            ffws_billow(D_, x, y, rx, ry, math.cos(a) * .25, amp, hot, sd, 6 if sz_ > 6 else 4, .35 * math.cos(a))
            ffws_lobe(D_, x - math.cos(a) * rx * .5, y + ry * .9, rx * .55, ry * .7, 0, amp * .55 * jet, hot)                              # the jet it came up on
            r = np.random.default_rng(sd + int(t * 2))                                                                                  # small puffs break off its edge and drift
            for i in range(4):
                th = r.uniform(-math.pi, .4); q = clamp((t - .8 - .3 * i) / 6)
                if q <= 0: continue
                dd = rx * (.95 + .9 * q); ffws_lobe(D_, x + math.cos(th) * dd + 2 * q * math.cos(a), y + math.sin(th) * dd * .8 - 4 * q, rx * (.30 - .1 * q), ry * (.30 - .1 * q), th, amp * .8 * (1 - q), hot * .5)
        if b < 9:                                                           # a low ring of steam runs out over the ground and stops
            rho = np.hypot(_gx - FX, (_gy - FY) / K); th = np.arctan2((_gy - FY) / K, _gx - FX); own = np.clip(-(np.cos(th) * d.dx + np.sin(th) * d.dy) * 1.3, 0, 1) if d.name not in GUARD else 0
            R_ = (10 + 44 * (1 - math.exp(-b / 2.0))) * k * (1 - .45 * own); wd = (3.0 + .9 * b) * k
            Dr = (np.exp(-((rho - R_) / wd) ** 2) * (1 - clamp((b - 2) / 6.5)) * (1 + .35 * wavp(64, th * 6, b * .3, 38, 8)) * 1.1).astype(np.float32); Dr = cv2.remap(Dr, _gx, np.float32(_gy + 2.0), cv2.INTER_LINEAR)
            Db.ring(Dr * (_gy < FY), clamp(1 - b / 6)); Df.ring(Dr * (_gy >= FY), clamp(1 - b / 6))
        return Db, Df

    def finisher(s, d, f):
        """0 the blade strikes: the ground splits in a star of white-hot cracks; 1-2 the vent bursts: fire shoots up through a jet of steam, a ring of steam runs over the ground;
        3-8 the steam rolls up and out, lit orange from below, the fire falls back; 9-15 it climbs, whitens, tears; 12-19 the cracks cool and breathe curls of steam, the damp ground dries"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); k = s.FIN_K[d.name]; b = f - .6
        s.ground(st, d, f, k)
        if f <= 1:                                                          # the white flash where the steel bites
            for rr, c in ((9, ffws_HEATC[2]), (5.5, ffws_HEATC[3])): st.impact.disc(FX, FY - 3, rr * k * (1.25 if f else 1), rr * k * .62, c)
        Db, Df = s.column(d, b, k); under = Db.under(Df) * max(0, 1.0 - .1 * max(0, b - 6))
        T = f * 1.0; amt = .85 + .08 * f; holes = .05 * max(0, f - 6)
        for D_, lay, sd in ((Db, st.back, 81), (Df, st.front, 91)):
            if D_.max() > .2: ffws_steam(lay, ffws_tear(D_, T, amt, holes, seed=sd, sc=.8), under, cut=.26, n=5, speck=10, nb=1.0, tone=-.10, self_sh=.40, warm=.30, rag=.40)
        s.fire(st, d, b, k); s.sparks(st, d, f, k); s.wisps(st, d, f - 11, k, s.NB - 11)
        w = float(np.interp(f, (0, 1, 3, 6, 10, 14), (.7, 1.0, .9, .6, .25, 0))); st.pool(FX, FY - 10 * k, (46 + 34 * w) * k, (255, 118, 40), .46 * w); st.pool(FX, FY - 6, 26 * k, (255, 190, 100), .26 * w)
        if st.glow is not None: st.glow *= (1 + .14 * wav(133, _gx / 8, _gy / 6 + f * .7)).astype(np.float32)[..., None]      # the fire's light flickers on the ground
        return s.keep_off(st, d, s.FIN_AT)

    def sparks(s, st, d, f, k, n=26, seed=31):
        """sparks and scalding spray fly up and out of the vent, never at her"""
        r = np.random.default_rng(seed); P = []
        for i in range(n):
            a = r.uniform(-math.pi, 0); v, vz, life, b = r.uniform(3, 8) * k, r.uniform(2, 5), r.uniform(5, 11), r.uniform(.3, 2.0); q = f - b
            if not 0 < q < life: continue
            ca, sa = math.cos(a), math.sin(a)
            if d.name in GUARD and ca * d.dx + sa * d.dy < -.2: ca, sa = -ca, sa
            D = (1 - .86 ** q) / .14; P.append((FX + ca * v * D, FY - 6 * k + sa * v * .7 * D - vz * q + .25 * q * q, ca * v * .8, sa * v * .6 - vz + .5 * q, q / life, 2 if i % 4 == 0 else 1))
        embers(st.debris, P)

    def wisps(s, st, d, T, k, n, spots=None, cnt=6):
        """curls of steam rise from the cooling cracks, lean, thin out and are gone"""
        if T < 0: return
        ga = math.atan2(d.dy / K, d.dx); spots = spots or [(FX + math.cos(ga + math.radians(a)) * L * .55 * k, FY + math.sin(ga + math.radians(a)) * L * .55 * k * K) for a, L, _ in s.VCR] + [(FX, FY)]
        D = ffws_Fog(); g = clamp(T / 2.5) * (1 - clamp((T - n + 3) / 3))
        for i, age, life, r in cyc(T, n + 4, cnt, (5, 7), 55):
            q = age / life; x, y = spots[(i * 3) % len(spots)]; sg = 1 if i % 2 else -1; a = g * math.sin(math.pi * min(1, (q + .05) ** .8)) ** .9
            for j in range(3):
                u = (j + .5) / 3; ffws_lobe(D, x + sg * (1.5 + 6 * q * u) + 1.4 * math.sin(q * 5 + j), y - 3 - (6 + 20 * q) * u - 5 * q, 1.5 + 1.5 * u + 1.2 * q, 3.0 + 2.2 * u + 2 * q, math.pi / 2 + sg * .3 * u, a * (1 - .4 * u))
        if D.max() > .25:
            D = ffws_tear(D, T, .6, sc=.7); Fm = _gy >= FY - 6; tmp = Lay(); ffws_steam(tmp, D, .45, cut=.30, n=3, soft=.5, speck=4)
            on = tmp.on(); st.front.a[on & Fm] = tmp.a[on & Fm]; st.back.a[on & ~Fm] = tmp.a[on & ~Fm]

    def burst(s, d, f):
        """a light hit: the ground cracks under the foe, a jet of scalding steam and a tongue of fire hiss out of it, the steam climbs and tears, the cracks cool"""
        st = Stage(); D0 = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D0, FY - d.dy * D0); k = .62; b = f - .5
        s.ground(st, d, f, k, R=.75, cracks=s.VCR[1::2], end=s.NU)
        if f == 0:
            for rr, c in ((6, ffws_HEATC[2]), (3.5, ffws_HEATC[3])): st.impact.disc(FX, FY - 3, rr, rr * .62, c)
        Db, Df = s.column(d, b * 1.15, k, n=3); under = Db.under(Df); fade = 1 - clamp((f - 7) / 4)
        for D_, lay, sd in ((Db, st.back, 83), (Df, st.front, 93)):
            if D_.max() > .2: ffws_steam(lay, ffws_tear(D_ * fade, f * 1.0, .8 + .08 * f, .06 * max(0, f - 5), seed=sd, sc=.8), under, cut=.26, n=4, speck=6, tone=-.10, self_sh=.40, warm=.30, rag=.40)
        s.fire(st, d, b * 1.3, k, n=3, tall=.8); s.sparks(st, d, f, k, 10, 37)
        w = float(np.interp(f, (0, 1, 3, 6, 9), (.6, .9, .6, .25, 0))); st.pool(FX, FY - 6, 40 * k + 14, (255, 118, 40), .40 * w)
        s.keep_off(st, d, D0); return s.bu_aside(st, d)

    # -------------------------------------------------------------------------------------------- what the game has to know
    def meta(s, anim, d, phase):
        m = Blaze.meta(s, anim, d, phase)
        if m.pop('carries_blade_fire', None): m['carries_blade_steam'] = True
        if phase == 'infuse': m['events'] = [(1, 'steel_heats'), (5, 'steam_bursts')]
        elif phase == 'expire': m['events'] = [(0, 'emission_stops'), (8, 'steam_gone')]
        o = s.bx(d)
        if o and phase in ('slash_1', 'slash_2') and 'events' in m:
            m['events'] = [(e[0], e[1], {**e[2], 'visual_offset_px': [o, 0]}) if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') == 'burst' else e for e in m['events']]
        if o and phase == 'burst':
            m['visual_offset_px'] = [o, 0]; m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[o, 0])
            m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) it is drawn {abs(o)} px to her sword-hand side of the anchor (visual_offset_px), at least {s.HEAD} px clear of her outline'
        return m


if __name__ != '__main__': module(Scald(), globals())
