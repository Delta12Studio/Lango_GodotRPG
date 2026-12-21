"""EW - Mud Rock on the sword (tier 2). The kit of E_sword in the wet caramel mud and river stones of the approved EW.
The steel wears a thick skin of wet mud with a stone or two stuck in it; it shines, drips and drops fall from it. Every swing slings a heavy glossy slab of mud with stones riding it;
fat drops tear off its edge, fly and splat on the ground. The heavy third blow (the only burst of a tier-2 sword) throws a crown of mud: strands rise round the hit, tear into drops,
a lobed field of wet mud lies there and soaks away (the game lays its own mud field there: mayhem_weapon.gd GROUND 'mud', radius 24)."""
from dirs import *
from E_sword import Sword, module, P_, CREAM, faceless, mine
from E import scatter, crumbs, bit
from EEE import PEBS, turn, INKY
import EW
from EW import Ink, Relief, BROWN, WET, HUSK, PU, GH, CROSS, _lone
from EEW import splat as mudsplat
from FFF_sword import IMPACT


class Goo(Ink):
    """EW's strands and drops in any mud: pal = 7 tones ink -> gloss"""
    def paint(s, lay, pal, line=True, alpha=1.0):
        on = s.t >= 0
        if not on.any(): return
        lay.alpha = alpha; lay.put(on, np.array(pal, np.uint8)[np.clip(s.t, 0, 6)][on])
        if line: lay.put((cv2.dilate(on.astype(np.uint8), CROSS) > 0) & ~on & ~s.bare, pal[0])
        lay.alpha = 1.0


