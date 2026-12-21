"""Kiana: a victory salute. The sword arm swings out and up, the blade points at the sky, a glint runs up it, then the arm comes down.
The raised arm is her own from item_get, the swing turns the arm of her idle stance, the blade in the air is drawn by hand in her sword's colours."""
from puppet import *

WHO, ACTION, LOOP, DIRS, FEET = 'kiana', 'salute', False, ('south',), (57, 1)
MS = (90, 70, 60, 60, 60, 90, 70, 70, 70, 260, 70, 70, 90)
ARM = [(40, 29), (44, 29), (47, 38), (47, 50), (42, 50), (39, 41), (40, 36)]      # upper arm, glove and sword of the idle stance
STEEL, LIGHT, SHADE, GOLD, WHITE = (182, 212, 242), (226, 246, 250), (130, 134, 180), (238, 160, 48), (255, 255, 255)


def nearest(c, own): return min(own, key=lambda q: sum((a - b) ** 2 for a, b in zip(c, q)))


def raised(own):
    """arm up with the fist round the hilt, on her 68 px canvas"""
    a = shift(np.pad(sprite('kiana/animations/item_get/south/frame_001.png'), ((0, 0), (0, 20), (0, 0))), 10, -18)[:68, :68]; b = np.where(poly(a.shape, [(40, 24), (43, 20), (44, 10), (50, 10), (50, 17), (46, 26), (43, 30), (40, 30)])[..., None], a, 0).astype(np.uint8); return b


def blade(own, glint=None):
    """the sword above her fist: 10 px, a dark rim, light on its left edge"""
    a = np.zeros((68, 68, 4), np.uint8); c = {n: nearest(v, own) for n, v in dict(s=STEEL, l=LIGHT, d=SHADE, g=GOLD, w=WHITE).items()}; x = 47; top, hilt = 2, 12
    for y in range(top, hilt): dots(a, [(x - 1, y)], c['l']); dots(a, [(x, y)], c['s' if y % 5 else 'd'])
    a[top, x] = 0; dots(a, [(x - 2, hilt), (x - 1, hilt), (x, hilt), (x + 1, hilt)], c['g'])
    if glint is not None:
        y = hilt - 1 - glint; dots(a, [(x - 1, y), (x, y), (x - 1, y - 1), (x, y - 1)], c['w'])
        if glint >= 6: dots(a, [(x - 3, y), (x + 2, y)], c['w'])
    return a


def frames(d):
    idle = [sprite(f'kiana/animations/idle/{d}/frame_{i:03d}.png') for i in range(4)]; own = {tuple(int(v) for v in q[:3]) for im in idle for q in im[im[..., 3] > 0]}
    def swing(i, ang, dy=0): return Rig(idle[i], {'arm': Part(ARM, (41, 31), under=[(39, 30), (40, 30), (40, 42), (39, 42)])}).pose(arm=ang, body=(0, dy))
    def up(i, glint=None, lift=0):
        g = Rig(idle[i], {'arm': Part(ARM, (41, 31), under=[(39, 30), (40, 30), (40, 42), (39, 42)])}); b = g.body
        return tidy(rim(shift(paste(paste(b, blade(own, glint)), raised(own)), 0, lift)))
    return [idle[0], swing(0, 12, 1), swing(1, -35), swing(1, -75), swing(1, -115), up(1), up(2, 1), up(2, 4), up(2, 7), up(3), swing(3, -100), swing(0, -45), idle[0]]
