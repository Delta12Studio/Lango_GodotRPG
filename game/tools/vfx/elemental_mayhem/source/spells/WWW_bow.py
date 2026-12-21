"""WWW bow - the Tidal Wave arrow. Tier 3. The arrow flies as a heavy deep blue jet with a crest of white foam riding on top of it, like a small breaker, throwing spray.
Where it strikes, the water bursts, and out of the burst WWW's breaker rears up behind the enemy, curls over and crashes down on him; the white water runs out far beyond him and
lies there in pools that drain away (WWW's own wave, crash and pools, for every direction). On a wall it splats wide and runs down. The water-arrow kit is W_bow's (wb_*)."""
from dirs import *
from WWW import Suds, drop, flat, outline, isl, edge, shift, stain, AQ, FOAM, RIM
import WWW as _W
from W import CROSS
from W_bow import wb_At
from III_bow import Fly, tip, TIP, GRIP
from W_bow import (wb_head, wb_shed, wb_shadow, wb_arrow_start, wb_charge, wb_release, wb_burst, wb_wall, wb_marks, wb_clear, wb_thin, wb_burst_at, wb_front_clip, WB_GLOW, WB_LEAN, STEP, SPEED, FLY)
from WW_bow import wwb_cord

ID, NAME, TIER = 'WWW', 'Tidal Wave', 3
NC, NR, NL, N, NI, NW_, NF, NE_ = 12, 8, 6, 12, 21, 14, 16, 10
PH = {'charge': (NC, 50, True), 'release': (NR, 50, False), 'arrow_start': (NL, 50, False), 'arrow': (N, 50, True), 'impact': (NI, 50, False), 'impact_wall': (NW_, 50, False), 'residue': (NF, 100, True), 'residue_end': (NE_, 80, False)}
ANIMS = {'bow': {'dirs': tuple(DIRS), 'phases': PH, 'kind': 'bow_attack', 'body': 'bow'}}
WWWB_K = 1.5                                                           # how much bigger than the Water arrow


# ------------------------------------------------------------------------------------------------ the arrow: a jet with a breaking crest on it
def wwwb_crest(lay, x, y, ux, uy, f, n, L=56., w0=4.4, amp=1.6):
    """white water riding on top of the jet, the way the crest rides on a breaker: lumps that churn in place on the upper side, thickest just behind the head"""
    run = STEP * n; s = np.linspace(0, 1, 70); S = L * s; nx, ny = -uy, ux
    o = amp * np.clip(S / 12, 0, 1) * (1 + .6 * s) * np.sin(2 * math.pi * (S / run * 3 - f / n * 3)); sw = .86 + .20 * np.sin(2 * math.pi * (S / run * 6 - f / n * 6) + 1.3)
    w = np.maximum(.8, (w0 * (1 - s) ** .7 + .6) * sw * np.clip(S / 5 + .6, 0, 1)); X, Y = x - ux * S + nx * o, y - uy * S + ny * o; B = Suds(None)
    for i in range(24):
        j = 2 + i * 2; q = i / 23; ch = math.sin(2 * math.pi * (f / n * 2 + i * .37)); r = (3.4 - 2.2 * q) * (1 + .16 * ch)
        if S[j] > L * .78: break
        B.scr(X[j], Y[j] - w[j] * (.70 if abs(uy) < .8 else .25) - .55 * r - .7 * ch, r, 0)
        if i % 3 == 1 and q < .6: B.scr(X[j] - ux * 1.5, Y[j] - w[j] * (.70 if abs(uy) < .8 else .25) - 1.3 * r - .5 * ch, r * .55, 0)      # the crest throws up small heads
    m = B.mask(isle=3)
    if m.any(): lay.put(cv2.dilate(m.astype(np.uint8), CROSS).astype(bool) & ~m & ~lay.on(), RIM); B.draw(lay, m, up=.08)


