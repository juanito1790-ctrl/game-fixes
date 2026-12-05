"""One-time setup: recreate the working folders from your own ROM and the two patches.

  python setup.py "PATH/TO/4370 - Summon Night X - Tears Crown (JP).nds"

Needs: Python 3.10+, pip install ndspy py-desmume pillow numpy, and the xdelta3 command
(Windows: xdelta3.exe on PATH, e.g. from https://github.com/jmacd/xdelta/releases).

Creates
  rom/jp.nds        clean Japanese ROM (MD5 cc22b8284496b0233044d075a68bbae6)
  rom/en951.nds     original English patch 0.951 applied
  rom/target.nds    current release (rom/current-fixed.xdelta applied) = the build base
  work/files/...    every file the fixes changed relative to 0.951 (what tools edit)
  work/ovl/...      overlays 0, 3, 4 (short Japanese UI strings replaced)
"""
import os, sys, shutil, hashlib, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ROOT, 'tools'))

JP_MD5 = 'cc22b8284496b0233044d075a68bbae6'

def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()

def main(jp):
    os.makedirs(os.path.join(ROOT, 'rom'), exist_ok=True)
    if md5(jp) != JP_MD5: sys.exit(f'{jp} is not the clean JP ROM (md5 {md5(jp)})')
    r = lambda n: os.path.join(ROOT, 'rom', n)
    shutil.copy(jp, r('jp.nds'))
    for patch, out in (('summonx-e-0.951.xdelta', 'en951.nds'), ('current-fixed.xdelta', 'target.nds')):
        subprocess.run(['xdelta3', '-d', '-f', '-s', r('jp.nds'), r(patch), r(out)], check=True)
        print(out, md5(r(out)))
    import romfs
    files, ovls = romfs.diff(r('en951.nds'), r('target.nds'))
    T = romfs.load(r('target.nds'))
    for n in files:
        p = os.path.join(ROOT, 'work', 'files', n); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(romfs.get(T, n))
    os.makedirs(os.path.join(ROOT, 'work', 'ovl'), exist_ok=True)
    for k in ovls:
        open(os.path.join(ROOT, 'work', 'ovl', 'overlay_%04d.bin' % k), 'wb').write(romfs.ovl_decompressed(T, k))
    print(f'work/: {len(files)} files, overlays {ovls}. Check: python tools/build.py (should report 0 files changed)')

if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__)
    else: main(sys.argv[1])
