; iceplane.inc - the plane that flies in: mode 1, pen 1.  Its outline (3-5 corners a frame, data) -> a column and a pixel for each line's
; two ends; then only the bytes that change between the last picture's lines and the new ones.  The standard RAM is in.
; A picture of more than I_QALL lines takes a frame for its edges, then is drawn in parts, I_QPRT lines a frame: the frame's work must end within the frame
I_QC    equ   0x9580              ; the corners: x low, high, y; the first one again behind the last
I_QALL  equ   62
I_QPRT  equ   36
        assert (I_OUTL & 0x7FF) = 0 ; two sets of 4 pages: left column, its pixel (bits 7, 6), right column, pixel
i_plane:
        ld    a,(I_QE)            ; the last one's other part?
        or    a
        jp    nz,i_qprt
        ld    hl,(G_T)            ; its data: past the frames that are over
        ld    de,-ICE_TF - 1
        add   hl,de
        jr    nc,iq_0
        ld    hl,-1
iq_0:   ld    de,ICE_TF + 1       ; (the field is full: no more data)
        add   hl,de
        ld    de,(I_QT)
        or    a
        sbc   hl,de
        ret   c
        ld    b,l                 ; (not negative, small)
        inc   de
        add   hl,de
        ld    (I_QT),hl
        ld    hl,(I_QP)
        inc   b
        jr    iq_2
iq_1:   ld    a,(hl)
        and   7
        add   a,a
        inc   a
        ld    e,a
        ld    d,0
        add   hl,de
iq_2:   djnz  iq_1
        ld    a,(hl)
        inc   hl
        ld    c,a
        and   7
        ld    b,a
        srl   c
        srl   c
        srl   c
        ld    de,I_QC
        push  bc
        inc   b
        jr    iq_4
iq_3:   ld    a,(hl)
        ld    (de),a
        inc   hl
        inc   de
        xor   a
        rr    c
        adc   a,a
        ld    (de),a
        inc   de
        ld    a,(hl)
        ld    (de),a
        inc   hl
        inc   de
iq_4:   djnz  iq_3
        ld    (I_QP),hl
        ld    hl,I_QC
        ldi
        ldi
        ldi
        ld    a,(I_QN)            ; the other set of lines; the last picture's range goes behind
        xor   4
        ld    (I_QN),a
        ld    hl,(I_QY)
        ld    (I_QY + 2),hl
        ld    hl,255
        ld    (I_QY),hl
        pop   bc
        ld    a,b
        or    a
        jr    z,iq_5
        ld    ix,I_QC
iq_e:   push  bc
        call  i_qedg
        pop   bc
        ld    de,3
        add   ix,de
        djnz  iq_e
iq_5:   jp    i_qdrw

; the edge from (IX) to the next corner -> its lines
i_qedg: ld    l,(ix+0)
        ld    h,(ix+1)
        ld    c,(ix+2)
        ld    e,(ix+3)
        ld    d,(ix+4)
        ld    b,(ix+5)
        ld    a,b
        sub   c
        ret   z
        ld    a,I_OUTL + ICE_QUP * 0x200 >> 8
        jr    c,iq_6
        ld    a,I_OUTL + ICE_QDN * 0x200 >> 8
        jr    iq_7
iq_6:   ex    de,hl               ; from the upper end down
        ld    a,b
        ld    b,c
        ld    c,a
        ld    a,I_OUTL + ICE_QUP * 0x200 >> 8
iq_7:   push  af
        ld    a,(I_QY)            ; the picture's lines
        cp    c
        jr    c,$ + 6
        ld    a,c
        ld    (I_QY),a
        ld    a,(I_QY + 1)
        cp    b
        jr    nc,$ + 6
        ld    a,b
        ld    (I_QY + 1),a
        ld    a,b
        sub   c
        ld    b,a                 ; B: lines - 1, C: the first
        push  hl
        ex    de,hl
        or    a
        sbc   hl,de               ; |x1 - x0| x 64 / lines
        push  af
        jr    nc,iq_8
        xor   a
        sub   l
        ld    l,a
        sbc   a,a
        sub   h
        ld    h,a
iq_8:   ld    a,l                 ; x 64 (< 320 x 64)
        srl   h
        rra
        ld    h,a
        ld    a,0
        rra
        srl   h
        rra
        ld    l,a
        xor   a
        DUP   16
        add   hl,hl
        rla
        jr    c,$ + 5
        cp    b
        jr    c,$ + 4
        sub   b
        inc   l
        EDUP
        pop   af
        jr    nc,iq_9
        xor   a
        sub   l
        ld    l,a
        sbc   a,a
        sub   h
        ld    h,a
