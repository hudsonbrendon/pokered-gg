; Everything that wrote to VRAM directly, wrapped the 32-row map or timed itself to the scanline.
;@@ home/overworld.asm ScheduleSouthRowRedraw ba5f39c1
;= 1-3
	ld bc, $200
	call GGMapViewPlusBC
	ld a, h
;= 13-18
;@@ engine/overworld/elevator.asm ShakeElevatorRedrawRow 99688e62
ShakeElevatorRedrawRow:
; Redraws slightly above the top and bottom edges of the screen in the bgmap
	push de
	hlcoord 0, 0
	call CopyToRedrawRowOrColumnSrcTiles
	pop bc
	call GGMapViewPlusBC
	ld a, l
	ldh [hRedrawRowOrColumnDest], a
	ld a, h
	ldh [hRedrawRowOrColumnDest + 1], a
	ld a, REDRAW_ROW
	ldh [hRedrawRowOrColumnMode], a
	jp Delay3
;@@ engine/overworld/update_map.asm RedrawMapView 6bc8fab5
;= 1-13
	hlcoord 0, 0
	ld bc, 0
	ld d, SCREEN_HEIGHT / 2 ; number of rows of 2x2 tiles (this covers the whole screen)
.redrawRowLoop
	push de
	push bc
	call CopyToRedrawRowOrColumnSrcTiles
	pop bc
	push hl
	push bc
	call GGMapViewPlusBC
	ld a, h
;= 53-58
	pop bc
	ld hl, 2 * TILEMAP_WIDTH
	add hl, bc
	ld b, h
	ld c, l
	pop hl
	pop de
	dec d
;= 65-70
;@@ engine/battle/animations.asm WavyScreen_SetSCX 6be878c0
WavyScreen_SetSCX:
; once per scanline. The original writes about twice in each H-blank, so it uses every other offset
	ldh a, [rLY]
	ld b, a
.wait
	ldh a, [rLY]
	cp b
	jr z, .wait
	ld a, [hl]
	call GGSplitSCX
	inc hl
	ld a, [hl]
	cp d ; have we reached the end?
	jr z, .restart
;= 7-10
.restart
;= 11-12
;@@ engine/battle/animations.asm AnimationShakeEnemyHUD 912cca1b
AnimationShakeEnemyHUD:
; Shakes the background above line 56 (the enemy HUD), like the original does by covering the rest
; with the window. The part of the player's pic that is above that line becomes sprites.
;= 5-8
	call ShakeEnemyHUD_WritePlayerMonPicOAM
	hlcoord 1, 5
	lb bc, 2, 7
	call ClearScreenArea
	call Delay3
	lb bc, 32, 2 ; frames, pixels
.loop
	ld a, c
	ldh [hSCX], a
	call DelayFrame
.wait
	ldh a, [rLY]
	cp 56
	jr nz, .wait
	xor a
	call GGSplitSCX
	dec b
	jr z, .done
	bit 0, b
	jr nz, .loop
	xor a ; change direction every two frames
	sub c
	ld c, a
	jr .loop
.done
;= 10-11
	call AnimationShowMonPic
	call Delay3
	jp ClearSprites
;@@ engine/battle/animations.asm ShakeEnemyHUD_ShakeBG cda9b258
;@@ engine/movie/intro.asm IntroClearCommon 8aa60e9d
IntroClearCommon:
	xor a
	jp FillMemory
;@@ engine/movie/intro.asm IntroPlaceBlackTiles da7372a8
IntroPlaceBlackTiles:
	ld b, 0
	ld a, 1
	jp FillMemory
;@@ engine/movie/credits.asm ShiftFontColorIndex b44abcd8
ShiftFontColorIndex:
; Zero every second byte at hl, writing a total of bc bytes: black becomes light gray, so that
; palettes can fade the text while the black bars remain solid.
	jp GGClearPlane0
;@@ engine/movie/credits.asm ScrollCreditsMonLeft b13c1cce
;= 1-7
	call GGCreditsClearColumn ; what left the screen must not come back on the other side
;= 8-11
;@@ engine/movie/trade.asm Trade_ShowPlayerMon bb96abb9
Trade_ShowPlayerMon:
; the original slides the picture (background) and the text box (window) in from opposite sides
	ld a, LCDC_ON | LCDC_WIN_9800 | LCDC_WIN_OFF | LCDC_BLOCK21 | LCDC_BG_9C00 | LCDC_OBJ_8 | LCDC_OBJ_ON | LCDC_BG_ON
	ldh [rLCDC], a
	ld a, $86
;= 8-10
	call ClearScreen
	hlcoord 4, 10
;= 12-15
;= 19-25
;= 27-41
;@@ engine/movie/trade.asm Trade_ShowClearedWindow bc1457a2
;= 1-5
	call GGClearMap1Edge ; it shows on the left when the window slides away
;= 6-14
