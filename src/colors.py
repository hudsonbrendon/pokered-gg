"""Colours of the port: palettes, the palette of every map tile and of every overworld sprite.

A pattern carries a sub-palette number (0-3) in its bit planes 2 and 3. Each tileset names its four
palettes; the first one (.) is also the one of the text, so it goes from white to black."""
import re

W, K = (31, 31, 31), (3, 2, 2)
PALETTES = {  # shades 1 and 2 (0 is white and 3 black unless given)
    'ground': ((27, 24, 18), (18, 15, 12)),
    'green':  ((19, 27, 11), (7, 18, 8)),
    'water':  ((18, 25, 31), (8, 16, 28)),
    'wood':   ((29, 21, 12), (18, 11, 6)),
    'red':    ((31, 19, 17), (24, 6, 6)),
    'gray':   ((22, 22, 24), (12, 12, 15)),
    'rock':   ((25, 19, 13), (15, 10, 7)),
    'purple': ((24, 19, 28), (14, 9, 19)),
    'gold':   ((31, 26, 11), (24, 15, 3)),
    # sprites: skin, light, clothes, outline. OBP0 = $D0 shows shades 0, 1 and 3
    'obj_red':   ((30, 8, 7), (22, 4, 4)),
    'obj_blue':  ((9, 15, 29), (5, 8, 21)),
    'obj_green': ((8, 21, 9), (4, 13, 6)),
    'obj_brown': ((21, 13, 6), (13, 7, 3)),
    # move animations
    'fire': ((31, 22, 6), (29, 7, 2)), 'ice': ((20, 28, 31), (8, 19, 27)), 'psychic': ((31, 19, 25), (27, 7, 16)),
}
SKIN = (31, 26, 20)
# the colour of each town, PAL_ROUTE to PAL_SAFFRON
TOWNS = [(26, 13, 8), (20, 21, 26), (12, 23, 6), (20, 20, 16), (10, 14, 29), (22, 13, 24), (30, 17, 3),
         (8, 24, 16), (30, 12, 20), (26, 8, 5), (18, 10, 22), (27, 23, 3)]

SETS = {  # first palette, then the tiles (hexadecimal) that use the others
'overworld': ('ground', dict(green='03 1D 2C-2E 30 3D 3E 40 41 50-52', water='0A 14', town='05-09 12 15-19 25 26 28 29 38 4C 4D 53 5A 5C 5D')),
'cavern': ('rock', dict(water='14', gray='08 09 0E 0F 18-1B 1E 1F')),
'cemetery': ('purple', dict(gray='03-06 09-0C 13-16 19-1C 22 27 28 37 38 3D 3E')),
'club': ('ground', dict(red='01-03 09 0B-0E 11-13 19 1B-1E 26 27 2A 2B', water='37-3A 3F 42-4A', wood='05-08 0A 10 17 18 1A 34-36')),
'facility': ('gray', dict(green='05-07 0F 15-17 1F 26 36 53 54', water='09 0A 14 19 1A 20 21 30 31 48-4D', ground='01 0D 0E 1E 35 42 44 45 52')),
'forest': ('ground', dict(green='04-07 15-17 20 23-27 2C 30 34-37 39 54-57 5E 5F', water='01 14', wood='08-0C 18-1C 28-2B 38-3C 40-43')),
'gate': ('ground', dict(green='05 06 15 16 25 26 35 36', water='20 21 27 28 2F-31 3C 3F-47 50-57', wood='00 07-0B 17 18 1A 1B 22 23 2A 2B 32 33 3A 48-4B')),
'gym': ('ground', dict(green='03 07 08 17 18 2B-2E 40 41 50 51', water='14 36 37 45-47 55-57 5B-5F', gray='02 0B-0E 12 13 1B-1E 22 23 29-33 38 3B')),
'house': ('ground', dict(green='08 09 0C 0D 18 19 1A-1D 25 2B 2C 35 37 38', water='06 07 16 17 24 2D 2E 34 3D 3E 44 45 48-4B 58-5B', wood='00 04 0E 0F 14 1E 1F 26 29 2A 2F-31 36 39 3A 3C 3F 40-43 50-57')),
'interior': ('ground', dict(water='0B-0E 1B-1E 13 14 23 24 2B 2C 07-0A 17-1A 27-2A 01 02 37-39', wood='00 05 06 15 16 10 20 25 26 35 36 03 04 40 46 47 4A-4E 50-5E 45', green='11 12 21 22')),
'lab': ('ground', dict(water='02-05 12-15 18 19 1C 1D 24 25 45-49 55-59 5A 5B', green='2C-2F 32 33 3C-3F 43 44', wood='00 0A 0B 10 11 1A 1B 22 23 28 29 38 40-42 50-54')),
'lobby': ('ground', dict(water='02 03 12 13 24 25 2A-2F 3A-3F 40-43 50-53 0E 0F 1E 1F 34 35', wood='04 14 15 30 31 27 26 36-39 46-49 55-57 09 19 22 23 32 33 5C 5D', red='20 0A 0B 1A 1B 38 4B-4E')),
'mansion': ('ground', dict(green='08 09 18 19 0E 0F 1E 44 45', water='02 03 12 13 24 25 34 35 40 41 51-54 06 07 16 17', wood='26-29 36-3A 3C 5D 50 32 33 22 23 46 47 55 56 1E')),
'plateau': ('ground', dict(green='07 08 17 18 45', water='14', gray='05 06 0E 0F 15 16 10-12 1D 22 25-29 2B 30 31 0B 1B')),
'pokecenter': ('ground', dict(green='20 21 30 31', water='02 03 12 13 24-27 34 35 2E 2F 3E 3F 38 3A 40-47 4E 4F 50-57 48 4A-4D 58 0E 1E', red='04-06 0C 10 14-19 1C 28 29 5C-5F 59-5B 2A 2B 2C 2D')),
'reds_house': ('ground', dict(green='08 09 18 19 44-47', water='06 07 16 17 24 25 34 35 40-43 20 21 32 33', wood='00 04 14 0A-0D 1A-1D 22 23 28-31 36-3F 26 27')),
'ship_port': ('ground', dict(water='14 32 38', gray='01-13 15-17 1C-31 33-37 39-5F')),
'ship': ('ground', dict(water='01 05 06 11 14-16 25 26 33 02 03 12 13', wood='04 09-0C 19-1D 2C-2F 3A 3D-3F 27-29 37-39 40 41 50 51 5F 4C', red='07 08 17 18 24 34 42 43 48 49 52-55 58 59')),
'underground': ('gray', {}),
}
GG = {'dojo': 'gym', 'mart': 'pokecenter', 'forest_gate': 'gate', 'museum': 'gate', 'reds_house_1': 'reds_house', 'reds_house_2': 'reds_house'}

