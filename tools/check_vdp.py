#!/usr/bin/env python3
"""What emulators forgive and the console does not. A small Game Gear with a strict VDP plays the opening, the
first battle and then random keys on random maps and the scenes of check_films, and complains about: VRAM accesses less than GAP cycles apart while the picture is drawn, writes to ROM or
to registers of the flash cartridge, a start that depends on the contents of RAM, VRAM or FRAM, and anything that hangs.
Needs the z80 package from PyPI. Usage: tools/check_vdp.py [visits to random maps [first seed]]"""
import collections, os, random, sys, zlib
import z80
from story import *
from check_films import *
GAP, LINE = 29, 228 # cycles

class Strict(Tester):
    def __init__(self, seed=1):
        rom, self.stub, self.old = testrom('gg', False)
        self.kind = 'gg'; self.late = []; self.shots = []; self.frame = 0; self.keys = set(); self.fast = collections.Counter(); self.bad = collections.Counter()
        self.sym = {q[1]: (int(q[0][:2], 16), int(q[0][3:], 16)) for q in (l.split(' ') for l in (ROOT/f'build/poke{GAME}.sym').read_text().split('\n')) if len(q) == 2 and q[0][2:3] == ':'}
        self.rom = rom.read_bytes(); rnd = random.Random(seed).randbytes
        self.m = m = z80.Z80Machine(); self.mem = m.memory; self.mem[0xc000:0x10000] = rnd(0x2000)*2
        self.vram = bytearray(rnd(0x4000)); self.cram = bytearray(rnd(64)); self.reg = bytearray(16); self.sram = bytearray(rnd(0x4000)); self.fram = False
        self.bank = [0, 1, 2]; self.first = None; self.code = self.at = self.buf = self.latch = 0; self.irq = False; self.count = 255
        self.line = 0; self.last = -99; self.base = self.tick = 0; self.next = LINE
        for s in range(3): self.map(s)
        for a, n in ((0, 0xc000), (0xdf00, 0x2100)): m.mark_addrs(a, n, m.WRITE_MARK)
        m.set_write_callback(self.write); m.set_input_callback(self.inp); m.set_output_callback(self.out)
    pic = property(lambda self: (zlib.crc32(self.vram),))
    def map(self, s): self.mem[s*0x4000:s*0x4000+0x4000] = self.sram if s == 2 and self.fram else self.rom[self.bank[s]*0x4000:self.bank[s]*0x4000+0x4000]
    def where(self):
        pc = self.m.pc; b = self.bank[pc >> 14] if pc < 0xc000 else 0; b = 0 if pc < 0x4000 else b
        return max(((v[1], n) for n, v in self.sym.items() if v[0] == b and v[1] <= pc), default=(0, '?'))[1] + f' ({b:02x}:{pc:04x})'
    def write(self, a, v):
        if a < 0xc000:
            if a >= 0x8000 and self.fram: self.mem[a] = v
            else: self.bad[f'ROM write at {self.where()}'] += 1
            return
        self.mem[a] = self.mem[a ^ 0x2000] = v
        if a >= 0xfffd:
            self.bank[a-0xfffd] = v & 63; self.map(a-0xfffd)
        elif a == 0xfffc:
            if self.fram: self.sram[:] = self.mem[0x8000:0xc000]
            self.fram = bool(v & 8); self.map(2)
        elif a >= 0xfff8: self.bad[f'cartridge register {a:04x} written at {self.where()}'] += 1
    def now(self):
        t = self.m.frame_tick
        if t < self.tick: self.base += 100000
        self.tick = t; return self.base + t
    def access(self):
        t = self.now()
        if t - self.last < GAP and self.reg[1] & 0x40 and self.line < 192: self.fast[f'{t - self.last} cycles at {self.where()}'] += 1
        self.last = t; self.first = None
    def out(self, p, v):
        p &= 255
        if p == 0xbe:
            self.access(); self.buf = v
            if self.code == 3:
                if self.at & 1: self.cram[self.at & 62] = self.latch; self.cram[self.at & 63] = v
                else: self.latch = v
            else: self.vram[self.at] = v
            self.at = self.at + 1 & 0x3fff
        elif p == 0xbf:
            if self.first is None: self.first = v; return
            self.at = self.first | (v & 63) << 8; self.code = v >> 6; self.first = None
            if self.code == 0: self.buf = self.vram[self.at]; self.at = self.at + 1 & 0x3fff; self.last = self.now()
            elif self.code == 2: self.reg[v & 15] = self.at & 255
    def inp(self, p):
        p &= 255
        if p == 0xbe: self.access(); v = self.buf; self.buf = self.vram[self.at]; self.at = self.at + 1 & 0x3fff; return v
        if p == 0xbf: self.first = None; self.irq = False; return 0x1f
        if p == 0x7e: return self.line if self.line < 0xdb else self.line - 6
        if p == 0x00: return 0x40 if 'start' in self.keys else 0xc0
        if p == 0xdc: return 255 - sum(b for k, b in dict(up=1, down=2, left=4, right=8, b=16, a=32).items() if k in self.keys)
        return 255
    def verdict(self, label):
        print(f'{label}: {self.frame} frames so far', flush=True)
        for what, c in (('too fast', self.fast), ('forbidden', self.bad)):
            for k, v in c.most_common(20): print(f'  {what}: {v} x {k}', flush=True)
        ok = not self.fast and not self.bad; self.fast.clear(); self.bad.clear(); return ok
    def state(self):
        self.now(); keep = ('fram', 'first', 'code', 'at', 'buf', 'latch', 'irq', 'count', 'line', 'last', 'base', 'tick', 'next')
        return bytes(self.m.get_state_view()), {k: bytes(getattr(self, k)) for k in ('vram', 'cram', 'reg', 'sram')}, list(self.bank), {k: getattr(self, k) for k in keep}
    def load(self, s): self.m.get_state_view()[:] = s[0]; self.bank = list(s[2]); self.__dict__.update({k: bytearray(v) for k, v in s[1].items()}, **s[3])
    def gray(self): return self.vram[0x3000:0x3f00]
    def go(self, name):
        if self.m.pc == self.stub: self.m.sp += 2 # EnterMap does not return
        super().go(name)
    def run(self, n=1, keys=()):
        self.keys = {keys} if isinstance(keys, str) else set(keys); m = self.m
        for _ in range(n):
            for self.line in range(262):
                if self.line <= 192:
                    self.count -= 1
                    if self.count < 0: self.count = self.reg[10]; self.irq = True
                else: self.count = self.reg[10]
                while (left := self.next - self.now()) > 0:
                    if self.irq and self.reg[0] & 16: m.on_handle_active_int()
                    m.ticks_to_stop = left; m.run()
                self.next += LINE
            self.frame += 1
    def peek(self, a, n=None):
        a = self.addr(a) if isinstance(a, str) else a; d = bytes(self.mem[a:a+(n or 1)]); return d if n else d[0]
    def poke(self, a, *v):
        a = self.addr(a) if isinstance(a, str) else a; self.mem[a:a+len(v)] = bytes(v)

