import sys,struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
KEY=bytes.fromhex('ab01b9d8e1622b08afbad84dbfc2a55d')
d=open(sys.argv[1],'rb').read()
o=0xf0c0; n=struct.unpack('>I',d[o+0xc:o+0x10])[0]; o+=0x80
for i in range(n):
    h=d[o:o+0x80]; size=struct.unpack('>I',h[4:8])[0]; name=h[0xb:0x4b].split(b'\0')[0].decode()
    iv=h[0x50:0x60]; L=(size+63)&~63
    c=Cipher(algorithms.AES(KEY),modes.CBC(iv)).decryptor(); p=c.update(d[o+0x80:o+0x80+L])+c.finalize()
    print(name,size)
    if name.startswith('EEP'): open(sys.argv[2],'wb').write(p[:2048])
    o+=0x80+L
