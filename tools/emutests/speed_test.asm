; speed test.  Interrupts off; count loop
; iterations over 40 frames, VSYNC rising edge to rising edge (PPI port B
; bit 0).  Both loops: ld a,(hl) 2 + ld (hl),a 2 + inc de 2 + in a,(c) 4 +
; rra 1 + jp 3 = 14 us; each frame end adds ld a,(nn) 4 + dec a 1 +
; ld (nn),a 4 + jp nz 3 = 12 us.  Expected DE = (40 x 19968 - 40 x 12) / 14
; = 57,017 (a 312-line 64-us frame).  Result: 0x9000 = DE, 0x9002 = 0x5A.
FR      equ 0x9010
        org 0x0000
        di
        ld sp,0xC000
        ld hl,crtc              ; a standard 50 Hz frame
        ld e,0
crl:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,crl
        ld a,40
        ld (FR),a
        ld hl,0x8000
        ld bc,0xF500
sync0:  in a,(c)                ; wait for VSYNC low, then its rising edge
        rra
        jr c,sync0
sync1:  in a,(c)
        rra
        jr nc,sync1
        ld de,0
hi:     ld a,(hl)               ; VSYNC high
        ld (hl),a
        inc de
        in a,(c)
        rra
        jp c,hi
lo:     ld a,(hl)               ; VSYNC low
        ld (hl),a
        inc de
        in a,(c)
        rra
        jp nc,lo
        ld a,(FR)               ; a rising edge: one frame done
        dec a
        ld (FR),a
        jp nz,hi
        ld (0x9000),de
        ld a,0x5A
        ld (0x9002),a
        halt
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
