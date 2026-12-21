"""EW bow - the Mud Rock arrow (tier 2). While she draws, drops of wet caramel mud creep up out of the ground in front of her and pack onto the arrow head as a glossy point of mud with a river stone
stuck in it; it shines, a drop slips off now and then. On the release a spray of mud drops flies off the bow and splats; the arrow flies trailing a thick glossy comet of mud (cream gleam at the head,
dark at its tail) with river stones riding it, fat drops tearing off and falling. Where it strikes an enemy the mud slaps down: a crown of strands rises round him and tears into drops that fly and splat,
river stones are thrown out to one side, a lobed field of wet mud lies there, a bubble rises and pops in it now and then; at the end it soaks away.
On a wall: the mud slaps flat on it, drips down and drops fall. Bigger than E in every part (E_bow is the kit: eb_* names), in the wet mud and river stones of the approved EW (EW_sword's Mudder kit).
The game moves the arrow (260 px/s)."""
from dirs import *
from E_bow import (NC, NR, NL, N, NI, NW_, NF, NE_, PH, EB_FRONT, eb_zone, eb_loop_cut, eb_clear, eb_charge, eb_release, eb_flight, eb_start, eb_heap, eb_sil, fb_meta, fb_timeline, fb_way,
                   NEXT, view, TIP, GRIP, Fly, FLY, STEP, CREAM)
from E_sword import behind
from EW_sword import Mudder, Goo
import EW
from EW import Relief, GH
from EEW import splat as mudsplat, _guv as EW_guv
from EW import PU
from E import _nz
from E import crumbs

ID, NAME, TIER = 'EW', 'Mud Rock', 2
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
VIEW = {'bow': ((300, 300), view)}
class MudBow(Mudder):
    """the Mudder kit for the arrow: the comet of mud keeps its caramel body; cream comes only as the wet gloss on its lit slopes"""
    BLV = (.05, .15, .28, .45, .97, 1.01, 1.02)
    EDGE = Mudder.PAL[5]                                                    # the point of mud: a caramel lit edge, the gleam pulses only at its peak
    SEAM = (Mudder.PAL[1], Mudder.PAL[2], Mudder.PAL[4], Mudder.PAL[5], Mudder.PAL[6])


KIT = MudBow()
EWB_CHIPS = eb_heap(71, 7, (8, 30), (5, 22), (2.2, 4.6), (1.7, 2.8), 2)    # river stones thrown out of the splash, mostly to one side: they bounce and lie still in the mud
EWB_RIDE = ((.30, .6, 2.3), (.55, -.6, 2.0), (.80, .4, 1.6))
EWB_K = 2.0                                                             # the size of the splash against EW_sword's heavy blow
EWB_HOLD = 9                                                             # the splash is still from this frame on: the residue is this frame


def ewb_charge(st, d, f): eb_charge(st, d, f, KIT, L=12, w=3.2, n=12, reach=(15, 26), drip=3, grains=(KIT.PAL[4], KIT.PAL[5], KIT.PAL[2]), orbit=5, orad=7.0, front_w=.75)


