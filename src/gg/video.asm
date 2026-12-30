; Everything here runs in slot 2 ($8000-$9FFF), always mapped, so any ROM bank can call it.

GGInitVDP::
	in_a VDP_CTRL
	ld hl, GGVDPRegs
	ld b, GGVDPRegsEnd - GGVDPRegs
	ld c, VDP_CTRL
	otir
	; clear VRAM
	ld hl, $4000
	vdp_addr_hl
	ld bc, $4000
.clear
	xor a
	out_a VDP_DATA
	dec bc
	ld a, b
	or c
	jr nz, .clear
	call GGLoadHPBars
	ld a, 1
	ld [gPalDirty], a
	xor a
	ld [gPlanes], a
	ld [gPlanes + 1], a
	; fall through
GGForgetSprites::
	ld hl, gObjSrc
	ld b, gObjSrcEnd - gObjSrc
	call GGInvalidateSprites.zero
	; fall through
GGInvalidateSprites::
	ld hl, gOamKey
	ld b, OAM_COUNT * 2
.zero
	xor a
.loop
	ld [hli], a
	dec b
	jr nz, .loop
	ret
GGVDPRegs:
	db $16, $80 ; mode 4, line interrupts
	db $80, $81 ; display off, no frame interrupt
	db $ff, $82 ; name table $3800
	db $ff, $83
	db $ff, $84
	db $ff, $85 ; sprite attributes $3f00
	db $ff, $86 ; sprite patterns $2000
	db $00, $87 ; border colour
	db $00, $88
	db $00, $89
	db GG_TOP + 144, $8a ; interrupt on the first line below the LCD
GGVDPRegsEnd:

; VRAM part of the interrupt handler. The display is switched off between the last visible line
; and the first one of the next frame: 118 lines of free VRAM access.
GGVideo::
	vdp_reg 1, $80
	call GGScroll
	call GGPalettes
	call AutoBgMapTransfer
	call VBlankCopyBgMap
	call RedrawRowOrColumn
	call VBlankCopy
	call VBlankCopyDouble
	call UpdateMovingBgTiles
	call GGSprites
	vdp_reg 1, $c0
	ld [gObjSlow], a ; not zero
	call GGLateSprites
	xor a
	ld [gObjSlow], a
	ret

GGScroll:
;= home/vblank.asm VBlank 16161bdc 11-14
;= home/vblank.asm VBlank 16161bdc 16-21
	ldh a, [rLCDC]
	ld b, a
	bit B_LCDC_WINDOW, a
	jr z, .background
	ldh a, [rWY]
	cp SCREEN_HEIGHT_PX
	jr nc, .background
	ld d, a
	ldh a, [rWX]
	cp SCREEN_WIDTH_PX + 7
	jr nc, .background
; the window hides the whole background: show its map instead
	add GG_LEFT - 7
	ld e, a
	ld a, 224 - GG_TOP
	sub d
	ld d, a
	bit B_LCDC_WIN_MAP, b
	jr .set
.background
	ldh a, [rSCX]
	ld e, a
	ld a, GG_LEFT
	sub e
	ld e, a
	ldh a, [rSCY]
	cp 224
	jr c, .inRange
	sub 32 ; small negative values: the map is 224 lines tall here
.inRange
	sub GG_TOP
	jr nc, .positive
	add 224
.positive
	ld d, a
	bit B_LCDC_BG_MAP, b
.set
	ld a, $fd
	jr z, .map0
	ld a, $ff
.map0
	out_a VDP_CTRL
	ld a, $82
	out_a VDP_CTRL
	ld a, e
	out_a VDP_CTRL
	ld a, $88
	out_a VDP_CTRL
	ld a, d
	out_a VDP_CTRL
	ld a, $89
	out_a VDP_CTRL
	ret

; ------------------------------------------------------------------ tile maps

; hl = GB map address -> hl = VRAM write address, rows wrapped at 28
MACRO map_to_vram
	add hl, hl
	set 6, h
	ld a, h
	and 7
	cp 7
	jr nz, .ok\@
	ld a, h
	sub 7
	ld h, a
.ok\@
ENDM

AutoBgMapTransfer:
	ldh a, [hAutoBGTransferEnabled]
	and a
	ret z
	ldh a, [hAutoBGTransferDest]
	ld e, a
	ldh a, [hAutoBGTransferDest + 1]
	ld d, a
	ldh a, [hAutoBGTransferPortion]
	and a
	jr z, .top
	dec a
	jr z, .middle
	ld hl, 12 * TILEMAP_WIDTH
	add hl, de
	ex_de_hl
	hlcoord 0, 12
	xor a
	jr .go
