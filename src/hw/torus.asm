; torus.asm - the dot torus (tools/hwtorus.py: the numbers, the model).  In the twist
; scroller's page, behind its data; twist.asm jumps here when its captions' field is empty.
; No 3D: a dot is one entry of a curve x and one of a curve y, sums of two sines, made here.
; A picture every second frame: the oldest bitplane's dots are wiped, the new ones set, the
; inks change places; so the last four pictures are on, each darker than the next.
; While dots are drawn SP is in the curve y: what an interrupt spoils there comes back from
; a second copy (q_out).
;   0x0000 RAM   the curve x: byte in the row, 0xAA / 0x55; TOR_K sets one after the other
;   bank 0xC6    the curve y: addresses; + 0x2000 the copy
;   Q_IORG       the interrupt's part; Q_ORG the drawing; Q_SIN .. the sines (the beginning)
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_n.inc"
        include "twi_s.inc"
        include "tor_n.inc"
        include "cub_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
PAL     equ   ASIC_PAL
Q_IORG  equ   0x9C60              ; .. 0x9D7F
Q_ORG   equ   0xA000
Q_SIN   equ   0xAC00              ; four sines, then a line's address: low, high
Q_LIN   equ   Q_SIN + 0x400
QY      equ   0x4008
YBANK   equ   0xC6
BLANK   equ   0x1140              ; 17 empty rows of characters behind the captions (twist.asm cleared them)
BL_N    equ   17
FIELD   equ   0x3000
ROMOFF  equ   0x0C
Q_LEN   equ   31                  ; the longest list of events

        org   TOR_ORG
        xor   a                   ; the interrupt does the unpacking, the captions
        ld    (W_FG),a
        ld    (W_PN),a
        ld    hl,qi_i
        ld    de,Q_IORG
        ld    bc,qi_e - Q_IORG
        ldir
        di
        ld    hl,q_first
        ld    (wf_nc),hl
        ld    a,1
        ld    (W_SW),a
        ld    a,0xC3
        ld    (w_out),a
        ld    hl,q_out
        ld    (w_out + 1),hl
        ei
qi_1:   halt
        ld    a,(Q_RDY)
        or    a
        jr    nz,qi_1
        ld    hl,qr_i
        ld    de,Q_ORG
        ld    bc,qr_e - Q_ORG
        ldir
        ld    hl,TOR_DAT
        ld    de,Q_SIN
        ld    bc,0x400
        ldir
        ld    de,q_inks
        ld    bc,128 + TOR_NI + TOR_NO
        ldir
        ld    de,0xC000 + TOR_ROWS * 80
        ld    c,0                 ; a line's address
qi_2:   ld    h,Q_LIN >> 8
        ld    l,c
        ld    (hl),e
        inc   h
        ld    (hl),d
        ld    a,d
        add   a,8
        ld    d,a
        jr    nc,qi_3
        ld    hl,0xC050
        add   hl,de
        ex    de,hl
qi_3:   inc   c
        jr    nz,qi_2
        ld    a,YBANK
        ld    (S_CFG),a
        call  bank_in
        ld    a,0x04              ; the lower ROM out: SP will be in the curve x
        ld    (W_ROM),a
        call  b_rom
        ld    ix,q_gen
        ld    b,2 * TOR_K
qi_4:   push  bc
        push  ix
        call  gen
        pop   ix
        ld    bc,14
        add   ix,bc
        pop   bc
        djnz  qi_4
        ld    hl,QY - 8
        ld    de,QY - 8 + 0x2000
        ld    a,TOR_K * TOR_NY * 2 / 32 + 1
qi_5:
        dup   32
        ldi
        edup
        dec   a
        jp    nz,qi_5
        jp    q_main

; ---- a curve's set, the last entry first: written by PUSH (an interrupt spoils only what is not written yet).
; IX: behind its end, how many (low byte; high byte + 1 if low is not 0), two phases, two steps, page, kind
gen:    ld    (q_sp),sp
        ld    e,(ix + 4)
        ld    d,(ix + 5)
        ld    c,(ix + 8)
        ld    b,(ix + 9)
        ld    h,(ix + 12)
        exx
        ld    e,(ix + 6)
        ld    d,(ix + 7)
        ld    c,(ix + 10)
        ld    b,(ix + 11)
        ld    l,(ix + 2)
        ld    h,(ix + 3)
        push  hl
        pop   iy
        ld    l,(ix + 0)
        ld    h,(ix + 1)
        ld    a,(ix + 13)
        ld    sp,hl
        or    a
        jr    nz,gen_y
        ld    h,(Q_SIN >> 8) + 1
        exx