def home(p, rnd, where):
    """presses keys until the main loop of the map reaches its hook, where it waits"""
    p.poke(p.stub+1, p.stub & 255, p.stub >> 8)
    for n in range(1500):
        if p.m.pc == p.stub or bytes((p.stub & 255, p.stub >> 8)) in p.peek(p.m.sp, 32): return # there, or in an interrupt
        if not p.peek('wIsInBattle'): p.tap(rnd.choice('abb'), hold=4, rest=12); continue
        for k in rnd.choice(['b b up left a a a a a'.split()]*4 + ['b b down right a a'.split(), 'b down a a'.split()]): p.tap(k, hold=4, rest=12) # fight, run, next one
        if n > 20 and 'FIGHT' in p.text(): p.poke('wEnemyMonHP', 0, 1)
    raise AssertionError(f'never came back from {where}, now at {p.pos()}, {p.where()}\n{p.text()}')

def monkey(seed, visits):
    p = Strict(seed); rnd = random.Random(seed); p.run(30); p.poke(p.stub, 0xc3, *p.old)
    low = p.addr('wStack') - 207; assert not any(p.peek(low, 110)); p.poke(low, *[0xa5]*110)
    to_battle(p)
    for _ in range(900):
        if p.peek('wIsInBattle'): break
        p.run(40, [rnd.choice(('down', 'left', 'right'))]); p.tap('b')
    assert p.peek('wIsInBattle') == 2, 'no battle'
    home(p, rnd, 'the first battle'); print(f'seed {seed}: first battle over after {p.frame} frames', flush=True)
    places = [(n, w, x, y) for _, n, w, ps in maps() for x, y in ps]; log = []; seen = set()
    for i in range(visits):
        if i % 20 == 0:
            rich(p); p.party(*((sp, 100, mv) for sp, _, mv in MONS))
            for m in range(6): p.poke(p.addr('wPartyMon1Exp')+44*m, 0x13, 0x12, 0xd0) # what level 100 takes: nobody grows
        where = rnd.choice(places); p.warp(*where)
        if rnd.random() < .3: p.poke('wEnemyMonHP', 0, 1); p.poke('wCurEnemyLevel', rnd.randrange(3, 60)); p.poke('wCurOpponent', rnd.choice((0xb1, 0x6b, 0x03, 0x19, 0x54, 201, 225, 234)))
        for _ in range(25):
            p.run(rnd.choice((4, 16, 48)), [rnd.choice(('up', 'down', 'left', 'right')*3 + ('a', 'a', 'a', 'b', 'start'))]); p.run(rnd.choice((4, 20)))
            seen.add(p.pic)
        home(p, rnd, where)
    left = 110 - len(p.peek(low, 110).lstrip(b'\xa5'))
    return p.verdict(f'seed {seed}: {len(seen)} screens, {left} bytes of stack to spare')

def scenes():
    """the films of check_films"""
    p = Strict(9); p.run(200); p.poke(p.stub, 0xc3, *p.old); p.new_game(); rich(p); s = p.state(); ok = p.verdict('new game')
    for name, (setup, n, keys) in FILMS.items():
        if setup in (reset, new): continue
        p.load(s); p.seen = {}
        try: setup(p); film(p, n, keys)
        except Exception as e: print(name, 'stopped:', repr(e)[:300], flush=True); ok = False
        ok &= p.verdict(name)
    return ok

if __name__ == '__main__':
    n, first = (list(map(int, sys.argv[1:])) + [40, 1][len(sys.argv)-1:])[:2]; pids = []
    for job in (scenes, lambda: monkey(first, n), lambda: monkey(first+1, n)):
        pid = os.fork()
        if not pid:
            ok = False
            try: ok = job()
            except Exception as e: print(f'{type(e).__name__} {e}', flush=True)
            os._exit(not ok)
        pids.append(pid)
    sys.exit(any([os.waitpid(p, 0)[1] for p in pids]))
