; 16 KB of FRAM at $8000-$BFFF. (VRAM bank 1 is only a name for the address range.)
SECTION "Save Data", VRAM[$8000], BANK[1]

;= ram/sram.asm * 2ded6661 16-24

sHallOfFame:: ds HOF_TEAM * HOF_TEAM_CAPACITY

; the boxes run past the end of the section, up to $BFFF
sBoxes::
	ASSERT sBoxes + NUM_BOXES * PACKED_BOX <= $c000
