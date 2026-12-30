#!/usr/bin/env python3
"""Plays a turn with every move, used by both sides, in the two games. Each different picture that the
original shows above the text box should appear in the port. Usage: tools/check_moves.py [first [last]]
-> build/moves.png: for the worst moves, original pictures that are missing and the closest ones of the port"""
import zlib
from check_maps import *
AREA = 160*96

def turn(t, move, limit=1500):
    p = t.poke; hp = (2, 188)
    p('wBattleMonMoves', move, 0, 0, 0); p('wBattleMonPP', 20, 0, 0, 0); p('wPartyMon1Moves', move, 0, 0, 0); p('wPartyMon1PP', 20, 0, 0, 0)
    p('wEnemyMonMoves', *[move]*4)
    p(SEED[t.kind], 179)
    for m in ('wBattleMon', 'wEnemyMon'): p(m+'HP', *hp); p(m+'MaxHP', *hp)
    p('wPlayerBattleStatus2', 1); p('wEnemyBattleStatus2', 1) # never miss
    t.tap('a'); t.until(lambda: 'TYPE' in t.text(), 'a'); t.run(6); t.tap('a', rest=0); seen = {}; last = None
    for i in range(limit):
        t.run(1, ['b'] if i % 24 < 3 else [])
        if t.pic[0] != last: last = t.pic[0]; seen[mask(t.gray())] = None
        if i > 60 and i % 8 == 0 and 'FIGHT' in t.text(): break
    return [zlib.compress(s, 1) for s in seen]

def mask(z):
    """without the HP bars and numbers: while they count down, each game shows other values"""
    z = bytearray(z[:AREA])
    for y in range(16, 88):
        if y < 24: z[y*160+24:y*160+80] = bytes(56)
        if y >= 72: z[y*160+80:y*160+152] = bytes(72)
    return bytes(z)

def torn(x, have):
    """the original changes palettes and scroll while the picture is drawn; the port, between two
    pictures. x is fine if its top and its bottom are in pictures of the port"""
    top = bottom = 0
    for y in have:
        while top < 96 and x[:top*160+160] == y[:top*160+160]: top += 1
        while bottom < 96 and x[AREA-bottom*160-160:] == y[AREA-bottom*160-160:]: bottom += 1
        if top + bottom >= 96: return True
    return False

def run(k, moves, out):
    t = Tester(k, 0xb5); t.party((0xb0, 50, (10, 45, 52, 99))); t.hold(); t.poke('wOptions', 1); t.poke('wCurOpponent', 0xb1); t.poke('wCurEnemyLevel', 50)
    t.go('OverworldLoopLessDelay'); t.until(lambda: 'FIGHT' in t.text(), 'a', 20); t.run(30); s = t.state(); r = {}
    for m in moves: t.load(s); r[m] = turn(t, m); t.report(f'move {m}', 2)
    out.write_bytes(pickle.dumps(r))

if __name__ == '__main__':
    a = [int(x) for x in sys.argv[1:]] or [1, 165]; todo = range(a[0], a[-1]+1); names = re.findall(r'^\tmove (\w+)', (REF/'data/moves/moves.asm').read_text(), re.M)
    pids = {}
    for k in ('gb', 'gg'):
        for part in (0, 1):
            f = ROOT/f'build/moves_{k}{part}.pkl'; pid = os.fork()
            if not pid: run(k, todo[part::2], f); os._exit(0)
            pids[pid] = f
    assert not any([os.waitpid(p, 0)[1] for p in pids]), 'a game crashed'
    R = {k: {m: [zlib.decompress(z) for z in v] for p in (0, 1) for m, v in pickle.loads((ROOT/f'build/moves_{k}{p}.pkl').read_bytes()).items()} for k in ('gb', 'gg')}
    rows = []
    for m in todo:
        have = set(R['gg'][m]); gb = R['gb'][m]; miss = [x for x in gb if x not in have and not torn(x, have)]
        rows.append((len(miss)/len(gb), m, len(miss), len(gb), miss))
    rows.sort(reverse=True); good = sum(r[0] == 0 for r in rows)
    print(f'{good} of {len(rows)} moves show every picture; {sum(r[2] for r in rows)} of {sum(r[3] for r in rows)} pictures missing')
    print(*(f'{names[m-1]}({m}) {n}/{of}' for _, m, n, of, _ in rows if n), sep=', ')
    shots = []; pic = lambda z: (b''.join(bytes((v*85,))*3 for v in z), 160, 96)
    for _, m, n, _, miss in rows[:12]:
        for x in miss[::max(1, len(miss)//4)][:4]:
            y = min(R['gg'][m], key=lambda y: sum(p != q for p, q in zip(x[::7], y[::7]))); shots += [pic(x), pic(y)]
        shots += [(bytes(160*96*3), 160, 96)]*(-len(shots) % 8)
    sheet(shots, str(ROOT/'build/moves.png'), 8)
