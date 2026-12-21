"""IW - Frost Water on the sword (tier 2). Water runs up the steel and ice grows in it: a glossy sheath of deep blue water with a white lit edge and teal ice barbs frozen into it.
Every swing throws a crescent of water with a white leading edge that freezes behind the blade: a white freeze front runs up it from the tail and leaves clear teal ice, see-through, white-lit.
The drops it throws freeze where they land into little teal ice spikes that crack and melt. mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32): the heavy third blow
slaps down a crown of water that freezes stiff in one flash into a crown of teal ice spikes on a frozen pool, stands, then shatters into splinters; the game lays its own ice field there (GROUND 'ice', radius 24)."""
from dirs import *
import cv2
from E_sword import module, _up, mine
from E import facets
from W_sword import Water, WHITE, faint
from WWW import AQ, FOAM, RIM
from III import Chips
from I_sword import recolor, key_, keys
from flame import splat
import IW as IWf

TEAL = IWf.ICE                                                              # 6 tones: deep .. clear
FREEZE = [(AQ[0], TEAL[0]), (AQ[1], TEAL[0]), (AQ[2], TEAL[1]), (AQ[3], TEAL[2]), (AQ[4], TEAL[3]), (AQ[5], TEAL[4]), (AQ[6], TEAL[5]),
          (FOAM[0], IWf.RIME[1]), (FOAM[1], IWf.RIME[2]), (FOAM[2], IWf.RIME[3]), (FOAM[3], IWf.RIME[4]), (RIM, hx('#0c2340'))]
BORNT = [(a, IWf.BORN[min(5, max(0, i - 2))]) for i, a in enumerate(AQ)] + [(f, WHITE) for f in FOAM]


def tint(lay, tones):
    """every colour of a layer -> the tone of the ice nearest to it in brightness"""
    on = lay.a[..., 3] > 0
    if not on.any(): return
    Lt = np.array([.3 * c[0] + .59 * c[1] + .11 * c[2] for c in tones]); px = lay.a[..., :3][on].astype(np.float32); L = px @ np.float32([.3, .59, .11])
    lay.a[..., :3][on] = np.array(tones, np.uint8)[np.abs(L[:, None] - Lt[None]).argmin(1)]


