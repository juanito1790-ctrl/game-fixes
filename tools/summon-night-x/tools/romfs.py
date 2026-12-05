"""ROM file tools for Summon Night X ~Tears Crown~ (NDS).

Layout-preserving: a changed file is written back in place if it still fits before the
next file, otherwise appended at the end of the ROM (0x200-aligned). Only its FAT entry
changes, so everything else in the ROM keeps its offset.

CLI:
  romfs.py ls ROM [substr]                       list files (id, size, name)
  romfs.py get ROM NAME OUT                      extract one file
  romfs.py extract ROM OUTDIR [NAME...]          extract files (all if none named)
  romfs.py diff ROM_A ROM_B                      files and overlays that differ
  romfs.py build BASE OUT FILESDIR [--ovl DIR]   write files (and overlays) into BASE
  romfs.py patch SRC DST OUT.xdelta              make an xdelta (lzma) and verify it
  romfs.py ovl ROM N OUT                         dump overlay N decompressed
"""
import os, sys, struct, hashlib, subprocess
import ndspy.rom, ndspy.codeCompression


def names(rom):
    def walk(f, p=''):
        for n in f.files: yield p + n
        for n, s in f.folders: yield from walk(s, p + n + '/')
    return list(walk(rom.filenames))


def load(path): return ndspy.rom.NintendoDSRom.fromFile(path)


def get(rom, name): return rom.files[rom.filenames.idOf(name)]


def crc16(d):
    c = 0xffff
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def ovl_decompressed(rom, n):
    """Overlay n's code, decompressed if the ROM stores it compressed."""
    ov = rom.loadArm9Overlays()[n]
    return bytes(ov.data)


def build(base, out, files_dir=None, ovl_dir=None, files=None, quiet=False):
    """files: dict name->bytes (optional, in addition to files_dir).
    ovl_dir: folder with overlay_NNNN.bin (decompressed code) to store uncompressed."""
    rom = bytearray(open(base, 'rb').read()); meta = load(base)
    fat_off, fat_size = struct.unpack_from('<II', rom, 0x48)
    fat = [list(struct.unpack_from('<II', rom, fat_off + 8 * i)) for i in range(fat_size // 8)]
    used = struct.unpack_from('<I', rom, 0x80)[0]
    end = len(rom)
    todo = []
    if files_dir:
        for root, _, fs in os.walk(files_dir):
            for f in sorted(fs):
                rel = os.path.relpath(os.path.join(root, f), files_dir).replace(os.sep, '/')
                todo.append((meta.filenames.idOf(rel), open(os.path.join(root, f), 'rb').read(), rel))
    for rel, data in (files or {}).items():
        todo.append((meta.filenames.idOf(rel), bytes(data), rel))
    # overlays
    y9_off, y9_size = struct.unpack_from('<II', rom, 0x50)
    if ovl_dir:
        for f in sorted(os.listdir(ovl_dir)):
            if not f.startswith('overlay_'): continue
            n = int(f[8:12]); data = open(os.path.join(ovl_dir, f), 'rb').read()
            e = y9_off + 32 * n
            fid = struct.unpack_from('<I', rom, e + 24)[0]
            # store uncompressed: clear the compressed-size/flag word
            struct.pack_into('<I', rom, e + 28, 0)
            todo.append((fid, data, f))
    changed = []
    for fid, new, rel in todo:
        s, e = fat[fid]
        if new == bytes(rom[s:e]): continue
        starts = sorted(a for a, b in fat if b > a)
        nxt = min([x for x in starts if x > s] + [used])
        if s + len(new) <= nxt:
            rom[s:s + len(new)] = new
            if s + len(new) < e: rom[s + len(new):e] = b'\xff' * (e - s - len(new))
            fat[fid] = [s, s + len(new)]
        else:
            pos = (end + 0x1ff) // 0x200 * 0x200
            rom += b'\xff' * (pos - end) + new; end = len(rom)
            fat[fid] = [pos, pos + len(new)]
        struct.pack_into('<II', rom, fat_off + 8 * fid, *fat[fid])
        changed.append(rel)
    struct.pack_into('<I', rom, 0x80, len(rom))
    struct.pack_into('<H', rom, 0x15e, crc16(rom[:0x15e]))
    open(out, 'wb').write(rom)
    if not quiet: print(f'built {out}: {len(changed)} files changed, md5 {hashlib.md5(rom).hexdigest()}')
    return changed


def diff(a, b):
    A, B = load(a), load(b)
    out = [n for n in names(B) if get(A, n) != get(B, n)]
    oa, ob = A.loadArm9Overlays(), B.loadArm9Overlays()
    ov = [k for k in ob if bytes(oa[k].data) != bytes(ob[k].data)]
    return out, ov


def patch(src, dst, out):
    if os.path.exists(out): os.remove(out)
    subprocess.run(['xdelta3', '-e', '-9', '-S', 'lzma', '-s', src, dst, out], check=True)
    rt = out + '.rt'
    subprocess.run(['xdelta3', '-d', '-f', '-s', src, out, rt], check=True)
    ok = open(rt, 'rb').read() == open(dst, 'rb').read(); os.remove(rt)
    print(f'{out}: {os.path.getsize(out)} bytes, roundtrip {"OK" if ok else "FAILED"}, '
          f'result md5 {hashlib.md5(open(dst, "rb").read()).hexdigest()}')
    return ok


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    cmd = a[0]
    if cmd == 'ls':
        r = load(a[1]); sub = a[2] if len(a) > 2 else ''
        for n in names(r):
            if sub.lower() in n.lower(): print(r.filenames.idOf(n), len(get(r, n)), n)
    elif cmd == 'get':
        open(a[3], 'wb').write(get(load(a[1]), a[2]))
    elif cmd == 'extract':
        r = load(a[1]); od = a[2]
        for n in (a[3:] or names(r)):
            p = os.path.join(od, n); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(get(r, n))
    elif cmd == 'diff':
        f, o = diff(a[1], a[2])
        for n in f: print(n)
        print('overlays:', o)
    elif cmd == 'build':
        ovl = a[a.index('--ovl') + 1] if '--ovl' in a else None
        build(a[1], a[2], a[3], ovl)
    elif cmd == 'patch':
        patch(a[1], a[2], a[3])
    elif cmd == 'ovl':
        open(a[3], 'wb').write(ovl_decompressed(load(a[1]), int(a[2])))
