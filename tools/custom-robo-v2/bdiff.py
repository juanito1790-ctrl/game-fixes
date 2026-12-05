import sys,struct,difflib
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from sc import *
def norm(rn,k):
    d=script(rn,k); sb=struct.unpack('>I',d[8:12])[0]
    S=dict(strs(d)); out=[]
    for q in range(16,sb,4):
        w=struct.unpack('>I',d[q:q+4])[0]
        out.append('S:'+S[w][:50] if w in S and w>0x40 else '%08x'%w)
    return out,sb
def run(k,rn='final.z64',show=True):
    J,sj=norm('jp.z64',k); F,sf=norm(rn,k); bad=[]
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,J,F,autojunk=False).get_opcodes():
        if op=='equal': continue
        a=J[i1:i2]; b=F[j1:j2]
        if len(a)==len(b) and all(x.startswith('S:') and y.startswith('S:') for x,y in zip(a,b)): continue
        bad.append((op,hex(16+4*i1),a[:4],b[:4]))
    if show:
        print(k,len(J),len(F),'nonstring diffs',len(bad))
        for x in bad[:30]: print(' ',x)
    return bad
if __name__=='__main__':
    run(int(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else 'final.z64')
