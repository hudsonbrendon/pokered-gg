;@@ home/header.asm *
; replaced by gg/boot.asm
;@@ home/start.asm *
;@@ home/lcd.asm * 4e45ea57
DisableLCD::
; display and interrupt handler off: the main thread may use VRAM
	ldh a, [rLCDC]
	bit B_LCDC_ENABLE, a
	call nz, DelayFrame ; the original waits for the V-blank, and its handler runs once more
	di
;= 14-16
	vdp_reg 1, $80
	ei
;= 19-21
; the interrupt handler switches the display on after its first VRAM transfers
;= 22-25
;@@ home/init.asm Init 635e40fc
Init::
	di
	ld sp, wStack
	xor a
	ldh [rLCDC], a
	ld hl, STARTOF(WRAM0)
	ld bc, $dff4 - STARTOF(WRAM0)
;= 28-34
	ld a, 1
;= 45-46
	call GGInitVDP

	ld a, SCREEN_HEIGHT_PX ; move the window off-screen
;= 59-65

;= 72-101
;@@ home/init.asm ClearVram 7a17e7a2
ClearVram::
	di
	call GGInitVDP
	ei
	ret
;@@ home/vblank.asm VBlank 16161bdc
VBlank::
;= 3-6

	in_a VDP_CTRL ; acknowledge
	and $40 ; more than 8 sprites on a line
	ld b, a
	ld a, [gObjReverse]
	and 1
	or b
	ld [gObjReverse], a
	ldh a, [rLCDC]
	bit B_LCDC_ENABLE, a
	jp z, .lcdOff ; the Game Boy has no V-blank while the LCD is off

;= 8-9
	ld a, [$fffc]
	push af
	fram_off

	call GGVideo
;= 30-73
	call GGSound ; shadow registers -> PSG

;= 75-79

	pop af
	ld [$fffc], a
;= 81-83
.lcdOff
;= 85-89
;@@ home/joypad.asm ReadJoypad c43cb3f1
ReadJoypad::
; Game Gear: button 2 = A, button 1 = B, Start = Start,
; Start while holding button 1 = Select, 1 + 2 + Start = all four (soft reset).
	in_a $dc ; active low: up down left right 1 2
	cpl
	ld b, a
	ld c, 0
	bit 0, b
	jr z, .notUp
	set B_PAD_UP, c
.notUp
	bit 1, b
	jr z, .notDown
	set B_PAD_DOWN, c
.notDown
	bit 2, b
	jr z, .notLeft
	set B_PAD_LEFT, c
.notLeft
	bit 3, b
	jr z, .notRight
	set B_PAD_RIGHT, c
.notRight
	bit 5, b
	jr z, .notA
	set B_PAD_A, c
.notA
	in_a $00 ; bit 7 = Start, active low
	rlca
	jr c, .noStart
	bit 4, b
	jr z, .start
	set B_PAD_SELECT, c
	bit B_PAD_A, c
	jr z, .done
	set B_PAD_B, c
.start
	set B_PAD_START, c
	jr .done
.noStart
	bit 4, b
	jr z, .done
	set B_PAD_B, c
.done
	ld a, c
	ldh [hJoyInput], a
	ret
;@@ home/copy.asm CopyData 12b7bb22
CopyData::
; copy bc bytes from hl to de; de may be a Game Boy VRAM address while the LCD is off
	bit 6, d
	jp z, GGCopyToVRAM ; $80-$9F
	ldir
	xor a
	ret
;@@ home/copy2.asm FarCopyData2 df1414b1
FarCopyData2::
; Copy bc bytes from a:hl to de. Closing the text twice (the map on the wall does)
; loads the people again with the LCD on, so tiles wait for the V-blank then.
	bit 6, d
	jr nz, .copy ; not $80-$9F
	push af
	ldh a, [rLCDC]
	add a ; LCDC_ENABLE
	jr nc, .off
	pop af
	rept 4
	srl b
	rr c
	endr
	ld b, a
	ex_de_hl
	jp CopyVideoData
.off
	pop af
.copy
;= 4-14
;@@ home/copy2.asm FarCopyDataDouble ac1deb11
FarCopyDataDouble::
; Expand bc bytes of 1bpp image data from a:hl to 2bpp data at de (always VRAM).
;= 4-9
	call GGCopy1bppToVRAM
;= 20-23
;@@ home/copy2.asm CopyVideoData 5501d775
CopyVideoData::
; Wait for the next VBlank, then copy c 2bpp
; tiles from b:de to hl, 8 tiles at a time.
; This takes c/8 frames.
	call GGAddObjSource
	ld a, [wIsInBattle]
	and a
	call nz, GGPicPlanes ; the animations redraw the pictures
;= 6-31

;= 34-50
;@@ home/copy2.asm CopyVideoDataDouble e9535001
CopyVideoDataDouble::
; same for 1bpp tiles
	push bc
	set 7, b
	call GGAddObjSource
	pop bc
;= 5-29

;= 32-48
;@@ home/tilemap.asm FillMemory ecea7cbf
FillMemory::
; Fill bc bytes at hl with a. hl may be a Game Boy VRAM address while the LCD is off.
	bit 6, h
	jp z, GGFillVRAM ; $80-$9F
;= 3-13
;@@ home/vcopy.asm * 0861039a
;= 4-17
;@@ home/uncompress.asm *
; pictures are stored uncompressed, 7x7 tiles, already centred and scaled (see tools/build.py)
UncompressSpriteData::
	ld [gPicBank], a
	ret
;@@ home/pics.asm * d33f4358
;= 1-10
	ld a, [wMonHPicBank]
	ld [gPicBank], a
	ret

;= 48-52
	pop de
	; fall through

; postprocesses uncompressed sprite chunks to a 2bpp sprite and loads it into video ram
; de: destination location
LoadUncompressedSpriteData::
InterlaceMergeSpriteBuffers::
	ld h, d
	ld l, e
	ld a, [wSpriteInputPtr]
	ld e, a
	ld a, [wSpriteInputPtr + 1]
	ld d, a
	ld a, [wSpriteFlipped]
	ld [gTileFlip], a
	call GGPicPlanes
	ld a, [gPicBank]
	ld b, a
	ld c, PIC_SIZE
	call CopyVideoData
	xor a
	ld [gTileFlip], a
	ld [gPlanes], a
	ld [gPlanes + 1], a
	ret
