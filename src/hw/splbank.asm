; splbank.asm - the B-splines' line drawing, in RAM bank 0xC6 at 0x4000 (tools/
; hwspline.py: the unrolled cells, their tables).  Screen: mode 1, 200 lines at
; 0xC000 or 0x0000, read and written: both ROMs are out while this runs.
;
; A line is drawn cell by cell, a cell for every (x & 3, line & 7): SET n,(HL),
; the step down known in advance, A + E carries = a step across (A + C then).
; B counts the 8-line rows (steep) or the bytes (flat); in the last one the last
; pixel's cell has a JP (IX) put in after its SET.  What was drawn is noted with
; PUSH HL: an address a row or byte (steep: 8 lines get cleared), a byte (flat).
        include "splc_n.inc"
        include "spl_v.inc"
        org   0x4000
        incbin "splc.bin"
        assert $ == SC_END

; ---- a picture: S_REC -> the screen A (0 or 1); what that showed goes first
s_pic:  ld    (sp_sp + 1),sp
        ld    hl,S_ENDS           ; where its two notes end
        or    a
        ld    a,0xC0
        ld    de,TR_S0
        ld    bc,TR_F0
        jr    z,sp_1
        ld    hl,S_ENDS + 4
        xor   a
        ld    de,TR_S1
        ld    bc,TR_F1
sp_1:   ld    (sl_scr + 1),a
        ld    (sp_e + 1),hl
        ld    (S_TS),de
        ld    (S_TF),bc
        ld    (sp_c0 + 1),de
        ld    (sp_c1 + 1),bc
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    a,(hl)
        inc   hl
        ld    h,(hl)
        ld    l,a
        ex    de,hl               ; HL = the steep ones' end, DE = the flat ones'
        ld    (sp_f + 1),de
        ld    sp,hl
        ex    de,hl
sp_c0:  ld    hl,0                ; entries / 4
        or    a
        sbc   hl,de
        srl   h                   ; (bytes / 8)
        rr    l
        srl   l
        srl   l
        ld    a,l
        or    a
        jr    z,sp_f
        ld    b,a
        xor   a
sp_2:
        rept  4
        pop   hl
        res   3,h
        res   4,h
        res   5,h
        ld    (hl),a
        set   3,h
        ld    (hl),a
        set   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
        set   5,h
        ld    (hl),a
        set   3,h
        ld    (hl),a
        res   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
        endr
        djnz  sp_2
sp_f:   ld    sp,0
        ld    de,(sp_f + 1)
sp_c1:  ld    hl,0                ; entries / 16
        or    a
        sbc   hl,de
        ld    a,l
        rept  5
        srl   h
        rra
        endr
        or    a
        jr    z,sp_4
        ld    b,a
        xor   a
sp_3:
        rept  16
        pop   hl
        ld    (hl),a
        endr
        djnz  sp_3
sp_4:   ld    sp,(sp_sp + 1)

        ld    a,(S_REC)
        ld    (sl_xo + 1),a
        ld    hl,(S_REC + 1)      ; the edges: 12 bits, 1 = from the front; bit 15: none
        bit   7,h
        jr    nz,sp_end
        ld    ix,s_edge
        ld    b,12
sp_5:   push  bc
        srl   h
        rr    l
        push  hl
        ld    a,SC_T >> 8         ; pen 1
        jr    c,sp_6
        inc   a                   ; pen 2
sp_6:   ld    (sl_t0 + 3),a
        ld    (sl_t1 + 2),a
        ld    h,S_REC >> 8
        ld    l,(ix + 0)
        ld    d,(hl)
        inc   l
        ld    e,(hl)
        ld    l,(ix + 1)
        ld    a,(hl)
        inc   l
        ld    l,(hl)
        ld    h,a
        push  ix
        call  s_line
        pop   ix
        inc   ix
        inc   ix
        pop   hl
        pop   bc
        djnz  sp_5
        ld    a,(S_REC + 3)       ; the curve: so many points
        or    a
        jr    z,sp_end
        ld    b,a
        ld    a,(SC_T >> 8) + 2   ; pen 3: two SETs
        ld    (sl_t0 + 3),a
        ld    (sl_t1 + 2),a
        ld    a,4
        ld    (sl_po + 1),a
        ld    hl,S_REC + 20
        ld    de,0                ; line 0: no point before this one
sp_7:   push  bc
        ld    a,(hl)
        inc   l
        ld    c,(hl)
        inc   l
        push  hl
        ld    h,a
        ld    l,c                 ; HL = this point, DE = the last
        push  hl
        ld    a,e
        or    a
        jr    z,sp_8
        ld    a,l
        or    a
        call  nz,s_line
sp_8:   pop   de
        pop   hl
        pop   bc
        djnz  sp_7
        ld    a,2
        ld    (sl_po + 1),a
sp_end: ld    hl,(S_TS)           ; the notes: filled up to 4s and 16s
        ld    de,(sp_c0 + 1)
        ld    b,3 * 2
        call  sp_pad
        ld    (S_TS),de
        ld    hl,(S_TF)
        ld    de,(sp_c1 + 1)
        ld    b,15 * 2
        call  sp_pad
