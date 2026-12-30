#!/usr/bin/env python3
"""Headless libretro runner. Core('gg') = the port, Core('gb') = the original game.
CLI: tools/emu.py gg|gb "SCRIPT" sheet.png [columns]   SCRIPT: "300 a4 60 s: down8 ..."
  N = run N frames; <button>[N] = hold N frames (default 4) then 4 released; s: = screenshot"""
import ctypes as C, os, pathlib, struct, sys, tempfile, zlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
BTN = dict(b=0, select=2, start=3, up=4, down=5, left=6, right=7, a=8)
GAME = os.environ.get('GAME', 'red')
DEF = {'gg': ('gearsystem', f'build/poke{GAME}.gg', f'build/poke{GAME}.sym'), 'gb': ('gambatte', f'ref/pokered/poke{GAME}.gbc', f'ref/pokered/poke{GAME}.sym'),
       'gpgx': ('genesis_plus_gx', f'build/poke{GAME}.gg', f'build/poke{GAME}.sym')}

class Info(C.Structure): _fields_ = [('path', C.c_char_p), ('data', C.c_void_p), ('size', C.c_size_t), ('meta', C.c_char_p)]
class Var(C.Structure): _fields_ = [('key', C.c_char_p), ('value', C.c_char_p)]
ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p); VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16); AUB = C.CFUNCTYPE(C.c_size_t, C.POINTER(C.c_int16), C.c_size_t)
POL = C.CFUNCTYPE(None); INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)

