"""ARCS THAT REACH ANY TARGET WITHOUT TURNING A PICTURE.
A bolt from A to B is laid out of short pieces. Every spell draws its piece in 16 headings (0 = right, 4 = down, 8 = left, 12 = up, clockwise), each heading at its true angle, in two different shapes (a and b, used in turn so nothing repeats), as parts of the direction 'any' named bolt_00a, bolt_00b ... bolt_15b.
A piece starts at its anchor 'bolt_start' = (FX, FY) and ends exactly at END[h] from there, in every frame, with the same thickness and colours at both ends, so any piece fits behind any other one.

ANIMS: 'phases': {..., **{p: (frames, ms, False, 'any') for p in PARTS}};   draw: q = heading(phase) -> None or (0..15, 0..1);   meta: {'origin': 'bolt_start', 'end_px': list(END[h])};   timeline: clips += clips_for(A, B, at=ms)"""
import math
STEP = 24                                                             # length of one piece in px
END = [(round(STEP * math.cos(h * math.pi / 8)), round(STEP * math.sin(h * math.pi / 8))) for h in range(16)]
def part(h, v=0): return f'bolt_{h:02d}' + 'ab'[v]
PARTS = [part(h, v) for h in range(16) for v in (0, 1)]
def heading(phase): return (int(phase[5:7]), 'ab'.index(phase[7])) if phase in PARTS else None


SWING = (5, -6, 2, -5, 6, -3)                                          # px beside the straight line, joint by joint
BEND = (0, 0, 1, 4, 9, 99, 99, 99, 99)                                 # what a corner between two pieces costs, in px, by its size in headings


BODY = (0, -22)                                                        # the middle of Kiana, from her feet


def away(a, b):
    """to which side a bolt from her hand a to the target b has to swing so that it never crosses her body: 1 or -1"""
    return 1 if -(b[1] - a[1]) * (a[0] - BODY[0]) + (b[0] - a[0]) * (a[1] - BODY[1]) > 0 else -1


def around(ax, ay, bx, by):
    """the corner beside her feet that a bolt from her hand a has to go round, so that it does not run across her, or None. Only needed when she looks down at us (her hand is in front of her body) and the enemy stands below her on the other side"""
    if abs(ax) > 13 or by <= 6 or ay >= 6: return None
    x = ax + (bx - ax) * (6 - ay) / (by - ay); k = 1 if ax > 0 else -1      # x = where the straight line passes the height of her feet
    return (ax + 10 * k, 18) if x * k < abs(ax) - 1 else None


def walk(ax, ay, bx, by, side=0):
    """-> [(heading, x, y)]. The joints swing a little left and right of the straight line and the same picture is hardly ever taken twice, so a bolt neither runs like a ruler nor shows its links; the last two pieces are the pair that ends nearest to the target (or one piece, if that is just as good). side: 1 or -1 = the first piece swings and bends to that side (use away() for the bolt that leaves her hand; that bolt also goes round her feet when it has to, see around()), 0 = by chance; shape a bends to side 1, shape b to side -1. This is the rule the game uses too"""
    x, y, out = round(ax), round(ay), []; dx, dy = bx - x, by - y; l = math.hypot(dx, dy)
    if l < 12: return out
    c = around(ax, ay, bx, by) if side else None; R = [(ax, ay), c, (bx, by)] if c else [(ax, ay), (bx, by)]; D = [math.dist(p, q) for p, q in zip(R, R[1:])]
    n = max(1, round(sum(D) / 23)); s = side or (1 if (x + y + round(bx) + round(by)) % 2 else -1)
    def again(h, i): return 4 if any(q[0] == h and j % 2 == i % 2 for j, q in enumerate(out)) else 0       # heading h was already used in the same shape
    def miss(h, tx, ty, px=0, py=0): return math.hypot(x + px + END[h][0] - tx, y + py + END[h][1] - ty)
    def put(h): nonlocal x, y; out.append((h, x, y)); x += END[h][0]; y += END[h][1]
    for i in range(n - 2):
        t = sum(D) * (i + 1) / n; j = 1 if len(D) > 1 and t >= D[0] else 0; t -= D[0] * j; (px, py), (qx, qy) = R[j], R[j + 1]; ux, uy = (qx - px) / D[j], (qy - py) / D[j]; o = 0 if c and i == 1 else s * SWING[i % 6]
        gx, gy = px + ux * t - uy * o, py + uy * t + ux * o; put(min(range(16), key=lambda h: miss(h, gx, gy) + again(h, i)))
    i = len(out); one = min((miss(h, bx, by) + again(h, i), (h,)) for h in range(16)); two = min((miss(g, bx, by, *END[h]) + BEND[min((h - g) % 16, (g - h) % 16)] + again(h, i) + again(g, i + 1), (h, g)) for h in range(16) for g in range(16))
    for h in (one[1] if one[0] <= two[0] else two[1]): put(h)
    return out


def clips_for(a, b, at=0, delay=0, side=0, **kw):
    """a, b: points in px from Kiana's feet (the hand: d.hand minus (FX, FY)). delay = ms between two pieces (0 = the whole bolt at once). side: see walk(); side=away(a, b) for the bolt that leaves her hand, so its first piece is shape b when it swings to side -1"""
    return [dict({'part': part(h, (i + (side < 0)) % 2), 'at': at + i * delay, 'pos': (x, y), 'any': True}, **kw) for i, (h, x, y) in enumerate(walk(*a, *b, side))]
