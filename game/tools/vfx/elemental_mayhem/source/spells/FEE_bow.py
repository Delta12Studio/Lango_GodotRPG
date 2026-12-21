"""FEE bow - the Magma Boulder arrow (tier 3). While she draws, the arrow head becomes a point of black obsidian with molten seams; a drop of melt swells at its back and falls. On the release a bright cone
of fire bursts forward past the bow. The arrow flies as a glowing obsidian point that drags a short ribbon of liquid lava, a short torn fire and falling drops.
Where it strikes an enemy: a white break, the ground under him bursts into black basalt plates pushed apart by a few uneven fissures of liquid lava, a geyser of fire shoots up out of the
middle behind him and tears off into the air, burning chunks of basalt are thrown out on arcs, bounce and lie there; thin threads of smoke rise. The fissures stay, light runs out along them,
two of the chunks keep burning; then everything cools to black and the plates settle back into the ground.
Stone and melt (FEE), not a lava lake (FFE) and not stone teeth (FE). The game moves the arrow (260 px/s). Nothing here contains a bow or a character, and nothing knows how far it flies."""
from fire8 import *
from functools import lru_cache
from FFF_sword import faceless, fine
from sim import rotm, blob, segm, _gx, _gy
from core import YY, XX, ground, polar
import FFE as M
from FFE import LAVA, BAS6, NV, rock, Debris, med, grow1
from F_bow import (TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP, WARM, HOT_, fb_head, fb_core, fb_charge, fb_start, fb_burst, fb_crown, fb_spray, fb_rising, fb_wisps, fb_wall, fb_meta, fb_timeline,
                   NEXT, view)
from FF_bow import big, back, ff_flight, ff_fires
from FFF_bow import fff_release, fff_smoke
from FE_bow import FeCracks
from FFE_bow import lava

ID, NAME, TIER = 'FEE', 'Magma Boulder', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 20, 12, 16, 14
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}


# ------------------------------------------------------------------------------------------------ the obsidian point
def obsidian(lay, x, y, ux, uy, L=11.0, Wd=6.0, heat=1.0):
    """a point of black volcanic glass pointing along (ux, uy): a lit facet and a dark facet, a glassy ridge to the tip, a molten seam and a molten socket at its back"""
    l = math.hypot(ux, uy) + 1e-6; ux, uy = ux / l, uy / l; m = int(L) + 3; x0, y0 = int(round(x)) - m, int(round(y)) - m
    yy, xx = np.mgrid[0:2 * m + 1, 0:2 * m + 1].astype(np.float32); X, Y = xx + x0 - x, yy + y0 - y; a = X * ux + Y * uy; b = -X * uy + Y * ux
    A0, A1, ak = -.42 * L, .58 * L, -.08 * L; prof = np.clip(np.where(a < ak, .62 + .38 * (a - A0) / (ak - A0), (A1 - a) / (A1 - ak)), 0, 1); half = Wd / 2 * prof
    inn = med((a > A0) & (a < A1) & (np.abs(b) < half + .3))
    if not inn.any(): return
    lit = b * (uy - ux) > 0; lay.put(grow1(inn) & ~inn, NV, x0, y0); lay.put(inn, BAS6[1], x0, y0); lay.put(inn & lit, BAS6[3], x0, y0)
    lay.put(inn & (np.abs(b) < .75) & (a > ak) & (a < A1 - 1.2), BAS6[4], x0, y0); lay.put(inn & lit & (np.abs(b) < 1.6) & (a > A1 - 3.6) & (a < A1 - 1.6), BAS6[5], x0, y0)
    if heat > .2:
        lay.put(inn & (np.abs(b) < .8) & (a < ak + 1.5), LAVA[3 if heat > .7 else 1], x0, y0); lay.put(inn & (a < A0 + 1.7), LAVA[2 if heat > .7 else 1], x0, y0)
        if heat > .9: lay.put(inn & (np.abs(b) < .6) & (a < A0 + 3.2), LAVA[5], x0, y0)


