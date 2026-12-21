"""IE - Ice Rock on the sword (tier 2), and the kit of the ice-earth swords (IEE, IIE, IEW, III, ILL subclass IceRock).
A private copy of the ice kit of I_sword (IerIce) in the glacier ice and the frosted slate of the approved IE: frost runs up the steel and freezes into a sheath of clear ice; frosted stones lock onto its back with ice crystals grown through them.
Every swing throws a crescent of clear ice, white teeth on its leading edge, frosted stones riding it that fly off, drop and break into grit and glints.
The heavy third blow (mayhem_weapon.gd bursts tier-2 swords on heavy hits only, radius 32, no field for IE): the ground under the foe flashes white and freezes, a disc of slate splits,
its wedges are levered up round a tall spire of ice that shoots up in the middle; frost runs out in a flower; the spire cracks and falls in slabs, the wedges sink, the frost thaws.
Where a blow lands behind her (N, NE, NW) its mass is drawn beside her on her sword-hand side, leaning outward, splinters thrown away from her, and nothing of it within 6 px of her outline (ier_place; the offset is in the meta).
Only the ice and stone are painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
import os, glob
from dirs import *
from E_sword import Sword, module, P_, _up
from E import facets, area_slab
from EEE import PEBS, turn
from III import TONE, INK, MIST, COLD, SHEET, fog, Blade, Chips, needle3, puffs, shoot
from III_bow import patchmap
from FFF_sword import steel
from IE import ROCK, RIME
from sim import tree, tidyq
from flame import wav
from PIL import Image
import cv2

WHITE = hx('#ffffff')
IER_NVY = hx('#0d0c24')


def ier_patch(st, reach, gone=0.0, R_=27., cols=SHEET):
    """III_bow's flower of frost round (FX, FY), any size and colour"""
    Tm, ve, lit_ = patchmap(float(R_)); on = tidyq(cv2.medianBlur((Tm < reach).astype(np.uint8), 3), 12, 10) > 0; lay = st.ground
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 7 * fog(23, 9, 2); on = on & (e > -7 + (e.max() + 7) * gone); on = tidyq(on.astype(np.uint8), 14, 10) > 0
    if not on.any(): return
    e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); q = np.where(e < 1.3, 0, np.where(e < 2.9, 1, 2)); q[(q == 2) & lit_ & (e > 4)] = 3; q[ve & (q > 0)] += 1
    for i, c in enumerate(cols): lay.put(on & (q == i), c)


@lru_cache(None)
def ier_cracks(sc=1.0, flip=False): return ier_mirror(ier_cracks(sc)) if flip else [tree(40 + i, (FX + 5 * sc * math.cos(a), FY + 5 * sc * math.sin(a) * K), (FX + l * sc * math.cos(a), FY + l * sc * math.sin(a) * K), jag=.16, forks=2, wob=0, depth=1) for i, (a, l) in enumerate(((.42, 24), (2.65, 23), (3.5, 24), (4.35, 19), (5.75, 25), (1.5, 15)))]


def ier_split(st, u, heal=0.0, hot=0.0, sc=1.0, hotc=None, flip=False):
    """III_bow's cracks through the frost, any size: dark, with a lit (or glowing) lip. flip: mirrored, for a blow that runs toward the left of the screen (the cracks run out along it)"""
    lay = st.ground; on = lay.on()
    for off, col in ((0, hx('#171430')), (1.4, (hotc or TONE[3]) if hot > .5 else TONE[2])):
        for T in ier_cracks(sc, flip):
            for P, rk in T:
                n = len(P)
                for i in range(min(n - 1, int(math.ceil((n - 1) * clamp(u * (1 if rk == 0 else 1.4) - (0 if rk == 0 else .5)))))):
                    w = (2.2, 1.2)[min(1, rk)] * sc ** .4 * (1 - .6 * i / n) * (1 - heal) - off
                    if w > .35: lay.line([tuple(P[i]), tuple(P[i + 1])], col, max(1, int(round(w))))
    lay.cut(~on)