def wwwb_spume(lay, x, y, ux, uy, f, L=56.):
    """spray torn off the crest: thrown up and back, then it stands in the air and falls, so it runs back with the flight"""
    for i, age, life, r in cyc(f, N, 10, (3, 5.5), 131):
        S = r.uniform(4, L * .6) + STEP * age; side = r.uniform(-.6, .6) * (2 + 1.5 * age); z = 3 + r.uniform(1.5, 3.2) * age - .55 * age * age; X, Y = x - ux * S - uy * side, y - uy * S + ux * side - z
        if z > -6: drop(lay, X, Y, (1.0, 1.4, 1.8, 1.2)[i % 4], -ux * 3, 1.1 * age - 2.5)


def wwwb_arrow(st, d, f, off=(0, 0), k=WWWB_K, L=56.):
    x, y = FX + off[0], FY - FLY + off[1]; ux, uy = d.dx, d.dy; tr, pr = st.trail, st.projectile; wb_shadow(st, FX + off[0], FY + off[1], ux, uy, L, k); st.pool(FX, FY, 30 * k, WB_GLOW, .14)
    hx_, hy_ = x + ux * 10 * k, y + uy * 10 * k; wb_shed(tr, x, y, ux, uy, f, N, L, 14, 95, 1.25); wwwb_spume(tr, x, y, ux, uy, f, L)
    wwb_cord(tr, hx_ - ux * 2 * k, hy_ - uy * 2 * k, ux, uy, f, N, L, 4.4, 1.6); wwwb_crest(tr, hx_ - ux * 2 * k, hy_ - uy * 2 * k, ux, uy, f, N, L)
    wb_head(pr, hx_, hy_, ux, uy, 3.4 * 1.35)


# ------------------------------------------------------------------------------------------------ the hit: WWW's breaker rears up out of the burst and crashes over the enemy
RISE = (None, None, None, 0, 2, 4, 5)                                  # impact frames 0-2: the sheet the arrow bursts into; 3-6: WWW's grow, quickly; from 7 on: its crash
CR = 7


WWWB_SHEET = ((14, .62, 1.18, 0), (27, .92, 1.02, .35), (38, 1.06, .92, .75), (42, 1.12, .86, 1.0))      # frame: length of the sheet, how far it fans out to each side (radians), how steep it rears (radians), curl of the rim


