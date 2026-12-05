"""Black/Matrix (Saturn) FMV tool.

The cutscenes are 20 AVI files (Duck TrueMotion 1 video, 8-bit PCM audio) stored
in Track 2 (MODE2/2352, form-1 sectors).

  python bm_movies.py extract "<Track 2 .bin>" <outdir>
      -> outdir/avi/mNN_<sector>.avi   original files, byte-exact
         outdir/wav/mNN_<sector>.wav   16 kHz mono, ready for Whisper / Subtitle Edit
         outdir/mp4/mNN_<sector>.mp4   2x scaled H.264 preview      (needs ffmpeg on PATH)

  python bm_movies.py preview <movie.avi> <subs.srt> <out.mp4>
      -> burns the .srt into an MP4 so you can check timing/wording.   (needs ffmpeg)

Re-inserting subtitled video into the disc needs a TrueMotion 1 *encoder*,
which ffmpeg does not have; see README.
"""
import os, struct, subprocess, sys, shutil


def track2_files(path):
    data = bytearray()
    with open(path, 'rb') as f:
        while True:
            s = f.read(2352)
            if len(s) < 2352:
                break
            data += s[24:24 + 2048]          # MODE2 form-1 user data
    out, i = [], 0
    while True:
        i = data.find(b'RIFF', i)
        if i < 0:
            return out
        size = struct.unpack('<I', data[i + 4:i + 8])[0]
        if data[i + 8:i + 12] == b'AVI ':
            out.append((i // 2048, bytes(data[i:i + 8 + size])))
            i += 8 + size
        else:
            i += 4


def extract(bin_path, outdir):
    ff = shutil.which('ffmpeg')
    for sub in ('avi', 'wav', 'mp4'):
        os.makedirs(os.path.join(outdir, sub), exist_ok=True)
    for n, (sector, blob) in enumerate(track2_files(bin_path)):
        name = 'm%02d_%d' % (n, sector)
        avi = os.path.join(outdir, 'avi', name + '.avi')
        open(avi, 'wb').write(blob)
        print(name, len(blob))
        if not ff:
            continue
        subprocess.run([ff, '-v', 'error', '-y', '-i', avi, '-vn', '-ac', '1', '-ar', '16000',
                        os.path.join(outdir, 'wav', name + '.wav')])
        subprocess.run([ff, '-v', 'error', '-y', '-i', avi, '-vf', 'scale=iw*2:ih*2:flags=neighbor',
                        '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-c:a', 'aac',
                        os.path.join(outdir, 'mp4', name + '.mp4')])
    if not ff:
        print('ffmpeg not found: only the .avi files were written')


def preview(avi, srt, out):
    srt_esc = os.path.abspath(srt).replace('\\', '/').replace(':', '\\:')
    vf = "scale=iw*2:ih*2:flags=neighbor,subtitles='%s':force_style='FontSize=16,Outline=2'" % srt_esc
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', avi, '-vf', vf, '-c:v', 'libx264',
                    '-crf', '20', '-preset', 'veryfast', '-c:a', 'aac', out], check=True)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'extract':
        extract(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[1] == 'preview':
        preview(*sys.argv[2:])
    else:
        print(__doc__)
