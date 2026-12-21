"""FW - Steam on the sword (tier 2), and the kit of the steam swords (FWW, FFW, FEW subclass fwsw_Steam).
The steel glows orange-hot under a film of water that boils off it: small billows of steam rise off the blade, cool from peach to white and lilac and tear, a hot drop falls now and then.
Every swing tears a crescent of hot steam through the air (FW's forward steam: orange and cream at the blade, salmon and peach in its body, white and lilac where it trails),
a lip of scalding blue water rides along its lower edge, billows boil off its back, swell, rise and tear, and hot drops fly off it.
mayhem_weapon.gd bursts tier-2 swords on heavy hits only: the heavy third blow throws a ball of fire and boiling water at the foe, which bursts into a spiky cloud of steam
(orange inside, then peach, white), a ring of scalding water runs over the ground, drops fly, and a dark damp patch stays with curls of steam rising from it while it dries.
Only the steam is painted: no sword, no Kiana. Where the steel is in every frame of her sprites comes from FFF_sword (BLADE) and is handed on as the anchors sword_grip and sword_tip.
The billows are FW's own (FW.Cloud), the burst at the foe is the steam family's arrow burst (FW_bow, sb_*)."""
from fire8 import *
from E_sword import Sword as fwsw_Sword, module as fwsw_module, faceless as fwsw_faceless, silhouette as fwsw_sil, P_ as fwsw_P
from F_sword import Blaze as fwsw_Blaze
from FFF_sword import (T1 as fwsw_T1, T2 as fwsw_T2, T3 as fwsw_T3, TS as fwsw_TS, HIT as fwsw_HIT, SPRITE as fwsw_SPRITE, CLIP as fwsw_CLIP, GUARD as fwsw_GUARD,
                       steel as fwsw_steel, hidden as fwsw_hidden, mark as fwsw_mark, her_mask as fwsw_her, halves as fwsw_halves)
from FW import Cloud as fwsw_Cloud, HOT as fwsw_HOT, WARM as fwsw_WARM, COOL as fwsw_COOL, RIMS as fwsw_RIMS, CROSS as fwsw_CROSS
from WWW import AQ as fwsw_AQ, RIM as fwsw_WRIM, drop as fwsw_drop, flat as fwsw_flat
import FW_bow as fwsw_B
from FFW import Billows as fwsw_Billows
import functools as fwsw_ft

fwsw_PAL = [fwsw_RIMS[2], fwsw_COOL[2], fwsw_COOL[3], fwsw_COOL[4], fwsw_WARM[4], fwsw_WARM[3], fwsw_WARM[2], fwsw_HOT[2]]      # the crescent of steam: lilac rim -> white -> pale peach, peach -> salmon -> orange at the blade
fwsw_LIP = [fwsw_WRIM, fwsw_AQ[1], fwsw_AQ[2], fwsw_AQ[3], fwsw_AQ[4], fwsw_AQ[5], fwsw_AQ[6], fwsw_AQ[7]]                     # the scalding water under it
fwsw_GLOW = (255, 124, 40)
fwsw_GREY = fwsw_P('#4f5366', '#6f7385', '#9397a7', '#b7bac6', '#d9dbe2', '#f4f5f7')                   # the steam of the heavy blow: cool grey shadow -> white
fwsw_UNDER = fwsw_P('#8a5257', '#b1736a', '#d49580', '#ecb99c', '#fbdbc2')                             # warm peach underlight on its lower side
fwsw_SRIM = hx('#6c7187')
fwsw_GAP = 6                                                              # px all the steam keeps clear round her whole outline
fwsw_HEAD = 10                                                            # px a blow keeps clear round her seen from behind (N, NE, NW), where it stands aside to her sword hand
fwsw_JETS = ((-84, 1.00, 1), (-36, .92, -1), (-142, .90, 1), (-6, .80, -1), (-176, .78, 1))   # jets of the blast: (angle on screen, 0 right, -90 up; length; which way it curls)


def fwsw_grow(M, grow): return cv2.dilate(M.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 3, 2 * grow + 3))) > 0      # one px to spare


@fwsw_ft.lru_cache(maxsize=512)
def fwsw_round(anim, body, frames, grow=fwsw_GAP):
    """her outline in these sprite frames, grown by `grow` px, on a canvas centred on her feet"""
    M = np.zeros((H, W), bool)
    for i in frames: M |= fwsw_sil(anim, body, i)
    return fwsw_grow(M, grow)


