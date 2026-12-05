"""Dump the DS background layers at a savestate: which tile sheet region and tiles each
layer uses, plus a PNG of each layer on its own. This is what found the shop-stripe bug
(the shop draws window layouts with sheet-0 tile numbers while field sheet 2 sits over
tiles 0-191).

  python tools/emu/vram.py ROM STATE OUTDIR
"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import Emu
from PIL import Image


def main(rom, state, outdir):
    os.makedirs(outdir, exist_ok=True)
    em = Emu(rom, state); em.frames(2); e = em.e
    r16 = e.memory.unsigned.read_short; r32 = e.memory.unsigned.read_long
    rd = lambda a, b: bytes(e.memory.read(a, b, 1, False))
    pal_main = rd(0x05000000, 0x05000200); pal_sub = rd(0x05000400, 0x05000600)
    report = []
    for eng, io, vbase, pal in (('main', 0x04000000, 0x06000000, pal_main), ('sub', 0x04001000, 0x06200000, pal_sub)):
        dispcnt = r32(io)
        cb_ext = (dispcnt >> 24) & 7 if eng == 'main' else 0
        sb_ext = (dispcnt >> 27) & 7 if eng == 'main' else 0
        vram = rd(vbase, vbase + 0x80000)
        cols = [struct.unpack_from('<H', pal, 2 * i)[0] for i in range(256)]
        rgb = [((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8) for c in cols]
        report.append(f'{eng} DISPCNT {dispcnt:08x}')
        for bg in range(4):
            c = r16(io + 8 + 2 * bg); on = (dispcnt >> (8 + bg)) & 1
            cb = ((c >> 2) & 15) * 0x4000 + cb_ext * 0x10000; sb = ((c >> 8) & 31) * 0x800 + sb_ext * 0x10000
            ent = [struct.unpack_from('<H', vram, sb + 2 * i)[0] for i in range(32 * 24)]
            tiles = sorted({x & 0x3ff for x in ent})
            report.append(f'  BG{bg} on={on} prio={c & 3} char_base=+{cb:#06x} map_base=+{sb:#06x} '
                          f'256col={bool(c & 0x80)} tiles used={len(tiles)} range={tiles[0]}..{tiles[-1]}')
            if c & 0x80: continue
            im = Image.new('RGB', (256, 192), (255, 0, 255)); P = im.load()
            for k, x in enumerate(ent):
                t = x & 0x3ff; hf = x >> 10 & 1; vf = x >> 11 & 1; pb = x >> 12
                o = cb + t * 32
                for i in range(64):
                    b = vram[o + i // 2] if o + i // 2 < len(vram) else 0
                    v = (b >> 4) if i & 1 else (b & 15)
                    if not v: continue
                    lx, ly = i % 8, i // 8
                    if hf: lx = 7 - lx
                    if vf: ly = 7 - ly
                    P[(k % 32) * 8 + lx, (k // 32) * 8 + ly] = rgb[pb * 16 + v]
            im.save(os.path.join(outdir, f'{eng}_bg{bg}.png'))
    open(os.path.join(outdir, 'layers.txt'), 'w').write('\n'.join(report) + '\n')
    print('\n'.join(report))


if __name__ == '__main__':
    if len(sys.argv) < 4: print(__doc__); sys.exit()
    main(*sys.argv[1:4])
