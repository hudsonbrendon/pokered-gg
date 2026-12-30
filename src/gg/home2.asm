SECTION "Home2 ROM", ROMX[$4000], BANK[BANK_HOME2]
LOAD "Home2", VRAM[$8000]
GGReverseBits:: ; must stay page aligned
FOR n, 256
	db (n & $01) << 7 | (n & $02) << 5 | (n & $04) << 3 | (n & $08) << 1 | (n & $10) >> 1 | (n & $20) >> 3 | (n & $40) >> 5 | (n & $80) >> 7
ENDR
INCLUDE "gg/video.asm"
INCLUDE "gg/sprites.asm"
INCLUDE "gg/color.asm"
INCLUDE "gg/sound.asm"
INCLUDE "gg/audio_shared.asm"
INCLUDE "gg/trainer_pics.asm"
ENDL
