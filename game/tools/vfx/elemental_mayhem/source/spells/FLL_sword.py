"""FLL - Fire Storm on the sword (tier 3). The kit is FFL_sword (Blaze), itself on FL_sword (Arc) and L_sword (Bolt): the steel burns white-gold in a violet coat, as in the original.
Every swing throws a huge crescent of white-gold plasma with an amber band and a violet coat, a thick white-gold bolt with long needle forks and two violet strands inside.
Every light blow that lands calls a little storm down on the foe: a small soot-violet thunderhead with a furnace in its belly boils up above him and one burning bolt
(white-gold thread, amber body, violet coat, as in FLL forward) hammers him, a fire pool burns on and goes out, the cloud tears and melts.
The heavy third blow calls the storm proper: a bigger thunderhead, three burning bolts in three beats, the first one on the foe, the others beside him on the far side,
each leaves a pool of fire with tongues of different heights that burns down and goes out, the smallest first. The burnt earth is drawn as the cracks of every lightning sword.
Where she stands below the cloud on screen (S, SE, SW, E, W) the cloud stands off to the side and the bolts come in slanting, every bolt KEEP px off her body.
Seen from behind (N, NE, NW) nothing comes within ROOM px of her outline. Only the fire, the cloud and the lightning are painted: no sword, no Kiana."""
from functools import lru_cache
from dirs import *
from L_sword import module, scar, _her
from FFL_sword import Blaze
from E_sword import P_
from LLL import MAGV, VOLT
from FLL import scorch                                                    # bitten() swaps this for the burnt cracks
import FLL as Fs
import FFL as Fb


