"""IIL bow - the Frost Arc arrow (tier 3): a lance of frozen lightning. While she draws, small violet ice splinters fly in out of the air and lock onto a hard white spark on the arrow head inside violet and lilac arcs.
On the release a forked violet burst: long crooked strokes (the long ones fork twice) and a few violet splinters flung out with them (clear of her). The arrow flies as a heavy violet-white bolt with a lilac twin;
its tail freezes into a row of violet splinters with the current flickering through them. Where it strikes an enemy a FREEZING BLAST goes off: a white flash and uneven branches, frost runs out over the ground,
a tall cluster of violet crystals shoots up round him (lopsided: the tall ones behind him and on his left), and a broken ring of smaller crystals bursts out of the ground round it (34 px, the game's blast),
mostly on two sides. White-hot, then violet with the current running inside; it dies, everything goes clear and pale, cracks and comes down in chunks. The frost stays, glints, a last arc hops over it; then it thaws.
Built on the lb_* kit of L_bow and the crystal kit of the accepted IIL / IL (forward)."""
from L_bow import *
from L_bow import ZB, VI, lb_charge, lb_release, lb_flight, lb_split, lb_wall, lb_draw, LbRoots
from LLL import forked
from ILL import gem, dart, EDGE, LILAC, VIOLET, BLUE, pop
from I import Flower, glints, snowburst
from sim import rotm
import IL as ILf
import L_bow as LB

ID, NAME, TIER = 'IIL', 'Frost Arc', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 22, 12, 16, 12
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}

SPLIT = ((-2.55, 32), (-.6, 24), (.95, 15), (2.35, 11), (-1.5, 9))
#       x, y from his feet, length, half width, lean, born. The cluster: tall ones behind him and on his left, small ones on the right
CLU = ((-3, -8, 44, 7.6, -.10, 0), (-15, -5, 33, 6.2, -.48, 0), (-24, 0, 20, 4.6, -.90, .4), (-12, 8, 13, 4.2, -.34, .6), (13, -4, 16, 4.0, .58, .4), (10, 9, 9, 3.2, .40, .8))
RING = ((3.30, 30, 16, 3.8), (2.85, 33, 11, 3.0), (3.85, 29, 10, 2.8), (2.45, 31, 7, 2.4), (-.30, 31, 13, 3.4), (.30, 34, 9, 2.6), (-.85, 28, 8, 2.4))      # the broken ring of the blast, mostly left and right-back: angle on the ground, distance, length, half width
BRK = 12
ARMS = ((.30, 1.10), (.95, .70), (1.70, .92), (2.40, 1.06), (3.05, 1.22), (3.75, .86), (4.55, 1.00), (5.20, .78), (5.80, 1.12))
VEINS = ((-.35, 34), (2.75, 38), (1.35, 16), (-2.15, 22), (.55, 12))


def ring(): return [(FX + math.cos(a) * q, FY + math.sin(a) * q * K, L, w, math.cos(a) * .55, 2 + .35 * j) for j, (a, q, L, w) in enumerate(RING)]      # they lean outward, born one after another


@lru_cache(None)
def flower(): return Flower(93, 32, ARMS, .78)
@lru_cache(None)
def veins(): return LbRoots(263, FX, FY, VEINS, 1.7)


@lru_cache(None)
def wreck():
    """everything snaps into chunks that start where it stood"""
    S = ILf.Chunks(333); u = S.r.uniform; G = [(FX + dx, FY + dy, L, w, le) for dx, dy, L, w, le, _ in CLU] + [(x, y, L, w, le) for x, y, L, w, le, _ in ring()]
    for j, (x, y, L, w, le) in enumerate(G):
        n = 3 if L > 30 else 2 if L > 14 else 1
        for q in range(n): c = (q + .5) / n; h = L * .92 * c; sd = 1 if x - FX + 14 * math.sin(le) > 0 else -1; S.piece(.25 * (j % 3), x + math.sin(le) * h, y, math.cos(le) * h, sd * u(1.2, 3.8) * (.4 + .8 * c), u(-.8, 1.4), u(.8, 3.8) * (1 - .3 * c), L / n * u(.95, 1.1), w * u(.60, .74) * (1 - .18 * c), (0, j * .7 + q, le), (u(-.3, .3), u(-.3, .3), sd * u(.12, .40)), 2.7, u(1.6, 3.0), j * 10 + q, (.12, .6) if q == n - 1 else ((.5, .18), (.12, .42), (.4, .4))[(j + q) % 3])
    S.add(0, 7, FX - 4, FY, (8, 30), (3, 6), (2, 6), (6, 10), (2.0, 4.6), 3.0, 8, 1.2); return S


