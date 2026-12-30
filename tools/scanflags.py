import re,glob
# flag-dependent SM83 code whose Z80 behaviour differs; prints sites to review by hand
def strip(l):
    if '"' not in l and "'" not in l: l=re.sub(r';.*','',l)
    return l.strip()
rot=[];af=[];odd=[]
SET=re.compile(r'(and|or|xor|cp|add|sub|inc ([abcdehl]$|\[)|dec ([abcdehl]$|\[)|bit|sla|srl|sra|swap|daa|ret$|jp |jr |call|adc|sbc|rl |rr |rlc |rrc |pop af)')
for f in glob.glob('**/*.asm',recursive=True):
    L=[strip(x) for x in open(f)]
    for i,l in enumerate(L):
        if l=='pop af' or re.match(r'pop (bc|de|hl)$',l):
            want=r'push (bc|de|hl)' if l=='pop af' else 'push af'
            for j in range(i-1,max(-1,i-4),-1):
                if re.match(want,L[j]): af.append((f,i+1,L[j:i+4])); break
                if L[j].startswith(('push','pop')): break
        if re.match(r'(rlca|rrca|rla|rra|swap .*)$',l):
            for m in L[i+1:i+8]:
                if re.match(r'(jr|jp|call|ret) (z|nz)\b',m) or (l[0]=='s' and re.match(r'(jr|jp|call|ret) (c|nc)\b|adc|sbc|rl |rr |rla$|rra$|ccf',m)): rot.append((f,i+1,L[i:i+8])); break
                if SET.match(m): break
        if re.match(r'ld .*\[\$ff00.*\]|ldh? .*\[c\]|ldh? .*\\|add sp|ld hl, *sp|ld \[.*\], *sp',l) or re.search(r'::.*\b(ld|ldh)\b',l): odd.append((f,i+1,l))
for n,x in (('AF',af),('ROT',rot),('ODD',odd)):
    print('==',n,len(x)); [print(*y) for y in x]
