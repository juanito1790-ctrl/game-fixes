"""Burn subtitles (preview style) into the listed movies. Usage: python run_all.py m01_16607 m14_63525 ..."""
import sys, os, struct, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avirw, subburn, plain
SRT = '/mnt/user-data/outputs/bm_tools/movies_srt'
ALIGN = {'m01_16607': 'left'}   # intro: Japanese staff credits sit bottom-right
# per-cue overrides (1-based cue number): lift above the bottom-right credits while they are up
CUE_ALIGN = {'m01_16607': {2: 'left:42', 3: 'left:42', 5: 'left:42'}}
def burn(mv):
    src = '../mov/%s.avi' % mv; dst = 'sub_%s.avi' % mv
    if os.path.exists(dst): print(mv, 'already done', flush=True); return
    d = open(src, 'rb').read(); fps = 1e6 / struct.unpack('<I', d[0x20:0x24])[0]
    frames = avirw.video_frames(d); cues = subburn.parse_srt('%s/%s_EN.srt' % (SRT, mv))
    jobs = {}
    for i, f in enumerate(frames):
        if not f: continue
        for c, (a, b, text, it) in enumerate(cues, 1):
            if a <= i / fps < b:
                jobs[i] = (f, text, it, CUE_ALIGN.get(mv, {}).get(c, ALIGN.get(mv, 'center'))); break
    keys = sorted(jobs); t0 = time.time(); res = {}
    ck = 'ck_%s' % mv; os.makedirs(ck, exist_ok=True)
    for k in keys:
        p = os.path.join(ck, '%d.bin' % k)
        if os.path.exists(p): res[k] = open(p, 'rb').read()
    todo = [k for k in keys if k not in res]
    print('%s resume: %d cached, %d to do' % (mv, len(res), len(todo)), flush=True)
    with ProcessPoolExecutor(2) as ex:
        for n, (k, r) in enumerate(zip(todo, ex.map(plain.process, [jobs[k] for k in todo], chunksize=2))):
            res[k] = r
            tmp = os.path.join(ck, '%d.bin.tmp' % k)
            open(tmp, 'wb').write(r); os.replace(tmp, os.path.join(ck, '%d.bin' % k))
            if n % 50 == 0: print('%s %d/%d %.0fs' % (mv, n, len(todo), time.time() - t0), flush=True)
    out = avirw.rewrite(d, res)
    open(dst + '.tmp', 'wb').write(out); os.replace(dst + '.tmp', dst)
    print('%s done %d frames %.0fs size %d -> %d' % (mv, len(keys), time.time() - t0, len(d), len(out)), flush=True)
for mv in sys.argv[1:]: burn(mv)
