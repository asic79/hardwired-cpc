; logofill.inc - for logo.asm: the end of cubedraw.inc's drawing (from ci_0 on) once more, for mode 1: a pixel of a shape is two of the screen's, a byte
; still has two; the colours between the inks are two inks in turn, the other way round in the second line of a pair.  In: D the first line's byte
sf_:    disp  ci_0
        ld    a,d
        or    a
        jp    z,lc_0
        ld    a,e                 ; (the pair)
        ld    (lf_e + 1),a
        ld    a,d                 ; every pixel changes place with its neighbour
        rrca
        xor   d
        and   0x55
        ld    e,a
        add   a,a
        or    e
        xor   d
        ld    e,a
        srl   b
        jr    c,lf_odd
        ld    a,l
        add   a,b
        ld    l,a
        adc   a,h
        sub   l
        ld    h,a
        srl   c
        ld    a,c
        jr    c,lf_p
        sub   b                   ; whole bytes only: one at least
lf_w:   call  lf_m
lf_e:   ld    e,0
        jp    cu_4s
lf_odd: ld    a,l                 ; the right pixel of the first byte
        add   a,b
        ld    l,a
        adc   a,h
        sub   l
        ld    h,a
        ld    a,(hl)
        xor   d
        and   0xCC
        xor   d
        ld    (hl),a
        set   3,h
        ld    a,(hl)
        xor   e
        and   0xCC
        xor   e
        ld    (hl),a
        res   3,h
        inc   hl
        inc   b
        srl   c
        ld    a,c
        jr    c,lf_p
        sub   b
        jr    nz,lf_w
        jr    lf_e
lf_p:   sub   b                   ; whole bytes, none perhaps, and the left pixel of one more
        call  nz,lf_m
        ld    a,(hl)
        xor   d
        and   0x33
        xor   d
        ld    (hl),a
        set   3,h
        ld    a,(hl)
        xor   e
        and   0x33
        xor   e
        ld    (hl),a
        jr    lf_e
lf_m:   srl   a                   ; A bytes, one at least: down one line, up the other
        jr    nc,lf_1
        ld    (hl),d
        set   3,h
        ld    (hl),e
        res   3,h
        inc   hl
        ret   z
lf_1:   srl   a
        jr    nc,lf_2
        ld    (hl),d
        set   3,h
        ld    (hl),e
        inc   hl
        ld    (hl),e
        res   3,h
        ld    (hl),d
        inc   hl
        ret   z
lf_2:   ld    b,a
lf_3:   DUP   2
        ld    (hl),d
        set   3,h
        ld    (hl),e
        inc   hl
        ld    (hl),e
        res   3,h
        ld    (hl),d
        inc   hl
        EDUP
        djnz  lf_3
        ret
        macro LCLEAN KEEP         ; one pixel of the clean byte, both lines
        set   7,h
        ld    a,(hl)
        res   7,h
        xor   (hl)
        and   255 - KEEP
        xor   (hl)
        ld    (hl),a
        set   7,h
        set   3,h
        ld    a,(hl)
        res   7,h
        xor   (hl)
        and   255 - KEEP
        xor   (hl)
        ld    (hl),a
        res   3,h
        endm
lc_0:   push  de                  ; pixels B .. C - 1 as the clean picture has them
        ld    d,b
        srl   b
        ld    a,l
        add   a,b
        ld    l,a
        adc   a,h
        sub   l
        ld    h,a
        bit   0,d
        jr    z,lc_1
        LCLEAN 0xCC
        inc   hl
        inc   b
lc_1:   ld    a,c
        rrca
        push  af
        and   0x7F
        sub   b
        jr    z,lc_2
        ld    c,a                 ; whole bytes: forth in one line, back in the other
        ld    b,0
        ld    d,h
        ld    e,l
        set   7,h
        ldir
        push  de
        dec   de
        dec   hl
        set   3,d
        set   3,h
        ld    c,a
        lddr
        pop   hl
lc_2:   pop   af
        jr    nc,lc_3
        LCLEAN 0x33
lc_3:   pop   de
        jp    cu_4s
        assert $ <= SH_C2 / 0x800 * 0x800 + 0x800
        ent
sf_e:
