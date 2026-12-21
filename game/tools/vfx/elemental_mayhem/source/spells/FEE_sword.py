"""FEE - Magma Boulder on the sword (tier 3). The kit of F_sword with the stone and melt of the approved FEE: the steel wears a thick coat of black basalt split by blazing seams, flames lick off it and drops of melt fall;
every swing cuts a crescent of black obsidian, white-hot only along the blade and split by glowing cracks; chips of basalt ride it and fly off, gobs of melt drop from it and splat into puddles that crust over.
mayhem_weapon.gd bursts tier-3 swords on every hit: a light hit (slash 1, 2) breaks a little rock open at the foe, a pop of fire and three burning lumps of basalt (radius 38).
The heavy third blow breaks the ground open at the foe as FEE's boulder does when it lands (radius 56; the game lays its own lava field there, radius 42): a white-hot rupture with torn tongues of fire, a crown of liquid melt,
lumps of basalt thrown out on true arcs, broken chunks of basalt heaving up round a lake of moving crust; then the melt goes dark from the rim inwards, the lumps and chunks sink, the cracks close.
Stone and melt, not a fire mountain (that is FFE's meteor). Nothing flies at her: everything is thrown forward and aside, and nothing of a blow ever lies on her
(in N, NE, NW it is cut 6 px round her outline, E_sword's HALO; elsewhere what stands above her is cut round her outline)."""
from fire8 import *
from flame import wav
from E_sword import Sword, module
from F_sword import Blaze
from FFF_sword import T1, T2, T3, TS, HIT, steel, fine, bladefire, her_mask, GUARD, shun
import FEE as B
import FE as FEf
from FFE import LAVA, BAS6, NV, Rift, star
from FFE_sword import Lava, crust_pool, nobubbles, lv_bmeta
from FE_sword import chunks

OBS = [NV, NV, BAS6[1], BAS6[2], BAS6[3], LAVA[3], LAVA[5], LAVA[6]]              # the obsidian crescent: black glass, white-hot only at the blade
DARKO = [NV, NV, BAS6[0], BAS6[1], LAVA[0], LAVA[1], LAVA[2], LAVA[3]]            # the heavy blow's second sheet, the spin's second turn: black with a red heart
CHIPS = (NV, BAS6[1], BAS6[2], BAS6[3], LAVA[2], LAVA[4])                         # chips of basalt, their tops still glowing
SIZE = {'N': 1.0, 'NE': 1.0, 'NW': 1.0, 'E': .92, 'W': .92, 'SE': .82, 'SW': .82, 'S': .76}      # the rupture against FEE's: lower where it stands in front of her
CHUNKS = ((-30, 46, 20.0, 0, (.08, .9, .20)), (24, 47, 10.5, 1, (-.15, 2.1, -.28)), (70, 43, 8.0, 2, (.20, 4.0, .35)), (-84, 44, 11.5, 1, (.05, 5.2, -.40)), (118, 40, 7.0, 2, (-.10, 1.3, .15)), (-130, 40, 8.5, 0, (.12, 3.3, -.30)))      # broken basalt round the lake (angle from the blow, px, size, kind, tilt): one big, the rest smaller, lopsided, none on her side
SPOTS = ((.05, 36, 5.2), (1.62, 31, 4.2), (-1.52, 33, 4.6), (.80, 44, 3.6))      # FEE's splashes round the lake, the one toward her moved forward
LITTLE = ((-.62, 24, 3.4, 6.0), (.08, 30, 4.0, 7.0), (.70, 26, 3.0, 6.4))          # the three lumps of a light hit: (way off the blow, px, size, upward speed)


def her_way(d): return math.atan2(-d.dy / K, -d.dx)                     # the ground angle from the foe toward her, as FEE measures its ways


@lru_cache(None)
def frags_(dn):
    """FEE's eight lumps, fanned out ahead and aside (none back toward her)"""
    sc = SIZE[dn]; return [(a * .58, D * sc, s * sc ** .5, B._flight(D * sc, 12, vz, 2.4), i) for i, (a, D, s, vz) in enumerate(B.FRAG)]


@lru_cache(None)
def little_(dn): return [(a, D, s, B._flight(D, 10, vz, 2.4), i) for i, (a, D, s, vz) in enumerate(LITTLE)]


@lru_cache(None)
def crown_(dn):
    """FEE's crown of melt without the gulps that would come down on her"""
    d = Dir(dn); h = her_way(d); sc = SIZE[dn]; return tuple((a, w_ * sc, hi * sc, w, b, dur) for a, w_, hi, w, b, dur in B.CROWN if math.cos(a - h) < .30)


