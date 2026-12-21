"""W - Water on the sword (tier 1), and the kit of the water swords (WW and WWW subclass Water; IW and IWW freeze it).
Water climbs the steel and runs along it: the blade wears a smooth skin of blue water, pale where the light falls, deep below, with bulges that run to the point, a white streak of light that slides
along and drops that swell under it and fall. Every swing throws a crescent of water through the air: white foam on its leading edge, clear blue in its body, deep blue where it trails,
long white streaks of gloss along it; drops ride it, tear off, fall and splash. The heavy third blow brings W's crown down on the foe: a ring wall of water with leaping spouts,
foam round its foot, and a shallow pond that dries (its own part). The spin closes the water into a ring. At the end the water runs off the steel and drips away.
Only the water is painted: no sword, no Kiana. Where the steel is in every frame comes from FFF_sword (BLADE). The crown, its foam, the pond and the spray are W's own code (W.py)."""
from dirs import *
from E_sword import Sword, module, P_, faceless, _up, mine
from E import facets
from EW_sword import Mudder, Goo
from WWW import AQ, FOAM, RIM, drop, outline
from sim import lit
from flame import wav
import W as Wf
from FFF_sword import IMPACT, steel, mark

WHITE = hx('#ffffff')
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def faint(st):
    """pixels of the ground stains that are almost gone: gone"""
    for lay in (st.ground, st.residue):
        m = (lay.a[..., 3] > 0) & (lay.a[..., 3] < 28)
        if m.any(): lay.a[m] = 0


class AtHit(Dir):
    """W draws its crown, foam, pond and spray where its lash comes down: this direction puts that place on the hit (FX, FY)"""
    def __init__(s, name, at): Dir.__init__(s, name); s._at = at
    def P(s, u, v=0., z=0.): return FX + s.dx * (u - s._at) + s.ax * v, FY + s.dy * (u - s._at) + s.ay * v - z


