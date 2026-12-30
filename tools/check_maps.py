#!/usr/bin/env python3
"""Puts the player in every map of both games and compares the screens pixel by pixel.
The test ROMs differ from the real ones in three details: gray palettes, no random numbers and no
animated tiles. Usage: tools/check_maps.py [substring of map names]   -> build/maps.png shows what differs (GB, GG)"""
import ctypes as C, hashlib, os, pickle, re, struct, sys
from play import *
REF = ROOT/'ref/pokered'
GRAY = bytes([0xff, 0x0f, 0xaa, 0x0a, 0x55, 0x05, 0, 0])

# green (XRGB8888) or the high byte (RGB565) -> shade
SHADE = {1: bytes((v+42)//85 for v in range(256)), 2: bytes((v//8*3+15)//31 for v in range(256))}

SEED = dict(gg=0xdf2f, gb=0xdf10) # a free byte

def testrom(kind, still=True, step=0):
    """still = False only adds the hook of the main loop: the title screen needs random numbers"""
    c = dict(gg=(f'build/poke{GAME}.gg', f'build/poke{GAME}.sym'), gb=(f'ref/pokered/poke{GAME}.gbc', f'ref/pokered/poke{GAME}.sym'))[kind]
    rom = bytearray((ROOT/c[0]).read_bytes()); sym = {}
    for l in (ROOT/c[1]).read_text().split('\n'):
        m = re.match(r'(\w+):(\w+) (\S+)$', l)
        if m: sym[m[3]] = (int(m[1], 16), int(m[2], 16))
    def off(n):
        b, a = sym[n]
        return 0x2d*0x4000 + a - 0x8000 if 0x8000 <= a < 0xc000 else a if a < 0x4000 else b*0x4000 + a - 0x4000
    if kind == 'gg':
        # records the line on which the VRAM part of the interrupt handler ends: see Tester.run
        v = struct.pack('<H', sym['GGLateSprites'][1]); o = rom.index(b'\xcd'+v, off('GGVideo')); assert set(rom[0x3ff0:0x3ff8]) <= {0, 255}
        rom[0x3ff0:0x3ff8] = b'\xdb\x7e\x32\x2e\xdf\xc3'+v; rom[o:o+3] = b'\xcd\xf0\x3f'
        a, b = off('SuperPalettes'), off('GGTilesetPalettes'); rom[a:b] = GRAY*((b-a)//8)
    if still:
        rom[off('UpdateMovingBgTiles')] = 0xc9
        # Random_: seed += step. The interrupt handler does not ask for numbers, so both games get the same ones
        w = lambda n: struct.pack('<H', n); add, sub = sym['hRandomAdd'][1], sym['hRandomSub'][1]; seed = SEED[kind]
        code = (b'\x3a'+w(seed)+b'\xc6'+bytes((step,))+b'\x32'+w(seed)+b'\x32'+w(add)+b'\x32'+w(sub) if kind == 'gg' else
                b'\xfa'+w(seed)+b'\xc6'+bytes((step,))+b'\xea'+w(seed)+bytes((0xe0, add & 255, 0xe0, sub & 255))) + b'\xc9'
        rom[off('Random_'):off('Random_')+len(code)] = code
        o = rom.index(b'\xcd'+w(sym['Random'][1]), off('VBlank')); assert o < off('VBlank')+200; rom[o:o+3] = b'\0\0\0'
    o = off('OverworldLoop'); assert rom[o] == 0xcd
    stub = 0xdff5 if kind == 'gg' else 0xdf00
    old = bytes(rom[o+1:o+3]); rom[o+1:o+3] = struct.pack('<H', stub)
    f = ROOT/f'build/test{int(still)}{step}.{"gg" if kind == "gg" else "gbc"}'
    if not f.exists() or f.read_bytes() != rom: # other processes may be reading it
        q = f.with_suffix(f'.{os.getpid()}'); q.write_bytes(rom); q.replace(f)
    return f, stub, old

def maps(only=''):
    """(name, id, width, [positions])"""
    out = []; ids = {}
    for m in re.finditer(r'^\tmap_const (\w+),\s*(\d+),\s*(\d+)', (REF/'constants/map_constants.asm').read_text(), re.M): ids[m[1]] = (len(ids), int(m[2]), int(m[3]))
    for f in sorted((REF/'data/maps/headers').glob('*.asm')):
        name, const = re.search(r'map_header (\w+), (\w+)', f.read_text()).groups()
        n, w, h = ids[const]; o = (REF/f'data/maps/objects/{name}.asm').read_text()
        if only.lower() not in name.lower(): continue
        ps = [tuple(map(int, p)) for p in re.findall(r'^\twarp_event\s+(\d+),\s*(\d+)', o, re.M)]
        out.append((name, n, w, list(dict.fromkeys([(w, h)] + ps[:1] + ps[-1:]))))
    return sorted(out, key=lambda m: m[1])

class Tester(Player):
    """starts in the bedroom of a new game"""
    def __init__(self, kind, step=0):
        rom, self.stub, self.old = testrom(kind, False)
        st = ROOT/f'build/bedroom_{hashlib.md5(rom.read_bytes()).hexdigest()}.{kind}'
        if not st.exists():
            for f in (ROOT/'build').glob(f'bedroom_*.{kind}'): f.unlink()
            p = Player(kind, rom); p.run(200); p.poke(self.stub, 0xc3, *self.old); p.new_game()
            assert p.pos() == (3, 6, 38), p.pos()
            st.write_bytes(p.state())
        self.late = []
        super().__init__(kind, testrom(kind, True, step)[0]); self.run(5); self.load(st.read_bytes()); self.run(1)
        assert self.pos() == (3, 6, 38), self.pos()
        self.poke(SEED[kind], 179)
    def run(self, n=1, keys=()):
        if self.kind == 'gb': return super().run(n, keys)
        for _ in range(n):
            super().run(1, keys); v = C.string_at(self.L.retro_get_memory_data(2)+0x1f2e, 1)[0]
            if 24 <= v < 168: self.late.append((self.frame, v)) # the first lines of the picture were lost
    def report(self, label, few=0):
        if len(self.late) > few: print(f'{label}: {len(self.late)} late frames, line {max(v for _, v in self.late)}', flush=True)
        self.late = []
    def party(self, *mons):
        """(internal species id, level, moves) of up to 6 healthy mons"""
        w = lambda v: [v >> 8, v & 255]
        name = [0x80, 0x81, 0x82, 0x50] + [0]*7 # ABC
        self.poke('wPartyCount', len(mons), *(m[0] for m in mons), 0xff)
        for i, (sp, lv, moves) in enumerate(mons):
            mv = (list(moves) + [0]*4)[:4]; hp = 10 + lv*2
            self.poke(self.addr('wPartyMon1') + 44*i, sp, *w(hp), lv, 0, 0, 0, 45, *mv, 1, 2, 0, 0, 200, *[0]*10, 0x98, 0x76,
                      *(20 if m else 0 for m in mv), lv, *w(hp), *w(5+lv), *w(6+lv), *w(7+lv), *w(8+lv))
            self.poke(self.addr('wPartyMon1OT') + 11*i, *name); self.poke(self.addr('wPartyMon1Nick') + 11*i, *name)
    def settle(self, least=60, still=70, most=900):
        """runs until the screen stops changing"""
        self.run(least); n = 0; last = self.pic[0]
        for _ in range(most):
            self.run(1); n = n+1 if self.pic[0] == last else 0; last = self.pic[0]
            if n >= still: break
    def hold(self):
        """the main loop waits at its hook: memory can be changed safely"""
        self.poke(self.stub+1, self.stub & 255, self.stub >> 8); self.run(3)
    def go(self, name):
        """leaves hold() by jumping to a routine of bank 0 instead of the main loop"""
        a = self.addr(name); self.poke(self.stub+1, a & 255, a >> 8); self.run(1); self.poke(self.stub+1, *self.old)
    def warp(self, n, w, x, y):
        self.hold()
        self.poke('wLastMap', self.peek('wCurMap') if self.peek('wCurMap') < 37 else 0); self.poke('wCurMap', n)
        ptr = self.addr('wOverworldMap') + 7 + w + (w+6)*(y >> 1) + (x >> 1)
        self.poke('wCurrentTileBlockMapViewPointer', ptr & 255, ptr >> 8)
        self.poke('wYCoord', y); self.poke('wXCoord', x); self.poke('wYBlockCoord', y & 1); self.poke('wXBlockCoord', x & 1)
        self.poke('wDestinationWarpID', 0xff)
        self.go('EnterMap'); self.settle()
        assert self.pos()[2] == n, (self.pos(), n)
    def gray(self):
        """the screen, one byte (0-3) per pixel"""
        d, w, h, p = self.pic; assert (w, h) == (160, 144)
        step = 4 if self.fmt == 1 else 2
        return b''.join(d[y*p+1:y*p+w*step:step] for y in range(h)).translate(SHADE[self.fmt])
    def grays(self, n=4, gap=9):
        """a few moments of the same screen: something may be blinking"""
        r = []
        for _ in range(n): r.append(self.gray()); self.run(gap)
        return r

def pairs(run, out):
    """run(Tester) -> list of (label, gray screens) in both games at once"""
    pids = []
    for k in ('gb', 'gg'):
        pid = os.fork()
        if not pid:
            t = Tester(k); r = run(t); (ROOT/f'build/{out}_{k}.pkl').write_bytes(pickle.dumps(r)); os._exit(0)
        pids.append(pid)
    assert not any([os.waitpid(p, 0)[1] for p in pids]), 'a game crashed'
    a, b = (pickle.loads((ROOT/f'build/{out}_{k}.pkl').read_bytes()) for k in ('gb', 'gg'))
    assert len({x[0] for _, x in a}) > len(a)/2, 'the screens are all alike: the test is not doing its job'
    # a few pixels: tall grass that ends under the feet (see GGUploadGrassObj)
    bad, shots = [], []
    for (n, x), (_, y) in zip(a, b):
        if set(x) & set(y): continue
        d, x, y = min((sum(p != q for p, q in zip(i, j)), i, j) for i in x for j in y)
        if d > 16: bad.append((n, d)); shots += [(b''.join(bytes((v*85,))*3 for v in z), 160, 144) for z in (x, y)]
    if shots: sheet(shots[:96], str(ROOT/f'build/{out}.png'), 12)
    print(f'{len(a)-len(bad)} of {len(a)} screens identical'); print(*(f'{n}: {d}' for n, d in bad), sep=', ')
    return not bad

if __name__ == '__main__':
    todo = maps(*sys.argv[1:2])
    def run(t):
        t.party((0xb0, 20, (10, 45, 52, 99))); s = t.state(); r = []
        for name, n, w, ps in todo:
            for x, y in ps:
                t.load(s)
                try: t.warp(n, w, x, y); r.append((f'{name} {x},{y}', t.grays())); t.report(f'{name} {x},{y}', 2)
                except AssertionError as e: r.append((f'{name} {x},{y}', [bytes(160*144)])); print(t.kind, 'lost', name, x, y, e)
        return r
    sys.exit(not pairs(run, 'maps'))