gx_1:   ld    l,d
        ld    a,(hl)
        ex    de,hl
        add   hl,bc
        ex    de,hl
        exx
        ld    l,d
        add   a,(hl)
        ex    de,hl
        add   hl,bc
        ex    de,hl
        srl   a
        ld    l,a
        sbc   a,a
        xor   0xAA                ; an even pixel: 0xAA, an odd one: 0x55
        ld    h,a
        push  hl
        ld    h,(Q_SIN >> 8) + 1
        exx
        dec   iyl
        jp    nz,gx_1
        dec   iyh
        jp    nz,gx_1
        ld    sp,(q_sp)
        ret
gen_y:  ld    h,(Q_SIN >> 8) + 3
        exx
gy_1:   ld    l,d
        ld    a,(hl)
        ex    de,hl
        add   hl,bc
        ex    de,hl
        exx
        ld    l,d
        add   a,(hl)
        ex    de,hl
        add   hl,bc
        ex    de,hl
        ld    l,a
        ld    h,Q_LIN >> 8
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        push  hl
        ld    h,(Q_SIN >> 8) + 3
        exx
        dec   iyl
        jp    nz,gy_1
        dec   iyh
        jp    nz,gy_1
        ld    sp,(q_sp)
        ret

QG_N = 0
q_gen:
        dup   TOR_K
QG_L = QG_N + TOR_K * (TOR_NX - 1)
        defw  (QG_N + 1) * TOR_NX * 2,TOR_NX + 255 & 0xFF00 | TOR_NX & 255
        defw  QG_L * TOR_S1 & 0xFFFF,QG_L * TOR_SX & 0xFFFF,-TOR_K * TOR_S1 & 0xFFFF,-TOR_K * TOR_SX & 0xFFFF
        defb  Q_SIN >> 8,0
QG_N = QG_N + 1
        edup
QG_N = 0
        dup   TOR_K
QG_L = QG_N + TOR_K * (TOR_NY - 1)
        defw  QY + (QG_N + 1) * TOR_NY * 2,TOR_NY + 255 & 0xFF00 | TOR_NY & 255
        defw  QG_L * TOR_S1 & 0xFFFF,QG_L * TOR_SY & 0xFFFF,-TOR_K * TOR_S1 & 0xFFFF,-TOR_K * TOR_SY & 0xFFFF
        defb  (Q_SIN >> 8) + 2,1
QG_N = QG_N + 1
        edup

; ---- once, line 255: the lines' own addresses end (twist.asm's fld), an empty field
q_first:
        ld    a,0xE1
        ld    (bi_bo + 6),a
        ld    hl,0x18 | (bi_out - bi_bo - 9 & 0xFF) << 8
        ld    (bi_bo + 7),hl
        ld    hl,ASIC_SPR + 4     ; the statue is in the field's blue by now, but still in front
qf_1:   ld    (hl),0
        ld    a,l
        add   a,8
        ld    l,a
        jp    p,qf_1
        ld    hl,q_sw
        ld    (wf_nc),hl
        jp    q_sw
q_blue: dup   16
        defw  0x0014
        edup
q_empty:
        defb  2,0,0,0,0,10
        defb  1,7 + 8 * BL_N,BLANK >> 8,BLANK & 255,0,9 + 8 * BL_N
q_tail: defb  1,207,0x10,0,0,214
        defb  4,216,0x10,80,0,255
        defb  0
q_emptye:

qi_i:   disp  Q_IORG
Q_RDY:  defb  1                   ; 1: a picture is ready (at first: none, q_empty)
Q_LST:  defw  q_empty             ; its events
Q_TT:   defw  0                   ; when it is due
Q_TOP:  defw  BLANK               ; the field's first address
Q_NTOP: defw  BLANK               ; .. the next picture's
Q_INK:  defw  q_blue
Q_LATE: defb  0
Q_AF:   defw  0
; ---- every frame, line 255
q_sw:   ld    a,(Q_RDY)
        or    a
        jr    z,qs_1
        ld    de,(Q_TT)
        ld    hl,(G_T)
        or    a
        sbc   hl,de
        jr    c,qs_1
        xor   a
        ld    (Q_RDY),a
        ld    hl,(Q_NTOP)
        ld    (Q_TOP),hl
        ld    hl,(Q_LST)
        ld    de,E_BUF + 2
        ld    bc,Q_LEN
        ldir
        ld    hl,(Q_INK)
        ld    de,B_F
        ld    c,8
        ldir
        ld    de,PAL + 8
        ld    c,24
        ldir
qs_1:   ld    hl,(Q_TOP)
        ld    a,h
        ld    (ASIC_SSA),a
        ld    a,l
        ld    (ASIC_SSA + 1),a
        ret
; ---- an interrupt's end: AF and the return address were pushed where SP was
q_out:  ld    a,(G_ISP + 1)
        sub   QY >> 8
        cp    0x20
        jr    c,qo_1
        ld    sp,(G_ISP)
        pop   af
        ei
        ret
