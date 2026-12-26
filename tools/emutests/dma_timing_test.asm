; DMA sound timing test.
; DMA channel 0 runs a list from 0x9000: for i = 0..63: LOAD PSG R0 = i*4+1,
; PAUSE 37 (prescaler 0) - each value holds ~38 lines - then STOP.  A raster
; interrupt at line 50 reads PSG R0 back through the PPI each frame and logs
; it at 0x8000+n (n at 0x80FF).  The log is a pure function of the DMA
; timing (instruction per HSYNC, the PAUSE count, the prescaler).
LIST    equ 0x9000
LOG     equ 0x8000
LOGN    equ 0x80FF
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
        ld hl,LIST              ; build the DMA list
        ld c,1                  ; the value
        ld b,64
bl:     ld (hl),c               ; LOAD R0, value: 0x00vv
        inc hl
        ld (hl),0x00
        inc hl
        ld (hl),37              ; PAUSE 37: 0x1025
        inc hl
        ld (hl),0x10
        inc hl
        ld a,c
        add a,4
        ld c,a
        djnz bl
        ld (hl),0x20            ; STOP: 0x4020
        inc hl
        ld (hl),0x40
        xor a
        ld (LOGN),a
        ld bc,0xBC00            ; unlock, page the ASIC in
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
        ld a,50
        ld (0x6800),a           ; raster interrupt at line 50
        ld hl,LIST              ; DMA channel 0: address, prescaler 0, go
        ld (0x6C00),hl
        xor a
        ld (0x6C02),a
        ld a,0x01
        ld (0x6C0F),a
        ei
stop:   jr stop
isr:    push af
        push bc
        push hl
        ld bc,0xF400            ; PPI port A = 0 (register 0)
        xor a
        out (c),a
        ld bc,0xF6C0            ; latch the register address
        out (c),c
        ld bc,0xF600
        out (c),c
        ld bc,0xF792            ; port A input
        out (c),c
        ld bc,0xF640            ; read
        out (c),c
        ld b,0xF4
        in a,(c)
        ld bc,0xF600
        out (c),c
        ld bc,0xF782            ; port A output again
        out (c),c
        ld hl,LOGN
        ld c,(hl)
        inc (hl)
        ld b,0x80
        ld (bc),a               ; LOG[n] = R0
        pop hl
        pop bc
        pop af
        ei
        ret
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
