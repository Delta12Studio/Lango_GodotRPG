"""FEW - Steam Explosion on the sword (tier 3). The steam kit of FFW_sword (Scald) with the stone of the approved FEW: the steel wears a crust of black basalt with glowing seams,
and steam hisses off it where the seams are; every swing tears a molten crescent (FE's melt) with torn steam boiling off its top, and throws glowing chips of basalt.
mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy, 38 light) and lays its own steam field on heavy hits. The heavy blow: the ground splits, a pool of melt opens
and a big faceted block of basalt heaves up out of it; the water in the ground flashes: steam jets up round the block and rolls up and out, lit orange from below by the melt,
while chunks of basalt are flung out on their own arcs, tumble, land where they land and skid; their seams cool from yellow to red to black, curls of steam rise off them, the block and
the chunks sink back as the game's field takes over. A light hit: a smaller pop of the same (a few chips, a jet of steam). Never toward her; N, NE, NW drawn aside to her sword hand."""
from fire8 import *
from flame import wav
from E_sword import Sword, module, P_
from F_sword import Blaze
from FFF_sword import T1, T2, T3, TS, HIT, SPRITE, GUARD, steel, mark, her_mask
from FE_sword import Rock, JAG, MAG, DARKM
import FE as FEf
from FFE import LAVA, BAS6
from sim import rotm, stone as simstone
from FFW_sword import Scald, ffws_Fog, ffws_tear, ffws_steam, ffws_HEATC

fews_ROCK = P_('#0e0a17', '#1a1526', '#2a2338', '#3f364e', '#5d556c', '#918ea4')      # black volcanic stone (the approved FEW's)
fews_SHEEN = hx('#c3c1d0')
fews_HOTS = P_('#c2331f', '#ee641f', '#ffa33a', '#ffdf88', '#fffdf0')                 # light out of the seams: red -> white
fews_MELT = P_('#5a1a22', '#a3281f', '#e0541e', '#ffa53a', '#fff0b0')                 # the pool of melt under the block: crust -> white heat
# the chunks the heavy blow flings: (angle from the blow, px it flies, size, how high its arc, frames it waits, seed). No two alike, none toward her
fews_CH = ((-26, 46, 5.6, 24, .00, 201), (31, 55, 4.6, 30, .20, 202), (-71, 37, 4.2, 18, .10, 203), (76, 43, 5.0, 25, .30, 204), (5, 62, 3.8, 32, .15, 205),
           (-112, 29, 3.4, 14, .40, 206), (109, 33, 3.9, 17, .25, 207), (-47, 66, 3.0, 27, .50, 208), (52, 26, 3.2, 12, .35, 209), (-140, 21, 2.8, 10, .45, 210))
fews_BCH = ((-30, 30, 3.2, 14, .0, 221), (38, 34, 2.8, 17, .2, 222), (-88, 24, 2.4, 10, .3, 223), (92, 27, 2.6, 12, .1, 224))      # the light hit's chips


