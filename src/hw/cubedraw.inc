; cubedraw.inc - a jelly cube's shape: 8 corners, bands of line pairs in which the same edges come in the same order (tools/hwcubes.py).
; The 12 edges are stepped live; a run of pairs that has the order it had in this buffer's last shape: only what lies between an edge's old and
; new place; other runs: all of it.  A pixel: 2 x 2 (mode 0, two lines).
; With LIGHT defined (light.asm): shapes of any edges; a shape's data is a page (tools/hwlight.py: record): its edges, and its bands with their orders in them
; With SHIP too (ship.asm, tools/hwship.py): a picture behind the shapes, 80 bytes a row, 100 pairs; pen 0: the clean picture's bytes (bank 7 at 0xC000, the
; ROMs off: this code is in RAM under the kernel's); points and edges in a page of their own, up to 14 tables; the includer says where all is
; Tables of 128 bytes an edge
        ifndef SHIP
C_TAB   equ   0xA000              ; three sets of 6 pages: the new shape's, what buffer 0 and buffer 1 show; they change roles
C_ADR   equ   0xB200              ; the pairs' addresses: a page low, a page high.  Both buffers are drawn at 0x4000: buffer 0 is the screen at 0xC000, there in
                                  ; RAM configuration 0xC3 (at 0xC000 itself the CPU reads the cart); buffer 1 is there in 0xC0
C_CRN   equ   0xB400              ; x, y of 8 corners
C_NB    equ   0xB420              ; the new bands: first pair (0 first), order; .. the end, 0
C_OB    equ   0xB440              ; buffer 0's; + 0x20: buffer 1's
C_BUF   equ   0xB480              ; 0, 1
C_SN    equ   0xB481              ; the sets' pages: the new one's
C_SO    equ   0xB48A              ; the buffer's old one's
C_SB    equ   0xB48C              ; buffer 0's, buffer 1's (even)
C_Y0    equ   0xB482              ; the run: first pair, behind the last
C_Y1    equ   0xB483
C_NO    equ   0xB484              ; its orders, new and old
C_OO    equ   0xB485
C_PN    equ   0xB486              ; the next bands of both
C_PO    equ   0xB488
C_LN    equ   0xB48E              ; the next edges of the new and old order
C_LO    equ   0xB490
C_RN    equ   0xB492              ; and how many come after them
C_RO    equ   0xB493
        ifdef LIGHT
C_PTS   equ   0xB400              ; the points
C_PGN   equ   0xB494              ; the data's pages: the new shape's, the buffer's old one's, buffer 0's, buffer 1's
C_PGO   equ   0xB495
C_PGB   equ   0xB496
C_ED    equ   0xB498              ; where the edges are in the page
C_PG0   equ   0xBC                ; the three pages
        endif
        endif
        ifdef LIGHT
        macro TABLE HI, LO, SET   ; L: an edge in an order: its table (bits 7, 0-2), its pen (3-6)
        ld    a,l
        and   7
        ld    HI,a
        ld    a,(SET)
        add   a,HI
        ld    HI,a
        ld    a,l
        and   0x80
        ld    LO,a
        endm
        endif
        ifdef SHIP
        macro FIRST               ; HL: the row's byte B
        ld    a,l
        add   a,b
        ld    l,a
        adc   a,h
        sub   l
        ld    h,a
        endm
        macro NEXTB
        inc   hl
        endm
C_SETP  equ   7                   ; pages a set
        else
        macro FIRST
        ld    a,l
        or    b
        ld    l,a
        endm
        macro NEXTB
        inc   l
        endm
C_SETP  equ   6
        endif
        macro PAST                ; HL: the next edge
        inc   hl
        ifndef LIGHT
        inc   hl
        inc   hl
        endif
        endm

