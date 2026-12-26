; Second-split test cart.  Three solid screen blocks:
; 0xC000 (MA 0x3000) pen pattern 0xFF, 0x4000 (MA 0x1000) 0x0F, 0x8000
; (MA 0x2000) 0xF0.  Split 1 at line 50 -> MA 0x1000; a raster interrupt at
; line 60 re-arms the split for line 100 -> MA 0x2000; one at line 180 puts
; split 1 back for the next frame.  Expected (AceDL / MAME / a GX4000):
; three bands - rows 0-49, 50-99, 100-199.
        org 0x0000
        di
        ld sp,0xC000            ; stack in 0xBFD0-0xBFFF (never displayed)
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
        ld a,0x89               ; mode 1, lower ROM on, upper ROM off
        out (c),a
        ld hl,inks              ; pens 0-3 and the border
        ld e,0
ink:    out (c),e
        ld a,(hl)
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 4
        jr nz,ink
        ld a,0x10
        out (c),a
        ld a,0x54
        out (c),a
        ld hl,0xC000            ; fill the three blocks (RAM; ASIC page off)
        ld a,0xFF
        call fill
        ld hl,0x4000
        ld a,0x0F
        call fill
        ld hl,0x8000
        ld a,0xF0
        ld bc,0x3FC0            ; stop short of the stack / PHASE
        call fill_n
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
        call arm1
        ei
loop:   jr loop
arm1:   xor a
        ld (PHASE),a
        ld a,50                 ; split 1: line 50 -> MA 0x1000
        ld (0x6801),a
        ld a,0x10
        ld (0x6802),a
        xor a
        ld (0x6803),a
        ld a,60
        ld (0x6800),a           ; PRI at line 60
        ret
PHASE   equ 0xBFD0
isr:    push af
        ld a,(PHASE)
        or a
        jr nz,isr_b
        inc a
        ld (PHASE),a
        ld a,100                ; re-arm: line 100 -> MA 0x2000
        ld (0x6801),a
        ld a,0x20
        ld (0x6802),a
        xor a
        ld (0x6803),a
        ld a,180
        ld (0x6800),a
        jr isr_x
isr_b:  call arm1
isr_x:  pop af
        ei
        ret
fill:   ld bc,0x4000
fill_n:
fl:     ld (hl),a
        inc hl
        dec bc
        ld e,a
        ld a,b
        or c
        ld a,e
        jr nz,fl
        ret
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
inks:   defb 0x54,0x4C,0x52,0x55
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
