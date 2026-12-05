#!/usr/bin/env python3
"""Black/Matrix (Sega Saturn, JP) script dumper.

Usage:
  python bm_dump.py "Black-Matrix (Japan) (Rerelease) (Track 1).bin" blackmatrix_sat.tbl script.csv

Accepts the raw Track 1 .bin (MODE1/2352), a 2048-byte .iso, or an extracted SCENARIO.DAT.

Format notes (reverse-engineered):
  * SCENARIO.DAT starts with 'CMP ' (an archive index, NOT compression):
      0x08 u16 entry count, 0x10.. (u16 start_sector, u16 sector_count) per entry, sector = 2048 bytes.
  * Each entry is a 'PSI 00' bytecode script.
  * Message opcode: 0x16, flag, u16 length (in words), <length> big-endian u16 words, then 0x17.
    flag 0x00: speaker box (length at +2). flag 0x01: continuation box (extra 0x00 pad, length at +3).
  * Words 0x0000-0x07FF are glyph indices into the 16x12 1bpp font in SYSTEM.DAT entry 5
    (sector 92, 24 bytes/glyph). The .tbl maps them.
  * F000 = line break (usually followed by 0x0020, a full-width indent space).
  * F100 = the hero's name (player character).
  * F101 = the chosen master's name (Domina/Prica/etc. by default; set at the start of Episode 1).
"""
import csv, struct, sys

def load_tbl(p):
    t = {}
    for line in open(p, encoding='utf-8'):
        line = line.rstrip('\n')
        if '=' in line:
            k, v = line.split('=', 1)
            t[int(k, 16)] = v
    return t

def read_image(path):
    raw = open(path, 'rb').read()
    if raw[:4] in (b'CMP ',):
        return None, raw
    if len(raw) % 2352 == 0 and raw[:12] == b'\x00' + b'\xff' * 10 + b'\x00':
        raw = b''.join(raw[i + 16:i + 16 + 2048] for i in range(0, len(raw), 2352))
    return raw, None

def iso_file(iso, name):
    pvd = iso[16 * 2048:17 * 2048]
    root = pvd[156:156 + 34]
    lba, size = struct.unpack('<I', root[2:6])[0], struct.unpack('<I', root[10:14])[0]
    dirdata = iso[lba * 2048:lba * 2048 + size]
    i = 0
    while i < len(dirdata):
        L = dirdata[i]
        if L == 0:
            i = (i // 2048 + 1) * 2048
            continue
        flba = struct.unpack('<I', dirdata[i + 2:i + 6])[0]
        fsz = struct.unpack('<I', dirdata[i + 10:i + 14])[0]
        nl = dirdata[i + 32]
        fname = dirdata[i + 33:i + 33 + nl].decode('ascii', 'replace').split(';')[0]
        if fname.upper() == name:
            return iso[flba * 2048:flba * 2048 + fsz]
        i += L
    raise SystemExit('%s not found in image' % name)

def messages(e):
    i = 0
    while i < len(e) - 6:
        if e[i] in (0x14, 0x15, 0x16):
            # header: op (0x16 = speaker box, 0x14 = plain box, 0x15 = narration), flag, [0x00 if flag==1], u16 length
            for hdr in ((5,) if e[i + 1] == 1 else (4,)):
                L = struct.unpack('>H', e[i + hdr - 2:i + hdr])[0]
                j = i + hdr + 2 * L
                if 0 < L < 600 and j < len(e) and (e[j] == 0x17 or (e[i] == 0x15 and e[j] == 0x38)):  # 0x38: chapter-intro narration lines
                    w = struct.unpack('>%dH' % L, e[i + hdr:j])
                    if all(x < 0x800 or x >= 0xF000 for x in w):
                        yield i, hdr, w
                        i = j
                        break
        i += 1

def decode(words, tbl):
    out = []
    for x in words:
        if x == 0xF000:
            out.append('\\n')
        elif x == 0xF100:
            out.append('[F100]')
        elif x in tbl and x < 0xF000:
            out.append(tbl[x])
        else:
            out.append('[%04X]' % x)
    return ''.join(out)

def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    img, scen = read_image(sys.argv[1])
    if scen is None:
        scen = iso_file(img, 'SCENARIO.DAT')
    tbl = load_tbl(sys.argv[2])
    n = struct.unpack('>H', scen[8:10])[0]
    ents = [struct.unpack('>HH', scen[16 + 4 * k:20 + 4 * k]) for k in range(n)]
    rows = 0
    with open(sys.argv[3], 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['id', 'entry', 'offset_in_file', 'length_words', 'japanese', 'english', 'notes'])
        for k, (s, c) in enumerate(ents):
            base = s * 2048
            for off, hdr, words in messages(scen[base:base + c * 2048]):
                w.writerow(['%04d' % rows, '%03d' % k, '0x%06X' % (base + off), len(words),
                            decode(words, tbl), '', ''])
                rows += 1
    print('dumped %d messages from %d script entries -> %s' % (rows, n, sys.argv[3]))

if __name__ == '__main__':
    main()
