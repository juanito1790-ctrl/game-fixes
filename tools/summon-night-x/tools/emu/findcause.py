"""Find which changed file causes a problem: build test ROMs with groups of the changed
files put back to another version (default 0.951), run the same scenario on each, and
put the screenshots side by side.

  python tools/emu/findcause.py STATE "commands" [--ref rom/en951.nds] [--files a,b,...] [--out e/bisect.png]

Without --files every file in work/files is tried on its own (the field-menu family
SCR_FLD00001/10/20/30 always together: screens load their graphics from the companion
files), plus "all reverted" and "none reverted". With --files, separate groups with commas
and join files that must change together with '+'. The scenario must end on the screen that shows the problem
(e.g. states/shopdoor.ds "T:143,58 w:240 A:4 w:12 ...").
"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import romfs
from PIL import Image, ImageDraw


def changed_files():
    base = os.path.join(ROOT, 'work', 'files'); out = []
    for r, _, fs in os.walk(base):
        for f in fs: out.append(os.path.relpath(os.path.join(r, f), base).replace(os.sep, '/'))
    return sorted(out)


def variant(revert, ref):
    R = romfs.load(ref)
    files = {n: bytes(romfs.get(R, n)) for n in revert}
    fd, path = tempfile.mkstemp(suffix='.nds', dir=os.path.join(ROOT, 'e')); os.close(fd)
    romfs.build(os.path.join(ROOT, 'out', 'summonx_en_fixed.nds')
                if os.path.exists(os.path.join(ROOT, 'out', 'summonx_en_fixed.nds'))
                else os.path.join(ROOT, 'rom', 'target.nds'), path, files=files, quiet=True)
    return path


def run(rom, state, cmds):
    # one emulator per process (a second DeSmuME instance in the same process crashes)
    import subprocess
    shot = rom + '.png'
    subprocess.run([sys.executable, os.path.join(HERE, 'drive.py'), rom, state, '-', cmds + ' shot:' + shot],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
    im = Image.open(shot).copy(); os.remove(shot); return im


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2: print(__doc__); sys.exit()
    state, cmds = a[0], a[1]
    ref = a[a.index('--ref') + 1] if '--ref' in a else os.path.join(ROOT, 'rom', 'en951.nds')
    out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'e', 'bisect.png')
    if '--files' in a:
        grouped = [g.split('+') for g in a[a.index('--files') + 1].split(',')]
    else:
        fs = changed_files(); fam = [f for f in fs if 'SCR_FLD000' in f]
        grouped = ([fam] if fam else []) + [[f] for f in fs if f not in fam]
    every = [f for g in grouped for f in g]
    groups = ([('none reverted', [])] + [(' + '.join(f.split('/')[-1] for f in g), g) for g in grouped]
              + [('all reverted', every)])
    shots = []
    for label, g in groups:
        p = variant(g, ref)
        try: shots.append((label, run(p, state, cmds)))
        finally: os.remove(p)
        print('done:', label)
    sheet = Image.new('RGB', (260 * len(shots), 400), (0, 0, 0)); d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(shots):
        sheet.paste(im, (260 * i, 16)); d.text((260 * i + 2, 2), label[:40], fill=(255, 255, 0))
    sheet.save(out); print('->', out)
