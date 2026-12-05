"""Nitro graphics formats used by Summon Night X: NARC, NCGR, NCLR, NSCR, NCER.

  nitro.py ls ARCHIVE.narc                       list members (index, magic, size)
  nitro.py screens ARCHIVE.narc OUTDIR [SHEET]   render every screen layout to PNG
  nitro.py cells ARCHIVE.narc OUT.png            contact sheet of sprite cells

Archives here hold tile sheets (NCGR, magic RGCN), palettes (NCLR, RLCN), screen
layouts (NSCR, RCSN) and sprite cells (NCER, RECN). A screen does not say which sheet
it uses: the game pairs them in code. Archive.pairs records known pairings
(screen index -> sheet index); unpaired screens are assumed to use the first sheet.
"""
import struct, os, sys
from PIL import Image


# ------------------------------------------------------------------ generic sections
def sections(d):
    """{magic: (offset, size)} of the blocks inside a Nitro file."""
    hsize = struct.unpack_from('<H', d, 0xC)[0]; n = struct.unpack_from('<H', d, 0xE)[0]
    out = {}; p = hsize
    for _ in range(n):
        if p + 8 > len(d): break
        m = d[p:p + 4]; s = struct.unpack_from('<I', d, p + 4)[0]
        out[m] = (p, s); p += s
    return out


# ------------------------------------------------------------------ NARC
class Archive:
    def __init__(self, data):
        d = bytes(data); assert d[:4] == b'NARC'
        sec = sections(d)
        fp, _ = sec[b'BTAF']; n = struct.unpack_from('<I', d, fp + 8)[0]
        ents = [struct.unpack_from('<II', d, fp + 12 + 8 * i) for i in range(n)]
        np_, ns = sec[b'BTNF']; self.fnt = d[np_:np_ + ns]
        ip, _ = sec[b'GMIF']; base = ip + 8
        self.files = [bytearray(d[base + s:base + e]) for s, e in ents]
        self.kind = [bytes(f[:4]) for f in self.files]
        self.pairs = {}
        self.header = d[:16]

    @classmethod
    def load(cls, path): return cls(open(path, 'rb').read())

    def idx(self, magic): return [i for i, k in enumerate(self.kind) if k == magic]

    def build(self):
        n = len(self.files)
        fat = bytearray(b'BTAF' + struct.pack('<IHH', 12 + 8 * n, n, 0))
        img = bytearray(); pos = 0
        for f in self.files:
            fat += struct.pack('<II', pos, pos + len(f))
            img += f; pad = (-len(img)) % 4; img += b'\xff' * pad; pos = len(img)
        fimg = b'GMIF' + struct.pack('<I', 8 + len(img)) + img
        body = bytes(fat) + self.fnt + fimg
        head = bytearray(self.header)
        struct.pack_into('<I', head, 8, 16 + len(body))
        return bytes(head) + body

    def save(self, path): open(path, 'wb').write(self.build())