def drop(T, N_, x, y, s=1.0):
    F = np.zeros((H, W), np.float32); q = (T % N_) / N_
    if q < .7: r = (1.0 + 1.4 * q / .7) * s; F = np.maximum(F, blob(x, y + 1 + r * .6, r, r * 1.25, .45) * 1.2)
    else: t = (q - .7) / .3; F = np.maximum(F, blob(x, y + 4 + 16 * t * t, 1.7 * s, 2.5 * s, .45) * (1.2 - .6 * t)); F = np.maximum(F, blob(x, y + 1, .9 * s, 1.2 * s, .45) * .9)
    return F


def charge(st, d, f):
    s = 1 - .35 * max(0, d.dy); g, t = fb_head(d, 10); lay = cast_layer(st, d); w = f / NC
    fb_charge(st, d, f, 1.0, 10, 3, 7, .18, 3, big, 8.0 * s)
    small = d.name == 'S'; L, Wd = (8.0, 5.0) if small else (11.0, 6.0); obsidian(lay, t[0] - 1.0 * d.dx, t[1] - 1.0 * d.dy, d.dx, d.dy, L, Wd, .95 + .2 * math.sin(2 * math.pi * w * 2))
    if not small: lava(lay, drop(f, NC, t[0] - d.dx * L * .45, t[1] - d.dy * L * .45 + 3, .85))
    st.pool(t[0], FY + 2 + d.dy * 6, 26, WARM, .12 * (1 + .18 * math.sin(2 * math.pi * w * 2)))


def release(st, d, f): fff_release(st, d, f, (14, 24, 27, 21, 13, 6, 0, 0), 7, .52)


def flight(st, d, f, off=(0, 0)):
    """the glowing obsidian point, a short ribbon of liquid lava right behind it, a short torn fire and falling drops"""
    T = f % N; F = Fly(d); x0, y0 = FX + off[0], FY - FLY + off[1]; h = F.at(7); x, y = x0 + h[0], y0 + h[1]; q = F.at(8); ux, uy = q[0] - h[0], q[1] - h[1]; l = math.hypot(ux, uy) + 1e-6; ux, uy = ux / l, uy / l
    ff_flight(st, d, f, off, 26, 3, 6.2, 7, 21, 10, 0, .26, 2.0, 1.3, 16, .30, None, DEEP, 1, 1.1, .12, .10)
    R = np.zeros((H, W), np.float32); px, py = -uy, ux                  # the lava ribbon: it sways a little and thins behind the point
    for i in range(5):
        e0, e1 = i / 5, (i + 1) / 5; s0, s1 = 1.6 * math.sin(2 * math.pi * (T / N * 2 - e0 * .8)) * e0, 1.6 * math.sin(2 * math.pi * (T / N * 2 - e1 * .8)) * e1
        R = np.maximum(R, segm(x - ux * (4 + 15 * e0) + px * s0, y - uy * (4 + 15 * e0) + py * s0, x - ux * (4 + 15 * e1) + px * s1, y - uy * (4 + 15 * e1) + py * s1, 3.0 * (1 - e0) + .6, 3.0 * (1 - e1) + .6) * (1.25 - .7 * e0))
    lava(st.trail, R)
    D = []
    for i, age, life, r in cyc(T, N, 4, (4, 6), 41): a_ = 9 + 4 * r.random(); D.append((x - ux * a_ - d.dx * STEP * age * .8, y - uy * a_ - d.dy * STEP * age * .8 + .6 * age * age, 0, 1, age / life, 2))
    embers(st.trail, D, (LAVA[5], LAVA[4], LAVA[3], LAVA[1]))
    obsidian(st.projectile, x, y, ux, uy, 12.0, 6.4, 1.1)


# ------------------------------------------------------------------------------------------------ the hit
FISS = ((-.75, 36, 6.0, 71, .45), (.65, 18, 4.2, 73, 0), (2.95, 28, 5.2, 79, .5), (-2.10, 12, 3.4, 83, 0))      # fissures of liquid lava: angle, length, width, seed, branch. Uneven, a gap at the front
CHUNKS = ((-2.75, 2.9, 3.6, 5.2), (-1.3, 2.0, 4.0, 4.6), (-.2, 3.1, 3.2, 5.4), (.75, 2.3, 2.9, 4.6), (2.15, 2.7, 3.4, 4.8))   # burning basalt thrown out: way, speed, upward speed, size
FOOT = ((-1.57, 6, 22, 7.0, -.05, 1), (-2.5, 12, 16, 6.0, -.5, 2), (-.6, 13, 18, 6.0, .45, 2), (2.6, 13, 12, 5.0, -.5, 3), (.5, 14, 13, 5.0, .55, 3))      # short tongues out of the fissure mouths
THREADS = ((11.0, -4, -74, .05, 1.0), (12.2, 7, -68, .13, 3.0))
CR = 20.0                                                              # radius of the broken plates


