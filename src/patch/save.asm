; The save goes to 16 KB of FRAM that take the place of Home2 in slot 2: see gg/save_ram.asm.
; While it is mapped only ldir and plain loads may touch it: CopyData would take it for VRAM.
;@@ ram/sram.asm *
; replaced by gg/save_ram.asm
;@@ engine/menus/save.asm LoadMainData 8dc4bfb0
LoadMainData:
	call OpenGameData
	jp nz, CheckSumFailed
	ld hl, sPlayerName
	ld de, wPlayerName
	ld bc, NAME_LENGTH
	ldir
	ld hl, sMainData
	ld de, wMainDataStart
	ld bc, wMainDataEnd - wMainDataStart
	ldir
	ld hl, wCurMapTileset
	set BIT_NO_PREVIOUS_MAP, [hl]
	ld hl, sSpriteData
	ld de, wSpriteDataStart
	ld bc, wSpriteDataEnd - wSpriteDataStart
	ldir
	ld a, [sTileAnimations]
	ldh [hTileAnimations], a
	and a
	jp GoodCheckSum

; maps the FRAM. z = the checksum is right
OpenGameData:
	fram_on
;= 11-16
	ret
;@@ engine/menus/save.asm LoadCurrentBoxData 35e31a38
LoadCurrentBoxData:
	call OpenGameData
;= 14-17
	ldir
;= 19-20
;@@ engine/menus/save.asm LoadPartyAndDexData d882a16c
LoadPartyAndDexData:
	call OpenGameData
;= 14-17
	ldir
;= 19-21
	ldir
;= 23-24
;@@ engine/menus/save.asm GoodCheckSum 76a29e3d
GoodCheckSum:
	fram_off ; preserves flags
	ret
;@@ engine/menus/save.asm SaveMainData 12d8e138
SaveMainData:
	fram_on
;= 9-11
	ldir
;= 13-15
	ldir
;= 17-19
	ldir
;= 28-29
	jr CloseGameData
;@@ engine/menus/save.asm SaveCurrentBoxData dfc2821f
SaveCurrentBoxData:
	fram_on
;= 8-10
	ldir
	jr CloseGameData
;@@ engine/menus/save.asm SavePartyAndDexData 8372ac90
SavePartyAndDexData:
	fram_on
;= 8-10
	ldir
;= 12-14
	ldir
	; fall through

; writes the checksum and unmaps the FRAM
CloseGameData:
;= 16-19
	fram_off
	ret
;@@ engine/menus/save.asm CalcIndividualBoxCheckSums 6b31e18f
;@@ engine/menus/save.asm GetBoxSRAMLocation af580828
GetBoxSRAMLocation:
; out: hl = start of the current box in FRAM
;= 5-6
	ld hl, sBoxes
	ld bc, PACKED_BOX
	jp AddNTimes
;@@ engine/menus/save.asm BoxSRAMPointerTable f5712297
;@@ engine/menus/save.asm CopyBoxToOrFromSRAM 7ed299c5
CopyBoxToOrFromSRAM:
; hl = wBoxDataStart: packs the box to de. Otherwise unpacks the box at hl to WRAM.
; The source box becomes empty.
	fram_on
	bit 6, h
	jr z, .unpack
	ld a, [wBoxCount]
	ld [de], a
	inc de
	push de
	ld hl, wBoxMons
	copy_box_fields BOXMON_STRUCT_LENGTH, BOXMON_STRUCT_LENGTH, PACKED_MON
	pop de
	ld hl, BOXMON_STRUCT_LENGTH
	add hl, de
	ex_de_hl
	push de
	ld hl, wBoxMonOT
	copy_box_fields PACKED_OT, NAME_LENGTH, PACKED_MON
	pop de
	ld hl, PACKED_OT
	add hl, de
	ex_de_hl
	ld hl, wBoxMonNicks
	copy_box_fields PACKED_NICK, NAME_LENGTH, PACKED_MON
	ld hl, wBoxDataStart
;= 15-18
	fram_off
	ret