.top
	hlcoord 0, 0
	inc a
	jr .go
.middle
	ld hl, 6 * TILEMAP_WIDTH
	add hl, de
	ex_de_hl
	hlcoord 0, 6
	ld a, 2
.go
	ldh [hAutoBGTransferPortion], a
	ld b, SCREEN_HEIGHT / 3
	; fall through

; copies b rows of 20 tiles from hl to the GB map address de
GGMapRows::
	push hl
	push de
	; which row of the screen is it?
	ld de, -wTileMap
	add hl, de
	ld de, gRowSub
	push bc
	ld bc, -SCREEN_WIDTH
.findRow
	add hl, bc
	inc de
	jr c, .findRow
	pop bc
	dec de
	ld_mem_de gRowPtr ; a source outside wTileMap ends far away, but no such copy exists
	pop de
	pop hl
.row
	push bc
	push de
	ex_de_hl
	map_to_vram
	vdp_addr_hl
	ld_hl_mem gRowPtr
	ld c, [hl]
	inc hl
	ld_mem_hl gRowPtr
	ld a, l
	ASSERT HIGH(gRowSub) == HIGH(gRowSub + SCREEN_HEIGHT)
	cp LOW(gRowSub + HP_ROWS) + 1
	ld a, c
	jr c, .marked
	xor a
.marked
	ex_de_hl
	ld c, VDP_DATA
	and a
	jr nz, .hpBar
	ld a, [gMapFlags]
REPT SCREEN_WIDTH
	outi
	out_a VDP_DATA
ENDR
.nextRow
	pop de
	ex_de_hl
	ld bc, TILEMAP_WIDTH
	add hl, bc
	ex_de_hl
	pop bc
	dec b
	jp nz, .row
	ret
.hpBar ; a = sub-palette: use the coloured copies of tiles $63-$6b
	ld c, a
	add a
	add a
	add a
	add c
	add LOW(HP_COPIES) - HP_TILES
	ld c, a
	ld b, SCREEN_WIDTH
.tile
	ld a, [hli]
	sub HP_FIRST
	cp HP_TILES
	jr c, .copy
	add HP_FIRST
	out_a VDP_DATA
	inc de
	dec de
	xor a
	out_a VDP_DATA
	djnz .tile
	jr .nextRow
.copy
	add c
	out_a VDP_DATA
	inc de
	dec de
	ld a, HIGH(HP_COPIES)
	out_a VDP_DATA
	djnz .tile
	jr .nextRow

VBlankCopyBgMap:
	ldh a, [hVBlankCopyBGSource]
	and a
	ret z
	ld l, a
	ldh a, [hVBlankCopyBGSource + 1]
	ld h, a
	ldh a, [hVBlankCopyBGDest]
	ld e, a
	ldh a, [hVBlankCopyBGDest + 1]
	ld d, a
	ldh a, [hVBlankCopyBGNumRows]
	ld b, a
	xor a
	ldh [hVBlankCopyBGSource], a
	jr GGMapRows

; writes c tiles from hl to the GB map address de, wrapping inside the row
GGMapSpan::
	push hl
	ld h, d
	ld l, e
	map_to_vram
	vdp_addr_hl
	pop hl
.loop
	ld a, [hli]
	out_a VDP_DATA
	inc e
	ld a, e
	and TILEMAP_WIDTH - 1
	jr z, .wrap
	xor a
	out_a VDP_DATA
	dec c
	jr nz, .loop
	ret
.wrap
	out_a VDP_DATA
	dec e
	ld a, e
	and ~(TILEMAP_WIDTH - 1)
	ld e, a
	dec c
	jr nz, GGMapSpan
	ret

; hl += 32 inside the 28 rows of its map
GGNextMapRow::
	ld bc, TILEMAP_WIDTH
	add hl, bc
	ld a, h
	and 3
	cp 3
	ret nz
	ld a, l
	cp LOW(GG_MAP_ROWS * TILEMAP_WIDTH)
	ret c
	ld bc, -(GG_MAP_ROWS * TILEMAP_WIDTH)
	add hl, bc
	ret