def charge(st, d, f):
    lb_charge(st, d, f, 1.4, 3, 11.0, 7, .22, 1.3, NC, (2.4, 1.5, .7, 0), VOLT, LILAC)
    g, t = LB.fb_head(d, 11); lay = cast_layer(st, d)
    for j, age, life, r in cyc(f, NC, 3, (3, 4), 37):                  # violet splinters fly in out of the air and lock onto the point
        a = r.uniform(0, 2 * math.pi); l0 = r.uniform(13, 18); u = age / life; l = l0 * (1 - u) ** 1.4 + 2.5; x, y = t[0] + math.cos(a) * l, t[1] + math.sin(a) * l * .8
        if d.name == 'S' and y > t[1] - 2: continue
        if u < .9: dart(lay, x, y, 5.0 - 1.5 * u, 1.3, rotm(0, .4 + j, a + math.pi / 2), 30 + j, 2 if u < .6 else 3, sides=4)


def release(st, d, f):
    lb_release(st, d, f, (24, 42, 48, 38, 22, 8, 0, 0), 5, 1.15, (2.2, 2.1, 1.6, 1.0, .6, .4, 0, 0), 13, (6.0, 9.0), .62, VOLT, LILAC, (3.0, 2.2, 1.0), 30)
    if 1 <= f < 7:                                                       # splinters flung out with the strokes
        x, y, ux, uy, ax = LB.fff_clear(d, 6.0, 9.0); k = f - 1
        for j, (da, sp, l) in enumerate(((-.55, 7.0, 6.5), (.15, 8.5, 5.5), (.62, 6.5, 6.0), (-.2, 5.5, 4.5))):
            a = ax + da; D = sp * (1 - .8 ** (k + 1)) / .2; px, py = x + math.cos(a) * D, y + math.sin(a) * D + .45 * k * k
            if l * (1 - k / 7) >= 4.5: dart(st.debris if d.name != 'N' else cast_layer(st, d), px, py, l * (1 - k / 7), 1.4, rotm(0, .5 + j + .6 * k, a + math.pi / 2 + .4 * k * (1 if j % 2 else -1)), 50 + j, 2 if k < 3 else 1, sides=4)


def flight(st, d, f, off=(0, 0)):
    lb_flight(st, d, f, off, 42, 3.0, 23, 1.5, .24, 2, N, VOLT, LILAC, .38, (2.6, 1.6, .7, 0), .12, (.45, 1.0, 1.7))
    F = Fly(d); u = F.at(1); L0 = 42 * min(1.45, 1 / max(.5, math.hypot(u[0], u[1]))); x0, y0 = FX + off[0], FY - FLY + off[1]; T2 = (f % N) // 2; ax = math.atan2(-u[1], -u[0])
    for j, (s, l, w, o) in enumerate(((.62, 9.0, 1.9, 1.8), (.80, 7.5, 1.6, -1.8), (.97, 6.0, 1.4, 1.0))):     # its tail freezes into a row of splinters
        m = F.at(7 - L0 * s, o); dart(st.trail, x0 + m[0], y0 + m[1], l, w, rotm(0, .5 + j + .2 * (T2 % 3), ax + math.pi / 2), 40 + j, 2 if (T2 + j) % 3 else 3, sides=4)


