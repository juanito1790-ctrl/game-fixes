import struct
N=4096; F=18; TH=2
def decomp(rom, off):
    tot, csz, dsz = struct.unpack('>III', rom[off:off+12])
    src = rom[off+12:off+12+csz]
    win = bytearray(N); r = N - F; out = bytearray(); i = 0; flags = 0
    while len(out) < dsz and i < len(src):
        flags >>= 1
        if not flags & 0x100:
            flags = src[i] | 0xff00; i += 1
        if flags & 1:
            c = src[i]; i += 1; out.append(c); win[r] = c; r = (r+1) & (N-1)
        else:
            a = src[i]; b = src[i+1]; i += 2
            p = a | ((b & 0xf0) << 4); l = (b & 0x0f) + TH + 1
            for k in range(l):
                c = win[(p+k) & (N-1)]; out.append(c); win[r] = c; r = (r+1) & (N-1)
    return tot, csz, dsz, bytes(out[:dsz])

def pack(data):
    # greedy LZSS compatible with decomp; window positions are absolute ring indices
    n = len(data); out = bytearray(); r0 = N - F
    # virtual stream: N-F zeros prefix (initial window content) then data
    buf = bytes(N - F) + data
    from collections import defaultdict
    heads = defaultdict(list)
    def key(j): return buf[j:j+3]
    for j in range(0, N - F - 2): heads[key(j)].append(j)
    pos = N - F; end = len(buf); grp = bytearray(); flag = 0; bit = 0
    def flush():
        nonlocal grp, flag, bit
        out.append(flag); out.extend(grp); grp = bytearray(); flag = 0; bit = 0
    while pos < end:
        bl = 0; bp = 0
        if pos + 3 <= end:
            cand = heads.get(key(pos), [])
            for j in reversed(cand[-64:]):
                if pos - j > N - F: break
                l = 0
                while l < F and pos + l < end and buf[j+l] == buf[pos+l]: l += 1
                if l > bl: bl, bp = l, j
                if l == F: break
        if bl >= 3:
            p = bp & (N-1)  # ring index of source == stream index mod N (since r0 = N-F maps stream N-F)
            grp += bytes([p & 0xff, ((p >> 4) & 0xf0) | (bl - 3)])
            step = bl
        else:
            flag |= 1 << bit; grp.append(buf[pos]); step = 1
        bit += 1
        for k in range(step):
            if pos + k >= 2 and pos + k + 3 <= end: heads[key(pos+k)].append(pos+k)
        pos += step
        if bit == 8: flush()
    if bit: flush()
    csz = len(out); tot = (12 + csz + 3) & ~3
    blob = struct.pack('>III', tot, csz, n) + out
    return blob + bytes(tot - len(blob))
