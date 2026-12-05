"""Build the patched ROM and the release patch.

  python tools/build.py            -> out/summonx_en_fixed.nds  (base rom/target.nds + work/)
  python tools/build.py --patch    -> also out/summonx-e-0.951-fixed.xdelta against rom/jp.nds
  python tools/build.py --release  -> --patch, then make the new ROM the base (rom/target.nds)
                                      so the next round of fixes builds on it

Every file in work/files (and overlay in work/ovl) is written into the base ROM
layout-preservingly; with no changes the output is bit-identical to the base.
"""
import os, sys, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import romfs

def main(a):
    out = os.path.join(ROOT, 'out'); os.makedirs(out, exist_ok=True)
    nds = os.path.join(out, 'summonx_en_fixed.nds')
    romfs.build(os.path.join(ROOT, 'rom', 'target.nds'), nds,
                os.path.join(ROOT, 'work', 'files'), os.path.join(ROOT, 'work', 'ovl'))
    if '--patch' in a or '--release' in a:
        romfs.patch(os.path.join(ROOT, 'rom', 'jp.nds'), nds, os.path.join(out, 'summonx-e-0.951-fixed.xdelta'))
    if '--release' in a:
        shutil.copy(nds, os.path.join(ROOT, 'rom', 'target.nds'))
        print('rom/target.nds is now the new release base')

if __name__ == '__main__':
    main(sys.argv[1:])
