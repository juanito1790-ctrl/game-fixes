"""Burn .srt subtitles into a Black/Matrix TrueMotion 1 AVI.

python subburn.py in.avi subs.srt out.avi
Only frames that show a subtitle are touched; in those, only the rows from the subtitle
band down are re-encoded (tm1band), so everything above stays bit-identical.
"""
import os, re, struct, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import avirw
TM1 = os.path.join(HERE, 'tm1beam')
DISP_W = 288
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
FONT_I = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-BoldOblique.ttf'
SIZE = 11; LINE_H = 12

def parse_srt(path):
    cues = []
    for block in re.split(r'\n\s*\n', open(path, encoding='utf-8-sig').read().strip()):
        lines = block.strip().splitlines()
        if len(lines) < 3: continue
        m = re.match(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)', lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        a = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000; b = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        text = lines[2:]
        italic = all(re.match(r'^\s*<i>.*</i>\s*$', t) for t in text) or (text[0].startswith('<i>') and text[-1].endswith('</i>'))
        text = [re.sub(r'</?i>', '', t) for t in text]
        cues.append((a, b, text, italic))
    return cues

def header(f):
    hs = ((f[0] >> 5) | (f[0] << 3)) & 0x7f
    h = bytes(f[i] ^ f[i+1] for i in range(1, hs))
    return hs, h[5] | h[6] << 8, h[3] | h[4] << 8

BAND_RGB = 5   # 5-bit level of the subtitle strip (kept off 0 so deltas cannot wrap)

def band_target(text, italic, W, H):
    """Subtitle strip as RGB555 rows R..H-1 (frame independent). Rows R..R+3 are plain."""
    font = ImageFont.truetype(FONT_I if italic else FONT, SIZE)
    n = len(text); T = H - 3 - n * LINE_H; R = max(0, T - 12)
    lvl = BAND_RGB * 255 // 31
    canvas = Image.new('RGB', (DISP_W, H - R), (lvl, lvl, lvl))
    d = ImageDraw.Draw(canvas)
    for i, t in enumerate(text):
        w = font.getlength(t); x = (DISP_W - w) / 2; y = T - R + i * LINE_H - 1
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            d.text((x + dx, y + dy), t, font=font, fill=(0, 0, 0))
        d.text((x, y), t, font=font, fill=(225, 225, 225))
    if W != DISP_W:
        canvas = canvas.resize((W, H - R), Image.LANCZOS)
    rgb = np.array(canvas)
    r, g, b = [np.clip((rgb[..., i].astype(np.uint16) * 31 + 127) // 255, 5, 26) for i in range(3)]
    band = ((r << 10) | (g << 5) | b).astype('<u2')
    band[:10] = (BAND_RGB << 10) | (BAND_RGB << 5) | BAND_RGB
    return band, R

def rgb555_to_rgb(px, W, H):
    px = px.reshape(H, W)
    return (np.stack([(px >> 10) & 31, (px >> 5) & 31, px & 31], 2) * 255 // 31).astype(np.uint8)

def rgb_to_rgb555(rgb, lo=None, row=0):
    r, g, b = [(rgb[..., i].astype(np.uint16) * 31 + 127) // 255 for i in range(3)]
    if lo is not None:   # keep the re-encoded band away from 0/31 so deltas cannot wrap
        r[row:], g[row:], b[row:] = [np.clip(c[row:], 2, 29) for c in (r, g, b)]
    return ((r << 10) | (g << 5) | b).astype('<u2')

CACHE = None

def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout

def process(args):
    frame, text, italic = args
    hs, W, H = header(frame)
    band, R = band_target(text, italic, W, H)
    key = '%d_%d_%s' % (W, H, __import__('hashlib').md5(('|'.join(text) + str(italic)).encode()).hexdigest()[:12])
    with tempfile.TemporaryDirectory() as td:
        s = os.path.join(td, 's.bin'); o = os.path.join(td, 'o.raw'); t = os.path.join(td, 't.raw'); n = os.path.join(td, 'n.bin')
        open(s, 'wb').write(frame[hs:])
        run([TM1, 'dec', str(W), str(H), s, o])
        img = np.fromfile(o, '<u2').reshape(H, W)
        above = img[R - 1].copy() if R > 0 else band[0].copy()
        img[R:] = band.reshape(H - R, W)
        # fade the picture into the strip over the first transition rows (smaller steps to encode)
        fa = np.stack([above & 31, (above >> 5) & 31, (above >> 10) & 31], 1).astype(float)
        for q, alpha in enumerate((0.55, 0.3, 0.15, 0.05)):
            v = np.clip(np.rint(fa * alpha + BAND_RGB * (1 - alpha)), 0, 31).astype('<u2')
            img[R + q] = v[:, 0] | (v[:, 1] << 5) | (v[:, 2] << 10)
        img.tofile(t)
        for nr in (7, 9):          # 6 or 8 converging rows + 1 sync row ending in the canonical state
            g, j, esc, maxd = map(int, run([TM1, 'trans', str(W), str(H), s, t, str(R), str(nr), n, '0']).split())
            exact = maxd <= 5 and g < 0 and esc == 1
            if exact: break
        if g < 0: j = 0
        if not exact:      # could not land on the strip: encode everything below R
            run([TM1, 'enc', str(W), str(H), s, t, str(R), n, '2'])
            return frame[:hs] + open(n, 'rb').read()
        head = open(n, 'rb').read()
        cfile = os.path.join(CACHE, '%s_%d_%d_%d_%d.bin' % (key, R + nr, g, j, esc))
        if not os.path.exists(cfile):
            tmp = cfile + '.%d' % os.getpid()
            run([TM1, 'tail', str(W), str(H), t, str(R + nr), str(g), str(j), str(esc), tmp, '2'])
            os.replace(tmp, cfile)
        return frame[:hs] + head + open(cfile, 'rb').read()

def main(src, srt, dst):
    global CACHE
    CACHE = tempfile.mkdtemp(prefix='tm1cache_')
    d = open(src, 'rb').read()
    usec = struct.unpack('<I', d[0x20:0x24])[0]; fps = 1e6 / usec
    frames = avirw.video_frames(d)
    cues = parse_srt(srt)
    jobs = {}
    last = None
    for i, f in enumerate(frames):
        if not f: continue
        t = i / fps
        for a, b, text, italic in cues:
            if a <= t < b:
                jobs[i] = (f, text, italic); break
    print('%s: %d frames, %.3f fps, %d to subtitle' % (os.path.basename(src), len(frames), fps, len(jobs)))
    keys = sorted(jobs)
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(process, [jobs[k] for k in keys], chunksize=4))
    out = avirw.rewrite(d, dict(zip(keys, res)))
    open(dst, 'wb').write(out)
    print('  size %d -> %d (+%.1f%%)' % (len(d), len(out), 100.0 * (len(out) - len(d)) / len(d)))

if __name__ == '__main__':
    main(*sys.argv[1:4])