RedrawRowOrColumn:
;= home/vcopy.asm RedrawRowOrColumn 97da972d 2-7
;= home/vcopy.asm RedrawRowOrColumn 97da972d 12-15
	ld hl, wRedrawRowOrColumnSrcTiles
	dec b
	jr nz, .row
	; two columns
	ex_de_hl
	map_to_vram
	ld b, SCREEN_HEIGHT
.column
	vdp_addr_hl
	ld a, [de]
	inc de
	out_a VDP_DATA
	xor a
	out_a VDP_DATA
	ld a, [de]
	inc de
	out_a VDP_DATA
	xor a
	out_a VDP_DATA
	ld a, l
	add 2 * TILEMAP_WIDTH
	ld l, a
	jr nc, .next
	inc h
	ld a, h
	and 7
	cp 7
	jr nz, .next
	ld a, h
	sub 7
	ld h, a
.next
	dec b
	jr nz, .column
	ret
.row
	push de
	ld c, SCREEN_WIDTH
	call GGMapSpan
	pop de
	ex_de_hl
	call GGNextMapRow
	ex_de_hl
	ld c, SCREEN_WIDTH
	jr GGMapSpan

; ------------------------------------------------------------------ tile patterns

VBlankCopy:
	ldh a, [hVBlankCopySize]
	and a
	ret z
	ld b, a
	xor a
	ldh [hVBlankCopySize], a
	ldh a, [hVBlankCopySource]
	ld l, a
	ldh a, [hVBlankCopySource + 1]
	ld h, a
	ldh a, [hVBlankCopyDest]
	ld e, a
	ldh a, [hVBlankCopyDest + 1]
	ld d, a
	call GGPutTiles
	ld a, l
	ldh [hVBlankCopySource], a
	ld a, h
	ldh [hVBlankCopySource + 1], a
	ld a, e
	ldh [hVBlankCopyDest], a
	ld a, d
	ldh [hVBlankCopyDest + 1], a
	ret

VBlankCopyDouble:
	ldh a, [hVBlankCopyDoubleSize]
	and a
	ret z
	ld b, a
	xor a
	ldh [hVBlankCopyDoubleSize], a
	ldh a, [hVBlankCopyDoubleSource]
	ld l, a
	ldh a, [hVBlankCopyDoubleSource + 1]
	ld h, a
	ldh a, [hVBlankCopyDoubleDest]
	ld e, a
	ldh a, [hVBlankCopyDoubleDest + 1]
	ld d, a
	call GGPutTiles1bpp
	ld a, l
	ldh [hVBlankCopyDoubleSource], a
	ld a, h
	ldh [hVBlankCopyDoubleSource + 1], a
	ld a, e
	ldh [hVBlankCopyDoubleDest], a
	ld a, d
	ldh [hVBlankCopyDoubleDest + 1], a
	ret

; de = GB tile address ($8800-$97FF): point the VDP at the pattern (uses a)
MACRO tile_to_vram_de
	push hl
	ld h, d
	ld l, e
	add hl, hl
	ld a, l
	out_a VDP_CTRL
	ld a, h
	and $1f
	or $40
	out_a VDP_CTRL
	pop hl
ENDM

; de += b * 16
GGSkipTiles:
	push hl
	ld l, b
	ld h, 0
	ld a, b
	and a
	jr nz, .not256
	inc h
.not256
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, de
	ex_de_hl
	pop hl
	ret

; hl = 2bpp tiles, de = GB VRAM address, b = number of tiles. Returns hl and de advanced.
; Only from the interrupt handler or with interrupts disabled.
GGPutTiles::
	ld a, d
	cp HIGH(vBGMap0)
	jp nc, .map
	cp HIGH(vChars1)
	jr nc, .background
	; object-only tiles are read from their source when they are needed
	call GGSkipTiles
	push de
	ex_de_hl
	push de
	ld de, 0
	call GGSkipTiles ; de = b * 16
	pop hl
	add hl, de
	pop de
	ret
.background
	bit 6, h
	jr nz, .notVRAM
	bit 7, h
	jp nz, .fromVRAM
.notVRAM
	tile_to_vram_de
	call GGSkipTiles
	push de
	ld_de_mem gPlanes
	ld a, [gTileFlip]
	and a
	ld a, b
	ld c, VDP_DATA
	jr nz, .flipped
.tile
REPT 8
	outi
	outi
	out_c_e
	out_c_d
ENDR
	dec a
	jp nz, .tile
	pop de
	ret
.flipped ; at most 8 tiles at a time
	add a
	add a
	add a
	ld b, HIGH(GGReverseBits)
