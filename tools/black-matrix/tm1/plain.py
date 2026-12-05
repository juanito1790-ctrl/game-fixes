"""Preview-style overlay: white text, black outline, drawn directly on the picture."""
import sys, os, subprocess, tempfile, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subburn
os.environ.setdefault("TM1CHW", "3"); os.environ.setdefault("TM1ESCK", "6")
from PIL import Image, ImageDraw, ImageFont
def overlay(rgb, text, italic, W, H, align='center'):
    if os.environ.get('TM1OLDTEXT'): return overlay_old(rgb, text, italic, W, H, align)
    """Composite at the frame's own width: text alpha is rendered at display width (288) and
    box-filtered down, the outline is a dilation at native resolution, and the picture itself is
    never resampled (the old path blurred/ringed the background on 192-wide frames)."""
    from PIL import ImageFilter
    font = ImageFont.truetype(subburn.FONT_I if italic else subburn.FONT, subburn.SIZE)
    lift = 0
    if ':' in align: align, lift = align.split(':'); lift = int(lift)
    n = len(text); top = H - 4 - lift - n * subburn.LINE_H
    m = Image.new('L', (subburn.DISP_W, H), 0); d = ImageDraw.Draw(m)
    for i, t in enumerate(text):
        w = font.getlength(t); x = 8 if align == 'left' else (subburn.DISP_W - w) / 2; y = top + i * subburn.LINE_H - 1
        d.text((x, y), t, font=font, fill=255)
    if W != subburn.DISP_W: m = m.resize((W, H), Image.BOX)
    af = np.array(m).astype(float) / 255
    lo_, hi_ = [float(v) for v in os.environ.get('TM1FIRM', '0 1').split()]
    af = np.clip((af - lo_) / (hi_ - lo_), 0, 1)               # firm up the strokes after the downscale
    ao = np.array(Image.fromarray((af * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))).astype(float) / 255
    out = rgb.astype(float)
    out = out * (1 - ao[..., None]) + OUTLINE * ao[..., None]
    out = out * (1 - af[..., None]) + FILL * af[..., None]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), max(0, top - 2)
FILL = int(os.environ.get("TM1FILL", "235"))
def overlay_old(rgb, text, italic, W, H, align='center'):
    font = ImageFont.truetype(subburn.FONT_I if italic else subburn.FONT, subburn.SIZE)
    canvas = Image.fromarray(rgb).resize((subburn.DISP_W, H), Image.BICUBIC) if W != subburn.DISP_W else Image.fromarray(rgb)
    lift = 0
    if ':' in align: align, lift = align.split(':'); lift = int(lift)
    n = len(text); top = H - 4 - lift - n * subburn.LINE_H
    d = ImageDraw.Draw(canvas)
    for i, t in enumerate(text):
        w = font.getlength(t); x = 8 if align == 'left' else (subburn.DISP_W - w) / 2; y = top + i * subburn.LINE_H - 1
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy: d.text((x + dx, y + dy), t, font=font, fill=(OUTLINE,) * 3)
        d.text((x, y), t, font=font, fill=(235, 235, 235))
    if W != subburn.DISP_W: canvas = canvas.resize((W, H), Image.LANCZOS)
    return np.array(canvas), max(0, top - 2)
LO, HI = 0, 31
OUTLINE = int(os.environ.get("TM1OUTLINE", "32"))   # outline sits a few levels above 0 so colour errors near black can be undone (0 = streaks)
def chroma_fit(rgb555, row):
    """Make rows >= row representable: one chroma (B-G, R-G) per 2x2 block, luma per pixel."""
    H, W = rgb555.shape
    f = np.stack([rgb555 & 31, (rgb555 >> 5) & 31, (rgb555 >> 10) & 31], -1).astype(float)
    y0 = row - (row % 2)
    blk = f[y0:].reshape(-1, 2, W // 2, 2, 3) if (H - y0) % 2 == 0 else None
    if blk is None: return rgb555
    g = blk[..., 1:2]; cb = (blk[..., 0:1] - g).mean(axis=(1, 3), keepdims=True); cr = (blk[..., 2:3] - g).mean(axis=(1, 3), keepdims=True)
    lum = (blk[..., 0:1] + 2 * g + blk[..., 2:3]) / 4
    # rebuild B,G,R from per-pixel luma and per-block chroma: lum = (B+2G+R)/4 = G + (cb+cr)/4
    G = lum - (cb + cr) / 4; B = G + cb; R = G + cr
    out = np.concatenate([B, G, R], -1).reshape(H - y0, W, 3)
    out = np.clip(np.rint(out), LO, HI).astype(np.uint16)
    res = rgb555.copy()
    res[y0:] = out[..., 0] | (out[..., 1] << 5) | (out[..., 2] << 10)
    res[:row] = rgb555[:row]
    return res

def process(args):
    frame, text, italic = args[:3]
    align = args[3] if len(args) > 3 else 'center'
    hs, W, H = subburn.header(frame)
    with tempfile.TemporaryDirectory() as td:
        s, o, t, n = [os.path.join(td, x) for x in ('s.bin', 'o.raw', 't.raw', 'n.bin')]
        open(s, 'wb').write(frame[hs:])
        subburn.run([subburn.TM1, 'dec', str(W), str(H), s, o])
        rgb = subburn.rgb555_to_rgb(np.fromfile(o, '<u2'), W, H)
        new, row = overlay(rgb, text, italic, W, H, align)
        chroma_fit(subburn.rgb_to_rgb555(new, None, row), row).tofile(t)
        subburn.run([subburn.TM1, 'enc', str(W), str(H), s, t, str(row), n] + os.environ.get('TM1ARGS', '2 96 48').split())
        return frame[:hs] + open(n, 'rb').read()