def ewb_spray(st, d, f, n=8, seed=41, k=1.0, kit=None):
    """the release: the mud slaps off the bow in a short star of strands, drops fly out round the way of the arrow, each on its own arc, fall and splat on the ground (nothing on her)"""
    kit = kit or KIT
    t = eb_clear(d); v, ax = fb_way(d); r = np.random.default_rng(seed); G = Goo(); gy0 = FY + 3; S = []
    if f < 1:
        for b, l in ((0, 6), (-1.0, 4), (1.0, 4), (-2.0, 3), (2.0, 3)):
            e = l * (1.0 + .4 * f) * k; G.strand([t, (t[0] + math.cos(ax + b) * e * .55, t[1] + math.sin(ax + b) * e * .55), (t[0] + math.cos(ax + b) * e, t[1] + math.sin(ax + b) * e)], (1.6, 1.2, .8) if f == 0 else (1.1, .9, .6), gloss=((.2, .6),) if b == 0 else ())
    for i in range(n):
        a = ax + (i / (n - 1) - .5) * 1.5 + r.uniform(-.12, .12); V = r.uniform(3.0, 6.2) * k * (1 - .25 * abs(i / (n - 1) - .5)); q = f + .2 - .45 * (i % 3); g = .9
        if q <= 0: continue
        vx, vy = math.cos(a) * V, math.sin(a) * V * .8 - 1.0; x, y = t[0] + math.cos(a) * (3 + 1.5 * (i % 3)) + vx * q, t[1] + math.sin(a) * (2.4 + 1.2 * (i % 3)) + vy * q + .5 * g * q * q; gy = gy0 + d.dy * 6 + r.uniform(-3, 5)
        if y < gy: G.drop(x, y, vx, vy + g * q, r.uniform(.8, 1.2) * k, 1.4 + V * .4)
        else: S.append((x, gy, r.uniform(1.2, 1.8) * k, i, 1 - clamp((q - 5) / 3)))
    tmp = Lay(); G.paint(tmp, kit.PAL)
    if d.name in EB_FRONT: tmp.cut(eb_zone(d.name)[0])
    behind(st, tmp, eb_sil(d))
    for x, y, rr, i, fade in S:
        if fade > 0 and not (d.name in EB_FRONT and eb_zone(d.name)[0][int(clamp(y, 0, H - 1)), int(clamp(x, 0, W - 1))]): kit.dot(st, x, y, rr, i, fade)


def ewb_release(st, d, f):
    eb_release(st, d, f, KIT, k=1.2, seed=12, nchip=3, npuff=0, star=0.0, cols=(KIT.PAL[1], KIT.PAL[3], KIT.PAL[4], KIT.PAL[5]), fan=False)
    ewb_spray(st, d, f)


def ewb_dropper(kit, n=4, size=(1.0, 1.5), cl=12, L0=38):
    """fat drops tear off the underside of the stream, fall behind (left in the air) and stretch"""
    def drops(st, d, T, F, x, y, hx_, hy_):
        G = Goo()
        for i, age, life, r in cyc(T, N, n, (3.0, 4.2), 77):
            u = r.uniform(.25, .8); p = F.at(7 - cl - L0 * u * .6); bx, by = x + p[0] - d.dx * STEP * age * .8, y + p[1] - d.dy * STEP * age * .8 + 1.5
            G.drop(bx + r.uniform(-1.5, 1.5), by + .6 * age * age, 0, 1, r.uniform(*size), 1.5 + .8 * age)
        tmp = Lay(); G.paint(tmp, kit.PAL); m = tmp.on(); tr = st.trail; tr.a[m & ~tr.on()] = tmp.a[m & ~tr.on()]
    return drops


ewb_drops = ewb_dropper(KIT)


def ewb_flight(st, d, f, off=(0, 0)):
    eb_flight(st, d, f, off, KIT, L0=38, w0=3.8, cw=3.3, cl=12, seed=22, ngrit=8, nclod=2, cols=None, ride=EWB_RIDE, extra=ewb_drops, nclouds=0, rib=(26.0, 6.6), edge=.45)


EWB_TONGUES = ((-.85, 1.0), (.05, .42), (.75, .72))   # the thick tongues on the lip of the sheet: angle from its heavy side, height


@lru_cache(None)
def _ewb_pool(dn, R, seed, lobe=0.0):
    """the thickness of the splashed mud on the ground grid: a round pool whose edge wobbles a little, short tongues thrown out all round it"""
    r = np.random.default_rng(seed + 5); U, V = EW_guv(dn); rho = np.hypot(U, V); th = np.arctan2(V, U); q = r.uniform(0, 6.28, 3)
    rr = R * (1 + .06 * np.sin(5 * th + q[0]) + .045 * np.sin(7 * th + q[1]) + .03 * np.sin(11 * th + q[2]))
    for j in range(13):                                                     # tongues: narrow, of different lengths
        c = j * 2 * math.pi / 13 + r.uniform(-.15, .15); dth = (th - c + math.pi) % (2 * math.pi) - math.pi; rr = rr + R * r.uniform(.12, .30) * (1 - .4 * lobe) * np.exp(-(dth / (r.uniform(.05, .08) * (1 + .8 * lobe))) ** 2)
    M = np.clip((rr - rho) / 2.5, 0, 1) * 1.2
    return M.astype(np.float32)


