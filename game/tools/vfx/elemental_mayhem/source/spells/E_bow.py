"""E bow - the Earth arrow (tier 1). While she draws, sand runs up out of the ground in front of her and locks onto the arrow head as a point of slate (lit cream edge, amber seams that pulse);
on the release a puff of sand bursts off the bow and a few chips fly; the arrow flies trailing a thick stream of earth (cream at the head, sand in its body, dark slate at its tail) that breaks into rolling dust,
grit and small clods; where it strikes an enemy the stone point shatters, the ground breaks open round him in a few plates, cracks run out, dust rolls away low, chips fall back. A small pit with chips stays.
The game moves the arrow (260 px/s). Nothing here contains a bow or a character, and nothing knows how far it flies.
Also the kit of the earth family's bow arrows (EE, EEE, EW, EEW, EWW import it): eb_* names. The look of each one (stone or mud, its colours) comes from its sword kit (E_sword and the others)."""
from dirs import *
import os
from flame import splat
from III_bow import TIP, GRIP, Fly, tip, cast_layer, SPEED, FLY, STEP
from F_bow import fb_axis, fb_head, fb_way, fb_shaft, fb_start, fb_meta, fb_timeline, NEXT, view
from E_sword import Sword, CREAM, silhouette, behind
from E import pit, plates, crumbs, scatter, bit, polar, ground, blob, cloud, _nz
from EEE import Billow, Jets, Rift, GRITC, EARTHY

ID, NAME, TIER = 'E', 'Earth', 1
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 6, 6, 12, 12, 8, 12, 8           # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 50, True, 'any'), 'residue_end': (NE_, 50, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
KIT = Sword()
EB_DUST = (hx('#5a3c44'), hx('#8d6749'), hx('#b98f5b'), hx('#dcc08e'))     # dust in the air: rim, shade, body, light (darker than the floor, so it reads on sand)


EB_FRONT = ('S', 'SE', 'SW')                                            # the bow is held in front of her body


@lru_cache(None)
def eb_zone(dn, pad=6):
    """her whole outline in every bow frame (bow, legs and boots included) grown by pad px, and her boot line (the lowest row of her feet)"""
    from PIL import Image as _I
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kiana', 'bow', dn); M_ = np.zeros((H, W), bool)
    for fn in sorted(os.listdir(root)):
        if fn.endswith('.png'): M_[FY - 56:FY + 12, FX - 34:FX + 34] |= np.array(_I.open(os.path.join(root, fn)).convert('RGBA'))[..., 3] > 0
    return cv2.dilate(M_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1))) > 0, int(np.nonzero(M_.any(1))[0].max())


def eb_shift(m, sx, sy):
    """mask moved by whole pixels (what falls off the canvas is gone)"""
    o = np.zeros_like(m); sx, sy = int(sx), int(sy)
    if abs(sx) >= W or abs(sy) >= H: return o
    o[max(0, sy):H + min(0, sy), max(0, sx):W + min(0, sx)] = m[max(0, -sy):H + min(0, -sy), max(0, -sx):W + min(0, -sx)]; return o


def eb_cut(st, m, keep=()):
    """take every pixel of every layer (and the light) off the mask"""
    for n, l in st.L.items():
        if n not in keep: l.cut(m)
    if st.glow is not None: st.glow[m] = 0


def eb_clear(d, ring=4.0):
    """facing the viewer: the first point on the way of the arrow, from the bow tip on, that lies `ring` px clear of her grown outline. Elsewhere the tip itself"""
    t = tip(d)
    if d.name not in EB_FRONT: return t
    m = eb_zone(d.name)[0]; v, ax = fb_way(d); n = math.hypot(*v[:2]); ux, uy = v[0] / n, v[1] / n; r = int(math.ceil(ring))
    for s_ in range(0, 120):
        x, y = t[0] + ux * s_, t[1] + uy * s_; X, Y = int(round(x)), int(round(y))
        if not m[Y - r:Y + r + 1, X - r:X + r + 1].any(): return (x, y)
    return (x, y)


def eb_loop_cut(st, d):
    """the arrow loop starts where arrow_start ends (8 + 6 steps from her): facing the viewer, what reaches back that far keeps 6 px off her outline there too"""
    if d.name in EB_FRONT: q = 8 + STEP * NL; eb_cut(st, eb_shift(eb_zone(d.name)[0], round(-q * d.dx), round(-q * d.dy)))


def eb_start(st, d, f, flight, **kw):
    """the first 78 px of the flight (F_bow's fb_start), and facing the viewer: nothing within 6 px of her whole outline, and no trail before the head is past her boot line"""
    fb_start(st, d, f, flight, **kw)
    if d.name in EB_FRONT:
        m, boot = eb_zone(d.name); q = 8 + STEP * f; sx, sy = round(-q * d.dx), round(-q * d.dy); eb_cut(st, eb_shift(m, sx, sy))
        tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; hy = FY - FLY + round((ty - along * d.dy) * k) + Fly(d).at(kw.get('lead', 7))[1]
        if hy <= boot + sy: st.trail.cut(np.ones((H, W), bool))


