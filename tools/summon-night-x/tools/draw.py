"""Text and erase helpers that produce pixel dicts for gfxedit.Editor.write().

Fonts: 'game' = the game's own 11px text font (used for the minimap labels);
       'silk' / 'silkb' = Silkscreen regular/bold (title buttons used silkb 16);
       or a path to any TTF.
Typical use:
    ed = Editor(ar, gi, pi)
    sf = ed.surface(si)
    px = erase(sf, (x, y, w, h), {4, 12, 13, 14}, 9)          # wipe old text to fill colour
    ed.write(si, px)
    px = text(sf, (x, y, w, h), 'WEAPONS', fill=9, outline=4, font='silk', size=8)
    ed.write(si, px)
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

FONTS = {'silk': os.path.join(HERE, 'fonts', 'Silkscreen-Regular.ttf'),
         'silkb': os.path.join(HERE, 'fonts', 'Silkscreen-Bold.ttf')}


def mask(s, font='game', size=8):
    """-> bool array (h, w) of the rendered text, tightly cropped."""
    if font == 'game':
        import font as F, text as T
        f = F.font(); W = F.line_widths(s)[0] + f.cw
        m = np.zeros((f.ch, W), bool); x = 0
        for k, c in F.codes(T.encode(s)):
            if k != 'chr': continue
            g = f.glyph(c); lft = f.widths.get(f.cmap.get(c, 0), f.default_w)[0]
            for gy, row in enumerate(g):
                for gx, v in enumerate(row):
                    if v and 0 <= x + lft + gx < W: m[gy, x + lft + gx] = True
            x += f.adv(c)
    else:
        path = FONTS.get(font, font)
        ft = ImageFont.truetype(path, size)
        box = ft.getbbox(s)
        im = Image.new('L', (box[2] + 4, box[3] + 4), 0)
        ImageDraw.Draw(im).text((0, 0), s, font=ft, fill=255)
        m = np.array(im) > 127
    ys, xs = np.nonzero(m)
    if not len(xs): return np.zeros((1, 1), bool)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def dilate(m, r=1, diag=True):
    out = np.pad(m, r)
    res = out.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if not diag and dx and dy: continue
            res |= np.roll(np.roll(out, dy, 0), dx, 1)
    return res


def text(sf, rect, s, fill, outline=None, ow=1, font='game', size=8, align='center',
         valign='center', dx=0, dy=0, diag=True):
    """Pixels for text centred (or left/right aligned) in rect=(x,y,w,h) of surface sf.
    fill: colour index (or list: per-row gradient, top to bottom). outline: index or None."""
    m = mask(s, font, size)
    full = dilate(m, ow, diag) if outline is not None else np.pad(m, ow if outline is not None else 0)
    pad = ow if outline is not None else 0
    core = np.pad(m, pad)
    H, W = full.shape; x0, y0, w, h = rect
    ox = x0 + (w - W) // 2 if align == 'center' else x0 if align == 'left' else x0 + w - W
    oy = y0 + (h - H) // 2 if valign == 'center' else y0 if valign == 'top' else y0 + h - H
    ox += dx; oy += dy
    out = {}; clipped = 0
    rows = [r for r in range(H) if core[r].any()]
    for yy in range(H):
        for xx in range(W):
            if not full[yy, xx]: continue
            X, Y = ox + xx, oy + yy
            if not (0 <= X < sf.w and 0 <= Y < sf.h): clipped += 1; continue
            if core[yy, xx]:
                if isinstance(fill, (list, tuple)):
                    i = rows.index(yy) if yy in rows else 0
                    out[(X, Y)] = fill[min(len(fill) - 1, i * len(fill) // max(1, len(rows)))]
                else: out[(X, Y)] = fill
            else: out[(X, Y)] = outline
    if clipped: print(f'  warning: {clipped} pixels of "{s}" fell outside the screen')
    return out


def erase(sf, rect, colours, to):
    """Pixels that turn every pixel of the given colour indices in rect into colour `to`."""
    x0, y0, w, h = rect; out = {}
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            if 0 <= x < sf.w and 0 <= y < sf.h and sf.idx(x, y) in colours: out[(x, y)] = to
    return out