@fwsw_ft.lru_cache(maxsize=64)
def fwsw_herat(dn, at, grow):
    """her whole outline in every sprite she shows while a blow `at` px ahead of her plays (attack, all of idle), grown by `grow` px, on the canvas of the blow"""
    d = Dir(dn); M = np.zeros((H, W), bool)
    for anim, n in (('attack', 6), ('idle', 4)):
        for i in range(n): M |= fwsw_sil(anim, d.body, i)
    return np.roll(np.roll(fwsw_grow(M, grow), int(round(-d.dy * at)), 0), int(round(-d.dx * at)), 1)


def fwsw_paint(C, lay, isle=4, cut=None):
    """torn grey-white steam: lit from above, cool grey in its folds, warm peach where its lower side catches the heat"""
    m = C.mask(isle)
    if cut is not None: m = m & ~cut
    if not m.any(): return m
    g = lambda a, s_: cv2.GaussianBlur(np.where(m, a, 0).astype(np.float32), (0, 0), s_) / (cv2.GaussianBlur(m.astype(np.float32), (0, 0), s_) + 1e-3)
    nx, ny, nz = g(C.nx, .8), g(C.ny, .8), g(C.nz, .8); nr = np.where(m, C.near, 0); ao = np.clip((nr - g(nr, 3.5)) * .05, -.32, .16)
    fold = np.zeros_like(m)                                                # where a nearer billow overlaps a farther one: a cool grey fold
    for dy_, dx_ in ((0, 1), (0, -1), (1, 0), (-1, 0)): fold |= np.roll(C.near, (dy_, dx_), (0, 1)) > C.near + 2.2
    ao = ao - .22 * (fold & m)
    L = -.46 * nx - .74 * ny + .10 * (nz - .6) + 1.6 * ao; t = np.clip(.62 + .56 * L, .03, .999)
    u = np.clip((ny + .28) * 1.6, 0, 1) * g(C.h, 1.6); w = m & (u > .36)
    lay.put(cv2.dilate(m.astype(np.uint8), fwsw_CROSS).astype(bool) & ~m & ~lay.on(), fwsw_SRIM)
    fwsw_flat(lay, m, t, fwsw_GREY, .6, 9, keep=m & ~w); fwsw_flat(lay, m, np.clip(.10 + .55 * t + .5 * (u - .36), .03, .999), fwsw_UNDER, .6, 9, keep=w); return m


fwsw_CORE = ((-9, -3, 10.0, 2.6), (9, -4, 9.0, 2.9), (0, -13, 10.5, 2.2), (-15, 4, 7.4, 3.4), (15, 3, 7.8, 3.3), (-2, 3, 8.6, 1.6), (4, -20, 7.0, 2.6))   # billows of the blow: (x, y from its middle, size, speed out)


def fwsw_blast(st, b, k=1.0, n=14, warm=1.0, seed=71, away=(0., 0.)):
    """the steam of the heavy blow, b frames after the water flashed. Big billows (each with smaller heads rolling over it) are thrown out of the blow and slow down,
    a low skirt rolls out over the ground, short jets of small billows shoot out, part and thin into wisps. All of it rises and grows, the heads roll; the lower sides glow
    warm peach while the heat lasts, the rest is grey-white with cool grey in the folds; then every billow tears (its heads drift apart, rise and shrink) and is gone after n frames.
    away = the way from her to the blow on the screen: nothing is thrown back toward her, the whole cloud leans away from her"""
    if b < 0: return
    Cb, Cf = fwsw_Billows(), fwsw_Billows(); heat = warm * clamp(1 - b / 7.5) ** .9; tau = 2.4; go = 1 - math.exp(-b / tau); grow = min(1, .40 + .60 * b / 1.4); cy = FY - 13 * k; ax, ay = away; cx = FX + ax * 6 * k; cy += ay * 4 * k
    def lump(x0, y0, ux, uy, v, R0, t0, rise, i, hot, low=False, heads=True):
        """one billow thrown out along (ux, uy) at v, slowing down; heads=False: a small billow of a jet, drawn out along its flight"""
        tear = clamp((b - t0) / max(1.5, n - 1.8 - t0)) ** .8
        if tear >= 1: return
        w = -(ux * ax + uy * ay)                                           # toward her: turned away from her and slowed
        if w > 0: ux, uy, v = ux + 2 * w * ax, uy + 2 * w * ay, v * (1 - .35 * w)
        R = R0 * k * grow * (1 + .07 * b ** .8); x = x0 + ux * v * k * tau * go; y = y0 + uy * v * k * tau * go - rise * k * (.6 * b + .085 * b * b); C = Cf if (low or y + R * .4 > FY - 1) else Cb
        if R * (1 - .62 * tear) < 1.2: return
        if heads: C.lump(x, y, R, .5 * (y - FY) + (2 if low else 0), heat * hot, 34, i * 1.9 + (.5 if i % 2 else -.5) * b, i, tear)
        else: C.add(x, y - 5 * tear * k, R * (1 - .7 * tear) * (1 + .6 * abs(ux)), R * (.9 - .6 * tear) * (1 + .5 * abs(uy)), .5 * (y - FY), heat * hot, 34)
    for i, (x, y, R0, v) in enumerate(fwsw_CORE):                          # the rolling core
        L = math.hypot(x, y) or 1; lump(cx + x * .35 * k, cy + y * .35 * k, x / L, y / L * .8, v, R0, 3.0 + .8 * (i % 4), 1.0 + .1 * (i % 3), i, .4 + .6 * clamp(y / 8 + .5))
    for j in range(5):                                                     # the skirt that rolls out over the ground
        a = j * 2 * math.pi / 5 + .3; lump(cx, FY - 4 * k + ay * 3 * k, math.cos(a), math.sin(a) * K, 4.4, (5.4, 4.6, 5.8, 5.0, 4.8)[j], 3.0 + j % 2, .22, 20 + j, 1.0, low=math.sin(a) > .2)
    for i, (ang, ln, cu) in enumerate(fwsw_JETS):                          # the jets: three small billows shot out in a row, the smallest fastest; they part and thin into wisps
        for q in range(3):
            u = q / 2; A = math.radians(ang) + cu * .07 * b * u; ux, uy = math.cos(A), math.sin(A) * .8
            lump(cx + ux * 10 * k, cy + uy * 10 * k, ux, uy, 17.0 * ln * (.45 + .55 * u), (5.0, 3.6, 2.4)[q] * (.8 + .2 * ln), 2.4 - .6 * q, .8 + .5 * u, 40 + i * 5 + q, .5 * (1 - u), heads=False)
    fwsw_paint(Cb, st.back, 3); fwsw_paint(Cf, st.front, 3)


