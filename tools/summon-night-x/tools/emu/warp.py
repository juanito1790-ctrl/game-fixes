"""Warp to another map by hijacking a normal map change.

  python tools/emu/warp.py ROM STATE_IN STATE_OUT FROM_ID TO_ID "cmds that trigger the exit"

Map ids look like 40P000xxx (see tools/maps.png: every area's minimap with its id;
e.g. 403000110 Celestia Castle Great Hall, 403000420 Royal Capital St. Lea).
During a map change the game writes three related ids for the destination:
40P000xxx, 9P000xxx and 8P000000 + xxx*10. As soon as they appear in RAM they are
rewritten to the target's, so the game loads the target map at its default entrance.
Example (the castle stairs in states/stairs.ds lead to the Great Hall):
  warp.py rom.nds states/stairs.ds states/stlea.ds 403000110 403000420 "T:166,58"
"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import Emu

def main(rom, sin, sout, src, dst, cmds, wait=600):
    src, dst = int(src), int(dst)
    if src < 1000: src += 403000000          # old short form (suffix only)
    if dst < 1000: dst += 403000000
    em = Emu(rom, sin); e = em.e
    def variants(i):
        p, x = i // 1000000 - 400, i % 1000
        return [i, 90000000 + p * 1000000 + x, 80000000 + p * 1000000 + x * 10]
    pairs = list(zip(variants(src), variants(dst)))
    ram = lambda: bytes(e.memory.read(0x02000000, 0x02300000, 1, False))
    base = ram()
    em.run(cmds)
    done = False
    for f in range(wait):
        em.frames(1)
        if done: continue
        b = ram(); hits = []
        for s, d in pairs:
            p = struct.pack('<I', s); i = b.find(p)
            while i >= 0:
                if i % 4 == 0 and base[i:i + 4] != p: hits.append((i, d))
                i = b.find(p, i + 1)
        if hits:
            for i, d in hits: e.memory.write_long(0x02000000 + i, d)
            print(f'warp: rewrote {len(hits)} ids at frame {f}')
            if any(d == pairs[0][1] for _, d in hits): done = True
    if not done: print('warp: map change not seen - did the commands take an exit?')
    em.save(sout); em.shot(sout.replace('.ds', '.png'))

if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 6: print(__doc__); sys.exit()
    main(*a[:6])
