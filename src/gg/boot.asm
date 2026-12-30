SECTION "GG Boot", ROM0[$0000]
NULL::
	di
	im1
	ld sp, $dff0
	jp GGBoot

SECTION "GG IRQ", ROM0[$0038]
	jp VBlank

SECTION "GG Boot 2", ROM0

GGBoot:
	; no cartridge register but those of the Sega mapper is ever written. RAM is random now, and
	; the interrupt handler reads $fffc
	xor a
	ld [$fffc], a
	ld [$fffd], a
	inc a
	ld [$fffe], a
	ld a, BANK_HOME2
	ld [$ffff], a
	jp Init

SECTION "GG Header", ROMX[$7ff0], BANK[1]
	db $54, $4d, $52, $20, $53, $45, $47, $41 ; "TMR SEGA" in ASCII, not in the game charmap
	db 0, 0, 0, 0, 0, 0, 0, $72 ; export, 1 MB; checksum by tools/build.py
