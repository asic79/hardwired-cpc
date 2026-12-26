; glzcalc.asm - the glenz vectors' corners and faces, in RAM bank 0xC7 at 0x4000.
; No stored pictures: the object is two tips and three rings (6, 12, 6 corners), so
; three turned axes and six directions give all of it.  Signed 8-bit numbers, the
; tables of tools/hwglenz.py: T_U / T_S / T_B = squares for a product in 15 NOPs.
        include "glz_n.inc"
        include "glz_v.inc"
        org   0x4000
        incbin "glz_tab.bin"      ; T_U, T_S, T_B, SINE, PERSP, T866, LOGS (their pages in glz_n.inc)

; B, C (+128) -> A = B * C / 128: signed, or + 128.  H = T_S, stays; E goes
        macro MULS
        ld    a,b
        sub   c
        rra
        ld    e,a
        ld    a,b
        add   a,c
        rra
        ld    l,a
        dec   h
        ld    a,(hl)
        ld    l,e
        inc   h
        sub   (hl)
        endm
        macro MULB
        ld    a,b
        sub   c
        rra
        ld    e,a
        ld    a,b
        add   a,c
        rra
        ld    l,a
        inc   h
        ld    a,(hl)
        ld    l,e
        dec   h
        sub   (hl)
        endm

; ---- a frame of the shape's spring: speed += -r >> a, r += speed, speed -= speed >> b
g_step: ld    hl,G_LEFT
        dec   (hl)
        jr    nz,gs_1
        ld    (hl),250            ; the next shape
        ld    hl,(G_SEG)
        ld    de,10
        add   hl,de
        ld    (G_SEG),hl
        ld    hl,0x4000
        ld    (G_R),hl
        ld    hl,0
        ld    (G_VEL),hl
gs_1:   ld    hl,(G_SEG)
        ld    de,8
        add   hl,de
        ld    b,(hl)              ; how many bits less than 8
        inc   hl
        ld    c,(hl)
        ld    hl,(G_R)
        xor   a                   ; -r >> 8
        sub   l
        ld    e,a
        ld    a,0
        sbc   a,h
        ld    l,a
        rla
        sbc   a,a
        ld    h,a
        ld    a,b
        or    a
        jr    z,gs_3
gs_2:   sla   e                   ; (less: some of it back in)
        adc   hl,hl
        djnz  gs_2
gs_3:   ld    de,(G_VEL)
        add   hl,de
        ex    de,hl               ; DE = the speed
        ld    hl,(G_R)
        add   hl,de
        ld    (G_R),hl
        ld    h,d
        ld    l,e
        ld    b,c
gs_4:   sra   h
        rr    l
        djnz  gs_4
        ex    de,hl
        or    a
        sbc   hl,de
        ld    (G_VEL),hl
        ret

; ---- the corners and the edges' pens of the frame G_N
g_calc: ld    hl,(G_R)            ; r, 127 = 1, + 128
        add   hl,hl
        ld    a,h
        add   a,128
        ld    c,a
        ld    hl,(G_SEG)
        ld    de,-10
        add   hl,de               ; the last shape's record: 8 numbers
        ld    (gc_o + 1),hl
        ld    de,g_par
        ld    b,8
gc_1:   push  bc
        ld    a,(hl)              ; the last one
        push  de
        push  hl
        ld    de,10
        add   hl,de
        sub   (hl)                ; - this one
        ld    e,(hl)
        jp    pe,gc_2             ; more than 127
        add   a,128
        ld    b,a
        ld    d,e
        ld    h,T_S
        MULS
        add   a,d
        jr    gc_3
gc_2:   ld    d,e
        ld    b,a                 ; half of it, twice: its sign is the other one
        rlca
        ccf
        ld    a,b
        rra
        add   a,128
        ld    b,a
        ld    h,T_S
        MULS
        add   a,a
        add   a,d
gc_3:   pop   hl
        pop   de
        add   a,128
        ld    (de),a
        inc   hl
        inc   de
        pop   bc
        djnz  gc_1
gc_o:   ld    hl,0

        ld    hl,(G_N)            ; the angles: 1/720ths of a turn, 1 and 3 less a frame
        ld    de,G_A1
        ex    de,hl
        or    a
        sbc   hl,de
        call  g_ang
        ld    (gc_s1 + 1),a
        ld    hl,(G_N)
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        ex    de,hl
        ld    hl,G_A2
        or    a
        sbc   hl,de
        call  g_ang
        ld    l,a
        ld    h,SINE
        ld    a,(hl)              ; s, c of the second one, + 128
        ld    (g_s),a
        ld    a,l
        add   a,64
        ld    l,a
        ld    a,(hl)
        ld    (g_c),a
