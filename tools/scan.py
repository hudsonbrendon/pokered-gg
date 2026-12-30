import re,pathlib,collections
R=pathlib.Path('ref/pokered'); reg=collections.defaultdict(collections.Counter); v=collections.defaultdict(collections.Counter); odd=collections.Counter(); oddf=collections.defaultdict(collections.Counter)
for f in sorted(R.rglob('*.asm')):
    n=str(f.relative_to(R))
    if n.startswith(('vc/','constants/')): continue
    for i,l in enumerate(f.read_text().split('\n'),1):
        c=l.split(';')[0]
        for m in re.findall(r'\b(r[A-Z][A-Z0-9_]*)\b',c): reg[m][n]+=1
        for m in re.findall(r'\b(v[A-Z][A-Za-z0-9]+|hlbgcoord|debgcoord|bcbgcoord|STARTOF\(VRAM\))',c): v[m][n]+=1
        s=c.strip()
        for k,p in {'ldh [c]':r'ldh?\s+\[c\]|ldh?\s+a, \[c\]','add sp':r'add\s+sp','ld hl,sp':r'ld\s+hl, sp','ld [],sp':r'ld\s+\[.*\], sp','stop':r'^stop','swap':r'^swap','daa':r'^daa','halt':r'^halt','ldh':r'^ldh','hli/hld':r'\[hl[+-id]\]','reti':r'^reti','rst':r'^rst','di/ei':r'^(di|ei)$','cp ff-ish const FF00':r'\$ff[0-9a-f]{2}\b'}.items():
            if re.search(p,s): odd[k]+=1; oddf[k][n]+=1
print('REGS'); 
for k,c in sorted(reg.items(),key=lambda x:-sum(x[1].values())): print(k,sum(c.values()),dict(c.most_common(9)))
print('VRAM')
for k,c in sorted(v.items(),key=lambda x:-sum(x[1].values())): print(k,sum(c.values()),dict(c.most_common(14)))
print('INS',dict(odd))
for k in ('ldh [c]','add sp','ld hl,sp','ld [],sp','stop','daa','halt','di/ei','rst','cp ff-ish const FF00'): print(k,dict(oddf[k]))
