"""W bow - the Water arrow. Tier 1. Water winds round the arrow head while she draws; it flies as a glossy drop with a twisting cord of water behind it, shedding drops;
where it strikes, it bursts and a crown of water leaps up round the enemy (W's crown with its spouts and its ring of foam), falls back and leaves a small glossy puddle.
On a wall it splats flat and runs down. The game moves the arrow (260 px/s). Also the home of the water-arrow kit (wb_*) that WW_bow and WWW_bow use."""
from dirs import *
import os, glob
from WWW import Suds, drop, flat, outline, isl, edge, shift, stain, AQ, FOAM, RIM
from W import rope, put_over, crown, heads, beads, ringfoam, pond, ripple, spray, paintcrown, CROSS
from III_bow import Fly, tip, TIP, GRIP, cast_layer, dust

ID, NAME, TIER = 'W', 'Water', 1
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 16, 14, 16, 10         # frames: charge (loop), release, arrow_start, arrow (loop), impact, impact_wall, residue (loop), residue_end
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False, 'any'), 'impact_wall': (NW_, 50, False), 'residue': (NF, 80, True, 'any'), 'residue_end': (NE_, 70, False, 'any')}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
SPEED, FLY = 260., 24                                                  # px/s and px above the ground (arrow.gd, kiana.gd)
STEP = SPEED * .05                                                     # px per frame
WB_GLOW = (40, 130, 235)


class wb_At:
    """a stand-in for a direction, for W's crown kit: everything it draws stands on the point of the hit (FX, FY), the same from every side"""
    name, away, near, dx, dy = 'E', False, False, 1.0, 0.0
    def P(s, *a): return FX, FY


# ------------------------------------------------------------------------------------------------ keeping her clear
@lru_cache(None)
def wb_her_base(dn, grow=6):
    """her bow sprites (every frame of the draw and the loose, laid over each other) on the canvas, grown by `grow` px all round, feet included"""
    from PIL import Image as _I
    M = np.zeros((H + 136, W + 136), bool); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)); KI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kiana', 'bow', dn)
    for p in sorted(glob.glob(os.path.join(KI, '*.png'))): a = np.array(_I.open(p).convert('RGBA'))[..., 3] > 0; M[68 + FY - 56:68 + FY + 12, 68 + FX - 34:68 + FX + 34] |= a
    return cv2.dilate(M.astype(np.uint8), k).astype(bool)


def wb_her(dn, dx=0, dy=0):
    """that outline with her feet at (FX + dx, FY + dy) on the canvas"""
    dx, dy = int(round(dx)), int(round(dy)); B = wb_her_base(dn)
    if abs(dx) >= 68 or abs(dy) >= 68: return np.zeros((H, W), bool)
    return B[68 - dy:68 - dy + H, 68 - dx:68 - dx + W]


def wb_clear(st, d, lays, dx=0, dy=0):
    """facing S, SE, SW the bow is held in front of her: every release, trail, spray and light pixel is cut 6 px round her whole outline"""
    if d.name not in ('S', 'SE', 'SW'): return
    M = wb_her(d.name, dx, dy)
    for n in lays:
        if n in st.L: st.L[n].cut(M)
    if st.glow is not None: st.glow[M] = 0


WB_FRONT = ('S', 'SE', 'SW')                                           # the bow is held in front of her body (GUIDE_WEAPONS)


@lru_cache(None)
def wb_burst_at(dn, ring=4.0):
    """where the release bursts: the arrow head; facing the viewer the first point on the arrow's way that lies `ring` px clear of her outline grown by 6 px (as III_bow's burst_at)"""
    d = Dir(dn); t = tip(d)
    if dn not in WB_FRONT: return t
    from E_bow import eb_zone
    m = eb_zone(dn)[0]; v = Fly(d).at(1)[:2]; ux, uy = v / np.linalg.norm(v); r = int(math.ceil(ring))
    for s_ in range(120):
        x, y = t[0] + ux * s_, t[1] + uy * s_; X, Y = int(round(x)), int(round(y))
        if not m[Y - r:Y + r + 1, X - r:X + r + 1].any(): break
    return (x, y)