# palettes 0-2 of the overworld sprites, in the order of constants/sprite_constants.asm
SPRITES = ('obj_red', 'obj_blue', 'obj_brown')
SPRITE_PALETTES = ('.' 'RB' 'NBN' 'RB' 'RN' 'NNB' 'R' 'N' 'R' 'B' 'R' 'N' 'BBB' 'NNN' 'B' 'B' 'RRR' 'R' 'BB' 'R' 'B' 'N' 'B' 'N' 'B' 'N'
                   'RRR' 'N' 'B' 'N' 'B' 'N' 'B' 'BB' 'R' 'N' 'B' 'RR' 'R' 'B' 'N' 'R' 'B' 'R' 'NNN' 'R' 'N' 'B' 'NN' 'NNN')
MOVES = dict(NORMAL='gray', FIGHTING='red', FLYING='ice', POISON='purple', GROUND='wood', ROCK='rock', BUG='green', GHOST='purple',
             FIRE='fire', WATER='water', GRASS='green', ELECTRIC='gold', PSYCHIC_TYPE='psychic', ICE='ice', DRAGON='water')

def palette(name, town=0):
    if name == 'town':
        c = TOWNS[town]; return [W, tuple((a*5 + 31*4)//9 for a in c), tuple(a*7//8 for a in c), K]
    p = PALETTES[name]
    return [SKIN if name.startswith('obj') else W, *p, K]

def tileset(name, town=0):
    """(four palettes, sub-palette of each of the 96 tiles)"""
    first, others = SETS[name]; subs = [0]*96
    for i, ids in enumerate(others.values(), 1):
        for r in ids.split():
            a, _, b = r.partition('-')
            for n in range(int(a, 16), int(b or a, 16)+1): subs[n] = i
    return ([palette(n, town) for n in [first, *others]] + [palette(first)]*3)[:4], subs

def assembly(ref):
    """gg/color_data.asm: the tables that src/gg/color.asm reads. New palettes go after the 37 of the Super Game Boy."""
    trip = lambda c: ','.join(map(str, c))
    out = ['\n; the towns, in the order of the original palettes']
    for i in range(12): out.append('\tGGRGB ' + ', '.join(map(trip, palette('town', i))))
    for n in PALETTES: out += [f'DEF GGPAL_{n} EQU (@ - SuperPalettes) / 8', '\tGGRGB ' + ', '.join(map(trip, palette(n)))]
    names = re.findall(r'const (\w+) ', (ref/'constants/tileset_constants.asm').read_text())
    files = [GG.get(n.lower(), n.lower()) for n in names]
    out += ['', '; 4 background palettes ($ff = the one of the town), and the one of the sprites that use OBP1', 'GGTilesetPalettes:']
    for n, f in zip(names, files):
        ps = [SETS[f][0], *SETS[f][1]]; ps += ps[:1]*(4-len(ps)); assert len(ps) == 4, f
        ps.append('obj_red' if n == 'POKECENTER' else 'obj_green')
        out.append('\tdb ' + ', '.join('$ff' if q == 'town' else f'GGPAL_{q}' for q in ps) + f' ; {n}')
    out += ['', '; sub-palette of each tile, 4 tiles per byte, first tile in the low bits', 'GGTilesetSubs:'] + [f'\tdw GGSubs_{f}' for f in files]
    for f in SETS:
        subs = tileset(f)[1]
        out.append(f'GGSubs_{f}: db ' + ', '.join(str(sum(subs[i+k] << 2*k for k in range(4))) for i in range(0, 96, 4)))
    sprites = re.findall(r'const SPRITE_(\w+)', (ref/'constants/sprite_constants.asm').read_text())
    assert len(sprites) == len(SPRITE_PALETTES), (len(sprites), len(SPRITE_PALETTES))
    out += ['', '; attribute bits of each overworld sprite', 'GGSpritePalettes::']
    out += [f'\tdb {max(0, "RBN".find(c)) * 2} ; {n}' for n, c in zip(sprites, SPRITE_PALETTES)]
    out += ['', 'GGMovePalettes:']
    out += [f'\tdb GGPAL_{MOVES[t]} ; {m}' for m, t in re.findall(r'^\tmove (\w+),.*?,.*?, (\w+),', (ref/'data/moves/moves.asm').read_text(), re.M)]
    return '\n'.join(out) + '\n'
