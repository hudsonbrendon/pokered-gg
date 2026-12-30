; The console mirrors $C000-$DFFF at $E000-$FFFF, so the Game Boy's I/O registers ($FF00-$FF7F)
; and HRAM ($FF80-) are plain RAM at $DF00-$DFF4. The port reads the "registers" as shadows.
; $FFF8-$FFFF are cartridge registers: nothing may live at $DFF8-$DFFF.

SECTION "GG IO Shadow", WRAM0[$df00]

gIOShadow:: ds 8 ; $FF00-$FF4C, and the sound state in registers the Game Boy does not have
	ds 1
gSndSweep:: db
gSndMaster:: db
gSndNoise:: db
	ds $27 - $0c
gSnd1:: ds 2 ; volume, envelope counter
gSnd2:: ds 2
gSnd4:: ds 2
gFlowerSub:: db ; sub-palette of the animated flower tile
	ds $4d - $2e

gTileBuf:: ds 32
gPlanes:: dw ; value of bit planes 2 and 3 for BG tiles being uploaded (sub-palette)
gTileFlip:: db ; nonzero: uploads mirror each tile horizontally
gPicBank:: db ; bank of the picture selected by UncompressSpriteData
gLastBGP:: db
gLastOBP0:: db
gLastOBP1:: db
gPalDirty:: db
gObjEnd:: db ; low byte of the X coordinate + 1 of the last visible OAM entry
gVramDest:: dw
gObjReverse:: db ; bit 0: send the sprites in reverse order this frame
gObjPeak:: db ; highest gObjEnd of the last frames, going down by 1 per frame
gObjLate:: db ; nonzero: some entries still need an upload, this is the first (low byte of its attributes)
gObjHeld:: db ; frames for which the old picture was kept, waiting for them
gObjSlow:: db ; nonzero: patterns are being sent while the picture is drawn
gMapFlags:: db ; high byte of the name table entries: $10 = background in front of the sprites
	ds gIOShadow + $80 - @

SECTION "GG RAM", WRAM0

; what is uploaded for each OAM entry: tile id, flags (attribute bits 4-6, bit 3 valid, bit 0 buffer)
gOamKey:: ds OAM_COUNT * 2
; where the GB would find each object tile: first tile, count, bank (bit 7 = 1bpp, bit 6 = BG VRAM), address
gObjSrc:: ds OBJ_SOURCES * 5
gObjSrcEnd::
gGrass:: ds TILE_HEIGHT ; pixels of the grass tile that hide a sprite

SECTION "GG RAM 2", WRAM0

gPals:: ds 8 ; palette ids: 4 background sub-palettes, 4 object ones
gPalCmd:: db ; last SET_PAL_* command
gRowPtr:: dw ; see GGMapRows
gPhaseX:: db ; position of the sprite tile being uploaded inside the 8x8 grid of the background
gPhaseY:: db