def wb_front_clip(st, d, phase, f, head=12.0):
    """facing the viewer: every pixel of the release, the arrow_start and the arrow (light and shadow too) is cut 6 px round her whole outline, bow and feet included, where she stands
    in this frame of the moving part (the arrow loop: where she is on its first frame, so the loop stays seamless); and the trail shows only once the head of the arrow is past her boot line (III_bow's front_clip). head = px from the projectile centre to the head"""
    if d.name not in WB_FRONT or phase not in ('release', 'arrow_start', 'arrow'): return
    from E_bow import eb_zone, eb_shift, eb_cut
    m, boot = eb_zone(d.name)
    if phase == 'release': eb_cut(st, m); return
    q = 8 + STEP * (f if phase == 'arrow_start' else NL); sx, sy = round(-q * d.dx), round(-q * d.dy); eb_cut(st, eb_shift(m, sx, sy))
    if phase == 'arrow_start':
        tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; hy = FY - FLY + round((ty - along * d.dy) * k) + d.dy * head
        if hy <= boot + sy: st.trail.cut(np.ones((H, W), bool))
        st.shadow.cut((_gx - FX - sx) * d.dx + (_gy - FY - sy) * d.dy < 4)      # no shadow behind her feet: the arrow is in front of her


# ------------------------------------------------------------------------------------------------ the water on the arrow
def wb_head(lay, x, y, ux, uy, r=3.4, wob=0.0):
    """the glossy drop that is the arrow head: round nose in front, its tail pulled back along the flight, a hard glint"""
    rr = r * (1 + .08 * wob); t = Stage().front; drop(t, x, y, rr, ux * 22, uy * 22); on = t.on()
    lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on, RIM); lay.put(on, t.a[..., :3][on]); lay.px(x - rr * .45, y - rr * .55, AQ[7], 2, 1)


def wb_cord(lay, x, y, ux, uy, f, n, L=34., w0=3.0, amp=2.2, run=None, seed=0):
    """the twisting cord of water behind the head, from the head (x, y) back along -u. Its waves and swellings stand still in the air, so here they run back with the speed of the flight"""
    run = run or STEP * n; s = np.linspace(0, 1, 60); S = L * s; nx, ny = -uy, ux
    o = amp * np.clip(S / 10, 0, 1) * (1 + .5 * s) * np.sin(2 * math.pi * (S / run * 4 - f / n * 4) + seed); sw = .78 + .30 * np.sin(2 * math.pi * (S / run * 6 - f / n * 6) + 1.3 + seed)
    w = np.maximum(.7, (w0 * (1 - s) ** .75 + .5) * sw * np.clip(S / 5 + .55, 0, 1)); X, Y = x - ux * S + nx * o, y - uy * S + ny * o
    M = rope(X, Y, w, 2 * math.pi * (s * 1.9 - f / n * 2) + seed, 2, .30); put_over(lay, M, f * 8 / n); return M[0]


def wb_shed(lay, x, y, ux, uy, f, n, L=34., cnt=8, seed=95, big=1.0):
    """drops that let go of the cord and fall: once loose they stand still in the air, so here they run back with the flight"""
    for i, age, life, r in cyc(f, n, cnt, (4.0, 6.5), seed):
        S = r.uniform(4, L * .8) + STEP * age; side = r.uniform(-1, 1) * (2 + 1.2 * age); z = r.uniform(.4, 1.6) * age - .55 * age * age; X, Y = x - ux * S - uy * side, y - uy * S + ux * side - z
        drop(lay, X, Y, (1.0, 1.4, 1.8)[i % 3] * big * (1 if age / life < .7 else .7), -ux * 3 + r.uniform(-1, 1), 1.1 * age + 1)


def wb_shadow(st, x, y, ux, uy, L, k=1.0):
    for a in range(-6, int(L), 3): q = 1 - abs(a - L * .3) / (L * .75); st.shade(x - ux * a, y - uy * a, (1.6 + 2.2 * q) * k, (1.0 + 1.3 * q) * k) if q > 0 else None