class Water(Mudder):
    ID, NAME, TIER = 'W', 'Water', 1
    TOPCAP = {('finisher', 'SW'): 0.92}      # in front of her the crown keeps this much of its height: its body stays 6 px off her and below her feet
    PAL = [RIM, AQ[1], AQ[2], AQ[3], AQ[4], AQ[6], WHITE]                    # drops and strands: ink, deep, dark, body, light, bright, gloss
    COAT = [AQ[1], AQ[2], AQ[3], AQ[4], AQ[5], AQ[6]]
    EDGE = AQ[6]
    BAND = [AQ[1], AQ[2], AQ[3], AQ[4], AQ[5], AQ[6], WHITE]                 # deep blue where it trails -> white foam on the leading edge
    BLV = (.05, .17, .30, .45, .62, .78, .90)
    UNDER = [AQ[0], AQ[1]]
    RIM = RIM
    DROP = 2
    TEETH = .30
    RIDE = None
    GRAIN = (AQ[3], AQ[4], AQ[5], AQ[4])
    STREAM = (AQ[1], AQ[3], AQ[4], WHITE)
    LIGHT = (35, 13.0, 0, (2.2, 2.8), 5)
    HEAVY = (44, 18.0, 2, (2.6, 3.2), 29)
    SPIN = (38, 15.0, 2, (2.2, 2.8))
    CW = 2.9
    UPT = 3                                                                 # tone of the lit upper side of the skin (the lower one is 2 darker)
    STONES = ()
    DRIPS = 2
    NDROPS = (7, 11)
    DEEP = 1.55                                                             # how much deeper the body of the crescent is than the earth's (tone ** DEEP): clear blue, white only at the edge
    DUST = 0.0
    FOAMY = 0.0                                                             # how much white foam boils on the leading edge (WW, WWW more)
    STREAKS = ((-.40, .075, 0.0, .95), (-.10, .05, 2.1, .80))                # streaks of gloss along the crescent: across (v), half width, phase, tone
    CROWN = (11.0, 26.0, .95)                                               # the heavy blow: radius of the ring wall, height of its spouts, size of the pond (x 21 px)
    NB = 14
    FIN_R = 21
    FIN_EVENTS = [(0, 'impact'), (2, 'crown_full'), (7, 'crown_falls'), (13, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe that was hit. Note: mayhem_weapon.gd plays no burst for one-letter keys today; this crown is the heavy blow of the original W imbue and may be left out'

    # -------------------------------------------------------------------------------------------- the skin of water on the steel
    def coat(s, lay, g, t, w, lo=0.0, hi=1.0, seed=1, glint=None, body=None, crack=0.0, T=0.0, seams=None, over=2.5, cols=None, pulse=None):
        """a smooth skin of running water: bulges run to the point, pale lit upper side with a light edge, deep lower side, an ink outline, white streaks of light that slide along"""
        cols = cols or s.COAT; bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by); tmp = Lay()
        if hi <= lo or w < .6: return
        ph = pulse / s.NA if pulse is not None else T / 8.0
        if Lb < 5:                                                          # the steel points at the viewer: a ball of water over the fist
            if hi > .5: r_ = w * 1.5; tmp.disc(t[0], t[1] - 1, r_, r_, cols[2]); tmp.disc(t[0] - .35 * r_, t[1] - 1 - .35 * r_, r_ * .6, r_ * .6, cols[4]); tmp.px(t[0] - .5 * r_, t[1] - 1 - .6 * r_, WHITE); outline(tmp, tmp.on(), s.RIM)
        else:
            ux, uy = bx / Lb, by / Lb; nx, ny = _up(ux, uy); s0 = max(lo, 3.0 / Lb); L0, L1 = Lb * s0, Lb * hi + (over if hi > .97 else 1.0)
            if L1 - L0 < 2.5: return
            at = lambda D, o: (g[0] + ux * D + nx * o, g[1] + uy * D + ny * o); n = max(4, int((L1 - L0) / 2.5)); D = np.linspace(L0, L1, n + 1); q = (D - L0) / (L1 - L0)
            pr = np.minimum(1, .70 + 1.4 * q) * np.clip((1.03 - q) / .30, .10, 1) ** .7 * (1 + .17 * np.sin(2 * math.pi * (q * 1.5 - ph)))
            up = [at(D[i], w * pr[i]) for i in range(n + 1)]; dn = [at(D[i], -w * .9 * pr[i]) for i in range(n + 1)]; r0, r1 = at(L0, w * .12), at(L1, 0)
            facets(tmp, [(up + [r1, r0], cols, s.UPT), ([r0, r1] + dn[::-1], cols, s.UPT - 2)], outline=s.RIM); body_ = tmp.on() & ~(tmp.a[..., :3] == np.uint8(s.RIM)).all(-1)
            side = ((_gx - g[0]) * nx + (_gy - g[1]) * ny) > .3; sx, sy = int(round(nx * 1.4)), int(round(ny * 1.4))
            tmp.put(body_ & side & ~np.roll(body_, (-sy, -sx), (0, 1)), s.EDGE)                  # the lit edge
            S = Lay()
            for k_ in range(2):                                             # streaks of light slide to the point, one after the other
                c = (ph + k_ * .5) % 1.0; G_ = L0 + 1 + c * max(1, L1 - L0 - 5); S.line([at(G_, w * .40), at(G_ + 3.5, w * .40)], (1, 1, 1), 1); tmp.put(S.on() & body_, WHITE); S.a[:] = 0
            if glint is not None and 0 <= glint <= 1: G_ = L0 + glint * (L1 - L0 - 4); S.line([at(G_, -w * .25), at(G_ + 2.5, -w * .25)], (1, 1, 1), 1); tmp.put(S.on() & body_, cols[5])
        s.dress(tmp, g, t, w, T if pulse is None else pulse, hi)
        faceless(tmp, body); m = tmp.on(); lay.a[m] = tmp.a[m]

    # -------------------------------------------------------------------------------------------- the crescent of water
    def retone(s, h, keep, u, v, t, Ln, seed, T, age, e):
        """long streaks of gloss along the swing in the blue body, and white foam that boils on the leading edge"""
        h = np.where(keep, np.clip(h, .07, 1.1) ** s.DEEP, 0); sl = keep & (t > .16) & (t < .92)
        for vc, wd, ph, c in s.STREAKS:
            seg = np.sin(u * Ln / 10.0 + seed + ph) + .5 * np.sin(u * Ln / 4.3 + ph * 2) > -.2
            h = np.where(sl & (np.abs(v - vc - .05 * np.sin(u * Ln / 7 + ph)) < wd) & seg, np.maximum(h, c), h)
        if s.FOAMY:
            fo = keep & (v > e - .14 - .30 * s.FOAMY * np.clip(.5 + .5 * wav(seed + 11, u * Ln / 3.2, v * 5 + 2), 0, 1)) & (t > .08)
            h = np.where(fo, np.maximum(h, .93), h)
        return h

    def gloss(s, tmp, G, T):
        """wet light on the upper-left slopes of the water"""
        if G.max() < .2: return
        body = tmp.on() & ~(tmp.a[..., :3] == np.uint8(s.RIM)).all(-1); L_ = lit(G.astype(np.float32), 1.2); hi = body & (L_ > .66) & (G > .3) & (G < .74)
        tmp.put(hi, s.BAND[-3])

    def extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd):
        """drops tear off the leading edge near the blade, fly on along the swing, fall and splash on the ground; they show once they are clear of the sheet"""
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(sd + 21); h0 = FY - C[1]; big = R >= s.HEAVY[0]; n = s.NDROPS[big]; wd = (s.HEAVY if big else s.LIGHT)[1]; G = {}
        for i in range(n):
            u = .35 + .6 * (i + r.uniform(0, .8)) / n; e = age * 1.0 + (head - u) * 3.2 - .3
            if u > head or e <= 0: continue
            A = a0 + (a1 - a0) * u; Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) + .45 * wd; ca, sa = math.cos(A), math.sin(A); V = r.uniform(1.8, 3.0); vz = r.uniform(.6, 1.8); z0 = h0 + lerp(*lift, u); g_ = 1.9
            vx, vy = (-sa * sg * .55 + ca * .8) * V, (ca * sg * .55 + sa * .8) * V * .68; tl = (vz + math.sqrt(vz * vz + 2 * g_ * z0)) / g_; q = min(e, tl); x, gy = C[0] + ca * Ru + vx * q, C[1] + h0 + sa * Ru * .68 + vy * q; zz = max(0, z0 + vz * q - g_ / 2 * q * q); rr = r.uniform(1.0, 1.6) * (1.15 if big else 1)
            if e < tl:
                if q > .9: I = G.setdefault(gy >= FY, Goo()); I.drop(x, gy - zz, vx, vy - vz + g_ * q, rr, 1.5 + V)
            elif e < tl + 6: s.crumble(st.at(gy), x, gy, 0, e - tl, i); s.dot(st, x, gy, rr * 1.6, i, 1 - max(0, e - tl - 3) / 3)
        for fr, I in G.items(): I.paint(st.front if fr else st.back, s.PAL)

    def ride(s, lay, x, y, sz, k, th):
        """a fat drop riding the crescent"""
        I = Goo(); I.drop(x, y - sz * .3, .3 * math.cos(th), 1.0, sz * .6, sz * .8); I.paint(lay, s.PAL)

    def crumble(s, L, x, gy, zz, e, i):
        """a drop hits the ground and bursts into tiny drops that spring apart and are gone"""
        if e > 2.6: return
        for j in range(4):
            b = j * 1.57 + i * .7; hz = max(0, (1.7 + .5 * (j % 2)) * e - .8 * e * e); L.px(x + math.cos(b) * (1.0 + 1.9 * e), gy - 1 - hz + math.sin(b) * .7 * e, (s.PAL[5], s.PAL[4], WHITE, s.PAL[4])[j], 1, 1)

    def dot(s, st, x, y, r, i, k=1.0):
        """a splash of water on the ground: clear pale water the ground shows through, a darker near edge, one glint"""
        g = st.ground; m = ((_gx - x) / (r * 1.3)) ** 2 + ((_gy - y) / (r * .72)) ** 2 < 1
        if not m.any() or k <= 0: return
        g.alpha = .50 * k; g.put(m, s.PAL[4]); g.alpha = .70 * k; g.put(m & ~np.roll(m, -1, 0), s.PAL[2]); g.alpha = k; g.px(x - r * .45, y - r * .25, WHITE, 1, 1); g.alpha = 1.0

    def kick(s, st, x0, y0, q, j):
        """where a stream leaves the ground: a little spurt of water"""
        st.ground.alpha = .6; st.ground.px(x0 - 1, y0, s.PAL[4], 3, 1); st.ground.alpha = 1.0; st.debris.px(x0 + (1 if j % 2 else -2), y0 - 1 - 2 * q, s.PAL[5], 1, 1)

    def drip(s, lay, f, g, t):
        """the loop of the aura: one drop at a time falls off the skin, a new one every 4 frames"""
        for i in range(s.NA // 4):
            age = (f - 4 * i) % s.NA
            if age < 4: q = (.45, .72, .30)[i % 3]; x, y = lerp(g[0], t[0], q) + (i % 2) * .6 - .3, lerp(g[1], t[1], q) + 2 + .8 * age + .35 * age * age; lay.px(x, y, s.PAL[3], 1, 2); lay.px(x, y, s.PAL[5], 1, 1)

    # -------------------------------------------------------------------------------------------- the end: the water runs off
    def expire(s, d, f):
        """no more water comes: the skin runs off the steel from the point to the grip in fat drops that fall and splash; the last of it drips away"""
        st = Stage(); g, t = steel('idle', d.body, 0); mark(st, g, t); hi = float(np.interp(f, (0, 1, 2, 3, 4, 5, 6), (1, .94, .80, .62, .44, .26, 0)))
        if hi > .2: s.onblade(st, g, t, s.CW * (1 - .22 * min(1, f / 5)), False, d.body, seed=3, T=f * 2, hi=hi)
        r = np.random.default_rng(8); G = {False: Goo(), True: Goo()}
        for j in range(7):
            q = .92 - .11 * j; x0, y0 = lerp(g[0], t[0], q), lerp(g[1], t[1], q) + 1.5; b = (.92 - q) / .74 * 5.0 - .4; e = f - b; gy = FY + 1 + r.uniform(-2, 4); vx = r.uniform(-.5, .5); z0 = max(1.0, gy - y0); sz = (2.0, 1.6, 2.2, 1.5, 1.9, 1.7, 2.1)[j]
            if e < 0: continue
            zz = z0 - (.6 * e + .9 * e * e); x = x0 + vx * e
            if zz > 0: G[gy >= FY].drop(x, gy - zz, 0, 1 + 1.8 * e, sz * .7, 1.2 + 1.2 * e)
            else: s.crumble(st.at(gy), x, gy, 0, e - (-.6 + math.sqrt(.36 + 3.6 * z0)) / 1.8, j); s.dot(st, x, gy, sz * .9, j, 1 - clamp((f - 7) / 2.5))
        for fr, I in G.items(): I.paint(st.front if fr else st.back, s.PAL)
        s.trickle(st.debris, f, s.NA, g, t, 4 if f < 4 else 2, 19, stop=0 if f >= 4 else None); return st

    # -------------------------------------------------------------------------------------------- the heavy blow: W's crown at the hit
    def crownsplash(s, st, d, f, R, top, pk, quick=1.0, dry_at=7.0):
        """frame 0 = the water slaps down: W's ring wall leaps up with its spouts, foam boils round its foot, it falls back in foam, the shallow pond it leaves dries.
        quick > 1 plays the same story faster (the bursts of the light swings)"""
        D = AtHit(d.name, Wf.LAND[d.name]); q = f * quick; top *= s.capt(d)            # in front of her the crown stays lower than the ground between it and her feet
        up = float(np.interp(q, (0, 1, 2, 6, 7, 8, 9, 10, 10.6), (.6, .9, 1, 1, .92, .70, .38, .10, 0)))
        T = q + .5; rel, stop = 0, 5.0; tear = q >= 6
        foam = float(np.interp(q, (0, 6, 7, 8, 9, 10, 11, 12, 13), (1, 1, .96, .82, .60, .42, .28, .16, .08)))
        wet = float(np.interp(q, (0, 1, 2), (.6, .88, 1.0))); dry = float(np.interp(q, (dry_at, dry_at + 1, dry_at + 2, dry_at + 3, dry_at + 4, dry_at + 5, dry_at + 6), (0, .06, .16, .30, .48, .70, 1.2)))
        Wf.pond(st, D, T, wet * pk, dry); s.wake(st, d, q, R, dry)
        F = B = None; LB, LF = st.back, st.front
        if foam > .1: F, B = Wf.ringfoam(D, T, R, foam, 1 + .55 * (1 - up) * tear)
        if F is not None and up <= .2: Wf.ripple(st, D, R * (1.1 + .9 * (1 - foam)), foam)
        if up > .2:
            C = Wf.crown(D, T, rel, stop, R * (.8 + .2 * up) if q < 2 else R * (1 + .35 * (1 - up)), top, up, tear); far = C[0] & (C[5] <= 0); near = C[0] & (C[5] > 0)
            bf = B.mask(isle=8); Wf.paintcrown(LB, C, T, far); B.draw(LB, bf & ~near & ~far); outline(LB, far | bf)
            alive = not (tear and up < .5); hb, hf = Wf.heads(D, T, rel, stop, R, top, up if alive else 0); hm = hb.mask(isle=3); LB.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm, RIM); hb.draw(LB, hm, up=.1)
            BD = Wf.beads(D, T, rel, stop, R, top, up) if alive else ()
            for x, y, r, vx, vy, fr in BD:
                if not fr: drop(LB, x, y, r, vx, vy)
            Wf.paintcrown(LF, C, T, near); fm = F.mask(isle=8); LF.cut(fm); F.draw(LF, fm, up=.08); allw = near | fm; m = cv2.dilate(allw.astype(np.uint8), CROSS).astype(bool) & ~allw; LF.cut(m); LF.put(m, RIM)
            hm = hf.mask(isle=3); LF.put(cv2.dilate(hm.astype(np.uint8), CROSS).astype(bool) & ~hm, RIM); hf.draw(LF, hm, up=.1)
            for x, y, r, vx, vy, fr in BD:
                if fr: drop(LF, x, y, r, vx, vy)
        Wf.spray(st, D, T, rel, stop, R, .5 * max(0, q - 6)); k = R / 12.5
        if up > .1: st.shade(FX, FY + 1, 17 * k * max(.3, up), 9 * k * max(.3, up))
        st.pool(FX, FY - 2, 34 * k * (.5 + .5 * up), (40, 130, 235), .22 * up); faint(st)

    def wake(s, st, d, q, R, dry):
        """the water the blade threw ahead of the blow lies in a line of splashes leading in from her side; it dries with the pond"""
        k = 1 - clamp(dry)
        if k <= .05: return
        ux, uy = s.lead(d, .8); nx, ny = -uy, ux; r = np.random.default_rng(sum(map(ord, d.name)) * 13 + int(R)); n = 5 + int(R / 5)
        for i in range(n):
            t = (i + r.uniform(0, .6)) / n; o = r.normal(0, 1.6)
            if t > (q + 1) / 1.5: continue
            dist = R * .95 + (1 - t) * R * 1.5; s.dot(st, FX - ux * dist + nx * o, FY - uy * dist + ny * o * .6, (.9 + 1.1 * t) * R / 14, i, k)

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f == 0: st.debris.disc(FX, FY - 2, 5, 3, AQ[6]); st.debris.disc(FX, FY - 2, 2.6, 1.6, WHITE)
        s.crownsplash(st, d, f, *s.CROWN); return st

    BU_CROWN = (9.0, 21.0, .70)

    def burst(s, d, f):
        st = Stage(); D = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D, FY - d.dy * D)
        if f == 0: st.debris.disc(FX, FY - 2, 4, 2.4, AQ[6]); st.debris.disc(FX, FY - 2, 2, 1.2, WHITE)
        s.crownsplash(st, d, f, *s.BU_CROWN, quick=1.4, dry_at=5.5); return st


if __name__ != '__main__': module(mine(Water()), globals())
