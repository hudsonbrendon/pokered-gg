; Object tiles. The Game Boy keeps 256 of them in VRAM and mirrors them in hardware; here every OAM
; entry owns two patterns (double buffer) that are read from ROM and mirrored when its tile changes.

DEF KEY_FLAGS EQU OAM_XFLIP | OAM_YFLIP | OAM_PAL1 | OAM_SUB
DEF OBJ_DEADLINE EQU 262 + GG_TOP - 20 - 6 - (GG_TOP + 144) ; 20 = one upload and some air; the line counter goes back 6 on the way
DEF KEY_VALID EQU OAM_GRASS ; the same bit: sprites in tall grass always look changed, because the
                            ; grass moves under them

; 8 rows of a 2bpp tile at hl to the VDP. b, c = masks for planes 2 and 3
MACRO obj_rows ; mirror X, mirror Y, slow: the VDP takes one write every 29 cycles while it draws
IF \3
	db $dd, $2e, 8 ; ld ixl, 8: nothing else uses it
.row\@
ENDC
REPT 8 - 7 * \3
IF \1
	ld e, [hl]
	inc hl
	ld a, [de]
	out_a VDP_DATA
	ex_af
	ld e, [hl]
	ld a, [de]
	out_a VDP_DATA
	ld e, a
	ex_af
	or e
	ld e, a
	and b
	out_a VDP_DATA
	ld a, e
ELSE
	ld a, [hli]
	ld d, a
	out_a VDP_DATA
	ld a, [hl]
	REPT 3 * \3
		nop
	ENDR
	out_a VDP_DATA
	or d
	ld d, a
	and b
	REPT 2 * \3
		nop
	ENDR
	out_a VDP_DATA
	ld a, d
ENDC
	and c
	REPT 3 * \3
		nop
	ENDR
	out_a VDP_DATA
IF \2
	dec hl
	dec hl
	dec hl
ELSE
	inc hl
ENDC
ENDR
IF \3
	db $dd, $2d ; dec ixl
	jr nz, .row\@
ENDC
ENDM

MACRO obj_pattern ; slow. hl = 2bpp tile, e = flags
	bit B_OAM_YFLIP, e
	jp z, .notFlippedY\@
	push de
	ld de, 14
	add hl, de
	pop de
	bit B_OAM_XFLIP, e
	jp nz, .flipXY\@
	obj_rows 0, 1, \1
	ret
.notFlippedY\@
	bit B_OAM_XFLIP, e
	jp nz, .flipX\@
	obj_rows 0, 0, \1
	ret
.flipX\@
	ld d, HIGH(GGReverseBits)
	obj_rows 1, 0, \1
	ret
.flipXY\@
	ld d, HIGH(GGReverseBits)
	obj_rows 1, 1, \1
	ret
ENDM

; records where object tiles come from. b = bank (bit 7: 1bpp, bits 7 and 6: de is a table of sources), c = tiles, de = source,
; hl = GB VRAM address. Keeps bc, de, hl. Newest first; entries that become fully covered are dropped.
GGAddObjSource::
	ld a, h
	cp HIGH(vChars2)
	ret nc ; not object tiles
	cp HIGH(vChars0)
	ret c
	bit 6, d
	jr nz, .notVRAM
	bit 7, d
	jr z, .notVRAM
	set 6, b
.notVRAM
	push hl
	push hl
	; tile id = address / 16
	ld a, h
	and $f
	ld h, a
	ld a, l
	and $f0
	or h
	swap a
	pop hl
	push bc
	push de
	ld e, a ; first tile
	ld d, c ; count
	di
	; compact: keep the entries not covered by [e, e+d)
	ld hl, gObjSrc
	ld bc, gObjSrc
.keep
	ld a, l
	cp LOW(gObjSrcEnd)
	jr nz, .more
	ld a, h
	cp HIGH(gObjSrcEnd)
	jr z, .compacted
.more
	inc hl
	ld a, [hl]
	dec hl
	and a
	jr z, .drop ; empty
	ld a, [hl]
	sub e
	jr c, .store ; starts before
	inc hl
	add [hl]
	dec hl
	jr c, .store
	dec a
	cp d
	jr c, .drop ; ends inside
.store
	push de
	ld d, b
	ld e, c
	ld bc, 5
	ldir
	ld b, d
	ld c, e
	pop de
	jr .keep
.drop
	inc hl
	inc hl
	inc hl
	inc hl
	inc hl
	jr .keep
.compacted
	; clear what is left at the end
	ld h, b
	ld l, c
