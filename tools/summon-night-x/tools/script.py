"""Script dump / edit for Summon Night X.

  script.py dump OUT.tsv            JP + current English side by side, with overflow flags
  script.py apply EDITS.tsv         apply edits into work/files (rebuild the ROM afterwards)
  script.py find "text"             search English (and Japanese) for a substring

EDITS.tsv columns (header row required): file, block, line, english[, wrap]
  file    short name as in the dump (e.g. FieldEventText.dpk) or full ROM path
  english plain text: ' / ' newline, {20} page break, {XX} other control codes
  wrap    dialogue (default for event/shop text), desc, quest, or none

Sources: Japanese from rom/jp.nds; English from work/files if the file was changed,
otherwise from rom/target.nds (the current release).
"""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import romfs, text as T, font as F

WORK = os.path.join(ROOT, 'work', 'files')
DIALOGUE_FILES = ('FieldEventText.dpk', 'ConfidenceDataText.dpk', 'ShopInf.dtx')
DESC_FILES = ('ItemData.dtx', 'SkillDataBTL.dtx', 'SkillDataFLD.dtx')

_roms = {}
def rom(name):
    if name not in _roms: _roms[name] = romfs.load(os.path.join(ROOT, 'rom', name))
    return _roms[name]


def script_files():
    r = rom('target.nds'); out = []
    for n in romfs.names(r):
        if not n.endswith(('.dtx', '.dpk')): continue
        try:
            blocks = T.read_file(n, bytes(romfs.get(r, n)))
            if any(t['strings'] for _, t in blocks) and n != 'data/FontPack.dpk': out.append(n)
        except Exception: pass
    return out


def current_bytes(path):
    w = os.path.join(WORK, path)
    return open(w, 'rb').read() if os.path.exists(w) else bytes(romfs.get(rom('target.nds'), path))


def box_for(path, s=''):
    b = path.split('/')[-1]
    if '★' in s and b in DIALOGUE_FILES: return F.QUEST
    if b in DIALOGUE_FILES: return F.DIALOGUE
    if b in DESC_FILES: return F.DESCRIPTION
    return None


def resolve(name):
    if '/' in name: return name
    for p in script_files():
        if p.split('/')[-1] == name: return p
    raise KeyError(name)


def dump(out):
    jp = rom('jp.nds'); n = 0
    with open(out, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter='\t')
        w.writerow(['file', 'block', 'line', 'japanese', 'english', 'overflow'])
        for path in script_files():
            try: jb = dict(T.read_file(path, bytes(romfs.get(jp, path))))
            except Exception: jb = {}
            for bid, t in T.read_file(path, current_bytes(path)):
                js = jb.get(bid, {'strings': []})['strings']
                for i, s in enumerate(t['strings']):
                    en = T.decode(s); ja = T.decode(js[i], english=False) if i < len(js) else ''
                    flag = ''; box = box_for(path, en)
                    if box and en and en != ja:
                        bad = F.check(en, box)
                        if bad: flag = '; '.join(str(x) for x in bad)
                    w.writerow([path.split('/')[-1], bid, i, ja, en, flag]); n += 1
    print(f'{out}: {n} lines')


def apply(edits_path):
    rows = list(csv.DictReader(open(edits_path, encoding='utf-8-sig'), delimiter='\t'))
    by_file = {}
    for r in rows: by_file.setdefault(resolve(r['file']), []).append(r)
    for path, rs in by_file.items():
        blocks = T.read_file(path, current_bytes(path)); idx = {bid: t for bid, t in blocks}
        for r in rs:
            s = r['english']; mode = (r.get('wrap') or '').strip().lower()
            box = {'dialogue': F.DIALOGUE, 'desc': F.DESCRIPTION, 'quest': F.QUEST, 'none': None}.get(mode, box_for(path, s))
            if box:
                s, probs = F.wrap(s, box)
                if probs: print(f'  WARNING {path.split("/")[-1]} {r["block"]}:{r["line"]} still overflows: {probs}')
            idx[int(r['block'])]['strings'][int(r['line'])] = T.encode(s)
            print(f'  {path.split("/")[-1]} {r["block"]}:{r["line"]} -> {s}')
        out = os.path.join(WORK, path); os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'wb').write(T.write_file(path, blocks))
    print(f'applied {len(rows)} edits to {len(by_file)} files; now run: python tools/build.py')


def find(q):
    jp = rom('jp.nds')
    for path in script_files():
        try: jb = dict(T.read_file(path, bytes(romfs.get(jp, path))))
        except Exception: jb = {}
        for bid, t in T.read_file(path, current_bytes(path)):
            for i, s in enumerate(t['strings']):
                en = T.decode(s)
                js = jb.get(bid, {'strings': []})['strings']
                ja = T.decode(js[i], english=False) if i < len(js) else ''
                if q.lower() in en.lower() or q in ja:
                    print(f'{path.split("/")[-1]}\t{bid}\t{i}\t{ja}\t{en}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == 'dump': dump(a[1])
    elif a[0] == 'apply': apply(a[1])
    elif a[0] == 'find': find(a[1])
