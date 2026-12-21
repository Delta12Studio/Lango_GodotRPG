"""Wolf: a howl. It dips its head, throws it back, opens its jaws and holds the note while the tail lifts, then comes down again."""
from puppet import *

WHO, ACTION, LOOP, DIRS, FEET = 'enemies/wolf', 'howl', False, ('east',), (62, 1)
MS = (90, 110, 70, 70, 110, 110, 110, 110, 90, 90)
O = 8                                                                  # the 64 px still sits at (8, 8) on the 80 px canvas of the wolf's attack
at = lambda *P: [(x + O, y + O) for x, y in P]
MANE = at((27, 9), (45, 9), (54, 14), (55, 25), (45, 25), (42, 29), (36, 27), (28, 21))
HEAD = at((44, 20), (46, 17), (49, 20), (51, 22), (55, 24), (57, 24), (60, 30), (59, 37), (50, 37), (47, 34), (43, 33), (42, 27), (44, 25))
JAW = at((48, 31), (50, 32), (52, 34), (53, 37), (50, 37), (47, 34))
TAIL = at((3, 20), (19, 19), (18, 26), (17, 36), (3, 37))
BACK = at((29, 22), (44, 21), (49, 25), (48, 34), (42, 35), (34, 28))      # shoulder and throat that show when the neck goes up
#        neck, head, jaw, tail, body dy
KEYS = ((4, 4, 0, -4, 0), (8, 8, 0, -8, 1), (-16, -8, 6, 8, 0), (-38, -22, 14, 18, 0), (-46, -30, 20, 24, 0), (-44, -28, 17, 26, 0), (-47, -31, 21, 24, 0), (-44, -28, 17, 22, 0), (-26, -14, 6, 12, 0), (-8, -4, 0, 4, 0))


def frames(d):
    img = sprite(f'enemies/wolf/rotations/{d}.png', (80, 80), (O, O)); red = tuple(int(v) for v in img[33 + O, 53 + O]); throat = np.zeros_like(img)
    m = poly(img.shape, at((49, 32), (56, 33), (55, 36), (51, 38), (48, 35))); throat[m] = DARK; dots(throat, at((51, 35), (52, 35), (53, 35), (54, 35)), red)
    r = Rig(img, {
        'tail': Part(TAIL, (18 + O, 24 + O), z=-1), 'neck': Part(MANE, (39 + O, 29 + O), under=BACK),
        'throat': Part((), (50 + O, 32 + O), 'head', z=2, art=throat), 'jaw': Part(JAW, (49 + O, 32 + O), 'head', z=3), 'head': Part(HEAD, (46 + O, 29 + O), 'neck', z=4)})
    return [r.pose(neck=n, head=h, jaw=j, throat=(j / 2 if j else 0), tail=t, body=(0, b)) for n, h, j, t, b in KEYS]
