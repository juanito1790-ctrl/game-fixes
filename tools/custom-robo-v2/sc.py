import sys,struct,re
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from lz import decomp, pack
S='/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/rom/'
TAB=0x87ca4; BASE=0x44b8b0
_c={}
def rom(n):
    if n not in _c: _c[n]=open(S+n,'rb').read()
    return _c[n]
def script(n,k):
    r=rom(n); o=struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]
    return decomp(r,BASE+o)[3]
def strs(d):
    sb=struct.unpack('>I',d[8:12])[0]
    return [(m.start(),m.group().decode('euc_jp','replace')) for m in re.finditer(rb'[^\x00]+',d[sb:])]
