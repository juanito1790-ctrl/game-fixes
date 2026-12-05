"""Safe pixel editing of screen layouts (NSCR on NCGR), with the rules that the
shop-stripe bugs taught us. Read this before changing anything here.

WHY THE RULES EXIST
 1. Several screens share tiles. Editing a shared tile in place changes every screen that
    uses it, so an edit goes onto a copy unless every user wants the same change.
 2. In archives with several tile sheets (field menu SCR_FLD00001: sheets of 1024, 320 and
    192 tiles) the game loads the SMALLER sheets over the START of sheet 0 on some screens
    (in shops, field sheet 2 sits over tiles 0-191). So on sheet 0:
      - tiles below LOW (= size of the largest smaller sheet, 320 for the field file) are
        never used as targets for new content or for merging; and
      - an entry that pointed at a high tile is never re-pointed to a low tile.
    Breaking this is what striped the shop windows.
 3. A screen whose sheet is not certain (a multi-sheet archive, not paired, only using
    tile numbers that exist in the smaller sheets) is only merged when the two tiles are
    identical in every sheet.
 4. Tiles that no layout references may still be drawn by game code. New content only
    goes into tiles freed by merging duplicates, or (last resort) tiles that were blank and
    never referenced, at or above LOW.

  gfxedit.py verify ORIG.narc NEW.narc [--pair SI:GI ...]   check an edited archive
"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nitro import Archive, NCGR, Surface, nscr, nscr_set, tile_get, tile_set, flip


class NoSpace(Exception): pass


def low_reserved(ar, gi):
    gs = ar.idx(b'RGCN')
    if len(gs) < 2 or gi != gs[0]: return 0
    me = NCGR(ar.files[gi]).ntiles
    smaller = [NCGR(ar.files[x]).ntiles for x in gs if x != gi and NCGR(ar.files[x]).ntiles < me]
    return max(smaller) if smaller else 0


def sheet_of(ar, si):
    return ar.pairs.get(si, ar.idx(b'RGCN')[0])


def certain(ar, si, gi):
    """True if screen si surely uses sheet gi."""
    gs = ar.idx(b'RGCN')
    if len(gs) < 2 or si in ar.pairs: return True
    others = [NCGR(ar.files[x]).ntiles for x in gs if x != gi]
    w, h, ent = nscr(ar.files[si])
    return max(e & 0x3ff for e in ent) >= max(others)


class Editor:
    """Edits screens of one sheet (gi) of archive ar. Create it BEFORE any change to the
    archive: it snapshots the original references and contents."""

    def __init__(self, ar, gi=None, pi=None):
        self.ar = ar
        self.gi = ar.idx(b'RGCN')[0] if gi is None else gi
        self.pi = ar.idx(b'RLCN')[0] if pi is None else pi
        self.g = NCGR(ar.files[self.gi])
        self.LOW = low_reserved(ar, self.gi)
        self.screens = [si for si in ar.idx(b'RCSN') if sheet_of(ar, si) == self.gi]
        self.orig_refs = set()
        for si in ar.idx(b'RCSN'):
            self.orig_refs |= {e & 0x3ff for e in nscr(ar.files[si])[2]}
        self.orig_blank = {t for t in range(self.g.ntiles) if not any(self._px(t))}
        self.twins = set()            # screens edited identically at the same positions
        self.log = collections.Counter()

    # ---- helpers
    def _px(self, t): return tuple(tile_get(self.g, self.ar.files[self.gi], t))

    def users(self):
        u = collections.defaultdict(set)
        for si in self.screens:
            for k, e in enumerate(nscr(self.ar.files[si])[2]): u[e & 0x3ff].add((si, k))
        return u

    def surface(self, si): return Surface(self.ar, self.gi, self.pi, si)

    # ---- merging duplicates (frees tiles)
    def merge(self):
        ar, g, buf = self.ar, self.g, self.ar.files[self.gi]
        used = set()
        ents = {si: nscr(ar.files[si])[2] for si in self.screens}
        for e in ents.values(): used |= {x & 0x3ff for x in e}
        canon = {}; remap = {}
        for t in sorted(used, reverse=True):          # highest index is the kept copy
            if t >= g.ntiles: continue
            px = self._px(t)
            if px in canon:
                c, f = canon[px]
                if not (t >= self.LOW and c < self.LOW): remap[t] = (c, f)
                continue
            if t < self.LOW: continue                  # never a merge target
            for f in (0, 1, 2, 3): canon.setdefault(flip(px, f), (t, f))
        others = [(NCGR(ar.files[x]), ar.files[x]) for x in ar.idx(b'RGCN') if x != self.gi]
        def same_everywhere(t, c):
            return all(t < og.ntiles and c < og.ntiles and tile_get(og, ob, t) == tile_get(og, ob, c)
                       for og, ob in others)
        n = 0
        for si, ent in ents.items():
            sure = certain(ar, si, self.gi)
            for k, e in enumerate(ent):
                t = e & 0x3ff
                if t not in remap: continue
                c, f = remap[t]
                if not sure and (f or not same_everywhere(t, c)): continue
                nscr_set(ar.files[si], k, ((e & ~0x3ff) ^ (f << 10)) | c); n += 1
        self.log['merged entries'] += n
        return n

    # ---- allocation
    def _alloc(self, users):
        for t in range(max(1, self.LOW), self.g.ntiles):
            if t in self.orig_refs and not users.get(t): return t
        for t in range(max(1, self.LOW), self.g.ntiles):
            if t not in self.orig_refs and t in self.orig_blank and not users.get(t):
                self.log['blank tiles used'] += 1; return t
        return None

    def write(self, si, pixels, bank=None):
        """pixels: {(x, y): colour index} in screen coordinates. bank: force palette bank
        on the touched entries (only needed when text lands on a tile of another bank)."""
        ar, g, buf = self.ar, self.g, self.ar.files[self.gi]
        ent = nscr(ar.files[si])[2]; w = nscr(ar.files[si])[0] // 8
        per = collections.defaultdict(dict)
        for (x, y), v in pixels.items(): per[(y // 8) * w + x // 8][(x % 8, y % 8)] = v
        users = self.users(); merged_once = False
        for k, chg in per.items():
            e = ent[k]; t = e & 0x3ff; f = (e >> 10) & 3
            cur = list(flip(self._px(t), f))                 # as displayed
            for (lx, ly), v in chg.items(): cur[ly * 8 + lx] = v
            new_raw = flip(tuple(cur), f)                     # flips are self-inverse
            want_bank = bank if bank is not None else e >> 12
            if new_raw == self._px(t) and want_bank == e >> 12: continue
            others = {u for u in users[t] if u != (si, k)
                      and not (u[0] in self.twins and u[1] == k and nscr(ar.files[u[0]])[2][k] == e)}
            if not others and t != 0:
                tile_set(g, buf, t, list(new_raw)); nt, nf = t, 0
            else:
                hit = None
                for c in range(max(1, self.LOW), g.ntiles):   # reuse an identical tile
                    if users.get(c):
                        p = self._px(c)
                        for ff in (0, 1, 2, 3):
                            if flip(p, ff) == new_raw: hit = (c, ff); break
                    if hit: break
                if hit: nt, nf = hit
                else:
                    nt = self._alloc(users)
                    if nt is None and not merged_once:
                        self.merge(); merged_once = True; users = self.users(); nt = self._alloc(users)
                    if nt is None: raise NoSpace(f'screen {si}: no free tile (sheet {self.gi}, LOW {self.LOW})')
                    tile_set(g, buf, nt, list(new_raw)); nf = 0; self.log['new tiles'] += 1
            ne = (want_bank << 12) | (((f ^ nf) & 3) << 10) | nt
            nscr_set(ar.files[si], k, ne); ent[k] = ne
            users[t].discard((si, k)); users[nt].add((si, k))


# ------------------------------------------------------------------ verification
def verify(orig, new, pairs=None):
    """Check an edited archive against its original. Returns a list of problems."""
    probs = []
    for a in (orig, new): a.pairs.update(pairs or {})
    for gi in orig.idx(b'RGCN'):
        go = NCGR(orig.files[gi]); LOW = low_reserved(orig, gi)
        refs = set()
        for si in orig.idx(b'RCSN'): refs |= {e & 0x3ff for e in nscr(orig.files[si])[2]}
        for t in range(go.ntiles):
            a = tile_get(go, orig.files[gi], t); b = tile_get(go, new.files[gi], t)
            if a != b and t not in refs and any(a):
                probs.append(f'sheet {gi}: tile {t} was unreferenced (maybe code-drawn) and changed')
        if LOW:
            for si in orig.idx(b'RCSN'):
                if sheet_of(orig, si) != gi: continue
                eo = nscr(orig.files[si])[2]; en = nscr(new.files[si])[2]
                for k, (x, y) in enumerate(zip(eo, en)):
                    if (x & 0x3ff) >= LOW and (y & 0x3ff) < LOW and y != x:
                        probs.append(f'screen {si} entry {k}: moved from tile {x & 0x3ff} to low tile {y & 0x3ff} (<{LOW})')
            for si in orig.idx(b'RCSN'):
                if sheet_of(orig, si) == gi and not certain(orig, si, gi) and orig.files[si] != new.files[si]:
                    probs.append(f'screen {si}: sheet uncertain but layout changed - check it uses sheet {gi}')
    return probs


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    if a[0] == 'verify':
        pairs = {}
        if '--pair' in a:
            for p in a[a.index('--pair') + 1:]:
                s, g = p.split(':'); pairs[int(s)] = int(g)
        P = verify(Archive.load(a[1]), Archive.load(a[2]), pairs)
        print('\n'.join(P) if P else 'OK: no rule violations')
