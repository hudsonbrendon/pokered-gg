#!/usr/bin/env python3
"""Generates gen/ (Z80 source) from ref/pokered (SM83 disassembly) plus src/ (the port).

1. copies every .asm/.inc of the disassembly;
2. applies src/edits.py (line edits) and src/patch/*.asm (whole routine replacements);
3. rewrites the few SM83 instructions that have no identical Z80 encoding.
RGBDS stays the assembler: every other SM83 opcode has the same byte on the Z80.
"""
import hashlib, re, sys, pathlib, importlib.util
ROOT = pathlib.Path(__file__).resolve().parent.parent
REF, GEN, SRC = ROOT/'ref/pokered', ROOT/'gen', ROOT/'src'

REGMEM = {'hl', 'bc', 'de', 'hli', 'hld', 'hl+', 'hl-', 'c'}

def split_comment(line):
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == '\\': continue
            if ch == q and line[i-1] != '\\': q = None
        elif ch in '"\'': q = ch
        elif ch == ';': return line[:i], line[i:]
    return line, ''

LABEL = re.compile(r'^(\s*(?:[A-Za-z_][\w{}:]*|\.[\w{}]+)?(?:\\@)?::?|\.[\w]+)(?=\s|$)')

def z80(op):
    """one SM83 instruction -> equivalent (list of) RGBASM statements, or None to keep it"""
    m = re.match(r'(\w+)\s*(.*)$', op)
    if not m: return None
    mn, args = m.group(1).lower(), m.group(2).strip()
    if mn in ('ld', 'ldh'):
        m = re.match(r'(?i)a\s*,\s*\[\s*(.+?)\s*\]$', args)
        if m:
            x = m.group(1); k = x.lower().replace(' ', '')
            if x == 'rLY': return 'db $db, VDP_VLINE :: sub GG_TOP - 1'
            if x == 'rDIV': return 'db $ed, $5f' # ld a, r
            if k in ('hli', 'hl+'): return 'ld a, [hl] :: inc hl'
            if k in ('hld', 'hl-'): return 'ld a, [hl] :: dec hl'
            if k in REGMEM and not (k == 'c'): return None
            if k == 'c' or k.startswith('$ff00'): raise ValueError('unsupported: '+op)
            return f'db $3a :: dw {x}'
        m = re.match(r'(?i)\[\s*(.+?)\s*\]\s*,\s*a$', args)
        if m:
            x = m.group(1); k = x.lower().replace(' ', '')
            if k in ('hli', 'hl+'): return 'ld [hl], a :: inc hl'
            if k in ('hld', 'hl-'): return 'ld [hl], a :: dec hl'
            if k in REGMEM and not (k == 'c'): return None
            if k == 'c' or k.startswith('$ff00'): raise ValueError('unsupported: '+op)
            return f'db $32 :: dw {x}'
        if mn == 'ldh' or re.match(r'(?i)hl\s*,\s*sp\b', args) or re.search(r'(?i),\s*sp$', args):
            raise ValueError('unsupported: '+op)
        return None
    if mn == 'swap':
        # last rotate is the CB form so Z reflects the result, as on the SM83 (carry differs)
        return 'rlca :: rlca :: rlca :: rlca' if args.lower() == 'a' else ' :: '.join([f'rlc {args}']*4)
    if mn == 'reti': return 'ei :: ret'
    if mn == 'stop': raise ValueError('unsupported: '+op)
    return None

def convert(text, name, longjr=()):
    out = []
    for n, line in enumerate(text.split('\n'), 1):
        code, com = split_comment(line)
        m = LABEL.match(code)
        head, body = (code[:m.end()], code[m.end():]) if m else ('', code)
        parts = [p.strip() for p in re.split(r'\s::\s', body)] if ' :: ' in body else [body.strip()]
        try: new = [z80(p) if p else None for p in parts]
        except ValueError as e: sys.exit(f'{name}:{n}: {e}')
        if any(new): body = '\t' + ' :: '.join(b or p for b, p in zip(new, parts)) + (' ' if com else '')
        if (name, n) in longjr: body = re.sub(r'\bjr\b', 'jp', body)
        out.append(head + body + com)
    return '\n'.join(out)

def sha(text): return hashlib.sha1(text.encode()).hexdigest()[:8]

def routine(text, name, label):
    """(start, end) from global label `label` to the next global label (or end of file); `*` is the whole file"""
    if label == '*': return 0, len(text)
    m = re.search(rf'^{re.escape(label)}::?.*$', text, re.M)
    if not m: sys.exit(f'patch: {label} not found in {name}')
    n = re.compile(r'^(?:[A-Za-z_]\w*::?|SECTION\b|INCLUDE\b|ENDSECTION\b)', re.M).search(text, m.end())
    return m.start(), n.start() if n else len(text)