class Mudder(Sword):
    ID, NAME, TIER = 'EW', 'Mud Rock', 2
    HALO = 6                                                               # her outline stays clear of the heavy blow in N, NE, NW
    PAL = BROWN                                                             # ink, deep, dark, body, light, bright, gloss
    STONE = HUSK
    COAT = BROWN[:6]
    EDGE = BROWN[6]
    SEAM = (BROWN[1], BROWN[3], BROWN[5], WET[6], hx('#fffdf0'))            # the pulse is a wet gleam that runs over the skin
    BAND = P_('#2e161a', '#54291d', '#834a24', '#ab6a31', '#d39a52', '#f6d692', '#fff3cf')
    UNDER = P_('#170c18', '#2e161a')
    RIM = BROWN[0]
    DROP = 3
    RIDE = HUSK[:1] + HUSK[:5]
    GRAIN = (BROWN[2], BROWN[3], BROWN[4], BROWN[3])
    STREAM = (BROWN[0], BROWN[3], BROWN[4], BROWN[6])
    LIGHT = (37, 15.0, 2, (2.6, 3.4), 5)
    HEAVY = (46, 20.0, 4, (3.0, 4.2), 29)
    SPIN = (40, 17.0, 4, (2.6, 3.4))
    TEETH = .30                                                             # mud has a rounder edge than sand
    STONES = ((.52, .15, .55, 2), (.80, -.25, .42, 5))                      # stones stuck in the skin: place along the blade, across it (x the coat width), size, which
    DRIPS = 2
    NDROPS = (5, 8)                                                         # drops torn off a light, a heavy swing
    SPLASH = 1.6                                                            # size of the heavy blow's splash
    FIN_R = 24

    # -------------------------------------------------------------------------------------------- the skin of mud on the steel
    def dress(s, tmp, g, t, w, T, hi):
        """stones stuck in the mud, white glints of wet light on its lit face, and drips that swell under the lower edge, let go and fall"""
        bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
        if Lb < 5: return
        ux, uy = bx / Lb, by / Lb; nx, ny = -uy, ux
        if nx * -.6 + ny * -.8 < 0: nx, ny = -nx, -ny
        for k, (q, o, sz, j) in enumerate(s.STONES):
            if q < hi - .05 and Lb > 13: x, y = g[0] + ux * Lb * q + nx * w * o, g[1] + uy * Lb * q + ny * w * o; PEBS[j % 8].draw(tmp, x, y, w * sz, turn(1, .3, j * 1.3), cols=s.STONE, outline=s.PAL[0])
        body = tmp.on()
        for q in (.36, .63):                                               # glints on the lit face
            if q < hi: tmp.put(body & (np.hypot(_gx - (g[0] + ux * Lb * q + nx * w * .45), _gy - (g[1] + uy * Lb * q + ny * w * .45)) < .9), s.PAL[6])
        if ny < 0: nx, ny = -nx, -ny                                        # the lower edge
        for k in range(s.DRIPS):
            ph = (T / 6 + k * .5) % 1.0; q = (.48, .78, .30)[k] * min(1, hi + .05); x, y = g[0] + ux * Lb * q + nx * w * .8, g[1] + uy * Lb * q + ny * w * .8
            if ph < .7: L_ = int(round(1 + 2.6 * ph / .7)); tmp.px(x - .5, y, s.PAL[3], 1, L_); tmp.px(x - .5, y + L_ - 1, s.PAL[2], 1, 1); tmp.px(x - .5, y + L_ - 1.5, s.PAL[5], 1, 1)
            else: e = (ph - .7) / .3; tmp.px(x - .5, y + 3.5 + 9 * e * e, s.PAL[3], 1, 2)

    # -------------------------------------------------------------------------------------------- the wet slab
    def gloss(s, tmp, G, T):
        """wet light: a cream line on the upper-left slopes of the mud, white specks in the brightest"""
        if G.max() < .2: return
        body = tmp.on() & ~(tmp.a[..., :3] == np.uint8(s.RIM)).all(-1); L_ = lit(G.astype(np.float32), 1.2); hi = body & (L_ > .58) & (G > .3)
        tmp.put(hi, s.BAND[-2]); tmp.put(_lone(hi & (L_ > .78), 2), s.BAND[-1])

    def extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd):
        """fat drops of mud tear off the outer edge near the blade, fly on along the swing, fall and splat on the ground"""
        Sword.extra(s, st, d, arc, C, R, lift, head, tail, age, f, sd)
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); sg = 1 if a1 > a0 else -1; r = np.random.default_rng(sd + 21); h0 = FY - C[1]; n = s.NDROPS[R >= s.HEAVY[0]]; G = {}
        for i in range(n):
            u = .35 + .6 * (i + r.uniform(0, .8)) / n; e = age * 1.0 + (head - u) * 3.2 - .3
            if u > head or e <= 0: continue
            A = a0 + (a1 - a0) * u; Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) + 1; ca, sa = math.cos(A), math.sin(A); V = r.uniform(1.6, 2.8); vz = r.uniform(.6, 1.8); z0 = h0 + lerp(*lift, u); g_ = 1.9
            vx, vy = (-sa * sg * .55 + ca * .8) * V, (ca * sg * .55 + sa * .8) * V * .68; tl = (vz + math.sqrt(vz * vz + 2 * g_ * z0)) / g_; q = min(e, tl); x, gy = C[0] + ca * Ru + vx * q, C[1] + h0 + sa * Ru * .68 + vy * q; zz = max(0, z0 + vz * q - g_ / 2 * q * q); rr = r.uniform(1.1, 1.8)
            if e < tl:
                I = G.setdefault(gy >= FY, Goo()); I.drop(x, gy - zz, vx, vy - vz + g_ * q, rr, 1.5 + V)
            elif e < tl + 6: s.dot(st, x, gy, rr * 1.5, i, 1 - max(0, e - tl - 3) / 3)
        for fr, I in G.items(): I.paint(st.front if fr else st.back, s.PAL)

    def dot(s, st, x, y, r, i, k=1.0):
        """a splat of mud on the ground: a dark wet flat blob, a lighter top, one glint"""
        g = st.ground; m = ((_gx - x) / (r * 1.25)) ** 2 + ((_gy - y) / (r * .7)) ** 2 < 1
        if not m.any(): return
        g.alpha = k; g.put(m, s.PAL[2]); g.put(m & ~np.roll(m, 1, 0) | (m & np.roll(m, -1, 1) & ~np.roll(m, 1, 0)), s.PAL[4]); g.px(x - r * .4, y - r * .3, s.PAL[6], 1, 1); g.alpha = 1.0

    # -------------------------------------------------------------------------------------------- the heavy blow: a crown of mud and a field of it
    def splash(s, st, d, f, k=1.0, stay=True, seed=0, life=12):
        """frame 0 = the blade slaps the mud down: a ring of strands rises round the hit and leans out, its tips tear into drops that fly and splat;
        the strands slump into a lobed field of wet mud, which soaks away at the end"""
        r = np.random.default_rng(301 + seed); R0 = 9 * k; grow = float(np.interp(f, (0, 1, 2, 3), (.55, .85, 1.0, 1.04))); Z = np.zeros((GH, W), np.float32); ON = np.zeros((GH, W), bool)
        mudsplat(Z, ON, d, 0, 0, R0 * grow, 3 + seed, hi=1.6)
        for j in range(6):
            a = j * 1.047 + r.uniform(-.3, .3); rr = R0 * r.uniform(.85, 1.15); mudsplat(Z, ON, d, math.cos(a) * rr, math.sin(a) * rr, R0 * r.uniform(.30, .45) * grow, 7 + j + seed, hi=1.3)
        fade = 1 - clamp((f - (life - 4)) / 4) if not stay else 1 - clamp((f - (life - 3.5)) / 3.5) ** 1.3
        if fade > 0: R_ = Relief(Z, ON, s.PAL, bump=1.45, lv=(.28, .52, .78, .93), gloss=.972, cream=.80); tmp = Lay(); R_.paint(tmp); m = tmp.on(); st.residue.a[m] = tmp.a[m]; st.residue.a[..., 3] = (st.residue.a[..., 3] * fade).astype(np.uint8)
        G = {False: Goo(), True: Goo()}; gw = math.atan2(d.dy / K, d.dx); near = lambda a: abs((a - gw + math.pi) % (2 * math.pi) - math.pi) > 1.9      # nothing is thrown back toward her
        nc = int(11 * k ** .5) + 2
        for j in range(nc):                                                  # the crown: strands of every height, the tall ones few
            a = j * 2 * math.pi / nc + r.uniform(-.2, .2); e = f + .6 - .2 * (j % 3); tall = (1.0, .45, .7, .35, .85, .5)[j % 6]; hz = max(0, (9 * e - 2.4 * e * e) * k ** .6 * tall)
            if e <= 0 or hz < 1.2 or near(a): continue
            rb = R0 * (.85 + .1 * e); rt = rb + 4.5 * e * k ** .8; x0, y0 = FX + math.cos(a) * rb, FY + math.sin(a) * rb * K; x1, y1 = FX + math.cos(a) * rt, FY + math.sin(a) * rt * K - hz
            G[math.sin(a) > -.2].strand([(x0, y0), (lerp(x0, x1, .45), lerp(y0, y1, .6)), (x1, y1)], (2.4 * k ** .4, 1.7 * k ** .4, 1.3 * k ** .4), gloss=((.25, .7),), root=True)
        for j in range(int(10 * k ** .5)):                                  # drops: thrown out, they fall and splat
            a = j * 2.4 + r.uniform(-.3, .3); V = r.uniform(2.0, 3.6) * k ** .4; vz = r.uniform(2.0, 4.0) * k ** .3; g_ = 1.4; e = f - .4 - .25 * (j % 3); tl = 2 * vz / g_
            if e <= 0 or near(a): continue
            q = min(e, tl); x, gy = FX + math.cos(a) * (R0 + V * q), FY + math.sin(a) * (R0 + V * q) * K; zz = max(0, vz * q - g_ / 2 * q * q)
            if e < tl: G[math.sin(a) > -.2].drop(x, gy - zz, math.cos(a) * V, math.sin(a) * V * K - vz + g_ * q, r.uniform(1.2, 1.9) * k ** .3, 2 + V)
            else: s.dot(st, x, gy, r.uniform(1.6, 2.4) * k ** .4, j, fade)
        G[True].paint(st.front, s.PAL); G[False].paint(st.back, s.PAL)

    CHIPS = scatter(97, 6, (8, 30), (5, 22), (3.0, 6.0), (1.6, 2.8), 2)

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f == 0: st.debris.disc(FX, FY - 1, 4 * s.SPLASH, 2.6 * s.SPLASH, s.PAL[5]); st.debris.disc(FX, FY - 1, 2.2 * s.SPLASH, 1.4 * s.SPLASH, s.PAL[6])
        s.splash(st, d, f, s.SPLASH, True, 0, s.NB); crumbs(st, st.debris, d, f - .2, s.CHIPS, sink=clamp((f - 6) / 4), z0=6, g=2.4, cols=s.STONE); return st

    FIN_EVENTS = [(0, 'impact'), (3, 'crown_full'), (7, 'mud_at_rest'), (11, 'soaked_away')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only and lays its own mud field there (GROUND mud, radius 24); this splash soaks away as that field takes over'


if __name__ != '__main__': module(mine(Mudder()), globals())
