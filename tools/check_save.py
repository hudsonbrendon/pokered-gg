#!/usr/bin/env python3
"""Boxes survive packing to FRAM and back; the save file survives a power cycle."""
import random
from play import *
random.seed(1)
def box(n):
    name = lambda k: (lambda t: t + [0x50]*(11-len(t)))([random.randrange(0x80, 0xba) for _ in range(random.randint(1, k))])
    mons = [[random.randrange(1, 191)] + [random.randrange(256) for _ in range(32)] for _ in range(20)]
    return [n] + [m[0] for m in mons[:n]] + [0xff] + [0]*(20-n), sum(mons, []), sum((name(7) for _ in mons), []), sum((name(10) for _ in mons), [])
p = Player('gg'); p.run(1300)
start, size = p.addr('wBoxDataStart'), p.addr('wBoxDataEnd')-p.addr('wBoxDataStart')
p.call('EmptyAllSRAMBoxes'); boxes = {}
for i in range(12):
    head, *rest = box((0, 1, 20, 7)[i % 4]); boxes[i] = head, sum(rest, []); data = head + boxes[i][1]; assert len(data) == size
    p.poke('wBoxDataStart', *data); p.poke('wCurrentBoxNum', i)
    p.call('CopyBoxToOrFromSRAM', hl=start, de=p.addr('sBoxes')+i*1001); assert p.peek('wBoxDataStart', 2) == b'\0\xff'
p.call('GetMonCountsForAllBoxes'); assert list(p.peek('wBoxMonCounts', 12)) == [boxes[i][0][0] if i != 11 else 0 for i in range(12)], p.peek('wBoxMonCounts', 12).hex()
for i in random.sample(range(12), 12):
    p.call('CopyBoxToOrFromSRAM', hl=p.addr('sBoxes')+i*1001, de=start); got = p.peek('wBoxDataStart', size); n = boxes[i][0][0]
    assert list(got[:n+2]) == boxes[i][0][:n+2] and list(got[22:]) == boxes[i][1], i
    assert p.sram()[p.addr('sBoxes')-0x8000+i*1001] == 0
print('boxes ok; FRAM used', p.addr('sBoxes')-0x8000+12*1001, 'of 16384')

def save_in_menu(p):
    p.tap('start', rest=40)
    p.until(lambda: any('▶' in l and 'SAVE' in l for l in p.text().replace('~SAVE', '▶SAVE').split('\n')), 'down', 12)
    p.tap('a', rest=60); p.until(lambda: 'YES' in p.text(), 'b', 20); p.snap(); p.tap('a', rest=200); p.snap(); p.run(200)
p = Player('gg'); p.new_game(); p.walk('right1 up4'); save_in_menu(p)
keep = {k: p.peek(k, n) for k, n in dict(wPlayerName=11, wPlayerID=2, wXCoord=1, wYCoord=1, wPlayerMoney=3).items()} if False else [p.peek(k) for k in ('wPlayerName', 'wPlayerID', 'wXCoord', 'wYCoord', 'wCurMap')]
sav = p.sram()
def boot(sav):
    q = Player('gg'); q.set_sram(sav); q.run(1500); q.tap('start', rest=300); return q
q = boot(sav); q.snap(); assert 'CONTINUE' in q.text(); q.tap('a', rest=60); q.snap(); q.tap('a', rest=300); q.snap()
assert [q.peek(k) for k in ('wPlayerName', 'wPlayerID', 'wXCoord', 'wYCoord', 'wCurMap')] == keep, (keep, q.pos()); q.walk('down2'); q.snap()
bad = bytearray(sav); bad[100] ^= 1; r = boot(bytes(bad)); r.snap(); assert 'CONTINUE' not in r.text()
r = boot(bytes(16384)); assert 'NEW' in r.text() and 'CONTINUE' not in r.text()
print('save file ok'); sheet(p.shots+q.shots+r.shots, str(ROOT/'build/save.png'), 7)