def wwwb_sheet(st, d, f, fade=1.0):
    """the arrow bursts into a sheet of water that fans out from the point of the hit and rears up, open toward the way of the shot: wide and thin, its torn rim already
    curling forward, spray flying off it. Its far part goes behind the enemy, its near part before him"""
    R, A, el, cu = WWWB_SHEET[f]; na, nr = 37, 10; Av = np.linspace(-A, A, na); r = np.random.default_rng(140); x0, y0 = FX, FY - 14
    jag = 1 + .18 * np.sin(Av * 9.1 + 1.1) + .10 * np.sin(Av * 17.3 + 2.3 + f * .7); Rl = R * jag * (1 - .35 * (Av / A) ** 2) * fade
    def pt(i, q):
        a = Av[i]; rho = Rl[i] * q; e = el - .55 * cu * q ** 2; c = rho * math.cos(e); u, v, z = c * math.cos(a), c * math.sin(a), 14 + rho * math.sin(e) - cu * 5 * q ** 3
        return FX + d.dx * u + d.ax * v, FY + d.dy * u + d.ay * v - z, FY + d.dy * u + d.ay * v
    LAY = {True: (np.zeros((H, W), np.uint8), np.zeros((H, W), np.float32)), False: (np.zeros((H, W), np.uint8), np.zeros((H, W), np.float32))}
    for i in range(na - 1):
        for j in range(nr - 1):
            q0, q1 = j / (nr - 1), (j + 1) / (nr - 1); P4 = [pt(i, q0), pt(i + 1, q0), pt(i + 1, q1), pt(i, q1)]; near = np.mean([p[2] for p in P4]) > FY
            t = .32 + .40 * q1 ** 1.2 + .10 * math.sin(i * 1.7 + f) - .10 * (not near); m, T = LAY[near]; k = np.zeros((H, W), np.uint8); cv2.fillPoly(k, [np.round(np.array([p[:2] for p in P4], np.float32)).astype(np.int32)], 1); m |= k; T[k > 0] = t
    fl = wavp(141, _gx / 2.5 - d.dy * f, _gy / 6 + d.dx * f, 64, 64)
    for near, (m, T) in LAY.items():
        on = isl(m.astype(bool), 6); lay = st.front if near else st.back
        if not on.any(): continue
        lay.put(cv2.dilate(on.astype(np.uint8), CROSS).astype(bool) & ~on & ~lay.on(), RIM); flat(lay, on, np.clip(T + .14 * (fl > .55) - .08 * (fl < -.6), .03, .999), AQ, .4, 4); lay.put(isl(edge(on, 0, -1), 2), AQ[6])
    B = {True: Suds(None), False: Suds(None)}
    for i in range(1, na - 1, 2):                                       # foam on the torn rim
        x, y, gy = pt(i, 1.0); g = (1.0 + 1.2 * (1 - abs(Av[i] / A)) * (.6 + .4 * math.sin(i * 2.1 + f))) * (.6 + .4 * fade)
        if g > .7: B[gy > FY].scr(x, y, g, 0)
    for near, b in B.items():
        lay = st.front if near else st.back; fm = b.mask(isle=3)
        if fm.any(): lay.put(cv2.dilate(fm.astype(np.uint8), CROSS).astype(bool) & ~fm & ~lay.on(), RIM); b.draw(lay, fm, up=.08)
    for i in range(18):                                               # spray off the rim, flying on the way of the sheet
        j = int(r.uniform(0, na - 1)); t = f + r.uniform(0, 1) - .3; v = r.uniform(2.5, 5.5)
        if t <= 0: continue
        x, y, gy = pt(j, 1.0); a = Av[j]; e = el - .55 * cu; vu, vv, vz = v * math.cos(e) * math.cos(a), v * math.cos(e) * math.sin(a), v * math.sin(e) * .8; z = vz * t - .7 * t * t
        X, Y = x + (d.dx * vu + d.ax * vv) * t, y + (d.dy * vu + d.ay * vv) * t - z; drop(st.debris, X, Y, (1.0, 1.4, 1.9)[i % 3], d.dx * vu + d.ax * vv, d.dy * vu + d.ay * vv - vz + 1.4 * t)