.flippedRow
	push af
	ld c, [hl]
	inc hl
	ld a, [bc]
	out_a VDP_DATA
	ld c, [hl]
	inc hl
	ld a, [bc]
	out_a VDP_DATA
	ld a, e
	out_a VDP_DATA
	ld a, d
	out_a VDP_DATA
	pop af
	dec a
	jr nz, .flippedRow
	pop de
	ret
.map
	ld a, b
	add a
	add a
	add a
	add a
	ld c, a
.mapLoop ; a run inside a tile map, row by row
	ld a, e
	cpl
	and TILEMAP_WIDTH - 1
	inc a ; tiles left in this row
	cp c
	jr c, .run
	ld a, c
.run
	push bc
	ld c, a
	push bc
	push de
	call GGMapSpan
	pop de
	pop bc
	ld a, c
;= home/vcopy.asm RedrawRowOrColumn 97da972d 24-28
	ld a, c
	pop bc
	ld b, a
	ld a, c
	sub b
	ld c, a
	jr nz, .mapLoop
	ret
.fromVRAM ; BG tile to BG tile
.vramLoop
	push bc
	call GGReadPattern
	tile_to_vram_de
	push hl
	ld hl, gTileBuf
	lb bc, 32, VDP_DATA
	otir
	ld hl, 16
	add hl, de
	ex_de_hl
	pop hl
	ld bc, 16
	add hl, bc
	pop bc
	dec b
	jr nz, .vramLoop
	ret

; hl = GB address of a BG tile: gTileBuf = its 4bpp pattern. Keeps hl, de.
GGReadPattern:
	push hl
	add hl, hl
	ld a, l
	out_a VDP_CTRL
	ld a, h
	and $1f
	out_a VDP_CTRL
	ld hl, gTileBuf
	ld b, 32
	nop ; may run while the picture is drawn: 29 cycles between accesses
.read
	in_a VDP_DATA
	ld [hli], a
	dec b
	jr nz, .read
	pop hl
	ret

; same for 1bpp tiles (both planes equal)
GGPutTiles1bpp::
	ld a, d
	cp HIGH(vChars1)
	jr nc, .background
	call GGSkipTiles
	push de
	ld e, b
	ld d, 0
	ex_de_hl
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, de
	pop de
	ret
.background
	tile_to_vram_de
	call GGSkipTiles
	push de
	ld_de_mem gPlanes
	ld c, VDP_DATA
.tile
REPT 8
	ld a, [hli]
	out_a VDP_DATA
	push hl
	pop hl
	out_a VDP_DATA
	out_c_e
	out_c_d
ENDR
	dec b
	jp nz, .tile
	pop de
	ret

; main-thread copy to VRAM (display off): hl = source, de = GB VRAM address, bc = bytes
GGCopyToVRAM::
	ld a, d
	cp HIGH(vBGMap0)
	jr nc, .map
	call .tiles
	push bc
	push hl
	push de
	ld c, b
	ldh a, [hLoadedROMBank]
	ld b, a
	ex_de_hl ; de = source, hl = destination
	call GGAddObjSource
	pop de
	pop hl
	pop bc
	di
	call GGPutTiles
	jr .done
.map
	di
.mapLoop
	push bc
	ld b, 1 ; 16 bytes at a time; the last block may be short
	ld a, c
	and $f
	jr z, .whole
	ld c, a
	push bc
	push de
	call GGMapSpan
	pop de
	pop bc
	ld a, c
	add e
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	ld a, c
	pop bc
	push af
	ld a, c
	and $f0
	ld c, a
	pop af
	ld a, b
	or c
	jr nz, .mapLoop
	jr .done
.whole
	call GGPutTiles
	pop bc
	ld a, c
	sub 16
	ld c, a
	jr nc, .noBorrow
	dec b
.noBorrow
	ld a, b
	or c
	jr nz, .mapLoop
.done
	ei
	ld bc, 0
	xor a
	ret
.tiles ; b = bc / 16
	ld a, c
	and $f0
	or b
	swap a
	ld b, a
	ret

; same for 1bpp graphics
GGCopy1bppToVRAM::
	ld a, c
	rrca
	rrca
	rrca
	and $1f
	ld c, a
	ld a, b
	swap a
	add a
	or c
	ld b, a
	push bc
	push hl
	push de
	ld c, b
	ldh a, [hLoadedROMBank]
	set 7, a
	ld b, a
	ex_de_hl
	call GGAddObjSource
	pop de
	pop hl
	pop bc
	di
	call GGPutTiles1bpp
	ei
	ld bc, 0
	xor a
	ret