@lru_cache(None)
def rift_(dn, small=False):
    """FEE's crack star, its arms run ahead and aside"""
    d = Dir(dn); g = math.atan2(d.dy / K, d.dx)
    arms = ((.10, 30), (.95, 22), (-.85, 24), (1.75, 16), (-1.70, 18)) if small else ((.10, 76), (.78, 50), (-.66, 58), (1.62, 40), (-1.56, 44), (2.10, 26), (-2.15, 24))
    return Rift(star(23 if small else 19, FX, FY, [(g + b, l) for b, l in arms], 3.0 if small else 4.0, .9))


@lru_cache(None)
def mblast(dn):
    """FEE's white-hot break (FEE._blast) at the size of this facing"""
    d = Dir(dn); sc = SIZE[dn]; F = B.Fluid(9, rise=.26, cool=.82, burn=.018, curl=.55, drag=.95, turb=1.1, fade=.92, press=.8, weight=-.10); out = []; X, Y = FX, FY - 12 * sc
    dd = np.hypot(XX - X, (YY - Y) / .85) + 1; ux, uy = (XX - X) / dd, (YY - Y) / dd
    for f in range(B.NI):
        if f < 3:
            m = B.blob(X, Y, (16, 30, 28)[f] * sc, (13, 24, 22)[f] * sc, .55) * 1.1
            for j in range(9):                                             # torn tongues, uneven, bent
                a = -math.pi / 2 + (j - 4) * .62 + .25 * math.sin(j * 2.3 + d.ang) + d.dx * .3; l = (52, 34, 46, 30, 58, 36, 44, 28, 40)[j] * (.45, .95, 1.05)[f] * sc; px, py = X, Y; n = 8; wd = (13, 10, 12, 9, 14, 10, 12, 9, 11)[j] * sc ** .5; bd = (.2, -.25, .15, -.3, .1, .25, -.2, .3, -.1)[j]
                for e_ in range(n): e = e_ / n; a_ = a + bd * e * 1.6; qx, qy = px + math.cos(a_) * l / n, py + math.sin(a_) * l / n * .9; m = np.maximum(m, B.segm(px, py, qx, qy, wd * .6 * (1 - e) ** 1.2 + .25, wd * .6 * (1 - e - 1 / n) ** 1.2 + .05) * (1.08 - .74 * e)); px, py = qx, qy
            F.emit(m, heat=(2.0, 1.85, 1.45)[f], mix=0, rough=0); v = (6, 9, 4)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v + d.dx * 2, uy * v - 2 + d.dy * 1.4, .8)
        if f >= 3: F.cool = .70 if f < 6 else .54
        F.step()
        if f < 3: F.heat = np.maximum(F.heat, (1.75, 1.75, 1.45)[f] * B.blob(X, Y, (14, 26, 24)[f] * sc, (11, 20, 19)[f] * sc, .25))
        if f >= 3: F.heat *= np.clip(1.75 - np.hypot(_gx - X, _gy - Y) / ((64 - 7 * (f - 3) if f < 9 else 18) * sc), 0, 1)
        out.append(F.heat.copy())
    return out


class patched:
    """FEE's ground, lumps and crown, turned for this facing while a frame is drawn"""
    def __init__(s, dn, little=False): s.new = {'_rift': (lambda n: rift_(n)), '_frags': little_ if little else frags_, 'CROWN': crown_(dn), 'SPOTS': SPOTS}
    def __enter__(s): s.old = {k: getattr(B, k) for k in list(s.new) + ['pool', 'cyc']}; s.new.update(pool=crust_pool, cyc=nobubbles(s.old['cyc'])); [setattr(B, k, v) for k, v in s.new.items()]
    def __exit__(s, *a): [setattr(B, k, v) for k, v in s.old.items()]