def ewb_pool(lay, m, seed=0, wet=1.0, kit=None, shine=0.0):
    """a flat pool of wet mud, drawn the way the approved EW pool reads: caramel body mottled with darker wet patches, a lit lip on the upper left, a dark lip on the lower right,
    cream glints of wet light; one dark outline. wet < 1: it soaks away (the glints go first)"""
    kit = kit or KIT
    m = cv2.medianBlur(m.astype(np.uint8), 3) > 0
    if not m.any(): return
    P = kit.PAL; D = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); sh = lambda a, dy, dx: np.roll(np.roll(a, dy, 0), dx, 1)
    lit = m & ~sh(m, 2, 2); dark = m & ~sh(m, -1, -1); nz = _nz(80 + seed % 5, 4, 2)
    lay.put(m, P[3]); lay.put(m & (nz > .38) & (D > 2.5), P[2]); lay.put(m & (nz < -.42) & (D > 3), P[4])
    lay.put(dark, P[2]); lay.put(lit, P[4]); lay.put(lit & ~sh(m, 1, 1), P[5])
    if wet > .6:                                                            # wet light: short glints along the lit lip, never in a row
        ys, xs = np.nonzero(lit & (D > .5)); r = np.random.default_rng(seed + 9)
        for j in r.choice(len(ys), min(3, len(ys)), replace=False) if len(ys) else ():
            y_, x_ = ys[j] + 1, xs[j] + 1
            if m[min(y_, H - 1), min(x_ + 2, W - 1)]: lay.px(x_, y_, P[5], 3, 1); lay.px(x_ + 1, y_, P[6], 1, 1)
    if shine and wet > .3:                                                  # wet sheen: a few broad flat lights where the mud bulges on the lit half, a cream core in each
        ys, xs = np.nonzero(m & (D > 4.5)); cx, cy = xs.mean(), ys.mean(); r2 = np.random.default_rng(seed + 13); n_ = int(2 + .06 * len(ys) ** .5 * shine)
        for j in range(n_ * 4):
            i = r2.integers(len(ys)); x_, y_ = xs[i], ys[i]
            if (x_ - cx) + 1.6 * (y_ - cy) > -2 * j / n_: continue                # on the lit (upper left) half
            rx = r2.uniform(3.6, 6.0) * (.6 + .4 * wet); e_ = (((_gx - x_) / rx) ** 2 + ((_gy - y_) / (rx * .36)) ** 2 < 1) & m & (D > 1.5); lay.put(e_, P[5])
            lay.put((((_gx - x_ + rx * .2) / (rx * .55)) ** 2 + ((_gy - y_ + .3) / max(.75, rx * .17)) ** 2 < 1) & e_, P[6] if wet > .6 else P[5]); n_ -= 1
            if n_ <= 0: break
    lay.put((cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~m, P[1])


def ewb_drop(G, x, y, vx, vy, r, cream=True, tear=0.0):
    """a mud drop: a round head with a short tail behind it, a cream wet light on its top. tear > 0: a longer teardrop tail, the light on every drop"""
    n = math.hypot(vx, vy) + 1e-6; l = min(r * (1.3 + tear), .4 + (.25 + .3 * tear) * n); G.strand([(x - vx / n * l, y - vy / n * l), (x, y)], (r * .45, r * .8, r), gloss=((.5, 1.0),) if cream and r > (1.1 - .3 * tear) else ())


def ewb_tongue(G, P, h, th, e, hk, k, droop, shine, cx=None):
    """a thick tongue of the splash: it rises out of the lip leaning outward, then its tip swells, bends over outward and droops as it falls (a smooth arc, never a hook), a fat drop
    hanging from the tip; it sinks back into the sheet"""
    rise = float(np.interp(e, (0, .8, 1.6), (0, .8, 1.0))) * hk; sink = float(np.interp(e, (2.6, 4.2), (1, 0)))
    if rise * sink <= .05: return
    bend = clamp((e - .9) / 2.2) * droop; x0, y0 = P(th, 1, h(th)); y0 += 2.5; L = 9.5 * k ** .8 * rise * (.4 + .6 * sink)
    ux, uy = math.cos(th), math.sin(th) * K; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n; w = 2.5 * k ** .45 * (.8 + .2 * hk) * (.7 + .3 * sink); I = G[math.sin(th) > .05]
    if cx is not None: w *= .4 + .6 * min(1, rise / hk)                    # the big one starts thin: no ball as it comes up
    bend = max(bend, .25 * droop * min(1, e / .8))                         # it never stands straight: it leans out from the start
    bx_, by_ = (ux, uy) if cx is None else (cx, 0.0)                       # which way it curls over: outward, or (cx) to one side on the screen
    big = hk > 1 or cx is not None
    if cx is None:
        pts = [(x0 + ux * L * .45 * q + bx_ * L * .55 * bend * q * q, y0 - L * q + L * bend * .62 * q ** 3 + by_ * L * .25 * bend * q * q) for q in (0, .3, .55, .8, 1.0)]
        I.strand(pts, (w * 2.2, w * 1.5, w * 1.05, w * .8, w * .62) if big else (w * 1.45, w * 1.05, w * .8, w * .6, w * .45), gloss=((.2, .85),) if shine else ((.3, .8),), root=True)   # a tapered tongue of mud, not a finger
    else:                                                                   # the big one: it rises straight up, then its top hooks over to the side and down, like a wave breaking
        S_ = ((0, 0), (0, -.2), (0, -.4), (0, -.6), (0, -.8), (0, -1.0)); C_ = ((0, 0), (.02, -.32), (.10, -.62), (.30, -.84), (.55, -.80), (.66, -.58))
        pts = [(x0 + ux * L * .12 * i / 5 + cx * L * ((1 - bend) * a[0] + bend * b[0]), y0 + L * ((1 - bend) * a[1] + bend * b[1])) for i, (a, b) in enumerate(zip(S_, C_))]
        I.strand(pts, (w * 2.3, w * 1.8, w * 1.4, w * 1.0, w * .7, w * .42), gloss=((.15, .8),), root=True)    # it tapers to a point: no head on it
        for j in range(4):                                                  # the crest breaks into spray: drops thrown off the curling tip, every one its own size and arc
            qq = e - 1.3 - .35 * j
            if qq <= 0 or qq > 3.2: continue
            px_, py_ = pts[-1 - (j % 2)]; vx_ = cx * (1.2 + .5 * j) * k ** .4; vy_ = -1.2 + .45 * j
            ewb_drop(I, px_ + vx_ * qq, py_ + vy_ * qq + .9 * qq * qq, vx_, vy_ + 1.8 * qq, w * (.62 - .1 * j), tear=shine)
    tx, ty = pts[-1]; dx_, dy_ = tx - pts[-2][0], ty - pts[-2][1]; n = math.hypot(dx_, dy_) + 1e-6
    if big and cx is None and e >= 2.8:                                     # the big one's fat drop has torn off: it falls on, a small one after it
        q = e - 2.8
        for j, (lag, rr) in enumerate(((0, w * .95), (.5, w * .5))):
            qq = q - lag
            if qq > 0 and ty + 1.0 * qq * qq * k ** .3 < y0 + 6: ewb_drop(I, tx + bx_ * (1.6 + .8 * qq) * k ** .4, ty + 1.0 * qq * qq * k ** .3 + 1.5, bx_, 2 * qq, rr, tear=shine)
    if .5 < e < 2.8 and hk > .45 and cx is None:                            # the fat drop at its tip: swells on the end of the spike, then hangs below it as it droops
        o_ = .2 if big else .5; bx, by = tx + dx_ / n * w * o_, ty + dy_ / n * w * o_ + 1.6 * bend * k ** .4; rb = w * (.75 + .2 * min(1, e - .5))
        I.strand([(tx, ty), (bx, by)], (w * (.62 if big else .45), rb), gloss=((.6, 1.0),))


def ewb_crown(st, d, f, kit, k=EWB_K, seed=0, heavy=-1.25, tongues=EWB_TONGUES, droop=0.0, shine=0.0, water=None, sheet=1.0, skew=0.0, fold=0.0):
    """the splash: a thick sheet of mud lifts up round the rim, tall on its heavy side (behind him) and open on the other, with a ragged lit lip; 3-4 thick tongues of different
    heights rise out of the lip, swell a fat drop at the tip that tears off; then the sheet slumps outward into the pool. Returns the drops it throws: (x, y, vx, vy, r, t0, side)"""
    r = np.random.default_rng(seed + 11); R0 = 9 * k; Hm = 9.0 * k ** .8 * sheet; arc = 2.1; hf = float(np.interp(f, (0, 1, 2, 3, 4, 5, 6), (.18, .72, 1.0, .95, .70, .36, 0))); q = r.uniform(0, 6.28, 3)
    if hf <= 0 or (skew and f < .5): return                              # a lopsided splash has no thin ring at the slap
    lean = (1.0 + .8 * f) * k ** .5; rb = R0 * .92
    dips = r.uniform(-arc, arc, 4)
    def h(th):
        e = (th - heavy) / arc; dip = sum(.35 * math.exp(-((th - heavy - c) / .09) ** 2) for c in dips)   # a ragged lip: waves and a few notches
        prof = max(0, math.cos(e * math.pi / 2)) ** 1.1
        if skew: u = clamp((e + 1) / 2 if skew > 0 else (1 - e) / 2); sk = abs(skew); prof = (1 - sk) * prof + sk * min(1, u / .22) ** .7 * max(0, 1 - max(0, u - .22) / .78) ** 1.3   # lopsided: tall at one end, tapering away
        return Hm * hf * prof * max(0, 1 + .22 * math.sin(5 * th + q[0]) + .14 * math.sin(11 * th + q[1]) + .08 * math.sin(23 * th + q[2]) - dip)
    fo = fold * clamp((f - 1.0) / 2.0)                                        # fold: the tall lip folds over outward and down as it falls
    def P(th, v, hh):
        rr = rb + lean * v; dz = 0.0
        if fo and v > .55: g_ = (v - .55) / .45 * min(1, hh / (Hm * .5)); rr += fo * g_ * g_ * hh * .45; dz = fo * g_ * g_ * hh * .55
        return FX + math.cos(th) * rr, FY + 1 + math.sin(th) * rr * K - hh * v + dz
    G = {False: Goo(), True: Goo()}; runs = r.uniform(-arc * .8, arc * .8, 3); step = .045; colnz2 = np.random.default_rng(seed + 7).uniform(-1, 1, W) if shine else None; SH = []
    for th in np.arange(heavy - arc, heavy + arc, step):                      # the sheet, in strips: wet dark foot, body, lit lip
        t2 = th + step * 1.15; hh, hh2 = h(th), h(t2)
        if max(hh, hh2) < .8: continue
        front = math.sin(th) > .05; I = G[front]; lit = (math.cos(th) > .15) != front; run = any(abs(th - heavy - c) < .05 for c in runs)
        for v0, v1, t in (((0, .24, 2), (.24, .84, (4 if lit else 3) - (1 if run else 0)), (.84, 1.0, 5 if lit else 4)) if not fold else
                          ((0, .24, 2), (.24, .55, (4 if lit else 3) - (1 if run else 0)), (.55, .72, (4 if lit else 3) - (1 if run else 0)), (.72, .86, (4 if lit else 3)), (.86, 1.0, 5 if lit else 4))):
            pts = [P(th, v0, hh), P(t2, v0, hh2), P(t2, v1, hh2), P(th, v1, hh)]; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.array(pts) * 4).astype(np.int32)], 1, cv2.LINE_8, 2); I.t[m > 0] = t
        if hh > 4 and r.random() < .18: x, y = P(th, .95, hh); I.t[int(round(y)), int(round(x))] = 6     # wet glints on the lip
        if shine and lit and hh > 3:                                        # wetter mud: a cream band along the lit lip, gleams running down the lit face (laid on after all strips)
            for v in np.linspace(.78, .92, 4): x, y = P(th + step * .5, v, hh); SH.append((I, y, x, 6 if colnz2[int(round(x)) % W] > .45 - .7 * shine else 5))
            if colnz2[int(round(P(th, .5, hh)[0])) % W] > 1 - .35 * shine:
                for v in np.linspace(.35, .72, 6): x, y = P(th + step * .5, v, hh); SH.append((I, y, x, 5))
    for I, y, x, t in SH: I.t[int(round(y)), int(round(x))] = t
    GW = {False: Goo(), True: Goo()}                                        # water = a palette: the tongues are of water, not of the mud
    for j, tg in enumerate(tongues):                                         # the tongues
        o, hk = tg[:2]
        if droop: ewb_tongue(GW if water is not None else G, P, h, heavy + o, f - .9 - .25 * j, hk, k, droop, shine, tg[2] if len(tg) > 2 else None); continue
        th = heavy + o; e = f - .9 - .25 * j; up = float(np.interp(e, (0, 1, 2, 3, 4.5), (0, .75, 1.0, .8, 0))) * hk
        if up <= .05: continue
        x0, y0 = P(th, 1, h(th)); x0, y0 = x0, y0 + 2.5; L = 8 * k ** .8 * up; ox = math.cos(th) * (3.0 + 2.2 * e) * k ** .4 * (1.5 - hk)
        x1, y1 = x0 + ox, y0 - L; w = 2.4 * k ** .45 * (.8 + .2 * hk); I = G[math.sin(th) > .05]
        I.strand([(x0, y0), (lerp(x0, x1, .5) + ox * .2, lerp(y0, y1, .55)), (x1, y1)], (w * 1.3, w, w * .85), gloss=((.3, .8),), root=True)
        if 1.2 < e < 2.4 and hk > .6: I.strand([(x1, y1 + .5), (x1 + ox * .1, y1 - .5)], (w * 1.0, w * 1.15), gloss=((0, 1),))     # the tall ones swell a drop at the tip before it tears off
    G[True].paint(st.front, kit.PAL); G[False].paint(st.back, kit.PAL)
    if water is not None: GW[True].paint(st.front, water); GW[False].paint(st.back, water)


