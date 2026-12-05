"""English text -> Black/Matrix glyph words using 2-chars-per-tile (DTE) font."""
import re, textwrap, json
LINE_CHARS = 32          # 16 tiles per line (box auto-wraps at 16)
RESERVED = set(range(0xBA, 0xBF)) | set(range(0xCA, 0xCF)) | set(range(0x11B, 0x11F)) | set(range(0x12B, 0x12F))
SLOTS = [g for g in range(0x70, 0x800) if g not in RESERVED]
KEEP = {'【': 0x08, '】': 0x1E}      # original full-width glyphs kept
VAR = {'[F100]': 0xF100, '[F101]': 0xF101}

def norm(s):
    for a, b in (('…', '...'), ('’', "'"), ('‘', "'"), ('“', '"'), ('”', '"'), ('—', '-'), ('–', '-'), ('★', '*'), ('○', 'o'), ('▼', 'v'), ('×', 'x'), ('△', '^'), ('■', '#'), ('é', 'e')):
        s = s.replace(a, b)
    return s

def ascii_only(s):
    return ''.join(c if ord(c) < 128 else '?' for c in s)

def wrap(en, width=LINE_CHARS):
    """Return (tag, [lines]) for a dialogue message."""
    en = norm(en)
    parts = en.split('\\n')
    tag = None
    if parts[0].startswith('【') and parts[0].endswith('】'):
        tag = ascii_only(parts[0][1:-1]); parts = parts[1:]
    body = ascii_only(' '.join(p.strip() for p in parts if p.strip()))
    # keep variables as single tokens for wrapping (approx 6 chars wide)
    lines = textwrap.wrap(body, width, break_long_words=True, break_on_hyphens=False) if body else []
    return tag, lines

def segments(s):
    return [x for x in re.split(r'(\[F10[01]\])', s) if x]

def pairs_of(s):
    out = []
    for seg in segments(s):
        if seg in VAR: continue
        for i in range(0, len(seg), 2):
            out.append(seg[i:i+2].ljust(2))
    return out

class Table:
    def __init__(self, pair2code):
        self.p = pair2code
    @classmethod
    def build(cls, strings, extra_chars=''):
        from collections import Counter
        c = Counter()
        chars = set(extra_chars)
        for s in strings:
            c.update(pairs_of(s)); chars.update(norm(s))
        chars.discard('\n')
        needed = [p for p, _ in c.most_common()]
        for ch in sorted(chars):
            if (ch + ' ') not in needed: needed.append(ch + ' ')
            if (' ' + ch) not in needed: needed.append(' ' + ch)
        # filler: common lowercase pairs for future edits
        lc = 'etaoinshrdlucmfwypvbgk'
        for a in lc + ' .,!?\'"-':
            for b in lc + ' .,!?\'"-':
                if a + b not in needed: needed.append(a + b)
        if len(needed) > len(SLOTS):
            needed = needed[:len(SLOTS)]
        return cls({p: SLOTS[i] for i, p in enumerate(needed)})
    def save(self, path):
        json.dump({'%04X' % v: k for k, v in self.p.items()}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    @classmethod
    def load(cls, path):
        d = json.load(open(path, encoding='utf-8'))
        return cls({v: int(k, 16) for k, v in d.items()})
    def enc_line(self, s):
        w = []
        for seg in segments(norm(s)):
            if seg in VAR: w.append(VAR[seg]); continue
            i = 0
            while i < len(seg):
                p = seg[i:i+2].ljust(2)
                if p in self.p:
                    w.append(self.p[p]); i += 2
                else:
                    q = seg[i] + ' '
                    w.append(self.p.get(q, self.p.get('? '))); i += 1
        return w
    def enc_msg(self, en):
        tag, lines = wrap(en)
        w = []
        if tag is not None:
            w.append(KEEP['【'])
            w += self.enc_line(tag)
            w.append(KEEP['】'])
            if lines: w.append(0xF000)
        for k, l in enumerate(lines):
            if k: w.append(0xF000)
            w += self.enc_line(l)
        return w, tag, lines