# ------------------------------------------------------------------ NCLR
def palette(d):
    """-> list of 16-colour banks (RGB tuples). 8bpp palettes come back as banks of 16 too."""
    p, _ = sections(d)[b'TTLP']
    size = struct.unpack_from('<I', d, p + 0x10)[0]; off = struct.unpack_from('<I', d, p + 0x14)[0]
    raw = d[p + 8 + off:p + 8 + off + size]
    cols = []
    for i in range(0, len(raw) - 1, 2):
        v = struct.unpack_from('<H', raw, i)[0]
        cols.append(((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31))
    return [cols[i:i + 16] for i in range(0, len(cols), 16)]


# ------------------------------------------------------------------ NCGR
class NCGR:
    def __init__(self, d):
        d = bytes(d)
        p, _ = sections(d)[b'RAHC']
        self.th, self.tw = struct.unpack_from('<hh', d, p + 8)
        depth = struct.unpack_from('<I', d, p + 0xC)[0]
        self.bpp = 4 if depth == 3 else 8
        self.mapping = struct.unpack_from('<I', d, p + 0x10)[0]
        self.size = struct.unpack_from('<I', d, p + 0x18)[0]
        self.data_off = p + 8 + struct.unpack_from('<I', d, p + 0x1C)[0]
        self.tsize = 32 if self.bpp == 4 else 64
        self.ntiles = self.size // self.tsize


def tile_get(g, buf, t):
    o = g.data_off + t * g.tsize; raw = buf[o:o + g.tsize]
    if g.bpp == 8: return list(raw)
    out = []
    for b in raw: out += [b & 15, b >> 4]
    return out


def tile_set(g, buf, t, px):
    o = g.data_off + t * g.tsize
    if g.bpp == 8: buf[o:o + 64] = bytes(px); return
    buf[o:o + 32] = bytes(px[i] | (px[i + 1] << 4) for i in range(0, 64, 2))


def flip(px, f):
    rows = [list(px[r * 8:(r + 1) * 8]) for r in range(8)]
    if f & 1: rows = [r[::-1] for r in rows]
    if f & 2: rows = rows[::-1]
    return tuple(v for r in rows for v in r)


# ------------------------------------------------------------------ NSCR
def nscr(d):
    """-> (width_px, height_px, entries list) ; entry = tile | hflip<<10 | vflip<<11 | pal<<12."""
    d = bytes(d); p, _ = sections(d)[b'NRCS']
    w, h = struct.unpack_from('<HH', d, p + 8)
    size = struct.unpack_from('<I', d, p + 0x10)[0]
    ent = list(struct.unpack_from('<%dH' % (size // 2), d, p + 0x14))
    return w, h, ent


def nscr_set(buf, k, e):
    p, _ = sections(bytes(buf))[b'NRCS']; struct.pack_into('<H', buf, p + 0x14 + 2 * k, e)


# ------------------------------------------------------------------ rendering
class Surface:
    """A screen layout drawn with a given sheet and palette file.
    idx(x,y) -> colour index in the tile (0 = transparent), plus the entry behind it."""
    def __init__(self, ar, gi, pi, si):
        self.ar, self.gi, self.pi, self.si = ar, gi, pi, si
        self.g = NCGR(ar.files[gi]); self.pal = palette(bytes(ar.files[pi]))
        self.w, self.h, self.ent = nscr(ar.files[si])
        self.tw = self.w // 8

    def entry_at(self, x, y):
        k = (y // 8) * self.tw + (x // 8); return k, self.ent[k]

    def idx(self, x, y):
        k, e = self.entry_at(x, y); t = e & 0x3ff
        if t >= self.g.ntiles: return None
        px = flip(tile_get(self.g, self.ar.files[self.gi], t), (e >> 10) & 3)
        return px[(y % 8) * 8 + (x % 8)]

    def render(self, transparent=(255, 0, 255)):
        im = Image.new('RGB', (self.w, self.h), transparent); P = im.load()
        cache = {}
        for k, e in enumerate(self.ent[:self.tw * (self.h // 8)]):
            t = e & 0x3ff; bank = e >> 12
            if t >= self.g.ntiles: continue
            if (t, e >> 10 & 3) not in cache:
                cache[(t, e >> 10 & 3)] = flip(tile_get(self.g, self.ar.files[self.gi], t), (e >> 10) & 3)
            px = cache[(t, e >> 10 & 3)]; X, Y = (k % self.tw) * 8, (k // self.tw) * 8
            pal = self.pal[bank] if self.g.bpp == 4 and bank < len(self.pal) else sum(self.pal, [])
            for i, v in enumerate(px):
                if v: P[X + i % 8, Y + i // 8] = pal[v] if v < len(pal) else (255, 255, 255)
        return im


# ------------------------------------------------------------------ NCER (sprite cells)
def ncer(d):
    """-> list of cells; each cell is a list of OAM dicts {x,y,w,h,tile,pal,hf,vf}."""
    d = bytes(d); p, _ = sections(d)[b'KBEC']
    n = struct.unpack_from('<H', d, p + 8)[0]; attr = struct.unpack_from('<H', d, p + 0xA)[0]
    cdo = struct.unpack_from('<I', d, p + 0xC)[0]
    base = p + 8 + cdo; esz = 16 if attr & 1 else 8
    oam_base = base + n * esz
    SH = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
          (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
          (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
    cells = []
    for i in range(n):
        cnt, _, off = struct.unpack_from('<HHI', d, base + i * esz)
        objs = []
        for j in range(cnt):
            a0, a1, a2 = struct.unpack_from('<HHH', d, oam_base + off + 6 * j)
            y = a0 & 0xff; y = y - 256 if y > 127 else y
            x = a1 & 0x1ff; x = x - 512 if x > 255 else x
            w, h = SH[(a0 >> 14, a1 >> 14)]
            objs.append(dict(x=x, y=y, w=w, h=h, tile=a2 & 0x3ff, pal=a2 >> 12,
                             hf=bool(a1 & 0x1000), vf=bool(a1 & 0x2000), bpp8=bool(a0 & 0x2000)))
        cells.append(objs)
    return cells


def render_cell(ar, ci, gi=None, pi=None, cer=None):
    """Render sprite cell ci (1D tile mapping assumed, the usual for this game)."""
    gi = ar.idx(b'RGCN')[0] if gi is None else gi
    pi = ar.idx(b'RLCN')[0] if pi is None else pi
    cer = ar.idx(b'RECN')[0] if cer is None else cer
    g = NCGR(ar.files[gi]); pal = palette(bytes(ar.files[pi])); buf = ar.files[gi]
    objs = ncer(ar.files[cer])[ci]
    if not objs: return Image.new('RGB', (8, 8), (255, 0, 255))
    x0 = min(o['x'] for o in objs); y0 = min(o['y'] for o in objs)
    W = max(o['x'] + o['w'] for o in objs) - x0; H = max(o['y'] + o['h'] for o in objs) - y0
    im = Image.new('RGB', (W, H), (255, 0, 255)); P = im.load()
    shift = {0: 0, 0x10: 1, 0x20: 2, 0x30: 3}.get(g.mapping & 0x300000 >> 16, 0)
    for o in reversed(objs):
        tw, th = o['w'] // 8, o['h'] // 8
        for ty in range(th):
            for tx in range(tw):
                t = (o['tile'] << shift) + ty * tw + tx
                if t >= g.ntiles: continue
                px = tile_get(g, buf, t)
                for i, v in enumerate(px):
                    if not v: continue
                    lx, ly = tx * 8 + i % 8, ty * 8 + i // 8
                    if o['hf']: lx = o['w'] - 1 - lx
                    if o['vf']: ly = o['h'] - 1 - ly
                    P[o['x'] - x0 + lx, o['y'] - y0 + ly] = pal[o['pal']][v]
    return im


# ------------------------------------------------------------------ CLI
if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    ar = Archive.load(a[1])
    if a[0] == 'ls':
        for i, k in enumerate(ar.kind): print(i, k.decode('latin1'), len(ar.files[i]))
    elif a[0] == 'screens':
        os.makedirs(a[2], exist_ok=True)
        gi = int(a[3]) if len(a) > 3 else None
        pi = ar.idx(b'RLCN')[0]
        for si in ar.idx(b'RCSN'):
            g = gi if gi is not None else ar.pairs.get(si, ar.idx(b'RGCN')[0])
            Surface(ar, g, pi, si).render().save(os.path.join(a[2], f'screen_{si:03d}.png'))
    elif a[0] == 'cells':
        ims = [render_cell(ar, i) for i in range(len(ncer(ar.files[ar.idx(b'RECN')[0]])))]
        W = 1024; x = y = rh = 0; sheet = Image.new('RGB', (W, 4000), (40, 40, 40))
        for im in ims:
            if x + im.width > W: x = 0; y += rh + 4; rh = 0
            sheet.paste(im, (x, y)); x += im.width + 4; rh = max(rh, im.height)
        sheet.crop((0, 0, W, y + rh)).save(a[2])
