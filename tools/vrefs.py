import re,glob
# every reference to a VRAM label, with the following lines up to the call that consumes it
pat=re.compile(r'\bv(Chars\d|BGMap\d|Sprites|NPCSprites2?|Font|Tileset|FrontPic|BackPic|TitleLogo2?|[A-Z]\w+)\b')
for f in sorted(glob.glob('**/*.asm',recursive=True)):
    if f.startswith(('ram/','constants/','macros/','vc/')): continue
    L=open(f).read().split('\n')
    for i,l in enumerate(L):
        c=l.split(';')[0]
        if pat.search(c) or re.search(r'bgcoord',c):
            out=[]
            for m in L[max(0,i-3):i+8]:
                m=m.split(';')[0].strip()
                if m: out.append(m)
            print(f'{f}:{i+1}: '+' | '.join(out))