def eb_sil(d):
    """her bow sprite at full draw on the canvas, grown by 1 px: what lies over it goes behind her"""
    return silhouette('bow', d.name, 5)


# ================================================================================================ the kit: drawing the arrow
def eb_charge(st, d, f, kit=KIT, L=10, w=2.6, n=12, seed=7, reach=(14, 24), drip=3, grains=None, orbit=5, orad=6.0, front_w=1.0):
    """sand runs up out of the ground in front of her in thin spiralling threads and locks onto the arrow head: a point of stone (kit.coat) whose seams pulse; a grain now and then slips off.
    Nothing crosses her body (what would lies behind her)"""
    g, t = fb_head(d, L); tmp = Lay(); cols = grains or (GRITC[3], GRITC[4], GRITC[1])
    for i, age, life, r in cyc(f, NC, n, (5, 7), seed):
        a = d.ang + r.uniform(-1.5, 1.5); r0 = r.uniform(*reach); sp = (1 if i % 2 else -1) * r.uniform(.8, 1.4); u = age / life
        def q(v, a=a, r0=r0, sp=sp): R_ = r0 * (1 - v) ** 1.4 + 1.5; return t[0] + math.cos(a + sp * v) * R_, t[1] + math.sin(a + sp * v) * R_ * .7 + 11 * (1 - v) ** 2
        p0, p1 = q(max(0, u - .12)), q(min(1, u + .04)); tmp.line([(p0[0], p0[1] + 1), (p1[0], p1[1] + 1)], cols[2], 1); tmp.line([p0, p1], cols[i % 2], 1); tmp.px(p1[0] - .5, p1[1] - .5, cols[i % 2], 2, 2); tmp.px(p1[0] + .5, p1[1] + 1.5, cols[2], 1, 1)
    c = ((g[0] + t[0]) / 2, (g[1] + t[1]) / 2)
    for i in range(orbit):                                                  # grains that circle the head before they lock on (one turn per loop)
        a = 2 * math.pi * (f / NC + i / orbit); x_, y_ = c[0] + math.cos(a) * orad, c[1] + math.sin(a) * orad * .55 - 1; tmp.px(x_ - .5, y_ + 1, cols[2], 2, 1); tmp.px(x_ - .5, y_, cols[i % 2], 2, 1)
    if drip: kit.trickle(tmp, f, NC, g, t, drip, seed + 12)
    if d.name in EB_FRONT: tmp.cut(eb_zone(d.name)[0])
    behind(st, tmp, eb_sil(d))
    kit.coat(cast_layer(st, d), g, t, w * (front_w if d.name in EB_FRONT else 1), seed=3, body=d.name, pulse=f)      # front_w < 1: a slimmer point where the arrow lies in front of her


@lru_cache(None)
def _eb_puff(dn, n, size, speed, seed, at=None):
    d = Dir(dn); F = Fly(d); t = at or tip(d); p = F.at(5); g = math.atan2(d.dy / K, d.dx); B = Billow(seed)
    B.add(0, n, t[0] + p[0], t[1] + p[1], ang=(g - 1.5, g + 1.5), speed=speed, size=size, life=(4.0, 5.6), even=True, drag=.70, rad=2.5)
    return B


def eb_fan(lay, t, ax, f, n=7, spread=1.1, reach=(7, 12, 15, 16, 14, 11), cols=EB_DUST, seed=13):
    """a short burst of sand fanning forward from t along the screen angle ax: streaks shoot out, their roots leave the point, they thin and drop apart into grains"""
    if f < 0 or f >= len(reach): return
    r = np.random.default_rng(seed); R = reach[f]
    for i in range(n):
        a = ax + ((i - (n - 1) / 2) / ((n - 1) / 2)) * spread * .5 + r.uniform(-.08, .08); L = R * r.uniform(.75, 1.1); s0 = max(0.0, (f - 1) * 3.2) * r.uniform(.8, 1.2); ca, sa = math.cos(a), math.sin(a) * .85
        P = lambda s_: (t[0] + ca * s_, t[1] + sa * s_ + .18 * f * f * s_ / max(L, 1))
        if s0 >= L - 1: continue
        if f < 3:
            p0, p1 = P(s0), P(L); w = 2 if f < 2 and i % 2 == 0 else 1
            lay.line([(p0[0], p0[1] + 1), (p1[0], p1[1] + 1)], cols[0], w); lay.line([p0, p1], cols[2] if i % 2 else cols[3], w); lay.px(p1[0] - .5, p1[1] - .5, cols[3], 1, 1)
        else:
            for s_ in np.arange(s0, L, 2.6): p = P(s_ + r.uniform(-.6, .6)); lay.px(p[0], p[1] + 1, cols[0], 1, 1); lay.px(p[0], p[1], cols[2 + (int(s_) % 2)], 1, 1)


