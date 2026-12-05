"""The game's text font (NFTR inside data/FontPack.dpk, block 1) - measuring and wrapping.

Measured box limits (DeSmuME, width rulers injected into a test ROM):
  dialogue box      176 px per line, 3 lines per page; the last line of a page is ~168 px
                    because the animated "next" arrow covers its end
  item/description  244 px, 2 lines
  quest panel       176 px, 6 lines (strings containing a star)

CLI:
  font.py width "text"            pixel width of each line of a plain-text string
  font.py render "text" out.png   render with the game font (for eyeballing)
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text as T

DIALOGUE = (176, 168, 3)       # line width, last-line width, lines per page
DESCRIPTION = (244, 244, 2)
QUEST = (176, 176, 6)         # parliament quest panel (lines with a star)


class NFTR:
    def __init__(self, d):
        self.d = d
        assert d[:4] == b'RTFN'
        off = struct.unpack_from('<H', d, 0xC)[0]
        self.blocks = {}
        p = off
        while p + 8 <= len(d):
            magic = d[p:p + 4]; size = struct.unpack_from('<I', d, p + 4)[0]
            if size == 0: break
            self.blocks.setdefault(magic, []).append(p)
            p += size
        finf = self.blocks[b'FNIF'][0]
        self.line_h = d[finf + 9]
        cglp_off, cwdh_off, cmap_off = struct.unpack_from('<III', d, finf + 0x10)
        g = cglp_off - 8
        self.cw, self.ch = d[g + 8], d[g + 9]
        self.tile_bytes = struct.unpack_from('<H', d, g + 10)[0]
        self.depth = d[g + 14]
        self.glyph_base = g + 16
        self.widths = {}
        p = cwdh_off - 8
        while p:
            first, last = struct.unpack_from('<HH', d, p + 8)
            nxt = struct.unpack_from('<I', d, p + 12)[0]
            for i in range(last - first + 1):
                self.widths[first + i] = tuple(d[p + 16 + 3 * i: p + 19 + 3 * i])   # left, glyph w, advance
            p = nxt - 8 if nxt else 0
        self.cmap = {}
        p = cmap_off - 8
        while p:
            lo, hi, typ = struct.unpack_from('<HHH', d, p + 8)
            nxt = struct.unpack_from('<I', d, p + 16)[0]
            q = p + 20
            if typ == 0:
                first = struct.unpack_from('<H', d, q)[0]
                for c in range(lo, hi + 1): self.cmap[c] = first + c - lo
            elif typ == 1:
                for i, c in enumerate(range(lo, hi + 1)):
                    gi = struct.unpack_from('<H', d, q + 2 * i)[0]
                    if gi != 0xFFFF: self.cmap[c] = gi
            elif typ == 2:
                n = struct.unpack_from('<H', d, q)[0]
                for i in range(n):
                    c, gi = struct.unpack_from('<HH', d, q + 2 + 4 * i); self.cmap[c] = gi
            p = nxt - 8 if nxt else 0
        self.default_w = self.widths.get(0, (0, self.cw, self.cw))

    def adv(self, code):
        gi = self.cmap.get(code)
        return (self.widths.get(gi, self.default_w) if gi is not None else self.default_w)[2]

    def glyph(self, code):
        gi = self.cmap.get(code, 0); bpp = self.depth
        raw = self.d[self.glyph_base + gi * self.tile_bytes: self.glyph_base + (gi + 1) * self.tile_bytes]
        bits = ''.join(f'{b:08b}' for b in raw)
        return [[int(bits[(y * self.cw + x) * bpp:(y * self.cw + x + 1) * bpp], 2)
                 for x in range(self.cw)] for y in range(self.ch)]


_F = None
def font(rom_path=None):
    global _F
    if _F is None:
        here = os.path.dirname(os.path.abspath(__file__))
        cache = os.path.join(here, 'font.nftr')
        if not os.path.exists(cache):
            import romfs
            rom_path = rom_path or os.path.join(here, '..', 'rom', 'target.nds')
            pack = bytes(romfs.get(romfs.load(rom_path), 'data/FontPack.dpk'))
            blocks = dict(T.dpk_parse(pack)); open(cache, 'wb').write(blocks[1])
        _F = NFTR(open(cache, 'rb').read())
    return _F


def codes(b):
    i = 0
    while i < len(b):
        if b[i] == 0xFF: yield ('ctl', b[i + 1]); i += 2
        elif b[i] < 0x80: yield ('chr', b[i]); i += 1
        else: yield ('chr', (b[i] << 8) | b[i + 1]); i += 2


def line_widths(s):
    """plain text -> pixel width of each line (split on newlines and page breaks)."""
    f = font(); out = [0]
    for kind, c in codes(T.encode(s)):
        if kind == 'ctl':
            if c in (0x20, 0x21): out.append(0)
        else: out[-1] += f.adv(c)
    return out


def width(word):
    f = font(); return sum(f.adv(c) for k, c in codes(T.encode(word)) if k == 'chr')


def check(s, limits=DIALOGUE):
    """-> list of problems: (page, line, width, limit) for overflowing lines and
    (page, 'lines', n, max) for pages with too many lines. The last line of every page
    (3rd line of a dialogue page) is held to the shorter limit: the "next" arrow sits there."""
    line_w, last_w, per_page = limits
    bad = []
    for pi, page in enumerate(s.split('{20}')):
        lines = page.split(' / ')
        for li, l in enumerate(lines):
            lim = last_w if li == per_page - 1 else line_w
            w = line_widths(l)[0]
            if w > lim: bad.append((pi, li, w, lim))
        if len(lines) > per_page: bad.append((pi, 'lines', len(lines), per_page))
    return bad


def _wrap_page(words, limits):
    line_w, last_w, per_page = limits
    sp = width(' ')
    lines = [[]]; cur = 0
    for w in words:
        ww = width(w); add = ww if not lines[-1] else cur + sp + ww
        if lines[-1] and add > line_w: lines.append([w]); cur = ww
        else: lines[-1].append(w); cur = add
    lines = [' '.join(l) for l in lines]
    # pages of per_page lines; each page's last line must fit last_w
    pages = []; i = 0
    while i < len(lines):
        chunk = lines[i:i + per_page]; i += per_page
        last = chunk[-1]
        if len(chunk) == per_page and width(last) > last_w and ' ' in last:
            head, tail = last.rsplit(' ', 1)
            chunk[-1] = head
            if i < len(lines): lines[i] = tail + ' ' + lines[i]
            else: lines.append(tail)
            # the carried word may overflow the next line; re-wrap the remainder
            rest = ' '.join(lines[i:]).split(' ')
            lines = lines[:i] + _plain_lines(rest, line_w)
        pages.append(' / '.join(chunk))
    return pages


def _plain_lines(words, line_w):
    sp = width(' '); lines = [[]]; cur = 0
    for w in words:
        ww = width(w); add = ww if not lines[-1] else cur + sp + ww
        if lines[-1] and add > line_w: lines.append([w]); cur = ww
        else: lines[-1].append(w); cur = add
    return [' '.join(l) for l in lines]


def wrap(s, limits=DIALOGUE, force=False):
    """Fit a plain-text string to the box. If it already fits (and not force), it is
    returned unchanged, keeping the translator's line breaks. Otherwise each page that
    overflows is re-wrapped (new pages are added with {20} if needed).
    Returns (text, remaining_problems)."""
    if not force and not check(s, limits): return s, []
    out = []
    for page in s.split('{20}'):
        if not force and not check(page, limits): out.append(page); continue
        words = [w for w in page.replace(' / ', ' ').split(' ') if w != '']
        if limits is DESCRIPTION or limits is QUEST:   # no page breaks in these boxes
            out.append(' / '.join(_plain_lines(words, limits[0])))
        else:
            out.extend(_wrap_page(words, limits))
    res = '{20}'.join(out)
    return res, check(res, limits)


def render(s, path, scale=3):
    from PIL import Image
    f = font(); W = max(line_widths(s)) + 4; lines = s.split(' / ')
    im = Image.new('RGB', (W, f.line_h * len(lines) + 4), (240, 232, 200)); px = im.load()
    pal = {0: None, 1: (60, 40, 20), 2: (120, 90, 60), 3: (30, 20, 10)}
    y = 2
    for l in lines:
        x = 2
        for k, c in codes(T.encode(l)):
            if k != 'chr': continue
            g = f.glyph(c); lft = f.widths.get(f.cmap.get(c, 0), f.default_w)[0]
            for gy, row in enumerate(g):
                for gx, v in enumerate(row):
                    col = pal.get(v, (0, 0, 0))
                    if col and 0 <= x + lft + gx < W: px[x + lft + gx, y + gy] = col
            x += f.adv(c)
        y += f.line_h
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == 'width': print(line_widths(a[1]))
    elif a[0] == 'render': render(a[1], a[2])
