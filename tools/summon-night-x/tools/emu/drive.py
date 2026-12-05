"""Script the game in DeSmuME (headless) and take screenshots.

  python tools/emu/drive.py ROM STATE_IN|- STATE_OUT|- "commands"

STATE_IN '-' boots from power-on. Commands (space separated):
  A B X Y L R START SELECT UP DOWN LEFT RIGHT   press for 4 frames then release
  KEY:n          hold KEY for n frames (combos with +, e.g. DOWN+LEFT:60)
  w:n            wait n frames
  T:x,y          tap the touch screen at (x,y) (bottom-screen coordinates)
  mash:n         press A every 8 frames for n frames (skips dialogue)
  shot:FILE.png  screenshot (256x384, top screen above bottom screen)
  save:FILE.ds   savestate here
Runs with SDL_VIDEODRIVER=dummy / SDL_AUDIODRIVER=dummy set automatically.
"""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from desmume.emulator import DeSmuME
from desmume.controls import Keys, keymask

KEYS = {k[4:]: getattr(Keys, k) for k in dir(Keys) if k.startswith('KEY_')}


class Emu:
    def __init__(self, rom, state=None):
        self.e = DeSmuME(); self.e.open(rom); self.e.volume_set(0)
        if state and state != '-': self.e.savestate.load_file(state)

    def frames(self, n):
        for _ in range(n): self.e.cycle(with_joystick=False)

    def hold(self, keys, n):
        for k in keys: self.e.input.keypad_add_key(keymask(KEYS[k]))
        self.frames(n)
        for k in keys: self.e.input.keypad_rm_key(keymask(KEYS[k]))
        self.frames(2)

    def tap(self, x, y, n=6):
        self.e.input.touch_set_pos(x, y); self.frames(n); self.e.input.touch_release(); self.frames(2)

    def shot(self, path): self.e.screenshot().save(path)

    def save(self, path): self.e.savestate.save_file(path)

    def run(self, cmds):
        for c in cmds.split():
            if c.startswith('w:'): self.frames(int(c[2:]))
            elif c.startswith('T:'): x, y = map(int, c[2:].split(',')); self.tap(x, y)
            elif c.startswith('shot:'): self.shot(c[5:])
            elif c.startswith('save:'): self.save(c[5:])
            elif c.startswith('mash:'):
                for _ in range(int(c[5:]) // 8): self.hold(['A'], 3); self.frames(3)
            else:
                k, _, n = c.partition(':')
                self.hold(k.split('+'), int(n) if n else 4)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 4: print(__doc__); sys.exit()
    em = Emu(a[0], a[1]); em.run(a[3])
    if a[2] != '-': em.save(a[2])