def eb_release(st, d, f, kit=KIT, k=1.0, seed=11, nchip=4, npuff=6, star=1.0, cols=None, fan=True):
    """the string is let go: a star of light sand at the point, a puff of sand bursts off the bow round the way of the arrow and rolls on a little, a few chips fly and crumble. The arrow itself carries the stone on"""
    F = Fly(d); t = eb_clear(d); v, ax = fb_way(d); tmp = Lay(); cols = cols or EB_DUST
    if fan and d.name in EB_FRONT: nchip, star = nchip + 3, star * 1.2              # out in the open in front of her: a fuller burst
    if f == 0:
        for b, l in ((0, 9), (-.9, 6), (.9, 6), (-1.9, 5), (1.9, 5)): tmp.line([t, (t[0] + math.cos(ax + b) * l * star, t[1] + math.sin(ax + b) * l * star)], GRITC[4], 2 if abs(b) < .5 else 1)
        tmp.disc(t[0], t[1], 2.6 * star, 2.2 * star, CREAM)
    _eb_puff(d.name, npuff, (2.6 * k, 3.9 * k), (1.8 * k, 3.2 * k), seed, (round(t[0], 1), round(t[1], 1)) if d.name in EB_FRONT else None).draw(tmp, f + .6, cols=(cols[1], cols[1], cols[2], cols[3]), rim=cols[0])
    r = np.random.default_rng(seed + 1)
    for i in range(nchip):
        a = ax + r.uniform(-.9, .9); V = r.uniform(2.2, 3.6) * k; q = f + .4 - .3 * (i % 2); s = r.uniform(1.6, 2.4) * k
        if q <= 0 or q > 4.2: continue
        D = (1 - .78 ** q) / .22; x, y = t[0] + math.cos(a) * V * D, t[1] + math.sin(a) * V * D * .8 + .45 * q * q
        if q < 3.2: bit(tmp, x, y, s * (1 - .15 * q), i, q, kit.RIDE)
        else:
            for j in range(3): tmp.px(x + (j - 1) * (1 + 1.5 * (q - 3.2)), y + (j % 2) * 1.5 * (q - 3.2), kit.GRAIN[j % len(kit.GRAIN)], 1, 1)
    if fan and d.name in EB_FRONT: eb_fan(tmp, t, ax, f, cols=cols); eb_fan(tmp, t, ax, f - 1, 4, .7, cols=cols, seed=14)
    if d.name in EB_FRONT: tmp.cut(eb_zone(d.name)[0])
    behind(st, tmp, eb_sil(d))


def eb_stream(d, x, y, T, L0, w0, sag=.05, wave=.8, hot=.98, cool=.95, wl=13.0, seed=5, form=(.35, .40, .78, 1.5), head=0.0, hl=.18):
    """the stream of earth behind the head (x, y = where it leaves the head): a tube lying back along the flight, thickening out of the head, thinning to its tail, with a slow wave running back along it
    (one wave per loop: the loop has no seam). -> tone field 0..1.1: cream at the head, sand in its body, dark slate at its tail; lit on its upper left side"""
    F = Fly(d); n = max(24, int(L0 * 2.4)); s = np.linspace(0, L0, n, dtype=np.float32)[None]; th = np.linspace(0, 2 * math.pi, 20, endpoint=False, dtype=np.float32)[:, None]; q = s / L0
    a0, qa, kk, pp = form; r = (w0 * (a0 + (1 - a0) * np.sin(np.minimum(q / qa, 1) * np.pi / 2)) * (1 - kk * q ** pp) + .6) * (1 + .22 * np.clip(wavp(seed, th * 0 + s / 4.5 - 8 * T / N, th * 2 / math.pi, 64, 4), -1.5, 1.5) * np.clip(q * 2, 0, 1)); ph = 2 * np.pi * (s / wl - T / N); b = wave * q * np.sin(ph); c = -sag * s + .5 * wave * q * np.sin(ph + 1.3)
    bb, cc = b + r * np.cos(th), c + r * np.sin(th); X = x - F.A[0] * s + F.B[0] * bb + F.C[0] * cc; Y = y - F.A[1] * s + F.B[1] * bb + F.C[1] * cc
    ox, oy = F.B[0] * np.cos(th) + F.C[0] * np.sin(th), F.B[1] * np.cos(th) + F.C[1] * np.sin(th); lt = -(ox * .6 + oy * .8) / (np.hypot(ox, oy) + 1e-3)
    h = hot - cool * q ** .8 + .15 * lt + head * np.clip(1 - q / hl, 0, 1) ** 1.5 + 0 * s; return splat(X, Y, np.clip(h, .07, 1.1))


