#!/usr/bin/env python3
"""Films of everything that moves outside the menus: opening, new game, evolution, trade, slots, Hall of Fame,
credits, battles from start to end, field moves... Each different picture of the original should appear in the port.
Usage: tools/check_films.py [names]   -> build/films.png: the pictures that differ most and the closest ones of the other game: for each
name, a row of what the port does not show and a row of what only the port shows"""
import zlib
from check_screens import *

def film(t, n, key='', stop=None, every=24):
    """n frames, pressing the keys in turns"""
    last = None; keys = key.split()
    for i in range(n):
        k = i // every % len(keys) if keys else 0
        t.run(1, [keys[k]] if keys and i % every < 3 else [])
        if t.pic[0] != last: last = t.pic[0]; t.seen.setdefault(zlib.compress(t.gray(), 1))
        if stop and i > 60 and i % 8 == 0 and stop(): break

def walk(where, *keys):
    def f(t):
        t.warp(*where)
        for k in keys: t.tap(k, hold=6, rest=40)
    return f

def item(n, where=BEDROOM, *first):
    """uses item n: it is made the only one in the bag"""
    def f(t):
        walk(where, *first)(t); t.poke('wNumBagItems', 1, n, 5, 0xff)
        for k in ('start', 'down', 'down', 'a', 'a', 'a'): t.tap(k, hold=6, rest=40)
    return f

def field(mon, move, where, *first):
    """a field move: the position of the mon in the party and the one of the move in its menu"""
    def f(t):
        walk(where, *first)(t)
        for k in ['start', 'down', 'a'] + ['down']*mon + ['a'] + ['down']*move + ['a']: t.tap(k, hold=6, rest=40)
    return f

def battle(opponent, level=5, n=900, where=None, stop='FIGHT', key='a', number=1, then=None):
    def f(t):
        if where: t.warp(*where)
        t.hold(); t.poke('wCurOpponent', opponent); t.poke('wCurEnemyLevel', level); t.poke('wTrainerNo', number); t.poke('wOptions', 1)
        t.go('OverworldLoopLessDelay'); film(t, n, key, lambda: stop in t.text())
        if then: then(t)
    return f

def fight(who, n=2500):
    """one more turn with 1 HP left for 'wEnemyMon' or 'wBattleMon'"""
    def f(t): t.run(30); t.poke(who+'HP', 0, 1); film(t, n, 'a', lambda: t.peek('wIsInBattle') == 0)
    return f

def ball(t): # the bag of the battle menu, first item
    t.run(30); t.poke('wNumBagItems', 1, 1, 5, 0xff)
    for k in ('down', 'a', 'a'): t.tap(k, hold=6, rest=40)
    film(t, 2400, 'a', lambda: t.peek('wIsInBattle') == 0)

def dock(t):
    t.warp(94, 14, 14, 2); t.poke(t.addr('wEventFlags')+188, 1); t.poke('wDestinationWarpID', 1)
def trade(t): # the fourth mon of the party
    walk((63, 4, 1, 3), 'up', 'a')(t); t.until(lambda: 'YES' in t.text()); t.tap('a', rest=80)
    for k in ('down', 'down', 'down', 'a'): t.tap(k, hold=6, rest=30)
def reset(t): t.L.retro_reset()
def new(t): t.L.retro_reset(); t.run(1500); t.until(lambda: 'NEW GAME' in t.text(), 'start', 60); t.run(60)
def hm(move, where, *first):
    """a field move the party does not have: cut 0, strength 1"""
    def f(t): t.poke('wPartyMon1Moves', 15, 70); field(0, move, where, *first)(t)
    return f
def push(t):
    hm(1, (108, 10, 5, 16), 'up')(t); film(t, 400, 'b'); film(t, 300, 'up', every=60)
def safari(t): # bait, rock, ball
    t.poke('wNumSafariBalls', 30)
    for keys in ('down a', 'right a', 'a'):
        t.run(30)
        for k in keys.split(): t.tap(k, hold=6, rest=30)
        film(t, 900, 'a', lambda: 'BAIT' in t.text() or not t.peek('wIsInBattle'))
def oldman(t): t.warp(*PALLET); t.poke('wBattleType', 1); battle(0x70, 5, stop='nothing', n=3000)(t)
def bill(t): # an elevator with somewhere to go
    walk((236, 2, 3, 1), 'up', 'a')(t)