def replace_routine(text, name, label, new):
    a, b = routine(text, name, label)
    return text[:a] + new.rstrip('\n') + '\n\n' + text[b:]

def expand(new, old='', orig={}):
    """`;= 3-9` stands for lines 3 to 9 of the code that is replaced, `;= file Label sha 3-9` for lines of another routine"""
    def lines(m):
        t = old
        if m[1]:
            a, b = routine(orig[m[1]], m[1], m[2]); t = orig[m[1]][a:b]
            if sha(t) != m[3]: sys.exit(f'{m[1]}: {m[2]} is not the version that this port was made for')
        return '\n'.join(t.split('\n')[int(m[4])-1:int(m[5] or m[4])])
    return re.sub(r'^;= (?:(\S+) (\S+) (\w+) )?(\d+)(?:-(\d+))?$', lines, new, flags=re.M)

def span(text, first, n, h):
    """the n lines of `text` that start with the line `first` and have the hash `h`"""
    L = text.splitlines(True)
    for i, l in enumerate(L):
        if l == first and sha(''.join(L[i:i+n])) == h: return ''.join(L[i:i+n])
    sys.exit(f'edit: {n} lines from {first!r} not found')

def load_edits():
    spec = importlib.util.spec_from_file_location('edits', SRC/'edits.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def main():
    ed = load_edits()
    files = {str(p.relative_to(REF)): p.read_text() for p in REF.rglob('*') if p.suffix in ('.asm', '.inc')}
    orig = dict(files)
    for p in sorted((SRC/'patch').glob('*.asm')):
        # blocks: ";@@ file Label [sha of the original]" ... until next ";@@"
        for blk in re.split(r'^;@@ ', p.read_text(), flags=re.M)[1:]:
            head, _, body = blk.partition('\n')
            f, label, *h = head.split()
            a, b = routine(files[f], f, label); old = files[f][a:b]
            if h and sha(old) != h[0]: sys.exit(f'{f}: {label} is not the version that this port was made for')
            body = expand(body, old)
            files[f] = body if label == '*' else replace_routine(files[f], f, label, body)
    for f, old, new, *cnt in ed.EDITS:
        want = cnt[0] if cnt else 1
        if not isinstance(old, str): old = span(files[f], *old); new = expand(new, old)
        got = files[f].count(old)
        if got != want: sys.exit(f'edit: {f}: {old!r} found {got}x, expected {want}')
        files[f] = files[f].replace(old, new)
    ed.transform(files)
    for p in (SRC/'gg').rglob('*.asm'): files['gg/'+str(p.relative_to(SRC/'gg'))] = expand(p.read_text(), orig=orig)
    lj = ROOT/'build/longjr.txt'
    longjr = {(a, int(b)) for a, b in (l.rsplit(':', 1) for l in lj.read_text().split())} if lj.exists() else set()
    for f, t in files.items():
        q = GEN/f; t = convert(t, f, longjr)
        if q.exists() and q.read_text() == t: continue
        q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t)

def selftest():
    T = {'\tldh a, [hFoo + 1] ; x': '\tdb $3a :: dw hFoo + 1 ; x', '\tld [hli], a': '\tld [hl], a :: inc hl',
         '.lp:\tld a, [wBar]': '.lp:\tdb $3a :: dw wBar', '\tld a, [de]': '\tld a, [de]', '\tswap b': '\trlc b :: rlc b :: rlc b :: rlc b',
         '\treti': '\tei :: ret', '\tld a, "@"': '\tld a, "@"', "\tcp ';'": "\tcp ';'", '\tld [hl], a': '\tld [hl], a',
         '\tldh [rBGP], a': '\tdb $32 :: dw rBGP', '\tld a, [wX + ((\\1) / 8)]': '\tdb $3a :: dw wX + ((\\1) / 8)'}
    for a, b in T.items(): assert convert(a, 't') == b, (a, convert(a, 't'), b)
    assert convert('\tjr nz, .x', 'f', {('f', 1)}) == '\tjp nz, .x'
    assert expand(';= 2-3\n\tnop\n;= 1', 'a\nb\nc') == 'b\nc\n\tnop\na'
    assert span('x\ny\nx\nz\n', 'x\n', 2, sha('x\nz\n')) == 'x\nz\n'
    assert replace_routine('A::\n\tnop\nB:\n\tret\n', 'f', 'A', 'A::\n\tret\n') == 'A::\n\tret\n\nB:\n\tret\n'

if __name__ == '__main__':
    selftest()
    if sys.argv[1:] != ['test']: main()