def ewb_splat(st, x, y, r, a, i, kit, fat=0.0, pal=None):
    """a drop that hit the ground: a flat wet splat stretched the way it flew, a smaller blob thrown on past it, a wet glint"""
    g = st.ground; P = pal if pal is not None else kit.PAL; c, s_ = math.cos(a), math.sin(a) * K
    def ell(cx, cy, rx, ry): return ((_gx - cx) / rx) ** 2 + ((_gy - cy) / ry) ** 2 < 1
    m = ell(x, y, r * 1.4, r * (.5 + .2 * fat)) | ell(x + c * r * 1.3, y + s_ * r * 1.3, r * .75, r * (.32 + .12 * fat))
    if i % 2: m |= ell(x + c * r * 2.4, y + s_ * r * 2.4, .9, .6)
    if not m.any(): return
    g.put(m, P[2]); g.put(m & ~np.roll(m, 1, 0), P[3]); g.put(m & ~np.roll(m, -1, 0), P[1])          # a flat stain: no outline, a dark lower edge
    if r > 1.3: g.px(x - r * .5, y - r * .2, P[6], 1, 1)


@lru_cache(None)
def _ewb_throw(seed, k, heavy, n=16):
    """the drops of the splash: most thrown out over the heavy side, a few anywhere, of every size (a few small ones), at uneven speeds so they land at every distance, with gaps"""
    r = np.random.default_rng(seed + 21); O = []
    for i in range(n):
        a = heavy + r.normal(0, .75) if i % 4 else r.uniform(0, 2 * math.pi); big = i % 5 == 0; rr = (r.uniform(2.0, 2.8) if big else r.uniform(.9, 1.4) if i % 3 == 0 else r.uniform(1.3, 2.0)) * k ** .3
        O.append((a, r.uniform(.9, 2.6) * k ** .5, r.uniform(1.2, 2.8) * k ** .3, rr, r.uniform(1.0, 2.6), r.uniform(.85, 1.05)))   # angle, out speed, up speed, size, when, from where (x the rim)
    return O


