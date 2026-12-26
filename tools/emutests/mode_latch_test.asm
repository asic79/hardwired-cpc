; Mode-latch test cart.  The screen is all 0xFF: mode 1
; shows pen 3 (blue), mode 0 pen 15 (red).  A raster interrupt at line 100
; writes mode 0 part-way along that line; one at line 180 writes mode 1.
; Latched at HSYNC: line 100 wholly blue, red from line 101.
; Applied at once: line 100 turns red part-way along.
        org 0x0000
        di
        ld sp,0xC000
        jp start
        ds 0x38-$,0
        jp isr
start:  im 1
        ld hl,crtc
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
        ld bc,0x7F00
        ld a,0x89               ; mode 1, lower ROM on, upper off
        out (c),a
        ld a,3
        out (c),a
        ld a,0x55               ; pen 3 blue
        out (c),a
        ld a,15
        out (c),a
        ld a,0x4C               ; pen 15 red
        out (c),a
        ld a,0x10
        out (c),a
        ld a,0x54               ; border black
        out (c),a
        ld hl,0xC000
        ld bc,0x3FC0
fl:     ld (hl),0xFF
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,fl
        ld bc,0xBC00            ; unlock the ASIC, page its registers in
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7F00
        ld a,0xB8
        out (c),a
        xor a
        ld (PHASE),a
        ld a,100
        ld (0x6800),a
        ei
loop:   jr loop
PHASE   equ 0xBFD0
isr:    push af
        push bc
        ld bc,0x7F00
        ld a,(PHASE)
        or a
        jr nz,isr_b
        ld a,0x88               ; mode 0 - mid line 100
        out (c),a
        ld a,1
        ld (PHASE),a
        ld a,180
        ld (0x6800),a
        jr isr_x
isr_b:  ld a,0x89               ; mode 1 again
        out (c),a
        xor a
        ld (PHASE),a
        ld a,100
        ld (0x6800),a
isr_x:  pop bc
        pop af
        ei
        ret
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