.clear
	ld a, l
	cp LOW(gObjSrcEnd)
	jr nz, .zero
	ld a, h
	cp HIGH(gObjSrcEnd)
	jr z, .shift
.zero
	xor a
	ld [hli], a
	jr .clear
.shift
	push de
	ld hl, gObjSrcEnd - 6
	ld de, gObjSrcEnd - 1
	ld bc, gObjSrcEnd - gObjSrc - 5
	lddr
	pop bc ; c = first tile, b = count
	ld hl, gObjSrc
	ld [hl], c
	inc hl
	ld [hl], b
	inc hl
	pop de
	pop bc
	ld [hl], b
	inc hl
	ld [hl], e
	inc hl
	ld [hl], d
	push bc
	push de
	call GGInvalidateSprites
	pop de
	pop bc
	pop hl
	ei
	ret

	ASSERT HIGH(gOamKey) == HIGH(gOamKey + OAM_COUNT * 2 - 1)

; next entry of the object list, hl = its Y or X, bc = its key + 1
MACRO next_obj
	inc c
	inc c
	ld a, l
	add OBJ_SIZE
	ld l, a
ENDM
MACRO previous_obj
	dec c
	dec c
	ld a, l
	sub OBJ_SIZE
	ld l, a
ENDM
MACRO put_y
	ld a, [bc]
	and KEY_VALID
	jr z, .hide\@ ; nothing uploaded yet
	ld a, [hl]
	dec a
	cp SCREEN_HEIGHT_PX + OAM_Y_OFS - 1
	jr nc, .hide\@
	add GG_TOP - OAM_Y_OFS
	out_a VDP_DATA
	jr .done\@
.hide\@
	ld a, $e0
	out_a VDP_DATA
.done\@
ENDM
MACRO put_x ; d = index * 2
	ld a, [hl]
	add GG_LEFT - OAM_X_OFS
	out_a VDP_DATA
	ld a, [bc]
	and 1
	or d
	out_a VDP_DATA
ENDM

; replaces the OAM DMA
GGSprites::
; b = last line to start an upload, counted from the start of V-blank: checking an entry and sending
; its attributes takes 1.7 lines, and all must be done before the first line of the LCD
	ld a, [gObjPeak]
	srl a
	ld c, a
	srl a
	srl a
	srl a
	sub c
	add OBJ_DEADLINE
	ld b, a
	ld c, 0 ; low byte of the X coordinate + 1 of the last visible entry
	ld hl, wShadowOAM
	ld de, gOamKey
.check
	ld a, [hl]
	dec a
	cp SCREEN_HEIGHT_PX + OAM_Y_OFS - 1
	jr nc, .hidden
	inc l
	ld a, [hl]
	dec a
	inc l
	cp SCREEN_WIDTH_PX + OAM_X_OFS - 1
	jr nc, .hidden2
	ld c, l
	ld a, [de]
	cp [hl]
	jr nz, .changedTile
	inc l
	inc e
	ld a, [de]
	xor [hl]
	and KEY_FLAGS | KEY_VALID
	cp KEY_VALID
	jr nz, .changed
.next
	inc l
	inc e
	ld a, l
	cp LOW(wShadowOAMEnd)
	jr nz, .check
	ld a, c
	ld [gObjEnd], a
	ld hl, gObjPeak
	cp [hl]
	jr nc, .newPeak
	ld a, [hl]
	dec a
.newPeak
	ld [hl], a
; not everything is uploaded: show the old sprites a little longer rather than half of the new ones
	ld a, [gObjLate]
	and a
	jr z, .attributes
	ld hl, gObjHeld
	inc [hl]
	ld a, [hl]
	cp 4
	ret c
	jr .attributes
.hidden
	inc l
	inc l
.hidden2
	inc l
	inc e
	jr .next

.changedTile
	inc l
	inc e
.changed ; hl = attributes, de = key flags
	in_a VDP_VLINE
	sub GG_TOP + 144
	cp b
	jr nc, .late
	call GGChangeObj
	jr .next
.late
	ld a, [gObjLate]
	and a
	jr nz, .next
	ld a, l
	ld [gObjLate], a
	jr .next

.attributes
	xor a
	ld [gObjHeld], a
; More than 8 sprites on a line: the last ones of the list vanish. The status flag reports it, and
; the list is then sent backwards every other frame.
	ld hl, gObjReverse
	bit 6, [hl]
	jr z, .forwards
	inc [hl]
	bit 0, [hl]
	jr z, .forwards
	ld a, [gObjEnd]
	cp 5 * 4
	jp nc, .backwards