def wb_arrow(st, d, f, off=(0, 0), k=1.0, L=34., cnt=8):
    """everything stands still round the arrow: the game moves it. What it loses stays behind in the air, so in this picture it runs back with the speed of the flight"""
    x, y = FX + off[0], FY - FLY + off[1]; ux, uy = d.dx, d.dy; tr, pr = st.trail, st.projectile; wb_shadow(st, FX + off[0], FY + off[1], ux, uy, L * k, k); st.pool(FX, FY, 20 * k, WB_GLOW, .12)
    hx_, hy_ = x + ux * 9 * k, y + uy * 9 * k; wb_shed(tr, x, y, ux, uy, f, N, L * k, cnt); wb_cord(tr, hx_ - ux * 2 * k, hy_ - uy * 2 * k, ux, uy, f, N, L * k, 3.0 * k, 2.2 * k)
    for i, age, life, r in cyc(f, N, 6, (2, 4), 97):                     # flecks of foam on the cord
        S = r.uniform(6, L * k * .7) + STEP * age; X, Y = x - ux * S + uy * r.uniform(-2, 2), y - uy * S - ux * r.uniform(-2, 2) - .3 * age; tr.px(X, Y, AQ[7] if i % 2 else FOAM[2])
    wb_head(pr, hx_, hy_, ux, uy, 3.4 * k, math.sin(2 * math.pi * f / N))


def wb_arrow_start(st, d, f, art):
    """the first 78 px of the flight: the same arrow, but it comes out of the BOW: nothing lies across Kiana, and it glides from the line of the drawn arrow to the line on which the game moves it"""
    tx, ty = TIP[d.name][0], TIP[d.name][1] + FLY; along = tx * d.dx + ty * d.dy; k = (1, .84, .60, .36, .16, .04)[f]; art(st, d, (f - NL) % N, (round((tx - along * d.dx) * k), round((ty - along * d.dy) * k)))
    S = -((_gx - FX) * d.dx + (_gy - FY + FLY) * d.dy); gone = S > 8 + STEP * f - along + 2 - 2 * wavp(57, (_gx * -d.dy + _gy * d.dx) / 2.5, _gy * 0 + f, 64, 16)
    for lay in (st.trail, st.projectile): lay.cut(gone)
    b = 8 + STEP * f; wb_clear(st, d, ('trail', 'debris', 'cast'), -b * d.dx, -b * d.dy)      # her feet lie that far behind the arrow on this canvas


# ------------------------------------------------------------------------------------------------ drawing the bow
def wb_wind(lay, F, x, y, w, k=1.0, n=2, R=4.4, span=(-15, 2)):
    """strands of water that wind round the arrow: behind it darker, in front lighter. w = 0..1 of the loop"""
    for j in range(n):
        P = []
        for a in np.linspace(span[0], span[1], 26): th = 2 * math.pi * (w * 2 + a / 11) + j * 2 * math.pi / n; r = R * k * (.55 + .45 * clamp((a - span[0]) / 6)); P.append((F.at(a * k, r * math.cos(th), r * math.sin(th)), th))
        for (p, t0), (q, t1) in zip(P, P[1:]): front = p[2] + q[2] > 0; lay.line([(x + p[0], y + p[1]), (x + q[0], y + q[1])], (AQ[5] if math.sin(t0) < 0 else AQ[4]) if front else AQ[2], 2 if front and k > 1.2 else 1)


def wb_charge(st, d, f, k=1.0, drops=10, seed=42):
    """water is drawn in from the front and winds round the arrow head into a glossy drop"""
    F = Fly(d); x, y = tip(d); lay = cast_layer(st, d); w = f / NC; v = F.at(1); n = math.hypot(v[0], v[1]) or 1; ux, uy = v[0] / n, v[1] / n
    for i, age, life, r in cyc(f, NC, drops if d.name != 'S' else 0, 6, seed):      # (facing S they would all vanish into her outline)                   # drops drawn in from the front, never across her face
        a = d.ang + r.uniform(-1.7, 1.7); r0 = r.uniform(16, 27) * k; t = age / life; q = r0 * (1 - t) ** 1.4 + 4; e = a + t * 1.2; X, Y = x + math.cos(e) * q, y + math.sin(e) * q * .9; e0 = e - .3; q0 = q + 5
        drop(lay, X, Y, (1.0, 1.4, 1.7)[i % 3], X - x - math.cos(e0) * q0, Y - y - math.sin(e0) * q0 * .9)
    for i, age, life, r in cyc(f, NC, 3 if d.name != 'S' else 0, 5, 41): q = (0, 1, 2, 1, 0)[int(age)]; a = r.uniform(0, 6.28); X, Y = x + math.cos(a) * 7 * k, y + math.sin(a) * 6 * k; lay.px(X - q, Y, AQ[6], 2 * q + 1, 1); lay.px(X, Y - q, AQ[6], 1, 2 * q + 1); lay.px(X, Y, AQ[7])
    st.pool(x, FY + d.dy * 12, 18 * k, WB_GLOW, .13)
    wb_clear(st, d, (lay is st.cast_back and 'cast_back' or 'cast',)); wb_wind(lay, F, x, y, w, k); wb_head(lay, x + ux * 2, y + uy * 2, ux, uy, 3.2 * k)