def eb_paint(lay, G, kit, drop=1):
    """the stream as a slab of earth (E_sword's crescent look): its dark underside drop px below it, the bands of tone, a dark rim, the thin lit edge kept"""
    if G.max() < .1: return
    tmp = Lay(); U = np.roll(np.where(G > .1, .5, 0).astype(np.float32), drop, 0)
    steps(tmp, U, (.05, .40), kit.UNDER, rim=kit.RIM, soft=.40, speck=4, hole=6); steps(tmp, G, kit.BLV, kit.BAND, rim=kit.RIM, soft=.40, speck=4, hole=6)
    body = tmp.on() & ~(tmp.a[..., :3] == np.uint8(kit.RIM)).all(-1)
    for j in (len(kit.BLV) - 2, len(kit.BLV) - 1): tmp.put(body & (G > kit.BLV[j]), kit.BAND[j])
    kit.gloss(tmp, G, 0); m = tmp.on(); lay.a[m] = tmp.a[m]


def eb_clouds(lay, P, cols=EB_DUST, lobes=((0, 0, 1.0), (-.78, .22, .74), (.72, .30, .68), (.10, -.55, .62))):
    """soft dust clouds: P = [(x, y, r, age 0..1)], each a cluster of round lobes under one dark rim, a shaded belly, a sunlit top left; old ones thin out"""
    L = []
    for x, y, r, k in P:
        e = 1 - .35 * max(0, k - .55) / .45
        for j, (a, b, q) in enumerate(lobes): rr = r * q * e; L.append((x + a * r, y + b * r * .8, rr)) if rr >= 1.1 else None
    for x, y, r in L: lay.disc(x, y, r + .8, r * .85 + .8, cols[0])
    for x, y, r in L: lay.disc(x, y, r, r * .85, cols[1])
    for x, y, r in L: lay.disc(x - r * .22, y - r * .28, r * .74, r * .62, cols[2])
    for x, y, r in L:
        if r >= 2.0: lay.disc(x - r * .42, y - r * .46, r * .32, r * .28, cols[3])


def eb_puffs(lay, P, cols=EB_DUST):
    """rolling puffs of dust: P = [(x, y, r, age 0..1)]. A dark rim so they read on the sand, lit top left"""
    for x, y, r, k in P:
        if r >= 1.2: lay.disc(x, y, r + .8, r * .85 + .8, cols[0])
    for x, y, r, k in P:
        if r >= 1.2: lay.disc(x, y, r, r * .85, cols[1]); lay.disc(x - r * .22, y - r * .26, r * .70, r * .62, cols[2])
    for x, y, r, k in P:
        if r >= 2.0 and k < .7: lay.disc(x - r * .40, y - r * .42, r * .34, r * .30, cols[3])


EB_RIM = hx('#3a2636')                                                  # the darkest grit


def eb_over(dst, src, k=1.0):
    """src laid over dst with its alpha times k (true alpha blending, so half see-through things keep what lies under them)"""
    m = src.on()
    if not m.any(): return
    a1 = src.a[m, 3:4].astype(np.float32) / 255 * k; a0 = dst.a[m, 3:4].astype(np.float32) / 255; ao = a1 + a0 * (1 - a1)
    rgb = (src.a[m, :3] * a1 + dst.a[m, :3] * a0 * (1 - a1)) / np.maximum(ao, 1e-3); dst.a[m, :3] = np.round(rgb).astype(np.uint8); dst.a[m, 3] = np.round(ao[:, 0] * 255).astype(np.uint8)


def eb_ribbon(d, x, y, T, L=22.0, w=5.6, wl=12.0, amp=.7, fade=.66):
    """facing N or S the stream is seen along its length and would shrink to a stub: here it is a flat ribbon on the screen, L px behind the point (x, y), w px wide,
    cream right at the head, sand-brown with a darker core, lit on its upper left edge; in its last third it thins and fades. A slow wave runs back along it (one per loop: no seam).
    -> (tone field for eb_paint, alpha 0..1)"""
    F = Fly(d); ux, uy = F.A[0], F.A[1]; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n; px, py = -uy, ux
    s = -((_gx - x) * ux + (_gy - y) * uy); q = s / L; c = (_gx - x) * px + (_gy - y) * py - amp * np.clip(q, 0, 1) * np.sin(2 * np.pi * (s / wl - T / N))
    hw = w / 2 * np.where(q < fade, 1.0, 1 - .45 * np.clip((q - fade) / (1 - fade), 0, 1)); m = (s >= -.5) & (q <= 1) & (np.abs(c) <= hw)
    e = np.clip(c / np.maximum(hw, .1), -1, 1); lit = -(px * .6 + py * .8) * e
    G = .52 - .16 * np.clip(q, 0, 1) + .42 * np.clip(1 - s / 4, 0, 1) ** 1.5 - .12 * (1 - e * e) + .14 * lit; G = np.where(q < fade, np.maximum(G, .31), G)
    A = np.where(q < fade, 1.0, 1 - .6 * np.clip((q - fade) / (1 - fade), 0, 1))
    return np.where(m, np.clip(G, .07, 1.1), 0).astype(np.float32), A


