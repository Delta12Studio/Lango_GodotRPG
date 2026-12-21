"""wet_loop - status: the enemy is soaked (game: ElementStatus.wet, up to 6 s; the game also tints the sprite blue).
Readable at 1x but never bigger than the enemy: 3 - 5 drops (white core, dark blue outline) are always running down the sides of the body, they hang at its foot and drip into a little puddle under the feet (14 x 4 px), which rings where they land; a wet highlight streak sits on the lit upper left, a glint runs along it once a loop.
loop: seamless. end: the last drops fall, nothing new forms, the glint goes out.
Also the shared body helpers of all reactions (attachment points, preview enemy, metadata)."""
from dirs import *
from WWW import drop, isl, edge, shift, AQ, FOAM

ID, NAME, TIER = 'wet_loop', 'Wet', 0

# ================================================================================================ SHARED BY ALL REACTIONS
BODY = (12, 10.5, 11)                                                  # half width, half height, middle above the feet: the ordinary enemy these are drawn for (the slime, 24 x 21 px)
CX, CY, HY = FX, FY - 11, FY - 21                                      # centre and head of that body
POINTS = {'target_feet': [0, 0], 'target_center': [0, -11], 'target_head': [0, -21]}


def marks(st, **more):
    """the enemy-relative attachment points, in every frame"""
    st.mark('target_feet', FX, FY); st.mark('target_center', CX, CY); st.mark('target_head', CX, HY)
    for k, (x, y) in more.items(): st.mark(k, x, y)


def attach(extra=None):
    """what every reaction tells the programmer about where it sits on the enemy"""
    m = {'attach_to': 'enemy', 'attachment_points_px': dict(POINTS), 'attachment_note': 'px from the enemy feet (its node position). Made for an ordinary enemy of about 24 x 22 px (centre 11 px, head 21 px above the feet). For a taller enemy move the part by (centre - 11) or scale it by height / 22 in whole steps only',
         'made_for_body_px': [BODY[0] * 2, round(BODY[1] * 2)]}
    if extra: m.update(extra)
    return m