def wb_release(st, d, f, k=1.0, art=None):
    """the string is let go: a ring of water jumps off the arrow head across its way, drops are flung forward, a fine spray hangs and sinks"""
    F = Fly(d); x, y = wb_burst_at(d.name); lay = cast_layer(st, d); q_ = (f + 1) / NR; ux, uy = d.dx, d.dy; T = wavp(61, _gx / 4 - d.dx * f, _gy / 3 - d.dy * f, 128, 160) + .8 * wavp(63, _gx / 2.2 - d.dx * f, _gy / 1.8, 224, 256)
    if f:                                                             # spray: shot forward, then it sinks
        c = F.at(8 + 22 * (1 - .68 ** f)); q = np.hypot((_gx - x - c[0]) / (8 + 10 * abs(d.dx) * q_ + 4 * q_), (_gy - y - c[1] - 10 * q_ ** 2) / (5 + 8 * abs(d.dy) * q_ + 4 * q_)); dust(lay, np.clip(1 - q * q, 0, 1) * (1.1 - .95 * q_) * k, T, .50, FOAM)
    R_, th = ((5, 2), (9, 2), (12, 1), (13, 1), (0, 0), (0, 0), (0, 0), (0, 0))[f]
    if R_:
        R_ *= k * (.8 if d.near else 1); P = [F.at(10 + 6 * f + 3 * math.cos(a), R_ * math.sin(a), R_ * math.cos(a) * .9) for a in np.linspace(0, 2 * math.pi, 61)]; gp = wavp(62, np.arange(60)[None] / 5., np.full((1, 60), 3 + f * .2), 32, 32)[0]
        for back_ in (True, False):
            for i in range(60):
                a, b = P[i], P[i + 1]
                if (a[2] < 0) == back_ and not (f > 1 and gp[i] > 1.5 - .45 * f): lay.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], (AQ[6] if f < 2 else AQ[5]) if not back_ else AQ[3], th)
    r = np.random.default_rng(64)
    for i in range(int(12 * k)):                                       # drops flung forward along the shot
        a = d.ang + r.uniform(-.75, .75); v = r.uniform(5, 11); vz = r.uniform(-.5, 2.5); t = f + r.uniform(0, .8); X = x + math.cos(a) * (v * t + 4); Y = y + math.sin(a) * (v * t + 4) - vz * t + .55 * t * t
        if t < 5.5 and Y < FY + d.dy * 30 + 6: drop(st.debris if d.name != 'N' else lay, X, Y, (1.1, 1.5, 1.9)[i % 3] * (1 if t < 3.5 else .7), math.cos(a) * v, math.sin(a) * v + 1.1 * t - vz)
    if f < 2:                                                         # the water arrow leaves the string
        hx_, hy_ = x + ux * (7 + 9 * f) * k, y + uy * (7 + 9 * f) * k; wb_cord(lay, hx_ - ux * 2, hy_ - uy * 2, ux, uy, f, N, (14 + 8 * f) * k, 2.6 * k, 1.2 * k)
    st.pool(x + d.dx * 8, FY + d.dy * 22, 24 * k, WB_GLOW, (.20, .22, .17, .12, .08, .04, .02, 0)[f]); wb_clear(st, d, ('cast', 'cast_back', 'debris'))
    if f < 2: wb_head(lay, hx_, hy_, ux, uy, 3.4 * k)                 # the arrow itself stays: it is on the bow


