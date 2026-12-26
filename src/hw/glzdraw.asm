; glzdraw.asm - the glenz vectors' picture, in RAM bank 0xC6 at 0x4000.
; Every edge is drawn once, one mark a column, into the marks' store: a page a byte
; column, L = the cell (two lines); a mark XORs what changes there.  Then every
; column is filled downwards, A ^= mark, which gives both see-through layers at
; once, straight to the screen (mode 0, a cell on two lines), and its marks go.
        include "glz_n.inc"
        include "spl_v.inc"
        include "glz_v.inc"
COLS    equ   G_COLS
G_MARK  equ   0x40                ; the store's pages: 0x40 on
        device noslot64k
; a store's page has 128 bytes for the marks; the upper halves: small tables (HL
; with bit 7 of L set), then the edges' list
S_TOP   equ   G_MARK + 1          ; the outline's chains: the code of the pixel column x at 0x81 + x
S_BOT   equ   G_MARK + 3
ELIST   equ   G_MARK + 5
S_LOG   equ   G_MARK + COLS       ; whole pages: from hwglenz.py
S_EXP   equ   S_LOG + 1           ; (falling: 4 pages on)
S_END   equ   S_EXP + 8           ; the inner chains' start for so many columns, + 0x80: up to a left pixel
S_ROW   equ   S_END + 2           ; by cells / 2: where to go in to fill; + 0x80: to clear; next page: a cell's address
        macro LOHI pg, i, v
        org   (pg) * 256 + (i)
        defb  (v) & 255
        org   (pg) * 256 + 256 + (i)
        defb  (v) >> 8
        endm
x       = 0
        rept  2 * COLS + 1
        LOHI  S_TOP, 0x81 + x, ch_top + (x >> 1) * 21 + (x & 1) * 10
        LOHI  S_BOT, 0x81 + x, ch_bot + (x >> 1) * 21 + (x & 1) * 10
        LOHI  S_END, x, ch_r_end - (x >> 1) * 13 - (x & 1) * 7
        LOHI  S_END, 0x80 + x, ch_l_end - (x >> 1) * 13 - (x & 1) * 6
x       = x + 1
        endr
x       = 0
        rept  2 * 26              ; x = pairs of cells
        org   S_ROW * 256 + 2 * x
        defw  gf_rend - 31 * (x >> 1) - 14 * (x & 1)
        org   S_ROW * 256 + 0x80 + 2 * x
        defw  gf_cend - x - 3
        if x >= 8
        org   S_ROW * 256 + 256 + 2 * x
        defw  ((x >> 1) - 3) * 80 + (x & 1) * 0x2000 + G_XB - G_MARK
        endif
x       = x + 1
        endr
        org   S_LOG * 256
        incbin "glz_dtab.bin"     ; S_LOG, S_EXP
        org   S_ROW * 256 + 512
; ---- the edges.  A chain has the code of every pixel column in turn: y += slope,
; mark.  Edges inside it use the end of one of two that end in a left or a right
; pixel; the outline's one is at its place (it notes the column's first or last
; mark), a RET put in where it ends.
        macro DOT_L
        add   hl,bc
        ld    e,h
        ld    a,(de)
        xor   ixl
        ld    (de),a
        endm
        macro DOT_R
        add   hl,bc
        ld    e,h
        ld    a,(de)
        xor   ixh
        ld    (de),a
        inc   d
        endm
ch_r:   rept  COLS                ; ends in a right pixel
        DOT_L
        DOT_R
        endr
ch_r_end:
        ret
ch_l:   rept  COLS                ; in a left one
        DOT_R
        DOT_L
        endr
ch_l_end:
        ret
x       = 0
ch_top: rept  COLS
        DOT_L
        ld    a,e
        ld    (G_TOPS + 2 * x),a
        DOT_R
        ld    a,e
        ld    (G_TOPS + 2 * x + 2),a
x       = x + 2
        endr
        add   hl,bc               ; (always a RET here when it is reached)
x       = 0
ch_bot: rept  COLS
        DOT_L
        ld    a,e
        ld    (G_TOPS + 2 * x + 1),a
        DOT_R
        ld    a,e
        ld    (G_TOPS + 2 * x + 3),a
x       = x + 2
        endr
        add   hl,bc               ; (always a RET here when it is reached)

        macro EDGE e, va, vb
        NEXTHALF
        ld    de,(G_XY + 2 * va)
        ld    hl,(G_XY + 2 * vb)
        ld    a,(G_EV + e)
        call  g_edge
        endm

g_pic:
        ld    (gp_sp + 1),sp
        jp    ELIST * 256 + 0x80