def fwsw_curls(st, T, k=1.0, g=1.0, n=5, seed=55, spots=((-9, -2), (8, 3), (-1, -6), (13, -4), (-14, 4)), tall=20.):
    """thin curls of grey-white steam rise from the damp ground, sway, thin from below and are gone"""
    Cb, Cf = fwsw_Cloud(), fwsw_Cloud()
    for i, age, life, r in cyc(T, fwsw_B.NF, n, (12, 15.5), seed, None, None):
        q = age / life; x, y = FX + spots[i % len(spots)][0] * k, FY + spots[i % len(spots)][1] * k * K; sg = 1 if i % 2 else -1; b = (1.0, .8, 1.1)[i % 3] * g * k * math.sin(math.pi * min(1, (q + .04) ** .8)) ** .7
        if b < .3: continue
        C = Cb if y < FY else Cf; lo = 1 + tall * .45 * q ** 1.3 * k
        for j in range(3):
            h = lo + j * (4.0 + 2.4 * q) * b; R = (3.0 - .45 * j + .7 * q) * b
            if R >= 1.4: C.add(x + sg * (2.2 * math.sin(j * .95 + q * 5 + i) + 3.5 * q * j / 4), y - h, R, R * .86, .5 * (y - FY) + j * .2, 0.0, 34 + h)
    fwsw_paint(Cb, st.back, 4); fwsw_paint(Cf, st.front, 4)


def fwsw_merge(lay, tmp, cut=None):
    on = tmp.on()
    if cut is not None: on &= ~cut
    lay.a[on] = tmp.a[on]


