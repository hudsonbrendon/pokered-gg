"""Line edits of the disassembly: (file, old, new[, expected count]).

`old` is a text, or (first line, number of lines, hash) for a longer passage. In `new`, `;= 2-5` keeps lines 2 to 5 of it."""
import os, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'src'))
import colors

EDITS = [
    ('includes.asm', 'INCLUDE "constants/hardware.inc"\n',
     'INCLUDE "constants/hardware.inc"\nINCLUDE "gg/macros.asm"\nINCLUDE "gg/vram.asm"\n'),
    ('includes.asm', 'INCLUDE "constants/menu_constants.asm"\n', 'INCLUDE "constants/menu_constants.asm"\nINCLUDE "gg/save_macros.asm"\n'),
    ('constants/hardware.inc', 'def rROMB equ $2000', 'def rROMB equ $fffe ; Sega mapper, slot 1'),
    ('constants/hardware.inc', 'def rIE equ $FFFF', 'def rIE equ $FF4C ; $FFFF is the slot 2 page'),
    ('home.asm', ('SECTION "NULL", ROM0\n', 4, 'e5df02f6'), 'INCLUDE "gg/boot.asm"\n'),
    ('ram.asm', 'INCLUDE "ram/vram.asm"\n', 'INCLUDE "gg/ram.asm"\n'),
    # unused gaps of the save-data block, given to the port
    ('ram/wram.asm', '\tds 78\n', ''),
    ('ram/wram.asm', ('; the stack grows downward\n', 2, 'c260f0eb'), """; the stack grows downward
	ds $d0 - 1
"""),
    ('ram/wram.asm', ('wMonHLearnset:: flag_array NUM_TMS + NUM_HMS\n', 2, '57aa5a80'), """;= 1
wMonHPicBank:: db
"""),
    ('ram/wram.asm', 'wPartyMenuBlkPacket:: ds $30\n', """wPartyMenuBlkPacket:: ds 15 ; the rest of wPalPacket
gRowSub:: ds HP_ROWS ; sub-palette (1-3) of the HP bar on each row of the screen, 0 = none
	ds $30 - 15 - HP_ROWS
"""),
    # the code grew a little: these three are only reached through far calls
    ('main.asm', 'INCLUDE "engine/movie/evolution.asm"\n', '\nSECTION "Evolution", ROMX\n\nINCLUDE "engine/movie/evolution.asm"\n'),
    ('data/icon_pointers.asm', ('\tdw \\1 tile \\2\n', 4, 'bbb0d774'), """	db \\4, \\3, BANK(\\1) ; an entry of gObjSrc
;= 1
"""),
    ('engine/gfx/mon_icons.asm', 'INCLUDE "data/icon_pointers.asm"\n', 'INCLUDE "data/icon_pointers.asm"\nMonPartySpritePointersEnd::\n'),
    ('data/icon_pointers.asm', 'MonPartySpritePointers:\n', 'MonPartySpritePointers::\n'),
    # the ghost of the Tower is drawn without a mon header: tell where its picture is
    ('engine/battle/core.asm', ('\tld [hl], b\n', 2, 'd1ca0859'), """;= 1
	ld a, BANK(GhostPic)
	ld [wMonHPicBank], a
;= 2
"""),
    # 10 sprites on a line are too many: the letters of GAME FREAK go to the background
    ('engine/movie/splash.asm', '\tld hl, GameFreakLogoOAMData\n', """\thlcoord 5, 10
	ld de, GameFreakLetters
	ld c, GameFreakLettersEnd - GameFreakLetters
.letter
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .letter
	ld hl, GameFreakLogoOAMData
"""),
    ('engine/movie/splash.asm', 'GameFreakLogoOAMData:\n', 'GameFreakLetters:\n\tdb $80, $81, $82, $83, 0, $84, $85, $83, $81, $86\nGameFreakLettersEnd:\n\nGameFreakLogoOAMData:\n'),
    # GGCreditsClearColumn hides the text instead of the window
    ('engine/movie/credits.asm', ('\tldh a, [rWX]\n', 5, 'e6c35217'), """;= 4-5
	ld a, 7
	ldh [rWX], a
"""),
    # screens with several palettes
    ('engine/movie/title.asm', ('\tcall LoadScreenTilesFromBuffer2\n', 2, '4e7fb399'), """;= 1
	ld hl, GGTitleTiles
	call GGPaintTiles
;= 2
"""),
    ('engine/slots/slot_machine.asm', ('\tcall LoadSlotMachineTiles\n', 2, '42c82003'), """;= 1
	ld hl, GGSlotTiles
	call GGPaintTiles
;= 2
"""),
    # hl is the name of the place, in ROM: a flash cartridge should not see writes there
    *[('engine/items/town_map.asm', '\tpush hl\n\tcall TownMapCoordsToOAMCoords\n'+n, '\tpush hl\n\tld hl, wPalPacket ; free during the map\n\tcall TownMapCoordsToOAMCoords\n'+n)
      for n in ('\tld a, $4\n', '\tcall WritePlayerOrBirdSpriteOAM\n')],
    # the player of the diploma stands behind the text
    ('engine/events/diploma.asm', ('\tcall Delay3\n', 3, 'c5c1a95b'), """	ld a, $10
	ld [gMapFlags], a
;= 1-3
"""),
    ('engine/menus/start_sub_menus.asm', '\tpredef DrawBadges\n', '\tpredef DrawBadges\n\tld hl, GGTrainerCardTiles\n\tcall GGPaintTiles\n'),
    # save: see patch/save.asm
    ('ram.asm', 'INCLUDE "ram/sram.asm"\n', 'INCLUDE "gg/save_ram.asm"\n'),
    ('constants/pokemon_data_constants.asm', 'DEF HOF_TEAM_CAPACITY EQU 50', 'DEF HOF_TEAM_CAPACITY EQU 9'),
    ('constants/pokemon_data_constants.asm', 'DEF HOF_MON           EQU $10', 'DEF HOF_MON           EQU 13 ; species, level and a nickname, without padding'),
    # colours: see gg/color.asm
    ('home/palettes.asm', ('\tld a, [wOnSGB]\n', 4, '07b0058c'), ';= 4\n'),
    ('engine/battle/animations.asm', 'SetAnimationPalette:\n', 'SetAnimationPalette:\n\tcall GGMoveColour\n'),
    ('engine/gfx/palettes.asm', '\tjp z, UpdatePartyMenuBlkPacket\n', '\tjp z, UpdatePartyMenuBlkPacket\n\tld [gPalCmd], a\n'),
    ('home/overworld.asm', ('\tld a, [wTilesetBank]\n', 2, '3417cfe6'), """;= 1
	jp GGLoadTileset
"""),
    ('engine/gfx/sprite_oam.asm', ('\tand $80\n', 3, 'd2cbe566'), """;= 1
	swap a ; OAM_GRASS
;= 2-3
	push hl
	dec e
	dec e
	ld a, [de] ; [x#SPRITESTATEDATA1_PICTUREID]
	inc e
	inc e
	add LOW(GGSpritePalettes)
	ld l, a
	ld a, HIGH(GGSpritePalettes)
	adc 0
	ld h, a
	ldh a, [hSpritePriority]
	or [hl]
	ldh [hSpritePriority], a
	pop hl
"""),
    ('engine/gfx/sprite_oam.asm', ('\tld a, [hl]\n', 8, '4595ece2'), """	push bc
	ldh a, [hSpritePriority]
	bit BIT_SPRITE_UNDER_GRASS, [hl]
	jr nz, .lowerHalf
	res 3, a ; OAM_GRASS
.lowerHalf
	ld b, a
;= 1
	and ~UNDER_GRASS
	or b
	pop bc
;= 7-8
"""),
    ('engine/battle/animations.asm', ('\tld a, d\n', 5, 'c75a00aa'), """;= 1-2
	ld a, OAM_SUB_1 ; the palette of the player's mon
;= 4-5
"""),
    # pictures
    ('data/pokemon/mew.asm', ('MewPicFront:: INCBIN "gfx/pokemon/front/mew.pic"\n', 2, '10307537'), ''),
    ('main.asm', 'INCLUDE "gfx/player.asm"\n', ''),
    ('home/pokemon.asm', ('.specialID\n', 2, '33c38d05'), """;= 1
	ASSERT BANK(FossilKabutopsPic) == BANK(GhostPic) && BANK(GhostPic) == BANK(FossilAerodactylPic)
	ld a, BANK(GhostPic)
	ld [wMonHPicBank], a
;= 2
"""),
    # 28-row background map
    ('home/overworld.asm', ('\tld a, [wMapViewVRAMPointer]\n', 9, '41f8ee48'), """	push bc
	ld bc, $40
	call GGMoveMapView
	pop bc
"""),
    ('home/overworld.asm', ('\tld a, [wMapViewVRAMPointer]\n', 9, '2166406d'), """	push bc
	ld bc, -$40
	call GGMoveMapView
	pop bc
"""),
    ('home/overworld.asm', ('\tldh a, [hSCY]\n', 3, 'ea8acc75'), '\tcall GGScrollMapY ; update background scroll Y\n'),
    # copies of wTileMap to VRAM with the LCD off
    ('home/overworld.asm', ('\tld b, SCREEN_HEIGHT\n', 17, '3cac9e98'), """;= 1
	di
	call GGMapRows
	ei
"""),
    ('engine/battle/core.asm', ('\tld bc, TILEMAP_AREA\n', 8, '24ea1880'), """	ld bc, 2 * TILEMAP_AREA ; vBGMap1 too: its borders show when the screen shakes
;= 3
	call FillMemory
"""),
    ('engine/battle/core.asm', ('\tld b, SCREEN_HEIGHT\n', 17, '2c00a04c'), """;= 1
	di
	call GGMapRows
	ei
"""),
    # scanline effects
    *[(f, '\tldh [rSCX], a\n', '\tcall GGSplitSCX\n') for f in ('engine/battle/core.asm', 'engine/movie/title.asm',
      'engine/movie/title2.asm', 'engine/movie/credits.asm', 'scripts/VermilionDock.asm')],
    # the logo bounces with the whole background: only the logo is on it meanwhile
    ('engine/movie/title.asm', ('\tld a, HIGH(vBGMap0 + $300)\n', 2, '8dd345b5'), ''),
    ('engine/movie/title.asm', ('\tld a, $40\n', 3, '41f34bef'), """;= 3
	hlcoord 0, 8
	ld bc, 10 * SCREEN_WIDTH
	ld a, ' '
	call FillMemory
"""),
    ('engine/movie/hall_of_fame.asm', ('\tld a, $d0\n', 2, '776180e4'), """	ld a, GG_MAP_ROWS * TILE_HEIGHT - 48
;= 2
"""),
    ('engine/movie/trade2.asm', '\thlcoord 5, 0\n', '\thlcoord 5, 10\n'),
    ('engine/movie/trade2.asm', '\thlcoord 9, 0\n', '\thlcoord 9, 10\n'),
    ('engine/movie/trade2.asm', '\thlcoord 5, 2\n', '\thlcoord 5, 12\n'),
    ('engine/movie/trade2.asm', '\thlcoord 8, 4\n', '\thlcoord 8, 14\n'),
    ('engine/movie/trade2.asm', '\thlcoord 8, 6\n', '\thlcoord 8, 16\n'),
    # no decompression buffers
    *[(f, '\tld hl, sSpriteBuffer1\n\tld de, sSpriteBuffer0\n\tld bc, 2 * SPRITEBUFFERSIZE\n\tcall CopyData\n', '')
      for f in ('engine/movie/hall_of_fame.asm', 'engine/movie/oak_speech/oak_speech.asm')],
    ('engine/battle/core.asm', ('\tld a, RAMG_SRAM_ENABLE\n', 6, '04b04608'), """;= 5
	ld de, vBackPic
"""),
    ('engine/battle/core.asm', ('\tcall CopyVideoData\n', 3, 'cc65affc'), ';= 1\n'),
]

