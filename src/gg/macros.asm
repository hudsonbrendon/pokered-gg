; Z80 instructions the SM83 does not have, and Game Gear ports.

DEF VDP_DATA  EQU $be
DEF VDP_CTRL  EQU $bf
DEF VDP_VLINE EQU $7e
DEF PSG_PORT  EQU $7f

DEF BANK_HOME2 EQU $2d ; code that lives in slot 2 ($8000), always mapped except while FRAM is

; VRAM: $0000 BG patterns (index = GB tile id), $2000 sprite patterns (2 per OAM entry),
;       $3000 name table of vBGMap0, $3800 name table of vBGMap1, $3f00 sprite attribute table
DEF OBJ_SOURCES EQU 22 ; entries of gObjSrc
DEF HP_ROWS EQU 14 ; screen rows that can hold a coloured HP bar (size of gRowSub)
; OAM attribute bits the original leaves alone
DEF OAM_SUB_1 EQU 1 << 1 ; bits 1-2: object sub-palette 0-2 (OBP1 is sub-palette 3)
DEF OAM_SUB   EQU 3 << 1
DEF B_OAM_SUB EQU 1
DEF OAM_GRASS EQU 1 << 3 ; hidden by the grass tile
DEF GG_LEFT EQU 48 ; LCD position inside the 256x192 frame
DEF GG_TOP  EQU 24
DEF GG_MAP_ROWS EQU 28 ; a name table is 28 rows tall, not 32

MACRO out_a ; port
	db $d3, \1
ENDM
MACRO in_a ; port
	db $db, \1
ENDM
MACRO outi
	db $ed, $a3
ENDM
MACRO otir
	db $ed, $b3
ENDM
MACRO ldir
	db $ed, $b0
ENDM
MACRO lddr
	db $ed, $b8
ENDM
MACRO out_c_d ; out (c), d
	db $ed, $51
ENDM
MACRO out_c_e ; out (c), e
	db $ed, $59
ENDM
MACRO out_c_a ; out (c), a
	db $ed, $79
ENDM
MACRO ex_de_hl
	db $eb
ENDM
MACRO ex_af
	db $08
ENDM
MACRO exx
	db $d9
ENDM
MACRO ex_sp_hl ; ex (sp), hl
	db $e3
ENDM
MACRO ld_a_r
	db $ed, $5f
ENDM
MACRO im1
	db $ed, $56
ENDM
MACRO sbc_hl_de
	db $ed, $52
ENDM
MACRO sbc_hl_bc
	db $ed, $42
ENDM
MACRO ld_hl_mem ; ld hl, (nn)
	db $2a
	dw \1
ENDM
MACRO ld_mem_hl ; ld (nn), hl
	db $22
	dw \1
ENDM
MACRO ld_de_mem
	db $ed, $5b
	dw \1
ENDM
MACRO ld_mem_de
	db $ed, $53
	dw \1
ENDM
MACRO ld_bc_mem
	db $ed, $4b
	dw \1
ENDM
MACRO ld_mem_bc
	db $ed, $43
	dw \1
ENDM
MACRO djnz
	db $10
	db LOW(\1 - @ - 1)
ENDM

MACRO vdp_reg ; register, value (uses a)
	ld a, \2
	out_a VDP_CTRL
	ld a, $80 | (\1)
	out_a VDP_CTRL
ENDM
MACRO vdp_addr_hl ; hl = VRAM address with bit 14 already set (uses a)
	ld a, l
	out_a VDP_CTRL
	ld a, h
	out_a VDP_CTRL
ENDM

MACRO GGRGB ; red, green, blue (0-31) triplets -> Game Gear colours
	REPT _NARG / 3
		dw ((\1) >> 1) | ((\2) >> 1) << 4 | ((\3) >> 1) << 8
		SHIFT 3
	ENDR
ENDM

; Slot 2 register: Home2 or 16 KB of FRAM. The interrupt handler puts Home2 back while it runs.
MACRO fram_on
	ld a, 8
	ld [$fffc], a
ENDM
MACRO fram_off ; preserves flags
	ld a, 0
	ld [$fffc], a
ENDM