class fwsw_Steam(fwsw_Blaze):
    ID, NAME, TIER = 'FW', 'Steam', 2
    NA = 12
    KA = .40
    KS = 1.0
    COAT = fwsw_P('#7d1f24', '#b8301c', '#e8562a', '#fb8a3c', '#ffbb63', '#ffe3a0')      # the steel glows orange-hot: dark -> light
    COLD = fwsw_P('#3a1a2a', '#5a2230', '#7d1f24', '#9a2a22', '#b8301c', '#d04a26')      # the same steel cooling
    EDGE = hx('#fff8dc')
    OUTL = hx('#4a1420')
    UPT = 4
    CW = 1.9
    GRAIN = (fwsw_AQ[4], fwsw_AQ[5], fwsw_AQ[6], fwsw_AQ[5])                     # hot drops
    LIGHT = (35, 10.0, 10, 4)                                                # crescent: radius, width, length of the hair, how many hairs
    HEAVY = (42, 13.5, 13, 5)
    SPINP = (37, 11.0, 11, 7)
    PAL = fwsw_PAL
    LIPC = fwsw_LIP
    LIPDROP = (2, 3)                                                         # px the water shows below the steam (light, heavy and spin)
    INNER = None
    SPIN2 = False
    HOT = 1.55                                                               # cream only at the blade, orange and salmon in the body, white where it trails
    SPARK = (0, 0)                                                           # no sparks: drops of scalding water instead
    PUFFS = (15, 19, 24)                                                     # billows the crescent breaks into as it tears: light swing, heavy one, spin
    PUFF = 1.0                                                               # their size
    NDROPS = (3, 5, 6)
    VENT = 1.0                                                               # how much steam the blade gives off
    WARMTH = 1.0                                                             # how hot the underside of the blow's steam glows
    _big = False
    _her = None                                                              # her outline (grown fwsw_GAP px) in the frame being drawn: no steam crosses it
    # the blow at the foe
    FIN_AT = 50
    NB = 16
    THROW = 2                                                                # frames the ball flies
    FIN_K = {'N': 1.08, 'NE': 1.08, 'NW': 1.08, 'E': 1.05, 'W': 1.05, 'SE': .90, 'SW': .90, 'S': .82}      # size of the burst: lower where it stands in front of her
    FIN_R = 32
    FIN_EVENTS = [(0, 'ball_thrown'), (2, 'impact'), (3, 'damage_pulse'), (9, 'steam_rises'), (15, 'ground_clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow, 50 px ahead in the previews: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32) and lays its own steam field there '
                '(GROUND steam, radius 24); the damp patch here dries as that field takes over. Frames 0-1: the ball flies from the blade to the foe')

    # -------------------------------------------------------------------------------------------- what the blade wears
    def vent(s, lay, T, N, g, t, k, body, n=None, seed=11, rel=None, stop=None, wind=(0., 0.), cut=None, lo=0.0, hi=1.0, rise=1.0):
        """small billows that boil off the hot steel, rise, swell, cool from peach to white and lilac and tear"""
        if k <= .05 or hi <= lo: return
        n = n if n is not None else int(round((3 + 2 * min(1.5, k)) * s.VENT)); C = fwsw_Cloud(); bx, by = t[0] - g[0], t[1] - g[1]; side = -1 if (g[0] + t[0]) / 2 < FX else 1
        for i, age, life, r in cyc(T, N, n, (5.0, 7.0), seed, rel, stop):
            q = age / life
            if q >= .96: continue
            sp = lo + (hi - lo) * ((i * .618 + r.uniform(0, .15)) % 1) ** .8; x0, y0 = g[0] + bx * sp, g[1] + by * sp; up = (2.0 + 11.0 * q ** .85) * (.65 + .35 * min(1.4, k)) * rise
            x = x0 + side * (.6 + 2.4 * q) + r.uniform(-1, 1) * 1.2 + 2.2 * math.sin(q * 4 + i) * q + wind[0] * 6 * q; y = y0 - up + wind[1] * 4 * q
            R = (1.3 + 2.3 * q ** .6) * (.75 + .25 * min(1.4, k)) * s.PUFF * (1 - .65 * clamp((q - .62) / .38))
            if R < 1.25: continue
            fwsw_B.sb_lump(C, x, y, R, -y * .05, .85 - 1.35 * q, 34, r.uniform(0, 6.3), i, 2)
        tmp = Lay(); fwsw_B.sb_paint(C, tmp, 3); fwsw_faceless(tmp, body); fwsw_merge(lay, tmp, cut if cut is not None else s._her)

    def blade(s, st, T, g, t, k, body, back, wind=(0., 0.), n=None, **kw):
        lay = st.cast_back if back else st.cast; s.coat(lay, g, t, s.CW * (.92 + .08 * min(1.5, k)), body=body, T=T, seed=3, seams=())
        s.vent(lay, T, s.NA, g, t, k, body, wind=wind)

    def idle_round(s, d): s._her = fwsw_round('idle', d.body, (0, 1, 2, 3))

    def aura(s, d, f):
        s.idle_round(d); st = Stage(); g, t = fwsw_steel('idle', d.body, 0); fwsw_mark(st, g, t); s.blade(st, f, g, t, s.KA / s.KS, d.body, False); s.drip(st.debris, f, g, t)
        s.glow(st, g, t, .12 + .015 * math.sin(2 * math.pi * f / s.NA)); return st

    def drip(s, lay, f, g, t):
        """the loop of the aura: one hot drop at a time falls off the steel, a new one every 4 frames"""
        for i in range(s.NA // 4):
            age = (f - 4 * i) % s.NA
            if age < 4: q = (.45, .72, .30)[i % 3]; x, y = lerp(g[0], t[0], q) + (i % 2) * .6 - .3, lerp(g[1], t[1], q) + 2 + .8 * age + .35 * age * age; lay.px(x, y, fwsw_AQ[4], 1, 2); lay.px(x, y, fwsw_AQ[6], 1, 1)

    def charge(s, d, f):
        """the blade drinks steam: billows spiral in from all sides and wind round the steel, the steel glows hotter and boils harder"""
        s.idle_round(d); st = Stage(); g, t = fwsw_steel('idle', d.body, 0); fwsw_mark(st, g, t); mx, my = lerp(g[0], t[0], .6), lerp(g[1], t[1], .6); Cb, Cf = fwsw_Cloud(), fwsw_Cloud()
        for i, age, life, r in cyc(f, s.NA, 9, (6, 8), 31):
            q = age / life; a = i * 2.399 + r.uniform(-.2, .2) + 1.6 * q; ro = (1 - q) ** 1.2 * r.uniform(18, 27) + 1.5; x, y = mx + math.cos(a) * ro, my + math.sin(a) * ro * .72
            R = (1.6 + 2.2 * math.sin(math.pi * min(1, q * 1.15)) ** .7) * s.PUFF
            if ro > 3 and q < .92 and R > 1.3: fwsw_B.sb_lump(Cb if math.sin(a) < -.25 else Cf, x, y, R, math.sin(a) * 4, -.3 + 1.2 * q, 34, a, i, 2)
        tb, tf = Lay(), Lay(); fwsw_B.sb_paint(Cb, tb, 3); fwsw_B.sb_paint(Cf, tf, 3); fwsw_faceless(tf, d.body); fwsw_merge(st.cast_back, tb, s._her); fwsw_merge(st.cast, tf, s._her)
        w = s.CW + .35 + .25 * math.sin(2 * math.pi * f / s.NA); s.coat(st.cast, g, t, w, body=d.body, seed=3, seams=(), glint=(f % 6) / 5)
        s.vent(st.cast, f, s.NA, g, t, 1.15, d.body, n=6); s.glow(st, g, t, .16 + .03 * math.sin(4 * math.pi * f / s.NA), 28); return st

    def infuse(s, d, f):
        """the steel heats from the grip to the point under a film of water, which boils off in a burst of steam; then it calms down to the carried steam"""
        st = Stage(); i = fwsw_SPRITE['infuse'][1][f]; s._her = fwsw_round('imbue_sword', d.body, (i,)); g, t = fwsw_steel('imbue_sword', d.body, i); fwsw_mark(st, g, t); bk = fwsw_hidden('imbue_sword', d.body, i); lay = st.cast_back if bk else st.cast
        low = fwsw_CLIP[d.body][0] in ('south', 'west') and 1 <= i <= 6; hi = clamp((f - 1) / 5) ** .8; w = float(np.interp(f, (0, 2, 6, 8, 11, 15), (1.2, 1.6, s.CW * 1.25, s.CW * 1.2, s.CW * 1.05, s.CW))) * (.8 if low else 1)
        if f >= 1: s.coat(lay, g, t, w, hi=max(.18, hi), body=d.body, T=f, seed=3, seams=(), glint=hi if f <= 7 else None)
        if 1 <= f <= 7:                                                    # where the heat reaches the water it boils off at once
            C = fwsw_Cloud(); x, y = lerp(g[0], t[0], hi), lerp(g[1], t[1], hi)
            for j in range(3): fwsw_B.sb_lump(C, x + (j - 1) * 2.5, y - 2 - 2 * j, (2.2 + .4 * j) * (.7 if low else 1), 0, .9 - .2 * j, 34, j * 2.1, j + f, 2)
            tmp = Lay(); fwsw_B.sb_paint(C, tmp, 3); fwsw_faceless(tmp, d.body); fwsw_merge(lay, tmp, s._her)
        if 6 <= f <= 12:                                                   # the whole film boils off in one burst, then it calms
            e = (f - 6) / 6; C = fwsw_Cloud(); r = np.random.default_rng(16)
            for j in range(7):
                sp = .12 + .13 * j; x0, y0 = lerp(g[0], t[0], sp), lerp(g[1], t[1], sp); R = (2.4 + 2.2 * e ** .6) * (1 - .8 * clamp((e - .6) / .4)) * (.7 if low else 1)
                if R > 1.3: fwsw_B.sb_lump(C, x0 + r.uniform(-2, 2) + (2 + 3 * e) * (1 if j % 2 else -1), y0 - (3 + 13 * e) * (.6 if low else 1), R, 0, .95 - 1.3 * e, 34, j * 1.3, j, 3 if R > 3.4 else 2)
            tmp = Lay(); fwsw_B.sb_paint(C, tmp, 3); fwsw_faceless(tmp, d.body); fwsw_merge(lay, tmp, s._her)
        if f >= 9: s.vent(lay, f * 31.25 / 50, s.NA, g, t, s.KA * clamp((f - 8) / 4), d.body)
        if f >= 8: s.drip(st.debris, f, g, t)
        s.glow(st, g, t, .06 + .12 * hi * clamp(1.2 - abs(f - 7) / 8), 22 + 10 * hi); return st

    def expire(s, d, f):
        """no more water comes: the last steam rises off the steel and tears, the glow cools from orange to dark red and goes out, a last thread of steam curls up"""
        s.idle_round(d); st = Stage(); g, t = fwsw_steel('idle', d.body, 0); fwsw_mark(st, g, t); k = (1, .95, .85, .72, .58, .44, .30, .16, 0, 0)[f]
        if k > 0:
            j = min(6, f); cols = (s.COLD[6 - j:] + s.COAT[:6 - j]) if j else s.COAT      # it cools a step every frame
            s.coat(st.cast, g, t, s.CW * (.75 + .25 * k), body=d.body, seed=3, seams=(), cols=cols, hi=1.0 if f < 5 else 1.0 - .12 * (f - 4))
        s.vent(st.cast, s.NA + f, s.NA, g, t, s.KA, d.body, stop=s.NA)
        if f >= 2:                                                         # a last thread of steam curls up off the point
            q = (f - 2) / 7; C = fwsw_Cloud(); x0, y0 = lerp(g[0], t[0], .78), lerp(g[1], t[1], .78) - 2
            for j in range(4):
                h = 2 + j * (3.4 + 2.2 * q) + 6 * q; R = (2.1 - .25 * j + .6 * q) * (1 - .75 * clamp((q - .55) / .45))
                if R > 1.2 and j >= int(q * 3): fwsw_B.sb_lump(C, x0 + 2.2 * math.sin(j * .9 + q * 4), y0 - h, R, 0, -.4, 34, j, j, 1)
            tmp = Lay(); fwsw_B.sb_paint(C, tmp, 3); fwsw_faceless(tmp, d.body); fwsw_merge(st.dissipate, tmp, s._her)
        if f < 5: s.drip(st.debris, f, g, t)
        s.glow(st, g, t, .13 * max(0, 1 - f / 6)); return st

    # -------------------------------------------------------------------------------------------- the swing
    def paint(s, st, sheets, d=None):
        """the steam, and under it a lip of scalding water that shows along its lower edge"""
        far, near, _ = sheets[-1]; dr = s.LIPDROP[1 if s._big else 0]
        fwsw_halves(st, (np.roll(far, dr, 0) * .9, np.roll(near, dr, 0) * .9, s.LIPC), *[(a, b, s.PAL) for a, b, _c in sheets], d=d)

    def near_her(s, x, y, pad=3):
        if s._her is None: return False
        xi, yi = int(round(x)), int(round(y)); return bool(s._her[max(0, yi - pad):yi + pad + 1, max(0, xi - pad):xi + pad + 1].any())

    def pose(s, d, phase, f):
        an, spr = fwsw_SPRITE[phase]; s._her = fwsw_round(an, d.body, (spr[min(f, len(spr) - 1)],))

    def sliced(s, d, phase, f):
        s._big = phase == 'slash_3'; s.pose(d, phase, f)
        try: return fwsw_Blaze.sliced(s, d, phase, f)
        finally: s._big = False

    def spun(s, d, f):
        s._big = True; s.pose(d, 'spin', f)
        try: return fwsw_Blaze.spun(s, d, f)
        finally: s._big = False

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        """where the crescent tears from its tail it turns into steam: billows swell out of it, rise, cool from salmon to white and lilac and tear before the part ends; hot drops fly off its edge"""
        if phase == 'spin': on, off, end = 67, 250, sum(fwsw_TS); sq = .64; n = s.PUFFS[2]; nd = s.NDROPS[2]; w = s.SPINP[1]; rate, den, grow = .15, 44, 1.2
        else:
            ms = {'slash_1': fwsw_T1, 'slash_2': fwsw_T2, 'slash_3': fwsw_T3}[phase]; h0, h1 = fwsw_HIT[phase]; on, off, end = sum(ms[:h0]), sum(ms[:h1]), sum(ms); sq = .68; n = s.PUFFS[int(big)]; nd = s.NDROPS[int(big)]
            w = (s.HEAVY if big else s.LIGHT)[1]; rate, den, grow = (.135, 42, .5) if big else (.155, 34, .5)
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(len(phase) * 5 + int(big)); Cb, Cf = fwsw_Cloud(), fwsw_Cloud(); h_ = FY - C[1]
        for i in range(n):
            u = (i + .5 + r.uniform(-.35, .35)) / n; ag = u / rate; tb = off + ag * den - 55 + r.uniform(-15, 15); vo = (-.35, .15, -.05, .30)[i % 4]; e = (now - tb) / 50; life = max(2.0, (end - 10 - tb) / 50); q = e / life
            if e < 0 or q >= 1: continue
            A = a0 + (a1 - a0) * u; Ru = (R + grow * min(6, ag)) * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) + w * vo + (1.5 + 3 * q) * s.PUFF; ca, sa = math.cos(A), math.sin(A)
            Ru += (5 + 7 * big) * q ** .8 * s.PUFF; x = C[0] + ca * Ru - sa * sg * .6 * q; y = C[1] + sa * Ru * sq - lerp(*lift, u) - (1 + 8 * q ** .8) * s.PUFF      # they roll out, away from her
            Rp = w * (.36, .48, .30, .42)[i % 4] * (1 + .80 * (1 - (1 - min(1, q * 1.5)) ** 2)) * s.PUFF * (1 - .8 * clamp((q - .55) / .45)) * r.uniform(.85, 1.15)
            if Rp < 1.6: continue
            fr = sa >= 0
            if d.near or d.away: fr = d.near if abs(x - FX) > 20 else fr
            fwsw_B.sb_lump(Cf if fr else Cb, x, y, Rp, sa * 6, .60 - 1.2 * q, 32, A * 3 + i, i * 3 + int(big), 3 if Rp > 3.6 else 2)
        tb_, tf_ = Lay(), Lay(); fwsw_B.sb_paint(Cb, tb_, 4); fwsw_B.sb_paint(Cf, tf_, 4); fwsw_merge(st.back, tb_, s._her); fwsw_merge(st.front, tf_, s._her)
        for i in range(nd):                                                # hot drops thrown off the edge
            u = .3 + .65 * (i + r.uniform(0, .8)) / nd; tb = on + (off - on) * u; e = (now - tb) / 50 - .4
            if e <= 0: continue
            A = a0 + (a1 - a0) * u; ca, sa = math.cos(A), math.sin(A); Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) + .45 * w; V = r.uniform(2.0, 3.2); vz = r.uniform(.6, 1.8); z0 = h_ + lerp(*lift, u); g_ = 1.9
            vx, vy = (-sa * sg * .55 + ca * .8) * V, (ca * sg * .55 + sa * .8) * V * sq; tl = (vz + math.sqrt(vz * vz + 2 * g_ * z0)) / g_; qq = min(e, tl); x, gy = C[0] + ca * Ru + vx * qq, C[1] + h_ + sa * Ru * sq + vy * qq; zz = max(0, z0 + vz * qq - g_ / 2 * qq * qq)
            if s.near_her(x, gy - zz): continue                                # nothing flies over her or within fwsw_GAP px of her
            if e < tl: fwsw_drop(st.at(gy), x, gy - zz, 1.1 * (1.15 if big else 1), vx, vy - vz + g_ * qq)
            elif e < tl + 2.5:
                b = e - tl
                for j in range(3): st.at(gy).px(x + (j - 1) * (1.2 + 1.8 * b), gy - 1 - max(0, 1.6 * b - .8 * b * b) * (1 + j % 2), (fwsw_AQ[5], fwsw_AQ[6], fwsw_AQ[7])[j], 1, 1)

    # -------------------------------------------------------------------------------------------- the blow at the foe
    ST_ASIDE = 30                                                               # px: seen from behind (N, NE, NW) the heavy blow is drawn this far to her sword-hand side of its anchor (meta visual_offset_px)
    ST_BASIDE = 26                                                              # the same for the bursts of the light hits (tier 3)

    def sw_ox(s, d, dist):
        """px a blow `dist` px ahead of her is drawn aside, to her sword hand: only seen from behind (N, NE, NW), where it would stand over her head"""
        if d.name not in fwsw_GUARD: return 0
        o = s.ST_ASIDE if dist == s.FIN_AT else s.ST_BASIDE if s.BURST and dist == s.BURST[0] else 0
        return o * (1 if fwsw_steel('idle', d.body, 0)[0][0] > FX else -1)

    def halo(s, st, d, dist):
        """E_sword.draw hands every heavy blow and burst here: seen from behind it moves aside to her sword hand (impact_center stays on the foe);
        then nothing of it but its light and shadow comes nearer her whole outline than fwsw_HEAD px (N, NE, NW) or fwsw_GAP px (the other directions)"""
        o = s.sw_ox(d, dist)
        if o:
            for lay in st.L.values(): lay.a[:] = np.roll(lay.a, o, axis=1)
            if st.glow is not None: st.glow[:] = np.roll(st.glow, o, axis=1)
        m = fwsw_herat(d.name, dist, fwsw_HEAD if d.name in fwsw_GUARD else fwsw_GAP)
        for n, lay in st.L.items():
            if n not in ('light', 'shadow'): lay.cut(m)
        if st.glow is not None: st.glow[m] = 0
        return st

    def ball(s, st, d, f, k, ox=0):
        """frames 0 .. THROW-1: the ball of fire and boiling water flies from the blade to the foe (to where the blow is drawn), steam streaming off its back"""
        at = s.FIN_AT; x0, y0 = FX - d.dx * at * .52 - ox, FY - d.dy * at * .52 - 21; x1, y1 = FX, FY - 12 * k; e = (f + 1) / (s.THROW + .2); x, y = lerp(x0, x1, e), lerp(y0, y1, e) - 7 * math.sin(math.pi * e)      # halo moves it all ox px: it starts at her blade
        C = fwsw_Cloud(); ux, uy = x1 - x0, y1 - y0; L = math.hypot(ux, uy) + 1e-6; ux, uy = ux / L, uy / L
        for j in range(5):
            b = (j + 1) * 4.2 * (.6 + .4 * e); R = (5.4 - .6 * j) * k
            fwsw_B.sb_lump(C, x - ux * b + (1 if j % 2 else -1) * 1.2, y - uy * b - .6 * j, R, -j, .95 - .28 * j, 34, j * 1.7, j + f * 5, 2)
        tmp = Lay(); fwsw_B.sb_paint(C, tmp, 3); fwsw_merge(st.projectile, tmp)
        fwsw_B.sb_orb(st.projectile, x, y, 7.5 * k, f, (ux, uy)); st.pool(x, y + 6, 30 * k, fwsw_GLOW, .34)

    def finisher(s, d, f):
        """frames 0-1: the ball flies; 2: it bursts white-hot; 3-8: a rolling mass of grey-white steam bursts out, peach underneath, jets shoot from it, a ring of scalding water runs over the ground, drops fly;
        9-15: the steam rises, rolls, thins into wisps, tears and is gone; the dark damp patch stays, curls of steam rise from it, it dries"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); k = s.FIN_K[d.name]; b = f - s.THROW
        if b < 0: s.ball(st, d, f, k, s.sw_ox(d, s.FIN_AT))
        else: s.burst_at(st, d, b, k, s.NB - s.THROW)
        return st                                                          # E_sword.draw hands it to halo: aside seen from behind, cut round her

    def burst_at(s, st, d, b, k, n):
        """b = frames since the ball struck; n = frames of the part left"""
        dry = clamp((b - (n - 6)) / 5); fwsw_B.sb_stain(st, clamp(.3 + b / 5) * k, dry, 24 * k); fwsw_B.sb_light(st, b, k * .85)
        if b < 2: fwsw_B.sb_flash(st.impact, FX, FY - 12 * k, (9, 6)[b] * k)
        fwsw_blast(st, b - .5, k, n, s.WARMTH, away=(d.dx, d.dy)); fwsw_B.sb_ring(st, b, k * .85); fwsw_B.sb_spray(st, b, 8, 61, k * .9, 12)
        if b >= 7: fwsw_curls(st, b - n - 2, g=clamp((b - 6) / 5) * (1 - dry), k=k)

    # -------------------------------------------------------------------------------------------- what the game has to know
    def meta(s, anim, d, phase):
        m = fwsw_Sword.meta(s, anim, d, phase)
        if m.pop('carries_blade_coat', None): m['carries_blade_steam'] = True
        if phase == 'infuse': m['events'] = [(1, 'steel_heats'), (6, 'steam_bursts')]
        elif phase == 'expire': m['events'] = [(0, 'emission_stops'), (8, 'steam_gone')]
        ox, bx = s.sw_ox(d, s.FIN_AT), (s.sw_ox(d, s.BURST[0]) if s.BURST else 0)
        if phase in ('finisher', 'burst') and (ox if phase == 'finisher' else bx):
            o = ox if phase == 'finisher' else bx; m['visual_offset_px'] = [o, 0]
            if 'ground_footprint' in m: m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[o, 0])
            m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) it is drawn {abs(o)} px to her sword-hand side of the anchor (visual_offset_px), at least {fwsw_HEAD} px clear of her outline, off her head line'
        elif phase in ('slash_1', 'slash_2', 'slash_3') and (ox or bx) and 'events' in m:
            m['events'] = [(e[0], e[1], {**e[2], 'visual_offset_px': [ox if e[2]['starts_part'] == 'finisher' else bx, 0]}) if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') in ('finisher', 'burst') else e for e in m['events']]
        return m


if __name__ != '__main__': fwsw_module(fwsw_Steam(), globals())
