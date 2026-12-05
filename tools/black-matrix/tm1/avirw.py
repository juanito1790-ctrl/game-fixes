"""Rewrite an AVI 1.0 file replacing selected '00dc' video chunks (by video chunk number)."""
import struct
def parse(d):
    movi = d.find(b'LIST', 12)
    # locate the 'movi' LIST
    i = 12; movi_start = None
    while i < len(d):
        cid = d[i:i+4]; sz = struct.unpack('<I', d[i+4:i+8])[0]
        if cid == b'LIST' and d[i+8:i+12] == b'movi': movi_start = i; movi_size = sz; break
        i += 8 + sz + (sz & 1)
    chunks = []; j = movi_start + 12; end = movi_start + 8 + movi_size
    while j < end:
        cid = d[j:j+4]; sz = struct.unpack('<I', d[j+4:j+8])[0]
        if cid == b'LIST': j += 12; continue
        chunks.append([cid, d[j+8:j+8+sz]]); j += 8 + sz + (sz & 1)
    return movi_start, chunks, end
def rewrite(d, replace):
    movi_start, chunks, end = parse(d)
    vi = 0
    for c in chunks:
        if c[0][2:] == b'dc':
            if vi in replace: c[1] = replace[vi]
            vi += 1
    # original per-chunk index flags (from idx1, same order as the movi chunks)
    i1 = d.rfind(b'idx1'); oflags = []
    if i1 > 0:
        n1 = struct.unpack('<I', d[i1+4:i1+8])[0] // 16
        oflags = [struct.unpack('<I', d[i1+8+16*k+4:i1+8+16*k+8])[0] for k in range(n1)]
    body = bytearray(b'movi'); idx = bytearray(); off = 4
    for n, (cid, data) in enumerate(chunks):
        flags = oflags[n] if n < len(oflags) else (0x10 if (cid[2:] == b'dc' and data) else 0)
        idx += cid + struct.pack('<III', flags, off, len(data))
        body += cid + struct.pack('<I', len(data)) + data + (b'\0' if len(data) & 1 else b'')
        off += 8 + len(data) + (len(data) & 1)
    head = bytearray(d[12:movi_start])
    # the Saturn player reads the 'iddx' copy of the index (before movi): rewrite it too
    ix = head.find(b'iddx')
    if ix >= 0:
        isz = struct.unpack('<I', head[ix+4:ix+8])[0]
        if isz != len(idx): raise ValueError('iddx size mismatch %d vs %d' % (isz, len(idx)))
        head[ix+8:ix+8+isz] = idx
    out = bytearray(b'RIFF\0\0\0\0AVI ') + head + b'LIST' + struct.pack('<I', len(body)) + body
    out += b'idx1' + struct.pack('<I', len(idx)) + idx
    # keep whatever trailed the original idx1 (padding) and the original RIFF size convention
    tail = b''
    if i1 > 0:
        e1 = i1 + 8 + struct.unpack('<I', d[i1+4:i1+8])[0]
        tail = d[e1:]
    out += tail
    orig_riff = struct.unpack('<I', d[4:8])[0]
    struct.pack_into('<I', out, 4, orig_riff + (len(out) - len(d)))
    # max chunk size -> avih dwSuggestedBufferSize and strh
    return bytes(out)
def video_frames(d):
    _, chunks, _ = parse(d)
    return [c[1] for c in chunks if c[0][2:] == b'dc']