@lru_cache(None)
def _fiss(): return FeCracks(FISS)


@lru_cache(None)
def _chunks():
    D = Debris(1.25, .36)
    for i, (a, v, vz, s) in enumerate(CHUNKS): D.add(2, FX + math.cos(a) * 6, FY + math.sin(a) * 4, a, v, vz, s, 90 + i, 8, .5, 1.0, 1.0, 1.0, 16)
    return D


@lru_cache(None)
def _fires():
    """two of the chunks keep burning: small fires stand on them"""
    out = []
    for j, (q, hgt) in enumerate(((_chunks().S[2], 12.0), (_chunks().S[0], 10.0))): x, y = q['T'][59][:2]; out.append((x - FX, y - FY - q['size'] * 1.0, hgt, j * 3))
    return tuple(out)


def fissures(cv, reach, heat, glow, run=0.0, w=0.0):
    """the lava in the fissures: white-yellow in the middle, cooler out along them; `run` = light running outward, two beats per loop"""
    C = _fiss(); on = med((C.r < 1) & (C.sl < reach) & (C.w > .42)) | ((C.r < 1) & (C.sl < reach) & (C.w > .7))
    if not on.any(): return on
    cv.put(grow1(on) & ~on & (C.w > 1.15) & (C.sl < reach - 2), BAS6[0]); cv.put(on, BAS6[1])
    h = heat * np.clip(1 - C.rho / glow, 0, 1) ** .7 * (1.15 - .40 * C.r) + run * np.clip(1 - C.rho / (glow * 1.3), 0, 1) * (.5 + .5 * np.cos(C.sl / 4.5 - 2 * math.pi * w * 2))
    for lv, c in ((.10, 0), (.22, 1), (.38, 2), (.58, 3), (.82, 4), (1.10, 5), (1.35, 6)): cv.put(on & (h > lv), LAVA[c])
    return on


PLATES = ((2, 0, 12.0), (18, -5, 10.0), (-16, 2, 11.0), (6, 15, 8.5), (-6, -15, 9.5), (22, 10, 7.0), (-13, 15, 7.5), (13, -18, 6.5))   # plates of basalt: x, y on the ground (before the squash), size


@lru_cache(None)
def _cuts():
    """each plate is cut by six uneven straight edges: angular, never round"""
    r = np.random.default_rng(23); return [[(2 * math.pi * j / 6 + r.uniform(-.35, .35), r.uniform(.72, 1.12)) for j in range(6)] for _ in PLATES]


def plates(st, g, heat):
    """black basalt plates the ground broke into: angular, of uneven sizes, sand showing in the gaps between them, the fissures running through; lit top-left edges, a dark face under their front edge,
    lips glowing where the lava touches them. No closed rim"""
    if g < .05: return
    G = st.ground; C = _fiss(); n1 = M._TX[1][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]; n2 = M._TX[2][(_gy * 1.2).astype(int) & 255, (_gx * 1.1).astype(int) & 255]
    X = (XX - FX) / g + .9 * n1; Y = (YY - FY) / K / g + .9 * n2; D = np.stack([np.hypot(X - x, Y - y) for x, y, _ in PLATES]); o = np.partition(D, 1, 0); i = D.argmin(0); v = o[1] - o[0]
    pl = np.zeros((H, W), bool)
    for j, ((x, y, sz), cuts) in enumerate(zip(PLATES, _cuts())):
        m = (i == j) & (v > 2.2)
        for th, rr in cuts: m &= (X - x) * math.cos(th) + (Y - y) * math.sin(th) < sz * rr
        pl |= m
    gap = (C.r < 1.15) & (C.w > .42); pl = med(pl & ~gap)
    face = (np.roll(pl, 1, 0) | np.roll(pl, 2, 0)) & ~pl & ~gap; G.put(face, BAS6[0]); G.put(pl, BAS6[2])
    G.put(pl & (n1 < -.30), BAS6[1]); G.put(pl & ~np.roll(np.roll(pl, -1, 0), -1, 1), BAS6[1])
    G.put(pl & ~np.roll(np.roll(pl, 1, 0), 1, 1), BAS6[4]); G.put(pl & ~np.roll(pl, 1, 0) & ~np.roll(pl, 2, 0) & (XX < FX + 2), BAS6[5])
    if heat > .25: lip = pl & grow1(gap & (C.rho < 34)); G.put(lip, LAVA[2] if heat > .6 else LAVA[1])
    return pl


