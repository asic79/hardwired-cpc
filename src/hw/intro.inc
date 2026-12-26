; intro.inc - the cinematic intro's sound: the Amiga's own, 4-bit differences
; on a level 0-30, packed as runs of 1-8 of them from a dictionary
; (tools/hwintro.py), 7.8 kHz on all three PSG channels.
; Sound-DMA channel 0: R8, R10 in turns; channel 1: R9, R7 = 0x3F (tones and
; noise off, so a volume is a level).  One frame of lists ahead, as music.inc.
; The buffers and the dictionary (0x9000-0xB0FF) are free again after the intro;
; the levels' tables are in the kernel at IT_PAGE.
        include "intro_n.inc"
IB_0    equ   0xA600              ; two of each, 0x280 apart
IB_1    equ   0xAB00
I_DIFF  equ   0xB000              ; the frame's 156 differences
I_LEFT  equ   MV + 51             ; frames to go
I_PTR   equ   MV + 53
I_PAGE  equ   MV + 55
I_BUF   equ   MV + 56
I_LEVEL equ   MV + 57

int_init:
        ld    hl,IB_0
        ld    de,0x080A
        call  ii_b
        ld    hl,IB_0 + 0x280
        call  ii_b
        ld    de,0x0907
        ld    hl,IB_1
        call  ii_b
        ld    hl,IB_1 + 0x280
        call  ii_b
        ifdef START_ORD           ; a test build: the remix from that entry on
        ld    hl,2
        else
        ld    hl,INTRO_N
        endif
        ld    (I_LEFT),hl
        ld    a,INTRO_PAGE
        ld    (I_PAGE),a
        ifndef START_ORD
        call  map_page
        ld    hl,0xC000           ; the dictionary
        ld    de,IR
        ld    bc,IR_N
        ldir
        ld    (I_PTR),hl
        endif
        xor   a
        ld    (I_BUF),a
        ld    (I_LEVEL),a
        ret
ii_b:   ld    b,156               ; LOAD D,0  LOAD E,0 (R7: 0x3F) ... STOP
ii_b1:  ld    (hl),0
        inc   hl
        ld    (hl),d
        inc   hl
        ld    a,e
        cp    7
        ld    a,0
        jr    nz,ii_b2
        ld    a,0x3F
ii_b2:  ld    (hl),a
        inc   hl
        ld    (hl),e
        inc   hl
        djnz  ii_b1
        ld    (hl),0x20
        inc   hl
        ld    (hl),0x40
        ret

int_frame:                        ; HL = I_LEFT
        dec   hl
        ld    (I_LEFT),hl
        ld    a,(I_BUF)
        xor   1
        ld    (I_BUF),a
        ld    de,IB_0
        ld    iy,IB_1 + 104       ; the middle of the first third
        jr    z,if_1
        ld    de,IB_0 + 0x280
        ld    iy,IB_1 + 0x280 + 104
if_1:   ld    (M_P0),de
        push  iy
        pop   hl
        ld    bc,-104
        add   hl,bc
        ld    (M_P1),hl
        ifdef START_ORD           ; its two frames silent: the test carts have
        xor   a                   ; no intro pages (junk = a loud beep)
        else
        ld    a,3
        endif
        ld    (M_PD),a
        ifndef START_ORD
        ld    a,(I_PAGE)
        call  map_page
        ld    hl,(I_PTR)
        ld    a,(hl)              ; how many runs; 0: on the next page
        or    a
        jr    nz,if_2
        ld    a,(I_PAGE)
        inc   a
        ld    (I_PAGE),a
        call  map_page
        ld    hl,0xC000
        ld    a,(hl)
if_2:   inc   hl
        ld    b,a
        inc   b
        ld    a,(hl)              ; the addresses' page: which step sizes
        inc   hl
        exx
        ld    b,a
        ld    c,0xFF              ; (156 LDI leave B alone)
        ld    de,I_DIFF
        ld    ixh,ii_run >> 8
        jp    ii_run
if_3:   ld    (I_PTR),hl
        endif
        ld    bc,I_DIFF
        ld    a,(I_LEVEL)
        ld    l,a
        ld    h,IT_PAGE
        call  int_26
        call  int_26
        call  int_26
        ld    a,l
        ld    (I_LEVEL),a
        ret

        macro INTSMP D            ; one sample, 26 NOPs
        ld    a,(bc)
        inc   c
        add   a,l
        ld    l,a
        ld    a,(hl)              ; A and C
        ld    (de),a
        inc   e
        inc   de
        ld    (de),a
        inc   e
        inc   de
        inc   h
        ld    a,(hl)              ; B
        ld    (iy + D),a
        dec   h
        endm
int_26:
x       = 0
        rept  26
        INTSMP x * 8 - 104
        INTSMP x * 8 - 100
x       = x + 1
        endr
        push  bc
        ld    bc,208
        add   iy,bc
        pop   bc
        ret

        ifndef START_ORD
; ---- a frame's differences: the runs' numbers at HL', B' = their number + 1,
; B = the page of their addresses (28 NOPs a run + 5 a difference)
        align 256
ii_run: exx
        dec   b
        jp    z,if_3
        ld    a,(hl)
        inc   hl
        exx
        ld    l,a
        ld    h,b
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        ld    a,(hl)              ; where in the chain
        inc   hl
        ld    ixl,a
        jp    (ix)
        assert $ <= ii_run + I_CHAIN
        ds    ii_run + I_CHAIN - $,0
        rept  8
        ldi
        endr
        jp    ii_run
        endif
