import sys,struct
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
import sedit
from sc import strs
from lz import decomp
from crc import crc
TAB=0x87ca4; BASE=0x44b8b0
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    r=bytearray(open(src,'rb').read())
    E={}
    for k,a in ((70,0x5ab),(78,0x124f)):   # actor (sprite/portrait) name: must stay マモル
        o=struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]; d=decomp(r,BASE+o)[3]
        assert dict(strs(d))[a]=='Mamoru'; E[(k,a)]='マモル'
    offs=[struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]+BASE for k in range(80)]
    free=0xfcfb10
    for o in offs:
        if o>=free: free=max(free,(o+struct.unpack('>I',r[o:o+4])[0]+15)&~15)
    sedit.apply(r,E,free)
    c1,c2=crc(r,0xF8CA4DDC); struct.pack_into('>II',r,0x10,c1,c2)
    open(dst,'wb').write(r); print(dst)
