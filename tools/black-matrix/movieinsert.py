"""Put re-encoded movie files onto the Black/Matrix disc.

python movieinsert.py <Track 1 .bin (patched)> <Track 2 .bin (original)> <out Track 1> <out Track 2> NAME.AVI=file.avi ...

Track 2 holds the movies (MODE2 Form 1). New files are appended after the end of track 2
and their ISO9660 directory records in track 1 are pointed at the new location/size.
The game opens movies by file name, so nothing else references the old position.
Track 2 starts at LBA = number of sectors in track 1 (no gap in this dump's numbering).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cdimage import Image, mode2_form1, SECT

def main(t1, t2, o1, o2, pairs):
    img = Image(t1)
    t2data = bytearray(open(t2, 'rb').read())
    t2_lba0 = len(img.data) // SECT
    pvd = bytearray(img.read(16, 1))
    rlba, rsize = struct.unpack('<I', pvd[158:162])[0], struct.unpack('<I', pvd[166:170])[0]
    root = bytearray(img.read(rlba, (rsize + 2047) // 2048))
    end = len(t2data) // SECT
    for name, path in pairs:
        data = open(path, 'rb').read()
        n = (len(data) + 2047) // 2048
        lba = t2_lba0 + end
        for i in range(n):
            chunk = data[i*2048:(i+1)*2048].ljust(2048, b'\0')
            sub = bytes([0, 0, 0x88 if i == n - 1 else 0x08, 0]) * 2
            t2data += mode2_form1(lba + i, sub, chunk)
        end += n
        # directory record
        key = (name.upper() + ';1').encode()
        i = 0; found = False
        while i < len(root):
            L = root[i]
            if L == 0: i = (i // 2048 + 1) * 2048; continue
            nl = root[i+32]
            if bytes(root[i+33:i+33+nl]) == key:
                struct.pack_into('<I', root, i+2, lba); struct.pack_into('>I', root, i+6, lba)
                struct.pack_into('<I', root, i+10, len(data)); struct.pack_into('>I', root, i+14, len(data))
                found = True; break
            i += L
        if not found: raise SystemExit('not in directory: ' + name)
        print('%-13s -> LBA %d, %d bytes' % (name, lba, len(data)))
    img.write(rlba, bytes(root))
    # volume space size must cover the new end
    vs = struct.unpack('<I', pvd[80:84])[0]
    newvs = max(vs, t2_lba0 + end)
    struct.pack_into('<I', pvd, 80, newvs); struct.pack_into('>I', pvd, 84, newvs)
    img.write(16, bytes(pvd))
    img.save(o1)
    open(o2, 'wb').write(t2data)
    print('volume size', vs, '->', newvs)

if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], [p.split('=', 1) for p in a[4:]])