; ---- the addresses: 64 bytes a row (R1 = 32), 32 rows: a ring as high as the screen.  Index: the pair, + 128 too (as in the edges' tables)
        ifdef SHIP
sh_c1:  disp  SH_C1
        endif
c_tabs:
        ifdef SHIP
        ld    ix,C_ADR + 128      ; pair y: row y / 4: 80 bytes, lines 2 (y & 3)
        ld    hl,0x4000
cta_1:  ld    (ix+0),l
        ld    (ix-128),l
        inc   ixh
        ld    (ix+0),h
        ld    (ix-128),h
        dec   ixh
        ld    a,h
        add   a,0x10
        ld    h,a
        jp    p,cta_2
        sub   0x40
        ld    h,a
        ld    de,80
        add   hl,de
cta_2:  inc   ixl
        ld    a,ixl
        cp    128 + 100
        jr    nz,cta_1
        else
        ld    hl,C_ADR
ct_1:   ld    a,l                 ; pair y: row y / 4, lines 2 (y & 3)
        and   0x0C
        rlca
        rlca
        rlca
        rlca
        ld    (hl),a              ; low: (row & 3) x 64
        inc   h
        ld    a,l
        and   3
        rlca
        rlca
        rlca
        rlca
        ld    b,a
        ld    a,l
        and   0x70
        rrca
        rrca
        rrca
        rrca
        or    b
        or    0x40
        ld    (hl),a
        dec   h
        inc   l
        jr    nz,ct_1
        endif
        ifdef LIGHT
        ld    hl,C_PG0 + 1 << 8   ; nothing in the buffers: a band without edges, no end
        call  ct_2
        inc   h
        ld    l,0
        call  ct_2
        ld    a,C_PG0
        ld    (C_PGN),a
        ld    hl,C_PG0 + 1 | C_PG0 + 2 << 8
        ld    (C_PGB),hl
        xor   a
        else
        xor   a
        ld    (C_OB + 1),a        ; nothing in the buffers: one band of order 0 that ends at 0
        ld    (C_OB + 0x21),a
        ld    (C_OB),a
        ld    (C_OB + 0x20),a
        endif
        ld    (C_BUF),a
        ld    a,C_TAB >> 8
        ld    (C_SN),a
        ld    hl,(C_TAB >> 8) + C_SETP | (C_TAB >> 8) + 2 * C_SETP << 8
        ld    (C_SB),hl
        ret
        ifdef LIGHT
ct_2:   ld    (hl),1
        inc   l
        ld    (hl),0
        inc   l
        ld    (hl),0
        inc   l
        ld    (hl),255
        ret

; ---- the shape in page (C_PGN) into buffer (C_BUF)
c_shape:
        call  c_sb
        ld    a,(hl)
        ld    (C_SO),a
        ld    a,l
        add   a,C_PGB - C_SB
        ld    l,a
        ld    a,(hl)
        ld    (C_PGO),a
        call  c_edges
        call  c_runs
        call  c_sb                ; the new set and page are the buffer's, its old ones free
        ld    a,(C_SN)
        ld    (hl),a
        ld    a,l
        add   a,C_PGB - C_SB
        ld    l,a
        ld    a,(C_PGN)
        ld    (hl),a
        ld    a,(C_SO)
        ld    (C_SN),a
        ld    a,(C_PGO)
        ld    (C_PGN),a
        ret
        else

; ---- HL: a shape's data: 16 bytes of corners, bands: length, order; 0.  Into buffer (C_BUF)
c_shape:
        ld    de,C_CRN
        ld    bc,16
        ldir
        ld    de,C_NB
        ld    c,0
cs_1:   ld    a,c
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   hl
        or    a
        jr    z,cs_2
        add   a,c
        ld    c,a
        ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        jr    cs_1
cs_2:   ld    (de),a
        push  hl
        call  c_sb
        ld    a,(hl)
        ld    (C_SO),a
        call  c_edges
        call  c_runs
        call  c_sb                ; the new set is the buffer's, its old one free
        ld    a,(C_SN)
        ld    (hl),a
        ld    a,(C_SO)
        ld    (C_SN),a
        ld    hl,C_NB             ; its bands are the buffer's now
        ld    a,(C_BUF)
        rrca
        rrca
        rrca
        add   a,C_OB & 255
        ld    e,a
        ld    d,C_OB >> 8
        ld    bc,0x20
        ldir
        pop   hl
        ret
        endif

c_sb:   ld    a,(C_BUF)           ; -> HL: the buffer's set
        add   a,C_SB & 255
        ld    l,a
        ld    h,C_SB >> 8
        ret

; ---- the 12 edges
c_edges:
        ifdef LIGHT
        ifdef SHIP
        ld    a,C_PTP
        else
        ld    a,(C_PGN)
        endif
        ld    ixh,a
        ld    h,a
        ld    a,(C_ED)
        ld    ixl,a
        ld    l,11
        ld    a,(hl)
        or    a
        ret   z
        ld    b,a
ce_1:   push  bc
        ld    l,(ix+0)
        ld    a,ixh
        ld    h,a
        else
        ld    ix,c_edg
        ld    b,12
ce_1:   push  bc
        ld    l,(ix+0)
        ld    h,C_CRN >> 8
        endif
        ld    d,(hl)              ; D, E: x, y
        inc   l
        ld    e,(hl)
        ld    l,(ix+1)
        ld    b,(hl)              ; B, C
        inc   l
        ld    c,(hl)
        ld    a,c
        sub   e
        jp    z,ce_x              ; level: nothing
        jr    nc,ce_2
        ld    h,b
        ld    l,c
        ld    b,d
        ld    c,e
        ex    de,hl
        neg
ce_2:   ld    c,a                 ; from D, E: C pairs down to x = B
        ld    a,b
        sub   d
        push  af
        jr    nc,$ + 4
        neg
        cp    c                   ; HL = |dx| x 256 / C
        jr    nc,ce_w
        ld    hl,0                ; steep: below 256
        ld    b,8
ce_s:   add   a,a
        cp    c
        jr    c,$ + 3
        sub   c
        ccf
        rl    l
        djnz  ce_s
        jr    ce_q
ce_w:   ld    h,a
        ld    l,0
        xor   a
        ld    b,16
ce_3:   add   hl,hl
        rla
        cp    c
        jr    c,ce_4
        sub   c
        inc   l
ce_4:   djnz  ce_3
ce_q:   pop   af
        jr    nc,ce_5
        xor   a
        sub   l
        ld    l,a
        sbc   a,a
        sub   h
        ld    h,a
ce_5:   ex    de,hl               ; DE: the step; HL: x, y
        ifdef LIGHT
        ld    a,(ix+2)
        and   7
        ld    b,a
        ld    a,(C_SN)
        add   a,b
        ld    b,a
        ld    a,l
        ld    l,128               ; x in 8.8
        push  hl
        bit   7,(ix+2)            ; its table
        jr    z,$ + 4
        add   a,128
        else
        ld    a,(C_SN)
        add   a,(ix+3)
        ld    b,a
        ld    a,l
        ld    l,128               ; x in 8.8
        push  hl
        add   a,(ix+2)            ; its table
        endif
        ld    hl,ce_end           ; C steps of 4 bytes
        push  de
        ld    e,c
        ld    c,a
        ld    a,e
        ld    d,0
        ex    de,hl
        add   hl,hl
        add   hl,hl
        ex    de,hl
        or    a
        sbc   hl,de
        pop   de
        ex    (sp),hl
        ret                       ; -> ce_end - 4 C
        DUP   104
        ld    a,h
        ld    (bc),a
        inc   c
        add   hl,de
        EDUP
ce_end:
        ifdef LIGHT
ce_x:   ld    de,3
        else
ce_x:   ld    de,4
        endif
        add   ix,de
        pop   bc
        dec   b
        jp    nz,ce_1
        ret

        ifdef SHIP
        assert $ <= SH_C1 / 0x800 * 0x800 + 0x800
        ent
sh_c2:  disp  SH_C2
        endif
        ifdef LIGHT
; ---- the runs: both band lists side by side.  C_PN, C_PO: how many edges the band has; behind them the next one's first pair, 255: none
c_runs: xor   a
        ld    (C_Y0),a
        ld    a,(C_PGN)
        ld    h,a
        ld    l,0
        ld    l,(hl)
        inc   l
        ld    (C_PN),hl
        ld    a,(C_PGO)
        ld    h,a
        ld    l,0
        ld    l,(hl)
        inc   l
        ld    (C_PO),hl
cr_1:   ld    hl,(C_PN)
        ld    a,l
        add   a,(hl)
        inc   a
        ld    l,a
        ld    b,(hl)
        ld    hl,(C_PO)
        ld    a,l
        add   a,(hl)
        inc   a
        ld    l,a
        ld    c,(hl)
        ld    a,b
        cp    c
        jr    c,$ + 3
        ld    a,c
        cp    255
        ret   z                   ; both are over
        ld    (C_Y1),a
        push  bc
        ld    hl,C_Y0
        cp    (hl)
        call  nz,c_run
        pop   bc
        ld    a,(C_Y1)
        ld    (C_Y0),a
        cp    b
        jr    nz,cr_2
        ld    hl,(C_PN)
        ld    a,l
        add   a,(hl)
        add   a,2
        ld    l,a
        ld    (C_PN),hl
cr_2:   ld    a,(C_Y1)
        cp    c
        jr    nz,cr_1
        ld    hl,(C_PO)
        ld    a,l
        add   a,(hl)
        add   a,2
        ld    l,a
        ld    (C_PO),hl
        jr    cr_1
        else

; ---- the runs: both band lists side by side
c_runs: xor   a
        ld    (C_Y0),a
        ld    hl,C_NB + 1
        ld    a,(hl)
        inc   l
        ld    (C_NO),a
        ld    (C_PN),hl
        ld    a,(C_BUF)
        rrca
        rrca
        rrca
        add   a,(C_OB & 255) + 1
        ld    l,a
        ld    h,C_OB >> 8
        ld    a,(hl)
        inc   l
        ld    (C_OO),a
        ld    (C_PO),hl
cr_1:   ld    hl,(C_PN)           ; where the bands end; an ended list (order 0) has no end: 255
        ld    a,(C_NO)
        or    a
        ld    b,255
        jr    z,$ + 3
        ld    b,(hl)
        ld    hl,(C_PO)
        ld    a,(C_OO)
        or    a
        ld    c,255
        jr    z,$ + 3
        ld    c,(hl)
        ld    a,b
        cp    c
        jr    c,$ + 3
        ld    a,c
        cp    255
        ret   z                   ; both are over
        ld    (C_Y1),a
        push  bc
        ld    hl,C_Y0
        cp    (hl)
        call  nz,c_run
        pop   bc
        ld    a,(C_Y1)
        ld    (C_Y0),a
        cp    b
        jr    nz,cr_2
        ld    hl,(C_PN)
        inc   l
        ld    a,(hl)
        inc   l
        ld    (C_NO),a
        ld    (C_PN),hl
cr_2:   ld    a,(C_Y1)
        cp    c
        jr    nz,cr_1
        ld    hl,(C_PO)
        inc   l
        ld    a,(hl)
        inc   l
        ld    (C_OO),a
        ld    (C_PO),hl
        jr    cr_1

        endif

; ---- a run of pairs: its new edges against the old ones, left to right: step by step an old edge becomes a new one; where the colours differ,
; a piece appears at an edge or goes into one (greedy: the list with more left goes on)
; an order: how many edges come after the first; per edge its table (low, page in the set) and the colour behind it (two pixels; the last: 0)
        ifndef LIGHT
c_ord:  ld    l,a                 ; A -> HL: the order
        ld    h,cub_ord >> 8
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        ld    a,(hl)
        inc   hl
        ret
        endif
c_run:  ld    ix,c_nul            ; the new edge left of this one: its table
        ld    iyh,0               ; the colour left of the edge, IYL: right of it
        ifdef LIGHT
        ld    hl,(C_PO)
        ld    a,(hl)
        or    a
        jp    z,cn_new
        dec   a
        inc   l
        ld    (C_LO),hl
        ld    (C_RO),a
        ld    hl,(C_PN)
        ld    a,(hl)
        or    a
        jp    z,cn_old
        dec   a
        inc   l
        ld    (C_LN),hl
        ld    (C_RN),a
cu_1:   ld    hl,(C_LN)
        ld    l,(hl)
        ld    h,c_lut >> 8
        ld    a,(hl)
        ld    iyl,a
        TABLE b, c, C_SN
        ld    hl,(C_LO)
        ld    l,(hl)
        ld    h,c_lut >> 8
        TABLE d, e, C_SO
        ld    h,(hl)              ; H: the old one's colour
        else
        ld    a,(C_OO)
        or    a
        jp    z,cn_new
        call  c_ord
        ld    (C_LO),hl
        ld    (C_RO),a
        ld    a,(C_NO)
        or    a
        jr    z,cn_old
        call  c_ord
        ld    (C_LN),hl
        ld    (C_RN),a
cu_1:   ld    hl,(C_LN)
        ld    c,(hl)
        inc   hl
        ld    a,(C_SN)
        add   a,(hl)
        ld    b,a
        inc   hl
        ld    a,(hl)
        ld    iyl,a
        ld    hl,(C_LO)
        ld    e,(hl)
        inc   hl
        ld    a,(C_SO)
        add   a,(hl)
        ld    d,a
        inc   hl
        ld    h,(hl)              ; H: the old one's colour
        endif
        ld    a,(C_RO)
        ld    l,a
        ld    a,(C_RN)
        or    a
        jr    z,cu_old
        inc   l
        dec   l
        jr    z,cu_new
        cp    l
        ld    a,iyl
        jr    c,cu_o2
        cp    h
        jr    nz,cu_new
cu_bth: ld    hl,(C_LO)           ; the same colour: both
        PAST
        ld    (C_LO),hl
        ld    hl,C_RO
        dec   (hl)
cu_new: ld    hl,(C_LN)
        PAST
        ld    (C_LN),hl
        ld    hl,C_RN
        dec   (hl)
        call  c_op
        jr    cu_1
cu_old: inc   l
        dec   l
        jr    z,c_op              ; both lists' last edges
        jr    cu_o3
cu_o2:  cp    h
        jr    z,cu_bth
cu_o3:  ld    a,h
        ld    iyl,a
        ld    hl,(C_LO)
        PAST
        ld    (C_LO),hl
        ld    hl,C_RO
        dec   (hl)
        call  c_op
        jr    cu_1

        ifdef LIGHT
cn_old: ld    hl,(C_LO)           ; nothing new: first .. last in colour 0
        ld    b,l
        ld    c,h
        ld    l,(hl)
        TABLE d, e, C_SO
        ld    a,(C_RO)
        add   a,b
        ld    l,a
        ld    h,c
        ld    l,(hl)
        TABLE b, c, C_SO
        jr    c_op
cn_new: ld    hl,(C_PN)           ; nothing old: from edge to edge
        ld    a,(hl)
        or    a
        ret   z
        dec   a
        inc   l
cn_1:   ld    (C_RN),a
        push  hl
        ld    l,(hl)
        ld    h,c_lut >> 8
        ld    a,(hl)
        ld    iyl,a
        TABLE b, c, C_SN
        pop   hl
        inc   l
        push  hl
        ld    l,(hl)
        TABLE d, e, C_SN
        call  c_op
        pop   hl
        ld    a,(C_RN)
        dec   a
        jr    nz,cn_1
        ret
        else
cn_old: ld    hl,(C_LO)           ; nothing new: first .. last in colour 0
        ld    e,(hl)
        inc   hl
        ld    a,(C_SO)
        ld    c,a
        add   a,(hl)
        ld    d,a
        dec   hl
        ld    a,(C_RO)
        ld    b,a
        add   a,a
        add   a,b
        add   a,l
        ld    l,a
        jr    nc,$ + 3
        inc   h
        ld    a,c
        ld    c,(hl)
        inc   hl
        add   a,(hl)
        ld    b,a
        jr    c_op

cn_new: ld    a,(C_NO)            ; nothing old: from edge to edge
        or    a
        ret   z
        call  c_ord
cn_1:   ld    (C_RN),a
        ld    c,(hl)
        inc   hl
        ld    a,(C_SN)
        ld    d,a
        add   a,(hl)
        ld    b,a
        inc   hl
        ld    a,(hl)
        inc   hl
        ld    iyl,a
        ld    e,(hl)
        inc   hl
        ld    a,d
        add   a,(hl)
        ld    d,a
        dec   hl
        push  hl
        call  c_op
        pop   hl
        ld    a,(C_RN)
        dec   a
        jr    nz,cn_1
        ret
        endif

; the run's pairs: the edge in table DE goes to where table BC has it.  In the other registers: D the addresses' page, then the colour,
; E the pair, B, C the first pixel, the one behind the last, HL the screen
c_op:   push  bc
        ld    a,(C_Y0)
        ld    l,a
        ld    a,(C_Y1)
        sub   l
        ld    h,a
        ld    a,l
        add   a,e
        ld    e,a
        ld    a,l
        exx
        ld    e,a
        exx
        add   a,c
        ld    l,a
        ld    a,h
        ld    h,b
        ld    b,a
cu_2:   ld    a,(de)
        ld    c,(hl)
        cp    c
        jr    nz,cu_4
cu_3:   inc   l
        inc   e
        exx
        inc   e
        exx
        djnz  cu_2
        pop   ix
        ld    a,iyl
        ld    iyh,a
        ret
cu_4s:  inc   e                   ; (as cu_3, from the other registers)
        exx
        inc   l
        inc   e
        djnz  cu_2
        pop   ix
        ld    a,iyl
        ld    iyh,a
        ret
cu_4:   jr    c,cu_5
        exx                       ; it went left: new .. old get the right colour
        ld    c,a
        exx
        ld    a,c
        exx
        ld    b,a
        ld    d,C_ADR >> 8
        ld    a,(de)
        ld    l,a
        inc   d
        ld    a,(de)
        ld    h,a
        ld    d,iyl
        jr    ci_0
cu_5:   exx                       ; right: old .. new the left colour, but not left of the left neighbour's new place
        ld    b,a
        exx
        ld    a,c
        exx
        ld    c,a
        ld    a,ixh
        ld    h,a
        ld    a,e
        add   a,ixl
        ld    l,a
        ld    a,(hl)
        cp    b
        jr    c,cu_6
        ld    b,a
        cp    c
        jr    nc,cu_4s
cu_6:   ld    d,C_ADR >> 8
        ld    a,(de)
        ld    l,a
        inc   d
        ld    a,(de)
        ld    h,a
        ld    d,iyh
ci_0:
        ifdef SHIP
        ld    a,d
        or    a
        jp    z,cc_0
        endif
        srl   b
        jr    c,ci_odd
        FIRST
        srl   c
        ld    a,c
        jr    c,ci_p
        sub   b                   ; whole bytes only: one at least
ci_w:   cp    8
        jr    nc,ci_l
        srl   a
        jr    nc,ci_1
        ld    (hl),d
        set   3,h
        ld    (hl),d
        jr    z,cu_4s
        res   3,h
        NEXTB
ci_1:   ld    b,a                 ; down one line, up the other
ci_2:   ld    (hl),d
        set   3,h
        ld    (hl),d
        NEXTB
        ld    (hl),d
        res   3,h
        ld    (hl),d
        NEXTB
        djnz  ci_2
        jr    cu_4s
ci_odd: FIRST                     ; the right pixel of the first byte
        ld    a,(hl)
        xor   d
        and   0xAA
        xor   d
        ld    (hl),a
        set   3,h
        ifdef SHIP                ; (the picture's two lines are not the same)
        ld    a,(hl)
        xor   d
        and   0xAA
        xor   d
        endif
        ld    (hl),a
        res   3,h
        NEXTB
        inc   b
        srl   c
        ld    a,c
        jr    c,ci_p
        sub   b
        jr    nz,ci_w
        jp    cu_4s
ci_l:   exx                       ; many
        call  ci_m
        jp    cu_3
ci_p:   sub   b                   ; whole bytes, none perhaps, and the left pixel of one more
        jr    z,ci_4
        cp    8
        jr    nc,ci_pl
        srl   a
        jr    nc,ci_5
        ld    (hl),d
        set   3,h
        ld    (hl),d
        res   3,h
        NEXTB
        or    a
        jr    z,ci_4
ci_5:   ld    b,a
ci_3:   ld    (hl),d
        set   3,h
        ld    (hl),d
        NEXTB
        ld    (hl),d
        res   3,h
        ld    (hl),d
        NEXTB
        djnz  ci_3
ci_4:   ld    a,(hl)
        xor   d
        and   0x55
        xor   d
        ld    (hl),a
        set   3,h
        ifdef SHIP                ; (the picture's two lines are not the same)
        ld    a,(hl)
        xor   d
        and   0x55
        xor   d
        endif
        ld    (hl),a
        jp    cu_4s
ci_pl:  exx
        call  ci_m
        exx
        jr    ci_4
ci_m:   exx                       ; A bytes, 8 at least
        ld    b,a
        and   3
        ld    c,a
        ld    a,b
        rrca
        rrca
        and   0x3F
        ld    b,a
        ld    a,d
ci_m1:  DUP   2
        ld    (hl),a
        set   3,h
        ld    (hl),a
        NEXTB
        ld    (hl),a
        res   3,h
        ld    (hl),a
        NEXTB
        EDUP
        djnz  ci_m1
        ld    a,c
        or    a
        jr    z,ci_m3
        ld    b,a
ci_m2:  ld    (hl),d
        set   3,h
        ld    (hl),d
        res   3,h
        NEXTB
        djnz  ci_m2
ci_m3:  exx
        ret

        ifdef SHIP
        macro CLEAN KEEP          ; one pixel of the clean byte, both lines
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
cc_0:   push  de                  ; pixels B .. C - 1 as the clean picture has them
        ld    d,b
        srl   b
        FIRST
        bit   0,d
        jr    z,cc_1
        CLEAN 0xAA
        inc   hl
        inc   b
cc_1:   ld    a,c
        rrca
        push  af
        and   0x7F
        sub   b
        jr    z,cc_2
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
cc_2:   pop   af
        jr    nc,cc_3
        CLEAN 0x55
cc_3:   pop   de
        jp    cu_4s
        endif
        ifdef SHIP
        assert $ <= SH_C2 / 0x800 * 0x800 + 0x800
        ent
sh_c3:  disp  SH_T
        include "ship_l.inc"
c_nul:  ds    256
        ent
sh_ce:
        else
        align 128                 ; (an edge's table: low byte + pair must not leave the page)
c_nul:  ds    128
        assert (c_nul & 127) = 0
        endif