.unpack
	push hl
	ld a, [hli]
	ld [wBoxCount], a
	push hl
	ld de, wBoxMons
	copy_box_fields BOXMON_STRUCT_LENGTH, PACKED_MON, BOXMON_STRUCT_LENGTH
	pop hl
	ld bc, BOXMON_STRUCT_LENGTH
	add hl, bc
	push hl
	ld de, wBoxMonOT
	copy_box_fields PACKED_OT, PACKED_MON, NAME_LENGTH
	pop hl
	ld bc, PACKED_OT
	add hl, bc
	ld de, wBoxMonNicks
	copy_box_fields PACKED_NICK, PACKED_MON, NAME_LENGTH
	pop hl
	xor a
	ld [hl], a
	fram_off
; the names' terminators
	ld b, MONS_PER_BOX
	ld hl, wBoxMonOT + PACKED_OT
	ld de, wBoxMonNicks + PACKED_NICK
.terminators
	ld a, '@'
REPT NAME_LENGTH - PACKED_OT
	ld [hli], a
ENDR
	ld [de], a
	ld a, PACKED_OT
	call .add
	ld a, NAME_LENGTH
	add e
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	dec b
	jr nz, .terminators
; the species list
	ld de, wBoxSpecies
	ld hl, wBoxMons
	ld a, [wBoxCount]
	and a
	jr z, .noMons
	ld b, a
.species
	ld a, [hl]
	ld [de], a
	inc de
	ld a, BOXMON_STRUCT_LENGTH
	call .add
	dec b
	jr nz, .species
.noMons
	ld a, $ff
	ld [de], a
	ret
.add ; hl += a
	add l
	ld l, a
	ret nc
	inc h
	ret
;@@ engine/menus/save.asm EmptyAllSRAMBoxes c69998bf
EmptyAllSRAMBoxes:
; marks all boxes in FRAM as empty (initialisation for the first time the
; player changes the box)
	fram_on
	ld hl, sBoxes
	ld de, PACKED_BOX
	ld b, NUM_BOXES
.loop
	ld [hl], 0
	add hl, de
	dec b
	jr nz, .loop
	fram_off
	ret
;@@ engine/menus/save.asm EmptySRAMBoxesInBank f8a76aea
;@@ engine/menus/save.asm EmptySRAMBox 72545bf0
;@@ engine/menus/save.asm GetMonCountsForAllBoxes 2582195a
GetMonCountsForAllBoxes:
	fram_on
	ld hl, sBoxes
	ld bc, wBoxMonCounts
	ld de, PACKED_BOX
.loop
	ld a, [hl]
	ld [bc], a
	inc bc
	add hl, de
	ld a, c
	cp LOW(wBoxMonCounts + NUM_BOXES)
	jr nz, .loop
	fram_off
; copy the count for the current box from WRAM
	ld hl, wBoxMonCounts
;= 20-26
	ret
;@@ engine/menus/save.asm GetMonCountsForBoxesInBank d273c8c2
;@@ engine/menus/save.asm CheckPreviousSaveFile 08f113a5
CheckPreviousSaveFile:
; z set: no valid save file, or its PlayerID is the current one
	fram_on
;= 8-10
	call OpenGameData
;= 17-27
	fram_off
	ret
;@@ engine/menus/save.asm HallOfFame_Copy 2029908a
HallOfFame_Copy:
	fram_on
	ldir
	fram_off
	ret
;@@ engine/menus/save.asm ClearAllSRAMBanks 610c2455
ClearAllSRAMBanks:
	fram_on
	ld hl, sGameData
	ld de, sGameData + 1
	ld bc, $3fff
	ld [hl], $ff
	ldir
	fram_off
	ret
;@@ engine/menus/main_menu.asm CheckForPlayerNameInSRAM 92528d8a
CheckForPlayerNameInSRAM:
; Check if the player name data in SRAM has a string terminator character
; (indicating that a name may have been saved there) and return whether it does
; in carry.
	fram_on
;= 11-18
	and a
	jr .done
.found
	scf
.done
	fram_off
	ret