g_edge: ld    b,a                 ; B = the pen's bits, 1 = outline, 4; E, D - L, H: x + 0x81, y
        ld    a,l
        sub   e
        ret   z
        jr    nc,ge_1
        neg
        ex    de,hl
        ld    c,a
        ld    a,b
        xor   4
        ld    b,a
        ld    a,c
ge_1:   ld    c,a                 ; C columns
        ld    a,b
        rrca
        jr    c,ge_out
        ld    a,h
        sub   d
        ex    af,af'
        ld    a,l                 ; where to go in for them, by the end's side
        rrca
        and   0x80
        or    c
        ld    l,a
        ld    h,S_END
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        push  hl
        ld    a,b
        and   0xA8
        ld    ixl,a
        rrca
        ld    ixh,a
        ex    af,af'
        macro SLOPE               ; A, flags = dy, C = dx -> BC = exp (log dy - log dx)
        ld    h,S_LOG
        jr    c,.up
        jr    z,.lv
        ld    l,a
        ld    a,(hl)
        ld    l,c
        sub   (hl)
        ld    l,a
        ld    h,S_EXP + 1
        jr    nc,.in
        dec   h
        jr    .in
.up:    neg
        ld    l,a
        ld    a,(hl)
        ld    l,c
        sub   (hl)
        ld    l,a
        ld    h,S_EXP + 5
        jr    nc,.in
        dec   h
.in:    ld    c,(hl)
        inc   h
        inc   h
        ld    b,(hl)
        jr    .go
.lv:    ld    b,a
        ld    c,a
.go:
        endm
        SLOPE
        ld    h,d
        ld    l,0x80
        ld    a,e
        srl   a
        ld    d,a
        ret
ge_out: ld    a,h                 ; the outline: at its place, a RET behind it
        sub   d
        push  af
gx_sum: ld    a,0                 ; the outline's columns in all, its first and last
        add   a,c
        ld    (gx_sum + 1),a
gx_min: ld    a,255
        cp    e
        jr    c,gx_max
        ld    a,e
        ld    (gx_min + 1),a
gx_max: ld    a,0
        cp    l
        jr    nc,gx_ok
        ld    a,l
        ld    (gx_max + 1),a
gx_ok:
        ld    a,b
        and   0xA8
        ld    ixl,a
        rrca
        ld    ixh,a
        bit   2,b
        ld    a,l
        ld    h,S_TOP
        jr    z,ge_3
        ld    h,S_BOT
ge_3:   ld    l,e
        inc   l
        ld    b,h
        push  de
        ld    e,(hl)
        inc   h
        ld    d,(hl)
        ld    (ge_j + 1),de
        ld    l,a
        inc   l
        ld    d,(hl)
        dec   h
        ld    e,(hl)
        ld    a,0xC9
        ld    (de),a
        ld    (ge_4 + 1),de
        pop   de
        pop   af
        SLOPE
        ld    h,d
        ld    l,0x80
        ld    a,e
        srl   a
        ld    d,a
ge_j:   call  0
ge_4:   ld    hl,0
        ld    (hl),0x09           ; ADD HL,BC again
        ret