# ------------------------------------------------------------------------------------------------ the hit
def wb_burst(st, f, k=1.0, n=12, seed=81):
    """the arrow bursts at the point of contact, 14 px above the ground: a white blink, a flower of water and drops flung all round"""
    x, y = FX, FY - 14
    if f < 3:
        R = (4, 8, 11)[f] * k; T = Stage().front; B = Suds(None)
        for j in range(7): a = j * 2 * math.pi / 7 + .4; B.scr(x + math.cos(a) * R, y + math.sin(a) * R * .8, (3.2, 2.6, 1.6)[f] * k)
        if f == 0: B.scr(x, y, 4.5 * k)
        m = B.mask(isle=3); st.impact.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m, RIM); B.draw(st.impact, m, [AQ[3], AQ[4], AQ[5], AQ[6], AQ[7], AQ[7]] if f == 0 else [AQ[2], AQ[3], AQ[4], AQ[5], AQ[6], AQ[7]])
    r = np.random.default_rng(seed)
    for i in range(int(n * k)):
        a = r.uniform(0, 2 * math.pi); v = r.uniform(3, 7) * k; vz = r.uniform(1.5, 4.5); t = f + r.uniform(0, .6); z = 14 + vz * t - .6 * t * t
        if z > 0 and t < 7: drop(st.debris, x + math.cos(a) * (v * t + 3), FY + math.sin(a) * (v * t + 3) * K - z, (1.1, 1.5, 2.0)[i % 3], math.cos(a) * v, math.sin(a) * v * K - vz + 1.2 * t)


def wb_crown(st, T, rel, stop, up, foam, tear, R=12.5, top=30.):
    """W's crown of water round the point of the hit: the far half behind the enemy, the near half in front of him"""
    D = wb_At(); bk, fr = st.back, st.front; F = None
    if foam > .1: F, B = ringfoam(D, T, R, foam, 1 + .55 * (1 - up) * tear)
    if F is not None and up <= .2: ripple(st, D, R * (1.1 + .9 * (1 - foam)), foam)
    if up <= .2 or F is None: return
    C = crown(D, T, rel, stop, R * (.8 + .2 * up) if not tear else R * (1 + .35 * (1 - up)), top, up, tear); far = C[0] & (C[5] <= 0); near = C[0] & (C[5] > 0)
    bf = B.mask(isle=8); paintcrown(bk, C, T, far); B.draw(bk, bf & ~near & ~far); outline(bk, far | bf)
    hb, hf = heads(D, T, rel, stop, R, top, up if not (tear and up < .5) else 0); hm = hb.mask(isle=3); bk.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm, RIM); hb.draw(bk, hm, up=.1)
    bd = beads(D, T, rel, stop, R, top, up) if not (tear and up < .5) else ()
    for x, y, r, vx, vy, nr in bd:
        if not nr: drop(bk, x, y, r, vx, vy)
    paintcrown(fr, C, T, near); fm = F.mask(isle=8); F.draw(fr, fm, up=.08); allw = near | fm; m = cv2.dilate(allw.astype(np.uint8), CROSS).astype(bool) & ~allw; fr.put(m, RIM)
    hm = hf.mask(isle=3); fr.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm, RIM); hf.draw(fr, hm, up=.1)
    for x, y, r, vx, vy, nr in bd:
        if nr: drop(fr, x, y, r, vx, vy)


WB_UP = (.45, .80, 1, 1, 1, 1, 1, .92, .70, .38, .10, 0, 0, 0, 0, 0)       # how much of its height the crown has, impact frame by frame
WB_FOAM = (.6, .9, 1, 1, 1, 1, 1, .96, .82, .60, .42, .28, .16, .08, 0, 0)
WB_WET = (.15, .35, .55, .75, .90, 1)


def wb_impact(st, f):
    T = f - 2; D = wb_At(); pond(st, D, T, WB_WET[min(f, 5)], 0); wb_burst(st, f)
    wb_crown(st, T, -2, 4, WB_UP[f], WB_FOAM[f], f >= 6)
    if WB_UP[f] > 0: spray(st, D, T, -2, 4, 12.5, 0)
    st.shade(FX, FY + 1, 17 * max(.3, WB_UP[f]), 9 * max(.3, WB_UP[f])) if WB_UP[f] > .1 else None; st.pool(FX, FY - 4, 34 * (.5 + .5 * WB_UP[f]), WB_GLOW, .24 * max(WB_UP[f], .3 * (f < 3)))


