"""Quick look while drawing (writes nothing into the delivery):
python -X utf8 look.py FFF forward E sustain 0,4,8 out.png [scale] [bg]      several directions: E,N,S   several phases: start,sustain
Shows the assembled picture: ground, shadow, light, back, Kiana, front ... Kiana is only a size reference."""
import sys, os, glob, importlib
R = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(R, 'lib'), os.path.join(R, 'spells')]
import numpy as np
from functools import lru_cache
from PIL import Image, ImageDraw
from dirs import *
from slot import Slot, calm

BG = {'sand': (203, 166, 102), 'grass': (96, 134, 78), 'dark': (30, 28, 44), 'bright': (232, 226, 210), 'grey': (110, 110, 110), 'black': (0, 0, 0)}


@lru_cache(None)
def sprite(anim, body, f):
    p = sorted(glob.glob(os.path.join(R, 'kiana', anim, body, '*.png'))); return np.array(Image.open(p[f % len(p)]).convert('RGBA'))


def over(b, a):
    k = a[..., 3:].astype(np.float32) / 255; return b * (1 - k) + a[..., :3] * k


def compose(L, d=None, bg='grass', hero=True, anim='cast_hold', hf=0, feet=(FX, FY)):
    b = np.zeros((H, W, 3), np.float32) + np.float32(BG[bg] if isinstance(bg, str) else bg); g = ((_gx.astype(int) // 16 + _gy.astype(int) // 16) % 2 == 0); b[g] *= .965
    done = False
    for n in sorted(LAYERS, key=lambda q: LAYERS[q][2]):
        if LAYERS[n][2] >= 6 and not done:
            done = True
            if hero and d is not None: s = sprite(anim, d.body, hf); x, y = feet[0] - 34, feet[1] - 56; b[y:y + 68, x:x + 68] = over(b[y:y + 68, x:x + 68], s)
        if n in L: b = np.minimum(255, b + L[n][..., :3].astype(np.float32) * (L[n][..., 3:].astype(np.float32) / 255)) if LAYERS[n][0] == 'additive' else over(b, L[n])
    return b.round().astype(np.uint8)


if __name__ == '__main__':
    calm(); key, anim, ds, phs, frs, out = sys.argv[1:7]; sc = int(sys.argv[7]) if len(sys.argv) > 7 else 1; bg = sys.argv[8] if len(sys.argv) > 8 else 'grass'; M = importlib.import_module(key); cells = []
    for dn in (tuple(DIRS) if ds == 'all' else ds.split(',')):
        for ph in phs.split(','):
            n = M.ANIMS[anim]['phases'][ph][0]
            for f in (range(n) if frs == 'all' else [int(i) for i in frs.split(',')]):
                if f >= n: continue
                d = Dir(dn if dn != 'any' else 'E')
                with Slot(): L = M.draw(anim, d, ph, f).done()
                im = Image.fromarray(compose(L, d, bg, anim=M.ANIMS[anim].get('body', 'cast_hold'))); ImageDraw.Draw(im).text((4, 4), f'{dn} {ph} {f}', fill='white'); cells.append(im)
    c = int(sys.argv[9]) if len(sys.argv) > 9 else min(4, len(cells)); r = -(-len(cells) // c); S = Image.new('RGB', (c * W, r * H))
    for i, im in enumerate(cells): S.paste(im, (i % c * W, i // c * H))
    if sc != 1: S = S.resize((S.width * sc, S.height * sc), 0)
    S.save(out); print(out, S.size)