@lru_cache(None)
def ier_crown(spec, seed, brk, tilt=0.0, push=0.0, sc=1.0):
    """the crystals of a heavy blow: (angle, distance, height, lean, born) -> blades that break into slabs at frame brk, and the chips thrown up.
    tilt: every crystal leans this much more (radians, + = right); push: their slabs and the chips are thrown this way (px per frame, + = right)"""
    B = []; r = np.random.default_rng(seed)
    for i, (a, d_, h, ln, t0) in enumerate(spec):
        c, s_ = math.cos(a), math.sin(a); x, y = FX + c * d_ * sc, FY + s_ * d_ * K * sc; h = h * sc; w = 2.0 + h * .09
        b = Blade(x, y, h, w, ln + tilt * (1.0 if abs(ln) < .1 else .6 + .4 * (ln * tilt > 0)), tip=.15 if h > 30 else .22, seed=600 + seed + i * 7, t0=t0, t1=brk + i % 3, tilt=.24 + .2 * s_, hit=1.16)
        b.shards(2 + (h > 26) + (h > 44), (1.4 * c * (push == 0) + push, 0), r, side=1.6 if push == 0 else .5, g=2.7, up=(0, 3), spin=.24, floor=(-3 + 3 * s_, 3 + 3 * s_)); B.append(b)
    p = (push * 1.6, -1.0 if push else 0)
    C = Chips(seed + 71).add(1, int(8 * sc), FX, FY, z=(4, 14), up=(3, 8), sp=(4, 8), size=(1.2, 2.2 * sc ** .5), g=2.2, spread=5 * sc, push=p).add(brk, int(5 * sc), FX, FY - 8, z=(10, 30 * sc), up=(1, 4), sp=(2, 5), size=(1.5, 2.6 * sc ** .5), g=2.2, spread=6 * sc, push=p)
    return B, C


# ------------------------------------------------------------------------------------------------ a blow that lands behind her (N, NE, NW): beside her, leaning out, and clear of her outline
IER_SHIFT = {'N': 28, 'NE': 14, 'NW': 14}                               # px the mass of the blow moves to her sword-hand side


@lru_cache(None)
def ier_body(body, grow=6):
    """her outline in every picture of the swings, the spin and of standing, grown by grow px (68 x 68 sprite, feet at 34, 56)"""
    U = np.zeros((68, 68), bool); kd = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kiana')
    for an in ('attack', 'idle', 'spin'):
        for p in glob.glob(os.path.join(kd, an, body, '*.png')): U |= np.array(Image.open(p).convert('RGBA'))[..., 3] > 0
    return cv2.dilate(U.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) > 0


def ier_mirror(C): return [[([(2 * FX - p[0], p[1]) for p in P], k) for P, k in T] for T in C]      # a set of crack trees, mirrored about her feet


def ier_side(d): g, _ = steel('idle', d.body, 0); return 1 if g[0] >= FX else -1          # her sword hand: right (+1) or left (-1) on the screen
def ier_offset(d): return ier_side(d) * IER_SHIFT.get(d.name, 0)
def ier_lean(d): return (.30 * ier_side(d), 1.8 * ier_side(d)) if d.name in IER_SHIFT else (0.0, 0.0)      # (tilt, push) of the crystals of a blow behind her


def ier_place(st, d, at, keep=('ground', 'shadow', 'light', 'residue'), every=False):
    """a blow behind her: all of it moves to her sword-hand side (ier_offset), then no upright pixel stays within 6 px of her outline; her feet stand at the preview distance at.
    every: the outline is kept clear in every direction (a big blow whose spikes and mist would reach her)"""
    if d.name not in IER_SHIFT and not every: return
    dx = ier_offset(d)
    for lay in st.L.values():
        lay.a = np.roll(lay.a, dx, 1)
        if dx > 0: lay.a[:, :dx] = 0
        elif dx < 0: lay.a[:, dx:] = 0
    U = ier_body(d.body); x0, y0 = int(round(FX - d.dx * at)) - 34, int(round(FY - d.dy * at)) - 56; M = np.zeros((H, W), bool); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + 68), min(H, y0 + 68)
    if X1 > X0 and Y1 > Y0: M[Y0:Y1, X0:X1] = U[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    for n, lay in st.L.items():
        if n not in keep: lay.a[M] = 0


def ier_key(c): return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])
def ier_keys(a): a = a.astype(np.int32); return (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]


