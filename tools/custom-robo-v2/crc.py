import struct
def crc(rom, seed):
    M=0xffffffff
    t1=t2=t3=t4=t5=t6=seed
    def rol(v,n): n&=31; return ((v<<n)|(v>>(32-n)))&M if n else v
    for i in range(0x1000,0x101000,4):
        d=struct.unpack('>I',rom[i:i+4])[0]
        if (t6+d)&M < t6: t4=(t4+1)&M
        t6=(t6+d)&M; t3^=d
        r=rol(d,d&0x1f); t5=(t5+r)&M
        t2 = t2^r if t2>d else t2^(t6^d)
        t1=(t1+(t5^d))&M
    return (t6^t4^t3)&M, (t5^t2^t1)&M
