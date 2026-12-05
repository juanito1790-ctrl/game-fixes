import sys,struct
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from sedit import apply
from crc import crc
DW="$F00Dark Warrior: “Being evil$Ris great! All you have to$Rdo is bad stuff!$W$PAnd we KNOW we're doing$Rbad stuff, so that makes$Rus great!$W$P$F01Here I come! Kekekeke!”$W"
KT="$F01Kotengu: “This time you'll$Rreally, REALLY regret$Rmessing with Kotengu!”$W"
E={(75,0xc32):DW+'$D',(75,0x1f97):DW,(71,0xadd):KT,(71,0x267a):KT,
   (75,0x306c):"$F01Kotengu: “This time you'll$Rregret messing with$RKotengu!”$W",(75,0x128e):"$F01Kotengu: “This time you'll$Rregret messing with$RKotengu!”$W",
   (74,0x124c):"$F01Kotengu: “This time you'll$RREALLY regret messing$Rwith Kotengu!”$W",(74,0x26e4):"$F01Kotengu: “This time you'll$RREALLY regret messing$Rwith Kotengu!”$W"}
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    r=bytearray(open(src,'rb').read())
    apply(r,E)
    def put(a,old,new):
        e=r.index(0,a); assert r[a:e].decode('euc_jp')==old,(hex(a),r[a:e]); n=new.encode('euc_jp'); assert len(n)<=7 or len(n)<e-a+8
        r[a:a+8]=n+b'\0'*(8-len(n))
    # Part Info: bomb speed back to words, homing "Strong"
    put(0x1272a4,'Lo','Slow'); put(0x1272b4,'Hi','Fast'); put(0x1272d4,'Str','Strong')
    # opponent records whose commander name the beta left in Japanese
    for a,jp,en in ((0x9961cc,'ロクドウ','Rokudou'),(0x9acfe4,'ロクドウ','Rokudou'),(0x98f984,'ヤイバ','Yaiba'),(0x9942bc,'やみ戦士','Henchman')):
        e=r.index(0,a); assert r[a:e].decode('euc_jp')==jp; n=en.encode()
        z=e
        while r[z]==0: z+=1
        assert len(n)<z-a,(en); r[a:z]=n+b'\0'*(z-a-len(n))
    c1,c2=crc(r,0xF8CA4DDC); struct.pack_into('>II',r,0x10,c1,c2)
    open(dst,'wb').write(r); print(dst)