class Blast(Scald):
    ID, NAME, TIER = 'FEW', 'Steam Explosion', 3
    COAT = BAS6                                                              # the basalt crust on the steel
    COLD = BAS6
    EDGE = Rock.EDGE
    SEAM = LAVA                                                              # its glowing seams
    OUTL, UPT = getattr(Rock, 'OUTL', Scald.OUTL), getattr(Rock, 'UPT', Scald.UPT)
    CW = 2.5
    RIDE = tuple(FEf.UMB)                                                    # chips of burnt stone ride the crescent (FE's)
    GRAIN = (LAVA[1], LAVA[2], LAVA[3], LAVA[4])
    PAL = MAG                                                                # the molten crescent: crust -> yellow heat
    INNER = DARKM
    HOT = 1.55
    SHEETS = (12, 16, 22)
    FLAME = 0                                                                # no fire tongues on the steel: steam hisses out of the seams
    VENT = 1.15
    SEAMS = (.34, .58, .82)
    FIN_EVENTS = [(0, 'impact'), (1, 'rock_bursts'), (2, 'damage_pulse'), (6, 'chunks_land'), (19, 'ground_clear')]
    FIN_NOTE = ('at the feet of the foe hit by the heavy blow, 50 px ahead in the previews: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own steam field on heavy hits '
                '(GROUND steam, radius 42); the block and the chunks sink back and the cracks cool as that field takes over')
    BU_EVENTS = [(0, 'impact'), (1, 'steam_jet'), (11, 'ground_clear')]

    # -------------------------------------------------------------------------------------------- what the blade wears
    def blade(s, st, T, g, t, k, body, back, wind=(0., 0.), n=None, **kw):
        lay = st.cast_back if back else st.cast; s.coat(lay, g, t, s.CW, body=body, T=T * 8 / 6, seed=3, seams=s.SEAMS)
        s.vent(lay, T, s.NA, g, t, k, body, wind=wind)

    def infused(s, st, d, f, g, t, hi, bk):
        """the melt crusts over the steel from the grip to the point (its seams stay lit); the water on it flashes into steam (Scald.infuse)"""
        if f < 3: return
        lay = st.cast_back if bk else st.cast; c = clamp((f - 3) / 5) ** .8; w = float(np.interp(f, (3, 7, 10, 15), (1.6, s.CW * 1.2, s.CW * 1.08, s.CW)))
        s.coat(lay, g, t, w, hi=max(.18, c), body=d.body, T=f * 1.5, seed=3, seams=s.SEAMS, glint=None)

    def expire(s, d, f):
        """the steam stops and a last thread curls up (Scald); the crust cracks and breaks off in chips that fall and sink (E_sword)"""
        st = Scald.expire(s, d, f); st2 = Sword.expire(s, d, f)
        for n, L2 in st2.L.items():
            m = L2.on(); L = getattr(st, n); L.a[m] = L2.a[m]
        return st

    def paint(s, st, sheets, d=None):
        """the cooler melt crusts over in dark flecks of basalt (FE), and the steam boils off its top edge (Scald)"""
        nz = wav(83, _gx / 3.2, _gy / 2.4) + .45 * wav(84, _gx / 1.6, _gy / 1.3)
        crust = lambda h: np.where((h > .1) & (h < 1.2) & (nz > .15 + .75 * h), np.minimum(h, .26), h)
        Scald.paint(s, st, [(crust(a), crust(b), c) for a, b, c in sheets], d)

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        Scald.extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big); Rock.extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big)

    # -------------------------------------------------------------------------------------------- the blows at the foe
    def melt(s, st, f, k, R=1.0, end=None):
        """a pool of melt opens under the block: white-hot, then it crusts from the edge in, red, dark"""
        h = float(np.interp(f, (0, 1, 3, 6, 9, 12), (.55, 1.0, .92, .62, .30, 0)))
        if h <= 0: return
        rho, th = polar(FX, FY, K); nz = .6 * wav(95, (_gx - FX + 99) / 6, (_gy - FY + 99) / 5) + .4 * wav(96, (_gx - FX + 99) / 3, (_gy - FY + 99) / 3)
        rr = (14 + 4 * nz) * k * R * min(1, (f + 1) / 2); G = st.ground
        for frac, c, lo in ((1.0, fews_MELT[0], 0), (.80, fews_MELT[1], .2), (.60, fews_MELT[2], .45), (.40, fews_MELT[3], .65), (.20, fews_MELT[4], .88)):
            if h > lo: G.put(cv2.medianBlur((rho < rr * frac * (.6 + .4 * h)).astype(np.uint8), 3).astype(bool), c)

    def block(s, st, d, f, k):
        """the big faceted block heaves up out of the melt, its seams white-hot, cooling; it sinks back at the end"""
        e = float(np.interp(f, (0, 1, 2, 3, 4, 14, 19), (0, .55, .98, 1.12, 1.05, 1.0, 0)))
        if e <= .03: return
        heat = float(np.interp(f, (0, 2, 5, 10, 16), (1.45, 1.40, 1.10, .70, .35))); sz = 21.0 * k * (s.TALL[d.name] * .35 + .65); y = FY - 1
        st.shade(FX + sz * .35, y + 1, sz * 1.3 * min(1, e), sz * .58 * min(1, e), .30)
        tmp = Lay(); JAG[0].draw(tmp, FX, y - sz * (1.05 * e - .55), sz, rotm(.10, .9 + .02 * f, .22), heat, cols=BAS6, ground=y + 1.5)
        s.underlit(tmp, clamp(1.25 - f / 9)); m = tmp.on(); st.impact.a[m] = tmp.a[m]      # it stands in front of the steam that jets up round it

    def underlit(s, tmp, lit):
        """the melt and the fire under it light a stone from below: its lowest pixels warm"""
        if lit <= .1: return
        m = tmp.on(); e1 = m & ~np.roll(m, -1, 0); e2 = m & ~np.roll(m, -2, 0) & ~e1
        tmp.put(e1, fews_HOTS[2] if lit > .65 else fews_HOTS[1] if lit > .35 else fews_HOTS[0])
        if lit > .5: tmp.put(e2 & (wav(97, _gx / 2.0, _gy / 2.0) > -.2), fews_HOTS[0])

    def rocks(s, st, d, b, k, spec, sink=0.0, lit_at=8.0):
        """chunks of basalt flung out of the blow, b frames after it burst: each on its own arc, tumbling; it lands, hops once, skids and lies still; its seams cool"""
        ga = math.atan2(d.dy / K, d.dx); sq = .72 if (d.name in GUARD or d.near) else 1.0; items = []
        for a, run, sz, pk, dl, sd in spec:
            t = b - dl
            if t <= 0: continue
            A = ga + math.radians(a * sq); ca, sa = math.cos(A), math.sin(A); Tf = 2.0 + run / 28; R1 = run * k
            if t < Tf: q = t / Tf; r_ = lerp(4 * k, R1, 1 - (1 - q) ** 1.4); z = 7 * k * (1 - q) + pk * k * 4 * q * (1 - q); tt = t
            elif t < Tf + 1.4: h = (t - Tf) / 1.4; r_ = R1 * (1 + .08 * (1 - (1 - h) ** 2)); z = pk * k * .16 * 4 * h * (1 - h); tt = t
            else: r_ = R1 * 1.08; z = 0.0; tt = Tf + 1.4
            items.append((FY + sa * r_ * K, FX + ca * r_, z, sz * 1.35 * k ** .6, tt, sd, ca))
        ht = clamp(1.15 - b / 11); crack = fews_HOTS[min(4, int(ht * 4.5))] if ht > .12 else fews_ROCK[0]
        for y, x, z, s_, tt, sd, ca in sorted(items):
            if z < 30: st.shade(x, y + 1, s_ * .95 * (1 - sink), s_ * .42 * (1 - sink), .32 * (1 - .5 * min(1, z / 20)))
            M = rotm(.4 + .9 * tt * math.sin(sd), sd * 1.3 + .7 * tt, (1 if ca > 0 else -1) * .8 * tt + sd); tmp = Lay()
            simstone(tmp, x, y - z - s_ * .38 + sink * s_ * 1.3, s_, M, sd, cols=fews_ROCK, flat=.7, long=1.15, crack=crack, edge=fews_SHEEN)
            if sink > 0: tmp.a[int(y) + 2:] = 0
            s.underlit(tmp, clamp(1.25 - b / lit_at) * (1 if z < 8 else .7)); m = tmp.on(); (st.debris if y >= FY - 2 else st.trail).a[m] = tmp.a[m]

    def rests(s, d, k, spec):
        ga = math.atan2(d.dy / K, d.dx); sq = .72 if (d.name in GUARD or d.near) else 1.0
        return [(FX + math.cos(ga + math.radians(a * sq)) * run * k * 1.08, FY + math.sin(ga + math.radians(a * sq)) * run * k * 1.08 * K) for a, run, sz, pk, dl, sd in spec[:7]]

    def rays(s, st, b, k):
        """for two frames light breaks out round the block"""
        if b > 1: return
        r = np.random.default_rng(5); x, y = FX, FY - 5 * k; Lm = (24, 38)[b] * k
        for i in range(11):
            a = -math.pi * (i + .5) / 11 + r.uniform(-.12, .12); l = Lm * r.uniform(.6, 1.05); w = r.uniform(.04, .07)
            st.impact.poly([(x, y), (x + math.cos(a - w) * l, y + math.sin(a - w) * l * .85), (x + math.cos(a + w) * l, y + math.sin(a + w) * l * .85)], fews_HOTS[3])

    def finisher(s, d, f):
        """0 the blade strikes: the ground splits, light breaks out; 1-3 the melt opens and the block heaves up out of it, the water in the ground flashes: steam jets up round it and a ring runs out,
        chunks are flung; 3-9 the steam rolls up and out lit orange from below, the chunks land, hop and skid; 9-15 the steam climbs, whitens, tears, curls rise off the cooling chunks;
        15-19 the block and the chunks sink back, the cracks go dark"""
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT); k = s.FIN_K[d.name]; b = f - .6
        s.ground(st, d, f, k); s.melt(st, f, k)
        if f <= 1:
            for rr, c in ((10, ffws_HEATC[2]), (6, ffws_HEATC[3])): st.impact.disc(FX, FY - 4, rr * k * (1.25 if f else 1), rr * k * .62, c)
        s.rays(st, f, k)
        Db, Df = s.column(d, b, k); under = np.clip(Db.under(Df) * 1.15, 0, 1) * max(0, 1.0 - .1 * max(0, b - 6))
        T = f * 1.0; amt = .85 + .08 * f; holes = .05 * max(0, f - 6)
        for D_, lay, sd in ((Db, st.back, 81), (Df, st.front, 91)):
            if D_.max() > .2: ffws_steam(lay, ffws_tear(D_, T, amt, holes, seed=sd, sc=.8), under, cut=.26, n=5, speck=10, nb=1.0, tone=-.10, self_sh=.40, warm=.30, rag=.40)
        s.block(st, d, f, k); s.rocks(st, d, f - .8, k, fews_CH, clamp((f - 15) / 4)); s.sparks(st, d, f, k, 18)
        s.wisps(st, d, f - 9, k, s.NB - 9, s.rests(d, k, fews_CH) + [(FX, FY)])
        w = float(np.interp(f, (0, 1, 3, 6, 10, 14), (.7, 1.0, .9, .6, .25, 0))); st.pool(FX, FY - 8 * k, (46 + 34 * w) * k, (255, 118, 40), .46 * w); st.pool(FX, FY - 4, 26 * k, (255, 190, 100), .28 * w)
        return s.keep_off(st, d, s.FIN_AT)

    def burst(s, d, f):
        """a light hit: the ground cracks under the foe, a spot of melt, a few chips of basalt pop out and a jet of steam hisses up and tears; the chips cool and sink"""
        st = Stage(); D0 = s.BURST[0]; st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * D0, FY - d.dy * D0); k = .62; b = f - .5
        s.ground(st, d, f, k, R=.75, cracks=s.VCR[1::2], end=s.NU); s.melt(st, f * 1.3, k, .7)
        if f == 0:
            for rr, c in ((6, ffws_HEATC[2]), (3.5, ffws_HEATC[3])): st.impact.disc(FX, FY - 3, rr, rr * .62, c)
        Db, Df = s.column(d, b * 1.15, k, n=3); under = Db.under(Df); fade = 1 - clamp((f - 7) / 4)
        for D_, lay, sd in ((Db, st.back, 83), (Df, st.front, 93)):
            if D_.max() > .2: ffws_steam(lay, ffws_tear(D_ * fade, f * 1.0, .8 + .08 * f, .06 * max(0, f - 5), seed=sd, sc=.8), under, cut=.26, n=4, speck=6, tone=-.10, self_sh=.40, warm=.30, rag=.40)
        s.rocks(st, d, b * 1.2, 1.0, fews_BCH, clamp((f - 8) / 3.5), 6.0); s.sparks(st, d, f, k, 10, 37)
        w = float(np.interp(f, (0, 1, 3, 6, 9), (.6, .9, .6, .25, 0))); st.pool(FX, FY - 6, 40 * k + 14, (255, 118, 40), .40 * w)
        s.keep_off(st, d, D0); return s.bu_aside(st, d)


if __name__ != '__main__': module(Blast(), globals())