gc_s1:  ld    l,0
        ld    a,(hl)
        ld    (g_ss),a            ; S, C
        ld    a,l
        add   a,64
        ld    l,a
        ld    a,(hl)
        ld    (g_cc),a
        ld    c,a
        ld    h,T_S               ; the axis: c C, s, -c S
        ld    a,(g_c)
        ld    b,a
        MULB
        ld    (g_ax),a
        ld    a,(g_s)
        ld    (g_ax + 1),a
        ld    b,a
        MULB
        ld    (g_u),a             ; U: s C, -c, -s S
        ld    a,(g_ss)
        ld    c,a
        MULS
        neg
        add   a,128
        ld    (g_u + 2),a
        ld    a,(g_c)
        ld    b,a
        MULS
        neg
        add   a,128
        ld    (g_ax + 2),a
        ld    a,b
        neg
        ld    (g_u + 1),a
; the six directions, 30 degrees apart: -U, -(.87 U + .5 W), -(.5 U + .87 W), -W,
; .5 U - .87 W, .87 U - .5 W;  W = S, 0, C
x       = 0
        rept  3
        ld    a,(g_u + x)
        ld    d,a                 ; U + 128
        neg
        ld    (g_d + x),a
        ld    h,T866
        ld    l,d
        ld    c,(hl)              ; .87 U
        ld    a,d
        sub   128
        sra   a
        ld    b,a                 ; .5 U
        if x == 1
        ld    a,c
        add   a,128
        ld    (g_d + 15 + x),a
        ld    a,128
        ld    (g_d + 9 + x),a
        sub   c
        ld    (g_d + 3 + x),a
        ld    a,b
        add   a,128
        ld    (g_d + 12 + x),a
        ld    a,128
        sub   b
        ld    (g_d + 6 + x),a
        else
        if x == 0
        ld    a,(g_ss)
        else
        ld    a,(g_cc)
        endif
        ld    d,a
        neg
        ld    (g_d + 9 + x),a
        ld    l,d
        ld    e,(hl)              ; .87 W
        ld    a,d
        sub   128
        sra   a
        ld    d,a                 ; .5 W
        ld    a,c
        sub   d
        add   a,128
        ld    (g_d + 15 + x),a
        ld    a,b
        sub   e
        add   a,128
        ld    (g_d + 12 + x),a
        ld    a,128
        sub   c
        sub   d
        ld    (g_d + 3 + x),a
        ld    a,128
        sub   b
        sub   e
        ld    (g_d + 6 + x),a
        endif
x       = x + 1
        endr

; B' = x, D' = y, C' = z or IXH, IXL, IYH + 128: on the screen
        macro PERSX v             ; A = x + 128, C = the distance's factor: H = T_S
        ld    b,a
        MULB
        add   a,(2 * G_CX + 1 - 128) & 255
        srl   a
        add   a,0x81
        ld    (G_XY + 2 * v),a
        endm
        macro PERSY v
        ld    b,a
        MULB
        add   a,(2 * G_CY + 1 - 128) & 255
        srl   a
        ld    (G_XY + 2 * v + 1),a
        endm
        macro PERSZ
        ld    l,a
        ld    h,PERSP
        ld    c,(hl)
        ld    h,T_S
        endm
; the place on the axis: IXH, IXL, IYH
        macro AXIS p
        ld    a,(g_par + p)
        ld    c,a
        ld    a,(g_ax)
        ld    b,a
        MULB
        ld    ixh,a
        ld    a,(g_ax + 1)
        ld    b,a
        MULB
        ld    ixl,a
        ld    a,(g_ax + 2)
        ld    b,a
        MULB
        ld    iyh,a
        endm
        macro TIP p, v
        AXIS  p
        PERSZ
        ld    a,ixh
        PERSX v
        ld    a,ixl
        PERSY v
        endm
; two corners of a ring, opposite: direction d
        macro PAIR pr, dr, v1, v2
        ld    a,(g_par + pr)
        ld    c,a
        ld    a,(g_d + 3 * dr)
        ld    b,a
        MULS
        exx
        ld    b,a
        exx
        ld    a,(g_d + 3 * dr + 1)
        ld    b,a
        MULS
        exx
        ld    d,a
        exx
        ld    a,(g_d + 3 * dr + 2)
        ld    b,a
        MULS
        ld    d,a
        add   a,iyh
        PERSZ
        ld    a,ixh
        exx
        add   a,b
        exx
        PERSX v1
        ld    a,ixl
        exx
        add   a,d
        exx
        PERSY v1
        ld    a,iyh
        sub   d
        PERSZ
        ld    a,ixh
        exx
        sub   b
        exx
        PERSX v2
        ld    a,ixl
        exx
        sub   d
        exx
        PERSY v2
        endm
        ld    h,T_S
        TIP   0, 0
        AXIS  1
        PAIR  2, 0, 1, 4
        PAIR  2, 2, 2, 5
        PAIR  2, 4, 3, 6
        AXIS  3
        PAIR  4, 0, 7, 13
        PAIR  4, 1, 8, 14
        PAIR  4, 2, 9, 15
        PAIR  4, 3, 10, 16
        PAIR  4, 4, 11, 17
        PAIR  4, 5, 12, 18
        AXIS  5
        PAIR  6, 0, 24, 21
        PAIR  6, 2, 23, 20
        PAIR  6, 4, 22, 19
        TIP   7, 25