def chunks(st, f, heat=1.0, keep=1.0, fire=1.0, rest=False):
    """burning chunks of basalt on real arcs: fire trails off them while they fly; they bounce, roll out and lie glowing"""
    D = _chunks(); Fb, Ff = [], []
    for i, q in enumerate(D.S):
        if f < q['f']: continue
        n = min(59, f - q['f']); x, y, z, ph = q['T'][n]; s = q['size'] * keep; k = 1 - min(.55, z / 110)
        if s < 1.6: continue
        st.shade(x + 1, y + 1, s * 1.1 * k, s * .5 * k); lay = (st.back if y < FY - 2 else st.front) if rest else (st.back if y < FY - 2 else st.debris)
        x2, y2, z2, _ = q['T'][min(59, n + 1)]; vx, vy = x2 - x, (y2 - z2) - (y - z); sp = math.hypot(vx, vy)
        if fire > .05 and sp > .8 and n < 14:
            ang = math.atan2(-vy - 1.2, -vx); (Fb if lay is st.back else Ff).append((x, y - z - s * .5, ang, (8 + 2.0 * sp) * fire, s * .8, .3, i, 1.5, 0, .1))
        h = heat * clamp(1.2 - (f - q['f']) / q['burn']) + .35 * heat
        rock(lay, x, y - z - s * .55, s, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], BAS6, min(1.2, h), 1.0, 1.0, 11, 6, .20)
    for L_, lay in ((Fb, st.back), (Ff, st.debris)):
        if L_: big(lay, licks8(f, NI, L_, 51, .30, .25, .6))


SPLIT = ((-5, -.62, 19, 8.0, -.35), (1, .04, 24, 9.0, .12), (6, .58, 16, 7.0, .38))      # tongues splitting off the top of the burst: x, turn, length, width, bend
DROPS = ((-2.6, 32, 22, 3.6, 3.0, 6.0), (-.5, 36, 26, 3.8, 3.5, 6.5), (.45, 28, 18, 3.2, 5.0, 5.5), (2.4, 27, 20, 3.4, 4.5, 6.0))   # lava thrown out of it: way, px, arc, width, start, frames
LEAN = .12


def geyser(f):
    """a burst of fire out of the middle, about 26 px wide at its foot and leaning a little: a body with a torn uneven outline and streaks running up it, three tongues splitting off its top.
    It stands about six frames at full height, then tears off from below and rises away"""
    if not 1 <= f < 12: return None
    k = min(1, (f - .4) / 2.4) ** .7; Hh = 48 * k + 3 * max(0, f - 7); cut = 15 * max(0, f - 9); wm = 1 - .5 * clamp((f - 9) / 3.5)
    Y = FY - 3 - _gy; t = np.clip(Y / max(Hh, 1), 0, 1); X = _gx - FX - math.tan(LEAN) * Y - 1.4 * np.sin(Y / 12 + f * .9) * t
    n = wavp(17, X / 5, (Y - f * 10) / 8, 32, 32); s_ = wavp(18, X / 2.4, (Y - f * 15) / 12, 32, 32); hw = (13 - 6 * t ** 1.2) * wm * (1 + .22 * n)
    body = np.clip(1 - np.abs(X) / np.maximum(hw, .5), 0, 1) ** .7 * np.clip((Hh - Y) / 10, 0, 1) ** .6 * np.clip((Y - cut) / 7, 0, 1) * (Y > -2)
    G = body * (1.80 - .40 * t - .55 * clamp((f - 9) / 3.5) + .20 * s_)
    k2 = clamp((f - 1.4) / 2.2) * (1 - clamp((f - 10) / 2.5)); r = clamp((f - 10) / 2.5) * .8
    if k2 > .05:
        L = [(FX + dx + math.tan(LEAN) * (Hh - 8), FY - 3 - (Hh - 8), -math.pi / 2 + LEAN + da, ln * k2, w * wm, bd, i * 2.1, 1.6, r, .25) for i, (dx, da, ln, w, bd) in enumerate(SPLIT)]
        G = np.maximum(G, licks8(f, NI, L, 61, .28, .25, .85))
    return np.clip(G, 0, 2.0)