qo_1:   push  hl                  ; .. in the curve: four bytes to put back
        push  de
        push  bc
        ld    hl,(G_ISP)
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ld    (Q_AF),de
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ld    (qo_pc + 1),de
        ld    d,h
        ld    e,l
        inc   de
        ld    (qo_sp + 1),de
        dec   de
        set   5,h
        ldd
        ldd
        ldd
        ldd
        pop   bc
        pop   de
        pop   hl
        ld    sp,Q_AF
        pop   af
qo_sp:  ld    sp,0
        ei
qo_pc:  jp    0
qi_e:
        assert $ <= 0x9D80
        ent

qr_i:   disp  Q_ORG
q_main: ld    hl,Q_NEW
        ld    (Q_LST),hl
        ld    (q_sp),sp
        ld    a,ROMOFF
        ld    (W_ROM),a
        call  b_rom
        ld    hl,0xC000
        xor   a
qm_1:
        dup   16
        ld    (hl),a
        inc   l
        edup
        jr    nz,qm_1
        inc   h
        jr    nz,qm_1
q_go:   ld    a,(Q_RDY)
        or    a
        jr    nz,q_go
        ld    hl,(Q_T)            ; the next picture's time; if it has passed: a later one
        ld    de,(G_T)
        or    a
        sbc   hl,de
        add   hl,de
        jr    z,qg_l
        jr    nc,qg_1
qg_l:   ex    de,hl
        set   0,l
        inc   hl
        ld    a,(Q_LATE)
        inc   a
        ld    (Q_LATE),a
qg_1:   ld    de,-TOR_END - 1
        add   hl,de
        jp    c,q_end
        sbc   hl,de
        ld    (Q_TT),hl
        push  hl
        call  q_list
        pop   hl
        ld    de,-TOR_TB
        add   hl,de               ; n
        ld    a,(q_u)             ; its plane
        ld    c,a
        inc   a
        and   3
        ld    (q_u),a
        ld    b,0
        push  hl
        ld    hl,q_pl
        add   hl,bc
        ld    a,(hl)
        ld    ixh,a
        pop   hl
        push  hl
        ld    a,l                 ; (which dots: by the time, a late picture changes nothing)
        rrca
        and   3
        ld    e,a
        ld    d,b
        ld    hl,q_ord
        add   hl,de
        ld    e,(hl)
        ld    a,c
        add   a,a
        add   a,a
        ld    c,a
        ld    hl,q_ring
        add   hl,bc
        ld    (q_rp),hl
        add   a,a
        add   a,a
        add   a,a
        ld    c,a
        ld    hl,q_inks
        add   hl,bc
        ld    (Q_INK),hl
        pop   hl
        ld    b,h
        ld    c,l
        add   hl,de               ; the first dot's x is this entry
        ld    a,l                 ; (in steps of 16 of the set)
        and   0xC3
        ld    l,a
        push  hl
        add   hl,bc               ; .. its y this one
        ld    bc,q_y0
        call  q_adr
        ld    (q_ny),hl
        pop   hl
        ld    bc,q_x0
        call  q_adr
        ld    (q_nx),hl
; ---- the plane's old dots
        ld    hl,(q_rp)
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    a,(hl)
        inc   hl
        ld    h,(hl)
        ld    l,a
        ld    a,h
        or    a
        jp    z,qw_9
        ld    a,ixh
        cpl
        ld    ixh,a
        ld    ixl,TOR_N / 16
        ld    b,0
        ld    sp,hl
qw_1:
        dup   15
        pop   hl
        ld    a,(de)
        inc   e
        inc   e
        ld    c,a
        add   hl,bc
        ld    a,(hl)
        and   ixh
        ld    (hl),a
        edup
        pop   hl
        ld    a,(de)
        inc   e
        inc   de
        ld    c,a
        add   hl,bc
        ld    a,(hl)
        and   ixh
        ld    (hl),a
        dec   ixl
        jp    nz,qw_1
        ld    a,ixh
        cpl
        ld    ixh,a
qw_9:   ld    sp,(q_sp)
; ---- the new ones
        ld    hl,(q_rp)
        ld    de,(q_nx)
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        ld    bc,(q_ny)
        ld    (hl),c
        inc   hl
        ld    (hl),b
        ld    ixl,TOR_N / 16
        ld    h,b
        ld    l,c
        ld    b,0
        ld    sp,hl
