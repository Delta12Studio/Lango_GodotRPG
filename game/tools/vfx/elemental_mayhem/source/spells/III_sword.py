"""III - Glacier on the sword (tier 3). The kit of IE_sword in the deep clear ice of the approved III, no stone at all.
The sheath grows three ice barbs along its back; every swing throws the widest crescent of deep blue faceted ice, splinters and snowflakes riding it that fly off and burst, frost falling from it.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) freezes a snowflake sigil into the ground at the foe, a few crystals break up out of its ring, snowflakes rise (radius 38).
The heavy third blow is the original's, and the game's: III's heavy swing is discharged (mayhem_weapon.gd), a cone 84 px long in front of her (cos .62), its middle 52 px out, an ice field (radius 32) laid there.
A crack runs out from her blade through the ground, the ground freezes in a widening wedge, and a glacier of ice spikes breaks up out of it behind the crack, low near her, huge at the far end,
each leaning its own way; snow banks at their feet. Two snap early; then the rest crack and burst into slabs that fall and lie along the wedge, and everything thaws.
Blows keep 6 px off her whole outline; behind her (N, NE, NW) the glacier begins farther out and is drawn beside her (IE_sword's ier_place)."""
from dirs import *
from E_sword import module
from IE_sword import IceRock, ier_crown, ier_place, ier_lean, ier_side, IER_SHIFT, WHITE
from III import TONE, INK, MIST, SHEET, COLD as GLOW, Blade, Chips, shoot, puffs, CROSS
from ILL import glint
from WWW import isl, shift, edge, flat
from sim import _gx, _gy

IIIS_FAR = 90                                                            # px from her feet where the glacier ends
# the spikes: px from her feet, across (share of the wedge's half width), height, lean forward, lean aside (rad), born (frames). Not in rows: each its own size and lean
IIIS_SPEC = ((26, -.25, 12, .30, -.25, 0.0), (31, .55, 9, .45, .55, .3), (37, .05, 19, .26, .08, .7), (43, -.62, 14, .55, -.65, 1.0), (48, .32, 25, .20, .35, 1.3),
             (55, -.14, 31, .34, -.05, 1.7), (58, .78, 16, .62, .80, 1.9), (64, .18, 39, .12, .30, 2.2), (68, -.66, 26, .46, -.58, 2.4), (74, .56, 33, .30, .62, 2.7),
             (79, -.30, 50, .20, -.36, 3.0), (84, .12, 61, .04, .18, 3.3), (88, -.78, 29, .66, -.70, 3.4), (92, .70, 41, .42, .50, 3.6), (97, -.06, 44, .58, -.10, 3.9))
# behind her (N, NE, NW) the wedge runs away from us: a narrow ridge, the spikes lean forward and to both sides at uneven angles, heavier on her sword-hand side, gaps, a few tilted slabs
IIIS_AWAY_SIDE = (.35, -.15, .55, .05, -.45, .70, -.10, .25, .85, -.30, .15, .45, -.60, .30, -.05)      # lean aside, not tied to where it stands
IIIS_AWAY_GAP = (3, 9)
IIIS_AWAY_SLAB = {2: .85, 7: -.75, 12: .95}                               # low tilted slabs instead of spikes: their lean
IIIS_EARLY = {6: 6, 10: 8}                                                # spikes that snap early: index -> frame
IIIS_BREAK = 12                                                           # the rest crack and burst from this frame on, near ones first


def iiis_start(d): return {'N': 52, 'NE': 46, 'NW': 46}.get(d.name, 22)   # px from her feet where the ice begins: behind her it keeps clear of her head
def iiis_far(d): return 106 if d.name in IER_SHIFT else IIIS_FAR          # where it ends: behind her the ridge runs farther away from us