class Freeze(Water):
    ID, NAME, TIER = 'IW', 'Frost Water', 2
    TOPCAP = {('finisher', 'S'): 0.85, ('finisher', 'SE'): 0.78, ('finisher', 'SW'): 0.72}      # in front of her the crown keeps this much of its height: its body stays 6 px off her and below her feet
    ICET = TEAL                                                             # the ice: its tones deep .. clear
    TABLE = FREEZE
    BORNT = BORNT
    CLEARI = .78                                                            # how solid the clear planes of the ice are
    FZ = (1.9, 1.3, .75)                                                    # freezing: (how fast behind the blade, how fast with age, how late)
    CW = 3.3
    LIGHT = (37, 15.0, 2, (2.4, 3.0), 5)
    HEAVY = (46, 20.0, 4, (2.8, 3.4), 29)
    SPIN = (40, 17.0, 3, (2.4, 3.0))
    DROP = 3
    NDROPS = (8, 12)
    FOAMY = 0.0
    BARBS = ((.40, 3.0), (.66, 2.6))
    CROWN = (14.5, 33, 1.40)
    BU_CROWN = (10, 24, .75)
    NB = 18
    FROZE = 4.0                                                             # the frame of the crown that freezes
    BREAK = 11                                                              # when the frozen crown shatters
    FIN_R = 32
    FIN_EVENTS = [(0, 'impact'), (4, 'freeze'), (11, 'ice_breaks'), (17, 'ground_clear')]
    FIN_NOTE = 'at the feet of the foe hit by the heavy blow: mayhem_weapon.gd bursts tier-2 swords on heavy hits only (radius 32) and lays its own ice field there (GROUND ice, radius 24); the frozen pool melts here as that field takes over'

    _fz = None

    # -------------------------------------------------------------------------------------------- the crescent freezes behind the blade
    def split(s, X, Y, h, nr, u, head, age):
        fz = (head - u) * s.FZ[0] + age * s.FZ[1] - s.FZ[2]; F = splat(X, Y, np.where(h > 0, np.clip(fz + 1.0, .03, 3.0), 0)); s._fz = F if s._fz is None else np.maximum(s._fz, F)
        return splat(X, Y, h, ~nr), splat(X, Y, h, nr)

    def gloss(s, tmp, G, T):
        Water.gloss(s, tmp, G, T)
        if s._fz is None: return
        F = cv2.dilate(s._fz, np.ones((3, 3), np.uint8)) - 1.0; s._fz = None; on = tmp.on(); had = F > -.97
        ice = on & had & (F > .22); born = on & had & (F > 0) & (F <= .22); ky = keys(tmp.a[..., :3])
        for tbl, m in ((s.TABLE, ice), (s.BORNT, born)):
            for a, b in tbl: q = m & (ky == key_(a)); tmp.a[..., :3][q] = b
        clear = ice & np.isin(keys(tmp.a[..., :3]), [key_(c) for c in s.ICET[1:4]]); tmp.a[..., 3][clear] = int(255 * s.CLEARI)
        y, x = np.nonzero(ice & (keys(tmp.a[..., :3]) == key_(s.ICET[2])))                     # white facet lines across the clear ice
        if len(x): k = ((x * 3 + y * 5 + int(T * 2)) % 23 == 0); tmp.a[y[k], x[k], :3] = WHITE; tmp.a[y[k], x[k], 3] = 255

    # -------------------------------------------------------------------------------------------- the sheath: water with teal ice barbs frozen into it
    def dress(s, tmp, g, t, w, T, hi):
        Water.dress(s, tmp, g, t, w, T, hi); bx, by = t[0] - g[0], t[1] - g[1]; Lb = math.hypot(bx, by)
        if Lb < 9: return
        ux, uy = bx / Lb, by / Lb; nx, ny = _up(ux, uy); on = tmp.on()
        for q, L in s.BARBS:
            if q < hi - .08:
                x, y = g[0] + ux * Lb * q + nx * w * .8, g[1] + uy * Lb * q + ny * w * .8; ex, ey = x + (nx * .8 + ux * .6) * L, y + (ny * .8 + uy * .6) * L; B = Lay()
                facets(B, [([(x - ux * 1.6, y - uy * 1.6), (ex, ey), (x + ux * 1.6, y + uy * 1.6)], [s.ICET[1], s.ICET[2], s.ICET[3], s.ICET[4], s.ICET[5], WHITE], 4)], outline=s.TABLE[-1][1]); m = B.on() & ~on; tmp.a[m] = B.a[m]

    # -------------------------------------------------------------------------------------------- drops that freeze where they land
    def crumble(s, L, x, gy, zz, e, i):
        """the drop freezes on the spot into two or three little spikes of ice that crack and are gone"""
        g = min(1, e / 1.2) * (1 - clamp((e - 3.6) / 2.2)); n = 2 + i % 2
        if g <= .05: return
        for j in range(n):
            o = (j - (n - 1) / 2) * 2.0; hgt = (3.2 + 1.6 * ((i + j) % 3)) * g; x0 = x + o; lean = (j - (n - 1) / 2) * .45
            if hgt < 1: continue
            P = [(x0 - 1.3, gy), (x0 + lean * hgt * .5, gy - hgt), (x0 + 1.3, gy)]; B = Lay(); facets(B, [(P, [s.ICET[1], s.ICET[2], s.ICET[3], s.ICET[4], s.ICET[5], WHITE], 4)], outline=s.TABLE[-1][1]); m = B.on(); L.a[m] = B.a[m]

    def dot(s, st, x, y, r, i, k=1.0):
        """the splash freezes flat: a clear teal ice skin the ground shows through, a white lit rim, one glint"""
        g = st.ground; m = ((_gx - x) / (r * 1.3)) ** 2 + ((_gy - y) / (r * .72)) ** 2 < 1
        if not m.any() or k <= 0: return
        g.alpha = .55 * k; g.put(m, s.ICET[4]); g.alpha = .85 * k; g.put(m & ~np.roll(m, 1, 0), WHITE); g.put(m & ~np.roll(m, -1, 0), s.ICET[2]); g.alpha = 1.0

    # -------------------------------------------------------------------------------------------- the heavy blow: a crown of water that freezes stiff, stands and shatters
    def frozencrown(s, st, d, f, R, top, pk, n, froze, brk, quick=1.0, dry_at=8.0, chips=14):
        q = min(f, froze); s.crownsplash(st, d, q, R, top, pk, quick=quick, dry_at=99)
        if f >= froze:
            recolor(st, s.TABLE if f > froze else s.BORNT, names=('back', 'front', 'ground', 'debris')); tint(st.residue, s.POOLT if f > froze else s.ICET[3:] + [WHITE])
            if f == froze: st.pool(FX, FY - 8, 30 * R / 14, (200, 245, 255), .5)
            for lay in (st.back, st.front):                                # glints run over the frozen crown
                y, x = np.nonzero(lay.on() & (keys(lay.a[..., :3]) == key_(s.ICET[3])))
                if len(x): k = ((x * 7 + y * 3 + f * 5) % 31 == 0); lay.a[y[k], x[k], :3] = WHITE
        if f >= brk:                                                       # it shatters: the crown is gone, splinters fly, the frozen pool melts
            for lay in (st.back, st.front, st.debris): lay.a[:] = 0
            melt = clamp((f - brk - 1) / max(1, n - brk - 2))
            for g in (st.ground, st.residue): g.a[..., 3] = (g.a[..., 3] * (1 - melt)).astype(np.uint8)
            faint(st)
            C = Chips(57 + int(R)).add(brk, chips, FX, FY - 4, z=(3, top * .35), up=(1, 3.5), sp=(2, 6 * R / 14), size=(1.4, 2.6 * R / 14 + .6), g=3.2, spread=R * .45, push=s.away(d))
            C.draw(st.debris, f, melt=2); recolor(st, [(a, b) for a, b in zip(__import__('III').TONE, s.CHIPT)], names=('debris',))
            if f - brk < 2: st.pool(FX, FY - 6, 28 * R / 14, (200, 245, 255), .35 * (1 - (f - brk) / 2))
        elif f > froze: s.cracks(st, f, R, froze)

    def cracks(s, st, f, R, froze): pass                                    # what the frozen crown shows as it stands (IWW: it cracks)

    CHIPT = [TEAL[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3], TEAL[4], TEAL[5], WHITE]
    POOLT = [TEAL[1], TEAL[2], TEAL[3], TEAL[4], TEAL[5]]

    def finisher(s, d, f):
        st = Stage(); st.mark('impact_center', FX, FY); st.mark('caster_feet', FX - d.dx * s.FIN_AT, FY - d.dy * s.FIN_AT)
        if f == 0: st.debris.disc(FX, FY - 2, 6.5, 4, s.PAL[5]); st.debris.disc(FX, FY - 2, 3.4, 2.1, s.PAL[6])
        s.frozencrown(st, d, f, *s.CROWN, s.NB, s.FROZE, s.BREAK); return st


if __name__ != '__main__': module(mine(Freeze()), globals())
