# pokered-gg

Pokémon Red and Blue running natively on the Sega Game Gear. Not an emulator: the
[pret/pokered](https://github.com/pret/pokered) disassembly is translated to the Z80 and its video, sound, save and
input code is replaced by code for the Game Gear. The other games have their own repositories:
[Blue](https://github.com/hudsonbrendon/pokeblue-gg) and [Yellow](https://github.com/hudsonbrendon/pokeyellow-gg).

**This repository contains no game data**: no ROM, graphics, text, music or maps. It holds the translator, the new
code and the edits; the game itself comes from a pokered checkout that you provide. No ROM is distributed: please do
not ask for one, and do not post one in the issues.

## What works

Red and Blue run on a real Game Gear. Every scene from the
opening to the credits was compared with the original in an emulator, but nobody has played it from start to finish
yet. Maps, menus, battles, move animations, evolution, in-game trades, slots, fishing, surfing, Fly, the save file with
its 12 boxes. In colour, with palettes chosen per tileset, Pokémon
and screen. The picture is 160x144 on both machines, so nothing is cut or scaled.

What is different from the original:

- No link cable. The Cable Club attendant behaves as if nobody were at the other end.
- The Hall of Fame keeps the last 9 teams instead of 50. The save has to fit in 16 KB.
- Pulse duty cycles do not exist on the PSG, and notes below 109 Hz play one octave higher.
- Button 2 is A, button 1 is B. Hold button 1 and press START for SELECT (it swaps moves and items). Both buttons and
  START together reset the game, as on the Game Boy.
- No printer, no Super Game Boy.

## Requirements of the cartridge

1 MB of ROM behind the standard Sega mapper and 16 KB of battery-backed RAM at `$8000` (`$FFFC` bit 3). Nothing else is
written: no other cartridge register is touched.

## Building

You need Python 3 and:

| Path | What |
| --- | --- |
| `ref/pokered` | a checkout of pret/pokered in which `make red` has been run (its `.2bpp`, `.pic` and `.sym` files are used). Tested with commit `fb444ff0` |
| `ref/rgbds` | `rgbasm` and `rgblink` 1.0.x |

```
git clone https://github.com/pret/pokered ref/pokered
git -C ref/pokered checkout fb444ff0ae97dd6f020243b053e8ac42eb5878a5
# put rgbasm, rgblink, rgbfix and rgbgfx 1.0.x in ref/rgbds
PATH="$PWD/ref/rgbds:$PATH" make -C ref/pokered red
python3 tools/build.py        # -> build/pokered.gg
```

For Blue: `make blue` in `ref/pokered`, then `GAME=blue python3 tools/build.py` -> `build/pokeblue.gg`. The checks below take
`GAME=blue` too.

The SHA-1 of the ROM that was tested on the console is `ecfe8e3c00a3f403e4d69da301d2cd826a7d4092`.
Blue gives `ce21c38982ae3ee402552d6f25ebd8970d54f5b7`.

## How it is made

`tools/port.py` copies pokered to `gen/`, then applies:

- `src/edits.py`: small replacements in the original source.
- `src/patch/*.asm`: whole routines, by file and label.

  What stays as it was in the original is not repeated here: `;= 3-9` means "lines 3 to 9 of the routine that is being
  replaced". The number next to a label is a hash of that routine, so a change in pokered is noticed.
- The translation of the instructions that the Z80 does not have (`ldh`, `ld [hli]`, `swap`, `ld a, [nn]`...). RGBDS
  still assembles everything; the Z80 opcodes are written as data.

New code is in `src/gg/`:

- `video.asm`: the interrupt handler, tiles and maps. The display is off outside the 144 lines of the picture, which
  leaves 118 lines per frame to write to VRAM.
- `sprites.asm`: the Game Boy mirrors sprites in hardware and the Game Gear does not. Each of the 40 entries owns two
  patterns that are read from ROM, and mirrored, when its tile changes. What does not fit in the V-blank is sent
  slowly while the picture is drawn.
- `color.asm` and `src/colors.py`: palettes. Bit planes 2 and 3 of each tile say which of 4 sub-palettes it uses.
- `sound.asm`: the sound engines still write the registers of the Game Boy, now in RAM; once per frame they are played
  on the PSG.
- `save_ram.asm`, `save_macros.asm` and `src/patch/save.asm`: the packed save.

Memory: slot 0 is ROM bank 0, slot 1 the switchable bank, slot 2 the video code or the save. The I/O registers and
HRAM of the Game Boy (`$FF00-$FFF4`) are plain RAM, because the Game Gear mirrors its RAM there.

## Checks

They play the port and the original side by side, on libretro cores in `ref/cores` (`gearsystem`, `gambatte`,
`genesis_plus_gx`) and with the original that `make red` built in `ref/pokered`.

| Script | What it compares |
| --- | --- |
| `tools/check_maps.py` | every map, at its entrances and in the middle |
| `tools/check_screens.py` | the menus, key by key |
| `tools/check_moves.py` | the animation of each of the 165 moves |
| `tools/check_films.py` | everything else that moves: opening, trades, evolution, battles, credits... |
| `tools/check_save.py` | saving, loading, boxes, a damaged save |
| `tools/check_vdp.py` | no comparison: a strict model of the console that starts with random memory, complains about VRAM writes that are too fast for the real chip and about writes to ROM, and presses random keys on random maps |

`check_vdp.py` needs the `z80` package. It exists because emulators forgive what the console does not.

An older attempt at the same idea is [Sanqui/pokeredgg](https://codeberg.org/Sanqui/pokeredgg); no code of it is used
here.

Pokémon is a trademark of Nintendo, Creatures and GAME FREAK. This is a hobby project with no relation to them or to
SEGA.
