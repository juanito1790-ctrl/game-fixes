"""Raw MODE1/2352 image helpers: read user data, write user data with EDC/ECC regeneration, ISO9660 lookup."""
import struct
SECT = 2352
_f = [0]*256; _b = [0]*256; _edc = [0]*256
for i in range(256):
    j = ((i << 1) ^ (0x11D if i & 0x80 else 0)) & 0xFF
    _f[i] = j; _b[i ^ j] = i
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    _edc[i] = e

def _edc_calc(buf):
    edc = 0
    for x in buf:
        edc = (edc >> 8) ^ _edc[(edc ^ x) & 0xFF]
    return edc

def _ecc_block(s, base, major_count, minor_count, major_mult, minor_inc, dest):
    size = major_count * minor_count
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = b = 0
        for _ in range(minor_count):
            t = s[base + index]
            index += minor_inc
            if index >= size: index -= size
            a ^= t; b ^= t; a = _f[a]
        a = _b[_f[a] ^ b]
        s[dest + major] = a
        s[dest + major + major_count] = a ^ b

def fix_sector(s):
    """s: bytearray(2352) MODE1 sector; recompute EDC + ECC in place."""
    struct.pack_into('<I', s, 0x810, _edc_calc(s[0:0x810]))
    s[0x814:0x81C] = bytes(8)
    _ecc_block(s, 0xC, 86, 24, 2, 86, 0x81C)
    _ecc_block(s, 0xC, 52, 43, 86, 88, 0x8C8)

class Image:
    def __init__(self, path):
        self.path = path
        self.data = bytearray(open(path, 'rb').read())
    def read(self, lba, n):
        return b''.join(bytes(self.data[(lba+i)*SECT+16:(lba+i)*SECT+16+2048]) for i in range(n))
    def write(self, lba, payload):
        n = (len(payload) + 2047) // 2048
        payload = payload + bytes(n*2048 - len(payload))
        for i in range(n):
            o = (lba+i)*SECT
            s = self.data[o:o+SECT]
            s[16:16+2048] = payload[i*2048:(i+1)*2048]
            fix_sector(s)
            self.data[o:o+SECT] = s
    def find(self, name):
        pvd = self.read(16, 1)
        lba, size = struct.unpack('<I', pvd[158:162])[0], struct.unpack('<I', pvd[166:170])[0]
        dirdata = self.read(lba, (size+2047)//2048)
        i = 0
        while i < len(dirdata):
            L = dirdata[i]
            if L == 0:
                i = (i//2048+1)*2048; continue
            flba = struct.unpack('<I', dirdata[i+2:i+6])[0]
            fsz = struct.unpack('<I', dirdata[i+10:i+14])[0]
            nl = dirdata[i+32]
            fname = dirdata[i+33:i+33+nl].decode('ascii','replace').split(';')[0]
            if fname.upper() == name.upper():
                return flba, fsz
            i += L
        raise KeyError(name)
    def save(self, path):
        open(path, 'wb').write(self.data)

SYNC = b'\x00' + b'\xff' * 10 + b'\x00'
def _bcd(n): return ((n // 10) << 4) | (n % 10)
def mode2_form1(lba, subheader, data):
    """Build a MODE2 Form 1 raw sector for absolute LBA (MSF = LBA + 150)."""
    s = bytearray(SECT); s[0:12] = SYNC
    f = lba + 150
    s[12:16] = bytes([_bcd(f // 4500), _bcd((f // 75) % 60), _bcd(f % 75), 2])
    s[16:24] = subheader; s[24:24 + 2048] = data
    struct.pack_into('<I', s, 2072, _edc_calc(s[16:2072]))
    hdr = bytes(s[12:16]); s[12:16] = bytes(4)
    _ecc_block(s, 0xC, 86, 24, 2, 86, 0x81C)
    _ecc_block(s, 0xC, 52, 43, 86, 88, 0x8C8)
    s[12:16] = hdr
    return bytes(s)
