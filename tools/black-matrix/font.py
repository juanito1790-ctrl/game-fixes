"""Build the 16x12 1bpp DTE font: each tile holds two 6x12 glyphs (<=5 px wide).

The game draws these tiles with a 13 px pitch (it was a 12x12 kanji font + 1 px gap), so only
columns 0-12 of each 16-px tile are visible before the next tile starts. Glyphs go at x=1 and x=7:
1 px gap inside a tile, 2 px between tiles, nothing past column 11."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.load(os.path.join(HERE, 'pf_6x12.pil'))
XPOS = (1, 7)
def char_img(ch):
    im = Image.new('1', (6, 12), 0)
    if ch != ' ':
        ImageDraw.Draw(im).text((0, 0), ch, font=FONT, fill=1)
    return im
def tile_bytes(pair):
    im = Image.new('1', (16, 12), 0)
    im.paste(char_img(pair[0]), (XPOS[0], 0)); im.paste(char_img(pair[1]), (XPOS[1], 0))
    px = im.load(); out = bytearray()
    for y in range(12):
        v = 0
        for x in range(16):
            if px[x, y]: v |= 0x8000 >> x
        out += v.to_bytes(2, 'big')
    return bytes(out)
def patch_font(fontblob, table):
    f = bytearray(fontblob)
    for pair, code in table.p.items():
        f[code*24:code*24+24] = tile_bytes(pair)
    return bytes(f)