def drops(st, f, cool=0.0):
    """drops of lava thrown out of the burst on arcs; they splash, cool, shrink and are gone"""
    for i, (a, D, Hh, w, t0, tf) in enumerate(DROPS):
        p = (f - t0) / tf; x2, y2 = ground(FX, FY, D, a); P0 = (FX + 4 + (10 if math.cos(a) > 0 else -8), FY - 34); P1 = ((P0[0] + x2) / 2, min(P0[1], y2) - Hh)
        if .12 < p < 1: F = np.zeros((H, W), np.float32); M.slug(F, P0, P1, (x2, y2), max(.08, p - .25), p, w, 10, i); lava(st.debris if math.sin(a) > 0 else st.back, F)
        if p >= 1:
            k = clamp((f - t0 - tf) / 4) + cool; s_ = w * (1.2 - .3 * clamp(k)) * (1 - clamp((f - t0 - tf - 4) / 4))
            if s_ < .9: continue
            g = st.ground; g.disc(x2, y2, s_ * 1.3 + 1, s_ * .62 + 1, BAS6[0] if k > .5 else LAVA[0]); g.disc(x2, y2, s_ * 1.3, s_ * .62, LAVA[3] if k < .3 else LAVA[1] if k < .7 else BAS6[2])


def threads(f, spec, life=10.0):
    G = np.zeros((H, W), np.float32)
    for t0, x0, y0, lean, ph in spec:
        a = f - t0
        if not 0 <= a < life: continue
        k = a / life; L = 14 + 32 * k ** .6; s = min(1, a / 1.5 + .35) * (1 - k) ** .5; u0 = clamp(k * 1.25 - .25)
        for u in np.linspace(u0, 1, int(L * 1.3) + 2):
            y = FY + y0 - 1.3 * a - u * L; x = FX + x0 + lean * u * L + (1.5 + 3.0 * k) * u ** .9 * math.sin(2 * math.pi * (u * L / 32 - a * .09) + ph)
            w = (1.2 + 1.3 * math.sin(math.pi * min(1, u * 1.15)) ** .6) * (1 - .40 * k); G = np.maximum(G, np.clip(1.25 - np.hypot(_gx - x, _gy - y) / w, 0, 1) * s)
    return G


def vent(st, heat, r=1.0):
    if heat > .15 and r > .1: lava(st.ground, blob(FX + 2, FY - 1, 5 * r, 3.2 * r, .5) * (.3 + .45 * heat), False)