def impact(st, f):
    x, y = FX, FY - ZB; st.mark('body_center', x, y); flower().draw(st.ground, (9, 17, 25, 33, 40, 80)[min(f, 5)])
    if f < 10: veins().crawl(st.ground, f, .46, hold=2, cols=LILAC)
    if f < BRK:
        e = (3, 3, 2, 2, 2, 2, 2, 2, 1, 1, 0, 4)[f]; cur = (0, 3, 3, 3, 3, 2, 2, 2, 1, 1, 0, 0)[f]; st.shade(FX - 3, FY + 2, 26 * min(1, (f + 1) / 2), 10 * min(1, (f + 1) / 2))
        G = [(FX + dx, FY + dy, L, w, le, b) for dx, dy, L, w, le, b in CLU] + ring()
        for j, (gx, gy, L, w, le, b) in sorted(enumerate(G), key=lambda q: q[1][1]):
            gem(st.back if gy < FY + 2 else st.front, gx, gy, L, w, le, 30 + j, pop(f + .55 - b, 1.14), e if f - b > .6 or f == 0 else 3, cur if L > 14 else 0, f, sides=6 if j == 0 else 5, tilt=.24, tip=.5 if j == 0 else .30)
        if e == 4:
            for lay in (st.back, st.front): lay.a[(lay.a[..., :3] == EDGE[4]).all(-1), :3] = ILf.PALE
    else: wreck().draw(st, f - BRK + .6, NI - BRK + .4)
    if f < 4:                                                            # the bite
        B, Fr = lb_split(17, SPLIT, f, x, y); hot = (1, 1, .8, .5)[f]; w = (3.2, 3.0, 2.0, 1.2)[f]
        Fr = Fr + fork(67, (x, y), (FX + 2, FY), f, 2, .16, 0, .4, .6, .1)
        if B: volt(st.back, B, w, VOLT, hot=hot, side=LILAC)
        volt(st.front, Fr, w, VOLT, hot=hot, side=LILAC)
        if f < 2: core(st.impact, x, y, (7.0, 5.2)[f], f, grow=(3.4, 2.2, 1.0, 0))
    elif f < 10: volt(st.impact, forked(64 + f // 2, x, y, f % 2, 15, f * 1.1, 2, .9), 1.2, LILAC if f // 2 % 2 else VOLT, halo=(0, .6, 1.2), hot=.8, end=.3)
    for _, fn in snowburst(st, f, [(0, 16, 6, 14, 34, (1.5, 3.6), 4, (-3, 0)), (BRK, 26, 8, 8, 34, (1.8, 4.8), 9, (-4, 0))], 577): fn()
    sparks(st.debris, 917, 10, FX, FY - 8, f, 0); k = (.64, .64, .54, .46, .42, .38, .35, .32, .28, .24, .20, .22, .15, .11, .08, .06, .04, .03, .02, .01, 0, 0)[f]
    st.pool(FX, FY, 56 if f < 4 else 48, VIOLET if f < 10 else BLUE, k)


def residue(st, f, end=False):
    gone = clamp((f + 1) / NE_) if end else 0.0; loop = not end
    flower().draw(st.ground, 999, gone, sheen=(f % NF) / NF if loop else None)
    if not loop: return
    glints(st.residue, f, NF, 6, 30)
    for j, age, life, r in cyc(f % NF, NF, 3, (3, 4.5), 91):
        a = r.uniform(2.0, 4.6) if j % 2 else r.uniform(-.8, .6); q = r.uniform(10, 22); x0, y0 = FX + math.cos(a) * q, FY + math.sin(a) * q * K; b = a + r.uniform(2.1, 2.9) * r.choice([-1, 1]); s = r.uniform(16, 24)
        volt(st.residue, fork(int(r.integers(9999)), (x0, y0), (x0 + math.cos(b) * s, y0 + math.sin(b) * s * K), int(age), 4, .16, 0), 1.1 * math.sin(math.pi * clamp(age / life * .8 + .15)), LILAC, halo=(0, .6, 1.2), end=.3)


WALLG = ((-14, -7, 18, 4.0, -1.25, 1), (8, -9, 14, 3.4, .55, 1.5), (-3, 10, 11, 3.0, 2.75, 2), (13, 4, 9, 2.6, 1.6, 2.5))


def wall(st, d, f):
    lb_wall(st, d, f, ((-2.3, 24), (-.4, 20), (1.7, 13), (2.8, 9), (.75, 15)), 5, (2.8, 2.5, 1.7, 1.0, .5), (5.5, 3.6), 8, NW_, VOLT, LILAC, .52, VI, None, '#dfe8ff')
    x, y = FX, FY - FLY
    if f < 9:
        e = (3, 3, 2, 2, 2, 2, 1, 0, 4)[f]
        for j, (dx, dy, L, w, le, t0) in enumerate(WALLG): gem(st.impact, x + dx, y + dy, L, w, le, 70 + j, pop(f - t0 + .55, 1.14), e, 2 if f < 6 else 0, f, tilt=.2, tip=.3)
    elif f < NW_:
        for j, (dx, dy, L, w, le, t0) in enumerate(WALLG):
            k = f - 8; dart(st.debris, x + dx + math.sin(le) * L * .5, y + dy + 2.2 * k * k, L * (1 - .12 * k), w, rotm(0, j * .7, le + .5 * k * (1 if j % 2 else -1)), 80 + j, 0)


def draw(anim, d, phase, f): return lb_draw(__import__(__name__), anim, d, phase, f)


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'flash'), (1, 'freeze'), (2, 'freezing_blast'), (BRK, 'shatter')], 'impact_wall': [(0, 'wall_contact'), (9, 'ice_drops'), (NW_ - 1, 'mark_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = fb_meta(phase, d, ev, NEXT, 52)
    if phase == 'impact': m['tall_px'] = 54; m['blast_radius_px'] = 34
    return m


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_, 3100, 2700)
