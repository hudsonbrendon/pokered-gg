#!/usr/bin/env python3
"""Menus and special screens, in the two games. A step is "label: keys"; the screen is compared when it stops
changing. Usage: tools/check_screens.py [substring of scene names]   -> build/screens.png shows what differs"""
from check_maps import *
MONS = [(0xb0, 15, (10, 45, 52, 99)), (0x94, 50, (100, 149, 148)), (0x24, 36, (16, 19, 98)), (0x6e, 60, (57, 95, 34, 133)), (0x83, 70, (94, 129, 105)), (0x84, 100, (156, 34))]
ITEMS = [(5, 1), (0x28, 9), (4, 99), (0x14, 5), (6, 1), (0x45, 1), (0xc4, 1), (0x4c, 1), (0x0a, 3)]

def rich(t):
    """a party of six, items, badges, a full Pokedex, money and a box with mons"""
    t.party(*MONS); p = t.poke
    p('wNumBagItems', len(ITEMS), *(v for it in ITEMS for v in it), 0xff)
    p('wNumBoxItems', 2, 0x14, 9, 0x13, 3, 0xff)
    p('wPlayerMoney', 0x12, 0x34, 0x56); p('wPlayerCoins', 0x09, 0x90); p('wObtainedBadges', 0xff); p('wTownVisitedFlag', 0xff, 0x07)
    p('wPokedexOwned', *[0xff]*18, 0x7f); p('wPokedexSeen', *[0xff]*18, 0x7f); p(t.addr('wEventFlags')+4, 0x20)
    p('wPlayTimeHours', 12); p('wPlayTimeMinutes', 34); p('wCurrentBoxNum', 0x80)
    p('wBoxCount', 3, 0x99, 0x54, 0x0e, 0xff); m = t.peek('wPartyMon1', 33)
    for i, sp in enumerate((0x99, 0x54, 0x0e)):
        p(t.addr('wBoxMons')+33*i, sp, *m[1:]); p(t.addr('wBoxMonOT')+11*i, 0x80, 0x50); p(t.addr('wBoxMonNicks')+11*i, 0x81+i, 0x82, 0x50)

BEDROOM, POKECENTER, MART, CORNER, TRADER = (38, 4, 3, 6), (58, 7, 13, 4), (56, 4, 2, 5), (135, 10, 17, 15), (0x30, 5, 4, 2)
SCENES = dict(
    start=(BEDROOM, ['menu: start', 'party: down a', 'party menu: a', 'switch: down a', 'switched: down down a 60', 'status 1: a up a', 'status 2: a',
                     'back: a', 'mon 6: up a', 'stats: a', 'moves: a', 'out: b b']),
    fly=(BEDROOM, ['menu: start', 'party: down a down a', 'teleport: a']),
    dex=(BEDROOM, ['menu: start', 'list: a', 'far: right right right right right right right', 'choice: a', 'data: a', 'text 2: a', 'back: a', 'area: down down a', 'print?: a', 'out: b b']),
    bag=(BEDROOM, ['menu: start', 'bag: down down a', 'end of list: down down down down down down down down down', 'use/toss: up a', 'toss: down a a', 'sure: a', 'tossed: a a', 'map: up up up up up up up up up a a',
                   'next town: up', 'town 3: up up up', 'out: b', 'candy: down a a', 'level up: a', 'stats: a']),
    card=(BEDROOM, ['menu: start', 'card: down down down a', 'out: a']),
    options=(BEDROOM, ['menu: start', 'options: up up a', 'changed: right down right down left', 'out: b']),
    save=(BEDROOM, ['menu: start', 'save: up up up a', 'saving: a', 'saved: 60']),
    itempc=((38, 4, 0, 2), ['pc: up a', 'menu: a', 'withdraw: a', 'how many: a up', 'done: a']),
    billspc=(POKECENTER, ['pc: up a', 'menu: a', 'bill: a a', 'menu 2: a', 'withdraw: a', 'choice: a', 'stats: down a', 'stats 2: a', 'back: a', 'take: up a', 'full: a', 'box: b down down down a', 'boxes: a a a']),
    oakspc=(POKECENTER, ['pc: up a', 'menu: a', 'oak: down down a a', 'rate: a a', 'rating: a']),
    leaguepc=(POKECENTER, ['pc: up a', 'menu: a', 'off: down down down down a']),
    mart=(MART, ['clerk: left a', 'menu: a', 'buy: a', 'item: a', 'three: up up', 'price: a', 'bought: a', 'back: a b', 'sell: down a', 'list: a', 'price: down down a a']),
    heal=((41, 7, 3, 3), ['nurse: up a', 'choice: a', 'yes: a', 'healed: 200', 'bye: a']),
    trade=(TRADER, ['kid: up a', 'text 2: a', 'choice: a', 'party: a']),
    naming=(BEDROOM, []),
)

def play(t, scene):
    where, steps = SCENES[scene]; n, w, x, y = where; t.warp(n, w, x, y); r = []
    for step in steps:
        label, keys = step.split(':')
        for k in keys.split():
            if k.isdigit(): t.run(int(k))
            else: t.tap(k, hold=6, rest=26)
        t.settle(10, 40, 600); r.append((f'{scene}/{label}', t.grays()))
        t.report(f'{scene}/{label}')
    return r

if __name__ == '__main__':
    todo = [s for s in SCENES if ''.join(sys.argv[1:2]) in s]
    def run(t):
        rich(t); s = t.state(); r = []
        for scene in todo: t.load(s); r += play(t, scene)
        return r
    sys.exit(not pairs(run, 'screens'))
