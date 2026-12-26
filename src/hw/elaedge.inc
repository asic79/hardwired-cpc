; elaedge.inc - the elastic blob's curve and its edges, the triangle (elastic.asm)
E_P2    equ   0x9C80              ; the points, the first two again
E_HIGH  equ   0x4FFF              ; an edge right of the screen (left of it: 0)
E_T4    equ   0x9C98              ; scratch
ev_b    equ   0x9C9C              ; the lowest point + 2
VY      equ   E_VY & 255
VYE     equ   VY + 48
        assert (E_PUSH & 255) == 0
        assert (E_VX >> 8) == (E_VY >> 8) && E_VY - E_VX == 48

e_edges:
        ld    hl,E_P
        ld    de,E_P2
        ld    bc,12
        ldir
        ld    hl,E_P
        ld    c,8
        ldir
        ld    hl,E_VX             ; x: in 1/64
        ld    ix,E_P2
        ld    b,3
ed_1:   push  bc
        call  ep_set
ed_2:   push  bc                  ; (B = 8; HL' = the place, C' its fraction, DE' the table)
        exx
        ld    a,c
        push  hl
        sra   h
        rr    l
        rra
        sra   h
        rr    l
        rra
        ld    b,a
        ld    a,l                 ; more than 16 bits: the most there is
        add   a,a
        sbc   a,a
        cp    h
        jr    z,ed_3
        ld    a,h
        add   a,a
        sbc   a,a
        ld    b,a
        ld    l,0x80
        jr    c,ed_3
        ld    b,0xFF
        ld    l,0x7F
        jr    ed_4
ed_3:   jr    z,ed_4
        ld    b,0
ed_4:   ex    de,hl
        ld    (hl),b
        inc   l
        ld    (hl),e
        inc   l
        ex    de,hl
        pop   hl
        exx
        call  ep_add
        pop   bc
ed_x:   nop                       ; (EP_TWO: only every other point)
        nop
        nop
        djnz  ed_2
        exx
        ex    de,hl
        ld    bc,4
        add   ix,bc
        pop   bc
        djnz  ed_1
        ld    ix,E_P2 + 2         ; y
        ld    hl,E_VY
        ld    b,3
ed_5:   push  bc
        call  ep_set
ed_6:   push  bc
        exx
        ld    a,h                 ; rows of two lines
        sra   a
        ld    b,a
        ld    a,l
        rra
        ld    (de),a
        inc   e
        ld    a,b
        ld    (de),a
        inc   e
        exx
        call  ep_add
        pop   bc
ed_y:   nop
        nop
        nop
        djnz  ed_6
        exx
        ex    de,hl
        ld    bc,4
        add   ix,bc
        pop   bc
        djnz  ed_5

        ld    hl,E_VY             ; the highest and the lowest
        ld    c,(hl)
        inc   l
        ld    b,(hl)
        inc   l
        ld    iyl,c
        ld    iyh,b
        ld    a,l
        ld    (ev_t + 1),a
        ld    (ev_b),a
ev_1:   ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,e
        sub   c
        ld    a,d
        sbc   a,b
        jp    p,ev_2
        ld    b,d
        ld    c,e
        ld    a,l
        ld    (ev_t + 1),a
        jr    ev_3
ev_2:   ld    a,iyl
        sub   e
        ld    a,iyh
        sbc   a,d
        jp    p,ev_3
        ld    iyl,e
        ld    iyh,d
        ld    a,l
        ld    (ev_b),a
ev_3:   ld    a,l
        cp    VYE
        jr    nz,ev_1
        bit   7,b
        jr    z,ev_4
        ld    bc,0
ev_4:   ld    (E_TOP),bc
        ld    a,iyh
        or    a
        jp    m,ev_5
        jr    nz,ev_8
        ld    a,iyl
        cp    129
        jr    c,ev_5
ev_8:   ld    iy,128
ev_5:   ld    (E_BOT),iy

ev_t:   ld    a,0                 ; which way is the right side?
        dec   a
        dec   a
        ld    (ec_t + 1),a
        ld    c,a
        ld    b,2
        call  ec_next
        call  ev_x
        push  de
        ld    a,c
        ld    b,-2
        call  ec_next
        call  ev_x
        pop   hl                  ; HL = that of the next, DE = of the one before
        ld    a,h                 ; signed: HL >= DE ?
        xor   0x80
        ld    h,a
        ld    a,d
        xor   0x80
        ld    d,a
        or    a
        sbc   hl,de
        ld    a,2
        jr    nc,ev_7
        ld    a,-2
ev_7:   push  af
        ld    hl,E_R0 + 512
        call  ec_go
        ld    de,0xFF80           ; the line above the first: no shade comes from it
        call  ec_top
        pop   af
        neg
        ld    hl,E_L0 + 512
        call  ec_go
        ld    de,0x7F00
ec_top: ld    bc,(E_TOP)
        ld    hl,(ec_h + 1)
        or    a
        sbc   hl,bc
        sbc   hl,bc
        ld    (hl),e
        inc   hl
        ld    (hl),d
        ret
ev_x:   sub   48
        ld    l,a
        ld    h,E_VX >> 8
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        ret

ec_next:                          ; the point after A (B = 2) or before (-2) -> A
        add   a,b
        cp    VY
        jr    nc,ec_n1
ec_n2:  add   a,48
        ret
ec_n1:  cp    VYE
        ret   c
ec_n3:  sub   48
        ret

; ---- one side: A = the way round, HL = the end of its edges
ec_go:  ld    (ec_d + 1),a
        ld    a,(E_LB)
        or    a
        jr    z,ec_0
        ld    a,h
        cp    (E_R0 + 512) >> 8
        ld    hl,E_L1 + 512
        jr    nz,ec_0
        ld    hl,E_R1 + 512
ec_0:   ld    (ec_h + 1),hl
ec_t:   ld    a,0
ec_1:   ld    c,a
        ld    a,(ev_b)
        sub   2
        cp    c
        ret   z
        ld    a,c
ec_d:   ld    b,0
        call  ec_next
        ld    (ec_j + 1),a
        ld    l,a
        ld    h,E_VY >> 8
        ld    e,(hl)              ; DE = its line, below: BC this one's
        inc   l
        ld    d,(hl)
        ld    l,c
        ld    a,(hl)
        inc   l
        ld    b,(hl)
        ld    c,a
        bit   7,d                 ; all above the screen?
        jp    nz,ec_j
        ld    a,d
        or    e
        jp    z,ec_j
        bit   7,b
        jr    nz,ec_2
        ld    a,b
        or    a
        jp    nz,ec_j             ; all below it
        bit   7,c
        jp    nz,ec_j
ec_2:   ld    a,e                 ; its lines
        sub   c
        ld    (ec_c + 1),a
        jp    z,ec_j
        ld    a,d
        sbc   a,b
        jr    nc,ec_3             ; (upwards: nothing)
        bit   7,b
        jp    z,ec_j
ec_3:   push  de
        push  bc
        dec   l                   ; dx
        ld    a,l
        sub   48
        ld    l,a
        ld    c,(hl)
        inc   l
        ld    b,(hl)              ; BC = x
        ld    a,(ec_j + 1)
        call  ev_x
        ld    a,b                 ; is it all on the screen?
        cp    80
        jp    nc,ec_a
        ld    a,d
        cp    80
        jp    nc,ec_a
        xor   a
ec_b:   ld    (ec_f + 1),a
        ex    de,hl
        push  bc
        or    a
        sbc   hl,bc
        jp    po,ec_4
        ld    hl,0x7FFF
        bit   7,b
        jr    nz,ec_4
        ld    hl,0x8001
ec_4:
ec_c:   ld    c,0
        ld    a,c
        dec   a
        call  nz,e_div            ; HL = the step (one line: any)
        ld    b,h
        ld    c,l
        pop   hl                  ; HL = x, BC = the step
        pop   de                  ; its first line
        bit   7,d
        jr    z,ec_6
ec_5:   add   hl,bc               ; from line 0 on
        inc   de
        bit   7,d
        jr    nz,ec_5
ec_6:   ex    (sp),hl             ; HL = the line after its last
        ld    a,h
        or    a
        ld    a,l
        jr    nz,ec_t2
        cp    128
        jr    c,ec_7
ec_t2:  ld    a,128
ec_7:   sub   e                   ; so many
        ld    d,0
ec_h:   ld    hl,0
        or    a
        sbc   hl,de
        or    a
        sbc   hl,de
        ex    de,hl               ; DE = where
        pop   hl                  ; HL = x
        ld    (ec_l + 1),a
        add   a,a
        neg
        ld    ixl,a               ; into E_PUSH: PUSH HL, ADD HL,BC 128 times, JP ec_s
        ld    ixh,E_PUSH >> 8
        ld    (ec_e + 1),sp
        ex    de,hl
        ld    sp,hl
        ex    de,hl
        jp    (ix)
ec_s:
ec_f:   ld    a,0
        or    a
        jr    nz,ec_w
ec_e:   ld    sp,0
ec_j:   ld    a,0
        jp    ec_1
ec_w:   ld    hl,1                ; some of these edges are beside the screen: from the last
        add   hl,sp
        ld    sp,(ec_e + 1)
ec_l:   ld    b,0
ec_m:   ld    a,(hl)
        cp    80
        jr    nc,ec_o
ec_n:   inc   hl
        inc   hl
        djnz  ec_m
        jr    ec_j
ec_o:   rla
        ld    de,0
        jr    c,ec_p
        ld    de,E_HIGH
ec_p:   ld    (hl),d
        dec   hl
        ld    (hl),e
        inc   hl
        jr    ec_n
ec_a:   ld    a,b                 ; both ends on the same side: straight down there
        cp    80
        jr    c,ec_q
        ld    a,d
        cp    80
        jr    c,ec_q
        ld    a,b
        xor   d
        rla
        jr    c,ec_q
        ld    a,b
        rla
        ld    bc,0
        jr    c,ec_r
        ld    bc,E_HIGH
ec_r:   ld    d,b
        ld    e,c
        xor   a
        jp    ec_b
ec_q:   ld    a,1
        jp    ec_b

; HL / C, both ways round, towards 0 (C up to 255)
e_div:  bit   7,h
        jr    z,e_udiv
        ex    de,hl
        ld    hl,0
        or    a
        sbc   hl,de
        call  e_udiv
        ex    de,hl
        ld    hl,0
        or    a
        sbc   hl,de
        ret
e_udiv: ld    a,h
        cp    8
        jr    c,e_ud1
        xor   a
        add   hl,hl
        rept  4
        add   hl,hl
        rla
        jr    c,$ + 5
        cp    c
        jr    c,$ + 4
        sub   c
        inc   l
        endr
        jr    e_ud2
e_ud1:  xor   a                   ; (mostly: 5 bits less)
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
e_ud2:
        rept  11
        add   hl,hl
        rla
        jr    c,$ + 5
        cp    c
        jr    c,$ + 4
        sub   c
        inc   l
        endr
        ret

ed_two: push  bc
        call  ep_add
        pop   bc
        dec   b
        ret
; from now on 12 points, not 24: the curve is smaller
e_few:  ld    a,0xCD              ; CALL ed_two
        ld    hl,ed_two
        ld    (ed_x),a
        ld    (ed_x + 1),hl
        ld    (ed_y),a
        ld    (ed_y + 1),hl
        ld    a,24
        ld    (ec_n2 + 1),a
        ld    (ec_n3 + 1),a
        ld    a,VY + 24
        ld    (ec_n1 + 1),a
        ld    (ev_3 + 2),a
        ret

; ---- a coordinate from one point to the next: with a, b, c = this one, the next, the
; third: u = (a - c) / 2, v = (b - c) / 2, t = u - v; place a, and per eighth
; D1 = 56u - 71t, D2 = -16u - 10t, D3 = 6t.  HL = the table
ep_set: push  hl
        ld    e,(ix + 8)
        ld    d,(ix + 9)
        ld    l,(ix + 0)
        ld    h,(ix + 1)
        push  hl
        or    a
        sbc   hl,de
        sra   h
        rr    l
        push  hl                  ; u
        ld    l,(ix + 4)
        ld    h,(ix + 5)
        or    a
        sbc   hl,de
        sra   h
        rr    l
        ex    de,hl
        pop   hl
        ld    b,h
        ld    c,l                 ; BC = u
        or    a
        sbc   hl,de
        ld    d,h
        ld    e,l                 ; DE = t
        add   hl,hl
        add   hl,de
        add   hl,hl
        ld    (ep_3 + 1),hl       ; 6t
        push  de
        ex    de,hl
        add   hl,hl
        add   hl,hl
        ld    (E_T4),hl           ; 4t
        add   hl,de               ; 10t
        ld    d,b
        ld    e,c
        ex    de,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    b,h                 ; BC' for later: 8u
        ld    c,l
        add   hl,hl
        add   hl,de               ; 16u + 10t
        ex    de,hl
        ld    hl,0
        or    a
        sbc   hl,de
        ld    (E_T4 + 2),hl       ; D2
        ld    h,b
        ld    l,c
        add   hl,hl
        add   hl,hl
        add   hl,hl
        or    a
        sbc   hl,bc               ; 56u
        pop   de                  ; + t - 8t - 64t
        add   hl,de
        ex    de,hl
        ld    hl,(E_T4)
        add   hl,hl
        ld    b,h
        ld    c,l
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,bc
        ex    de,hl
        or    a
        sbc   hl,de               ; D1
        ld    de,(E_T4 + 2)
        exx
        pop   hl                  ; the place
        pop   de
        ld    c,0x80
        exx
        ld    b,8
        ret

ep_add: ld    a,l                 ; the place + D1
        exx
        add   a,c
        ld    c,a
        exx
        ld    a,h
        exx
        ld    b,a
        adc   a,l
        ld    l,a
        ld    a,h
        adc   a,0
        ld    h,a
        bit   7,b
        jr    z,ep_1
        dec   h
ep_1:   exx
        add   hl,de               ; D1 + D2
        ex    de,hl
ep_3:   ld    bc,0
        add   hl,bc               ; D2 + D3
        ex    de,hl
        ret

; ---- the triangle's sides from E_P2 -> IX: x, first line, slope, lines, 1: not all of it
; is on the screen
t_sides:
        ld    (ix + T_ALL - 1),3
        ld    iy,E_P2
        ld    b,3
ts_1:   push  bc
        ld    c,(iy + 2)          ; from the upper end
        ld    b,(iy + 3)
        ld    l,(iy + 6)
        ld    h,(iy + 7)
        push  iy
        or    a
        sbc   hl,bc
        ld    a,l
        ld    e,(iy + 0)
        ld    d,(iy + 1)
        ld    l,(iy + 4)
        ld    h,(iy + 5)
        jp    p,ts_2
        ex    de,hl
        ld    c,(iy + 6)
        ld    b,(iy + 7)
        neg
ts_2:   inc   a
        ld    (ix + 2),c
        ld    (ix + 3),b
        ld    (ix + 6),a
        ld    b,0
        call  ts_in
        ex    de,hl
        call  ts_in
        ex    de,hl
        ld    (ix + 7),b
        ld    c,a
        or    a
        sbc   hl,de
        call  ts_64
        push  de
        call  e_div
        ld    (ix + 4),l
        ld    (ix + 5),h
        pop   hl
        call  ts_64
        ld    de,32
        add   hl,de
        ld    (ix + 0),l
        ld    (ix + 1),h
        ld    de,T_SIDE
        add   ix,de
        pop   iy
        ld    de,4
        add   iy,de
        pop   bc
        djnz  ts_1
        ret
ts_64:  add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ret
ts_in:  push  af                  ; B = 1 when x HL is not on the screen
        push  hl
        ld    a,h
        or    a
        jr    z,ts_i2
        dec   a
        jr    nz,ts_i1
        ld    a,l
        cp    64
        jr    c,ts_i2
ts_i1:  ld    b,1
ts_i2:  pop   hl
        pop   af
        ret

; ---- the bytes with a triangle (E_LST: a list's end, its beginning, growing down) lose it:
; the shade there goes too, but all edges are written after this.  IX = E_LST's
t_erase:
        ld    l,(ix + 0)
        ld    h,(ix + 1)
        ld    e,(ix + 2)
        ld    d,(ix + 3)
        ld    (ix + 2),l
        ld    (ix + 3),h
        or    a
        sbc   hl,de
        ret   z
        srl   h
        rr    l
        srl   h
        rr    l
        srl   h
        rr    l
        ld    b,l                 ; fours
        ex    de,hl
        ld    (te_s + 1),sp
        ld    sp,hl
        ld    c,BLOB
te_1:   pop   hl
        ld    a,(hl)
        and   c
        ld    (hl),a
        pop   hl
        ld    a,(hl)
        and   c
        ld    (hl),a
        pop   hl
        ld    a,(hl)
        and   c
        ld    (hl),a
        pop   hl
        ld    a,(hl)
        and   c
        ld    (hl),a
        djnz  te_1
te_s:   ld    sp,0
        ret

; ---- the sides at IY on lines B up to C; DE = line B's address, IX = E_LST's
t_draw: ld    (td_a + 1),de
        ld    a,b
        ld    (td_l + 1),a
        ld    a,c
        ld    (td_h + 1),a
        ld    l,(ix + 2)
        ld    h,(ix + 3)
        ld    (td_sp + 1),hl
        ld    b,3
td_1:   push  bc
        push  ix
        call  td_side
        pop   ix
        ld    de,T_SIDE
        add   iy,de
        pop   bc
        djnz  td_1
        ld    hl,(td_sp + 1)
        push  hl                  ; the list's last again until there are fours
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        pop   hl
td_f:   ld    a,l
        and   7
        jr    z,td_g
        dec   hl
        ld    (hl),d
        dec   hl
        ld    (hl),e
        jr    td_f
td_g:   ld    (ix + 2),l
        ld    (ix + 3),h
        ret

td_side:
        ld    l,(iy + 2)          ; HL = its first line, DE = after its last
        ld    h,(iy + 3)
        ld    d,h
        ld    e,l
        ld    a,(iy + 6)
        add   a,e
        ld    e,a
        jr    nc,td_2
        inc   d
td_2:   ex    de,hl
td_h:   ld    bc,0                ; not after line C
        call  e_min
        ex    de,hl
        push  hl
td_l:   ld    bc,0                ; not before B
        call  e_max
        ex    de,hl
        or    a
        sbc   hl,de               ; lines
        ld    a,l
        pop   hl
        ret   z
        ret   m
        push  af
        ex    de,hl               ; HL = the first, DE = its own first
        push  hl
        or    a
        sbc   hl,de
        ld    a,l                 ; so many are left out
        ld    c,(iy + 4)
        ld    b,(iy + 5)
        ld    l,(iy + 0)
        ld    h,(iy + 1)
        or    a
        jr    z,td_4
td_3:   add   hl,bc
        dec   a
        jr    nz,td_3
td_4:   pop   de                  ; E = the line, HL = x, BC = the slope
        pop   af
        ld    d,a                 ; D = lines
        ld    a,(iy + 7)
        or    a
        call  nz,td_clip
        ld    a,d
        or    a
        ret   z
        push  hl
        push  bc
        ld    a,d
        ld    (td_n + 1),a
        ld    a,(td_l + 1)
        ld    d,a
        ld    a,e
        sub   d
        ld    e,a                 ; 80 x (A >> 3) + 0x800 x (A & 7)
        and   0xF8
        ld    l,a
        ld    h,0
        add   hl,hl
        ld    b,h
        ld    c,l
        add   hl,hl
        add   hl,hl
        add   hl,bc
        ld    a,e
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,h
        ld    h,a
td_a:   ld    de,0
        add   hl,de
        pop   bc                  ; the slope
        pop   de                  ; x
        ld    a,d
        add   a,l
        ld    l,a
        jr    nc,td_5
        inc   h
td_5:   ld    a,e
        and   0xC0
        or    6
        ld    d,E_TAB >> 8
        push  de
        ld    e,a
        ld    a,(de)
        pop   de
        ld    (td_m + 1),a        ; the pixel's bit
        ld    a,e
        add   a,a
        add   a,a
        ld    e,a                 ; its fraction, 8 bits
        bit   7,b
        jr    nz,td_neg
        ld    a,c
        add   a,a
        rl    b
        add   a,a
        rl    b
        ld    d,a                 ; B = whole pixels a line, D = the fraction
        ld    a,b
        ld    (tr_k + 1),a
        or    a
        ld    ix,tr_1
        jr    nz,td_go
        ld    ix,tr_s
        jr    td_go
td_neg: xor   a
        sub   c
        ld    c,a
        ld    a,0
        sbc   a,b
        ld    b,a
        ld    a,c
        add   a,a
        rl    b
        add   a,a
        rl    b
        ld    d,a
        ld    a,b
        ld    (tl_k + 1),a
        or    a
        ld    ix,tl_1
        jr    nz,td_go
        ld    ix,tl_s
td_go:
td_n:   ld    b,0
td_m:   ld    c,0
        ld    (td_x + 1),sp
td_sp:  ld    sp,0
        jp    (ix)
td_end: ld    (td_sp + 1),sp
td_x:   ld    sp,0
        ret

        macro DOWN2 loop          ; the line below; B lines
        ld    a,h
        add   a,8
        ld    h,a
        and   0x38
        jr    z,.r
        djnz  loop
        jr    td_end
.r:     ld    a,l
        add   a,80
        ld    l,a
        ld    a,h
        adc   a,0xC0
        ld    h,a
        djnz  loop
        jr    td_end
        endm

tr_s:   ld    a,(hl)              ; less than a pixel a line, to the right
        or    c
        ld    (hl),a
        push  hl
        ld    a,e
        add   a,d
        ld    e,a
        jr    nc,tr_t
        srl   c
        jr    nc,tr_t
        ld    c,8
        inc   hl
tr_t:   DOWN2 tr_s
tl_s:   ld    a,(hl)              ; to the left
        or    c
        ld    (hl),a
        push  hl
        ld    a,e
        sub   d
        ld    e,a
        jr    nc,tl_t
        sla   c
        bit   4,c
        jr    z,tl_t
        ld    c,1
        dec   hl
tl_t:   DOWN2 tl_s

tr_1:   ex    af,af'              ; (A' = lines)
        ld    a,b
        ex    af,af'
tr_2:   ld    a,e
        add   a,d
        ld    e,a
tr_k:   ld    a,0
        adc   a,0
        ld    b,a                 ; pixels on this line
tr_3:   ld    a,(hl)
tr_4:   or    c
        srl   c
        jr    c,tr_5
        djnz  tr_4
        ld    (hl),a
        push  hl
        jr    tr_6
tr_5:   ld    (hl),a
        push  hl
        inc   hl
        ld    c,8
        djnz  tr_3
tr_6:
        ld    a,h
        add   a,8
        ld    h,a
        and   0x38
        jr    nz,tr_7
        ld    a,l
        add   a,80
        ld    l,a
        ld    a,h
        adc   a,0xC0
        ld    h,a
tr_7:    ex    af,af'
        dec   a
        jp    z,td_end
        ex    af,af'
        jr    tr_2
tl_1:   ex    af,af'
        ld    a,b
        ex    af,af'
tl_2:   ld    a,e
        sub   d
        ld    e,a
tl_k:   ld    a,0
        adc   a,0
        ld    b,a
tl_3:   ld    a,(hl)
tl_4:   or    c
        sla   c
        bit   4,c
        jr    nz,tl_5
        djnz  tl_4
        ld    (hl),a
        push  hl
        jr    tl_6
tl_5:   ld    (hl),a
        push  hl
        dec   hl
        ld    c,1
        djnz  tl_3
tl_6:
        ld    a,h
        add   a,8
        ld    h,a
        and   0x38
        jr    nz,tl_7
        ld    a,l
        add   a,80
        ld    l,a
        ld    a,h
        adc   a,0xC0
        ld    h,a
tl_7:    ex    af,af'
        dec   a
        jp    z,td_end
        ex    af,af'
        jr    tl_2

; HL = x, BC = slope, E = line, D = lines: only those that are wholly on the screen
td_clip:
        call  tc_in
        jr    nc,tc_2
        add   hl,bc
        inc   e
        dec   d
        jr    nz,td_clip
        ret
tc_2:   push  hl
        push  de
        ld    e,0
tc_3:   inc   e
        add   hl,bc
        dec   d
        jr    z,tc_4
        call  tc_in
        jr    nc,tc_3
tc_4:   ld    a,e
        pop   de
        ld    d,a
        pop   hl
        ret
tc_in:  ld    a,h                 ; carry: x or x + slope is not
        cp    80
        ccf
        ret   c
        push  hl
        add   hl,bc
        ld    a,h
        pop   hl
        cp    80
        ccf
        ret