@lru_cache(None)
def iiis_glacier(dn, at):
    """the spikes of the heavy blow in one direction: blades (born, breaking, slabs thrown forward), their feet, the chips thrown up"""
    d = Dir(dn); u0 = iiis_start(d); B = []; r = np.random.default_rng(31 + len(dn)); C = Chips(77 + len(dn))
    away = dn in IER_SHIFT; sd = ier_side(d) if away else 0
    for i, (u, vf, h, lf, ls, t0) in enumerate(IIIS_SPEC):
        if away and i in IIIS_AWAY_GAP: continue
        FAR = iiis_far(d); u = u0 + (u - 22) * (FAR - u0) / (IIIS_FAR - 22); tip = .14 if h > 30 else .2
        if away: v = vf * (.20 * u + 2) + sd * .07 * (u - u0); ls = IIIS_AWAY_SIDE[i] * sd * (-1 if i % 3 == 2 else 1) * (1.0 if i in (5, 8, 12) else .55) + .10 * sd; lf = .25 + .5 * lf
        else: v = vf * (.40 * u + 3)
        x, y = d.P(u - at, v); sx = d.dx * lf + d.ax * ls; sy = d.dy * lf + d.ay * ls
        h *= (.85 + .35 * (22 + (u - u0) * (IIIS_FAR - 22) / (FAR - u0)) / IIIS_FAR) * (.68 if away else 1); w = 2.2 + h * .10; t1 = IIIS_EARLY.get(i, IIIS_BREAK + 3.2 * (u - u0) / (FAR - u0) + .4 * (i % 2)); lean = max(-.95, min(.95, sx * 1.15)); tilt = max(-.05, min(.5, .22 + .45 * sy))
        if away: tilt = max(-.38, min(.5, .10 + .55 * sy))
        if away and i in IIIS_AWAY_SLAB: h, w, tip, lean, tilt = 13 + .1 * u, 6.5, .45, IIIS_AWAY_SLAB[i] * sd, .45
        b = Blade(x, y, h, w, lean, tip=tip, seed=900 + i * 7, t0=t0 * (FAR - u0) / 78 * (.8 if away else 1), t1=int(round(t1)), tilt=tilt, hit=1.16)
        b.shards(2 + (h > 22) + (h > 40), (2.0 * sx, 1.0), r, side=1.0, g=2.6, up=(0, 3), spin=.26, floor=(-2 + 8 * sy, 2 + 8 * sy)); B.append(b)
        if h > 20: C.add(int(b.t0) + 1, 1 + int(h / 36), x, y, z=(1, 6), up=(3, 7), sp=(1.5, 4), size=(1.1, 1.7), g=2.2, spread=2)
        if b.t1 < 60: C.add(b.t1, 1 + int(h / 22), x, y - h * .5, z=(4, 12), up=(1, 4), sp=(1.5, 4), size=(1.3, 2.3), g=2.2, spread=3)
    return B, C


@lru_cache(None)
def iiis_wedge(dn, at):
    """the frozen ground: a wedge that widens away from her, ragged at its edges; a lit lip, a dark side; and its cracks"""
    d = Dir(dn); u0 = iiis_start(d); U, V = d.field(); U = U + at
    n1, n2 = wavp(41, U / 9, V / 7, 32, 32), wavp(42, U / 4, V / 3, 32, 32); hw = (.26 if dn in IER_SHIFT else .40) * U + 6 + 3 * n1
    FAR = iiis_far(d); body = (U > u0 - 8 + 3 * n2) & (U < FAR + 8 + 4 * n1) & (np.abs(V) < hw); body = isl(body, 20)
    lay = Lay(); T = .55 + .15 * wavp(43, U / 11, V / 8, 32, 32) + .06 * n2 - .18 * smooth(np.abs(V) / np.maximum(hw, 1), .6, 1.0)
    flat(lay, body, np.clip(T, .02, .98), SHEET, .5, 10)
    lay.put(edge(body, 0, -1), SHEET[4]); side = shift(body, 0, 1) & ~body; lay.put(side, TONE[1]); lay.put(shift(body, 0, 2) & ~body & ~side, INK)
    r = np.random.default_rng(44 + len(dn)); L = []; u, v = u0 - 4, 0.0; pts = [(u, v)]
    while u < FAR + 4:                                               # the main crack, jagged, and the branches it throws off
        u += r.uniform(5, 9); v = max(-.4 * u, min(.4 * u, v + r.uniform(-3, 3))); pts.append((u, v))
        if r.uniform() < .55: s_ = r.choice((-1, 1)); b = [(u, v)]; bu, bv = u, v
        else: continue
        for _ in range(int(r.integers(2, 4))): bu += r.uniform(3, 6); bv += s_ * r.uniform(3, 6); b.append((bu, bv))
        L.append(b)
    L.insert(0, pts)
    return lay.a.copy(), U, [[(pu, d.P(pu - at, pv)) for pu, pv in c] for c in L]


