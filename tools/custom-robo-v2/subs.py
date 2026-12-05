"""Substitute text inside referenced (live) dialogue strings of given scripts."""
import sys,struct,re
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from lz import decomp
TAB=0x87ca4; BASE=0x44b8b0
def live_edits(r, subs):
    E={}
    for k,pairs in subs.items():
        o=struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]; d=decomp(r,BASE+o)[3]; sb=struct.unpack('>I',d[8:12])[0]
        refs=set(struct.unpack('>I',d[q+4:q+8])[0] for q in range(16,sb,4) if struct.unpack('>I',d[q:q+4])[0] in (0x10000006,0x10000007))
        for m in re.finditer(rb'[^\x00]+',d[sb:]):
            if m.start() not in refs: continue
            try: s=m.group().decode('euc_jp')
            except: continue
            n=s
            for old,new in pairs:
                n=re.sub(old,new,n) if old.startswith('re:')==False and False else n.replace(old,new) if not old.startswith('re:') else re.sub(old[3:],new,n)
            if n!=s: E[(k,m.start())]=n
    return E
