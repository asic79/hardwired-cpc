; elastic.asm - the elastic vector spline (tools/hwelastic.py: the data, the model).
; An overlay: glenz.asm copies it to ELA_ORG at its end; the bobs' interrupt with its
; rules goes on, spl.asm's helpers too.
;
; Stored: how far the three points move a frame.  Live, every picture: 24 points of the
; closed cubic through them, the curve's left and right edge on every line, the shade
; (the same shape 2 pixels right and 1 line down, behind it), the triangle.  Mode 1.
; The curve in rows of two lines (solid and coarser rather than sharp and slower), the
; triangle in all lines.  Of a line only the bytes around its edges are written, those of the picture this
; screen had and the new ones; what it had is noted (elarows.inc).
;
; Lines 8-207 are one of two screens.  The others are there once (0x4000):
; the curve stays clear of the two rules (tools/hwelastic.py makes it smaller where the
; original's goes over them: drawn while they are shown they flickered); 208-215, which it
; crosses at its end, the frame's interrupt draws when it changes screens.
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_n.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "ela_n.inc"
        include "bub_n.inc"
GA_ROMS equ   0x81
S_CFG   equ   S_DRAW
S_ROMS  equ   S_V + 30
S_PAGE  equ   S_V + 31
LEAD    equ   5                   ; so many frames later a picture is seen
; the edges of a picture, 2 x 512 bytes: line y at + 510 - 2y, x in 1/64
E_L0    equ   0x9FF0              ; (each has 2 more bytes at its end)
E_R0    equ   0xA200
E_L1    equ   0x9800
E_R1    equ   0x9478
E_NSTK  equ   0x9570              ; a stack, under E_R1's edges (they take the upper half)
; variables
E_P     equ   0x9700              ; the three points
E_VX    equ   0x9710              ; 24 x 2 bytes, 0x9740: 24 y
E_VY    equ   0x9740
E_TOP   equ   0x9770              ; this picture's first line, the one after its last
E_BOT   equ   0x9772
E_NEW   equ   0x9774              ; for the interrupt: which edges, first line, line after the last
E_I     equ   0x977C              ; the data's frame that is in E_P
E_PTR   equ   0x977E
E_LB    equ   0x9780              ; which edges are being made: 0, 1
E_TPT   equ   0x9782              ; the text
E_X     equ   0x9480              ; the beginning's place
E_TAB   equ   0x9D00              ; parts of bytes: one page
E_PUSH  equ   0xB700              ; 259 bytes (the bobs' beginning was there)
E_FILL  equ   0xB820              ; 80 x LD (HL),A, INC HL, then RET
E_TR    equ   0x9C20              ; the triangles' sides (T_SIDE bytes each): 0xC000's, 0x0000's
T_SIDE  equ   8                   ; x, first line, slope, lines, a mark
T_ALL   equ   3 * T_SIDE + 1      ; and how many there are: 0, 3
E_LST   equ   0x9C60              ; the bytes that have a triangle: the lists' ends, beginnings
E_LT0   equ   0x6800              ; 0xC000's, 704 at most, growing down
E_LT1   equ   0x7000              ; 0x0000's
E_LT2   equ   0x7800              ; the other lines'

        org   ELA_ORG
        ld    hl,ela_x - ELA_ORG + 0xC000
        ld    de,E_X              ; the beginning runs in an edges' buffer
        ld    bc,ela_xe - E_X
        ldir
        jp    ela

; ---- the interrupt's end, line 255: as in glenz.asm
e_out:  ld    sp,(G_ISP)
        pop   af
        ei
        ret
e_fr:   pop   hl
        pop   bc
ef_s:   ld    sp,G_ISTK
        push  bc
        push  hl
        ld    hl,(G_ISP)
        push  hl
        push  de
        push  ix
        push  iy
        exx
        push  bc
        push  de
        push  hl
        exx
        ex    af,af'
        push  af
        xor   a                   ; the kernel's world: both ROMs (mus_go is in one), no bank (ef_0)
        ld    (B_ROM),a
        ld    a,GA_ROMS
        ld    (B_MODE),a
        ld    bc,GA_PORT
        out   (c),a
        call  mus_go              ; first of all: at the same line in every frame
        ld    hl,(G_T)
        inc   hl
        ld    (G_T),hl
        ld    a,(S_RDY)
        push  af                  ; 1: a new picture is shown from now on
        or    a
        jr    z,ef_0
        ld    a,(S_SCR)
        dec   a
        and   0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        xor   a
        ld    (S_RDY),a
ef_0:   call  bank_out
        ei
        call  mus_build
        call  up_step
        call  next_f
        ld    a,(S_PAGE)
        call  map_page
        ld    a,(S_CFG)
        call  bank_in
        pop   af
        or    a
        jr    z,ef_2
        ld    hl,E_NSTK           ; lines 208-215 can take until after the next line 255:
        ld    (ef_s + 1),hl       ; that interrupt has a stack of its own
        call  e_other
        ld    hl,G_ISTK
        ld    (ef_s + 1),hl
ef_2:   ld    a,(S_ROMS)
        or    a
        call  nz,b_rom
ef_3:   pop   af
        ex    af,af'
        exx
        pop   hl
        pop   de
        pop   bc
        exx
        pop   iy
        pop   ix
        pop   de
        di
        pop   hl
        ld    (G_ISP),hl
        pop   hl
        pop   bc
        jp    e_out

        assert $ <= ELA_ORG + BUB_K
el_1:   halt
        ld    hl,(G_T)
        ld    de,LEAD - ELA_T
        add   hl,de
        bit   7,h
        jr    nz,el_1

; ---- a picture: for the frame it will be shown in
el_go:  ld    hl,(G_T)
        ld    a,(S_RDY)           ; (one more while the one before waits)
        add   a,LEAD
        ld    e,a
        ld    d,0
        add   hl,de
        push  hl
        ld    de,ELA_END
        or    a
        sbc   hl,de
        pop   hl
        jp    nc,el_end
        push  hl
        call  e_text
        pop   hl
        push  hl
        pop   hl
        push  hl
        ld    de,ELA_T            ; the points go on to this frame
        or    a
        sbc   hl,de
        ld    de,(E_I)
        ld    (E_I),hl
        or    a
        sbc   hl,de
        ld    a,l
        or    a
        jr    z,el_5
        ld    hl,(E_PTR)
el_3:   push  af
        ld    ix,E_P
        ld    b,6
el_4:   ld    a,(hl)
        inc   hl
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        ld    a,(ix + 0)
        add   a,e
        ld    (ix + 0),a
        ld    a,(ix + 1)
        adc   a,d
        ld    (ix + 1),a
        inc   ix
        inc   ix
        djnz  el_4
        pop   af
        dec   a
        jr    nz,el_3
        ld    (E_PTR),hl
el_5:   pop   hl
        ld    de,ELA_TRI
        or    a
        sbc   hl,de
        sbc   a,a
        inc   a
        ld    (e_tri + 1),a       ; 1: with the triangle
        call  nz,e_few
        ld    a,(E_LB)
        xor   1
        ld    (E_LB),a
        call  e_edges
el_6:   ld    a,(S_RDY)           ; the other screen is free now
        or    a
        jr    nz,el_6
        ld    a,(E_LB)            ; for e_rows, here and in the interrupt
        ld    (E_NEW),a
        ld    hl,(E_TOP)
        ld    (E_NEW + 1),hl
        ld    hl,(E_BOT)
        ld    (E_NEW + 3),hl
        ld    a,(S_SCR)
        xor   1
        ld    (S_SCR),a
        ld    a,0x0C              ; no ROMs: the triangle reads the screen
        ld    (S_ROMS),a
        call  b_rom
        ld    a,(S_SCR)
        dec   a
        and   0xC0
        ld    d,a
        ld    e,0
        ld    hl,E_OLD
        ld    bc,S_U0
        ld    ix,E_LST
        ld    iy,E_TR
        jr    nz,el_7
        ld    hl,E_OLD + 4
        ld    b,S_U1 >> 8
        ld    ix,E_LST + 4
        ld    iy,E_TR + T_ALL
el_7:   ld    (W_BASE),de
        push  iy
        push  ix
        push  hl
        push  bc
        call  t_erase
        pop   af
        pop   hl
        call  e_with
        ld    hl,4                ; rows: lines 8-207
        ld    (W_A),hl
        ld    a,l
        ld    (W_L0),a
        ld    l,104
        ld    (W_B),hl
        call  e_rows
        pop   ix
        pop   iy
e_tri:  ld    a,0
        ld    (iy + T_ALL - 1),a
        or    a
        jr    z,el_8
        push  ix
        push  iy
        push  iy
        pop   ix
        call  t_sides
        pop   iy
        pop   ix
        ld    de,(W_BASE)
        ld    bc,8 * 256 + 208    ; lines B up to C
        call  t_draw
el_8:   xor   a
        ld    (S_ROMS),a
        call  b_rom
        ld    a,1
        ld    (S_RDY),a
        jp    el_go
el_end: ld    a,(S_RDY)           ; the next part takes over.  It is copied over this one: all
        or    a                   ; but the interrupt's code, which goes on until bubbles.asm
        jr    nz,el_end           ; puts its own there
        ld    hl,el_11
        ld    de,E_X
        ld    bc,el_12 - el_11
        ldir
        jp    E_X
el_11:  ld    hl,BUB_AT + BUB_K
        ld    de,BUB_ORG + BUB_K
        ld    bc,BUB_N - BUB_K
        ldir
        ld    hl,BUB_AT
        ld    de,BUB_TMP
        ld    bc,BUB_K
        ldir
        jp    BUB_ORG + BUB_N - 3
el_12:

; ---- the text: records time, how many, then line, address, bytes (0x80: clear), data
e_text: ex    de,hl
        ld    hl,(E_TPT)
        ld    a,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        ld    c,a                 ; BC its time, DE now
        ld    a,e
        sub   c
        ld    a,d
        sbc   a,b
        ret   c
        push  de
        ld    e,(hl)              ; where it goes
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    a,(hl)              ; bytes a line
        inc   hl
        ld    b,8
et_1:   push  bc
        push  de
        ld    c,a
        ld    b,0
        bit   7,c
        jr    nz,et_3
        ldir
et_2:   pop   de
        ex    de,hl
        ld    bc,0x800
        add   hl,bc
        bit   7,h
        jr    z,et_4
        ld    bc,0xC050
        add   hl,bc
et_4:   ex    de,hl
        pop   bc
        djnz  et_1
        ld    (E_TPT),hl
        pop   hl
        jr    e_text
et_3:   push  af
        and   0x7F
        ld    b,a
        xor   a
et_5:   ld    (de),a
        inc   de
        djnz  et_5
        pop   af
        jr    et_2

; ---- the lines that are there once, for the picture just shown (in the interrupt): only
; 208-215, when the curve leaves at the end; it never reaches the rules
e_other:
        ld    hl,(E_NEW + 3)      ; only lines 208-215; usually nothing there, nothing to come
        ld    de,104
        or    a
        sbc   hl,de
        jr    nc,eo_2
        ld    hl,(E_OLD + 10)
        sbc   hl,de
        ret   m
        ld    a,h                 ; (1000: nothing at all)
        cp    2
        ret   nc
eo_2:   ld    ix,E_LST + 8
        call  t_erase
        call  eo_w
        ld    de,108
        call  eo_t
        ld    a,(S_SCR)           ; the triangle of the screen shown now
        xor   1
        ld    iy,E_TR
        jr    nz,eo_3
        ld    iy,E_TR + T_ALL
eo_3:   ld    a,(iy + T_ALL - 1)
        or    a
        ret   z
        ld    ix,E_LST + 8
        ld    de,0x4000
        ld    bc,208 * 256 + 216
        jp    t_draw
eo_u:   ld    (W_A),hl
        ld    (W_B),de
        jp    e_rows
eo_t:   ld    hl,0x4000
        ld    a,104
        call  eo_v
        ld    l,a
        jr    eo_u
eo_v:   ld    (W_BASE),hl
        ld    (W_L0),a
        ld    hl,0
        ret
eo_w:   ld    a,S_U2 >> 8
        ld    hl,E_OLD + 8
        jp    e_with

        include "elarows.inc"
        include "elaedge.inc"
        assert $ <= 0xB690
ela_x:
; ---- the beginning, only once
        disp  E_X
ela:    ld    hl,E_P
        ld    de,E_P + 1
        ld    bc,0x8F
        ld    (hl),0
        ldir
        halt
        di
        ld    hl,e_out
        ld    (bi_fr - 2),hl
        ld    hl,e_fr
        ld    (bi_hk + 1),hl
        ei
        ld    a,0x81              ; mode 1, the field's inks
        ld    (bi_md + 1),a
        ld    hl,e_inks
        ld    de,B_F
        ld    bc,8
        ldir
        ld    hl,e_lst            ; nothing drawn yet
        ld    de,E_LST
        ld    bc,12
        ldir
        ld    hl,1000
        ld    (E_OLD),hl
        ld    (E_OLD + 2),hl
        ld    (E_OLD + 4),hl
        ld    (E_OLD + 6),hl
        ld    (E_OLD + 8),hl
        ld    (E_OLD + 10),hl
        xor   a
        ld    (E_TR + T_ALL - 1),a
        ld    (E_TR + 2 * T_ALL - 1),a
        ld    hl,ELA_P0           ; the points of the first picture
        ld    de,E_P
        ld    bc,12
        ldir
        ld    (E_PTR),hl
        ld    hl,ELA_TXT
        ld    (E_TPT),hl
        ld    a,(S_SCR)           ; (the last one shown; the other is drawn on)
        xor   1
        ld    (S_SCR),a
        ld    a,0xC0              ; the RAM as it is, no ASIC page
        call  s_in
        ld    hl,ela_t            ; parts of bytes (tools/hwelastic.py)
        ld    de,E_TAB
        ld    bc,256
        ldir
        ld    de,T_L              ; and by an edge's low byte
el_02:  ld    a,e
        and   0xC0
        ld    c,a
        ld    b,E_TAB >> 8
        ld    a,(bc)
        ld    (de),a
        inc   d
        inc   c
        ld    a,(bc)
        ld    (de),a
        inc   d
        inc   c
        ld    a,(bc)
        ld    (de),a
        ld    d,T_L >> 8
        inc   e
        jr    nz,el_02
        ld    hl,E_PUSH
        ld    b,128
el_01:  ld    (hl),0xE5           ; PUSH HL, ADD HL,BC
        inc   hl
        ld    (hl),0x09
        inc   hl
        djnz  el_01
        ld    (hl),0xC3
        inc   hl
        ld    (hl),ec_s & 255
        inc   hl
        ld    (hl),ec_s >> 8
        ld    hl,E_FILL
        ld    b,80
el_03:  ld    (hl),0x77
        inc   hl
        ld    (hl),0x23
        inc   hl
        djnz  el_03
        ld    (hl),0xC9
        jp    el_1
e_lst:  defw  E_LT0,E_LT0,E_LT1,E_LT1,E_LT2,E_LT2
e_inks: incbin "ela_inks.bin"
ela_t:  incbin "ela_tab.bin"
ela_xe:
        assert $ <= 0x9700
        ent
        assert $ - ELA_ORG <= ELA_ALL
        display "elastic.asm: ",/D,$ - ELA_ORG," of ",/D,ELA_ALL," bytes"