iq_9:   ex    de,hl               ; DE: the step
        pop   hl
        ld    a,l                 ; HL: x x 64 + 32: the column, the pixel in bits 7, 6
        srl   h
        rra
        ld    h,a
        ld    a,0
        rra
        srl   h
        rra
        or    32
        ld    l,a
        pop   af
        push  bc
        ld    b,a
        ld    a,(I_QN)
        add   a,b
        ld    b,a
        ex    (sp),hl             ; (H: lines - 1)
        ld    a,h
        pop   hl
        inc   a
        ld    ixh,a
        ld    a,ixl
        ld    (I_QIX),a
iq_a:   ld    a,h
        ld    (bc),a
        inc   b
        ld    a,l
        ld    (bc),a
        dec   b
        inc   c
        add   hl,de
        dec   ixh
        jp    nz,iq_a
        ld    a,(I_QIX)
        ld    ixl,a
        ld    ixh,I_QC >> 8
        ret

; ---- the lines of both pictures: what changes
i_qdrw: ld    hl,(I_QY)           ; L: from, H: to
        ld    de,(I_QY + 2)
        ld    a,l
        cp    e
        jr    c,$ + 3
        ld    l,e
        ld    a,h
        cp    d
        jr    nc,$ + 3
        ld    h,d
        ld    a,h
        cp    l
        ret   c
        inc   h
        ld    b,h                 ; B: behind the last, C: the first
        ld    c,l
        ld    (I_QL),bc
        ld    a,(I_QN)            ; the new set where only the old one has lines, the other way round: 80, 79 = none
        add   a,I_OUTL >> 8
        ld    h,a
        ld    de,(I_QY)
        call  i_qsen
        ld    a,h
        xor   4
        ld    h,a
        ld    de,(I_QY + 2)
        call  i_qsen
        ld    bc,(I_QL)           ; a big one: its lines from the next frame on
        ld    a,b
        sub   c
        cp    I_QALL + 1
        ret   nc
        ld    a,I_QALL + 1
        jr    iq_u
i_qprt: ld    a,I_QPRT + 1
iq_u:   ld    e,a                 ; E: so many lines at once + 1
        ld    bc,(I_QL)           ; C: from, B: the end
        ld    a,b
        sub   c
        cp    e
        ld    a,b
        jr    c,iq_t
        ld    a,c
        add   a,I_QPRT
iq_t:   ld    ixl,a               ; IXL: this part's end
        ld    l,c
        ld    c,a
        sub   b
        jr    nz,$ + 3
        ld    b,a                 ; (all done)
        ld    (I_QL),bc
        ld    a,l                 ; DE': the line's address: 848 + 80 x the char row, in the 2 KB
        exx
        ld    c,a
        and   0xF8
        ld    l,a
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,hl
        ld    de,848
        add   hl,de
        ld    a,h
        and   7
        ld    h,a
        ld    a,c
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,I_BASE >> 8
        or    h
        ld    d,a
        ld    e,l
        exx
        ld    a,(I_QN)
        add   a,I_OUTL >> 8
        ld    h,a
iq_l:   ld    d,(hl)              ; the new one's ends: D, E, the masks: B', C'
        inc   h
        ld    a,(hl)
        inc   h
        exx
        ld    h,i_qml >> 8
        ld    l,a
        ld    b,(hl)
        inc   h
        exx
        ld    e,(hl)
        inc   h
        ld    a,(hl)
        exx
        ld    l,a
        ld    c,(hl)
        exx
        ld    a,h
        xor   7
        ld    h,a
        ld    b,(hl)              ; the old one's: B, C
        inc   h
        inc   h
        ld    c,(hl)
        ld    a,d                 ; two bytes at least, and they overlap?
        cp    e
        jp    nc,iq_gen
        ld    a,c
        cp    d
        jp    c,iq_gen
        ld    a,e
        sub   b
        jp    c,iq_gen
        ld    a,b                 ; the left end
        sub   d
        jr    z,iq_ls
        jr    c,iq_lr
        ld    b,a                 ; further left: the mask, B bytes full
        ld    a,d
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    (hl),b
        exx
        ld    a,b
        exx
        ld    b,a
        cp    8
        ld    a,0xF0
        inc   hl
        call  nc,i_qbig
iq_lf:  ld    (hl),a
        inc   hl
        djnz  iq_lf
        exx
        jp    iq_r
iq_lr:  neg                       ; further right: so many empty, the mask
        ld    ixh,a
        ld    a,b
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    a,b
        ld    b,ixh
        push  af
        ld    a,b
        cp    8
        ld    a,0
        call  nc,i_qbig
iq_lz:  ld    (hl),a
        inc   hl
        djnz  iq_lz
        pop   af
        ld    (hl),a
        exx
        jp    iq_r
iq_ls:  ld    a,d
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    (hl),b
        exx
iq_r:   ld    a,e                 ; the right end
        sub   c
        jr    z,iq_rs
        jr    c,iq_rl
        ld    b,a                 ; further right: from the old one on full, the mask
        ld    a,c
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        exx
        ld    a,b
        exx
        ld    b,a
        cp    8
        ld    a,0xF0
        call  nc,i_qbig
