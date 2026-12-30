; Which palettes each screen uses. The Super Game Boy coloured rectangles of the screen; here the
; colour belongs to the tile: planes 2 and 3 of its pattern hold a sub-palette number.

; for each SET_PAL_* command: 4 background and 4 object palettes.
; 0-3 = that entry of the PAL_SET packet, $80 + id = always that palette
GGPalCommands:
	db 0, 0, 0, 0,  0, 0, 0, 0 ; BATTLE_BLACK
	db 0, 1, 2, 3,  $80 | GGPAL_obj_red, 2, 3, $80 | GGPAL_obj_red ; BATTLE: HP bars, player, enemy
	db 0, 0, 0, 0,  0, 0, 0, 0 ; TOWN_MAP
	db 0, 1, 1, 1,  0, 0, 0, 0 ; STATUS_SCREEN
	db 0, 1, 1, 1,  0, 0, 0, 0 ; POKEDEX
	db 0, 1, 2, 3,  0, 0, 0, 0 ; SLOTS
	db 0, 1, 2, 2,  2, 2, 2, 2 ; TITLE_SCREEN
	db 0, 0, 0, 0,  0, 0, 0, 0 ; NIDORINO_INTRO
	db 0, 0, 0, 0,  0, 0, 0, 0 ; GENERIC
	db 0, 0, 0, 0,  0, 0, 0, 0 ; OVERWORLD: see GGTilesetPalettes
	db 0, 1, 2, 3,  0, 0, 0, 0 ; PARTY_MENU
	db 0, 0, 0, 0,  0, 0, 0, 0 ; POKEMON_WHOLE_SCREEN
	db 0, 0, 0, 0,  0, 1, 2, 3 ; GAME_FREAK_INTRO
	db 0, 1, 2, 3,  0, 0, 0, 0 ; TRAINER_CARD

; hl = PAL_SET packet: a command byte, then four palette ids (words)
GGSetPalettes::
	inc hl
	ld a, [gPalCmd]
	cp SET_PAL_OVERWORLD
	jr z, .overworld
	ld e, a
	ld d, 0
	ex_de_hl ; de = packet
	add hl, hl
	add hl, hl
	add hl, hl
	ld bc, GGPalCommands
	add hl, bc
	ld bc, gPals
.palette
	ld a, [hli]
	push hl
	bit 7, a
	jr nz, .fixed
	add a
	ld l, a
	ld h, 0
	add hl, de
	ld a, [hl]
.fixed
	and $7f
	pop hl
	ld [bc], a
	inc bc
	ld a, c
	cp LOW(gPals + 8)
	jr nz, .palette
	; rows with an HP bar that does not use sub-palette 0
	ld a, [gPalCmd]
	cp SET_PAL_PARTY_MENU
	jr z, .done ; UpdatePartyMenuBlkPacket has set them
	push af
	call GGClearRowSubs
	pop af
	cp SET_PAL_BATTLE
	jr nz, .done
	ld a, 1
	ld [gRowSub + 2], a
.done
	ld a, 1
	ld [gPalDirty], a
	ret
.overworld
	push hl
	call GGClearRowSubs
	ld a, [wCurMapTileset]
	ld l, a
	ld h, 0
	ld d, h
	ld e, l
	add hl, hl
	add hl, hl
	add hl, de
	ld de, GGTilesetPalettes
	add hl, de
	pop de
	ld bc, gPals
.background
	ld a, [hli]
	inc a
	jr nz, .notTown
	ld a, [de]
	add NUM_SGB_PALS + 1
.notTown
	dec a
	ld [bc], a
	inc bc
	ld a, c
	cp LOW(gPals + 4)
	jr nz, .background
	ld a, [hl]
	ld [gPals + 7], a
	ld a, GGPAL_obj_red
	ld [gPals + 4], a
	ld a, GGPAL_obj_blue
	ld [gPals + 5], a
	ld a, GGPAL_obj_brown
	ld [gPals + 6], a
	jr .done

GGClearRowSubs::
	ld hl, gRowSub
	ld b, HP_ROWS
	xor a
	ld [gMapFlags], a
.loop
	ld [hli], a
	djnz .loop
	ret

; the move animation [wAnimationID] is about to start: paint its sprites according to the type of the move
GGMoveColour::
	ld a, [gPalCmd]
	cp SET_PAL_BATTLE
	ret nz
	ld a, [wAnimationID]
	dec a
	cp NUM_ATTACKS
	ld b, GGPAL_obj_red ; Poke Balls and the like
	jr nc, .set
	ld hl, GGMovePalettes
	ld e, a
	ld d, 0
	add hl, de
	ld b, [hl]
.set
	ld a, b
	ld [gPals + 4], a
	ld [gPals + 7], a
	ld a, 1
	ld [gPalDirty], a
	ret

; a = sub-palette of the next background tiles sent to VRAM
GGSetPlanes::
	rrca
	ld l, a
	sbc a ; bit 0
	bit 0, l
	ld l, a
	ld h, 0
	jr z, .plane3
	dec h
.plane3
	ld_mem_hl gPlanes
	ret

