"""The opening of the game, up to the first battle. Shared by the checks."""
from play import *
def to_pallet(p):
    p.new_game(); p.walk('right1 up5 right3'); p.run(60); p.walk('down5 left4 down1'); p.walk('down1')
def to_lab(p):
    to_pallet(p); p.walk('right5 up6'); p.run(60)
    p.until(lambda: p.peek('wCurMap') == 40, 'a', 30)          # Oak leads the way
    p.until(lambda: p.peek('wOaksLabCurScript') >= 6, 'a', 30)  # everybody has talked
    p.run(60)
def to_battle(p, ball=0):
    """ball 0-2: Charmander, Squirtle, Bulbasaur"""
    to_lab(p); p.until(lambda: not p.peek('wFontLoaded') & 1, 'b', 30) # the last press may have started another talk
    p.walk('down1 ' + f'right{ball+1}'); p.tap('up', rest=20); p.tap('a', rest=60)
    p.until(lambda: p.peek('wPartyCount') == 1, 'a', 30)
    p.until(lambda: 'nickname' in p.text(), 'a', 30); p.run(60)
    p.until(lambda: p.peek('wOaksLabCurScript') >= 10, 'b', 30); p.run(100)
