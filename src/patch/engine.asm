;@@ engine/gfx/oam_dma.asm *
; no OAM DMA: see GGSprites
;@@ engine/battle/scale_sprites.asm *
ScaleSpriteByTwo:
; back pictures are stored already scaled
	ret
;@@ engine/gfx/palettes.asm LoadSGB 962823e5
LoadSGB:
; wOnSGB stays 0: effects use the palettes made for the four shades of the Game Boy
	ret
;@@ engine/gfx/palettes.asm SendSGBPackets 52cfd93e
SendSGBPackets:
	jp GGSetPalettes
;@@ engine/gfx/palettes.asm InitPartyMenuBlkPacket 480bdd59
InitPartyMenuBlkPacket:
	jp GGClearRowSubs
;@@ engine/gfx/palettes.asm UpdatePartyMenuBlkPacket ea73768f
UpdatePartyMenuBlkPacket:
; colour of the HP bar number [wWhichPartyMenuHPBar], which is on row 2n + 1 of the screen
;= 5-7
	ld hl, wPartyMenuHPBarColors
	add hl, de
	ld a, [hl]
	inc a
	ld hl, gRowSub + 1
	add hl, de
	add hl, de
	ld [hl], a
	ret
;@@ engine/gfx/palettes.asm PrepareSuperNintendoVRAMTransfer 092023dd
;@@ engine/gfx/palettes.asm CheckSGB a1807b6c
;@@ engine/gfx/palettes.asm SendMltReq1Packet b6893e7a
;@@ engine/gfx/palettes.asm CopyGfxToSuperNintendoVRAM be2354ed
;@@ engine/gfx/palettes.asm Wait7000 c51835c4
;@@ engine/gfx/palettes.asm InitCGBPalettes fda4cee8
;@@ engine/gfx/palettes.asm EmptyFunc3 3c180126
;@@ engine/gfx/palettes.asm CopySGBBorderTiles 2dfce55f
;@@ engine/gfx/palettes.asm SendSGBPacket 30f24ee2
;@@ engine/battle/core.asm _LoadTrainerPic 375c3bb0
_LoadTrainerPic:
; wTrainerPicPointer contains pointer to pic
;= 2-7
	ld a, BANK(RedPicFront)
	jr nz, .loadSprite
	ld a, [wTrainerClass]
	dec a
	ld hl, TrainerPicBanks
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [hl]
;= 11-13
	jp LoadUncompressedSpriteData
;@@ engine/gfx/mon_icons.asm UnusedPartyMonSpriteFunction bf273c29
;@@ engine/gfx/mon_icons.asm LoadMonPartySpriteGfxWithLCDDisabled b81cd6bc
;@@ engine/gfx/mon_icons.asm LoadMonPartySpriteGfx 6f99629f
LoadMonPartySpriteGfx:
LoadMonPartySpriteGfxWithLCDDisabled:
; 28 graphics, more than gObjSrc can hold: the table itself becomes the source
	ld bc, (BANK(MonPartySpritePointers) | $c0) << 8 | $7c
	ld de, MonPartySpritePointers
	ld hl, vSprites
	jp GGAddObjSource

