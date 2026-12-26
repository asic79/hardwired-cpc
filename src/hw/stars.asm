; stars.asm - page 74: the stars (tools/hwstars.py: the numbers, a model).  A: 50 go sideways, 50 Hz; B: the camera turns and
; moves back, 25 Hz, they are in a box.  Mode 1, two screens: lines 0-199 at 0x0000 / 0xC000, 200-255 at 0x40F0 / 0x4320
; (0x4050, 0x40A0: the white rules' rows, while there are rules).  What is wiped: byte by byte, from lists.
; C: after a white flash 177 others, 25 Hz, their code in RAM; raster interrupts darken them from below.
; B's stars are reckoned while A is on, in what its frames leave: 150 bytes a picture into bank 6 (0x4000 while A is on).
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "sta_n.inc"
        include "val_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
X_RAM   equ   0xBC00              ; .. 0xBF7F
X_SP0   equ   0x9DFE
T_YA    equ   0x8C                ; a line's address, high, low: screen 0
T_XB    equ   0x8E                ; x -> its byte, its bits
; in bank 6 (no stack may be there: the raster interrupts map the ASIC at 0x4000)
X_POS   equ   0x4000              ; B's pictures: 50 x address, bits
T_SQ    equ   0x70                ; n * n / 4: 512 low, + 0x800: 512 high
T_REC   equ   0x72                ; 512 reciprocals, + 0x800: how far down
X_BS    equ   0x7400
X_CO    equ   0x74C0
        assert X_POS + STA_B * STA_N * 3 <= 0x7000
X_EN    equ   0x6E00              ; the new lines' wiping list (in the gap behind the screens' rows)
X_PL    equ   0x9C60              ; a picture's stars, to be drawn
T_YB    equ   0xAF                ; as T_YA, screen 1
T_SUM   equ   0xA0                ; three pages: X, Y, distance: what a place, a level of y, of z add
T_STA   equ   0xB1                ; A's stars
; part C: tables where T_XB and the lines' drawing code were, its code
T_S     equ   0x8E                ; n * n / 1024, 512 of them
T_F     equ   0xAC                ; n * n / 256, 512 of them, the low bytes
T_R     equ   0xA3                ; depth / 8 -> the reciprocal, the shade's bits
T_XP    equ   0xA5                ; how far left of the middle -> byte, bits; T_XN: right
T_XN    equ   0xA7
; the valley comes up while C goes on: a row of its picture, where the lines' wiping code was
X_VB    equ   0xA900
X_VD    equ   0xAE00              ; stars that are off: lines 200-255, when the valley needs their RAM
X_VRW   equ   0xC002              ; page 75: the rows' addresses
T_REC3  equ   0xA0                ; the stars: depth, y, x, -; those on the left first
X_KRN   equ   0xB100
X_LA    equ   0x9DA0              ; the stars on the screens: the one that is drawn on first, the other
X_LB    equ   0x9700
X_LIN   equ   0xA300              ; the lines' code
X_L0    equ   0x9600              ; the stars on screen 0, 1: addresses, PUSHed from here down
X_L1    equ   0x9700
X_DL    equ   0x9B40              ; the lines to draw, those on screen 0, 1
X_E0    equ   0x9BA0
X_E1    equ   0x9C00

        org   0xC000
        ld    sp,X_SP0
        xor   a
        ld    (W_ROM),a
        call  b_rom
        di                        ; the frames are ours at once: nothing happens in them yet
        ld    hl,xr_i
        ld    de,X_RAM
        ld    bc,xr_e - X_RAM
        ldir
        ld    a,STA_PAGE
        ld    (S_PAGE),a
        ld    (wf_pg),a
        ld    hl,x_sw
        ld    (wf_nc),hl
        ld    hl,xx_r
        ld    (wf_wc),hl
        ld    hl,x_out
        ld    (w_out + 1),hl
        ei
        ld    a,0xC0
        ld    (S_CFG),a
        call  bank_in
        ld    hl,0x0000           ; (all inks are the field's)
        call  xi_z
        ld    hl,0xC000
        call  xi_z
        ld    hl,X_STR
        ld    (hl),0x30
        dec   hl
        ld    (hl),1              ; X_NEW
        ld    hl,0x4000 + 240     ; 0x4000: not the rules' rows
xi_1:   ld    bc,0x8C00 + 0       ; 1120 bytes: both screens' lower rows
xi_1a:  dup   8
        ld    (hl),c
        inc   hl
        edup
        djnz  xi_1a
        ld    bc,2048 - 1120
        add   hl,bc
        bit   7,h
        jr    z,xi_1
        ld    hl,x_t1             ; the tables: lines, x
        ld    de,T_YA << 8
        call  s_unz
        ld    hl,x_sta
        ld    de,T_STA << 8
        ld    bc,STA_N * 8
        ldir
        ld    hl,x_tb
        ld    de,T_YB << 8
        call  s_unz
        ld    a,0xC6
        ld    (S_CFG),a
        call  bank_in
        ld    hl,x_t2             ; squares, reciprocals: by way of the lines' code's place
        ld    de,X_LIN
        call  s_unz
        ld    hl,X_LIN
        ld    de,T_SQ << 8
        call  xi_2
        ld    de,(T_SQ + 8) << 8
        call  xi_2
        ld    hl,x_bs
        ld    de,X_BS
        ld    bc,STA_N * 3
        ldir
        ld    hl,x_lz
        ld    de,X_LIN
        call  s_unz

        jr    x_main
xi_2:   ld    bc,0x400
        ldir
        ret

; ---- picture after picture
x_main: ld    a,(X_Q)             ; until the last one is on: B's stars
        or    a
        jr    z,xm_0
        call  xc_work
xm_w:   jr    x_main
xm_0:
        ld    hl,(X_TT)
        ld    de,-STA_TURN
        add   hl,de
        jr    c,xm_1
        call  xa_pic
        ld    hl,X_Q
        inc   (hl)
        jr    x_main
xm_1:   ld    hl,(X_TT)
        ld    de,-STA_END
        add   hl,de
        jr    c,x_end
        ld    a,(X_FST)           ; the first: they are all there, surely
        or    a
        jr    nz,xm_3
        inc   a
        ld    (X_FST),a
xm_2:   call  xc_work
        jr    nz,xm_2
xm_3:   ld    a,0xC6              ; its stars
        ld    (S_CFG),a
        call  bank_in
        ld    hl,(X_PP)
        ld    de,X_PL
        ld    bc,STA_N * 3
        ldir
        ld    (X_PP),hl
        ld    a,0xC0
        ld    (S_CFG),a
        call  bank_in
        call  xb_lin
        call  xb_pic
        ld    hl,X_Q
        inc   (hl)
        jr    x_main
x_end:  ld    hl,STA_C            ; C: the next picture is the flash's
        ld    (X_TT),hl
        ld    hl,x_ts
        ld    de,T_S << 8
        call  s_unz
        ld    hl,x_tz
        ld    de,T_R << 8
        call  s_unz
        ld    hl,x_tp
        ld    de,T_XP << 8
        call  s_unz
        ld    hl,x_tn
        ld    de,T_XN << 8
        call  s_unz
        ld    hl,x_fld
        ld    de,T_REC3 << 8
        ld    bc,(STA_POS + STA_NEG) * 4
        ldir
        ld    hl,xk_i
        ld    de,X_KRN
        ld    bc,xk_e - X_KRN
        ldir
        call  xd_mov
xd_1:   ld    a,(X_FST)           ; 1, 2: what B has left on this screen
        cp    3
        jr    c,xd_f
        jr    nz,xd_2
        inc   a                   ; then the wiping code's RAM is free: the near stars' tables (none are seen before)
        ld    (X_FST),a
        ld    hl,x_tf
        ld    de,T_F << 8
        ld    bc,512
        ldir
        ld    de,(T_R + 1) << 8
        ld    bc,128
        ldir
        jr    xd_2
xd_f:
        inc   a
        ld    (X_FST),a
        call  xb_del
xd_2:   ld    a,(X_VL)            ; lines 200-255 are the valley's
        or    a
        jr    nz,xd_6
        ld    hl,(X_TT)
        ld    de,-VAL_LOW
        add   hl,de
        call  c,xv_low
xd_6:   ld    hl,(X_ZZ)           ; how far on: / 8, / 2
        srl   h
        rr    l
        srl   h
        rr    l
        srl   h
        rr    l
        ld    c,l
        ld    hl,(X_YY)
        srl   h
        rr    l
        ld    b,l
xd_4:   call  xk_pic
xd_5:   call  xd_mov
        call  xd_mov
        ld    hl,X_Q
        inc   (hl)
        call  xv_step
xd_3:   ld    a,(X_Q)
        or    a
        jr    nz,xd_3
        ld    hl,(X_TT)
        ld    de,-STA_CE
        add   hl,de
        jr    nc,xd_1
xd_end: ld    hl,0xC000           ; the balls' page (our frame interrupt goes on until it has its own)
        push  hl
        ld    a,VAL_PAGE
        di
        ld    (S_PAGE),a
        jp    map_page
; from this picture on: no stars down there
xv_low: ld    hl,(T_YA << 8) + 200
        call  xv_l1
        ld    hl,(T_YB << 8) + 200
        ld    a,l
        ld    (X_VL),a
xv_l1:  ld    (hl),X_VD >> 8
        inc   h
        ld    (hl),X_VD & 255
        dec   h
        inc   l
        jr    nz,xv_l1
        ret
; a bit of the valley, after each picture: a row is unpacked, or put to its place
xv_step: ld   a,(X_FST)
        cp    3
        ret   c
        ld    a,(X_VS)            ; 2 x its number, + 1: it is unpacked
        cp    2 * VAL_ROWS
        ret   nc
        cp    2 * 11 + 1          ; the last three are where stars were on both screens
        jr    c,xv_1
        ld    hl,(X_TT)
        ld    de,-(VAL_LOW + 6)
        add   hl,de
        ret   nc
        ld    a,(X_VS)
xv_1:   ld    c,a
        inc   a
        ld    (X_VS),a
        ld    a,c
        srl   a
        jp    nc,xv_get
        cp    8
        ld    b,a                 ; its address
        ld    de,VAL_AT
        jr    c,xv_2
        sub   8
        ld    b,a
        ld    de,0x4000
xv_2:   ld    hl,80
        inc   b
        ex    de,hl
        jr    xv_3
xv_4:   add   hl,de
xv_3:   djnz  xv_4
        ld    de,X_VB
        ld    c,80
xv_5:   push  hl
        dup   8
        ld    a,(de)
        inc   e
        ld    (hl),a
        ld    a,h
        add   a,8
        ld    h,a
        edup
        pop   hl
        inc   hl
        ld    a,e
        or    a
        jr    nz,xv_6
        inc   d
xv_6:   dec   c
        jr    nz,xv_5
        ret
; a frame's move, then how the next one differs: after 100 frames slower and slower, y the other way in the end
xd_mov: ld    hl,(X_YY)
        ld    a,(X_VY)
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        or    a
        sbc   hl,de
        ld    (X_YY),hl
        ld    hl,(X_ZZ)
        ld    a,(X_VZ)
        srl   a
        ld    e,a
        ld    d,0
        or    a
        sbc   hl,de
        ld    (X_ZZ),hl
        ld    hl,X_VN
        dec   (hl)
        ret   nz
        inc   (hl)
        inc   hl                  ; X_VZ
        ld    a,(hl)
        or    a
        ret   z
        dec   (hl)
        inc   hl                  ; X_VY
        ld    a,(hl)
        cp    -2
        ret   z
        dec   (hl)
        ret
xi_z:   xor   a                   ; 16K from HL, a page's start
        ld    c,64
xz_1:   dup   16
        ld    (hl),a
        inc   l
        edup
        jr    nz,xz_1
        inc   h
        dec   c
        jr    nz,xz_1
        ret

; ---- a bit of the reckoning ahead: a picture's sums or one star.  Z: all is done
xc_work: ld   a,(X_CN)
        or    a
        jp    nz,xb_one
        ld    a,(X_CI)
        or    a
        ret   z
        dec   a
        ld    (X_CI),a
        ld    a,(X_CY)            ; the other screen
        xor   (T_YA + 1) ^ (T_YB + 1)
        ld    (X_CY),a
        ld    (xb_y + 1),a
        ld    a,STA_N
        ld    (X_CN),a
        ld    hl,X_BS
        ld    (X_BP),hl
        call  xb_tab
        ld    hl,(X_CP)
        ld    de,36
        add   hl,de
        ld    (X_CP),hl
        or    1
        ret
; ---- the sums of the turned picture (its numbers: for X, Y, distance the last place's sum, minus a step; y's, z's last, minus a step)
xb_tab: ld    (X_SP),sp
        ld    hl,(X_CP)
        ld    de,X_CO
        ld    bc,36
        ldir
ROW = 0
        dup   3
        ld    hl,(X_CO + ROW * 12)
        ld    de,(X_CO + ROW * 12 + 2)
        ld    sp,(T_SUM + ROW) * 256 + 8 + 90
        dup   STA_P
        push  hl
        add   hl,de
        edup
        ld    hl,(X_CO + ROW * 12 + 4)
        ld    de,(X_CO + ROW * 12 + 6)
        ld    sp,(T_SUM + ROW) * 256 + 106 + 64
        dup   32
        push  hl
        add   hl,de
        edup
        ld    hl,(X_CO + ROW * 12 + 8)
        ld    de,(X_CO + ROW * 12 + 10)
        ld    sp,(T_SUM + ROW) * 256 + 178 + 64
        dup   32
        push  hl
        add   hl,de
        edup
ROW = ROW + 1
        edup
xt_sp:  ld    sp,(X_SP)
        ret
; ---- the box's lines: the list for drawing, the one for wiping them later.  A record: address on screen 0, its code, pixels, slope
xb_lin: exx
        ld    hl,X_EN             ; HL' the wiping list
        exx
        ld    de,X_DL             ; DE the drawing list
        ld    hl,(X_LP)
        ld    a,(hl)
        inc   hl
        or    a
        jp    z,xl_9
        ld    b,a
xl_2:   push  bc
        ld    c,(hl)              ; the address
        inc   hl
        ld    b,(hl)
        inc   hl
        ld    a,(X_S)
        or    a
        jr    z,xl_4
        bit   6,b
        jr    z,xl_3
        push  hl
        ld    hl,560
        add   hl,bc
        ld    b,h
        ld    c,l
        pop   hl
        jr    xl_4
xl_3:   ld    a,b
        or    0xC0
        ld    b,a
xl_4:   ld    a,c
        ld    (de),a
        inc   de
        exx
        ld    (hl),a
        inc   hl
        exx
        ld    a,b
        ld    (de),a
        inc   de
        exx
        ld    (hl),a
        inc   hl
        exx
        ld    c,(hl)              ; its code
        inc   hl
        inc   hl
        ld    a,(hl)              ; slope, how many
        dec   hl
        ld    (de),a
        inc   de
        exx
        ld    (hl),a
        inc   hl
        exx
        ld    a,(hl)
        inc   hl
        inc   hl
        ld    (de),a
        inc   de
        exx
        ld    (hl),a
        inc   hl
        exx
        push  hl
        ld    h,x_way >> 8
        ld    l,c
        ld    a,(hl)
        ld    (de),a
        inc   de
        inc   h
        ld    a,(hl)
        ld    (de),a
        inc   de
        dec   h
        set   7,l                 ; the wiping code
        ld    a,(hl)
        exx
        ld    (hl),a
        inc   hl
        exx
        inc   h
        ld    a,(hl)
        exx
        ld    (hl),a
        inc   hl
        ld    (hl),xc_nx & 255
        inc   hl
        ld    (hl),xc_nx >> 8
        inc   hl
        exx
        pop   hl
        ld    a,xc_nx & 255
        ld    (de),a
        inc   de
        ld    a,xc_nx >> 8
        ld    (de),a
        inc   de
        pop   bc
        djnz  xl_2
        ld    (X_LP),hl
        ex    de,hl               ; the last one's way on
        dec   hl
        ld    (hl),xc_ne >> 8
        dec   hl
        ld    (hl),xc_ne & 255
        exx
        ld    a,l
        ld    (X_EL),a
        dec   hl
        ld    (hl),xc_ne >> 8
        dec   hl
        ld    (hl),xc_ne & 255
        exx
        ret
xl_9:   ld    (X_LP),hl           ; (none: it never is)
        ret

; ---- every frame at line 255 (this page is in): what is on next, the inks
x_sw:   ld    a,(X_NEW)
        or    a
        jr    z,xs_1
        xor   a
        ld    (X_NEW),a
        ld    hl,x_evt
        ld    de,E_BUF + 2
        ld    bc,x_evte - x_evt
        ldir
xs_1:   ld    a,(X_Q)
        or    a
        jp    z,xs_4
        ld    hl,(G_T)
        ld    de,(X_TT)
        or    a
        sbc   hl,de
        jr    c,xs_4
        ld    a,h
        or    l
        jr    z,xs_2
        ld    hl,X_LATE
        inc   (hl)
xs_2:   xor   a
        ld    (X_Q),a
        ld    hl,-STA_TURN
        add   hl,de
        sbc   a,a                 ; 0xFF: the turning picture
        ld    b,a
        inc   de
        jr    nc,xs_3
        inc   de
xs_3:   ld    (X_TT),de
        ld    a,(X_S)             ; 0: 0x0000 comes on, 1: 0xC000
        ld    c,a
        xor   1
        ld    (X_S),a
        inc   b
        ld    a,c
        jr    z,xs_5
        or    a                   ; between the rules
        jr    z,xs_6
        ld    a,0x30
xs_6:   ld    (E_BUF + 10),a
        jr    xs_4
xs_5:   or    a                   ; the whole height: the screen, the rest from line 200 on
        ld    hl,0x0000
        ld    de,0x7810           ; (low, high of 0x1000 + 120)
        jr    z,xs_7
        ld    h,0x30
        ld    de,0x9011
xs_7:   ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),h
        ld    bc,0xBC0D
        out   (c),c
        inc   b
        out   (c),l
        ld    hl,E_BUF + 2
        ld    (hl),1
        inc   hl
        ld    (hl),199
        inc   hl
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        ld    (hl),0
        inc   hl
        ld    (hl),255
        inc   hl
        ld    (hl),0
        xor   a
        ld    (E_BUF + 1),a
        ld    (ASIC_SPLT),a
        inc   a
        ld    (X_TALL),a
        ld    hl,0
        ld    (ASIC_BORDER),hl
xs_4:   ld    a,(X_TALL)
        or    a
        jr    nz,xs_8
        ld    (ASIC_SSA + 1),a
        ld    a,(X_STR)           ; (see x_evt)
        ld    (ASIC_SSA),a
xs_8:   ld    hl,(X_IP)           ; the inks: (until when, the field's, the stars')
        ld    a,(G_T)
        cp    (hl)
        jr    nz,xs_9
        inc   hl
        ld    a,(G_T + 1)
        cp    (hl)
        jr    nz,xs_9
        inc   hl
        ld    de,X_INK
        ld    bc,8
        ldir
        ld    (X_IP),hl
xs_9:   ld    hl,(X_INK)
        ld    (B_F),hl
        ld    (bi_bo + 1),hl
        ld    de,(X_INK + 2)
        ld    (B_F + 2),de
        ld    (B_F + 4),de
        ld    (B_F + 6),de
        ld    a,(X_TALL)
        or    a
        ret   z
        ld    (PALS),hl
        ld    (ASIC_BORDER),hl
        ld    hl,(G_T)
        ld    de,-VAL_R0
        add   hl,de
        call  c,xs_val
        ld    hl,(G_T)            ; C's fade: does a band begin in this frame?
        ld    de,-STA_BAND
        add   hl,de
        ld    hl,X_INK + 2
        jr    nc,xs_c
        call  xs_bnd
xs_c:   ld    de,PALS + 2
        ld    bc,6
        ldir
        ret
; the bands: STA_BY - the frame is the first one's line, 32 lines on the next; a step darker each.  HL = line 0's inks
xs_bnd: ld    hl,STA_BY - 3      ; (an interrupt's inks are there three lines later)
        ld    de,(G_T)
        or    a
        sbc   hl,de
        ex    de,hl               ; DE: its line
        ld    ix,E_BUF + 8        ; behind the split's
        ld    bc,x_dim
xs_b1:  bit   7,d                 ; above the picture: then the picture begins with it
        jr    nz,xs_b5
        ld    a,e
        cp    6
        jr    nc,xs_b2
xs_b5:  ld    hl,32
        add   hl,de
        ex    de,hl
        ld    hl,6
        add   hl,bc
        ld    b,h
        ld    c,l
        jr    xs_b1
xs_b2:  push  bc
xs_b3:  ld    a,(X_LIM)           ; each band: where its interrupt is, the next one's inks
        ld    l,a
        ld    a,e
        cp    l
        jr    nc,xs_b4
        ld    (ix-1),a
        ld    hl,6
        add   hl,bc
        ld    b,h
        ld    c,l
        ld    (ix+0),2
        ld    (ix+1),l
        ld    (ix+2),h
        ld    de,6
        add   ix,de
        add   a,32
        ld    e,a
        jr    nc,xs_b3
xs_b4:  ld    a,(X_VP)
        or    a
        jr    z,xs_b6
        ld    (ix-1),a            ; the valley begins three lines later
        ld    (ix+0),2
        ld    (ix+2),0
        ld    de,6
        add   ix,de
xs_b6:  ld    (ix-1),255
        ld    (ix+0),0
        ld    hl,x_bnd            ; (from now on type 2 is a band)
        ld    a,0xC3
        ld    (bi_top),a
        ld    (bi_top + 1),hl
        pop   hl
        ret
; the valley's first line in this frame (HL = frames since the first): a split there
xs_val: ld    a,h
        or    a
        ld    a,VAL_TOP
        jr    nz,xs_v1
        ld    a,l
        cp    VAL_R1 - VAL_R0
        ld    a,VAL_TOP
        jr    nc,xs_v1
        ld    a,VAL_FST
        sub   l
xs_v1:  ld    l,a
        cp    203
        jr    nc,xs_v2
        xor   a                   ; it is above line 200: no split there
        ld    (E_BUF + 3),a
xs_v2:  ld    a,l
        neg
        and   7
        rlca
        rlca
        rlca
        rlca
        ld    (X_VAL + 3),a
        ld    a,l
        dec   a
        ld    (X_VAL),a
        sub   2
        ld    (X_VP),a
        sub   3
        ld    (X_LIM),a
        ret
PALS    equ   ASIC_PAL
; the empty strips are screen 1's first rows: B's first picture is drawn on screen 0 while they are still on
        assert STA_SC = 0
x_evt:  defb  2,0,0,0,0,10
        defb  1,23,0x00,120,0,25
        defb  1,199,0x30,0,0,214
        defb  4,216,0x10,80,0,218
        defb  1,223,0x30,0,0,226
        defb  1,247,0x30,0,0,255
        defb  0
x_evte:

xr_i:   disp  X_RAM
; ---- all that needs the screens' RAM.  Both ROMs are out
x_in:   ld    a,0x0C
        ld    (W_ROM),a
        jp    b_rom
; what is on the screen that is off: its stars go; HL = the end of its list, its lines' addresses into the code
x_wipe: ld    a,(X_S)
        or    a
        ld    hl,X_N0
        ld    de,X_L0
        ld    bc,(T_YA << 8) + T_YA + 1
        jr    z,xw_1
        inc   hl
        ld    de,X_L1
        ld    bc,(T_YB << 8) + T_YB + 1
xw_1:   ld    (xw_n + 1),hl
        ld    a,c
        ld    (xa_y + 1),a
        ld    (xw_s + 1),sp
        ld    a,(hl)
        or    a
        jr    z,xw_3
        ld    b,a
        add   a,a                 ; the list's low end
        ld    l,a
        ld    a,e
        sub   l
        ld    l,a
        ld    a,d
        sbc   a,0
        ld    h,a
        ld    sp,hl
        ld    c,0
xw_2:   pop   hl
        ld    (hl),c
        djnz  xw_2
xw_3:   ex    de,hl
xw_s:   ld    sp,0
        ret
xw_n:   ld    hl,0                ; how many are on it now
        ld    (hl),a
        xor   a
        ld    (W_ROM),a
        jp    b_rom

; ---- A: a star's record: x * 64, a step, frames until it comes in again, where, its line
xa_pic: call  x_in
        call  x_wipe
        ld    (xa_sp + 1),sp
        ld    sp,hl
        ld    hl,T_STA << 8
        ld    ix,STA_N << 8       ; IXL: how many are on
xa_1:   ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        add   a,e
        ld    e,a
        ld    a,(hl)
        inc   l
        adc   a,d
        ld    d,a
        dec   (hl)
        jr    nz,xa_2
        ld    (hl),STA_P
        inc   l
        ld    e,(hl)
        inc   l
        ld    d,(hl)
xa_2:   ld    a,l
        and   0xF8
        ld    l,a
        ld    (hl),e
        inc   l
        ld    (hl),d
        or    7
        ld    l,a
        ld    c,(hl)
        inc   hl
        ld    a,d
        cp    0x50                ; 320 * 64
        jr    nc,xa_4
        ex    de,hl
        add   hl,hl
        add   hl,hl
        ld    l,h
        ld    h,T_XB
        ld    a,(hl)
        jr    nc,xa_3
        add   a,64
xa_3:   inc   h
        ld    b,(hl)
        ld    l,c
xa_y:   ld    h,0
        add   a,(hl)
        ld    c,a
        dec   h
        ld    a,(hl)
        adc   a,0
        ld    h,a
        ld    l,c
        ld    a,b
        or    (hl)
        ld    (hl),a
        push  hl
        inc   ixl
        ex    de,hl
xa_4:   dec   ixh
        jr    nz,xa_1
xa_sp:  ld    sp,0
        ld    a,ixl
        jp    xw_n

; ---- B: its stars: 50 x (place's, y's, z's index into the sums)
        MACRO SUM page            ; -> DE; B, C, IXL: the three places
        ld    h,page
        ld    l,b
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        ld    l,c
        ld    a,(hl)
        inc   l
        add   a,e
        ld    e,a
        ld    a,(hl)
        adc   a,d
        ld    d,a
        ld    a,ixl
        ld    l,a
        ld    a,(hl)
        inc   l
        add   a,e
        ld    e,a
        ld    a,(hl)
        adc   a,d
        ENDM
xb_pic: call  x_in
        call  x_wipe
        ld    (X_HL),hl
        ld    (X_SP),sp
        ld    a,(X_S)             ; the lines: those that were there, the new ones
        ld    hl,X_F0
        or    a
        ld    sp,X_E0
        jr    z,xb_1
        inc   hl
        ld    sp,X_E1
xb_1:   ld    a,(hl)
        ld    (hl),1
        ld    de,0x800
        or    a
        ld    a,xb_2 & 255
        jp    nz,xc_go
xb_2:   ld    sp,X_DL
        ld    a,xb_3 & 255
        jp    xc_go
xb_e:   ld    sp,(X_SP)
        xor   a
        ld    (W_ROM),a
        jp    b_rom
xb_3:   ld    sp,(X_SP)
        ld    a,(X_S)
        ld    de,X_E0
        or    a
        jr    z,xb_0
        ld    de,X_E1
xb_0:   ld    hl,X_EN
        ld    bc,(X_EL)
        ld    b,0
        ldir
        ld    sp,(X_HL)           ; the stars
        ld    hl,X_PL
        ld    b,STA_N
xb_4:   ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        ex    de,hl
        or    (hl)
        ld    (hl),a
        push  hl
        ex    de,hl
        djnz  xb_4
        ld    sp,(X_SP)
        ld    a,STA_N
        jp    xw_n

; ---- what B has left on this screen goes
xb_del: call  x_in
        call  x_wipe
        ld    (X_SP),sp
        ld    a,(X_S)
        or    a
        ld    sp,X_E0
        jr    z,xb_d1
        ld    sp,X_E1
xb_d1:  ld    de,0x800
        ld    a,xb_e & 255
        jp    xc_go

; ---- one star of a picture to come -> X_OP: its address, its bits (nowhere: behind the screen's rows)
xb_one: dec   a
        ld    (X_CN),a
        ld    hl,(X_BP)
        ld    a,(hl)              ; two places on
        sub   4
        cp    8
        jr    nc,xb_5
        add   a,STA_P * 2
xb_5:   ld    (hl),a
        inc   hl
        ld    b,a
        ld    c,(hl)
        inc   hl
        ld    a,(hl)
        inc   hl
        ld    ixl,a
        ld    (X_BP),hl
        SUM   T_SUM
        ld    d,a
        ld    (xb_x + 1),de
        SUM   T_SUM + 1
        ld    d,a
        ld    (xb_v + 1),de
        SUM   T_SUM + 2
        cp    4                   ; too near, or behind us
        jp    m,xb_9
        ld    h,a                 ; the distance / 32
        ld    l,e
        add   hl,hl
        add   hl,hl
        ld    l,h
        ld    h,T_REC
        jr    nc,xb_6
        inc   h
xb_6:   ld    c,(hl)              ; C: its reciprocal
        set   3,h
        ld    a,(hl)              ; how far down
        ld    (xb_k1 + 1),a
        ld    (xb_k2 + 1),a
xb_v:   ld    de,0                ; y first: it is off more often
        MACRO MUL                 ; |DE| * C -> A high, E low; D the sign
        bit   7,d
        jr    z,.p
        xor   a
        sub   e
        ld    e,a
        sbc   a,a
        sub   d
        ld    h,a
        ld    l,e
        jr    .q
.p:     ex    de,hl
        ld    d,0
.q:     add   hl,hl
        ld    a,l
        add   a,a
        ld    a,h
        adc   a,0
        ld    e,a
        add   a,c
        ld    l,a
        ld    h,T_SQ
        jr    nc,.a
        inc   h
.a:     ld    b,(hl)
        set   3,h
        ld    a,e
        ld    e,(hl)
        sub   c
        jr    nc,.b
        neg
.b:     ld    l,a
        ld    h,T_SQ
        ld    a,b
        sub   (hl)
        ld    b,a
        set   3,h
        ld    a,e
        sbc   a,(hl)
        ld    e,b
        ENDM
        MUL
        MACRO DOWN on             ; A.E -> A, rounded; its five ways in are STA_K0 .. from here
        sla   e                   ; one up twice
        rla
        jp    c,xb_9
        sla   e
        rla
        jp    c,xb_9
        sla   e
        adc   a,0
        jp    c,xb_9
        jp    on
        inc   a
        inc   a
        srl   a
        srl   a
        jp    on
        inc   a
        srl   a
        ENDM
xb_k1:  jr    $                   ; -> DOWN's
        DOWN  xb_7
xb_7:   bit   7,d
        jr    z,xb_8
        add   a,STA_CY
        jp    c,xb_9
        jr    xb_10
xb_8:   ld    e,a
        ld    a,STA_CY
        sub   e
        jp    c,xb_9
xb_10:  ld    ixl,a               ; its line
xb_x:   ld    de,0
        MUL
xb_k2:  jr    $
        DOWN  xb_11
xb_11:  ld    h,T_XB
        bit   7,d
        jr    z,xb_12
        cp    STA_CX
        jp    nc,xb_9
        add   a,STA_CX
        ld    l,a
        ld    a,(hl)
        jr    nc,xb_13
        add   a,64
        jr    xb_13
xb_12:  ld    e,a
        ld    a,STA_CX
        sub   e
        jp    c,xb_9
        ld    l,a
        ld    a,(hl)
xb_13:  inc   h
        ld    b,(hl)
        ld    c,ixl
        ld    l,c
xb_y:   ld    h,0
        add   a,(hl)
        ld    c,a
        dec   h
        ld    a,(hl)
        adc   a,0
        ld    d,a
        ld    e,c
xb_8o:  ld    hl,(X_OP)
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        ld    (hl),b
        inc   hl
        ld    (X_OP),hl
        or    1
        ret
xb_9:   ld    de,0x07F8
        ld    b,0
        jr    xb_8o
        assert STA_N * 3 + (X_PL & 255) <= 256
; ---- a list of lines from SP on, then to xb_2 (A)
xc_go:  ld    (xc_ne + 1),a
xc_nx:  pop   hl
        pop   bc
        ld    a,128
        ret
xc_ne:  jp    xb_2
        assert (xb_2 >> 8) = (xb_3 >> 8) && (xb_2 >> 8) = (xb_e >> 8)
x_out:  ld    sp,(G_ISP)          ; the frame interrupt's end
        pop   af
        ei
xx_r:   ret
X_NEW:  defb  0
X_STR:  defb  0                   ; the empty strips' screen: the blur's until ours is clear
X_TALL: defb  0
X_Q:    defb  0                   ; a picture is ready
X_TT:   defw  STA_IN
X_S:    defb  1                   ; the screen that is drawn on
X_LATE: defb  0
X_N0:   defb  0,0                 ; how many stars are on them
X_F0:   defb  0,0                 ; is there a box
X_EL:   defb  0                   ; X_EN's length
X_SP:   defw  0
X_HL:   defw  0
X_FST:  defb  0
X_CN:   defb  0                   ; stars to do of this picture, pictures after it
X_CI:   defb  STA_B
X_CY:   defb  T_YB + 1 + STA_SC * (T_YA - T_YB) ; (the first one changes it)
X_BP:   defw  0
X_OP:   defw  X_POS
X_PP:   defw  X_POS
X_CP:   defw  x_cof
X_LP:   defw  x_box
X_IP:   defw  x_inks
X_INK:  defw  STA_BG,STA_BG,STA_BG,STA_BG
X_VS:   defb  0                   ; the valley: xv_step's
X_VL:   defb  0                   ; no stars from line 200 on
X_VP:   defb  0                   ; its interrupt's line; the bands' end
X_LIM:  defb  251
X_YY:   defw  0                   ; C: how far on, the frames until it slows down, 2 x the speed, y's
X_ZZ:   defw  0
X_VN:   defb  100
X_VZ:   defb  120
X_VY:   defb  5
; a band's inks, in the raster interrupt: all three in the blank before its line
x_bnd:  ld    c,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        ld    a,b
        or    a
        jp    z,x_val
        ld    a,3
x_bz:   dec   a
        jr    nz,x_bz
        dup   3
        nop
        edup
        inc   hl
        inc   hl
        push  hl
        push  de
        ld    h,b
        ld    l,c
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    c,(hl)
        inc   l
        ld    b,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        ld    h,(hl)
        ld    l,a
x_bw:   ld    (PALS + 2),de
        ld    (PALS + 4),bc
        ld    (PALS + 6),hl
x_bx:   pop   de
        pop   hl
        jp    bi_out
xr_e:
        display "stars.asm: ",/D,$ - X_RAM," bytes at X_RAM"
        assert $ <= 0xBF80
        ent
; ---- C's picture: B, C = how far on y, depth are.  In RAM: it changes itself; reads no screen (the ROMs stay), whole bytes
xk_i:   disp  X_KRN
xk_pic: ld    a,c
        ld    (xk1.zlab + 1),a
        ld    (xk2.zlab + 1),a
        ld    a,b
        ld    (xk1.ylab + 1),a
        ld    (xk2.ylab + 1),a
        ld    (xk_sp + 1),sp
        ld    a,(X_S)
        ld    hl,X_LA             ; (X_LB's lies on B's lists of the other screen: done with by then)
        ld    b,T_YA + 1
        or    a
        jr    z,xk_1
        ld    b,T_YB + 1
xk_1:   cp    STA_SD
        ld    de,X_DN
        jr    z,xk_2
        ld    hl,X_LB
        inc   de
xk_2:   ld    a,b
        ld    (xk1.plab + 1),a
        ld    (xk2.plab + 1),a
        ld    (xk_l + 1),hl
        ld    (xk_n + 1),de
        ld    a,(de)              ; what is there goes
        or    a
        jr    z,xk_l
        ld    b,a
        ld    e,a
        ld    d,0
        sbc   hl,de
        or    a
        sbc   hl,de
        ld    sp,hl
        ld    c,d
xk_3:   pop   hl
        ld    (hl),c
        djnz  xk_3
xk_l:   ld    sp,0
        ld    de,T_REC3 << 8
        MODULE xk1
        DEFINE COUNT STA_POS
        DEFINE TAB T_XP
        DEFINE LIM 160
        include "stars3.inc"
        UNDEFINE COUNT
        UNDEFINE TAB
        UNDEFINE LIM
        ENDMODULE
        MODULE xk2
        DEFINE COUNT STA_NEG
        DEFINE TAB T_XN
        DEFINE LIM 161
        include "stars3.inc"
        ENDMODULE
        ld    hl,(xk_l + 1)       ; how many
        or    a
        sbc   hl,sp
        srl   h
        rr    l
        ld    a,l
xk_n:   ld    (0),a
xk_sp:  ld    sp,0
        ret
X_DN:   defb  0,0
; row A of the valley -> X_VB, from its own page
xv_get: ld    l,a
        ld    h,0
        add   hl,hl
        ld    de,X_VRW
        add   hl,de
        ld    a,VAL_PAGE
        call  xv_map
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ex    de,hl
        ld    de,X_VB
        call  s_unz
        ld    a,STA_PAGE
xv_map: di
        ld    (S_PAGE),a
        call  map_page
        ei
        ret
X_VAL:  defb  0,0x10 + (VAL_AT >> 9 & 3),VAL_AT >> 1 & 255,0 ; split line, address, scroll
        assert (X_VAL >> 8) = ($ - 1 >> 8)
; the valley's: as x_bnd to the NOP, and the split, the scroll before
x_val:  inc   hl
        inc   hl
        push  hl
        push  de
        ld    hl,(X_VAL)          ; the line, the address's high byte
        ld    (ASIC_SPLT),hl
        ld    a,VAL_AT >> 1 & 255
        ld    (ASIC_SSA + 1),a
        ld    de,VAL_I1
        ld    bc,VAL_I2
        ld    hl,VAL_I3
        ld    a,(X_VAL + 3)
x_vw:   ld    (ASIC_SSCR),a       ; before the blank: a late interrupt would miss it (black is above)
        dup   3
        nop
        edup
        ld    (PALS + 2),de
        ld    (PALS + 4),bc
        ld    (PALS + 6),hl
        jp    x_bx
X_DIM:                            ; the bands' inks, a step darker each
        incbin "sta_d.bin"
        assert (X_DIM >> 8) = ($ - 1 >> 8)
        assert $ <= 0xB690
        display "stars.asm: C's code: ",/D,$ - X_KRN," bytes"
xk_e:   ent
x_dim   equ   X_DIM
        include "sta_t.inc"       ; x_inks
        align 256
x_way:  incbin "sta_w.bin"        ; the lines' code: ways in, low, high; + 128: the wiping code's
x_sta:  incbin "sta_a.bin"
x_bs:   incbin "sta_b.bin"
x_lz:   incbin "sta_l.zx"
x_t1:   incbin "sta_1.zx"
x_t2:   incbin "sta_2.zx"
x_tb:   incbin "sta_b.zx"
x_fld:  incbin "sta_f.bin"
x_tf:   incbin "sta_f3.bin"
x_ts:   incbin "sta_s.zx"
x_tz:   incbin "sta_z.zx"
x_tp:   incbin "sta_p.zx"
x_tn:   incbin "sta_n.zx"
x_cof:  incbin "sta_c.bin"
x_box:  incbin "sta_x.bin"
        assert $ <= 0x10000
        display "stars.asm: ",/D,$ - 0xC000," bytes"