.forwards
	call .seekY
	ld a, [gObjEnd]
	and a
	jr z, .none
	add 2
	ld e, a ; end of the visible entries
	ld hl, wShadowOAM
	ld bc, gOamKey + 1
.y
	put_y
	next_obj
	cp e
	jr nz, .y
	call .endY
	ld hl, wShadowOAMSprite00XCoord
	ld bc, gOamKey + 1
	ld d, 0 ; index * 2
	inc e ; end of the X coordinates
.x
	put_x
	inc d
	inc d
	next_obj
	cp e
	jr nz, .x
	ret
.none
	ld a, $d0
	out_a VDP_DATA
	ret

.backwards ; the first four entries (the player) still go first
	call .seekY
	ld hl, wShadowOAM
	ld bc, gOamKey + 1
REPT 4
	put_y
	next_obj
ENDR
	ld a, [gObjEnd]
	sub 2
	ld l, a
	push hl
	rrca
	ld d, a ; index * 2
	inc a
	add LOW(gOamKey)
	ld c, a
	ld b, HIGH(gOamKey)
	push bc
.backY
	put_y
	previous_obj
	cp 16
	jr nc, .backY
	call .endY
	ld hl, wShadowOAMSprite00XCoord
	ld bc, gOamKey + 1
	push de
	ld d, 0
REPT 4
	put_x
	inc d
	inc d
	next_obj
ENDR
	pop de
	pop bc
	pop hl
	inc l
.backX
	put_x
	dec d
	dec d
	previous_obj
	cp 16
	jr nc, .backX
	ret

.seekY
	xor a ; LOW($3f00)
	out_a VDP_CTRL
	ld a, HIGH($3f00) | $40
	out_a VDP_CTRL
	ret
.endY
	ld a, $d0 ; end of list
	out_a VDP_DATA
	ld a, LOW($3f80)
	out_a VDP_CTRL
	ld a, HIGH($3f80) | $40
	out_a VDP_CTRL
	ret

; uploads what GGSprites had no time for, while the picture is drawn: it goes to the hidden buffers
GGLateSprites::
	ld hl, gObjLate
	ld a, [hl]
	and a
	ret z
	ld [hl], 0
	ld l, a
	srl a
	add LOW(gOamKey)
	ld e, a ; key flags
	ld d, HIGH(gOamKey)
	ld h, HIGH(wShadowOAM)
	ld b, 12 ; a third of the frame: the rest of the interrupt handler must end before the next one
.check
	dec l
	dec l
	ld a, [hl]
	inc l
	dec a
	cp SCREEN_WIDTH_PX + OAM_X_OFS - 1
	jr nc, .next
	dec l
	dec l
	ld a, [hl]
	inc l
	inc l
	dec a
	cp SCREEN_HEIGHT_PX + OAM_Y_OFS - 1
	jr nc, .next
	dec e
	ld a, [de]
	inc e
	cp [hl]
	jr nz, .changed
	inc l
	ld a, [de]
	xor [hl]
	dec l
	and KEY_FLAGS | KEY_VALID
	cp KEY_VALID
	jr z, .next
.changed
	inc l
	call GGChangeObj
	dec l
	dec b
	ret z
.next ; hl = tile of this entry
	inc l
	ld a, l
	cp LOW(wShadowOAMEnd) - 1
	ret z
	add OBJ_SIZE
	ld l, a
	inc e
	inc e
	jr .check

; new pattern for one entry. hl = its attributes, de = its key flags. Keeps bc, de, hl
GGChangeObj:
	push hl
	push de
	push bc
	ld a, [hl]
	and KEY_FLAGS | OAM_GRASS
	ld b, a
	bit 3, a ; OAM_GRASS
	jr z, .noGrass
	dec l
	dec l
	ldh a, [rSCX]
	add [hl]
	and 7
	ld [gPhaseX], a
	dec l
	ldh a, [rSCY]
	add [hl]
	and 7
	ld [gPhaseY], a
	inc l
	inc l
	inc l
.noGrass
	dec l
	ld c, [hl]
	ld a, [de]
	and 1
	xor 1
	or b
	or KEY_VALID
	ld [de], a ; new flags, other buffer
	ld h, 0 ; pattern address = $2000 + index * 64 + buffer * 32
	rrca
	ld a, l
	jr nc, .buffer0
	ld h, 32
.buffer0
	dec e
	and $fc ; index * 4
	ld l, a
	ld a, c
	ld [de], a
	ld a, h
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, hl
	or l
	ld l, a
	ld a, h
	or $60
	ld h, a
	call GGUploadObj
	pop bc
	pop de
	pop hl
	ret

