; A box in FRAM: the number of Pokémon, then 20 of them. Trainer names have 7 letters and nicknames 10,
; so their terminators are implied, and the list of species repeats the first byte of each Pokémon.
DEF PACKED_OT   EQU 7
DEF PACKED_NICK EQU 10
DEF PACKED_MON  EQU BOXMON_STRUCT_LENGTH + PACKED_OT + PACKED_NICK
DEF PACKED_BOX  EQU 1 + MONS_PER_BOX * PACKED_MON
MACRO copy_box_fields ; bytes, source stride, destination stride: hl -> de, once per Pokémon
	ld a, MONS_PER_BOX
.loop\@
	ld bc, \1
	ldir
	ld bc, \2 - \1
	add hl, bc
	ex_de_hl
	ld bc, \3 - \1
	add hl, bc
	ex_de_hl
	dec a
	jr nz, .loop\@
ENDM