; ---- the columns.  A page of G_TOPS: first and last mark of a column's two pixels
; (they end up a page's four bytes); two more: what each screen has there, from, to + 1
; the outline crosses a column more than twice (the object is folded): its notes are the
; last edge's, not the farthest: every column gets the corners' first and last cell
gx_box: ld    hl,G_XY + 1
        ld    de,0x00FF           ; D last, E first
        ld    b,26
gx_1:   ld    a,(hl)
        cp    e
        jr    nc,gx_2
        ld    e,a
gx_2:   cp    d
        jr    c,gx_3
        ld    d,a
gx_3:   inc   l
        inc   l
        djnz  gx_1
        ld    a,(gx_min + 1)
        sub   0x80                ; the first mark is a pixel behind the corner
        srl   a
        ld    c,a
        add   a,a
        add   a,a
        ld    l,a
        ld    h,G_TOPS >> 8
        ld    a,(gx_max + 1)
        sub   0x81
        srl   a
        sub   c
        inc   a
        ld    b,a
gx_4:   ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        inc   l
        inc   l
        djnz  gx_4
        ret

g_fill: ld    a,(S_RDY)           ; the picture before is not on yet: its screen, then
        or    a                   ; the other one is free
        jr    nz,g_fill
        ld    a,(S_SCR)
        xor   1
        ld    (S_SCR),a
        dec   a
        and   0xC0
        ld    (gf_s + 1),a
        ld    a,(gx_max + 1)
        ld    hl,gx_min + 1
        sub   (hl)
        add   a,a
        ld    hl,gx_sum + 1
        cp    (hl)
        call  c,gx_box
        xor   a
        ld    (gx_sum + 1),a
        ld    (gx_max + 1),a
        dec   a
        ld    (gx_min + 1),a
        ld    a,(gf_s + 1)
        or    a
        ld    a,(G_TOPS >> 8) + 1
        jr    z,gf_0
        inc   a
gf_0:   ld    (gf_o + 1),a
        ld    iyh,G_MARK
gf_col: ld    a,iyh
        ld    d,a
        add   a,a
        add   a,a                 ; (4 x the column)
        ld    l,a
        ld    h,G_TOPS >> 8
        ld    a,(hl)
        ld    (hl),255
        inc   l
        ld    c,(hl)
        ld    (hl),0
        inc   l
        cp    (hl)
        jr    c,gf_1
        ld    a,(hl)
gf_1:   ld    (hl),255
        inc   l
        dec   a                   ; (an inner edge may be 2 cells outside)
        dec   a
        and   0xFE
        ld    e,a                 ; E = from
        ld    a,(hl)
        ld    (hl),0
        cp    c
        jr    nc,gf_2
        ld    a,c
gf_2:   or    a
        jr    z,gf_none
        inc   a
        or    3
        inc   a
        ld    c,a                 ; C = to + 1
gf_o:   ld    h,0
        ld    b,(hl)
        ld    (hl),c
        dec   l
        ld    a,(hl)
        ld    (hl),e
        cp    e
        jr    nc,gf_3
        ld    e,a
gf_3:   ld    a,b
        cp    c
        jr    c,gf_4
        ld    c,a
gf_4:   ld    b,d                 ; 2 cells below too (rare strays), 4 above (what an
        inc   c                   ; interrupt has pushed)
        inc   c
        ld    (gf_c + 1),bc
        dec   c
        dec   c
        ld    h,d
        ld    l,e
        ld    sp,hl
        ld    a,c
        sub   e
        ld    l,a
        ld    h,S_ROW
        ld    a,(hl)
        ld    ixl,a
        inc   l
        ld    a,(hl)
        ld    ixh,a
        set   7,l
        ld    b,(hl)
        dec   l
        ld    c,(hl)
        ld    (gf_j + 1),bc
        inc   h
        ld    l,e
        ld    a,(hl)
        inc   l
        ld    h,(hl)
        add   a,d
        ld    l,a
        ld    a,h
gf_s:   adc   a,0
        ld    h,a
        ld    bc,80 - 0x3000
        xor   a
        jp    (ix)
gf_none:
        ld    a,(gf_o + 1)        ; nothing now: what was there goes
        ld    h,a
        ld    c,(hl)
        ld    (hl),0
        dec   l
        ld    e,(hl)
        ld    (hl),254
        ld    a,c
        or    a
        jp    nz,gf_4
        jp    gf_next
gf_rows:
        rept  G_ROWS
        pop   de
        xor   e
        ld    (hl),a
        set   3,h
        ld    (hl),a
        xor   d
        set   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
        res   4,h
        set   5,h
        pop   de
        xor   e
        ld    (hl),a
        set   3,h
        ld    (hl),a
        xor   d
        set   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
        add   hl,bc
        endr
gf_rend:
        assert gf_rend - gf_rows == 31 * G_ROWS
gf_c:   ld    sp,0
        ld    hl,0
gf_j:   jp    0
gf_clr: rept  2 * G_ROWS + 3
        push  hl
        endr
gf_cend:
        add   hl,sp               ; (HL was 0) an interrupt after the last PUSH left its
        ld    sp,G_TSTK           ; return address and AF in the 4 marks below
        ld    a,(G_DIRTY)
        or    a
        jr    nz,gf_dirt
gf_next:
        inc   iyh
        ld    a,iyh
        cp    G_MARK + COLS
        jp    nz,gf_col
gp_sp:  ld    sp,0
        ret
gf_dirt:
        xor   a
        ld    (G_DIRTY),a
        ld    b,4
gf_d:   dec   hl
        ld    (hl),a
        djnz  gf_d
        jr    gf_next
        display "glzdraw.asm: ",/D,$ - 0x4000," bytes"
        assert $ <= 0x8000
G_LAST  = $
        org   ELIST * 256 + 0x80  ; the edges' list
        macro NEXTHALF            ; (a page's upper half is full: on to the next)
        if ($ & 255) > 256 - 3 - 17
x       = ($ & 0xFF00) + 0x180
        jp    x
        org   x
        endif
        endm
        EDGES
        jp    g_fill
        assert $ <= (G_MARK + COLS) * 256
        savebin "build/glzdraw.bin",0x4000,G_LAST - 0x4000