class IerIce(Sword):
    """a private copy of the ice kit of I_sword (as approved): the sheath, the crescent of clear ice, its splinters and frost. Copied so later work on I_sword cannot change these swords"""
    ID, NAME, TIER = 'I', 'Ice', 1
    TN = TONE                                                               # 8 tones: deep shadow -> white
    COAT = [TONE[1], TONE[2], TONE[3], TONE[4], TONE[5], TONE[6]]
    UPT = 3
    OUTL = INK
    EDGE = WHITE
    SEAM = (TONE[3], TONE[4], TONE[5], TONE[6], WHITE)                      # the facet lines that flash
    BAND = [TONE[1], TONE[2], TONE[3], TONE[4], TONE[5], TONE[6], WHITE]
    BLV = (.05, .17, .30, .45, .60, .76, .90)
    RIM = INK
    UNDER = [TONE[0], TONE[1]]
    DROP = 2
    TEETH = .36
    RIDE = None
    GRAIN = (TONE[5], TONE[6], WHITE, TONE[4])
    STREAM = (TONE[1], TONE[4], TONE[5], WHITE)
    LIGHT = (35, 13.0, 2, (2.0, 2.6), 5)
    HEAVY = (44, 18.0, 4, (2.2, 3.0), 29)
    SPIN = (38, 15.0, 4, (2.0, 2.6))
    CW = 2.9
    DUST, DUSTALL = 0.0, True
    DUSTC = tuple(MIST)
    CLEAR = .74                                                             # how solid the clear planes of the ice are (the edges and lines stay solid)
    FACET = 12.0                                                            # px along the crescent per facet
    SLANT = 1.0                                                             # how much the facet lines lean
    DEEP = 1.10                                                             # tone ** DEEP: bluer planes, white only at the edge
    BARBS = ((.42, 3.2), (.70, 2.6))                                        # little barbs on the back of the sheath: where, how long

    # -------------------------------------------------------------------------------------------- the sheath
    def dress(s, tmp, g, t, w, T, hi):
        """barbs on its back, the clear planes see-through, a sparkle that comes and goes"""
        bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
        on = tmp.on()
        if Lb >= 9:
            ux, uy = bx / Lb, by / Lb; nx, ny = _up(ux, uy)
            for q, L in s.BARBS:
                if q < hi - .08:
                    x, y = g[0] + ux * Lb * q + nx * w * .8, g[1] + uy * Lb * q + ny * w * .8; ex, ey = x + (nx * .8 + ux * .6) * L, y + (ny * .8 + uy * .6) * L; B = Lay()
                    facets(B, [([(x - ux * 1.6, y - uy * 1.6), (ex, ey), (x + ux * 1.6, y + uy * 1.6)], s.COAT, 4)], outline=s.OUTL); m = B.on() & ~on; tmp.a[m] = B.a[m]
        ky = ier_keys(tmp.a[..., :3]); clear = tmp.on() & np.isin(ky, [ier_key(c) for c in s.COAT[1:4]]); tmp.a[..., 3][clear] = int(255 * (s.CLEAR + .12))
        if Lb >= 5:
            k = (0, 1, 2, 1, 0, 0)[int(T) % 6]; q = .62 if (int(T) // 6) % 2 == 0 else .38
            if k and q < hi: x, y = g[0] + bx * q, g[1] + by * q - 1; tmp.px(x - k, y, WHITE, 2 * k + 1, 1); tmp.px(x, y - k, WHITE, 1, 2 * k + 1)

    # -------------------------------------------------------------------------------------------- the crescent of ice
    def outer(s, seed, u, Ln, teeth):
        """sharp teeth: a zigzag edge"""
        z = u * Ln / 5.5 + seed * .37; tri = 1 - np.abs(2 * (z - np.floor(z)) - 1); return .24 + teeth * (.25 + .75 * tri ** 1.6) * (.75 + .25 * np.clip(.5 + .5 * wav(seed, u * Ln / 9, 3.0), 0, 1))

    GAP = 0.0                                                               # gaps between the facets (II: separate plates)

    def retone(s, h, keep, u, v, t, Ln, seed, T, age, e):
        """flat facets along the crescent, each a little lighter or darker, white lines between them"""
        h = np.where(keep, np.clip(h + .06 * age ** 1.35, .07, 1.1) ** s.DEEP, 0); z = (u * Ln + 5.0 * (v + 1) * s.SLANT) / s.FACET + seed * .61 + .35 * np.sin(u * Ln / 13 + seed); ix = np.floor(z); fr = z - ix; sh = np.sin(ix * 12.9898 + seed) * 43758.5453; sh = (sh - np.floor(sh)) - .5
        h = np.where(keep, h + .16 * sh * (v < e - .22), h); line = keep & (fr < 1.1 / s.FACET) & (v < e - .2) & (v > -.80) & (t > .12) & (np.cos(ix * 2.3 + seed) > -.35)
        h = np.where(line, np.maximum(h, .80), h)
        return np.where(keep & (fr > 1 - s.GAP) & (t > .1) & (v < e - .05), 0, h) if s.GAP else h

    def gloss(s, tmp, G, T):
        """the clear planes are see-through; the leading edge, the facet lines, the trailing edge and the outline stay solid"""
        ky = ier_keys(tmp.a[..., :3]); body = tmp.on() & (ky != ier_key(s.RIM)); ul = np.roll(np.roll(body, 1, 0), 1, 1); lit = body & ~ul & np.isin(ky, [ier_key(c) for c in s.BAND[1:5]])
        tmp.a[..., :3][lit] = s.TN[5]                                           # the edges that face the light (upper left) catch it
        ky = ier_keys(tmp.a[..., :3]); clear = tmp.on() & np.isin(ky, [ier_key(c) for c in s.BAND[1:5]]); tmp.a[..., 3][clear] = int(255 * s.CLEAR)

    def halves(s, st, *sheets, d=None, speck=6, T=0.0):
        """as the kit, but a crumb of a few pixels the split leaves on one side goes to the other with the rest of the ice"""
        b0, f0 = st.back.a.copy(), st.front.a.copy(); Sword.halves(s, st, *sheets, d=d, speck=speck, T=T)
        for A, B, a0 in ((st.back, st.front, b0), (st.front, st.back, f0)):
            new = (A.a != a0).any(-1)
            if 0 < new.sum() < 8 and ((B.a != (f0 if B is st.front else b0)).any(-1)).sum() > 0: B.a[new] = A.a[new]; A.a[new] = a0[new]

    def shower(s, st, arc, C, R, lift, sq, head, age, n, seed, root=.72):
        """frost that falls out of the crescent once it breaks up: light glints that the cold air carries a little to the side as they fall"""
        if age <= 0: return
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); r = np.random.default_rng(seed); h0 = FY - C[1]
        for i in range(n):
            u = r.uniform(.05, head); A = a0 + (a1 - a0) * u; Ru = R * (root + (1 - root) * math.sin(min(1, u / .34) * math.pi / 2)) + r.uniform(-3, 2); b = r.uniform(0, 1.2); e = age - b
            if not 0 < e < 4.5: continue
            x, gy = C[0] + math.cos(A) * Ru + r.uniform(-1, 1) * e + .45 * e, C[1] + h0 + math.sin(A) * Ru * sq; zz = h0 + lerp(*lift, u) - (.7 * e + .45 * e * e) * 2.2
            if zz > 0: L = st.at(gy); L.px(x, gy - zz, s.GRAIN[i % 4], 1, 1); (e < 2.5) and L.px(x + 1, gy - zz + 1, s.TN[4], 1, 1)      # a glint and the slant of its fall

    def ride(s, lay, x, y, sz, k, th):
        """a splinter of ice riding the crescent, turning"""
        s.shard(lay, x, y - sz * .4, sz * 1.25, th * 1.3 + k * .9, k)

    def shard(s, lay, x, y, L, a, k):
        """a crisp splinter: two planes, a white lit edge, an ink outline; it turns as it flies"""
        ca, sa = math.cos(a), math.sin(a); w = L * (.42 + .12 * (k % 3)); P = [(x + ca * L, y + sa * L), (x - sa * w, y + ca * w), (x - ca * L * .7, y - sa * L * .7), (x + sa * w, y - ca * w)]
        up_, dn_ = (P[0], P[3], P[2]), (P[0], P[1], P[2])
        if (P[1][1] < P[3][1]): up_, dn_ = dn_, up_
        B = Lay(); facets(B, [(list(up_), s.COAT, 4), (list(dn_), s.COAT, 2)], outline=s.OUTL); m = B.on(); lay.a[m] = B.a[m]

    def crumble(s, L, x, gy, zz, e, i):
        """a splinter hits the ground and shatters into glints that spring apart"""
        if e > 2.6: return
        for j in range(4):
            b = j * 1.57 + i * .7; hz = max(0, (1.5 + .5 * (j % 2)) * e - .8 * e * e); L.px(x + math.cos(b) * (1.0 + 1.8 * e), gy - 1 - hz + math.sin(b) * .7 * e, (WHITE, s.TN[5], s.TN[6], s.TN[4])[j], 1, 1)

    def kick(s, st, x0, y0, q, j):
        """where a stream of frost leaves the ground: a puff of rime"""
        st.ground.alpha = .7; st.ground.px(x0 - 1, y0, s.TN[5], 3, 1); st.ground.alpha = 1.0; st.debris.px(x0 + (1 if j % 2 else -2), y0 - 1 - 2 * q, WHITE, 1, 1)

    def piece(s, L, x, y, sz, j, th):
        """a splinter of the broken sheath"""
        s.shard(L, x, y - sz * .3, sz * 1.1, th * 1.3 + j, j)

    # -------------------------------------------------------------------------------------------- the heavy blow: I's own hit, then the frost thaws