PALLET, CAVE, TOWER = (0, 10, 5, 9), (59, 20, 14, 30), (143, 10, 10, 10)
# name: (setup, frames, keys)
FILMS = dict(
    opening=(reset, 3000, ''), newgame=(new, 6000, 'a'),
    evolution=(item(0x28), 1500, 'a'), trade=(trade, 4200, 'a'),
    fly=(field(2, 0, PALLET), 1200, 'a a up'), teleport=(field(1, 0, PALLET), 900, 'a'), flash=(field(1, 1, CAVE), 400, 'a'), dig=(item(0x1d, CAVE), 900, 'a'),
    surf=(field(3, 0, (0, 10, 4, 13), 'down'), 500, 'a'), rod=(item(0x4c, (0, 10, 4, 13), 'down'), 700, 'a'), bike=(item(6, PALLET), 500, 'a left right'),
    slots=(walk((135, 10, 17, 15), 'right', 'a'), 1500, 'a'), elevator=(bill, 900, 'a a down'), dock=(dock, 2200, ''),
    rater=(walk((229, 4, 4, 3), 'right', 'a'), 2400, 'a'), heal=(walk((41, 7, 3, 3), 'up', 'a'), 1200, 'a'),
    cut=(hm(0, (1, 20, 14, 5), 'up'), 400, 'a'), push=(push, 0, ''), arrows=(walk((200, 15, 5, 9), 'left'), 700, ''), pads=(walk((178, 10, 1, 4), 'up'), 400, ''),
    ledge=(walk((12, 10, 4, 8), 'down'), 300, 'down right left'), sight=(walk((51, 17, 26, 33), 'right'), 1400, 'right a'),
    fossil=(walk((52, 10, 2, 4), 'up', 'a'), 500, 'a'), diploma=(walk((130, 4, 2, 4), 'up', 'a'), 1500, 'a'), prizes=(walk((137, 5, 2, 3), 'up', 'a'), 900, 'a'),
    drinks=(walk((126, 10, 10, 2), 'up', 'a'), 900, 'a'), safari=(battle(0x03, 20, where=(220, 15, 14, 24), stop='BAIT', then=safari), 0, ''), oldman=(oldman, 0, ''),
    wallmap=(walk((39, 4, 3, 1), 'up', 'a'), 700, 'a b'), # it closes the text twice
    club=(walk((58, 7, 11, 4), 'up', 'a'), 3000, 'a'), # nobody at the other end of the cable
    fame=(walk((118, 5, 4, 7)), 14000, 'a'),
    wild=(battle(0xb1, 3), 0, ''), wildstrong=(battle(0xb1, 90), 0, ''), cave=(battle(0x6b, 3, where=CAVE), 0, ''), cavestrong=(battle(0x6b, 90, where=CAVE), 0, ''),
    trainer=(battle(225), 0, ''), leader=(battle(200+34, where=CAVE), 0, ''), ghost=(battle(0x19, 20, where=TOWER), 0, ''),
    win=(battle(0xb1, 40, then=fight('wEnemyMon')), 0, ''), lose=(battle(0xb1, 40, then=fight('wBattleMon')), 0, ''),
    beat=(battle(225, number=4, then=fight('wEnemyMon', 4000)), 0, ''), catch=(battle(0x03, 40, then=ball), 0, ''),
)

def torn(x, have, h=144):
    """the original changes palettes and scroll while the picture is drawn; the port, between two
    pictures. x is fine if its top and its bottom are in pictures of the port"""
    top = bottom = 0; n = len(x)
    for y in have:
        while top < h and x[top*160:top*160+160] == y[top*160:top*160+160]: top += 1
        while bottom < h and x[n-bottom*160-160:n-bottom*160] == y[n-bottom*160-160:n-bottom*160]: bottom += 1
        if top + bottom >= h: return True
    return False

def shoot(kind, names):
    fixed = Tester(kind); rich(fixed); s = fixed.state(); free = Tester(kind, 0xb5) # the title screen needs numbers that change
    for name in names:
        setup, n, keys = FILMS[name]; t = free if setup in (reset, new) else fixed; t.load(s) if t is fixed else None; t.late = []; t.seen = {}
        low = t.addr('wStack') - 207 # the port has a smaller stack: how much of it is never used?
        if kind == 'gg': t.poke(low, *[0xa5]*110)
        try: setup(t); film(t, n, keys)
        except Exception as e: print(kind, name, 'stopped:', repr(e), flush=True)
        if kind == 'gg': u = t.peek(low, 110); print(f'{name}: {110 - len(u.lstrip(bytes([0xa5])))} bytes of stack to spare', flush=True)
        t.report(name, 5); (ROOT/f'build/film_{name}.{kind}').write_bytes(pickle.dumps(list(t.seen)))

if __name__ == '__main__':
    todo = sys.argv[1:] or list(FILMS); pids = []
    order = sorted(todo, key=lambda n: -FILMS[n][1])
    for k in ('gb', 'gg'):
        for part in (0, 1):
            pid = os.fork()
            if not pid: shoot(k, order[part::2]); os._exit(0)
            pids.append(pid)
    assert not any([os.waitpid(p, 0)[1] for p in pids]), 'a game crashed'
    shots = []; pic = lambda z: (b''.join(bytes((v*85,))*3 for v in z), 160, 144)
    for name in todo:
        a, b = ([zlib.decompress(z) for z in pickle.loads((ROOT/f'build/film_{name}.{k}').read_bytes())] for k in ('gb', 'gg'))
        near = lambda x, z: min((sum(p != q for p, q in zip(x[::7], y[::7])), i) for i, y in enumerate(z))
        for what, p, q in (('missing', a, b), ('only in the port', b, a)):
            have = set(q); odd = [x for x in p if x not in have]; odd = sorted(((*near(x, q), x) for x in odd if not torn(x, have)), key=lambda o: -o[0])
            print(f'{name}: {len(odd)} of {len(p)} {what}, worst {[o[0]*7 for o in odd[:6]]}')
            for _, i, x in odd[:6]: shots += [pic(x), pic(q[i])]
            shots += [(bytes(160*144*3), 160, 144)]*(-len(shots) % 12)
    if shots: sheet(shots, str(ROOT/'build/films.png'), 12)