def slime(a, b, pos=(0, 0), ms=130, pic='enemies/slime/frame_%03d.png', k=6, j=0):
    """preview only: a slime that wobbles from a to b ms"""
    return [{'png': pic % ((j + t) % k), 'pos': pos, 'at': max(a, t * ms), 'until': min(b, (t + 1) * ms)} for t in range(int(a // ms), int(b // ms) + 1) if (t + 1) * ms > a]


VIEW_S = ((120, 96), lambda dn: (60, 74))                               # preview cell of a status on one enemy
VIEW_R = ((160, 140), lambda dn: (80, 100))                             # preview cell of a reaction (as crystal_shatter)


# ================================================================================================ WET
N = 16                                                                # one loop = 16 x 70 ms = 1.12 s
PH = {'loop': (N, 70, True), 'end': (8, 70, False)}
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/wet_loop', 'origin': 'target_feet', 'kind': 'status_on_target', 'phases': PH}}
VIEW = {'reaction': VIEW_S}
RX, RY = BODY[0] + .5, BODY[1] + .5                                    # the outline the water runs along


def rim(a, inset=0.): return CX + (RX - inset) * math.cos(a), CY + (RY - inset) * math.sin(a)


IN = 2.6                                                              # the drops run this far inside the outline, so they stay on the body
PUD = (7, 2)                                                          # the little puddle under the feet: 14 x 4 px


def bead(lay, x, y, r, track=0):
    """a drop of water on the body, readable at 1x: a white core, light body, darker tip, a dark blue outline. track = px of wet trail above it"""
    x, y = int(round(x)), int(round(y)); B = [(x, y)] + ([(x, y + 1)] if r >= 1.3 else []) + ([(x + 1, y), (x + 1, y + 1)] if r >= 1.8 else []); S = set(B)
    for j in range(1, track + 1): lay.px(x, y - j, AQ[4] if j == 1 else AQ[3])
    for bx, by in B:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (bx + dx, by + dy) not in S and not (dx == 0 and dy == -1 and track): lay.px(bx + dx, by + dy, AQ[1])
    for bx, by in B: lay.px(bx, by, AQ[5])
    lay.px(x, y + (1 if r >= 1.3 else 0), AQ[4]) if r >= 1.3 else None; lay.px(x, y, AQ[7])


def puddle(st, k=1.0):
    """the wet spot under the feet: only its near half shows under the enemy"""
    if k <= .05: return
    m = np.hypot((_gx - FX) / PUD[0], (_gy - FY - 1) / PUD[1]) < 1; g = st.ground; g.alpha = .55 * k; g.put(m, AQ[3]); g.alpha = .75 * k; g.put(m & ~shift(m, 0, 1), AQ[1]); g.put(m & ~shift(m, 0, -1) & (_gx < FX), AQ[5]); g.alpha = 1.


def ripple(st, x, u):
    """a ring runs out over the puddle where a drop lands"""
    if u >= 1: return
    rx = 1.5 + (PUD[0] + 1 - 1.5) * u ** .7; ry = max(.6, rx * PUD[1] / PUD[0]); a = np.arctan2((_gy - FY - 1) / ry, (_gx - x) / rx)
    m = (np.abs(np.hypot((_gx - x) / rx, (_gy - FY - 1) / ry) - 1) < .9 / max(rx, 1.5) + .12) & (np.sin(3 * a + 1) > -.6 + .9 * u)
    st.residue.put(m, AQ[6] if u < .5 else AQ[5])


def drips(st, T, stop=None):
    """drops run down the sides of the body, hang at its foot, drip into the little puddle and ring it"""
    for i, age, life, r in cyc(T, N, 8, (9.5, 11), 3, None, stop):
        s = (1, -1)[i % 2]; a0 = r.uniform(-1.05, -.45); a1 = r.uniform(.95, 1.15); ang = lambda a: math.pi / 2 - s * (math.pi / 2 - a)
        x1, y1 = rim(ang(a1), IN); x1 = FX + clamp((x1 - FX) / 6, -1, 1) * 6; size = (1.3, 2.0, 1.6, 2.0)[i % 4]
        slide, hang, fall = 4.6 + r.uniform(0, 1.0), 2.0, 1.0
        if age < slide:                                                # running down the side, a wet trail above it
            u = (age / slide) ** 1.3; x, y = rim(ang(lerp(a0, a1, u)), IN); x = lerp(x, x1, clamp((u - .7) / .3)); bead(st.front, x, y, size, 1 + (u > .3))
        elif age < slide + hang:                                       # it swells at the foot and hangs
            u = (age - slide) / hang; bead(st.front, x1, y1 + 1.5 * u, size + .4 * u)
        elif age < slide + hang + fall:                                # it drops
            X = int(round(x1)); Y = int(round(lerp(y1 + 2, FY, (age - slide - hang) / fall))); st.front.px(X, Y, AQ[6]); st.front.px(X, Y - 1, AQ[4])
        else:                                                          # it lands: the puddle rings, two droplets jump
            u = (age - slide - hang - fall) / (life - slide - hang - fall); ripple(st, x1, u)
            if u < .45: gx = int(round(x1)); st.front.px(gx - 1 - 2 * u, FY - 1 - 3 * u, AQ[6]); st.front.px(gx + 1 + 2 * u, FY - 2 - 2 * u, AQ[6])


def sheen(st, T, k=1.0):
    """a wet highlight streak on the lit upper left of the body, always there; a bright glint runs along it once a loop"""
    if k <= .05: return
    A = np.linspace(-2.55, -1.85, 6); P = [rim(a, 2.2) for a in A]
    st.front.alpha = k; st.front.line(P, AQ[6], 1); st.front.line(P[1:4], AQ[7], 1)
    q = (T / N) % 1
    if q < .4: x, y = rim(lerp(-2.6, -1.8, q / .4), 2.2); st.front.px(x, y, (255, 255, 255)); st.front.px(x + 1, y + 1, AQ[6])
    st.front.alpha = 1.


def draw(anim, d, phase, f):
    st = Stage(); marks(st)
    if phase == 'loop': T = f % N; puddle(st); drips(st, T); sheen(st, T)
    if phase == 'end': T = N + f; k = 1 - (f + 1) / PH['end'][0]; puddle(st, k); drips(st, T, N); sheen(st, T % N, max(0, k * 1.3 - .3))
    return st


def meta(anim, d, phase):
    m = attach({'events': [], 'next': {'loop': None, 'end': None}[phase]})
    if phase == 'loop': m['note'] = 'play while the enemy is wet (ElementStatus.wet > 0); everything lies in front, over the enemy. Then play end once'
    if phase == 'end': m['events'] = [(7, 'gone')]
    return m


def timeline(anim, d):
    L = 70 * N * 2; E = L + 70 * 8
    return {'len': E + 200, 'hero': None, 'sprites': slime(0, E + 200), 'moments': [0, 140, 280, 420, 560, 700, 840, L + 140, L + 420], 'clips': [{'part': 'loop', 'at': 0, 'until': L}, {'part': 'end', 'at': L}]}
