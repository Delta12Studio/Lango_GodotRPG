"""FF - Wide Flames on the sword (tier 2). The kit of F_sword, bigger: the steel carries taller flames, every swing tears a wider crescent of fire with longer, thicker flame hair,
and drops of burning fire fall off it, land and flare up as small flames that burn out on the ground. mayhem_weapon.gd bursts tier-2 swords on heavy hits only:
the heavy third blow ends in a fire explosion at the foe (FFF's, at 0.6 size) with three burning gobs and a thin grey wisp (the black smoke stays tier 3's), and the game lays its own fire field there (GROUND 'fire', radius 24)."""
from fire8 import *
from flame import comet
from E_sword import module
from F_sword import Blaze
from FFF_sword import T1, T2, T3, TS, HIT


class Wide(Blaze):
    ID, NAME, TIER = 'FF', 'Wide Flames', 2
    NB = 15
    KA = .40
    KS = .95
    LIGHT = (35, 10.0, 19, 9)                                              # halfway between F (35, 9, 17, 8) and FFF (35, 11, 23, 11)
    HEAVY = (42, 13.5, 27, 11)
    SPINP = (37, 11.0, 22, 15)
    SPIN2 = False                                                          # the spin ring is a single sheet
    INNER = DEEP
    SHIFT = 30                                                             # N, NE, NW: the burst is drawn 30 px aside to her sword hand (visual_offset_px)
    SPARK = (8, 14)
    FIN = .60                                                              # 0.6 of FFF's explosion
    SMOKY = False                                                          # the black column stays FFF's: here only a thin grey wisp
    WISP = True
    GOBN = 3
    FIN_R = 32
    FIN_EVENTS = [(0, 'impact'), (1, 'damage_pulse'), (9, 'flames_out'), (14, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32) and lays its own fire field there (GROUND fire, radius 24); the flames left here burn out as that field takes over'
    DROPS = {'slash_1': (.42, .70), 'slash_2': (.38, .66), 'slash_3': (.30, .52, .74, .90), 'spin': (.30, .55, .80)}      # where along the arc the burning drops fall off

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        """burning drops: they leave the crescent where the head has passed, fall, land and flare up as a small flame that burns out before the part ends"""
        if phase == 'spin': on, off, end = 67, 250, sum(TS)
        else: ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; on, off, end = sum(ms[:h0]), sum(ms[:h1]), sum(ms)
        a0, a1 = math.radians(arc[0]), math.radians(arc[1]); r = np.random.default_rng(len(phase) * 7 + int(big)); h = FY - C[1]; sq = .64 if phase == 'spin' else .68
        for i, u in enumerate(s.DROPS[phase]):
            u += r.uniform(-.03, .03); A = a0 + (a1 - a0) * u; tb = on + (off - on) * u; q = (now - tb) / 50; Ru = R * (.72 + .28 * math.sin(min(1, u / .34) * math.pi / 2)) - 2; vo = r.uniform(.6, 1.2)
            if q < 0: continue
            x0, gy0 = C[0] + math.cos(A) * Ru, FY + math.sin(A) * Ru * sq; z0 = h + lerp(*lift, u); g, vz = 9.0, 3.0; tl = (-vz + math.sqrt(vz * vz + 2 * g * z0)) / g
            pos = lambda t: (x0 + math.cos(A) * vo * t, gy0 + math.sin(A) * vo * t * K, max(0.0, z0 - vz * t - g / 2 * t * t))
            if abs(pos(tl)[0] - FX) < 15 and abs(pos(tl)[1] - FY) < 9: continue      # never on her feet
            left = (end - 8 - tb) / 50 - tl                                  # frames it may burn on the ground
            if q < tl:
                pts = [(lambda p: (p[0], p[1] - p[2]))(pos(t)) for t in np.arange(q, max(0, q - .9) - .01, -.06)]; x, gy, z = pos(q)
                if not (abs(x - FX) < 13 and gy - z > FY - 44 and gy < FY + 4): burn(st.at(gy), comet(pts, 3.6 if big else 3.0, 1.9, now / 50, i * 5 + 3), speck=4)
            elif left > .5:
                x, gy, _ = pos(tl); e = (q - tl) / left
                if e < 1:
                    L = (12 if big else 9) * min(1, .55 + 2.5 * e) * (1 - e ** 2.2); Z = tuft(now / 50, 12, x, gy, L, i, 1.75 - .5 * e) if L > 3.5 else None
                    if Z is not None: burn(st.at(gy), Z, speck=5)
                    st.pool(x, gy, 14, (255, 110, 34), .12 * (1 - e))


if __name__ != '__main__': module(Wide(), globals())
