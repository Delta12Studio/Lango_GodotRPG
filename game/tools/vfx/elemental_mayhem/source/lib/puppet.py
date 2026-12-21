"""CHARACTERS AND ENEMIES: new animations from the sprites that already exist.

A sprite is cut into parts (polygons on its own pixels). Each part turns round a joint and carries its children along. What a moved part
uncovers is painted from the pixels next to it. Every pixel keeps a colour the sprite already had, alpha stays 0 or 255, nothing is
smoothed. Parts can also come from another frame of the same character (graft), and small things are drawn by hand (dots).

    rig = Rig(sprite('enemies/wolf/rotations/east.png', (80, 80), (8, 8)), {
        'head': Part([(x, y), ...], joint=(48, 36)),
        'jaw':  Part([...], joint=(56, 40), parent='head')})
    frame = rig.pose(head=-40, jaw=(25, 0, 1))              angle in degrees (minus = counter-clockwise), or (angle, dx, dy)"""
import math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5, 'assets', 'characters'))
DARK = (2, 2, 16, 255)


def sprite(path, size=None, at=(0, 0)):
    """a frame of the game (path below game/assets/characters), optionally placed on a larger canvas"""
    a = np.array(Image.open(os.path.join(GAME, path)).convert('RGBA'))
    a[a[..., 3] == 0] = 0
    if size is None: return a
    b = np.zeros((size[1], size[0], 4), np.uint8); b[at[1]:at[1] + a.shape[0], at[0]:at[0] + a.shape[1]] = a
    return b


def shift(a, dx, dy):
    b = np.zeros_like(a); h, w = a.shape[:2]
    b[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return b


def paste(a, b):
    a = a.copy(); m = b[..., 3] > 0; a[m] = b[m]; return a


def poly(shape, pts):
    im = Image.new('1', (shape[1], shape[0])); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1, outline=1); return np.array(im)


def dots(a, points, colour):
    for x, y in points:
        if 0 <= round(y) < a.shape[0] and 0 <= round(x) < a.shape[1]: a[round(y), round(x)] = (*colour[:3], 255)
    return a


def double(a):
    """twice as large, with diagonal edges kept clean (Scale2x)"""
    v = a.view(np.uint32)[..., 0] if a.flags.c_contiguous else np.ascontiguousarray(a).view(np.uint32)[..., 0]
    p = np.pad(v, 1, mode='edge'); u, d, l, r = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]; o = np.repeat(np.repeat(v, 2, 0), 2, 1)
    ok = (l != r) & (u != d)
    for y, x, s, t in ((0, 0, l, u), (0, 1, u, r), (1, 0, l, d), (1, 1, d, r)): k = ok & (s == t); q = o[y::2, x::2]; q[k] = s[k]
    return np.ascontiguousarray(o)[..., None].view(np.uint8).reshape(*o.shape, 4)


def turn(a, angle, joint):
    """a turned round the joint: enlarged first, then the pixel under each centre is taken, so no new colours appear"""
    if angle % 360 == 0: return a.copy()
    if angle % 90: big = double(double(double(a))); k = 8
    else: big, k = a, 1
    h, w = a.shape[:2]; y, x = np.mgrid[:h, :w].astype(float); t = math.radians(-angle); c, s = math.cos(t), math.sin(t); X, Y = x - joint[0], y - joint[1]
    sx = np.floor((c * X - s * Y + joint[0] + .5) * k).astype(int); sy = np.floor((s * X + c * Y + joint[1] + .5) * k).astype(int)
    ok = (sx >= 0) & (sy >= 0) & (sx < w * k) & (sy < h * k); o = np.zeros_like(a); o[ok] = big[sy[ok], sx[ok]]; return o


def rim(a, dark=DARK):
    """dark outline where a moved part left a bare light edge"""
    on = a[..., 3] > 0; light = on & (a[..., :3].max(-1) > 70); near = nd.binary_dilation(light) & ~on; b = a.copy(); b[near] = dark; return b


def tidy(a, least=4):
    """no loose crumbs, no pinholes, no gaps of a few pixels inside the figure"""
    a = a.copy(); lab, n = nd.label(a[..., 3] > 0, np.ones((3, 3)))
    for i in range(1, n + 1):
        if (lab == i).sum() < least: a[lab == i] = 0
    gap, n = nd.label(a[..., 3] == 0); size = np.bincount(gap.ravel()); hole = (gap > 0) & (size[gap] <= 9)
    ix = nd.distance_transform_edt(a[..., 3] == 0, return_distances=False, return_indices=True); a[hole] = a[ix[0][hole], ix[1][hole]]; return a


class Part:
    def __init__(s, shape, joint, parent=None, z=1, under=(), art=None):
        """art: a picture drawn by hand or taken from another frame, used instead of the pixels under shape. z < 0: drawn behind the body. under: polygon of body that has to be painted where this part was (empty: leave it open)"""
        s.shape, s.joint, s.parent, s.z, s.under, s.art = shape, joint, parent, z, under, art


class Rig:
    def __init__(s, image, parts):
        s.image, s.parts, s.cut = image, parts, {}; body = image.copy(); taken = np.zeros(image.shape[:2], bool)
        for n in sorted(parts, key=lambda n: -s.depth(n)):                # children first: their pixels belong to them alone
            if parts[n].art is not None: s.cut[n] = parts[n].art; continue
            m = poly(image.shape, parts[n].shape) & (image[..., 3] > 0) & ~taken; taken |= m; s.cut[n] = np.where(m[..., None], image, 0).astype(np.uint8); body[m] = 0
        for p in parts.values():
            if len(p.under): s._fill(body, poly(image.shape, p.under), s.cut)
        s.body = body

    def depth(s, n): p = s.parts[n].parent; return 0 if p is None else 1 + s.depth(p)

    def _fill(s, body, m, cut):
        m = m & (body[..., 3] == 0); src = (body[..., 3] > 0) & (body[..., :3].max(-1) > 70); ix = nd.distance_transform_edt(~src, return_distances=False, return_indices=True); body[m] = body[ix[0][m], ix[1][m]]

    def pose(s, body=(0, 0), extra=None, **move):
        """-> one frame. body = whole figure moved by (dx, dy); extra(name, layer) may repaint a part before it is placed"""
        L = [(0, s.body)]
        for n, p in s.parts.items():
            a = s.cut[n]; a = extra(n, a.copy()) if extra else a; q = n
            while q is not None:                                           # its own turn first, then every parent's
                v = move.get(q, 0); ang, dx, dy = (*v, 0, 0)[:3] if isinstance(v, tuple) else (v, 0, 0); a = shift(turn(a, ang, s.parts[q].joint), dx, dy); q = s.parts[q].parent
            L.append((p.z, a))
        o = np.zeros_like(s.image)
        for _, a in sorted(L, key=lambda q: q[0]): o = paste(o, a)
        return shift(tidy(rim(o)), *body)
