"""Edit script strings on an already-built ROM; changed scripts are repacked
into the free area after the archive and the script table is updated."""
import sys,struct
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from lz import decomp, pack
TAB=0x87ca4; BASE=0x44b8b0
def apply(r, edits, free=0xfcfb10):
    by={}
    for (k,a),t in edits.items(): by.setdefault(k,[]).append((a,t))
    for k,L in sorted(by.items()):
        o=struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]
        d=bytearray(decomp(r,BASE+o)[3]); sb=struct.unpack('>I',d[8:12])[0]
        for a,t in L:
            st=sb+a; e=d.index(0,st); z=e
            while z<len(d) and d[z]==0: z+=1
            nb=t.encode('euc_jp')
            if len(nb)<z-st: d[st:z]=nb+b'\0'*(z-st-len(nb)); print('s%d %x in place'%(k,a)); continue
            sites=[q for q in range(16,sb,4) if struct.unpack('>I',d[q:q+4])[0] in (0x10000006,0x10000007) and struct.unpack('>I',d[q+4:q+8])[0]==a]
            assert sites,(k,hex(a))
            while len(d)%4: d.append(0)
            nr=len(d)-sb; d+=nb+b'\0'
            for q in sites: struct.pack_into('>I',d,q+4,nr)
            print('s%d %x relocated (%d refs)'%(k,a,len(sites)))
        struct.pack_into('>I',d,0,len(d))
        blob=pack(bytes(d)); assert decomp(blob,0)[3]==bytes(d)
        assert free+len(blob)<=0x1000000
        r[free:free+len(blob)]=blob; struct.pack_into('>I',r,TAB+4*k,free-BASE)
        free=(free+len(blob)+15)&~15
    return free
