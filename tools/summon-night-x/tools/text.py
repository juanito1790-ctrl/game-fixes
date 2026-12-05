"""Text containers and encoding for Summon Night X.

DTX  : u32 ngroups, u32 nstrings; ngroups x (u32 id, u32 count | start<<8);
       nstrings x u32 offset (relative to string data); strings, each 00 00 terminated.
DPK  : u32 nblocks; nblocks x (u32 id, u32 offset, u32 size); blocks are DTX files,
       each padded with 0xEE to a 16-byte boundary (table too).
Text : Shift-JIS. The English patch maps ASCII onto SJIS Greek/Cyrillic codes (TABLE,
       derived from the patch itself). FF xx are control codes: FF 21 newline,
       FF 20 page break, FF 6x portrait etc. In this module's plain-text form a newline
       is ' / ' and any other control code is {XX} (page break = {20}), matching the
       full_script_jp_en.tsv dump.
"""
import struct, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_PATH = os.path.join(HERE, 'charmap.json')


# ---------------------------------------------------------------- containers
def dtx_parse(d):
    ng, ns = struct.unpack_from('<II', d, 0)
    groups = [struct.unpack_from('<II', d, 8 + 8 * i) for i in range(ng)]
    base = 8 + 8 * ng
    offs = list(struct.unpack_from('<%dI' % ns, d, base)) if ns else []
    sbase = base + 4 * ns
    strs = []
    for i, o in enumerate(offs):
        p = sbase + o; q = p
        while q + 1 < len(d) and not (d[q] == 0 and d[q + 1] == 0 and (q - p) % 2 == 0): q += 1
        strs.append(d[p:q])
    return {'groups': [(gid, w & 0xff, w >> 8) for gid, w in groups], 'strings': strs}


def dtx_build(t):
    gs = t['groups']; ss = t['strings']
    out = bytearray(struct.pack('<II', len(gs), len(ss)))
    for gid, cnt, start in gs: out += struct.pack('<II', gid, cnt | (start << 8))
    data = bytearray(); offs = []
    for s in ss:
        offs.append(len(data)); data += s + b'\x00\x00'
    out += struct.pack('<%dI' % len(offs), *offs) + data
    return bytes(out)


def dpk_parse(d):
    n = struct.unpack_from('<I', d, 0)[0]
    ents = [struct.unpack_from('<III', d, 4 + 12 * i) for i in range(n)]
    return [(bid, d[o:o + s]) for bid, o, s in ents]


def dpk_build(blocks):
    n = len(blocks)
    head = 4 + 12 * n
    pos = (head + 15) // 16 * 16
    table = bytearray(struct.pack('<I', n)); body = bytearray()
    for bid, data in blocks:
        pad = (-len(data)) % 16          # stored size includes the 0xEE padding
        table += struct.pack('<III', bid, pos + len(body), len(data) + pad)
        body += data + b'\xee' * pad
    table += b'\xee' * (pos - len(table))
    return bytes(table + body)


# ---------------------------------------------------------------- encoding
def load_table():
    if os.path.exists(TABLE_PATH):
        m = json.load(open(TABLE_PATH))
        return {k: int(v, 16) for k, v in m.items()}
    return {}


ENC = None; DEC = None
def _tables():
    global ENC, DEC
    if ENC is None:
        ENC = load_table(); DEC = {v: k for k, v in ENC.items()}
    return ENC, DEC


def decode(b, english=True):
    """bytes -> plain text. english=True uses the patch's ASCII table."""
    enc, dec = _tables(); out = []; i = 0
    while i < len(b):
        c = b[i]
        if c == 0xFF and i + 1 < len(b):
            x = b[i + 1]
            out.append(' / ' if x == 0x21 else '{%02X}' % x); i += 2; continue
        if c < 0x80:
            out.append(chr(c)); i += 1; continue
        if i + 1 >= len(b):
            out.append('{%04X}' % c); i += 1; continue
        code = (c << 8) | b[i + 1]
        if english and code in dec: out.append(dec[code])
        else:
            try: out.append(bytes([c, b[i + 1]]).decode('cp932'))
            except UnicodeDecodeError: out.append('{%04X}' % code)
        i += 2
    return ''.join(out)


def encode(s, english=True):
    """plain text -> bytes (inverse of decode)."""
    enc, _ = _tables(); out = bytearray(); i = 0
    while i < len(s):
        if s.startswith(' / ', i): out += b'\xff\x21'; i += 3; continue
        if s[i] == '{':
            j = s.index('}', i); h = s[i + 1:j]
            out += bytes.fromhex(h) if len(h) == 4 else bytes([0xFF, int(h, 16)]); i = j + 1; continue
        ch = s[i]
        if english and ch in enc: out += struct.pack('>H', enc[ch])
        else: out += ch.encode('cp932')
        i += 1
    return bytes(out)


# ---------------------------------------------------------------- whole-file helpers
def read_file(name, data):
    """-> list of (block_id, [strings bytes]) ; a .dtx is one block with id 0."""
    if name.endswith('.dpk'):
        return [(bid, dtx_parse(b)) for bid, b in dpk_parse(data)]
    return [(0, dtx_parse(data))]


def write_file(name, blocks):
    if name.endswith('.dpk'):
        return dpk_build([(bid, dtx_build(t)) for bid, t in blocks])
    return dtx_build(blocks[0][1])
