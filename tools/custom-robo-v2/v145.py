import sys,struct
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
import sedit
from subs import live_edits
from crc import crc
TAB=0x87ca4; BASE=0x44b8b0
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    r=bytearray(open(src,'rb').read())
    E=live_edits(r,{70:[('senstive','sensitive')]})
    E.update({
     (70,0xc35):"$F00Mamoru: “Yes, I promise.$W$PIf I lie, I'll swallow a$Rthousand needle guns,$Rhahaha.”$W",
     (70,0x4ff3):"$F00Nanase: “You're strong, as$Ralways.$W$PBut don't think I'll let you$Rdo as you please for much$Rlonger.$W$PNow go on ahead.$W$RA noisy little missy is$Rwaiting for you.”$W",
     (70,0x4061):"$F02Mamoru: “Hmm, I feel like I$Rgot a real taste of your$Rtrue strength just now.$W$P$F00 Commanders really do get$Rbetter every year.$W$P$F05 I'll have to keep up my$Rtraining even after I join$Rthe Police, heh.”$W",
    })
    # place after previously used free space
    offs=[struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]+BASE for k in range(80)]
    free=0xfcfb10
    for o in offs:
        if o>=free: free=max(free,(o+struct.unpack('>I',r[o:o+4])[0]+15)&~15)
    print(sorted((k,hex(a)) for k,a in E))
    sedit.apply(r,E,free)
    c1,c2=crc(r,0xF8CA4DDC); struct.pack_into('>II',r,0x10,c1,c2)
    open(dst,'wb').write(r); print(dst)