def iiis_ground(st, d, at, reach, gone=0.0):
    A, U, L = iiis_wedge(d.name, at); on = (A[..., 3] > 0) & (U < reach)
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 5 * wavp(45, U / 11, U / 7, 32, 32); on &= e > -5 + (e.max() + 5) * gone ** .8; on = isl(on, 12)
    st.ground.a[on] = A[on]; G = st.ground
    if gone < .7:
        G.alpha = 1 - gone / .7
        for c in L:
            P = [xy for pu, xy in c if pu < reach]
            if len(P) > 1: G.line([(x, y + 1) for x, y in P], SHEET[4], 1); G.line(P, TONE[0], 1)
        G.alpha = 1.0


def iiis_flake(lay, x, y, L, th, col=TONE[6], ink=True):
    """a snowflake: three crossing arms, little branches out on each arm when it is big enough, a white heart, an ink rim"""
    B = Lay()
    for k in range(3):
        a = th + k * math.pi / 3; c, s_ = math.cos(a), math.sin(a); B.line([(x - c * L, y - s_ * L * .9), (x + c * L, y + s_ * L * .9)], col, 1)
        if L >= 3.5:
            for sg in (-1, 1):
                px_, py_ = x + sg * c * L * .58, y + sg * s_ * L * .58 * .9
                for e in (-.9, .9): b = a + e; B.line([(px_, py_), (px_ + sg * math.cos(b) * L * .36, py_ + sg * math.sin(b) * L * .36 * .9)], TONE[5], 1)
    B.px(x, y, WHITE); m = B.on()
    if ink: lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), INK)
    lay.a[m] = B.a[m]


@lru_cache(None)
def iiis_sigilmap(R, th):
    """the snowflake sigil a light hit freezes into the ground: a disc of frost, two rings, six arms with branches"""
    dx, dy = _gx - FX, (_gy - FY) / K; Rr = np.hypot(dx, dy); A = np.arctan2(dy, dx)
    lay = Lay(); body = Rr < R + 1.2 + .8 * wavp(46, A / 6.283 * 12, Rr / 6, 12, 32)
    flat(lay, body, np.clip(.55 + .12 * wavp(47, _gx / 6, _gy / 4, 32, 32) - .15 * (Rr / R), .02, .98), SHEET[1:], .5, 8)
    lay.put(edge(body, 0, -1), SHEET[4]); lay.put(shift(body, 0, 1) & ~body, TONE[1])
    lay.put(body & (np.abs(Rr - R + 1.5) < .55), TONE[5]); lay.put(body & (np.abs(Rr - R + 5) < .5), TONE[4])
    for k in range(6):
        a = th + k * math.pi / 3; c, s_ = math.cos(a), math.sin(a); e = R - 6.5; lay.line([(FX + c * 2, FY + s_ * 2 * K), (FX + c * e, FY + s_ * e * K)], TONE[6], 1)
        for q, l in ((.45, 3.2), (.75, 2.4)):
            for b in (-.8, .8): px_, py_ = FX + c * e * q, FY + s_ * e * q * K; lay.line([(px_, py_), (px_ + math.cos(a + b) * l, py_ + math.sin(a + b) * l * K)], TONE[5], 1)
    lay.px(FX, FY, WHITE, 1, 1); lay.px(FX - 1, FY, TONE[6], 3, 1)
    return lay.a.copy(), Rr, A