def eb_flight(st, d, f, off=(0, 0), kit=KIT, L0=30, w0=3.0, lead=7, cw=2.6, cl=10, seed=21, ngrit=9, nclod=2, sag=.05, shaft=15, wave=.8, cols=EB_DUST, form=(.35, .40, .78, 1.5),
              ride=((.38, .6, 1.9), (.62, -.5, 1.6), (.82, .3, 1.4)), extra=None, nclouds=6, cloud=(3.2, 4.6), haze=.68, rib=(22.0, 5.6), edge=.9):
    """the stone point drags a stream of earth like a comet (true length L0): cream at the head, sand in its body, slate at its thin tail, a slow wave running back along it; chips tumble in it,
    soft half see-through dust clouds roll off its tail and drift apart, grit and a clod fall out. Facing N or S the stream is a flat ribbon on the screen (rib = its length and width in px), so it never shrinks to a stub.
    Everything stands still round the arrow (the game moves it); what it loses stays behind in the air, so here it runs back with the speed of the flight"""
    F = Fly(d); x, y = FX + off[0], FY - FLY + off[1]; T = f % N; tr, pr = st.trail, st.projectile; hd = F.at(lead); hx_, hy_ = x + hd[0], y + hd[1]
    end_on = abs(F.A[0]) < .3; un = math.hypot(F.A[0], F.A[1]); ux, uy = F.A[0] / un, F.A[1] / un; px, py = -uy, ux
    e0 = F.at(lead - cl + 2); ex, ey = x + e0[0], y + e0[1]; back = lambda px_, py_, age: (px_ - d.dx * STEP * age, py_ - d.dy * STEP * age)
    along = (lambda u, o=0.0: (ex - ux * rib[0] * u + px * o * rib[1] * .5, ey - uy * rib[0] * u + py * o * rib[1] * .5)) if end_on else (lambda u, o=0.0: (x + F.at(lead - cl + 2 - L0 * u, o * w0 * .5)[0], y + F.at(lead - cl + 2 - L0 * u, o * w0 * .5)[1]))
    for a in range(-9, 10, 2): p = F.at(a); st.shade(FX + off[0] + p[0], FY + off[1] + p[1], 1.2 + 1.2 * (1 - abs(a) / 10), .8 + .7 * (1 - abs(a) / 10), .22)
    for k_ in np.linspace(0, 1, 14)[1:]:                                     # its shadow on the ground: one soft unbroken streak
        p = along(k_); gx_, gy_ = p[0] - x + FX + off[0], p[1] - y + FY + off[1]; rr = (rib[1] * .55 if end_on else w0 * .7) * (1 - .6 * k_) + .8; st.shade(gx_, gy_ + (0 if end_on else 0), rr, max(.9, rr * .55), .14)
    C = Lay(); P = []
    for i, age, life, r in cyc(T, N, nclouds, (4.0, 5.2), seed + 40):        # dust rolls off the tail in soft clouds: left behind in the air, they swell, thin and drift apart
        p = along(r.uniform(.85, 1.0), r.uniform(-.6, .6)); k = age / life; bx, by = back(p[0], p[1], age * .40); side = (1 if i % 2 else -1) * r.uniform(.6, 1.2) * 3.0 * k
        P.append((bx + px * side, by + py * side - 1.8 * k, (cloud[0] + (cloud[1] - cloud[0]) * k ** .6), k))
    eb_clouds(C, P, cols); eb_over(tr, C, haze)
    for i, age, life, r in cyc(T, N, ngrit, (2.5, 4.5), seed + 50):          # grit that falls out of the stream
        p = along(r.uniform(.2, .95)); bx, by = back(p[0], p[1], age * .9); sx = r.uniform(-1, 1) * (1 + age)
        tr.px(bx + sx, by + 1 + .35 * age * age, (kit.GRAIN[i % len(kit.GRAIN)] if i % 3 else EB_RIM), 1, 1)
    for i, age, life, r in cyc(T, N, nclod, (3.0, 4.5), seed + 60):          # a small clod breaks off, falls behind and tumbles
        p = along(.6); bx, by = back(p[0], p[1], age * .8); bit(tr, bx + r.uniform(-2, 2), by + .5 * age * age + 1, r.uniform(1.5, 2.0), i, age * 1.3, kit.RIDE)
    if end_on:
        G, A = eb_ribbon(d, ex, ey, T, rib[0], rib[1]); R_ = Lay(); eb_paint(R_, G, kit); R_.a[..., 3] = (R_.a[..., 3] * np.clip(A, 0, 1)).astype(np.uint8); eb_over(tr, R_)
    else: eb_paint(tr, eb_stream(d, ex, ey, T, L0, w0, sag, wave, form=form), kit)
    for j, (u, o, sz) in enumerate(ride):                                    # chips carried in the stream, tumbling
        if end_on: p = along(u * .85, (1 if o > 0 else -1) * edge + .3 * math.sin(2 * math.pi * (T / N + j * .37))); p = (p[0], p[1] - sz * .6)
        else: p = F.at(lead - cl + 2 - L0 * u, o * w0 * .5 + .6 * math.sin(2 * math.pi * (T / N + j * .37)), .3 * w0); p = (x + p[0], y + p[1])
        kit.ride(tr, p[0], p[1] + sz * .6, sz, j + 2, 2 * math.pi * T / N * (1 if j % 2 else -1) + j)
    fb_shaft(pr, x, y, F, lead, shaft); g = (x + F.at(lead - cl)[0], y + F.at(lead - cl)[1]); kit.coat(pr, g, (hx_, hy_), cw, seed=3, pulse=T)
    if extra: extra(st, d, T, F, x, y, hx_, hy_)


