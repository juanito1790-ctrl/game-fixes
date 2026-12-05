"""Visual index of every area: renders each minimap (with its English label) and its id.
  python tools/maps.py [ROM] -> tools/maps.png and tools/maps.txt
Use the id with tools/emu/warp.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import romfs, text as T, nitro
from PIL import Image, ImageDraw

def minimaps(rom):
    R = romfs.load(rom)
    for bid, d in T.dpk_parse(bytes(romfs.get(R, 'data/shellscreen/minimap/minimap.dpk'))):
        ar = nitro.Archive(d)
        yield bid, nitro.Surface(ar, ar.idx(b'RGCN')[0], ar.idx(b'RLCN')[0], ar.idx(b'RCSN')[0]).render()

if __name__ == '__main__':
    rom = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'rom', 'target.nds')
    items = list(minimaps(rom)); cols = 6; tw, th = 256, 192 + 14
    sheet = Image.new('RGB', (cols * tw, ((len(items) + cols - 1) // cols) * th), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    with open(os.path.join(HERE, 'maps.txt'), 'w') as fh:
        for i, (bid, im) in enumerate(items):
            x, y = (i % cols) * tw, (i // cols) * th
            sheet.paste(im, (x, y + 14)); d.text((x + 4, y + 1), str(bid), fill=(255, 255, 0))
            fh.write(f'{bid}\n')
    sheet.save(os.path.join(HERE, 'maps.png')); print(len(items), 'maps')
