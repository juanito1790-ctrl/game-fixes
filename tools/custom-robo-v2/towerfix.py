import sys,struct;sys.path.insert(0,'/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad/tools')
from crc import crc
# v1.41: the code still compared arena names against the Japanese tower names,
# while the beta renamed the arenas themselves -> trophy locks never applied.
N={'ブロンズ・タワー':'Bronze Tower','シルバー・タワー':'Silver Tower','ゴールド・タワー':'Gold Tower'}
ADDR=[0xa9a1c,0xa9a30,0xa9a44,0xa9a7c,0xa9a90,0xa9aa4,0xa9d70,0xa9d84,0xa9d98,0xa9dac,0xa9dc0,0xa9dd4,
      0xb1560,0xb1574,0xb1588,0xb16b4,0xb16c8,0xb16dc,0xb1748,0xb175c,0xb1770,0x12c020,0x12c034,0x12c048]
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    r=bytearray(open(src,'rb').read())
    for a in ADDR:
        e=r.index(0,a); jp=r[a:e].decode('euc_jp'); en=N[jp].encode()
        r[a:e]=en+b'\0'*(e-a-len(en))
    c1,c2=crc(r,0xF8CA4DDC); struct.pack_into('>II',r,0x10,c1,c2)
    open(dst,'wb').write(r); print(dst,'ok')