; hl = GB VRAM address, bc = bytes, a = value (display off)
GGFillVRAM::
	push de
	ld e, a
	di
	ld a, h
	cp HIGH(vBGMap0)
	jr nc, .mapStart
	push hl
	push bc
	add hl, hl
	ld a, l
	out_a VDP_CTRL
	ld a, h
	and $1f
	or $40
	out_a VDP_CTRL
.tileRow
	ld a, e
	out_a VDP_DATA
	dec bc
	dec bc
	ld a, e
	out_a VDP_DATA
	ld a, [gPlanes]
	out_a VDP_DATA
	ld a, b
	or c
	ld a, [gPlanes + 1]
	out_a VDP_DATA
	jr nz, .tileRow
	pop bc
	pop hl
	add hl, bc
	jr .done
.mapStart
	call .seek
.map
	ld a, l
	and TILEMAP_WIDTH - 1
	call z, .seek
	ld a, h
	and 3
	cp 3
	jr nz, .write
	ld a, l
	cp LOW(GG_MAP_ROWS * TILEMAP_WIDTH)
	jr nc, .skip ; rows 28-31 do not exist
.write
	ld a, e
	out_a VDP_DATA
	push hl
	pop hl
	xor a
	out_a VDP_DATA
.skip
	inc hl
	dec bc
	ld a, b
	or c
	jr nz, .map
.done
	ei
	pop de
	xor a
	ret
.seek
	push hl
	add hl, hl
	set 6, h
	vdp_addr_hl
	pop hl
	ret

; ------------------------------------------------------------------ animated tiles

UpdateMovingBgTiles:
	ldh a, [hTileAnimations]
	and a
	ret z
;= home/vcopy.asm UpdateMovingBgTiles 5c1362dd 9-15
	; water: rotate the tile that is in VRAM
	ld hl, vTileset tile $14
	call GGReadPattern
;= home/vcopy.asm UpdateMovingBgTiles 5c1362dd 22-25
	ld hl, gTileBuf
	ld b, 32
	and 4
	jr nz, .left
.right
	rrc [hl]
	inc hl
	dec b
	jr nz, .right
	jr .write
.left
	rlc [hl]
	inc hl
	dec b
	jr nz, .left
.write
	ld de, vTileset tile $14
	tile_to_vram_de
	ld hl, gTileBuf
	lb bc, 32, VDP_DATA
	otir
	ldh a, [hTileAnimations]
	rrca
	ret nc
	xor a
	ldh [hMovingBGTilesCounter1], a
	ret
.flower
	xor a
	ldh [hMovingBGTilesCounter1], a
;= home/vcopy.asm UpdateMovingBgTiles 5c1362dd 55-63
	push hl
	ld_hl_mem gPlanes
	ex_sp_hl
	push hl
	ld a, [gFlowerSub]
	call GGSetPlanes
	pop hl
	ld de, vTileset tile $03
	ld b, 1
	call GGPutTiles
	pop hl
	ld_mem_hl gPlanes
	ret

FlowerTile1: INCBIN "gfx/tilesets/flower/flower1.2bpp"
FlowerTile2: INCBIN "gfx/tilesets/flower/flower2.2bpp"
FlowerTile3: INCBIN "gfx/tilesets/flower/flower3.2bpp"

; ------------------------------------------------------------------ palettes

; CRAM: 4 BG sub-palettes of 4 colours, then 4 sprite ones (plane 2-3 value = sub-palette).
; gLast* detect writes to the shadow registers.
GGPalettes:
	ld hl, gLastBGP
	ldh a, [rBGP]
	cp [hl]
	jr nz, .update
	inc hl
	ldh a, [rOBP0]
	cp [hl]
	jr nz, .update
	inc hl
	ldh a, [rOBP1]
	cp [hl]
	jr nz, .update
	ld a, [gPalDirty]
	and a
	ret z
.update
	xor a
	ld [gPalDirty], a
	out_a VDP_CTRL
	ld a, $c0
	out_a VDP_CTRL
	ld hl, gLastBGP
	ldh a, [rBGP]
	ld [hli], a
	ld b, a
	ldh a, [rOBP0]
	ld [hli], a
	ldh a, [rOBP1]
	ld [hl], a
	ld hl, gPals
REPT 4
	ld a, [hli]
	call .four
ENDR
	ldh a, [rOBP0]
	ld b, a