class Glacier(IceRock):
    ID, NAME, TIER = 'III', 'Glacier', 3
    CW = 4.2
    LIGHT = (42, 19.0, 4, (3.0, 4.2), 5)
    HEAVY = (51, 25.0, 6, (3.4, 4.8), 29)
    SPIN = (44, 20.0, 5, (3.0, 4.2))
    DROP = 4
    TEETH = .52
    DEEP = 1.30
    SLANT = 1.5
    FACET = 10.0
    BARBS = ((.30, 3.6), (.55, 4.6), (.80, 3.8))
    LUMPS = ()
    DUST, DUSTALL = .8, True
    DUSTC = tuple(MIST)

    def ride(s, lay, x, y, sz, k, th):
        """splinters of ice, and snowflakes turning as they fly"""
        if k % 3 == 1: iiis_flake(lay, x, y - sz * .4, sz * 1.35, th * .7 + k)
        else: s.shard(lay, x, y - sz * .4, sz * 1.3, th * 1.3 + k * .9, k)

    def piece(s, L, x, y, sz, j, th): s.shard(L, x, y - sz * .3, sz * 1.1, th * 1.3 + j, j)

    def crumble(s, L, x, gy, zz, e, i):
        if e > 2.6: return
        for j in range(4):
            b = j * 1.57 + i * .7; hz = max(0, (1.5 + .5 * (j % 2)) * e - .8 * e * e); L.px(x + math.cos(b) * (1.0 + 1.8 * e), gy - 1 - hz + math.sin(b) * .7 * e, (WHITE, s.TN[5], s.TN[6], s.TN[4])[j], 1, 1)

    # -------------------------------------------------------------------------------------------- the heavy blow: the glacier, discharged in front of her
    NB = 32
    FIN_AT = 52
    FIN_R = 84
    FIN_EVENTS = [(0, 'crack_runs'), (1, 'spikes_rise'), (6, 'spike_snaps'), (IIIS_BREAK, 'glacier_bursts'), (21, 'thawing'), (31, 'ground_clear')]
    FIN_NOTE = ('mayhem_weapon.gd discharges III\'s heavy swing: a cone 84 px long in front of her (cos .62), its middle 52 px out (impact_center), the game\'s ice field (radius 32) laid there. '
                'The glacier runs from 22 px to 90 px (behind her, a narrower ridge from 46-52 to 106 px) from her feet and thaws as that field takes over')

    def glacier(s, st, d, f, items, gone):
        B, C = iiis_glacier(d.name, s.FIN_AT)
        for i, b in enumerate(B):
            a = f - b.t0; k = f - b.t1
            if a < 0: continue
            if k >= 0:                                                    # its slabs fall, and lie along the wedge till they thaw
                for q in b.frag:
                    sc = 1 - .75 * smooth(gone, .1, 1.0)
                    if gone < .97: gy, z, one = b.frag_at(q, k, sc, up=2 if k == 0 else 1 if k == 1 else 0); items.append((gy, lambda one=one, gy=gy: one(st.at(gy))))
                continue
            g = shoot(a, b.hit); up = (3, 2, 1)[int(a)] if a < 3 else 0
            items.append((b.y, lambda b=b, g=g, up=up, k=k: (b.foot(st.at(b.y), g), b.draw(st.at(b.y), g, up, crack=clamp((k + 4) / 3) if -3 <= k < 0 and b.w > 3 else None))))
            if a < 1.5 and b.ln > 14: glint(st.impact, *b.top(g), 2, WHITE)
        C.draw(st.debris, f, melt=3)

    def banks(s, st, d, f, gone):
        """snow banked up at the feet of the big spikes; a cloud of it when they burst"""
        B, _ = iiis_glacier(d.name, s.FIN_AT); P, Q = [], []
        for b in B:
            if b.ln < 18 or f < b.t0 + 1: continue
            k = 1 - smooth(gone, 0, .8)
            if k > .05: P.append((b.x + 1, b.y - 1, (3.2 + b.ln * .07) * k, 1.0))
            e = f - b.t1
            if 0 <= e < 4: Q.append((b.x + (e * 1.5 if b.lean > 0 else -e * 1.5), b.y - b.ln * .35 - 3 * e, (4 + b.ln * .06) * (1 + .3 * e), 1 - e / 4))
        P and puffs(st.residue, P, MIST, w=0, seed=81, amp=1.0); Q and puffs(st.debris, Q, MIST, w=f * .15, seed=83, amp=1.4)

    def finisher(s, d, f):
        st = Stage(); at = s.FIN_AT; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * at, FY - d.dy * at)
        gone = clamp((f - 21) / 10); u0, FAR = iiis_start(d), iiis_far(d); reach = u0 - 8 + (FAR + 16 - u0) * clamp((f + 1) / 5)
        iiis_ground(st, d, at, reach, gone)
        if f < 14:
            k = (1.0, .9, .75, .6, .5, .42, .36, .30, .25, .2, .16, .12, .08, .04)[f]; x, y = d.P(.5 * (u0 + FAR) - at); st.pool(x, y, 50, GLOW, .45 * k)
        if f < 5:                                                         # the tip of the crack as it runs out
            u = min(FAR, u0 + (FAR - u0) * (f + 1) / 5); x, y = d.P(u - at); glint(st.impact, x, y - 1, 3 - (f > 2), WHITE); st.impact.px(x - 1, y, TONE[5], 3, 1)
        items = []; s.glacier(st, d, f, items, gone); depth(items); s.banks(st, d, f, gone)
        ier_place(st, d, at, every=True); return st

    # -------------------------------------------------------------------------------------------- a light hit: the snowflake sigil of the original at the foe
    BURST = (40, 38)
    NU = 14
    BU_CROWN = ((-2.25, 17, 13, -.55, 1), (-1.05, 21, 9, .12, 2), (-.15, 15, 15, .62, 1), (1.05, 20, 8, .78, 2), (2.55, 18, 11, -.70, 2))      # a few crystals out of its ring, each leaning its own way
    BU_EVENTS = [(0, 'impact'), (1, 'sigil_freezes'), (8, 'crystals_break'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no field; 40 px in front of her in the previews'

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D); gone = clamp((f - 8) / 5); t, p = ier_lean(d)
        A, Rr, Aa = iiis_sigilmap(20, .26); grow = clamp((f + 1) / 3); on = (A[..., 3] > 0) & (Rr < 21.5 * grow + .5) & (np.mod(Aa - .26, 6.2832) < 6.2832 * clamp((f + 1) / 2.2) + .05)
        if gone > 0: on &= (np.random.default_rng(f).uniform(size=on.shape) > gone ** 1.4) & (Rr < 22 * (1 - .6 * gone ** 2))
        st.ground.a[on] = A[on]
        st.pool(FX, FY, 30, GLOW, (.40, .36, .28, .22, .17, .13, .1, .07, .05, .03, .02, .01, 0, 0)[f])
        items = []; B, C = ier_crown(s.BU_CROWN, 47, 8, t, p); s.spires(st, f, items, B, s.NU); depth(items); C.draw(st.debris, f, melt=2)
        for j, (ox, sp, L, t0) in enumerate(((-9, 1.0, 3.6, 1), (6, -.7, 2.6, 2), (-2, .5, 3.0, 3), (12, -1.1, 2.4, 4))):     # snowflakes rise out of it
            e = f - t0
            if 0 <= e < 8: iiis_flake(st.front, FX + ox + 2 * math.sin(e * .8 + j), FY - 6 - 3.0 * e, L * (1 - max(0, e - 5) / 4), sp * e * .4 + j, ink=e < 6)
        if f < 3: glint(st.impact, FX, FY - 2, (3, 4, 2)[f], WHITE)
        ier_place(st, d, D, every=True); return st


if __name__ != '__main__': module(Glacier(), globals())