def wwwb_backfix(st, d, f, k=1.0):
    """facing away the breaker is seen from behind: it must still read as a wave that breaks away from us. A wide hump, its crest highest left of the middle (right of it facing NE),
    sloping down to both sides, the flanks running out low to the ground; the back face dark at the foot and lighter toward the crest, with streaks running up slantwise into it;
    over the top the lip spills away from us: white foam and spray burst up and beyond the top edge"""
    L = [n for n in ('back', 'front', 'impact') if n in st.L]; M = np.zeros((H, W), bool)
    for n in L: M |= st.L[n].a[..., 3] > 0
    cnt = M.sum(0); cols = np.flatnonzero(cnt >= 3)
    if len(cols) < 12: return
    xl, xr = cols[0], cols[-1]; wd = max(1, xr - xl); has = M.any(0); top = np.where(has, M.argmax(0), H); bot = np.where(has, H - 1 - M[::-1].argmax(0), 0); yb = int(np.percentile(bot[cols], 85)); ht = max(1, yb - top[cols].min())
    hi = -1 if d.name in ('N', 'NW') else 1
    if d.name == 'N':                                                 # straight from behind: a wide low hump, wider than the wave, its flanks run out to the ground
        yb = int(np.percentile(bot[cols], 97)); c = (xl + xr) / 2; hw = (xr - xl) / 2 * 1.24; ht = min(ht, 2 * hw / 1.62) * (1 if f <= CR + 3 else max(.5, 1 - .18 * (f - CR - 3)));      # as it crashes away from us it sinks
        xl, xr = int(c - hw), int(c + hw); wd = max(1, xr - xl); t0 = .40
        t = (np.arange(W) - xl) / wd; sp = np.where(t < t0, t0, 1 - t0); e = np.clip(1 - ((t - t0) / sp) ** 2, 0, 1) * ((t >= 0) & (t <= 1))
        hh = ht * e ** .85 * (1 + .04 * np.sin(t * 23 + f * .8) + .05 * np.sin(t * 41 - f * 1.3) * (1 - e))      # the flanks ragged where water sheets off them
        if k >= 1:
            bw = yb + 4 * e ** .5 - 1; Mh = (_gy <= bw[None, :]) & (_gy > bw[None, :] - hh[None, :]);      # its foot follows the ground, nearer to us in the middle
            inn = cv2.erode(Mh.astype(np.uint8), CROSS).astype(bool); st.back.put(Mh & ~M, AQ[2])
            for n in L: a_ = st.L[n].a; rm = inn & (a_[..., 3] > 0) & np.all(a_[..., :3] == np.array(RIM[:3]), -1); a_[rm] = (*AQ[2][:3], 255)      # the old outline, now inside the hump
            M |= Mh; has = M.any(0); top = np.where(has, M.argmax(0), H)
        tgt = yb - hh
    else:
        t0 = .36 if hi < 0 else .64; t = (np.arange(W) - xl) / wd; sp = np.where(t < t0, t0, 1 - t0); e = np.clip(1 - ((t - t0) / sp) ** 2, 0, 1)
        p = 1 - (1 - (.12 + .88 * e ** .8 + .035 * np.sin(t * 19 + f * .8) * e)) * .5; tgt = yb - p * ht
    nt = np.where(has, np.maximum(top, top + k * (tgt - top)), H); cut = _gy < nt[None, :]
    for n in L: st.L[n].cut(cut)
    M &= ~cut
    if not M.any(): return
    has = M.any(0); nt = np.where(has, M.argmax(0), H)
    wat = {}
    for n in L:
        a = st.L[n].a; c = a[..., :3]; w_ = np.zeros((H, W), bool)
        for col in AQ[:6]: w_ |= (a[..., 3] == 255) & np.all(c == col, -1)
        wat[n] = w_
    q = np.clip((yb - _gy) / np.maximum(yb - nt[None, :], 1), 0, 1); sl = .55 * hi; al = _gy * math.cos(sl) - _gx * math.sin(sl); ac = _gx * math.cos(sl) + _gy * math.sin(sl)
    st_ = wavp(151, ac / 3.2, al / 16 + f * .9, 64, 64); T = .08 + .36 * q + .16 * (st_ > .35) + .09 * (st_ > .9) - .06 * (st_ < -.5) + .28 * q ** 3
    for n in L:
        if wat[n].any(): flat(st.L[n], wat[n], np.clip(T, .03, .999), AQ[:6], .4, 4)
    B = Suds(None); r = np.random.default_rng(152); lay = st.front; kk = .5 + .5 * k
    for x in range(xl + 1, xr, 2):                                    # the lip on the new top, thick at the crest, thin down the flanks
        if not has[x]: continue
        y = int(nt[x]); ex = e[x]; rr = (1.1 + 2.7 * ex + .5 * math.sin(x * .9 + f)) * kk
        if rr < .9: continue
        B.scr(x, y + 1, rr, 0)
        if ex > .35:                                                  # spilling over the far side: foam heaped up and beyond the edge, boiling
            for j in (1, 2, 3, 4):
                if ex < .30 + .17 * j: break
                b = math.sin(x * 1.7 + j * 2.3 + f * 1.3); B.scr(x + hi * .8 * j + .8 * b, y - rr * .7 - 2.6 * j - 1.6 * (b > .3), rr * (.86 - .15 * j) * (1 + .15 * b), 0)
    fm = B.mask(isle=4)
    for i in range(22):                                               # spray thrown up and away off the crest
        t_ = r.uniform(-1, 1) * .8; x = int(xl + wd * clamp(t0 + t_ * sp[int(xl + wd * t0)], .05, .95)); ph = (f * .9 + r.uniform(0, 3)) % 3.2; v = r.uniform(1.6, 3.6)
        if not has[x] or e[x] < .25: continue
        y = nt[x] - 4 * e[x]; drop(st.debris, x + hi * .5 * v * ph + t_ * 2 * ph, y - v * 1.7 * ph + .45 * ph * ph, (1.0, 1.4, 1.8)[i % 3], hi * .5 * v + t_ * 2, -1.7 * v + .9 * ph)
    for side in (-1, 1):                                              # water sliding off the low flanks
        x0 = xl if side < 0 else xr
        for j in range(3):
            ph = (f + j * 1.1) % 3.3; x = x0 + side * (1 + 1.6 * ph + j); y = bot[x0] - 2 - 2 * j - 2.5 * ph + .8 * ph * ph
            if 0 <= int(x) < W: drop(st.debris, x, y, (1.0, 1.3)[j % 2], side * 1.5, -1 + ph)
    allm = M | fm; lay.put(cv2.dilate(fm.astype(np.uint8), CROSS).astype(bool) & ~fm & ~M, RIM); B.draw(lay, fm, up=.1)
    rim = cv2.dilate(M.astype(np.uint8), CROSS).astype(bool) & ~allm & (_gy < nt[None, :] + 3)
    lay.put(rim & ~st.front.on(), RIM)