; ---- the faces: from the front or the back?  (x1 - x0)(y2 - y0) < (x2 - x0)(y1 - y0),
; the products by their logarithms.  Then what the face puts on its three edges: its
; pen's bits as in a left pixel (front: kind 1-3; back: 4 if the kind is odd) and
; from the front 1 = outline (two such faces: none), 4 = the edge's direction.
; Every edge is between an odd and an even kind: the odd faces go first and store.
        macro FACE va, vb, vc, t, e0, s0, e1, s1, e2, s2
        ld    hl,G_XY + 2 * va
        ld    a,(G_XY + 2 * vb)
        sub   (hl)
        ld    b,a
        ld    a,(G_XY + 2 * vc)
        sub   (hl)
        ld    d,a
        inc   l
        ld    a,(G_XY + 2 * vb + 1)
        sub   (hl)
        ld    e,a
        ld    a,(G_XY + 2 * vc + 1)
        sub   (hl)
        ld    c,a
        ld    h,LOGS
        xor   b                   ; the first product's sign
        jp    p,.pp
        ld    a,d
        xor   e
        jp    p,.fr               ; - +
        ld    l,b
        ld    a,(hl)
        ld    l,c
        add   a,(hl)
        ld    l,d
        sub   (hl)
        ld    l,e
        jr    c,.bk
        cp    (hl)
        jr    z,.bk
        jr    nc,.fr
        jr    .bk
.pp:    ld    a,d
        xor   e
        jp    m,.bk               ; + -
        ld    l,d
        ld    a,(hl)
        ld    l,e
        add   a,(hl)
        ld    l,b
        sub   (hl)
        ld    l,c
        jr    c,.bk
        cp    (hl)
        jr    z,.bk
        jr    c,.bk
.fr:    ld    hl,G_EV + e0
        if t & 1
        ld    (hl),G_FQ - (t & 2 ^ 2) * 4 + s0
        ld    l,(G_EV + e1) & 255
        ld    (hl),G_FQ - (t & 2 ^ 2) * 4 + s1
        ld    l,(G_EV + e2) & 255
        ld    (hl),G_FQ - (t & 2 ^ 2) * 4 + s2
        jr    .no
.bk:    ld    a,G_BP
        ld    hl,G_EV + e0
        ld    (hl),a
        ld    l,(G_EV + e1) & 255
        ld    (hl),a
        ld    l,(G_EV + e2) & 255
        ld    (hl),a
.no:
        else
        ld    a,(hl)
        xor   G_FR + s0
        ld    (hl),a
        ld    l,(G_EV + e1) & 255
        ld    a,(hl)
        xor   G_FR + s1
        ld    (hl),a
        ld    l,(G_EV + e2) & 255
        ld    a,(hl)
        xor   G_FR + s2
        ld    (hl),a
.bk:
        endif
        endm
        FACES
        ret

g_ang:  ld    de,720              ; HL = 1/720ths of a turn, 0-7 turns -> A = 256ths
        ld    b,8
ga_1:   or    a
        sbc   hl,de
        jr    c,ga_2
        djnz  ga_1
ga_2:   add   hl,de
        ld    d,h                 ; * 256 / 720 = * 91 / 256
        ld    e,l
        add   hl,hl               ; 2
        add   hl,de               ; 3
        ld    b,h
        ld    c,l
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl               ; 48
        sbc   hl,bc               ; 45
        add   hl,hl               ; 90
        add   hl,de               ; 91
        ld    a,h
        ret
g_par:  defs  8
g_s:    defb  0
g_c:    defb  0
g_ss:   defb  0
g_cc:   defb  0
g_ax:   defs  3
g_u:    defs  3
g_d:    defs  18
g_shp:  incbin "glz_shp.bin"      ; per shape: 8 numbers, 8 - a, b
        display "glzcalc.asm: ",/D,$ - 0x4000," bytes"
        assert $ <= 0x8000