class IceRock(IerIce):
    ID, NAME, TIER = 'IE', 'Ice Rock', 2
    STONE = ROCK                                                            # frosted slate, dark -> light
    FROST = RIME[3]
    CW = 3.4
    LIGHT = (37, 15.0, 3, (2.8, 3.6), 5)
    HEAVY = (46, 20.0, 5, (3.2, 4.4), 29)
    SPIN = (40, 17.0, 4, (2.8, 3.6))
    DROP = 3
    TEETH = .40
    BARBS = ((.56, 3.4), (.86, 2.6))
    LUMPS = ((.34, .72, .95), (.70, .62, .78))                              # frosted stones on the back of the sheath: place along it, how far out, size (x the sheath width)
    ROCKY = (1, 0, 1, 0, 1, 1, 0, 1)                                        # which riders (k) are stones; the rest are splinters of ice

    # -------------------------------------------------------------------------------------------- stones
    def stone(s, lay, x, y, sz, th, k, ice=True):
        """a frosted stone: slate, rime on its lit top, an ice crystal grown through it"""
        PEBS[(k * 3 + 1) % 8].draw(lay, x, y, sz, turn(1, .3, th), cols=s.STONE, outline=s.OUTL)
        lay.px(x - sz * .45, y - sz * .6, s.FROST, 2, 1); lay.px(x + sz * .1, y - sz * .75, WHITE, 1, 1)
        if ice and sz >= 2.2: a = -1.05 + .35 * math.sin(th * 1.7); L = sz * .95; s.shard(lay, x + math.cos(a) * L * .55, y + math.sin(a) * L * .55, L, a, k)

    def dress(s, tmp, g, t, w, T, hi):
        """the ice sheath of the kit, and frosted stones locked onto its back"""
        IerIce.dress(s, tmp, g, t, w, T, hi); bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
        if Lb < 9: return
        ux, uy = bx / Lb, by / Lb; nx, ny = _up(ux, uy)
        for k, (q, o, sz) in enumerate(s.LUMPS):
            if q < hi - .04: s.stone(tmp, g[0] + ux * Lb * q + nx * w * o, g[1] + uy * Lb * q + ny * w * o, w * sz, k * 1.7 + .4, k, ice=False)

    def ride(s, lay, x, y, sz, k, th):
        if s.ROCKY[k % 8]: s.stone(lay, x, y, sz * 1.15, th, k)
        else: IerIce.ride(s, lay, x, y, sz, k, th)

    def crumble(s, L, x, gy, zz, e, i):
        """a stone or splinter hits the ground: grit and glints spring apart"""
        if e > 2.8: return
        for j in range(5):
            b = j * 1.26 + i * .7; hz = max(0, (1.5 + .5 * (j % 2)) * e - .8 * e * e); L.px(x + math.cos(b) * (1.0 + 1.8 * e), gy - 1 - hz + math.sin(b) * .7 * e, (s.STONE[3], WHITE, s.STONE[4], s.TN[5], s.STONE[2])[j], 1 + (j == 0 and e < 1.2), 1)

    def piece(s, L, x, y, sz, j, th):
        if j % 3 == 1: s.stone(L, x, y - sz * .2, sz * 1.05, th, j, ice=False)
        else: IerIce.piece(s, L, x, y, sz, j, th)

    # -------------------------------------------------------------------------------------------- the heavy blow
    NB = 16
    FIN_R = 32
    BREAK = 10
    CROWN = ((-1.57, 1, 46, .0, 1), (-2.55, 7, 24, -.34, 2), (-.55, 7, 20, .36, 2), (2.3, 6, 13, -.22, 3), (.85, 6, 12, .26, 3))
    WEDGES = ((-150, 14, 12, 5.0, 61, .62), (-95, 15, 14, 5.6, 62, .58), (-40, 14, 12, 5.0, 63, .62), (20, 15, 13, 5.4, 64, .58), (80, 14, 11, 4.8, 65, .64), (140, 15, 12, 5.2, 66, .60))
    RISE = (0, .2, .4, .1, .3, .5)
    DISC = 13.0
    FIN_EVENTS = [(0, 'impact'), (2, 'wedges_up'), (10, 'spire_breaks'), (15, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32); IE lays no ground field, so the frost thaws here'

    def crown(s, d): t, p = ier_lean(d); return ier_crown(s.CROWN, 7, s.BREAK, t, p)

    def wedges(s, st, d, f, items, cols=None, sc=1.0, sink=None):
        """the disc splits and its wedges are levered up round the middle, tops leaning out; they stand, then sink back"""
        g = math.degrees(math.atan2(d.dy / K, d.dx)); sink = s.BREAK + 1 if sink is None else sink
        for j, (a, r, h, hw, sd, lean) in enumerate(s.WEDGES):
            e = f - 1 - s.RISE[j % len(s.RISE)] * 2; a = a + g
            if e < 0: continue
            up = float(np.interp(e, (0, 1, 2, 3), (.30, 1.12, .96, 1.0))) * (1 - clamp((f - sink - .4 * (j % 3)) / 4.0) ** 1.3)
            if up > .05: items.append((FY + math.sin(math.radians(a)) * r * sc * K, lambda a=a, r=r, h=h, hw=hw, sd=sd, ln=lean * min(1, .45 + e * .55), up=up: area_slab(st, st.back if math.sin(math.radians(a)) < 0 else st.front, a, r * sc, h * sc, hw * sc, sd, ln, up, cols=cols or s.STONE)))

    def disc(s, st, f, sc=1.0):
        """the slate disc the wedges come out of: a dark bowl with a lit rim, it fills with frost as they sink"""
        if f < 1: return
        k = clamp((f - s.BREAK - 1) / 4.5); R = s.DISC * sc * min(1, .55 + .25 * f) * (1 - .35 * k)
        if R < 2 or k >= 1: return
        G = st.ground; G.disc(FX, FY + .5, R + 1.4, (R + 1.4) * K, s.STONE[4]); G.disc(FX, FY + .5, R, R * K, s.STONE[1]); G.disc(FX + 1, FY + 1, R * .72, R * .72 * K, s.STONE[0])
        if k > 0: G.alpha = .9; G.disc(FX, FY + .5, R * (.3 + .7 * k), R * (.3 + .7 * k) * K, s.TN[5]); G.alpha = 1.0

    def spires(s, st, f, items, B, n=None):
        n = s.NB if n is None else n
        for b in B:
            a = f - b.t0; k = f - b.t1
            if a < 0: continue
            if k >= 0 and b.frag:
                for q in b.frag:
                    ld = b.landed(q); sc = clamp(1 - (k - ld) / 4.0) * min(1, (n - f) / 4)
                    if sc > .28 and k <= ld + 4: gy, z, one = b.frag_at(q, k, sc, up=2 if k == 0 else 1 if k == 1 else 0); items.append((gy, lambda one=one, gy=gy: one(st.at(gy))))
                continue
            g = shoot(a, b.hit) if k < 0 else 1 - clamp((k + 1) / 4.0) ** 1.5; up = (3, 2, 1)[a] if a < 3 else 1 if k == -1 else 0
            if g > .06: items.append((b.y, lambda b=b, g=g, up=up, k=k: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, up, crack=clamp((k + 4) / 3) if -3 <= k < 0 and b.w > 3 else None))))

    def snow(s, st, f, items, k=1.0, seed=500, d=None):
        """snow thrown out low in all directions, a second cloud when the crystals fall (a blow behind her: little on her side, and it does not rise)"""
        away = d is not None and d.name in IER_SHIFT
        for s_, lo in ((-1, FY - 9), (1, FY + 12)):
            P = []; k_ = k * (.45 if away and s_ > 0 else 1)
            for t0, n, life, R0, R1, rr, rise in ((0, int(20 * k_), 8, 5, 26 * k, (2.0, 5.0 * k), 5), (s.BREAK, int(16 * k_), 8, 8, 24 * k, (2.2, 5.4 * k), 4 if away else 11)):
                for j in range(n):
                    r = np.random.default_rng(seed + j + t0 * 31); a = r.uniform(0, 2 * math.pi); q_ = (f - t0 - r.uniform(0, 1.6)) / (life * r.uniform(.7, 1.15)); far_ = r.uniform(.45, 1.1)
                    if 0 <= q_ < 1 and (math.sin(a) >= 0) == (s_ > 0): e = 1 - .70 ** (q_ * life); q = R0 + (R1 - R0) * e * far_; P.append((FX + math.cos(a) * q, FY + 2 + math.sin(a) * q * K - rise * r.uniform(.2, 1) * q_ ** 1.2 - 2 * e, r.uniform(*rr) * (.65 + .45 * e) * clamp(1.6 - q_ * 1.2) ** .5, clamp(1.4 - q_)))
            items.append((lo, lambda P=P, s_=s_: puffs(st.back if s_ < 0 else st.front, P, w=f / 14, seed=41 + s_)))

    def flash(s, st, f, y0=6, k=1.0):
        """needles of white light out of the point of the blow"""
        if f >= 4: return
        L = (14, 22, 20, 12)[f] * k; up = (3, 3, 2, 1)[f]; o = (2, 5, 9, 14)[f] * k
        for i, (a, l) in enumerate(((-2.75, .9), (-2.1, .72), (-1.57, 1.0), (-1.0, .8), (-.4, .95), (.45, .6), (2.65, .66))):
            needle3(st.impact, FX + math.cos(a) * (o + L * l), FY - y0 + math.sin(a) * (o + L * l) * .85, a, L * l, (2.6, 3.0, 2.4, 1.6)[f] * (.7 + .3 * l) * min(1.3, k), seed=50 + i, up=up, tail=.5, tip=.14, sides=4, lines=0, pitch=0, out=s.TN[3])

    def finisher(s, d, f):
        """frame 0 = the blow lands: white needles, the frost runs out; the slate disc splits, its wedges come up round a spire of ice; the spire cracks and falls in slabs, the wedges sink, the frost thaws"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); gone = clamp((f - (s.NB - 5)) / 4.5); B, C = s.crown(d)
        ier_patch(st, (6, 12, 18, 24, 30, 999)[min(f, 5)], gone); s.disc(st, f); ier_split(st, clamp((f + 1) / 3.5), heal=gone, hot=1 if f < 8 else 0, flip=d.dx < -.1)
        st.pool(FX, FY, 40, COLD, (.5, .55, .5, .42, .36, .30, .26, .22, .18, .15, .12, .1, .07, .04, .02, 0)[min(f, 15)])
        items = []; s.spires(st, f, items, B); s.wedges(st, d, f, items); s.snow(st, f, items, d=d); depth(items)
        C.draw(st.debris, f, melt=2); s.flash(st, f); ier_place(st, d, s.FIN_AT); return st

    def meta(s, anim, d, phase):
        m = Sword.meta(s, anim, d, phase)
        if phase in ('finisher', 'burst') and d.name in IER_SHIFT:
            m['art_offset_px'] = [ier_offset(d), 0]; m['art_offset_note'] = 'the blow lands behind her: its picture is drawn this many px to her sword-hand side of impact_center (the crystals lean outward, splinters fly away from her) and nothing of it within 6 px of her outline at the preview distance; impact_center itself is the true point of the hit'
        return m


if __name__ != '__main__': module(IceRock(), globals())
