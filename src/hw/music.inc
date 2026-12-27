; music.inc - the soundtrack: three sound-DMA lists a frame, built from the
; streams of tools/hwmusic.py (formats there).  Channel 0 = the PSG (and
; voice A's SID), 1 = the digidrums (a volume a line), 2 = voice C's SID.
; mus_init once; mus_go at the same raster line of every frame, with the ASIC
; page in: it starts the lists built last frame; mus_build builds the next.

MB_0    equ   0x8000              ; lists, two of each: 256 bytes, aligned
MB_2    equ   0x8200
MB_1    equ   0x8400              ; 313 words, 0x300 apart
MV      equ   0x8A00
M_BUF   equ   MV + 0              ; 0 / 1: the pair to build
M_ORD   equ   MV + 1              ; the order: next entry
M_LEFT  equ   MV + 3              ; frames left in this pattern
M_BANK  equ   MV + 4              ; the RAM bank its records are in
M_PTR   equ   MV + 5
M_FLAG  equ   MV + 10
M_CPAGE equ   MV + 11             ; the drums' lists: the next frame's (0xFF: silence)
M_CPTR  equ   MV + 12
M_LPAGE equ   MV + 14             ; their new bytes: where the last ones ended
M_LPTR  equ   MV + 15
M_SEGS  equ   MV + 17             ; this frame's list, copied, and a 0 (34 at most)
M_P0    equ   MV + 60             ; the lists built last, to start next
M_P1    equ   MV + 62
M_P2    equ   MV + 64
M_PD    equ   MV + 66             ; their channels (DCSR)

mus_init:
        ld    hl,MB_0             ; empty lists: STOP
        ld    b,4
mi_l:   ld    (hl),0x20
        inc   l
        ld    (hl),0x40
        dec   l
        inc   h
        djnz  mi_l
        ld    hl,MB_1             ; LOAD R9,0 x 312, STOP
        call  mi_d
        ld    hl,MB_1 + 0x300
        call  mi_d
        xor   a
        ld    (M_BUF),a
        ld    (M_PD),a
        call  int_init
        ifndef START_ORD
        ret                       ; the first pattern: show.inc, over the last pictures
        endif
        ld    hl,order            ; the first pattern, whole
        call  up_start
        push  hl
        call  up_all
        pop   hl
        jr    mn_1
; ---- the next entry: frames, the bank its records are in, and the job to
; unpack the following pattern meanwhile (page 0 = none)
mus_next:
        ld    hl,(M_ORD)
        ld    a,(hl)
        inc   a
        jr    nz,mn_1
        ld    hl,order + 5        ; the end: from the top. NOT with this order: its byte after the 0xFF is 1, the first pattern
                                  ; would be in the other bank (hwmusic.py's plan()); end.asm stops the machine before that
mn_1:   ld    a,(hl)
        ld    (M_LEFT),a
        inc   hl
        call  up_bnk
        ld    (M_BANK),a
        ld    (M_PTR),de
        ld    a,(hl)
        or    a
        jr    nz,mn_2
        ld    de,5
        add   hl,de
        jr    mn_3
mn_2:   call  up_start
mn_3:   ld    (M_ORD),hl
        ret
mi_d:   ld    bc,312
mi_d1:  ld    (hl),0
        inc   hl
        ld    (hl),0x09
        inc   hl
        dec   bc
        ld    a,b
        or    c
        jr    nz,mi_d1
        ld    (hl),0x20
        inc   hl
        ld    (hl),0x40
        ret

mus_go:
        xor   a                   ; start the lists built last frame
        ld    (ASIC_DCSR),a
        ld    hl,(M_P0)
        ld    (ASIC_DMA0),hl
        ld    hl,(M_P1)
        ld    (ASIC_DMA0 + 4),hl
        ld    hl,(M_P2)
        ld    (ASIC_DMA0 + 8),hl
        ld    a,(M_PD)
        ld    (ASIC_DCSR),a
        ret

mus_build:
        ld    hl,(I_LEFT)         ; the intro first
        ld    a,h
        or    l
        jp    nz,int_frame

        ld    a,(M_BUF)
        ld    h,a
        ld    l,0
        add   a,MB_0 >> 8
        ld    h,a
        ld    (M_P0),hl
        add   a,2
        ld    h,a
        ld    (M_P2),hl
        ld    hl,MB_1
        rrca
        jr    nc,mf_1
        ld    h,(MB_1 >> 8) + 3
mf_1:   ld    (M_P1),hl
        ld    a,7
        ld    (M_PD),a

        ld    a,(M_BANK)          ; the record
        call  bank_in
        ld    hl,(M_PTR)
        ld    a,(hl)
        inc   hl
        ld    (M_FLAG),a
        rrca
        jr    nc,mf_2
        ld    de,M_CPAGE          ; the drums go on elsewhere
        ld    bc,6
        ldir
mf_2:   ld    a,(M_BUF)
        add   a,MB_0 >> 8
        ld    d,a
        ld    e,0
        call  list_a
        ld    a,(M_BUF)
        add   a,MB_2 >> 8
        ld    d,a
        ld    e,0
        call  list_c
        ld    (M_PTR),hl
        call  bank_out

        ld    de,MB_1             ; the drums
        ld    a,(M_BUF)
        or    a
        jr    z,mf_4
        ld    d,(MB_1 >> 8) + 3
mf_4:   ld    a,(M_CPAGE)
        cp    0xFF
        jr    nz,mf_l
        ld    hl,zeros
        ld    a,156
        call  digi
        jp    mf_7
mf_l:   call  map_page            ; the frame's list
        ld    hl,(M_CPTR)
        ld    a,(hl)
        inc   hl
        or    a
        jr    nz,mf_c
        ld    a,(hl)              ; it is elsewhere
        ld    (M_CPAGE),a
        inc   hl
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        ld    (M_CPTR),bc
        jr    mf_l
mf_c:   push  de
        ld    c,a
        ld    b,0
        ld    de,M_SEGS
        ldir
        ld    (M_CPTR),hl
        xor   a
        ld    (de),a
        pop   de
        ld    hl,M_SEGS
mf_6:   ld    a,(hl)              ; a piece
        inc   l
        sub   157
        jr    c,mf_n              ; new bytes, or the end
        jr    z,mf_z              ; silence
        sub   3
        jr    c,mf_w
        call  map_page            ; stored before
        ld    c,(hl)
        inc   l
        ld    b,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        push  hl
        ld    h,b
        ld    l,c
        call  digi
        pop   hl
        jr    mf_6
mf_z:   ld    a,(hl)
        inc   l
        push  hl
        ld    hl,zeros
        call  digi
        pop   hl
        jr    mf_6
mf_w:   ld    c,(hl)              ; new ones from a new place
        inc   l
        ld    b,(hl)
        inc   l
        ld    (M_LPTR),bc
        ld    a,(hl)
        inc   l
        ld    (M_LPAGE),a
        ld    a,(hl)
        inc   l
        jr    mf_m
mf_n:   add   a,157
        jr    z,mf_7
mf_m:   push  hl
        push  af                  ; (AF' may be the scene's)
        ld    a,(M_LPAGE)
        call  map_page
        pop   af
        ld    hl,(M_LPTR)
        call  digi
        ld    (M_LPTR),hl
        pop   hl
        jr    mf_6

mf_7:   ld    hl,M_BUF
        ld    a,(hl)
        xor   1
        ld    (hl),a
        ld    hl,M_LEFT
        dec   (hl)
        ret   nz
        jp    mus_next

; ---- one channel's list: HL = the record, DE = the buffer (256, aligned)
        macro LISTGEN REG
        ld    a,(hl)
        inc   hl
        or    a
        jr    z,.done
        ld    ixl,a
.group: ld    a,(hl)              ; raw words
        inc   hl
        add   a,a
        jr    z,.cyc
        ld    c,a
        ld    b,0
        ldir
.cyc:   ld    a,(hl)              ; SID cycles
        inc   hl
        or    a
        jr    z,.next
        ld    b,a
        ld    c,(hl)              ; the level
        inc   hl
        ex    de,hl
.c1:    ld    (hl),c
        inc   l
        ld    (hl),REG
        inc   l
        ld    a,(de)
        inc   de
        ld    (hl),a
        inc   l
        ld    (hl),0x10
        inc   l
        ld    (hl),0
        inc   l
        ld    (hl),REG
        inc   l
        ld    a,(de)
        inc   de
        ld    (hl),a
        inc   l
        ld    (hl),0x10
        inc   l
        djnz  .c1
        ex    de,hl
.next:  dec   ixl
        jr    nz,.group
.done:  ex    de,hl
        ld    (hl),0x20           ; STOP
        inc   l
        ld    (hl),0x40
        ex    de,hl
        ret
        endm

list_a: LISTGEN 8
list_c: LISTGEN 10

; ---- A bytes at HL -> 2 x A volumes in the drum list at DE (20 NOPs a byte)
digi:   push  hl
        ld    h,digi_t >> 8       ; into the unrolled loop: 12 bytes a step
        ld    l,a
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        ld    b,nib_hi >> 8
        ex    (sp),hl
        ret
digi_u: rept  156
        ld    c,(hl)
        inc   hl
        ld    a,(bc)
        ld    (de),a
        inc   e                   ; (DE is a multiple of 4 here)
        inc   e
        inc   b
        ld    a,(bc)
        ld    (de),a
        inc   e
        inc   de
        dec   b
        endr
        ret
zeros:  ds    156,0