def ewb_splash(st, d, f, k=EWB_K, seed=0, calm=None, hi=1.0, field_only=False, kit=None, hold=EWB_HOLD, heavy=-1.25, tongues=EWB_TONGUES, droop=0.0, shine=0.0, ndrop=16, water=None, throw=None, sheet=1.0, early=0.0, lobe=None, skew=0.0, fold=0.0, pool=1.0, tongue_pal=None):
    """the mud slaps down round him: the sheet of the splash lifts (ewb_crown), drops fly out over its heavy side and splat unevenly; a flat lobed pool of wet mud stays (still from hold on)"""
    kit = kit or KIT; f = min(f, hold); R0 = 9 * k; grow = float(np.interp(f, (0, 1, 2, 3), (.55, .85, 1.0, 1.04)))
    M = _ewb_pool(d.name, round(R0 * grow * pool, 2), seed, shine if lobe is None else lobe)
    ewb_pool(st.residue, M[PU:PU + H] > .3, seed, wet=hi, kit=kit, shine=shine)
    if field_only: return
    if f < 8: ewb_crown(st, d, f, kit, k, seed, heavy, tongues, droop, shine, water if tongue_pal is None else tongue_pal, sheet, skew, fold)
    G = {False: Goo(), True: Goo()}; g_ = 1.3 + 1.2 * shine; GW = {False: Goo(), True: Goo()}
    for j, (a, V, vz, rr, t0, rf) in enumerate(_ewb_throw(seed, k, heavy if throw is None else throw, ndrop)):
        e = f - t0 * (1 + .15 * shine) + early * (1 - j / max(1, ndrop))       # early: the first drops leave with the slap
        if e <= 0: continue
        z0 = (4 + 2.5 * shine) * k ** .6; V = V * (1 + .35 * shine); tl = (vz + math.sqrt(vz * vz + 2 * g_ * z0)) / g_; q = min(e, tl); D = R0 * rf + V * q; x, gy = FX + math.cos(a) * D, FY + 1 + math.sin(a) * D * K; zz = z0 + vz * q - g_ / 2 * q * q
        wet = water is not None and j % 2 == 0                              # with water: every other drop is of water
        if e < tl: ewb_drop((GW if wet else G)[math.sin(a) > -.2], x, gy - zz, math.cos(a) * V, -vz + g_ * q, rr, tear=shine)
        else: ewb_splat(st, x, gy, rr, a, j, kit, shine, water if wet else None)                            # it lands: a splat
    G[True].paint(st.front, kit.PAL); G[False].paint(st.back, kit.PAL)
    if water is not None: GW[True].paint(st.front, water); GW[False].paint(st.back, water)