; planes for a picture at the GB address hl: $9000 (front) = 3, $9310 (back) = 2, others 0
GGPicPlanes::
	push hl
	ld a, h
	cp HIGH(vFrontPic)
	ld a, 0
	jr c, .set
	ld a, h
	cp HIGH(vBackPic)
	jr c, .front
	jr nz, .back
	ld a, l
	cp LOW(vBackPic)
	jr nc, .back
.front
	ld a, 3
	jr .set
.back
	ld a, 2
.set
	call GGSetPlanes
	pop hl
	ret

; a = first background tile (as in the tile map), c = count, b = sub-palette. Changes tiles that are
; already in VRAM; works during the frame too.
GGSetTileSub::
	push af
	ld a, b
	call GGSetPlanes
	ld_de_mem gPlanes
	pop af
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, hl
	set 6, h
	inc hl
	inc hl
	di
.tile
	ld b, TILE_HEIGHT
.row
	vdp_addr_hl
	ld a, e
	out_a VDP_DATA
	inc hl
	inc hl
	inc hl
	inc hl
	ld a, d
	out_a VDP_DATA
	djnz .row
	dec c
	jr nz, .tile
	ei
	xor a
	jp GGSetPlanes

; screens with more than one palette. hl = list of first tile, count, sub-palette; count 0 ends it
GGPaintTiles::
	ld a, [hli]
	ld c, [hl]
	inc hl
	ld b, [hl]
	inc hl
	inc c
	dec c
	ret z
	push hl
	call GGSetTileSub
	pop hl
	jr GGPaintTiles

GGTitleTiles::
	db $60, 10, 1 ; "Red Version"
	db $41, 14, 2 ; copyright
	db 0, 0, 0
GGSlotTiles::
	db $01, $0d, 1 ; frame
	db $0e, 2, 1 ; 3 coins
	db $10, 2, 2 ; 2 coins
	db $12, 2, 3 ; 1 coin
	db $18, $0d, 1
	db 0, 0, 0
GGTrainerCardTiles::
	db $00, $1c, 0 ; the player
	db $2c, 4, 1 ; the badges
	db $34, 4, 3
	db $3d, 1, 2
	db $3e, 1, 1
	db $3f, 1, 3
	db $44, 4, 2
	db $4c, 4, 3
	db $54, 4, 2
	db $5c, 4, 1
	db 0, 0, 0

; copies of the HP bar tiles ($63-$6b) with the other three sub-palettes, for rows marked in gRowSub
DEF HP_FIRST  EQU $63
DEF HP_TILES  EQU 9
DEF HP_COPIES EQU $150 ; free sprite patterns at VRAM $2a00

GGLoadHPBars:
	ld hl, $4000 | (HP_COPIES * 32)
	vdp_addr_hl
	ld a, 1
.palette
	push af
	call GGSetPlanes
	ld_de_mem gPlanes
	ld hl, HPBarTiles
	lb bc, HP_TILES * TILE_HEIGHT, VDP_DATA
.row
	ld a, [hli]
	out_a VDP_DATA
	ld a, [hli]
	out_a VDP_DATA
	out_c_e
	out_c_d
	djnz .row
	pop af
	inc a
	cp 4
	jr nz, .palette
	ret
HPBarTiles: INCBIN "gfx/font/font_battle_extra.2bpp", (HP_FIRST - $62) * TILE_SIZE, HP_TILES * TILE_SIZE

; a:hl = tileset graphics, de = vTileset, bc = size (display off)
GGLoadTileset::
	ldh [hROMBankTemp], a
	ldh a, [hLoadedROMBank]
	push af
	ldh a, [hROMBankTemp]
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	push hl
	ld a, [wCurMapTileset]
	ld l, a
	ld h, 0
	add hl, hl
	ld bc, GGTilesetSubs
	add hl, bc
	ld c, [hl]
	inc hl
	ld b, [hl]
	pop hl
	ld a, MAP_TILESET_SIZE / 4
.four
	push af
	ld a, [bc]
	inc bc
	push bc
	ld c, 4
.tile
	push af
	push bc
	push hl
	call GGSetPlanes
	pop hl
	ld b, 1
	di
	call GGPutTiles
	ei
	pop bc
	pop af
	rrca
	rrca
	dec c
	jr nz, .tile
	pop bc
	pop af
	dec a
	jr nz, .four
	; the flower is sent again by its animation
	ld a, [wCurMapTileset]
	and a
	ld a, 0
	jr nz, .flower
	inc a ; green
.flower
	ld [gFlowerSub], a
	call GGReadGrass
	xor a
	call GGSetPlanes
	pop af
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret

; gGrass = pixels of the grass tile that hide a sprite: all but colour 0
GGReadGrass:
	xor a
	ld b, TILE_HEIGHT
	ld hl, gGrass
.clear
	ld [hli], a
	djnz .clear
	ld a, [wGrassTile]
	cp $ff
	ret z
	ld l, a
	ld h, HIGH(vTileset) >> 4
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, hl
	di
	call GGReadPattern
	ei
	ld hl, gTileBuf
	ld de, gGrass
	ld b, TILE_HEIGHT
.row
	ld a, [hli]
	or [hl]
	inc hl
	inc hl
	inc hl
	ld [de], a
	inc de
	djnz .row
	ret

INCLUDE "data/sgb/sgb_palettes.asm"
INCLUDE "gg/color_data.asm"
