; what glzcalc.asm, glzdraw.asm and glenz.asm share
G_XY    equ   0x9700              ; 26 corners: x (pixels from the box's left), y (cells + 16)
G_EV    equ   0x9740              ; 72 edges: pen bits, 8 = outline, 0x10 = its direction
G_V     equ   0x9790
G_N     equ   G_V + 0             ; the picture's time: frames from the object's start
G_SEG   equ   G_V + 2             ; the shape it turns into (its record)
G_LEFT  equ   G_V + 4             ; frames left of that
G_R     equ   G_V + 5             ; how far the last shape still is, 0x4000 = all of it
G_VEL   equ   G_V + 7
G_DIRTY equ   G_V + 10            ; an interrupt came: its return address may be in the marks
; glenz.asm's own
G_T     equ   G_V + 16            ; the frame (of the whole demo after the intro, as the tools count)
G_CNT   equ   G_V + 18            ; frames since this title came on; negative: before the first
G_TN    equ   G_V + 19            ; titles to come and the blank screen after them
G_PREV  equ   G_V + 20            ; the picture before
G_ISP   equ   G_V + 22            ; SP when the interrupt came
G_ISTK  equ   0x9F80              ; the frame interrupt's stack
G_XSTK  equ   0x9E40              ; the others'
G_TSTK  equ   0x9E00              ; where SP is between two columns
