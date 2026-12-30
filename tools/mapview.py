#!/usr/bin/env python3
"""Draws whole maps with the colours of src/colors.py, without an emulator.
tools/mapview.py out.png [-i] [-t TOWN] Map...   -i prints tile ids; a lower case name draws the tileset's blocks"""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tools')]
import colors
from emu import png
REF = ROOT/'ref/pokered'
FONT = '757 262 717 717 551 747 447 711 757 751 757 656 744 653 744 744'.split()
FONT = {f'{i:X}': r for i, r in enumerate(['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','75755','65656','74447','65556','74747','74744'])}
GFX = {'dojo': 'gym', 'mart': 'pokecenter', 'forestgate': 'gate', 'museum': 'gate', 'redshouse1': 'reds_house', 'redshouse2': 'reds_house', 'shipport': 'ship_port'}

def rgb(c): return bytes(v*255//31 for v in c)

def draw(name, town, ids, scale):
    if name.islower(): ts, w, blk = name, 16, None
    else:
        h = (REF/f'data/maps/headers/{name}.asm').read_text()
        const, ts = re.search(r'map_header \w+, (\w+), (\w+)', h).groups()
        w = int(re.search(rf'map_const {const},\s*(\d+)', (REF/'constants/map_constants.asm').read_text())[1])
        ts = ts.lower().replace('_', ''); ts = GFX.get(ts, ts); blk = (REF/f'maps/{name}.blk').read_bytes()
    gfx = (REF/f'gfx/tilesets/{ts}.2bpp').read_bytes(); bst = (REF/f'gfx/blocksets/{ts}.bst').read_bytes()
    if blk is None: # the fewest blocks that show every tile the maps use
        used = set()
        for f in (REF/'data/maps/headers').glob('*.asm'):
            m = re.search(r'map_header \w+, (\w+), (\w+)', f.read_text()); t = m[2].lower().replace('_', '')
            if GFX.get(t, t) == ts and (REF/f'maps/{f.stem}.blk').exists(): used |= set((REF/f'maps/{f.stem}.blk').read_bytes())
        need = {t for b in used for t in bst[b*16:b*16+16]}; blk = b''
        while need:
            b = max(used, key=lambda b: len(need & set(bst[b*16:b*16+16]))); need -= set(bst[b*16:b*16+16]); blk += bytes([b])
    blk += bytes(-len(blk) % w)
    pals, subs = colors.tileset(ts, town)
    W, H = w*32, len(blk)//w*32
    img = bytearray(W*H*3)
    for i, b in enumerate(blk):
        for t in range(16):
            n = bst[b*16+t] if b*16+t < len(bst) else 0
            x0, y0 = i % w*32 + t % 4*8, i//w*32 + t//4*8
            pal = pals[subs[n] if n < 96 else 0]
            for y in range(8):
                a, c = gfx[n*16+y*2:n*16+y*2+2] if n*16+16 <= len(gfx) else (0, 0)
                for x in range(8):
                    o = ((y0+y)*W + x0+x)*3
                    img[o:o+3] = rgb(pal[(a >> (7-x) & 1) | (c >> (7-x) & 1) << 1])
    if scale > 1:
        img = bytearray(b''.join(b''.join(img[y*W*3+x*3:y*W*3+x*3+3]*scale for x in range(W))*scale for y in range(H)))
    W *= scale; H *= scale
    if ids:
        for i, b in enumerate(blk):
            for t in range(16):
                s = f'{bst[b*16+t]:02X}'
                x0, y0 = (i % w*32 + t % 4*8)*scale, (i//w*32 + t//4*8)*scale
                for k, ch in enumerate(s):
                    for r, bits in enumerate(FONT[ch]):
                        for q in range(3):
                            for dy in (0, 1):
                                for dx in (0, 1):
                                    o = ((y0+r*2+dy+1)*W + x0+k*8+q*2+dx+1)*3
                                    img[o:o+3] = b'\xff\0\xff' if int(bits) >> (2-q) & 1 else img[o:o+3]
    return bytes(img), W, H

if __name__ == '__main__':
    a = sys.argv[1:]; out = a.pop(0); ids = '-i' in a; town = 0; scale = 4 if ids else 1
    if '-t' in a: k = a.index('-t'); town = int(a[k+1]); del a[k:k+2]
    if '-s' in a: k = a.index('-s'); scale = int(a[k+1]); del a[k:k+2]
    ims = [draw(n, town, ids, scale) for n in a if n != '-i']
    W = max(i[1] for i in ims); S = b''
    for d, w, h in ims:
        for y in range(h): S += d[y*w*3:(y+1)*w*3] + b'\x40'*((W-w)*3)
    png(out, S, W, len(S)//3//W)