qp_1:
        dup   15
        pop   hl
        ld    a,(de)
        inc   e
        ld    c,a
        add   hl,bc
        ld    a,(de)
        inc   e
        and   ixh
        or    (hl)
        ld    (hl),a
        edup
        pop   hl
        ld    a,(de)
        inc   e
        ld    c,a
        add   hl,bc
        ld    a,(de)
        inc   de
        and   ixh
        or    (hl)
        ld    (hl),a
        dec   ixl
        jp    nz,qp_1
        ld    sp,(q_sp)
        ld    hl,(Q_TT)
        inc   hl
        inc   hl
        ld    (Q_T),hl
        ld    a,1
        ld    (Q_RDY),a
        jp    q_go
q_end:  xor   a                   ; the end: the kernel's world again, an empty field
        ld    (W_ROM),a
        call  b_rom
        xor   a
        ld    (S_CFG),a
        call  bank_out
        ld    a,CUB_PAGE          ; the next part: cube.asm
        ld    (S_PAGE),a
        call  map_page
        jp    0xC000

; ---- HL = an entry, BC = where the sets begin -> HL = its address
q_adr:  ld    a,l
        and   TOR_K - 1
        add   a,a
        add   a,c
        ld    c,a
        ld    a,(bc)
        srl   h
        rr    l
        res   0,l
        add   a,l
        ld    l,a
        inc   c
        ld    a,(bc)
        adc   a,h
        ld    h,a
        ret
; ---- the display of time HL: the field's first address, the splits
q_list: ld    de,-TOR_OUT
        add   hl,de
        ld    de,q_outs
        jr    c,ql_1
        ld    de,TOR_OUT - TOR_IN
        add   hl,de
        ld    a,l
        srl   a
        ld    de,q_ins
        inc   h
        dec   h
        jr    nz,ql_0
        cp    TOR_NI
        jr    c,ql_2
ql_0:   xor   a
        jr    ql_3
ql_1:   ld    a,l
        srl   a
ql_2:   ld    l,a
        ld    h,0
        add   hl,de
        ld    a,(hl)
ql_3:   ld    de,Q_NEW + 6
        ld    c,a
        or    a
        ld    hl,FIELD
        jr    z,ql_8
        jp    m,ql_5
        cp    BL_N + 1            ; so many empty rows, then its first
        jr    c,ql_4
        ld    a,BL_N
        ld    hl,BLANK
        call  ql_ev
ql_4:   ld    a,c
        cp    25
        ld    hl,FIELD
        call  c,ql_ev
        ld    hl,BLANK
        jr    ql_8
ql_5:   add   a,25                ; its first rows are gone, below it: empty ones
        ld    b,a
        ld    hl,BLANK
        call  ql_ev
        ld    a,b
        add   a,BL_N
        cp    25
        call  c,ql_ev
        ld    a,c                 ; FIELD + 40 rows
        neg
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    b,h
        ld    c,l
        add   hl,hl
        add   hl,hl
        add   hl,bc
        ld    bc,FIELD
        add   hl,bc
ql_8:   ld    (Q_NTOP),hl
        ld    hl,q_tl
        ld    bc,13
        ldir
        ret
ql_ev:  add   a,a                 ; from row A on: address HL
        add   a,a
        add   a,a
        add   a,7
        ex    de,hl
        ld    (hl),1
        inc   hl
        ld    (hl),a
        inc   hl
        ld    (hl),d
        inc   hl
        ld    (hl),e
        inc   hl
        ld    (hl),0
        inc   hl
        add   a,2
        ld    (hl),a
        inc   hl
        ex    de,hl
        ret
q_tl:   defb  1,207,0x10,0,0,214
        defb  4,216,0x10,80,0,255
        defb  0
Q_NEW:  defb  2,0,0,0,0,10
        defs  Q_LEN - 6,0
Q_T:    defw  TOR_IN
q_sp:   defw  0
q_rp:   defw  0
q_u:    defb  TOR_U0
q_nx:   defw  0
q_ny:   defw  0
q_ring: defs  16,0
q_pl:   defb  TOR_P0,TOR_P1,TOR_P2,TOR_P3
q_ord:  defb  TOR_O0,TOR_O1,TOR_O2,TOR_O3
        align 16
q_x0:   defw  0,TOR_NX * 2,TOR_NX * 4,TOR_NX * 6
q_y0:   defw  QY,QY + TOR_NY * 2,QY + TOR_NY * 4,QY + TOR_NY * 6
q_inks: ent
qr_e    equ   q_inks
q_ins   equ   q_inks + 128
q_outs  equ   q_ins + TOR_NI
        assert q_outs + TOR_NO <= Q_SIN
        assert QY + TOR_K * TOR_NY * 2 <= 0x6000
        assert TOR_NX % 16 = 0
        assert TOR_K = 4 && TOR_N % 16 = 0
TOR_DAT: incbin "tor_d.bin"
        assert $ > TOR_ORG
        display "torus.asm: ",/D,$ - TOR_ORG," bytes"