iq_rf:  ld    (hl),a
        inc   hl
        djnz  iq_rf
        ld    (hl),c
        jp    iq_n
iq_rl:  neg                       ; further left: the mask, so many empty
        ld    b,a
        ld    a,e
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    (hl),c
        exx
        ld    a,b
        exx
        ld    b,a
        cp    8
        ld    a,0
        inc   hl
        call  nc,i_qbig
iq_rz:  ld    (hl),a
        inc   hl
        djnz  iq_rz
        jp    iq_n
iq_rs:  ld    a,e
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    (hl),c
iq_n:   ld    a,d                 ; a line down
        add   a,8
        ld    d,a
        and   0x38
        jr    nz,iq_n2
        ld    a,e                 ; (row 15 begins at 0 of the 2 KB again)
        add   a,80
        ld    e,a
        ld    a,d
        adc   a,-0x40
        ld    d,a
        and   8
        jr    z,iq_n2
        ld    a,d
        sub   8
        ld    d,a
iq_n2:  exx
        ld    a,h                 ; (at the old set's third page)
        xor   6
        ld    h,a
        inc   l
        ld    a,l
        cp    ixl
        jp    nz,iq_l
        ret

; all the other lines: only one of the pictures has them, or they are apart, or one byte: the old bytes to 0, the new ones
iq_gen: push  hl
        push  de
        ld    a,c                 ; (the old one's: B - C, none: C < B)
        sub   b
        jr    c,iq_g1
        inc   a
        ld    c,a
        ld    a,b
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        push  hl
        exx
        pop   hl
        ld    b,c
        ld    a,b
        cp    8
        ld    a,0
        call  nc,i_qbig
iq_gz:  ld    (hl),a
        inc   hl
        djnz  iq_gz
iq_g1:  pop   de
        ld    a,d
        cp    80
        jr    nc,iq_gx            ; none
        cp    e                   ; the edges cross at a corner: one pixel
        jr    c,iq_g2
        jr    z,iq_g3
        pop   hl                  ; (the next picture must find it)
        push  hl
        ld    a,h
        xor   4
        ld    h,a                 ; the new set's third page
        ld    (hl),d
        dec   h
        ld    a,(hl)              ; its own mask on the right: the left pixel's
        exx
        ld    h,i_qmr >> 8
        ld    l,a
        ld    c,(hl)
        exx
iq_g3:  ld    a,d
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    a,b
        and   c
        ld    (hl),a
        exx
        jr    iq_gx
iq_g2:  ld    a,e                 ; the mask, E - D - 1 full, the mask
        sub   d
        ld    c,a
        ld    a,d
        exx
        add   a,e
        ld    l,a
        adc   a,d
        sub   l
        ld    h,a
        ld    (hl),b
        exx
        ld    a,c
        exx
        ld    b,a
        cp    9
        ld    a,0xF0
        jr    c,iq_g5
        inc   hl
        dec   b
        call  i_qbig
iq_g4:  ld    (hl),a
iq_g5:  inc   hl
        djnz  iq_g4
        ld    (hl),c
        exx
iq_gx:  pop   hl
        exx
        jp    iq_n

; the set at H has lines E .. D only, B, C: all the lines: none in the others
i_qsen: ld    a,e
        sub   c
        jr    z,iq_s1
        push  bc
        ld    b,a
        ld    l,c
        call  iq_s2
        pop   bc
iq_s1:  inc   d
        ld    a,b
        sub   d
        ret   z
        push  bc
        ld    b,a
        ld    l,d
        call  iq_s2
        pop   bc
        ret
iq_s2:  ld    (hl),80
        inc   h
        inc   h
        ld    (hl),79
        dec   h
        dec   h
        inc   l
        djnz  iq_s2
        ret
; ---- B (>= 8) - 1 bytes A from HL on, half as long as DJNZ's; then B = 1: the last one is the caller's
i_qbig: ex    af,af'
        ld    a,b
        add   a,a
        ld    b,a
        ld    a,iq_be + 2 & 255
        sub   b
        push  bc
        ld    c,a
        ld    b,iq_be >> 8
        push  bc
        ex    af,af'
        ret
        align 256
        DUP   80
        ld    (hl),a
        inc   hl
        EDUP
iq_be:  pop   bc
        ld    b,1
        ret
        align 256
i_qml:  DUP   64
        defb  0xF0
        EDUP
        DUP   64
        defb  0x70
        EDUP
        DUP   64
        defb  0x30
        EDUP
        DUP   64
        defb  0x10
        EDUP
i_qmr:  DUP   64
        defb  0x80
        EDUP
        DUP   64
        defb  0xC0
        EDUP
        DUP   64
        defb  0xE0
        EDUP
        DUP   64
        defb  0xF0
        EDUP