def wb_thin(st, least=26):
    """a stain that is almost gone does not fade to a haze: it thins out into single pixels, each still clearly there"""
    for lay in (st.ground, st.residue):
        A = lay.a[..., 3]; low = (A > 0) & (A < least)
        if not low.any(): continue
        keep = low & ((np.sin(_gx * 12.9898 + _gy * 78.233) * 43758.5453) % 1 < A / least); lay.a[..., 3][keep] = least; lay.a[low & ~keep] = 0


def wb_residue(st, f, n, gone=0.0):
    pond(st, wb_At(), f * 8 / n, 1, gone * 1.2); wb_thin(st)


# ------------------------------------------------------------------------------------------------ the hit on a wall
WB_LEAN = .45                                                          # how far the splat on a wall leans back toward where the arrow came from


def wb_wall(st, d, f, k=1.0, petals=9, seed=7, lean=0.0):
    """the water arrow splats flat on a wall: a star of water sticks there, its arms run down in drips, drops fall off; at the foot a little wet.
    lean: the arms that point back toward where the arrow came from are longer, and water thrown back off the wall spatters the sand on that side, so no two directions look alike"""
    sx = .46 if abs(d.dx) > .9 else .78 if abs(d.dx) > .1 else 1.0; lay = st.impact; x, y = FX, FY - FLY; r = np.random.default_rng(seed); M = np.zeros((H, W), bool); hi = np.zeros((H, W), bool); g = (1.0, 1.1, 1.0)[min(f, 2)] if f < 3 else 1.0
    fade = clamp(1 - (f - 7) / 6)
    for i in range(petals):
        a = 2 * math.pi * (i + r.uniform(-.3, .3)) / petals; L = r.uniform(6, 12) * k * g * (.6 if f == 0 else 1) * (1 - lean * (math.cos(a) * d.dx + math.sin(a) * d.dy)); w = r.uniform(1.6, 2.6) * k; ca, sa = math.cos(a) * sx, math.sin(a)
        P = np.array([(x - sa * w * .9 / max(sx, .5) * sx, y + ca / sx * w * .9 * sx), (x + ca * L, y + sa * L), (x + sa * w * .9, y - ca * w * .9)], np.float32); m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(P).astype(np.int32)], 1); M |= m.astype(bool)
        if sa > -.2 and f >= 2:                                        # the arm runs down the wall
            run = min(FY - (y + sa * L) - 1, 1.2 * (f - 2) ** 1.6 * r.uniform(.7, 1.3) * 3)
            if run > 1 and fade > .2: tx, ty = x + ca * L, y + sa * L; lay.line([(tx, ty), (tx, ty + run)], AQ[3], 2 if i % 2 else 1); lay.line([(tx - .5, ty), (tx - .5, ty + run - 1)], AQ[5], 1); drop(lay, tx, ty + run, 1.4, 0, 3) if ty + run < FY - 1 else None
    M |= np.hypot((_gx - x) / sx, _gy - y) < (4.2 * k if f else 3 * k)
    if fade < 1: M &= wavp(66, _gx / 2.5, _gy / 2.5, 64, 64) * .5 + .5 < fade * 1.25
    if M.any():
        lay.put(cv2.dilate(M.astype(np.uint8), CROSS).astype(bool) & ~M, RIM); lay.put(M, AQ[3]); lay.put(M & ~shift(M, 1, 1), AQ[5]); lay.put(M & ~shift(M, -1, -1), AQ[2]); lay.put(M & (np.hypot((_gx - x + 1.5) / sx, _gy - y + 1.5) < 1.6 * k), AQ[7] if f < 4 else AQ[6])
    if f < 2: lay.put(np.hypot((_gx - x) / sx, _gy - y) < (5, 3.5)[f] * k, AQ[7])
    rr = np.random.default_rng(seed + 1)
    for i in range(int(9 * k)):                                        # drops: back off the wall, then down
        a = d.ang + math.pi + rr.uniform(-1.2, 1.2); v = rr.uniform(2, 5); t = f + rr.uniform(0, .5); z = FLY + rr.uniform(-4, 6) + rr.uniform(0, 3) * t - .7 * t * t
        if z > 0 and t < 6: drop(st.debris, x + math.cos(a) * v * t, FY + math.sin(a) * v * t * K - z, (1.1, 1.5, 1.8)[i % 3], math.cos(a) * v, 1.4 * t)
    if lean and f >= 2:                                                # water thrown back off the wall spatters the sand on the side the arrow came from
        rs = np.random.default_rng(seed + 5); S_ = np.zeros((H, W), bool); b0 = math.atan2(-d.dy, -d.dx)
        for i in range(int(11 * k)):
            a = b0 + rs.uniform(-1.1, 1.1); q = rs.uniform(6, 17) * min(k, 1.3); t0 = 2 + i % 4; rr_ = rs.uniform(.9, 1.9) * min(k, 1.2)
            if f >= t0: S_ |= np.hypot(_gx - FX - math.cos(a) * q, (_gy - FY - math.sin(a) * q * K) / .7) < rr_
        if S_.any(): stain(st, S_, .26 * clamp(1 - (f - 9) / 5))
    if f >= 4: pond(st, wb_At(), f, clamp((f - 3) / 4) * .55 * k, clamp((f - 9) / 5)); wb_thin(st)
    st.pool(FX, FY, 26 * k, WB_GLOW, (.36, .40, .32, .24, .18, .12, .08, .05, .03, 0, 0, 0, 0, 0)[f])


