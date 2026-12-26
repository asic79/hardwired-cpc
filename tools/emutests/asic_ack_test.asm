; ASIC interrupt-acknowledge test cart.
; Log at 0x8000: count byte, then one byte per entry:
;   ISR entries: the DCSR value read first thing in the handler
;   phase markers 0xA1..0xA3 written by the main code
LOG     equ 0x8000
PTR     equ 0x80FE
DMALIST equ 0x9000
        org 0x0000
        di
        ld sp,0xC000
        jp start
        ds 0x38-$,0
        jp isr
start:  im 1
        ld bc,0xBC00            ; unlock the ASIC
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld hl,crtc              ; program the CRTC (a 50 Hz PAL frame)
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
        ld a,0x89               ; GA: mode 1, lower ROM on, upper off
        out (c),a
        ld a,0xB8               ; RMR2: cart page 0 at 0x0000, ASIC page at 0x4000
        out (c),a
        ld hl,LOG+1
        ld (PTR),hl
        xor a
        ld (LOG),a
        ld hl,0x4030            ; DMA list: INT + STOP
        ld (DMALIST),hl
        ld a,0x01
        ld (0x6805),a           ; IVR: bit 0 = 1 (status kept)
        ld a,100
        ld (0x6800),a           ; PRI at line 100
        ld a,0xA1
        call mark
        ei
        call wait_frames        ; phase 1: raster interrupts only
        ld a,0xA2
        call mark
        ei
        call kick_dma           ; phase 2: DMA INT, IVR bit 0 = 1
        call wait_frames
        di
        xor a
        ld (0x6805),a           ; IVR bit 0 = 0 (cleared by the acknowledge)
        ld a,0xA3
        call mark
        ei
        call kick_dma           ; phase 3
        call wait_frames
        di
        halt

kick_dma:
        ld hl,DMALIST
        ld (0x6C00),hl
        xor a
        ld (0x6C02),a
        ld a,0x01
        ld (0x6C0F),a           ; enable channel 0
        ret
wait_frames:
        ld de,0
wf:     dec de
        ld a,d
        or e
        jr nz,wf
        ret
mark:   push hl
        di
        ld hl,(PTR)
        ld (hl),a
        inc hl
        ld (PTR),hl
        ld hl,LOG
        inc (hl)
        pop hl
        ret
isr:    push af
        push hl
        ld a,(0x6C0F)           ; DCSR, first thing
        ld hl,(PTR)
        ld (hl),a
        inc hl
        ld (PTR),hl
        ld hl,LOG
        inc (hl)
        ld a,(0x6C0F)
        and 0x70
        jr z,isr_x
        ld (0x6C0F),a           ; write 1: clear the DMA interrupt status
isr_x:  pop hl
        pop af
        ei
        ret
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