def ewb_impact(st, d, f):
    """the mud slaps down round him: a small cream gleam, the crown of strands rises and tears into drops that splat, river stones fly out to one side, EW's pool of wet mud spreads and settles"""
    if f == 0: st.impact.disc(FX, FY - 12, 3.0, 2.6, CREAM); st.impact.disc(FX, FY - 12, 1.6, 1.4, KIT.PAL[6])
    ewb_splash(st, d, f)
    crumbs(st, st.debris if f < 6 else st.residue, d, f - .2, EWB_CHIPS, z0=12, g=2.4, cols=KIT.RIDE)


def ewb_rest(st, d, f, end, kit, k_, chips, hold, after=None, bubbles=2, **splash):
    """the pool of wet mud with the stones in it; a bubble swells and pops now and then. At the end it soaks away: the pool sinks and fades, the stones sink"""
    k = (f + 1) / NE_ if end else 0.0; T = (NF + f) if end else f % NF
    ewb_splash(st, d, hold, k_, calm=1.0, hi=1 - .75 * k, kit=kit, hold=hold, **splash)
    if after: after(st, d, k)
    if callable(chips): chips(st, clamp(k * 1.2))                            # the bow's own stones, lying still
    else: crumbs(st, st.residue, d, 99, chips, sink=clamp(k * 1.2), z0=12, g=2.4, cols=kit.RIDE)
    if k < .6:
        for i, age, life, r in cyc(T, NF, bubbles, (5, 6), 55, stop=NF if end else None):   # bubbles: a dome swells, gets a gleam, pops into a dark ring
            a = r.uniform(0, 2 * math.pi); rr = r.uniform(2, 8) * k_; x, y = FX + math.cos(a) * rr, FY + 1 + math.sin(a) * rr * K; u = age / life; s_ = 1.0 + 1.4 * min(1, u / .7)
            if u < .75: st.residue.disc(x, y, s_ + .7, (s_ + .7) * .8, kit.PAL[2]); st.residue.disc(x - .2, y - .3, s_, s_ * .8, kit.PAL[4]); st.residue.px(x - s_ * .4, y - s_ * .5, kit.PAL[6], 1, 1)
            else: st.residue.disc(x, y, s_ * .8, s_ * .6, kit.PAL[2]); st.residue.disc(x, y, s_ * .4, s_ * .3, kit.PAL[3])
    if k > .5: st.residue.a[..., 3] = (st.residue.a[..., 3] * max(0, (1 - k) / .5)).astype(np.uint8)
    if k > 0 and 'ground' in st.L: st.ground.a[..., 3] = (st.ground.a[..., 3] * (1 - k)).astype(np.uint8)