def transform(files):
    f = 'engine/movie/splash.asm' # the letters of GAME FREAK, now in the background
    files[f], n = re.subn(r'\tdbsprite +\d+, 12, .*\$8[0-6], 0\n', '', files[f]); assert n == 9, n
    f = 'data/sgb/sgb_palettes.asm'
    files[f] = re.sub(r'\bRGB\b', 'GGRGB', files[f]).replace('31,29,31', '31,31,31').replace('SuperPalettes:', 'SuperPalettes::')
    f = 'engine/gfx/palettes.asm'
    for inc in ('data/sgb/sgb_palettes.asm', 'data/sgb/sgb_border.asm'):
        assert inc in files[f]; files[f] = files[f].replace(f'INCLUDE "{inc}"\n', '')
    files['gg/color_data.asm'] = colors.assembly(ROOT/'ref/pokered')
    # VRAM labels become constants: VRAM is not in the CPU's address space
    sym = {}
    for l in (ROOT/f"ref/pokered/poke{os.environ.get('GAME', 'red')}.sym").read_text().split('\n'):
        m = re.match(r'00:([89][0-9a-f]{3}) (v\w+)$', l)
        if m: sym[m[2]] = m[1]
    files['gg/vram.asm'] = ''.join(f'DEF {k} EQU ${v}\n' for k, v in sym.items())
    del files['ram/vram.asm']
    files['gfx/pics.asm'] = (ROOT/'build/pics.asm').read_text()
    # the padding byte of the base stats becomes the bank of both pictures
    for f in [f for f in files if f.startswith('data/pokemon/base_stats/')]:
        front, back = re.search(r'dw (\w+PicFront), (\w+PicBack)', files[f]).groups()
        files[f], n = re.subn(r'db \S+ ; padding', f'ASSERT BANK({front}) == BANK({back})\n\tdb BANK({front})', files[f])
        assert n == 1, f
    pics = re.findall(r'pic_money (\w+),', files['data/trainers/pic_pointers_money.asm'])
    files['gg/trainer_pics.asm'] = 'TrainerPicBanks::\n' + ''.join(f'\tdb BANK({p})\n' for p in pics)

    # sound engines 1 and 3 are the same code: share one routine so their banks do not overflow
    f, a, b = 'audio/engine_%d.asm', 'Audio%d_InitPitchSlideVars:', 'Audio%d_ApplyDutyCyclePattern:'
    for n in (1, 3):
        t = files[f % n]; i, j = t.index('\n'+a % n)+1, t.index('\n'+b % n)+1
        body, files[f % n] = t[i:j], t[:i] + t[j:]
        if n == 1: files['gg/audio_shared.asm'] = body.replace('Audio1_InitPitchSlideVars:', 'Audio1_InitPitchSlideVars::\nAudio3_InitPitchSlideVars::')

    # RAM: bytes the disassembly marks as unused, outside unions and script/battle blocks
    f = 'ram/wram.asm'; out, depth, skip = [], 0, False
    for l in files[f].split('\n'):
        s = l.strip()
        depth += (s == 'UNION') - (s == 'ENDU')
        if s in ('wBattleStatusData::', 'wGameProgressFlags::'): skip = True
        if s in ('wBattleStatusDataEnd::', 'wGameProgressFlagsEnd::'): skip = False
        if depth == 0 and not skip and re.match(r'ds \d+$', s): continue
        out.append(l)
    files[f] = '\n'.join(out)
