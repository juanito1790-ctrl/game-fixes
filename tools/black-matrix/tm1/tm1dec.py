import re
src=open('/tmp/claude-0/-home-claude/1934b42b-21fe-524d-bf06-ebaa71f77871/scratchpad/tm1/truemotion1data.h').read()
vals=[int(x,0) for x in re.findall(r'0x[0-9A-Fa-f]+|\d+',re.search(r'pc_tbl2\[\] = \{(.*?)\};',src,re.S).group(1))]
ydt=[0,-2,2,-6,6,-12,12,-12]; ydt=[int((v&0xFFFE) if v>=0 else -((-v+1)//2*2)) for v in ydt]
# C semantics: (int16 & 0xFFFE) then /2 truncating toward zero
def c_and(v): return ((v & 0xFFFF) & 0xFFFE) - (0x10000 if ((v&0xFFFF)&0xFFFE)&0x8000 else 0)
ydt=[int(c_and(v)/2) for v in [0,-2,2,-6,6,-12,12,-12]]
cdt=[0,-1,1,-2,3,-4,5,-4]
Y=[0]*1024; C=[0]*1024
t=0
for i in range(0,1024,4):
    L=vals[t]//2; t+=1
    for j in range(L):
        dp=vals[t]; t+=1; p1,p2=dp>>4,dp&15
        lo=ydt[p1]; lo+=lo*32+lo*1024; hi=ydt[p2]; hi+=hi*32+hi*1024
        Y[i+j]=((lo+hi*65536)*2)&0xfffffffe
        b=cdt[p2]; r=cdt[p1]*1024; l2=b+r
        C[i+j]=((l2+l2*65536)*2)&0xfffffffe
    Y[i+L-1]|=1; C[i+L-1]|=1
def decode(stream,W,H):
    M=0xffffffff; s=stream; pos=[0]
    def nxt():
        v=s[pos[0]]; pos[0]+=1; return v*4
    idx=nxt(); vert=[0]*(W//2); out=[0]*(W*H//2)
    def apply(tab,h):
        nonlocal idx
        pp=tab[idx]; h=(h+(pp>>1))&M
        if pp&1:
            idx=nxt()
            if idx==0:
                idx=nxt(); pp=tab[idx]; h=(h+(pp>>1)*5)&M
                if pp&1: idx=nxt()
                else: idx+=1
        else: idx+=1
        return h
    for y in range(H):
        h=0
        for x in range(0,W//2,2):
            for q in (0,1):
                c=x+q
                if (y&3) in (0,2): h=apply(C,h)
                h=apply(Y,h)
                o=(vert[c]+h)&M; vert[c]=o; out[y*(W//2)+c]=o
    return out,pos[0]