def ewb_residue(st, d, f, end=False): ewb_rest(st, d, f, end, KIT, EWB_K, EWB_CHIPS, EWB_HOLD)


def ewb_wall(st, d, f, kit=None, size=1.0):
    """the mud slaps flat on the wall: a lobed patch spreads in the wall plane with a cream gleam, it slides and drips down, drops fall to the ground and splat; it fades"""
    kit = kit or KIT
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; x, y = FX, FY - FLY; r = np.random.default_rng(33); G = Goo(); k = f / (NW_ - 1)
    grow = min(1, .55 + .25 * f); slide = .5 * max(0, f - 2); fade = 1 - clamp((f - (NW_ - 3)) / 3)
    for j in range(7):                                                      # the patch: lobes round the hit, flattened into the wall
        a = j * 2 * math.pi / 7 + r.uniform(-.3, .3); l = r.uniform(4.5, 8.0) * grow
        G.strand([(x, y + slide), (x + math.cos(a) * l * size * sx, y + slide + math.sin(a) * l * size)], tuple(q * size for q in (3.4, 2.6, 1.7)), gloss=((.15, .5),) if j in (2, 3) or (size > 1 and j in (1, 4)) else ())
    for j in range(3):                                                      # drips running down the wall
        e = f - 1 - j * .7
        if e > 0: dx_ = (j - 1) * 3.4 * sx; G.strand([(x + dx_, y + slide + 2), (x + dx_, y + slide + 4 + 2.0 * e)], (1.7, 1.4, 1.1))
    tmp = Lay(); G.paint(tmp, kit.PAL); tmp.a[..., 3] = (tmp.a[..., 3] * fade).astype(np.uint8); m = tmp.on(); st.impact.a[m] = tmp.a[m]
    if f == 0: st.flash.disc(x, y, 4 * sx + 1, 4, (90, 70, 40))
    D = Goo(); S = []
    for i in range(6):                                                      # drops fall off it to the ground
        e = f - .5 - .6 * i
        if e <= 0: continue
        dx_ = r.uniform(-4, 4) * sx; yy = y + 3 + .7 * e * e; gy = FY + r.uniform(-1, 3)
        if yy < gy: D.drop(x + dx_, yy, 0, 1, r.uniform(1.0, 1.4), 1.2 + .7 * e)
        else: S.append((x + dx_, gy, i))
    tmp = Lay(); D.paint(tmp, kit.PAL); m = tmp.on(); st.debris.a[m] = tmp.a[m]
    for x_, gy, i in S: kit.dot(st, x_, gy, 1.5, i, fade)


def draw(anim, d, phase, f):
    st = Stage()
    if phase in ('charge', 'release'):
        st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
        (ewb_charge if phase == 'charge' else ewb_release)(st, d, f)
    elif phase in ('arrow', 'arrow_start'):
        st.mark('projectile_center', FX, FY - FLY); p = Fly(d).at(7); st.mark('projectile_tip', FX + p[0], FY - FLY + p[1]); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
        if phase == 'arrow': ewb_flight(st, d, f); eb_loop_cut(st, d)
        else: eb_start(st, d, f, ewb_flight)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 12); ewb_impact(st, d, f)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY); ewb_wall(st, d, f)
    else: st.mark('impact_center', FX, FY); ewb_residue(st, d, f, end=phase == 'residue_end')
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (0, 'mud_splash'), (1, 'crown_up'), (4, 'drops_land')], 'impact_wall': [(0, 'wall_contact'), (NW_ - 1, 'mud_gone')],
          'residue_end': [(NE_ - 1, 'ground_clear')]}
    return fb_meta(phase, d, ev, NEXT, 24)


def timeline(anim, d): return fb_timeline(d, NI, NF, NE_)