# ================================================================================================ the kit: the hit on an enemy (its own ground point at FX, FY; the arrow strikes 14 px up)
@lru_cache(None)
def _eb_fin(dn, seed=81, k=1.0):
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx); B = Billow(seed); J = Jets(seed + 1)
    B.add(.3, 8, FX, FY + 1, ang=(g - 2.2, g + 2.2), speed=(3.5 * k, 6.5 * k), size=(4.4 * k, 6.8 * k), life=(6.5, 10), even=True, drag=.74, rad=7 * k)
    B.add(.4, 4, FX, FY + 1, ang=(g + 2.4, g + 3.9), speed=(2 * k, 3.5 * k), size=(3.8 * k, 5.2 * k), life=(5, 7.5), even=True, drag=.74, rad=6 * k)
    c = -math.pi / 2 + .5 * d.dx; J.add(0, 4, FX + d.dx * 3, FY + d.dy * 2, ang=(c - .9, c + .9), speed=(6 * k, 11 * k), w=(1.8 * k, 3.0 * k), rx=5 * k, ry=2 * k, g=1.3, life=(3.4, 5.0), drag=.74, pour=(1.1, 1.8))
    return B, J, Rift(seed - 58, FX, FY + 1, 5, 6 * k, 22 * k, w=1.6, uneven=.5, step=5, fork=.4), (g - 2.4, g - 1.1, g + .2, g + 1.4, g + 2.6)


def eb_shatter(st, f, R=1.0, cols=None):
    """the stone point bursts on him (14 px up): a short star of light sand and a cream flash"""
    if f > 1: return
    x, y = FX, FY - 14; L = st.impact
    for a, l in ((-.4, 8), (.6, 6), (1.7, 7), (2.7, 6), (3.7, 8), (4.9, 6)): L.line([(x, y), (x + math.cos(a) * l * R * (1 + .5 * f), y + math.sin(a) * l * R * .85 * (1 + .5 * f))], (cols or GRITC)[4 - f], 2 - f)
    if f == 0: L.disc(x, y, 3.2 * R, 2.6 * R, CREAM)


# ================================================================================================ the kit: the bowl the arrow leaves (the agreed crack style: no spider, no dark blob)
EB_BOWL = (EARTHY[3], EARTHY[4], hx('#a87e55'), EARTHY[5])               # a churned bowl of turned earth: shaded wall, floor, lit floor, lit wall
EB_LUMP = (EARTHY[2], EARTHY[4], EARTHY[5])


def eb_heap(seed, n, u, v, vz, size, big=0, other=.22):
    """like E's scatter, but the pieces fly mostly to one side (to one or two sides, never an even ring): (forward, sideways, up speed, size, i)"""
    r = np.random.default_rng(seed); side = 1 if r.random() < .5 else -1; o = []
    for i in range(n):
        s_ = side if r.random() > other else -side; o.append((r.uniform(*u) if i % 4 else -r.uniform(.1, .3) * u[1], s_ * r.uniform(*v), r.uniform(*vz), r.uniform(*size) * (1.5 if i < big else 1), i))
    return o


class EbCracks:
    """4-5 jagged cracks of clearly different lengths at uneven angles round the bowl, with a gap on her side; thick at the rim, thinning to nothing"""
    OFFS = (-128, -66, -12, 51, 112)                                     # degrees from the way of the arrow (her side, 180, stays whole)
    LENS = (.62, 1.0, .36, .82, .22)

    def __init__(s, dn, r0, L, w=2.2, seed=5, n=5, x=FX, y=FY + 1):
        d = Dir(dn); gw = math.atan2(d.dy / K, d.dx); r = np.random.default_rng(seed); idx = sorted(range(5), key=lambda i: -s.LENS[i])[:n]
        s.R = [Rift(seed * 13 + i, x, y, 1, r0, r0 + L * s.LENS[i], w=w * (.7 + .4 * s.LENS[i]), kink=.40, arc=(gw + math.radians(s.OFFS[i] + r.uniform(-9, 9)),) * 2, fork=.5 if s.LENS[i] > .7 else 0.0, step=4.5, uneven=.04) for i in sorted(idx)]

    def draw(s, cv, p, wide=1.0, col=None, under=None):
        for R_ in s.R: R_.draw(cv, p, wide, col, under)