def impact(st, f):
    T = f - NI; heat = lerp(1.45, .72, clamp((f - 2) / 14)); g = 1 - (1 - clamp((f + .5) / 4)) ** 2
    M.stain(st, 28 * min(1, (f + 1) / 4), .36)
    fissures(st.ground, 40 * min(1, (f + .5) / 4) ** .8, heat, 26 + 8 * clamp(1 - f / 10), .25 * clamp(1 - f / 12), f / NF); plates(st, g, heat); vent(st, heat)
    if f < 5: big(st.impact, np.maximum(fb_burst(f, FX, FY - 14, (10, 16, 19, 16, 11)[f], (2.0, 2.0, 1.85, 1.55, 1.2)[f], 13, 5), fb_core(FX, FY - 14, (5, 3.6, 2.0, .1, .1)[f], 2.0)))
    Gy = geyser(f)
    if Gy is not None: big(st.back, Gy)
    drops(st, f)
    for fr_ in (False, True): big(st.front if fr_ else st.back, fb_crown(f, f, FOOT, 1, 2.4, (8, 13), 1.8, 23, front=fr_))
    chunks(st, f, 1.0, 1.0, clamp(1.2 - f / 13))
    if f >= 10: ff_fires(st, f - NI, NF, _fires(), .5 + .5 * clamp((f - 10) / 6), least=5)
    S = threads(f, THREADS, 7.5)
    if S.max() > .2: fff_smoke(st.dissipate, S, None, .16, .22, .38)
    fb_spray(st, f, 24, 67, (4, 9), (3, 6), 16, (6, 11))
    st.pool(FX, FY, 60, WARM, (.50, .56, .55, .52, .48, .45, .42, .39, .36, .33, .30, .28, .26, .24, .22, .21, .20, .20, .19, .19)[f]); st.pool(FX, FY - 2, 28, HOT_, (.40, .36, .30, .24, .19, .15, .12, .09, .06, .04, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0)[f])
    M.hush(st, .42)


def residue(st, f, end=False):
    k = (1 - (f + 1) / NE_) if end else 1.0; T = (NF + f) if end else f % NF; w = (T % NF) / NF; c = clamp(f / 8) if end else 0.0      # it cools to black first, then the plates settle
    heat = .72 * (1 - c) ** 1.3; b = .5 + .5 * math.sin(2 * math.pi * w * 2)
    M.stain(st, 28, .36 * (clamp(k * 1.5) if end else 1))
    if k > .02: fissures(st.ground, 40 * (clamp(k * 1.4) if end else 1), heat + .06 * b * (1 - c), 42, .28 * (1 - c), w)
    plates(st, clamp(k * 1.6) ** .6 if end else 1.0, heat); vent(st, heat, clamp(k * 1.5) if end else 1.0)
    chunks(st, 60, .62 * (1 - c), clamp(k * 1.25) ** .7 if end else 1.0, 0, True)
    fl = clamp(1 - f / 6) ** .8 if end else 1.0
    if fl > .05: ff_fires(st, T, NF, _fires(), fl, least=5)
    fb_rising(st, T, 6, 71, NF, NF if end else None, 22)
    if end and f >= 3: fb_wisps(st.dissipate, (f - 3) / 10.5, ((-22, -10, 0, 1.0), (20, -12, .1, .9), (3, -4, .2, .7)))
    if heat > .1: st.pool(FX, FY, 46, (255, 92, 24), (.20 + .05 * b) * min(1, heat * 1.5)); st.pool(FX, FY - 2, 24, (255, 140, 46), (.08 + .04 * b) * min(1, heat * 1.5))
    M.hush(st, .42)


def wall(st, d, f):
    """on a wall: a splash of fire, and lava runs down from the hit in three uneven runs"""
    fb_wall(st, d, f, 18, 12, 31, 2.0, 18, big, .44, NW_)
    F = np.zeros((H, W), np.float32)
    for i, (dx, w, sp, t0) in enumerate(((-5, 1.8, 1.2, 1.6), (0, 2.6, 2.1, 1.0), (6, 1.6, .8, 2.4))):
        q = clamp((f - t0) / 9); L = sp * 9 * q ** .8
        if L > 1: F = np.maximum(F, segm(FX + dx, FY - FLY, FX + dx + .4 * (i - 1), FY - FLY + L, w * (1 - .4 * q), w * .7 * (1 - .5 * q)) * (1.1 - .6 * q))
    lava(st.debris, F)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (charge if phase == 'charge' else release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        flight(st, d, f) if phase == 'arrow' else fb_start(st, d, f, flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); impact(st, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); wall(st, d, f)
    else: st.mark('impact_center', FX, FY); residue(st, f, phase == 'residue_end')
    from F_bow import fb_front
    fb_front(st, d, phase, f, 7)
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'geyser'), (2, 'chunks_thrown'), (8, 'smoke'), (10, 'small_fires')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'splash_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 38)


def timeline(anim, d):
    T = fb_timeline(d, NI, NF, NE_, 3200, 2750); T['moments'] = [250, 550, 750, 850, 1000, 1170, 1320, 1650, 2650]; return T