def wwwb_impact(st, d, f):
    if f < 3: st.pool(FX, FY - 8, 46, WB_GLOW, (.40, .30, .18)[f]); wwwb_sheet(st, d, f)
    if f == 0: st.impact.put(np.hypot(_gx - FX, (_gy - FY + FLY) * 1.2) < 5, AQ[7]); st.impact.put(np.hypot(_gx - FX, (_gy - FY + FLY) * 1.2) < 2.5, hx('#ffffff'))
    if 3 <= f < CR: hw, k, c, tl_ = _W.GROW[RISE[f]]; _W.wave(st, d, RISE[f] - 6, hw, k, c, rel=_W.REL, tail=tl_)
    elif f >= CR: _W.crash(st, d, f - CR)
    if f == 3: wwwb_sheet(st, d, 3, .55)
    if d.away and 3 <= f < CR + 9: wwwb_backfix(st, d, f, 1.0 if f < CR + 6 else clamp(1 - (f - CR - 5) / 4))


def wwwb_residue(st, d, phase, f):
    if phase == 'residue': _W.pool(st, d, f / NF, _W.FULL)
    else: k = (f + 1) / NE_; _W.pool(st, d, (f + 1) * .8 / NF, _W.FULL * (1 - k * 1.1), foam=max(0, 1 - 1.6 * k), wet=clamp((1 - k) * 2.2)); wb_thin(st)


# ------------------------------------------------------------------------------------------------
def draw(anim, d, phase, f):
    st = Stage(); wb_marks(st, d, phase)
    if phase == 'charge': wb_charge(st, d, f, WWWB_K if d.name != 'S' else 1.15, 16)      # facing S the drop sits over her legs: keep it small there
    elif phase == 'release': wb_release(st, d, f, WWWB_K)
    elif phase == 'arrow': wwwb_arrow(st, d, f)
    elif phase == 'arrow_start': wb_arrow_start(st, d, f, wwwb_arrow)
    elif phase == 'impact': wwwb_impact(st, d, f); st.mark('wave_front_ground', FX, FY)
    elif phase == 'impact_wall': wb_wall(st, d, f, WWWB_K, 13, 11, WB_LEAN)
    else: wwwb_residue(st, d, phase, f)
    wb_front_clip(st, d, phase, f, 10 * WWWB_K)                        # facing S, SE, SW: nothing on her, the trail only past her boots
    return st


