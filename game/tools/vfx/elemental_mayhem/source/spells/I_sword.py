"""I - Ice on the sword (tier 1), and the kit of the ice swords (II and IIW subclass Ice).
Frost runs up the steel and it freezes into a sheath of clear ice: pale blue planes the steel shows through, a white lit edge, an ink outline, white facet lines that flash and two small barbs
on its back. Every swing throws a crescent of clear ice: a crisp white leading edge with sharp teeth, see-through blue planes cut by white facet lines, a dark trailing edge;
splinters ride it, fly off and shatter, cold mist hangs where it tears. The heavy third blow is I's own hit (I.py): one tall shard thrown up out of the snow, two low ones at its foot,
it cracks into blocks and leaves a flower of frost that thaws here. The spin closes the ice into a ring. At the end the sheath cracks and falls off in splinters.
Only the ice is painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE)."""
from dirs import *
from contextlib import contextmanager
from sim import rotm
from E_sword import Sword, module, P_, faceless, _up, mine
from E import facets
from III import TONE, INK, MIST, GRAIN_, COLD, needle3, Chips
import I as If
from FFF_sword import IMPACT, steel, mark

WHITE = hx('#ffffff')
def key_(c): return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])
def keys(a): a = a.astype(np.int32); return (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]


def recolor(st, table, names=None):
    """swaps exact colours in the layers of a stage: table = [(from, to)]"""
    T = [(key_(a), np.array(b, np.uint8)) for a, b in table]
    for n, lay in st.L.items():
        if names is not None and n not in names: continue
        on = lay.a[..., 3] > 0
        if not on.any(): continue
        k = keys(lay.a[..., :3])
        for src, dst in T: m = on & (k == src); lay.a[..., :3][m] = dst


class Ice(Sword):
    ID, NAME, TIER = 'I', 'Ice', 1
    HALO = 6                                                               # her outline stays clear of the heavy blow in N, NE, NW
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
    NB = If.NI
    FIN_R = 17
    FIN_EVENTS = [(0, 'impact'), (If.BREAK, 'crystal_breaks'), (If.NI - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe that was hit: the hit of I (forward). Note: mayhem_weapon.gd plays no burst for one-letter keys today; this shard is the heavy blow of the original I imbue and may be left out'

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
        ky = keys(tmp.a[..., :3]); clear = tmp.on() & np.isin(ky, [key_(c) for c in s.COAT[1:4]]); tmp.a[..., 3][clear] = int(255 * (s.CLEAR + .12))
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
        ky = keys(tmp.a[..., :3]); body = tmp.on() & (ky != key_(s.RIM)); ul = np.roll(np.roll(body, 1, 0), 1, 1); lit = body & ~ul & np.isin(ky, [key_(c) for c in s.BAND[1:5]])
        tmp.a[..., :3][lit] = s.TN[5]                                           # the edges that face the light (upper left) catch it
        ky = keys(tmp.a[..., :3]); clear = tmp.on() & np.isin(ky, [key_(c) for c in s.BAND[1:5]]); tmp.a[..., 3][clear] = int(255 * s.CLEAR)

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
    FRONT = ('S', 'SE', 'SW')

    def capblades(s, specs, d, dist, clear=6.0):
        """crystals (II.BLOCK rows: dx, dy, length, half width, lean, ...) standing in front of her (S, SE, SW): each is cut down until it keeps clear px off her outline,
        and one that stands before her legs is never taller than the ground between its foot and her feet"""
        if not s.ASIDE or d.name not in s.FRONT: return specs
        D = s.herd(d.name, dist, s.place()[1]); ys, xs = np.nonzero(D < .5); fy, x0, x1 = ys.max(), xs.min() - clear - 8, xs.max() + clear + 8; out = []
        for row in specs:
            dx, dy, L, w, lean = row[:5]; bx, by = FX + dx, FY + dy; L2 = L
            while L2 > 6:
                v = rotm(0, 0, lean) @ rotm(-.30, 0, 0) @ np.array([0, -L2, 0.]); tx, ty = bx + v[0], by + v[1]; ok = True
                for t in np.linspace(0, 1, int(L2) + 2):
                    x, y = int(round(bx + v[0] * t)), int(round(by + v[1] * t))
                    if 0 <= x < W and 0 <= y < H and D[y, x] < clear + w * (1 - .55 * t) + 1.5: ok = False; break
                if ok and min(bx, tx) - w < x1 and max(bx, tx) + w > x0 and ty < fy + clear: ok = False      # before her legs: lower than the gap to her feet
                if ok: break
                L2 -= 1
            out.append((dx, dy, max(6, L2), w * (.82 + .18 * min(1, L2 / L)), lean) + tuple(row[5:]))
        return tuple(out)

    @contextmanager
    def capped(s, mod, v, d, dist):
        """II's block drawn with the crystals cut down for where she stands"""
        old = mod.BLOCK[v]; new = s.capblades(old, d, dist)
        if new is old: yield; return
        mod.BLOCK[v] = new; mod.block.cache_clear()
        try: yield
        finally: mod.BLOCK[v] = old; mod.block.cache_clear()

    def thawed(s, st, f, fl, n, R):
        """the frost the hit leaves thaws in the last frames"""
        gone = clamp((f - (n - 6)) / 5.0)
        if gone > 0: st.ground.a[:] = 0; fl.draw(st.ground, 999, gone)

    def rime(s, st, d, f, n, L=30.0, w=3.4):
        """the track of the blow on the ground: a tapering streak of rime from her side to the hit, spiky at its edges; it thaws from her end"""
        go = clamp((f + 1) / 2.0); gone = clamp((f - (n - 7)) / 6.0); a0 = .12 + .88 * gone; ux, uy = s.lead(d, K); nx, ny = -uy, ux
        if go <= 0 or a0 >= 1: return
        G = st.ground; r = np.random.default_rng(311 + len(d.name) * 7 + int(d.dx * 10) * 3 + int(d.dy * 10))
        for i in range(48):
            q = i / 47
            if q < a0 or q > go: continue
            x, y = FX - ux * (L * (1 - q) + 5), FY - uy * (L * (1 - q) + 5); hw = .6 + w * q ** 1.4
            G.alpha = .85; G.px(x - hw * abs(nx) - .5, y - .5, s.TN[5], int(round(2 * hw * abs(nx) + 1)), int(round(max(1, 2 * hw * abs(ny) * .6 + 1)))); G.alpha = 1.0
            if i % 4 == 0 and q > .25:
                for sd in (-1, 1):
                    k = r.uniform(.6, 1.0) * (1.8 + 2.4 * q); G.px(x + nx * sd * (hw + k * .5), y + ny * sd * (hw + k * .5) * .7, WHITE if sd < 0 else s.TN[6], 1, 1)
            if i % 3 == 1: G.px(x + nx * r.uniform(-hw, hw) * .6, y + ny * r.uniform(-hw, hw) * .4, WHITE, 1, 1)

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); If.impact(st, d, f); s.thawed(st, f, If.flower(), s.NB, 17); s.rime(st, d, f, s.NB, 24, 2.6); return st


from flame import wav
if __name__ != '__main__': module(mine(Ice()), globals())