class Core:
    def __init__(self, kind, rom=None, sym=None, opts=None):
        core, r, s = DEF[kind]; self.kind = kind; self.rom = pathlib.Path(rom or ROOT/r)
        self.fmt = 0; self.pic = None; self.keys = set(); self.audio = bytearray(); self.record = False; self.frame = 0; self.shots = []
        self.tmp = tempfile.mkdtemp().encode(); self.opts = {k.encode(): v.encode() for k, v in (opts or {}).items()}
        # one private copy of the core per instance: libretro cores keep global state
        src = ROOT/f'ref/cores/{core}_libretro.dylib'; dst = pathlib.Path(self.tmp.decode())/src.name
        dst.write_bytes(src.read_bytes()); L = self.L = C.CDLL(str(dst))
        self.cb = (ENV(self.env), VID(self.video), AUD(lambda l, r: None), AUB(self.sound), POL(lambda: None), INP(self.input))
        for n, f in zip(('environment', 'video_refresh', 'audio_sample', 'audio_sample_batch', 'input_poll', 'input_state'), self.cb):
            getattr(L, 'retro_set_'+n)(f)
        L.retro_init(); data = self.rom.read_bytes(); self.buf = C.create_string_buffer(data, len(data))
        name = str(self.rom).encode() if kind != 'gb' else str(self.rom).encode()
        L.retro_load_game.restype = C.c_bool
        assert L.retro_load_game(C.byref(Info(name, C.cast(self.buf, C.c_void_p), len(data), None))), 'load'
        L.retro_get_memory_data.restype = C.c_void_p; L.retro_get_memory_size.restype = C.c_size_t
        L.retro_serialize_size.restype = C.c_size_t
        self.sym = {}
        p = pathlib.Path(sym or ROOT/s)
        for l in p.read_text().split('\n'):
            q = l.split(' ')
            if len(q) == 2 and ':' in q[0]: b, a = q[0].split(':'); self.sym[q[1]] = (int(b, 16), int(a, 16))
    def env(self, cmd, data):
        cmd &= 0xffff
        if cmd in (9, 31): C.cast(data, C.POINTER(C.c_char_p))[0] = self.tmp; return True
        if cmd == 3: C.cast(data, C.POINTER(C.c_bool))[0] = True; return True
        if cmd == 10: self.fmt = C.cast(data, C.POINTER(C.c_int))[0]; return True
        if cmd == 15:
            v = C.cast(data, C.POINTER(Var))[0]
            if v.key in self.opts: C.cast(data, C.POINTER(Var))[0].value = self.opts[v.key]; return True
            return False
        if cmd == 17: C.cast(data, C.POINTER(C.c_bool))[0] = False; return True
        return False
    def video(self, data, w, h, pitch):
        if data: self.pic = (C.string_at(data, pitch*h), w, h, pitch)
    def sound(self, p, n):
        if self.record: self.audio += C.string_at(p, n*4)
        return n
    def input(self, port, dev, idx, i): return int(port == 0 and i in self.keys)
    def run(self, n=1, keys=()):
        self.keys = {self.map(k) for k in keys}
        for _ in range(n): self.L.retro_run(); self.frame += 1
        self.keys = set()
    def map(self, k):
        if self.kind == 'gb': return BTN[k]
        return {'a': BTN['a'], 'b': BTN['b']}.get(k, BTN[k])
    def ram(self):
        n = self.L.retro_get_memory_size(2); return C.string_at(self.L.retro_get_memory_data(2), n)
    def addr(self, name): return self.sym[name][1]
    def peek(self, name, n=1):
        a = self.addr(name) if isinstance(name, str) else name; r = self.ram(); o = (a - 0xc000) & 0x1fff
        if a >= 0xff80 and self.kind == 'gb': raise ValueError('HRAM')
        return r[o] if n == 1 else r[o:o+n]
    def sram(self): n = self.L.retro_get_memory_size(0); return C.string_at(self.L.retro_get_memory_data(0), n)
    def set_sram(self, d): C.memmove(self.L.retro_get_memory_data(0), d, len(d))
    def poke(self, name, *vals):
        a = self.addr(name) if isinstance(name, str) else name
        for i, v in enumerate(vals): C.memset(self.L.retro_get_memory_data(2) + ((a+i-0xc000) & 0x1fff), v, 1)
    def state(self):
        n = self.L.retro_serialize_size(); b = C.create_string_buffer(n)
        self.L.retro_serialize.restype = C.c_bool; assert self.L.retro_serialize(b, C.c_size_t(n)); return b.raw
    def load(self, s): assert self.L.retro_unserialize(C.create_string_buffer(s, len(s)), C.c_size_t(len(s))) is not None
    def call(self, name, frames=30, **r):
        """Gearsystem only: runs one routine with interrupts off; r = a, bc, de, hl. The machine is left spinning in RAM."""
        bank, addr = self.sym[name]; s = bytearray(self.state()); w = lambda v: bytes((v & 255, v >> 8))
        code = b'\xf3\x31'+w(0xdefb)+b'\x3e'+bytes((bank or 1,))+b'\x32\xfe\xff\x32'+w(self.addr('hLoadedROMBank'))
        for op, k in ((1, 'bc'), (0x11, 'de'), (0x21, 'hl')): code += bytes((op,))+w(r.get(k, 0))
        code += b'\x3e'+bytes((r.get('a', 0),))+b'\xcd'+w(addr)+b'\x18\xfe'; org = 0xde2c
        s[org:org+len(code)] = code; s[65558:65560] = w(org); self.load(bytes(s)); self.run(frames)
        pc = struct.unpack_from('<H', self.state(), 65558)[0]; assert pc == org+len(code)-2, f'{name} did not return: pc={pc:04x}'
    def rgb(self):
        d, w, h, p = self.pic; out = bytearray()
        for y in range(h):
            row = d[y*p:]
            if self.fmt == 1:
                for x in range(w): out += bytes((row[x*4+2], row[x*4+1], row[x*4]))
            else:
                for (v,) in struct.iter_unpack('<H', row[:w*2]):
                    out += bytes(((v >> 11)*255//31, (v >> 5 & 63)*255//63, (v & 31)*255//31)) if self.fmt == 2 else bytes(((v >> 10 & 31)*255//31, (v >> 5 & 31)*255//31, (v & 31)*255//31))
        return bytes(out), w, h
    def shot(self, path): png(path, *self.rgb())
    def script(self, text):
        for t in text.split():
            if t.isdigit(): self.run(int(t)); continue
            if t.startswith('s:'): self.shots.append(self.rgb()); continue
            if t[:5] in ('save:', 'load:'):  # save states for one build only: they hold RAM addresses
                f = ROOT/f'build/{self.kind}_{t[5:]}.st'
                f.write_bytes(self.state()) if t[0] == 's' else self.load(f.read_bytes()); continue
            k = t.rstrip('0123456789'); self.run(int(t[len(k):] or 4), k.split('+')); self.run(4)

def png(path, rgb, w, h):
    raw = b''.join(b'\0'+rgb[y*w*3:(y+1)*w*3] for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    pathlib.Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))+ch(b'IDAT', zlib.compress(raw))+ch(b'IEND', b''))

def sheet(shots, out, cols=4, scale=1):
    """contact sheet; shots = list of (rgb, w, h) from Core.rgb()"""
    W = max(w for _, w, _ in shots)+4; H = max(h for _, _, h in shots)+4
    S = bytearray(b'\x50\0\x50'*(W*cols*H*-(-len(shots)//cols))); st = W*cols*3
    for i, (d, w, h) in enumerate(shots):
        o = (i//cols*H)*st + i % cols*W*3
        for y in range(h): S[o+y*st:o+y*st+w*3] = d[y*w*3:(y+1)*w*3]
    w, h = W*cols, len(S)//st
    if scale > 1:
        S = b''.join(b''.join(S[y*st+x*3:y*st+x*3+3]*scale for x in range(w))*scale for y in range(h)); w *= scale; h *= scale
    png(out, bytes(S), w, h)

if __name__ == '__main__':
    c = Core(sys.argv[1]); c.script(sys.argv[2]); sheet(c.shots, sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 4); print(c.frame, 'frames')