sp_e:   ld    hl,0
        ld    bc,(S_TS)
        ld    (hl),c
        inc   hl
        ld    (hl),b
        inc   hl
        ld    (hl),e
        inc   hl
        ld    (hl),d
sp_sp:  ld    sp,0
        ret
sp_pad: ld    a,e                 ; HL = the end, DE = the start -> DE = the new end
        sub   l
        and   b
        jr    z,sp_9
        push  bc                  ; the last one again
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        dec   hl
        dec   hl
        ld    (hl),b
        dec   hl
        ld    (hl),c
        pop   bc
        jr    sp_pad
sp_9:   ex    de,hl
        ret

; ---- a line, D, E - H, L (x, line; x from the picture's first byte on)
s_line: ld    a,e                 ; downwards, or to the right
        sub   l
        jr    c,sl_x
        jr    nz,sl_1
        ld    a,d
        cp    h
        ret   z
        jr    nc,sl_0
sl_x:   ex    de,hl
sl_0:   ld    a,e
        sub   l
sl_1:   ld    c,a                 ; the lines
        ld    b,0
        ld    a,d
        sub   h
        jr    nc,sl_2
        neg
        ld    b,0x40              ; to the left
sl_2:   cp    c
        jr    nc,sl_3
        set   7,b                 ; steep
        ld    ixh,c               ; IXH = the long side, IXL = the short one
        ld    ixl,a
        jp    sl_4
sl_3:   ld    ixh,a
        ld    ixl,c
sl_4:   ld    a,ixh               ; the error: (short - (long + 1) / 2) / 2 - short
        inc   a
        srl   a
        neg
        add   a,ixl
        sra   a
        sub   ixl
        ld    (sl_a + 1),a
        xor   a
        sub   ixh
        ld    (sl_bc + 1),a
        ld    a,ixl
        ld    (sl_e + 1),a
        ld    a,l                 ; the first cell
        and   7
        add   a,a
        add   a,a
        add   a,a
        ld    c,a
        ld    a,h
        and   3
        add   a,a
        or    c
        or    b
        ld    (sl_t0 + 2),a
        ld    a,e                 ; the last one
        and   7
        add   a,a
        add   a,a
        add   a,a
        ld    c,a
        ld    a,d
        and   3
        add   a,a
        or    c
        or    b
        ld    (sl_t1 + 1),a
        bit   7,b
        jr    z,sl_5
        ld    a,l                 ; steep: the rows between
        and   0xF8
        ld    c,a
        ld    a,e
        and   0xF8
        sub   c
        rrca
        rrca
        rrca
        ld    ixl,1
        jr    sl_6
sl_5:   ld    a,h                 ; flat: the bytes between
        and   0xFC
        ld    c,a
        ld    a,d
        and   0xFC
        sub   c
        jr    nc,sl_7
        neg
sl_7:   rrca
        rrca
        ld    ixl,0
sl_6:   ld    (sl_bc + 2),a
        ld    a,h                 ; the address
        rrca
        rrca
        and   0x3F
sl_xo:  add   a,0
        ld    c,a
        ld    h,SC_YLO >> 8
        ld    a,(hl)
        add   a,c
        ld    c,a
        inc   h
        ld    a,(hl)
        adc   a,0
sl_scr: or    0
        ld    b,a
        ld    (sl_h + 1),bc
sl_t1:  ld    hl,(SC_T)           ; behind the last pixel's SET: what is there now
sl_po:  ld    bc,2
        add   hl,bc
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        dec   hl
        exx
        ld    (sl_sp + 1),sp
sl_h:   ld    hl,0
sl_e:   ld    e,0
sl_bc:  ld    bc,0
        ld    a,b
        or    a
        jr    nz,sl_8
        exx
        ld    (hl),0xDD           ; the last row or byte already
        inc   hl
        ld    (hl),0xE9
        exx
sl_8:
sl_t0:  ld    iy,(SC_T)
        ld    a,ixl
        rrca
        jr    c,sl_st
        ld    sp,(S_TF)
        ld    ix,sl_ef
sl_a:   ld    a,0
        push  hl
        jp    (iy)
sl_st:  ld    a,(sl_a + 1)
        ld    sp,(S_TS)
        ld    ix,sl_es
        push  hl
        jp    (iy)
sl_ef:  ld    (S_TF),sp
        jr    sl_9
sl_es:  ld    (S_TS),sp
sl_9:
sl_sp:  ld    sp,0
        exx
        ld    (hl),b
        dec   hl
        ld    (hl),c
        exx
        ret

        macro EDGE a, b
        defb  (S_REC & 255) + 4 + 2 * a, (S_REC & 255) + 4 + 2 * b
        endm
s_edge: EDGE 0,1
        EDGE 1,2
        EDGE 2,3
        EDGE 0,3
        EDGE 4,7
        EDGE 6,7
        EDGE 5,6
        EDGE 4,5
        EDGE 0,4
        EDGE 1,5
        EDGE 2,6
        EDGE 3,7
        display "splbank.asm: ",/D,$ - 0x4000," bytes, the cells ",/D,SC_END - 0x4000
