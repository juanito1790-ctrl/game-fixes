"""Rebuild SCENARIO.DAT with new message text, relocating script addresses."""
import struct, bisect
_PAD = {}
from bm_dump import messages

def address_operands(e, size, text_regions):
    """Return positions p of 4-byte address operands (big-endian, relative to 0x10)."""
    def intext(x):
        i = bisect.bisect_right(starts, x) - 1
        return i >= 0 and x < ends[i]
    starts = [a for a, b in text_regions]; ends = [b for a, b in text_regions]
    out = []
    p = 16
    while p < size - 4:
        if intext(p): p += 1; continue
        op = e[p]
        # inside a 0E-family command (u16 arguments: 0e cc 00 nn ...) a byte 02/03 is an argument,
        # not an opcode - e.g. '0e 24 00 03 00 00 01 00' (actor 3) is not 'jump 0x100'
        if e[p-3] == 0x0E and e[p-1] == 0x00: p += 1; continue
        if op in (2, 3) and e[p+1] == 0 and e[p+2] == 0:
            v = struct.unpack('>I', e[p+1:p+5])[0]
            if 0 <= v and v + 0x10 <= size:
                nxt = e[p+5] if p+5 < size else None
                is_addr = False
                if op == 3:
                    is_addr = True
                elif nxt == 1:                                   # 02 addr ; 01 xx  (call / branch)
                    is_addr = True
                elif e[p+5:p+15] == b'\x02\x00\x00\x00\x01\x02\x00\x00\x00\x01' and e[p+15] == 0x90:
                    is_addr = True                               # 02 addr 02 1 02 1 90
                if is_addr and not intext(v + 0x10):
                    out.append(p + 1)
        p += 1
    return out

def rebuild_entry(e, new_words_for, extra_regions=()):
    """e: entry bytes. new_words_for(index, old_offset) -> list of words or None (keep)."""
    size = struct.unpack('>I', e[8:12])[0]
    msgs = list(messages(e[:size]))
    regions = [(off + hdr, off + hdr + 2*len(w)) for off, hdr, w in msgs]
    addr_pos = address_operands(e, size, sorted(regions + list(extra_regions)))
    out = bytearray(); last = 0
    shifts = []          # (old_end_of_text, cumulative_delta)
    delta = 0
    for idx, (off, hdr, w) in enumerate(msgs):
        nw = new_words_for(idx, off)
        if nw is None: nw = list(w)
        if getattr(new_words_for, 'pad', False) or _PAD.get('on'):
            nw = (list(nw) + [_PAD['fill']] * len(w))[:len(w)]
        out += e[last:off+hdr-2]
        out += struct.pack('>H', len(nw))
        out += b''.join(struct.pack('>H', x) for x in nw)
        last = off + hdr + 2*len(w)
        delta += 2*(len(nw) - len(w))
        shifts.append((last, delta))
    out += e[last:size]
    keys = [s for s, _ in shifts]
    def newpos(x):
        i = bisect.bisect_right(keys, x) - 1
        return x + (shifts[i][1] if i >= 0 else 0)
    for p in addr_pos:
        v = struct.unpack('>I', e[p:p+4])[0]
        np_ = newpos(p); nv = newpos(v + 0x10) - 0x10
        struct.pack_into('>I', out, np_, nv)
    struct.pack_into('>I', out, 8, len(out))
    return bytes(out), len(msgs), len(addr_pos)

def rebuild(scen, new_words_by_offset, skip=()):
    """scen: original SCENARIO.DAT bytes; new_words_by_offset: {(entry, offset_in_entry): words}
    skip: absolute (start, end) file ranges that hold non-dialogue text (choice menus)."""
    n = struct.unpack('>H', scen[8:10])[0]
    ents = [struct.unpack('>HH', scen[16+4*k:20+4*k]) for k in range(n)]
    blobs = []
    stats = [0, 0]
    for k, (s, c) in enumerate(ents):
        e = scen[s*2048:(s+c)*2048]
        if e[:4] == b'PSI ':
            base = s*2048
            extra = [(a-base, b-base) for a, b in skip if base <= a < base + c*2048]
            import os
            pad = str(k) in os.environ.get('PADENT', '').split(',')
            def nwf(i, off, k=k, e=e, pad=pad):
                w = new_words_by_offset.get((k, off))
                if pad and w is not None:              # debug: force the original message length
                    L = struct.unpack('>H', e[off - 2:off])[0] if False else None
                return w
            _PAD['on'] = pad; _PAD['fill'] = int(os.environ.get('PADFILL', '0'), 0)
            nb, nm, na = rebuild_entry(e, nwf, extra)
            _PAD['on'] = False
            stats[0] += nm; stats[1] += na
            # sanity: same number of messages after rebuild
            assert len(list(messages(nb))) == nm, ('message count changed', k)
            blobs.append(nb)
        else:
            blobs.append(e)
    # repack
    hdr = bytearray(scen[:2048])
    cur = 1; body = bytearray()
    for k, b in enumerate(blobs):
        cnt = max(1, (len(b) + 2047)//2048)
        struct.pack_into('>HH', hdr, 16+4*k, cur, cnt)
        body += b + bytes(cnt*2048 - len(b))
        cur += cnt
    return bytes(hdr) + bytes(body), stats
