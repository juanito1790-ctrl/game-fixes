import sys,struct
sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from lz import decomp, pack
from crc import crc
TAB=0x87ca4; BASE=0x44b8b0
OLD=b"Winner's Warp"; NEW=b"Evil Base"      # name used by the GameFAQs guide; JP はいビルにひそむ悪 (the evil lurking in the abandoned building)
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    r=bytearray(open(src,'rb').read())
    n=0
    for a in (0xaa4c4,0x129368,0x129380,0x12b434):
        assert r[a:a+14]==OLD+b'\0'; r[a:a+13]=NEW.ljust(13,b'\0'); n+=1
    free=0xfcfb10
    # find end of already-used free area (scripts placed by v1.42)
    offs=[struct.unpack('>I',r[TAB+4*k:TAB+4*k+4])[0]+BASE for k in range(80)]
    for o in offs:
        if o>=free: free=max(free,(o+struct.unpack('>I',r[o:o+4])[0]+15)&~15)
    for k in (43,71):
        o=offs[k]; d=bytearray(decomp(r,o)[3])
        i=d.find(OLD)
        while i>=0:
            d[i:i+13]=NEW.ljust(13,b'\0' if d[i+13]==0 else b' '); n+=1; i=d.find(OLD,i)
        blob=pack(bytes(d)); assert decomp(blob,0)[3]==bytes(d)
        r[free:free+len(blob)]=blob; struct.pack_into('>I',r,TAB+4*k,free-BASE); free=(free+len(blob)+15)&~15
    assert free<=0x1000000
    # Grand Battle pause menu: the beta labelled JUMP (ジャンプ) as "Quit Game"
    # and Quit Game (ゲームをやめる) as "Quit"
    assert r[0x591a4:0x591ae]==b'Quit Game\0' and r[0x591b0:0x591b5]==b'Quit\0'
    r[0x591a4:0x591b0]=b'Jump'+b'\0'*8; r[0x591b0:0x591c0]=b'Quit Game'+b'\0'*7
    c1,c2=crc(r,0xF8CA4DDC); struct.pack_into('>II',r,0x10,c1,c2)
    open(dst,'wb').write(r); print(dst,n,'replaced; free end',hex(free))