; c = GB object tile, b = flags, hl = VRAM write address
GGUploadObj:
	ld_mem_hl gVramDest
	ld hl, gObjSrc
	ld d, OBJ_SOURCES
.find
	ld a, c
	sub [hl]
	inc hl
	jr c, .no
	cp [hl]
	jr c, .found
.no
	inc hl
	inc hl
	inc hl
	inc hl
	dec d
	jr nz, .find
	ret
.found
	inc hl
	ld e, a ; tile inside the range
	ld a, [hli]
	ld d, a ; bank and format
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld l, e
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	bit 7, d
	jr nz, .one
	add hl, hl
.one
	ex_de_hl
	ld a, h ; bank and format
	pop hl
	add hl, de
	bit 6, a
	jr nz, .fromVRAM
	ld c, a
	and $3f
	ld [rROMB], a ; the interrupt handler maps its own bank after this
	bit 7, c
	jr z, .ready
	; 1bpp: double it
	ld de, gTileBuf
	ld c, 8
.double
	ld a, [hli]
	ld [de], a
	inc de
	ld [de], a
	inc de
	dec c
	jr nz, .double
	jr .buffered
.table ; c = tile
	and $3f
	ld [rROMB], a
	ld d, (MonPartySpritePointersEnd - MonPartySpritePointers) / 5
	ld hl, MonPartySpritePointers ; the only one
	bit 6, c
	jr z, .find
	ld d, (MonPartySpritePointersEnd - MonPartySpritePointers) / 5 / 2
	ld hl, (MonPartySpritePointers + MonPartySpritePointersEnd) / 2 ; the second half starts at tile $40
	jr .find
.fromVRAM
	bit 7, a
	jr nz, .table
	push bc
	call GGReadPattern
	ld hl, gTileBuf
	ld de, gTileBuf
	ld c, 8
.pack
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
	inc de
	inc hl
	inc hl
	dec c
	jr nz, .pack
	pop bc
.buffered
	ld hl, gTileBuf
.ready
	ld e, b ; flags
	ld bc, $ffff ; masks for planes 2 and 3: colour 0 must stay 0 (transparent)
	bit B_OAM_PAL1, e
	jr nz, .palette0
	bit B_OAM_SUB, e
	jr nz, .plane2
	inc b
.plane2
	bit B_OAM_SUB + 1, e
	jr nz, .palette0
	inc c
.palette0
	call .seek
	bit 3, e ; OAM_GRASS
	jr nz, GGUploadGrassObj
	ld a, [gObjSlow]
	and a
	jp nz, .slow
	obj_pattern 0
.slow
	obj_pattern 1

.seek
	ld a, [gVramDest]
	out_a VDP_CTRL
	ld a, [gVramDest + 1]
	out_a VDP_CTRL
	ret

; The Game Boy draws the legs of whoever stands in tall grass behind the background, except where the
; grass tile has colour 0. Here those pixels are cut from the sprite itself.
; hl = 2bpp tile (never flipped vertically), e = flags, b, c = masks for planes 2 and 3
GGUploadGrassObj:
	ld a, [gPhaseY]
	ld d, a
	ld a, TILE_HEIGHT
.row
	push af
	push bc
	ld b, [hl]
	inc hl
	ld c, [hl]
	inc hl
	push hl
	bit B_OAM_XFLIP, e
	jr z, .notFlipped
	ld h, HIGH(GGReverseBits)
	ld l, b
	ld b, [hl]
	ld l, c
	ld c, [hl]
.notFlipped
	ld a, d
	inc d
	and 7
	add LOW(gGrass)
	ld l, a
	ld a, HIGH(gGrass)
	adc 0
	ld h, a
	ld h, [hl]
	ld a, [gPhaseX]
	and a
	ld l, a
	ld a, h
	jr z, .aligned
.rotate
	rlca
	dec l
	jr nz, .rotate
.aligned
	cpl
	ld h, a ; pixels that the grass leaves visible
	and b
	out_a VDP_DATA
	ld b, a
	ld a, h
	and c
	nop
	nop
	out_a VDP_DATA
	or b
	ld b, a ; opaque pixels
	pop hl
	ex_sp_hl ; hl = masks
	ld a, b
	and h
	out_a VDP_DATA
	ld a, b
	and l
	nop
	nop
	nop
	out_a VDP_DATA
	ld b, h
	ld c, l
	pop hl
	pop af
	dec a
	jr nz, .row
	ret