def meta(anim, d, phase):
    ev = {'release': [(0, 'release')], 'impact': [(0, 'impact'), (1, 'wave_rises'), (CR + 1, 'lip_strikes'), (CR + 2, 'wave_crashes'), (CR + 7, 'splashes_fall')], 'impact_wall': [(0, 'wall_contact'), (9, 'splash_gone')], 'residue_end': [(NE_ - 1, 'ground_clear')]}
    m = {'events': ev.get(phase, []), 'next': {'charge': 'release', 'release': None, 'arrow_start': 'arrow', 'arrow': 'impact', 'impact': 'residue', 'impact_wall': None, 'residue': 'residue_end', 'residue_end': None}[phase]}
    if phase == 'release': m['starts_together_with'] = 'arrow_start'
    if phase in ('arrow', 'arrow_start'): m.update(origin='projectile_center', projectile={'made_for_speed_px_per_s': SPEED, 'height_above_ground_px': FLY, 'moved_by': 'game'}, collision={'shape': 'circle', 'radius_px': 4, 'center': 'projectile_center'})
    if phase in ('arrow', 'arrow_start') and d.away: m['depth'] = {'projectile': 'y_sorted', 'trail': 'y_sorted'}
    if phase == 'impact_wall': m.update(origin='projectile_center')
    sc = 1 / math.hypot(d.dx, d.dy / K)
    if phase == 'impact': m.update(origin='impact_center', depth_relative_to='target', faces='the way the arrow flew: the breaker rises behind the enemy and crashes forward over him', swallow='the enemy is drawn between the layers back and front', ground_footprint={'shape': 'band', 'origin': 'impact_center', 'along_px': [round(-60 * sc), round(76 * sc)], 'half_width_px': 46})
    if phase in ('residue', 'residue_end'): m.update(origin='impact_center', ground_footprint={'shape': 'ellipse', 'origin': 'impact_center', 'center_along_px': round(-14 * sc), 'along_px': round(86 * sc), 'half_width_px': 44})
    return m


SHOT, HIT, FLIGHT = 720, 1220, 500


def timeline(anim, d):
    u = 8 + SPEED * FLIGHT / 1000; at = (round(d.dx * u), round(d.dy * u)); s = (round(d.dx * 8), round(d.dy * 8) - FLY); s2 = (round(d.dx * (8 + STEP * NL)), round(d.dy * (8 + STEP * NL)) - FLY); end = HIT + 50 * NI + 1300
    return {'len': end + 900, 'hero': [(0, 'bow', [0, 1, 5], [60, 60, 9999]), (SHOT, 'bow', [1], [9999]), (1150, 'idle')], 'sprites': [{'png': 'enemies/slime/frame_000.png', 'pos': at, 'at': 0, 'until': HIT + 1100}], 'moments': [250, 750, 850, 1000, 1170, 1320, 1470, 1700, 2900],
            'clips': [{'part': 'charge', 'at': 120, 'until': SHOT}, {'part': 'release', 'at': SHOT}, {'part': 'arrow_start', 'at': SHOT, 'pos': s, 'vel': SPEED}, {'part': 'arrow', 'at': SHOT + 50 * NL, 'until': HIT, 'pos': s2, 'vel': SPEED}, {'part': 'impact', 'at': HIT, 'pos': at}, {'part': 'residue', 'at': HIT + 50 * NI, 'until': end, 'pos': at}, {'part': 'residue_end', 'at': end, 'pos': at}]}


def view(dn): dx, dy = DIRS[dn]; return round(150 - dx * 70), round(164 - dy * (84 if dy < 0 else 72))
VIEW = {'bow': ((300, 300), view)}