REPT 3
	ld a, [hli]
	call .four
ENDR
	ldh a, [rOBP1]
	ld b, a
	ld a, [hl]
.four ; a = palette id, b = shade register
	push bc
	push hl
	inc b
	dec b
	jr nz, .visible
	xor a ; everything is white: the skin colour of the sprites too
.visible
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	ld de, SuperPalettes
	add hl, de
	ld c, 4
.shade
	ld a, b
	and 3
	add a
	ld e, a
	ld d, 0
	push hl
	add hl, de
	ld a, [hli]
	out_a VDP_DATA
	ld a, [hl]
	out_a VDP_DATA
	pop hl
	srl b
	srl b
	dec c
	jr nz, .shade
	pop hl
	pop bc
	ret

; ------------------------------------------------------------------ helpers for the main thread

; hl = [wMapViewVRAMPointer] + bc, inside the 28 rows of vBGMap0
GGMapViewPlusBC::
	ld a, [wMapViewVRAMPointer]
	ld l, a
	ld a, [wMapViewVRAMPointer + 1]
	ld h, a
	add hl, bc
	ld a, h
	cp HIGH(vBGMap0)
	jr c, .below
	cp HIGH(vBGMap0 + GG_MAP_ROWS * TILEMAP_WIDTH)
	ret c
	jr nz, .above
	ld a, l
	cp LOW(vBGMap0 + GG_MAP_ROWS * TILEMAP_WIDTH)
	ret c
.above
	ld bc, -(GG_MAP_ROWS * TILEMAP_WIDTH)
	add hl, bc
	ret
.below
	ld bc, GG_MAP_ROWS * TILEMAP_WIDTH
	add hl, bc
	ret

; [wMapViewVRAMPointer] += bc
GGMoveMapView::
	call GGMapViewPlusBC
	ld a, l
	ld [wMapViewVRAMPointer], a
	ld a, h
	ld [wMapViewVRAMPointer + 1], a
	ret

; hSCY += b (-2 or 2), modulo the 224 lines of the map
GGScrollMapY::
	ldh a, [hSCY]
	add b
	cp GG_MAP_ROWS * TILE_HEIGHT
	jr c, .ok
	bit 7, b
	jr z, .down
	sub 256 - GG_MAP_ROWS * TILE_HEIGHT
	jr .ok
.down
	sub GG_MAP_ROWS * TILE_HEIGHT
.ok
	ldh [hSCY], a
	ret

; change the horizontal scroll in the middle of the frame. a = SCX as the Game Boy counts it
GGSplitSCX::
	cpl
	add GG_LEFT + 1
	di
	out_a VDP_CTRL
	ld a, $88
	out_a VDP_CTRL
	ei
	ret

; hl = GB address of BG tiles, bc = rows of 8 pixels: clear bit plane 0 (display off)
GGClearPlane0::
	add hl, hl
	ld a, h
	and $1f
	or $40
	ld h, a
	di
.loop
	vdp_addr_hl
	xor a
	out_a VDP_DATA
	inc hl
	inc hl
	inc hl
	inc hl
	dec bc
	ld a, b
	or c
	jr nz, .loop
	ei
	ret

; b = SCX: blank the text column to the left of the screen, lines $20-$70 of vBGMap0
GGCreditsClearColumn::
	ld a, b
	rrca
	rrca
	and $3e
	sub 2
	ret c
	cp SCREEN_WIDTH * 2
	ret nc
	ld l, a
	ld h, HIGH($7000 + 4 * TILEMAP_WIDTH * 2)
	di
	ld d, 10
.loop
	vdp_addr_hl
	ld a, ' '
	out_a VDP_DATA
	ld a, 2 * TILEMAP_WIDTH
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	dec d
	jr nz, .loop
	ei
	ret

; blanks the columns of vBGMap1 to the right of the screen, during the frame (slow enough for the VDP)
GGClearMap1Edge::
	call DelayFrame
	ld hl, $7800 + SCREEN_WIDTH * 2
	ld c, SCREEN_HEIGHT
	di
.row
	vdp_addr_hl
	ld b, TILEMAP_WIDTH - SCREEN_WIDTH
.tile
	ld a, ' '
	out_a VDP_DATA
	push hl
	pop hl
	xor a
	out_a VDP_DATA
	dec b
	jr nz, .tile
	ld de, 2 * TILEMAP_WIDTH
	add hl, de
	dec c
	jr nz, .row
	ei
	ret