# ------------------------------------------------------------------------------------------------
def wb_marks(st, d, phase):
    if phase in ('charge', 'release'): st.mark('caster_feet', FX, FY); st.mark('bow_release', FX + TIP[d.name][0], FY + TIP[d.name][1]); st.mark('bow_hand', FX + GRIP[d.name][0], FY + GRIP[d.name][1]); st.mark('projectile_start', FX + 8 * d.dx, FY - FLY + 8 * d.dy)
    elif phase in ('arrow', 'arrow_start'): st.mark('projectile_center', FX, FY - FLY); st.mark('projectile_tip', FX + d.dx * 13, FY - FLY + d.dy * 13); st.mark('ground_contact', FX, FY); st.mark('shadow_center', FX, FY)
    elif phase == 'impact': st.mark('impact_center', FX, FY); st.mark('contact_point', FX, FY - 14)
    elif phase == 'impact_wall': st.mark('projectile_center', FX, FY - FLY); st.mark('impact_center', FX, FY - FLY); st.mark('ground_contact', FX, FY)
    else: st.mark('impact_center', FX, FY)


def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': wb_charge(st, d, f)
    elif phase == 'release': wb_release(st, d, f)
    elif phase == 'arrow': wb_arrow(st, d, f)
    elif phase == 'arrow_start': wb_arrow_start(st, d, f, wb_arrow)
    elif phase == 'impact': wb_impact(st, f)
    elif phase == 'impact_wall': wb_wall(st, d, f, lean=WB_LEAN)
    else: wb_residue(st, f, NF, 0 if phase == 'residue' else (f + 1) / NE_)
    wb_front_clip(st, d, phase, f)                                     # facing S, SE, SW: nothing on her, the trail only past her boots
    return st


def wb_meta(d, phase, ev, footprint, NE=NE_):
    m = {'events': ev.get(phase, []), 'next': {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}[phase]}
    if phase == 'release': m['starts_together_with'] = 'arrow_start'
    if phase in ('arrow', 'arrow_start'): m.update(origin='projectile_center', projectile={'made_for_speed_px_per_s': SPEED, 'height_above_ground_px': FLY, 'moved_by': 'game'}, collision={'shape': 'circle', 'radius_px': 3, 'center': 'projectile_center'})
    if phase in ('arrow', 'arrow_start') and d.away: m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if phase == 'impact_wall': m.update(origin='projectile_center')
    if phase == 'impact': m['depth_relative_to'] = 'target'             # back = behind the enemy, front = before him
    if phase in ('impact', 'residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'radius_px': footprint, 'radius_y_px': round(footprint * K)})
    return m


def meta(anim, d, phase):
    return wb_meta(d, phase, {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'splash_rises'), (7, 'splash_falls'), (NI - 4, 'splash_down')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}, 22)


SHOT, HIT, FLIGHT = 720, 1220, 500                                     # ms in the preview


def wb_timeline(d, ni=NI, nf=NF, msf=80, end=2500):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY)
    return {'len': 3000, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 450}], 'moments': [250, 550, 750, 850, 1000, 1170, 1300, 1500, 2200],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': HIT + 50 * ni, 'until': end, 'pos': at}, {'part': 'residue_end', 'at': end, 'pos': at}]}


def timeline(anim, d): return wb_timeline(d)


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
