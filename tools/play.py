"""Closed-loop player on top of emu.Core: the same script plays the port and the original."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from emu import Core, sheet, ROOT, GAME
STEP = dict(up=(0, -1), down=(0, 1), left=(-1, 0), right=(1, 0))

class Player(Core):
    log = False
    def pos(self): return self.peek('wXCoord'), self.peek('wYCoord'), self.peek('wCurMap')
    def snap(self): self.shots.append(self.rgb())
    def tap(self, *k, hold=4, rest=12): self.run(hold, k); self.run(rest)
    def walk(self, path, tries=600):
        """'up3 left2': waits for each step; stops early when the map changes or the script takes over"""
        for w in path.split():
            d = w.rstrip('0123456789'); n = int(w[len(d):] or 1)
            for _ in range(n):
                p = self.pos(); t = 0
                while self.pos() == p and t < tries: self.run(1, [d]); t += 1
                if t == tries: raise RuntimeError(f'{self.kind}: stuck at {p} going {w} ({self.frame})')
                while self.peek('wWalkCounter'): self.run(1)
                if self.pos()[2] != p[2]: self.run(90); return
        self.run(4)
    def mash(self, key='a', n=1, gap=20):
        for _ in range(n): self.tap(key, rest=gap)
    def until(self, cond, key='a', gap=20, limit=400):
        for i in range(limit):
            if cond(): return i
            self.tap(key, rest=gap)
        raise RuntimeError(f'{self.kind}: until() gave up at {self.pos()}')
    def text(self):
        """characters on the screen buffer, for assertions"""
        t = self.peek('wTileMap', 360); m = {0x7f: ' ', 0xe8: '.', 0xe7: '!', 0xe6: '?', 0xf4: ',', 0xba: 'e', 0xe0: "'"}
        m.update({0x80+i: chr(65+i) for i in range(26)}); m.update({0xa0+i: chr(97+i) for i in range(26)}); m.update({0xf6+i: str(i) for i in range(10)})
        return '\n'.join(''.join(m.get(c, '~') for c in t[y*20:y*20+20]) for y in range(18))
    def new_game(self):
        self.run(1500); self.until(lambda: 'NEW GAME' in self.text(), 'start', 60); self.run(60); self.tap('a', rest=240)
        for _ in range(60):
            if self.peek('wCurMap') == 38 and self.peek('wUpdateSpritesEnabled') == 1 and 'NAME' not in self.text() and self.peek('wNumSprites') == 0 and self.peek('wMapViewVRAMPointer', 2)[1] == 0x98: break
            self.tap('down', rest=25); self.tap('a', rest=55)
        self.mash('b', 3, 60); self.run(200)

def both(story, out, cols=8, kinds=('gb', 'gg')):
    """runs story(player) on each game in parallel processes; stacks the screenshots"""
    import os
    pids = []
    for k in kinds:
        pid = os.fork()
        if not pid:
            log = os.open(str(ROOT/f'build/{k}.log'), os.O_WRONLY | os.O_CREAT | os.O_TRUNC); os.dup2(log, 1); os.dup2(log, 2)
            code = 0; p = Player(k)
            try: story(p)
            except Exception:
                import traceback; traceback.print_exc(); p.snap(); code = 1
            sheet(p.shots, str(ROOT/f'build/{k}.png'), cols); print('END', p.pos(), p.frame, flush=True); os._exit(code)
        pids.append(pid)
    codes = [os.waitstatus_to_exitcode(os.waitpid(p, 0)[1]) for p in pids]
    os.system('cd %s/build && ffmpeg -loglevel error -y %s -filter_complex vstack=%d %s' % (ROOT, ' '.join(f'-i {k}.png' for k in kinds), len(kinds), out) if len(kinds) > 1 else f'cp {ROOT}/build/{kinds[0]}.png {ROOT}/build/{out}')
    for k in kinds: print(k, '|'.join(l for l in (ROOT/f'build/{k}.log').read_text().split('\n') if l[:3] in ('END', 'Run', 'Ass', '>> ') or 'Error' in l))
    return codes