class Storm(Blaze):
    ID, NAME, TIER = 'FLL', 'Fire Storm', 3
    NB, NU = 24, 13                                                        # the storm of the heavy blow; the little storm of a light blow
    STRANDS = ((-.46, .55, 41, MAGV, False), (.40, .50, 57, VOLT, False), (0.0, 1.0, 0, None, True))
    ARCS = 5
    BURST = (37, 22)
    CRACK = (30, 2.6)
    BCRACK = (17, 1.7)
    KEEP = 18                                                             # px: the nearest a bolt with its flames comes to her body
    #        frame it hits, size, distance from the foe (ground px), angle from the way from her to the foe (degrees), seed, frame it starts to burn down, frame it is out
    FIN = ((0, .86, 0, 0, 11, 10, 22), (4, .64, 25, 58, 23, 11, 20), (7, .54, 21, -74, 37, 12, 19))
    BUR = ((0, .62, 0, 0, 41, 5, 12),)
    CLOUD = ((.46, 104, 1.0), (.34, 80, 1.0))                                 # heavy, light: scale of the thunderhead, height of its middle above the foe, how far it boils out
    FIN_EVENTS = [(0, 'impact'), (4, 'second_strike'), (7, 'third_strike'), (10, 'burn_out'), (23, 'ground_clear')]
    BU_EVENTS = [(0, 'impact'), (5, 'burn_out'), (12, 'clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow: a small fire storm (FLL forward): a thunderhead boils up above him, three burning bolts in three beats, the pools of fire burn out. '
                'mayhem_weapon.gd plays FX.impact there on every hit of a three-letter key, then draws the chain to more foes itself (ElementCaster.draw_arc, 72 px)')
    BU_NOTE = ('at the feet of the foe hit by a light blow (slash_1, slash_2): a little storm, one burning bolt out of a small thunderhead, its pool burns out. '
               'mayhem_weapon.gd plays FX.impact on every hit of a three-letter key')

    # -------------------------------------------------------------------------------------------- where the bolts land and where the cloud stands
    def feet(s, d, plan):
        g = math.atan2(d.dy / K, d.dx); out = []; sg = -s.side(d) if d.dy > .3 else 1      # toward the viewer the other bolts land on the side where the cloud stands
        for h, sz, q, a, sd, k0, k1 in plan:
            if d.away: b = max((g + math.radians(abs(a)), g - math.radians(abs(a))), key=lambda b: math.cos(b) * s.side(d))      # seen from behind the others land on her sword-hand side
            else: b = g + math.radians(abs(a) * sg if d.dy > .3 else a)
            out.append((FX + math.cos(b) * q, FY + math.sin(b) * q * K))
        return out

    @lru_cache(None)
    def sky_at(s, dn, heavy):
        """-> x of the cloud's middle, the bolt tops: the cloud stands as near above the foe as it can while it and every bolt keep KEEP px off her.
        Toward the viewer it also stands higher, above her head; seen from behind the bolts fall behind her (ROOM keeps the air there)"""
        d = Dir(dn); plan = s.FIN if heavy else s.BUR; at = s.FIN_AT if heavy else s.BURST[0]; sc, zc, g = s.CLOUD[0 if heavy else 1]
        box = Fs.herbox(d, at); F = s.feet(d, plan); hw = 100 * sc; hb = FY - s.zc(d, heavy); bx0, by0, bx1, by1 = box
        away = 1 if d.dx > .15 else -1 if d.dx < -.15 else s.SWORD.get(dn, 1)
        for cx in ((0,) if d.away else sorted(range(-120, 121, 4), key=lambda c: (abs(c), -c * away))):
            x = FX + cx
            if max(0, bx0 - (x + hw), (x - hw) - bx1, (hb - 70 * sc) - by1, by0 - (hb + 34 * sc)) < 10: continue
            tops = []
            for j, ((fx, fy), (h, sz, *_r)) in enumerate(zip(F, plan)):
                best = None
                for o in sorted(range(-int(hw * .6), int(hw * .6) + 1, 4), key=lambda o: abs(o - (12 * away, 30 * sc, -30 * sc)[j % 3])):      # the bolts lean a little, never a stem under a cap
                    top = (x + o, hb + 24 * sc)
                    if d.away: best = top; break
                    M, _ = Fs.boltpath(plan[j][4], top, (fx, fy), 0)
                    if Fs.gap(M, box) - 12 * sz >= s.KEEP: best = top; break
                if best is None: break
                tops.append(best)
            if len(tops) == len(plan): return cx, tuple(tops)
        return 120 * away, tuple((FX + 120 * away, hb + 24 * sc) for _ in plan)

    def zc(s, d, heavy):
        sc, zc, g = s.CLOUD[0 if heavy else 1]; return zc + (34 if d.dy > .3 else 0)

    # -------------------------------------------------------------------------------------------- the thunderhead, small
    def cloud(s, st, d, heavy, f):
        """FLL's own thunderhead (forward: soot-violet billows, a glowing furnace belly), drawn at full size and shrunk to SC as a picture, standing over the foe (or off to the side, see sky_at):
        it boils up out of a burning clump, then tears and melts"""
        sc, zc, g0 = s.CLOUD[0 if heavy else 1]; cx, _ = s.sky_at(d.name, heavy); n = s.NB if heavy else s.NU
        g = Fs.GROW[f] if f < len(Fs.GROW) else 1.0; k = clamp((f - (n * .42)) / (n * .5))
        if k >= .98: return
        tmp = Stage(); Fs.sky(tmp, f, g, k, clamp(1 - g * 1.25)); a = tmp.L['front'].a if 'front' in tmp.L else None
        if a is None or not a[..., 3].any(): return
        ys, xs = np.nonzero(a[..., 3]); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        pic = cv2.resize(a[y0:y1, x0:x1], (max(1, round((x1 - x0) * sc)), max(1, round((y1 - y0) * sc))), interpolation=cv2.INTER_NEAREST)
        tx, ty = round(FX + cx - (FX - x0) * sc), round(FY - s.zc(d, heavy) - (FY - Fs.ZC - y0) * sc); h_, w_ = pic.shape[:2]
        X0, Y0, X1, Y1 = max(0, tx), max(0, ty), min(W, tx + w_), min(H, ty + h_)
        if X1 <= X0 or Y1 <= Y0: return
        src = pic[Y0 - ty:Y1 - ty, X0 - tx:X1 - tx]; on = src[..., 3] > 0; dst = st.front.a[Y0:Y1, X0:X1]; dst[on] = src[on]

    # -------------------------------------------------------------------------------------------- the bolts and their fires
    def storm(s, d, f, heavy):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('body_center', FX, FY - 12)
        plan = s.FIN if heavy else s.BUR; F = s.feet(d, plan); n = s.NB if heavy else s.NU
        if heavy: _, tops = s.sky_at(d.name, heavy); s.cloud(st, d, heavy, f)
        else: tops = [(x + 13 * s.side(d), y - 34) for x, y in F]          # a light blow: one short burning bolt drops in from the smoke, slanting away from her
        items = []
        for j, ((h, sz, q, a_, sd, k0, k1), (x, y), top) in enumerate(zip(plan, F, tops)):
            a = f - h
            if a < -1: continue
            lay = 'back' if y < FY - 4 else 'impact'; t = (f - n) * 50; k = clamp((f - k0) / max(1, k1 - k0))
            if j == 0: scorch(st, 130 + sd)                                 # the burnt cracks round the foe (bitten)
            if f < k0 or a < 5: items.append((y, lambda top=top, x=x, y=y, sz=sz, a=a, sd=sd, lay=lay, t=t: s.flat(a >= 2, Fs.strike, st, lay, top, (x, y), sz, a, f, sd, t)))
            elif k < .97: items.append((y, lambda x=x, y=y, sz=sz, sd=sd, lay=lay, t=t, k=k: s.flat(True, Fs.blaze, st, lay, x, y, sz, t, sd, k)))
            if a >= 2:                                                      # out of the pool: one clump of flames, lopsided, leaning with the breeze, the smallest goes out first
                g = min(1, (a - 1) / 3) * 1.25 - .25 * clamp((a - 4) / 3); g *= 1 - (k if f >= k0 else 0) ** 1.3
                lvl = 2 + clamp((a - 2) / 5) if f < k0 else 3 + 1.6 * (1 - g)
                if g > .12: items.append((y + .5, lambda x=x, y=y, g=g, j=j, lvl=lvl, sd=sd, sz=sz: s.clump(st, x, y, 44 * sz, (.22, .30, .16)[j] * s.side(d), sd * .37, g, f, j, lvl, sd)))
            if 0 <= a <= 6: Fs.fsparks(st.debris, 300 + sd, 7 if sz > .8 else 5, x, y - 4, a, (2.0, 4.2), 1.4)
            if a >= 0 and k < .9: st.pool(x, y, 64 * sz * (.86, 1, 1, .94, .86, .78, .70, .62, .56, .52)[min(a, 9)], Fs.WARM, (.46, .48, .40, .32, .26, .21, .18, .16, .14, .13)[min(a, 9)] * (1 - k))
        depth(items); s.aside(st, d, s.ox(d, not heavy), s.FIN_AT if heavy else s.BURST[0]); return st

    SHIFT, BSHIFT, HEAD = 30, 22, 10                                       # px: seen from behind the whole storm (the bolt of a light blow) stands this far to her sword-hand side; nothing within HEAD px of her

    def ox(s, d, burst=False): return round((s.BSHIFT if burst else s.SHIFT) * s.side(d)) if d.away else 0

    def aside(s, st, d, ox, at):
        """seen from behind: the whole hit moves ox px to her sword-hand side (its anchor, impact_center, stays on the foe) and nothing of it comes within HEAD px of her outline"""
        if not ox: return
        for lay in st.L.values(): lay.a[:] = np.roll(lay.a, ox, axis=1)
        if st.glow is not None: st.glow[:] = np.roll(st.glow, ox, axis=1)
        m = _her(d.body, -round(d.dx * at), -round(d.dy * at), s.HEAD)
        for n, lay in st.L.items():
            if n not in ('light', 'shadow'): lay.cut(m)

    def meta(s, anim, d, phase):
        m = super().meta(anim, d, phase); ox, bx = s.ox(d), s.ox(d, True)
        if ox and phase in ('finisher', 'burst'):
            v = ox if phase == 'finisher' else bx; m['visual_offset_px'] = [v, 0]
            if 'ground_footprint' in m: m['ground_footprint'] = dict(m['ground_footprint'], offset_px=[v, 0])
            m['placement'] = m['placement'] + f'. Seen from behind ({d.name}) it is drawn {abs(v)} px to her sword-hand side of the anchor (visual_offset_px), off her head line'
        if ox and phase in ('slash_1', 'slash_2', 'slash_3'):
            for e in m.get('events', []):
                if len(e) > 2 and isinstance(e[2], dict) and e[2].get('starts_part') in ('finisher', 'burst'): e[2]['visual_offset_px'] = [ox if e[2]['starts_part'] == 'finisher' else bx, 0]
        return m

    @staticmethod
    def flat(on, fn, *a):
        """FLL's fire pools without their row of licking tongues (the clumps stand in for them)"""
        if not on: return fn(*a)
        old = Fs.flameup; Fs.flameup = lambda F, n, L, top=4.2, env=1.0: F
        try: return fn(*a)
        finally: Fs.flameup = old

    def clump(s, st, x, y, l, ln, ph, g, f, j, lvl, sd):
        """1-3 thick tongues grown together at the foot (fewer for the smaller fires), of different heights, leaning with the breeze, each flickering on its own (as FFL_sword)"""
        up = -math.pi / 2; sg = 1 if ln >= 0 else -1; S = []
        for q, (dl, da, dx) in enumerate(((1.0, 0, 0), (.64, .24, 5.0), (.44, -.20, -4.6))[:3 - j]):
            z = l * dl * g * (1 + .12 * math.sin(f * 1.5 + ph * 2 + q * 1.9))
            if z < 11: continue
            S.append(Fb.foot(Fb.tongue(x + dx * sg, y + .6 * q, up + ln + da * sg + .06 * math.sin(f * .9 + ph + q), z, (1.15, .8, .5)[j] * (.55 + .45 * min(1, g)) - .25 * q, f, ph + q * 1.3, 0, -6.2, bend=.24, belly=1.2), 1.5))
        if S: Fb.burnbolt(st, S, Fb.ember(lvl), tuple(v * (.62, .52, .44)[j] * (.45 + .55 * min(1, g)) for v in Fb.G), Fb.TONES, .3, sd + j, 0, 5, 3)

    def finisher(s, d, f): return s.bitten(d, f, s.FIN_AT, s.CRACK, s.NB - 1, s.storm, d, f, True)

    def burst(s, d, f): return s.bitten(d, f, s.BURST[0], s.BCRACK, s.NU - 1, s.storm, d, f, False)


if __name__ != '__main__':
    module(Storm(), globals())
    _FEET = {'N': (120, 190), 'NE': (92, 182), 'E': (100, 164), 'SE': (107, 157), 'S': (78, 139), 'SW': (135, 157), 'W': (130, 164), 'NW': (138, 182)}
    VIEW = {'sword': ((230, 240), lambda dn: _FEET[dn])}                  # preview cells (sheet, compass) a little taller and her feet placed so the whole thunderhead shows
