"""Elemental Mayhem builder: draws the spells and writes the game files.

python build.py                    this help and the list of spells
python build.py FFF                one spell, all four modes
python build.py FFF sword          one spell, one mode (forward, area, sword or bow)
python build.py combustion         one reaction
python build.py all                everything (takes hours)
python build.py check              checks everything that has been drawn

Results: spells/ and reactions/ (game files), previews/ (GIFs and gallery.html), contact_sheets/"""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(ROOT, 'source'); TOOLS = os.path.join(ROOT, 'tools')
MODES = ('forward', 'area', 'sword', 'bow')
NAMES = json.load(open(os.path.join(TOOLS, 'spell_list.json'), encoding='utf8'))
REACTIONS = sorted(n for n in (os.path.basename(p)[:-3] for p in glob.glob(os.path.join(SRC, 'spells', '*.py'))) if n.islower())


def run(cwd, *args):
    code = subprocess.run([sys.executable, '-X', 'utf8', '-W', 'ignore', *args], cwd=cwd).returncode
    if code: sys.exit(f'\nStopped: "{" ".join(args)}" failed (code {code}).')


def draw(module, mode):
    print(f'\n=== {module} {mode}', flush=True)
    run(SRC, 'export.py', module, mode)
    run(SRC, 'scene.py', module, mode, 'gif' if mode == 'reaction' else 'compass')
    run(SRC, 'scene.py', module, mode, 'sheet')


def jobs(key, mode=None):
    if key in REACTIONS: return [(key, 'reaction')]
    if key not in NAMES: sys.exit(f'Unknown spell or reaction: {key}. Run "python build.py" for the list.')
    if mode and mode not in MODES: sys.exit(f'Unknown mode: {mode}. Use one of: {", ".join(MODES)}.')
    return [(key if m in ('forward', 'area') else f'{key}_{m}', m) for m in ((mode,) if mode else MODES)]


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help', 'help'):
        print(__doc__, '\n\nSpells:'); [print(f'  {k:<4} {v}') for k, v in NAMES.items()]; print('\nReactions:\n  ' + '\n  '.join(REACTIONS)); return
    if a[0] == 'check': run(ROOT, 'tools/validate.py'); return
    for d in ('spells', 'reactions', 'previews', 'contact_sheets', 'shared'): os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    todo = [j for k in (*NAMES, *REACTIONS) for j in jobs(k)] if a[0] == 'all' else jobs(*a[:2])
    for j in todo: draw(*j)
    print('\n=== list and gallery', flush=True)
    run(ROOT, 'tools/build_manifest.py'); run(ROOT, 'tools/build_gallery.py')
    print('\nDone. Open previews/gallery.html to look at it.')


if __name__ == '__main__': main()
