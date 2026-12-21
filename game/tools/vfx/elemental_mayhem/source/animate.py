"""Draws character and enemy animations:   python -X utf8 animate.py wolf_howl [install]
A script in characters/ offers  WHO (folder below game/assets/characters), ACTION, MS (one number, or one per frame), LOOP,
FEET = (row, tolerance) and  frames(direction) -> [picture, ...]  with  DIRS = (direction, ...).  See lib/puppet.py.
Output: ../characters/<who>/<action>/<direction>/frame_000.png, a contact sheet and a GIF. It stops when a frame breaks the style rules.
install copies the frames into the game's folder for that character, and never over existing frames unless you add --replace."""
import glob, importlib, os, shutil, sys
R = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(R, 'lib'), os.path.join(R, 'characters')]
import numpy as np
from PIL import Image
from puppet import GAME
OUT = os.path.dirname(R); GRASS = (96, 134, 78, 255)


def colours(a): return {tuple(c) for c in a[a[..., 3] > 0][:, :3].tolist()}


def own_colours(who):
    """every colour this character already has in the game"""
    C = set()
    for p in glob.glob(os.path.join(GAME, who, '**', '*.png'), recursive=True): C |= colours(np.array(Image.open(p).convert('RGBA')))
    return C


def check(M, F, own, name):
    bad = []; row, tol = M.FEET
    for i, a in enumerate(F):
        if a.shape != F[0].shape: bad.append(f'frame {i} has another size')
        if ((a[..., 3] > 0) & (a[..., 3] < 255)).any(): bad.append(f'frame {i} has soft pixels')
        new = colours(a) - own - set(getattr(M, 'NEW_COLOURS', ())) - {(2, 2, 16)}
        if new: bad.append(f'frame {i} has {len(new)} colours the character does not have')
        ys, xs = np.where(a[..., 3] > 0)
        if abs(int(ys.max()) - row) > tol: bad.append(f'frame {i}: feet on row {ys.max()}, not {row}')
        if xs.min() == 0 or ys.min() == 0 or xs.max() == a.shape[1] - 1: bad.append(f'frame {i} is cut at the edge')
    if bad: sys.exit(f'{name}: ' + '; '.join(bad))


def main():
    if len(sys.argv) < 2: sys.exit(__doc__ + '\n\nThere are: ' + ' '.join(sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(R, 'characters', '*.py')))))
    M = importlib.import_module(sys.argv[1]); own = own_colours(M.WHO); rows = []
    for d in M.DIRS:
        F = M.frames(d); check(M, F, own, f'{M.WHO} {M.ACTION} {d}'); p = os.path.join(OUT, 'characters', M.WHO, M.ACTION, d); shutil.rmtree(p, ignore_errors=True); os.makedirs(p); rows.append(F)
        for i, a in enumerate(F): Image.fromarray(a).save(f'{p}/frame_{i:03d}.png')
        if 'install' in sys.argv:
            q = os.path.join(GAME, M.WHO, 'animations', M.ACTION, d)
            if glob.glob(q + '/*.png') and '--replace' not in sys.argv: sys.exit(f'{q} already has frames: add --replace to overwrite them')
            shutil.rmtree(q, ignore_errors=True); shutil.copytree(p, q); print('installed', q)
    h, w = rows[0][0].shape[:2]; n = max(map(len, rows)); S = Image.new('RGBA', (n * w, len(rows) * h), GRASS); films = []
    for y, F in enumerate(rows):
        for x, a in enumerate(F): S.alpha_composite(Image.fromarray(a), (x * w, y * h))
    os.makedirs(os.path.join(OUT, 'contact_sheets'), exist_ok=True); os.makedirs(os.path.join(OUT, 'previews'), exist_ok=True); c = os.path.join(OUT, 'contact_sheets', sys.argv[1] + '.png'); S.convert('RGB').save(c)
    ms = list(M.MS) if isinstance(M.MS, (tuple, list)) else [M.MS] * n
    for x in range(n):
        f = Image.new('RGBA', (w * len(rows), h), GRASS)
        for y, F in enumerate(rows): f.alpha_composite(Image.fromarray(F[min(x, len(F) - 1)]), (y * w, 0))
        films.append(f.convert('RGB').resize((f.width * 5, h * 5), 0))
    pal = S.convert('RGB').quantize(255, dither=0); g = os.path.join(OUT, 'previews', sys.argv[1] + '.gif'); films = [f.quantize(palette=pal, dither=0) for f in films]; films[0].save(g, save_all=True, append_images=films[1:], duration=[*ms[:-1], ms[-1] + (0 if M.LOOP else 500)], loop=0); print(c); print(g)


if __name__ == '__main__': main()
