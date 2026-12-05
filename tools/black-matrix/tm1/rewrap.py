"""Re-wrap encoded frames from sub_X.avi into the original container (fixes indexes)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avirw
for mv in sys.argv[1:]:
    here = os.path.dirname(os.path.abspath(__file__))
    d = open(os.path.join(here, '..', 'mov', mv + '.avi'), 'rb').read()
    s = open(os.path.join(here, 'sub_%s.avi' % mv), 'rb').read()
    fr = avirw.video_frames(s)
    out = avirw.rewrite(d, {i: f for i, f in enumerate(fr)})
    open(os.path.join(here, 'sub_%s.avi' % mv), 'wb').write(out); print(mv, len(out))
