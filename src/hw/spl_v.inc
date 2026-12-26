; what splbank.asm and spl.asm share (RAM the bobs have left)
S_REC   equ   0x9700              ; the picture's record: its first byte, edges, points, 8 corners, the curve
S_V     equ   0x97C0
S_ENDS  equ   S_V                 ; screen 0, 1: its notes' ends (steep, flat)
S_TS    equ   S_V + 8             ; the notes being written
S_TF    equ   S_V + 10
S_DRAW  equ   S_V + 12            ; the RAM configuration at 0x4000 (spl.asm: S_CFG)
S_CNT   equ   S_V + 13            ; frames until the next picture is due
S_RDY   equ   S_V + 14            ; 1: it is drawn
S_NEXT  equ   S_V + 15            ; its frames, three inks
S_SCR   equ   S_V + 23            ; the screen drawn on (0, 1)
S_PTR   equ   S_V + 24            ; the script
S_LATE  equ   S_V + 26            ; pictures shown late
S_SP    equ   S_V + 28
; the notes grow downwards; an interrupt may use the 80 bytes below their end
TR_S0   equ   0x9AFE
TR_S1   equ   0xB690
TR_F0   equ   0xA910
TR_F1   equ   0xB3F0
