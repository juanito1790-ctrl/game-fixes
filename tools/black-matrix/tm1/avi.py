import struct
def chunks(path):
    d=open(path,'rb').read()
    i=d.find(b'movi')+4; out=[]
    while i+8<=len(d):
        cid=d[i:i+4]; sz=struct.unpack('<I',d[i+4:i+8])[0]
        if cid==b'LIST': i+=12; continue
        if cid==b'idx1': break
        out.append((cid,i,sz)); i+=8+sz+(sz&1)
    return d,out
def hdr(f):
    hs=((f[0]>>5)|(f[0]<<3))&0x7f
    h=bytes(f[i]^f[i+1] for i in range(1,hs))
    return dict(hs=hs,comp=h[0],delta=h[1],vec=h[2],ys=h[3]|h[4]<<8,xs=h[5]|h[6]<<8,ck=h[7]|h[8]<<8,ver=h[9],htype=h[10],flags=h[11],ctrl=h[12] if len(h)>12 else None)