class Boulder(Blaze):
    ID, NAME, TIER = 'FEE', 'Magma Boulder', 3
    KA = .38
    KS = .84
    COAT = BAS6                                                            # black basalt on the steel
    EDGE = LAVA[4]                                                         # its upper edge, lit by the seams
    SEAM = (LAVA[1], LAVA[2], LAVA[3], LAVA[4], LAVA[5], LAVA[6])          # blazing seams
    OUTL = NV
    CW = 3.0
    RIDE = CHIPS
    GRAIN = (LAVA[2], LAVA[3], LAVA[4], LAVA[5])                           # drops of melt that fall off the steel
    LIGHT = (36, 12.0, 9, 5)
    HEAVY = (45, 17.0, 12, 6)
    SPINP = (39, 14.0, 10, 8)
    PAL = OBS
    INNER = DARKO
    HOT = 1.98
    SPARK = (8, 14)
    DROPS = {'slash_1': (.56,), 'slash_2': (.50,), 'slash_3': (.36, .72), 'spin': (.40, .80)}      # gobs of melt that drop off the crescent (FFE_sword's puddles)
    SEAMS = (.22, .40, .58, .76, .90)

    # -------------------------------------------------------------------------------------------- what the blade wears
    def blade(s, st, T, g, t, k, body, back, **kw):
        lay = st.cast_back if back else st.cast; s.coat(lay, g, t, s.CW, body=body, T=T * 8 / 6, seed=5, seams=s.SEAMS); kw.setdefault('n', 6)
        fine(lay, bladefire(T, s.NA, g, t, k * s.KS, body, 7, hug=False, **kw))

    def aura(s, d, f):
        st = Blaze.aura(s, d, f); g, t = steel('idle', d.body, 0); s.trickle(st.debris, f, s.NA, g, t, 2, 37); return st

    def infused(s, st, d, f, g, t, hi, bk):
        """melt and black stone run together over the steel from the grip to the point and crust to basalt; the seams flare, then the flames settle on the coat"""
        if f < 3: return
        lay = st.cast_back if bk else st.cast; c = clamp((f - 3) / 5) ** .8; w = float(np.interp(f, (3, 7, 10, 15), (1.8, s.CW * 1.25, s.CW * 1.08, s.CW)))
        s.coat(lay, g, t, w, hi=max(.18, c), body=d.body, T=f * 1.5, seed=5, seams=s.SEAMS, glint=None)
        if f >= 9: fine(lay, bladefire(f * 31.25 / 50, s.NA, g, t, s.KA * clamp((f - 8) / 4), d.body, 7, n=6, hug=False))
        if f >= 8: s.trickle(st.debris, f, 16, g, t, 2, 41)

    def expire(s, d, f):
        """the flames die (F_sword), the basalt cracks and breaks off in pieces that fall and sink (E_sword)"""
        st = Blaze.expire(s, d, f); st2 = Sword.expire(s, d, f)
        for n, L2 in st2.L.items():
            m = L2.on(); L = getattr(st, n); L.a[m] = L2.a[m]
        return st

    # -------------------------------------------------------------------------------------------- the swing
    def paint(s, st, sheets, d=None):
        """black glass: the crescent's core is obsidian split by thin glowing cracks (fixed in the air, as the cut crescent is); only its rim keeps the heat, white at the blade, red as it cools"""
        U = np.maximum.reduce([np.maximum(a, b) for a, b, c in sheets]) > .1
        if not U.any(): return
        core = cv2.distanceTransform(U.astype(np.uint8), cv2.DIST_L2, 3) > 3.2; v = np.abs(wav(91, _gx / 5.0, _gy / 3.8) - wav(92, _gx / 5.0 + 1.7, _gy / 3.8 - .9))
        def glass(h):
            h = s.HOT * (np.clip(h, 0, None) / s.HOT) ** 1.6; g = np.where(core & (h > .1), np.minimum(h * .30, .56), h)
            return np.where(core & (h > .5) & (v < .065), np.maximum(g, .82 + .22 * (v < .03)), g)
        Blaze.paint(s, st, [(glass(a), glass(b), c) for a, b, c in sheets], d)

    def extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big):
        """chips of basalt ride the crescent and fly off; a few gobs of melt drop from it, splat and crust over"""
        if phase == 'spin': on, off, end = 67, 250, sum(TS)
        else: ms = {'slash_1': T1, 'slash_2': T2, 'slash_3': T3}[phase]; h0, h1 = HIT[phase]; on, off, end = sum(ms[:h0]), sum(ms[:h1]), sum(ms)
        n, size = (4, (2.6, 3.4)) if phase == 'spin' else (4, (2.8, 3.8)) if big else (3, (2.4, 3.2))
        s.riders(st, d, arc, C, R, lift, .64 if phase == 'spin' else .68, lambda u: on + (off - on) * u, now, end, n, size, {'slash_1': 7, 'slash_2': 19, 'slash_3': 31, 'spin': 53}[phase] + 3, inset=-2.0)
        Lava.extra(s, st, d, phase, arc, C, R, lift, head, tail, age, now, big)

    shield = Lava.shield
    BSHIFT, lv_bx, lv_bu_aside = Lava.BSHIFT, Lava.lv_bx, Lava.lv_bu_aside      # N, NE, NW: the burst stands aside like FFE's
    bz_aside = Lava.bz_aside                                               # the heavy blow cools on into her spin: it keeps clear of her spin poses too

    def meta(s, anim, d, phase): return lv_bmeta(s, Blaze.meta(s, anim, d, phase), d, phase)

    # -------------------------------------------------------------------------------------------- a light hit: a little rock breaks open at the foe
    BURST = (40, 38)
    NU = 14
    BU_EVENTS = [(0, 'impact'), (1, 'lumps_out'), (13, 'ground_clear')]
    BU_NOTE = 'at the foe hit by a light swing (slash 1, 2): mayhem_weapon.gd bursts tier-3 swords on every hit, radius 38 light, no lava field; 40 px in front of her in the previews'

    def burst(s, d, f):
        st = s.blast(d, f, .40, s.BURST[0], gobs=False, keep=False, smoky=False); heat = lerp(1.25, .45, clamp((f - 1) / 9))
        rift_(d.name, True).draw(st.ground, 16 + 9 * f, clamp((f + 1) / 2) * (1 - clamp((f - 8) / 5)), heat)
        with patched(d.name, little=True): B.frags(st, d, f - .6, heat, sink=clamp((f - 8.5) / 4.5), T=f, fire=clamp(1 - f / 7))
        B.hush(st); s.shield(st, d, s.BURST[0]); return s.lv_bu_aside(st, d)

    # -------------------------------------------------------------------------------------------- the heavy blow: the ground breaks open at the foe
    NB = B.NI + B.NE_
    SHIFT = 38                                                             # N, NE, NW: the blow stands aside to her sword hand
    FIN_R = 56
    FIN_EVENTS = [(0, 'impact'), (1, 'damage_pulse'), (3, 'chunks_up'), (B.NI, 'lava_cools'), (B.NI + B.NE_ - 1, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow, 50 px ahead in the previews: mayhem_weapon.gd bursts tier-3 swords on every hit (radius 56 heavy) and lays its own lava field on heavy hits (GROUND lava, radius 42); the lake here cools and closes as that field takes over'

    def slabs(s, st, d, g, heat):
        k = SIZE[d.name] ** .5; chunks(st, d, tuple((a, R * k, sz * k, kind, tl) for a, R, sz, kind, tl in CHUNKS), g, heat)

    def struck(s, st, d, k):
        """FEE.impact without the boulder: the rupture, the crown, the lumps, the lake; broken chunks of basalt heave up round it"""
        heat = mblast(d.name); T = k - B.NI; w = (1.0, 1.0, .92, .80, .68, .56, .46, .37, .29, .22, .16, .11, .07, .04, .02, 0, 0, 0)[k]; sc = SIZE[d.name]
        if w: st.pool(FX + d.dx * 8, FY + d.dy * 8, (48 + 44 * w ** .6) * sc, (255, 120, 36), .52 * w); st.pool(FX, FY, (28 + 34 * w) * sc, (255, 176, 80), .44 * w)
        B.ground_(st, d, T, lerp(1.30, .62, clamp((k - 2) / 13)), back(clamp((k + .4) / 3.4), 1.3), clamp((k + 1.2) / 3.5), clamp((k - 8) / 7), spot=clamp((k - 7) / 4), rel=-9)
        s.slabs(st, d, lambda i: (0, .40, .85, 1.10, 1.06)[k] * (1 - .08 * (i % 2)) if k < 5 else 1 - .08 * (i % 2), lerp(1.40, 1.05, clamp((k - 4) / 12)))
        if k < 4: B.flame(st.impact, heat[k], k)
        elif k < 5: B.steps_(st.impact, heat[k], (.20 + .065 * k, .30 + .065 * k, .52 + .02 * k, .68, .86, 1.05, 1.3), FIRE[2:], soft=1.1, speck=18 + 3 * k)
        B.crown(st, d, k)
        if k > 1: B.frags(st, d, k - 1.4, lerp(1.30, .55, clamp((k - 2) / 12)), T=T, fire=clamp(1.1 - k / 12) if k < B.NI - 2 else 0, stay=clamp((k - 10) / 5))
        r = np.random.default_rng(6); E = []
        for i in range(30):                                                # sparks, ahead and aside
            b, e = r.uniform(-3.1, 3.1), r.uniform(.2, 1.4); v, b0, l = r.uniform(8, 15) * sc, r.uniform(.6, 2), r.uniform(5, 11); t = k - b0; b = b if math.cos(b) > -.2 else math.pi - b
            if 0 <= t < l:
                q = (1 - .86 ** t) / .14; m = lambda q, t: d.P(math.cos(e) * math.cos(b) * (22 * sc + v * q), math.cos(e) * math.sin(b) * (22 * sc + v * q), 10 + math.sin(e) * v * q - .30 * t * t); x, y = m(q, t); x2, y2 = m(q + .86 ** t, t + 1); E.append((x, y, x2 - x, y2 - y, t / l, 2 if i % 3 else 1))
        embers(st.debris, E)

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); x, y = s.fin_at(d); st.mark('caster_feet', FX - x, FY - y)
        with patched(d.name):
            if f < B.NI: s.struck(st, d, f)
            else:
                c = f - B.NI; B.cold(st, d, c); q = (c + 1) / B.NE_
                s.slabs(st, d, lambda i: (1 - .08 * (i % 2)) * (1 - clamp((q - .15 - .06 * (i % 3)) / .62)), max(0, 1.05 - 1.2 * q))
        B.hush(st); s.shield(st, d, s.FIN_AT); return st


if __name__ != '__main__': module(Boulder(), globals())
