; icecalc.inc - one picture of the vector ice, reckoned live (tools/hwice.py is its exact model).
; I_COL: the standard RAM at 0x4000: 52 columns of 128 bytes, all 0 before and after.  I_PIC: the picture's bytes, 112 lines of 52;
; I_CHG: a bit for each byte that is new.  I_SQ: squares / 4 of 0-511 (low bytes, high bytes); I_XY: the points
I_COL   equ   0x4000              ; (a column's bytes 112-125: were its rows, by eights, empty in the last picture?)
I_PIC   equ   0x9FD0              ; - 0xB68F (52 bytes a line): bobs.asm's interrupt begins there, the frame's stack ends at 0x9F80
        assert I_PIC + ICE_COLS * ICE_ROWS <= 0xB690
I_SQ    equ   0x5C00              ; - 0x5FFF
I_CHG   equ   0xBC00              ; line + 128 x (byte / 8): bit byte & 7 (- 0xBF6F)
I_XY    equ   0x9500              ; 46 x, 46 y (-0x955B)
I_V     equ   0x9560
I_PS    equ   0x8C00              ; the turn's products: cos low, high, sin low, high
i_s     equ   I_V                 ; the turn's sine, cosine
i_c     equ   I_V + 1
i_n     equ   I_V + 2
i_r0    equ   I_V + 3             ; the sums' box: first row, rows / 8, behind the last column
i_r8    equ   I_V + 4
i_last  equ   I_V + 5
i_high  equ   I_V + 21
i_box   equ   I_V + 6             ; the last picture's box: columns, rows (at first: 0xFF00, twice)

; ---- the tables, once
i_tabs: ld    hl,0xFF00           ; (no picture yet)
        ld    (i_box),hl
        ld    (i_box + 2),hl
        ld    hl,I_SQ             ; n * n / 4 = the last + n / 2
        ld    de,0
        ld    bc,0
it_1:   ld    (hl),e
        inc   h
        inc   h
        ld    (hl),d
        dec   h
        dec   h
        push  hl
        ld    h,b                 ; + (n + 1) / 2 rounded down
        ld    l,c
        inc   hl
        srl   h
        rr    l
        add   hl,de
        ex    de,hl
        pop   hl
        inc   hl
        inc   bc
        bit   1,b
        jr    z,it_1
        ret

; ---- the products of -72 - 72 with E (signed), by adding: low bytes at H's page, high bytes in the next one
i_prod: ld    a,e
        rla
        sbc   a,a
        ld    d,a                 ; DE: the step
        exx
        ld    hl,0                ; HL': up, DE': the other way
        ld    d,h
        ld    e,l
        exx
        ld    l,0
        ld    c,l                 ; L: up, C: down
        ld    b,73
        push  de
        exx
        pop   bc
        exx
ip_1:   exx
        ld    a,l
        exx
        ld    (hl),a
        inc   h
        exx
        ld    a,h
        add   hl,bc
        ex    de,hl
        exx
        ld    (hl),a
        dec   h
        ld    e,l                 ; the same place below 0
        ld    l,c
        exx
        ld    a,l
        exx
        ld    (hl),a
        inc   h
        exx
        ld    a,h
        or    a
        sbc   hl,bc
        ex    de,hl
        exx
        ld    (hl),a
        dec   h
        dec   c
        ld    l,e
        inc   l
        djnz  ip_1
        ret

; ---- HL = D * E, unsigned
i_mulu: ld    a,d
        sub   e
        jr    nc,iu_1
        neg
iu_1:   ld    c,a
        ld    b,I_SQ >> 8
        ld    a,d
        add   a,e
        ld    l,a
        ld    h,b
        jr    nc,iu_2
        inc   h
iu_2:   ld    a,(bc)
        ld    e,a
        ld    a,(hl)
        sub   e
        ld    e,a
        inc   h
        inc   h
        inc   b
        inc   b
        ld    a,(bc)
        ld    d,a
        ld    a,(hl)
        sbc   a,d
        ld    h,a
        ld    l,e
        ret

; ---- HL / 64, signed
i_64:   ld    a,h
        rla
        sbc   a,a
        add   hl,hl
        adc   a,a
        add   hl,hl
        adc   a,a
        ld    l,h
        ld    h,a
        ret

; ---- the points in the turn's step A
i_turn: ld    e,a
        ld    d,0
        ld    hl,i_sin
        add   hl,de
        ld    a,(hl)
        ld    (i_s),a
        ld    e,15
        add   hl,de
        ld    a,(hl)
        ld    (i_c),a
        ld    e,a
        ld    h,I_PS >> 8         ; cos, then sin
        call  i_prod
        ld    a,(i_s)
        ld    e,a
        ld    h,(I_PS + 0x200) >> 8
        call  i_prod
        ld    ix,i_pts
        ld    iy,I_XY
        ld    a,46
ir_1:   ld    (i_n),a
        ld    h,(I_PS + 0x200) >> 8 ; the depth: y sin + x cos
        ld    l,(ix+1)
        ld    e,(hl)
        inc   h
        ld    d,(hl)
        ld    h,I_PS >> 8
        ld    l,(ix+0)
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        add   hl,de
        ld    de,32
        add   hl,de
        call  i_64
        ld    de,410 - ICE_Z0
        add   hl,de
        push  hl
        ld    de,i_row
        add   hl,de
        ld    a,(hl)
        ld    (iy+46),a
        ld    h,I_PS >> 8         ; x sin - y cos
        ld    l,(ix+1)
        ld    e,(hl)
        inc   h
        ld    d,(hl)
        inc   h
        ld    l,(ix+0)
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        or    a
        sbc   hl,de
        ld    de,32
        add   hl,de
        call  i_64
        ld    a,l
        rl    h                   ; carry: < 0
        pop   hl                  ; (the depth)
        push  af
        jr    nc,ir_2
        neg
ir_2:   ld    de,i_rcp
        add   hl,de
        ld    e,(hl)
        ld    d,a
        call  i_mulu
        inc   h                   ; + 256, / 512
        srl   h
        ld    c,h
        pop   af
        ld    a,ICE_X
        jr    c,ir_3
        sub   c
        jr    ir_4
ir_3:   add   a,c
ir_4:   ld    (iy+0),a
        inc   iy
        inc   ix
        inc   ix
        ld    a,(i_n)
        dec   a
        jp    nz,ir_1
        ret

; ---- the marks of all edges, the walls A high (0: nothing; the letters come out of the ground: their top is 11 - A lines lower)
i_mark: ld    (i_high),a
        or    a
        ret   z
        ld    c,a
        ld    a,11
        sub   c
        jr    z,ik_2
        ld    c,a
        ld    hl,I_XY + 46
        ld    b,46
ik_3:   ld    a,(hl)
        add   a,c
        ld    (hl),a
        inc   l
        djnz  ik_3
ik_2:   ld    hl,I_XY
        ld    a,10
        call  ik_sh
        ld    a,26
        call  ik_sh
        ld    a,10
ik_sh:  push  hl                  ; A points from HL on, closed
        dec   a
ik_1:   push  af
        push  hl
        ld    e,l
        ld    d,h
        inc   e
        call  i_edge
        pop   hl
        inc   l
        pop   af
        dec   a
        jr    nz,ik_1
        pop   de                  ; the last one to the first
        push  hl
        call  i_edge
        pop   hl
        inc   l
        ret

; an edge from point HL to point DE
i_edge: ld    b,(hl)              ; B: x0
        ld    a,l
        add   a,46
        ld    l,a
        ld    c,(hl)              ; C: y0
        ex    de,hl
        ld    d,(hl)              ; D: x1
        ld    a,l
        add   a,46
        ld    l,a
        ld    e,(hl)              ; E: y1
        ld    l,0                 ; L: the fill starts here (0) or ends (not 0)
        ld    a,d
        sub   b
        jp    z,ie_up
        jr    nc,ie_1
        neg
        push  bc
        ld    b,d
        ld    c,e
        pop   de
        inc   l
ie_1:   ld    h,a                 ; H: columns
        ld    a,e
        sub   c
        ld    d,1                 ; D: down or up
        jr    nc,ie_2
        neg
        ld    d,255
ie_2:   ld    e,0                 ; E = rows / columns, A: the rest
ie_3:   cp    h
        jr    c,ie_4
        sub   h
        inc   e
        jr    ie_3
ie_4:   ld    iyl,a               ; IYH, IYL: those;  IXH: columns left, IXL: the running rest, B': columns
        ld    a,e
        ld    iyh,a
        ld    a,h
        ld    ixh,a
        srl   a
        ld    ixl,a
        ld    a,l
        or    a
        ld    a,h
        ld    e,b                 ; (bit 0: which pixel first)
        exx
        ld    b,a
        ld    hl,i_right          ; HL': the program for the last pixel, DE': for the next
        ld    de,i_left
        jr    z,ie_5
        ld    hl,i_righte
        ld    de,i_lefte
ie_5:   exx
        bit   0,e
        jr    z,ie_6
        exx
        ex    de,hl
        exx
ie_6:   ld    a,b                 ; H: the column of bytes' page, B: its half
        srl   a
        srl   a
        add   a,I_COL >> 8
        ld    h,a
        ld    a,b
        rrca
        rrca
        and   128
        ld    b,a
ic_go:  ld    e,iyh               ; E: this column's rows
        ld    a,ixl
        sub   iyl
        jr    nc,ic_1
        inc   e
        exx
        add   a,b
        exx
ic_1:   ld    ixl,a
        exx
        ex    de,hl
        jp    (hl)

        MACRO I_ADD v             ; (HL) += v
        IF v = 1
        inc   (hl)
        ELSE
        IF v = 255
        dec   (hl)
        ELSE
        ld    a,(hl)
        add   a,v
        ld    (hl),a
        ENDIF
        ENDIF
        ENDM
        MACRO I_PART fill,plus,minus,right
        exx
        ld    a,c                 ; the fill 1-3 rows below, the outline's first pixel with the third
        or    b
        ld    l,a
        inc   l
        I_ADD fill
        inc   l
        I_ADD fill
        inc   l
        IF ((fill + plus) & 255) != 0
        I_ADD ((fill + plus) & 255)
        ENDIF
        ld    a,(i_high)
        add   a,l
        ld    l,a
        I_ADD minus
        ld    a,e
        or    a
        jr    z,.on               ; the same row goes on
.more:  ld    a,c
        add   a,d
        ld    c,a
        dec   e
        jr    z,.on
        or    b
        add   a,3
        ld    l,a
        I_ADD plus
        ld    a,(i_high)
        add   a,l
        ld    l,a
        I_ADD minus
        jp    .more
.on:    dec   ixh
        ret   z
        IF right
        ld    a,b                 ; the next column of bytes
        xor   128
        ld    b,a
        jp    nz,ic_go
        inc   h
        ENDIF
        jp    ic_go
        ENDM
i_left:   I_PART 16,16,240,0
i_right:  I_PART 1,1,255,1
i_lefte:  I_PART 240,16,240,0
i_righte: I_PART 255,1,255,1

; upright: only the outline
ie_up:  ld    a,e
        sub   c
        ret   z
        jr    nc,iv_1
        neg
        ld    c,e
iv_1:   ld    e,a                 ; E: rows, from C on
        ld    a,b
        srl   a
        srl   a
        add   a,I_COL >> 8
        ld    h,a
        ld    a,b
        rrca
        rrca
        and   128
        or    c
        add   a,3
        ld    l,a
        bit   0,b
        ld    bc,0xF010           ; +16, -16
        jr    z,iv_2
        ld    bc,0xFF01
iv_2:   ld    a,(hl)
        add   a,c
        ld    (hl),a
        ld    d,l
        ld    a,(i_high)
        add   a,l
        ld    l,a
        ld    a,(hl)
        add   a,b
        ld    (hl),a
        ld    l,d
        inc   l
        dec   e
        jr    nz,iv_2
        ret

; ---- down each column: add, the byte, is it new?  Clears the marks
i_sum:  ld    hl,I_XY             ; the points' box: B, C: least and most x
        call  i_mima
        ld    a,b
        srl   a
        ld    d,a
        ld    a,c
        srl   a
        cp    ICE_COLS
        jr    c,$ + 4
        ld    a,ICE_COLS - 1
        inc   a
        ld    e,a                 ; D: the first column of bytes, E: behind the last
        push  de
        call  i_mima              ; the rows, by eights
        ld    a,b
        and   0xF8
        ld    d,a
        ld    a,c
        add   a,14 + 8
        and   0xF8
        cp    ICE_ROWS + 1
        jr    c,$ + 4
        ld    a,ICE_ROWS
        ld    e,a
        pop   bc                  ; with the picture's before, which is still there
        ld    hl,(i_box)
        ld    (i_box),bc
        call  i_uni
        ld    a,c
        ld    (i_last),a
        ld    a,b
        ld    ixl,a
        ld    b,d
        ld    c,e
        ld    hl,(i_box + 2)
        ld    (i_box + 2),bc
        call  i_uni
        ld    a,b
        ld    (i_r0),a
        ld    a,c
        sub   b
        rrca
        rrca
        rrca
        ld    (i_r8),a
        ld    a,ixl               ; the first column's bit
        and   7
        ld    b,a
        ld    a,1
        jr    z,is_b2
is_b1:  rlca
        djnz  is_b1
is_b2:  ld    ixh,a
is_1:   ld    a,ixl
        exx
        ld    c,a
        ld    a,(i_r0)            ; HL': the picture's byte, DE': a line further, BC': its byte of bits
        ld    l,a                 ; x 52 + the column
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,hl
        add   hl,hl
        ld    b,0
        add   hl,bc
        ld    de,I_PIC
        add   hl,de
        ld    de,ICE_COLS
        ld    a,c
        ld    a,c
        rrca                      ; its byte / 8: page, half page
        rrca
        rrca
        and   7
        ld    c,0
        srl   a
        rr    c
        add   a,I_CHG >> 8
        ld    b,a
        ld    a,(i_r0)
        or    c
        ld    c,a
        exx
        ld    a,ixl               ; HL: its marks
        srl   a
        ld    h,a
        ld    a,0
        rra
        ld    l,a
        ld    a,h
        add   a,I_COL >> 8
        ld    h,a
        ld    a,(i_r0)
        ld    c,a
        rrca
        rrca
        rrca
        or    l
        or    112
        ld    iyl,a
        ld    a,c
        or    l
        ld    l,a
        ld    d,I_M0 >> 8
        ld    a,(i_r8)
        ld    b,a
        xor   a
is_2:   or    a
        jp    nz,is_4
        DUP   8                   ; nothing over these rows: any marks?
        or    (hl)
        inc   l
        EDUP
        ld    e,a
        ld    c,l
        ld    a,iyl               ; was anything there in the last picture?
        ld    l,a
        ld    a,(hl)
        ld    (hl),0
        ld    l,c
        inc   e
        dec   e
        jr    nz,is_6
        or    a
        jr    nz,is_7
        exx                       ; all empty: past them
        ld    de,8 * ICE_COLS
        add   hl,de
        ld    de,ICE_COLS
        ld    a,c
        add   a,8
        ld    c,a
        exx
        inc   iyl
        xor   a
        dec   b
        jp    nz,is_2
        jp    is_3
is_6:   ld    a,l
        sub   8
        ld    l,a
        xor   a
is_4:   ld    e,a                 ; (its sum) not empty: remember
        ld    c,l
        ld    a,iyl
        ld    l,a
        ld    (hl),1
        ld    l,c
        ld    a,e
        jr    is_5
is_7:   ld    a,l
        sub   8
        ld    l,a
        xor   a
is_5:   inc   iyl
        DUP   8
        add   a,(hl)
        ld    (hl),0
        inc   l
        ld    e,a
        ld    a,(de)
        exx
        cp    (hl)
        call  nz,is_new
        add   hl,de
        inc   c
        exx
        ld    a,e
        EDUP
        dec   b
        jp    nz,is_2
is_3:   ld    a,ixh
        rlca
        ld    ixh,a
        inc   ixl
        ld    a,(i_last)
        cp    ixl
        jp    nz,is_1
        ret
; 46 bytes from HL on: B the least, C the most
i_mima: ld    b,(hl)
        ld    c,b
        ld    e,46
im_3:   ld    a,(hl)
        inc   l
        cp    b
        jr    nc,im_4
        ld    b,a
im_4:   cp    c
        jr    c,im_5
        ld    c,a
im_5:   dec   e
        jr    nz,im_3
        ret
; B-C and H-L (first, behind the last) together -> B-C
i_uni:  ld    a,h
        cp    b
        jr    nc,iu_3
        ld    b,a
iu_3:   ld    a,l
        cp    c
        ret   c
        ld    c,a
        ret
is_new: ld    (hl),a              ; a new byte: into the picture; its bit
        ld    a,(bc)
        or    ixh
        ld    (bc),a
        ret
        include "ice_t.inc"
        align 256
I_M0:   incbin "ice_m.bin"        ; two shades -> the mode 0 byte
I_RUN:  incbin "ice_r.bin"        ; a byte of the map: first bit, last bit x 16 (+ 128: gaps, look at each bit)