@lru_cache(None)
def eb_cracks(dn, r0, L, w=2.2, seed=5, n=5): return EbCracks(dn, r0, L, w, seed, n)


def eb_bowl(st, d, R, seed=12, fill=0.0, fade=1.0, cracks=None, crack=1.0, clods=10, size=(1.6, 3.4), lumps=3, x=FX, y=FY + 1):
    """the hole the arrow leaves: a shallow churned bowl of turned earth (no dark blob): a shaded upper-left wall, a lit lower-right wall, a few lumps in it,
    broken clods heaped on its rim, more on its far side (away from her); the cracks run out of it. fill / fade: it fills and fades at the end"""
    rho, th = polar(x, y, K); r = np.random.default_rng(seed); q = r.uniform(0, 6.28, 4); wob = lambda a: 1 + .12 * np.sin(3 * a + q[0]) + .08 * np.sin(5 * a + q[1]); Rr = R * (1 - .5 * fill); u = rho / (Rr * wob(th)); G = st.ground
    gw = math.atan2(d.dy / K, d.dx) + r.uniform(-.5, .5)
    if cracks: cracks.draw(G, crack, 1 - fill, under=u > 1.0)
    F = np.zeros((H, W), np.float32)
    for i in range(clods):
        a = gw + r.normal(0, .9) if i < clods * .65 else r.uniform(0, 6.283); s_ = lerp(*size, r.random() ** 1.4) * (1 - fill); k = Rr * (1.04 + r.uniform(0, .22)) * wob(a)
        if s_ > 1.1: X, Y = ground(x, y, k, a); F = np.maximum(F, blob(X, Y - s_ * .35, s_ * 1.25, s_, .9))
    if F.any(): cloud(G, F, EARTHY[3:], cut=.16, rim=EARTHY[2], speck=6, soft=.6)
    inn = u < 1; dx, dy = (XX - x) / Rr, (YY - y) / K / Rr; dv = (dx * .62 + dy * .74) / np.maximum(np.hypot(dx, dy), .05); nz = _nz(64 + seed % 7, 7, 2)
    wall = u > .5 - .12 * nz; z = np.where(wall, np.where(dv < -.25, 0, np.where(dv > .3, 3, 1)), np.where(nz > .15, 2, 1)).astype(np.uint8)       # shaded wall upper left, lit wall lower right, churned floor
    z = cv2.medianBlur(z, 3)
    for i, c in enumerate(EB_BOWL): G.put(inn & (z == i), c)
    G.put(inn & (u > .8) & (dv < -.35), EARTHY[2])                     # a dark line under its shaded lip only
    G.put((u >= 1) & (u < 1.18) & (dv > .45), GRITC[3])                 # the lit lip on the far side
    for i in range(int(lumps * (1 - fill))):                            # lumps of turned earth lying in it
        a = r.uniform(0, 6.283); k = Rr * r.uniform(.2, .6); lx, ly = x + math.cos(a) * k, y + math.sin(a) * k * K; s_ = r.uniform(1.2, 1.8)
        G.disc(lx, ly, s_ + .6, s_ * .8 + .5, EB_LUMP[0]); G.disc(lx, ly - .3, s_, s_ * .8, EB_LUMP[1]); G.px(lx - s_ * .5, ly - s_ * .6, EB_LUMP[2], 1, 1)
    if fade < 1: G.a[..., 3] = (G.a[..., 3] * fade).astype(np.uint8)


def eb_rim(st, d, k, R, seed=3, th=2.6, at=(-.95, .2, 1.15), size=(1.0, .75)):
    """broken plates of the floor on the bowl's far rim (away from her): levered up by the blow they drop back and stay leaning there (k caps at 3.6); k > 3.6 at the end: they sink"""
    gw = math.atan2(d.dy / K, d.dx); plates(st, k, R * .95, R * size[0], R * size[1], tuple(gw + a for a in at), th=th, seed=seed)


EB_CHIPS = eb_heap(73, 8, (6, 26), (4, 20), (1.5, 3.5), (1.4, 2.4), 2)      # the pieces of the stone point: thrown out from 14 px up, mostly to one side; they bounce and lie still


def eb_impact(st, d, f, kit=KIT):
    """a white-sand blow at the point of contact, the stone point shatters into chips; the floor breaks open round him in a few plates, cracks run out, sand jets and dust rolls away low; a small pit stays"""
    B, J, C, A = _eb_fin(d.name)
    eb_bowl(st, d, (4.5, 6.5, 7.5)[min(f, 2)], 7, cracks=eb_cracks(d.name, 6.5, 22, 1.8, 5, 4), crack=(.35, .75, 1)[min(f, 2)], clods=11)
    eb_shatter(st, f); eb_rim(st, d, min(f - .2, 3.6), 7.5, 3, 2.6, (-.75, .85)); crumbs(st, st.debris, d, f - .2, EB_CHIPS, z0=14, g=2.6, cols=kit.RIDE)
    B.draw(st.back, f + .5, y1=FY - 1); J.draw(st.back, f + .4, y1=FY - 1); J.draw(st.dissipate, f + .4, y0=FY - 1); B.draw(st.dissipate, f + .5, y0=FY - 1)


def eb_residue(st, d, f, kit=KIT, end=False, R=7.5, clods=11, chips=EB_CHIPS, seed=7, rift=None, rim=(3, 2.6, (-.75, .85))):
    """the churned bowl, the plates leaning on its far rim and the chips beside it; a grain now and then rolls down into it. At the end it fills and fades, the plates and chips sink"""
    k = (f + 1) / NE_ if end else 0.0; T = (NF + f) if end else f % NF
    if not end or k < 1:
        for i, age, life, r in cyc(T, NF, 3, (5, 7), seed + 30, stop=NF if end else None):
            a = r.uniform(0, 2 * math.pi); u = age / life; rr = R * (1.25 - .9 * u); st.residue.px(FX + math.cos(a) * rr, FY + 1 + math.sin(a) * rr * K + .5, kit.GRAIN[i % len(kit.GRAIN)], 1, 1)
    crumbs(st, st.residue, d, 99, chips, sink=clamp(k * 1.2), z0=14, g=2.6, cols=kit.RIDE)
    eb_bowl(st, d, R, seed, fill=.9 * k, fade=1 - k ** 1.5, cracks=rift or eb_cracks(d.name, 6.5, 22, 1.8, 5, 4), clods=clods)
    if rim: eb_rim(st, d, 3.6 + 2.4 * k, R, *rim)


def eb_wall(st, d, f, kit=KIT, n=10, seed=31, R=1.5, frames=NW_, cols=EB_DUST, back=.32):
    """the stone point smashes on the wall: a star of sand, a puff of dust spreads flat on the wall, chips burst out in its plane, drop down it to the ground and crumble.
    back: all of it is thrown back the way the arrow came (against its flight on the screen), so every direction has its own picture"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; x, y = FX, FY - FLY; r = np.random.default_rng(seed); bx, by = back * d.dx, back * .6 * d.dy
    if f < 2:
        for a, l in ((-.3, 9), (.8, 7), (1.9, 8), (3.0, 7), (4.1, 9), (5.2, 7)): st.impact.line([(x, y), (x + (math.cos(a) * sx - bx) * l * R * (1 + .4 * f), y + (math.sin(a) - by) * l * R * (1 + .4 * f))], GRITC[4 - f], 2 - f)
        if f == 0: st.impact.disc(x, y, 3 * R * sx + .5, 3 * R, CREAM)
    P = []
    for i in range(7):
        a = i * 2 * math.pi / 7 + r.uniform(-.3, .3); q = f + .5; D = (1 - .7 ** q) / .3; rr = (1.8 + 1.2 * min(q, 3)) * R * (1 - .5 * clamp((q - 4) / 3))
        if q < frames - 1: P.append((x + (math.cos(a) * sx - bx) * 1.6 * D * R, y + (math.sin(a) - by) * 1.4 * D * R + .25 * q, rr, q / frames))
    eb_puffs(st.impact, P, cols)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); s = r.uniform(2.5, 4.5) * R; q = f + .8 - r.uniform(0, .6); sz = r.uniform(1.3, 2.0) * R ** .5
        if q <= 0: continue
        D = (1 - .8 ** q) / .2; cx, cy = x + (math.cos(a) * sx - bx) * s * D, y + (math.sin(a) - by) * s * D * .7 + .55 * q * q; gy = FY + r.uniform(-2, 3)
        if cy < gy: bit(st.debris, cx, cy, sz, i, q, kit.RIDE)
        elif q < frames: st.debris.px(cx, gy, kit.GRAIN[i % len(kit.GRAIN)], 2 if q < frames - 2 else 1, 1)


# ================================================================================================ E itself
def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (eb_charge if phase == 'charge' else eb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        eb_flight(st, d, f) if phase == 'arrow' else eb_start(st, d, f, eb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14); eb_impact(st, d, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); eb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); eb_residue(st, d, f, end=phase == 'residue_end')
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'ground_breaks'), (7, 'chips_at_rest')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'dust_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 16)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
